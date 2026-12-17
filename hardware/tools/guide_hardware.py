#!/usr/bin/env python3
"""Purchased parts and leads for the build guide's 3D view. Display only.

Purchased parts use simple shapes sized from reference bounds or
datasheet dimensions. Positions come from params.py, datums.py, cad_pi5.py,
the rear-control envelopes and the harness table in docs/ELECTRONICS.md.
Leads are tubes along the harness routes. None of this is a fit check: the
Pi/HAT stack height is a display value (the kit is unmeasured), and lead paths
are drawn to show the route, not a measured length.

    .venv-cad/bin/python tools/guide_hardware.py          # writes cad/generated/hardware/

The guide binds the written files by hash (tools/guide_export.py).
"""
import hashlib
import json
import math
import os
from pathlib import Path

import numpy as np
import trimesh

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'cad/generated/hardware'
VIEW_FROM_ROBOT = np.array([[.001, 0, 0, 0], [0, 0, .001, 0], [0, -.001, 0, 0], [0, 0, 0, 1]])

# Display heights for the unmeasured Pi/HAT stack (see docs/ELECTRONICS.md).
from params import PI_STACK_X, PI_STACK_Y
from cad_pi5 import PI_SEAT as PI_BOARD_Z, SERVO_TOP
DISPLAY_STACK = 'Four printed combs set two 20 mm gaps. Confirm actual GPIO engagement.'

COLOURS = dict(pcb='#1f6b3a', pcb_blue='#1d3f73', metal='#b8bcc2', black='#26282b', red='#c0392b',
               cell='#2f6fb3', yellow='#e3b505', servo='#2b2d30', usb='#3a3d42', white='#e9e6df', wire_sig='#d9a400')


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


# ------------------------------------------------------------------ mesh helpers (robot mm)
def box(x0, x1, y0, y1, z0, z1):
    m = trimesh.creation.box(extents=[x1 - x0, y1 - y0, z1 - z0])
    m.apply_translation([(x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2])
    return m


def cylinder(r, p0, p1, sections=32):
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    return trimesh.creation.cylinder(radius=r, segment=[p0, p1], sections=sections)


def tube(points, r, sections=10):
    """A lead: cylinders between points with a sphere at each bend."""
    pts = [np.asarray(p, float) for p in points]
    parts = [cylinder(r, a, b, sections) for a, b in zip(pts, pts[1:]) if np.linalg.norm(b - a) > 1e-6]
    for p in pts[1:-1]:
        s = trimesh.creation.icosphere(subdivisions=1, radius=r); s.apply_translation(p); parts.append(s)
    return trimesh.util.concatenate(parts)


def paint(parts):
    """[(mesh, '#rrggbb')] -> one mesh with vertex colours."""
    out = []
    for m, hexcolour in parts:
        m = m.copy()
        rgb = [int(hexcolour[i:i + 2], 16) for i in (1, 3, 5)]
        m.visual = trimesh.visual.ColorVisuals(m, vertex_colors=np.tile(rgb + [255], (len(m.vertices), 1)).astype(np.uint8))
        out.append(m)
    return trimesh.util.concatenate(out)


def from_shape(shape, tolerance=0.15, angular=0.4):
    verts, tris = shape.tessellate(tolerance, angular)
    return trimesh.Trimesh([(v.X, v.Y, v.Z) for v in verts], tris, process=True)


def rot(axis, degrees):
    return trimesh.transformations.rotation_matrix(math.radians(degrees), {'x': [1, 0, 0], 'y': [0, 1, 0], 'z': [0, 0, 1]}[axis])


def fit(mesh, rotations, anchor, target, expect=None, tol=1.5):
    """Rotate a vendor mesh, then translate its bounding box so `anchor`
    ('min', 'max' or 'center', per axis) lands on `target`. `expect` is the
    datasheet size after rotation; a mismatch means the wrong orientation."""
    m = mesh.copy()
    for axis, deg in rotations:
        m.apply_transform(rot(axis, deg))
    lo, hi = m.bounds
    if expect is not None:
        size = hi - lo
        for got, want in zip(size, expect):
            if want is not None and abs(got - want) > tol:
                raise ValueError(f'Vendor model size {np.round(size, 1)} does not match {expect}')
    anchors = dict(min=lo, max=hi, center=(lo + hi) / 2)
    point = np.array([anchors[a][i] for i, a in enumerate(anchor)])
    m.apply_translation(np.asarray(target, float) - point)
    return m


class Vendor:
    """A vendor model under cad/vendor, bound to the sha256 in its provenance.json."""
    def __init__(self, path):
        self.path = ROOT / path
        prov = json.loads((self.path.parent / 'provenance.json').read_text())
        files = {f['path']: f['sha256'] for f in prov['files']}
        if files.get(path) != sha(self.path):
            raise ValueError('Vendor model differs from its provenance: ' + path)
        self.rel, self.provenance = path, str((self.path.parent / 'provenance.json').relative_to(ROOT))
        self.product = prov.get('product', '')

    def mesh(self, drop_colours=(), recolour=None):
        """All the vendor colours as vertex colours, in the STEP frame, mm."""
        scene = trimesh.load(self.path, force='scene', process=False)
        parts = []
        for name in sorted(scene.geometry):
            g = scene.geometry[name]
            colour = tuple(int(c) for c in g.visual.material.baseColorFactor[:3])
            if colour in drop_colours:
                continue
            m = trimesh.Trimesh(g.vertices * 1000, g.faces, process=False)
            parts.append((m, (recolour or {}).get(colour, '#%02x%02x%02x' % colour)))
        return paint(parts)


# ------------------------------------------------------------------ lead routes (robot mm), from the harness table
# Each: id, label, BOM key, colour, radius, polyline. 'pair' draws a red and a black wire side by side, 'signal_pair'
# a yellow and a white one. Bends are drawn sharp; real leads need slack.
LEADS = [
    ('lead_pack', 'Factory pack lead to removable coupling', '3S drone LiPo', 'pair', 1.2,
     [(-32,-62,46),(-33,-69,46),(-29,-74,46),(-24,-74,46)]),
    ('lead_pack_pos', 'Shared XT60 input to F1; remaining harness not routed', 'MINI inline fuse holder', 'red', 1.25,
     [(15,-74,46),(21,-74,46),(23,-68,47),(16,-66,48),(0,-66,48),(-50,-66,48),(-55,-62,48),(-63,-54,48)]),
    ('lead_servo_arm', 'Included servo lead: HAT H2 → shoulder_lift servo', 'Feetech STS3215', 'servo', 1.1,
     [(-45+PI_STACK_X, -62, SERVO_TOP+6), (-56+PI_STACK_X, -61, SERVO_TOP+14), (-64, -40, 100), (-55, -14, 95), (-34, -12, 67), (-27, -4, 58), (-24, 8, 61), (-24, 12.15, 75), (-23.5, 12.15, 95), (-22.5, 12.15, 102), (-20.1, 12.15, 105), (-20.1, 12.15, 107), (-21, 10, 112), (-20, 10, 112.7)]),

    # starts at the USB-C socket in Orbbec's model: camera left end, about 18 mm behind the face
    ('lead_usb_gemini', 'Gemini USB cable', 'Right-angle USB-C', 'usb', 2.0,
     [(-44.7, 53.4, 67.2), (-55, 53.4, 67.2), (-55, 50, 78), (-54, 30, 80), (-50, 5, 88), (-40, -12, 92), (40, -12, 92), (70, -24, 88), (70, -49.7, 74.5), (58+PI_STACK_X, -49.7, 74.5)]),
    ('lead_usb_wrist', 'IMX335-B cable (from the shoulder)', 'IMX335-B supplied', 'usb', 1.6,
     [(-35,-1,123), (-29,.1,120), (-25,1.2,119.2), (-23.25,3.15,116.65), (-23.6,6,112), (-23.75,11,109), (-22.95,14,107.8), (-20.4,15.3,105.7), (-23,15.3,102), (-24,15.3,74), (-25,14,56), (-26,5,48), (-23,-7,45), (-16,-10,50), (12,-12,84), (66,-16,88), (70,-30,74.5), (58+PI_STACK_X,-30,74.5)]),
]


# ------------------------------------------------------------------ parts
def pi_stack():
    from cad_pi5 import PI_X0, DDSM_FACE
    from cad_ddsm_hat import lead_allocations
    def pcb(width,y0,y1,z,t,colour):
        return paint([(box(PI_X0,PI_X0+width,y0+PI_STACK_Y,y1+PI_STACK_Y,z,z+t),colour)])
    m_pi = pcb(85,-78,-22,PI_BOARD_Z,1.276,'#287852')
    m_hat = pcb(65,-78,-21,SERVO_TOP-1.6,1.6,'#365187')
    upper_mesh = pcb(85,-79,-22,DDSM_FACE,1.6,'#284e72')
    ports = lead_allocations()
    def ends(names, color):
        return paint([(from_shape(s), color) for n in names for s in ports[n]])
    # Active Cooler: no vendor model. A block over the SoC at roughly its published size.
    cooler = paint([(box(PI_X0 + 20, PI_X0 + 66, -70, -28, PI_BOARD_Z + 1.4, PI_BOARD_Z + 14.5), '#3b3f45'),
                    (cylinder(14, (PI_X0 + 43, -49, PI_BOARD_Z + 14.4), (PI_X0 + 43, -49, PI_BOARD_Z + 14.6)), '#202226')])
    cooler.apply_translation([0,PI_STACK_Y,0])
    return [
        dict(id='hw_ddsm_hat', label='DDSM Driver HAT (A), components down', bom='Waveshare DDSM Driver', group='pi', mesh=upper_mesh, approx='PCB outline only. ' + DISPLAY_STACK),
        dict(id='lead_usb_hat', label='USB ends, both HATs', bom='Short USB-A', group='usb', mesh=ends(['servo Type_C1','DDSM ESP32 Type_C2'],'#45494a'), approx='The upper USB-C boot overlaps the rear switch allowance. Check the actual plug and insulated terminals, unpowered.'),
        dict(id='lead_ddsm', label='Wheel ports P3/P4', bom='Waveshare DDSM210', group='leads', mesh=ends(['DDSM P3 TTL','DDSM P4 TTL'],'#45494a'), approx='Boot and first bends only; dress extensions clear of tyres.'),
        dict(id='hw_xt60_ddsm', label='Y output 2 → DDSM HAT XT60', bom='XT60 parallel Y', group='leads', mesh=ends(['DDSM XT60'],'#d3ae24'), approx='Protected branch; mated end only.'),
        dict(id='hw_pi5', label='Raspberry Pi 5', bom='Raspberry Pi 5', group='pi', mesh=m_pi,
             approx='PCB outline only. ' + DISPLAY_STACK),
        dict(id='hw_cooler', label='Active Cooler', bom='Active Cooler', group='pi', mesh=cooler,
             approx='Simple shape: Raspberry Pi publishes no 3D model of the Active Cooler. ' + DISPLAY_STACK),
        dict(id='hw_hat', label='Bus Servo Driver HAT (A)', bom='Waveshare Bus Servo Driver', group='pi', mesh=m_hat,
             approx='PCB outline only. ' + DISPLAY_STACK),
    ]


# F1 centred in Y between the revised deck stands; robot-frame mm.
FUSE_BOUNDS = (-69,-61,-63.5,-41.5,39,53)

def power_parts():
    from cad_hatch import pack as shape_pack, keeper
    pack = paint([(from_shape(shape_pack()),'#385879')])
    fuse = paint([(box(*FUSE_BOUNDS),'#26282b')])
    # XT60 bodies (KiCad models): mating face toward model +z, solder ends toward -z, 15.9 x 8.1 mm.
    xt_f = Vendor('cad/vendor/amass-xt60-f/amass-xt60-f.glb')
    xt_m = Vendor('cad/vendor/amass-xt60-m/amass-xt60-m.glb')
    # upright in the left bay: the pack's own female below, the harness male plugged in from above
    female = fit(xt_f.mesh(), [('z', 90)], ('center', 'center', 'min'), (-70, -31.75, 72.0), expect=(8.1, 15.9, 21.2))
    male = fit(xt_m.mesh(), [('z', 90), ('x', 180)], ('center', 'center', 'min'), (-70, -31.75, 91.2), expect=(8.1, 15.9, 20.5))
    xt60_pack = trimesh.util.concatenate([female, male])
    xt60_pack.apply_transform(np.array([[0,0,1,-96],[0,1,0,-42.25],[-1,0,0,-24],[0,0,0,1]]))
    from cad_ddsm_hat import lead_allocations
    xt60_hat = paint([(from_shape(s),'#d3ae24') for s in lead_allocations()['servo XT60']])
    return [
        dict(id='hw_pack',label='Removable factory 3S pack',bom='3S drone LiPo',group='battery',mesh=pack,approx='100 × 46 × 21 mm nominal; casing and leads vary.'),
        dict(id='hw_keeper',label='20 mm soft keeper',bom='20 mm soft keeper tape',group='bay',mesh=paint([(from_shape(keeper()),'#525c62')]),approx='Loose loop around the shelf, not a cell clamp.'),
        dict(id='hw_fuse', label='F1 MINI inline holder (7.5 A candidate)', bom='MINI inline fuse holder', group='bay', mesh=fuse,
             approx='Location marker only. Check the covered 0FHM0001ZXJ, fuse access and lead bends. Order the lead with XT60 ends fitted.'),
        dict(id='hw_xt60_pack', label='Single XT60 input: pack OR bench supply', bom='MINI inline fuse holder', group='bay', mesh=xt60_pack, source=xt_m,
             approx="KiCad library models of the Amass XT60 female and male (CC-BY-SA 4.0), mated across the rear opening. The pack's connector is taken to be the female; check the received pack."),
        dict(id='hw_xt60_hat', label='Y output 1 → servo HAT XT60', bom='XT60 parallel Y', group='leads', mesh=xt60_hat,
             approx='Short lower XT60 with side-exit wire allowance; a straight boot does not substitute.'),
    ]


def controls_parts():
    from panel_envelopes import visual
    button=paint([(from_shape(shape),'#%02x%02x%02x'%tuple(color[:3])) for key,(shape,color) in visual().items()])
    return [dict(id='hw_button',label='S1 · round DPST ON/OFF rocker',bom='Round DPST rocker',group='controls',mesh=button,
                 approx='Bulgin R13244AAAA envelope. Four direct spades, one pole per polarity. Confirm blade dimensions, boots and bends.')]


def drive_parts():
    import params as P
    from cad_wheels import purchased_wheel
    c1 = Vendor('cad/vendor/pololu-2692/pololu-2692.glb')
    c2 = Vendor('cad/vendor/pololu-955/pololu-955.glb')
    out = []
    for side in ('left', 'right'):
        out.append(dict(id=f'hw_wheel_{side}', label=f'DDSM210 hub motor, {side}', bom='Waveshare DDSM210', group='wheels',
                        mesh=paint([(from_shape(purchased_wheel(side), 0.3, 0.5), '#2a2b2d')]),
                        approx='Waveshare DDSM210 STEP with the motor lead in its nominal dressed pose.'))
    # Index the three flange holes to CASTER_PTS (one hole toward +Y).
    rear = fit(c1.mesh(), [('x', -90), ('z', -90)], ('center', 'center', 'max'), (0, P.CASTER_Y, P.CASTER_MOUNT_Z), expect=(34.0, 34.0, 29.1))
    front = fit(c2.mesh(), [('x', -90)], ('center', 'center', 'max'), (0, P.ANTITIP_Y, P.ANTITIP_MOUNT_Z), expect=(22.9, 22.9, 20.9))
    out += [dict(id='hw_caster_rear', label='Rear ball caster #2692', bom='Caster #2692', group='casters', mesh=rear, source=c1,
                 approx='Pololu 3D model of the plastic-roller version; the outside matches the ball-bearing version bought.'),
            dict(id='hw_caster_front', label='Front anti-tip caster #955', bom='Caster #955', group='casters', mesh=front, source=c2,
                 approx='Pololu 3D model.')]
    return out


def chassis_screws():
    from cad_fixings import wheel_joints, caster_screws
    from cad_wheels import MOUNT_YZ, hub_screw, handed
    out = [dict(id='hw_bolts_caster',label='Rear caster: three M3 × 6 screws',
                bom='F-M3x6',group='casters',mesh=paint([(from_shape(s),'#aabac5') for s in caster_screws()]),
                approx='Form threads in the PETG carrier; check flange grip.')]
    out.append(dict(id='hw_bolts_wheel',label='Wheel feet: four M3 × 12 bolts and four locknuts',
                    bom='F-M3x12',group='casters',
                    mesh=paint([(from_shape(s),colour) for pair in wheel_joints()
                                for s,colour in zip(pair,('#aabac5','#db9a49'))]),
                    approx='DIN 985 M3 locknuts (gold), nylon up. Nominal envelopes without threads.'))
    for side in ('left','right'):
        screws = [handed(hub_screw(y,z),side) for y,z in MOUNT_YZ]
        out.append(dict(id='hw_hub_screws_'+side, label=f'{side.title()} hub: 3 KA2.5 × 12 self-tappers',
                        bom='F-HUB',group='wheels',mesh=paint([(from_shape(s),'#aabac5') for s in screws]),
                        approx='Waveshare Suspension B screw envelope without threads or drive. Check 5 mm projection including point.'))
    return out


def camera_parts():
    from cad_custom import camera_envelope
    from cad_gemini import CAMERA_HOLE_X, camera_screw
    return [dict(id='hw_gemini',label='Orbbec Gemini 335',bom='Orbbec Gemini',group='camera',
                 mesh=paint([(from_shape(camera_envelope()),'#353c43')]),
                 approx='Rounded housing envelope on the tower wall, not on the panel.'),
            dict(id='hw_camera_screws',label='Gemini: two M3 × 6 buttons',bom='F-M3x6',group='camera',
                 mesh=paint([(from_shape(camera_screw(x)),'#db9a49') for x in CAMERA_HOLE_X]),
                 approx='Hold the camera on the 4 mm lip. Insert straight from behind through plain holes. Maximum entry 3 mm.')]


def arm_servos():
    import datums as ref
    from textcad_catalog import read_catalogue, link_poses
    from textcad_paths import selected
    pose = json.loads((selected()['assembly'] / 'receipt.json').read_text())['pose']
    poses = link_poses(read_catalogue(), pose)
    names = {'shoulder_link': 'shoulder_lift (ID 1)', 'upper_arm_link': 'elbow_flex (ID 2)', 'lower_arm_link': 'wrist_flex (ID 3)',
             'wrist_link': 'wrist_roll (ID 4)', 'gripper_link': 'gripper (ID 5)'}
    out = []
    for link, label in names.items():
        origin, filename = next((o, f) for o, f in ref.U.links[link] if 'sts3215' in f)
        m = trimesh.load(ROOT / 'cad/vendor/so101' / filename, force='mesh', process=False)
        m.apply_scale(1000)
        m.apply_transform(poses[link] @ origin)
        out.append(dict(id='hw_arm_servo_' + link.replace('_link', ''), label='12 V STS3215 / ST3215, ' + label, bom='Feetech STS3215',
                        group='arm', mesh=paint([(m, '#2b2d30')]),
                        approx='SO-101 servo mesh (Apache-2.0), at the guide\'s display pose.'))
    return out


def offset(points, d):
    """The polyline moved sideways by d at every point (perpendicular to the lead, horizontal where it can be)."""
    pts = np.asarray(points, float)
    out = []
    for i, p in enumerate(pts):
        t = pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]
        n = np.cross(t, [0, 0, 1])
        if np.linalg.norm(n) < 1e-6 * np.linalg.norm(t):
            n = np.cross(t, [1, 0, 0])
        out.append(p + d * n / np.linalg.norm(n))
    return out


def leads():
    colours = dict(red='#c0392b', black='#26282b', yellow='#d9a400', white='#e9e6df', servo='#8c8f94', usb='#3a3d42')
    pairs = dict(pair=('red', 'black'), signal_pair=('yellow', 'white'))
    out = []
    for lid, label, bom, colour, r, pts in LEADS:
        if colour in pairs:
            a, b = pairs[colour]
            mesh = paint([(tube(offset(pts, r), r), colours[a]), (tube(offset(pts, -r), r), colours[b])])
        else:
            mesh = paint([(tube(pts, r), colours[colour])])
        out.append(dict(id=lid, label=label, bom=bom, group='usb' if colour == 'usb' else 'servo_leads' if colour == 'servo' else 'power_leads',
                        mesh=mesh,
                        approx='Lead drawn along its route in the harness table (docs/ELECTRONICS.md); real leads need slack.'))
    # Gemini on the lower USB 3 port; IMX335-B and the HAT on the USB 2 pair (port centres from the Pi model)
    from cad_ddsm_hat import lead_allocations
    plugs = paint([(from_shape(s),'#3a3d42') for k, solids in lead_allocations().items() if k.startswith('Pi USB') for s in solids])
    out.append(dict(id='hw_usb_plugs', label='USB-A plugs at the Pi', bom='Short USB-A', group='usb', mesh=plugs,
                    approx='Plug bodies drawn 21.5 mm long; measure yours (docs/ELECTRONICS.md).'))
    return out


EXPLODE = dict(pi=[0, 0, 40], deck=[0, 0, -30], battery=[0, -72, 0], bay=[-40, 0, 0], controls=[0, -40, 0],
               drive=[0, 0, 50], wheels=None, casters=[0, 0, -30], camera=[0, 50, 0], arm=[0, 0, 90],
               power_leads=[0, 0, 25], servo_leads=[0, 0, 25], usb=[0, 0, 25], leads=[0, 0, 25])


def items():
    result = pi_stack() + power_parts() + controls_parts() + drive_parts() + chassis_screws() + camera_parts() + arm_servos() + leads()
    for it in result:
        # Public checkout: never distribute purchased-part triangulations.
        # Only take measurements from them; retain authored leads/fasteners.
        name = it['id']
        if it.get('source') or name.startswith(('hw_arm_servo_', 'hw_wheel_')):
            lo,hi = it['mesh'].bounds
            center = (lo+hi)/2
            if name.startswith('hw_wheel_'):
                sign = 1 if name.endswith('right') else -1
                def hub(x,r,length):
                    return cylinder(r,(sign*x-length/2,11,35.25),(sign*x+length/2,11,35.25),64)
                pieces = [(hub(67.5,37.25,20),'#2b3034'), (hub(67.5,22,21),'#747c82'),
                          (hub(53,12.5,14),'#575f68')]
            elif name.startswith('hw_caster_'):
                r = (hi[2]-lo[2])*.44
                ball = trimesh.creation.icosphere(subdivisions=2,radius=r)
                ball.apply_translation([*center[:2],lo[2]+r])
                seat = cylinder(min(hi[:2]-lo[:2])/2,(*center[:2],hi[2]-.32*(hi[2]-lo[2])),(*center[:2],hi[2]))
                pieces = [(ball,'#dedede'),(seat,'#505259')]
            else:
                m = trimesh.creation.box(hi-lo).apply_translation(center)
                pieces = [(m,'#e6ac42' if name=='hw_xt60_pack' else '#353c43')]
            it['mesh'] = paint(pieces)
            it.pop('source',None)
            it['approx'] = 'Illustrative purchased part only. Not a fit gauge.'
        e = EXPLODE[it['group']]
        if e is None:
            e = [-45 if 'left' in it['id'] else 45, 0, 0]
            if it['id'].startswith('hw_hub_screws_'):
                e = [-v*.6 for v in e]  # insert from inboard
        it['explode'] = e
    return result


INPUTS = ['tools/guide_hardware.py', 'tools/params.py', 'tools/datums.py', 'tools/cad_pi5.py', 'tools/cad_hat_mount.py', 'tools/cad_hatch.py', 'tools/panel_envelopes.py', 'tools/cad_custom.py',
          'tools/cad_wheels.py', 'tools/cad_fixings.py', 'tools/cad_ddsm_hat.py', 'cad/vendor/waveshare/ddsm210/DDSM210-20250219.step', 'cad/vendor/waveshare-ddsm-driver-hat-a/provenance.json', 'cad/vendor/so101/assets/sts3215_03a_v1.stl',
          'cad/vendor/so101/assets/sts3215_03a_no_horn_v1.stl', 'cad/current-consumers.json', 'cad/generated/current-model/catalogue.json']


def main():
    found = items()
    scene = trimesh.Scene()
    meta = {}
    for it in found:
        m = it['mesh'].copy()
        bb = m.bounds
        m.apply_transform(VIEW_FROM_ROBOT)
        scene.add_geometry(m, node_name=it['id'], geom_name=it['id'])
        src = it.get('source')
        meta[it['id']] = dict(label=it['label'], bom=it['bom'], group=it['group'], explode=it['explode'], approx=it['approx'],
                              bb=np.round(bb, 4).tolist(), c=np.round((bb[0] + bb[1]) / 2, 4).tolist(),
                              provenance=src.provenance if src else 'tools/guide_hardware.py', product=src.product if src else '')
    inputs = {p: sha(ROOT / p) for p in INPUTS if not p.startswith('cad/vendor/')}
    for it in found:
        if it.get('source'):
            inputs[it['source'].rel] = sha(it['source'].path)
            inputs[it['source'].provenance] = sha(ROOT / it['source'].provenance)
    OUT.mkdir(parents=True, exist_ok=True)
    glb = OUT / 'hardware.glb'
    tmp = OUT / 'hardware.glb.tmp'
    tmp.write_bytes(scene.export(file_type='glb'))
    os.replace(tmp, glb)
    record = dict(by='tools/guide_hardware.py', glb=str(glb.relative_to(ROOT)), glb_sha256=sha(glb), inputs_sha256=inputs,
                  note=__doc__.strip().split('\n\n')[1].replace('\n', ' '), parts=meta)
    (OUT / 'hardware.json').write_text(json.dumps(record, indent=1) + '\n')
    print(f'{len(meta)} purchased parts and leads, {glb.stat().st_size / 1e6:.1f} MB')


if __name__ == '__main__':
    main()
