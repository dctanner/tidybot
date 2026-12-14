"""Removable flat front panel, robot mm; printed exterior face down.

Camera-local frame: X across the nose, Y up the nose plane, Z outward. The
exterior plane is Z=3.2 and the inner seat Z=0.8. The panel spans the whole
flat nose (X +/-60) and is open through its lower edge.

No visible fasteners. The top edge is a flared tongue that hooks behind a lip
in the main shell and bears on a backed web. The panel is offered up tilted,
bottom outward, and swung shut about its top exterior edge (HINGE). Four keys
on the panel back are annular sectors coaxial with that edge, so they enter
matching web sockets during the swing and then resist lift, sink and side
motion. Nothing in the joint resists the opening swing: the two underside
front chassis screws into the panel bosses do that once the chassis is fitted.

The front chassis bosses and Gemini bosses are part of the panel. Service is
bench-only: lift the shell off the chassis, then swing the panel open.
"""
import numpy as np
import datums as ref
from cad_common import box, cyl, xf, union, intersect, hull_points

FRONT_ID = 'body_front_panel'
HALF_WIDTH = 60.    # exact end of the flat nose (SHELL_W/2-PLAN_R)
TOP = 24.9          # flared tongue and lip stay inside the flat nose (camera Y<26.39)
GAP = .25
BOTTOM = -44.8  # flat print footprint supports unchanged tilted chassis bosses
INNER = .8
OUTER = 3.2
LAND = 1.0          # square exterior land on both tongue and main-shell lip
TIP = .3            # blunt inner tongue tip, not a knife edge
FLARE = .92         # tongue grows .92 over the remaining 1.1: 39.9 deg, support-free
HOOK_PLAY = .15     # outward travel before flare faces meet (seam itself stays GAP)
HINGE = (TOP, OUTER)            # (camera Y, Z) of the swing axis, along X
SWING_DEG = 25.                 # tongue is below the lip from about 21 deg
WEB = (-44., 44., 14.7, 27., -3.2)   # inboard of the full-plug X-65.3...-45 corridor
KEY_X = (-36., -12., 12., 36.)
KEY_W = 6.
KEY_R = (6.6, 8.4)              # radii about HINGE
KEY_DEPTH = 1.8
KEY_CLEAR = .2


def robot(shape):
    return xf(shape, ref.CAMT)


def local(shape):
    return xf(shape, np.linalg.inv(ref.CAMT))


def face_down_rotation():
    # CAMT is left-handed: reverse all local axes for a proper rotation.
    return np.diag([-1., -1., -1.]) @ ref.CAMT[:3, :3].T


def swing(shape, degrees):
    """Camera-local rigid opening swing about HINGE; positive = bottom outward."""
    a = np.radians(degrees)
    c, s = np.cos(a), np.sin(a)
    t = np.eye(4)
    t[1:3, 1:3] = [[c, s], [-s, c]]
    pivot = np.array([0., HINGE[0], HINGE[1]])
    t[:3, 3] = pivot - t[:3, :3] @ pivot
    return xf(shape, t)


def key_shapes(clearance=0.):
    """Annular-sector keys coaxial with HINGE; sockets use clearance>0."""
    c = clearance
    out = []
    for x in KEY_X:
        x0, x1 = x-KEY_W/2-c, x+KEY_W/2+c
        ring = (cyl(KEY_R[1]+c, x1-x0, 'x', (x0, *HINGE)) -
                cyl(KEY_R[0]-c, x1-x0+2, 'x', (x0-1, *HINGE)))
        out.append(intersect(ring, box(x0, x1, TOP-KEY_R[1]-1, TOP-2,
                                       INNER-KEY_DEPTH-2*c, INNER+.01)))
    return out


def _cutter(grow=0.):
    """Panel region (grow=0) or main-shell opening (grow=GAP).

    The opening keeps the full GAP at the visible land and sides, but its flare
    face is only HOOK_PLAY (measured along the panel normal) from the tongue.
    """
    hw, top = HALF_WIDTH+grow, TOP+grow
    slope = FLARE/(OUTER-LAND-TIP-INNER)
    start = OUTER-LAND - (grow/slope-HOOK_PLAY if grow else 0.)
    end = INNER+(0. if grow else TIP)
    reach = top+(start-end)*slope
    tongue = hull_points([(x, y, z) for x in (-hw, hw) for y, z in
                          [(top, start), (reach, end), (reach, -80), (top, -80)]])
    return union([box(-hw, hw, -200, top, -80, 20), tongue])


def _backed_web(x0, x1, bottom, top, back):
    # Roof-down main shell grows toward decreasing camera Y. This 45-degree
    # ramp grows rearward from the existing nose/roof, not an isolated ledge.
    section = [(bottom, INNER), (bottom, back), (top, back),
               (top+INNER-back, INNER)]
    return hull_points([(x,y,z) for x in (x0,x1) for y,z in section])


def _swing_relief():
    # The tongue tip swings up to 0.17 mm inward while opening. Relieve the web
    # behind it with a 60-degree lead so no ledge is printed roof-down. It ends
    # exactly where the opening already removed the wall above the web.
    slope = FLARE/(OUTER-LAND-TIP-INNER)
    y1 = TOP+GAP+(OUTER-LAND-(GAP/slope-HOOK_PLAY)-INNER)*slope
    section = [(TOP-1.6, INNER+.01), (TOP-.9, INNER-.4), (y1, INNER-.4), (y1, INNER+.01)]
    return hull_points([(x,y,z) for x in WEB[:2] for y,z in section])


def split_front(one_piece, outer_envelope):
    original = local(one_piece)
    panel = intersect(original, _cutter())
    # A continuous 2.4 mm apron extends the exterior to robot Z19.35, below the
    # shell's Z22 lower edge, so the tilted boss toes print from layer one.
    panel += box(-HALF_WIDTH, HALF_WIDTH, BOTTOM, -40.5, INNER, OUTER)
    # Camera window: a true 96.02 x 29 mm capsule.
    window = union([box(-33.51,33.51,-14.5,14.5,-8,16),
                    cyl(14.5,24,'z',(-33.51,0,-8)),cyl(14.5,24,'z',(33.51,0,-8))])
    panel -= window
    main = original - _cutter(GAP)
    # Full upper bearing web; nothing crosses the full-plug corridor.
    main += intersect(_backed_web(*WEB), local(outer_envelope))
    main -= _swing_relief()
    for key, socket in zip(key_shapes(), key_shapes(KEY_CLEAR)):
        panel += key
        main -= socket
    return {'body_shell': robot(main), FRONT_ID: robot(panel)}
