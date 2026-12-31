// หุ่น Sentinel, KERBEROS, โดรน และตัวละครในฉาก
import { THREE, V, clamp, rand, flat, dist2, COLOR, wrap, damp, yawOf } from './util.js';
import { Fighter } from './fighter.js';

const DEAD_GLOW = new THREE.Color(.03, .03, .04), _v = V();

export class Robot extends Fighter {
  constructor(game, boss, rank, diff) {
    super(game, boss ? 'kerberos' : 'sentinel', { ink: boss ? .0045 : .0036, size: boss ? 1.95 : 1.12 + .1 * rank });
    this.team = 'bots'; this.prefix = 'R'; this.boss = boss; this.turn = 6.3; this.accel = 14; this.orient = false; this.rank = rank;
    this.maxHp = this.hp = (boss ? 1300 : 78 + 46 * rank) * diff; this.damageScale = (boss ? 1.15 : .85 + .15 * rank) * Math.sqrt(diff);
    this.armor = boss; this.poiseMax = this.poise = boss ? 170 : 45 + 25 * rank; this.chase = boss ? 3 : 2.35 + .25 * rank; this.interval = (boss ? 1.5 : 2) / Math.sqrt(diff);
    this.cooldown = rand(.4, 1.5); this.side = Math.random() < .5 ? 1 : -1; this.stun = 0; this.rate = 1; this.retarget = 0; this.deadTime = 0; this.telegraph = false;
    this.own = boss ? COLOR.red : COLOR.cyan; this.glow(this.own, 1.4);
    if (rank && !boss) this.mat.uniforms.accent.value.set(1, .25, .3);
    this.anim.setBase('R_Idle');
  }
  roar() { this.play('R_Roar', 'busy'); }
  phase2() { this.phaseTwo = true; this.rate = 1.18; this.interval *= .75; this.roar(); }

  stagger(v) {
    if (this.stun > 0 || !this.alive()) return;
    this.poise -= v; if (this.poise > 0) return;
    const g = this.game;
    this.poise = this.poiseMax; this.stun = this.boss ? 4.2 : 1.8; this.telegraph = false;
    if (!this.st.downed) this.cancel();
    g.audio.at('break', this.pos, .9, 1.3); g.fx.shockwave(this.pos, COLOR.gold, 2.6, .4); g.hud.float(this.aim(), 'เสียหลัก!', 'gold', 1.3);
  }
  receive(h) {
    const heavy = h.knock || h.launch || h.damage > 28;
    this.armor = this.boss || (this.st.attacking && !heavy) || this.stun > 0; // ท่าเบาไม่ขัดหุ่นที่กำลังง้าง
    const taken = h.damage * (this.stun > 0 ? 1.5 : 1);
    if (!this.applyHit(h, taken)) return false;
    if (heavy && !this.boss) this.telegraph = false;
    this.flashColor(COLOR.white, .9); this.game.audio.at('robot_hit', this.pos, .55);
    this.game.hud.damage(h.point ?? this.aim(), taken, this.stun > 0 || heavy); this.stagger(h.damage * (heavy ? 1.2 : .6));
    return true;
  }
  onDeath() { this.telegraph = false; this.solid = false; this.glow(DEAD_GLOW, 1); this.game.notifyEnemyDown(this); }

  think(dt) {
    const g = this.game;
    if (!this.alive()) {
      this.deadTime += dt;
      if (this.deadTime > (this.boss ? 6 : 1.3)) { const p = this.pos.clone().setY(.45); g.fx.impact(p, V(0, 1, 0), COLOR.orange, 2); g.fx.debris(p, 7, .3, 5); g.audio.at('explode', this.pos, .5); this.remove(); }
      return;
    }
    if (this.stun > 0) { this.stun -= dt; if (this.stun <= 0) this.glow(this.own, 1.4); else this.glow(COLOR.gold, 1.3 + Math.sin(this.stun * 18) * .6); return; }
    this.poise = Math.min(this.poiseMax, this.poise + dt * (this.boss ? 4 : 6));
    if (!this.st.attacking) { if (this.telegraph || this.hot) { this.telegraph = this.hot = false; this.glow(this.own, 1.4); } }
    if (g.fighting()) this.brain(dt);
  }
  brain(dt) {
    const g = this.game;
    this.retarget -= dt;
    if (this.retarget <= 0 || !this.target?.targetable()) {
      this.retarget = rand(1, 2.2); let best = null, top = 1e9;
      for (const h of g.heroes) { if (!h.targetable()) continue; const d = this.dist(h) - (h.st.blocking ? 3.5 : 0) - (h.isPlayer() ? 1.2 : 0); if (d < top) { top = d; best = h; } }
      this.target = best;
    }
    const T = this.target; if (!T) return;
    const to = V().subVectors(T.pos, this.pos), D = Math.hypot(to.x, to.z), S = this.size;
    if (D > g.aggro() && this.hp >= this.maxHp) return; // ยังไม่เห็นใคร เฝ้าจุดเดิม
    if (this.st.attacking) { if (this.telegraph) this.face(to, dt, this.boss ? 2.6 : 3.3); return; } // ตามเป้าได้เฉพาะช่วงง้าง
    if (this.locked()) return;
    this.face(to, dt, 5.2); this.cooldown -= dt;
    const turn = g.attackTurn(this);
    if (this.cooldown <= 0 && turn) {
      if (D < 1.9 * S) { const smash = Math.random() < (this.boss ? .5 : .3); return this.strike(smash ? 'R_Smash' : 'R_Swing', smash); }
      if (D > 3.8 && D < 9 && Math.random() < .5) return this.strike('R_Charge', this.boss);
      if (this.boss && this.phaseTwo && D > 4.2) { this.cooldown = this.interval + 1.4; this.roar(); return; }
      this.cooldown = .25;
    }
    this.maxSpeed = this.chase * (D > 9 ? 1.6 : 1);
    if (D > (turn ? 1.35 * S : 4.2)) this.wish.copy(g.steer(this, to)); else if (!turn) this.wish.copy(g.steer(this, this.right().multiplyScalar(this.side))).multiplyScalar(.45);
  }
  strike(name, red) {
    this.unblockable = red;
    if (this.playAttack(name, this.rate)) { this.actionDir.set(0, 0, 0); this.lungeTarget = this.target; this.cooldown = this.interval + rand(0, .9); }
  }
  baseAnimation() {
    if (this.stun > 0 && this.alive()) return this.base('Exhausted', undefined, .12);
    const s = Math.hypot(this.vel.x, this.vel.z);
    this.base(!this.ground ? 'Fall' : s > .25 ? 'R_Walk' : 'R_Idle', this.ground && s > .25 ? s : undefined);
  }
  onEvent(ev) {
    const g = this.game, S = this.size;
    if (ev === 'Telegraph') {
      const c = this.unblockable ? COLOR.red : COLOR.orange; this.telegraph = this.hot = true; this.flashColor(c, 1); this.glow(c, 2.4);
      g.audio.at('telegraph', this.pos, this.boss ? .9 : .55, this.unblockable ? .8 : 1); g.fx.telegraph(this.pos, c, 1.5 * S, .55 / this.rate);
    } else if (ev === 'Slam') {
      this.telegraph = false; g.audio.at('slam', this.pos, this.boss ? 1 : .7);
      const at = this.pos.clone().addScaledVector(this.fwd(), 1.1 * S), R = this.boss ? (this.phaseTwo ? 7.6 : 5.6) : 2.4;
      g.fx.shockwave(at, this.boss ? COLOR.red : COLOR.orange, R, .55); g.fx.debris(at.clone().setY(.2), this.boss ? 14 : 5, .35, 5.2);
      g.groundWave(at, R, { damage: (this.boss ? 17 : 9) * this.damageScale, team: 'bots', by: this, knock: this.boss, stop: .06 }, 7); if (this.attack) g.cam.shake(this.attack.shake);
    } else if (ev === 'Roar') { g.audio.at('roar', this.pos, 1); g.fx.shockwave(this.pos, COLOR.red, 7, .8); if (this.phaseTwo) this.volley(); }
  }
  volley() {
    const T = this.target; if (!T) return;
    const from = this.pos.clone().setY(2.6), to = T.center().sub(from).normalize();
    for (let i = -2; i <= 2; i++) this.game.fx.launch(this, 'bots', from.clone().addScaledVector(this.right(), .7 * i), to.clone().applyAxisAngle(V(0, 1, 0), -.227 * i), { damage: 9 * this.damageScale, force: 4.2, stop: .04 }, 9.8, COLOR.red, 1.3, T);
    this.game.audio.at('drone_fire', from, .9, .7);
  }
  onHitLanded(h, t, a) { this.game.fx.impact(h.point, flat(h.push), COLOR.red, h.damage / 16); this.game.cam.shake(a.shake * .7); if (t.isHero) this.game.audio.at('hit_heavy', h.point, .5); }
}

export class Drone {
  constructor(game, pos, diff) {
    this.game = game; this.team = 'bots'; this.size = 1; this.radius = .52; this.pos = pos.clone().setY(4.2); this.vel = V(); this.yaw = 0; this.pitch = 0;
    this.maxHp = this.hp = 30 * diff; this.scale = Math.sqrt(diff); this.orbit = rand(0, 6.28); this.cooldown = rand(1.5, 3); this.aimT = -1; this.dead = -1; this.wobble = 0; this.st = {};
    const g = game.world.geo, m = game.world.material;
    this.root = new THREE.Group(); const b = new THREE.Mesh(g.SM_Drone, m); b.castShadow = true; this.root.add(b); this.root.rotation.order = 'YXZ';
    this.rotors = [0, 1, 2, 3].map((i) => { const r = new THREE.Mesh(g.SM_Rotor, m); r.position.set(i & 1 ? .55 : -.55, .14, i & 2 ? .5 : -.5); this.root.add(r); return r; });
    game.view.scene.add(this.root);
  }
  remove() { this.gone = true; this.game.view.scene.remove(this.root); }
  alive() { return this.dead < 0; } targetable() { return !this.gone && this.dead < 0; }
  aim(o = V()) { return o.copy(this.pos); } center(o = V()) { return o.copy(this.pos); } dist(o) { return dist2(this.pos, o.pos); } ratio() { return clamp(this.hp / this.maxHp, 0, 1); }
  sweep(p, q, r) { let best = 1e9; for (let i = 0; i <= 4; i++) best = Math.min(best, _v.lerpVectors(p, q, i / 4).distanceTo(this.pos)); return best < r + this.radius + .1; }
  receive(h) {
    if (this.dead >= 0) return false;
    const g = this.game; this.hp -= h.damage; if (h.push) this.vel.addScaledVector(h.push, .8);
    this.wobble = 1; this.aimT = -1; this.burst = 0; this.cooldown = Math.max(this.cooldown, 1.2); g.audio.at('robot_hit', this.pos, .5, 1.4); g.hud.damage(h.point ?? this.pos, h.damage, false);
    if (this.hp <= 0) { this.dead = 0; g.notifyEnemyDown(this); }
    return true;
  }
  tick(dt) {
    const g = this.game;
    for (const r of this.rotors) r.rotation.y += 38 * dt;
    if (this.dead >= 0) {
      this.dead += dt; this.vel.y -= 13 * dt; this.pos.addScaledVector(this.vel, dt); this.root.rotation.x += 5.6 * dt; this.root.rotation.y += 9 * dt;
      if (this.pos.y < .3 || this.dead > 1.6) { this.pos.y = Math.max(.3, this.pos.y); g.fx.impact(this.pos, V(0, 1, 0), COLOR.orange, 2.2); g.fx.debris(this.pos, 6, .25, 4.6); g.audio.at('explode', this.pos, .8); this.remove(); }
      this.root.position.copy(this.pos); return;
    }
    this.root.position.copy(this.pos); this.root.rotation.set(this.pitch, this.yaw, this.wobble * .5 * Math.sin(this.wobble * 20));
    if (!g.playable()) return;
    if (!this.target?.targetable()) { const l = g.heroes.filter((h) => h.targetable()); this.target = l[Math.floor(Math.random() * l.length)]; if (!this.target) return; }
    const T = this.target.center();
    if (this.hp >= this.maxHp && dist2(T, this.pos) > g.aggro()) return;
    this.orbit += dt * .35; this.wobble = Math.max(0, this.wobble - dt * 1.6);
    // บินต่ำพอให้กระโดดตีถึงช่วงเล็งยิง
    const low = this.aimT >= 0 ? 1.55 : 2.35, goal = V(T.x + Math.cos(this.orbit) * 5.2, T.y + low + .35 * Math.sin(this.orbit * 5), T.z + Math.sin(this.orbit) * 5.2), want = goal.sub(this.pos).multiplyScalar(1.6).clampLength(0, this.aimT >= 0 ? 1.4 : 5.2);
    for (const k of ['x', 'y', 'z']) this.vel[k] = damp(this.vel[k], want[k], 2.6, dt);
    this.pos.addScaledVector(this.vel, dt);
    if (this.pos.y < 8 && g.world.resolve(this.pos, .6, false)) this.orbit += dt * 2;
    const L = T.sub(this.pos); this.yaw += clamp(wrap(yawOf(L.x, L.z) - this.yaw), -6 * dt, 6 * dt); this.pitch = damp(this.pitch, Math.atan2(-L.y, Math.hypot(L.x, L.z)), 6, dt);
    this.cooldown -= dt;
    if (this.aimT >= 0) { this.aimT -= dt; if (this.aimT < 0) { this.fire(); this.aimT = --this.burst > 0 ? .16 : -1; } }
    else if (this.cooldown <= 0 && L.length() < 12) {
      this.cooldown = rand(3, 4.6); this.aimT = .75; this.burst = 3; g.audio.at('telegraph', this.pos, .45, 1.5);
      g.fx.spawn({ mesh: 'Sphere', pos: this.pos.clone().addScaledVector(L.normalize(), .5), color: COLOR.red, life: .75, from: V(.32, .32, .32), to: V(.05, .05, .05), power: 2 });
    }
  }
  fire() {
    const f = this.target?.center().sub(this.pos).normalize(); if (!f) return;
    this.game.fx.launch(this, 'bots', this.pos.clone().addScaledVector(f, .6), f, { damage: 7 * this.scale, force: 2.6, stop: .03 }, 11.5, COLOR.red, .8); this.game.audio.at('drone_fire', this.pos, .55);
  }
}

export class Npc extends Fighter {
  constructor(game, { id, name, look, hair, shirt, size, pos, yaw, civilian = false }) {
    super(game, look, { size, lo: true });
    Object.assign(this, { isNpc: true, id, name, civilian, home: yaw, yaw, progress: 0, talking: false, evac: -1, prefix: look === 'min' ? 'M' : 'P' });
    this.pos.copy(pos); this.tint(hair, shirt); this.glow(new THREE.Color(.1, .35, .5), 1); this.orient = false;
  }
  targetable() { return false; } receive() { return false; } sweep() { return false; }
  baseAnimation() { this.base(this.civilian ? (this.evac >= 0 ? 'Idle' : 'Exhausted') : this.talking ? 'Talk' : 'Idle'); }
  evacuate() { const g = this.game; this.evac = 0; this.solid = false; g.audio.at('rescue', this.pos, 1); g.fx.shockwave(this.pos, COLOR.cyan, 2.6, .7); g.fx.beam(this.pos, COLOR.cyan); }
  move(dt) {
    if (this.evac < 0) { this.pos.y = this.game.world.floorAt(this.pos); return; }
    this.evac += dt; this.pos.y += 4.2 * this.evac * dt; this.flashColor(COLOR.cyan, 1);
    const k = Math.max(.05, 1 - this.evac); this.root.scale.set(k, 1 + this.evac, k); if (this.evac > .9) this.remove();
  }
  think(dt) {
    if (this.civilian) return;
    const p = this.game.player;
    if (p && this.dist(p) < 4.2) this.face(_v.subVectors(p.pos, this.pos), dt, 4.2); else this.yaw += clamp(wrap(this.home - this.yaw), -2.8 * dt, 2.8 * dt);
  }
}
