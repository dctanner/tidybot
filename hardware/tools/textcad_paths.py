"""The export snapshots currently used by the guide and simulator."""
import json
from textcad_catalog import ROOT, safe_path

SELECTION = ROOT / 'cad/current-consumers.json'


def selected():
    paths = json.loads(SELECTION.read_text())
    # Guide needs prints+assembly; simulator additionally needs links+mechanism.
    if not {'prints', 'assembly'} <= set(paths) <= {'links', 'prints', 'assembly', 'mechanism'}:
        raise ValueError('Incomplete current consumer snapshot selection')
    result = {k: safe_path(v) for k, v in paths.items()}
    for path in result.values():
        if path.parent != ROOT / 'cad/generated/current-model/exports':
            raise ValueError('Consumer snapshots must be direct named export directories')
    return result
