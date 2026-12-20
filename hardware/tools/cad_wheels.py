"""Waveshare DDSM210 in robot mm. Only the removable stationary mounts print."""
from functools import lru_cache
import hashlib
import math
from pathlib import Path

import build123d as b
import numpy as np
from cad_common import box, cyl, union, xf, hull_points
from params import (AXLE_Y, AXLE_Z, WHEEL_MOUNT_X, WHEEL_R, GROUND, FLOOR_TOP,
                    M3_CLEAR_R, WHEEL_LOCK_H, WHEEL_NUT_LAND, WHEEL_NUT_SLOT,
                    WHEEL_STOP_DEPTH, WHEEL_STOP_LEAD_IN)

ROOT = Path(__file__).resolve().parents[1]
VENDOR_STEP = ROOT / 'cad/vendor/waveshare/ddsm210/DDSM210-20250219.step'
VENDOR_PROVENANCE = VENDOR_STEP.with_name('provenance.json')
WHEEL_RADIUS = WHEEL_R
GROUND_Z = GROUND
WHEEL_CENTER_X = WHEEL_MOUNT_X + 14.5  # midpoint of 20 mm tread, not cable or mounting flange
PLATE_T = 12.0
# Waveshare UGV Suspension (B), Profile Chassis (B).step, KA2.5*12.
# Overall length includes the head. The 90° flank meets the shank 1.2
# below the top; intersect its cone with the printed countersink to seat it.
KA_LENGTH, KA_R, KA_POINT = 12., 1.25, 3.
KA_HEAD_R, KA_HEAD_H = 1.83919, 1.2
RECESS_R, RECESS_DEPTH, CLEAR_R = 2.65, 4.8, 1.45
BACK_X = WHEEL_MOUNT_X - PLATE_T
SEAT_X = BACK_X + RECESS_DEPTH
KA_TOP_X = SEAT_X + RECESS_R - KA_R - KA_HEAD_H
PRINTABLE_IDS = ('wheel_mount_left', 'wheel_mount_right')
FOOT_X = WHEEL_MOUNT_X - 7
FOOT_Y = (AXLE_Y - 15, AXLE_Y + 15)
K = math.sqrt(3)/2
MOUNT_YZ = ((AXLE_Y, AXLE_Z+9.), (AXLE_Y-9*K, AXLE_Z-4.5), (AXLE_Y+9*K, AXLE_Z-4.5))


def handed(shape, side):
    if side not in ('left', 'right'):
        raise ValueError(side)
    return shape.mirror(b.Plane.YZ) if side == 'left' else shape


def robot_from_vendor(side):
    """Rigid STEP transform. Vendor +Y is inboard; mount face at vendor Y17.5.

    One pilot up, pigtail down. Turn the left motor 180° about vertical
    through the axle centre; never mirror the purchased component.
    """
    t = np.array([[0.,-1.,0.,WHEEL_MOUNT_X+17.5], [-K,0.,.5,AXLE_Y], [-.5,0.,-K,AXLE_Z], [0.,0.,0.,1.]])
    if side == 'right': return t
    if side != 'left': raise ValueError(side)
    return np.array([[-1.,0,0,0],[0,-1,0,2*AXLE_Y],[0,0,1,0],[0,0,0,1]]) @ t


@lru_cache(maxsize=1)
def _vendor():
    if hashlib.sha256(VENDOR_STEP.read_bytes()).hexdigest() != 'c4136a1ae86f03295759a842fb297b7903ce4b61777b8bf4de85d260ec2be028':
        raise ValueError('DDSM210 STEP differs from the pinned February 2025 source')
    return b.import_step(VENDOR_STEP)


BEND_R = 14.0              # provisional dressed centreline, not a vendor bend rating
JACKET_R = 3.2             # envelope, including allowance for the four conductors


@lru_cache(maxsize=2)
def dressed_lead(side):
    """Model the two flexible STEP jacket spans as a constant-length 90° bend.

    Retain the actual wire fanout (first 5.75 mm from the mounting face) and
    rigid connector. Bend the next 35 mm upward, retaining
    the developed length. No cut wires or scaling of the purchased connector.
    """
    t = robot_from_vendor(side)
    sign = 1 if side == 'right' else -1
    start = (t @ [4.775,23.25,8.27,1])[:3]
    tangent = np.array([-sign,0.,0.])
    up = np.array([0.,0.,1.])
    end = start + BEND_R * (tangent + up)
    arc = b.Edge.make_tangent_arc(start,tangent,end)
    # Vendor jacket is Ø3 with a flattened 4.67 mm fanout at the hub.
    # Reserve a 6.4 x 4 mm obround around the bend, Ø6.4 on the stem.
    plane = b.Plane(origin=start,x_dir=(0,1,0),z_dir=tangent)
    section = (plane * b.SlotOverall(2*JACKET_R,4.)).face()
    bend = b.Solid.sweep(section,arc)
    straight = 35. - math.pi*BEND_R/2
    stem = b.Solid.make_cylinder(JACKET_R,straight,b.Plane(origin=end,z_dir=up))
    old_base = (t @ [4.775,58.25,8.27,1])[:3]
    new_base = end + straight*up
    plug = xf(_vendor().solids()[11],t).rotate(b.Axis(old_base,np.cross(tangent,up)),90)
    return b.Compound(children=[bend+stem,plug.translate(tuple(new_base-old_base))])


@lru_cache(maxsize=8)
def purchased_wheel(side='right', group='all'):
    """Robot-frame shapes; tessellate 'rotor' for the revolute wheel link and
    'stationary' for chassis. 'all' includes both in the installed/dressed
    pose. 'vendor_straight' returns the original completely rigid vendor STEP.
    """
    bodies = _vendor().solids()
    if len(bodies) != 14: raise ValueError('Unexpected DDSM210 assembly')
    if group == 'all':
        return b.Compound(children=[purchased_wheel(side,'rotor'), purchased_wheel(side,'stationary')])
    ids = {'rotor': (1,12,13), 'stationary': (0,*range(2,9)), 'vendor_straight': range(14)}[group]
    shape = xf(b.Compound(children=[bodies[i] for i in ids]), robot_from_vendor(side))
    return b.Compound(children=[shape,dressed_lead(side)]) if group == 'stationary' else shape


def rotation_reservation(side='right', radial_allowance=.5, axial_allowance=.5):
    """Bound all rotating faces, with unmeasured runout/assembly allowance."""
    tread = cyl(WHEEL_R+radial_allowance,20+2*axial_allowance,'x',
                (WHEEL_CENTER_X-10-axial_allowance,AXLE_Y,AXLE_Z))
    cover = cyl(32.75+radial_allowance,6.65+2*axial_allowance,'x',
                (WHEEL_MOUNT_X+3.35-axial_allowance,AXLE_Y,AXLE_Z))
    return handed(tread+cover, side)


def hub_stop(direction):
    """The two long flats in the vendor STEP are 8.5 mm from the axis.

    Local u is normal to an upper flat, v runs uphill toward the apex.
    Seat both ribs on the flats nominally, not on the radiused corners.
    """
    # Keep insertion clearance at the tips only. A gap along the whole
    # slope would give twice that much vertical play before taking load.
    depth = WHEEL_STOP_DEPTH
    section = [(0.,8.5), (depth-.4,8.5), (depth,8.5+WHEEL_STOP_LEAD_IN),
               (depth,10.5), (0.,10.5)]
    return hull_points([(WHEEL_MOUNT_X+dx, AXLE_Y+direction*(K*u-.5*v), AXLE_Z+.5*u+K*v)
                        for dx,u in section for v in (-6.5,6.5)])


def taper(x, y, z, r0, r1, length):
    return b.Solid.make_cone(r0, r1, length, b.Plane(origin=(x,y,z),z_dir=(1,0,0)))


def hub_screw(y,z):
    """Right-side smooth envelope, ignoring the drive recess, edge roll and threads."""
    neck = KA_TOP_X+KA_HEAD_H
    cone = KA_HEAD_R-KA_R
    tip = KA_TOP_X+KA_LENGTH
    return (cyl(KA_HEAD_R,KA_HEAD_H-cone,'x',(KA_TOP_X,y,z))
            + taper(neck-cone,y,z,KA_HEAD_R,KA_R,cone)
            + cyl(KA_R,tip-KA_POINT-neck,'x',(neck,y,z))
            + taper(tip-KA_POINT,y,z,KA_R,0.,KA_POINT))


def wheel_mount(side):
    """Flat inboard back on the bed. Full-depth web ties the two feet
    together. Recesses transition to the clearance bores at 45° for FDM.
    """
    x = WHEEL_MOUNT_X
    back = BACK_X
    plate = box(back,x,AXLE_Y-14,AXLE_Y+14,FLOOR_TOP,AXLE_Z+13)
    for y in FOOT_Y:
        foot = box(back,x,y-5,y+5,FLOOR_TOP,FLOOR_TOP+8.5)
        plate = plate+foot
    for direction in (-1,1):
        plate += hub_stop(direction)
    # Slip the lead in from below before bolting down the feet. Chamfer
    # the slot shoulders to retain stock around the lower countersinks.
    relief = [(-4.4,-14),(-4.4,-7),(-2.6,-4.5),(2.6,-4.5),(4.4,-7),(4.4,-14)]
    wire = b.Wire.make_polygon([(back-1,AXLE_Y+y,AXLE_Z+z) for y,z in relief])
    plate -= b.Solid.extrude(b.Face(wire),(PLATE_T+2,0,0))
    for y,z in MOUNT_YZ:
        seat = (cyl(RECESS_R,RECESS_DEPTH+1,'x',(back-1,y,z))
                + taper(SEAT_X,y,z,RECESS_R,CLEAR_R,RECESS_R-CLEAR_R)
                + cyl(CLEAR_R,x-SEAT_X-RECESS_R+CLEAR_R+1,'x',(SEAT_X+RECESS_R-CLEAR_R,y,z)))
        plate -= seat
    for y in FOOT_Y:
        # Side-load a DIN 985 locknut, metal face against the printed land.
        half = WHEEL_NUT_SLOT/2
        seat = FLOOR_TOP+WHEEL_NUT_LAND
        plate -= box(back-1, FOOT_X+3.5, y-half, y+half, seat, seat+WHEEL_LOCK_H+.35)
        z0,z1 = FLOOR_TOP-1,FLOOR_TOP+10
        bore = cyl(M3_CLEAR_R,z1-z0,'z',(FOOT_X,y,z0))
        d=M3_CLEAR_R/math.sqrt(2)
        roof=hull_points([(FOOT_X+dx,y+dy,z) for dx,dy in [(d,-d),(2*d,0),(d,d)] for z in (z0,z1)])
        plate -= bore + roof
    return handed(plate,side)


def wheel_floor_relief():
    """Through-notches for both moving wheels, clear beyond their full width."""
    # Keep 1.3 mm of floor beside the recessed Pi screw without entering
    # the wheel allowance (rotor cover starts 2.85 mm out from the seat).
    right = cyl(WHEEL_R+2,60,'x',(WHEEL_MOUNT_X+2.,AXLE_Y,AXLE_Z))
    return union((right, handed(right,'left')))
