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
PARTS=('body_shell','chassis','camera_house','camera_base','ups_adapter')
PITCH=math.asin(30/168)
C,S=math.cos(PITCH),math.sin(PITCH)
GRADE=S/C
MID=104.2
TAIL=86.0
NOSE=-85.55       # front plane in roof coordinates, perpendicular to the lid
RAKE=PITCH
STACK_SHIFT=9.2
CASTER_Y=-49.55
CASTER_X=4.5       # keep the recessed Pi screw fully inside the caster bore
CASTER_SHIFT=(CASTER_X,CASTER_Y+62.,0.)
FLOOR_Y=-68.45
HEM=20.
WALL=SHELL_T
SIDE_R,FRONT_R,REAR_R=18.,16.,30.
R_PLAN=24.
BEVEL=1.5
SWITCH=(0.,42.)
# The removable camera sleeve has its own 3 mm back wall and level feet.
CAM_POSTS=((-22.5,-50.),(22.5,-50.))
HOUSING_GAP=.55        # XY offset, maintained throughout a straight roof lift
FOOT_H=3.0
CROWN_Z=120.9
CAM_FACE=-69.0
CAM_WIDTH,CAM_HEIGHT,CAM_DEPTH,CAM_RADIUS=90.,25.,30.,5.
CAM_PLAY=.45
COWL_WALL=2.05
COWL_OFFSET=CAM_PLAY+COWL_WALL
CAM_Z=CROWN_Z-CAM_HEIGHT/2-COWL_OFFSET
FOOT_Z=CAM_Z-CAM_HEIGHT/2-CAM_PLAY-.15-FOOT_H
BACK=CAM_FACE+CAM_DEPTH
CAM_SCREWS=(-22.5,22.5)
CAM_GRIP=3.
POD_NOSE=CAM_FACE-1.3
# Orbbec V2.0: front Z=11.35 to the side receptacle centre Z=-13.645.
# Native +Y is up; the socket is on the -X step (not the rear screw face).
PORT_DEPTH=24.995
PORT_Y=CAM_FACE+PORT_DEPTH
PORT_X=-35.2
CORD_X=-40.7
CORD_R=2.25
NOTCH_R=2.55
THROAT=4.25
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
TOWER_Y=3.
TILT=move(0,TOWER_Y,roof(TOWER_Y))@PITCH_ROT@move(0,-LIFT_Y,-TOWER_RIM_Z)
ARM_BASE=TILT@ref.BASE
LIFT=(TILT@np.r_[ref.LIFT,1])[:3]


def facade(x,z,w,h,r,y0,y1):
    return rrect_prism(x-w/2,x+w/2,z-h/2,z+h/2,r,-y1,-y0).rotate(b.Axis.X,90)


def camera():
    # Otherwise conservative case gauge; expose just the recessed USB end.
    case=facade(0,CAM_Z,CAM_WIDTH,CAM_HEIGHT,CAM_RADIUS,CAM_FACE,BACK)
    # The V2.0 step continues below the receptacle. Keep solid stock at
    # the inner fillet, not an imaginary floor crossing the descending lead.
    case-=box(-48.,-35.9,CAM_FACE+21.4,BACK+1,90.,CAM_Z+7.)
    return case-box(-36.,PORT_X,CAM_FACE+22.19,BACK+1,90.,CAM_Z+7.)


def usb_profile(x0,x1,y,width,height,r):
    """Upright rounded plug outline in YZ, inserted along +X."""
    p=rrect_prism(y-width/2,y+width/2,CAM_Z-height/2,CAM_Z+height/2,r,x0,x1)
    return p.rotate(b.Axis.X,90).rotate(b.Axis.Z,90)


def elbow(depth=PORT_DEPTH):
    """Compact recessed right-angle elbow. Tip inside the socket excluded."""
    y=CAM_FACE+depth
    boot=usb_profile(CORD_X-3.,PORT_X,y,5.6,11.6,2.6)
    return boot+cyl(CORD_R,22.,at=(CORD_X,y,CAM_Z-23.))


def ups_plate(z0,z1,frame=False):
    p=rrect_prism(-46.5,46.5,UPS_Y-30,UPS_Y+30,4.32,z0,z1)
    if frame:p-=rrect_prism(-39,39,UPS_Y-27,UPS_Y+27,3.,z0-1,z1+1)
    for x,y in UPS_HOLES:p-=cyl(1.55,z1-z0+2,at=(x,y,z0-1))
    return p
