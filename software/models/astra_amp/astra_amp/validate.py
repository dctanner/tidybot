"""Independent swept-path preview using only calibrated geometry and observations."""

import math
import time
import uuid
from collections import deque
from dataclasses import dataclass

import mujoco as mj
import numpy as np

from . import docking, model
from . import kinematics as k
from .cad import build
from .contracts import CAD_CALIBRATION, FULL_CALIBRATION, Binding
from .perception import H, W, backproject, hold_evidence
from .sim import DT


@dataclass(frozen=True)
class Segment:
    id: str
    episode: str
    seq: int
    expires: float
    start: tuple
    frames: deque


def bind(snapshot, task="block"):
    return Binding(
        snapshot.episode,
        snapshot.profile,
        task,
        1,
        snapshot.seq,
        uuid.uuid4().hex,
        snapshot.calibration,
        snapshot.q,
    )


def payload_face(candidate):
    # At close range a one-pixel change can expose a sliver of the top
    # surface. The far x extremum is then not a stable pose measurement.
    x = np.asarray(candidate.points)[:, 0]
    return (*np.percentile(x, [10, 50, 85]), *candidate.low[1:], *candidate.high[1:])


def payload_pixels(snapshot, depth):
    # Only disregard changes attributable to the measured held cube itself.
    # The surrounding depth image and any additional clusters remain checked.
    mask = np.zeros_like(depth, dtype=bool)
    y, x = np.where((depth > 0) & (depth < 0.3))
    xyz = backproject(np.stack((x, y), axis=1), depth[y, x])
    center = k.jaws(snapshot.q)["center"]
    mask[y, x] = np.all(np.abs(xyz - center) < 0.020, axis=1)
    return mask


def unchanged(a, b, held=False):
    if (a.dock is None) != (b.dock is None) or (
        a.dock is not None and not np.allclose(a.dock, b.dock, atol=0.002)
    ):
        raise ValueError("dock_changed")
    if (a.episode, a.calibration, a.profile) != (
        b.episode,
        b.calibration,
        b.profile,
    ) or b.seq <= a.seq:
        raise ValueError("snapshot_changed")
    if not np.allclose(a.q, b.q, atol=0.005) or (
        a.odom and not np.allclose(a.odom, b.odom, atol=0.002)
    ):
        raise ValueError("pose_changed")
    if len(a.objects) != len(b.objects):
        raise ValueError("scene_changed")
    if held and len(a.objects) != 1:
        raise ValueError("ambiguous_target")
    for x, y in zip(a.objects, b.objects):
        if held:
            same = np.allclose(payload_face(x), payload_face(y), atol=0.002) and np.allclose(
                x.bbox, y.bbox, atol=5
            )
        else:
            same = np.allclose(x.low + x.high, y.low + y.high, atol=0.003)
        if x.id != y.id or not same:
            raise ValueError("target_changed")
    depth1, depth2 = (np.frombuffer(s.depth, dtype=np.float32).reshape(H, W) for s in (a, b))
    changes = abs(depth1 - depth2) > 0.005
    if held:
        first, second = payload_pixels(a, depth1), payload_pixels(b, depth2)
        silhouette = first ^ second
        if np.count_nonzero(silhouette) > 0.08 * np.count_nonzero(first):
            raise ValueError("payload_shift")
        # A newly nearer surface is not a receding cube edge.
        new_occluder = first & ~second & (depth2 > 0) & (depth2 < depth1 - 0.005)
        if new_occluder.any():
            raise ValueError("payload_occluded")
        changes &= ~silhouette
    if np.count_nonzero(changes) > 120:
        raise ValueError("depth_changed")


def preview(snapshot, held):
    boxes = docking.tray(*snapshot.dock) if snapshot.dock is not None else ""
    for o in snapshot.objects:
        if held and o.id == 1:
            continue  # payload is checked at its moving pose, not as a static obstacle
        low = np.array(o.low)
        high = np.array(o.high)
        # Front depth often sees only the near face of the assigned 30 mm
        # cube. Include the hidden far edge when checking the closing jaw.
        if o.id == 1:
            high[0] = max(high[0], low[0] + 0.030)
        center = (high + low) / 2
        half = np.maximum(0.002, (high - low) / 2)
        boxes += f'''<geom name="observed{o.id}" pos="{" ".join(map(str, center))}" size="{" ".join(map(str, half))}"/>'''
    geometry = "cad" if snapshot.calibration == CAD_CALIBRATION else "proxy"
    if snapshot.calibration == FULL_CALIBRATION:
        geometry = "full"
    _, m = build(snapshot.profile, boxes, geometry=geometry, planning=True)
    d = mj.MjData(m)
    offset = 7 if snapshot.profile == "mobile" else 0
    names = [m.geom(i).name for i in range(m.ngeom)]

    pads = [m.geom(name).id for name in sorted(model.PAD_NAMES)]
    moving_pad = m.geom("moving_pad").id
    moving_link = m.geom("moving_link").id
    fixed_link = m.geom("fixed_link").id
    floor = m.geom("floor").id
    target = None if held else m.geom("observed1").id

    def check(q, loaded, base=(0, 0), approach=False, closing=False):
        d.qpos[offset : offset + 5] = q
        if offset:
            dx, yaw = base
            d.qpos[0] = dx
            d.qpos[3:7] = (math.cos(yaw / 2), 0, 0, math.sin(yaw / 2))
        mj.mj_fwdPosition(m, d)
        if closing and not held:
            # The moving pad seats the cube against the fixed finger. Its link
            # must never lead the pad as the cube leaves its observed position.
            pad = mj.mj_geomDistance(m, d, moving_pad, target, 0.010, None)
            link = mj.mj_geomDistance(m, d, moving_link, target, 0.010, None)
            fixed = mj.mj_geomDistance(m, d, fixed_link, target, 0.010, None)
            if min(fixed, link - min(0.0, pad)) < 0.0004:
                raise ValueError("jaw_link_clearance: link too close to cube top")
        # Read the active geom pairs together. Constructing a Python contact
        # wrapper per contact and sweep sample eats into the 200 ms freshness window.
        for first, second in d.contact.geom:
            pair = {names[first], names[second]}
            if "floor" in pair and pair & {"left", "right", "caster", "anti_tip"}:
                continue
            if "observed1" in pair and (
                loaded or pair & model.PAD_NAMES or (closing and "moving_link" in pair)
            ):
                continue
            raise ValueError("collision:" + ",".join(sorted(pair)))
        for pad in pads:
            if approach and not held and not loaded:
                gap = mj.mj_geomDistance(m, d, pad, target, 0.003, None)
                if gap < 0.0015:
                    raise ValueError(
                        f"approach_clearance: {names[pad]} within 1.5 mm of cube before closure; allow for curved arm sweep"
                    )
            bottom = mj.mj_geomDistance(m, d, pad, floor, 0.01, None)
            x, y, z = d.geom_xpos[pad]
            # Only the surveyed, clear bench envelope is modeled. Never infer
            # permission outside it from an empty depth image.
            if bottom < 0.0015 or x < 0.085 or x > 0.32 or abs(y) > 0.09 or z > 0.26:
                raise ValueError("floor_or_unknown")
        if loaded:
            center = np.asarray(k.jaws(q)["center"])
            if (
                center[2] < 0.0145
                or center[0] > 0.24
                or abs(q[3]) > 0.04
                or abs(sum(q[:3]) - math.pi / 2) > 0.05
            ):
                raise ValueError("payload_clearance")
            for o in snapshot.objects[1:]:
                if np.all(center + 0.025 >= o.low) and np.all(center - 0.025 <= o.high):
                    raise ValueError("payload_collision")

    return check


def validate(proposal, binding, old, fresh, commands, deadline):
    now = time.monotonic()
    fresh.check(now)
    loaded = commands[4] < fresh.q[4] - 0.04
    if loaded and not all(hold_evidence(s, commands[4])["likely_held"] for s in (old, fresh)):
        raise ValueError("unverified_hold")
    unchanged(old, fresh, loaded)
    if (
        proposal.schema != 1
        or proposal.binding != binding
        or binding.task not in ("block", "retain")
        or binding
        != Binding(
            old.episode,
            old.profile,
            binding.task,
            1,
            old.seq,
            binding.segment,
            old.calibration,
            old.q,
        )
    ):
        raise ValueError("binding")
    retention = binding.task == "retain"
    if (
        (len(fresh.objects) != 1 and not retention)
        or not fresh.objects
        or fresh.objects[0].id != binding.target
    ):
        raise ValueError("ambiguous_target")
    if retention and any(o.low[1] < 0.035 and o.high[1] > -0.035 for o in fresh.objects[1:]):
        raise ValueError("blocked_target")
    if not 1 <= len(proposal.steps) <= 8:
        raise ValueError("step_limit")
    q = np.array(fresh.q)
    cmd = np.array(commands, dtype=float)
    check = preview(fresh, loaded)
    frames = deque()
    for step in proposal.steps:
        kind = step[0]
        if kind == "base":
            if fresh.profile != "mobile":
                raise ValueError("no_base")
            distance, yaw = step[1:]
            if (
                len(proposal.steps) > 1
                or proposal.end[0] != "reobserve"
                or (distance and yaw)
                or not (0 <= distance <= 0.04 and abs(yaw) <= 0.4)
            ):
                raise ValueError("base_limit")
            jaws = k.jaws(q)
            if min(jaws["fixed"].z, jaws["moving"].z) < 0.06 or (
                not loaded
                and fresh.objects
                and min(o.low[0] for o in fresh.objects) < 0.12 + distance
            ):
                raise ValueError("base_clearance")
            if fresh.dock is not None and (not loaded or yaw or fresh.dock[0] - distance < 0.154):
                raise ValueError("dock_clearance")
            for i in range(100):
                u = (i + 1) / 100
                check(q, loaded, (u * distance, u * yaw))
                speed = 6 * u * (1 - u) / 2
                cmd[5:] = (
                    speed
                    * np.array([distance - yaw * model.TRACK / 2, distance + yaw * model.TRACK / 2])
                    / model.RADIUS
                )
                frames.append(cmd.copy())
            continue
        goal = cmd.copy()
        start = cmd.copy()
        if kind == "arm":
            _, positions, t = step
            if (
                len(positions) != 4
                or not 0.1 <= t <= 4
                or any(
                    not lo + 0.005 <= v <= hi - 0.005 for v, (lo, hi) in zip(positions, k.LIMITS)
                )
            ):
                raise ValueError("joint_or_time_limit")
            goal[:4] = positions
            delta = max(abs(goal[:4] - start[:4]))
            if 1.5 * delta / t > 1.8 or 6 * delta / t**2 > 9:
                raise ValueError("slew")
        elif kind == "jaw":
            goal[4] = k.angle(step[1])
            start[4] = q[4]
            t = max(0.42, abs(goal[4] - start[4]) * 0.85)
            if loaded:
                x, y, z = k.jaws(q)["center"]
                tx, ty = fresh.dock or model.ZONE[:2]
                if (
                    step[1] < 0.038
                    or abs(x - tx) > 0.009
                    or abs(y - ty) > 0.01
                    or not 0.015 <= z <= 0.020
                ):
                    raise ValueError("release_zone")
                if (
                    fresh.dock is None
                    and fresh.odom
                    and (abs(fresh.odom[0]) > 0.003 or abs(fresh.odom[1]) > 0.03)
                ):
                    raise ValueError("zone_not_localized")
                loaded = False
            elif 0.026 <= step[1] < 0.034:
                raise ValueError("ambiguous_aperture")
        else:
            raise ValueError("step_schema")
        n = math.ceil(t / DT)
        if len(frames) + n > 200:
            raise ValueError("segment_time")
        for i in range(1, n * 4 + 1):
            u = i / (4 * n)
            cmd = start + (goal - start) * u * u * (3 - 2 * u)
            q[:4] = cmd[:4]
            if kind == "jaw":
                q[4] = cmd[4]
            closing = kind == "jaw" and step[1] < 0.026
            span = 0.038
            if retention and closing:
                # Rotation can make the observed footprint wider than the
                # block lane. Still require the pad to lead the moving link.
                span = max(span, fresh.objects[0].high[0] - k.fk(q).x + 0.001)
            seating = closing and k.width(q[4]) < span
            if seating:
                check(q, False, closing=True)
                q[4] = max(q[4], k.SEAT)
            check(q, loaded or seating, approach=kind == "arm", closing=closing)
            if i % 4 == 0:
                frames.append(cmd.copy())
        if kind == "jaw" and step[1] < 0.026:
            o = fresh.objects[0]
            tip = k.fk(q)
            if (
                abs(tip.x - o.low[0]) > 0.010
                or abs(tip.y - (o.low[1] + o.high[1]) / 2) > 0.005
                or not 0.0145 <= tip.z < o.high[2]
            ):
                raise ValueError("no_assigned_contact")
            # Preserve 2 mm of the 6 mm hold-evidence tolerance for
            # calibration, tracking error and slip during model waits.
            if abs(tip.z - o.high[2] / 2) > 0.004:
                raise ValueError("off_center: keep pad within 4 mm of cube mid-height")
            # Also check the seated, not fully closed, envelope on lift.
            loaded = True
            q[4] = k.SEAT
    jaws = k.jaws(q)
    if min(jaws["fixed"].z, jaws["moving"].z) < 0.04 or (loaded and jaws["center"][0] > 0.20):
        raise ValueError("unsafe_wait_pose")
    if time.monotonic() + len(frames) * DT + 0.25 >= deadline:
        raise ValueError("over_budget")
    expires = fresh.streams[0].capture + 0.2
    if time.monotonic() > expires:
        raise ValueError("expired")
    return Segment(binding.segment, fresh.episode, fresh.seq, expires, fresh.q, frames)
