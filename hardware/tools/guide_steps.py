"""Build-guide steps: which document section each step shows and which parts it highlights.

Each heading is quoted exactly from its document; the text itself is rendered by guide_data.
"""
from textcad_catalog import OPTIONAL
ARM = ['Upper_arm_SO101', 'Under_arm_SO101',
       'Motor_holder_SO101_Wrist', 'Wrist_Roll_Pitch_SO101', 'Wrist_Roll_Follower_SO101', 'Moving_Jaw_SO101']
MOUNTS = ['wheel_mount_left', 'wheel_mount_right']
HUBS = ['hw_wheel_left', 'hw_wheel_right']
HUB_SCREWS = ['hw_hub_screws_left', 'hw_hub_screws_right']
WHEELS = HUBS + HUB_SCREWS + ['hw_bolts_wheel']
FRONT = ['body_front_panel', 'gemini_bracket_left', 'gemini_bracket_right']
ASSEMBLY = 'docs/ASSEMBLY.md'
WRIST_DOC = 'docs/WRIST_CAMERA.md'
# Purchased parts and leads drawn by tools/guide_hardware.py (ids in cad/generated/hardware/hardware.json)
PI_BASE = ['hw_pi5', 'hw_cooler', 'hw_pi_fixings', 'hw_hat']
HAT_TOP = ['hw_hat_supports','hw_ddsm_hat','hw_hat_top']
PI = PI_BASE + HAT_TOP
CONTROLS = ['hw_button']
BATTERY = ['caster_mount','battery_deck','battery_hatch','hw_pack','hw_keeper']
BAY = ['hw_fuse','hw_xt60_pack']
POWER_LEADS = ['lead_pack','lead_pack_pos','hw_xt60_hat','hw_xt60_ddsm']
SERVO_LEADS = ['lead_servo_arm', 'lead_ddsm']
USB = ['hw_usb_plugs', 'lead_usb_hat', 'lead_usb_wrist']
BOARDS = ['hw_hat', 'hw_ddsm_hat']
HARNESS = ['hw_pack'] + BAY + CONTROLS + POWER_LEADS + BOARDS
ARM_SERVOS = ['hw_arm_servo_' + j for j in ('shoulder', 'upper_arm', 'lower_arm', 'wrist', 'gripper')]
CHASSIS = (['chassis', 'hw_caster_rear', 'hw_caster_front', 'hw_bolts_caster'] + MOUNTS + WHEELS
           + CONTROLS + BATTERY + BAY)
# title, source, exact heading, parts shown, display mode. 'add' accumulates parts into the robot; 'bench' animates parts
# in their robot positions without the printed body; 'preview' highlights; 'final' shows everything placed.
STEPS = [
    ('Print the custom parts', 'PRINTING.md', 'Custom parts', [], 'custom'),
    ('Print the official SO-101 arm parts', 'PRINTING.md', 'Official SO-101 parts', ARM, 'preview'),
    ('Print the compact wrist camera mount', WRIST_DOC, 'Printing the mount', [OPTIONAL], 'reference'),
    ('Check the parts and dry-fit, unpowered', ASSEMBLY, '1. Check the parts and dry-fit, unpowered', ['electronics_deck'] + PI + CONTROLS, 'bench'),
    ('Build the solder-free XT60 harness, power disconnected', ASSEMBLY, '2. Build the power harness, all sources disconnected', HARNESS + SERVO_LEADS, 'bench'),
    ('Qualify power before connecting anything', ASSEMBLY, '3. Qualify power before connecting anything', HARNESS, 'preview'),
    ('Software, USB identities and single-servo setup', ASSEMBLY, '4. Software, USB identities and single-servo setup', PI + ['hw_usb_plugs', 'lead_usb_hat', 'hw_wheel_right'], 'preview'),
    ('Mechanical assembly: before you start', ASSEMBLY, '5. Mechanical assembly', ['chassis'], 'preview'),
    ('Chassis, hub motors and casters', ASSEMBLY, 'Chassis, drive and wheels', CHASSIS, 'add'),
    ('Keyed wheel mounts and pigtails', 'docs/WHEEL_LINERS.md', 'Assembly', MOUNTS + WHEELS, 'preview'),
    ('Deck and shoulder', ASSEMBLY, 'Deck and shoulder', ['electronics_deck','hw_bolts_deck'] + PI, 'add'),
    ('Round ON/OFF rocker and push-fit hatch hinge', 'docs/REAR_CONTROLS.md', 'Assembly', ['body_shell','electronics_deck','hw_bolts_deck'] + CONTROLS + BATTERY, 'preview'),
    ('Fit the electronics and route the leads', 'docs/ELECTRONICS.md', 'Harness', POWER_LEADS + SERVO_LEADS + USB, 'add'),
    ('Gemini arms onto the front panel', 'docs/GEMINI_MOUNT.md', 'Assembly', FRONT + ['hw_gemini'], 'preview'),
    ('Hook the front panel, then lower the shell', ASSEMBLY, 'Front panel and shell', ['body_shell'] + FRONT + ['hw_gemini', 'lead_usb_gemini'], 'add'),
    ('Official arm', ASSEMBLY, 'Arm', ARM + ARM_SERVOS, 'add'),
    ('Fit the Waveshare IMX335-B to the wrist mount', WRIST_DOC, 'Fitting the camera', [OPTIONAL], 'reference'),
    ('Tests before closing or operating', ASSEMBLY, '6. Tests before closing or operating', [], 'final'),
]
# Sub-steps: each quotes one table row (by its first cell) or one bullet (by its opening words) of the step's
# document section, and shows only the listed parts, with the step's printed parts ghosted. An optional third
# value is the camera azimuth (200 from behind, 320 from the front left; default the step's).
SUBSTEPS = {
 5:[('**Input and fuse:**',['hw_pack','lead_pack','hw_xt60_pack','lead_pack_pos','hw_fuse'],200),
    ('**Power switch:**',CONTROLS,325),  # show all four tabs from inside
    ('**XT60 Y:**',BOARDS+['hw_xt60_hat','hw_xt60_ddsm']),
    ('**Arm and wheels:**',BOARDS+SERVO_LEADS)],
 9:[('Fit the two DDSM210 hubs',['chassis']+MOUNTS+WHEELS),('Screw the caster mount',['chassis','caster_mount','hw_caster_rear','hw_caster_front','hw_bolts_caster']),('Fit the fixed battery shelf',BATTERY,200)],
 10:[('**Check the keys:**',MOUNTS), ('**Load the locknuts:**',MOUNTS+['hw_bolts_wheel']),
     ('**Seat each hub:**',MOUNTS+HUBS+HUB_SCREWS), ('**Route the lead:**',MOUNTS+HUBS),
     ('**Bolt to the floor:**',['chassis']+MOUNTS+WHEELS), ('**Check before power:**',MOUNTS+WHEELS)],
 11:[('Drop the shoulder_lift servo',['chassis']),('Fit the electronics deck',['electronics_deck','hw_bolts_deck']+PI_BASE),
     ('Fit the four standoffs',['hw_pi_fixings','hw_hat','hw_hat_supports'],320),
     ('Fit the inverted DDSM',['hw_hat']+HAT_TOP,320)],
 12:[('Wrap a **20 mm soft keeper**',['battery_deck','hw_keeper','hw_pack']),
     ('Fit the push-fit hinge',['battery_deck','battery_hatch'],225),
     ('Seat the shelf',['battery_deck','electronics_deck','hw_bolts_deck']),
     ('Snap the **round ON/OFF rocker**',['body_shell','hw_button']),
     ('Lift the flap',['battery_deck','battery_hatch','body_shell','hw_pack'],215)],
 13:[('Pack and coupling',['hw_pack','lead_pack','lead_pack_pos']+BAY,200),('Pi and HAT stack',PI),('HAT XT60',BOARDS+['hw_xt60_hat','hw_xt60_ddsm']),('Rear controls',CONTROLS,200),('Pi USB plugs',['hw_pi5','hw_usb_plugs']),('Servo leads',BOARDS+SERVO_LEADS)],
}
REAR_VIEW = {12}          # step numbers viewed from behind
ARM_NOTE = 16

# Unique substring of a BOM item -> the guide steps that use it.
BOM_USE = [
    ('Raspberry Pi 5', [4, 7, 11, 18]), ('Active Cooler', [4, 11]), ('microSD', [7]),
    ('Waveshare IMX335', [17, 18]), ('IMX335-B supplied', [8, 13, 17]), ('Orbbec Gemini', [14, 15, 18]),
    ('Right-angle USB-C', [13, 14, 15, 18]), ('Short USB-A', [4, 7, 13]), ('Externally powered', [18]),
    ('Feetech STS3215', [5, 7, 11, 13, 16]), ('Waveshare DDSM210', [7, 9, 10, 13]),
    ('Waveshare Bus Servo Driver', [4, 5, 7, 11]), ('3S drone LiPo', [5, 6, 9]),
    ('External 3S LiPo balance charger', [5,9]), ('MINI blade fuse', [5, 6, 13]), ('MINI inline fuse holder', [5, 6, 13]),
    ('XT60-M to F2', [5, 6, 12, 13]), ('XT60-F to F2', [5, 6, 12, 13]),
    ('XT60 parallel Y', [4, 5, 6, 13]),
    ('Regulated 12 V DC supply', [5, 6, 18]), ('Round DPST rocker', [4, 5, 6, 9, 12, 13]),
    ('Waveshare DDSM Driver', [4, 5, 7, 11, 13]), ('Caster #2692', [9]), ('Caster #955', [9]),
    ('20 mm soft keeper tape', [5, 9, 12, 13]), ('PETG chalk', [1, 2, 3]),
]
# In wiring order. The power view uses the same rows and progress as Buy.
POWER_ITEMS = ('3S drone LiPo', 'Regulated 12 V DC supply', 'MINI inline fuse holder',
               'MINI blade fuse', 'XT60-M to F2', 'Round DPST rocker', 'XT60-F to F2', 'XT60 parallel Y')
HARDWARE_USE = {
    'F-M3x50': [11, 12], 'F-M3x8': [8, 9, 14, 15, 17],
    'F-HUB': [9, 10], 'F-M3x12': [9, 10], 'F-M3-LOCK': [9, 10],
    **{code: [4, 11] for code in ('F-PI-POST','F-HAT-POST','F-M25x10')},
    'F-M3x6': [9, 14],
    'F-M3-NUT': [9, 11, 12, 16, 17],
    'F-PI-HAT': [4, 11], 'F-WRIST-M2': [17], 'F-955': [9], 'F-SERVO': [7, 11, 16],
}


def explode(name):
    """Illustrative separation only; never a collision-checked insertion path. Purchased parts carry their own."""
    if name in ARM: return [0, 0, 90]
    if name == 'battery_hatch': return [0, -45, 0]
    if name.startswith('wheel_'): return [-45 if 'left' in name else 45, 0, 0]
    if name in FRONT: return [0, 55, -12]
    return [0, 0, 45]
