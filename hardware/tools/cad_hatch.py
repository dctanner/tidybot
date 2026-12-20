"""Side-standing pack at the +Y tail. All shapes in robot millimetres.

Three low edges bound the bare floor. Pull the pack by a soft ribbon
over its top and back, not by the leads.
No drilled strap slots, exposed threads or snap teeth under the pouch.
"""
from build123d import Axis, Plane
from cad_common import box, cyl, rrect_prism
from datums import ANTITIP_HOLES
from params import FLOOR_TOP, FLOOR_Z0

PACK_W, PACK_DEPTH, PACK_H = 100., 21., 46.
PACK_Y, PACK_REST = 55., FLOOR_TOP
PACK_END, PACK_TOP = PACK_Y + PACK_DEPTH, PACK_REST + PACK_H
BELT_W, BELT_T = 20., .7


def pack():
    return box(-PACK_W/2, PACK_W/2, PACK_Y, PACK_END, PACK_REST, PACK_TOP)


def keeper():
    """Soft pull ribbon over the top; nothing under the pouch."""
    x = BELT_W/2
    return (box(-x, x, PACK_Y-BELT_T, PACK_END+BELT_T, PACK_REST+5, PACK_TOP+BELT_T)
            - box(-x-1, x+1, PACK_Y, PACK_END, PACK_REST, PACK_TOP))


def pack_sweep():
    """Straight withdrawal with 0.5 mm top and side allowance, loop included."""
    x = PACK_W/2 + .5
    return (box(-x, x, PACK_Y, 185, PACK_REST, PACK_TOP+.5)
            + box(-BELT_W/2-1, BELT_W/2+1, PACK_Y-BELT_T, 185,
                  PACK_REST+5, PACK_TOP+BELT_T+.5))


def input_connector(withdrawal=False):
    """Flat mated XT60 pair ahead of the pack. Lift before pulling aft."""
    if withdrawal:
        return box(-20.5,20.5,31.,47.,52.,79.) + box(-20.5,20.5,31.,185.,70.5,79.)
    return box(-20.5,20.5,31.,47.,52.,60.5)


def balance_connector(withdrawal=False):
    """Provisional capped balance plug allowance below the main plug."""
    if withdrawal:
        return box(-10.,10.,33.,45.,38.,79.) + box(-10.,10.,33.,185.,70.5,79.)
    return box(-10.,10.,33.,45.,38.,46.5)


def caster_fastener_allowance():
    """#955: reserve Ø10 nut-driver access plus full 7/16 inch screw reach."""
    return [cyl(5, 32-FLOOR_TOP, at=(x,y,FLOOR_TOP))
            + cyl(1.2, 7/16*25.4, at=(x,y,FLOOR_Z0)) for x,y in ANTITIP_HOLES]


def _rounded_pad(x0, x1, y0, y1, z0, z1):
    # Round exposed top edges for sliding insertion, not the floor joint.
    pad = rrect_prism(x0, x1, y0, y1, 1.2, z0, z1)
    return pad.fillet(.9, pad.edges().group_by(Axis.Z)[-1])


def cradle():
    """7 mm high integral fences; leave the entire 100 × 21 footprint flat."""
    w, h = PACK_W/2+.8, FLOOR_TOP+7.
    end = _rounded_pad(w, w+2., PACK_Y+.25, PACK_END, FLOOR_TOP-.2, h)
    # Short interrupted backstops clear the wheel feet and #955 nuts.
    rail = _rounded_pad(15.,38.,PACK_Y-2.8,PACK_Y-.8,FLOOR_TOP-.2,h)
    return rail + rail.mirror(Plane.YZ) + end + end.mirror(Plane.YZ)
