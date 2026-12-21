"""UPS/cowl study datums in mm. Camera end is −Y. No changes to main datums."""
from pathlib import Path
import math
import numpy as np
import build123d as b
import datums as ref
from params import TOWER_RIM_Z, LIFT_Y, SHELL_T
from cad_common import box, cyl, xf, rrect_prism, rrect_wire, union, hull_points

ROOT=Path(__file__).resolve().parents[1]
HW=ROOT.parents[2]
PARTS=('body_shell','chassis','ups_adapter')
PITCH=math.asin(30/168)
C,S=math.cos(PITCH),math.sin(PITCH)
GRADE=S/C
MID=104.2
TAIL=86.0
NOSE=-90.35       # intersection of front and roof planes, before the R16 blend
LOW_NOSE=-83.8     # tangent skirt keeps the front #2692 and stock Pi posts covered
HEM=17.9
WALL=SHELL_T
RADII=(18.,16.,30.)
R_PLAN=24.
BEVEL=1.5
SWITCH=(0.,42.)
CAM_FACE=-83.8
CAM_Z=104.7
BACK=CAM_FACE+30.
CAM_SCREWS=(-22.5,22.5)
POD_NOSE=-87.8
UPS_Y=53.1
# Open adapter · only the two outboard screws are fitted on the robot.
SEAT_Z=61.5
PLATE_T=3.
PLATE_TOP=SEAT_Z+PLATE_T
PADS_H=6.5
UPS_Z=PLATE_TOP+PADS_H
REAR_POINTS=((-51.6,74.),(51.6,74.))
PILOT_DEPTH=6.4
KEY_X=(-10.,10.)
KEY_HALF=3.4
KEY_END=15.65
SLIDE=9.
UPS_HEADROOM=UPS_Z-59.61
ACRYLIC=2.  # optional top guard envelope only
LID_Z=UPS_Z+1.6+25.
UPS_HOLES=tuple((x,UPS_Y+dy) for x in (-43.,43.) for dy in (-23.,23.))
UPS_SHA='7556ec677c398430626b7dad316dc6a7511cd54b8eb0c6e006c556535d16c7e1'
# Vendor Z points away from the cells. Pins and plugs face +X, cells upward.
UPS_POSE=np.array([[0.,-1.,0.,0.],[-1.,0.,0.,UPS_Y],[0.,0.,-1.,UPS_Z+1.6],[0.,0.,0.,1.]])


def roof(y):return MID+y*GRADE


def move(x=0.,y=0.,z=0.):
    t=np.eye(4);t[:3,3]=(x,y,z);return t


PITCH_ROT=np.array([[1,0,0,0],[0,C,-S,0],[0,S,C,0],[0,0,0,1.]])
# Offset just the shoulder toward the nose to leave the UPS leading edge clear.
TOWER_Y=2.
TILT=move(0,TOWER_Y,roof(TOWER_Y))@PITCH_ROT@move(0,-LIFT_Y,-TOWER_RIM_Z)
ARM_BASE=TILT@ref.BASE
LIFT=(TILT@np.r_[ref.LIFT,1])[:3]


def facade(x,z,w,h,r,y0,y1):
    return rrect_prism(x-w/2,x+w/2,z-h/2,z+h/2,r,-y1,-y0).rotate(b.Axis.X,90)


def camera():return facade(0,CAM_Z,90,25,5,CAM_FACE,BACK)


def ups_plate(z0,z1,frame=False):
    p=rrect_prism(-46.5,46.5,UPS_Y-30,UPS_Y+30,4.32,z0,z1)
    if frame:p-=rrect_prism(-39,39,UPS_Y-27,UPS_Y+27,3.,z0-1,z1+1)
    for x,y in UPS_HOLES:p-=cyl(1.55,z1-z0+2,at=(x,y,z0-1))
    return p
