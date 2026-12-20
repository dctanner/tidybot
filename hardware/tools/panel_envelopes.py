"""S1 above the right end of the rear hatch. Local +Z outward, mm."""
import numpy as np
from build123d import Axis
from cad_common import box, cyl, xf
from params import SHELL_Y1, SHELL_T

ROCKER_XZ = (49., 106.)
ROCKER_D, KEY_W, KEY_DEPTH = 20.2, 2.2, 11.


def side(shape):
    x, z = ROCKER_XZ
    return xf(shape, np.array([[-1,0,0,x],[0,0,1,SHELL_Y1],[0,1,0,z],[0,0,0,1]]))


def opening(diameter=ROCKER_D):
    # Key toward the roof: leave the closing semicircle continuous.
    return side(cyl(diameter/2, 8, at=(0,0,-5)) + box(-KEY_W/2, KEY_W/2, 0, KEY_DEPTH, -5, 3))


def volumes():
    return {'S1 body and insulated terminals': side(box(-11.5,11.5,-11.5,11.5,-42,-SHELL_T-.1)),
            'S1 external rocker sweep': side(cyl(11.75,8))}


def visual():
    bezel = cyl(11.75,2)-cyl(8.65,2.2)
    paddle = cyl(8.2,5.1,at=(0,0,-1.05))-cyl(28,18,'y',(0,-9,30.9))
    paddle = paddle.rotate(Axis.Y,12)
    housing = cyl(9.9,15.8,at=(0,0,-15.8))
    parts = {'round_rocker_bezel': (side(bezel),[47,49,52,255]),
             'on_off_paddle': (side(paddle),[72,74,76,255]),
             'switch_body': (side(housing),[57,57,55,255])}
    # Nominal quarter-inch tabs; confirm actual thickness and boot spacing.
    for pole, dy in enumerate((-3.9,3.9)):
        for end, dx in enumerate((-5.,0.)):
            blade = box(dx-.4,dx+.4,dy-3.175,dy+3.175,-24.3,-15.8)
            parts[f'blade_{pole}_{end}'] = (side(blade),[161,161,151,255])
    return parts
