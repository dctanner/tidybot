"""Rear rocker and insulated spade allowance, not a qualified switch."""
from build123d import Axis
from cad_hatch import ROCKER_XZ, EDGE_Y
from cad_common import box, cyl


def volumes():
    x, z = ROCKER_XZ
    return {'S1 body and insulated terminals': box(x-11.5,x+11.5,EDGE_Y+2.5,-42,z-11.5,z+11.5),
            'S1 external rocker sweep': cyl(11.75,8,'y',(x,EDGE_Y-8,z))}


def visual():
    x, z = ROCKER_XZ
    bezel = cyl(11.75,2,'y',(x,EDGE_Y-2,z))-cyl(8.65,2.2,'y',(x,EDGE_Y-2.1,z))
    paddle = cyl(8.2,5.1,'y',(x,EDGE_Y-4.05,z))-cyl(28,18,'z',(x,EDGE_Y-30.9,z-9))
    paddle = paddle.rotate(Axis((x,EDGE_Y,z),(0,0,1)),12)
    housing = cyl(9.9,15.8,'y',(x,EDGE_Y,z))
    parts = {'round_rocker_bezel': (bezel,[47,49,52,255]),
             'on_off_paddle': (paddle,[72,74,76,255]),
             'switch_body': (housing,[57,57,55,255])}
    # Bulgin R13 244A double-contact layout. Nominal quarter-inch tabs
    # per distributor listings; confirm actual thickness and boot spacing.
    for pole, dz in enumerate((-3.9,3.9)):
        for end, dx in enumerate((-5.,0.)):
            blade = box(x+dx-.4,x+dx+.4,EDGE_Y+15.8,EDGE_Y+24.3,z+dz-3.175,z+dz+3.175)
            parts[f'blade_{pole}_{end}'] = (blade,[161,161,151,255])
    return parts
