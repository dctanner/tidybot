from pathlib import Path
import json, sys
HERE = Path(__file__).resolve().parent
ROOT = next((p for p in HERE.parents
             if (p / 'tools/textcad_catalog.py').is_file()
             and (p / 'requirements-texttocad.lock').is_file()), None)
if ROOT is None:
    raise ValueError('Native model document must live inside its repository checkout')
sys.path.insert(0, str(ROOT / 'tools'))
from cad import model
from textcad_catalog import read_catalogue, verify_hashes
from textcad_native import part_shape, assembly_shape

def configured_part(name):
    request = json.loads((HERE / 'request.json').read_text())
    verify_hashes(request['inputs_sha256'])
    catalogue = read_catalogue()
    part = next(p for p in catalogue['parts'] if p['id'] == name)
    return part_shape(part, catalogue, request['frame'], request['pose'],
                      allow_unverified_reference=request['allow_unverified_reference'])

@model
def part_chassis():
    return configured_part('chassis')

@model
def part_caster_mount():
    return configured_part('caster_mount')

@model
def part_battery_deck():
    return configured_part('battery_deck')

@model
def part_electronics_deck():
    return configured_part('electronics_deck')

@model
def part_battery_stop():
    return configured_part('battery_stop')

@model
def part_pcb_clip_rear_left():
    return configured_part('pcb_clip_rear_left')

@model
def part_pcb_clip_front_left():
    return configured_part('pcb_clip_front_left')

@model
def part_pcb_clip_rear_right():
    return configured_part('pcb_clip_rear_right')

@model
def part_pcb_clip_front_right():
    return configured_part('pcb_clip_front_right')

@model
def part_wheel_mount_left():
    return configured_part('wheel_mount_left')

@model
def part_wheel_mount_right():
    return configured_part('wheel_mount_right')

@model
def part_body_shell():
    return configured_part('body_shell')

@model
def part_body_front_panel():
    return configured_part('body_front_panel')

@model
def part_battery_hatch():
    return configured_part('battery_hatch')

@model
def part_wrist_camera_mount():
    return configured_part('wrist_camera_mount')

@model
def part_Motor_holder_SO101_Wrist():
    return configured_part('Motor_holder_SO101_Wrist')

@model
def part_Upper_arm_SO101():
    return configured_part('Upper_arm_SO101')

@model
def part_Under_arm_SO101():
    return configured_part('Under_arm_SO101')

@model
def part_Wrist_Roll_Pitch_SO101():
    return configured_part('Wrist_Roll_Pitch_SO101')

@model
def part_Wrist_Roll_Follower_SO101():
    return configured_part('Wrist_Roll_Follower_SO101')

@model
def part_Moving_Jaw_SO101():
    return configured_part('Moving_Jaw_SO101')

@model
def current_assembly():
    request = json.loads((HERE / 'request.json').read_text())
    verify_hashes(request['inputs_sha256'])
    return assembly_shape(read_catalogue(), request['parts'], request['pose'],
                          allow_unverified_reference=request['allow_unverified_reference'])

if __name__ == '__main__':
    model.export(part_chassis(), HERE / 'chassis.glb', tolerance=0.02, angle=5)
    model.export(part_caster_mount(), HERE / 'caster_mount.glb', tolerance=0.02, angle=5)
    model.export(part_battery_deck(), HERE / 'battery_deck.glb', tolerance=0.02, angle=5)
    model.export(part_electronics_deck(), HERE / 'electronics_deck.glb', tolerance=0.02, angle=5)
    model.export(part_battery_stop(), HERE / 'battery_stop.glb', tolerance=0.02, angle=5)
    model.export(part_pcb_clip_rear_left(), HERE / 'pcb_clip_rear_left.glb', tolerance=0.02, angle=5)
    model.export(part_pcb_clip_front_left(), HERE / 'pcb_clip_front_left.glb', tolerance=0.02, angle=5)
    model.export(part_pcb_clip_rear_right(), HERE / 'pcb_clip_rear_right.glb', tolerance=0.02, angle=5)
    model.export(part_pcb_clip_front_right(), HERE / 'pcb_clip_front_right.glb', tolerance=0.02, angle=5)
    model.export(part_wheel_mount_left(), HERE / 'wheel_mount_left.glb', tolerance=0.02, angle=5)
    model.export(part_wheel_mount_right(), HERE / 'wheel_mount_right.glb', tolerance=0.02, angle=5)
    model.export(part_body_shell(), HERE / 'body_shell.glb', tolerance=0.02, angle=5)
    model.export(part_body_front_panel(), HERE / 'body_front_panel.glb', tolerance=0.02, angle=5)
    model.export(part_battery_hatch(), HERE / 'battery_hatch.glb', tolerance=0.02, angle=5)
    model.export(part_wrist_camera_mount(), HERE / 'wrist_camera_mount.glb', tolerance=0.02, angle=5)
    model.export(part_Motor_holder_SO101_Wrist(), HERE / 'Motor_holder_SO101_Wrist.glb', tolerance=0.02, angle=5)
    model.export(part_Upper_arm_SO101(), HERE / 'Upper_arm_SO101.glb', tolerance=0.02, angle=5)
    model.export(part_Under_arm_SO101(), HERE / 'Under_arm_SO101.glb', tolerance=0.02, angle=5)
    model.export(part_Wrist_Roll_Pitch_SO101(), HERE / 'Wrist_Roll_Pitch_SO101.glb', tolerance=0.02, angle=5)
    model.export(part_Wrist_Roll_Follower_SO101(), HERE / 'Wrist_Roll_Follower_SO101.glb', tolerance=0.02, angle=5)
    model.export(part_Moving_Jaw_SO101(), HERE / 'Moving_Jaw_SO101.glb', tolerance=0.02, angle=5)
    model.export(current_assembly(), HERE / 'assembly.glb', tolerance=0.02, angle=5)
