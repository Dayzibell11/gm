// ผู้กำกับเกม: ลำดับเรื่อง บทสนทนา คะแนน และกติกาการสู้
import { V, clamp, lerp, rand, pick, flat, dist2, money, COLOR, damp } from './util.js';
import { Fx } from './fx.js';
import { Hero } from './hero.js';
import { Robot, Drone, Npc } from './enemies.js';

const BUDGET = 420000, LAST_WAVE = 3, SAVE = 'ava-first-pulse-1';
const NPCS = [
  { id: 'gear', mark: 'npc_gear', name: 'ไออุ่น · Gear Lab', look: 'min', hair: [2.6, .9, .7], shirt: [1, .82, .55], size: .97 },
  { id: 'intel', mark: 'npc_intel', name: 'ธีร์ · Intel', look: 'pokpong', hair: [.55, .6, .9], shirt: [.72, .82, 1], size: .98 },
  { id: 'media', mark: 'npc_media', name: 'ภูมิ · Media', look: 'pokpong', hair: [2.2, 1.6, .7], shirt: [1, .75, .85], size: 1.03 },
  { id: 'zero', mark: 'npc_zero', name: 'เก้า · Zero Pulse', look: 'min', hair: [.35, .35, .4], shirt: [.62, .62, .66], size: 1.02 },
  { id: 'gate', mark: 'gate', name: 'ครูวายุ · ผู้คุมสอบ', look: 'pokpong', hair: [1.9, 2, 2.2], shirt: [.4, .45, .6], size: 1.08 },
];
const UPGRADES = [['vent', 'ตัวระบายคลื่น', 'Recoil สะสมช้าลง 12% ต่อระดับ'], ['plate', 'แผ่นรับแรง', 'พลังชีวิต +15 ทั้งคู่'], ['cell', 'แบตเตอรี่ความอึด', 'ความอึด +15 ทั้งคู่'], ['chip', 'ชิปประสาน', 'เกจซิงก์ขึ้นเร็วขึ้น 20% ต่อระดับ']];
const ENDINGS = { end_public: 'ความจริงออกอากาศ', end_keep: 'ไพ่ที่ยังไม่เปิด', end_bureau: 'ส่งให้สำนักงาน' };
const newSave = () => ({ credits: 0, trust: 50, difficulty: 0, cleared: false, intro: false, best: '', ending: '', flags: {}, upgrades: {}, factions: {} });

export class Game {
  constructor(view, world, assets, clips, audio) {
    Object.assign(this, { view, world, assets, clips, audio }); world.game = this;
    this.fx = new Fx(this); this.time = 0; this.heroes = []; this.enemies = []; this.npcs = []; this.civs = []; this.waves = []; this.links = new Map(); this.markers = [];
    this.stage = 'title'; this.menu = null; this.scale = 1; this.slowLeft = 0; this.fade = 1; this.fadeDir = 0; this.sync = 0; this.teamwork = 0; this.trust = 50; this.cost = 0; this.viewers = 2013480; this.comboHits = 0; this.comboTime = 0;
    this.flow = 0; this.chatCool = 0; this.idleChat = 5; this.boss = null; this.objective = ''; this.prompt = ''; this.promptK = 0; this.interactHeld = false; this.menuAt = 0; this.hurt = 0; this.orbit = 0; this.lowDetail = false;
    this.loadSave();
  }

  // ---- เซฟ (อยู่ในเบราว์เซอร์ของผู้เล่น)
  loadSave() {
    this.hasSave = false; this.save = newSave();
    try { const s = JSON.parse(localStorage.getItem(SAVE)); if (s) { this.save = { ...newSave(), ...s }; this.hasSave = true; } } catch { /* โหมดส่วนตัวใช้เซฟไม่ได้ */ }
  }
  store() { try { localStorage.setItem(SAVE, JSON.stringify(this.save)); this.hasSave = true; } catch { /* เล่นต่อได้ แต่ไม่จำ */ } }

  start() {
    this.world.enter('campus'); this.heroes = [new Hero(this, 'pokpong'), new Hero(this, 'min')]; this.player = this.heroes[0]; this.trust = this.save.trust;
    this.place('campus', true); this.showTitle();
  }

  // ---- คำถามสถานะ
  playable() { return !this.menu && this.fadeDir <= 0 && this.stage !== 'title' && this.stage !== 'result'; }
  fighting() { return this.playable() && this.stage !== 'campus'; }
  enemiesAlive() { let n = 0; for (const e of this.enemies) if (e.targetable()) n++; return n; }
  partner(h) { return this.heroes[0] === h ? this.heroes[1] : this.heroes[0]; }
  aggro() { return this.stage === 'rescue' ? 17 : 1000; }
  attackTurn(who) { if (who === this.boss) return true; let busy = 0; for (const e of this.enemies) if (e !== who && e.st.attacking) busy++; return busy < (this.stage === 'boss' ? 1 : 2); }
  difficulty() { return 1 + .28 * this.save.difficulty; }
  hittables(team) { const out = team === 'heroes' ? this.enemies.filter((e) => e.targetable()) : this.heroes.filter((h) => h.targetable()); for (const p of this.world.area.props) if (p.alive) out.push(p); return out; }

  radialHit(c, R, h, force, cone = null, dot = -1) {
    let n = 0;
    for (const t of this.hittables(h.team)) {
      const a = t.aim(), d = V(a.x - c.x, 0, a.z - c.z), D = t.isProp ? t.distTo(c.x, c.z) : Math.max(0, d.length() - t.radius); if (D > R || Math.abs(a.y - c.y) > R) continue;
      d.normalize(); if (cone && d.dot(cone) < dot) continue;
      const k = lerp(1, .55, clamp(D / R, 0, 1)); if (t.receive({ ...h, damage: h.damage * k, push: d.multiplyScalar(force * k), point: a })) n++;
    }
    return n;
  }
  /** เลี่ยงกำแพงและไม่ซ้อนกันเอง */
  steer(who, to) {
    const d = flat(to), o = V(), side = who.side ?? 1, w = this.world; let best = d;
    for (const a of [0, 35, -35, 70, -70, 105, -105]) {
      o.copy(d).applyAxisAngle(V(0, 1, 0), a * side * Math.PI / 180); let ok = true;
      for (const s of [.7, 1.4, 2.1]) { const x = who.pos.x + o.x * s, z = who.pos.z + o.z * s; if (w.area.dist(x, z) < who.radius * .9 || w.area.props.some((p) => p.alive && p.height > .5 && p.distTo(x, z) < who.radius * .8)) { ok = false; break; } }
      if (ok) { best = o.clone(); break; }
    }
    if (!who.isHero) for (const e of this.enemies) { if (e === who || !e.targetable()) continue; const D = who.dist(e); if (D < 2.1 && D > .01) best = best.clone().add(V((who.pos.x - e.pos.x) / D, 0, (who.pos.z - e.pos.z) / D).multiplyScalar((1 - D / 2.1) * 1.2)); }
    return flat(best);
  }

  // ---- เครื่องมือ
  fadeThen(fn) { this.fadeFn = fn; this.fadeDir = 1; }
  clearActors() { for (const l of [this.enemies, this.npcs, this.civs]) { for (const a of l) if (!a.gone) a.remove(); l.length = 0; } this.fx.clear(); this.links.clear(); this.waves = []; this.markers = []; this.boss = null; this.comboHits = 0; this.prompt = ''; this.flow = 0; }
  control(h) { const old = this.player; this.player = h; if (old && old !== h) { old.wantsBlock = old.sprint = false; old.st.blocking = false; old.lock = null; old.aiTarget = null; } h.aiTarget = null; h.wantsBlock = false; }
  place(area, locked) {
    for (const h of this.heroes) h.reset(locked);
    this.control(this.heroes[0]); const a = this.world.mark('start'), b = this.world.mark('partner'); this.heroes[0].warp(a.pos, a.yaw); this.heroes[1].warp(b.pos, b.yaw);
  }
  spot(mark, spread) { const p = this.world.mark(mark).pos, a = rand(0, 6.28), r = Math.sqrt(Math.random()) * spread; p.x += Math.cos(a) * r; p.z += Math.sin(a) * r; this.world.resolve(p, .6); return p; }
  spawnBot(at, rank) { const r = new Robot(this, false, rank, this.difficulty()); this.world.resolve(at, r.radius); r.pos.copy(at).setY(1.3); r.ground = false; r.face(V().subVectors(this.player.pos, at)); this.enemies.push(r); this.fx.shockwave(at, COLOR.cyan, 1.9, .5); }
  spawnDrone(at) { this.enemies.push(new Drone(this, at, this.difficulty())); }

  // ---- ลำดับเรื่อง
  showTitle() {
    this.stage = 'title'; this.cam.cine = true; for (const h of this.heroes) h.yaw = 0; if (this.fade > 0) this.fadeDir = -1; this.audio.playMusic('bgm_campus');
    const s = this.save, go = (fn) => () => { this.closeMenu(); this.fadeThen(fn); }, items = [];
    if (this.hasSave) items.push({ text: 'เล่นต่อ', pick: go(() => this.enterCampus()) });
    items.push({ text: this.hasSave ? 'เริ่มใหม่' : 'เริ่มเกม', detail: this.hasSave ? 'ลบเซฟเดิม' : '', pick: () => { this.save = newSave(); this.trust = 50; this.store(); this.closeMenu(); this.fadeThen(() => this.enterCampus()); } });
    if (s.cleared) items.push({ text: 'ท้าสอบสนาม 07', detail: `ระดับ ${s.difficulty + 1}`, pick: go(() => this.startExam()) });
    items.push({ text: 'วิธีเล่น', pick: () => this.openHelp(() => this.showTitle()) });
    this.openMenu('title', { body: 'โรงเรียนเตรียมผู้พิทักษ์อารยะ', items });
  }
  enterCampus() {
    this.clearActors(); this.stage = 'campus'; this.world.enter('campus'); this.view.setMood(0); this.place('campus', true); this.audio.playMusic('bgm_campus'); this.trust = this.save.trust; this.cam.release(0);
    for (const n of NPCS) {
      const m = this.world.mark(n.mark), teacher = n.id === 'gate'; let yaw = m.yaw;
      if (teacher) { m.pos.x -= 2.4; m.pos.z -= 1.2; yaw = 2.62; }
      this.npcs.push(new Npc(this, { ...n, pos: m.pos, yaw })); if (teacher) this.markers = [m.pos.clone().setY(2.7)];
    }
    this.objective = this.save.cleared ? 'คุยกับครูวายุที่ประตูสนามซ้อมเพื่อสอบซ้ำ' : 'ไปหาครูวายุที่ประตูสนามซ้อม (แวะคุยกับคนอื่นก่อนได้)';
    const hi = () => this.hud.banner('โรงเรียน AVA', 'ปลอกข้อมือยังล็อกอยู่ ห้ามใช้พลังนอกสนามซ้อม');
    if (this.save.intro) hi(); else this.talk('intro', () => { this.save.intro = true; this.store(); hi(); });
  }
  startExam() {
    this.clearActors(); this.stage = 'rescue'; this.rescued = 0; this.wave = 0; this.sync = 25; this.teamwork = 20; this.cost = 0; this.bossMid = false; this.trust = this.save.trust; delete this.save.flags.unleashed; delete this.save.flags.together;
    this.world.enter('town'); this.view.setMood(0); this.place('town', false); this.audio.playMusic('bgm_town', .6); this.cam.release(0);
    for (let i = 1; i <= 4; i++) {
      const m = this.world.mark('civ' + i), inn = flat(m.pos).negate();
      this.civs.push(new Npc(this, { id: 'civ' + i, name: 'พลเรือนจำลอง', look: i % 2 ? 'pokpong' : 'min', hair: [.5, 1.4, 1.5], shirt: [.45, .95, 1.1], size: .9 + .03 * i, pos: m.pos, yaw: m.yaw, civilian: true }));
      this.spawnBot(m.pos.clone().addScaledVector(inn, 4.2).add(V(inn.z, 0, -inn.x).multiplyScalar(1.2)), i === 4 ? 1 : 0); if (i === 2 || i === 3) this.spawnDrone(m.pos.clone().addScaledVector(inn, 5));
    }
    this.objective = 'อพยพพลเรือนจำลอง  0/4';
    this.talk('exam_start', () => this.hud.banner('สนาม 07 · เมืองร้างจำลอง', 'ปลอกข้อมือปลดล็อก อพยพพลเรือน 4 ราย'));
  }
  startWave(i) {
    this.stage = 'waves'; this.wave = i; this.objective = `คุมพื้นที่สี่แยก  ระลอก ${i}/${LAST_WAVE}`; this.hud.banner(`ระลอก ${i}`, i === LAST_WAVE ? 'หุ่นชั้นสูงกำลังมา' : 'คุมพื้นที่ อย่าให้ทีมแตก', 2);
    const bot = (g, r) => this.spawnBot(this.spot('e' + g, 2), r), fly = (g) => this.spawnDrone(this.spot('e' + g, 2));
    if (i === 1) { bot(1, 0); bot(2, 0); bot(4, 0); } else if (i === 2) { bot(1, 0); bot(3, 1); fly(2); fly(4); } else { bot(1, 2); bot(2, 0); bot(4, 1); fly(3); }
  }
  startBoss() {
    this.clearActors(); this.stage = 'boss'; this.bossMid = false; this.world.enter('stadium'); this.view.setMood(1); const keep = this.sync; this.place('stadium', false); this.sync = Math.max(keep, 40); this.audio.playMusic('bgm_boss', .7); this.cam.release(0);
    const m = this.world.mark('boss'), b = this.boss = new Robot(this, true, 3, this.difficulty()); b.pos.copy(m.pos); b.yaw = m.yaw; this.enemies.push(b); b.roar();
    this.objective = 'หยุด KERBEROS ก่อนมันพังอัฒจันทร์'; this.hud.banner('KERBEROS', 'อาวุธที่สร้างจากข้อมูลปลอกข้อมือของนักเรียนทุกรุ่น', 3.4); this.chat('boss', true);
  }
  midBoss() {
    this.bossMid = true;
    this.talk('boss_mid', () => {
      if (this.save.flags.unleashed) { const p = this.heroes[0]; p.unleash(true); p.charge = 100; p.st.suppressed = false; this.hud.banner('ปลดปลอก', 'แรงขึ้นมาก แต่ Recoil พุ่งเกือบสองเท่า'); }
      else { this.sync = 100; for (const h of this.heroes) { h.recoil = 0; h.heal(h.maxHp * .4); } this.hud.banner('ซิงก์เต็ม', 'ปล่อยท่าไม้ตายพร้อมคู่หูได้เลย'); }
      this.boss?.phase2(); this.spawnBot(this.spot('e1', .8), 0); this.spawnDrone(this.spot('e2', .8));
    });
  }
  showResult() {
    this.stage = 'result'; this.view.setMood(0); const s = this.save, r = this.result = {};
    r.collateral = Math.round(100 * clamp(1 - this.cost / BUDGET, 0, 1)); r.teamwork = Math.round(this.teamwork); r.trust = Math.round(this.trust); r.total = Math.round(r.collateral * .34 + r.teamwork * .33 + r.trust * .33);
    r.rank = r.total >= 88 ? 'S' : r.total >= 75 ? 'A' : r.total >= 60 ? 'B' : r.total >= 45 ? 'C' : 'D'; r.reward = 150 + r.total * 5; r.ending = ENDINGS[s.ending] ?? '-'; r.cost = this.cost;
    s.credits += r.reward; s.trust = clamp(lerp(s.trust, this.trust, .6), 20, 85); s.cleared = true; if ('DCBAS'.indexOf(r.rank) > 'DCBAS'.indexOf(s.best || '-')) s.best = r.rank; this.store(); this.audio.ui('cheer', .8);
    for (const e of this.enemies) if (!e.gone) e.remove(); this.enemies.length = 0; this.boss = null;
    this.place('stadium', false); for (const h of this.heroes) h.play(h.prefix + '_Victory', 'busy'); this.frameSpeaker('');
    this.openMenu('result', { title: 'ผลการสอบภาคสนาม', items: [
      { text: 'กลับโรงเรียน', pick: () => { this.closeMenu(); this.fadeThen(() => this.enterCampus()); } },
      { text: 'สอบซ้ำ ระดับยากขึ้น', pick: () => { s.difficulty = Math.min(s.difficulty + 1, 5); this.store(); this.closeMenu(); this.fadeThen(() => this.startExam()); } }] });
  }
  fail() {
    this.audio.ui('fail', .9);
    this.openMenu('fail', { title: 'ทีมล้มทั้งคู่', body: 'ครูวายุสั่งหยุดหุ่นทั้งสนาม พักหายใจแล้วเริ่มช่วงนี้ใหม่ได้', items: [
      { text: 'ลองช่วงนี้อีกครั้ง', pick: () => { this.closeMenu(); this.fadeThen(() => this.retry()); } }, { text: 'กลับโรงเรียน', pick: () => { this.closeMenu(); this.fadeThen(() => this.enterCampus()); } }] });
  }
  retry() {
    this.trust = Math.max(20, this.trust - 4);
    if (this.stage === 'boss') this.startBoss(); else if (this.stage === 'waves') { const w = Math.max(1, this.wave); this.clearActors(); this.world.restore(); this.place('town', false); this.cam.release(0); this.startWave(w); } else this.startExam();
  }

  // ---- เหตุการณ์จากการต่อสู้
  notifyHeroHit(h, t, damage, hits) {
    this.addSync(damage * .16);
    if (h === this.player) { const was = Math.floor(this.comboHits / 12); this.comboHits += hits; this.comboTime = 2.6; if (Math.floor(this.comboHits / 12) > was) { this.addTrust(1); this.chat('good'); } }
    if (!t) return;
    const m = this.links.get(t) ?? { linked: -9 };
    if (m.hero && m.hero !== h && this.time - m.time < 1.5 && this.time - m.linked > 4) { m.linked = this.time; this.addTeamwork(4, 'ประสาน!', t.aim().add(V(0, .9, 0))); }
    m.hero = h; m.time = this.time; this.links.set(t, m);
  }
  notifyHeroHurt(h, damage) { if (h === this.player) { this.hurt = 1; this.comboHits = 0; if (damage > 14) this.chat('hurt'); } }
  notifyHeroDown(h) { this.addTrust(-4); this.chat('hurt', true); if (h === this.player && this.partner(h).alive()) { this.swap(true); this.hud.toast('คู่หูล้ม! เข้าไปใกล้แล้วกดช่วยค้างไว้'); } }
  notifyOverload(h) { this.addTrust(-5); this.teamwork = Math.max(0, this.teamwork - 4); this.hud.float(h.aim().add(V(0, .7, 0)), 'OVERLOAD', 'red', 1.5); this.chat('overload', true); if (h === this.player) this.hud.toast('Recoil เต็ม ปลอกข้อมือช็อต พักสกิลเมื่อแถบเป็นสีแดง'); }
  notifyEnemyDown(e) {
    this.addTrust(.8); this.addSync(6); this.chat('good');
    if (e === this.boss) { this.slowmo(.2, 1.4); this.hud.banner('KERBEROS หยุดทำงาน', '', 3); for (const x of this.enemies) if (x !== e && !x.gone) x.remove(); this.enemies = [e]; this.fx.clear(); this.flow = 3.6; }
    else if (this.stage === 'waves' && !this.enemiesAlive()) { this.slowmo(.3, .6); this.flow = 2.2; }
  }
  addCollateral(cost, by, at) {
    if (this.stage === 'campus') { this.addTrust(-2); this.hud.float(at, '-฿' + money(cost), 'red', 1.1); return; }
    const c = by?.isHero ? cost : Math.round(cost / 2); this.cost += c; this.addTrust(-clamp(c / 12000, 0, 4)); this.hud.float(at, '-฿' + money(c), 'red', c > 20000 ? 1.5 : 1); if (c > 8000) this.chat('damage');
  }
  addTeamwork(v, label, at) { this.teamwork = clamp(this.teamwork + v, 0, 100); this.addSync(v * 1.2); this.addTrust(v * .15); this.hud.float(at, label, 'cyan', 1.2); }
  addSync(v) { const old = this.sync; this.sync = clamp(old + v * (1 + .2 * (this.save.upgrades.chip ?? 0)), 0, 100); if (old < 100 && this.sync >= 100) { this.audio.ui('charge', .6); this.hud.toast('ซิงก์เต็ม ปล่อยท่าไม้ตายได้'); } }
  addTrust(v) { this.trust = clamp(this.trust + v, 0, 100); this.viewers = Math.max(300000, this.viewers + Math.round(v * 9000)); }
  bandAlarm() { this.addTrust(-2); this.hud.toast('ปลอกข้อมือล็อกอยู่! ใช้พลังในที่สาธารณะไม่ได้'); }
  groundWave(c, R, hit, speed) { this.waves.push({ c: c.clone(), R, hit, speed, age: 0, done: new Set() }); for (const p of this.world.area.props) if (p.alive && p.distTo(c.x, c.z) < R * .5) p.receive({ ...hit, damage: hit.damage * 2, push: flat(V().subVectors(p.pos, c)).multiplyScalar(6) }); }
  slowmo(scale, seconds) { this.slowLeft = Math.max(this.slowLeft, seconds); this.scale = scale; }
  chat(kind, force) { if (this.chatCool > 0 && !force) return; this.chatCool = 1.6; const s = this.assets.story; this.hud.chat(pick(s.users), pick(s.chat[kind])); }

  // ---- เมนู
  openMenu(kind, { title = '', body = '', items, index = 0 }) { this.menu = { kind, title, body, items, index: clamp(index, 0, items.length - 1) }; this.menuAt = performance.now(); this.interactHeld = false; this.input?.free(); this.hud.showMenu(this.menu); }
  closeMenu() { this.menu = null; this.menuAt = performance.now(); this.paused = false; this.hud.showMenu(null); this.input?.grab(); }
  menuMove(d) { const m = this.menu; if (!m || m.items.length < 2) return; m.index = (m.index + d + m.items.length) % m.items.length; this.hud.selectMenu(m.index); this.audio.ui('ui_move', .4); }
  menuConfirm() { if (this.menu && performance.now() - this.menuAt > 200) this.menuPick(this.menu.index); }
  menuPick(i) {
    const m = this.menu, it = m?.items[i]; if (!it || this.fadeDir > 0) return;
    if (m.kind === 'dialogue' && !this.hud.speechDone()) { this.hud.finishSpeech(); return; }
    if (it.disabled) { this.audio.ui('ui_back', .5); return; }
    this.audio.ui('ui_ok', .45); it.pick();
  }
  togglePause() { if (this.menu?.kind === 'pause') this.closeMenu(); else if (this.playable()) this.openPause(); }
  toggleMute() { this.audio.setMuted(!this.audio.muted); this.hud.toast(this.audio.muted ? 'ปิดเสียง' : 'เปิดเสียง'); }
  openPause(index = 0) {
    this.paused = true;
    const items = [{ text: 'เล่นต่อ', pick: () => this.closeMenu() }, { text: 'วิธีเล่น', pick: () => this.openHelp(() => this.openPause(1)) },
      { text: this.audio.muted ? 'เสียง: ปิด' : 'เสียง: เปิด', pick: () => { this.audio.setMuted(!this.audio.muted); this.openPause(2); } },
      { text: `ความไวกล้อง: ${this.input.sens.toFixed(2).replace(/0$/, '')}`, pick: () => { this.input.sens = this.input.sens >= 2 ? .5 : this.input.sens + .25; this.openPause(3); } },
      { text: `ภาพ: ${['อัตโนมัติ', 'ประหยัด', 'คมชัด'][this.gfx ?? 0]}`, pick: () => { this.setGfx(((this.gfx ?? 0) + 1) % 3); this.openPause(4); } }];
    if (this.stage !== 'campus') items.push({ text: 'เริ่มช่วงนี้ใหม่', pick: () => { this.closeMenu(); this.fadeThen(() => this.retry()); } }, { text: 'กลับโรงเรียน', detail: 'ผลสอบรอบนี้จะหาย', pick: () => { this.closeMenu(); this.fadeThen(() => this.enterCampus()); } });
    this.openMenu('pause', { title: 'พักเกม', items, index });
  }
  setGfx(i) { this.gfx = i; const v = this.view; v.fixedQuality = i > 0; v.quality = i === 1 ? .6 : 1; v.sun.castShadow = i !== 1; v.resize(); }
  openHelp(back) { this.openMenu('help', { title: 'วิธีเล่น', items: [{ text: 'กลับ', pick: back }] }); }
  openShop() {
    const s = this.save, keep = this.menu?.kind === 'shop' ? this.menu.index : 0;
    const items = UPGRADES.map(([id, name, text]) => {
      const lv = s.upgrades[id] ?? 0, price = 200 * (lv + 1);
      return { text: `${name}  ระดับ ${lv}/3`, detail: lv >= 3 ? 'เต็มแล้ว' : `${text}  ·  ${price} เครดิต`, disabled: lv >= 3 || s.credits < price, pick: () => { s.credits -= price; s.upgrades[id] = lv + 1; this.store(); for (const h of this.heroes) h.setup(); this.openShop(); } };
    });
    items.push({ text: 'พอแค่นี้', pick: () => { this.cam.release(.35); this.closeMenu(); } });
    this.openMenu('shop', { title: 'Gear Lab', body: `เครดิต  ${money(s.credits)}`, items, index: keep });
  }

  // ---- บทสนทนา
  talk(id, done) {
    const lines = this.assets.story.dialogues[id]; if (!lines?.length) { done?.(); return; }
    for (const e of this.enemies) if (e.st.attacking) { e.cancel(); e.vel.set(0, 0, 0); } this.lines = lines; this.line = 0; this.dialogue = id; this.talkDone = done; for (const h of this.heroes) { h.st.blocking = h.wantsBlock = false; h.vel.x = h.vel.z = 0; if (h.st.busy) h.cancel(); }
    this.showLine();
  }
  showLine() {
    const l = this.lines[this.line], items = l.choices.map((c) => ({ text: c.text, pick: () => this.choose(c) })); if (!items.length) items.push({ text: 'ต่อไป', pick: () => this.advance() });
    this.frameSpeaker(l.who); for (const n of this.npcs) n.talking = n.name === l.who; this.openMenu('dialogue', { title: l.who, body: l.text, items });
  }
  advance() {
    if (++this.line < this.lines.length) return this.showLine();
    this.save.flags['talk_' + this.dialogue] = true; for (const n of this.npcs) n.talking = false; this.closeMenu(); this.cam.release(.45); const d = this.talkDone; this.talkDone = null; d?.();
  }
  choose(c) {
    const seen = 'talk_' + this.dialogue, repeat = this.stage === 'campus' && this.save.flags[seen]; // คุยซ้ำได้ แต่ได้ผลครั้งเดียว
    for (const [k, v] of Object.entries(c.fx ?? {})) if (!repeat || k === 'flag') this.effect(k, v);
    if (c.next === '@shop') { this.save.flags[seen] = true; this.save.trust = this.trust; for (const n of this.npcs) n.talking = false; return this.openShop(); }
    if (c.next === '@exam') { if (this.dialogue === 'after') this.save.difficulty = Math.min(this.save.difficulty + 1, 5); this.save.trust = this.trust; this.store(); this.closeMenu(); return this.fadeThen(() => this.startExam()); }
    if (c.next) { if (c.next.startsWith('end_')) this.save.ending = c.next; this.save.flags[seen] = true; const d = this.talkDone; this.talkDone = null; return this.talk(c.next, d); }
    this.advance();
  }
  effect(k, v) {
    const n = parseInt(v, 10) || 0, sign = n > 0 ? '+' + n : n;
    if (k === 'trust') { this.addTrust(n); this.hud.toast('ความเชื่อมั่น ' + sign); } else if (k === 'credits') { this.save.credits += n; this.hud.toast('เครดิต ' + sign); } else if (k === 'flag') this.save.flags[v] = true; else this.save.factions[k] = (this.save.factions[k] ?? 0) + n;
  }
  frameSpeaker(who) {
    const f = who === 'ปกป้อง' ? this.heroes[0] : who === 'มิน' ? this.heroes[1] : who === 'เสียงปริศนา' && this.boss && !this.boss.gone ? this.boss : this.npcs.find((n) => n.name === who);
    if (f) { const s = f.size, F = f.fwd(), R = f.right(), c = f.center(); this.cam.frame(c.clone().addScaledVector(F, 2.05 * s).addScaledVector(R, .62 * s).add(V(0, .44 * s, 0)), c.clone().add(V(0, .4 * s, 0)).addScaledVector(R, -.2)); }
    else { const [a, b] = this.heroes, m = a.center().add(b.center()).multiplyScalar(.5), F = a.fwd(); this.cam.frame(m.clone().addScaledVector(F, 4.7).addScaledVector(a.right(), 1.2).add(V(0, .2, 0)), m.clone().add(V(0, .1, 0))); }
  }

  // ---- สลับตัว / โต้ตอบ
  swap(force = false) {
    if (!force && !this.playable()) return; const n = this.partner(this.player); if (!n?.alive() || (!force && (n.st.rescuing || this.player.st.rescuing))) return;
    this.control(n); this.audio.ui('ui_move', .6); n.flashColor(n.color, .7);
  }
  interact(on) {
    this.interactHeld = on && this.playable() && performance.now() - this.menuAt > 350; const n = this.target; if (!this.interactHeld || !n || n.civilian || this.player.locked()) return;
    this.talk(n.id === 'gate' && this.save.cleared ? 'after' : n.id, () => { this.save.trust = this.trust; this.store(); });
  }
  tickInteract(dt) {
    this.prompt = ''; this.promptK = 0; this.target = null; const p = this.player; if (!p.alive()) return; const mate = this.partner(p);
    if (!mate.alive() && p.dist(mate) < 1.6) { this.prompt = 'ค้าง  ช่วยคู่หู'; this.promptK = mate.reviveProgress; return; }
    let best = null, D = 2.3; for (const n of [...this.npcs, ...this.civs]) if (!n.gone && n.evac < 0 && p.dist(n) < D) { best = n; D = p.dist(n); }
    if (!best) { p.st.rescuing = false; return; }
    this.target = best; if (!best.civilian) { this.prompt = 'คุยกับ' + best.name; return; }
    const hold = this.interactHeld && p.canAssist(); p.st.rescuing = hold; best.progress = clamp(best.progress + (hold ? dt / 1.7 : -dt * .5), 0, 1); this.prompt = 'ค้าง  อพยพพลเรือน'; this.promptK = best.progress;
    if (hold) { p.vel.x = p.vel.z = 0; p.face(V().subVectors(best.pos, p.pos), dt, 9.4); }
    if (best.progress >= 1) {
      p.st.rescuing = false; best.evacuate(); this.rescued++; this.addTrust(5); this.addSync(12); this.teamwork = Math.min(100, this.teamwork + 4); this.chat('rescue', true); this.objective = `อพยพพลเรือนจำลอง  ${this.rescued}/4`; this.hud.toast(`อพยพแล้ว ${this.rescued} จาก 4`); if (this.rescued >= 4) this.flow = 1.8;
    }
  }
  tickRevive(dt) {
    for (let i = 0; i < 2; i++) {
      const down = this.heroes[i], h = this.heroes[1 - i]; if (down.alive()) continue; if (!h.alive()) { this.fail(); return; }
      const help = h.dist(down) < 1.6 && h.canAssist() && (h !== this.player || this.interactHeld); h.st.rescuing = help; down.reviveProgress = clamp(down.reviveProgress + (help ? dt / 2.2 : -dt * .25), 0, 1);
      if (help) { h.vel.x = h.vel.z = 0; h.face(V().subVectors(down.pos, h.pos), dt, 9.4); }
      if (down.reviveProgress >= 1) { h.st.rescuing = false; down.getUp(); this.addTeamwork(12, 'ไม่ทิ้งกัน!', down.aim().add(V(0, .6, 0))); this.chat('rescue', true); }
    }
  }
  tickWaves(dt) {
    this.waves = this.waves.filter((w) => {
      w.age += dt; const r = w.speed * w.age;
      for (const h of this.heroes) { const D = dist2(h.pos, w.c); if (!w.done.has(h) && D < r + .25 && D > r - .9 && D < w.R && h.pos.y < .45) { w.done.add(h); h.receive({ ...w.hit, push: flat(V().subVectors(h.pos, w.c)).multiplyScalar(5.2), point: h.center() }); } }
      return r <= w.R;
    });
  }
  tickFlow(dt) {
    if (this.stage === 'rescue') this.markers = this.civs.filter((n) => !n.gone && n.evac < 0).map((n) => n.aim().add(V(0, 1.1, 0)));
    else if (this.stage === 'waves') { const l = this.enemies.filter((e) => e.targetable()); this.markers = l.length <= 3 ? l.map((e) => e.aim().add(V(0, 1.1, 0))) : []; }
    if (this.stage === 'boss' && this.boss && !this.bossMid && this.boss.alive() && this.boss.ratio() < .5 && this.player.alive()) return this.midBoss();
    if (this.flow <= 0) return; this.flow -= dt; if (this.flow > 0) return;
    const up = (heal) => { for (const h of this.heroes) if (!h.alive()) h.getUp(); else if (heal) h.heal(h.maxHp * heal); };
    if (this.stage === 'rescue' && this.rescued >= 4) { up(.25); this.talk('phase2', () => { for (const e of this.enemies) if (!e.gone && e.targetable() && !e.hot) e.hp = Math.min(e.hp, e.maxHp - .01); this.startWave(1); }); }
    else if (this.stage === 'waves' && !this.enemiesAlive()) {
      up(.25); if (this.wave < LAST_WAVE) this.startWave(this.wave + 1);
      else { this.view.setMood(.7); this.audio.ui('band_alarm', .7); this.talk('hack', () => this.fadeThen(() => this.startBoss())); }
    } else if (this.stage === 'boss' && !this.boss?.alive()) { up(); this.talk('boss_end', () => this.showResult()); }
  }

  separate() { // ตัวไม่ซ้อนกัน บอสหนักกว่า
    const l = [...this.heroes, ...this.enemies.filter((e) => !(e instanceof Drone)), ...this.npcs, ...this.civs].filter((a) => !a.gone && a.solid && a.alive());
    for (let i = 0; i < l.length; i++) for (let j = i + 1; j < l.length; j++) {
      const a = l[i], b = l[j], dx = b.pos.x - a.pos.x, dz = b.pos.z - a.pos.z, D = Math.hypot(dx, dz), R = a.radius + b.radius; if (D >= R || D < 1e-4 || Math.abs(a.pos.y - b.pos.y) > 1.5) continue;
      if (a.st.dodging || b.st.dodging) continue;
      const wa = a.isNpc ? 0 : 1 / a.size ** 3, wb = b.isNpc ? 0 : 1 / b.size ** 3, s = (R - D) / D / ((wa + wb) || 1); a.pos.x -= dx * s * wa; a.pos.z -= dz * s * wa; b.pos.x += dx * s * wb; b.pos.z += dz * s * wb;
    }
  }

  update(real) {
    if (this.slowLeft > 0) { this.slowLeft -= real; if (this.slowLeft <= 0) this.scale = 1; }
    if (this.fadeDir > 0) { this.fade = Math.min(1, this.fade + real / .35); if (this.fade >= 1) { this.fadeDir = -1; const f = this.fadeFn; this.fadeFn = null; f?.(); } }
    else if (this.fadeDir < 0) { this.fade = Math.max(0, this.fade - real / .55); if (!this.fade) this.fadeDir = 0; }
    this.hurt = Math.max(0, this.hurt - real * 2); this.chatCool = Math.max(0, this.chatCool - real);
    this.input.update(real);
    if (this.paused) return;
    const total = Math.min(real, .1) * this.scale, n = Math.max(1, Math.ceil(total / .025)), dt = total / n;
    for (let i = 0; i < n; i++) this.step(dt, real / n);
  }
  step(dt, real) {
    this.time += dt; this.comboTime = Math.max(0, this.comboTime - dt); if (!this.comboTime) this.comboHits = 0;
    for (const l of [this.heroes, this.npcs, this.civs, this.enemies]) for (const a of [...l]) if (!a.gone) a.tick(dt, real);
    this.separate(); this.enemies = this.enemies.filter((e) => !e.gone); this.civs = this.civs.filter((e) => !e.gone);
    for (const p of this.world.area.props) p.update(dt);
    this.fx.update(dt);
    if (!this.playable()) return;
    if (this.fighting()) { this.idleChat -= real; if (this.idleChat <= 0) { this.idleChat = rand(6, 11); this.chat(this.stage === 'boss' ? 'boss' : 'good'); this.viewers += Math.round(rand(500, 9000)); } this.tickWaves(dt); }
    this.tickInteract(dt); if (this.fighting()) this.tickRevive(dt); if (this.playable()) this.tickFlow(dt);
  }
  /** กล้องหน้าไตเติลโยกช้า ๆ รอบทั้งคู่ เว้นที่ด้านซ้ายให้เมนู */
  titleCamera(real) {
    this.orbit += real; const [a, b] = this.heroes, m = a.center().add(b.center()).multiplyScalar(.5), F = a.fwd().applyAxisAngle(V(0, 1, 0), .31 * Math.sin(this.orbit * .18)), R = V(-F.z, 0, F.x), tall = this.view.w / this.view.h < 1;
    this.cam.from.copy(m).addScaledVector(F, tall ? 4.6 : 5.2).add(V(0, .08, 0)); this.cam.look.copy(m).addScaledVector(R, tall ? 0 : .8).add(V(0, tall ? -.5 : .3, 0)); this.cam.cineFov = 60; this.cam.cine = true;
  }
}
