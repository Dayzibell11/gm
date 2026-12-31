// HUD และเมนูทั้งหมดเป็น HTML ทับบนภาพ 3 มิติ
import { V, clamp, money, dist2 } from './util.js';

const $ = (s, r = document) => r.querySelector(s);
const el = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text !== undefined) e.textContent = text; return e; };
const SKILLS = { pokpong: ['พุ่งชน', 'ปล่อยแรง', 'ถล่มปฐพี'], min: ['กระสุนลม', 'คลื่นลม', 'พายุหมุน'] };
const HELP = {
  keys: [['เดิน', 'W', 'A', 'S', 'D'], ['มอง', 'เมาส์'], ['วิ่งเร็ว', 'Shift'], ['กระโดด', 'Space'], ['โจมตีเบา', 'คลิกซ้าย'], ['โจมตีหนัก', 'คลิกขวา'], ['หลบ', 'C'], ['การ์ด', 'F ค้าง'], ['สกิล', 'Q', 'R'], ['ท่าไม้ตาย', 'X'], ['ล็อกเป้า', 'T'], ['สลับตัว', 'Tab'], ['คุย / ช่วย', 'E'], ['พักเกม', 'Esc'], ['ปิดเสียง', 'M']],
  pad: [['เดิน / มอง', 'สติ๊กซ้าย', 'ขวา'], ['วิ่งเร็ว', 'L3'], ['กระโดด', 'A'], ['โจมตีเบา', 'X'], ['โจมตีหนัก', 'Y'], ['หลบ', 'B'], ['การ์ด', 'LB ค้าง'], ['สกิล', 'LT', 'RT'], ['ท่าไม้ตาย', 'RB'], ['ล็อกเป้า', 'R3'], ['สลับตัว', 'ขวา'], ['คุย / ช่วย', 'ขึ้น'], ['พักเกม', 'Start']],
  touch: [['เดิน', 'ลากครึ่งซ้ายของจอ'], ['วิ่งเร็ว', 'ลากให้ไกล'], ['มอง', 'ลากครึ่งขวา'], ['คุย / ช่วย', 'ปุ่มฟ้ากลางจอ'], ['ท่าอื่น', 'ปุ่มมุมขวาล่าง']],
};
const NAMES = { 'ปกป้อง': 'var(--orange)', 'มิน': 'var(--cyan)', 'เสียงปริศนา': 'var(--red)' };
const _p = V();

export class Hud {
  constructor(game) {
    this.game = game; this.root = $('#hud'); this.space = $('#space'); this.menuEl = $('#menu'); this.touchEl = $('#touch'); this.floats = []; this.pools = { mark: [], foe: [] };
    const q = (s) => $(s, this.root);
    this.e = { me: q('.me h2'), hp: q('.me .hp'), st: q('.me .stamina s'), recoil: q('.recoil'), charge: q('.charge'), sync: q('.sync'), mate: q('.mate'), obj: q('.objective'), boss: q('.boss'), viewers: q('.viewers'), trust: q('.trust'), team: q('.team'), cost: q('.cost'), chat: q('.chat'), combo: q('.combo'), prompt: q('.prompt'), skills: [...this.root.querySelectorAll('.skills li')] };
    this.lock = el('div', 'lockon'); this.lock.hidden = true; this.space.append(this.lock);
    this.menuEl.addEventListener('click', (e) => { game.audio.unlock(); const b = e.target.closest('button[data-i]'); if (b) game.menuPick(+b.dataset.i); else if (game.menu?.kind === 'dialogue') { if (!this.speechDone()) this.finishSpeech(); else if (game.menu.items.length === 1) game.menuConfirm(); } });
    this.menuEl.addEventListener('pointermove', (e) => { const b = e.target.closest('button[data-i]'); if (b && game.menu && game.menu.index !== +b.dataset.i) { game.menu.index = +b.dataset.i; this.selectMenu(game.menu.index); } });
  }
  text(node, value) { if (node._t !== value) { node._t = value; node.textContent = value; } }
  bar(node, k) { k = Math.round(clamp(k, 0, 1) * 500) / 500; if (node._k !== k) { node._k = k; node.style.transform = `scaleX(${k})`; } }
  cls(node, name, on) { const key = '_' + name; if (node[key] !== on) { node[key] = on; node.classList.toggle(name, on); } }
  hide(node, on) { if (node.hidden !== on) node.hidden = on; }

  // ---- ข้อความสั้น
  toast(t) { const n = $('#toast'); n.textContent = t; n.classList.add('on'); this.toastLeft = 2.6; }
  banner(title, sub = '', seconds = 2.6) { const n = $('#banner'); n.classList.remove('on'); $('b', n).textContent = title; $('span', n).textContent = sub; void n.offsetWidth; n.classList.add('on'); this.bannerLeft = seconds; }
  chat(who, text) { const li = el('li'); li.append(el('b', '', who), text); this.e.chat.append(li); while (this.e.chat.children.length > 5) this.e.chat.firstChild.remove(); }
  float(pos, text, tone, scale = 1) {
    let f = this.floats.find((x) => x.life <= 0);
    if (!f) { if (this.floats.length > 28) return; f = { n: el('div'), pos: V() }; this.space.append(f.n); this.floats.push(f); }
    f.pos.copy(pos); f.life = f.max = tone.startsWith('dmg') ? .65 : 1.15; f.scale = scale; f.dx = (Math.random() - .5) * 46; f.n.className = 'float ' + tone; f.n.textContent = text; f.n.hidden = false;
  }
  damage(pos, v, big) { this.float(pos, String(Math.max(1, Math.round(v))), big ? 'dmg crit' : 'dmg'); }

  // ---- เมนู
  showMenu(m) {
    const root = this.menuEl; root.replaceChildren(); this.speech = null; this.hide(root, !m); if (!m) return;
    root.className = 'm-' + m.kind + (['title', 'dialogue'].includes(m.kind) ? '' : ' panel');
    const items = el('div', 'items');
    m.items.forEach((it, i) => { const b = el('button'); b.type = 'button'; b.dataset.i = i; b.append(it.text); if (it.detail) b.append(el('small', '', it.detail)); if (it.disabled) b.setAttribute('aria-disabled', 'true'); items.append(b); });
    this.items = items;
    if (m.kind === 'title') { const l = el('div', 'logo'); l.append(el('b', '', 'AVA'), el('span', '', 'First Pulse')); root.append(l, el('p', '', m.body), items); }
    else if (m.kind === 'dialogue') {
      const box = el('div', 'talk wait'), say = el('div', 'say'), a = el('span'), b = el('u'); say.append(a, b); box.style.setProperty('--name', NAMES[m.title] ?? 'var(--paper)');
      if (m.items.length === 1) items.classList.add('next');
      box.append(el('h1', '', m.title), say, items); root.append(box);
      // ตัดตามตัวอักษรที่มองเห็น สระและวรรณยุกต์จะไม่หลุดจากพยัญชนะ
      const parts = window.Intl?.Segmenter ? [...new Intl.Segmenter('th', { granularity: 'grapheme' }).segment(m.body)].map((x) => x.segment) : [...m.body]; b.textContent = m.body;
      this.speech = { parts, at: 0, a, b, box };
    } else {
      const box = el('div', 'box'); box.append(el('h1', '', m.title));
      if (m.kind === 'result') box.append(...this.resultParts()); else if (m.kind === 'help') box.append(...this.helpParts()); else if (m.body) box.append(el('p', '', m.body));
      box.append(items); root.append(box);
    }
    root.scrollTop = 0; this.selectMenu(m.index);
  }
  selectMenu(i) { [...(this.items?.children ?? [])].forEach((b, k) => b.classList.toggle('on', k === i)); }
  speechDone() { return !this.speech || this.speech.at >= this.speech.parts.length; }
  finishSpeech() { if (this.speech) this.speech.at = this.speech.parts.length; this.tickSpeech(0); }
  tickSpeech(dt) {
    const s = this.speech; if (!s) return; s.at = Math.min(s.parts.length, s.at + dt * 46); const n = Math.floor(s.at); if (n === s.n) return; s.n = n;
    s.a.textContent = s.parts.slice(0, n).join(''); s.b.textContent = s.parts.slice(n).join(''); s.box.classList.toggle('wait', n < s.parts.length);
  }
  helpParts() {
    const kind = this.game.input.touch ? 'touch' : this.game.input.device === 'pad' ? 'pad' : 'keys', keys = el('div', 'keys');
    for (const [name, ...k] of HELP[kind]) { const d = el('div'), r = el('span'); r.append(...k.map((x) => el('kbd', '', x))); d.append(el('span', '', name), r); keys.append(d); }
    const tips = el('div', 'tips'), tip = (cls, head, rest) => { const p = el('p'); p.append(el('b', cls, head), ' ' + rest); tips.append(p); };
    tip('o', 'ปกป้อง', 'ตั้งการ์ดเพื่อเก็บแรง แล้วปล่อยคืนด้วยสกิล 2'); tip('c', 'มิน', 'ยิงลมจากไกล คลื่นลมปัดกระสุนกลับ และเติมแรงให้ปกป้องที่ตั้งการ์ดอยู่');
    tip('o', 'วงส้ม', 'การ์ดหรือหลบได้'); tip('r', 'วงแดง', 'ต้องหลบเท่านั้น'); tip('', 'Recoil', 'ใช้พลังแล้วสะสม เต็มเมื่อไหร่ปลอกข้อมือช็อตและของรอบตัวพัง ของทุกชิ้นหักคะแนน');
    return [keys, tips];
  }
  resultParts() {
    const r = this.game.result, d = el('dl', 'score'), row = (a, b, c) => d.append(el('dt', c, a), el('dd', c, String(b)));
    row('ความเสียหายต่อเมือง', r.collateral); row('ทีมเวิร์ก', r.teamwork); row('ความเชื่อมั่นของผู้ชม', r.trust); row('รวม', r.total, 'sum'); row('ค่าซ่อม', '฿' + money(r.cost)); row('เครดิตที่ได้', '+' + money(r.reward)); row('บทสรุป', r.ending);
    return [el('div', 'rank', r.rank), d];
  }

  // ---- จุดในฉาก → จุดบนจอ
  project(pos, out) { _p.copy(pos).project(this.game.view.camera); out.front = _p.z < 1; out.x = (_p.x * .5 + .5) * this.game.view.w; out.y = (.5 - _p.y * .5) * this.game.view.h; return out; }
  pooled(kind, i, make) { const list = this.pools[kind]; while (list.length <= i) { const n = make(); this.space.append(n); list.push(n); } list[i].hidden = false; return list[i]; }

  update(dt) {
    const g = this.game, p = g.player, e = this.e, s = {}, W = g.view.w, H = g.view.h, on = g.playable() || (g.menu?.kind === 'pause');
    this.tickSpeech(dt); $('#fade').style.opacity = g.fade; $('#fade').style.visibility = g.fade > 0 ? 'visible' : 'hidden'; $('#tint').style.opacity = Math.max(g.hurt * .55, p && p.hp / p.maxHp < .3 && on ? .22 : 0);
    if (this.toastLeft > 0 && (this.toastLeft -= dt) <= 0) $('#toast').classList.remove('on'); if (this.bannerLeft > 0 && (this.bannerLeft -= dt) <= 0) $('#banner').classList.remove('on'); $('#banner').style.visibility = $('#toast').style.visibility = g.menu ? 'hidden' : 'visible';
    this.hide(this.root, !on); this.hide(this.touchEl, !(g.input.touch && g.playable()));
    if (on && p) {
      const m = g.partner(p), exam = g.stage !== 'campus';
      if (this.heroId !== p.id) { this.heroId = p.id; document.documentElement.style.setProperty('--hero', p.pok ? 'var(--orange)' : 'var(--cyan)'); e.skills.forEach((li, i) => { li.lastChild.textContent = SKILLS[p.id][i]; }); }
      this.text(e.me, p.name); this.bar(e.hp.firstChild, p.ratio()); this.cls(e.hp, 'low', p.ratio() < .3); this.bar(e.st, p.stamina / p.maxStamina);
      this.bar($('s', e.recoil), p.recoil / 100); this.cls(e.recoil, 'warm', p.recoil > 40); this.cls(e.recoil, 'hot', p.recoil > 70); this.hide(e.recoil, !exam);
      this.hide(e.charge, !exam || !p.pok); this.bar($('s', e.charge), p.charge / 100); this.hide(e.sync, !exam); this.bar($('s', e.sync), g.sync / 100); this.cls(e.sync, 'full', g.sync >= 100);
      this.text($('b', e.mate), m.name + (m.alive() ? '' : ' ล้ม')); this.bar($('s', e.mate), m.ratio()); this.cls(e.mate, 'down', !m.alive()); this.text(e.obj, g.objective);
      const no = p.st.suppressed || p.exhaust > 0; e.skills.forEach((li, i) => { this.cls(li, 'off', no || (i === 2 && g.sync < 100)); this.cls(li, 'ready', i === 2 && !no && g.sync >= 100); });
      const u = $('[data-a=ult]', this.touchEl); this.cls(u, 'ready', !no && g.sync >= 100); this.cls(u, 'off', no || g.sync < 100);
      const b = g.boss; this.hide(e.boss, !(b && !b.gone && b.alive())); if (b) { this.bar($('s', e.boss), b.ratio()); this.cls(e.boss, 'stun', b.stun > 0); }
      this.text(e.viewers, money(g.viewers)); this.text(e.trust, Math.round(g.trust) + '%'); this.text(e.team, String(Math.round(g.teamwork))); this.text(e.cost, '฿' + money(g.cost));
      const live = e.viewers.closest('.live'); this.hide(live, !exam);
      this.hide(e.combo, g.comboHits < 2); const c = $('b', e.combo); if (c._t !== String(g.comboHits)) { this.text(c, String(g.comboHits)); c.classList.remove('pop'); void c.offsetWidth; c.classList.add('pop'); }
      this.hide(e.prompt, !g.prompt); this.text($('span', e.prompt), g.prompt); this.bar($('s', e.prompt), g.promptK); this.hide($('[data-a=use]', this.touchEl), !g.prompt);
      const key = g.input.device === 'pad' ? '↑' : 'E'; this.text($('kbd', e.prompt), key);
    }
    // เลขดาเมจและข้อความลอย
    for (const f of this.floats) {
      if (f.life <= 0) continue; f.life -= dt; if (f.life <= 0 || !on) { f.life = 0; f.n.hidden = true; continue; }
      const k = 1 - f.life / f.max; this.project(f.pos, s); f.n.style.visibility = s.front ? 'visible' : 'hidden'; f.n.style.opacity = Math.min(1, f.life / f.max * 3);
      f.n.style.transform = `translate(${s.x + f.dx * k}px,${s.y - 54 * (1 - (1 - k) ** 2)}px) translate(-50%,-50%) scale(${f.scale * (k < .12 ? 1.5 - k * 4 : 1)})`;
    }
    // เครื่องหมายภารกิจ ชิดขอบจอเมื่ออยู่นอกภาพ
    let n = 0; const lowest = g.input.touch ? Math.max(H * .3, 222) : H * .3;
    if (on && p) for (const mk of g.markers) {
      this.project(mk, s); let { x, y } = s; if (!s.front) { x = x < W / 2 ? W : 0; y = H * .46; } // อยู่ข้างหลัง ชี้ไปขอบจอฝั่งที่หันไปถึงเร็วกว่า
      const node = this.pooled('mark', n++, () => { const d = el('div', 'mark'); d.append(el('span')); return d; }); node.style.transform = `translate(${clamp(x, 34, W - 34)}px,${clamp(y, lowest, Math.max(lowest + 10, H * .62))}px)`; this.text(node.firstChild, Math.round(dist2(mk, p.pos)) + ' ม.');
    }
    for (; n < this.pools.mark.length; n++) this.hide(this.pools.mark[n], true);
    // หลอดเลือดศัตรูที่โดนตีแล้วหรือถูกล็อก
    n = 0;
    if (on && p) for (const f of g.enemies) {
      if (f.boss || !f.targetable() || (f.hp >= f.maxHp && p.lock !== f) || f.dist(p) > 24) continue; f.aim(_p); _p.y += f.boss === undefined ? .5 : .95 * f.size; this.project(_p.clone(), s); if (!s.front) continue;
      const node = this.pooled('foe', n++, () => { const d = el('div', 'foe'), b = el('i', 'bar'); b.append(el('s')); d.append(b); return d; }); node.style.transform = `translate(${s.x}px,${s.y}px)`; this.bar(node.firstChild.firstChild, f.ratio());
    }
    for (; n < this.pools.foe.length; n++) this.hide(this.pools.foe[n], true);
    const t = on && p?.lock; this.hide(this.lock, !t); if (t) { this.project(t.aim(), s); this.lock.style.transform = `translate(${s.x}px,${s.y}px)`; }
  }
}
