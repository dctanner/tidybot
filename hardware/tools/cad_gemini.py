"""Open twin L seats on one holder. Local +Z is forward from the camera back."""
import numpy as np
import datums as ref
from params import (CAM, M3_CLEAR_R, GEMINI_GRIP, GEMINI_SHELF, GEMINI_LIP_T,
                    GEMINI_LIP_W, GEMINI_PAD_START, GEMINI_END_R, BUTTON_LENGTH)
from cad_common import box, cyl, xf, hull_points

CAMERA_GRIP = GEMINI_GRIP
CAMERA_HOLE_X = (-22.5,22.5)
HOLDER_ID = 'gemini_holder'


def camera_frame():
    """Camera rear origin; local Y up the face and local Z toward the lens."""
    shift = np.eye(4)
    shift[2, 3] = -CAM['d']
    return np.array(ref.CAMT) @ shift


def camera_seat(robot_x, bearing):
    """Narrow back, forward bearing pad and a sloping rib down to the base.

    The leg carries the M3 screw. Only the final 8 mm of the foot contacts
    the housing, under the front half. Neither upright runs across the camera.
    """
    x = -robot_x  # detector X is opposite robot X
    t = camera_frame()
    lo,hi = x-GEMINI_LIP_W/2,x+GEMINI_LIP_W/2
    bottom = -CAM['h']/2
    sole = bottom-GEMINI_LIP_T
    upright = box(lo,hi,sole,GEMINI_END_R,-CAMERA_GRIP,0)
    upright -= cyl(M3_CLEAR_R,CAMERA_GRIP+2,at=(x,0,-CAMERA_GRIP-1))
    foot = box(lo,hi,sole,bottom-.6,0,GEMINI_SHELF)
    foot += box(lo,hi,sole,bottom,GEMINI_PAD_START,GEMINI_SHELF)
    # Heel grows from a flat print plane. Stop short of the GPIO header
    # at the bottom; meet the full foot above the populated board.
    root = [(a,y,bearing) for a in (-hi,-lo) for y in (-64.5,-51.3)]
    cap = [tuple((t@[a,sole+.6,d,1])[:3]) for a in (lo,hi)
           for d in (-CAMERA_GRIP,GEMINI_SHELF)]
    return xf(upright+foot,t) + hull_points(root+cap)


def camera_head(x, radius=2.85, height=1.8):
    return xf(cyl(radius,height,at=(x,0,-CAMERA_GRIP-height)),camera_frame())


def camera_screw(x, radius=2.85, length=BUTTON_LENGTH, height=1.8):
    return camera_head(x,radius,height) + xf(cyl(1.5,length,at=(x,0,-CAMERA_GRIP)),camera_frame())


def driver(x, setback=0.):
    return xf(cyl(2.5,100,at=(x,0,-CAMERA_GRIP-1.8-setback-100)),camera_frame())
