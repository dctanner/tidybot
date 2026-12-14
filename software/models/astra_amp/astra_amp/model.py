"""Parametric collision replica. No meshes or paths into the hardware tree."""

from math import cos, sin

from .kinematics import LIMITS, PIVOT, SEAT, H, L, U, rotate

NAMES = ("shoulder_lift", "elbow_flex", "wrist_flex", "wrist_roll", "gripper")
KP = (160, 130, 65, 25, 3)
KV = (4, 2, 1, 0.4, 0.06)
TORQUE = (1.8, 1.6, 1, 0.5, 0.20)
HOME = (-0.16, 0.23, 1.14, 0, 0.57)
ZONE = (0.131, 0, 0.026, 0.031)  # center x,y; half sizes
RADIUS, TRACK = 0.03725, 0.135
NOSE = (0.057, 0.00134, 0.066)
TILT = 0.17953
WRIST = (0.063, 0.032, 0.066)
WRIST_TILT = 0.57
FOV = 65


def camera(name, pos, t):
    # MuJoCo camera +x right, +y up, looks along -z
    return f'<camera name="{name}" pos="{pos[0]} {pos[1]} {pos[2]}" xyaxes="0 -1 0 {sin(t)} 0 {cos(t)}" fovy="{FOV}"/>'


def joint(i):
    lo, hi = LIMITS[i]
    axis = ("0 1 0", "0 1 0", "0 1 0", "-1 0 0", "0 -1 0")[i]
    return f'<joint name="{NAMES[i]}" axis="{axis}" range="{lo} {hi}" armature="{(0.005, 0.003, 0.002, 0.001, 0.00025)[i]}"/>'


def drive():
    wheels = ""
    for name, sign in [("left", 1), ("right", -1)]:
        wheels += f'''<body name="{name}" pos="-.003 {sign * TRACK / 2 + 0.00134} {RADIUS}">
        <joint name="{name}" axis="0 1 0" armature=".0003"/>
        <geom name="{name}" type="cylinder" size="{RADIUS} .013" euler="1.570796 0 0" mass=".24" rgba=".1 .13 .18 1"/></body>'''
    return wheels


def xml(profile, fixtures="", friction=1.4):
    if profile not in ("fixed", "mobile"):
        raise ValueError("sim profiles only")
    mobile = profile == "mobile"
    support = (
        """<freejoint/>
    <geom name="shell" size=".080 .084 .041" pos="-.016 0 .063" mass=".8"/><geom name="battery" size=".022 .045 .017" pos="-.069 0 .047" mass=".95"/>
    <geom name="caster" type="sphere" pos="-.076 0 .0127" size=".0127" mass=".04" friction=".006" priority="1"/>
    <geom name="anti_tip" type="sphere" pos=".036 0 .010625" size=".009525" mass=".02" friction=".006" priority="1"/>"""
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
    mx, mz = rotate(0.154 - PIVOT[0], 0.0255 - PIVOT[1], SEAT)
    x, y, w, h = ZONE
    return f'''<mujoco model="tidybot-v1">
    <compiler angle="radian"/>
    <option timestep=".001" integrator="implicitfast" cone="elliptic" impratio="10"/>
    <visual><map znear=".003" zfar="6"/><headlight ambient=".55 .55 .55" diffuse=".6 .6 .6"/></visual>
    <statistic extent="1"/>
    <default><geom type="box" solref=".004 1" friction=".7 .002 .0001" rgba=".85 .88 .94 1"/>
    <default class="robot"><geom group="1"/>
      <default class="pad"><geom size=".011 .007 .0035" mass=".009" priority="2" condim="4" friction="{friction} .004 .0001" rgba=".09 .16 .21 1"/></default>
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
      <body name="hand">{joint(3)}{camera("wrist", WRIST, WRIST_TILT)}
      <geom name="palm" pos=".075 0 0" size=".022 .023 .028" mass=".09"/>
      <geom name="fixed_link" type="capsule" fromto=".09 0 -.024 .146 0 -.014" size=".005" mass=".012"/>
      <geom name="fixed_pad" class="pad" pos=".154 0 -.0115"/>
      <body name="moving" pos="{PIVOT[0]} 0 {PIVOT[1]}">{joint(4)}
      <geom name="moving_link" type="capsule" fromto="0 0 0 {mx - 0.008} 0 {mz + 0.004}" size=".0045" mass=".018"/>
      <geom class="pad" name="moving_pad" pos="{mx} 0 {mz}" euler="0 {SEAT} 0"/>
      </body></body></body></body></body>{drive() if mobile else ""}</body>
    {fixtures}</worldbody>
    <actuator>{actuators}</actuator></mujoco>'''
