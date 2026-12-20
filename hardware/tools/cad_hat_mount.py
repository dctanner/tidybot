"""Purchased stack hardware. Nominal mm, not prints or thread models.

From below, a screw goes through the hollow boss and Pi into a female-female
post. The upper male-female post screws into the other end via the servo HAT.
The two feet of the camera holder bolt through washers and the inverted HAT.
"""
import math
from cad_common import cyl
from cad_fixings import self_tapper
from cad_pi5 import PI_HOLES, PI_SEAT, PI_STEP_TOP, PI_STEP_BOTTOM, SERVO_TOP, DDSM_FACE
from params import (PI_POST_HEIGHT, HAT_FACE_SPACING, FLOOR_Z0, CASTER_Y,
                    CASTER_RECESS_R, CASTER_MOUNT_Z)

SHANK_R = 1.25
CLEAR_R = 1.45
HEAD_R, HEAD_H = 2.4, 1.6
SCREW_L = 6.                   # eight M2.5 stack screws; tower uses a plastic screw
HEX_AF = 4.
STUD_L, FEMALE_DEPTH = 5., 6.
TIE_DRILL = 5.2
HEAD_POCKET_R = 2.70
PI_LAND = 1.6                  # roof of each hollow chassis post
WASHER_H, WASHER_R = .2, 2.5  # thin insulating shim, not a full-thickness washer
BEARING = DDSM_FACE + 1.6 + WASHER_H
CAP_T = 3.5
TOP = BEARING + CAP_T
HAT_LAND = 1.2                 # local thickness only at the four PCB screws
HAT_SEAT = BEARING + HAT_LAND
TOWER_SEAT = TOP               # flat top of the 90° countersink, not an under-head land
TIE = (max(x for x,y in PI_HOLES),-15.1)  # on the +X bracket's existing rail
ANCHORS = (*PI_HOLES,TIE)
TIERS = (('lower',PI_SEAT+PI_STEP_TOP-PI_STEP_BOTTOM,PI_POST_HEIGHT),
         ('upper',SERVO_TOP,HAT_FACE_SPACING))


def bottom_fixing(x,y):
    """Counterbore up from the local underside to one common bearing Z."""
    r = math.hypot(x,y-CASTER_Y)
    if r+HEAD_POCKET_R < CASTER_RECESS_R:
        underside = CASTER_MOUNT_Z
    elif r-HEAD_POCKET_R <= CASTER_RECESS_R:
        raise ValueError('Split bearing surface at caster rim')
    else:
        underside = FLOOR_Z0
    return underside, PI_SEAT-PI_LAND, SCREW_L


def standoff(x,y,z,gap,*,female_both_ends):
    """M2.5 hex body, nominal major diameter on both sides of each joint."""
    body = cyl(HEX_AF/math.sqrt(3),gap,at=(x,y,z),seg=6)
    if female_both_ends:
        body -= cyl(SHANK_R,FEMALE_DEPTH+1,at=(x,y,z-1))
    else:
        body += cyl(SHANK_R,STUD_L,at=(x,y,z-STUD_L))
    return body-cyl(SHANK_R,FEMALE_DEPTH+1,at=(x,y,z+gap-FEMALE_DEPTH))


def screw(x,y,*,bearing,up=False):
    # Smooth head envelope, with hex socket at the accessible end.
    head_z = bearing-HEAD_H if up else bearing
    socket_z = head_z-.4 if up else head_z+HEAD_H-1.
    head = cyl(HEAD_R,HEAD_H,at=(x,y,head_z))
    head -= cyl(1.5/math.sqrt(3),1.4,at=(x,y,socket_z),seg=6)
    return head+cyl(SHANK_R,SCREW_L,at=(x,y,bearing if up else bearing-SCREW_L))


def hardware():
    items = {}
    for i,(x,y) in enumerate(PI_HOLES,1):
        for tier,z,gap in TIERS:
            items[f'brass_{tier}_{i}'] = standoff(x,y,z,gap,female_both_ends=tier=='lower')
        items[f'washer_{i}'] = (cyl(WASHER_R,WASHER_H,at=(x,y,BEARING-WASHER_H))
                               -cyl(1.35,WASHER_H+2,at=(x,y,BEARING-WASHER_H-1)))
        _,seat,_ = bottom_fixing(x,y)
        items[f'pi_screw_{i}'] = screw(x,y,bearing=seat,up=True)
        items[f'stack_screw_{i}'] = screw(x,y,bearing=HAT_SEAT)
    items['tower_screw'] = self_tapper(*TIE,TOWER_SEAT,up=False)
    return items
