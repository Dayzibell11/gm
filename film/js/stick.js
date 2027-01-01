// โครง stickman: วาดท่าเป็นเส้นก่อน แล้วค่อยส่งข้อต่อเข้ากระดูกโมเดล
//  1 ท่าคีย์ (มือเทียบอก เท้าเทียบพื้นหรือสะโพก)  2 ร่างเส้นในพิกัดโลก  3 ปักเท้า/ก้าว  4 เล็งเป้าตอนปะทะ
//  5 ท่าตามและแรงสะท้อน (สปริง)  6 ขาเอื้อมถึงพื้น  -> ข้อต่อ 240 ครั้งต่อวินาที ให้ Rig.solveStick หมุนกระดูกตาม
import { THREE, V, clamp, lerp, slope, herm, E, D, ss, noise, flow, TAU } from './core.js';
import { guard } from './gait.js';
import { flat, IDX as I, N } from './rig.js';

const Q = () => new THREE.Quaternion(), X0 = V(1, 0, 0), Y0 = V(0, 1, 0), Z0 = V(0, 0, 1);
export const qe = (y, p, r, o = Q()) => o.setFromAxisAngle(Y0, y * D).multiply(Q().setFromAxisAngle(X0, p * D)).multiply(Q().setFromAxisAngle(Z0, -r * D));
const flu = (a, i) => V(a[i + 1], a[i + 2], a[i]), HZ = 240, PRE = .1, POST = .35;
// ความยาวโครง (เมตร) เท่ากระดูกโมเดล: สะโพก เอว อก คอ
export const LEN = { pel: V(0, .884, .017), sp1: V(0, .085, .003), sp2: V(0, .153, -.015), neck: V(0, .281, -.017), hip: .08, leg: .388 + .396, arm: .29 + .218, sho: .153 };
const chest = (pel, qp, qc, o = V()) => o.copy(LEN.sp1).applyQuaternion(qp).add(pel).add(LEN.sp2.clone().applyQuaternion(qp.clone().slerp(qc, .5))).add(LEN.neck.clone().applyQuaternion(qc));
const BALL = .125;
const LEAD = { hips: .030, hips_r: .036, spine: .018, head: -.014 };

// ความลึกของการย่อ: คนสู้จริงยืนสูงกว่าที่วาด ย่อสุดเฉพาะท่าที่ตั้งใจ (ลงพื้น สไลด์ หมอบ)
const DEEP = [[0, -.001], [.02, .001], [.05, .016], [.10, .048], [.15, .080], [.20, .112], [.28, .170], [.36, .262], [.46, .42], [.56, .56], [9, 9]];
const deep = (d) => { if (d <= 0) return d; let i = 0; while (d > DEEP[i + 1][0]) i++; const a = DEEP[i], b = DEEP[i + 1]; return lerp(a[1], b[1], (d - a[0]) / (b[0] - a[0])); };

/** ท่าเดียว -> ช่องที่ใช้คั่นเฟรม: มือเก็บเทียบอก เท้าเก็บสองแบบ (พื้น / สะโพก) */
function draw(p, keep) {
  const f = flat(p); if (!p.air && !p.gait && !f.local && !keep) { const u = I.hips + 2, d = -f[u], e = d - deep(d); f[u] += e; if (!p.cs) { f[I.hand_l + 2] += e; f[I.hand_r + 2] += e; } for (const w of 'lr') { const z = I['foot_' + w] + 2; if (f[z] < .10 && Math.abs(f[I['footr_' + w] + 1]) < 8) f[z] = Math.min(f[z], .077); } }
  const k = { f, air: [0, 0], st: p.air || f.local ? 0 : 1, g: p.gait ? 1 : 0, ct: p.ct ?? [0, 0] }, qp = qe(f[I.hips_r], f[I.hips_r + 1], f[I.hips_r + 2]), qc = qp.clone().multiply(qe(f[I.spine], f[I.spine + 1], f[I.spine + 2])), pel = LEN.pel.clone().add(flu(f, I.hips)), c = chest(pel, qp, qc), ic = qc.clone().invert(), ip = qp.clone().invert(), a = new Float64Array(N + 12);
  a.set(f); const put = (i, v) => { a[i] = v.z; a[i + 1] = v.x; a[i + 2] = v.y; }, loc = f.local;
  'lr'.split('').forEach((s, j) => {
    const h = flu(f, I['hand_' + s]), e = flu(f, I['elbow_' + s]), t = flu(f, I['foot_' + s]), kn = flu(f, I['knee_' + s]);
    if (loc) { h.applyQuaternion(qp).add(pel); e.applyQuaternion(qp); }
    if (p.cs) h.add(c); // มือที่วาดเทียบโคนคอ ทิศตามหน้าตัวละคร
    put(I['hand_' + s], h.sub(c).applyQuaternion(ic)); put(I['elbow_' + s], e.normalize().applyQuaternion(ic));
    const w = loc ? t.clone().applyQuaternion(qp).add(pel) : t.clone(), l = loc ? t.clone() : t.clone().sub(pel).applyQuaternion(ip); put(I['foot_' + s], w); put(N + j * 6, l);
    if (loc) { put(N + j * 6 + 3, kn.clone().normalize()); put(I['knee_' + s], kn.applyQuaternion(qp)); const r = I['footr_' + s]; k.fl ??= [0, 0]; k.fl[j] = 1; a[r] += f[I.hips_r]; a[r + 1] += f[I.hips_r + 1]; }
    else { put(I['knee_' + s], kn.clone().normalize()); put(N + j * 6 + 3, kn.normalize().applyQuaternion(ip)); }
    k.air[j] = p.air || loc ? 1 : w.y > .2 ? 1 : 0;
  });
  k.a = a; return k;
}

export class StickTrack {
  /** keys [[t, ท่า, ease?]]; root ฟังก์ชันของเวลา -> [x,y,z,yaw,pitch,roll]; o = {len, slide, aim, react, shake, loose, lead} */
  constructor(keys, root, o) { this.k = keys.map(([t, p, e]) => ({ t, e, ...draw(p, o.deep) })).sort((a, b) => a.t - b.t); this.root = root; this.o = { slide: [], aim: [], react: [], loose: 1, lead: 1, ...Object.fromEntries(Object.entries(o).filter(([, v]) => v !== undefined)) }; }
  seg(t) { const k = this.k; let i = 0; while (i < k.length - 2 && t > k[i + 1].t) i++; return i; }
  ch(i, t, c) { // คั่นหนึ่งช่องที่เวลา t
    const k = this.k; if (k.length === 1) return k[0].a[c]; const A = k[i], B = k[i + 1], h = B.t - A.t || 1e-6, u = clamp((t - A.t) / h), a = A.a[c], b = B.a[c];
    if (B.e && B.e !== 'f') return lerp(a, b, E[B.e](u)); if (a === b && (!k[i - 1] || !k[i + 2])) return a;
    const p = k[i - 1], q = k[i + 2], d = (b - a) / h, pe = A.e && A.e !== 'f', qe2 = q?.e && q.e !== 'f';
    const ma = p && !pe ? slope(A.t - p.t, h, (a - p.a[c]) / (A.t - p.t || 1e-6), d) : 0, mb = q && !qe2 ? slope(h, q.t - B.t, d, (q.a[c] - b) / (q.t - B.t || 1e-6)) : 0; return herm(a, b, ma, mb, h, u);
  }
  /** ร่างเส้นดิบในพิกัดโลก */
  rough(t) {
    const i = this.seg(t), k = this.k, kA = k[i], kB = k[i + 1] ?? kA, gu = clamp((t - kA.t) / (kB.t - kA.t || 1e-6)), gw = lerp(kA.g, kB.g, gu), L = this.o.lead * (1 - gw), idx = {}; for (const n in LEAD) idx[n] = [this.seg(t + LEAD[n] * L), t + LEAD[n] * L]; const g3 = (n, j = i, tt = t) => { const b = typeof n === 'number' ? n : I[n]; return [this.ch(j, tt, b), this.ch(j, tt, b + 1), this.ch(j, tt, b + 2)]; };
    const r = this.root(t), rq = Q().setFromEuler(new THREE.Euler((r[4] ?? 0) * D, r[3] * D, (r[5] ?? 0) * D, 'YXZ')), ro = V(r[0], r[1] + .9, r[2]).sub(V(0, .9, 0).applyQuaternion(rq)), W = (v) => v.applyQuaternion(rq).add(ro);
    const H = g3('hips', ...idx.hips), hr = g3('hips_r', ...idx.hips_r), sp = g3('spine', ...idx.spine), hd = g3('head', ...idx.head), qp0 = qe(...hr), qp = rq.clone().multiply(qp0), qc = qp.clone().multiply(qe(...sp)), qh = qc.clone().multiply(qe(...hd)), pl = LEN.pel.clone().add(V(H[1], H[2], H[0]));
    const s = { t, gw, st: lerp(kA.st, kB.st, gu) * (1 - gw), ct: kA.g && kB.g ? [0, 1].map((j) => lerp(kA.ct[j], kB.ct[j], gu) > .5) : null, root: r, rq, pel: W(pl.clone()), qp, qc, qh, x: new Float64Array(17) }, c = chest(s.pel, qp, qc); s.c = c;
    'lr'.split('').forEach((d, j) => {
      const h = g3('hand_' + d), e = g3('elbow_' + d); s['h' + d] = V(h[1], h[2], h[0]).applyQuaternion(qc).add(c); s['e' + d] = V(e[1], e[2], e[0]).applyQuaternion(qc).normalize();
      const A = k[i], B = k[i + 1] ?? A, air = A.air[j] || B.air[j]; let f, kn;
      if (air) { const l = g3(N + j * 6), m = g3(N + j * 6 + 3); f = V(l[1], l[2], l[0]).applyQuaternion(qp).add(s.pel); kn = V(m[1], m[2], m[0]).applyQuaternion(qp); } else { const l = g3('foot_' + d), m = g3('knee_' + d); f = W(V(l[1], l[2], l[0])); kn = V(m[1], m[2], m[0]).applyQuaternion(rq); }
      const fr = g3('footr_' + d); s['f' + d] = f; s['k' + d] = kn.normalize(); s['q' + d] = rq.clone().multiply(qe(...fr)); s['a' + d] = air;
    });
    'twist_l twist_r clav_l clav_r ww_l ww_r open_l open_r grab wrist_l wrist_r'.split(' ').reduce((o, n) => { const m = n.startsWith('clav') ? 2 : n.startsWith('wrist') ? 3 : 1; for (let q = 0; q < m; q++) s.x[o + q] = this.ch(i, t, I[n] + q); return o + m; }, 0);
    return s;
  }
  /** อบทั้งช็อต: other(ชื่อข้อ, เวลา) ให้ตำแหน่งข้อของคู่ต่อสู้สำหรับเล็ง */
  bake(other) {
    const o = this.o, n = Math.ceil((o.len + PRE + POST) * HZ) + 1, T = (i) => i / HZ - PRE, R = this.R = Array.from({ length: n }, (_, i) => this.rough(T(i))), h = 1 / HZ, at = (t) => clamp(Math.round((t + PRE) * HZ), 0, n - 1);
    this.feet(R, T, n, at); this.weight(R, T, n);
    // เล็งมือเท้าให้ถึงเป้าตรงเฟรมปะทะ
    const hot = { hl: new Float32Array(n), hr: new Float32Array(n) };
    for (const m of o.aim) { const key = ({ hand: 'h', foot: 'f' })[m.limb.slice(0, 4)] + m.limb.slice(-1), i0 = at(m.t), tg = typeof m.to === 'function' ? m.to(other) : m.to; const s = R[i0]; if (tg) { const off = V(tg.x, tg.y, tg.z).sub(s[key]).multiplyScalar(m.w ?? 1); off.clampLength(0, m.max ?? .5); for (let i = at(m.t - (m.a ?? .16)); i <= at(m.t + (m.b ?? .16)); i++) { const t = T(i), w = t < m.t ? ss(m.t - (m.a ?? .16), m.t, t) : 1 - ss(m.t + .03, m.t + (m.b ?? .16), t); R[i][key].addScaledVector(off, w); } } }
    for (const [t, l] of o.strikes ?? []) if (l.startsWith('hand')) for (let i = at(t - .10); i <= at(t + .06); i++) { const u = T(i); hot['h' + l.slice(-1)][i] = Math.max(hot['h' + l.slice(-1)][i], u < t ? ss(t - .10, t - .02, u) : 1 - ss(t + .015, t + .06, u)); }
    // ท่าตาม: อกตามสะโพก หัวตามอก มือตามอก ด้วยสปริงที่แกว่งเลยแล้วค่อยนิ่ง
    const spring = (get, f, z, r) => { const w = f * Math.PI * 2, tau = Math.round((1 - r) * 2 * z / w * HZ), x = [], v = V(), p = get(0).clone(), pr = p.clone(); for (let i = 0; i < n; i++) { const g = get(Math.min(n - 1, i + tau)), dg = g.clone().sub(pr).multiplyScalar(HZ); pr.copy(g); v.addScaledVector(g.clone().sub(p).multiplyScalar(w * w).addScaledVector(v, -2 * z * w).addScaledVector(dg, 2 * z * w * r), h); p.addScaledVector(v, h); x.push(p.clone()); } return x; };
    const log = (q) => { const s = q.w < 0 ? -1 : 1, a = V(q.x * s, q.y * s, q.z * s), l = a.length(); return l < 1e-7 ? V() : a.multiplyScalar(2 * Math.atan2(l, q.w * s) / l); }, exp = (v) => { const l = v.length(); return l < 1e-7 ? Q() : Q().setFromAxisAngle(v.clone().multiplyScalar(1 / l), l); };
    const rc = R.map((s) => log(s.qp.clone().invert().multiply(s.qc))), rh = R.map((s) => log(s.qc.clone().invert().multiply(s.qh))), ho = 'lr'.split('').map((d) => R.map((s) => s['h' + d].clone().sub(s.c).applyQuaternion(s.qc.clone().invert())));
    const lo = o.loose, C = spring((i) => rc[i], 4.6, lerp(.95, .52, lo), .62), H = spring((i) => rh[i], 4.2, lerp(.95, .50, lo), .55), A = ho.map((q) => spring((i) => q[i], 7.5, lerp(.95, .56, lo), .66)), py = spring((i) => V(0, R[i].pel.y, 0), 5.2, .62, .72);
    // แรงกระแทก: ดันสะโพก พับอก สะบัดหัว
    const kick = (t, w, d) => (t <= 0 ? 0 : Math.exp(-d * t) * Math.sin(w * t) * 1.7);
    for (let i = 0; i < n; i++) {
      const s = R[i], t = T(i), grounded = !s.al || !s.ar; s.wl = s.hl.clone(); s.wr = s.hr.clone(); if (grounded) s.pel.y = lerp(s.pel.y, py[i].y, .8 * lo * (1 - s.gw));
      const ax = V(), hx = V(), push = V(), hb = V(); for (const m of o.react) { const e = t - m.t; if (e <= 0 || e > 1.4) continue; const d = V(...m.dir).normalize(), k = m.k ?? 1, a = V(0, 1, 0).cross(d); const bl = kick(e, 13, 6.5), hl = kick(e - .018, 15, 6); ax.addScaledVector(a, bl * .34 * k * (m.part === 'head' ? .6 : m.part === 'gut' ? -1.1 : 1)); hx.addScaledVector(a, hl * .62 * k * (m.part === 'head' ? 1.5 : m.part === 'gut' ? .9 : .55)); ax.y += (m.spin ?? 0) * bl * .5 * k; hx.y += (m.spin ?? 0) * hl * .6 * k; push.addScaledVector(d, kick(e, 9, 5.5) * .085 * k); hb.addScaledVector(d, kick(e, 17, 9) * .15 * k); }
      s.pel.add(push); s.qc = s.qp.clone().multiply(exp(C[i].lerp(rc[i], s.gw))); if (s.life) s.qc.multiply(qe(...s.life)); if (ax.lengthSq() > 1e-9) s.qc.premultiply(exp(ax)); s.qh = s.qc.clone().multiply(exp(H[i].lerp(rh[i], s.gw))); if (hx.lengthSq() > 1e-9) s.qh.premultiply(exp(hx)); s.c = chest(s.pel, s.qp, s.qc);
      'lr'.split('').forEach((d, j) => { const p = A[j][i].clone().lerp(ho[j][i], s.gw).applyQuaternion(s.qc).add(s.c).add(hb), g = s['w' + d], w = Math.max(hot['h' + d][i], s.x[10] > .3 ? 1 : 0); s['h' + d] = p.lerp(g, w); if (s['h' + d].y < .035) s['h' + d].y = .035; });
    }
    for (const d of 'lr') { this.inert(R, n, 'f' + d, 'pel', .05, 20); this.inert(R, n, 'h' + d, 'c', .06, 26); }
    for (let i = 0; i < n; i++) { const s = R[i], iq = s.qc.clone().invert(); 'lr'.split('').forEach((d, j) => { const v = s['h' + d].clone().sub(s.c).applyQuaternion(iq); v.x -= (j ? -1 : 1) * LEN.sho; v.y += .03; const near = .17 - v.length(); if (near > 0) { const q = near * near / .17 + near * .6; v.z += q; v.y -= q * .4; s['h' + d].add(V(0, -q * .4, q).applyQuaternion(s.qc)); } v.multiplyScalar(1 / LEN.arm); const ab = Math.abs(v.x); s.x[2 + j * 2] = clamp(s.x[2 + j * 2] + clamp((v.z - .45) * 24, -7, 12), -25, 32); s.x[3 + j * 2] = clamp(s.x[3 + j * 2] + clamp((v.y + .15 + ab * .15) * 15, 0, 15), -10, 34); }); }
    this.reach(R, n); this.poles(R, n); this.n = n; this.hips = null; return this;
  }
  /** ปักเท้า: เท้าที่แตะพื้นอยู่กับที่จริง พอร่างดิบเลื่อนไกลค่อยก้าว */
  feet(R, T, n, at) {
    const G = .077, o = this.o, slide = (t) => o.slide.some(([a, b]) => t >= a && t < b), free = (t, d) => o.nolock || (o.free ?? []).some(([a, b, q]) => t >= a && t < b && (!q || q === d)), busy = [-1, -1], P = [], thr = o.thr ?? .13;
    const raw = 'lr'.split('').map((d) => R.map((s) => s['f' + d].clone())), gr = raw.map((q, j) => q.map((v, i) => !free(T(i), 'lr'[j]) && v.y < .15)), st = [0, 1].map(() => ({ L: null, off: V(), step: null, prev: false }));
    for (let i = 0; i < n; i++) for (const j of (i % 2 ? [1, 0] : [0, 1])) {
      const s = R[i], d = 'lr'[j], S = st[j], v = raw[j][i], t = T(i), out = s['f' + d]; let up = 0, pitch = 0;
      if (s.ct && !free(t, d)) {
        const g0 = s.root[1], ball = V(0, -.077, BALL).applyQuaternion(s['q' + d]); S.step = null;
        if (!s.ct[j]) S.rel = false; else if (S.B && !S.rel) { const hp = V((j ? -1 : 1) * LEN.hip, -.025, 0).applyQuaternion(s.qp).add(s.pel); if (hp.distanceTo(V().copy(S.B).sub(ball)) > LEN.leg * .992 && V(0, 0, 1).applyQuaternion(s.rq).dot(hp.clone().sub(S.B)) > .1) S.rel = true; } // ขาเหยียดสุดแล้ว: ถีบออกจากพื้น
        const on = s.ct[j] && !S.rel; if (on) { if (!S.B) { S.B = v.clone().add(S.off).add(ball); S.b0 = Math.max(0, S.B.y - g0); S.bi = i; } out.copy(S.B).sub(ball); out.y = g0 + S.b0 * Math.exp(-(i - S.bi) / HZ * 45) - ball.y; S.L = out.clone(); S.off.copy(out).sub(v); S.prev = true; }
        else { S.B = null; S.off.multiplyScalar(Math.exp(-11 / HZ)); out.copy(v).add(S.off); const lo = Math.min(ball.y, V(0, -.077, -.05).applyQuaternion(s['q' + d]).y); if (!o.nofloor) out.y = Math.max(out.y, g0 - lo + .004); S.prev = false; }
        s['g' + d] = on; continue;
      }
      S.B = null;
      if (gr[j][i]) {
        if (slide(t)) { if (!S.sl) { S.off.copy(S.prev ? S.L : v.clone().add(S.off)).sub(v).setY(0); S.sl = true; } S.off.multiplyScalar(Math.exp(-16 / HZ)); S.L = v.clone().add(S.off); S.step = null; out.set(S.L.x, Math.max(G, Math.min(v.y, .11)), S.L.z); S.prev = true; continue; } S.sl = false;
        if (!S.prev) { S.L = v.clone().add(S.off); S.step = null; S.off.set(0, 0, 0); }
        if (!S.step) { const O = st[1 - j], la = Math.min(n - 1, i + Math.round(.12 * HZ)), dv = raw[j][la], far = gr[j][la] ? Math.hypot(dv.x - S.L.x, dv.z - S.L.z) : 0; if (far > thr && (!O.step || far > .34)) { const du = clamp(.13 + .14 * far, .14, .26); let e = Math.min(n - 1, i + Math.round(du * HZ)); let f = Math.min(n - 1, e + Math.round(.10 * HZ)); while (f > e && !gr[j][f]) f--; S.step = { i0: i, i1: e, a: S.L.clone(), b: raw[j][f].clone(), h: clamp(far * .20, .035, .15) }; } }
        if (S.step) { const q = S.step, u = clamp((i - q.i0) / (q.i1 - q.i0)), w = u * u * (3 - 2 * u); S.L.lerpVectors(q.a, q.b, w); up = Math.sin(Math.PI * u) * q.h; (s.sw ??= [0, 0])[j] = Math.sin(Math.PI * u) ** 2; pitch = (u < .5 ? 34 : -14) * Math.sin(Math.PI * u) * clamp(q.h * 9); if (u >= 1) S.step = null; }
        { // พุ่งไกลเกินขา: ลากปลายเท้าตามตัว ไม่ใช่ทรุดตัวลง
          const hp = V((j ? -1 : 1) * LEN.hip, -.025, 0).applyQuaternion(s.qp).add(s.pel), dh = hp.y - .10 - (G + .11), hm = Math.sqrt(Math.max(.02, (LEN.leg * .985) ** 2 - dh * dh)), x = S.L.x - hp.x, z = S.L.z - hp.z, r = Math.hypot(x, z); if (r > hm && !o.plant) { const k = (r - hm) / r; S.L.x -= x * k; S.L.z -= z * k; if (S.step) { S.step.a.x -= x * k; S.step.a.z -= z * k; } } }
        out.set(S.L.x, clamp(v.y, G, .115) + up, S.L.z); if (pitch) s['q' + d] = s['q' + d].clone().multiply(qe(0, pitch, 0)); S.prev = true;
      } else { if (S.prev) S.off.copy(S.L).sub(raw[j][i]).setY(0); S.step = null; S.off.multiplyScalar(Math.exp(-14 / HZ)); out.copy(v).add(S.off); if (out.y < G && !o.nofloor) out.y = G; S.prev = false; }
      s['g' + d] = S.prev && !S.step;
    }
  }
  /** น้ำหนักตัว: ตอนก้าวสะโพกย้ายไปบนขาค้ำและเอียงตามจริง  ตอนตั้งการ์ดโยกตัวตามคนจริง (เบาลงเมื่อกำลังออกแรง) */
  weight(R, T, n) {
    const o = this.o, g = [], life = o.life ?? 1, ph = (o.seed ?? 0) * 2.3, spd = new Float32Array(n), q0 = Q(); let e = 0;
    for (let i = 0; i < n; i++) { const a = R[Math.max(0, i - 6)], b = R[Math.min(n - 1, i + 6)], v = (a.hl.distanceTo(b.hl) + a.hr.distanceTo(b.hr) + 2 * a.pel.distanceTo(b.pel)) * HZ / 12; e = Math.max(v, e * Math.exp(-3.5 / HZ)); spd[i] = e; } e = 0; for (let i = n - 1; i >= 0; i--) { e = Math.max(spd[i], e * Math.exp(-9 / HZ)); spd[i] = e; }
    for (let i = 0; i < n; i++) {
      const s = R[i]; if (s.st <= 0) continue; const up = s.pel.y - s.root[1], k = life * s.st * (1 - .75 * ss(.5, 3.2, spd[i])) * ss(.45, .72, up), stand = ss(.855, .88, up), a = guard(T(i) * lerp(1, .55, stand) + ph, g), kp = k * lerp(.85, .30, stand), kr = k * lerp(.42, .16, stand);
      s.pel.add(V(a[0], Math.min(a[1], .02) * lerp(1, .15, stand), a[2]).multiplyScalar(kp).applyQuaternion(s.rq)); s.qp = s.qp.clone().multiply(qe(a[3] * kr, a[4] * kr, a[5] * kr, q0)); s.qc = s.qc.clone(); s.life = [a[6] * kr, a[7] * kr, a[8] * kr];
      for (const [j, d, c] of [[0, 'l', 'r'], [1, 'r', 'l']]) if (s.sw?.[j]) { const w = s.sw[j] * s.st, f = s['f' + c], x = V(f.x - s.pel.x, 0, f.z - s.pel.z).clampLength(0, .30); s.pel.addScaledVector(x, .20 * w); s.pel.y += .012 * w; s.qp.multiply(qe(0, 0, (j ? 1 : -1) * 4.5 * w, q0)); }
    }
  }
  /** ขาเหยียดไม่ถึงให้ยกส้นหมุนบนปลายเท้า ยังไม่ถึงให้ย่อสะโพก */
  reach(R, n) {
    const o = this.o, M = LEN.leg * .996, low = new Float32Array(n);
    const hips = (s, sg) => V(sg * LEN.hip, -.025, 0).applyQuaternion(s.qp).add(s.pel), rh = Math.round(.035 * HZ);
    for (const [d, sg] of [['l', 1], ['r', -1]]) {
      const up = new Float32Array(n), sm = new Float32Array(n); for (let i = 0; i < n; i++) if (R[i]['g' + d]) { const L = hips(R[i], sg).distanceTo(R[i]['f' + d]); if (L > M) up[i] = Math.min(.13, (L - M) * 1.5); }
      for (let k = 0; k < 2; k++) { const q = k ? sm.slice() : up; for (let i = 0; i < n; i++) { let a = 0, b = 0; for (let j = Math.max(0, i - rh); j <= Math.min(n - 1, i + rh); j++) { a += q[j]; b++; } sm[i] = a / b; } } // ส้นเริ่มยกก่อนและวางช้ากว่า ไม่เด้งเป็นเฟรมเดียว
      for (let i = 0; i < n; i++) { const s = R[i], f = s['f' + d], lift = sm[i]; if (lift > .001) { f.y += lift; f.addScaledVector(V(0, 0, 1).applyQuaternion(s['q' + d]).setY(0).normalize(), lift * .35); s['q' + d] = s['q' + d].clone().multiply(qe(0, lift / .13 * 48, 0)); } if (!s['g' + d]) continue; const hip = hips(s, sg); if (hip.distanceTo(f) > M) { const h2 = Math.hypot(hip.x - f.x, hip.z - f.z), need = Math.sqrt(Math.max(0, M * M - h2 * h2)) + f.y; low[i] = Math.max(low[i], Math.min(lerp(o.plant ? .35 : .15, .05, s.gw), hip.y - need)); } }
    }
    const w = Math.round(.05 * HZ), mx = new Float32Array(n), sm = new Float32Array(n); for (let i = 0; i < n; i++) for (let k = Math.max(0, i - w); k <= Math.min(n - 1, i + w); k++) if (low[k] > mx[i]) mx[i] = low[k];
    for (let i = 0; i < n; i++) { let a = 0, b = 0; for (let k = Math.max(0, i - w); k <= Math.min(n - 1, i + w); k++) { a += mx[k]; b++; } sm[i] = a / b; if (sm[i] > 0) for (const k of ['pel', 'c', 'hl', 'hr']) R[i][k].y -= sm[i] * (k[0] === 'h' && k !== 'pel' ? .7 : 1); }
  }
  /** มือเท้ามีมวล: ตำแหน่งที่กระโดดในพริบตา (เปลี่ยนจากลอยเป็นยืน ปล่อยล็อก) ให้ไหลต่อจากเดิมแล้วค่อยเข้าที่ */
  inert(R, n, key, ref, lim, rate) {
    const off = V(), k = Math.exp(-rate / HZ), P = R.map((s) => s[key].clone().sub(s[ref])), vp = V(), vn = V(), b = V();
    for (let i = 1; i < n; i++) {
      if (i > 1 && i < n - 1) { vp.copy(P[i - 1]).sub(P[i - 2]); vn.copy(P[i + 1]).sub(P[i]); b.copy(P[i]).sub(P[i - 1]).addScaledVector(vp, -.5).addScaledVector(vn, -.5); if (b.length() > lim && b.length() > .8 * vp.distanceTo(vn)) off.sub(b); } // กระโดดจริง ไม่ใช่แค่เปลี่ยนความเร็วตอนกระแทก
      if (off.lengthSq() > 1e-8) { off.clampLength(0, .9); R[i][key].add(off); off.multiplyScalar(k); if (key[0] === 'f' && !this.o.nofloor && R[i][key].y < .077) R[i][key].y = .077; }
    }
  }
  /** ศอกและเข่าหมุนรอบแกนแขนขาอย่างต่อเนื่อง (กรองไปและกลับ) ไม่พลิกข้างตอนแขนเกือบตรงกับทิศที่วาด */
  poles(R, n) {
    // มุมรอบแกนแขนขาในกรอบที่เลื่อนตามแกน (ไม่หมุนเอง) เฉลี่ยถ่วงน้ำหนักตามความชัดของทิศที่วาด: พลิกข้างได้แบบหมุนผ่าน ไม่ใช่กระโดด
    const run = (get, key, sec) => {
      const ax = [], U = [], th = new Float64Array(n), wt = new Float64Array(n), ry = Q(); let u = null, last = 0;
      for (let i = 0; i < n; i++) { const a = get(R[i]).normalize(); if (!u) { u = V(0, 1, 0).addScaledVector(a, -a.y); if (u.lengthSq() < .01) u.set(1, 0, 0).addScaledVector(a, -a.x); u.normalize(); } else { ry.setFromUnitVectors(ax[i - 1], a); u = u.clone().applyQuaternion(ry).addScaledVector(a, 0); u.addScaledVector(a, -u.dot(a)).normalize(); } ax.push(a); U.push(u); const t = R[i][key], w = a.clone().cross(u), x = t.dot(u), y = t.dot(w), m = Math.hypot(x, y); let q = Math.atan2(y, x); q += Math.round((last - q) / TAU) * TAU; th[i] = q; wt[i] = clamp((m - .03) / .4) ** 2 + .02; if (m > .12) last = q; else th[i] = last; }
      const r = Math.round(sec * 3.6 * HZ), g = Array.from({ length: 2 * r + 1 }, (_, k) => Math.exp(-(((k - r) / (sec * HZ)) ** 2) / 2));
      for (let i = 0; i < n; i++) { let a = 0, b = 0; for (let k = Math.max(0, i - r); k <= Math.min(n - 1, i + r); k++) { const w = g[k - i + r] * wt[k]; a += w * th[k]; b += w; } const q = a / b; R[i][key] = U[i].clone().multiplyScalar(Math.cos(q)).addScaledVector(ax[i].clone().cross(U[i]), Math.sin(q)).normalize(); }
    };
    for (const [d, sg] of [['l', 1], ['r', -1]]) { run((s) => s['h' + d].clone().sub(V(sg * LEN.sho, -.03, 0).applyQuaternion(s.qc).add(s.c)), 'e' + d, .028); run((s) => s['f' + d].clone().sub(V(sg * LEN.hip, -.025, 0).applyQuaternion(s.qp).add(s.pel)), 'k' + d, .022); }
  }
  /** โครงเส้นที่เวลา t (คั่นระหว่างตัวอย่าง) */
  at(t) {
    const R = this.R, f = clamp((t + PRE) * HZ, 0, this.n - 1.001), i = Math.floor(f), u = f - i, a = R[i], b = R[i + 1], s = { root: Array.from(a.root, (v, k) => lerp(v, b.root[k], u)), x: a.x.map((v, k) => lerp(v, b.x[k], u)), stick: true };
    for (const k of ['pel', 'c', 'hl', 'hr', 'el', 'er', 'fl', 'fr', 'kl', 'kr']) s[k] = a[k].clone().lerp(b[k], u); for (const k of ['qp', 'qc', 'qh', 'ql', 'qr']) s[k] = a[k].clone().slerp(b[k], u); return s;
  }
}

/** ข้อต่อครบทุกจุดของโครงเส้น จากกระดูกที่แก้แล้ว (เส้นกับโมเดลจึงตรงกันเสมอ) */
export const JOINTS = ['pelvis', 'spine_02', 'neck_01', 'head', 'upperarm_l', 'lowerarm_l', 'hand_l', 'upperarm_r', 'lowerarm_r', 'hand_r', 'thigh_l', 'calf_l', 'foot_l', 'thigh_r', 'calf_r', 'foot_r'];
const LIMB = [['pelvis', 'spine_02', 'neck_01', 'head'], ['neck_01', 'upperarm_l', 'lowerarm_l', 'hand_l', 'tip_l'], ['neck_01', 'upperarm_r', 'lowerarm_r', 'hand_r', 'tip_r'], ['pelvis', 'thigh_l', 'calf_l', 'foot_l', 'toe_l'], ['pelvis', 'thigh_r', 'calf_r', 'foot_r', 'toe_r']];
export function joints(actor, st) {
  const J = {}, M = actor.evalAt(st, actor.tmp), r = actor.tmp; for (const n of JOINTS) J[n] = actor.bone(n, r, M); J.top = actor.bone('head', r, M, [0, .20, .02]); J.nose = actor.bone('head', r, M, [0, .09, .12]);
  for (const s of 'lr') { J['toe_' + s] = actor.bone('foot_' + s, r, M, [0, -.055, .15]); J['tip_' + s] = actor.bone('hand_' + s, r, M, [0, -.09, .01]); } return J;
}
/** วาดโครงเส้นบนแคนวาส 2 มิติด้วยกล้องของหนัง */
export function sketch(g, W, H, cam, J, col, w = .055, al = 1) {
  const f = 1 / Math.tan(cam.fov * D / 2) * H / 2, pr = (p) => { const v = p.clone().applyMatrix4(cam.matrixWorldInverse), z = -v.z; return z < .05 ? null : [W / 2 + v.x / z * f, H / 2 - v.y / z * f, f / z]; };
  g.globalAlpha = al; g.lineCap = g.lineJoin = 'round'; g.strokeStyle = g.fillStyle = col;
  for (const L of LIMB) for (let i = 0; i < L.length - 1; i++) { const a = pr(J[L[i]]), b = pr(J[L[i + 1]]); if (!a || !b) continue; const k = i > 2 ? .8 : 1; g.lineWidth = clamp((a[2] + b[2]) / 2 * w * k, 1.2, H * .12); g.beginPath(); g.moveTo(a[0], a[1]); g.lineTo(b[0], b[1]); g.stroke(); }
  const a = pr(J.head.clone().lerp(J.top, .5)); if (a) { const r = clamp(a[2] * .125, 2, H * .5); g.beginPath(); g.arc(a[0], a[1], r, 0, 7); g.fill(); const e = pr(J.nose); if (e && al > .9) { g.fillStyle = '#fff'; g.beginPath(); g.arc(e[0], e[1], r * .22, 0, 7); g.fill(); } }
  g.globalAlpha = 1; return pr;
}
export const rootFn = (r) => (Array.isArray(r[0]) ? (t) => flow(r, t) : () => r.slice());
