"""Main body shell, built in its print frame (roof on the bed).

Public solids are in robot coordinates, millimetres. Cross-sections have four
true circular arcs and four straight edges. The chamfer and straight-wall
intervals are ruled; blend intervals are continuous B-spline lofts through
exact circular-profile stations. The inside profile is the exact normal offset
of the 2-D chamfer/circle; the rear-wall lean is applied after that offset.
"""
from functools import lru_cache
import math
import numpy as np
from build123d import Edge, Wire, Plane, Solid
import datums as ref
from datums import P2R
from params import *
from cad_common import box, cyl, rrect_prism, xf, union, hull_points, intersect, trim_above

# Each arc interval is interpolated at this many sections (not mesh facets).
BLEND_SECTIONS = 9


def inset(key, w, offset=0.0):
    """Exact inward normal offset of the source chamfer/circular side profile."""
    chamfer, radius = EDGE[key]
    hc = chamfer + radius / math.sqrt(2)
    transition = chamfer + offset / math.sqrt(2)
    if w >= hc:
        return offset
    if w <= transition:
        return chamfer + radius * (1 - 1 / math.sqrt(2)) + offset * math.sqrt(2) - w
    return radius - math.sqrt(max(0.0, (radius - offset)**2 - (hc - w)**2))


def ring_wire(w, offset=0.0):
    """True rounded-rectangle wire: eight edges, all lines or circles."""
    side, front, rear = (inset(k, w, offset) for k in ('side', 'front', 'rear'))
    x0, x1 = -SHELL_W / 2 + side, SHELL_W / 2 - side
    y0, y1 = w * math.tan(THETA) + rear, SHELL_LU - front
    r = max(2.5, PLAN_R - max(side, front, rear))
    edges = [
        Edge.make_line((x0+r, y0, w), (x1-r, y0, w)),
        Edge.make_circle(r, Plane(origin=(x1-r, y0+r, w)), 270, 360),
        Edge.make_line((x1, y0+r, w), (x1, y1-r, w)),
        Edge.make_circle(r, Plane(origin=(x1-r, y1-r, w)), 0, 90),
        Edge.make_line((x1-r, y1, w), (x0+r, y1, w)),
        Edge.make_circle(r, Plane(origin=(x0+r, y1-r, w)), 90, 180),
        Edge.make_line((x0, y1-r, w), (x0, y0+r, w)),
        Edge.make_circle(r, Plane(origin=(x0+r, y0+r, w)), 180, 270),
    ]
    return Wire(edges)


def _envelope(offset, depth):
    # Partition at every exact derivative/curvature transition. The end segment
    # has constant dimensions and linear rear drift, so requires only two wires.
    transitions = [offset, depth]
    for chamfer, radius in EDGE.values():
        transitions += [chamfer + offset / math.sqrt(2), chamfer + radius / math.sqrt(2)]
    levels = sorted(set(z for z in transitions if offset <= z <= depth))
    chamfer_end = min(c + offset / math.sqrt(2) for c, _ in EDGE.values())
    arc_end = max(c + r / math.sqrt(2) for c, r in EDGE.values())
    pieces = []
    for lo, hi in zip(levels, levels[1:]):
        linear = hi <= chamfer_end + 1e-9 or lo >= arc_end - 1e-9
        zs = [lo, hi] if linear else np.linspace(lo, hi, BLEND_SECTIONS)
        pieces.append(Solid.make_loft([ring_wire(float(w), offset) for w in zs], ruled=linear))
    return xf(union(pieces), P2R())


@lru_cache(maxsize=1)
def envelopes():
    """Cached untrimmed (outer, inner, fit-clip) envelopes, in ROBOT frame."""
    return (_envelope(0.0, 126.0), _envelope(SHELL_T, 130.0), _envelope(SHELL_T + FIT, 130.0))


def _boss(wall, c, inward, z0, h=14.0, bore=9.0):
    if wall == 'y':
        y = front_y(SHELL_ZB) - 1
        ya, yb = sorted([y, y + inward * 13])
        lo, hi = (c - 5, min(ya, y - inward * 8)), (c + 5, max(yb, y - inward * 8))
        line = [(c - 5, y - inward * 8), (c + 5, y - inward * 8)]
        p = (c, y + inward * 7.0)
    elif wall == 'x':
        x = -inward * (SHELL_W / 2 - 1)
        xa, xb = sorted([x, x + inward * 13])
        lo, hi = (xa, c - 5), (xb, c + 5)
        line = [(x, c - 5), (x, c + 5)]
        p = (x + inward * 7.0, c)
    else:
        raise ValueError("wall must be 'x' or 'y'")
    block = box(lo[0], hi[0], lo[1], hi[1], z0, z0 + h)
    # Front-panel bosses print exterior-face-down and need only the block.
    # Side-shell bosses still need their ramp for the roof-down orientation.
    if wall == 'x':
        # Exactly six intentional design vertices, never tessellated surface points.
        wedge = hull_points([[lo[0], lo[1], z0+h], [hi[0], lo[1], z0+h],
                             [lo[0], hi[1], z0+h], [hi[0], hi[1], z0+h]] +
                            [[a, b, z0+h+18] for a, b in line])
        block = union([block, wedge])
    return block, cyl(M3_PILOT_R, bore, 'z', (p[0], p[1], z0-0.1), 24), p


@lru_cache(maxsize=1)
def shell_bosses():
    bs = [_boss('y', sx*40.0, -1, SHELL_ZB) for sx in (-1, 1)]
    bs += [_boss('x', ref.SIDE_BOSS_Y, -sx, SHELL_ZB) for sx in (-1, 1)]
    return intersect(union(b[0] for b in bs), envelopes()[0]), union(b[1] for b in bs), [b[2] for b in bs]


@lru_cache(maxsize=1)
def bracket_bosses():
    bs = [_boss('y', sx*ref.BRACKET_BOSS_X, -1, ref.BRACKET_BOSS_Z, h=10.0) for sx in (-1, 1)]
    return intersect(union(b[0] for b in bs), envelopes()[0]), union(b[1] for b in bs), [b[2] for b in bs]


@lru_cache(maxsize=1)
def shell_boss_keepout():
    bosses = union([shell_bosses()[0], bracket_bosses()[0]])
    return union(bosses.translate((dx, dy, 0)) for dx in (-0.6, 0.6) for dy in (-0.6, 0.6))


def _unsplit_shell():
    """Construction solid before the front panel is split off, and the chassis screw points."""
    outer, inner, _ = envelopes()
    # Cut the whole skin on the V1 horizontal rim plane in the robot frame.
    # Wheel faces remain covered above it, with no wheel arch or local drop.
    shell = trim_above(outer - inner, SHELL_ZB)
    bosses, holes, points = shell_bosses()
    bracket, bracket_holes, _ = bracket_bosses()
    shell = union([shell, bosses, bracket]) - holes - bracket_holes
    w, h = WINDOW['w'], WINDOW['h']
    window = rrect_prism(-w/2, w/2, -h/2, h/2, h/2-0.01, -8, 16)
    shell = shell - xf(window, ref.CAMT)
    px0, px1, py0, py1 = ref.INSERT_PLAN
    shell = shell - rrect_prism(px0-POD_REVEAL, px1+POD_REVEAL,
                               py0-POD_REVEAL, py1+POD_REVEAL,
                               POD_R+POD_REVEAL, 60, 200)
    # The upper-arm relief is cut in the shoulder insert only; the roof is not cut.
    from cad_hatch import shell_hardware
    shell = shell_hardware(shell,outer)  # bottom-open hatch and rocker
    # Exhaust through the vertical rear wall behind the electronics; the roof
    # stays unbroken. Four 5 x 26 mm slots at Z80...106 with 45-degree pointed
    # ends (~470 mm2), 2 mm webs between them. Roof-down, each slot closes at
    # its lower (robot) point without a bridge. They stay within |X|<13.1.
    # Passive ventilation geometry only, not a thermal qualification.
    for x in (-10.5, -3.5, 3.5, 10.5):
        outline = [(x, 80.), (x+2.5, 82.5), (x+2.5, 103.5), (x, 106.), (x-2.5, 103.5), (x-2.5, 82.5)]
        shell = shell - hull_points([(px, y, z) for y in (-90., -78.) for px, z in outline])
    return shell, points


def build_shell_parts():
    """Main roof-down shell and removable exterior-face-down front panel."""
    from cad_front_panel import split_front
    shell, _ = _unsplit_shell()
    parts = split_front(shell, envelopes()[0])
    return parts


def build_shell():
    """Main shell only, and the four chassis screw points."""
    return build_shell_parts()['body_shell'], shell_bosses()[2]
