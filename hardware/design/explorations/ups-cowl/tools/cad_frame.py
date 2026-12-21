"""Front stack, flush shoulder and independent removable UPS carrier."""
import build123d as b
from service_params import *
from cad_custom import rear_caster_boss
from cad_wheels import wheel_floor_relief,FOOT_Y,FOOT_X
from cad_locks import floor_windows
from cad_stack import pi_supports,gemini_holder
from cad_hat_mount import BEARING,TOP
from cad_pi5 import PI_HOLES,PI_SEAT
from cad_hat_mount import bottom_fixing,HEAD_POCKET_R,CLEAR_R
from cad_shoulder import (tower_to_robot,servo_screw_axes,_teardrop_x,cable_notch,
                          truss_windows,housing_reliefs)
from params import (HOUSING_R,SERVO_FLOOR_Z,CASTER_RECESS_R,TAP_PILOT_R,SERVO_LAND_T)


def tower():
    # The lower tower stays upright. The whole pocket, its clamp lands and
    # the arm follow the same transform as the case-width opening in the roof.
    def level(z):
        return xf(rrect_wire(-21.3,20.4,-11.7,19.7,HOUSING_R,z),TILT).wires()[0]
    body=b.Solid.make_loft([rrect_wire(-22,22,-9.1,23.,6.,22.6),
        rrect_wire(-22,22,-9.1,23.,6.,31.),rrect_wire(-18.55,18.55,-9.1,20.5,6.5,61.),
        rrect_wire(-18.8,18.8,-9.1,20.5,6.,72.),level(100.),level(TOWER_RIM_Z)],ruled=True)
    core=b.Solid.make_loft([rrect_wire(-20,20,-7.1,21,4,23),
        rrect_wire(-20,20,-7.1,21,4,31),rrect_wire(-16.4,16.4,-6.9,18.,4,61),
        rrect_wire(-16.5,16.5,-6.5,17.8,4.,84)],ruled=True)
    core &= hull_points([(x,y,z) for x in (-30,30) for y,z in
                         [(-18,20),(-18,59),(5,82),(25,61),(25,20)]])
    cuts=[core]+[tower_to_robot(t) for t in truss_windows() if t.bounding_box().max.Z<73]
    left,right=-15.31,16.79
    pocket=[box(left,right,1.45,26.55,SERVO_FLOOR_Z,130.),
        box(16,18.3,6.5,21.5,SERVO_FLOOR_Z,130.),box(-17.4,-14.5,4.55,23.45,109.05,130.),
        cable_notch(),*housing_reliefs()]
    for s,y,z in servo_screw_axes():
        land=(left if s<0 else right)+s*SERVO_LAND_T
        pocket.append(_teardrop_x(1.1,land-.5 if s<0 else right-.5,3.7,y,z))
        pocket.append(_teardrop_x(2.3,land-6 if s<0 else land,6,y,z))
    return body.cut(*cuts,*[xf(tower_to_robot(p),TILT) for p in pocket])


def backstop():
    """The wheel lands and plug guide are independent of the UPS carrier."""
    features=[]
    for y in (24.5,43.):
        pad=box(36.4,41,y-3,y+3,34.5,47.75)
        root=hull_points([(x,yy,z) for x,z in [(34.8,22.8),(39.7,22.8),(41,34.5),(36.4,34.5)]
                          for yy in (y-3,y+3)])
        features.extend([pad,root])
        # The plug enters from outside with the hub; no threading through a hole.
        a,d=(25.3,27.5) if y<34 else (40.,42.2)
        features.append(hull_points([(x,yy,z) for yy in (a,d) for x,z in
            [(36.4,43.),(39.6,43.),(39.6,56.),(28.3,58.),(28.3,52.)]]))
    features.append(box(28.3,29.8,27.,41.,54.,58.))
    return union(features)


def carrier_tower():
    # Short blind sockets in local reinforcing bosses. Do not drill into
    # the servo pocket. Both lower lips support the front crossbar.
    out=tower()
    for x in KEY_X:
        # Start inside a solid vertical column, not over the open truss.
        root=[(np.sign(x)*u,v,48.) for u in (10.,13.5) for v in (19.7,20.7)]
        ramp=hull_points(root+[(u,v,z) for u in (x-5.7,x+5.7)
                          for v in (13.5,27.) for z in (60.5,SEAT_Z)])
        # Continuous back wall behind the blind slot; start the return
        # bevel above its ceiling rather than thinning the insertion stop.
        lip=hull_points([(u,v,z) for u in (x-5.7,x+5.7) for v,z in
             [(13.5,61.),(21.7,61.),(21.7,67.2),(20.,69.),(16.,69.),(13.5,66.)]])
        out+=ramp+lip
        out-=box(x-KEY_HALF-.3,x+KEY_HALF+.3,KEY_END-.4,28.,SEAT_Z,PLATE_TOP+.3)
    return out


def service_post(x,y):
    # Blind Ø2.5 tapper pilot with 1.4 mm nominal spare depth. The lower
    # tube is cored from the bed; a conical ceiling backs the screw.
    post=cyl(4.4,SEAT_Z-22.8,at=(x,y,22.8))+cyl(5.65,2.4,at=(x,y,22.8),r2=4.4)
    return post-cyl(TAP_PILOT_R,PILOT_DEPTH+1,at=(x,y,SEAT_Z-PILOT_DEPTH))


def ups_adapter():
    from cad_fixings import countersink
    plate=rrect_prism(-47.,47.,22.3,82.,5.,SEAT_Z,PLATE_TOP)
    for x,y in REAR_POINTS:
        a,bx=sorted((x-4.5,x+4.5))
        plate+=rrect_prism(min(a,x*.77),max(bx,x*.77),y-5,y+5,4.45,SEAT_Z,PLATE_TOP)
        plate-=cyl(1.7,PLATE_T+2,at=(x,y,SEAT_Z-1))
        plate-=countersink(x,y,PLATE_TOP,up=False)
    for x in KEY_X:
        plate+=rrect_prism(x-KEY_HALF,x+KEY_HALF,KEY_END,24.,.9,SEAT_Z,PLATE_TOP)
    plate-=rrect_prism(-39.,39.,28.2,76.,6.,SEAT_Z-1,PLATE_TOP+1)
    for x,y in UPS_HOLES:
        # Stand-offs are part of the print, not loose washers. Bench
        # bolts run straight up into the upper kit columns.
        plate+=cyl(3.25,PADS_H,at=(x,y,PLATE_TOP))
        plate-=cyl(1.7,UPS_Z-SEAT_Z+2,at=(x,y,SEAT_Z-1))
    return plate


def camera_base():
    # Reuse the four lands, head rebates, diagonals and cross-link of the
    # original PCB-stack holder. The old tower tie and uprights cannot follow
    # the shifted stack: trim above the rails and behind the last screw.
    rails=gemini_holder() & box(-61,34,-78,-21.2,BEARING-.2,TOP)
    base=rails.translate((0,STACK_SHIFT,0))
    for x,y in CAM_POSTS:
        base+=rrect_prism(x-6,x+6,y-6,y+6,2.,TOP-.4,FOOT_Z)
        base-=cyl(TAP_PILOT_R,PILOT_DEPTH+1,at=(x,y,FOOT_Z-PILOT_DEPTH))
    # Keep the jacket clear of the left rail on its way down to the PCB.
    base+=rrect_prism(CORD_X-6,CORD_X+6,PORT_Y-6.,PORT_Y-2.,1.6,BEARING,TOP)
    base-=cyl(3.,6.,at=(CORD_X,PORT_Y,BEARING-.5))
    base-=box(CORD_X-3,CORD_X+3,PORT_Y,PORT_Y+4.,BEARING-.5,TOP+.5)
    return base


def chassis():
    floor=floor_windows(rrect_prism(-81.1,81.1,FLOOR_Y,81.1,21.1,20.,23.)-wheel_floor_relief())
    # Retain main's side locks, not its cover latch cutouts.
    floor+=box(23.5,30.5,46.5,51.5,20.,23.)+box(-30.5,-23.5,46.5,51.5,20.,23.)
    caster=rear_caster_boss().translate(CASTER_SHIFT) & box(-30,30,FLOOR_Y,-24,22,36)
    spar=backstop()
    seats=[p.translate((0,STACK_SHIFT,0)) for p in pi_supports()]
    body=union([floor,caster,carrier_tower(),*seats,spar,spar.mirror(b.Plane.YZ),
                *[service_post(x,y) for x,y in REAR_POINTS]])
    cuts=[cyl(CASTER_RECESS_R,8,at=(CASTER_X,CASTER_Y,19.))]
    for x,y in ref.CASTER_PTS:cuts.append(cyl(TAP_PILOT_R,6.8,at=(x+CASTER_X,y+CASTER_SHIFT[1],26)))
    for x,y in PI_HOLES:
        underside,seat,_=bottom_fixing(x,y)
        y+=STACK_SHIFT
        cuts.append(cyl(HEAD_POCKET_R,seat-19.,at=(x,y,19.)))
        cuts.append(cyl(CLEAR_R,PI_SEAT-seat+2,at=(x,y,seat-1)))
    for s in (-1,1):
        for y in FOOT_Y:cuts.append(cyl(1.7,5,at=(s*FOOT_X,y,19)))
    for x,y in REAR_POINTS:
        cuts.append(cyl(2.75,30.,at=(x,y,19.))+cyl(2.75,2.9,at=(x,y,49.),r2=.15))
    return body.cut(*cuts)
