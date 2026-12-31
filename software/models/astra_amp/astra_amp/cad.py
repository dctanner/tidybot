"""Import the checked-in robot mechanism, without modifying printable geometry."""

import json
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
from xml.etree import ElementTree as ET

import mujoco as mj
import numpy as np

from . import model
from .kinematics import LIMITS


@lru_cache(maxsize=1)
def export_dir():
    """Follow the hardware release selector only when CAD is requested."""
    hardware = Path(__file__).resolve().parents[4] / "hardware"
    release = json.loads((hardware / "cad/current-consumers.json").read_text())
    exports = hardware / "cad/generated/current-model/exports"
    selected = hardware / release["mechanism"]
    if (
        selected.parent != exports
        or selected.resolve() != selected
        or not selected.name.endswith("-mechanism")
    ):
        raise ValueError("invalid mechanism export")
    return selected


# CAD +X left, -Y forward. Translate the origin to the floor under the
# shoulder, laterally centered on the wrist-roll axis, matching kinematics.py.
ROTATION = np.array([2**-0.5, 0.0, 0.0, 2**-0.5])
ORIGIN = np.array([0.004, 0.0013404592, 0.002])
MASSES = {
    "Upper_arm_SO101": 0.14,
    "Under_arm_SO101": 0.088,
    "Motor_holder_SO101_Wrist": 0.032,
    "Wrist_Roll_Pitch_SO101": 0.06,
    "Wrist_Roll_Follower_SO101": 0.111,
    "Moving_Jaw_SO101": 0.027,
}
JAW = {"Wrist_Roll_Follower_SO101": "fixed", "Moving_Jaw_SO101": "moving"}


def numbers(a):
    return " ".join(f"{v:.11g}" for v in np.ravel(a))


def matrix(quat):
    out = np.empty(9)
    mj.mju_quat2Mat(out, quat / np.linalg.norm(quat))
    return out.reshape(3, 3)


def transform(element):
    return np.fromstring(element.get("pos", "0 0 0"), sep=" "), matrix(
        np.fromstring(element.get("quat", "1 0 0 0"), sep=" ")
    )


@lru_cache(maxsize=1)
def source():
    description = (export_dir() / "mechanism.xml").read_bytes()
    root = ET.fromstring(description)
    meshes = {}
    for mesh in root.findall("asset/mesh"):
        if mesh.get("name") in MASSES:
            name = mesh.get("file")
            if Path(name).name != name:
                raise ValueError("invalid CAD path")
            meshes[name] = (export_dir() / "assets" / name).read_bytes()
    if len(meshes) != len(MASSES):
        raise ValueError("missing CAD arm meshes")
    return description, meshes


def fingerprint():
    description, meshes = source()
    h = sha256(description)
    for name in sorted(meshes):
        h.update(meshes[name])
    return h.hexdigest()


def jaw_hulls(body, geom, assets, stl, which):
    # A single convex hull would fill the open hand. Split the original STL
    # vertices along the tool axis into palm, link and distal contact patches.
    # No box pads, glue, or auxiliary lifting forces on this model.
    dtype = np.dtype([("normal", "<3f4"), ("vertex", "<9f4"), ("attribute", "<u2")])
    points = np.frombuffer(stl, dtype=dtype, offset=84)["vertex"].reshape(-1, 3)
    pos, rotation = transform(geom)
    vertices = np.unique(points, axis=0) @ rotation.T + pos
    # Zero-pose tool direction is local -Z on the follower, +Y on the jaw.
    if which == "fixed":
        axial = 0.0611 - vertices[:, 2]
    else:
        axial = 0.0845 + vertices[:, 1]
    if not 0.164 < axial.max() < 0.168:
        raise ValueError("unexpected CAD fingertip")
    for suffix, low, high in [("palm", 0, 0.106), ("link", 0.102, 0.143), ("pad", 0.139, 0.18)]:
        patch = vertices[(axial >= low) & (axial <= high)]
        name = f"{which}_{suffix}"
        ET.SubElement(assets, "mesh", name=name, vertex=numbers(patch), inertia="convex")
        g = ET.SubElement(body, "geom", name=name, type="mesh", mesh=name, group="3", mass="0")
        if suffix == "pad":
            g.set("class", "pad")


@lru_cache(maxsize=1)
def imported_arm():
    description, meshes = source()
    src = ET.fromstring(description)
    assets = ET.Element("asset")
    arm = src.find("worldbody/body/body[@name='upper_arm']")
    quat = np.empty(4)
    mj.mju_mulQuat(quat, ROTATION, np.fromstring(arm.get("quat"), sep=" "))
    arm.set("quat", numbers(quat))
    arm.set("pos", numbers(ORIGIN + matrix(ROTATION) @ transform(arm)[0]))
    for i, (j, name, limits) in enumerate(zip(arm.iter("joint"), model.NAMES, LIMITS, strict=True)):
        if (
            j.get("type") != "hinge"
            or j.get("name") != name
            or not np.allclose(np.fromstring(j.get("range"), sep=" "), limits)
        ):
            raise ValueError("CAD joint order or limits changed")
        j.set("armature", str((0.005, 0.003, 0.002, 0.001, 0.00025)[i]))
    for body in arm.iter("body"):
        for g in list(body.findall("geom")):
            part = g.get("mesh")
            if g.get("class") == "visual":
                asset = src.find(f"asset/mesh[@name='{part}']")
                asset.set("inertia", "convex")
                assets.append(asset)
                del g.attrib["class"]
                g.attrib.update(mass=str(MASSES[part]), contype="0", conaffinity="0")
            elif part in JAW:
                body.remove(g)
                file = src.find(f"asset/mesh[@name='{part}']").get("file")
                jaw_hulls(body, g, assets, meshes[file], JAW[part])
            else:
                del g.attrib["class"]
                g.attrib.update(group="3", mass="0")
    # Hand-eye transform is specified in the tool frame at the flex joint.
    hand = arm.find(".//body[@name='gripper']")
    p, R = transform(hand)
    wrist = arm.find(".//body[@name='wrist']")
    _, upper = transform(arm)
    _, lower = transform(arm.find("body"))
    _, flex = transform(wrist)
    parent = upper @ lower @ flex
    hand_R = parent @ R
    cam = ET.fromstring(model.camera("wrist"))
    # The flex joint origin is 18.1 mm right of the roll axis; the
    # calibration origin already uses the latter as lateral zero.
    offset = parent @ p
    offset[1] = 0
    cam.set("pos", numbers(hand_R.T @ (np.array(model.WRIST) - offset)))
    axes = np.fromstring(cam.get("xyaxes"), sep=" ").reshape(2, 3)
    cam.set("xyaxes", numbers(axes @ hand_R))
    hand.append(cam)
    return ET.tostring(assets), ET.tostring(arm)


def assemble(base):
    assets, arm = imported_arm()
    root = ET.fromstring(base)
    root.set("model", "tidybot-cad-" + fingerprint()[:16])
    root.append(ET.fromstring(assets))
    mount = root.find("worldbody/body[@name='mount']")
    proxy = mount.find("body[@name='upper']")
    index = list(mount).index(proxy)
    mount.remove(proxy)
    mount.insert(index, ET.fromstring(arm))
    return ET.tostring(root, encoding="unicode")


@lru_cache(maxsize=1)
def base_assets():
    src = ET.fromstring(source()[0])
    files = {}
    for asset in src.findall("asset/mesh"):
        if asset.get("name") not in MASSES:
            filename = asset.get("file")
            if Path(filename).name != filename:
                raise ValueError("invalid body mesh path")
            files[filename] = (export_dir() / "assets" / filename).read_bytes()
    return files


def chassis(description, visual=True):
    """Use the actual panel openings and wheel meshes in both sensor views.

    Preserve the differential velocity actuators, ground contacts and nominal
    mass budget. A hull of the entire shell would fill the arm cutout.
    """
    root = ET.fromstring(description)
    # The virtual bench eye sits inside this shell. Clip only the first
    # 33 mm, just beyond its front panel, for the simulated view.
    root.find("visual/map").set("znear", ".033")
    src = ET.fromstring(source()[0])
    model_assets = root.find("asset")
    mount = root.find("worldbody/body[@name='mount']")
    for asset in src.findall("asset/mesh"):
        if visual and asset.get("name") not in MASSES:
            asset.set("inertia", "convex")
            model_assets.append(asset)

    def attach(parent, element, origin, basis):
        pos, R = transform(element)
        quat = np.empty(4)
        mj.mju_mat2Quat(quat, (basis @ R).ravel())
        del element.attrib["class"]
        element.attrib.update(
            mass="0",
            contype="0",
            conaffinity="0",
            pos=numbers(origin + basis @ pos),
            quat=numbers(quat),
        )
        parent.append(element)

    base = src.find("worldbody/body")
    if visual:
        for g in base.findall("geom[@class='visual']"):
            attach(mount, g, ORIGIN, matrix(ROTATION))
    for g in mount.findall("geom"):
        if g.get("name") in ("battery", "shell"):
            g.set("group", "3")
    # Conservative solid envelope at the nose and the level roof.
    ET.SubElement(
        mount,
        "geom",
        name="nose_guard",
        pos=".077 0 .062",
        size=".011 .084 .041",
        mass="0",
        group="3",
    )
    ET.SubElement(
        mount,
        "geom",
        name="roof_guard",
        pos=".004 0 .114",
        size=".084 .084 .0105",
        mass="0",
        group="3",
    )
    # Native part names predate -Y forward; native +X is now the left side.
    for side, native_side in (("left", "right"), ("right", "left")):
        wheel = mount.find(f"body[@name='{side}']")
        wheel.find("geom").attrib.update(group="3", size=f"{model.RADIUS} .01058")
        if not visual:
            continue
        native = base.find(f"body[@name='wheel_{native_side}']")
        pos, R = transform(native)
        offset = ORIGIN + matrix(ROTATION) @ pos - transform(wheel)[0]
        if np.linalg.norm(offset) > 0.00001:
            raise ValueError("axle datum mismatch")
        attach(wheel, native.find("geom[@class='visual']"), offset, matrix(ROTATION) @ R)
    h = sha256()
    if visual:
        for data in sorted(base_assets().items()):
            h.update(data[1])
    root.set("model", root.get("model") + "-" + h.hexdigest()[:16])
    return ET.tostring(root, encoding="unicode")


def build(profile, fixtures="", friction=1.4, geometry="proxy", *, planning=False):
    description = model.xml(profile, fixtures, friction)
    if geometry == "proxy":
        return description, mj.MjModel.from_xml_string(description)
    if geometry not in ("cad", "full"):
        raise ValueError("unknown geometry")
    description = assemble(description)
    if geometry == "full":
        if profile != "mobile":
            raise ValueError("full chassis requires mobile profile")
        description = chassis(description, visual=not planning)
        if planning:
            # Keep every collision geom and its transform; compiling the
            # render-only shell STLs here can expire a good observation.
            return description, mj.MjModel.from_xml_string(description, assets=source()[1])
        return description, mj.MjModel.from_xml_string(
            description, assets={**source()[1], **base_assets()}
        )
    return description, mj.MjModel.from_xml_string(description, assets=source()[1])
