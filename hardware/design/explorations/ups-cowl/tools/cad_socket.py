"""Study-only wheel brackets with two exposed socket-accessible feet."""
from functools import lru_cache
import math
import build123d as b
from cad_common import box,cyl,hull_points
from cad_fixings import button
from cad_wheels import (BACK_X,PLATE_T,RECESS_R,RECESS_DEPTH,CLEAR_R,SEAT_X,
                        MOUNT_YZ,handed,hub_stop,taper)
from params import (AXLE_Y,AXLE_Z,WHEEL_MOUNT_X,FLOOR_TOP,FLOOR_Z0,M3_CLEAR_R,
                    WHEEL_LOCK_H,WHEEL_BOLT_L,M3_NUT_AF)

FOOT_X=WHEEL_MOUNT_X-6.
FOOT_Y=(AXLE_Y-21.,AXLE_Y+21.)
FOOT_T=5.  # 3 mm floor + 5 mm foot + 4 mm DIN 985 = 12 mm under the head
NUT_Z=FLOOR_TOP+FOOT_T
SOCKET_R=5.5


def joints():
    """Metal face down; bound the nylon collar by a full hex."""
    nut=b.extrude(b.RegularPolygon(M3_NUT_AF/2,6,major_radius=False),amount=WHEEL_LOCK_H)
    nut-=cyl(1.5,WHEEL_LOCK_H)
    return {(x,y):(button(x,y,FLOOR_Z0,WHEEL_BOLT_L),nut.translate((x,y,NUT_Z)))
            for x in (-FOOT_X,FOOT_X) for y in FOOT_Y}


@lru_cache(None)
def wheel_mount(side):
    # Same stationary face, pair of keyed stops, KA seats and cable throat
    # as the original. The wider pattern places both nuts outside the web.
    x=WHEEL_MOUNT_X
    plate=box(BACK_X,x,AXLE_Y-14,AXLE_Y+14,FLOOR_TOP,AXLE_Z+13)
    plate+=box(BACK_X,x,FOOT_Y[0]-5.,FOOT_Y[1]+5.,FLOOR_TOP,NUT_Z)
    roots=[e for e in plate.edges().filter_by(b.Axis.X) if abs(e.center().Z-NUT_Z)<.01
           and abs(abs(e.center().Y-AXLE_Y)-14)<.01]
    plate=plate.fillet(1.,roots)
    for direction in (-1,1):plate+=hub_stop(direction)
    relief=[(-4.4,-14),(-4.4,-7),(-2.6,-4.5),(2.6,-4.5),(4.4,-7),(4.4,-14)]
    wire=b.Wire.make_polygon([(BACK_X-1,AXLE_Y+y,AXLE_Z+z) for y,z in relief])
    plate-=b.Solid.extrude(b.Face(wire),(PLATE_T+2,0,0))
    for y,z in MOUNT_YZ:
        plate-=(cyl(RECESS_R,RECESS_DEPTH+1,'x',(BACK_X-1,y,z))
                +taper(SEAT_X,y,z,RECESS_R,CLEAR_R,RECESS_R-CLEAR_R)
                +cyl(CLEAR_R,x-SEAT_X-RECESS_R+CLEAR_R+1,'x',(SEAT_X+RECESS_R-CLEAR_R,y,z)))
    for y in FOOT_Y:
        # Inboard face on bed; close the horizontal bore on 45 degree slopes.
        d=M3_CLEAR_R/math.sqrt(2)
        roof=hull_points([(FOOT_X+dx,y+dy,z) for dx,dy in [(d,-d),(2*d,0),(d,d)]
                          for z in (FLOOR_TOP-1,NUT_Z+1)])
        plate-=cyl(M3_CLEAR_R,FOOT_T+2,at=(FOOT_X,y,FLOOR_TOP-1))+roof
    return handed(plate,side)
