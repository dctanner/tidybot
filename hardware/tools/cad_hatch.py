"""Rear battery bay. Robot millimetres; +Y forward, Z up."""
from build123d import Axis, Plane
from cad_common import box, cyl, rrect_prism, union, hull_points
from datums import DECK_POSTS as POSTS, UPPER_POSTS
from cad_locks import keyed_plate, rail_key
from params import (FLOOR_TOP, FLOOR_Z0, SHELL_ZB, SHELL_Y0, SHELL_T,
                    DECK_Z as PI_DECK_Z, DECK_POST_R, DECK_POST_ROOT_R, DECK_POST_FLARE)

PACK_W, PACK_DEPTH, PACK_H = 100., 46., 21.
PACK_REST, PACK_BACK = 36., -62.
PACK_FRONT = PACK_BACK + PACK_DEPTH
DECK_Z = PACK_REST - 3
RAIL_X, WAIST = PACK_W/2 + .8, 54.
POST_ROWS = sorted({y for x, y in POSTS})
BELT_Y, BELT_W, BELT_T = sum(POST_ROWS)/2, 20., .7

EDGE_Y, AP_W, TOP, CORNER = SHELL_Y0, 112., 65.5, 2.
AP_H = TOP - SHELL_ZB
# The pivot sits just aft of the rim so the solid face can swing past it.
PIN_Y, PIN_Z = EDGE_Y-3.8, 61.5
PIN = (0., PIN_Y, PIN_Z)
OPEN_DEG = -94.
DOOR_IN, DOOR_TOP = PIN_Y-3., PIN_Z+3.1
DOOR_FACE = DOOR_IN-SHELL_T
EAR_X, EAR_T, JOURNAL_X = 52.95, 2.5, 52.6
PEG_R, PEG_L, BORE_R = 1.65, 1.9, 1.95
SPREAD = 1.8
CATCH_T, DROP = 1.6, .825
ROCKER_XZ = (45., 100.)
ROCKER_D, ROCKER_KEY_W, ROCKER_KEY_DEPTH = 20.2, 2.2, 11.


def opening():
    s = rrect_prism(-AP_W/2, AP_W/2, -10, TOP, CORNER, -65, 65)
    s = s.rotate(Axis.X, 90).translate((0, EDGE_Y, 0))
    return s.rotate(Axis((0, EDGE_Y, TOP), (1, 0, 0)), -30.)


def pack():
    return box(-PACK_W/2, PACK_W/2, PACK_BACK, PACK_FRONT, PACK_REST, PACK_REST+PACK_H)


def pack_sweep():
    half = PACK_W/2 + .5
    return box(-half, half, -245, PACK_FRONT+.5, PACK_REST, PACK_REST+PACK_H+.5)


def keeper():
    """Loose textile loop captured between the mounting pads, not a cell clamp."""
    a, b = BELT_Y-BELT_W/2, BELT_Y+BELT_W/2
    top, bottom = PACK_REST+PACK_H+.7, DECK_Z-BELT_T
    w = WAIST + BELT_T
    return box(-w, w, a, b, bottom, top+BELT_T) - box(-WAIST, WAIST, a-1, b+1, DECK_Z, top)


def door_open(s, angle=OPEN_DEG):
    return s.rotate(Axis(PIN, (1,0,0)), angle)


def handed(s, side):
    return s if side>0 else s.mirror(Plane.YZ)


def pivot(side):
    """Inward stub on the shelf ear. Bevel underneath to build out from the web."""
    x = EAR_X-PEG_L
    pin = cyl(PEG_R, PEG_L, 'x', (x,PIN_Y,PIN_Z))
    wedge = hull_points([(a,y,z) for a in (x-.1,EAR_X+.1) for y in (PIN_Y-2,PIN_Y+2)
                         for z in (PIN_Z-3,PIN_Z-1.38+1.04*(EAR_X-a))])
    # A second ramp faces the incoming journal. Pushing forward cams both
    # ears apart; the cylindrical land snaps into the bore when aligned.
    lead = hull_points([(a,y,z) for a in (x-.1,EAR_X+.1) for z in (PIN_Z-2,PIN_Z+2)
                        for y in (PIN_Y-3,PIN_Y-1.85+.86*(EAR_X-a))])
    # Small flat between the lead and the cylindrical bearing surface.
    pin = pin & box(x-.1,EAR_X+.1,PIN_Y-.9,PIN_Y+2,PIN_Z-2,PIN_Z+2)
    return handed(pin-wedge-lead,side)


def ear(side, spread=0.):
    """Only the assembly gauge bends the ear; the installed part is relaxed."""
    x = EAR_X
    y0,y1 = DOOR_IN+.55, -77.
    def section(z):
        u = max(0.,min(1.,(z-PACK_REST)/(PIN_Z-2-PACK_REST)))
        dx = spread*u*u*(3-u)/2
        return [(a+dx,y,z) for a in (x,x+EAR_T) for y in (y0,y1)]
    zs = [PACK_REST,PIN_Z+2.1]
    if spread:
        zs[1:1] = [44.,52.,PIN_Z-2]
    post = union([hull_points(section(a)+section(b)) for a,b in zip(zs,zs[1:])])
    # Clip the outer corner for the swinging face and lower the inboard
    # crown under the rounded jambs. Leave the pin's full root intact.
    corner = hull_points([(a,y,PIN_Z+z) for a in (x-1,x+EAR_T+spread+1)
                          for y,z in [(y0-1,.0),(y0+2,3),(y0-1,3)]])
    post = post-corner-box(x-1,x+EAR_T+spread+1,EDGE_Y-1,y1+1,PIN_Z+1.35,PIN_Z+3)
    return handed(post+pivot(1).translate((spread,0,0)),side)


def journal(side):
    # Transverse bore only in the two raised bosses. The front skin is solid.
    s = box(45., JOURNAL_X, DOOR_IN, PIN_Y+3.2, PIN_Z-3.4, DOOR_TOP)
    hole = cyl(BORE_R,10.,'x',(44.,PIN_Y,PIN_Z))
    return handed(s-hole,side)


def catch(side, drop=0.):
    """Hidden pull-release detent, outside the pack sweep at every angle."""
    # The shank needs sweep relief near the hinge; the seated crest and
    # pocket have no clearance. Effective tooth engagement is 0.70 mm.
    top = DECK_Z-.15
    def dz(y):
        u = min(1., (y-DOOR_IN)/9.4)
        return drop*u*u*(3-u)/2
    def prism(points):
        return hull_points([(x,y,top+z-dz(y)) for x in (50.95,55.) for y,z in points])
    ys=[DOOR_IN,-72.5]
    if drop:
        ys[1:1]=[-88.,-85.,-83.,DOOR_IN+9.4]
    parts=[prism([(y,z) for y in (a,b) for z in (-CATCH_T,0.)]) for a,b in zip(ys,ys[1:])]
    parts.append(prism([(-82.2,-.20),(-80.7,.85),(-79.4,.85),(-77.9,-.20)]))
    return handed(union(parts),side)


def shell_hardware(shell, outer):
    s = shell - opening()
    x, z = ROCKER_XZ
    # Keep the key at six o'clock for roof-down printing.
    r = ROCKER_D/2
    s -= cyl(r, 16, 'y', (x, -91, z))
    s -= box(x-ROCKER_KEY_W/2, x+ROCKER_KEY_W/2, -91, -75, z-ROCKER_KEY_DEPTH, z)
    return s


def face_profile(x0, x1, z0, z1, r, y0, y1):
    return rrect_prism(x0, x1, z0, z1, r, -y1, -y0).rotate(Axis.X, 90)


def build_door():
    s = face_profile(-55.1, 55.1, FLOOR_Z0, DOOR_TOP, 2., DOOR_FACE, DOOR_IN)
    for sign in (-1,1):
        s = s+journal(sign)+catch(sign)
    return s


def tray():
    # Broad, uninterrupted skid surface; no screw pockets or strap slots under cells.
    s = rrect_prism(-WAIST, WAIST, EDGE_Y+2.2, -11.5, 1., DECK_Z, PACK_REST)
    for y in POST_ROWS:
        w = max(x for x, _ in POSTS)+4.5
        s += rrect_prism(-w, w, y-5, y+5, 4., DECK_Z, PACK_REST)
    s = keyed_plate(s, POSTS, DECK_Z)
    for x, y in UPPER_POSTS:
        s += cyl(4.1, PI_DECK_Z-PACK_REST, at=(x, y, PACK_REST))
        s += rail_key(x,y,PI_DECK_Z)
    for side in (-1,1):
        pad = box(50.8, EAR_X+EAR_T, DOOR_IN+.55, -72., DECK_Z, PACK_REST)
        s += handed(pad,side)+ear(side)
        s -= handed(box(50.95,56.,-81.7,-78.4,DECK_Z-1,DECK_Z+.70),side)
    for side in (-1,1):
        rail = box(RAIL_X, RAIL_X+3, PACK_BACK+1, -11.5, PACK_REST-.1, PACK_REST+5.8)
        for y in STOP_ROWS:
            rail -= box(50,52.55,y-.25,y+2.65,PACK_REST,43)
        s += handed(rail,side)
    return s


# The stop slides down into one pair of grooves. Two end flags terminate
# just below the electronics deck, so the bar cannot jump out in use.
STOP_ROWS = (-15.3,-21.8,-28.3)


def pack_stop(y=STOP_ROWS[0]):
    bar = box(-52.25,52.25,y,y+2.4,PACK_REST,44)
    for side in (-1,1):
        flag = box(42,48,y,y+2.4,43,62.6)
        # Keep the forward flags beneath the actual front edge of the deck.
        flag += box(42,48,y-5,y+2.4,59.4,62.6)
        bar += handed(flag,side)
    return bar


def stands():
    """Flared load-bearing stands and integral sliding keys."""
    return [cyl(DECK_POST_ROOT_R, DECK_POST_FLARE+.1, at=(x, y, FLOOR_TOP-.1), r2=DECK_POST_R)
            + cyl(DECK_POST_R, DECK_Z-FLOOR_TOP-DECK_POST_FLARE, at=(x, y, FLOOR_TOP+DECK_POST_FLARE))
            + rail_key(x,y,DECK_Z) for x, y in POSTS]
