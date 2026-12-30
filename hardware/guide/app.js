// Build guide. GLB world coordinates are Y-up metres; UI metadata is Z-up mm.
import * as THREE from 'three';
import { OrbitControls } from 'three/addons/OrbitControls.js';
import { GLTFLoader } from 'three/addons/GLTFLoader.js';
import { STLLoader } from 'three/addons/STLLoader.js';

const $ = s => document.querySelector(s);
const esc = s => String(s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const boot = $('#boot');
window.__guide = { ready: false, errors: [] };
addEventListener('error', e => window.__guide.errors.push(String(e.message)));
addEventListener('unhandledrejection', e => window.__guide.errors.push(String(e.reason)));

// ================================================================ data
let G, gltf, hwGltf;
try {
  const r = await fetch('data/guide.json'); if (!r.ok) throw Error('data/guide.json ' + r.status);
  G = await r.json();
  const load = file => new Promise((res, rej) => new GLTFLoader().load('/' + file, res, undefined, rej));
  [gltf, hwGltf] = await Promise.all([load(G.generated.assembly.file), load(G.generated.hardware.file)]);
} catch (e) {
  boot.classList.add('err');
  boot.textContent = 'Could not load the guide data (' + e.message + ').\nRun:  .venv-cad/bin/python tools/textcad.py guide generate   then reload.';
  throw e;
}
const STEPS = G.steps, PARTS = G.parts, PRINTS = G.prints;
// Installation quantities also cover supplied parts. Only the order list drives progress.
const buyParts = G.bom.purchased.filter(p => p.supply === 'buy');
const buyHardware = G.bom.hardware.filter(h => h.supply === 'buy');
const optionalParts = G.bom.purchased.filter(p => p.supply === 'optional');
const included = [...G.bom.hardware, ...G.bom.purchased].filter(p => p.supply === 'included');
const priceable = [...buyParts, ...buyHardware, ...optionalParts];
const formats = {
  UK: new Intl.NumberFormat('en-GB', { style: 'currency', currency: 'GBP' }),
  US: new Intl.NumberFormat('en-US', { style: 'currency', currency: 'USD' })
};
const currency = () => formats[P.country].resolvedOptions().currency;
const money = minor => formats[P.country].format(minor / 100);
const offer = p => p.offers[P.country];
const source = p => offer(p).source_html;
const bomByKey = new Map([...G.bom.purchased, ...G.bom.hardware].map(p => [p.code || p.id, p]));
const stepSource = key => `<span data-shop="${esc(key)}">${source(bomByKey.get(key))}</span>`;
const subtotal = items => money(items.reduce((sum, p) => sum + p.qty * (offer(p).unit ?? 0), 0));
const unpriced = () => [...buyParts, ...buyHardware].filter(p => offer(p).unit === null).length;
const study = '/design/explorations/ups-cowl/';
function estimate(p) {
  const {unit, allowance} = offer(p);
  if (unit === null) return '<span class="estimate">TBD</span>';
  const multiple = p.supply === 'buy' && p.qty > 1;
  return `<span class="estimate">${allowance ? '≈' : ''}${money(unit * (multiple ? p.qty : 1))}</span>` +
    (multiple ? `<small>${money(unit)} each</small>` : '');
}
const stepIx = Object.fromEntries(STEPS.map((s, i) => [s.id, i]));
const stageOf = Object.fromEntries(G.stages.map(s => [s.n, s]));
const installedIn = {};                       // node -> first step where it arrives
for (const s of STEPS) for (const [n, d] of Object.entries(s.scene.nodes)) if (d.s === 'new' && !(n in installedIn)) installedIn[n] = s.id;

// ================================================================ progress (localStorage)
const KEY = 'tidybot-guide-current-v3';
const horn = buyHardware.find(h => h.code === 'F-M3x6');
const blank = () => ({ printed: {}, bought: {}, hardware: {}, hornSpares: 0, steps: {}, last: '',
  country: 'UK', payments: { UK: {prices: {}, symbol: '£'}, US: {prices: {}, symbol: '$'} } });
let P = blank();
try { P = Object.assign(blank(), JSON.parse(localStorage.getItem(KEY) || '{}')); } catch { /* keep blank */ }
// Old builds had one editable symbol. Never silently relabel amounts already paid.
if (P.prices) {
  if (Object.keys(P.prices).length) {
    P.country = ['$', 'USD', 'US$'].includes(P.currency) ? 'US' : 'UK';
    P.payments[P.country] = {prices: P.prices, symbol: P.currency};
  }
  delete P.prices; delete P.currency;
}
if (P.country !== 'US') P.country = 'UK';
const payments = () => P.payments[P.country];
$('#country').value = P.country;
$('#country').onchange = e => {
  P.country = e.target.value;
  save();
  if (S.mode === 'step') {
    // Keep the current sub-step, camera and playback position.
    for (const el of document.querySelectorAll('#view-step [data-shop]')) {
      el.innerHTML = source(bomByKey.get(el.dataset.shop));
    }
  } else if (S.mode !== 'print') route();
};
// Recheck only the affected assemblies. Keep paid amounts, measured spare
// counts and progress on the unchanged bolted wheels.
const mountRevision = G.generated.revision;
if (P.mountRevision !== mountRevision) {
  delete P.printed.wrist_camera_mount;
  delete P.steps['G-03'];
  delete P.steps['G-17'];
  if (P.mountRevision === 'elrobot-diagonal') P.mountRevision = mountRevision;
}
if (P.mountRevision === 'elrobot-parallel' && P.mountRevision !== mountRevision) {
  for (const id of ['ElRobot_Base','ElRobot_Jaw_A','ElRobot_Jaw_B']) delete P.printed[id];
  for (const id of ['G-02','G-16','G-18']) delete P.steps[id];
  P.mountRevision = mountRevision;
}
if (P.mountRevision !== mountRevision) {
  for (const id of ['Wrist_Roll_Follower_SO101','Moving_Jaw_SO101','wrist_camera_mount']) delete P.printed[id];
  for (const id of ['G-02','G-03','G-16','G-17','G-18']) delete P.steps[id];
  if (P.mountRevision === 'square-rear-wheel-braces') P.mountRevision = mountRevision;
}
if (P.mountRevision !== mountRevision) {
  delete P.printed.chassis;
  for (const id of ['G-01','G-04','G-10','G-13','G-18']) delete P.steps[id];
  if (P.mountRevision === 'snug-tower-flush-feet') P.mountRevision = mountRevision;
}
if (P.mountRevision !== mountRevision) {
  for (const id of ['chassis','wheel_mount_left','wheel_mount_right']) delete P.printed[id];
  for (const id of ['G-01','G-04','G-10','G-11','G-14','G-16','G-18']) delete P.steps[id];
  if (P.mountRevision === 'left-stack-open-feet') P.mountRevision = mountRevision;
}
if (P.mountRevision !== mountRevision) {
  for (const id of ['chassis','camera_base','wheel_mount_left','wheel_mount_right']) delete P.printed[id];
  for (const id of ['G-01','G-04','G-07','G-08','G-09','G-10','G-11','G-12','G-13','G-14','G-15','G-18']) delete P.steps[id];
  if (P.mountRevision === 'gemini-four-clips') P.mountRevision = mountRevision;
}
if (P.mountRevision !== mountRevision) {
  for (const id of ['camera_base','camera_house']) delete P.printed[id];
  for (const id of ['G-01','G-04','G-11','G-12','G-14','G-15','G-18']) delete P.steps[id];
  if (P.mountRevision === 'ups-tower-screw') P.mountRevision = mountRevision;
}
if (P.mountRevision !== mountRevision) {
  for (const id of ['chassis','ups_adapter']) delete P.printed[id];
  for (const id of ['G-01','G-04','G-06','G-10','G-11','G-13','G-14','G-18']) delete P.steps[id];
  delete P.hardware['F-K30'];
  if (P.mountRevision === 'plain-tower-opening') P.mountRevision = mountRevision;
}
if (['slim-gemini-holder','inward-pi-usbc'].includes(P.mountRevision)) {
  delete P.printed.body_shell;
  for (const id of ['G-01','G-04','G-14','G-18']) delete P.steps[id];
  if (P.mountRevision === 'slim-gemini-holder') P.mountRevision = mountRevision;
}
if (P.mountRevision === 'inward-pi-usbc') {
  delete P.printed.camera_base;
  for (const id of ['G-01','G-04','G-11','G-12','G-15','G-18']) delete P.steps[id];
  P.mountRevision = mountRevision;
}
if (P.mountRevision !== mountRevision) {
  for (const id of ['chassis','camera_base','body_shell']) delete P.printed[id];
  for (const id of ['G-01','G-04','G-05','G-07','G-08','G-09','G-11','G-12','G-14','G-18']) delete P.steps[id];
  if (P.mountRevision === 'ups-rear-controls') P.mountRevision = mountRevision;
}
if (P.mountRevision !== mountRevision) {
  delete P.printed.body_shell;
  for (const id of ['G-01','G-04','G-05','G-14','G-18']) delete P.steps[id];
  if (P.mountRevision === 'gemini-335-v2-contour') P.mountRevision = mountRevision;
}
if (P.mountRevision !== mountRevision) {
  delete P.printed.camera_base;
  delete P.printed.camera_house;
  for (const id of ['G-01','G-04','G-11','G-12','G-14','G-15','G-18']) delete P.steps[id];
}
if (['ups-front-clips','ups-flat-hook','ups-wire-guards','ups-15mm-upper','ups-cowl-tower'].includes(P.mountRevision)) {
  for (const id of ['chassis','body_shell']) delete P.printed[id];
  for (const id of ['G-01','G-04','G-08','G-14','G-18']) delete P.steps[id];
}
if (['ups-wire-guards','ups-15mm-upper'].includes(P.mountRevision)) {
  for (const id of ['chassis','ups_adapter']) delete P.printed[id];
  for (const id of ['G-01','G-04','G-06','G-08','G-13','G-18']) delete P.steps[id];
  delete P.hardware['F-K30'];
}
if (['ups-split-catch','ups-short-receivers','ups-rear-clips','ups-front-clips','ups-flat-hook'].includes(P.mountRevision)) {
  for (const id of ['chassis','ups_adapter']) delete P.printed[id];
  for (const id of ['G-01','G-04','G-06','G-08','G-13','G-18']) delete P.steps[id];
}
if (['gemini-335-v2-seats','ups-diamond-lock','ups-split-catch','ups-short-receivers'].includes(P.mountRevision)) {
  P.mountRevision = mountRevision;
} else if (P.mountRevision === 'ups-rear-clips') {
  // The spring slots changed, not the mating shell or the camera trim.
  delete P.printed.chassis;
  for (const id of ['G-01','G-04','G-08','G-14','G-18']) delete P.steps[id];
  P.mountRevision = mountRevision;
} else if (['ups-front-clips','ups-flat-hook','ups-15mm-upper'].includes(P.mountRevision)) {
  P.mountRevision = mountRevision;
} else if (P.mountRevision === 'ups-wire-guards') {
  for (const id of ['chassis','body_shell']) delete P.printed[id];
  for (const id of ['G-01','G-04','G-07','G-08','G-11','G-12','G-14','G-15','G-16','G-18']) delete P.steps[id];
  delete P.hardware['F-HAT-POST'];
  P.mountRevision = mountRevision;
} else if (P.mountRevision === 'ups-cowl-tower') {
  for (const id of ['chassis','camera_base','ups_adapter']) delete P.printed[id];
  for (const id of ['G-01','G-04','G-06','G-10','G-11','G-13','G-18']) delete P.steps[id];
  delete P.hardware['F-K30'];
  delete P.hardware['F-HAT-POST'];
  delete P.printed.body_shell;
  P.mountRevision = mountRevision;
} else if (P.mountRevision !== mountRevision) {
  const sameWrist = ['level-gemini','level-chassis','snug-slots','fixed-gemini','camera-cradle','slim-shoulder','tower-lip','motor-wrap','caster-cup','close-roof'].includes(P.mountRevision);
  if (!sameWrist && P.mountRevision !== 'bolted-wheels') {
    if (P.mountRevision !== 'horn-lock') delete P.hardware[horn.code];
    for (const id of ['wheel_mount_left','wheel_mount_right']) delete P.printed[id];
    delete P.steps['G-10'];
  }
  P.mountRevision = mountRevision;
  for (const id of Object.keys(P.printed)) {
    if (!PRINTS.some(p => p.id === id) || ['chassis','gemini_holder','body_shell','body_front_panel'].includes(id)) delete P.printed[id];
  }
  if (!sameWrist) { delete P.printed.wrist_camera_mount; delete P.steps['G-03']; delete P.steps['G-17']; }
  delete P.hardware['F-K30']; // three caster + one Gemini + three UPS screws
  delete P.hardware['F-HAT-POST'];
  for (const id of ['G-01','G-04','G-05','G-06','G-07','G-08','G-09','G-11','G-12','G-13','G-14','G-15','G-16','G-18']) delete P.steps[id];
}
P.hornSpares = Number.isInteger(P.hornSpares) ? Math.min(horn.qty,Math.max(0,P.hornSpares)) : 0;
const orderHardware = () => buyHardware.map(h => h === horn ?
  {...h, qty: h.qty - P.hornSpares, qty_text: String(h.qty - P.hornSpares)} : h).filter(h => h.qty);
const orderEstimate = () => money(G.bom.totals[P.country] - P.hornSpares * offer(horn).unit);
const save = () => { try { localStorage.setItem(KEY, JSON.stringify(P)); } catch { /* private mode */ } counts(); };
const nDone = (o, ids) => ids.filter(i => o[i]).length;
const partsDone = () => nDone(P.bought, buyParts.map(p => p.id));
const hardwareDone = () => nDone(P.hardware, orderHardware().map(h => h.code));
const buyTotal = () => buyParts.length + orderHardware().length;
function counts() {
  $('#n-print').textContent = `${nDone(P.printed, PRINTS.map(p => p.id))}/${PRINTS.length}`;
  $('#n-buy').textContent = `${partsDone() + hardwareDone()}/${buyTotal()}`;
  $('#n-step').textContent = `${nDone(P.steps, STEPS.map(s => s.id))}/${STEPS.length}`;
}

// ================================================================ renderer
const canvas = $('#c'), stage = $('#stage');
const renderer = new THREE.WebGLRenderer({ canvas, antialias: true });
renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFSoftShadowMap;
renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.outputColorSpace = THREE.SRGBColorSpace;
const BG = new THREE.Color(0xfaf9f7);
const scene = new THREE.Scene(); scene.background = BG;
scene.add(new THREE.HemisphereLight(0xfffaf2, 0x8a8580, 1.35));
const key = new THREE.DirectionalLight(0xffffff, 2.0); key.position.set(-.35, .9, .55); key.castShadow = true;
key.shadow.mapSize.set(2048, 2048); Object.assign(key.shadow.camera, { left: -.6, right: .6, top: .6, bottom: -.6, near: -2, far: 4 });
key.shadow.bias = -.0004; scene.add(key);
const fill = new THREE.DirectionalLight(0xfff4e8, .7); fill.position.set(.8, .35, -.4); scene.add(fill);
const under = new THREE.DirectionalLight(0xffffff, .55); under.position.set(.2, -1, .3); scene.add(under);     // many steps are seen from below
const ground = new THREE.Mesh(new THREE.PlaneGeometry(6, 6), new THREE.ShadowMaterial({ opacity: .16 }));
ground.rotation.x = -Math.PI / 2; ground.receiveShadow = true; scene.add(ground);
const camera = new THREE.PerspectiveCamera(26, 1, .01, 30);
const controls = new OrbitControls(camera, canvas); controls.enableDamping = true; controls.dampingFactor = .12;

// Robot frame (mm, Z up, camera toward −Y) -> Three (m, Y up, camera end at +Z).
const r2t = (v, out = new THREE.Vector3()) => out.set(v[0] / 1000, v[2] / 1000, -v[1] / 1000);
const R2T = new THREE.Matrix4().set(1, 0, 0, 0, 0, 0, 1, 0, 0, -1, 0, 0, 0, 0, 0, 1).multiply(new THREE.Matrix4().makeScale(.001, .001, .001));

const ACC = new THREE.Color(0xe2622b), SEL = new THREE.Color(0x2b6fe8);
const model = new THREE.Group(); scene.add(model);
const NODES = {};                              // id -> { mesh, base, meta }
// Printed parts (one mesh each) and purchased parts and leads (one vertex-coloured mesh each)
for (const src of [gltf.scene, hwGltf.scene]) src.updateMatrixWorld(true);
for (const src of [gltf.scene, hwGltf.scene]) src.traverse(o => {
  if (!o.isMesh) return;
  const id = o.name; if (!PARTS[id]) throw Error('Unknown native GLB leaf: ' + id);
  if (NODES[id]) throw Error('Duplicate native GLB leaf: ' + id);
  // Bake actual hierarchy before reparenting; offsets below are in world space.
  // The wrist holder is shown separately in bed coordinates, never fitted.
  o.geometry = o.geometry.clone();
  const correction = new THREE.Matrix4().set(...PARTS[id].view_correction.flat());
  o.geometry.applyMatrix4(correction.multiply(o.matrixWorld));
  o.position.set(0, 0, 0); o.quaternion.identity(); o.scale.set(1, 1, 1);
  o.updateMatrix(); o.userData.group = id;
  o.material = o.material.clone(); o.material.side = THREE.DoubleSide;
  // The STEP display meshes have no specified surface colour. Do not
  // multiply the chosen filament colour by a generic grey vertex field.
  if (PARTS[id].kind === 'printed') o.material.vertexColors = false;
  o.material.metalness = .06;
  o.material.roughness = .68;
  o.castShadow = o.receiveShadow = true;
  // display only: graphite / black parts are lifted toward grey so their features read against each other;
  // purchased parts carry their own vertex colours, so their material colour stays white
  o.material.color.set(PARTS[id].kind === 'purchased' ? 0xffffff : PARTS[id].color === 'graphite' ? 0x515960 : 0xece8e0);
  const c = o.material.color, lum = .2126 * c.r + .7152 * c.g + .0722 * c.b;
  if (lum < .06 && PARTS[id].kind !== 'purchased') c.lerp(new THREE.Color(0x7d848c), .22);
  NODES[id] = { mesh: o, base: c.clone(), meta: PARTS[id] };
});
for (const n of Object.values(NODES)) model.add(n.mesh);
const missing = Object.keys(PARTS).filter(k => !NODES[k]);
if (missing.length) { boot.classList.add('err'); boot.textContent = 'parts.glb is missing nodes: ' + missing.join(', ') + '\nRe-run tools/guide_export.py'; throw Error('glb/json mismatch'); }

// ================================================================ step scene
const S = { sub: -1, subNodes: null, isolate: false, step: null, t: 0, dur: 0, playing: false, explode: 0, explodeTo: 0, ghostOld: false, sel: null, mode: 'home', dirty: true };
const ease = x => x * x * (3 - 2 * x);
function keyOffset(k, t, out) {
  if (!k) return out.set(0, 0, 0);
  if (t <= k[0][0]) return r2t(k[0][1], out);
  for (let i = 1; i < k.length; i++) {
    if (t <= k[i][0]) {
      const a = k[i - 1], b = k[i], u = ease((t - a[0]) / Math.max(1e-6, b[0] - a[0]));
      return r2t([a[1][0] + (b[1][0] - a[1][0]) * u, a[1][1] + (b[1][1] - a[1][1]) * u, a[1][2] + (b[1][2] - a[1][2]) * u], out);
    }
  }
  return out.set(0, 0, 0);
}
const _a = new THREE.Vector3(), _b = new THREE.Vector3(), _c = new THREE.Vector3();
// the scene in view: the whole step, or one sub-step with the rest of the step ghosted
const curNodes = () => S.sub >= 0 ? S.subNodes : S.step.scene.nodes;
function isGhost(id, d) { return d.s === 'ghost' || (d.s === 'old' && (d.g || S.ghostOld)); }
function isHi(d) { return d.s === 'new' || d.s === 'focus'; }
function paint() {
  const sc = curNodes();
  for (const [id, n] of Object.entries(NODES)) {
    const d = sc[id], m = n.mesh.material;
    n.mesh.visible = !!d && (!S.isolate || isHi(d) || S.sel === id); if (!d) continue;
    const ghost = isGhost(id, d), hi = isHi(d), sel = S.sel === id;
    m.color.copy(n.base); m.emissive.setRGB(0, 0, 0);
    // purchased parts keep their vendor colours and glow instead of being tinted
    const own = n.meta.kind === 'purchased';
    if (S.sub>=0 && S.step.substeps[S.sub].focus && (id==='camera_base'||id==='ups_adapter')) m.color.set(0x329f9b);
    if (hi && S.step.scene.mode !== 'final') { if (!own) m.color.lerp(ACC, .5); m.emissive.copy(ACC).multiplyScalar(own ? .16 : .22); }
    if (sel) { if (!own) m.color.lerp(SEL, .55); m.emissive.copy(SEL).multiplyScalar(own ? .35 : .45); }
    const g = ghost && !sel;
    m.transparent = g; m.opacity = g ? .13 : 1; m.depthWrite = !g; n.mesh.renderOrder = g ? 2 : 0; n.mesh.castShadow = !g;
    m.needsUpdate = true;
  }
  S.dirty = true;
}
function place() {
  const sc = curNodes();
  let lo = Infinity;
  for (const [id, d] of Object.entries(sc)) {
    const n = NODES[id];
    const time = d.at ?? S.t;
    keyOffset(d.k, time, _a);
    if (d.o) _a.add(r2t(d.o, _b));
    if (S.explode > 0) _a.addScaledVector(r2t(n.meta.explode, _b), S.explode);
    n.mesh.position.copy(_a);
    if (!isGhost(id, d)) lo = Math.min(lo, n.meta.bb[0][2] / 1000 + _a.y);
  }
  ground.position.y = (isFinite(lo) ? lo : 0) - .0005;
  S.dirty = true;
}
function frameBox(sc, which) {
  const box = new THREE.Box3();
  for (const [id, d] of Object.entries(sc)) {
    const hi = isHi(d);
    if (which === 'hi' && !hi) continue;
    if (which === 'all' && d.s === 'ghost' && !S.step.scene.preview) continue;
    const bb = d.detail_box ?? NODES[id].meta.bb, offs = [[0, 0, 0]];
    if (d.detail_box) {
      // Close-up of a feature in a single pose, not the entire moving part.
      const mesh = NODES[id].mesh;
      mesh.updateMatrix();
      box.union(new THREE.Box3().setFromPoints(bb.map(p => r2t(p))).applyMatrix4(mesh.matrix));
      continue;
    }
    if (d.k) for (const k of d.k) offs.push(k[1]);
    for (const o of offs) for (const cx of [0, 1]) for (const cy of [0, 1]) for (const cz of [0, 1]) {
      const p = [bb[cx][0] + o[0] + (d.o ? d.o[0] : 0), bb[cy][1] + o[1] + (d.o ? d.o[1] : 0), bb[cz][2] + o[2] + (d.o ? d.o[2] : 0)];
      box.expandByPoint(r2t(p, _c));
    }
  }
  return box;
}
function setView(az, el, center, radius, zoom = 1) {
  const a = az * Math.PI / 180, e = el * Math.PI / 180;
  const fv = camera.fov * Math.PI / 360, fh = Math.atan(Math.tan(fv) * camera.aspect);
  const d = radius / Math.sin(Math.min(fv, fh)) / zoom;
  controls.target.copy(center);
  camera.position.set(center.x + d * Math.cos(e) * Math.sin(a), center.y + d * Math.sin(e), center.z - d * Math.cos(e) * Math.cos(a));
  camera.near = Math.max(.005, d / 100); camera.far = d * 20 + 5; camera.updateProjectionMatrix();
  controls.update(); S.dirty = true;
}
function stepView() {
  if (!Object.keys(curNodes()).length) return;
  const c = S.step.scene.cam, box = frameBox(curNodes(), S.sub >= 0 ? 'hi' : c.frame);
  const az = S.sub >= 0 && S.step.substeps[S.sub].az != null ? S.step.substeps[S.sub].az : c.az;
  const sph = box.getBoundingSphere(new THREE.Sphere());
  const detail = S.sub>=0 ? S.step.substeps[S.sub] : null;
  if (detail?.focus) return setView(az, detail.el, sph.center, Math.max(.036, 1.09*sph.radius));
  // 'hi' frames the highlighted parts over their whole insertion path (never cropped, so zoom is not applied); 'all' frames everything shown
  if (S.step.scene.mode === 'final') setView(az, c.el, sph.center, sph.radius * 1.05);
  else if (c.frame === 'hi' || S.sub >= 0) setView(az, c.el, sph.center, Math.max(sph.radius, S.sub >= 0 ? .025 : .05) * 1.45, 1);
  else setView(az, c.el, sph.center, sph.radius, c.zoom);
}
function seek(t) { S.t = Math.max(0, Math.min(S.dur, t)); $('#scrub').value = S.dur ? S.t / S.dur : 1; place(); }
function replay() { if (!S.dur) return; S.t = 0; S.playing = true; syncBar(); place(); }
function syncBar() {
  $('#b-play').textContent = S.playing ? '❚❚' : '▶';
  $('#b-explode').classList.toggle('on', S.explodeTo > 0);
  $('#b-ghost').classList.toggle('on', S.ghostOld);
  for (const id of ['#b-replay', '#b-play', '#scrub']) $(id).disabled = !S.dur;
}

// ---- identify
function identify(id, fromList = false) {
  S.sel = S.sel === id && !fromList ? null : id;
  paint();
  const box = $('#ident');
  if (!S.sel) { box.hidden = true; markSel(); return; }
  const m = PARTS[id], kind = { printed: 'Printed part', purchased: 'Purchased part', fastener: 'Fastener' }[m.kind];
  const at = installedIn[id];
  const pr = m.kind === 'printed' ? PRINTS.find(p => p.id === id) : null;
  const bom = G.bom.purchased.find(b => b.nodes.includes(id));
  box.innerHTML = `<button class="x" aria-label="Close">×</button><b>${esc(m.label)}</b>
    <small>${kind}${m.kind === 'fastener' ? ` · ${esc(m.code)} × ${m.items}` : ''}${pr ? ' · ' + esc(pr.material) : ''}</small>
    ${bom ? `<small>BOM: ${esc(bom.item)}</small><small>${stepSource(bom.id)}</small>` : ''}
    ${m.approx ? `<small>${esc(m.approx)}</small>` : ''}
    <small>${at ? `Shown in <a href="#/step/${at}">${at}</a>` : ''}${pr ? ` · <a href="#/print/${id}">print settings</a>` : ''}${bom ? ` · <a href="#/buy">buy</a>` : ''}</small>`;
  box.hidden = false;
  box.querySelector('.x').onclick = () => identify(id);
  markSel();
}
function markSel() { for (const b of document.querySelectorAll('#step-info .part')) b.classList.toggle('sel', b.dataset.n === S.sel); }
const ray = new THREE.Raycaster(); let down = null;
canvas.addEventListener('pointerdown', e => { down = [e.clientX, e.clientY]; });
canvas.addEventListener('pointerup', e => {
  if (!down || Math.hypot(e.clientX - down[0], e.clientY - down[1]) > 4 || S.mode !== 'step') return;
  const r = canvas.getBoundingClientRect();
  ray.setFromCamera(new THREE.Vector2((e.clientX - r.left) / r.width * 2 - 1, -((e.clientY - r.top) / r.height) * 2 + 1), camera);
  const hits = ray.intersectObjects(Object.values(NODES).filter(n => n.mesh.visible).map(n => n.mesh), false);
  const sc = curNodes();
  const solid = hits.find(h => !isGhost(h.object.userData.group, sc[h.object.userData.group])) || hits[0];
  if (solid) identify(solid.object.userData.group); else if (S.sel) identify(S.sel);
});

// ================================================================ print bed
const printGroup = new THREE.Group(); printGroup.visible = false; scene.add(printGroup);
{
  const bed = new THREE.Mesh(new THREE.BoxGeometry(.18, .002, .18), new THREE.MeshStandardMaterial({ color: 0x2b2e31, roughness: .7 }));
  bed.position.y = -.001; bed.receiveShadow = true; printGroup.add(bed);
  const grid = new THREE.GridHelper(.18, 18, 0x565b60, 0x3d4145); grid.position.y = .0002; printGroup.add(grid);
  const L = G.printer.limit.map(x => x / 1000);
  const limit = new THREE.LineSegments(new THREE.EdgesGeometry(new THREE.BoxGeometry(L[0], L[2], L[1])), new THREE.LineBasicMaterial({ color: 0xb03a2e }));
  limit.position.y = L[2] / 2; printGroup.add(limit);
}
const stl = new STLLoader(); let printMesh = null, printTok = 0;
const PV = { iso: [38, 24], front: [0, 6], side: [90, 6], top: [0, 89] };
function printView(n) { setView(PV[n][0], PV[n][1], new THREE.Vector3(0, .06, 0), .15, 1); }
async function showPrint(p) {
  const tok = ++printTok;
  const r = await fetch('/' + p.preview); if (!r.ok) throw Error(p.preview + ' ' + r.status);
  const geo = stl.parse(await r.arrayBuffer());
  if (tok !== printTok) return;
  geo.computeBoundingBox(); const b = geo.boundingBox;
  geo.translate(-(b.min.x + b.max.x) / 2, -(b.min.y + b.max.y) / 2, -b.min.z);
  geo.applyMatrix4(R2T); geo.computeVertexNormals();
  const col = /TPU/.test(p.material) ? 0x2a2b2d : /graphite/.test(p.material) ? 0x4e545a : 0xece8e0;
  if (printMesh) { printGroup.remove(printMesh); printMesh.geometry.dispose(); }
  printMesh = new THREE.Mesh(geo, new THREE.MeshStandardMaterial({ color: col, roughness: .65, side: THREE.DoubleSide }));
  printMesh.castShadow = true; printGroup.add(printMesh); S.dirty = true;
  window.__guide.printLoaded = p.id;
}

// ================================================================ views
const VIEWS = ['home', 'print', 'buy', 'step', 'power'];
function show(mode) {
  S.mode = mode;
  for (const v of VIEWS) $('#view-' + v).hidden = v !== mode;
  for (const a of $('#tabs').children) a.classList.toggle('on', a.dataset.tab === mode);
  const three = mode === 'print' || mode === 'step';
  stage.hidden = !three;
  if (three) $('#slot-' + mode).appendChild(stage);
  model.visible = mode === 'step'; printGroup.visible = mode === 'print';
  $('#c').hidden = false; $('#instruction-only').hidden = true; $('#legend').hidden = false;
  $('#bar-step').hidden = mode !== 'step'; $('#bar-print').hidden = mode !== 'print'; $('#legend').style.display = mode === 'step' ? '' : 'none';
  $('#ident').hidden = true;
  if (three) size();
}
const link = id => `<a href="#/step/${id}">${id}</a>`;

// ---- overview
function renderHome() {
  const pc = nDone(P.printed, PRINTS.map(p => p.id)), bc = partsDone() + hardwareDone(), bt = buyTotal();
  const sc = nDone(P.steps, STEPS.map(s => s.id));
  const next = STEPS.find(s => !P.steps[s.id]) || STEPS[STEPS.length - 1];
  const card = (href, h, n, t, sub) => `<a class="card" href="${href}"><h3>${h}</h3><div class="big">${n} <span style="color:var(--mute);font-weight:400">/ ${t}</span></div><div class="meter"><i style="width:${100 * n / t}%"></i></div><span style="color:var(--mute)">${sub}</span></a>`;
  $('#view-home').innerHTML = `
  <div class="cards">
    ${card('#/print', '1 · Print', pc, PRINTS.length, `${G.printer.totals.custom_definitions} custom + ${G.printer.totals.so101_definitions} SO-101 parts on a ${esc(G.printer.name)}`)}
    ${card('#/buy', '2 · Buy', bc, bt, `${orderEstimate()} ${currency()} subtotal · ${unpriced()} lines unpriced`)}
    ${card('#/step', '3 · Assemble', sc, STEPS.length, `${G.stages.length} stages; each shown in 3D`)}
    <a class="card" href="#/step/${next.id}" style="background:var(--ink);color:#fff"><h3 style="color:#c9c9c9">${sc ? 'Continue' : 'Start'}</h3><h2>${next.id}: ${esc(next.title)}</h2><span style="opacity:.75">Stage ${next.stage}: ${esc(stageOf[next.stage].name)} →</span></a>
  </div>
  <div class="box warn" style="margin-bottom:14px"><b class="h">Sloped-shell study · unpowered review</b>Use the matching chassis and finned Gemini mount. Check the kit acrylic and screw reach. Do not install live cells, charge or power up. <a href="#/power/review">Read the fit checks and limitations</a>.</div>
  <div class="card home-power"><h2>Review the updated assembly</h2>
    <a href="#/step/G-08/usb-c">Inward Pi USB-C</a> · <a href="#/step/G-11/seat">Snug servo seat</a> · <a href="#/step/G-11/stack">15 mm upper stack</a> · <a href="#/step/G-11/holder">Slim Gemini holder</a> · <a href="#/step/G-15/clips">Camera clips</a> · <a href="#/step/G-11/tower-anchor">Gemini anchor</a> · <a href="#/step/G-13/wire-guards">UPS wire guards</a> · <a href="#/step/G-06/countersinks">M2.5 countersinks</a> · <a href="#/step/G-13/anchor">UPS tower screw</a> · <a href="#/step/G-13/posts">Rear posts</a> · <a href="#/step/G-10/socket">Socket access</a> · <a href="#/step/G-10/wall">Wheel walls</a> · <a href="#/step/G-14/tower">Tower opening</a> · <a href="#/step/G-14/ports">UPS panel holes</a> · <a href="#/step/G-14/rear-clips">Rear shell clips</a> · <a href="#/step/G-14/side-clips">Side shell clips</a> · <a href="#/step/G-15">Clip-on surround</a> · <a href="#/step/G-18">Complete robot</a> · <a href="#/step/G-18/shell-off">Shell off</a> · <a href="#/step/G-18/backplate">Finned backplate</a>
  </div>
  <div class="card home-power">
    <h2><a href="#/power">Power &amp; operation →</a></h2>
    <p><a href="#/power">UPS parts</a> · <a href="#/power/wiring">Isolation hold</a> · <a href="#/power/print-check-findings">Print checks</a></p>
    <details><summary>Build documents</summary><div class="stagegrid">
      <a href="#/buy">Bill of materials</a>
      ${G.articles.map(a => `<a href="#/power/${a.id}">${esc(a.title)}</a>`).join('')}
    </div></details>
  </div>
  ${G.bambu ? `<div class="card" style="margin-bottom:14px"><h3>Bambu Studio A1 mini settings (JSON)</h3>
    <p style="margin-bottom:8px;color:var(--mute)">Import via <b>File → Import → Import Configs…</b> in Bambu Studio. Every custom PETG part also includes a PLA alternative. See <a href="#/power/readme">Bambu settings</a> · <a href="/${G.bambu.index}" download>profiles.json</a>.</p>
    <p style="margin:6px 0"><b>Filaments:</b> ${G.bambu.filaments.map(f => `<a class="chip" href="/${f.file}" download>${esc(f.name)}</a>`).join(' ')}</p>
    <p style="margin:6px 0"><b>Process profiles:</b> ${G.bambu.processes.map(f => `<a class="chip" href="/${f.file}" download>${esc(f.name)}</a>`).join(' ')}</p>
  </div>` : ''}
  <div class="card" style="margin-bottom:14px"><h3>All steps</h3>
    ${G.stages.map(st => `<p style="margin:10px 0 2px"><b>Stage ${st.n}: ${esc(st.name)}</b></p><div class="stagegrid">${st.steps.map(id => `<a href="#/step/${id}" class="${P.steps[id] ? 'done' : ''}">${P.steps[id] ? '✓' : '○'} <span style="opacity:.6">${id}</span> ${esc(STEPS[stepIx[id]].title)}</a>`).join('')}</div>`).join('')}
  </div>
  <div class="cards">
    <div class="card"><h3>Tools</h3><p>${esc(G.tools)}</p></div>
    <div class="card"><h3>What goes with what</h3><ul style="margin:0;padding-left:18px">${G.carries.map(c => `<li>${c}</li>`).join('')}</ul></div>
    <div class="card"><h3>Keyboard</h3><p><kbd>←</kbd> <kbd>→</kbd> previous / next step or part<br><kbd>R</kbd> replay · <kbd>Space</kbd> pause · <kbd>E</kbd> explode<br><kbd>G</kbd> ghost installed parts · <kbd>V</kbd> reset view<br><kbd>D</kbd> mark done / printed · <kbd>[</kbd> <kbd>]</kbd> sub-steps</p>
      <p style="color:var(--mute)">Progress is kept in this browser (localStorage).</p><button id="reset">Reset progress</button></div>
  </div>
  <div class="card"><h3>Open issues</h3><div class="tablewrap"><table class="bom"><tr><th></th><th>Sev.</th><th>Item</th><th>What to do</th><th>Steps</th></tr>
    ${G.open_items.map(o => `<tr><td class="q">${o.id}</td><td>${esc(o.severity)}</td><td>${o.html}</td><td>${o.action_html}</td><td>${STEPS.filter(s => s.open_items.includes(o.id)).map(s => link(s.id)).join(' ')}</td></tr>`).join('')}</table></div></div>`;
  $('#reset').onclick = () => { if (confirm('Clear all print, buy and assembly progress stored in this browser?')) { P = {...blank(), country: P.country, mountRevision}; save(); renderHome(); } };
}

// ---- print
let curPrint = null;
function renderPrintList() {
  const grp = (t, list) => `<h2><span>${t}</span><span>${nDone(P.printed, list.map(p => p.id))}/${list.length}</span></h2>` + list.map(p =>
    `<a class="item ${p.id === curPrint ? 'on' : ''} ${P.printed[p.id] ? 'done' : ''}" href="#/print/${p.id}"><input type="checkbox" data-print="${p.id}" ${P.printed[p.id] ? 'checked' : ''} aria-label="${p.id} printed"><span class="t">${p.id}<small>${esc(p.material)}${p.qty > 1 ? ' · ×' + p.qty : ''}</small></span></a>`).join('');
  $('#print-list').innerHTML = grp('Custom parts', PRINTS.filter(p => !p.so101)) + grp('SO-101 parts (unmodified)', PRINTS.filter(p => p.so101));
}
function renderPrint(id) {
  const p = PRINTS.find(x => x.id === id) || PRINTS[0]; curPrint = p.id;
  renderPrintList();
  const i = PRINTS.indexOf(p), L = G.printer.limit, e = p.extents;
  const fits = e.every((x, k) => x <= L[k]);
  const sorted = [...e].sort((a, b) => a - b), fitsAny = sorted.every((x, k) => x <= [...L].sort((a, b) => a - b)[k]);
  $('#stage-title').textContent = p.id + ' on the A1 mini bed';
  $('#print-info').innerHTML = `
    <p class="crumb">Print part ${i + 1} of ${PRINTS.length}${p.print_step ? ` · printed in ${link(p.print_step)}` : ''}</p>
    <h2 style="overflow-wrap:anywhere">${p.id}</h2>
    <div class="navrow"><button id="p-prev" ${i ? '' : 'disabled'}>← Prev</button><button id="p-done" class="primary ${P.printed[p.id] ? 'done' : ''}">${P.printed[p.id] ? '✓ Printed' : 'Mark printed'}</button><span class="sp"></span><button id="p-next" ${i < PRINTS.length - 1 ? '' : 'disabled'}>Next →</button></div>
    <table class="kv">
      <tr><td>Quantity</td><td><b>${p.qty}</b></td></tr>
      <tr><td>Material</td><td>${esc(p.material)}</td></tr>
      <tr><td>Size as supplied</td><td>${e.map(x => x.toFixed(1)).join(' × ')} mm <span class="chip ${fits || (p.so101 && fitsAny) ? 'ok' : 'warn'}">${fits ? 'inside the ' + L.join(' × ') + ' limit' : p.so101 && fitsAny ? 'fits the limit' : 'exceeds the limit'}</span></td></tr>
      <tr><td>Reference volume</td><td>${p.volume} cm³ — ${esc(p.volume_note)}</td></tr>
    </table>
    <div class="box warn"><b class="h">Check status</b>${esc(p.status)}</div><h3>Orientation</h3>
    ${p.so101 ? `<p>${G.printing.so101_note}</p><p>${esc(p.note)}</p>` : `<p>${p.orientation_html || esc(p.note)}</p><p style="color:var(--mute)">The preview is re-centred for display. The download is in print orientation.</p>`}
    <h3>Supports</h3><p>${p.so101 ? 'As the SO-ARM100 README describes for this part.' : p.supports ? esc(p.supports) : 'None stated in PRINTING.md for this part.'}</p>
    ${p.settings.length ? `<h3>Settings named in PRINTING.md</h3><p>${p.settings.map(s => `<span class="chip">${esc(s)}</span>`).join(' ')}</p>` : ''}
    ${p.note && !p.so101 ? `<h3>CAD note</h3><p>${esc(p.note)}</p>` : ''}
    <h3>Used in</h3><p>${p.used_in.map(link).join(' · ') || '—'}</p>
    <a class="dl" href="/${p.file}" download>Download ${esc(p.format)}${p.so101 ? ' — official file' : ''}</a>
    ${!p.so101 ? `<a class="dl" href="/${p.preview}" download>Download derived STL</a>` : ''}
    <p><a href="#/power/review">Check the fasteners and fit limitations</a></p>
    ${p.bambu ? `<h3>Bambu Studio A1 mini settings (JSON)</h3>
      ${p.bambu.petg ? `<p style="margin:6px 0"><a class="dl" href="/${p.bambu.petg.process.file}" download>PETG process: ${esc(p.bambu.petg.process.name)}</a> <a class="dl" href="/${p.bambu.petg.filament.file}" download>PETG filament JSON</a></p>` : ''}
      ${p.bambu.pla ? `<p style="margin:6px 0"><a class="dl" href="/${p.bambu.pla.process.file}" download>PLA process: ${esc(p.bambu.pla.process.name)}</a> <a class="dl" href="/${p.bambu.pla.filament.file}" download>PLA filament JSON</a></p>` : ''}
      <p style="color:var(--mute);font-size:12px">Import via <b>File → Import → Import Configs…</b> · <a href="#/power/readme">All Bambu Studio settings</a></p>` : ''}
    <p>Provenance: <a href="/${p.provenance}" target="_blank" rel="noopener">${esc(p.provenance)}</a></p>
    ${p.print_check.file ? `<p><a href="/${p.print_check.file}" target="_blank" rel="noopener">print-check findings (JSON)</a></p>` : ""}
    <p style="color:var(--mute);font-size:12px;margin-top:8px;overflow-wrap:anywhere"><code>${p.file}</code><br>SHA-256 ${p.sha256}</p>
    <details><summary>Holes and fits as modelled</summary><table class="mini"><tr><th>Feature</th><th>Size</th><th>For</th></tr>${G.printing.fits.map(r => `<tr>${r.map(c => `<td>${c}</td>`).join('')}</tr>`).join('')}</table></details>`;
  $('#p-prev').onclick = () => go('#/print/' + PRINTS[i - 1].id); $('#p-next').onclick = () => go('#/print/' + PRINTS[i + 1].id);
  $('#p-done').onclick = () => { P.printed[p.id] = !P.printed[p.id]; save(); renderPrint(p.id); };
  window.__guide.printLoaded = null;
  showPrint(p).catch(e => { window.__guide.errors.push(String(e)); });
  $('#print-list .on')?.scrollIntoView({ block: 'nearest' });
}

// ---- Power & operation. Use the Buy records and the live assembly step.
function harnessOverview() {
  const parts = G.power_items.map(id => G.bom.purchased.find(item => item.id === id));
  const harness = STEPS[stepIx['G-05']];
  return `<div class="power-content">
    <section class="card">
      <h2>Waveshare UPS Module 3S</h2>
      <div class="box warn"><b class="h">Unpowered fit check only</b>Verify the supplied acrylic panels, insulation and screw retention. Do not fit live cells or apply power. <a href="#/power/wiring">Review the isolation hold</a>.</div>
      <p>Ticks are shared with <a href="#/buy">Buy</a>. Expand a part to check its specification.</p>
      <div class="tablewrap"><table class="bom" id="power-list">
        <tr><th>Have</th><th>Qty</th><th>Part &amp; specification</th><th>Line (${currency()})</th><th>Source</th></tr>
        ${parts.map(p => `<tr class="${P.bought[p.id] ? 'done' : ''}">
          <td><input type="checkbox" data-buy="${p.id}" ${P.bought[p.id] ? 'checked' : ''} aria-label="have ${esc(p.item)}"></td>
          <td>${esc(p.qty_text)}</td>
          <td><details><summary>${p.item_html}</summary><p>${p.notes_html}</p></details></td>
          <td class="cost">${estimate(p)}</td>
          <td>${source(p)}</td></tr>`).join('')}
      </table></div>
    </section>
    <section class="card reference">
      <h2>${esc(harness.title)}</h2>
      ${harness.do.join('')}
      <a class="dl" href="#/step/${harness.id}">Open ${harness.id} in 3D →</a>
    </section>
    <img src="${study}02-Layout.jpg" alt="Gemini mount, electronics stack and cable clearance">
  </div>`;
}
function renderPower(topic) {
  const article = G.articles.find(a => a.id === topic);
  const shortcuts = [['', 'UPS parts'], ['wiring', 'Isolation hold'], ['assembly','Assembly notes'],
    ['review','Fit and service'], ['printing','Print inventory'], ['print-check-findings', 'Print checks']];
  $('#view-power').innerHTML = `
    <aside class="card power-nav">
      <h3>Power &amp; operation</h3>
      ${shortcuts.map(([id, label]) => `<a href="#/power${id ? '/' + id : ''}" ${id === (article?.id || '') ? 'aria-current="page"' : ''}>${esc(label)}</a>`).join('')}
      <a href="#/buy">Full shopping list →</a>
      <a href="#/step/G-05">Assemble in 3D →</a>
      <label for="doc-select">All build documents</label>
      <select id="doc-select"><option value="">Choose a document…</option>
        ${G.articles.map(a => `<option value="${a.id}" ${article === a ? 'selected' : ''}>${esc(a.title)}</option>`).join('')}
      </select>
    </aside>
    ${article ? `<article class="card reference" data-topic="${article.id}"><h2>${esc(article.title)}</h2>${article.html}</article>` : harnessOverview()}`;
  $('#doc-select').onchange = e => go(e.target.value ? '#/power/' + e.target.value : '#/power');
}

// ---- buy
let buyQ = '', buyHide = false;
function renderBuy() {
  const {prices, symbol} = payments();
  const paid = priceable.map(p => prices[p.code || p.id]).filter(Number.isFinite);
  const spent = paid.reduce((sum, value) => sum + Math.round(value * 100), 0);
  const q = buyQ.toLowerCase();
  const matches = p => !q || [p.code, p.item, p.notes_html, p.use_html, source(p).replace(/<[^>]+>/g, '')].join(' ').toLowerCase().includes(q);
  const wanted = p => matches(p) && !(buyHide && P.bought[p.id]);
  const rows = buyParts.filter(wanted), extras = optionalParts.filter(wanted);
  const order = orderHardware();
  const hw = order.filter(h => matches(h) && !(buyHide && P.hardware[h.code]));
  const supplied = buyHide ? [] : included.filter(matches);
  const partsTable = (items, optional = false) => `<div class="tablewrap"><table class="bom">
    <tr><th>Have</th><th>Item</th><th>Qty</th><th class="cost">${optional ? 'Each' : 'Line'} (${currency()})</th><th>Use / spec</th><th>Source</th><th>Steps</th><th>Paid / line</th></tr>
    ${items.map(p => {
      const key = p.code || p.id, have = p.code ? P.hardware[key] : P.bought[key];
      const steps = p.steps || STEPS.filter(s => s.fasteners.some(f => f.code === key)).map(s => s.id);
      return `<tr class="${have ? 'done' : ''}">
        <td><input type="checkbox" ${p.code ? 'data-hw' : 'data-buy'}="${key}" ${have ? 'checked' : ''} aria-label="have ${esc(p.code || p.item)}"></td>
        <td>${p.code ? `<code>${p.code}</code><br>` : ''}${p.item_html}</td>
        <td class="q">${esc(p.qty_text)}</td><td class="cost">${estimate(p)}</td>
        <td>${p.use_html || p.notes_html}${p.not_installed ? `<br><span class="chip">${esc(p.not_installed)}</span>` : ''}</td>
        <td class="s">${source(p)}</td><td>${steps.map(link).join(' ')}</td>
        <td><input class="price" type="number" min="0" step="0.01" data-price="${key}" value="${esc(prices[key] ?? '')}" aria-label="price paid for ${esc(p.item)}"></td>
      </tr>`;
    }).join('')}
    </table></div>`;
  $('#view-buy').innerHTML = `
  <div class="cards">
    <div class="card"><h3>Priced subtotal · ${currency()}</h3><div class="big" id="total">${orderEstimate()}</div>
      <p class="sub">Excludes ${unpriced()} unpriced lines</p></div>
    <div class="card"><h3>Purchased items</h3><div class="big">${partsDone()} <span style="color:var(--mute);font-weight:400">/ ${buyParts.length}</span></div>
      <p class="sub">${subtotal(buyParts)} estimated</p></div>
    <div class="card"><h3>Hardware lines</h3><div class="big">${hardwareDone()} <span style="color:var(--mute);font-weight:400">/ ${order.length}</span></div>
      <p class="sub">${subtotal(order)} plus unpriced items</p></div>
    <div class="card"><h3>Paid so far · ${P.country === 'US' ? 'USA' : 'UK'} entries</h3><div class="big" id="spent">${esc(symbol)}${(spent / 100).toFixed(2)}</div>
      <label class="sub">${paid.length} of ${priceable.length} lines entered · Symbol <input id="cur" value="${esc(symbol)}" size="2" maxlength="3"></label></div>
  </div>
  ${G.bom.notes.map(n => `<div class="box note">${n}</div>`).join('')}
  <div class="card" style="margin-top:12px">
    <div class="tools"><input type="search" id="bq" placeholder="Filter items or stores…" value="${esc(buyQ)}"><label><input type="checkbox" id="bh" ${buyHide ? 'checked' : ''}> hide what I already have</label></div>
    <h3>Purchased (${rows.length})</h3>
    ${partsTable(rows)}
    <h3 style="margin-top:18px">Hardware (${hw.length})</h3>
    <label>Verified spare M3 × 6 horn screws
      <select id="horn-spares">${Array.from({length:horn.qty+1},(_,n)=>`<option ${n===P.hornSpares?'selected':''}>${n}</option>`).join('')}</select>
    </label>
    <p>Buy <b id="horn-shortfall">${horn.qty-P.hornSpares}</b> more M3 × 6. Installation: 2 wrist idler (on hold), 2 Gemini. The caster, tower and UPS use seven separate K30 thread-formers, not M3 machine screws.</p>
    <p>Reserve the arm set first. <a href="#/power/review">Measure camera head size and screw projection</a> before counting spares.</p>
    ${partsTable(hw)}
    ${supplied.length ? `<details id="included-parts" open class="box ok"><summary>Included in kits (${supplied.length}) · already checked, no separate order</summary>
      ${supplied.map(p => `<label style="display:block;margin-top:8px"><input type="checkbox" data-supplied="${esc(p.code || p.id)}" checked disabled>
        ${estimate(p)} · <b>${esc(p.qty_text)} · ${p.item_html}</b> — ${p.use_html || p.notes_html}</label>`).join('')}</details>` : ''}
    ${extras.length ? `<h3 style="margin-top:18px">Optional or replacement only (${extras.length})</h3>
      <p>Unit prices below are excluded from the estimate.</p>${partsTable(extras, true)}` : ''}
  </div>`;
  $('#bq').oninput = e => { buyQ = e.target.value; renderBuy(); const i = $('#bq'); i.focus(); i.setSelectionRange(buyQ.length, buyQ.length); };
  $('#bh').onchange = e => { buyHide = e.target.checked; renderBuy(); };
  $('#horn-spares').onchange = e => {
    P.hornSpares = Number(e.target.value);
    delete P.hardware[horn.code];
    save(); renderBuy(); $('#horn-spares').focus();
  };
  $('#cur').onchange = e => { payments().symbol = e.target.value; save(); renderBuy(); };
}
function updatePurchase(e) {
  const d = e.target.dataset;
  if (d.buy) {
    P.bought[d.buy] = e.target.checked;
    save();
    if (S.mode === 'power') e.target.closest('tr').classList.toggle('done', e.target.checked);
    else renderBuy();
  }
  else if (d.hw) { P.hardware[d.hw] = e.target.checked; save(); renderBuy(); }
  else if (d.price) {
    if (!e.target.reportValidity()) return;
    const {prices} = payments();
    if (e.target.value === '') delete prices[d.price]; else prices[d.price] = e.target.valueAsNumber;
    save(); renderBuy();
  }
}
$('#view-buy').addEventListener('change', updatePurchase);
$('#view-power').addEventListener('change', updatePurchase);

// ---- steps
function renderStepList(cur) {
  $('#step-list').innerHTML = G.stages.map(st => `<h2><span>Stage ${st.n} · ${esc(st.name)}</span><span>${nDone(P.steps, st.steps)}/${st.steps.length}</span></h2>` + st.steps.map(id =>
    `<a class="item ${id === cur ? 'on' : ''} ${P.steps[id] ? 'done' : ''}" href="#/step/${id}"><input type="checkbox" data-step="${id}" ${P.steps[id] ? 'checked' : ''} aria-label="${id} done"><span class="t"><span class="num">${id.slice(2)}</span>${esc(STEPS[stepIx[id]].title)}</span></a>`).join('')).join('');
}
function partBtn(n, extra = '') {
  const m = PARTS[n];
  return `<button class="part" data-n="${esc(n)}">${m.kind === 'fastener' ? `<span class="q">${m.items}×</span>` : ''}<span>${esc(m.label)}</span><span class="k">${extra || { printed: 'printed', purchased: /lead|cable|plug/i.test(m.label) ? 'lead' : 'purchased', fastener: m.code }[m.kind]}</span></button>`;
}
function renderStep(id) {
  const s = STEPS[stepIx[id]] || STEPS[0], i = stepIx[s.id], sc = s.scene;
  S.step = s; S.sub = -1; S.subNodes = null; S.isolate = false; $('#b-isolate').classList.remove('on'); S.sel = null; S.dur = sc.dur; S.t = 0; S.playing = sc.dur > 0; S.explode = S.explodeTo = 0; S.ghostOld = false;
  P.last = s.id; save();
  const instructional = sc.mode === 'instruction';
  $('#c').hidden = instructional; $('#instruction-only').hidden = !instructional;
  $('#bar-step').hidden = instructional; $('#legend').hidden = instructional || sc.mode === 'final';
  renderStepList(s.id);
  $('#stage-title').textContent = `${s.id} · ${s.title}`;
  const hi = Object.entries(sc.nodes).filter(([, d]) => isHi(d)).map(([n]) => n);
  const byKind = k => hi.filter(n => PARTS[n].kind === k);
  const newWord = sc.preview || !hi.some(n => sc.nodes[n].s === 'new') ? 'Highlighted in the 3D view' : 'Illustrative assembly grouping — not a validated insertion path';
  const H = s.html;
  $('#step-info').innerHTML = `
    <p class="crumb">Stage ${s.stage}: ${esc(stageOf[s.stage].name)} · step ${i + 1} of ${STEPS.length}</p>
    <h2>${esc(s.title)}</h2>
    <div class="navrow"><button id="s-prev" ${i ? '' : 'disabled'} title="Previous step (←)">← Prev</button><button id="s-done" class="primary ${P.steps[s.id] ? 'done' : ''}" title="Toggle done (D)">${P.steps[s.id] ? '✓ Reviewed' : 'Mark reviewed'}</button><span class="sp"></span><button id="s-next" ${i < STEPS.length - 1 ? '' : 'disabled'} title="Next step (→)">Next →</button></div>
    ${sc.notes.map(n => `<div class="box note">${esc(n)}</div>`).join('')}
    ${['G-03', 'G-17'].includes(s.id) ? `<a href="/wrist-mount.png" target="_blank" rel="noopener"><img src="/wrist-mount.png" style="width:100%" alt="Flat IMX335-B frame with component pocket and rear slot">Enlarge the wrist mounting diagram</a>` : ''}
    ${['G-04','G-08','G-09','G-11','G-12'].includes(s.id) ? `<a href="#/power/review">Chassis dimensions, hardware and fit checks →</a>` : ''}
    ${['G-11','G-12','G-15'].includes(s.id) ? `<div class="box note"><b>Gemini 335 V2.0 only</b><p>The display uses a simplified camera. Fit was checked against all 12 solids in Orbbec’s STEP. Verify the printed seats, cable and fasteners in person.</p><a href="${study}cad/generated/orbbec-fit.json" target="_blank" rel="noopener">Fit measurements</a> · <a href="https://orbbec-debian-repos-aws.s3.amazonaws.com/product/Gemini2%26Gemini335_CAD_Files_V2.0.zip">Orbbec CAD</a></div>` : ''}
    ${s.id==='G-08' ? `<a href="${study}14-Inward-USB.jpg" target="_blank" rel="noopener"><img src="${study}14-Inward-USB.jpg" style="width:100%" alt="Pi 5 power socket on the inside edge">Inspect the USB-C orientation</a>` : ''}
    ${s.id==='G-11' ? `<a href="${study}17-Servo-seat.jpg" target="_blank" rel="noopener"><img src="${study}17-Servo-seat.jpg" style="width:100%" alt="Four snug servo walls and the separate test sample">Check the shoulder servo fit</a>` : ''}
    ${s.id==='G-11' ? `<a href="${study}02-Layout.jpg" target="_blank" rel="noopener"><img src="${study}02-Layout.jpg" style="width:100%" alt="Two slim curved seats and the full-height backplate">Inspect the holder in print orientation</a>` : ''}
    ${s.id==='G-11' ? `<a href="${study}07-Tower-anchor.jpg" target="_blank" rel="noopener"><img src="${study}07-Tower-anchor.jpg" style="width:100%" alt="Horizontal screw beside the PCB fixing">Enlarge the tower anchor detail</a>` : ''}
    ${s.id==='G-11' ? `<a href="${study}11-Low-stack.jpg" target="_blank" rel="noopener"><img src="${study}11-Low-stack.jpg" style="width:100%" alt="20 mm lower and 15 mm upper posts">Enlarge the lower stack</a>` : ''}
    ${s.id==='G-06' ? `<a href="${study}09-UPS-panels.jpg" target="_blank" rel="noopener"><img src="${study}09-UPS-panels.jpg" style="width:100%" alt="Acrylic base panels and underside countersunk screws">Enlarge the kit assembly</a>` : ''}
    ${s.id==='G-10' ? `<a href="${study}16-Socket-access.jpg" target="_blank" rel="noopener"><img src="${study}16-Socket-access.jpg" style="width:100%" alt="Open wheel feet with 5.5 mm socket access and M3 × 12 floor screws">Inspect socket access</a>` : ''}
    ${s.id==='G-10' ? `<a href="${study}08-Wheel-wall.jpg" target="_blank" rel="noopener"><img src="${study}08-Wheel-wall.jpg" style="width:100%" alt="Low perpendicular rear foot brace and lead path">Inspect the square wheel braces</a>` : ''}
    ${s.id==='G-13' ? `<a href="${study}04-Service.jpg" target="_blank" rel="noopener"><img src="${study}04-Service.jpg" style="width:100%" alt="Access to the horizontal screw with the UPS base fitted">Enlarge the UPS screw sequence</a> · <a href="${study}UPS-removal.mp4" target="_blank" rel="noopener">Watch removal</a>
      <a href="${study}03-Adapter.jpg" target="_blank" rel="noopener"><img src="${study}03-Adapter.jpg" style="width:100%" alt="UPS upright and recessed horizontal screw">Enlarge the carrier detail</a>` : ''}
    ${s.id==='G-13' ? `<a href="${study}10-Wire-guards.jpg" target="_blank" rel="noopener"><img src="${study}10-Wire-guards.jpg" style="width:100%" alt="Curved cable guards between the UPS and wheels">Enlarge the wire channels</a>` : ''}
    ${['G-05','G-14'].includes(s.id) ? `<a href="${study}13-Rear-controls.jpg" target="_blank" rel="noopener"><img src="${study}13-Rear-controls.jpg" style="width:100%" alt="Rear shell: Ø7.55 mm jack and Ø11.8 mm push-button">Rear wall dimensions</a> · <a href="#/step/G-14/ports">Holes</a> · <a href="#/step/G-14/controls">Fittings</a>` : ''}
    ${s.id==='G-14' ? `<a href="${study}15-Tower-opening.jpg" target="_blank" rel="noopener"><img src="${study}15-Tower-opening.jpg" style="width:100%" alt="Plain roof opening and the separate cable notch in the chassis tower">Inspect the tower opening</a>` : ''}
    ${s.id==='G-14' ? `<a href="${study}12-Rear-clips.jpg" target="_blank" rel="noopener"><img src="${study}12-Rear-clips.jpg" style="width:100%" alt="Shortened side and rear floor springs">Enlarge all four receivers</a> · <a href="${study}Rear-clip.mp4" target="_blank" rel="noopener">Watch the clip engage and release</a>` : ''}
    ${s.id==='G-15' ? `<a href="${study}06-Camera-house.jpg" target="_blank" rel="noopener"><img src="${study}06-Camera-house.jpg" style="width:100%" alt="Two wider bottom fingers and two concealed catches inside the rear sides">Inspect the four camera clips</a>
      <a href="${study}01-One-piece-shell.jpg" target="_blank" rel="noopener"><img src="${study}01-One-piece-shell.jpg" style="width:100%" alt="Finned Gemini surround">Enlarge the finished assembly</a> · <a href="${study}Fit-surround.mp4" target="_blank" rel="noopener">Watch the surround slide onto the holder</a>` : ''}
    ${s.id === 'G-10' ? `<div class="box warn"><b>Use KA2.5 × 12 countersunk self-tappers, measured including the head.</b> Check that each seated tip projects 5 mm before fitting the hub. Use M3 × 12 bolts and DIN 985 locknuts for the floor. Hold each nut with a 5.5 mm socket from above, nylon collar up. Tips should be flush. Check that full threads engage the nylon collar.</div>
      <a href="/wheel-mount.png" target="_blank" rel="noopener"><img src="/wheel-mount.png" style="width:100%" alt="Two printed stops flank the stationary hub flats without touching the rotor">Enlarge the wheel mounting diagram</a>` : ''}
    ${s.substeps.length ? `<h3>Sub-steps <span style="font-weight:400;color:var(--mute)">· shown one at a time in 3D · keys [ and ]</span></h3>
      <div class="navrow subnav"><button id="u-prev" title="Previous sub-step ([)">← Sub-step</button><button id="u-all" title="Whole step">Whole step</button><button id="u-next" title="Next sub-step (])">Sub-step →</button></div>
      <ol class="subs">${s.substeps.map((u, k) => `<li data-sub="${k}"><button class="subt" data-sub="${k}">${esc(u.title)}</button><div class="subd">${u.html}</div></li>`).join('')}</ol>` : ''}
    <h3>Do</h3><ol>${s.do.map(d => `<li>${d}</li>`).join('')}</ol>
    ${H.Cautions ? `<div class="box warn"><b class="h">Caution</b>${H.Cautions}</div>` : ''}
    <div class="box ok"><b class="h">Check</b>${H.Check}</div>
    <h3>${newWord}</h3><div class="parts">${[...byKind('printed'), ...byKind('purchased'), ...byKind('fastener')].map(n => partBtn(n)).join('')}</div>
    <h3>Printed parts</h3><p>${H['Printed parts'] || 'none'}</p>
    <h3>Purchased parts</h3>${s.purchased_cards.map(p => `<div class="box note"><b>${p.item_html}</b><p>${p.notes_html}</p><p>${stepSource(p.id)}</p><small>${esc(p.qty_text)} · ${p.nodes.length ? 'drawn in 3D' : 'not drawn'}</small></div>`).join('') || '<p>None referenced by this step.</p>'}
    <h3>Fasteners (totals for the whole build)</h3>${s.fasteners.length ? `<table class="mini">${s.fasteners.map(f => `<tr><td><code>${f.code}</code></td><td><b>${f.qty ?? ''}${f.qty ? ' ×' : ''}</b></td><td>${esc(f.item)}${f.note ? `<br><span style="color:var(--mute)">${esc(f.note)}</span>` : ''}<br>${stepSource(f.code)}</td></tr>`).join('')}</table>` : `<p>${H.Fasteners || 'none'}</p>`}
    ${s.fasteners.length && /own|supplied/.test(H.Fasteners) && !s.fasteners.some(f => f.qty) ? '' : ''}
    <h3>Tools</h3><p>${H.Tools || 'none'}</p>
    ${s.open_items.length ? `<h3>Open items that touch this step</h3>${s.open_items.map(o => { const it = G.open_items.find(x => x.id === o); return it ? `<details><summary><b>${o}</b> · ${esc(it.severity)}</summary><p>${it.html}</p><p><i>${it.action_html}</i></p></details>` : ''; }).join('')}` : ''}
    <p style="color:var(--mute);font-size:12px;margin-top:14px">Source: <a href="#/power/${G.articles.find(a => a.file === s.source.file).id}">${esc(s.source.file)}</a> · ${esc(s.source.heading)}. Deep link: <code>#/step/${s.id}</code></p>`;
  $('#s-prev').onclick = () => go('#/step/' + STEPS[i - 1].id); $('#s-next').onclick = () => go('#/step/' + STEPS[i + 1].id);
  $('#s-done').onclick = () => toggleStep(s.id);
  if (s.substeps.length) {
    $('#u-prev').onclick = () => selectSub(S.sub <= 0 ? -1 : S.sub - 1);
    $('#u-next').onclick = () => selectSub(Math.min(s.substeps.length - 1, S.sub + 1));
    $('#u-all').onclick = () => selectSub(-1);
  }
  $('#subcap').hidden = true;
  $('#step-info').scrollTop = 0;
  $('#step-list .on')?.scrollIntoView({ block: 'nearest' });
  $('#ident').hidden = true;
  paint(); place(); size(); stepView(); syncBar();
}
function selectSub(k) {
  const s = S.step; if (!s.substeps.length) return;
  S.sub = k; S.sel = null; $('#ident').hidden = true;
  if (k >= 0) {
    const u = s.substeps[k], nodes = {};
    // context: the step's printed parts, ghosted; other purchased parts and leads are hidden
    if (!u.hide_context) for (const n of Object.keys(s.scene.nodes)) if (PARTS[n].kind !== 'purchased') nodes[n] = { s: 'ghost' };
    for (const n of u.nodes) nodes[n] = { s: !u.focus || n===u.focus ? 'focus' : 'old' };
    if (u.at != null) Object.assign(nodes[u.focus], s.scene.nodes[u.focus], { s: 'focus', at: u.at, detail_box: u.detail_box });
    S.subNodes = nodes; S.playing = false; S.t = S.dur; S.explode = S.explodeTo = 0;
    $('#subcap').innerHTML = `<b>${s.id.slice(2)}.${k + 1} · ${esc(u.title)}</b><span>${u.html}</span>`;
  }
  $('#subcap').hidden = k < 0; $('#legend').hidden = k >= 0 || s.scene.mode === 'final';
  for (const li of document.querySelectorAll('#step-info .subs li')) li.classList.toggle('on', +li.dataset.sub === k);
  document.querySelector('#step-info .subs li.on')?.scrollIntoView({ block: 'nearest' });
  paint(); place(); stepView(); syncBar();
}
function toggleStep(id) { P.steps[id] = !P.steps[id]; save(); renderStepList(S.step.id); const b = $('#s-done'); b.classList.toggle('done', !!P.steps[id]); b.textContent = P.steps[id] ? '✓ Reviewed' : 'Mark reviewed'; }
$('#step-info').addEventListener('click', e => {
  const t = e.target.closest('.subt'); if (t) { selectSub(+t.dataset.sub === S.sub ? -1 : +t.dataset.sub); return; }
  const b = e.target.closest('.part'); if (b) identify(b.dataset.n, S.sel !== b.dataset.n); });
$('#step-list').addEventListener('click', e => { const d = e.target.dataset; if (d.step) { e.stopPropagation(); P.steps[d.step] = e.target.checked; save(); renderStepList(S.step?.id); if (S.step?.id === d.step) { const b = $('#s-done'); b.classList.toggle('done', e.target.checked); b.textContent = e.target.checked ? '✓ Reviewed' : 'Mark reviewed'; } } });
$('#print-list').addEventListener('click', e => { const d = e.target.dataset; if (d.print) { e.stopPropagation(); P.printed[d.print] = e.target.checked; save(); renderPrint(curPrint); } });

// ---- stage controls
$('#b-isolate').onclick = () => { S.isolate = !S.isolate; $('#b-isolate').classList.toggle('on', S.isolate); paint(); };
$('#b-replay').onclick = replay;
$('#b-play').onclick = () => { if (!S.dur) return; if (S.t >= S.dur) S.t = 0; S.playing = !S.playing; syncBar(); };
$('#scrub').oninput = e => { S.playing = false; seek(+e.target.value * S.dur); syncBar(); };
$('#b-explode').onclick = () => { S.explodeTo = S.explodeTo ? 0 : 1; syncBar(); };
$('#b-ghost').onclick = () => { S.ghostOld = !S.ghostOld; paint(); place(); syncBar(); };
$('#b-view').onclick = () => stepView();
for (const b of document.querySelectorAll('[data-pv]')) b.onclick = () => printView(b.dataset.pv);

// ================================================================ routing + keys
function go(h) { if (location.hash === h) route(); else location.hash = h; }
function route() {
  const [, a, b, view] = location.hash.replace(/^#/, '').split('/');
  if (a === 'print') { show('print'); renderPrint(b ? decodeURIComponent(b) : curPrint || PRINTS[0].id); printView('iso'); }
  else if (a === 'buy') { show('buy'); renderBuy(); }
  else if (a === 'power') { show('power'); renderPower(b); }
  else if (a === 'step') {
    show('step');
    renderStep(b && b in stepIx ? b : (P.last in stepIx ? P.last : STEPS[0].id));
    if (b === 'G-15' && view === 'clips') selectSub(0);
    if (b === 'G-14' && view === 'tower') selectSub(0);
    if (b === 'G-14' && view === 'rear-clips') selectSub(1);
    if (b === 'G-14' && view === 'side-clips') selectSub(2);
    if (b === 'G-14' && view === 'ports') selectSub(3);
    if (b === 'G-14' && view === 'controls') selectSub(4);
    if (b === 'G-18' && view === 'shell-off') selectSub(0);
    if (b === 'G-18' && view === 'battery-side') selectSub(1);
    if (b === 'G-18' && view === 'backplate') selectSub(2);
    if (b === 'G-11' && view === 'seat') selectSub(0);
    if (b === 'G-11' && view === 'holder') selectSub(2);
    if (b === 'G-11' && view === 'tower-anchor') selectSub(3);
    if (b === 'G-11' && view === 'stack') selectSub(1);
    if (b === 'G-08' && view === 'usb-c') selectSub(2);
    if (b === 'G-13' && ['anchor','hook','rear-anchors'].includes(view)) selectSub(1);
    if (b === 'G-13' && view === 'posts') selectSub(2);
    if (b === 'G-13' && view === 'wire-guards') selectSub(3);
    if (b === 'G-13' && view === 'cover') selectSub(4);
    if (b === 'G-06' && view === 'countersinks') selectSub(1);
    if (b === 'G-10' && view === 'socket') selectSub(1);
    if (b === 'G-10' && view === 'wall') selectSub(6);
  }
  else { show('home'); renderHome(); }
  if (a !== 'step' && a !== 'print') scrollTo(0, 0);
}
addEventListener('hashchange', route);
addEventListener('keydown', e => {
  if (e.target.matches('input:not([type=checkbox]):not([type=range]),textarea,select') || e.metaKey || e.ctrlKey || e.altKey) return;
  const k = e.key;
  if (S.mode === 'step') {
    const i = stepIx[S.step.id];
    if (k === 'ArrowRight' && i < STEPS.length - 1) go('#/step/' + STEPS[i + 1].id);
    else if (k === 'ArrowLeft' && i > 0) go('#/step/' + STEPS[i - 1].id);
    else if (k === 'r' || k === 'R') replay();
    else if (k === 'e' || k === 'E') $('#b-explode').click();
    else if (k === 'g' || k === 'G') $('#b-ghost').click();
    else if (k === 'v' || k === 'V') stepView();
    else if (k === 'd' || k === 'D') toggleStep(S.step.id);
    else if (k === ']' && S.step.substeps.length) selectSub(Math.min(S.step.substeps.length - 1, S.sub + 1));
    else if (k === '[' && S.step.substeps.length) selectSub(S.sub <= 0 ? -1 : S.sub - 1);
    else if (k === ' ') $('#b-play').click();
    else if (k === 'Escape' && S.sel) identify(S.sel);
    else return;
    e.preventDefault();
  } else if (S.mode === 'print') {
    const i = PRINTS.findIndex(p => p.id === curPrint);
    if (k === 'ArrowRight' && i < PRINTS.length - 1) go('#/print/' + PRINTS[i + 1].id);
    else if (k === 'ArrowLeft' && i > 0) go('#/print/' + PRINTS[i - 1].id);
    else if (k === 'd' || k === 'D') $('#p-done').click();
    else return;
    e.preventDefault();
  }
});

// ================================================================ loop
function size() {
  const w = canvas.clientWidth, h = canvas.clientHeight; if (!w || !h) return;
  renderer.setSize(w, h, false); camera.aspect = w / h; camera.updateProjectionMatrix(); S.dirty = true;
}
new ResizeObserver(() => { size(); if (S.mode === 'step' && S.step) stepView(); }).observe(canvas);
controls.addEventListener('change', () => { S.dirty = true; });
let last = performance.now();
renderer.setAnimationLoop(now => {
  const dt = Math.min(.1, (now - last) / 1000); last = now;
  if (stage.hidden) return;
  if (S.mode === 'step') {
    if (S.playing) { S.t += dt; if (S.t >= S.dur) { S.t = S.dur; S.playing = false; syncBar(); } $('#scrub').value = S.dur ? S.t / S.dur : 1; place(); }
    if (S.explode !== S.explodeTo) { S.explode += Math.sign(S.explodeTo - S.explode) * Math.min(Math.abs(S.explodeTo - S.explode), dt * 2.2); place(); }
  }
  controls.update();
  if (S.dirty) { renderer.render(scene, camera); S.dirty = false; }
});

// ================================================================ test hooks (used by guide/test_guide.py)
const idTarget = new THREE.WebGLRenderTarget(4, 4);
Object.assign(window.__guide, {
  steps: STEPS.map(s => s.id), prints: PRINTS.map(p => p.id),
  geometryBounds: () => Object.fromEntries(Object.entries(NODES).map(([id,n]) => { n.mesh.geometry.computeBoundingBox(); const b=n.mesh.geometry.boundingBox; return [id, [b.min.toArray(), b.max.toArray()]]; })),
  visible: () => Object.entries(NODES).filter(([,n]) => n.mesh.visible).map(([id]) => id),
  state: () => ({ sub: S.sub, mode: S.mode, sceneMode: S.step?.scene.mode, isolate: S.isolate, step: S.step?.id, t: S.t, dur: S.dur, playing: S.playing, explode: S.explode, sel: S.sel, print: curPrint }),
  seek: f => { S.playing = false; seek(f * S.dur); syncBar(); },
  setExplode: x => { S.explode = S.explodeTo = x; place(); syncBar(); },
  identify: id => identify(id, true),
  sub: k => selectSub(k),
  substeps: () => S.step ? S.step.substeps.length : 0,
  /** renders one frame and measures it: share of non-background pixels, pixels owned by each highlighted node (id pass, ghosts do not occlude), and how much of the highlighted boxes is inside the frame */
  probe() {
    size(); controls.update();
    const w = canvas.width, h = canvas.height, gl = renderer.getContext();
    renderer.render(scene, camera);
    const px = new Uint8Array(w * h * 4); gl.readPixels(0, 0, w, h, gl.RGBA, gl.UNSIGNED_BYTE, px);
    const bg = [px[0], px[1], px[2]]; let non = 0;
    for (let i = 0; i < px.length; i += 4) if (Math.abs(px[i] - bg[0]) + Math.abs(px[i + 1] - bg[1]) + Math.abs(px[i + 2] - bg[2]) > 24) non++;
    const out = { w, h, nonBackground: non / (w * h), hi: {}, hiPixels: 0, inFrame: 1 };
    if (S.mode === 'print' && printMesh) {
      const saved = printGroup.children.map(m => [m, m.visible]);
      const bg = scene.background, gv = ground.visible, material = printMesh.material;
      printGroup.children.forEach(m => { m.visible = m === printMesh; });
      ground.visible = false; scene.background = new THREE.Color(0);
      printMesh.material = new THREE.MeshBasicMaterial({color: 0xffffff, side: THREE.DoubleSide});
      idTarget.setSize(w, h); renderer.setRenderTarget(idTarget); renderer.render(scene, camera);
      const pp = new Uint8Array(w*h*4); renderer.readRenderTargetPixels(idTarget, 0, 0, w, h, pp);
      renderer.setRenderTarget(null);
      out.printPixels = 0;
      for (let i=0; i<pp.length; i+=4) if (pp[i] > 128) out.printPixels++;
      printMesh.material.dispose(); printMesh.material = material;
      for (const [m, visible] of saved) m.visible = visible;
      scene.background = bg; ground.visible = gv;
    }
    if (S.mode !== 'step') return out;
    if (S.step.scene.mode === 'instruction') return {...out, instructional: true};
    const sc = curNodes(), ids = Object.keys(sc), saved = [];
    const prevBg = scene.background, gv = ground.visible; scene.background = new THREE.Color(0); ground.visible = false;
    ids.forEach((id, k) => {
      const m = NODES[id].mesh; saved.push([m, m.material, m.visible]);
      m.visible = !isGhost(id, sc[id]) || S.sel === id;
      m.material = new THREE.MeshBasicMaterial({ color: new THREE.Color().setRGB(((k + 1) & 15) / 15, (((k + 1) >> 4) & 15) / 15, 1, THREE.LinearSRGBColorSpace), side: THREE.DoubleSide });
    });
    idTarget.setSize(w, h);
    const tm = renderer.toneMapping; renderer.toneMapping = THREE.NoToneMapping;
    renderer.setRenderTarget(idTarget); renderer.render(scene, camera);
    const ip = new Uint8Array(w * h * 4); renderer.readRenderTargetPixels(idTarget, 0, 0, w, h, ip);
    renderer.setRenderTarget(null); renderer.toneMapping = tm;
    for (const [m, mat, v] of saved) { m.material.dispose(); m.material = mat; m.visible = v; }
    scene.background = prevBg; ground.visible = gv;
    const cnt = {};
    for (let i = 0; i < ip.length; i += 4) { if (ip[i + 2] < 128) continue; const k = Math.round(ip[i] / 17) + (Math.round(ip[i + 1] / 17) << 4); cnt[k] = (cnt[k] || 0) + 1; }
    let inside = 0, tot = 0;
    ids.forEach((id, k) => {
      if (!isHi(sc[id])) return;
      out.hi[id] = cnt[k + 1] || 0; out.hiPixels += out.hi[id];
      const bb = sc[id].detail_box ?? NODES[id].meta.bb, mesh = NODES[id].mesh;
      for (const cx of [0, 1]) for (const cy of [0, 1]) for (const cz of [0, 1]) {
        const p = r2t([bb[cx][0], bb[cy][1], bb[cz][2]]).applyMatrix4(mesh.matrixWorld).project(camera);
        tot++; if (Math.abs(p.x) <= 1 && Math.abs(p.y) <= 1 && p.z > -1 && p.z < 1) inside++;
      }
    });
    out.inFrame = tot ? inside / tot : 0;
    S.dirty = true;
    return out;
  },
});

counts(); boot.hidden = true; route();
window.__guide.ready = true;
