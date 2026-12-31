// ปกป้อง / มิน: การกระทำของผู้เล่น พลังอิมพรินต์ Recoil และคู่หู AI
import { V, clamp, lerp, rand, flat, dist2, COLOR, THREE } from './util.js';
import { Fighter, ATTACKS } from './fighter.js';

const RUN = 4.3, SPRINT = 7.2, STRAFE = 2.35, PERFECT = .2, CHIP = .18;
const BAND_IDLE = new THREE.Color(.1, .35, .5), _band = new THREE.Color(), _v = V();

export class Hero extends Fighter {
  constructor(game, id) {
    super(game, id, { lo: game.lowDetail });
    this.isHero = true; this.id = id; this.pok = id === 'pokpong'; this.prefix = this.pok ? 'P' : 'M'; this.name = this.pok ? 'ปกป้อง' : 'มิน';
    this.color = this.pok ? COLOR.orange : COLOR.cyan; this.team = 'heroes';
    this.input = V(); this.setup(); this.reset(true);
  }
  setup() {
    const up = this.game.save.upgrades;
    this.maxHp = (this.pok ? 130 : 100) + 15 * (up.plate ?? 0); this.maxStamina = (this.pok ? 100 : 115) + 15 * (up.cell ?? 0);
    this.hp = this.maxHp; this.stamina = this.maxStamina;
  }
  reset(bandLocked) {
    this.st = {}; this.setup(); this.revive(1); this.anim.mont = null; this.anim.w = 0;
    this.st.suppressed = bandLocked;
    Object.assign(this, { recoil: 0, charge: 0, ult: false, exhaust: 0, reviveProgress: 0, wantsBlock: false, sprint: false, lock: null, aiTarget: null, combo: 0, lastLight: false, lastAttack: -9, lastPerfect: -9, blockStart: -9, aiThink: 0, aiPause: 0, aiStrafe: 1, buffered: null });
    this.unleash(false); this.vel.set(0, 0, 0);
  }
  unleash(on) { this.unleashed = on; this.damageScale = on ? 1.45 : 1; }
  isPlayer() { return this.game.player === this; }
  warp(pos, yaw) { this.cancel(); this.lock = null; this.pos.copy(pos); this.pos.y = this.game.world.floorAt(pos); this.ground = true; this.yaw = yaw; this.vel.set(0, 0, 0); if (this.isPlayer()) this.game.cam.reset(yaw); }
  canAssist() { return this.ground && !['reacting', 'downed', 'overloaded', 'attacking', 'dodging', 'busy', 'dead'].some((s) => this.st[s]); }
  stance() { return !!(this.lock || this.aiTarget || (this.game.fighting() && this.game.enemiesAlive() > 0)); }

  press(a) { if (this.game.playable() && this.alive() && this.request(a)) this.execute(a); }
  onBuffered(a) { if (!this.isPlayer() || this.game.playable()) this.execute(a); }

  execute(action) {
    const g = this.game, now = g.time, P = this.prefix, air = !this.ground, A = (n, v, r) => g.audio.at(n, this.pos, v, r);
    let done = false;
    switch (action) {
      case 'light':
        this.aimAssist();
        if (air) {
          if (this.st.attacking) return false;
          done = this.playAttack(P + '_Air'); this.lastLight = false;
          if (done) { const f = this.fwd(_v); this.vel.set(f.x * 2.6, 1.4, f.z * 2.6); }
        } else {
          const next = this.lastLight && now - this.lastAttack < 1.05 ? (this.combo + 1) % 4 : 0;
          done = this.playAttack(`${P}_Atk${next + 1}`, this.pok ? 1 : 1.08);
          if (done) { this.combo = next; this.lastLight = true; }
        }
        if (done) A('whoosh1', .5, 1 + .06 * this.combo);
        break;
      case 'heavy':
        if (air) return this.execute('light');
        this.aimAssist(); done = this.playAttack(P + '_Heavy'); this.lastLight = false;
        if (done) A('whoosh2', .6, .9);
        break;
      case 'skill1': done = !air && this.power(P + '_Skill1'); break;
      case 'skill2': done = !air && this.power(P + '_Skill2'); break;
      case 'ult':
        if (this.st.suppressed) this.power(P + '_Ult');
        else if (!air) {
          if (g.sync < 100) g.hud.toast('เกจซิงก์ยังไม่เต็ม');
          else if (this.power(P + '_Ult')) { g.sync = 0; this.ult = true; done = true; }
        }
        break;
      case 'dodge': {
        if (air || !this.spend(16)) break;
        const w = flat(this.input);
        let clip = 'Roll'; this.actionDir.set(0, 0, 0);
        if (!w.lengthSq()) clip = 'DodgeB';
        else if (this.lock || !this.isPlayer()) {
          const s = w.dot(this.right()), f = w.dot(this.fwd());
          if (Math.abs(s) > .6) clip = s > 0 ? 'DodgeR' : 'DodgeL'; else if (f < 0) clip = 'DodgeB';
        }
        if (clip === 'Roll') { this.face(w); this.actionDir.copy(w); }
        this.lungeTarget = null; this.lastLight = false; A('roll', .5);
        return this.play(clip, 'dodging');
      }
      case 'jump':
        if (air || this.st.blocking) break;
        if (this.tag) this.cancel();
        this.ground = false; this.vel.y = 7.2; A('jump', .4);
        return true;
    }
    if (done) this.lastAttack = now;
    return done;
  }

  /** ใช้พลังอิมพรินต์ ถ้าปลอกยังล็อกในที่สาธารณะ = เสียงเตือนแทน */
  power(name) {
    const g = this.game;
    if (this.st.suppressed) {
      g.audio.at('band_alarm', this.pos, .8); this.flashColor(COLOR.red, .5);
      if (!this.st.busy) this.play('IdleBand', 'busy');
      this.glow(COLOR.red, 3); g.bandAlarm(); return false;
    }
    if (this.exhaust > 0) return false;
    this.aimAssist();
    if (!this.playAttack(name)) return false;
    this.lastLight = false; this.recoil = clamp(this.recoil + ATTACKS[name][4] * (this.unleashed ? 1.7 : 1) * (1 - .12 * (g.save.upgrades.vent ?? 0)), 0, 100);
    return true;
  }

  overload() {
    const g = this.game;
    this.recoil = 35; g.audio.at('overload', this.pos, 1); g.fx.shockwave(this.pos, COLOR.orange, 4.2, .6);
    g.radialHit(this.center(), 4.2, { ...this.hit(16 + this.charge * .25), knock: true }, 9);
    this.charge = 0; this.hp = Math.max(1, this.hp - 12); this.ult = false;
    if (this.pok) this.play('Overload', 'overloaded'); else this.exhaust = 4.5; // มินไม่ช็อตค้าง แต่หมดลม
    g.notifyOverload(this);
  }
  hit(damage) { return { damage: damage * this.damageScale, stop: .08, team: 'heroes', by: this }; }

  findTarget(range, prefer) {
    const d = flat(prefer); let best = null, top = -1e9;
    for (const e of this.game.enemies) {
      if (!e.targetable()) continue;
      const D = this.dist(e); if (D > range) continue;
      const s = (d.lengthSq() ? flat(_v.subVectors(e.pos, this.pos), _v).dot(d) : 0) * .9 - D / range;
      if (s > top) { top = s; best = e; }
    }
    return best;
  }
  aimAssist() {
    const moving = this.input.lengthSq() > .01, wish = moving ? this.input.clone() : this.fwd();
    let t = this.lock ?? (this.isPlayer() ? this.findTarget(4.8, wish) : this.aiTarget);
    if (this.isPlayer() && !this.lock && t && moving && flat(V().subVectors(t.pos, this.pos)).dot(flat(wish)) < .2) t = null;
    this.lungeTarget = t; this.face(t ? V().subVectors(t.pos, this.pos) : wish); this.fwd(this.actionDir);
  }

  // ---- จังหวะปล่อยพลังจากแอนิเมชัน
  onEvent(ev) {
    const g = this.game;
    if (ev === 'SkillStart') { g.audio.at('whoosh2', this.pos, .8, .75); g.fx.shockwave(this.pos, this.color, 1.6, .3); }
    else if (ev === 'Charge') { g.audio.at('charge', this.pos, .9); g.fx.telegraph(this.pos, this.color, .9, .45); this.flashColor(this.color, .8); }
    else if (ev === 'Shoot') this.shoot();
    else if (ev === 'AirBurst') { g.audio.at('wave', this.pos, .5, 1.3); g.fx.slash(this.center(), this.yaw, this.color, 2.3); g.fx.deflect(this, 2.6); }
    else if (ev === 'Release') this.release();
  }
  release() {
    const g = this.game, a = this.attack; if (!a) return;
    const f = this.fwd(), c = this.center(), h = { ...this.hit(a.damage), stop: a.stop }; let n = 0;
    if (this.ult) {
      this.ult = false;
      const R = this.pok ? 7.6 : 9; h.knock = this.pok; h.launch = !this.pok;
      if (this.pok) { h.damage += this.charge * .9; this.charge = 0; }
      g.audio.at('ult', this.pos, 1); g.fx.shockwave(this.pos, this.color, R, .8);
      if (this.pok) g.fx.debris(this.pos.clone().setY(.3), 16, .6, 8);
      else { for (let i = 0; i < 6; i++) g.fx.slash(V(this.pos.x, .3 + .55 * i, this.pos.z), i * 1.17, COLOR.cyan, R * (.35 + .1 * i)); g.fx.deflect(this, R); }
      n = g.radialHit(c, R, h, a.force); g.slowmo(.25, .45);
    } else if (this.pok) { // ทุบพื้น ปล่อยแรงที่เก็บไว้ตอนตั้งการ์ด
      const k = this.charge / 100, R = lerp(3, 5.4, k), at = this.pos.clone().addScaledVector(f, .6);
      h.damage += 46 * k; h.knock = true; this.charge = 0;
      g.audio.at('slam', this.pos, 1, lerp(1.1, .8, k)); g.fx.shockwave(at, COLOR.orange, R, .5); g.fx.debris(at.clone().setY(.2), 6 + Math.round(8 * k), .4, 6.2);
      n = g.radialHit(c.addScaledVector(f, .6), R, h, a.force);
    } else { // คลื่นลม ผลักเป็นกรวย ปัดกระสุน เติมแรงให้ปกป้องที่ตั้งการ์ดอยู่
      g.audio.at('wave', this.pos, .9);
      for (let i = 0; i < 3; i++) g.fx.slash(c.clone().addScaledVector(f, .7 + 1.3 * i).setY(this.pos.y + .63), this.yaw, COLOR.cyan, 2 + 1.1 * i);
      g.fx.deflect(this, 6.2); n = g.radialHit(c, 6.2, h, a.force, f, .45);
      const p = g.partner(this), to = V().subVectors(p.pos, this.pos);
      if (p.st.blocking && Math.hypot(to.x, to.z) < 6.2 && flat(to).dot(f) > .45) { p.charge = Math.min(100, p.charge + 45); p.flashColor(COLOR.orange, .8); g.addTeamwork(8, 'ลมส่งแรง!', p.aim()); }
    }
    g.cam.shake(a.shake);
    if (n) { this.hitstop(a.stop); g.notifyHeroHit(this, null, h.damage, n); }
  }
  shoot() {
    const g = this.game, a = this.attack; if (!a) return;
    const t = this.lock ?? (this.isPlayer() ? this.findTarget(26, g.cam.forward()) : this.aiTarget);
    const from = this.bone.hand_r.getWorldPosition(V()).addScaledVector(this.fwd(), .25), dir = this.fwd();
    if (t) { dir.subVectors(t.aim(), from); this.face(dir); }
    g.fx.launch(this, 'heroes', from, dir, { ...this.hit(a.damage), force: a.force, stop: a.stop }, 27, COLOR.cyan, 1, t); g.audio.at('shoot', from, .6);
  }
  onHitLanded(h, t, a) {
    const g = this.game;
    g.fx.impact(h.point, flat(h.push), this.color, h.damage / 16); g.audio.at(h.damage > 17 ? 'hit_heavy' : 'hit_light', h.point, .8); g.cam.shake(a.shake);
    if (this.pok && this.charge > 5 && a.name === 'P_Skill1') {
      const extra = { ...this.hit(this.charge * .4), point: h.point, push: h.push, knock: true }; this.charge = 0;
      t.receive(extra); g.fx.shockwave(this.pos.clone().addScaledVector(this.fwd(), .8), COLOR.orange, 2.6, .35);
    }
    if (!t.isProp) g.notifyHeroHit(this, t, h.damage, 1);
  }

  // ---- รับการโจมตี
  receive(h) {
    const g = this.game, now = g.time;
    if (!this.alive() || !g.fighting()) return false;
    if (this.st.invincible) {
      if (this.st.dodging && now - this.lastPerfect > .6) {
        this.lastPerfect = now; g.addSync(10); g.hud.float(this.aim().setY(this.pos.y + 1.8), 'หลบเฉียด!', 'cyan', 1.1);
        if (this.isPlayer()) g.slowmo(.3, .35);
      }
      return false;
    }
    const to = h.by ? flat(V().subVectors(h.by.pos, this.pos)) : flat(h.push).negate();
    if (this.st.blocking && this.fwd().dot(to) > .2 && !h.unblockable) {
      const perfect = now - this.blockStart < PERFECT;
      if (this.pok) this.charge = Math.min(100, this.charge + h.damage * 1.7 * (perfect ? 1.8 : 1));
      g.audio.at('block', this.pos, .9, perfect ? 1.35 : 1); g.fx.impact(h.point ?? this.aim(), to, perfect ? COLOR.white : COLOR.gold, perfect ? 1.8 : 1); this.hitstop(perfect ? .12 : .05);
      if (perfect) { g.addSync(8); g.hud.float(this.aim().setY(this.pos.y + 1.8), 'การ์ดเป๊ะ!', 'gold', 1.2); h.by?.stagger?.(45); return true; }
      this.hp = Math.max(1, this.hp - h.damage * CHIP);
      if (this.spend(h.damage * 1.1)) { this.play('BlockHit', 'busy'); if (h.push) { this.vel.x = h.push.x * .35; this.vel.z = h.push.z * .35; } return true; }
      this.stamina = 0; this.st.blocking = false; this.wantsBlock = false; g.hud.float(this.aim(), 'การ์ดแตก', 'red', 1.1);
    }
    const taken = h.damage * (this.unleashed ? 1.15 : 1) * (this.isPlayer() ? 1 : .55);
    if (!this.applyHit(h, taken)) return false;
    this.flashColor(COLOR.red, .8); this.ult = false; this.st.blocking = false;
    if (this.pok) this.charge = Math.min(100, this.charge + h.damage * .4);
    g.audio.at('hit_heavy', this.pos, .7, .85); g.notifyHeroHurt(this, taken);
    return true;
  }
  onDeath() { this.lock = null; this.reviveProgress = 0; this.ult = false; this.game.notifyHeroDown(this); }
  getUp() {
    this.revive(.45); this.recoil = Math.min(this.recoil, 40); this.reviveProgress = 0; this.play('GetUp', 'downed');
    this.game.audio.at('rescue', this.pos, .9); this.game.fx.shockwave(this.pos, COLOR.cyan, 2, .5);
  }

  // ---- ทุกเฟรม
  baseAnimation() {
    if (this.exhaust > 0 && this.ground && Math.hypot(this.vel.x, this.vel.z) < .25) return this.base('Exhausted');
    this.locomotion();
  }
  tickPower(dt) {
    if (this.recoil >= 100 && this.alive() && !this.ult) this.overload();
    this.recoil = Math.max(0, this.recoil - dt * (this.game.time - this.lastAttack > 1.2 ? 9 : 3)); this.charge = Math.max(0, this.charge - dt * 1.2); this.exhaust = Math.max(0, this.exhaust - dt);
    const k = this.recoil / 100; // ไฟปลอกข้อมือ: ฟ้า → ส้ม → แดงกะพริบ
    if (this.st.suppressed) { if (!this.st.busy) this.glow(BAND_IDLE, 1); }
    else if (k > .7) this.glow(COLOR.red, 1.6 + Math.sin(this.game.time * 14));
    else this.glow(_band.copy(COLOR.cyan).lerp(COLOR.orange, clamp(k * 1.6, 0, 1)), 1.3 + k + this.charge / 80);
  }
  think(dt) {
    const g = this.game;
    this.tickPower(dt);
    if (!this.alive()) return;
    if (this.lock && (!this.lock.targetable() || this.dist(this.lock) > 26)) this.lock = this.findTarget(13, this.fwd());
    const act = this.st.attacking || this.st.dodging;
    this.st.blocking = (this.wantsBlock && (!this.isPlayer() || g.playable()) && !this.locked() && !act && this.ground) || (this.wantsBlock && this.st.blocking && !!this.st.busy);
    if (this.isPlayer()) this.playerInput(dt); else this.companion(dt);
    const focus = this.isPlayer() ? this.lock : this.aiTarget, strafe = focus && !this.sprint && !this.st.dodging;
    this.orient = !strafe && !this.st.attacking && !this.st.dodging;
    if (strafe && !this.st.attacking && !this.locked()) this.face(_v.subVectors(focus.pos, this.pos), dt, 12.6);
    this.maxSpeed = this.exhaust > 0 ? 1.1 : this.st.blocking ? .95 : this.sprint && this.stamina > 1 ? SPRINT : strafe ? STRAFE * (this.isPlayer() ? 1.35 : 1) : RUN;
  }
  playerInput(dt) {
    const g = this.game;
    if (!g.playable()) { this.input.set(0, 0, 0); this.sprint = false; return; }
    this.wish.copy(this.input);
    if (this.sprint && g.fighting() && Math.hypot(this.vel.x, this.vel.z) > 5) this.stamina = Math.max(0, this.stamina - dt * 32);
    // ท่าจบจังหวะแล้วกดเดิน = ออกจากท่าได้เลย ไม่ต้องรอแอนิเมชันจบ
    if (this.st.combo && this.input.lengthSq() > .25 && !this.buffered && this.mont && (this.st.attacking || this.st.dodging || this.st.busy) && this.mont.t > (this.mont.clip.combo?.[0] ?? 0) + .14) this.cancel(.18);
  }

  /** คู่หู AI: ตามผู้เล่น ช่วยสู้ หลบท่าง้าง ช่วยชุบ และไม่ใช้พลังจน Overload */
  companion(dt) {
    const g = this.game, lead = g.partner(this), go = (v, k = 1) => this.wish.copy(flat(v)).multiplyScalar(k);
    this.input.set(0, 0, 0);
    if (!g.playable()) { this.wantsBlock = false; return; }
    this.aiThink -= dt; this.aiPause -= dt; this.sprint = false;
    if (!lead.alive()) {
      this.aiTarget = null; this.wantsBlock = false; const D = this.dist(lead); this.sprint = D > 2.6;
      if (D > 1.05 && !this.locked()) go(g.steer(this, V().subVectors(lead.pos, this.pos)));
      return;
    }
    if (this.aiThink <= 0) {
      this.aiThink = rand(.3, .6); this.aiStrafe = Math.random() < .5 ? 1 : -1;
      let t = g.fighting() ? this.findTarget(15, V().subVectors(lead.pos, this.pos)) : null;
      if (lead.lock && Math.random() < .7) t = lead.lock;
      this.aiTarget = t && dist2(t.pos, lead.pos) < 17 ? t : null;
    }
    if (this.aiTarget && !this.aiTarget.targetable()) this.aiTarget = null;
    const T = this.aiTarget;
    if (!T) {
      this.wantsBlock = false;
      const slot = lead.pos.clone().addScaledVector(lead.fwd(), -1.3).addScaledVector(lead.right(), 1.5), to = V().subVectors(slot, this.pos), D = Math.hypot(to.x, to.z);
      if (D > 28) { g.world.resolve(slot, .4); this.warp(slot, lead.yaw); return; }
      if (D > 1.3 && !this.locked()) { this.sprint = D > 7; go(g.steer(this, to), clamp(D / 3.2, .35, 1)); }
      return;
    }
    const to = V().subVectors(T.pos, this.pos), D = Math.hypot(to.x, to.z), threat = T.telegraph && T.dist(this) < 3.3 * T.size;
    const was = this.wantsBlock; this.wantsBlock = !!threat && this.pok && !T.boss;
    if (this.wantsBlock && !was) this.blockStart = g.time - 1; // AI ไม่ได้การ์ดเป๊ะฟรี ๆ
    if (this.locked() || this.wantsBlock) return;
    if (threat && this.aiPause < .25) { this.input.copy(flat(flat(to).negate().addScaledVector(this.right(), this.aiStrafe))); this.execute('dodge'); this.input.set(0, 0, 0); this.aiPause = .8; return; }
    const reach = 1.5 + .6 * T.size, high = T.pos.y - this.pos.y > 1.3;
    if (this.aiPause <= 0) {
      if (!this.pok && D > 3.2 && D < 13 && this.recoil < 60) { this.execute('skill1'); this.aiPause = rand(.7, 1.5); return; }
      if (D < reach) {
        if (high) { this.execute(this.ground ? 'jump' : 'light'); this.aiPause = this.ground ? .9 : .22; return; }
        if (this.recoil < 45 && Math.random() < .16) { this.execute('skill2'); this.aiPause = 1.6; }
        else { this.execute(this.combo === 2 && Math.random() < .4 ? 'heavy' : 'light'); this.aiPause = this.combo === 3 ? rand(.9, 1.6) : .05; }
        return;
      }
      if (this.pok && D > 3.8 && D < 6.2 && this.recoil < 50 && !high) { this.execute('skill1'); this.aiPause = 1.8; return; }
    }
    if (!this.st.attacking) {
      const want = !this.pok && this.aiPause > 0 ? 5.2 : reach * .8;
      if (D > want) { this.sprint = D > 7.5; go(g.steer(this, to)); } else if (this.aiPause > .2) go(this.right().multiplyScalar(this.aiStrafe), .7);
    }
  }
}
