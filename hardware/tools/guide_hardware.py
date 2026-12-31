#!/usr/bin/env python3
"""Build the public guide's purchased-part layer. Coordinates: robot mm, nose −Y.

Illustrative envelopes and connector endpoints only. No routed harness, qualified
assembly paths or vendor component triangulations are distributed.
"""

import json
import os
import numpy as np
import trimesh
import params as P
import datums as ref
import cad_hatch as bay
import cad_pi5 as pi
from cad_ddsm_hat import lead_allocations
from cad_fixings import wheel_joints, caster_seats, caster_screws
from cad_hat_mount import hardware
from cad_gemini import CAMERA_HOLE_X, camera_screw
from cad_custom import camera_envelope
from cad_wheels import MOUNT_YZ, hub_screw, handed, WHEEL_CENTER_X
from panel_envelopes import visual
from textcad_catalog import ROOT, VIEW_FROM_ROBOT, link_poses, read_catalogue, sha
from textcad_paths import selected

OUT = ROOT / "cad/generated/hardware"
METAL, BRASS, DARK = "#b8bcc2", "#db9a49", "#29333c"
UP, DOWN, REAR = [0, 0, 40], [0, 0, -30], [0, 65, 0]
FUSE_BOUNDS = (-49, -41, 30, 52, 80, 94)
# Only the local pack lead and fuse input are drawn; do not invent a loom.
LEADS = [
    (
        "lead_pack",
        "Pack lead to XT60",
        "3S drone LiPo",
        "pair",
        1.2,
        [(-26, 55, 56), (-26, 39, 56), (-20.5, 39, 56)],
    ),
    (
        "lead_pack_pos",
        "Input to F1 (positive)",
        "MINI inline fuse holder",
        "red",
        1.25,
        [(20.5, 39, 56), (25, 39, 56), (25, 39, 87), (-41, 39, 87)],
    ),
]


def box(x0, x1, y0, y1, z0, z1):
    return trimesh.creation.box([x1 - x0, y1 - y0, z1 - z0]).apply_translation(
        [(x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2]
    )


def cylinder(radius, start, end):
    return trimesh.creation.cylinder(radius=radius, segment=[start, end], sections=64)


def paint(pieces):
    meshes = []
    for shape, colour in pieces:
        if isinstance(shape, trimesh.Trimesh):
            mesh = shape
        else:
            vertices, faces = shape.tessellate(0.12, 0.35)
            mesh = trimesh.Trimesh([tuple(v) for v in vertices], faces)
        mesh.visual.vertex_colors = list(bytes.fromhex(colour[1:])) + [255]
        meshes.append(mesh)
    return trimesh.util.concatenate(meshes)


def main():
    scene, meta = trimesh.Scene(), {}

    def add(
        name,
        label,
        bom,
        group,
        pieces,
        explode=UP,
        note="Nominal display envelope only. Check the actual part before fitting.",
    ):
        mesh = paint(pieces)
        bounds = mesh.bounds.copy()
        mesh.apply_transform(VIEW_FROM_ROBOT)
        scene.add_geometry(mesh, node_name=name, geom_name=name)
        meta[name] = dict(
            label=label,
            bom=bom,
            group=group,
            explode=explode,
            approx=note,
            bb=bounds.round(4).tolist(),
            c=bounds.mean(axis=0).round(4).tolist(),
            provenance="tools/guide_hardware.py",
            product="",
        )

    x, y, z = pi.PI_X0, P.PI_STACK_Y, pi.PI_SEAT
    for key, label, bom, width, y0, lo, hi, colour in [
        ("pi5", "Raspberry Pi 5", "Raspberry Pi 5", 85, -78, z, pi.SERVO_TOP - pi.KIT_GAP - 1.6, "#287852"),
        (
            "hat",
            "Bus Servo Driver HAT (A)",
            "Waveshare Bus Servo Driver",
            65,
            -78,
            pi.SERVO_TOP - 1.6,
            pi.SERVO_TOP,
            "#365187",
        ),
        (
            "ddsm_hat",
            "DDSM HAT (A), components down",
            "Waveshare DDSM Driver",
            85,
            -79,
            pi.DDSM_FACE,
            pi.DDSM_FACE + 1.6,
            "#284e72",
        ),
    ]:
        end = -21 if key == "hat" else -22
        pieces = [(box(x, x + width, y0 + y, end + y, lo, hi), colour)]
        if key == "ddsm_hat":
            # Bound the unmated P2 above the inverted board, not just the PCB.
            # validate_ddsm_hat measures clearance against the populated STEP.
            pieces.append((box(x+6.944, x+58.244, -77.853+y, -71.253+y, hi, hi+5.2), DARK))
        add(
            "hw_" + key,
            label,
            bom,
            "pi",
            pieces,
            note="Board and unmated P2 envelope. Measure the nominal 1.024 mm camera gap before assembly."
            if key == "ddsm_hat" else "Board outline only. Both drivers use USB. Leave both GPIO headers unmated and check clearance.",
        )
    add(
        "hw_cooler",
        "Active Cooler",
        "Active Cooler",
        "pi",
        [(box(x + 20, x + 66, -70 + y, -28 + y, z + 1.4, z + 14.5), DARK)],
    )
    stack = hardware()
    for key, label, code, colour in [
        ("pi_screw", "Pi screws from below", "F-M25x6", METAL),
        ("brass_lower", "Female–female posts", "F-PI-POST", BRASS),
        ("brass_upper", "Male–female posts", "F-HAT-POST", BRASS),
        ("washer", "0.2 mm insulating shims", "F-SHIM", "#eee8d8"),
        ("stack_screw", "Upper M2.5 screws", "F-M25x6", METAL),
        ("tower_screw", "Tower tie · K30 × 8", "F-K30", METAL),
    ]:
        add(
            "hw_" + key,
            label,
            code,
            "pi",
            [(s, colour) for n, s in stack.items() if n.startswith(key)],
            DOWN if key == "pi_screw" else UP,
        )
    ports = lead_allocations()
    for key, label, bom, names in [
        ("lead_usb_hat", "HAT USB ends", "Short USB-A", ["servo Type_C1", "DDSM ESP32 Type_C2"]),
        ("lead_ddsm", "Wheel ports P3/P4", "Waveshare DDSM210", ["DDSM P3 TTL", "DDSM P4 TTL"]),
        ("hw_xt60_ddsm", "Y branch to DDSM", "XT60 parallel Y", ["DDSM XT60"]),
        ("hw_xt60_hat", "Y branch to servo HAT", "XT60 parallel Y", ["servo XT60"]),
        ("lead_servo_arm", "H2 → arm", "Feetech STS3215", ["servo H2 arm"]),
        ("hw_usb_plugs", "Pi USB-A plugs", "Short USB-A", [k for k in ports if k.startswith("Pi USB")]),
    ]:
        add(
            key,
            label,
            bom,
            "leads",
            [(s, BRASS if "xt60" in key else DARK) for n in names for s in ports[n]],
            note="Connector and first bend only. Measure plug bodies, slack and strain relief.",
        )
    add(
        "hw_pack",
        "Inert 100 × 21 × 46 mm pack gauge",
        "3S drone LiPo",
        "battery",
        [(bay.pack(), "#385879")],
        REAR,
    )
    add(
        "hw_keeper",
        "Soft retrieval ribbon",
        "20 mm soft keeper tape",
        "battery",
        [(bay.keeper(), DARK)],
        REAR,
    )
    add(
        "hw_xt60_pack",
        "Main XT60 above capped balance plug",
        "MINI inline fuse holder",
        "bay",
        [(bay.input_connector(), BRASS), (bay.balance_connector(), "#e4e1d9")],
        REAR,
    )
    add(
        "hw_fuse",
        "F1 · MINI holder (provisional location)",
        "MINI inline fuse holder",
        "bay",
        [(box(*FUSE_BOUNDS), DARK)],
    )
    for key, label, bom, colour, r, points in LEADS:
        pieces = []
        for dz, c in [(-r, DARK), (r, "#c0392b")] if colour == "pair" else [(0, "#c0392b")]:
            pts = np.asarray(points) + [0, 0, dz]
            pieces.extend((cylinder(r, a, b), c) for a, b in zip(pts, pts[1:]))
        add(
            key,
            label,
            bom,
            "leads",
            pieces,
            note="Illustrative path only. Check slack and withdrawal with an inert gauge.",
        )
    add(
        "hw_button",
        "S1 · DPST rocker",
        "Round DPST rocker",
        "controls",
        [(shape, "#%02x%02x%02x" % tuple(c[:3])) for shape, c in visual().values()],
        REAR,
    )
    for side, sign in [("left", -1), ("right", 1)]:

        def hub(cx, r, length):
            return cylinder(
                r, (sign * cx - length / 2, P.AXLE_Y, P.AXLE_Z), (sign * cx + length / 2, P.AXLE_Y, P.AXLE_Z)
            )

        add(
            "hw_wheel_" + side,
            "DDSM210 · " + side,
            "Waveshare DDSM210",
            "wheels",
            [
                (hub(WHEEL_CENTER_X, P.WHEEL_R, 20), DARK),
                (hub(WHEEL_CENTER_X, 22, 21), "#747c82"),
                (hub(55, 12.5, 4), "#575f68"),
            ],
            [45 * sign, 0, 0],
        )
        add(
            "hw_hub_screws_" + side,
            "Hub · three KA2.5 × 12 · " + side,
            "F-HUB",
            "wheels",
            [(handed(hub_screw(y, z), side), METAL) for y, z in MOUNT_YZ],
            [-27 * sign, 0, 0],
        )
    add(
        "hw_bolts_wheel",
        "Wheel feet · M3 × 12 and DIN 985 locknuts",
        "F-M3x12",
        "wheels",
        [(s, c) for pair in wheel_joints() for s, c in zip(pair, (METAL, BRASS))],
        DOWN,
    )
    for key, model, y, top, height, radius, seat in [
        ("support", "2692", P.CASTER_Y, P.CASTER_MOUNT_Z, P.CASTER_H, 12.7, 17),
        ("antitip", "955", P.ANTITIP_Y, P.ANTITIP_MOUNT_Z, P.ANTITIP_H, 9.525, 11.45),
    ]:
        ball = trimesh.creation.icosphere(subdivisions=3, radius=radius).apply_translation(
            [0, y, top - height + radius]
        )
        add(
            "hw_caster_" + key,
            "Caster #" + model + " · " + key,
            "Caster #" + model,
            "casters",
            [(ball, METAL), (cylinder(seat, (0, y, top - height / 2), (0, y, top)), DARK)],
            DOWN,
        )
    add(
        "hw_bolts_caster",
        "#2692 · three K30 × 8",
        "F-K30",
        "casters",
        [(s, METAL) for s in caster_screws()],
        DOWN,
    )
    add(
        "hw_caster_seats",
        "#2692 · trial metal cone seats",
        "F-SEAT",
        "casters",
        [(s, BRASS) for s in caster_seats()],
        DOWN,
    )
    camera = [(camera_envelope(), DARK)]
    # Surface details only. The housing frame is not an optical calibration.
    for x in (-31, -8, 10, 31):
        for radius, depth, colour in [(5, 0.1, "#516a84"), (4, 0.2, "#0d1827"), (2.6, 0.3, "#1d425e")]:
            a, b = [tuple((ref.CAMT @ [x, 0, z, 1])[:3]) for z in (0, depth)]
            camera.append((cylinder(radius, a, b), colour))
    add(
        "hw_gemini",
        "Orbbec Gemini 335",
        "Orbbec Gemini",
        "camera",
        camera,
        [0, -50, 0],
        "Housing envelope with illustrative optics. Check actual USB elbow and lens clearance.",
    )
    add(
        "hw_camera_screws",
        "Gemini · two M3 × 6",
        "F-M3x6",
        "camera",
        [(camera_screw(x), BRASS) for x in CAMERA_HOLE_X],
        [0, 40, 0],
    )

    receipt = selected()["assembly"] / "receipt.json"
    poses = link_poses(read_catalogue(), json.loads(receipt.read_text())["pose"])
    for i, link in enumerate(("shoulder", "upper_arm", "lower_arm", "wrist", "gripper"), 1):
        frame = link + "_link"
        if link == "gripper":
            # NormaCore assembly motor envelope in the indexed wrist frame.
            servo = box(-12.25,12.25,-10,35,-43.95,-7.65).apply_transform(poses[frame])
            add("hw_arm_servo_gripper", "ST3215 · ID 5 · ElRobot", "Feetech STS3215", "arm", [(servo, DARK)])
            continue
        origin, file = next((o, f) for o, f in ref.U.links[frame] if "sts3215" in f)
        # Use only bounds in the motor's local frame, not the vendor triangles.
        lo, hi = trimesh.load(ROOT / "cad/vendor/so101" / file, force="mesh").bounds * 1000
        servo = (
            trimesh.creation.box(hi - lo)
            .apply_translation((hi + lo) / 2)
            .apply_transform(poses[frame] @ origin)
        )
        add("hw_arm_servo_" + link, f"STS3215 · ID {i} · {link}", "Feetech STS3215", "arm", [(servo, DARK)])
    inputs = [
        "tools/" + name + ".py"
        for name in (
            "guide_hardware",
            "cad_ddsm_hat",
            "cad_fixings",
            "cad_hat_mount",
            "cad_gemini",
            "cad_wheels",
            "cad_custom",
            "cad_hatch",
            "cad_pi5",
            "params",
            "datums",
            "panel_envelopes",
        )
    ]
    inputs += [
        "cad/current-consumers.json",
        "cad/generated/current-model/catalogue.json",
        str(receipt.relative_to(ROOT)),
    ]
    OUT.mkdir(parents=True, exist_ok=True)
    glb = OUT / "hardware.glb"
    tmp = OUT / "hardware.glb.tmp"
    tmp.write_bytes(scene.export(file_type="glb"))
    os.replace(tmp, glb)
    record = dict(
        by="tools/guide_hardware.py",
        glb=str(glb.relative_to(ROOT)),
        glb_sha256=sha(glb),
        inputs_sha256={p: sha(ROOT / p) for p in inputs},
        note=__doc__.strip(),
        parts=meta,
    )
    (OUT / "hardware.json").write_text(json.dumps(record, indent=1) + "\n")
    print(f"{len(meta)} purchased parts and leads, {glb.stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
