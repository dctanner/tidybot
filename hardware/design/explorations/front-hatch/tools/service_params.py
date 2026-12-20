"""Front-service branch dimensions and placements. CAD mm, −Y front, +Z up."""
from pathlib import Path
import math
import numpy as np
import build123d as b
import datums as ref
from params import LIFT_Y, TOWER_RIM_Z, SHELL_T
from cad_common import rrect_prism, box, cyl, xf

ROOT=Path(__file__).resolve().parents[1]
HW=ROOT.parents[2]
PARTS=('body_shell','front_hatch','hinge_pin','chassis','camera_bridge','pack_slide','stack_saddle')
# The three blend radii and the 1.5 mm lead-in are from e2156e1. Both
# end walls remain vertical for front service. No change to the pitch.
PITCH=math.asin(30/168)
C,S=math.cos(PITCH),math.sin(PITCH)
GRADE=S/C
MID=112.5
RADII=(18.,16.,30.)  # sides / nose / tail
BEVEL=1.5
R_PLAN=24.
HEM=17.9
NOSE=-84.
TAIL=86.
WALL=SHELL_T
HINGE=(-79.35,86.1) # y,z; common X axis through both concealed pins
HATCH_TOP=90.85
HATCH_W=118.
HATCH_R=8.
SEAM=.5
OPEN=99.
CLIP_X=35.
SWITCH=(-33.,104.)
CAM_Z=74.5
CAM_FACE=-79.5
PACK=(-50.,50.,-71.,-25.,35.,56.)
BOARD_Y=25.
BOARD_Z=(32.,54.,76.)
SADDLE_Z=44.6
ROWS=(BOARD_Y+3.5,BOARD_Y+52.5)
SADDLES=[(x,y,SADDLE_Z) for x in (-29.,29.) for y in ROWS]


def roof(y): return MID+y*GRADE


def move(x=0.,y=0.,z=0.):
    t=np.eye(4);t[:3,3]=[x,y,z];return t


PITCH_ROT=np.array([[1,0,0,0],[0,C,-S,0],[0,S,C,0],[0,0,0,1.]])
# One rigid transform for the ENTIRE upper pocket, its four clamp lands,
# driver holes, servo, horn and arm reference. Only the stem stays vertical.
TILT=move(0,LIFT_Y,roof(LIFT_Y))@PITCH_ROT@move(0,-LIFT_Y,-TOWER_RIM_Z)
ARM_BASE=TILT@ref.BASE
LIFT=(TILT@np.r_[ref.LIFT,1])[:3]
CAMERA=move(0,CAM_FACE,CAM_Z)


def cam_shape():
    return rrect_prism(-45,45,-12.5,12.5,5,0,30).rotate(b.Axis.X,-90).translate((0,CAM_FACE,CAM_Z))


def swing(shape,deg):
    # Positive opening: bottom travels toward −Y and then above the axis.
    return shape.rotate(b.Axis((0,*HINGE),(1,0,0)),-deg)


def mount_pose(name):
    # Mount both driver boards face up; rotate the lower one to put its
    # XT60 at the rear, not opposite the motor mount. Pi ports at +X.
    a,b_,p=BOARD_Z
    if name=='pi5': return move(-39.5,BOARD_Y,p-.03)
    if name=='servo_hat':
        return np.array([[0,1,0,-32.5],[-1,0,0,BOARD_Y+56],[0,0,1,a+1.6],[0,0,0,1.]])
    if name=='ddsm_hat':
        return np.array([[0,-1,0,25.5],[1,0,0,BOARD_Y],[0,0,1,b_+1.6],[0,0,0,1.]])
    raise KeyError(name)
