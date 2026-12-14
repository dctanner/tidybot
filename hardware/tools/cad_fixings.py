"""Installed M3 through fasteners. Shanks and heads are clearance envelopes."""
import build123d as b

from cad_common import cyl
from cad_wheels import FOOT_X, FOOT_Y
from datums import CASTER_PTS, DECK_POSTS
from params import (CASTER_MOUNT_Z, CASTER_PLATE_T, DECK_T, DECK_Z, FLOOR_TOP,
                    FLOOR_Z0, M3_NUT_AF, M3_NUT_H, WHEEL_NUT_LAND, WHEEL_LOCK_H, WHEEL_BOLT_L)


def nut(x, y, z, height=M3_NUT_H):
    # Flats parallel to X so the wheel nuts can slide into their inboard slots.
    # Bound even the locking collar with the full hex for clearance checking.
    blank = b.extrude(b.RegularPolygon(M3_NUT_AF/2, 6, major_radius=False), amount=height)
    return (blank - cyl(1.5, height)).translate((x, y, z))


def button(x, y, bearing, length, down=False):
    head = bearing if down else bearing-1.8
    tip = bearing-length if down else bearing
    return cyl(2.85,1.8,at=(x,y,head)) + cyl(1.5,length,at=(x,y,tip))


def bolted_joints():
    """(Screw, nut) pairs. Caster flange grip is an estimate; measure the kit."""
    return {
        'deck': [(button(x,y,DECK_Z+DECK_T,50,down=True), nut(x,y,FLOOR_Z0-M3_NUT_H))
                 for x,y in DECK_POSTS],
        'caster': [(button(x,y,CASTER_MOUNT_Z-1.6,6), nut(x,y,CASTER_MOUNT_Z+CASTER_PLATE_T))
                   for x,y in CASTER_PTS],
        'wheel': [(button(x,y,FLOOR_Z0,WHEEL_BOLT_L), nut(x,y,FLOOR_TOP+WHEEL_NUT_LAND,WHEEL_LOCK_H))
                  for x in (-FOOT_X,FOOT_X) for y in FOOT_Y],
    }
