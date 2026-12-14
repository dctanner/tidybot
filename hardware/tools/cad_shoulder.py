"""Integral shoulder tower merged directly onto the white/chalk PETG chassis.

Replaces the stock SO-101 base, shoulder_pan servo, Rotation_Pitch cradle,
Motor_holder_SO101_Base sleeve and any bolted shoulder joint with a single
continuous tower grown straight out of the chassis floor. Transverse root webs
and four 45-degree longitudinal floor ribs stiffen the floor fore
and aft. The STS3215 shoulder_lift servo drops directly into an analytic pocket
and bolts through four 2.2 mm clamp lands with its supplied M2 screws. An
internal hollow stem and 41-degree chute route the arm servo lead and wrist
camera cable straight from the servo's -X connector bay out the rear gabled arch
toward the HAT and Pi. Prints floor-down with zero supports and no flat internal
ceilings.
"""
import math

import build123d as b
import numpy as np

import datums as ref
from params import *
from cad_common import box, cyl, rrect_prism, rrect_wire, xf, union, hull_points
from cad_vendor import load_source


def placed_vendor(name, mesh_name, link, pose):
    for origin, filename in ref.U.links[link]:
        if filename.endswith(mesh_name + ".stl"):
            return xf(load_source(name), pose[link] @ origin)
    raise KeyError(mesh_name)


def upper_arm_relief():
    """Cylindrical clearance scoop around the shoulder_lift axis across the full collar width."""
    _, y, z = ref.LIFT
    x0, x1 = ref.INSERT_PLAN[:2]
    return cyl(12.0 + RELIEF_GAP, (x1 - x0) + 4.0, "x", (x0 - 2.0, y, z))


# Lower four M2 mounting-hole axes of the STS3215 shoulder_lift servo, expressed
# relative to the motor-holder datum box so they track datums.T_ZERO exactly:
# (side, dy from HOLDER_BOUNDS min Y, dz from HOLDER_BOUNDS min Z).
SERVO_SCREWS = [
    (-1, 7.647, 11.400),
    (-1, 28.147, 11.400),
    (1, 7.647, 15.200),
    (1, 28.147, 15.200),
]
SCREW_CLEARANCE_R = 1.1       # Ø2.2 mm M2 clearance bore through the 2.2 mm clamp land
SCREW_ACCESS_R = 2.3          # Ø4.6 mm teardrop counterbore / driver access bore

# Offset the nominal STS3215 flanges (X) and case walls (Y) equally on both sides.
POCKET_X = (-15.16 - SERVO_SIDE_GAP, 16.64 + SERVO_SIDE_GAP)
POCKET_Y = (1.60 - SERVO_SIDE_GAP, 26.40 + SERVO_SIDE_GAP)
RIB_RELIEF_X = (16.0, 18.30)      # clears the +X central rib (X=17.74, Y=7.0..21.0)
RIB_RELIEF_Y = (6.50, 21.50)
BULGE_RELIEF_X = (-17.40, -14.5)  # clears the -X electronics cover (X=-16.96, Y=4.8..23.2, Z>=96.85)
BULGE_RELIEF_Y = (4.55, 23.45)
BULGE_RELIEF_Z = 96.60
BAY_OPEN_Z = 98.8                 # above -X screw teardrop peaks (97.20) for full 3-pin plug room
BAY_OPEN_Y = (4.6, 23.4)
CHUTE_Z0 = 56.0                   # start of 41-degree internal cable chute (zero bridges)
REAR_ARCH_Z0 = FLOOR_TOP + 3.0    # bottom of 22 mm rear gabled cable arch (Z=26.0..49.0)


def servo_screw_axes():
    """(side, y, z) of the four lower M2 mounting screws into the shoulder_lift servo."""
    hb = ref.HOLDER_BOUNDS
    return [(side, hb[0][1] + dy, hb[0][2] + dz) for side, dy, dz in SERVO_SCREWS]


def _roofed_x(profile, x0, length, yc, zc):
    """Horizontal (X-axis) cut with a 45-degree roof for floor-down printing."""
    return hull_points([(x, yc + dy, zc + dz) for x in (x0, x0 + length) for dy, dz in profile])


def _teardrop_x(r, x0, length, yc, zc):
    k = r / math.sqrt(2)
    return union([cyl(r, length, "x", (x0, yc, zc)),
                  _roofed_x([(-k, k), (k, k), (0, 2 * k)], x0, length, yc, zc)])


def roof_slab(x0, x1, y0, y1, radius, bottom, edge=0):
    low = rrect_wire(x0, x1, y0, y1, radius, bottom)
    # A shear maps a horizontal plan wire onto the roof plane while keeping
    # XY dimensions unchanged. It is analytic geometry, not STL reconstruction.
    shear = np.eye(4)
    shear[2, 1] = -math.tan(THETA)
    shear[2, 3] = roof_z(0) - edge
    rim = rrect_wire(x0, x1, y0, y1, radius).transform_geometry(b.Matrix(shear.tolist()))
    lower = b.Solid.make_loft([low, rim], ruled=True)
    if not edge:
        return lower
    shear[2, 3] = roof_z(0)
    top = rrect_wire(x0 + edge, x1 - edge, y0 + edge, y1 - edge,
                     max(0.5, radius - edge)).transform_geometry(b.Matrix(shear.tolist()))
    return union([lower, b.Solid.make_loft([rim, top], ruled=True)])


def shoulder_tower_features():
    """Return (additive_solid, subtractive_cuts) for the chassis-integrated shoulder tower."""
    x0, x1, y0, y1 = ref.INSERT_PLAN
    hx0, hx1 = HOUSING_X
    sx0, sx1 = -POST_HW, POST_HW
    sy0, sy1 = STEM_Y
    fz0, fz1 = FLARE_Z

    # 1. Outer tower body growing straight out of the chassis floor (Z=23..roof_z).
    stem = rrect_prism(sx0, sx1, sy0, sy1, 6.0, FLOOR_TOP - 0.5, fz0)
    flare = b.Solid.make_loft([
        rrect_wire(sx0, sx1, sy0, sy1, 6.0, fz0),
        rrect_wire(hx0, hx1, y0, y1, 7.0, fz1),
    ], ruled=True)
    housing = rrect_prism(hx0, hx1, y0, y1, 7.0, fz1, CORNICE_Z)
    cornice = b.Solid.make_loft([
        rrect_wire(hx0, hx1, y0, y1, 7.0, CORNICE_Z),
        rrect_wire(x0, x1, y0, y1, POD_R, COLLAR_Z),
    ], ruled=True)
    collar = roof_slab(x0, x1, y0, y1, POD_R, COLLAR_Z, POD_EDGE)

    # Root webs and four longitudinal gussets stiffen the independent tower base.
    ties = []
    for sx in (-1, 1):
        xa, xb = sorted([sx * 14.5, sx * 19.5])
        ties.append(box(xa, xb, 18.0, 28.5, FLOOR_TOP - 0.5, 40.0))
        ties.append(box(xa, xb, -4.5, 2.0, FLOOR_TOP - 0.5, FLOOR_TOP + 4.0))
        ga, gb = sorted([sx * 11.2, sx * 14.4])
        ties.append(hull_points([
            (x, py, pz) for x in (ga, gb)
            for py, pz in [(-12.5, FLOOR_TOP - 0.5), (sy0 + 1.5, FLOOR_TOP - 0.5),
                           (-12.5, FLOOR_TOP + 2.0), (sy0 + 1.5, FLOOR_TOP + 2.0 + (sy0 + 1.5 + 12.5))]
        ]))
        ties.append(hull_points([
            (x, py, pz) for x in (ga, gb)
            for py, pz in [(sy1 - 1.5, FLOOR_TOP - 0.5), (40.5, FLOOR_TOP - 0.5),
                           (40.5, FLOOR_TOP + 2.0), (sy1 - 1.5, FLOOR_TOP + 2.0 + (40.5 - (sy1 - 1.5)))]
        ]))

    additive = union([stem, flare, housing, cornice, collar] + ties)

    # 3. Internal hollow cable chase: starts at FLOOR_TOP (solid floor Z=20..23 below),
    #    transitions through a 41-degree chute to the -X connector bay. Zero flat ceilings.
    cav_x0, cav_x1 = sx0 + STEM_WALL, sx1 - STEM_WALL
    cav_y0, cav_y1 = sy0 + STEM_WALL, sy1 - STEM_WALL
    bx0, bx1 = CABLE_BAY_X
    by0, by1 = CABLE_BAY_Y

    lower_cav = rrect_prism(cav_x0, cav_x1, cav_y0, cav_y1, 3.0, FLOOR_TOP, CHUTE_Z0)
    chute = b.Solid.make_loft([
        rrect_wire(cav_x0, cav_x1, cav_y0, cav_y1, 3.0, CHUTE_Z0),
        rrect_wire(bx0, bx1, by0, by1, 2.0, SERVO_FLOOR_Z),
    ], ruled=True)
    bay_low = rrect_prism(bx0, bx1, by0, by1, 2.0, SERVO_FLOOR_Z, 130.0)
    bay_hi = box(bx0, -14.5, *BAY_OPEN_Y, BAY_OPEN_Z, 130.0)
    rear_arch = hull_points([
        (x, y, z) for y in (sy0 - 2.0, cav_y0 + 2.0)
        for x, z in [(-11.0, REAR_ARCH_Z0), (11.0, REAR_ARCH_Z0),
                     (11.0, REAR_ARCH_Z0 + 12.0), (0.0, REAR_ARCH_Z0 + 23.0), (-11.0, REAR_ARCH_Z0 + 12.0)]
    ])

    # 4. Direct STS3215 servo pocket with reliefs for the +X central rib and -X cover bulge.
    pocket_main = box(*POCKET_X, *POCKET_Y, SERVO_FLOOR_Z, 130.0)
    pocket_r_rib = box(*RIB_RELIEF_X, *RIB_RELIEF_Y, SERVO_FLOOR_Z, 130.0)
    pocket_l_bulge = union([
        box(*BULGE_RELIEF_X, *BULGE_RELIEF_Y, BULGE_RELIEF_Z, 130.0),
        box(-21.0, -14.5, by0, by1, BULGE_RELIEF_Z, 130.0),
    ])

    # 5. Four direct M2 servo screw holes (2.2 mm clamp land + Ø4.6 mm teardrop access bore).
    screw_cuts = []
    for side, y, z in servo_screw_axes():
        if side < 0:
            x_land_out = POCKET_X[0] - SERVO_LAND_T
            screw_cuts.append(_teardrop_x(SCREW_CLEARANCE_R, x_land_out - 0.5, SERVO_LAND_T + 1.5, y, z))
            screw_cuts.append(_teardrop_x(SCREW_ACCESS_R, x0 - 2.0, x_land_out - (x0 - 2.0), y, z))
        else:
            x_land_out = POCKET_X[1] + SERVO_LAND_T
            screw_cuts.append(_teardrop_x(SCREW_CLEARANCE_R, POCKET_X[1] - 1.0, SERVO_LAND_T + 1.5, y, z))
            screw_cuts.append(_teardrop_x(SCREW_ACCESS_R, x_land_out, (x1 + 2.0) - x_land_out, y, z))

    cuts = [union([lower_cav, chute, bay_low]), bay_hi, rear_arch,
            pocket_main, pocket_r_rib, pocket_l_bulge, upper_arm_relief(), *screw_cuts]
    return additive, cuts
