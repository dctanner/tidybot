"""Coaxial Pi/HAT mounting stack in robot mm. Major-diameter shanks, no threads."""
import build123d as b
from cad_common import cyl
from cad_pi5 import PI_HOLES, SERVO_TOP, DDSM_FACE, KIT_GAP
from params import DECK_Z, HAT_FACE_SPACING, PI_HEAD_H, PI_SCREW_LENGTH


def post(x, y, z, height, male=False):
    body = b.extrude(b.RegularPolygon(2.5, 6, major_radius=False), amount=height)
    bore = 10 if male else height  # HMF-M2.5-20-S5-NPB female thread
    return body.translate((x,y,z)) - cyl(1.25,bore,at=(x,y,z+height-bore))


def mounting_hardware():
    out = {}
    def screw(x, y, seat, up):
        head = seat-PI_HEAD_H if up else seat
        shaft = seat if up else seat-PI_SCREW_LENGTH
        return cyl(2.25,PI_HEAD_H,at=(x,y,head)) + cyl(1.25,PI_SCREW_LENGTH,at=(x,y,shaft))
    for i,(x,y) in enumerate(PI_HOLES):
        base = SERVO_TOP - 1.6 - KIT_GAP
        out[f'Pi post {i}'] = post(x,y,base,KIT_GAP)
        out[f'deck screw {i}'] = screw(x,y,DECK_Z,True)
        # The male end passes through the lower HAT into its female Pi post.
        out[f'HAT post {i}'] = (post(x,y,SERVO_TOP,HAT_FACE_SPACING,male=True)
                                 + cyl(1.25,6,at=(x,y,SERVO_TOP-6)))
        top = DDSM_FACE+1.6
        out[f'top screw {i}'] = screw(x,y,top,False)
    return out
