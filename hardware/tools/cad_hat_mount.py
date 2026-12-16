"""Four interchangeable side-printed combs. Local +Y points outwards.

Slide over the supported boards from the edge. Each HAT uses the same
two flexible slot faces and shallow, opposing circular locating buttons.
"""
import build123d as b
from cad_common import box, cyl, hull_points
from cad_pi5 import PI_HOLES, PI_SEAT, SERVO_TOP, DDSM_FACE, PI_STEP_TOP, PI_STEP_BOTTOM
from params import DECK_Z, DECK_T, CLIP_LIP_HEIGHT

CLIPS = dict(zip(('pcb_clip_rear_left','pcb_clip_front_left',
                  'pcb_clip_rear_right','pcb_clip_front_right'), PI_HOLES))
WIDTH = 3.4
EDGE = 3.5  # match the Pi edge, not the former relieved stem
BOARD_T = 1.6
SLOT_PLAY = 0.
DETENT = .10  # each face cams open by 0.10 mm
SPINE = 4.85  # clears the 4.5 mm edge offset on either board
OUTER = 6.20
LEAF = CLIP_LIP_HEIGHT - SLOT_PLAY


def placed(shape, x, y):
    if y < -50:
        shape = shape.mirror(b.Plane.XZ)
    return shape.translate((x,y,0))


def clip_seats(deck):
    for x,y in PI_HOLES:
        # Separate bearing and locating pin. The deck, not a flexure,
        # takes the GPIO mating load. Allow clearance in the 2.7 mm bore.
        deck += cyl(2.5, PI_SEAT-DECK_Z-DECK_T, at=(x,y,DECK_Z+DECK_T))
        deck += cyl(1.1,1.05,at=(x,y,PI_SEAT),r2=.95)
        deck -= placed(box(-WIDTH/2,WIDTH/2,EDGE,14,60,71),x,y)
        deck -= placed(box(-WIDTH/2,WIDTH/2,-12,-8,62,69),x,y)
    return deck


def clip(x, y):
    # Prismatic profiles print flat on their side; no standing thin towers.
    def block(a,c,lo,hi):
        return box(-WIDTH/2,WIDTH/2,a,c,lo,hi)

    def wedge(points):
        return hull_points([(u,v,z) for u in (-WIDTH/2,WIDTH/2) for v,z in points])

    pi_top = PI_SEAT + PI_STEP_TOP - PI_STEP_BOTTOM
    # The foot wraps the notched deck. Press the barb down into free air
    # below the deck to release; the upper cheek bears on its top surface.
    part = block(EDGE,5.95,DECK_Z-1.75,pi_top+.7)
    part += block(2.7,5.5,DECK_Z+DECK_T,PI_SEAT)
    part += block(-12,5,DECK_Z-1.75,DECK_Z)
    part += wedge([(-11.95,63.6),(-10.35,64.575),(-8,64.575),(-8,63.6)])
    part += block(-1.85,5.95,pi_top,pi_top+2.25)
    part += block(SPINE,OUTER,pi_top+1,DDSM_FACE+BOARD_T+CLIP_LIP_HEIGHT)
    for low in (SERVO_TOP-BOARD_T, DDSM_FACE):
        high=low+BOARD_T+SLOT_PLAY
        # Both faces touch a nominal board. The tapered rims cam open.
        part += block(-1.85,OUTER,low-LEAF,low)
        part += block(-1.85,OUTER,high,high+LEAF)
        part += cyl(1.20,DETENT,at=(0,0,low),r2=.75)
        part += cyl(.75,DETENT+SLOT_PLAY,at=(0,0,high-DETENT-SLOT_PLAY),r2=1.20)
    return placed(part,x,y)


def clips():
    return {name:clip(*point) for name,point in CLIPS.items()}
