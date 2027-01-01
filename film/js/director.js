// ผู้กำกับ: ช็อต -> เวลา ฮิตสต็อป กล้อง ตัวละคร วีเอฟเอ็กซ์
import { THREE, V, clamp, lerp, ss, rmp, flow, track, noise, hash, D, E, TAU } from './core.js';
import { StickTrack, rootFn, joints, sketch } from './stick.js';
import { G } from './actor.js';
import { MOOD } from './stage.js';

export const COL = { min: { hot: [.75, 2.0, 2.4], col: [.03, .48, 1.5], deep: [.02, .14, .7], lines: [.75, .97, 1] }, pok: { hot: [2.6, 1.5, .45], col: [1.7, .34, .03], deep: [.7, .06, .01], lines: [1, .93, .78] } };
let POSES; export const setPoses = (p) => { POSES = p; };
const OPEN = (n) => (/^(M_|Fall|Jump|Dodge|Land|Knock|KO|Hit)/.test(n) ? 1 : 0);
/** ท่าจากคลัง: K('P_Atk1',2,{ทับค่า}) */
export const K = (clip, i, o = {}) => { const b = clip === 'STAND' ? POSES.stand : clip === 'FP' ? POSES.FP : clip === 'FM' ? POSES.FM : POSES.clips[clip][i][1]; const open = clip === 'FM' || clip === 'STAND' ? 1 : clip === 'FP' ? 0 : OPEN(clip); return { open, ...b, ...o }; };
/** ทั้งคลิปเลื่อนไปเริ่มที่ t0 เร็ว sp เท่า */
export const C = (clip, t0, sp = 1, from = 0, to = 99) => POSES.clips[clip].slice(from, to + 1).map(([t, p], i, a) => [t0 + (t - a[0][0]) / sp, { open: OPEN(clip), ...p }]);

const q0 = new THREE.Quaternion(), AX = V(1, 0, 0);
export class Shot {
  constructor(o) {
    Object.assign(this, { rates: [], hits: [], len: 1, ...o }); this.tracks = {};
    for (const n of ['min', 'pok']) if (o[n]) { const A = o[n]; if (Array.isArray(A.root[0])) A.root = A.root.map(([t, r, e]) => [t, [...r, 0, 0, 0].slice(0, 6), e]); this.tracks[n] = { A }; }
    // place = [x, y, z, หัน] : เขียนท่าในพิกัดของช็อตเอง แล้ววางทั้งฉากไว้ตรงไหนก็ได้ (บนราง บนหลังคา)
    const P = this.place; this.W = V; this.Wd = V; if (P) { const q = this.PQ = new THREE.Quaternion().setFromAxisAngle(V(0, 1, 0), (P[3] ?? 0) * D), c0 = this.cam; this.W = (x = 0, y = 0, z = 0) => V(x, y, z).applyQuaternion(q).add(V(P[0], P[1], P[2])); this.Wd = (x, y, z) => V(x, y, z).applyQuaternion(q); this.cam = (a, X) => { const c = c0(a, X); return { ...c, p: this.W(c.p.x, c.p.y, c.p.z), l: this.W(c.l.x, c.l.y, c.l.z) }; }; }
    for (const n in this.tracks) this.tracks[n].stick = this.rigStick(n);
    if (P) this.hits = this.hits.map((h) => ({ ...h, at: h.at && typeof h.at !== 'function' ? this.W(h.at.x, h.at.y, h.at.z) : h.at, dir: h.dir ? this.Wd(...h.dir).toArray() : h.dir }));
    // ตารางเวลา: วินาทีในหนัง -> เวลาในฉาก (รวมหยุดกระแทกกับสโลว์)
    const dt = 1 / 480; this.map = [0]; let a = 0; while (a < this.len) { let r = 1; for (const [x, y, k] of this.rates) if (a >= x && a < y) r *= k; for (const h of this.hits) { const hold = h.hold ?? .09; if (a >= h.t && a < h.t + .012) r = Math.min(r, .012 / hold); } a += dt * r; this.map.push(a); } this.dur = (this.map.length - 1) * dt; if (this.whole) this.dur = Math.floor(this.dur * 60 + 1e-6) / 60; this.dur += (this.pad ?? 0) * dt; this.dt = dt;
  }
  action(v) { const i = clamp(v / this.dt, 0, this.map.length - 1), j = Math.floor(i); return lerp(this.map[j], this.map[Math.min(j + 1, this.map.length - 1)], i - j); }
  video(a) { let lo = 0, hi = this.map.length - 1; while (lo < hi) { const m = (lo + hi) >> 1; if (this.map[m] < a) lo = m + 1; else hi = m; } return lo * this.dt; }
  /** ท่าคีย์ของช็อต -> โครง stickman พร้อมก้าวเท้า เล็งเป้า และแรงสะท้อน */
  rigStick(n) {
    const A = this.tracks[n].A, r0 = rootFn(A.root), hops = A.hops ?? [], root = (t) => { const r = r0(t); while (r.length < 6) r.push(0); for (const [a, b, h] of hops) if (t > a && t < b) { const u = (t - a) / (b - a); r[1] += 4 * h * u * (1 - u); } return r; };
    const face = Math.sin(root(0)[3] * D) >= 0 ? 1 : -1, react = [], strikes = (this.trails ?? []).filter((x) => x[0] === n).map((x) => [x[3] - .02, x[1]]);
    for (const h of this.hits) { if (h.by === n && h.bone) strikes.push([h.t, h.bone]); if (h.on === n || h.on === 'both') react.push({ t: h.t, dir: h.push ?? [-face, .12, 0], k: (h.rk ?? 1) * Math.min(2.2, h.k ?? 1), part: h.part, spin: h.spin }); else if (h.by === n) react.push({ t: h.t, dir: [-face, 0, 0], k: .22 * (h.k ?? 1), part: 'body' }); }
    const aim = (A.aim ?? []).map(([t, limb, at, off = [0, 0, 0], o = {}]) => { strikes.push([t, limb]); return { t, limb, ...o, to: Array.isArray(at) ? V(...at) : (other) => { const p = other(at, t); return p && p.add(V(...off)); } }; });
    return new StickTrack(A.pose, root, { len: this.len, slide: A.slide, free: A.free, nolock: A.nolock, nofloor: A.nofloor, loose: A.loose ?? 1, lead: A.lead ?? 1, thr: A.thr, life: A.life, plant: A.plant, deep: this.deep, seed: n === 'min' ? 0 : 1, aim, react, strikes });
  }
  state(n) {
    const T = this.tracks[n], A = T.A; return (this['s_' + n] ??= (t) => {
      if (!T.stick.R) { const o = this.tracks[n === 'min' ? 'pok' : 'min']?.stick; T.stick.bake((k, t) => { if (!o) return null; const s = o.rough(t); return { head: () => V(0, .17, .05).applyQuaternion(s.qh).add(s.c), chest: () => V(0, -.16, .10).applyQuaternion(s.qc).add(s.c), gut: () => V(0, .10, .10).applyQuaternion(s.qp).add(s.pel), guard: () => s.hl.clone().add(s.hr).multiplyScalar(.5) }[k]?.() ?? s[k].clone(); }); }
      const s = T.stick.at(t), br = A.breath ?? .006, b = Math.sin(t * 3.4 + (n === 'min' ? 1 : 0)) * br; s.c.y += b * .8; s.hl.y += b * .9; s.hr.y += b * .9; s.qc.multiply(q0.setFromAxisAngle(AX, -b * 1.6));
      if (A.shake) { const k = (typeof A.shake === 'function' ? A.shake(t) : A.shake) * .012; [s.pel, s.hl, s.hr].forEach((p, i) => { p.x += noise(t * 31 + i * 9) * k; p.y += noise(t * 29 + i * 9 + 40) * k * .7; p.z += noise(t * 33 + i * 9 + 80) * k; }); }
      if (this.PQ) { for (const k of ['pel', 'c', 'hl', 'hr', 'fl', 'fr']) { const w = s[k]; s[k] = this.W(w.x, w.y, w.z); } for (const k of ['el', 'er', 'kl', 'kr']) s[k].applyQuaternion(this.PQ); for (const k of ['qp', 'qc', 'qh', 'ql', 'qr']) s[k].premultiply(this.PQ); }
      s.grow = A.grow ? A.grow(t) : null; return s;
    });
  }
}

export class Director {
  constructor(o) { Object.assign(this, o); }
  setShots(l) { this.shots = l.map((s) => new Shot(s)); let t = 0; for (const s of this.shots) { s.start = t; t += s.dur; } this.length = t; }
  find(t) { let s = this.shots[0]; for (const x of this.shots) if (t >= x.start - 1e-6) s = x; return s; }

  frame(T) { const s = this.find(T); this.shotFrame(s, clamp(T - s.start, 0, s.dur - 1e-4), T); }
  shotFrame(S, v, T) {
    const { fx, stage, cam, post, actors, titan } = this, a = S.action(v), O = post.O; G.time.value = S.start * .37 + a + v * .15; this.a = a; this.v = v; this.S = S;
    // ค่าเริ่มของหลังเรนเดอร์
    O.seed.value = Math.floor(T * 24) % 97; O.bloom.value = .5; O.ctr.value.set(.5, .5); O.blur.value = 0; O.ca.value = .0008; O.lines.value = 0; O.lineIn.value = .35; O.lineC.value.set(1, 1, 1); O.flash.value.set(1, 1, 1, 0); O.imp.value = 0; O.vig.value = .35; O.fade.value = 0; O.sat.value = 1.06; O.dir.value.set(0, 0); O.bar.value = S.bar ?? 0; stage.U.hole.value = S.hole ?? 0; stage.U.eye.value = 0; stage.U.tintA.value.set(0, 0, 0); stage.U.tintB.value.set(0, 0, 0);
    const mk = typeof S.mood === 'function' ? S.mood(a) : [S.mood ?? 'dusk', S.mood ?? 'dusk', 0]; stage.mood(MOOD[mk[0]], MOOD[mk[1]], mk[2]);
    const st = {}; for (const n of ['min', 'pok']) if (S.tracks[n]) st[n] = S.state(n);
    const X = { a, v, S, T, st, fx, V, dir: this, post: O, stage, titan, pos: (n, b, t = a, off) => actors[n].boneAt(st[n](Math.max(0, t)), b, off), lights: [], cam, W: S.W, Wd: S.Wd };
    // กล้อง
    const c = S.cam(a, X); cam.position.copy(c.p); cam.up.set(0, 1, 0); cam.lookAt(c.l); if (c.roll) cam.rotateZ(c.roll * D); let sh = c.shake ?? .012;
    for (const h of S.hits) { const vt = v - (h.v ??= S.video(h.t)); if (vt >= 0 && vt < .8) sh += (h.shake ?? .1) * Math.exp(-vt * 7); }
    const f = v * 24, tw = S.camTime ? a * 24 : f; cam.position.addScaledVector(V(1, 0, 0).applyQuaternion(cam.quaternion), noise(tw * .55) * sh).addScaledVector(V(0, 1, 0).applyQuaternion(cam.quaternion), noise(tw * .55 + 50) * sh); cam.rotateZ(noise(tw * .4 + 90) * sh * .22); if (cam.position.y < .08) cam.position.y = .08;
    cam.fov = c.fov ?? 60; cam.near = c.near ?? .04; cam.far = 1500; cam.updateProjectionMatrix(); cam.updateMatrixWorld(); cam.matrixWorldInverse.copy(cam.matrixWorld).invert(); G.px.value = 2 * Math.tan(cam.fov * D / 2) / 1080;
    if (this.pencil) return this.draft(X);
    // ตัวละคร
    const opt = S.opt ? S.opt(a, X) : {};
    for (const n of ['min', 'pok']) { const A = actors[n]; if (!st[n]) { A.group.visible = false; continue; } A.update(st[n], a, 1 / 26, { smear: .55, ...(S.act ?? {}), ...(opt[n] ?? {}) }, cam); }
    fx.begin(); stage.begin(); for (const t of Object.values(titan)) t.begin();
    if (this.world) this.world(X); if (S.fx) S.fx(X);
    for (const [n, b, t0, t1, w = .16, op = 1] of S.trails ?? []) { const L = .15; if (a < t0 || a > t1 + L) continue; const e = Math.min(a, t1), s0 = Math.max(t0, a - L), pts = []; if (e - s0 < .006) continue; const leg = b.startsWith('foot'), N = 14; for (let i = 0; i <= N; i++) { const t = lerp(e, s0, i / N), h = X.pos(n, b, t, leg ? [0, 0, .10] : [0, -.06, 0]), k = X.pos(n, (leg ? 'calf_' : 'lowerarm_') + b.slice(-1), t); const d = h.clone().sub(k).normalize(); pts.push({ a: h.clone().addScaledVector(d, -w * (leg ? 1.6 : 1)), b: h.clone().addScaledVector(d, w * .55) }); } let sp = pts[0].b.distanceTo(pts[N].b); fx.ribbon(pts, COL[n].hot, COL[n].col, op * ss(.12, .5, sp) * (1 - rmp(t1, t1 + L, a)), Math.floor(t0 * 50)); }
    // ชุดกระแทกอัตโนมัติ
    for (const h of S.hits) {
      const age = a - h.t, vt = v - h.v, who = COL[h.c ?? 'pok']; if (age < 0) continue; const p = h.at ? (typeof h.at === 'function' ? h.at(X) : h.at) : X.pos(h.by, h.bone, h.t);
      if (h.star !== false) fx.hit(p, age + Math.min(vt, .06) * .5, { k: h.k ?? 1, c1: who.hot, c2: who.col, seed: h.seed ?? Math.floor(h.t * 100), dir: h.dir ? V(...h.dir) : null });
      if (vt < .45) X.lights.push({ p, c: who.hot.map((x) => x * .55 * (1 - vt / .45) * (h.k ?? 1)), r: 7 * (h.k ?? 1) });
      const fr = Math.floor(vt * 24 + .001); if (h.imp && fr < h.imp.length) { const m = h.imp[fr]; if (m) { O.imp.value = m; const q = p.clone().project(cam); O.ctr.value.set(q.x * .5 + .5, q.y * .5 + .5); const cc = h.c === 'min' ? [.01, .05, .16] : [.14, .02, .01]; O.impA.value.set(...cc); O.impB.value.set(1, 1, 1); } }
      if (vt < .22 && (h.k ?? 1) > .7) { O.blur.value = Math.max(O.blur.value, .22 * (1 - vt / .22) * (h.k ?? 1)); O.ca.value = Math.max(O.ca.value, .006 * (1 - vt / .22) * (h.k ?? 1)); if (!O.imp.value) { const q = p.clone().project(cam); if (Math.abs(q.x) < 1 && Math.abs(q.y) < 1) O.ctr.value.set(q.x * .5 + .5, q.y * .5 + .5); } }
    }
    if (S.post) S.post(X, O);
    if (O.imp.value) for (const k of ['star', 'glow', 'shell', 'ring', 'pillar', 'twist', 'flame', 'arc']) for (const m of fx.pool[k] ?? []) m.visible = false;
    if (O.imp.value) for (const A of Object.values(actors)) { A.aura.visible = false; for (const g of A.ghosts) g.visible = false; }
    fx.end(); stage.lights(X.lights.sort((p, q) => Math.max(...q.c) * q.r - Math.max(...p.c) * p.r)); stage.frame(c.focus ?? c.l); post.render(stage, cam);
  }
  /** แผ่นร่าง: โครงเส้นบนกระดาษ ใช้กล้องเดียวกับหนัง */
  draft(X) {
    const { S, a, v, T, st, cam, titan } = X, { actors } = this, g = this.pencil, W = g.canvas.width, H = g.canvas.height, f = 1 / Math.tan(cam.fov * D / 2) * H / 2, C = { min: '#1479d6', pok: '#e8590c' };
    const hit = S.hits.find((h) => v >= (h.v ??= S.video(h.t)) && v - h.v < 1 / 12 && (h.k ?? 1) > .7), pr = (p) => { const q = p.clone().applyMatrix4(cam.matrixWorldInverse), z = -q.z; return z < .05 ? null : [W / 2 + q.x / z * f, H / 2 - q.y / z * f, f / z]; };
    g.fillStyle = hit ? '#ffe9b8' : '#f7f3ea'; g.fillRect(0, 0, W, H); const ln = (p, q, w, c) => { let A = p.clone().applyMatrix4(cam.matrixWorldInverse), B = q.clone().applyMatrix4(cam.matrixWorldInverse); if (A.z > -.05 && B.z > -.05) return; if (A.z > -.05) A.lerpVectors(B, A, (B.z + .05) / (B.z - A.z)); if (B.z > -.05) B.lerpVectors(A, B, (A.z + .05) / (A.z - B.z)); g.strokeStyle = c; g.lineWidth = w; g.beginPath(); g.moveTo(W / 2 - A.x / A.z * f, H / 2 + A.y / A.z * f); g.lineTo(W / 2 - B.x / B.z * f, H / 2 + B.y / B.z * f); g.stroke(); };
    const cx = Math.round(cam.position.x), cz = Math.round(cam.position.z); for (let i = -40; i <= 40; i++) { const m = (k) => (k % 5 ? '#ddd5c4' : '#bfb49d'); ln(V(cx + i, 0, cz - 40), V(cx + i, 0, cz + 40), 1, m(cx + i)); ln(V(cx - 40, 0, cz + i), V(cx + 40, 0, cz + i), 1, m(cz + i)); }
    this.fx.begin(); this.stage.begin(); for (const t of Object.values(titan)) t.begin(); if (S.fx) S.fx(X); this.fx.end(); for (const t of Object.values(titan)) for (const m of t.items) if (m.visible && m.ln) { const [e, h, k] = m.ln, q = pr(h); ln(e, h, clamp((q?.[2] ?? 0) * .09 * k, 2, H * .3), 'rgba(232,89,12,.35)'); if (q) { g.fillStyle = 'rgba(232,89,12,.45)'; g.beginPath(); g.arc(q[0], q[1], clamp(q[2] * .11 * k, 2, H * .8), 0, 7); g.fill(); } }
    for (const n of ['min', 'pok']) if (st[n]) { for (const [k, al] of [[.10, .10], [.067, .16], [.034, .24]]) sketch(g, W, H, cam, joints(actors[n], st[n](Math.max(0, a - k))), C[n], .045, al); }
    const L = ['min', 'pok'].filter((n) => st[n]).map((n) => [n, joints(actors[n], st[n](a))]).sort((p, q) => q[1].spine_02.distanceTo(cam.position) - p[1].spine_02.distanceTo(cam.position)); for (const [n, J] of L) { sketch(g, W, H, cam, J, C[n]); for (const s of 'lr') if (Math.min(J['foot_' + s].y) < .11) { const q = pr(J['toe_' + s].clone().setY(0)); if (q) { g.strokeStyle = 'rgba(40,40,40,.35)'; g.lineWidth = 2; g.beginPath(); g.ellipse(q[0], q[1], clamp(q[2] * .10, 2, 200), clamp(q[2] * .03, 1, 60), 0, 0, 7); g.stroke(); } } }
    for (const h of S.hits) { const e = v - h.v; if (e < 0 || e > .25) continue; const p = h.at ? (typeof h.at === 'function' ? h.at(X) : h.at) : X.pos(h.by, h.bone, h.t), q = pr(p); if (!q) continue; g.strokeStyle = '#222'; g.lineWidth = 3; for (let i = 0; i < 12; i++) { const an = i / 12 * TAU + hash(i), r = clamp(q[2] * .16 * (h.k ?? 1), 8, H * .5) * (1 + e * 5); g.beginPath(); g.moveTo(q[0] + Math.cos(an) * r * .6, q[1] + Math.sin(an) * r * .6); g.lineTo(q[0] + Math.cos(an) * r * (1.1 + hash(i + 3) * .7), q[1] + Math.sin(an) * r * (1.1 + hash(i + 3) * .7)); g.stroke(); } }
    g.fillStyle = '#5b5346'; g.font = `600 ${Math.round(H * .03)}px sans-serif`; g.fillText(`${S.name}  ${T.toFixed(2)}s`, W * .02, H * .96);
  }
}
