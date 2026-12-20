"""Chassis and removable supports for the front-service study (robot mm)."""
import build123d as b
from service_params import *
from cad_common import union,hull_points,as_shape,rrect_wire
from cad_custom import rear_caster_boss
from cad_wheels import wheel_floor_relief,FOOT_Y,FOOT_X
from cad_locks import floor_windows
from cad_shoulder import (tower_to_robot,servo_screw_axes,_teardrop_x,cable_notch,
                           truss_windows,housing_reliefs)
from params import (HOUSING_X,HOUSING_Y,HOUSING_R,SERVO_FLOOR_Z,CASTER_RECESS_R,
                    CASTER_MOUNT_Z,CASTER_PLATE_T,TAP_PILOT_R,SERVO_LAND_T)


def tilted(shape):
    return xf(tower_to_robot(shape),TILT)


def tower():
    # Lower tower is vertical. A ruled transition blends up to the tilted
    # upper case; wires are all wound alike, with no reflected sections.
    low=[rrect_wire(-22,22,-14.5,23.0,6,22.6),
         rrect_wire(-22,22,-14.5,23.0,6.,31.),
         rrect_wire(-18.55,18.55,-11.4,22.,6.5,63.),
         rrect_wire(-18.8,18.8,-10.5,21.75,6.,75.)]
    def level(z):
        return xf(rrect_wire(-21.3,20.4,-11.7,19.7,HOUSING_R,z),TILT).wires()[0]
    body=b.Solid.make_loft(low+[level(100.),level(TOWER_RIM_Z)],ruled=True)
    # Close the cavity below the inclined servo floor, with a peaked ceiling.
    cavity=b.Solid.make_loft([rrect_wire(-20,20,-12.5,21,4,23),
        rrect_wire(-20,20,-12.5,21,4,31),rrect_wire(-16.4,16.4,-8.7,19.6,4,63),
        rrect_wire(-16.5,16.5,-8.,19.1,4.,90)],ruled=True)
    cavity &= hull_points([(x,y,z) for x in (-30,30) for y,z in
                          [(-18,20),(-18,64),(5,88),(25,67),(25,20)]])
    cuts=[cavity]
    for tool in truss_windows():
        # Retain the lower two lattice stories, with an unbroken seat above.
        if tool.bounding_box().max.Z<73:cuts.append(tower_to_robot(tool))
    # Explicit +0.15 mm side clearance; shift the driver counterbores with
    # the walls to preserve the 2.2 mm servo screw lands.
    a,bx=-15.31,16.79
    cuts.extend(tilted(obj) for obj in [box(a,bx,1.45,26.55,SERVO_FLOOR_Z,130.),
        box(16,18.3,6.5,21.5,SERVO_FLOOR_Z,130.),box(-17.4,-14.5,4.55,23.45,109.05,130.),
        cable_notch(),*housing_reliefs()])
    for s,y,z in servo_screw_axes():
        land=(a if s<0 else bx)+s*SERVO_LAND_T
        cuts.append(tilted(_teardrop_x(1.1,land-.5 if s<0 else bx-.5,3.7,y,z)))
        cuts.append(tilted(_teardrop_x(2.3,land-6 if s<0 else land,6,y,z)))
    return body.cut(*cuts)


def braces():
    # Keep the high lands on the hub backs. The rear webs take a dogleg
    # outside the 65 mm PCB; the motor lead now dresses under that PCB.
    for s in (-1,1):
        web=hull_points([(x,y,z) for x,y in [(17,14),(19,13.8),(39,20),(38,23),(18,18)] for z in (22.8,47.75)])
        web+=box(34,41,21,28,22.8,47.75)
        web+=box(36.5,40.5,22,43,34.,47.75)
        web+=box(36.5,41,40,46,22.8,47.75)
        # Local top rebate under the offset carrier and its recessed screw.
        web-=box(32.,41.5,24.2,32.8,43.8,50.)
        yield web if s>0 else web.mirror(b.Plane.YZ)


def chassis():
    # Keep the current tread cutouts, four floor bolts, side latches and
    # single Ø35.2 front caster recess. The tail has no caster or pilots.
    floor=floor_windows(rrect_prism(-81.1,81.1,-81.1,81.1,21.1,20.,23.)-wheel_floor_relief())
    # Fill the two obsolete service-cover receivers produced by floor_windows.
    floor+=box(23.5,30.5,46.5,51.5,20.,23.)+box(-30.5,-23.5,46.5,51.5,20.,23.)
    caster=rear_caster_boss() & box(-30,30,-80.6,-35,22,36)
    body=union([floor,caster,tower(),*braces()])
    cuts=[cyl(CASTER_RECESS_R,8,at=(0,-62,19.))]
    for x,y in ref.CASTER_PTS:cuts.append(cyl(TAP_PILOT_R,6.8,at=(x,y,26)))
    for s in (-1,1):
        x=s*CLIP_X
        cuts.append(box(x-3.3,x+3.3,-76.1,-73.2,19,24))
        for y in FOOT_Y:cuts.append(cyl(1.7,5,at=(s*FOOT_X,y,19)))
        for x,ys in [(43,(-64,-32)),(56,(-59,-50))]:
            for y in ys:cuts.append(cyl(1.7,5,at=(s*x,y,19)))
        for y in ROWS:
            x=s*29
            # Through screw from underneath; no deep head pocket alongside P2.
            body+=cyl(3.05,9.2,at=(x,y,22.8))
            cuts.append(cyl(1.45,14,at=(x,y,19)))
    return body.cut(*cuts)


def pack_slide():
    # Print upside-down. Two deep runners span the raised front caster.
    shelf=rrect_prism(-50.4,50.4,-72.5,-22.,3.,32.3,34.7)
    for s in (-1,1):
        x=s*43
        shelf+=rrect_prism(x-4,x+4,-69,-27,3.5,23.,32.6)
        for y in (-64,-32):shelf-=cyl(TAP_PILOT_R,7,at=(x,y,22))
    return shelf


def camera_bridge():
    # The entire back of the U frame and the two 3 mm thick screw ears
    # share a print plane. The camera does not load the pack or door.
    bridge=box(-59,59,-54,-46.5,58.,61.4)
    for s in (-1,1):
        x=s*56
        leg=box(x-3,x+3,-63,-46.5,23.,60.)
        for y in (-59,-50):leg-=cyl(TAP_PILOT_R,7,at=(x,y,22))
        if s>0:leg+=box(51.,53.5,-63,-46.5,32,56)
        else:leg+=box(-53.5,-51.,-63,-46.5,32,56)
        x=s*22.5
        ear=box(x-6,x+6,-49.5,-46.5,60.,80.)-cyl(1.7,6,'y',(x,-51,CAM_Z))
        bridge+=leg
        bridge+=ear
        bridge+=box(x-6,x+6,-68.5,-53,58.,61.4)+box(x-6,x+6,-68.5,-60.5,61.,62.)
    return bridge


def stack_saddle():
    # Four identical offset links between the 65 mm and 85 mm boards.
    # Low M2.5 heads on opposite faces; assembly is off-chassis in tiers.
    tab=rrect_prism(-10.75,3.75,-3.75,3.75,3.74,0,3.8)
    tab+=cyl(2.7,5.6,at=(-7,0,3.8))
    for x,z in [(0,2.05),(-7,-1.)]:
        tab-=cyl(1.45,12,at=(x,0,-1))
        tab-=cyl(2.6,2.75,at=(x,0,z))
    return tab
