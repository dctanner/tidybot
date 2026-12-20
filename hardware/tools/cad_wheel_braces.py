"""Chassis-integral webs tying the shoulder to the removable hub mounts.

Each side has two independent walls. They curve into the wheel's axial
direction for a flat, high compression contact. No part of either wall
wraps the mount or crosses the vertical lead channel.
"""
from math import cos, sin, tan, radians

from build123d import Edge, Face, Solid, Wire

from cad_common import hull_points
from cad_wheels import AXLE_Y, BACK_X, handed
from params import FLOOR_TOP, MOUNT_WEB_CHANNEL, MOUNT_WEB_FLARE, MOUNT_WEB_T, MOUNT_WEB_Z, MOUNT_PAD_W


def land_y(direction):
    """Centre of the front (-1) or rear (+1) pad on either mount."""
    return AXLE_Y + direction * (MOUNT_WEB_CHANNEL + MOUNT_WEB_T) / 2


def _outline(direction, z, flare=0.):
    """Plan of one +X wall. Both arcs are tangent to the incoming and exit legs."""
    y = land_y(direction)
    # Root the webs in the solid corner strips outside the truss windows.
    root_x, degrees, radius = (16., 38., 8.) if direction < 0 else (13., 58., 6.)
    theta = radians(degrees)
    end_x = 32.
    root_y = y - (end_x - radius*tan(theta/2) - root_x)*tan(theta)
    half = MOUNT_WEB_T/2 + flare

    def edge_points(d):
        def bend(a):
            return (end_x-(radius+d)*sin(a), y-radius+(radius+d)*cos(a), z)
        return ((root_x-d*sin(theta), root_y+d*cos(theta), z),
                bend(theta), bend(theta/2), bend(0), (BACK_X, y+d, z))

    p,q,r,s,t = edge_points(half)
    a,b,c,d,e = edge_points(-half)
    line,arc = Edge.make_line, Edge.make_three_point_arc
    return Wire([line(p,q), arc(q,r,s), line(s,t), line(t,e),
                 line(e,d), arc(d,c,b), line(b,a), line(a,p)])


def _web(direction):
    z0,z1 = MOUNT_WEB_Z
    start = FLOOR_TOP + 1.6
    plan = _outline(direction,start)
    foot = Solid.make_loft([_outline(direction,FLOOR_TOP-.15,MOUNT_WEB_FLARE),
                            plan], ruled=True)
    wall = foot + Solid.extrude(Face(plan),(0,0,45))
    # Keep a little space at the bottom for the fastener recesses. The
    # load-bearing face itself is exactly at BACK_X, with no preload.
    # The shallower rear crest leaves the XT60 and its lift path free.
    slope = .52 if direction < 0 else .14
    x = BACK_X
    # Broaden the last 8 mm of each wall into a bearing pad. Grow only
    # away from the lead, above the locknut slots and lower screw heads.
    y = land_y(direction)-direction*MOUNT_WEB_T/2
    pad = hull_points([(x-u,y+direction*v,h)
                       for u,v,h in [(0,0,31.5),(0,MOUNT_WEB_T,31.5),
                                     (0,MOUNT_PAD_W,z0),(0,MOUNT_PAD_W,z1),
                                     (0,0,z1),(8,0,31.5),(8,MOUNT_WEB_T,31.5),
                                     (8,0,z1+8*slope),(8,MOUNT_WEB_T,z1+8*slope)]])
    wall += pad
    profile = [(0,22),(x-2,22),(x-2,z0-2.5),(x,z0),(x,z1),(0,z1+slope*x)]
    return wall & hull_points([(u,v,h) for u,h in profile for v in (0.,50.)])


def wheel_braces():
    """Fuse before cutting the tower cavity so the internal vault stays open."""
    for direction in (-1,1):
        right = _web(direction)
        yield right
        yield handed(right,'left')
