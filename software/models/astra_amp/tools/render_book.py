"""Render the two Studio placement illustrations from public display meshes (Blender 4.5).

From software/models/astra_amp, with pdftoppm available:
blender -b -P tools/render_book.py -- ../../roam/tidybot-studio
No hardware outputs, controller commands or scene files are created.
"""

import json
import math
import subprocess
import sys
import tempfile
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

BASE = Path(__file__).resolve().parents[1]
HW = BASE.parents[2] / "hardware"
sys.path.insert(0, str(HW / "tools"))
from textcad_catalog import FRAMES, link_poses

OUT = Path(sys.argv[sys.argv.index("--") + 1]).resolve()
OUT.mkdir(exist_ok=True)
assembly = HW / json.loads((HW / "cad/current-consumers.json").read_text())["assembly"]
frames = json.loads(FRAMES.read_text())
original = link_poses(
    {"frames": frames}, json.loads((assembly / "receipt.json").read_text())["pose"]
)
reference = link_poses(
    {"frames": frames}, {"shoulder_lift": -0.18, "elbow_flex": 0.18, "gripper": 1.75}
)


# Move the display assembly to the L reference, never the physical robot.
def robot():
    for source in (assembly / "assembly.glb", HW / "cad/generated/hardware/hardware.glb"):
        bpy.ops.import_scene.gltf(filepath=str(source))
    for obj in list(bpy.context.scene.objects):
        if obj.type != "MESH":
            continue
        link = frames["parts"].get(obj.name, {}).get("link", "robot")
        if obj.name.startswith("hw_arm_servo_"):
            link = obj.name.removeprefix("hw_arm_servo_") + "_link"
        delta = Matrix(reference[link]) @ Matrix(original[link]).inverted()
        delta.translation *= 0.001
        obj.matrix_world = delta @ obj.matrix_world
        # GLB materials use guide colours; brighten the dark wheel detail slightly.
        if obj.name.startswith("hw_wheel_"):
            obj.data.materials.clear()
            obj.data.materials.append(material("rubber", (0.028, 0.037, 0.046)))


def material(name, color):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bs = m.node_tree.nodes.get("Principled BSDF")
    bs.inputs["Base Color"].default_value = (*color, 1)
    bs.inputs["Roughness"].default_value = 0.76
    return m


def cube(center, size, mat, bevel=0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=center)
    obj = bpy.context.object
    obj.dimensions = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bevel:
        b = obj.modifiers.new("Soft edge", "BEVEL")
        b.width = bevel
        b.segments = 5
    obj.data.materials.append(mat)
    return obj


def sheet(center, turn):
    # Actual PDF at full A4 size. Two halves share the vertical centre fold.
    m = material("A4", (1, 1, 1))
    nodes = m.node_tree.nodes
    tex = nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(str(page))
    m.node_tree.links.new(tex.outputs["Color"], nodes.get("Principled BSDF").inputs["Base Color"])
    mesh = bpy.data.meshes.new("Uncut A4")
    d = 0.1485 / math.sqrt(2)
    mesh.from_pydata(
        [(x, y, z) for z in (0, 0.210) for x, y in [(d, d), (0, 0), (-d, d)]],
        [],
        [(0, 1, 4, 3), (1, 2, 5, 4)],
    )
    uv = mesh.uv_layers.new()
    for loop in mesh.loops:
        uv.data[loop.index].uv = (loop.vertex_index % 3 / 2, loop.vertex_index // 3)
    obj = bpy.data.objects.new("One fold", mesh)
    bpy.context.collection.objects.link(obj)
    obj.location = center
    obj.rotation_euler[2] = turn
    obj.data.materials.append(m)


def point(obj, destination):
    obj.rotation_euler = (Vector(destination) - obj.location).to_track_quat("-Z", "Y").to_euler()


def render(retry):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    robot()
    ground = frames["ground_z_mm"] / 1000
    cube((0, 0, ground - 0.01), (20, 20, 0.02), material("slate", (0.041, 0.079, 0.112)))
    y = 0.004 - 0.600
    if retry:
        cube(
            (0.195, y + 0.075, ground + 0.075),
            (0.236, 0.184, 0.15),
            material("support", (0.15, 0.27, 0.32)),
            0.005,
        )
    sheet(
        (0.15 if retry else 0, y, ground + (0.15 if retry else 0)), math.radians(30) if retry else 0
    )
    scene.world = bpy.data.worlds.new("Studio")
    scene.world.color = (0.35, 0.41, 0.49)
    for pos, power, radius in [
        ((-0.45, 0.2, 1.15), 16, 0.62),
        ((0.48, -0.6, 0.75), 13, 0.52),
        ((0.04, 0.65, 0.49), 5, 0.42),
    ]:
        bpy.ops.object.light_add(type="AREA", location=pos)
        light = bpy.context.object
        light.data.energy = power
        light.data.shape = "DISK"
        light.data.size = radius
        point(light, (0, -0.28, 0.10))
    target = Vector((0.060, -0.250, 0.145) if retry else (0, -0.257, 0.083))
    bpy.ops.object.camera_add(
        location=target + (Vector((-1.34, 0.63, 0.83)) if retry else Vector((-0.72, 0.79, 0.73)))
    )
    scene.camera = bpy.context.object
    point(scene.camera, target)
    scene.camera.data.lens = 75 if retry else 55
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 32
    scene.cycles.use_denoising = True
    scene.render.resolution_x = 1360
    scene.render.resolution_y = 1080
    scene.render.resolution_percentage = 100
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.render.image_settings.file_format = "WEBP"
    scene.render.image_settings.quality = 94
    scene.render.filepath = str(OUT / ("book-raised.webp" if retry else "book-front.webp"))
    bpy.ops.render.render(write_still=True)


with tempfile.TemporaryDirectory() as tmp:
    page = Path(tmp) / "page.png"
    subprocess.run(
        [
            "pdftoppm",
            "-singlefile",
            "-scale-to",
            "2970",
            "-png",
            str(BASE / "calibration/TidyBot-book-A4.pdf"),
            str(page.with_suffix("")),
        ],
        check=True,
    )
    for retry in (False, True):
        render(retry)
