"""Purchased Pi/HAT assemblies and packaging allocations, in robot millimetres.

No connector is removed from the vendor models. See cad_hat_mount for supports.
Cable allocations are not vendor cable models.
"""
from functools import lru_cache
import hashlib
import json
from pathlib import Path
import tempfile
from zipfile import ZipFile

import build123d as b
from OCP.gp import gp_Trsf
from OCP.TopLoc import TopLoc_Location

from cad_common import box
from cad_pi5 import PI_SEAT, SERVO_TOP, DDSM_FACE, stack_transforms
from params import PI_STACK_X, PI_STACK_Y

ROOT = Path(__file__).resolve().parents[1]
SOURCES = json.loads((ROOT/'cad/vendor/waveshare-ddsm-driver-hat-a/provenance.json').read_text())['boards']


@lru_cache(maxsize=3)
def vendor_board(name):
    """Complete labelled build123d assembly in original vendor STEP coordinates."""
    src = SOURCES[name]
    archive = ROOT/src['archive']
    if hashlib.sha256(archive.read_bytes()).hexdigest() != src['archive_sha256']:
        raise ValueError(f'{name}: vendor archive hash mismatch')
    with ZipFile(archive) as z:
        raw = z.read(src['member'])
    if hashlib.sha256(raw).hexdigest() != src['step_sha256']:
        raise ValueError(f'{name}: vendor STEP hash mismatch')
    with tempfile.NamedTemporaryFile(suffix='.step') as f:
        f.write(raw)
        f.flush()
        return b.import_step(f.name)


def board_location(matrix):
    t = gp_Trsf()
    t.SetValues(*map(float, matrix[:3].flatten()))
    return b.Location(TopLoc_Location(t))


def positioned_boards():
    """Full exact solids (not fused or tessellated); keyed pi5, servo_hat, ddsm_hat."""
    return {k: b.Compound.cast(vendor_board(k).wrapped.Moved(board_location(m).wrapped))
            for k, m in stack_transforms().items()}


def lead_allocations():
    """Assumed *external* mated bodies and first wire turns, not connector travel.

    Each sub-volume has exactly one owner. The two DDSM210 4P TTL plugs
    carry VCC/GND/TX/RX per the DDSM210 pinout; do not assign the RS485 row.
    """
    s, d = SERVO_TOP, DDSM_FACE
    groups = {
        'servo H2 arm': [(-52,-40,-64.5,-57.9,s+5.9,s+13), (-69,-40,-62.4,-58.8,s+12,s+16)],
        # Keep the 5 mm wire turn low, between Type_C1 and the upper DC jack.
        'servo XT60': [(13.5,31,-70.3,-54.4,s+.05,s+8.15), (23,30,-58,-36,s+4.35,s+9.35)],
        'servo Type_C1': [(13.65,32,-52.4,-41.6,s-1.3,s+4.1), (26,32,-45,-31,s-.8,s+3.4)],
        'DDSM XT60': [(34.1,54,-39.55,-23.65,d-8.15,d-.05), (53,66,-35,-28,d-7,d-1)],
        'DDSM ESP32 Type_C2': [(33.65,46,-77.6,-66.5,d-4.2,d+1.3), (40,46,-68,-46,d-3.7,d+.8)],
    }
    # Adjacent P3/P4 UART-TTL plugs (local x=18.95..26.45); side-dress
    # toward -X, within 16 mm below the board face including first bend.
    for label,x in [('P3',-48.65),('P4',-42.67)]:
        groups[f'DDSM {label} TTL'] = [(x-2.5,x+2.5,-48.95,-40.45,d-12,d-4.5),
                                       (x-2.5,x+2.5,-51,-42,d-16,d-11)]
    # Split toward opposite ends of the -X bridge foot before reaching it.
    groups['DDSM P3 TTL'] += [(-62,-48,-47,-43,d-16,d-12), (-62,-58,-44,-34,d-16,d-12)]
    groups['DDSM P4 TTL'] += [(-45,-40.5,-56,-48,d-16,d-12), (-62,-41,-56,-52,d-16,d-12),
                              (-62,-58,-64,-54,d-16,d-12)]
    # Four Pi USB-A boots (two pairs). Two camera leads and two independent HATs.
    for y,col in [(-49.,'USB3'),(-31.,'USB2')]:
        for h,row in [(0,'low'),(8,'high')]:
            groups[f'Pi {col} {row}'] = [(36.5,58,y-7,y+7,PI_SEAT+1.3+h,PI_SEAT+8.3+h),
                                         (57,69,y-2.5,y+2.5,PI_SEAT+2.2+h,PI_SEAT+7.2+h)]
    return {k:[box(*args).translate((PI_STACK_X,PI_STACK_Y,0)) for args in v] for k,v in groups.items()}
