"""Text-to-CAD models built from the exported STEP files.

Helpers may take arguments; decorated model functions never do. Parts are read
from STEP, checked against the catalogue's bounds and volume, and placed with
the catalogue's transforms; nothing is rebuilt from the CAD source here.
"""
import build123d as b
import numpy as np
from cad import model, step
from textcad_catalog import CATALOGUE, ROOT, read_catalogue, part_transform, safe_path


def part_shape(part, catalogue, frame='robot', pose=None, *, allow_unverified_reference=False):
    matrix = part_transform(part, frame, catalogue, pose, allow_unverified_reference=allow_unverified_reference)
    # Native input registration also makes the upstream cache observe these bytes.
    shape = step.read(safe_path(part['reference']['file']))
    bb = shape.bounding_box()
    bounds = np.array([list(bb.min), list(bb.max)])
    if not shape.is_valid or len(shape.solids()) != 1:
        raise ValueError('Invalid/disconnected imported reference: ' + part['id'])
    if not np.allclose(bounds, part['reference_bounds_mm'], atol=.01, rtol=0) or not np.isclose(shape.volume, part['volume_mm3'], atol=1e-4, rtol=1e-4):
        raise ValueError('STEP differs from the catalogue: ' + part['id'])
    # STEP roots differ (some contain an extra product/instance layer). This
    # catalogue contains one solid per record; use that solid so every downstream
    # GLB has exactly one stable ID node, without id/id nesting.
    shape = shape.solids()[0]
    from OCP.gp import gp_Trsf
    transform = gp_Trsf()
    transform.SetValues(*map(float, matrix[:3].flatten()))
    shape = shape.moved(b.Location(transform))
    shape.label = part['id']
    shape.color = b.Color('#ece8e0' if part['color'] == 'chalk' else '#34373b')
    return shape


def assembly_shape(catalogue, ids=None, pose=None, *, allow_unverified_reference=False):
    selected = set(ids) if ids is not None else {p['id'] for p in catalogue['parts']}
    return b.Compound(children=[part_shape(p, catalogue, 'robot', pose, allow_unverified_reference=allow_unverified_reference)
                                for p in catalogue['parts'] if p['id'] in selected], label='tidybot')


@model
def tidybot():
    """All printed parts at zero pose, including the unplaced wrist camera mount at its nominal joint."""
    return assembly_shape(read_catalogue(CATALOGUE), allow_unverified_reference=True)
