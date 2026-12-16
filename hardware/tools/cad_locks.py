"""Integral rail keys, floor snaps and caster bayonet. Robot coordinates, mm."""
import build123d as b
from cad_common import box, cyl, hull_points, union
from params import FLOOR_TOP, CASTER_Y, CASTER_PLATE_T, CASTER_MOUNT_Z
from datums import CASTER_LEG_R, SIDE_BOSS_Y


# All keyholes admit a raised head at the forward end. Drop the tray 5 mm
# aft, then slide it forward. The outboard cheek on each front slot flexes
# sideways past the neck; vertical loads go through the solid rear land.
SLIDE = 5.
LOCK_PLAY = 0.   # nominal contact on retaining faces, not the loading openings
DECK_THROW = .425


def side_shape(s, sign):
    return s if sign > 0 else s.mirror(b.Plane.YZ)


def rail_key(x, y, z):
    # Full-height shoulders on top of a 45+ degree lead, not a floating cap.
    stem = box(-1.5, 1.5, -1.6, 1.6, -.25, 2.25)
    crown = hull_points([(a*w, b_*1.6, h) for a in (-1,1) for b_ in (-1,1)
                         for w,h in [(1.5,2.25),(3,3.95)]])
    return (stem + crown + box(-3,3,-1.6,1.6,3.95,5.35)).translate((x,y,z))


def keyed_plate(plate, posts, z):
    for x,y in posts:
        front = y > -50
        # The two decks use staggered rows so neither track is blocked by
        # a column. Front extension supports the free end of the fork.
        a = abs(x)
        over = 5.3 if front else 4.7
        ear = box(a-6,a+over,-5,9.1,0,3)
        neck = 1.5+LOCK_PLAY
        end = 1.6+LOCK_PLAY
        slot = box(-neck,neck,-end,SLIDE+1,-1,4)
        slot += hull_points([(s*w,v,h) for s in (-1,1) for v in (-end,SLIDE+1)
                             for w,h in [(neck,2.25),(neck+1.8,4.29)]])
        slot += box(-3.3,3.3,SLIDE-1.9,SLIDE+1.9,-1,4)
        if front:
            # Outboard spring isolated from the keyhole bevel. A ramp on
            # the entry flank and a square stop on the exit flank.
            ear += box(a-1,a+over,-16,0,0,3)
            slot += box(neck,3.3,-3,5,-1,4)
            slot += box(2.5,3.3,-13.5,-2.5,-1,4)
            slot += box(3.3,6,3.1,4.5,-1,4)
            barb = hull_points([(u,v,h) for u,v in [(3.5,end),(1.5-DECK_THROW,end),(1.5-DECK_THROW,2.5),
                                (1.7,3.1),(3.5,3.1)] for h in (0,1.9)])
            # Continue the bearing face along the flexible cheek. Without
            # this land a single locked specimen can float into the relief.
            # Keep the back of the cheek clear of the rigid slot corner;
            # a coincident edge here would fuse the moving spring.
            barb += box(neck,3.5,-.75,end+.1,0,1.9)
        loc = (0,y,z)
        plate += side_shape(ear,x).translate(loc)
        plate -= side_shape(slot.translate((a,0,0)),x).translate(loc)
        if front:
            plate += side_shape(barb.translate((a,0,0)),x).translate(loc)
    return plate


# Each hook passes through a window in the floor. The long end of the
# adjoining floor beam can be pushed away with a fingertip from below.
SIDE_X = 76.
SIDE_THROW = .725
FRONT_X = 40.
FRONT_THROW = .70
FRONT_HALF = 4.
NOSE_Y = 55.


def floor_windows(floor):
    slot = box(-1.95,2.7,-3,3,18,24)
    slot += box(-1.95,-1.2,-16,0,18,24)
    slot += box(-5.33,-4.1,-16,4.25,18,24)
    slot += box(-5.33,1,3,4.25,18,24)
    for sign in (-1,1):
        floor -= side_shape(slot.translate((SIDE_X,SIDE_BOSS_Y,0)),sign)
        floor -= box(sign*FRONT_X-FRONT_HALF,sign*FRONT_X+FRONT_HALF,45,49,18,24)
    return floor


def shell_hooks(bosses):
    x,y = SIDE_X,SIDE_BOSS_Y
    # Tapered cam with a flat return under the floor.
    for sign in (-1,1):
        section = [(-1.95,24),(2.7,24),(2.7,18.35),(-1.65,18.35),
                   (-1.95-SIDE_THROW,19.55),(-1.95-SIDE_THROW,20),(-1.95,20)]
        wire = b.Wire.make_polygon([(x+u,y-3,v) for u,v in section])
        hook = b.Solid.extrude(b.Face(wire),(0,6,0))
        bosses += side_shape(hook,sign)
    return bosses


def nose_locators():
    """Rigid left/right floor shoulders; load travels here, not to the lens."""
    lug=box(61,68,51,NOSE_Y,22.8,27)
    lug+=hull_points([(x,y,z) for x in (61,68) for y,z in
                      [(51,27),(NOSE_Y,27),(NOSE_Y-1,28),(51,28)]])
    return lug+lug.mirror(b.Plane.YZ)


def nose_seats():
    """A roof-down ramp behind each front corner to mate with a floor lug."""
    seat=hull_points([(x,y,z) for x in (61,68)
                      for y,z in [(NOSE_Y,23),(NOSE_Y,29),(71,50),(71,23)]])
    return seat+seat.mirror(b.Plane.YZ)


def panel_tab(sign, drop=0.):
    """Horizontal spring and upward hook. Press down to release.

    The optional displacement is a clearance gauge only, not FEA.
    """
    x=sign*FRONT_X
    def section(y,z):
        t=min(1.,max(0.,(64.-y)/15.))
        return z-drop*t*t*(3-2*t)
    segments=[43.,49.,53.,57.,61.,64.,66.] if drop else [43.,66.]
    beam=union([hull_points([(u,y,section(y,z)) for u in (x-FRONT_HALF,x+FRONT_HALF)
                             for y in (a,c) for z in (18.4,20)])
                for a,c in zip(segments,segments[1:])])
    tooth=hull_points([(u,y,z-drop) for u in (x-FRONT_HALF,x+FRONT_HALF)
                       for y,z in [(45,19.8),(46.4,20+FRONT_THROW),
                                   (49,20+FRONT_THROW),(49,19.8)]])
    return beam+tooth


# The three stems descend into circular-arc tracks. A tangential toe
# underlaps the floor after a short turn. A floor spring catches one stem.
BAYONET = 16.
ANGLES = (90., 200., 340.)


def radial(s, a):
    return s.rotate(b.Axis.Z,a).translate((0,CASTER_Y,0))


def sector(r0,r1,a0,a1,z0,z1):
    arc = b.Solid.make_cylinder(r1,z1-z0,angle=a1-a0) - cyl(r0,z1-z0+2,at=(0,0,-1))
    return arc.rotate(b.Axis.Z,a0).translate((0,0,z0))


def caster_windows(floor):
    r = CASTER_LEG_R
    for a in ANGLES:
        track = sector(r-1.85,r+1.85,-BAYONET-5.5,4.5,19,24)
        track += sector(r-2.2,r+4.25,-BAYONET-5.5,-BAYONET+5.5,19,24)
        floor -= radial(track,a)
    # Tangential spring: open end beside the entry, root past the stop.
    slit = sector(r-4.35,r-3.75,-23,25,19,24) + sector(r-4.35,r-1.75,-24,-20,19,24)
    floor -= radial(slit,90)
    # Edge radial to the locked stem. Maximum radial intrusion 0.35 mm.
    tooth = hull_points([(u,v,h) for u,v in [(r-2.9,-3.1),(r-1.54,-1.25),
                        (r-1.50,0),(r-2.9,0)] for h in (20,23)]).rotate(b.Axis.Z,-4.5)
    return floor + radial(tooth,90)


def bayonet_mount():
    z0 = CASTER_MOUNT_Z
    z1 = z0 + CASTER_PLATE_T
    r = CASTER_LEG_R
    # Disc down on bed, ribs spanning between disc and legs. Full landing
    # pads support the chassis independent of the axial clearance at the toe.
    disc = cyl(17.6,z1-z0,at=(0,CASTER_Y,z0))
    for a in ANGLES:
        rib = box(13,r+3.5,-4,4,z0,z1)
        pad = box(r-3.7,r+3.5,-4,4,FLOOR_TOP,z1)
        stem = sector(r-1.85,r+1.85,-4.5,4.5,17.3,23.5)
        foot = sector(r-1.85,r+3.8,-4.5,4.5,17.3,20)
        foot &= cyl(r+4.15,2.70,at=(0,0,17.3),r2=r+1.85)
        disc += radial(union([rib,pad,stem,foot]),a)
    return disc
