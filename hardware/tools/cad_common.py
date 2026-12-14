"""Analytic OCCT primitives for the STEP generator, in millimetres.

No mesh-to-BREP conversion lives here. hull_points is only for deliberately
specified polyhedral design vertices (gussets, brackets), never tessellations.
"""
import math

import build123d as b
import numpy as np
from scipy.spatial import ConvexHull


def box(x0, x1, y0, y1, z0, z1):
    if min(x1 - x0, y1 - y0, z1 - z0) <= 0:
        raise ValueError("Box dimensions must be positive")
    return b.Solid.make_box(x1 - x0, y1 - y0, z1 - z0,
                            b.Plane(origin=(x0, y0, z0)))


def cyl(r, h, axis="z", at=(0, 0, 0), seg=64, r2=None):
    """True cylinder/cone; seg=6 deliberately denotes the hex nut recess."""
    if r <= 0 or h <= 0:
        raise ValueError("Cylinder dimensions must be positive")
    if seg == 6:
        if r2 is not None and r2 != r:
            raise ValueError("Tapered polygon not implemented")
        points = [(r * math.cos(i * math.pi / 3), r * math.sin(i * math.pi / 3), 0)
                  for i in range(6)]
        result = b.Solid.extrude(b.Face(b.Wire.make_polygon(points, close=True)), (0, 0, h))
    elif r2 is None or r2 == r:
        result = b.Solid.make_cylinder(r, h)
    else:
        result = b.Solid.make_cone(r, r2, h)
    if axis == "x":
        result = result.rotate(b.Axis.Y, 90)
    elif axis == "y":
        result = result.rotate(b.Axis.X, -90)
    elif axis != "z":
        raise ValueError(axis)
    return result.translate(at)


def rrect_wire(x0, x1, y0, y1, r, z=0):
    r = max(0.2, min(r, (x1 - x0) / 2 - 0.01, (y1 - y0) / 2 - 0.01))
    sketch = b.RectangleRounded(x1 - x0, y1 - y0, r)
    return sketch.faces()[0].outer_wire().translate(((x0 + x1) / 2, (y0 + y1) / 2, z))


def rrect_prism(x0, x1, y0, y1, r, z0, z1, n=10):
    if z1 <= z0:
        raise ValueError("Prism height must be positive")
    return b.Solid.extrude(b.Face(rrect_wire(x0, x1, y0, y1, r, z0)), (0, 0, z1 - z0))


def xf(shape, transform):
    t = np.asarray(transform, dtype=float)
    if t.shape != (4, 4):
        raise ValueError("Expected 4x4 transform")
    if not np.allclose(t[3], [0, 0, 0, 1], atol=1e-9):
        raise ValueError("Expected affine homogeneous transform")
    if not np.allclose(t[:3, :3].T @ t[:3, :3], np.eye(3), atol=1e-8):
        raise ValueError("Only rigid transforms/reflections are supported")
    # gp_GTrsf -> Trsf used by build123d.Matrix rejects some reflected frames.
    # SetValues constructs the orthogonal gp_Trsf directly, retaining circles,
    # cylinders and cones (unlike a general transform_geometry operation).
    from OCP.gp import gp_Trsf
    from OCP.BRepBuilderAPI import BRepBuilderAPI_Transform
    transform = gp_Trsf()
    transform.SetValues(*map(float, t[:3].flatten()))
    return b.Compound.cast(BRepBuilderAPI_Transform(shape.wrapped, transform, True).Shape())


def as_shape(value):
    if isinstance(value, (list, b.ShapeList)):
        return value[0] if len(value) == 1 else b.Compound(children=list(value))
    return value


def union(shapes):
    shapes = [s for s in shapes if s is not None]
    if not shapes:
        raise ValueError("Cannot fuse empty shape collection")
    result = shapes[0]
    for shape in shapes[1:]:
        result = as_shape(result.fuse(shape))
        if not result.solids():
            raise ValueError("OCCT fuse produced no solids")
    return result


def intersect(a, b_):
    return as_shape(a.intersect(b_))


def trim_above(shape, z):
    return intersect(shape, box(-1000, 1000, -1000, 1000, z, 1000))


def hull_points(points):
    """Convex polyhedron from sparse *design* points, with coplanar faces merged."""
    points = np.unique(np.asarray(points, dtype=float), axis=0)
    hull = ConvexHull(points)
    groups = {}
    for triangle, equation in zip(hull.simplices, hull.equations):
        key = tuple(np.round(equation, 7))
        groups.setdefault(key, set()).update(map(int, triangle))
    faces = []
    for equation, indices in groups.items():
        normal = np.array(equation[:3])
        vertices = points[sorted(indices)]
        center = vertices.mean(axis=0)
        u = vertices[0] - center
        u /= np.linalg.norm(u)
        v = np.cross(normal, u)
        angles = np.arctan2((vertices - center) @ v, (vertices - center) @ u)
        vertices = vertices[np.argsort(angles)]
        faces.append(b.Face(b.Wire.make_polygon(vertices.tolist(), close=True)))
    result = b.Solid(b.Shell(faces))
    if not result.is_valid or result.volume <= 0:
        raise ValueError("Invalid design-point hull")
    return result
