// ด่าน: วางโมเดล แผนที่การชน ของที่พังได้
import { THREE, V, clamp, flat, COLOR } from './util.js';
import { geometry } from './assets.js';
import { envMaterial } from './render.js';

class Area {
  constructor(name, data, grid) {
    Object.assign(this, { name, marks: data.marks, items: data.items, cell: data.cell, hx: data.half[0], hz: data.half[1], grid });
    this.group = new THREE.Group(); this.group.visible = false; this.props = [];
  }
  at(ch, x, z) { const g = this.grid, i = clamp(x, 0, g.w - 1), j = clamp(z, 0, g.h - 1); return g.data[(j * g.w + i) * 4 + ch]; }

  /** ระยะถึงกำแพงใกล้สุด (ลบ = อยู่ในกำแพง) */
  dist(x, z) {
    const u = (x + this.hx) / this.cell - .5, v = (z + this.hz) / this.cell - .5, i = Math.floor(u), j = Math.floor(v), a = u - i, b = v - j;
    const s = (this.at(0, i, j) * (1 - a) + this.at(0, i + 1, j) * a) * (1 - b) + (this.at(0, i, j + 1) * (1 - a) + this.at(0, i + 1, j + 1) * a) * b;
    return s / 255 * 8 - 2;
  }
  normal(x, z, out) {
    const e = this.cell;
    out.set(this.dist(x + e, z) - this.dist(x - e, z), 0, this.dist(x, z + e) - this.dist(x, z - e));
    return out.lengthSq() > 1e-8 ? out.normalize() : out.set(0, 0, 0);
  }
  floor(x, z) { return this.at(1, Math.floor((x + this.hx) / this.cell), Math.floor((z + this.hz) / this.cell)) / 255 * .5; }
  top(x, z) { return this.at(2, Math.floor((x + this.hx) / this.cell), Math.floor((z + this.hz) / this.cell)) / 255 * 30; }
}

const _n = V(), _m = new THREE.Matrix4(), _q = new THREE.Quaternion(), _up = V(0, 1, 0);

export class World {
  constructor(view, assets) {
    this.view = view; this.areas = {};
    this.material = envMaterial(view.skyUniforms);
    this.meta = assets.env.meta.meshes; this.geo = {};
    for (const [n, d] of Object.entries(this.meta)) {
      const g = geometry(assets.env, d);
      g.boundingBox = new THREE.Box3(V(...d.box[0]), V(...d.box[1])); g.boundingSphere = g.boundingBox.getBoundingSphere(new THREE.Sphere());
      this.geo[n] = g;
    }
    for (const [name, data] of Object.entries(assets.level)) {
      const a = this.areas[name] = new Area(name, data, assets.grids[name]);
      this.buildStatic(a); view.scene.add(a.group);
    }
    this.area = null;
  }
  buildStatic(a) {
    const groups = {};
    for (const it of a.items) if (!it.hp) (groups[it.m] ??= []).push(it);
    for (const [name, list] of Object.entries(groups)) {
      // แบ่งเป็นก้อนตามพื้นที่ ให้ส่วนนอกกล้องถูกข้ามได้
      const cells = {};
      for (const it of list) (cells[list.length > 6 ? `${Math.sign(it.p[0])},${Math.sign(it.p[2])}` : '0'] ??= []).push(it);
      for (const part of Object.values(cells)) {
        const mesh = new THREE.InstancedMesh(this.geo[name], this.material, part.length);
        part.forEach((it, i) => mesh.setMatrixAt(i, _m.compose(V(...it.p), _q.setFromAxisAngle(_up, it.r), V(...it.s))));
        mesh.computeBoundingSphere();
        const ground = /Ground|Tile|Floor|Skyline/.test(name);
        mesh.castShadow = !ground; mesh.receiveShadow = name !== 'SM_Skyline';
        a.group.add(mesh);
      }
    }
  }

  enter(name) {
    for (const a of Object.values(this.areas)) a.group.visible = a.name === name;
    this.area = this.areas[name];
    this.restore();
    return this.area;
  }

  /** ตั้งของที่พังได้กลับที่เดิม */
  restore() {
    const a = this.area;
    for (const p of a.props) a.group.remove(p.mesh);
    a.props = a.items.filter((i) => i.hp).map((i) => new Prop(this, i));
    for (const p of a.props) a.group.add(p.mesh);
  }

  mark(name) { const m = this.area.marks[name]; return { pos: V(m[0], 0, m[1]), yaw: m[2] }; }

  floorAt(pos) {
    let y = this.area.floor(pos.x, pos.z);
    for (const p of this.area.props) if (p.alive && pos.y > p.height - .25 && p.inside(pos.x, pos.z, .12)) y = Math.max(y, p.height);
    return y;
  }

  /** ดันวงกลมรัศมี r ออกจากกำแพงและของ */
  resolve(pos, r, bounds = true) {
    const a = this.area;
    let hit = false;
    for (let i = 0; i < 3; i++) {
      const d = a.dist(pos.x, pos.z);
      if (d >= r) break;
      a.normal(pos.x, pos.z, _n);
      if (!_n.lengthSq()) break;
      pos.x += _n.x * (r - d); pos.z += _n.z * (r - d); hit = true;
    }
    for (const p of a.props) if (p.alive && pos.y < p.height - .25 && p.push(pos, r)) hit = true;
    if (bounds) {
      if (a.name === 'stadium') { const l = Math.hypot(pos.x, pos.z); if (l > 24.3) { pos.x *= 24.3 / l; pos.z *= 24.3 / l; hit = true; } }
      else if (a.name === 'town') { pos.x = clamp(pos.x, -63, 63); pos.z = clamp(pos.z, -63, 63); }
      else { pos.x = clamp(pos.x, -58.5, 58.5); pos.z = clamp(pos.z, -36, 50); }
    }
    return hit;
  }

  /** ยิงเส้นจากจุดไปอีกจุด คืนสัดส่วนที่ไปได้ (1 = ไม่ติด) props = ชนของตั้งพื้นด้วย (ใช้กับกล้อง) */
  ray(from, to, r = .15, props = false) {
    const dx = to.x - from.x, dy = to.y - from.y, dz = to.z - from.z, L = Math.hypot(dx, dy, dz);
    if (L < .01) return 1;
    const near = props ? this.area.props.filter((p) => p.alive && p.height > .9 && p.distTo(from.x, from.z) < L + r && !p.inside(from.x, from.z, r)) : [];
    for (let s = 0; s < L;) {
      const k = s / L, x = from.x + dx * k, y = from.y + dy * k, z = from.z + dz * k, w = this.area.dist(x, z) - r;
      let d = w;
      for (const p of near) { if (y > p.height + r) continue; const e = p.distTo(x, z) - r; if (e < 0) return k; d = Math.min(d, e); }
      if (w < 0 && y < this.area.top(x, z) + r) return k;
      s += Math.max(.12, d);
    }
    return 1;
  }
}

/** ของที่พังได้: รถ ตู้น้ำ เสาไฟ ฯลฯ พังแล้วคิดเงิน */
export class Prop {
  constructor(world, it) {
    const meta = world.meta[it.m];
    this.isProp = true; this.team = 'none'; this.world = world; this.hp = it.hp; this.cost = it.cost; this.alive = true;
    this.mesh = new THREE.Mesh(world.geo[it.m], world.material);
    this.mesh.castShadow = this.mesh.receiveShadow = true;
    this.mesh.position.set(...it.p); this.mesh.rotation.y = it.r; this.mesh.scale.set(...it.s);
    this.home = this.mesh.position.clone(); this.homeQ = this.mesh.quaternion.clone();
    const [cx, cz, hx, hz] = meta.solid ?? [0, 0, .3, .3];
    this.cos = Math.cos(it.r); this.sin = Math.sin(it.r);
    this.x = this.home.x + (cx * this.cos + cz * this.sin) * it.s[0]; this.z = this.home.z + (-cx * this.sin + cz * this.cos) * it.s[2];
    this.hx = hx * it.s[0]; this.hz = hz * it.s[2]; this.height = meta.box[1][1] * it.s[1];
    this.size = clamp(Math.max(meta.box[1][0] - meta.box[0][0], this.height, meta.box[1][2] - meta.box[0][2]) / 3.2, .25, 1.3);
    this.pos = V(this.x, 0, this.z); this.shake = 0; this.age = -1;
  }
  aim(out = V()) { return out.set(this.x, Math.min(1.2, this.height * .5), this.z); }
  local(x, z) { const a = x - this.x, b = z - this.z; return [a * this.cos - b * this.sin, a * this.sin + b * this.cos]; }
  inside(x, z, m = 0) { const [a, b] = this.local(x, z); return Math.abs(a) < this.hx + m && Math.abs(b) < this.hz + m; }
  distTo(x, z) { const [a, b] = this.local(x, z); return Math.hypot(Math.max(0, Math.abs(a) - this.hx), Math.max(0, Math.abs(b) - this.hz)); }
  targetable() { return this.alive; }
  sweep(p, q, r) {
    for (let i = 0; i <= 4; i++) { const k = i / 4; if (p.y + (q.y - p.y) * k < this.height + r && this.distTo(p.x + (q.x - p.x) * k, p.z + (q.z - p.z) * k) < r) return true; }
    return false;
  }
  push(pos, r) {
    const [a, b] = this.local(pos.x, pos.z), ax = Math.abs(a) - this.hx, bz = Math.abs(b) - this.hz;
    if (ax >= r || bz >= r) return false;
    let da = 0, db = 0;
    if (ax > 0 && bz > 0) { const l = Math.hypot(ax, bz); if (l >= r) return false; da = Math.sign(a) * ax / l * (r - l); db = Math.sign(b) * bz / l * (r - l); }
    else if (ax > bz) da = Math.sign(a || 1) * (r - ax); else db = Math.sign(b || 1) * (r - bz);
    pos.x += da * this.cos + db * this.sin; pos.z += -da * this.sin + db * this.cos;
    return true;
  }
  receive(hit) {
    if (!this.alive) return false;
    this.hp -= hit.damage; this.shake = 1; this.dir = flat(hit.push ?? V());
    if (this.hp <= 0) this.break(hit);
    return true;
  }
  break(hit) {
    const { game } = this.world;
    this.alive = false; this.age = 0;
    this.axis = this.dir.lengthSq() ? V().crossVectors(V(0, 1, 0), this.dir) : V(1, 0, 0);
    game.fx.debris(this.aim(), Math.round(6 + 8 * this.size), this.size * .55, 4.8 + 2.6 * this.size);
    game.fx.shockwave(this.pos, COLOR.dust, 1.2 + this.size * 1.6, .35);
    game.audio.at('break', this.pos, .5 + .4 * this.size, 1.25 - .3 * this.size);
    game.addCollateral(this.cost, hit.by, this.aim());
  }
  update(dt) {
    if (this.age >= 0) {
      if (!this.mesh.visible) return;
      this.age += dt;
      const f = clamp(this.age / .45, 0, 1), s = clamp((this.age - .5) / .6, 0, 1);
      this.mesh.quaternion.setFromAxisAngle(this.axis, f * f * 1.36).multiply(this.homeQ);
      this.mesh.position.y = this.home.y - .6 * s;
      if (s >= 1) this.mesh.visible = false;
    } else if (this.shake > 0) {
      this.shake = Math.max(0, this.shake - dt * 4);
      this.mesh.position.copy(this.home).addScaledVector(this.dir, Math.sin(this.shake * 26) * this.shake * .05);
    }
  }
}
