"""Parametric collision replica. No meshes or paths into the hardware tree."""

from math import cos, radians, sin

from .kinematics import LIMITS, RACK_M_PER_RAD, ROLL_X, H, L, U, angle

NAMES = ("shoulder_lift", "elbow_flex", "wrist_flex", "wrist_roll", "gripper")
KP = (160, 130, 65, 25, 0.25)
KV = (4, 2, 1, 0.4, 0.018)
TORQUE = (1.8, 1.6, 1, 0.5, 0.20)
HOME = (-0.36, 0.43, 1.14, 0, angle(0.050))
ZONE = (0.131, 0, 0.026, 0.031)  # center x,y; half sizes
RADIUS, TRACK = 0.03725, 0.135
AXLE = (-0.030, 0.0013404592)
# Virtual downward-facing bench optics, not the level hardware Gemini.
NOSE = (0.057, 0.00134, 0.066)
TILT = 0.17953
# Nominal optical centre at the wrist PCB lens datum, yawed toward the pinch.
WRIST = (0.072225, -0.06625, 0.0)
WRIST_YAW = radians(39)
FOV = 65


def camera(name, pos, t):
    # MuJoCo camera +x right, +y up, looks along -z
    axes = f"{sin(t)} {-cos(t)} 0 0 0 1" if name == "wrist" else f"0 -1 0 {sin(t)} 0 {cos(t)}"
    return f'<camera name="{name}" pos="{pos[0]} {pos[1]} {pos[2]}" xyaxes="{axes}" fovy="{FOV}"/>'


def joint(i):
    lo, hi = LIMITS[i]
    axis = ("0 1 0", "0 1 0", "0 1 0", "-1 0 0", "-1 0 0")[i]
    return f'<joint name="{NAMES[i]}" axis="{axis}" range="{lo} {hi}" armature="{(0.005, 0.003, 0.002, 0.001, 0.00025)[i]}"/>'


JAWS = ("jaw_a", "jaw_b")
CONTACTS = ("pad", "rim_left", "rim_right")
PAD_NAMES = {f"{jaw}_{part}" for jaw in JAWS for part in CONTACTS}


def finger(jaw, sign):
    # Approximate the flared finger with a recessed face and two narrow,
    # splayed contact rims; the guide at the root is not a gripping surface.
    rims = "".join(
        f'<geom name="{jaw}_{part}" class="pad" pos=".08195 {side * 0.0163} {sign * 0.002}" '
        f'euler="0 0 {-side * 0.312}" size=".0222 .00065 .002" mass=".001"/>'
        for part, side in (("rim_left", 1), ("rim_right", -1))
    )
    return f'''<body name="{jaw}">
    <joint name="{jaw}_slide" type="slide" axis="0 0 {sign}" range="0 .027"/>
    <geom name="{jaw}_link" pos=".053 0 {sign * 0.0075}" size=".0075 .023 .0055" mass=".009"/>
    <geom name="{jaw}_pad" class="pad" pos=".08195 0 {sign * 0.00275}" size=".0215 .013 .00125" mass=".007"/>
    {rims}</body>'''


def drive():
    wheels = ""
    for name, sign in [("left", 1), ("right", -1)]:
        wheels += f'''<body name="{name}" pos="{AXLE[0]} {sign * TRACK / 2 + AXLE[1]} {RADIUS}">
        <joint name="{name}" axis="0 1 0" armature=".0003"/>
        <geom name="{name}" type="cylinder" size="{RADIUS} .013" euler="1.570796 0 0" mass=".24" rgba=".1 .13 .18 1"/></body>'''
    return wheels


def xml(profile, fixtures="", friction=1.4):
    if profile not in ("fixed", "mobile"):
        raise ValueError("sim profiles only")
    mobile = profile == "mobile"
    support = (
        """<freejoint/>
    <geom name="shell" size=".084 .084 .041" pos=".004 0 .063" mass=".8"/><geom name="battery" size=".022 .045 .017" pos="-.035 0 .047" mass=".95"/>
    <geom name="caster" type="sphere" pos=".066 0 .0127" size=".0127" mass=".04" friction=".006" priority="1"/>
    <geom name="anti_tip" type="sphere" pos="-.044 0 .010625" size=".009525" mass=".02" friction=".006" priority="1"/>"""
        if mobile
        else """
    <geom name="stand" size=".027 .032 .054" pos="0 0 .054"/>
    <geom name="nose_mount" size=".014 .045 .013" pos=".041 0 .066"/>"""
    )
    actuators = "".join(
        f'<position joint="{name}" kp="{p}" kv="{d}" forcerange="-{t} {t}"/>'
        for name, p, d, t in zip(NAMES, KP, KV, TORQUE)
    )
    if mobile:
        actuators += "".join(
            f'<velocity joint="{side}" kv="2.5" forcerange="-.5 .5"/>' for side in ("left", "right")
        )
    coupling = "".join(
        f'<joint joint1="{jaw}_slide" joint2="gripper" polycoef="0 {RACK_M_PER_RAD} 0 0 0" '
        'solref=".002 1" solimp=".999 .999 .001"/>'
        for jaw in JAWS
    )
    x, y, w, h = ZONE
    return f'''<mujoco model="tidybot-elrobot">
    <compiler angle="radian"/>
    <option timestep=".001" integrator="implicitfast" cone="elliptic" impratio="10"/>
    <visual><map znear=".003" zfar="6"/><headlight ambient=".55 .55 .55" diffuse=".6 .6 .6"/></visual>
    <statistic extent="1"/>
    <default><geom type="box" solref=".004 1" friction=".7 .002 .0001" rgba=".85 .88 .94 1"/>
    <default class="robot"><geom group="1"/>
      <default class="pad"><geom priority="2" condim="4" friction="{friction} .004 .0001" rgba=".09 .16 .21 1"/></default>
    </default></default>
    <worldbody>
    <light pos=".2 -.4 1" dir="0 .3 -1"/>
    <geom name="floor" type="plane" size="0 0 .01" rgba=".42 .48 .53 1"/>
    <geom name="zone" pos="{x} {y} .00005" size="{w} {h} .00005" rgba=".12 .7 .44 1" contype="0" conaffinity="0"/>
    <body name="mount" childclass="robot">{support}{camera("front", NOSE, TILT)}
      <body name="upper" pos="0 0 {H}">{joint(0)}
      <geom name="upper" type="capsule" fromto="0 0 0 {U[0]} 0 {U[1]}" size=".017" mass=".14"/>
      <body name="lower" pos="{U[0]} 0 {U[1]}">{joint(1)}
      <geom name="lower" type="capsule" fromto="0 0 0 {L[0]} 0 {L[1]}" size=".016" mass=".12"/>
      <body name="wrist" pos="{L[0]} 0 {L[1]}">{joint(2)}
      <geom name="shaft" type="capsule" fromto="0 0 0 .05 0 0" size=".015" mass=".06"/>
      <body name="gripper" pos="{ROLL_X} 0 0">{joint(3)}{camera("wrist", (WRIST[0] - ROLL_X, *WRIST[1:]), WRIST_YAW)}
      <geom name="palm" pos=".028 0 0" size=".028 .03525 .04" mass=".10"/>
      <body name="pinion" pos=".04845 0 0">{joint(4)}
      <geom name="gear" type="cylinder" euler="0 1.570796 0" size=".01347 .003" mass=".005"/>
      </body>{finger("jaw_a", -1)}{finger("jaw_b", 1)}
      </body></body></body></body>{drive() if mobile else ""}</body>
    {fixtures}</worldbody>
    <contact>
      <exclude body1="pinion" body2="jaw_a"/><exclude body1="pinion" body2="jaw_b"/>
      <exclude body1="jaw_a" body2="jaw_b"/>
    </contact>
    <equality>{coupling}</equality>
    <actuator>{actuators}</actuator></mujoco>'''
