"""Through-bolted Pi supports and a single open Gemini holder, in CAD mm."""
from build123d import Axis
from cad_common import box, cyl, hull_points, rrect_prism, union
from cad_gemini import CAMERA_HOLE_X, camera_seat
from cad_fixings import countersink
from cad_hat_mount import (BEARING, TOP, CAP_T, CLEAR_R, TIE,
                           HEAD_POCKET_R, TIE_DRILL, bottom_fixing,
                           PI_LAND, HAT_SEAT, TOWER_SEAT)
from cad_pi5 import PI_HOLES, PI_SEAT
from params import (FLOOR_TOP, GEMINI_LIP_W, GEMINI_LINK_Y, GEMINI_LINK_W,
                    GEMINI_LINK_R, TAP_PILOT_R, M3_CLEAR_R, TOWER_EYE_R)


def pi_supports():
    """Flared tubes with a Ø5 bearing land. The bore is cut after fusion."""
    for x,y in PI_HOLES:
        # Carry the 1.2 mm tube wall past the head seat before tapering
        # to the Ø5 pad; an immediate taper leaves a thin diagonal edge.
        z = PI_SEAT-PI_LAND+.6
        base = cyl(3.9,z-FLOOR_TOP+.2,at=(x,y,FLOOR_TOP-.2))
        base += cyl(3.9,PI_SEAT-z,at=(x,y,z),r2=2.5)
        yield base


def fixing_cuts():
    # The forward +X column opens inside the caster socket. The screw head
    # must lie entirely above that flange's seating plane, not on the flange.
    for x,y in PI_HOLES:
        underside,seat,_ = bottom_fixing(x,y)
        yield cyl(HEAD_POCKET_R,seat-underside+1,at=(x,y,underside-1))
        yield cyl(CLEAR_R,PI_SEAT-seat+2,at=(x,y,seat-1))
    yield cyl(TAP_PILOT_R,TIE_DRILL+1,at=(*TIE,BEARING-TIE_DRILL))


def tower_tie():
    """Slim in-line PETG screw boss, with chamfered shoulders and a ramp into the tower."""
    x,y=TIE
    outline=[(-3.5,-6.),(-3.5,y-1.8),(-1.8,y-3.5),
             (1.8,y-3.5),(3.5,y-1.8),(3.5,-6.)]
    seat=hull_points([(x+a,v,z) for a,v in outline for z in (61.,BEARING)])
    root=hull_points([(a,v,z) for a in (x-4,x+4) for v,z in
                      [(-5.,61.),(-9.,61.),(y-4.,73.),(y-4.,BEARING),(-5.,BEARING)]])
    return seat & root


def _rib(x0,x1,y0,y1,r=1.5):
    return rrect_prism(x0,x1,y0,y1,r,BEARING,TOP)


def _head_reliefs(frame):
    """Open rebates leave no thin walls around the Ø4.8 heads on 6 mm rails.

    Cut ramps toward the body of each rail. Leave the link, heel and
    camera screw lands at full thickness, and the entire underside flat.
    """
    upper = TOP+1.
    y_front, y_rear = sorted({y for x,y in PI_HOLES})
    # Both ends alongside the GPIO header.
    stop = y_front+HEAD_POCKET_R
    frame -= hull_points([(x,y,z) for x in (-61.,14.) for y,z in
                          [(-80.,HAT_SEAT),(stop,HAT_SEAT),(stop+2.,TOP),(-80.,upper),(stop+2.,upper)]])
    # At -X the short arm enters the fixing from the side.
    stop = min(x for x,y in PI_HOLES)-HEAD_POCKET_R
    frame -= hull_points([(x,y,z) for y in (y_rear-5.,y_rear+5.) for x,z in
                          [(stop-2.3,TOP),(stop,HAT_SEAT),(-44.,HAT_SEAT),
                           (-44.,upper),(stop-2.3,upper)]])
    # Return to the full rail thickness before the tower countersink.
    a,b = y_rear-HEAD_POCKET_R,y_rear+HEAD_POCKET_R
    frame -= hull_points([(x,y,z) for x in (1.,13.) for y,z in
                          [(a-2.3,TOP),(a,HAT_SEAT),(b,HAT_SEAT),
                           (b+2.3,TOP),(a-2.3,upper),(b+2.3,upper)]])
    return frame


def _leg(sign):
    # Two distinct runners: the board grid is offset relative to the optics.
    # The -X runner skirts the wheel-driver solder tails; +X carries the tie.
    x,tip = (-51.,-55.) if sign<0 else TIE
    cx = sign*abs(CAMERA_HOLE_X[0])
    runner = (box(x-3,x+3,-72.9,tip,BEARING,TOP)
              + cyl(3,CAP_T,at=(x,-72.9,BEARING))
              + cyl(3,CAP_T,at=(x,tip,BEARING)))
    diagonal = hull_points([(u,v,z) for u,v in [(x-3,-68),(x+3,-68),(cx+5,-60),(cx-5,-60)]
                            for z in (BEARING,TOP)])
    if sign<0:
        ribs=[_rib(-56.8,cx,-57.,-51.5),_rib(-57.8,-54.45,-56,-21.3,1.6),
              _rib(-57.8,-48.,-27.2,-20.6,2.8)]
    else:
        ribs=[_rib(4.,cx,-57.,-51.5)]
    frame=_head_reliefs(union([runner,diagonal,*ribs,camera_seat(cx,BEARING)]))
    for u,y in PI_HOLES:
        if sign*u>0:
            frame-=cyl(CLEAR_R,CAP_T+2,at=(u,y,BEARING-1))
    if sign>0:
        # The cone locates on the pilot axis; no insert, slot or flat washer.
        x,y=TIE
        frame += cyl(TOWER_EYE_R,CAP_T,at=(x,y,BEARING))
        frame -= cyl(M3_CLEAR_R,CAP_T+2,at=(x,y,BEARING-1))
        frame -= countersink(x,y,TOWER_SEAT,up=False)
    return frame


def gemini_holder():
    """Join the feet only at PCB level, not across the camera's underside."""
    left = -abs(CAMERA_HOLE_X[0]) + GEMINI_LIP_W/2
    right = TIE[0]-3.  # inner edge of the 6 mm wide +X runner
    y0,y1 = GEMINI_LINK_Y-GEMINI_LINK_W/2, GEMINI_LINK_Y+GEMINI_LINK_W/2
    link = box(left-1.,right+1.,y0,y1,BEARING,TOP)
    holder = union([_leg(-1),link,_leg(1)])
    corners = [e for e in holder.edges().filter_by(Axis.Z)
               if min(abs(e.center().X-x) for x in (left,right)) < 1e-5
               and min(abs(e.center().Y-y) for y in (y0,y1)) < 1e-5]
    if len(corners) != 4:
        raise ValueError('Missing Gemini foot-to-link junction')
    return holder.solids()[0].fillet(GEMINI_LINK_R,corners)
