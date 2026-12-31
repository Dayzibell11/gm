// ตัวละครต่อสู้พื้นฐาน: ท่า จังหวะโดน คอมโบ i-frame hitstop การเคลื่อนที่ และหน้าตา
import { THREE, V, clamp, approach, fwdOf, rightOf, yawOf, wrap, flat, dist2, COLOR } from './util.js';
import { geometry } from './assets.js';
import { makeSkeleton, Animator } from './anim.js';
import { toonMaterial, inkMaterial, whiteTexture } from './render.js';

// ดาเมจ, stamina, แรงผลัก, hitstop, recoil, กล้องสั่น
export const ATTACKS = {
  P_Atk1: [11, 6, 2.6, .05, 0, .35], P_Atk2: [14, 7, 3.4, .06, 0, .45], P_Atk3: [18, 9, 3, .08, 0, .7], P_Atk4: [26, 12, 9, .11, 0, 1],
  P_Heavy: [34, 20, 10, .13, 0, 1.2], P_Air: [20, 10, 4.2, .08, 0, .7], P_Skill1: [30, 10, 11, .12, 16, 1.1], P_Skill2: [30, 0, 12, .12, 24, 1.6], P_Ult: [110, 0, 17, .16, 45, 2.4],
  M_Atk1: [9, 5, 2.4, .04, 0, .3], M_Atk2: [12, 7, 3.8, .05, 0, .4], M_Atk3: [16, 8, 6.2, .07, 0, .6], M_Atk4: [20, 11, 11, .1, 6, .9],
  M_Heavy: [26, 18, 5, .1, 8, .9], M_Air: [17, 9, 4.8, .07, 0, .6], M_Skill1: [15, 0, 4.2, .04, 8, .3], M_Skill2: [24, 0, 15, .09, 22, 1.4], M_Ult: [95, 0, 15, .15, 45, 2.2],
  R_Swing: [15, 0, 5.2, .07, 0, .8], R_Smash: [26, 0, 9, .1, 0, 1.4], R_Charge: [22, 0, 12, .09, 0, 1.2],
};
const BUFFER = .45, GRAVITY = 18.6, LOCKING = ['dead', 'downed', 'reacting', 'overloaded', 'rescuing'], ACTING = ['attacking', 'dodging', 'busy'];
const _a = V(), _b = V(), _w = V();

const geoCache = new Map();
function charGeometry(pack) {
  if (!geoCache.has(pack)) { const g = geometry(pack, pack.meta); g.boundingSphere = new THREE.Sphere(V(0, .95, 0), 1.7); geoCache.set(pack, g); }
  return geoCache.get(pack);
}

/** ระยะใกล้สุดระหว่างเส้น p-q กับแกนตั้งของแคปซูล */
function segToAxis(p, q, x, z, y0, y1) {
  let best = 1e9;
  for (let i = 0; i <= 4; i++) {
    const k = i / 4, px = p.x + (q.x - p.x) * k, py = p.y + (q.y - p.y) * k, pz = p.z + (q.z - p.z) * k;
    best = Math.min(best, Math.hypot(px - x, pz - z, py - clamp(py, y0, y1)));
  }
  return best;
}

export class Fighter {
  constructor(game, look, { ink = .0032, size = 1, lo = false } = {}) {
    this.game = game; this.size = size; this.look = look;
    const A = game.assets, pack = A.chars[look + (lo ? '_lo' : '')] ?? A.chars[look], g = charGeometry(pack);
    this.root = new THREE.Group(); this.skeleton = makeSkeleton(pack.meta);
    this.mat = toonMaterial(A.textures[look] ?? whiteTexture()); this.mat.uniforms.light.value = game.view.charLight;
    this.body = new THREE.SkinnedMesh(g, this.mat); this.line = new THREE.SkinnedMesh(g, inkMaterial(ink));
    this.root.add(this.skeleton.bones[0], this.body, this.line); this.root.updateMatrixWorld(true);
    for (const m of [this.body, this.line]) { m.bind(this.skeleton, new THREE.Matrix4()); m.boundingSphere = g.boundingSphere; }
    this.body.castShadow = true;
    this.root.scale.setScalar(size);
    this.bone = Object.fromEntries(this.skeleton.bones.map((b) => [b.name, b]));
    this.anim = new Animator(game.clips, this.skeleton);
    game.view.scene.add(this.root);

    this.pos = V(); this.vel = V(); this.yaw = 0; this.ground = true; this.wish = V(); this.maxSpeed = 4.3; this.accel = 26; this.orient = true; this.turn = 12.6;
    this.radius = .34 * size; this.tall = 1.76 * size; this.solid = true;
    this.st = {}; this.tag = null; this.attack = null; this.mont = null;
    this.hp = this.maxHp = 100; this.stamina = this.maxStamina = 100; this.regen = 0; this.damageScale = 1; this.armor = false; this.team = 'none';
    this.dilate = 1; this.stopLeft = 0; this.lunge = 0; this.hitSet = new Set(); this.actionDir = V(); this.lungeTarget = null; this.downTime = 0;
    this.buffered = null; this.bufferedAt = 0; this.flash = 0; this.step = 0; this.gone = false;
    this.anim.setBase('Idle');
  }

  remove() { this.gone = true; this.game.view.scene.remove(this.root); this.mat.dispose(); this.line.material.dispose(); this.skeleton.dispose(); }

  // ---- สถานะ
  has(s) { return !!this.st[s]; }
  set(s, on) { this.st[s] = on; }
  alive() { return !this.st.dead; }
  targetable() { return !this.gone && this.alive(); }
  locked() { return LOCKING.some((s) => this.st[s]) || (ACTING.some((s) => this.st[s]) && !this.st.combo); }
  fwd(out) { return fwdOf(this.yaw, out); }
  right(out) { return rightOf(this.yaw, out); }
  center(out = V()) { return out.set(this.pos.x, this.pos.y + .88 * this.size, this.pos.z); }
  aim(out = V()) { return out.set(this.pos.x, this.pos.y + 1.16 * this.size, this.pos.z); }
  dist(o) { return dist2(this.pos, o.pos); }
  ratio() { return clamp(this.hp / this.maxHp, 0, 1); }
  face(dir, dt = 0, speed = 0) {
    if (Math.hypot(dir.x, dir.z) < 1e-4) return;
    const goal = yawOf(dir.x, dir.z);
    this.yaw = speed <= 0 ? goal : this.yaw + clamp(wrap(goal - this.yaw), -speed * dt, speed * dt);
  }
  sweep(p, q, r) { return segToAxis(p, q, this.pos.x, this.pos.z, this.pos.y + this.radius, this.pos.y + this.tall - this.radius) < r + this.radius; }

  // ---- หน้าตา
  tint(hair, shirt) { this.mat.uniforms.hair.value.set(...hair); this.mat.uniforms.shirt.value.set(...shirt); }
  glow(color, power) { this.mat.uniforms.glow.value.copy(color); this.mat.uniforms.glowPower.value = power; }
  flashColor(color, power) { this.flash = power; this.mat.uniforms.flash.value.set(color.r, color.g, color.b, power); }

  // ---- ท่า
  request(action) {
    if (this.locked()) { this.buffered = action; this.bufferedAt = this.game.time; return false; }
    this.buffered = null; return true;
  }
  playAttack(name, rate = 1) {
    const a = ATTACKS[name];
    if (a[1] > 0 && this.stamina < a[1] * .5) return false;
    this.play(name, 'attacking', rate);
    this.stamina = Math.max(0, this.stamina - a[1]); this.regen = .55;
    this.attack = { name, damage: a[0], force: a[2], stop: a[3], recoil: a[4], shake: a[5], launch: !!this.mont.clip.launch, knock: !!this.mont.clip.knock };
    return true;
  }
  play(name, tag, rate = 1) {
    this.clearWindows(); this.downTime = 0;
    if (this.tag) this.st[this.tag] = false;
    this.attack = null; this.tag = tag; this.st[tag] = true;
    this.mont = this.anim.play(name, rate, name === 'KO' || name === 'Knockdown'); this.montPrev = -1;
    return true;
  }
  cancel(blend = .12) {
    this.clearWindows();
    if (this.tag) this.st[this.tag] = false;
    this.tag = null; this.attack = null; this.mont = null; this.anim.stop(blend);
  }
  clearWindows() { this.hitOpen = false; this.hitSet.clear(); this.endLunge(false); this.st.combo = this.st.invincible = false; }
  endLunge(slow) { if (this.lunge) { this.lunge = 0; if (slow) { this.vel.x *= .25; this.vel.z *= .25; } } }

  /** หน้าต่างเวลาทุกอย่างอ่านจาก anim_meta ไม่มี timer แยก */
  tickMontage() {
    const m = this.mont;
    if (!m) return;
    const c = m.clip, t = m.t, p = this.montPrev; this.montPrev = t;
    if (c.iframe) this.st.invincible = t >= c.iframe[0] && t < c.iframe[1];
    if (c.move) {
      const on = t >= c.move.start && t < c.move.end;
      if (on) { this.lunge = c.move.speed / 100; this.lungeSide = c.move.axis === 'side'; } else if (this.lunge) this.endLunge(true);
    }
    if (c.events) for (const [at, ev] of c.events) if (p < at && t >= at) { this.onEvent(ev); if (this.mont !== m) return; }
    if (c.hit) {
      const on = t >= c.hit[0] && p < c.hit[1];
      if (on && !this.hitOpen && !(p >= c.hit[0])) { this.hitOpen = true; this.hitSet.clear(); this.lastHit = this.bone[c.hit[2]].getWorldPosition(V()); }
      if (this.hitOpen) { this.sweepHit(c.hit); if (this.mont !== m) return; if (t >= c.hit[1]) { this.hitOpen = false; this.hitSet.clear(); } }
    }
    if (c.combo) {
      const on = t >= c.combo[0], was = this.st.combo; this.st.combo = on;
      if (on && !was && this.takeBuffer()) return;
    }
  }
  takeBuffer() {
    const a = this.buffered; this.buffered = null;
    if (a && this.game.time - this.bufferedAt < BUFFER && this.alive()) { this.onBuffered(a); return true; }
    return false;
  }
  sweepHit([, , bone, radius]) {
    const a = this.attack; if (!a) return;
    const now = this.bone[bone].getWorldPosition(_a), r = radius / 100 * this.size;
    for (const t of this.game.hittables(this.team)) {
      if (this.hitSet.has(t) || !t.sweep(this.lastHit, now, r)) continue;
      this.hitSet.add(t);
      const dir = V(t.pos.x - this.pos.x, 0, t.pos.z - this.pos.z);
      if (dir.lengthSq() < 1e-6) this.fwd(dir); else dir.normalize();
      const hit = { damage: a.damage * this.damageScale, push: dir.clone().multiplyScalar(a.force), point: now.clone().lerp(t.aim(), .4), stop: a.stop, launch: a.launch, knock: a.knock, unblockable: this.unblockable, team: this.team, by: this };
      if (t.receive(hit)) { this.hitstop(a.stop); this.onHitLanded(hit, t, a); if (this.attack !== a) return; }
    }
    this.lastHit.copy(now);
  }

  heal(v) { if (this.alive()) this.hp = clamp(this.hp + v, 0, this.maxHp); }
  spend(v) { if (this.stamina < v * .5) return false; this.stamina = Math.max(0, this.stamina - v); this.regen = .6; return true; }
  revive(ratio) { this.st = { suppressed: this.st.suppressed }; this.cancel(); this.hp = this.maxHp * ratio; this.stamina = this.maxStamina; }
  hitstop(s) { if (s > 0) { this.stopLeft = Math.max(this.stopLeft, s); this.dilate = .04; } }

  applyHit(h, taken) {
    const safe = this.st.downed && this.team === 'heroes';
    if (!this.alive() || this.st.invincible || safe) return false;
    this.hp = clamp(this.hp - taken, 0, this.maxHp); this.regen = .8; this.hitstop(h.stop ?? 0);
    if (this.hp <= 0) {
      this.st = { suppressed: this.st.suppressed }; this.play('KO', 'busy'); this.st.dead = true; this.wish.set(0, 0, 0); this.onDeath(); return true;
    }
    if (this.armor) return true;
    const p = h.push ?? _b.set(0, 0, 0), heavy = h.knock || h.launch;
    this.vel.set(p.x, h.launch ? 5.6 : h.knock ? 2.6 : .4, p.z); this.ground = false;
    if (heavy) this.play('Knockdown', 'downed'); else this.play(this.fwd(_a).dot(p) <= 0 ? 'HitF' : 'HitB', 'reacting');
    return true;
  }

  // ---- จุดให้คลาสลูกเติม
  onEvent() {} onBuffered() {} onDeath() {} onHitLanded() {} baseAnimation() { this.locomotion(); } think() {}
  stance() { return false; }

  base(name, speed, blend, loop) {
    const ref = this.game.clips.get(name).speed;
    this.anim.setBase(name, ref && speed !== undefined ? clamp(speed * 100 / (ref * this.size), .55, 2.2) : 1, blend, loop);
  }
  locomotion() {
    const c = this.prefix, s = Math.hypot(this.vel.x, this.vel.z);
    if (!this.ground) return this.vel.y > .6 ? this.base('Jump', undefined, .08, false) : this.base('Fall', undefined, .22);
    if (this.st.rescuing) return this.base('Rescue');
    if (this.st.blocking) return this.base('Block', undefined, .08);
    const stance = this.stance();
    if (s < .25) return this.base(stance ? c + '_CombatIdle' : 'Idle');
    if (stance && !this.orient) {
      const d = flat(this.vel, _a), side = d.dot(this.right(_b)), f = d.dot(this.fwd(_b));
      return this.base(c + '_Combat' + (Math.abs(side) > .72 ? (side > 0 ? 'R' : 'L') : f > 0 ? 'F' : 'B'), s);
    }
    this.base(s < 2.3 * this.size ? 'Walk' : s < 5.6 * this.size ? 'Run' : 'Sprint', s);
  }

  move(dt) {
    const v = this.vel;
    if (this.lunge) {
      const f = this.fwd(_a), dir = this.lungeSide ? this.right(_a).negate() : this.lunge < 0 || !this.actionDir.lengthSq() ? f : _a.copy(this.actionDir);
      let s = this.lunge;
      if (this.lungeTarget?.targetable() && this.st.attacking && s > 0) {
        const gap = this.dist(this.lungeTarget), stop = .78 + .34 * this.lungeTarget.size;
        s *= clamp((gap - stop) / .6, 0, 1);
        if (this.team === 'heroes') s *= clamp(gap / 1.5, 1, 2.6);
      }
      v.x = dir.x * s; v.z = dir.z * s;
    } else {
      const free = this.alive() && !this.st.dodging && !this.st.attacking && !this.locked(), k = this.ground ? 1 : .45;
      const tx = free ? this.wish.x * this.maxSpeed : 0, tz = free ? this.wish.z * this.maxSpeed : 0;
      if (this.ground || (free && this.wish.lengthSq())) {
        const dx = tx - v.x, dz = tz - v.z, l = Math.hypot(dx, dz), step = this.accel * k * dt * (tx || tz ? 1 : .95);
        if (l <= step || l < 1e-6) { v.x = tx; v.z = tz; } else { v.x += dx / l * step; v.z += dz / l * step; }
      }
      if (this.orient && free && this.wish.lengthSq() > .01) this.face(this.wish, dt, this.turn);
    }
    if (!this.ground) v.y -= GRAVITY * dt;
    const n = Math.max(1, Math.ceil(Math.hypot(v.x, v.z) * dt / .25));
    for (let i = 0; i < n; i++) { this.pos.x += v.x * dt / n; this.pos.z += v.z * dt / n; this.game.world.resolve(this.pos, this.radius); }
    this.pos.y += v.y * dt;
    const f = this.game.world.floorAt(this.pos);
    if (this.ground) {
      if (f < this.pos.y - .5) { this.ground = false; v.y = 0; } else { this.pos.y = approach(this.pos.y, f, 4 * dt); v.y = 0; }
    } else if (this.pos.y <= f && v.y <= 0) {
      const fall = v.y; this.pos.y = f; v.y = 0; this.ground = true;
      this.game.audio.at('land', this.pos, .5);
      if (fall < -6.5 && !this.locked() && !this.st.attacking) { this.play('Land', 'busy'); this.st.combo = true; }
    }
  }

  tick(gameDt, realDt) {
    if (this.stopLeft > 0) { this.stopLeft -= realDt; if (this.stopLeft <= 0) this.dilate = 1; }
    const dt = gameDt * this.dilate;
    this.regen = Math.max(0, this.regen - dt);
    if (!this.regen && this.alive()) this.stamina = Math.min(this.maxStamina, this.stamina + 26 * (this.st.blocking ? .35 : 1) * dt);
    this.wish.set(0, 0, 0);
    this.think(dt);
    if (this.gone) return;
    this.move(dt); this.baseAnimation();

    const m = this.mont, ended = this.anim.update(dt);
    this.place(); this.root.updateMatrixWorld(true);
    this.tickMontage();
    if (this.mont === m && m) {
      if (ended) { this.clearWindows(); if (this.tag) this.st[this.tag] = false; this.tag = this.mont = this.attack = null; if (!this.locked()) this.takeBuffer(); }
      else if (m.name === 'Knockdown' && this.alive() && this.ground && m.t >= m.clip.length - .05) { this.downTime += dt; if (this.downTime > .3) this.play('GetUp', 'downed'); }
    }
    if (this.flash > 0) { this.flash = Math.max(0, this.flash - gameDt * 6); this.mat.uniforms.flash.value.w = this.flash; }
    this.footsteps(dt);
  }
  place() { this.root.position.copy(this.pos); this.root.rotation.y = this.yaw; }
  footsteps(dt) {
    const s = Math.hypot(this.vel.x, this.vel.z);
    if (s < .9 || !this.ground || this.st.dodging || this.st.attacking) return;
    this.step += s * dt;
    if (this.step > (s > 5.6 ? 1.65 : s > 2.3 ? 1.17 : .62) * this.size) { this.step = 0; this.game.audio.at('step', this.pos, .28); }
  }
}
export { COLOR };
