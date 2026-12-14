#!/usr/bin/env python3
"""Turn downloaded vendor STEP models into coloured display meshes (GLB) for the build guide.

    .venv-cad/bin/python tools/vendor_meshes.py STAGING_DIR [PART_FOLDER ...]

The STEP files are large (the Pi 5 model is 75 MB), so only the derived GLB and
a provenance.json are kept under cad/vendor/<part>/. Each provenance records the
vendor URL, the archive and STEP SHA-256 and the meshing tolerance, so the GLB
can be regenerated from a fresh download. The meshes are for display only:
they are never used for fit checks or turned back into solids.
"""
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

from OCP.BRepMesh import BRepMesh_IncrementalMesh
from OCP.IFSelect import IFSelect_RetDone
from OCP.Message import Message_ProgressRange
from OCP.RWGltf import RWGltf_CafWriter
from OCP.STEPCAFControl import STEPCAFControl_Reader
from OCP.TCollection import TCollection_AsciiString, TCollection_ExtendedString
from OCP.TColStd import TColStd_IndexedDataMapOfStringString
from OCP.TDF import TDF_LabelSequence
from OCP.TDocStd import TDocStd_Document
from OCP.XCAFDoc import XCAFDoc_DocumentTool

ROOT = Path(__file__).resolve().parents[1]
VENDOR = ROOT / 'cad/vendor'

KICAD = 'KiCad libraries licence: CC-BY-SA 4.0 with the KiCad design exception; the licence text is kept beside the mesh as LICENSE.md.'
# part folder, product, product page, archive URL (or direct file URL), STEP path in the staging folder, licence note,
# (deflection mm, angle rad, smallest piece kept mm): coarser for the large board models to keep the meshes small
MODELS = [
    ('raspberry-pi-5', 'Raspberry Pi 5', 'https://pip.raspberrypi.com/categories/892-raspberry-pi-5',
     'https://datasheets.raspberrypi.com/rpi5/RaspberryPi5-step.zip', 'pi5/rpi-5b_no_graphics.step',
     'MIT licence, Copyright (c) Raspberry Pi Ltd; the licence text is kept beside the mesh as LICENSE.txt.', (0.5, 1.0, 2.5)),
    ('waveshare-bus-servo-hat-a', 'Waveshare Bus Servo Driver HAT (A)', 'https://www.waveshare.com/wiki/Bus_Servo_Driver_HAT_(A)',
     'https://files.waveshare.com/wiki/Bus-Servo-Driver-HAT-(A)/Bus_Servo_Driver_HAT_(A)_3D.zip', 'hat/Bus Servo Driver HAT (A).step', None, (0.25, 0.7, 2.5)),
    ('orbbec-gemini-335', 'Orbbec Gemini 335 (V2.0 housing)',
     'https://doc.orbbec.com/documentation/Orbbec%20Gemini%20330%20Series%20Documentation/Download%20CAD%20Files%20(Gemini%20330%20Series)',
     'https://orbbec-debian-repos-aws.s3.amazonaws.com/product/Gemini2%26Gemini335_CAD_Files_V2.0.zip',
     'gemini335/Gemini2&Gemini335_CAD_Files_V2.0/3D/[3D][STP]Gemini 2 Gemini 335 Asm with FOV_V2.0_20241107.stp', None, (0.15, 0.5, 0)),
    ('pololu-2692', 'Pololu #2692 ball caster, 1 in plastic ball (vendor model shows the plastic-roller version)',
     'https://www.pololu.com/product/2692/resources',
     'https://www.pololu.com/file/0J1176/pololu-ball-caster-with-1in-plastic-ball-and-plastic-rollers.step',
     'pololu-2692/pololu-ball-caster-with-1in-plastic-ball-and-plastic-rollers.step', None, (0.08, 0.35, 0)),
    ('pololu-955', 'Pololu #955 ball caster, 3/4 in metal ball', 'https://www.pololu.com/product/955/resources',
     'https://www.pololu.com/file/0J1641/pololu-ball-caster-with-0-750in-metal-ball.step',
     'pololu-955/pololu-ball-caster-with-0-750in-metal-ball.step', None, (0.08, 0.35, 0)),
    ('waveshare-st3215', 'Waveshare ST3215 servo (generic ST3215 body, linked from the ST3215-HS wiki)',
     'https://www.waveshare.com/wiki/ST3215-HS_Servo_Motor', 'https://files.waveshare.com/upload/5/59/ST3215-3D.zip',
     'st3215-hs/ST3215.step', None, (0.08, 0.35, 0)),
    ('samesky-pj-005a', 'Same Sky PJ-005A panel DC jack', 'https://www.sameskydevices.com/product/resource/3dmodel/pj-005a',
     'https://3dcadfiles.3dexchange.net/step_ap214/205/7827343/Same_Sky_PJ-005A.zip', 'samesky/x/Same_Sky_PJ-005A.step',
     "Same Sky CAD Model Terms, accepted by the project owner: provided for engineering reference and design assistance; "
     "the model remains Same Sky's property. Kept in this private repository for the build guide only.", (0.08, 0.35, 0)),
    ('amass-xt60-f', 'Amass XT60 female (KiCad library model of the board-mount part; the cable connector body is the same)',
     'https://gitlab.com/kicad/libraries/kicad-packages3D',
     'https://gitlab.com/kicad/libraries/kicad-packages3D/-/raw/master/Connector_AMASS.3dshapes/AMASS_XT60-F_1x02_P7.2mm_Vertical.step',
     'kicad/AMASS_XT60-F_1x02_P7.2mm_Vertical.step', KICAD, (0.08, 0.35, 0)),
    ('amass-xt60-m', 'Amass XT60 male (KiCad library model of the board-mount part; the cable connector body is the same)',
     'https://gitlab.com/kicad/libraries/kicad-packages3D',
     'https://gitlab.com/kicad/libraries/kicad-packages3D/-/raw/master/Connector_AMASS.3dshapes/AMASS_XT60-M_1x02_P7.2mm_Vertical.step',
     'kicad/AMASS_XT60-M_1x02_P7.2mm_Vertical.step', KICAD, (0.08, 0.35, 0)),
]
NO_LICENCE = ('No licence or redistribution terms were found on the vendor page; the vendor keeps copyright. '
              'Kept in this private repository as a display mesh for the build guide only. Ask the vendor before redistributing it.')


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def step_to_glb(step, glb, deflection, angle):
    doc = TDocStd_Document(TCollection_ExtendedString('MDTV-XCAF'))
    reader = STEPCAFControl_Reader()
    reader.SetColorMode(True); reader.SetNameMode(True)
    if reader.ReadFile(str(step)) != IFSelect_RetDone or not reader.Transfer(doc):
        raise ValueError('Could not read ' + str(step))
    tool = XCAFDoc_DocumentTool.ShapeTool_s(doc.Main())
    labels = TDF_LabelSequence(); tool.GetFreeShapes(labels)
    for i in range(1, labels.Length() + 1):
        BRepMesh_IncrementalMesh(tool.GetShape_s(labels.Value(i)), deflection, False, angle, True)
    writer = RWGltf_CafWriter(TCollection_AsciiString(str(glb)), True)
    writer.ChangeCoordinateSystemConverter().SetInputLengthUnit(0.001)   # STEP mm -> glTF metres, Z-up -> Y-up
    if not writer.Perform(doc, TColStd_IndexedDataMapOfStringString(), Message_ProgressRange()):
        raise ValueError('Could not write ' + str(glb))


def simplify(glb, min_size_mm):
    """Merge the vendor GLB into one mesh per colour and drop pieces smaller than
    min_size_mm (surface-mount parts too small to see in the guide). Vertices stay
    in the STEP frame, in metres."""
    import numpy as np
    import trimesh
    scene = trimesh.load(glb, force='scene', process=False)
    groups = {}
    for node in scene.graph.nodes_geometry:
        transform, name = scene.graph[node]
        mesh = scene.geometry[name]
        if np.linalg.norm(mesh.extents) * 1000 < min_size_mm:
            continue
        material = getattr(mesh.visual, 'material', None)
        colour = tuple(np.round(np.asarray(getattr(material, 'baseColorFactor', None) if material is not None and getattr(material, 'baseColorFactor', None) is not None else [200, 200, 200, 255]), 0).astype(int)) if material is not None else (200, 200, 200, 255)
        m = trimesh.Trimesh(mesh.vertices, mesh.faces, process=False)
        m.apply_transform(transform)
        groups.setdefault(colour, []).append(m)
    out = trimesh.Scene()
    for i, (colour, meshes) in enumerate(sorted(groups.items())):
        m = trimesh.util.concatenate(meshes)
        m.merge_vertices()
        m.visual = trimesh.visual.TextureVisuals(material=trimesh.visual.material.PBRMaterial(
            baseColorFactor=list(colour), metallicFactor=0.1, roughnessFactor=0.7))
        out.add_geometry(m, node_name=f'colour_{i}', geom_name=f'colour_{i}')
    Path(glb).write_bytes(out.export(file_type='glb'))


def main(staging, only=()):
    staging = Path(staging)
    for folder, product, page, url, step_rel, licence, (deflection, angle, min_size) in MODELS:
        if only and folder not in only:
            continue
        step = staging / step_rel
        out = VENDOR / folder
        out.mkdir(parents=True, exist_ok=True)
        glb = out / (folder + '.glb')
        step_to_glb(step, glb, deflection, angle)
        simplify(glb, min_size)
        files = [dict(path=str(glb.relative_to(ROOT)), sha256=sha(glb),
                      derived_from=dict(step_file=Path(step_rel).name, step_sha256=sha(step), download_url=url),
                      note=f'Display mesh tessellated from the vendor STEP by tools/vendor_meshes.py '
                           f'(deflection {deflection} mm, angle {angle} rad), merged per vendor colour'
                           + (f', pieces under {min_size} mm dropped' if min_size else '') + '. Vertices in the STEP frame, metres. Not used for fit checks.')]
        for name in ('LICENSE.txt', 'LICENSE.md'):
            if licence and (step.parent / name).exists():
                (out / name).write_bytes((step.parent / name).read_bytes())
                files.append(dict(path=str((out / name).relative_to(ROOT)), sha256=sha(out / name)))
        prov = dict(product=product, product_url=page, retrieved_utc=datetime.now(timezone.utc).isoformat(timespec='seconds'),
                    licence=licence or NO_LICENCE, files=files)
        (out / 'provenance.json').write_text(json.dumps(prov, indent=2) + '\n')
        print(f'{folder}: {glb.stat().st_size/1e6:.1f} MB')


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2:])
