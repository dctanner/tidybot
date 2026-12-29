"""Shared robot datums: arm placement, kinematics and fixed interface positions.

Millimetres; CAD frame +X left, -Y working forward, +Z up. This module holds numbers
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
                    if j['type'] == 'prismatic':
                        M = M @ _tr(j['axis'] * q.get(j['driver'], 0.) * j['mm_per_rad'])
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


# Index the roll horn so the opening is vertical at the new zero. This is
# a calibration target, not the SO-101 follower's spline index or encoder zero.
U.joints['wrist_roll']['origin'][:3,:3] = _R([-1,0,0], [0,0,1], [0,1,0])[:3,:3]
U.joints['wrist_roll']['limit'] = (math.radians(-100), math.radians(130))
U.links.pop(U.joints['gripper']['child'])
U.links['gripper_link'] = []
U.joints['gripper_frame_joint']['origin'] = _tr([0,0,EL_TIP_Z]) @ _R([-1,0,0],[0,1,0],[0,0,-1])
U.joints['gripper'] = dict(parent='gripper_link', child='pinion', type='revolute',
    axis=np.array([0.,0.,1.]), origin=_tr([0,0,EL_PINION_Z]), limit=(0., EL_STROKE_MM/EL_MM_PER_RAD))
U.links['pinion'] = []
for child, sign in [('jaw_a',-1), ('jaw_b',1)]:
    U.links[child] = []
    U.joints[child + '_slide'] = dict(parent='gripper_link', child=child, type='prismatic',
        axis=np.array([float(sign),0.,0.]), origin=np.eye(4), limit=(0.,EL_STROKE_MM),
        driver='gripper', mm_per_rad=EL_MM_PER_RAD)
# Clock the rear stop away from the SO wrist pitch tab; do not cut either stop.
GRIPPER_FROM_EL = _R([0,1,0],[-1,0,0],[0,0,1]) @ _tr(-np.array(EL_HORN))


# All tower features, the motor, roof return and arm use this placement.
ROBOT_FROM_TOWER = _tr([0, LIFT_Y + TOWER_LOCAL_Y, 0]) @ _R([-1, 0, 0], [0, -1, 0], [0, 0, 1])
ROT_B = _R([0, 1, 0], [-1, 0, 0], [0, 0, 1])     # base +x -> tower +Y, base +y -> tower -X
PAN_LOCAL = np.array([38.8353, 0.0, 0.0])        # pan axis in base_link


def _tower_arm_base(zb, x=0.0):
    B = _tr([x, 0.0, zb]) @ ROT_B @ _tr(-PAN_LOCAL)
    lift = U.fk({}, base=B)['upper_arm_link'][:3, 3]
    return _tr([0, TOWER_LOCAL_Y - lift[1], 0]) @ B


def _place():
    """Centre the holder at X=0 and follow the lowered servo seat."""
    hb = _link_mesh_bounds('shoulder_link', U.fk({}, base=_tower_arm_base(0.0))['shoulder_link'], 'motor_holder_so101_base_v1')
    return TOWER_RIM_Z + 4.05 - SEAT_DROP - hb[1][2], -(hb[0][0] + hb[1][0]) / 2


TOWER_FROM_ARM = _tower_arm_base(*_place())
BASE = ROBOT_FROM_TOWER @ TOWER_FROM_ARM
T_ZERO = U.fk({}, base=BASE)
LIFT = T_ZERO['upper_arm_link'][:3, 3]           # shoulder_lift axis point

# Construction datums in the tower frame, before the half-turn.
TOWER_HOLDER_BOUNDS = _link_mesh_bounds('shoulder_link', U.fk({}, base=TOWER_FROM_ARM)['shoulder_link'], 'motor_holder_so101_base_v1')
INSERT_PLAN = (*HOUSING_X, *HOUSING_Y)


# --------------------------------------------------------------------- frames
def P2R():
    """Roof-down print frame -> robot frame."""
    return _tr([0,SHELL_Y0,ROOF_Z]) @ np.diag([-1.,1.,-1.,1.])


# +Y service panel: X across, Y up the vertical face, Z outward.
PANEL_FRAME = _tr([0,SHELL_Y1-SHELL_T-.8,PANEL_CZ]) @ _R([1,0,0],[0,0,1],[0,1,0])

# Gemini front glass: left-handed camera coordinates, X toward robot -X,
# Y up the face, Z out through the vertical −Y wall.
_s, _c = math.sin(GEMINI_TILT), math.cos(GEMINI_TILT)
CAMT = _tr(GEMINI_FACE) @ _R([-1, 0, 0], [0, -_s, _c], [0, -_c, -_s])

# Centre of the two camera bolt holes at the ElRobot idler access face.
WRIST_MOUNT_JOINT = _tr([0,-15.25,-25.125]) @ _R([0,1,0],[0,0,-1],[-1,0,0])
# Board frame: +Y towards the USB tail (away from the web), +Z out
# through the lens. This mechanical datum is not an optical calibration.
_s, _c = math.sin(WRIST_TILT), math.cos(WRIST_TILT)
MOUNT_FROM_BOARD = _tr(WRIST_BOARD_ORIGIN) @ _R([0, 0, -1], [-_c, _s, 0], [_s, _c, 0])
GRIPPER_FROM_WRIST_CAMERA = WRIST_MOUNT_JOINT @ MOUNT_FROM_BOARD

# ------------------------------------------------------- fixed interface data
SIDE_BOSS_Y = -47.5                              # centre floor latch between the two shelf stands
CASTER_PTS = [(CASTER_HOLE_R * math.cos(math.radians(90 + 120 * k)), CASTER_Y + CASTER_HOLE_R * math.sin(math.radians(90 + 120 * k))) for k in range(3)]
RAIL_ROWS = (-68.,-36.8)  # keep the forward key entry aft of the tyre sweep
UPPER_POSTS = [(x,y) for x in (-58.6,58.6) for y in RAIL_ROWS]
ANTITIP_HOLES = [(-7.75, ANTITIP_Y), (7.75, ANTITIP_Y)]
DECK_SLOTS = [(-48, -8), (20, 46)]
