"""Read only the experiment's own run contract. Never load user XML or execute saved code."""

import json
import re
import threading
from base64 import b64decode, b64encode
from functools import lru_cache
from hashlib import sha256
from pathlib import Path

import numpy as np

from . import cad, model
from . import kinematics as k
from .contracts import CALIBRATION_BY_GEOMETRY
from .provider import MODEL
from .sim import Sim, mj

PACKAGE = Path(__file__).resolve().parent
ROOT = PACKAGE.parents[3]
DEFAULT_RUNS = ROOT / "software/runs/astra_amp"
VENDOR = ROOT / "hardware/guide/vendor"
WEB = PACKAGE / "web"
PUBLIC_FIELDS = (
    "profile",
    "scenario",
    "model",
    "geometry",
    "transport",
    "seed",
    "reason",
    "elapsed_s",
    "success",
    "hold_s",
    "in_zone",
    "lifted",
    "released",
    "dropped",
    "forbidden",
    "unstable",
    "first_attempt",
    "attempts",
    "peak_rise_m",
    "missed",
    "max_lag_s",
    "rejected",
    "turns",
    "actual_yaw_rad",
    "retained_at_end",
)


def binary(path, limit=2_000_000):
    if path.is_symlink() or not path.is_file() or path.stat().st_size > limit:
        raise ValueError("missing or invalid artifact")
    return path.read_bytes()


def load(path):
    return json.loads(binary(path))


def run_manifest(path):
    # A recorded hinge angle is meaningful only for the matching mechanism.
    # Check at indexing and again before replay in case files were replaced.
    config = load(path)
    geometry = config.get("geometry", "proxy")
    if (
        config.get("backend") != "sim"
        or config.get("profile") not in ("fixed", "mobile")
        or (geometry == "full" and config["profile"] != "mobile")
        or geometry not in CALIBRATION_BY_GEOMETRY
        or config.get("calibration") != CALIBRATION_BY_GEOMETRY[geometry]
    ):
        raise ValueError("incompatible simulation profile")
    return config


def describe(m):
    bodies = []
    geoms = []
    meshes = {}
    blob = bytearray()
    for i in range(m.nbody):
        b = m.body(i)
        part = {
            "name": b.name,
            "parent": int(m.body_parentid[i]),
            "pos": b.pos.tolist(),
            "rot": b.quat.tolist(),
        }
        if m.body_jntnum[i]:
            j = m.joint(int(m.body_jntadr[i]))
            part.update(
                joint=j.name, axis=j.axis.tolist(), pivot=j.pos.tolist(), address=int(j.qposadr[0])
            )
        bodies.append(part)
    for i in range(m.ngeom):
        g = m.geom(i)
        if int(g.type[0]) == mj.mjtGeom.mjGEOM_PLANE:
            continue
        idx = int(g.dataid[0])
        kind = int(g.type[0])
        if kind == mj.mjtGeom.mjGEOM_MESH and idx not in meshes:
            v = int(m.mesh_vertadr[idx])
            f = int(m.mesh_faceadr[idx])
            nv = int(m.mesh_vertnum[idx])
            nf = int(m.mesh_facenum[idx])
            meshes[idx] = [len(blob), nv, nf]
            blob.extend(m.mesh_vert[v : v + nv].astype("<f4").tobytes())
            blob.extend(m.mesh_face[f : f + nf].astype("<u4").tobytes())
        geoms.append(
            {
                "name": g.name,
                "body": int(m.geom_bodyid[i]),
                "type": kind,
                "pos": g.pos.tolist(),
                "rot": g.quat.tolist(),
                "size": g.size.tolist(),
                "color": g.rgba.tolist(),
                "group": int(g.group[0]),
                "mesh": idx,
                "contact": bool(g.contype[0]),
            }
        )
    return {
        "bodies": bodies,
        "geoms": geoms,
        "meshes": meshes,
        "meshId": sha256(blob).hexdigest()[:24],
    }, bytes(blob)


def encode(array):
    return b64encode(array.astype("<f4").tobytes()).decode()


def series(sim, folder, config):
    path = folder / "trajectory.csv"
    if len(binary(path, 8_000_000)) < 50:
        raise ValueError("empty trajectory")
    rows = np.loadtxt(path, delimiter=",", skiprows=1, ndmin=2)
    m, d = sim.m, sim.d
    if rows.shape[1] != 11 + m.nu or not 0 < len(rows) <= 7500 or not np.isfinite(rows).all():
        raise ValueError("invalid trajectory")
    if np.any(np.diff(rows[:, 0]) <= 0):
        raise ValueError("nonmonotonic trajectory")
    q = rows[:, 1 + m.nu : 6 + m.nu]
    matches = (
        config.get("mujoco") == mj.__version__
        and config["robot"] == sha256(sim.description.encode()).hexdigest()
    )
    # Roll out only numerical controls in this private simulator. No rendering,
    # device submission, generated programs or live inference on this path.
    poses = np.tile(d.qpos, (len(rows), 1))
    if matches:
        for i, row in enumerate(rows):
            d.ctrl[:] = row[1 : 1 + m.nu]
            d.qfrc_applied[sim.dof] = d.qfrc_bias[sim.dof]
            mj.mj_step(m, d, nstep=20)
            poses[i] = d.qpos
            if np.max(abs(d.qpos[sim.arm] - q[i])) > 1e-6:
                matches = False
                break
    if not matches:
        poses[:] = m.qpos0
    poses[:, sim.arm] = q
    # Never infer aperture from a trace recorded for a different mechanism.
    width = np.array([1000 * k.width(v) for v in q[:, 4]]) if matches else np.full(len(q), np.nan)
    # time | q | goal | motor effort | aperture (mm) | complete qpos
    data = np.column_stack((rows[:, 0] - rows[0, 0], q, rows[:, 1:6], rows[:, -5:], width, poses))
    return {
        "values": encode(data),
        "stride": data.shape[1],
        "count": len(rows),
        "origin": float(rows[0, 0]),
        "duration": float(data[-1, 0]),
        "verified": matches,
    }


def snapshots(folder, origin):
    result = []
    for f in sorted(folder.glob("*-measurement.json"))[:40]:
        seq = f.name.split("-")[0]
        if not re.fullmatch(r"\d{3}", seq):
            continue
        state = load(f)
        result.append(
            {
                "seq": seq,
                "time": max(0, state["streams"][0]["robot_time"] - origin),
                "age": state.get("age_s"),
                "dock": state.get("dock"),
                "odom": state.get("odom"),
                "objects": [
                    {k: o[k] for k in ("id", "low", "high", "bbox")}
                    for o in state.get("objects", [])[:16]
                ],
            }
        )
    return result


class Library:
    def __init__(self, root):
        self.root = Path(root).resolve()
        self.folders = {}
        self.meshes = {}
        self.mutex = threading.RLock()
        self.reference = lru_cache(maxsize=3)(self._reference)
        self.episode = lru_cache(maxsize=5)(self._episode)
        self.depth = lru_cache(maxsize=48)(self._depth)

    def index(self):
        runs = []
        folders = {}
        for pattern in ("*/manifest.json", "*/*/manifest.json"):
            for file in self.root.glob(pattern):
                folder = file.parent
                if folder.resolve() != folder or not (folder / "summary.json").is_file():
                    continue
                try:
                    config = run_manifest(file)
                    stats = load(folder / "summary.json")
                    label = str(folder.relative_to(self.root))
                    key = sha256((label + config["episode"]).encode()).hexdigest()[:20]
                    summary = {k: stats.get(k, config.get(k)) for k in PUBLIC_FIELDS}
                    summary.update(key=key, name=label, date=file.stat().st_mtime)
                    runs.append(summary)
                    folders[key] = folder
                except (ValueError, TypeError, KeyError, AttributeError, OSError):
                    continue
        self.folders = folders
        runs.sort(key=lambda a: a["date"], reverse=True)
        return {
            "runs": runs,
            "model": MODEL,
            "limits": k.LIMITS,
            "home": model.HOME,
            "joints": model.NAMES,
            "mujoco": mj.__version__,
        }

    def folder(self, key):
        folder = self.folders.get(key)
        if not folder or folder.resolve() != folder:
            raise ValueError("unknown run")
        return folder

    def image(self, key, name):
        if not re.fullmatch(r"\d{3}-(front|wrist)\.png", name):
            raise ValueError("unknown sensor")
        data = binary(self.folder(key) / name)
        if not data.startswith(b"\x89PNG\r\n\x1a\n"):
            raise ValueError("not an image")
        return data

    def scene(self, m):
        desc, mesh = describe(m)
        self.meshes[desc["meshId"]] = mesh
        # A bounded set of geometry packs (not one per run).
        if len(self.meshes) > 10:
            self.meshes = {desc["meshId"]: mesh}
            self.reference.cache_clear()
            self.episode.cache_clear()
        return desc

    def _reference(self, mode):
        if mode == "sim":
            # An empty checkout still has an inspectable, explicitly static
            # fixture. Never manufacture a trajectory or a score.
            with Sim("mobile", 0, "tray", "full") as sim:
                capture = sim.observe()
                return {
                    "scene": self.scene(sim.m),
                    "home": list(sim.q),
                    "pose": sim.d.qpos.tolist(),
                    "front": b64encode(capture.front).decode(),
                    "wrist": b64encode(capture.wrist).decode(),
                }
        profile = "fixed" if mode == "usb" else "mobile"
        _, m = cad.build(profile, geometry="cad" if mode == "usb" else "full")
        return {"scene": self.scene(m), "home": list(model.HOME)}

    def _depth(self, key, seq):
        """Render the aligned depth at a verified decision time, not a saved camera image."""
        from .watch import depth_image

        record = self.episode(key)
        trace = record["trace"]
        shot = next((v for v in record["views"] if v["seq"] == seq), None)
        if not trace["verified"] or shot is None:
            raise ValueError("no verified capture")
        cfg = run_manifest(self.folder(key) / "manifest.json")
        frames = np.frombuffer(b64decode(trace["values"]), dtype="<f4").reshape(-1, trace["stride"])
        idx = int(np.argmin(abs(frames[:, 0] - shot["time"])))
        with Sim(
            cfg["profile"], int(cfg["seed"]), cfg["scenario"], cfg.get("geometry", "proxy")
        ) as sim:
            sim.d.qpos[:] = frames[idx, 17:]
            mj.mj_forward(sim.m, sim.d)
            with mj.Renderer(sim.m, 240, 320) as renderer:
                renderer.update_scene(sim.d, camera="front")
                renderer.enable_depth_rendering()
                return b64decode(depth_image(renderer.render()))

    def _episode(self, key):
        folder = self.folder(key)
        config = run_manifest(folder / "manifest.json")
        evaluator = load(folder / "evaluator.json")
        with Sim(
            config["profile"],
            int(config["seed"]),
            config["scenario"],
            config.get("geometry", "proxy"),
        ) as sim:
            data = series(sim, folder, config)
            scene = self.scene(sim.m)
        views = snapshots(folder, data["origin"])
        events = [
            {"time": max(0, t - data["origin"]), "name": label} for t, label in evaluator["events"]
        ]
        calls = []
        for item in load(folder / "tools.json")[:12]:
            result = item.get("result", {})
            calls.append(
                {
                    "turn": item["turn"],
                    "seq": item["snapshot"],
                    "tool": item.get("tool", "interrupted"),
                    "latency": item.get("latency"),
                    "result": result,
                    "args": item.get("args", {}),
                    "steps": item.get("proposal", {}).get("steps", []),
                }
            )
        return {
            "scene": scene,
            "trace": data,
            "views": views,
            "events": events,
            "calls": calls,
            "calibration": config.get("calibration"),
        }
