"""Integral shoulder tower merged directly onto the white/chalk PETG chassis.

Replaces the stock SO-101 base, shoulder_pan servo, Rotation_Pitch cradle,
Motor_holder_SO101_Base sleeve and any bolted shoulder joint with a single
continuous tapered tower with diagonal webs and a radiused foot.
The STS3215 shoulder_lift servo drops directly into an analytic pocket
and bolts through four 2.2 mm clamp lands with its supplied M2 screws.
The leads exit an open notch at robot +X and run outside the tower. The hollow
core has a pitched ceiling beneath the full servo seat.
"""
import math

import build123d as b

import datums as ref
from params import *
from cad_common import box, cyl, rrect_prism, rrect_wire, xf, union, hull_points
from cad_vendor import load_source
from cad_tower_skin import tower_skin


def placed_vendor(name, mesh_name, link, pose):
    for origin, filename in ref.U.links[link]:
        if filename.endswith(mesh_name + ".stl"):
            return xf(load_source(name), pose[link] @ origin)
    raise KeyError(mesh_name)


def tower_to_robot(shape):
    """Place a tower feature or matching roof cut/return in robot coordinates."""
    return xf(shape, ref.ROBOT_FROM_TOWER)


# Tower frame throughout construction. Lower STS3215 M2 screws are
# (side, dy from holder min Y, dz from holder min Z).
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
BULGE_RELIEF_X = (-17.40, -14.5)  # clears the local -X electronics cover
BULGE_RELIEF_Y = (4.55, 23.45)
BULGE_RELIEF_Z = 96.60 + LIFT_RAISE


def servo_screw_axes():
    """(side, y, z) of the four lower M2 mounting screws in the tower frame."""
    hb = ref.TOWER_HOLDER_BOUNDS
    return [(side, hb[0][1] + dy, hb[0][2] + dz) for side, dy, dz in SERVO_SCREWS]


def _roofed_x(profile, x0, length, yc, zc):
    """Horizontal (X-axis) cut with a 45-degree roof for floor-down printing."""
    return hull_points([(x, yc + dy, zc + dz) for x in (x0, x0 + length) for dy, dz in profile])


def _teardrop_x(r, x0, length, yc, zc):
    k = r / math.sqrt(2)
    return union([cyl(r, length, "x", (x0, yc, zc)),
                  _roofed_x([(-k, k), (k, k), (0, 2 * k)], x0, length, yc, zc)])


def truss_windows():
    """Stacked X webs with a closed upper skin facing the electronics deck."""
    p, w = TOWER_LOCAL_Y, TRUSS_HALF
    profiles = [
        [(-w,29), (w,29), (0,29+1.1*w)],
        [(0,46), (w,56.5), (0,67), (-w,56.5)],
        [(0,73), (5.5,79.5), (0,86), (-5.5,79.5)],
    ]
    for z in (42.5,70.):
        for u in (-w,w):
            profiles.append([(u,z-8.5), (u*0.26,z), (u,z+8.5)])
    for profile in profiles:
        wire = b.Wire.make_polygon([(-35,p+y,z) for y,z in profile])
        tool = b.Solid.extrude(b.Face(wire), (70,0,0))
        yield tool.fillet(TRUSS_RADIUS, tool.edges().filter_by(b.Axis.X))

        # In the upper storeys stop in the cavity.
        through = max(z for x,z in profile) < 52
        if min(z for x,z in profile) >= 73:
            continue
        wire = b.Wire.make_polygon([(x,-15,z) for x,z in profile])
        if through and max(z for x,z in profile)>44:
            # Keep the lower pair of returns short on the closed side.
            extra = b.Wire.make_polygon([((x+math.copysign(4.,x))*.7,14,39.5+(z-42.5)*.65)
                                         for x,z in profile])
            front = b.Solid.extrude(b.Face(extra),(0,35,0))
            yield front.fillet(TRUSS_RADIUS,front.edges().filter_by(b.Axis.Y))
            through = False
        # Clear the front skin without continuing through the nearest Pi tube.
        tool = b.Solid.extrude(b.Face(wire), (0,51 if through else 23,0))
        yield tool.fillet(TRUSS_RADIUS, tool.edges().filter_by(b.Axis.Y))


def vaulted_core():
    """A hollow frame capped by two slopes under the unbroken servo floor."""
    t = STEM_WALL
    x = POST_HW - t
    y0, y1 = STEM_Y
    w = TOWER_BELT_HW - t
    v0, v1 = TOWER_BELT_Y
    core = b.Solid.make_loft([
        rrect_wire(-x,x,y0+t,y1-t,6.-t,FLOOR_TOP),
        rrect_wire(-x,x,y0+t,y1-t,6.-t,STEM_TOP),
        rrect_wire(-w,w,v0+t,v1-t,6.5-t,TOWER_BELT_Z),
        rrect_wire(-16.65,16.65,1.8,26.2,3.,TOWER_WAIST_Z),
        rrect_wire(-16.,16.,4.,24.,2.,SERVO_FLOOR_Z),
    ], ruled=True)
    gable = hull_points([(x,y,h) for x in (-45.,45.)
                         for y,h in [(-42.,0.),(70.,0.),(70.,30.),
                                     (14.,VAULT_PEAK),(-42.,30.)]])
    return core & gable


def cable_notch():
    """One short drop-in notch at the lip below the two plug sockets."""
    r = CABLE_NOTCH / 2
    return box(HOUSING_X[0]-1.,-14.5,TOWER_LOCAL_Y-r,TOWER_LOCAL_Y+r,
               HOUSING_Z[1]-CABLE_NOTCH_DEPTH,HOUSING_Z[1]+1.)


def housing_reliefs():
    """Lighten the motor surround without changing the fit or M2 lands."""
    # SO-101-style openings in the front and rear walls. Retain the full
    # lower seat, four corner registers, central web and continuous rim.
    for mid in (-7.,7.):
        wire = b.Wire.make_polygon([(mid+x,-15.,99.+LIFT_RAISE+z) for x,z in
                                   [(0,-5.25),(4.8,0),(0,5.25),(-4.8,0)]])
        tool = b.Solid.extrude(b.Face(wire), (0,60,0))
        yield tool.fillet(1.5, tool.edges().filter_by(b.Axis.Y))


def shoulder_tower_features():
    """Return (additive_solid, subtractive_cuts) for the chassis-integrated shoulder tower."""
    x0, x1 = HOUSING_X
    sx0, sx1 = -POST_HW, POST_HW
    sy0, sy1 = STEM_Y

    # The shell opening clears the arm. It need not be filled with plastic.
    stem = rrect_prism(sx0, sx1, sy0, sy1, 6.0, FLOOR_TOP - 0.5, STEM_TOP)
    surround = rrect_prism(*HOUSING_X,*HOUSING_Y,HOUSING_R,*HOUSING_Z)
    additive = union([stem, tower_skin(TOWER_SKIN), surround])

    # 2. Direct STS3215 servo pocket with reliefs for the +X central rib and -X cover bulge.
    pocket_main = box(*POCKET_X, *POCKET_Y, SERVO_FLOOR_Z, 130.0)
    pocket_r_rib = box(*RIB_RELIEF_X, *RIB_RELIEF_Y, SERVO_FLOOR_Z, 130.0)
    pocket_l_bulge = box(*BULGE_RELIEF_X, *BULGE_RELIEF_Y, BULGE_RELIEF_Z, 130.0)

    # 3. Four direct M2 servo screw holes (2.2 mm clamp land + Ø4.6 mm teardrop access bore).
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

    cuts = [vaulted_core(), cable_notch(), *truss_windows(),
            pocket_main, pocket_r_rib, pocket_l_bulge, *screw_cuts,
            *housing_reliefs()]
    return tower_to_robot(additive), [tower_to_robot(cut) for cut in cuts]


def blend_foot(body):
    """Round only the eight edges where the closed stem meets the floor."""
    edges=[]
    for edge in body.edges():
        bb=edge.bounding_box()
        if (abs(bb.min.Z-FLOOR_TOP)<1e-5 and abs(bb.max.Z-FLOOR_TOP)<1e-5
                and bb.min.X>=-POST_HW-.01 and bb.max.X<=POST_HW+.01
                and bb.min.Y>=LIFT_Y+TOWER_LOCAL_Y-STEM_Y[1]-.01
                and bb.max.Y<=LIFT_Y+TOWER_LOCAL_Y-STEM_Y[0]+.01):
            edges.append(edge)
    if len(edges)!=8:
        raise ValueError(f'Unexpected tower footprint: {len(edges)} edges')
    return body.solids()[0].fillet(STEM_ROOT_R,edges)
