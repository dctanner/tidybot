"""Chassis and camera wall, caster mount, electronics deck and DDSM210 mounts.

Robot coordinates, millimetres. Circular features are exact OCCT cylinders and
cones; planar hulls use sparse, explicit design vertices.
"""
from math import sqrt
from build123d import Axis, Edge, Wire, Face, Solid
from params import *
from datums import (CAMT,
                    CASTER_PTS, ANTITIP_HOLES, UPPER_POSTS, DECK_SLOTS)
from cad_common import box, cyl, rrect_prism, xf, union, hull_points, intersect, as_shape
from cad_wheels import FOOT_X, FOOT_Y, wheel_mount, wheel_floor_relief
from cad_gemini import camera_features
from cad_hat_mount import clips, clip_seats
from cad_locks import keyed_plate, floor_windows, nose_locators
from cad_hatch import pack_stop
from cad_hatch import stands as battery_stands, tray as build_battery_deck
from cad_shoulder import shoulder_tower_features, blend_foot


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


def rear_caster_boss():
    """Revolve a radiused socket into the floor. Cut the flange seat after fusion."""
    root, rim = CASTER_ROOT_R, CASTER_WALL
    radius = CASTER_RECESS_R + rim
    z0 = FLOOR_TOP
    z1 = CASTER_MOUNT_Z + CASTER_PLATE_T
    k = 1. - 1./sqrt(2.)
    def p(r,z):
        return (r, CASTER_Y, z)
    a = p(0,z0)
    b = p(radius+root,z0)
    c = p(radius,z0+root)
    d = p(radius,z1-rim)
    e = p(radius-rim,z1)
    f = p(0,z1)
    profile = Wire([
        Edge.make_line(a,b),
        Edge.make_three_point_arc(b,p(radius+root*k,z0+root*k),c),
        Edge.make_line(c,d),
        Edge.make_three_point_arc(d,p(radius-rim*k,z1-rim*k),e),
        Edge.make_line(e,f),Edge.make_line(f,a),
    ])
    return Solid.revolve(Face(profile),360,Axis(a,(0,0,1)))


def build_chassis(envelopes):
    """Four slide keys support the shelf outside the pack withdrawal path."""
    _, _, clip = _value(envelopes)
    floor = intersect(clip, box(-100, 100, -100, 100, FLOOR_Z0, FLOOR_TOP))
    floor = floor_windows(floor - wheel_floor_relief())
    solids = [floor, rear_caster_boss()]
    solids += battery_stands()
    body = intersect(union(solids), clip)
    tower_add, tower_cuts = shoulder_tower_features()
    body = blend_foot(union([body,tower_add]))
    body = union([body,*camera_features(),nose_locators()])
    hs = []
    for sx in (-1, 1):
        hs += [cyl(1.7, 10, 'z', (sx*FOOT_X, y, FLOOR_Z0-1)) for y in FOOT_Y]
    # Bambu Studio generates removable supports below this flat bearing face.
    hs.append(cyl(CASTER_RECESS_R, CASTER_MOUNT_Z-FLOOR_Z0+1, at=(0,CASTER_Y,FLOOR_Z0-1)))
    hs.extend(cyl(M3_PILOT_R, CASTER_PLATE_T+2, at=(x,y,CASTER_MOUNT_Z-1))
              for x,y in CASTER_PTS)
    hs += [cyl(1.25, 10, 'z', (x, y, FLOOR_Z0-1)) for x, y in ANTITIP_HOLES]   # #2-56 clearance
    return as_shape((body-union(hs)).cut(*tower_cuts))


def build_deck(envelopes):
    """Plate Z64..67 with four integral Pi seats to Z70."""
    _, _, clip = _value(envelopes)
    z0, z1 = DECK_Z, DECK_Z + DECK_T
    d = intersect(rrect_prism(-60.5, 60.5, -78.5, -17.5, 4.5, z0, z1), clip)
    d = clip_seats(keyed_plate(d, UPPER_POSTS, z0))
    # Open, ramped wire saddles on the unused right shoulder of the deck.
    # Leave a straight access gap between the opposed tips for the jacket.
    for y in (-70.,-60.):
        for s in (-1,1):
            profile = [(5,0),(5,6),(2,6),(2,4.8),(3.6,3),(3.6,0)]
            wire = Wire.make_polygon([(40+s*u,y-2,z1+v) for u,v in profile])
            d += Solid.extrude(Face(wire),(0,4,0))
    d = d - rrect_prism(-44, -10, -54, -44, 3, z0 - 1, z1 + 1)
    for xa, xb in DECK_SLOTS:
        d = d - rrect_prism(xa, xb, -40, -34, 2, z0 - 1, z1 + 1)
    return as_shape(d)


def build_parts(envelopes):
    """Return the individual prints in robot coordinates."""
    env = _value(envelopes)
    parts = {
        'chassis': build_chassis(env),
        'battery_deck': build_battery_deck(),
        'electronics_deck': build_deck(env),
        'battery_stop': pack_stop(),
        **clips(),
    }
    for side in ('left', 'right'):
        parts['wheel_mount_'+side] = wheel_mount(side)
    return parts
