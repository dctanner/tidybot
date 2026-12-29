"""Fastener envelopes. Nominal major diameter, no thread helix or torque model."""
from build123d import Axis, RegularPolygon, extrude, Solid, Plane
from cad_common import cyl
from cad_wheels import FOOT_X, FOOT_Y
from datums import CASTER_PTS
from params import (CASTER_MOUNT_Z, FLOOR_Z0, WRIST_ARM_Y, WRIST_ARM_Z,
                    WRIST_SCREW_LAND, BUTTON_LENGTH, FLOOR_TOP, M3_NUT_AF,
                    WHEEL_NUT_LAND, WHEEL_LOCK_H, WHEEL_BOLT_L,
                    TAP_L, TAP_D, TAP_HEAD_R, TAP_HEAD_H, CASTER_GRIP,
                    CASTER_SEAT_R, CASTER_SEAT_T)


def button(x, y, bearing, length=BUTTON_LENGTH):
    return cyl(2.85,1.8,at=(x,y,bearing-1.8)) + cyl(1.5,length,at=(x,y,bearing))


def countersink(x,y,flush,*,up):
    """90° cone, truncated by the clearance bore when subtracted."""
    return Solid.make_cone(TAP_HEAD_R,TAP_D/2,TAP_HEAD_H,
                            Plane(origin=(x,y,flush),z_dir=(0,0,1 if up else -1)))


def self_tapper(x,y,flush,*,up):
    """3 × 8 K30 plastic screw; flat top to tip. Nominal major envelope."""
    return (countersink(x,y,flush,up=up)
            + cyl(TAP_D/2,TAP_L,at=(x,y,flush if up else flush-TAP_L)))


def caster_seats():
    """Provisional metal finishing washers, not printed or part of the caster."""
    face = CASTER_MOUNT_Z-CASTER_GRIP-CASTER_SEAT_T
    return [cyl(CASTER_SEAT_R,CASTER_SEAT_T,at=(x,y,face))
            -cyl(1.6,CASTER_SEAT_T+2,at=(x,y,face-1))
            -countersink(x,y,face,up=True) for x,y in CASTER_PTS]


def caster_screws():
    return [self_tapper(x,y,CASTER_MOUNT_Z-CASTER_GRIP-CASTER_SEAT_T,up=True)
            for x,y in CASTER_PTS]


def wheel_joints():
    """Floor through-bolts with side-loaded locknuts; full hex bounds the collar."""
    nut = extrude(RegularPolygon(M3_NUT_AF/2,6,major_radius=False),amount=WHEEL_LOCK_H)
    nut -= cyl(1.5,WHEEL_LOCK_H)
    return [(button(x,y,FLOOR_Z0,WHEEL_BOLT_L),nut.translate((x,y,FLOOR_TOP+WHEEL_NUT_LAND)))
            for x in (-FOOT_X,FOOT_X) for y in FOOT_Y]


def wrist_screws(length=BUTTON_LENGTH):
    """In the holder frame: M3 clearance through the flange, threads in the idler."""
    blank=button(0,0,0,length).rotate(Axis.Y,90)
    return [blank.translate((-WRIST_SCREW_LAND,WRIST_ARM_Y,z)) for z in WRIST_ARM_Z]
