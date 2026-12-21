"""UPS/cowl study datums in mm. Camera end is −Y. No changes to main datums."""
from pathlib import Path
import math
import numpy as np
import build123d as b
import datums as ref
from params import TOWER_RIM_Z, LIFT_Y, SHELL_T, HAT_FACE_SPACING
from cad_pi5 import SERVO_TOP,PI_HOLES
from cad_hat_mount import WASHER_H,HAT_LAND,CAP_T
from cad_common import box, cyl, xf, rrect_prism, rrect_wire, union, hull_points

ROOT=Path(__file__).resolve().parents[1]
HW=ROOT.parents[2]
PARTS=('body_shell','chassis','camera_house','camera_base','ups_adapter')
PITCH=math.asin(30/168)
C,S=math.cos(PITCH),math.sin(PITCH)
GRADE=S/C
# The Pi-to-servo tier and everything grounded to the floor stay fixed.
# Only the four upper male–female standoffs change.
UPPER_GAP=15.
DROP=HAT_FACE_SPACING-UPPER_GAP
DDSM_FACE=SERVO_TOP+UPPER_GAP
BEARING=DDSM_FACE+1.6+WASHER_H
HAT_SEAT=BEARING+HAT_LAND
TOP=BEARING+CAP_T
MID=104.2-DROP
TAIL=86.0
NOSE=-85.55       # front plane in roof coordinates, perpendicular to the lid
RAKE=PITCH
STACK_SHIFT=9.2
CASTER_Y=-49.55
CASTER_X=4.5       # keep the recessed Pi screw fully inside the caster bore
CASTER_SHIFT=(CASTER_X,CASTER_Y+62.,0.)
FLOOR_Y=-68.45
HEM=20.
# Two rear shell hooks on the strip behind the tyres. The nose-end
# side catches are unchanged. The floor springs travel towards the tail.
CLIP_X=59.
CLIP_HALF=2.5
CLIP_FRONT=73.4
BEAM_Y=76.3
BEAM_W=1.85
BEAM_ROOT=42.
BEAM_GAP=1.35
CAM_THROW=.65
REAR_PLAY=.20
CAM_PLAY_Z=.10
# Overall receiver spans, measured to the ends of the root slots.
SIDE_SPAN=15.
SIDE_RELIEF=1.80
WALL=SHELL_T
SIDE_R,FRONT_R,REAR_R=18.,16.,30.
R_PLAN=24.
BEVEL=1.5
SWITCH=(0.,42.)
# Last-on trim clears the installed roof lip on a horizontal approach.
HOUSING_GAP=.55        # XY offset, maintained throughout a straight roof lift
CROWN_Z=122.0-DROP
CAM_FACE=-69.0
CAM_WIDTH,CAM_HEIGHT,CAM_DEPTH,CAM_RADIUS=90.,25.,30.,5.
CAM_PLAY=.45
COWL_WALL=2.05
COWL_OFFSET=CAM_PLAY+COWL_WALL
CAM_Z=CROWN_Z-CAM_HEIGHT/2-COWL_OFFSET
CAM_BOTTOM=CAM_Z-CAM_HEIGHT/2
# The V2 housing curves up towards the front optics. Both supports use
# the same tangent across the full 12 mm width of each original pad.
PAD_END=-53.25


def pad_top(y):
    """Local tangent to the rigid housing at Y -57, not a flat box bottom."""
    return CAM_BOTTOM+.49195-.0654*(y+57.)


TRIM_BOTTOM=CAM_BOTTOM-COWL_OFFSET
BACK=CAM_FACE+CAM_DEPTH
CAM_SCREWS=(-22.5,22.5)
CAM_GRIP=3.2
HEAD_RECESS=1.85
POST_BACK=BACK+CAM_GRIP+HEAD_RECESS
BACK_PLAY=.4     # radial seam inside trim, not an axial setback
BACK_SKIN=2.6
BACK_SILL=97.15-DROP
VENT_PITCH=4.75
VENT_X=tuple(i*VENT_PITCH for i in range(-3,4))+tuple(
    sign*(30.5+i*VENT_PITCH) for sign in (-1,1) for i in range(3))
VENT_W,VENT_H,VENT_Z=2.9,17.,107.9-DROP
HEAD_R=2.85
BUTTON_H=1.65
COUNTER_R=3.2
POD_NOSE=CAM_FACE-1.3
SILL_END=-61.5
LATCH_X=28.5
LATCH_THROW=.45
LATCH_ROOT=28.9
LATCH_WIDTH=1.55
# Orbbec V2.0: front Z=11.35 to the side receptacle centre Z=-13.645.
# Native +Y is up; the socket is on the -X step (not the rear screw face).
PORT_DEPTH=24.995
PORT_Y=CAM_FACE+PORT_DEPTH
PORT_X=-35.2
CORD_X=-40.7
CORD_R=2.25
UPS_Y=53.1
# The diamond tongue bears on the tower wall; two rear screws secure it.
SEAT_Z=52.
PLATE_T=3.
PLATE_TOP=SEAT_Z+PLATE_T
# Purchased lower shield plus two open spacer frames. Thickness and
# supplied screw length are gauges until measured on the actual kit.
ACRYLIC=2.
UPS_Z=PLATE_TOP+3*ACRYLIC
KIT_BORE=2.9
KIT_MOUTH=5.2
KIT_HEAD=5.
KIT_LENGTH=12.
KIT_RECESS=(KIT_MOUTH-KIT_HEAD)/2
PILOT_DEPTH=6.4
UPS_FACE=22.5
HOOK_HALF=4.
HOOK_TIP=16.5
HOOK_SLOPE=1.05
HOOK_CREST=.75
DIAMOND_BOTTOM=51.15
DIAMOND_TOP=62.9
HOOK_GRIP=.95
HOOK_CLEAR=.55
HOOK_LIFT=1.5
HOOK_NUDGE=.32
SLIDE=7.


def wall_inside(z):
    """Inner skin of the rear tower wall: Y21 at Z31 to Y18 at Z61."""
    return 21.-.1*(z-31.)
REAR_POINTS=((-51.25,65.5),(51.25,65.5))
POST_R=3.3
GEM_FACE=-14.5
GEM_GRIP=3.5
GEM_AXIS=(-.5,91.25-DROP)
WALL_Y=26.3
WALL_H=10.
WALL_T=3.
LEAD_RAKE=55.
LEAD_RUN=3.


def tower_screw():
    """Gemini 3 × 8 K30, inserted horizontally from the front."""
    from cad_fixings import self_tapper
    x,z=GEM_AXIS
    return self_tapper(0,0,0,up=False).rotate(b.Axis.X,90).translate((x,GEM_FACE-GEM_GRIP,z))


def ups_travel(part,slide,lift):
    """Keep the board level as the lip clears the sloped inner wall."""
    return part.translate((0,slide,lift))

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
    # Authored public display and broad-phase gauge. validate_orbbec.py
    # checks the complete Gemini 335 V2 housing against the two print STEPs.
    case=facade(0,CAM_Z,CAM_WIDTH,CAM_HEIGHT,CAM_RADIUS,CAM_FACE,BACK)
    # A supporting plane under the centre extrusion conservatively bounds
    # the curved underside at the new seating strips.
    case-=hull_points([(x,y,z) for x in (-29.,29.) for y in (CAM_FACE-1.,-49.)
                       for z in (CAM_BOTTOM-1.,pad_top(y))])
    # The V2.0 step continues below the receptacle. Keep solid stock at
    # the inner fillet, not an imaginary floor crossing the descending lead.
    case-=box(-48.,-35.9,CAM_FACE+21.4,BACK+1,90.-DROP,CAM_Z+7.)
    return case-box(-36.,PORT_X,CAM_FACE+22.19,BACK+1,90.-DROP,CAM_Z+7.)


def camera_button(x):
    """M3 × 6 slim button gauge, with a nominal 2 mm hex drive."""
    y=BACK+CAM_GRIP
    head=cyl(HEAD_R,BUTTON_H,'y',(x,y,CAM_Z))
    head=b.fillet([e for e in head.edges() if e.center().Y>y+BUTTON_H-.001],1.)
    head-=cyl(2/math.sqrt(3),1.3,'y',(x,y+BUTTON_H-1.,CAM_Z),seg=6)
    return head+cyl(1.5,6.,'y',(x,y-6.,CAM_Z))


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


def lower_panels():
    return tuple(ups_plate(PLATE_TOP+i*ACRYLIC,PLATE_TOP+(i+1)*ACRYLIC,frame=i>0)
                 for i in range(3))


def kit_screw(x,y):
    """M2.5 overall-length gauge, flat head below, 90° included cone."""
    z=SEAT_Z+KIT_RECESS
    head=cyl(KIT_HEAD/2,(KIT_HEAD-2.5)/2,at=(x,y,z),r2=1.25)
    return head+cyl(1.25,KIT_LENGTH,at=(x,y,z))
