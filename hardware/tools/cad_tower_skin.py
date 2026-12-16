"""Tangent rounded-rectangle sweep for the integrated shoulder.

Use control sections rather than interpolating each change in width. A
quadratic B-spline with simple internal knots is C1 along the tower. The
eight patches are exact lines and rational quarter circles in plan. They
share the same height parameter, so the edges join tangentially even as
the corner radius changes. No mesh interpolation or stepped loft bands.
"""
from math import sqrt

import build123d as b
from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeFace
from OCP.Geom import Geom_BSplineSurface
from OCP.gp import gp_Pnt
from OCP.TColgp import TColgp_Array2OfPnt
from OCP.TColStd import TColStd_Array1OfInteger, TColStd_Array1OfReal, TColStd_Array2OfReal

from cad_common import rrect_wire


def _array(cls, values):
    array = cls(1, len(values))
    for index, value in enumerate(values, 1):
        array.SetValue(index, value)
    return array


def _ring(z, x0, x1, y0, y1, r):
    if not 0 < 2*r < min(x1-x0, y1-y0):
        raise ValueError("Invalid tower corner radius")
    # Each group is a flat start, flat end, and tangent intersection.
    return [(x, y, z) for x, y in [
        (x0+r,y0), (x1-r,y0), (x1,y0),
        (x1,y0+r), (x1,y1-r), (x1,y1),
        (x1-r,y1), (x0+r,y1), (x0,y1),
        (x0,y1-r), (x0,y0+r), (x0,y0), (x0+r,y0)]]


def tower_skin(stations):
    """Clamped at the stem and the underside of the flush roof collar."""
    if any(a[0] >= b_[0] for a, b_ in zip(stations, stations[1:])):
        raise ValueError("Tower profiles must rise monotonically")
    rings = [_ring(*p) for p in stations]
    m = len(rings)
    knots = _array(TColStd_Array1OfReal, range(m-1))
    mult = _array(TColStd_Array1OfInteger, [3] + [1]*(m-3) + [3])
    faces = []
    for side in range(4):
        for start, n in ((3*side, 2), (3*side+1, 3)):
            points = TColgp_Array2OfPnt(1, n, 1, m)
            weights = TColStd_Array2OfReal(1, n, 1, m)
            for v, ring in enumerate(rings, 1):
                for u in range(1, n+1):
                    points.SetValue(u, v, gp_Pnt(*ring[start+u-1]))
                    weights.SetValue(u, v, sqrt(.5) if n == 3 and u == 2 else 1.)
            surface = Geom_BSplineSurface(
                points, weights, _array(TColStd_Array1OfReal, [0., 1.]), knots,
                _array(TColStd_Array1OfInteger, [n, n]), mult, n-1, 2)
            faces.append(b.Face(BRepBuilderAPI_MakeFace(surface, 1e-7).Face()))
    for z, x0, x1, y0, y1, r in (stations[0], stations[-1]):
        faces.append(b.Face(rrect_wire(x0, x1, y0, y1, r, z)))
    solid = b.Solid(b.Shell(faces))
    if not solid.is_valid or solid.volume <= 0:
        raise ValueError("Invalid tower skin")
    return solid
