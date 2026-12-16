"""M3 buttons and wheel locknuts. Smooth clearance gauges, not thread models."""
from build123d import Axis, RegularPolygon, extrude
from cad_common import cyl
from cad_wheels import FOOT_X, FOOT_Y
from datums import CASTER_PTS
from params import (CASTER_MOUNT_Z, FLOOR_Z0, WRIST_ARM_Y, WRIST_ARM_Z,
                    WRIST_SCREW_LAND, BUTTON_LENGTH, FLOOR_TOP, M3_NUT_AF,
                    WHEEL_NUT_LAND, WHEEL_LOCK_H, WHEEL_BOLT_L)


def button(x, y, bearing, length=BUTTON_LENGTH):
    return cyl(2.85,1.8,at=(x,y,bearing-1.8)) + cyl(1.5,length,at=(x,y,bearing))


def caster_screws():
    """Estimated 1.6 mm caster flange grip; measure the kit."""
    return [button(x,y,CASTER_MOUNT_Z-1.6) for x,y in CASTER_PTS]


def wheel_joints():
    """Floor through-bolts with side-loaded locknuts; full hex bounds the collar."""
    nut = extrude(RegularPolygon(M3_NUT_AF/2,6,major_radius=False),amount=WHEEL_LOCK_H)
    nut -= cyl(1.5,WHEEL_LOCK_H)
    return [(button(x,y,FLOOR_Z0,WHEEL_BOLT_L),nut.translate((x,y,FLOOR_TOP+WHEEL_NUT_LAND)))
            for x in (-FOOT_X,FOOT_X) for y in FOOT_Y]


def wrist_screws(length=BUTTON_LENGTH):
    """In the wrist holder frame: tips in the follower, threads in the saddle."""
    blank=button(0,0,0,length).rotate(Axis.Y,90)
    return [blank.translate((-WRIST_SCREW_LAND,WRIST_ARM_Y,z)) for z in WRIST_ARM_Z]
