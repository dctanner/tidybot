import * as T from './three.module.min.js';
import { OrbitControls } from './OrbitControls.js';
import { $ } from './icons.js';
const vec = (a) => new T.Vector3(...a),
  rot = (a) => new T.Quaternion(a[1], a[2], a[3], a[0]);
const palette = ['#f27679', '#79dc9a', '#73aefa'];
function primitive(g, description, buffer) {
  const [x, y, z] = g.size;
  if (g.type === 7) {
    const [offset, n, f] = description.meshes[g.mesh],
      geo = new T.BufferGeometry();
    geo.setAttribute('position', new T.BufferAttribute(new Float32Array(buffer, offset, n * 3), 3));
    geo.setIndex(new T.BufferAttribute(new Uint32Array(buffer, offset + n * 12, f * 3), 1));
    geo.computeVertexNormals();
    return geo;
  }
  if (g.type === 2 || g.type === 4)
    return new T.SphereGeometry(1, 32, 20).scale(x, g.type === 4 ? y : x, g.type === 4 ? z : x);
  if (g.type === 3) return new T.CapsuleGeometry(x, y * 2, 10, 24).rotateX(Math.PI / 2);
  if (g.type === 5) return new T.CylinderGeometry(x, x, y * 2, 48).rotateX(Math.PI / 2);
  return new T.BoxGeometry(x * 2, y * 2, z * 2);
}
function material(g) {
  let color = new T.Color().setRGB(...g.color.slice(0, 3), T.SRGBColorSpace);
  if (['part24', 'part25', 'left', 'right', 'caster', 'anti_tip', 'battery_hatch'].includes(g.name))
    color.set('#303844');
  else if (g.name === 'block') color.set('#ff6a0b');
  else if (g.name.startsWith('tray')) color.set('#26c39d');
  else if (g.name === 'zone') color.set('#307665');
  else if (g.name.startsWith('tag_')) color.set(g.name === 'tag_board' ? '#fbfcf8' : '#11191c');
  else if (g.group === 1 && g.color[0] > 0.6) color.set('#e5e9ef');
  const collision = g.group === 3;
  return new T.MeshStandardMaterial({
    color: collision ? 0x2df2b2 : color,
    metalness: 0.09,
    roughness: 0.6,
    flatShading: g.type === 7,
    side: T.DoubleSide,
    wireframe: collision,
    transparent: collision || g.name === 'zone',
    opacity: collision ? 0.25 : g.name === 'zone' ? 0.48 : 1,
  });
}
export class Viewer {
  constructor(node) {
    this.node = node;
    this.scene = new T.Scene();
    this.scene.background = new T.Color('#1a222c');
    this.scene.fog = new T.FogExp2('#1a222c', 0.42);
    this.camera = new T.PerspectiveCamera(32, 1, 0.002, 6);
    this.camera.up.set(0, 0, 1);
    this.camera.position.set(0.45, -0.71, 0.47);
    this.renderer = new T.WebGLRenderer({
      antialias: true,
      alpha: false,
      powerPreference: 'low-power',
    });
    const r = this.renderer;
    r.setPixelRatio(Math.min(2, devicePixelRatio));
    r.shadowMap.enabled = true;
    r.shadowMap.type = T.PCFSoftShadowMap;
    node.replaceChildren(r.domElement);
    this.controls = new OrbitControls(this.camera, r.domElement);
    this.controls.minDistance = 0.1;
    this.controls.maxDistance = 2;
    this.controls.maxPolarAngle = Math.PI / 2 - 0.03;
    this.controls.target.set(0.12, 0, 0.12);
    this.controls.zoomSpeed = 0.8;
    this.controls.addEventListener('change', () => this.invalidate());
    this.scene.add(new T.HemisphereLight(0xf6fcff, 0x989eab, 1.85));
    const key = new T.DirectionalLight(0xfff5e9, 2.7);
    key.position.set(0.46, -0.48, 0.92);
    key.castShadow = true;
    key.shadow.mapSize.set(2048, 2048);
    Object.assign(key.shadow.camera, {
      left: -0.66,
      right: 0.66,
      top: 0.65,
      bottom: -0.65,
      near: 0.04,
      far: 3,
    });
    key.shadow.bias = -0.000075;
    key.shadow.normalBias = 0.00075;
    this.scene.add(key);
    const rim = new T.DirectionalLight(0xb7daff, 1.25);
    rim.position.set(-0.4, 0.4, 0.28);
    this.scene.add(rim);
    const floor = new T.Mesh(
      new T.PlaneGeometry(7, 7),
      new T.MeshStandardMaterial({ color: 0x202732, roughness: 1, metalness: 0.15 }),
    );
    floor.position.z = -0.00045;
    floor.receiveShadow = true;
    this.scene.add(floor);
    this.grid = new T.GridHelper(5, 100, 0x708593, 0x465566);
    this.grid.rotation.x = Math.PI / 2;
    this.grid.material.transparent = true;
    this.grid.material.opacity = 0.5;
    this.grid.position.z = -0.00027;
    this.scene.add(this.grid);
    this.root = new T.Group();
    this.scene.add(this.root);
    this.wire = false;
    this.resize = new ResizeObserver(() => {
      let w = node.clientWidth,
        h = node.clientHeight;
      if (!w || !h) return;
      const refit = Math.abs(this.camera.aspect - w / h) > 0.24;
      this.camera.aspect = w / h;
      this.camera.updateProjectionMatrix();
      r.setSize(w, h);
      if (this.links && refit) this.reset($('viewmode').value);
      this.invalidate();
    });
    this.resize.observe(node);
    this.axes = document.createElement('canvas');
    this.axes.width = 140;
    this.axes.height = 140;
    $('orientation').replaceChildren(this.axes);
    this.controls.update();
    this.invalidate();
  }
  invalidate() {
    if (this.dirty) return;
    this.dirty = true;
    requestAnimationFrame(() => {
      this.dirty = false;
      if (!this.node.offsetWidth) return;
      this.renderer.render(this.scene, this.camera);
      this.gizmo();
    });
  }
  gizmo() {
    const ctx = this.axes.getContext('2d'),
      q = this.camera.quaternion.clone().invert();
    ctx.clearRect(0, 0, 140, 140);
    ctx.font = 'bold 19px Arial';
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    ctx.lineWidth = 3;
    ['X', 'Y', 'Z'].forEach((label, i) => {
      const v = new T.Vector3().setComponent(i, 1).applyQuaternion(q);
      const x = 65 + v.x * 49,
        y = 72 - v.y * 49;
      ctx.strokeStyle = ctx.fillStyle = palette[i];
      ctx.beginPath();
      ctx.moveTo(65, 72);
      ctx.lineTo(x, y);
      ctx.stroke();
      ctx.fillText(label, 65 + v.x * 62, 72 - v.y * 62);
    });
  }
  reset(view = 'perspective') {
    const target = this.fixed ? [0.103, 0, 0.122] : [0.142, 0, 0.115];
    this.controls.target.set(...target);
    const dir = {
      perspective: [0.39, -0.93, 0.46],
      front: [1, 0, 0.12],
      side: [0, -1, 0.07],
      top: [0, -0.001, 1],
    }[view];
    const distance =
      (this.fixed ? 0.69 : 0.755) * Math.max(1, 1.4 / Math.max(0.25, this.camera.aspect));
    this.camera.position.copy(this.controls.target).addScaledVector(vec(dir).normalize(), distance);
    this.controls.update();
    this.invalidate();
  }
  setScene(desc, buffer) {
    this.root.traverse((obj) => {
      if (obj.isMesh) {
        obj.geometry.dispose();
        obj.material.dispose();
      }
    });
    this.root.clear();
    this.desc = desc;
    this.fixed = !desc.bodies.some((b) => b.name === 'left');
    this.groups = desc.bodies.map(() => new T.Group());
    this.links = desc.bodies.map((b, i) => {
      const o = this.groups[i];
      (i ? this.groups[b.parent] : this.root).add(o);
      return {
        o,
        b,
        pos: vec(b.pos),
        rot: rot(b.rot),
        axis: b.axis && vec(b.axis),
        pivot: b.pivot && vec(b.pivot),
      };
    });
    this.contacts = [];
    for (const g of desc.geoms) {
      const obj = new T.Mesh(primitive(g, desc, buffer), material(g));
      obj.name = g.name;
      obj.position.fromArray(g.pos);
      obj.quaternion.copy(rot(g.rot));
      obj.castShadow = g.group !== 3;
      obj.receiveShadow = !g.name.startsWith('tag_');
      if (g.group === 3) {
        this.contacts.push(obj);
        obj.visible = this.wire;
      }
      this.groups[g.body].add(obj);
    }
    this.update([], []);
    this.reset($('viewmode').value);
  }
  update(qpos, q, verified = true) {
    if (!this.links) return;
    for (const { o, b, pos, rot, axis, pivot } of this.links) {
      o.position.copy(pos);
      o.quaternion.copy(rot);
      o.visible = verified || b.name !== 'item';
      if (b.address === undefined) continue;
      const j = b.address;
      if (!b.joint) {
        if (qpos?.length >= j + 7) {
          o.position.fromArray(qpos, j);
          o.quaternion.set(qpos[j + 4], qpos[j + 5], qpos[j + 6], qpos[j + 3]).normalize();
        }
        continue;
      }
      if (b.rack_m_per_rad !== undefined) {
        const travel = qpos?.[j] ?? (q?.[4] ?? 0) * b.rack_m_per_rad;
        o.position.addScaledVector(axis.clone().applyQuaternion(rot), travel);
        continue;
      }
      const a = qpos?.[j] ?? q?.[j - (this.fixed ? 0 : 7)] ?? 0;
      o.quaternion.multiply(new T.Quaternion().setFromAxisAngle(axis, a));
      if (pivot.lengthSq() > 0)
        o.position
          .add(pivot.clone().applyQuaternion(rot))
          .sub(pivot.clone().applyQuaternion(o.quaternion));
    }
    this.invalidate();
  }
  toggle(kind) {
    if (kind === 'grid') {
      this.grid.visible = !this.grid.visible;
      this.invalidate();
      return this.grid.visible;
    }
    this.wire = !this.wire;
    for (const obj of this.contacts) obj.visible = this.wire;
    this.invalidate();
    return this.wire;
  }
}
