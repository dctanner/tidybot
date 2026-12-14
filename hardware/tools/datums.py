"""Shared robot datums: arm placement, kinematics and fixed interface positions.

Millimetres; robot frame +X right, +Y forward, +Z up. This module holds numbers
and transforms only. Printable geometry lives in ``cad_*.py``.

The SO-101 follower comes from the pinned TheRobotStudio URDF (Apache-2.0) in
``cad/vendor/so101``. Its base, shoulder_pan servo and mounting plate are not
used: the arm is mounted at shoulder_lift.
"""
import math
from pathlib import Path
import xml.etree.ElementTree as ET

import numpy as np
import trimesh

from params import *

ROOT = Path(__file__).resolve().parents[1]
VEND = ROOT / 'cad/vendor/so101'


# ------------------------------------------------------------------ kinematics
def rpy_xyz(node):
    xyz = np.array([float(v) for v in node.get('xyz', '0 0 0').split()]) if node is not None else np.zeros(3)
    r, p, y = [float(v) for v in node.get('rpy', '0 0 0').split()] if node is not None else (0, 0, 0)
    cr, sr, cp, sp, cy, sy = np.cos(r), np.sin(r), np.cos(p), np.sin(p), np.cos(y), np.sin(y)
    R = np.array([[cy*cp, cy*sp*sr-sy*cr, cy*sp*cr+sy*sr], [sy*cp, sy*sp*sr+cy*cr, sy*sp*cr-cy*sr], [-sp, cp*sr, cp*cr]])
    M = np.eye(4); M[:3, :3] = R; M[:3, 3] = xyz * 1000.0
    return M


def axis_rot(axis, a):
    M = np.eye(4); M[:3, :3] = trimesh.transformations.rotation_matrix(a, axis)[:3, :3]; return M


class URDF:
    """URDF metres -> millimetres. links: name -> [(origin 4x4, mesh filename)]."""
    def __init__(self, path=VEND / 'so101_new_calib.urdf'):
        t = ET.parse(path).getroot()
        self.links = {}
        for l in t.findall('link'):
            vis = []
            for v in l.findall('visual'):
                m = v.find('geometry/mesh')
                if m is not None: vis.append((rpy_xyz(v.find('origin')), m.get('filename')))
            self.links[l.get('name')] = vis
        self.joints = {}
        for j in t.findall('joint'):
            ax = j.find('axis'); lim = j.find('limit')
            self.joints[j.get('name')] = dict(parent=j.find('parent').get('link'), child=j.find('child').get('link'),
                origin=rpy_xyz(j.find('origin')), type=j.get('type'),
                axis=np.array([float(v) for v in ax.get('xyz').split()]) if ax is not None else np.zeros(3),
                limit=(float(lim.get('lower')), float(lim.get('upper'))) if lim is not None else None)

    def fk(self, q, root='base_link', base=np.eye(4)):
        """q: joint -> rad. Returns link -> 4x4 world transform (mm)."""
        T = {root: base}
        changed = True
        while changed:
            changed = False
            for n, j in self.joints.items():
                if j['parent'] in T and j['child'] not in T:
                    M = T[j['parent']] @ j['origin']
                    if j['type'] == 'revolute': M = M @ axis_rot(j['axis'], q.get(n, 0.0))
                    T[j['child']] = M; changed = True
        return T


U = URDF()
U.joints['shoulder_lift']['limit'] = LIFT_RANGE      # forward-only shoulder


def _link_mesh_bounds(link, T, stem):
    """Bounds of one vendor visual mesh in the robot frame (placement datum only)."""
    for origin, filename in U.links[link]:
        if Path(filename).stem == stem:
            m = trimesh.load(VEND / filename, force='mesh'); m.apply_scale(1000.0)
            m.apply_transform(T @ origin)
            return m.bounds
    raise KeyError(stem)


# ------------------------------------------------------------- arm placement
def _R(*cols):
    T = np.eye(4); T[:3, :3] = np.array(cols, float).T; return T


def _tr(v):
    T = np.eye(4); T[:3, 3] = v; return T


ROT_B = _R([0, 1, 0], [-1, 0, 0], [0, 0, 1])     # base +x -> robot +Y, base +y -> robot -X
PAN_LOCAL = np.array([38.8353, 0.0, 0.0])        # pan axis in base_link


def arm_base(zb, x=0.0):
    B = _tr([x, 0.0, zb]) @ ROT_B @ _tr(-PAN_LOCAL)
    lift = U.fk({}, base=B)['upper_arm_link'][:3, 3]
    return _tr([0, LIFT_Y - lift[1], 0]) @ B


def _place():
    """Centre the motor-holder footprint on X=0; holder top flush with the roof at its front."""
    hb = _link_mesh_bounds('shoulder_link', U.fk({}, base=arm_base(0.0))['shoulder_link'], 'motor_holder_so101_base_v1')
    return roof_z(hb[1][1]) - HOLDER_SINK - hb[1][2], -(hb[0][0] + hb[1][0]) / 2


ZB, PAN_X = _place()
BASE = arm_base(ZB, PAN_X)
T_ZERO = U.fk({}, base=BASE)
LIFT = T_ZERO['upper_arm_link'][:3, 3]           # shoulder_lift axis point
HOLDER_BOUNDS = _link_mesh_bounds('shoulder_link', T_ZERO['shoulder_link'], 'motor_holder_so101_base_v1')

# Integral shoulder tower roof collar plan (x0, x1, y0, y1).
INSERT_PLAN = (*INSERT_X, *INSERT_Y)


# --------------------------------------------------------------------- frames
def P2R():
    """Shell print frame -> robot frame. Print X = robot -X, Y along the roof toward the nose, Z depth below the roof."""
    c, s = math.cos(THETA), math.sin(THETA)
    T = np.eye(4)
    T[:3, 0] = [1, 0, 0]; T[:3, 1] = [0, c, -s]; T[:3, 2] = [0, -s, -c]
    T[:3, 3] = [0, SHELL_Y0, ROOF_REAR]
    T[:3, 0] *= -1
    return T


def _cam_frame():
    """Gemini front-face frame: X across the nose, Y up the nose plane, Z outward (left-handed)."""
    c, s = math.cos(THETA), math.sin(THETA)
    n = np.array([0, c, -s]); up = np.array([0, s, c])
    p0 = np.array([0, SHELL_Y1, ROOF_FRONT]) - (SHELL_T + CAM_GAP) * n
    o = p0 + (CAM_CZ - p0[2]) / up[2] * up
    T = np.eye(4); T[:3, 0] = [1, 0, 0]; T[:3, 1] = up; T[:3, 2] = n; T[:3, 3] = o
    return T


CAMT = _cam_frame()

# Keep the SO-101 attachment datum, not the vendor camera pose.
_CAMERA_URDF = {j.get('name'): rpy_xyz(j.find('origin'))
                for j in ET.parse(VEND / 'so101_new_calib_camera.urdf').getroot().findall('joint')}
WRIST_MOUNT_JOINT = _CAMERA_URDF['wrist_camera_mount_joint']
# Board frame: +Y towards the USB tail (away from the web), +Z out
# through the lens. This mechanical datum is not an optical calibration.
_s, _c = math.sin(WRIST_TILT), math.cos(WRIST_TILT)
MOUNT_FROM_BOARD = _tr(WRIST_BOARD_ORIGIN) @ _R([0, 0, -1], [-_c, _s, 0], [_s, _c, 0])
GRIPPER_FROM_WRIST_CAMERA = WRIST_MOUNT_JOINT @ MOUNT_FROM_BOARD

# ------------------------------------------------------- fixed interface data
SIDE_BOSS_Y = -50.0                              # rear pair of shell bosses, on the side walls behind the wheel arches
BRACKET_BOSS_X = 26.0                            # Gemini arm bosses on the front panel
BRACKET_BOSS_Z = FLOOR_TOP + 3.0
BRACKET_TRIM_Y = HOLDER_BOUNDS[1][1] + 3.6       # nothing on the Gemini arms may be behind this
CASTER_PTS = [(CASTER_HOLE_R * math.cos(math.radians(90 + 120 * k)), CASTER_Y + CASTER_HOLE_R * math.sin(math.radians(90 + 120 * k))) for k in range(3)]
DECK_POSTS = [(x,y) for x in (-62.,62.) for y in (-68.,-35.)]  # outside the battery rail/strap
CASTER_LEG_R = 22.6                              # caster mount legs: three direct M3 pilots
CASTER_LEGS = [(CASTER_LEG_R * math.cos(math.radians(a)), CASTER_Y + CASTER_LEG_R * math.sin(math.radians(a))) for a in (90, 200, 340)]
ANTITIP_HOLES = [(-7.75, ANTITIP_Y), (7.75, ANTITIP_Y)]
DECK_SLOTS = [(-48, -8), (20, 46)]
