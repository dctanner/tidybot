"""Front stack, flush shoulder and independent removable UPS carrier."""
import build123d as b
from service_params import *
from cad_gemini_fit import back_panel,lower_cam,side_cam
from cad_custom import rear_caster_boss
from cad_wheels import wheel_floor_relief
from cad_socket import FOOT_Y,FOOT_X
from cad_locks import SIDE_X,SIDE_BOSS_Y
from cad_stack import pi_supports
from cad_fixings import countersink
from cad_pi5 import PI_SEAT
from cad_hat_mount import PI_LAND,HEAD_POCKET_R,CLEAR_R
from cad_shoulder import (POCKET_X,POCKET_Y,tower_to_robot,servo_screw_axes,_teardrop_x,cable_notch,
                          truss_windows,housing_reliefs)
from params import (HOUSING_R,SERVO_FLOOR_Z,CASTER_RECESS_R,TAP_PILOT_R,TAP_HEAD_R,SERVO_LAND_T)


def tower():
    # The lower tower stays upright. The whole pocket, its clamp lands and
    # the arm follow the same transform as the case-width opening in the roof.
    def level(z):
        return xf(rrect_wire(-21.3,20.4,-11.7,19.7,HOUSING_R,z),TILT).wires()[0]
    body=b.Solid.make_loft([rrect_wire(-22,22,-9.1,23.,6.,22.6),
        rrect_wire(-22,22,-9.1,23.,6.,31.),rrect_wire(-18.55,18.55,-9.1,20.5,6.5,61.),
        rrect_wire(-18.8,18.8,-9.1,20.5,6.,72.-DROP),level(100.),level(TOWER_RIM_Z)],ruled=True)
    core=b.Solid.make_loft([rrect_wire(-20,20,-7.1,21,4,23),
        rrect_wire(-20,20,-7.1,21,4,31),rrect_wire(-16.4,16.4,-6.9,18.,4,61),
        rrect_wire(-16.5,16.5,-6.5,17.8,4.,84-DROP)],ruled=True)
    core &= hull_points([(x,y,z) for x in (-30,30) for y,z in
                         [(-18,20),(-18,59),(5,82-DROP),(25,61),(25,20)]])
    # Back the flat tab seat and blind pilot inside the hollow tower.
    # Grow inwards on slopes rather than hanging a boss in the cavity.
    backing=hull_points([(x,y,z) for x in (-7.,7.) for y,z in
        [(20.3,48.5),(16.8,52.5),(16.8,58.),(11.5,65.),(11.5,72.),(20.3,72.)]])
    cuts=[core-backing]
    replaced=0
    for window in truss_windows():
        if window.bounding_box().max.Z>=73:continue
        tool=tower_to_robot(window)
        if tool.is_inside((0,20,56.5)):
            replaced+=1
        else:cuts.append(tool)
    if replaced!=1:raise ValueError('Expected one central rear truss window')
    # Use the stock STS3215 snug datums in the pitched tower frame.
    # Tighten only the four case walls, not the cover, rib or cable reliefs.
    left,right=POCKET_X
    pocket=[box(left,right,*POCKET_Y,SERVO_FLOOR_Z,130.),
        box(16,18.3,6.5,21.5,SERVO_FLOOR_Z,130.),box(-17.4,-14.5,4.55,23.45,109.05,130.),
        cable_notch(),*housing_reliefs()]
    for s,y,z in servo_screw_axes():
        land=(left if s<0 else right)+s*SERVO_LAND_T
        pocket.append(_teardrop_x(1.1,land-.5 if s<0 else right-.5,3.7,y,z))
        pocket.append(_teardrop_x(2.3,land-6 if s<0 else land,6,y,z))
    return body.cut(*cuts,*[xf(tower_to_robot(p),TILT) for p in pocket])


def wheel_wall():
    """Carry the forward cross-wall into the full width of the tower flat."""
    return (box(-41,41,WALL_Y-WALL_T/2,WALL_Y+WALL_T/2,22.8,23.+WALL_H)
            +box(-16.,16.,22.3,WALL_Y,22.8,23.+WALL_H))


def rear_wall():
    # Join the existing guard returns. Keep the centre below the push-button
    # body and its reserved lead path without breaking the wall at floor level.
    y=REAR_POINTS[1][1]
    profile=[(-25.,22.8),(25.,22.8),(25.,34.),(23.5,34.),(19.,31.8),
             (-19.,31.8),(-23.5,34.),(-25.,34.)]
    face=b.Face(b.Wire.make_polygon([(x,y-3.5,z) for x,z in profile]))
    return b.Solid.extrude(face,(0,2.2,0))


def rear_foot_brace():
    """Square return from the inboard guard to the rear of the wheel web."""
    # Parallel to the forward cross-wall, perpendicular to the mount.
    # The lead crosses above this flat top during outboard installation.
    return box(25.,41.,44.,44.+WALL_T,22.8,28.)


def guard():
    # Right guard, open overhead for connection.
    x,y=REAR_POINTS[1]
    inner=hull_points([(u,v,h) for u in (23.5,25.8) for v,h in
                       [(26.,22.8),(y-3.,22.8),(y-3.,39.),(48.,39.),(26.,33.)]])
    end=box(23.5,x,y-3.5,y-1.3,22.8,34.)
    # The seat and slim post share the guard's rear web.
    end+=box(38.6,x,y-1.55,y+.65,22.8,SEAT_Z)
    end+=cyl(POST_R,SEAT_Z-22.8,at=(x,y,22.8))
    end-=cyl(TAP_PILOT_R,PILOT_DEPTH+1,at=(x,y,SEAT_Z-PILOT_DEPTH))
    return inner+end+rear_foot_brace()


def mounting_eye(x,z):
    y=GEM_FACE-GEM_GRIP
    through=cyl(1.7,8,at=(0,0,-7))+countersink(0,0,0,up=False)
    return through.rotate(b.Axis.X,90).translate((x,y,z))


def carrier_tower():
    out=tower()
    # Recess only the centre of the pitched rear skin so the tab sits
    # flush on a vertical face, clear of the acrylic starting at Y23.1.
    half=UPS_TAB_W/2+.5
    out-=box(-half,half,UPS_LAND,25.,SEAT_Z-.6,UPS_TAB_TOP+.6)
    out-=cyl(TAP_PILOT_R,PILOT_DEPTH+1,'y',(0,UPS_LAND-PILOT_DEPTH,UPS_AXIS_Z))
    x,z=GEM_AXIS
    # An inclined foot brings a small vertical land out to the rear PCB
    # rail without a separate post. Stop the pilot before the servo pocket.
    # Start within the rounded tower corner, flaring out to the full
    # bearing width only above it. No isolated outer tip at the first layer.
    out+=hull_points([(u,-7.8,z-11.) for u in (x+1.,x+4)] +
        [(u,v,h) for u in (x-4,x+4) for v,h in
         [(GEM_FACE,z-3.25),(GEM_FACE,z+4.),(-9.,z+4.)]])
    out-=cyl(TAP_PILOT_R,PILOT_DEPTH+1,'y',(x,GEM_FACE-1,z))
    return out


def wire_fence():
    """Thin wire barrier following the tyre, integral with the side rail."""
    from params import AXLE_Y,AXLE_Z,WHEEL_R
    # Leave a 5.5 mm corridor alongside the acrylic. End before the
    # vertical driver path. Round both upper ends to protect the jacket.
    inside,thickness=52.,1.4
    end=REAR_POINTS[1][1]-4.5
    start=UPS_FACE+4.
    blade=box(inside,inside+thickness,start,end,PLATE_TOP,80.)
    blade &= cyl(WHEEL_R+3.5,4.,'x',(inside-1.,AXLE_Y,AXLE_Z))
    blade=blade.solids()[0].fillet(2.,[e for e in blade.edges().filter_by(b.Axis.X)
                                      if e.center().Z>PLATE_TOP+1])
    foot=hull_points([(u,v,h) for h in (SEAT_Z,PLATE_TOP) for u,v in
                      [(46.,UPS_FACE),(47.,UPS_FACE),(inside+thickness,start),
                       (inside+thickness,end),(46.,end)]])
    return foot+blade


def ups_upright():
    """Flat-bottomed integral wall, countersink facing the empty tray."""
    h=UPS_TAB_W/2
    tab=box(-h,h,UPS_LAND,UPS_FACE,SEAT_Z,UPS_TAB_TOP)
    tab=tab.fillet(2.,[e for e in tab.edges().filter_by(b.Axis.Y)
                       if e.center().Z>UPS_TAB_TOP-.01])
    hole=cyl(1.7,UPS_GRIP+2,at=(0,0,-UPS_GRIP-1))+countersink(0,0,-UPS_RECESS,up=False)
    hole+=cyl(TAP_HEAD_R,UPS_RECESS+1,at=(0,0,-UPS_RECESS))
    return tab-hole.rotate(b.Axis.X,-90).translate((0,UPS_FACE,UPS_AXIS_Z))


def ups_adapter():
    y=UPS_FACE
    plate=hull_points([(x,v,z) for x in (-47,47) for v,z in
        [(y,SEAT_Z),(29.,SEAT_Z),(29.,53.1),(27.4,PLATE_TOP),(y,PLATE_TOP)]])
    plate+=box(-3.,3.,y,29.,SEAT_Z,PLATE_TOP)
    plate+=ups_upright()
    arm=box(38.,47.,y,80.,SEAT_Z,PLATE_TOP)+wire_fence()
    # Keep the frame corners on the bed without thickening the whole rail.
    arm+=hull_points([(34.,29.,52.),(38.,33.,52.),(38.,29.,52.),
                      (34.,29.,53.),(38.,33.,53.),(38.,29.,54.8)])
    x,v=REAR_POINTS[1]
    arm+=hull_points([(u,t,h) for u,t in [(46.,v-12.),(x+3.5,v-3.2),
                       (x+3.5,v+3.2),(46.,v+12.)] for h in (SEAT_Z,PLATE_TOP)])
    arm-=cyl(1.7,6.,at=(x,v,SEAT_Z-1))
    arm-=countersink(x,v,PLATE_TOP,up=False)
    plate+=arm+arm.mirror(b.Plane.YZ)
    for x,y in UPS_HOLES:
        # The kit base rests directly on the flat rails. Counterbore
        # nothing in the acrylic: only the printed underside is countersunk.
        plate-=cyl(KIT_BORE/2,PLATE_T+2,at=(x,y,SEAT_Z-1))
        plate-=cyl(KIT_MOUTH/2,(KIT_MOUTH-KIT_BORE)/2,at=(x,y,SEAT_Z),r2=KIT_BORE/2)
    return plate


def vent_back():
    """Rear face flush with the trim; full-depth vertical air passages.

    Only the two screw lands reach the camera. Leave a common air gap
    across the ends of the camera's own cooling ribs between the lands.
    """
    w=CAM_WIDTH/2+CAM_PLAY-BACK_PLAY
    front=POST_BACK-BACK_SKIN
    # The full back now starts on the same bed plane as the four PCB
    # lands. The three pitched openings replace the 26 mm flat bridge.
    panel=back_panel(front,POST_BACK)+box(-w,w,front,POST_BACK,BEARING,CAM_Z)
    # Locally thicken the outer posts towards the camera, preserving the
    # flush rear edge and all thirteen air passages. Ramp up from the web.
    tip=POST_BACK-SIDE_EAR_DEPTH
    ear=hull_points([(x,y,z) for x in (42.45,w) for y,z in
        [(front+.2,87.5),(tip,91.5),(tip,100.),(front+.2,100.)]])
    cam=side_cam()
    panel+=ear+ear.mirror(b.Plane.YZ)
    panel-=cam+cam.mirror(b.Plane.YZ)
    for x in ARCH_CENTRES:
        outline=[(-4.75,BACK_SILL),(4.75,BACK_SILL),(4.75,88.05),
                 (0.,93.05),(-4.75,88.05)]
        wire=b.Wire.make_polygon([(x+dx,front-1,z) for dx,z in outline])
        panel-=b.Solid.extrude(b.Face(wire),(0,BACK_SKIN+2,0))
    # Retain the full-width V2 bearing faces around the M3 bores. Grow
    # their lower edges out of the wall instead of suspending them.
    for x in CAM_SCREWS:
        land=hull_points([(u,y,z) for u in (x-6.,x+6.) for y,z in
            [(front+.3,85.75),(BACK,CAM_BOTTOM-.55),(BACK,CAM_Z+5.5),(front+.3,CAM_Z+5.5)]])
        if x<0:
            # Grow the inner corner from the fixed web beside the moved
            # driver opening, rather than starting it in mid-air.
            land-=hull_points([(u,y,z) for y in (BACK-1.,front+1.) for u,z in
                [(-23.25,85.75),(-16.,94.),(-16.,85.),(-23.25,85.)]])
        panel+=land
    # True semicircles avoid tiny flats where a rounded rectangle would
    # leave hairline faces. The 1.85 mm strips between channels are fins.
    radius=VENT_W/2
    z1=VENT_Z+VENT_H/2-radius
    for x in VENT_X:
        # Extend the outer banks down to the new sill, retaining the
        # upper vent geometry and the original web spacing.
        z0=(TOP+.2 if abs(x)>LATCH_X else VENT_Z-VENT_H/2)+radius
        slot=box(x-radius,x+radius,front-1,POST_BACK+1,z0,z1)
        for z in (z0,z1):
            slot+=cyl(radius,BACK_SKIN+2,'y',(x,front-1,z))
        panel-=slot
    return panel


def anchor_arm():
    # Return from the -X rear land on the clear side of the P2 header.
    x,z=GEM_AXIS
    arm=box(x-4.,PI_HOLES[2][0],GEM_FACE-GEM_GRIP-3.,GEM_FACE,BEARING,TOP)
    arm+=box(x-4.,x+4.,GEM_FACE-GEM_GRIP,GEM_FACE,BEARING,z+4.)
    return arm-mounting_eye(x,z)


def stack_rails():
    """Flat printed ladders around the rotated DDSM solder tails."""
    def rail(x0,x1,y0,y1):
        return box(x0,x1,y0,y1,BEARING,TOP)
    x0,x1=sorted({x for x,y in PI_HOLES})
    front,rear=sorted({y for x,y in PI_HOLES})
    bars=[rail(x0-2.8,x0+2.8,front,rear),rail(x1+3.,x1+7.,front,rear)]
    bars.extend(rail(x1,x1+7.,y-2.8,y+2.8) for y in (front,rear))
    bars.extend(cyl(2.8,CAP_T,at=(x,y,BEARING)) for x,y in PI_HOLES)
    bars.extend([rail(-26.,26.,-50.,-45.),rail(26.,x1+7.,-40.,POST_BACK-BACK_SKIN)])
    return union(bars)


def camera_base():
    base=stack_rails()
    # The seats, back bearings and clip guides all rise from the rails.
    for sign in (-1,1):
        x0=LATCH_X-SADDLE_WIDTH
        toe=SILL_END+.25
        # A narrow rib carries the complete V2 curve down to the bed.
        # The outer face stays on the existing clip datum.
        profile=[(-59.3,BEARING),(POST_BACK-BACK_SKIN,BEARING),
                 (POST_BACK-BACK_SKIN,CAM_BOTTOM-.55),
                 (PAD_END,CAM_BOTTOM-.55),(PAD_END,pad_top(PAD_END))]
        points=[(x0,y,z) for y,z in profile+[(toe,pad_top(toe)),(toe,88.-DROP)]]
        saddle=b.Edge.make_bezier(*[(x0,y,z) for y,z in
                                    zip(np.linspace(toe,PAD_END,4),SEAT_HEIGHTS)])
        outline=b.Wire.combine([saddle]+[b.Edge.make_line(a,c) for i,(a,c) in
            enumerate(zip(points,points[1:]+points[:1])) if i!=len(profile)-1])[0]
        leg=b.Solid.extrude(b.Face(outline),(SADDLE_WIDTH,0,0))
        # Support the full nose and adjoining beam, not the free spring span.
        shelf=hull_points([(a,y,z) for y in (-51.6,-44.15) for a,z in
                           [(28.,82.),(31.65,86.),(31.65,TRIM_BOTTOM),(28.,TRIM_BOTTOM)]])
        # Stop the surround on the front sill, not on the camera itself.
        stop=hull_points([(x,y,z) for x in (x0,27.5) for y,z in
            [(SILL_END,84.2),(SILL_END,89.35),(toe,89.75),(toe,83.8)]])
        rib=(leg+shelf+stop)-lower_cam()
        # Local underside relief for the shifted board's J4, DC1 and H1
        # solder tails. Return to the full saddle width on a ramp.
        def relief(x,y0,y1,z):
            return hull_points([(u,v,h) for v in (y0,y1) for u,h in
                [(x0-1.,BEARING-1.),(x,BEARING-1.),(x,z),(x0-1.,z+x-x0+1.2)]])
        if sign>0:
            rib-=relief(26.4,-56.4,-52.,79.)
        else:
            rib-=relief(26.55,-44.9,-41.,78.65)
            rib-=relief(25.35,-52.,-50.2,77.3)
        base+=rib if sign>0 else rib.mirror(b.Plane.YZ)
    base+=vent_back()+anchor_arm()
    for x in CAM_SCREWS:
        base-=cyl(1.7,8.,'y',(x,BACK-1,CAM_Z))
        base-=cyl(COUNTER_R,HEAD_RECESS+1.,'y',(x,BACK+CAM_GRIP,CAM_Z))
    # Keep the stack screws accessible after shifting both post rows.
    for x,y in PI_HOLES:
        base-=cyl(CLEAR_R,7.,at=(x,y,BEARING-1))
        # Open-sided seats rather than circular rebates tangent to a rail.
        base-=box(x-(3.25 if x<0 else 3.),x+3.,y-3.,y+3.,HAT_SEAT,TOP+.5)
    return base


def side_window():
    """Short side spring. Keep the existing hook and its fixed stop faces."""
    tip=3.
    root=tip-SIDE_SPAN
    inner=-4.1
    # A narrow root and a short diagonal bearing face let the cam clear
    # first near the root, retaining the full catch at the free end.
    edge=-2.3
    outline=[(edge,root+.65),(edge+1.3,root+.65),(edge+1.3,-3.),
             (2.7,-3.),(2.7,tip),(-1.95,tip),(-1.95,0.),(edge,-3.)]
    wire=b.Wire.make_polygon([(x,y,HEM-1) for x,y in outline])
    cut=b.Solid.extrude(b.Face(wire),(0,0,5.))
    cut+=cyl(.65,5.,at=(edge+.65,root+.65,HEM-1))
    r=SIDE_RELIEF/2
    cut+=box(inner-2*r,inner,root+r,tip+1.25,HEM-1,HEM+4)
    cut+=cyl(r,5.,at=(inner-r,root+r,HEM-1))
    cut+=box(inner-.1,1.,tip,tip+1.25,HEM-1,HEM+4)
    return cut.translate((SIDE_X,SIDE_BOSS_Y,0))


def rear_window():
    """Transverse floor spring, rounded at its inboard root."""
    x,y=CLIP_X,BEAM_Y
    tip=x+CLIP_HALF-.45
    back=y+BEAM_W
    def slot(a,b,c,d):
        return box(a,b,c,d,HEM-1,HEM+4)
    # Guide the stem between two fixed cheeks. Leave a tool pocket on
    # the inboard side, separate from the 0.2 mm locating clearances.
    cut=slot(x-CLIP_HALF-REAR_PLAY,x+CLIP_HALF+REAR_PLAY,CLIP_FRONT-REAR_PLAY,y)
    cut+=slot(x-CLIP_HALF-3.5,x,y-1.85,y)
    cut+=slot(BEAM_ROOT+.7,x,y-1.4,y)
    cut+=cyl(.7,5.,at=(BEAM_ROOT+.7,y-.7,HEM-1))
    cut+=slot(tip,tip+1.3,y-.1,back+BEAM_GAP)
    r=BEAM_GAP/2
    cut+=slot(BEAM_ROOT+r,tip+.1,back,back+BEAM_GAP)
    return cut+cyl(r,5.,at=(BEAM_ROOT+r,back+r,HEM-1))


def chassis():
    floor=rrect_prism(-81.1,81.1,FLOOR_Y,81.1,21.1,20.,23.)-wheel_floor_relief()
    for window in (side_window(),rear_window()):
        floor-=window+window.mirror(b.Plane.YZ)
    caster=rear_caster_boss().translate(CASTER_SHIFT) & box(-30,30,FLOOR_Y,-24,22,36)
    seats=[xf(p,STACK_POSE) for p in pi_supports()]
    rib=guard()
    body=union([floor,caster,carrier_tower(),*seats,wheel_wall(),rear_wall(),rib,rib.mirror(b.Plane.YZ)])
    cuts=[cyl(CASTER_RECESS_R,8,at=(CASTER_X,CASTER_Y,19.))]
    for x,y in ref.CASTER_PTS:cuts.append(cyl(TAP_PILOT_R,6.8,at=(x+CASTER_X,y+CASTER_SHIFT[1],26)))
    for x,y in PI_HOLES:
        seat=PI_SEAT-PI_LAND
        cuts.append(cyl(HEAD_POCKET_R,seat-19.,at=(x,y,19.)))
        cuts.append(cyl(CLEAR_R,PI_SEAT-seat+2,at=(x,y,seat-1)))
    for s in (-1,1):
        for y in FOOT_Y:cuts.append(cyl(1.7,5,at=(s*FOOT_X,y,19)))
    return body.cut(*cuts)
