"""Chassis, caster mount, electronics deck, Gemini arms, DDSM210 mounts.

Robot coordinates, millimetres. Circular features are exact OCCT cylinders and
cones; planar hulls use sparse, explicit design vertices. Callers inject the
shell envelopes and boss solids.
"""
import math
import numpy as np
from build123d import Axis
from params import *
from datums import (CAMT,
                    BRACKET_BOSS_X, BRACKET_BOSS_Z, BRACKET_TRIM_Y,
                    CASTER_PTS, CASTER_LEGS, CASTER_LEG_R, ANTITIP_HOLES,
                    DECK_POSTS, DECK_SLOTS)
from cad_common import box, cyl, rrect_prism, xf, union, hull_points, intersect, as_shape
from cad_wheels import FOOT_X, FOOT_Y, wheel_mount, wheel_floor_relief
from cad_gemini import teardrop, CAMERA_GRIP, split_arms
from cad_pi5 import PI_HOLES, PI_SEAT
from cad_hatch import stands as battery_stands, tray as build_battery_deck
from cad_shoulder import shoulder_tower_features


def _value(value):
    return value() if callable(value) else value


def camera_envelope():
    """Gemini 335 body envelope: 90 x 25 x 30 mm with R5 edges."""
    return xf(rrect_prism(-CAM['w']/2, CAM['w']/2, -CAM['h']/2,
                          CAM['h']/2, 5, -CAM['d'], 0), CAMT)


def caster_envelopes():
    """Both ball casters as simple solids of revolution at their mount faces (not vendor CAD)."""
    rear = cyl(17.3, 7.5, 'z', (0, CASTER_Y, CASTER_MOUNT_Z - 7.5)) + cyl(
        15.8, CASTER_H - 7.5, 'z', (0, CASTER_Y, CASTER_MOUNT_Z - CASTER_H))
    front = cyl(11.6, ANTITIP_H, 'z', (0, ANTITIP_Y, ANTITIP_MOUNT_Z - ANTITIP_H))
    return dict(rear_caster=rear, front_caster=front)


def build_chassis(boss_pts, envelopes, bracket_bosses, shell_boss_keepout):
    """Four short chassis seats support both decks on common axes."""
    _, _, clip = _value(envelopes)
    floor = intersect(clip, box(-100, 100, -100, 100, FLOOR_Z0, FLOOR_TOP))
    floor = floor - wheel_floor_relief()
    solids = [floor]
    solids += battery_stands()
    body = intersect(union(solids), clip)
    tower_add, tower_cuts = shoulder_tower_features()
    body = union([body, tower_add])
    through = list(boss_pts) + list(CASTER_LEGS)
    hs = [cyl(M3_CLEAR_R, 10, 'z', (x, y, FLOOR_Z0-1)) for x, y in through]
    # M3 × 50 through both decks and the floor, with accessible nuts below.
    hs += [cyl(M3_CLEAR_R, DECK_Z-FLOOR_Z0, at=(x,y,FLOOR_Z0-1)) for x,y in DECK_POSTS]
    hs += [cyl(3.4, 10, 'z', (x, y, FLOOR_Z0-1)) for x, y in _value(bracket_bosses)[2]]
    for sx in (-1, 1):
        hs += [cyl(1.7, 10, 'z', (sx*FOOT_X, y, FLOOR_Z0-1)) for y in FOOT_Y]
    hs.append(cyl(17.6, 10, 'z', (0, CASTER_Y, FLOOR_Z0-1)))             # the rear caster passes through
    hs += [cyl(1.25, 10, 'z', (x, y, FLOOR_Z0-1)) for x, y in ANTITIP_HOLES]   # #2-56 clearance
    keep = [camera_envelope(), _value(shell_boss_keepout)]
    return as_shape((body-union(hs)-union(keep)).cut(*tower_cuts))


def build_caster_mount():
    """Rear caster mount: a disc on three short legs, screwed to the floor from below.

    The caster's flange bears on the underside of the disc (Z = CASTER_MOUNT_Z), inside the floor's
    caster hole. Printed disc-down, legs up, so the ceiling the caster needs is the first layer.
    """
    z0, z1 = CASTER_MOUNT_Z, CASTER_MOUNT_Z + CASTER_PLATE_T
    assert z1 - FLOOR_TOP >= 5.5  # M3 × 8 less 3 mm floor, plus end clearance
    parts = [cyl(17.6, z1-z0, 'z', (0, CASTER_Y, z0))]
    for x, y in CASTER_LEGS:
        angle = math.degrees(math.atan2(y-CASTER_Y, x))
        arm = box(0, CASTER_LEG_R, -4.5, 4.5, z0, z1).rotate(Axis.Z, angle).translate((0, CASTER_Y, 0))
        parts += [arm, cyl(4.5, z1-FLOOR_TOP, 'z', (x, y, FLOOR_TOP))]
    m = union(parts)
    for x, y in CASTER_LEGS:      # 5 mm of direct thread above the chassis
        m = m - cyl(M3_PILOT_R, z1-FLOOR_TOP+1, 'z', (x, y, FLOOR_TOP-0.5))
    for x, y in CASTER_PTS:       # M3 × 6 through the caster base, nuts on top
        m = m - cyl(M3_CLEAR_R, CASTER_PLATE_T+2, 'z', (x, y, z0-1))
    return m


def _box_corners(x0, x1, y0, y1, z0, z1, transform=None):
    points = np.array([(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)])
    if transform is not None:
        points = points @ transform[:3, :3].T + transform[:3, 3]
    return points.tolist()


def build_gemini_arms(envelopes, bracket_bosses, shell_boss_keepout):
    """Two separate arms from the camera's rear M3 pair down to the front-panel bosses."""
    _, inner, _ = _value(envelopes)
    shift = np.eye(4)
    shift[2, 3] = -CAM['d']
    tb = CAMT @ shift
    # One flat back face doubles as the screw seat; no thin recessed lip.
    plate = xf(box(-31, 31, -12.5, 12.5, -CAMERA_GRIP, 0), tb)
    holes = union([xf(teardrop(1.7, 12, x, 0, -8, -np.sign(x)), tb)
                   for x in (-22.5, 22.5)])
    parts = [plate]
    zt = FLOOR_TOP+0.2
    for sx in (-1, 1):
        xa, xb = sorted([sx*(BRACKET_BOSS_X-5), sx*(BRACKET_BOSS_X+5)])
        web = box(xa, xb, 44, 50, zt, 53.5)
        # Hull of two explicit rectangular design boxes.
        link = hull_points(_box_corners(xa, xb, -12.5, -6, -CAMERA_GRIP, 0, tb) +
                           _box_corners(xa, xb, 44, 50, 50, 53.5))
        tab = box(xa, xb, 44, 70, zt, BRACKET_BOSS_Z)
        parts += [web, link, tab]
    b = intersect(intersect(union(parts), inner.translate((0, 0.5, 0))), inner.translate((0, -0.5, 0)))
    b = intersect(b, box(-100, 100, BRACKET_TRIM_Y, 200, 0, 200))
    b = b - holes - camera_envelope() - _value(shell_boss_keepout)
    for x, y in _value(bracket_bosses)[2]:
        b = b - teardrop(1.7, 10, x, y, FLOOR_Z0, -np.sign(x))
    return split_arms(b)


def build_deck(envelopes):
    """Plate Z64..67 with four integral Pi seats to Z70."""
    _, _, clip = _value(envelopes)
    z0, z1 = DECK_Z, DECK_Z + DECK_T
    d = intersect(rrect_prism(-60.5, 60.5, -78.5, -17.5, 4.5, z0, z1), clip)
    # Bearing ears carry the outboard screws; Pi hole positions do not move.
    for x,y in DECK_POSTS:
        d += box(*sorted((x, x*.93)),y-4.5,y+4.5,z0,z1)+cyl(4.5,DECK_T,at=(x,y,z0))
    for x, y in DECK_POSTS:
        d = d - cyl(1.7, 10, 'z', (x, y, z0 - 1))
    for x, y in PI_HOLES:
        d += cyl(2.5, PI_SEAT-z1, at=(x, y, z1))
        d = d - cyl(1.4, 10, 'z', (x, y, z0 - 1))
    d = d - rrect_prism(-44, -10, -54, -44, 3, z0 - 1, z1 + 1)
    for xa, xb in DECK_SLOTS:
        d = d - rrect_prism(xa, xb, -40, -34, 2, z0 - 1, z1 + 1)
    return as_shape(d)


def build_parts(envelopes, shell_bosses, bracket_bosses, shell_boss_keepout):
    """Return these printable parts; arguments may be values or callables.

    envelopes -> (outer, inner, clip); bosses -> (solid, bore_solid, xy_points);
    shell_boss_keepout -> solid. All inputs and results use robot coordinates.
    """
    env = _value(envelopes)
    sb, bb, keep = _value(shell_bosses), _value(bracket_bosses), _value(shell_boss_keepout)
    parts = {
        'chassis': build_chassis(sb[2], env, bb, keep),
        'caster_mount': build_caster_mount(),
        'battery_deck': build_battery_deck(),
        'electronics_deck': build_deck(env),
    }
    parts.update(build_gemini_arms(env, bb, keep))
    for side in ('left', 'right'):
        parts['wheel_mount_'+side] = wheel_mount(side)
    return parts
