// ผู้กำกับ: ช็อต -> เวลา ฮิตสต็อป กล้อง ตัวละคร วีเอฟเอ็กซ์
import { THREE, V, clamp, lerp, ss, rmp, flow, track, noise, hash, D, E, TAU } from './core.js';
import { PoseTrack } from './rig.js';
import { G } from './actor.js';
import { MOOD } from './stage.js';

export const COL = { min: { hot: [.75, 2.0, 2.4], col: [.03, .48, 1.5], deep: [.02, .14, .7], lines: [.75, .97, 1] }, pok: { hot: [2.6, 1.5, .45], col: [1.7, .34, .03], deep: [.7, .06, .01], lines: [1, .93, .78] } };
let POSES; export const setPoses = (p) => { POSES = p; };
const OPEN = (n) => (/^(M_|Fall|Jump|Dodge|Land|Knock|KO|Hit)/.test(n) ? 1 : 0);
/** ท่าจากคลัง: K('P_Atk1',2,{ทับค่า}) */
export const K = (clip, i, o = {}) => { const b = clip === 'STAND' ? POSES.stand : clip === 'FP' ? POSES.FP : clip === 'FM' ? POSES.FM : POSES.clips[clip][i][1]; const open = clip === 'FM' || clip === 'STAND' ? 1 : clip === 'FP' ? 0 : OPEN(clip); return { open, ...b, ...o }; };
/** ทั้งคลิปเลื่อนไปเริ่มที่ t0 เร็ว sp เท่า */
export const C = (clip, t0, sp = 1, from = 0, to = 99) => POSES.clips[clip].slice(from, to + 1).map(([t, p], i, a) => [t0 + (t - a[0][0]) / sp, { open: OPEN(clip), ...p }]);

export class Shot {
  constructor(o) {
    Object.assign(this, { rates: [], hits: [], len: 1, ...o }); this.tracks = {};
    for (const n of ['min', 'pok']) if (o[n]) { const A = o[n]; if (Array.isArray(A.root[0])) A.root = A.root.map(([t, r, e]) => [t, [...r, 0, 0, 0].slice(0, 6), e]); this.tracks[n] = { pose: A.fn ? null : new PoseTrack(A.pose, A.lead ?? 1), root: A.root, A }; }
    // ตารางเวลา: วินาทีในหนัง -> เวลาในฉาก (รวมหยุดกระแทกกับสโลว์)
    const dt = 1 / 480; this.map = [0]; let a = 0; while (a < this.len) { let r = 1; for (const [x, y, k] of this.rates) if (a >= x && a < y) r *= k; for (const h of this.hits) { const hold = h.hold ?? .09; if (a >= h.t && a < h.t + .012) r = Math.min(r, .012 / hold); } a += dt * r; this.map.push(a); } this.dur = (this.map.length - 1) * dt; this.dt = dt;
  }
  action(v) { const i = clamp(v / this.dt, 0, this.map.length - 1), j = Math.floor(i); return lerp(this.map[j], this.map[Math.min(j + 1, this.map.length - 1)], i - j); }
  video(a) { let lo = 0, hi = this.map.length - 1; while (lo < hi) { const m = (lo + hi) >> 1; if (this.map[m] < a) lo = m + 1; else hi = m; } return lo * this.dt; }
  state(n) {
    const T = this.tracks[n], A = T.A; return (this['s_' + n] ??= (t) => {
      const root = Array.isArray(T.root[0]) ? flow(T.root, t) : T.root.slice(); while (root.length < 6) root.push(0);
      for (const [a, b, h] of A.hops ?? []) if (t > a && t < b) { const u = (t - a) / (b - a); root[1] += 4 * h * u * (1 - u); }
      const pose = A.fn ? A.fn(t) : T.pose.at(t); const br = A.breath ?? .006; pose[2] += Math.sin(t * 3.4 + (n === 'min' ? 1 : 0)) * br; pose[7] += Math.sin(t * 3.4 + .6) * br * 260;
      if (A.shake) { const k = typeof A.shake === 'function' ? A.shake(t) : A.shake; for (const c of [0, 1, 12, 13, 14, 15, 16, 17]) pose[c] += noise(t * 31 + c * 9) * .012 * k; }
      const grow = A.grow ? A.grow(t) : null; if (A.mod) A.mod(pose, root, t); return { pose, root, grow };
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
    const X = { a, v, S, T, st, fx, V, dir: this, post: O, stage, titan, pos: (n, b, t = a, off) => actors[n].boneAt(st[n](Math.max(0, t)), b, off), lights: [], cam };
    // กล้อง
    const c = S.cam(a, X); cam.position.copy(c.p); cam.up.set(0, 1, 0); cam.lookAt(c.l); if (c.roll) cam.rotateZ(c.roll * D); let sh = c.shake ?? .012;
    for (const h of S.hits) { const vt = v - (h.v ??= S.video(h.t)); if (vt >= 0 && vt < .8) sh += (h.shake ?? .1) * Math.exp(-vt * 7); }
    const f = v * 24, tw = S.camTime ? a * 24 : f; cam.position.addScaledVector(V(1, 0, 0).applyQuaternion(cam.quaternion), noise(tw * .55) * sh).addScaledVector(V(0, 1, 0).applyQuaternion(cam.quaternion), noise(tw * .55 + 50) * sh); cam.rotateZ(noise(tw * .4 + 90) * sh * .22); if (cam.position.y < .08) cam.position.y = .08;
    cam.fov = c.fov ?? 60; cam.near = c.near ?? .04; cam.far = 1500; cam.updateProjectionMatrix(); cam.updateMatrixWorld(); cam.matrixWorldInverse.copy(cam.matrixWorld).invert(); G.px.value = 2 * Math.tan(cam.fov * D / 2) / 1080;
    // ตัวละคร
    const opt = S.opt ? S.opt(a, X) : {};
    for (const n of ['min', 'pok']) { const A = actors[n]; if (!st[n]) { A.group.visible = false; continue; } A.update(st[n], a, 1 / 26, { smear: .55, ...(S.act ?? {}), ...(opt[n] ?? {}) }, cam); }
    fx.begin(); for (const t of Object.values(titan)) t.begin();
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
}
