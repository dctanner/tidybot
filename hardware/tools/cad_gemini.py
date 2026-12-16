"""Camera datums, two integral ears and a separate locating lip on the tower."""
import math
import build123d as b
import numpy as np
import datums as ref
from params import (CAM, M3_CLEAR_R, GEMINI_GRIP, GEMINI_SHELF, GEMINI_LIP_T,
                    GEMINI_LIP_W, GEMINI_END_R, BUTTON_LENGTH)
from cad_common import cyl, xf

CAMERA_GRIP = GEMINI_GRIP
CAMERA_HOLE_X = (-22.5,22.5)


def camera_frame():
    """Camera rear origin; local Y up the face and local Z toward the lens."""
    shift = np.eye(4)
    shift[2, 3] = -CAM['d']
    return np.array(ref.CAMT) @ shift


def camera_ear(side):
    """The lower tangent supports the boss; the upper arc sweeps into the neck."""
    t = camera_frame()
    half, r = CAMERA_HOLE_X[1], GEMINI_END_R
    def end(angle):
        return (side*(half+r*math.cos(angle)),30.,t[2,3]+r*math.sin(angle))
    slope = .90
    a, c = -math.atan(slope), math.radians(116.)
    x, _, z = end(a)
    root = (side*8.,30.,z-(abs(x)-8.)/slope)
    shoulder = (side*8.,30.,76.)
    end_x, _, end_z = end(c)
    tangent = (end_x-side*4.,30.,end_z+4./math.tan(c))
    outline = b.Wire([
        b.Edge.make_line(root,end(a)),
        b.Edge.make_three_point_arc(end(a),end(0.),end(c)),
        b.Edge.make_bezier(end(c),tangent,(side*12.,30.,72.),shoulder),
        b.Edge.make_line(shoulder,root),
    ])
    wing = b.Solid.extrude(b.Face(outline),(0,25,0))
    # The bearing plane exists only on the ears. Roll the inner end back
    # into the tower, instead of adding a plate across its front.
    def p(x,d):return (side*x,-26.,d)
    rear = -CAMERA_GRIP
    section = b.Wire([
        b.Edge.make_line(p(8.,rear),p(29.,rear)),
        b.Edge.make_line(p(29.,rear),p(29.,0)),
        b.Edge.make_line(p(29.,0),p(16.,0)),
        b.Edge.make_bezier(p(16.,0),p(13.,0),p(10.,-1.),p(8.,-2.7)),
        b.Edge.make_line(p(8.,-2.7),p(8.,rear)),
    ])
    plate = xf(b.Solid.extrude(b.Face(section),(0,42,0)),t)
    return (wing & plate) - xf(cyl(M3_CLEAR_R,6,at=(side*half,0,-5)),t)


def camera_lip():
    """Independent thin ledge; its short ramp grows out of the front skin."""
    t = camera_frame()
    y,z = (t @ [0,-CAM['h']/2,GEMINI_SHELF,1])[1:3]
    heel_y,heel_z = (t @ [0,-CAM['h']/2,-4.,1])[1:3]
    w = GEMINI_LIP_W/2
    # Extend past the trimming arc to avoid a seam in the middle of the lip.
    dy = .5
    points = [(heel_y,46.),(y+dy,z-GEMINI_LIP_T+dy*(z-GEMINI_LIP_T-46.)/(y-heel_y)),
              (y+dy,z+dy*(z-heel_z)/(y-heel_y)),(heel_y,heel_z)]
    section = b.Face(b.Wire.make_polygon([(-w,u,v) for u,v in points]))
    lip = b.Solid.extrude(section,(2*w,0,0))
    # One shallow arc across the nose, blending into the two side edges.
    radius = 55.
    plan = cyl(radius,25,at=(0,y-radius,40.))
    lip = lip & plan
    corners = [e for e in lip.edges().filter_by(b.Axis.Z) if e.center().Y>y-2.]
    return lip.solids()[0].fillet(1.5,corners)


def camera_features():
    return camera_ear(-1),camera_ear(1),camera_lip()


def camera_head(x, radius=2.85, height=1.8):
    return xf(cyl(radius,height,at=(x,0,-CAMERA_GRIP-height)),camera_frame())


def camera_screw(x, radius=2.85, length=BUTTON_LENGTH, height=1.8):
    return camera_head(x,radius,height) + xf(cyl(1.5,length,at=(x,0,-CAMERA_GRIP)),camera_frame())


def driver(x, setback=0.):
    """100 mm × Ø5 straight tool envelope, stopping at the head."""
    return xf(cyl(2.5,100,at=(x,0,-CAMERA_GRIP-1.8-setback-100)),camera_frame())
