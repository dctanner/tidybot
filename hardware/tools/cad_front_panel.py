"""Removable +Y pack cover; exterior down in print, robot mm in assembly.

Panel frame: X across the tail, Y straight up, Z outward. Flush vertical
panel with two inside stops and no visible fasteners.

The top edge is a flared tongue that hooks behind a lip
in the main shell and bears on a backed web. The panel is offered up tilted,
bottom outward, and swung shut about its top exterior edge (HINGE). Four keys
on the panel back are annular sectors coaxial with that edge, so they enter
matching web sockets during the swing and then resist lift, sink and side
motion. The horizontal hooks pull against two shell-to-floor seats.
Fit this panel last and remove it before lifting the shell.
"""
import numpy as np
import datums as ref
from cad_common import box, cyl, xf, union, intersect, hull_points
from cad_locks import panel_tab
from cad_hatch import PACK_END, PACK_TOP

FRONT_ID = 'body_front_panel'
HALF_WIDTH = 60.    # leave jambs on the flat, before the corner blends
TOP = 24.9
GAP = .25
BOTTOM = ref.PANEL_BOTTOM
INNER = .8
OUTER = 3.2         # flush seam and pivot
FACE = OUTER
LAND = 1.0          # square exterior land on both tongue and main-shell lip
TIP = .3            # blunt inner tongue tip, not a knife edge
FLARE = .92         # tongue grows .92 over the remaining 1.1: 39.9 deg, support-free
HOOK_PLAY = 0.      # contact on the captive face only; preserve the exterior reveal
HINGE = (TOP, OUTER)            # (panel Y, Z) of the swing axis, along X
SWING_DEG = 25.                 # tongue is below the lip from about 21 deg
WEB = (-44., 44., 16., 27., -7.5)    # keep the wrapped withdrawal path clear
KEY_X = (-36., -17., 17., 36.)
KEY_W = 6.
KEY_R = (6.6, 8.)              # radii about HINGE
KEY_DEPTH = 1.8
KEY_CLEAR = 0.


def robot(shape):
    return xf(shape, ref.PANEL_FRAME)


def local(shape):
    return xf(shape, np.linalg.inv(ref.PANEL_FRAME))


def face_down_rotation():
    # PANEL_FRAME is left-handed: reverse all local axes for a proper rotation.
    return np.diag([-1., -1., -1.]) @ ref.PANEL_FRAME[:3, :3].T


def swing(shape, degrees):
    """Panel-local rigid opening swing about HINGE; positive = bottom outward."""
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
    # Roof-down main shell grows toward decreasing panel Y. This 45-degree
    # ramp grows inward from the existing roof, not an isolated ledge.
    section = [(bottom, INNER), (bottom, back), (top, back),
               (top+INNER-back, INNER)]
    return hull_points([(x,y,z) for x in (x0,x1) for y,z in section])


def _swing_relief():
    # The tongue tip swings up to 0.17 mm inward while opening. Relieve the web
    # behind it with a 60-degree lead so no ledge is printed roof-down. It ends
    # exactly where the opening already removed the wall above the web.
    slope = FLARE/(OUTER-LAND-TIP-INNER)
    y1 = TOP+GAP+(OUTER-LAND-(GAP/slope-HOOK_PLAY)-INNER)*slope
    section = [(TOP-1.58, INNER), (TOP-.9, INNER-.4), (y1, INNER-.4), (y1, INNER)]
    return hull_points([(x,y,z) for x in WEB[:2] for y,z in section])


def _pack_stop(x):
    # Leave 1 mm clearance on the service side; round the leading edges.
    pad = box(x-7,x+7,-36.,0.,PACK_END+1.-ref.PANEL_FRAME[1,3],INNER+.4)
    leading = min(pad.faces(), key=lambda f: f.normal_at().Z)
    return pad.fillet(1., leading.edges())


def split_front(one_piece, outer_envelope):
    original = local(one_piece)
    # The skirt is horizontal in robot space. Keep the panel's existing
    # square edge normal to its own print face, not a second thin wedge.
    panel = intersect(original, _cutter()) & box(-61,61,BOTTOM,50,-80,20)
    # Back the tabs with the flat face, not a pair of massive screw bosses.
    panel += box(-HALF_WIDTH, HALF_WIDTH, BOTTOM, -40.5, INNER, OUTER)
    for x in (-25.,25.):
        panel += _pack_stop(x)
        # A short rounded lip over each end limits lift on rough ground.
        # Clear the pack as the panel swings outward.
        top = PACK_TOP + 2.2 - ref.PANEL_CZ
        lip = box(x-7,x+7,top,top+2.6,PACK_END-2.2-ref.PANEL_FRAME[1,3],INNER+.2)
        panel += lip.fillet(.9, min(lip.faces(),key=lambda f:f.normal_at().Z).edges())
    main = original - _cutter(GAP)
    # Limit the return to the key depth beside S1. The pack now lifts
    # against the removable cover lips, not the fixed shell.
    web = _backed_web(*WEB[:4],-2.4)
    main += intersect(web, local(outer_envelope))
    main -= _swing_relief()
    for key, socket in zip(key_shapes(), key_shapes(KEY_CLEAR)):
        panel += key
        main -= socket
    face=robot(panel)
    for sign in (-1,1):
        face+=panel_tab(sign)
    return {'body_shell': robot(main), FRONT_ID: face}
