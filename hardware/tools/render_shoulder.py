"""Shoulder illustrations from the released chassis, in the robot frame."""
import build123d as b
from PIL import Image
import datums
from cad_common import box
from cad_shoulder import placed_vendor
from release_step import ROOT
from render_nose import canvas, perspective, S
from validate_liners import exported_parts


def picture(solid, view, width=960, height=760, tint=(177,201,208)):
    perspective(solid, view, (0,0,width,height), tint)
    return canvas.crop((0,0,width*S,height*S)).resize((width,height),Image.Resampling.LANCZOS)


def main():
    out=ROOT/'docs/img/shoulder-insert'
    _,parts=exported_parts()
    body=parts['chassis']
    picture(body,(.71,1.,.72)).save(out/'top.png')
    picture(body & box(-39,39,-13,55,20,121),(.46,-1.,.37)).save(out/'underside.png')
    # Remove the forward half of the stem to show the cable path below the servo.
    picture(body & box(-39,39,-14,14,20,121),(.12,1.,.11)).save(out/'section.png')
    servo=placed_vendor('STS3215_03a','sts3215_03a_v1','shoulder_link',datums.T_ZERO)
    arm=placed_vendor('Upper_arm_SO101','upper_arm_so101_v1','upper_arm_link',datums.T_ZERO)
    picture(b.Compound(children=[body,servo,arm]),(-.94,1.,.42)).save(out/'assembly.png')


if __name__=='__main__':
    main()
