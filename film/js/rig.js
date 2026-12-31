// ท่า (เป้ามือเท้า) -> การหมุนกระดูก: สูตรเดียวกับ Tools/build_characters.py แต่คิดสดทุกเฟรม
import { THREE, V, clamp, lerp, slope, herm, E, D } from './core.js';

// ลำดับช่องของท่าแบบแบน
const CH = ['hips', 'hips_r', 'spine', 'head', 'hand_l', 'hand_r', 'elbow_l', 'elbow_r', 'foot_l', 'foot_r', 'footr_l', 'footr_r', 'knee_l', 'knee_r', 'wrist_l', 'wrist_r'];
const I = Object.fromEntries(CH.map((c, i) => [c, i * 3])); let at = CH.length * 3;
for (const [k, n] of [['twist_l', 1], ['twist_r', 1], ['clav_l', 2], ['clav_r', 2], ['ww_l', 1], ['ww_r', 1], ['open_l', 1], ['open_r', 1], ['grab', 1]]) { I[k] = at; at += n; }
export const N = at; export const IDX = I;
const PEL = [.017, 0, .884];

const rotv = (v, e, inv) => { // (f,l,u) หมุนด้วย yaw,pitch,roll
  let x = v[1], y = -v[0], z = v[2]; const [yw, p, r] = e.map((a) => a * D);
  const rz = (a) => { const c = Math.cos(a), s = Math.sin(a);[x, y] = [x * c - y * s, x * s + y * c]; }, rx = (a) => { const c = Math.cos(a), s = Math.sin(a);[y, z] = [y * c - z * s, y * s + z * c]; }, ry = (a) => { const c = Math.cos(a), s = Math.sin(a);[x, z] = [x * c + z * s, -x * s + z * c]; };
  if (inv) { rz(-yw); rx(-p); ry(-r); } else { ry(r); rx(p); rz(yw); }
  return [-y, x, z];
};
export function flat(p) {
  const o = new Float64Array(N);
  for (const c of CH) { const v = p[c]; if (v) for (let i = 0; i < 3; i++) o[I[c] + i] = v[i]; }
  for (const s of 'lr') { o[I['twist_' + s]] = p['twist_' + s] ?? 0; const c = p['clav_' + s] ?? [0, 0]; o[I['clav_' + s]] = c[0]; o[I['clav_' + s] + 1] = c[1]; o[I['ww_' + s]] = p['wrist_' + s] ? 1 : 0; o[I['open_' + s]] = p['open_' + s] ?? p.open ?? 0; }
  o[I.grab] = p.grab ?? 0; o.local = !!p.local; return o;
}
/** แปลงท่าให้มือเท้าอ้างอิงสะโพก หรือกลับเป็นอ้างอิงพื้น */
function conv(o, local) {
  if (o.local === local) return o;
  const q = Float64Array.from(o), e = [o[3], o[4], o[5]], c = PEL.map((v, i) => v + o[i]); q.local = local;
  const get = (k) => [o[I[k]], o[I[k] + 1], o[I[k] + 2]], put = (k, v) => { q[I[k]] = v[0]; q[I[k] + 1] = v[1]; q[I[k] + 2] = v[2]; };
  for (const k of ['hand_l', 'hand_r', 'foot_l', 'foot_r']) { const v = get(k); put(k, local ? rotv(v.map((a, i) => a - c[i]), e, true) : rotv(v, e, false).map((a, i) => a + c[i])); }
  for (const k of ['elbow_l', 'elbow_r', 'knee_l', 'knee_r']) put(k, rotv(get(k), e, local));
  const sg = local ? -1 : 1; for (const k of ['footr_l', 'footr_r']) { const v = get(k); put(k, [v[0] + sg * e[0], v[1] + sg * e[1], v[2]]); }
  return q;
}
// ช่องที่ตามหลังสะโพก: สะโพกนำ ลำตัวตาม มือปลายสุด (วินาที)
const LEAD = new Float64Array(N); for (const [k, v] of [['hips', .028], ['hips_r', .034], ['spine', .018], ['head', -.012]]) for (let i = 0; i < 3; i++) LEAD[I[k] + i] = v;

export class PoseTrack {
  /** keys: [t, pose, ease?]  ease ว่าง = ไหลผ่าน (pchip) */
  constructor(keys, lead = 1) { this.k = keys.map(([t, p, e]) => ({ t, p: flat(p), e })); this.k.sort((a, b) => a.t - b.t); this.lead = lead; }
  seg(t) { const k = this.k; let i = 0; while (i < k.length - 2 && t > k[i + 1].t) i++; return i; }
  at(t, out = new Float64Array(N)) {
    const k = this.k; if (k.length === 1) { out.set(k[0].p); out.local = k[0].p.local; return out; }
    const i = this.seg(t), loc = k[i].p.local || k[i + 1].p.local; out.local = loc;
    for (let c = 0; c < N; c++) {
      const L = LEAD[c] && !loc ? LEAD[c] * this.lead : 0, tt = t + L, j = L ? this.seg(tt) : i;
      const K = (n) => (k[n] ? conv2(k[n], loc)[c] : null), A = k[j], B = k[j + 1], h = B.t - A.t, u = clamp((tt - A.t) / h), a = K(j), b = K(j + 1);
      if (B.e && B.e !== 'f') { out[c] = lerp(a, b, E[B.e](u)); continue; }
      const d = (b - a) / h, p = k[j - 1], q = k[j + 2], pe = A.e && A.e !== 'f', qe = q?.e && q.e !== 'f';
      const ma = p && !pe ? slope(A.t - p.t, h, (a - K(j - 1)) / (A.t - p.t), d) : 0, mb = q && !qe ? slope(h, q.t - B.t, d, (K(j + 2) - b) / (q.t - B.t)) : 0;
      out[c] = herm(a, b, ma, mb, h, u);
    }
    return out;
  }
}
const conv2 = (key, loc) => (loc ? (key.L ??= conv(key.p, true)) : (key.W ??= conv(key.p, false)));

const X0 = V(1, 0, 0), Y0 = V(0, 1, 0), Z0 = V(0, 0, 1), Q = () => new THREE.Quaternion(), qa = Q(), qb = Q(), qc = Q(), va = V(), vb = V(), M3 = new THREE.Matrix4();
const euler = (y, p, r, o = Q()) => o.setFromAxisAngle(Y0, y * D).multiply(qa.setFromAxisAngle(X0, p * D)).multiply(qb.setFromAxisAngle(Z0, -r * D));
const frame = (d, pole, o) => { const x = d.clone().normalize(), n = x.clone().cross(pole).normalize(), b = x.clone().cross(n); M3.makeBasis(x, n, b); return o.setFromRotationMatrix(M3); };

export class Rig {
  constructor(meta, fist, open) {
    this.names = meta.bones.map((b) => b.n); this.ix = Object.fromEntries(this.names.map((n, i) => [n, i])); this.par = meta.bones.map((b) => b.p);
    this.head = meta.bones.map((b) => V(...b.h)); this.n = this.names.length;
    const q = (t) => this.names.map((n) => (t[n] ? new THREE.Quaternion(...t[n]) : Q())); this.fist = q(fist); this.open = q(open);
    this.out = () => ({ Q: this.names.map(() => Q()), X: this.names.map(() => V()), S: new Float64Array(this.n).fill(1) });
    this.off = this.head.map((h, i) => (this.par[i] < 0 ? h.clone() : h.clone().sub(this.head[this.par[i]])));
  }
  /** grow = {กระดูก: สเกล} ขยายทั้งช่วง ใช้เน้นเปอร์สเปกทีฟ */
  solve(o, r, grow = null) {
    // S = โครง stickman ในพิกัดโลก (ข้อต่อ -> กระดูกโดยตรง)  ไม่มี S = ท่าแบบช่องเดิม
    const S = o.stick ? o : null, sj = S && ((k) => S[({ hand: 'h', foot: 'f', elbow: 'e', knee: 'k' })[k.slice(0, -2)] + k.slice(-1)]), SX = { twist_l: 0, twist_r: 1, clav_l: 2, clav_r: 4, ww_l: 6, ww_r: 7, open_l: 8, open_r: 9, grab: 10, wrist_l: 11, wrist_r: 14 };
    const { Q: q, X: x, S: s } = r, v3 = (k, t = V()) => (S && k !== 'hips' ? t.copy(sj(k)) : t.set(o[I[k] + 1], o[I[k] + 2], o[I[k]])), g = S ? (k, i) => S.x[SX[k] + i] : (k, i) => o[I[k] + i], ix = this.ix, ik = {}, loc = !S && o.local;
    for (let i = 0; i < this.n; i++) {
      const n = this.names[i], p = this.par[i];
      s[i] = (p < 0 ? 1 : s[p]); if (grow?.[n]) s[i] *= grow[n];
      if (p < 0) { if (S) { q[i].copy(S.qp); x[i].copy(S.pel); continue; } euler(g('hips_r', 0), g('hips_r', 1), g('hips_r', 2), q[i]); x[i].copy(this.head[i]).add(v3('hips', va)); continue; }
      x[i].copy(this.off[i]).multiplyScalar(s[p]).applyQuaternion(q[p]).add(x[p]);
      if (n.startsWith('spine')) { if (S) { q[i].copy(S.qp).slerp(S.qc, n === 'spine_01' ? .5 : 1); continue; } q[i].copy(q[p]).multiply(euler(g('spine', 0) * .5, g('spine', 1) * .5, g('spine', 2) * .5, qc)); continue; }
      if (n === 'neck_01' || n === 'head') { if (S) { q[i].copy(S.qc).slerp(S.qh, n === 'head' ? 1 : .4); continue; } const w = n === 'head' ? .6 : .4; q[i].copy(q[p]).multiply(euler(g('head', 0) * w, g('head', 1) * w, g('head', 2) * w, qc)); continue; }
      const sd = n[n.length - 1];
      if (n.startsWith('clavicle')) { const sg = sd === 'l' ? 1 : -1; q[i].copy(q[p]).multiply(euler(-g('clav_' + sd, 0) * sg, 0, -g('clav_' + sd, 1) * sg, qc)); continue; }
      const arm = n.startsWith('upperarm');
      if (arm || n.startsWith('thigh')) {
        const b = ix[(arm ? 'lowerarm_' : 'calf_') + sd], c = ix[(arm ? 'hand_' : 'foot_') + sd], pole0 = arm ? V(0, 0, -1) : V(0, 0, 1);
        const tgt = v3((arm ? 'hand_' : 'foot_') + sd), pole = v3((arm ? 'elbow_' : 'knee_') + sd).normalize();
        if (loc) { tgt.applyQuaternion(q[0]).add(x[0]); pole.applyQuaternion(q[0]); }
        if (arm && sd === 'r' && g('grab', 0) > 0 && ik.gl) tgt.lerp(ik.gl, g('grab', 0));
        const r1 = this.off[b], r2 = this.off[c], l1 = r1.length() * s[i], l2 = r2.length() * s[i] * (grow?.[this.names[b]] ?? 1);
        const d = tgt.clone().sub(x[i]); const L = clamp(d.length(), Math.abs(l1 - l2) * 1.05, (l1 + l2) * .999); d.normalize();
        const ca = clamp((l1 * l1 + L * L - l2 * l2) / (2 * l1 * L), -1, 1), perp = pole.addScaledVector(d, -pole.dot(d)); if (perp.lengthSq() < 1e-8) perp.copy(Y0); perp.normalize();
        const d1 = d.clone().multiplyScalar(l1 * ca).addScaledVector(perp, l1 * Math.sqrt(Math.max(0, 1 - ca * ca))), d2 = d.clone().multiplyScalar(L).sub(d1);
        frame(d1, perp, q[i]).multiply(frame(r1, pole0, qc).invert());
        const q2 = frame(d2, perp, Q()).multiply(frame(r2, pole0, qc).invert()), ax = d2.clone().normalize();
        if (arm) {
          const tw = g('twist_' + sd, 0) * D; ik[b] = Q().setFromAxisAngle(ax, tw * .5).multiply(q2);
          const w = euler(g('wrist_' + sd, 0), g('wrist_' + sd, 1), g('wrist_' + sd, 2)), bs = this.fist[c].clone().slerp(this.open[c], g('open_' + sd, 0)); bs.slerp(w, clamp(g('ww_' + sd, 0)));
          ik[c] = Q().setFromAxisAngle(ax, tw).multiply(q2).multiply(bs);
          if (sd === 'l') { // จุดจับบนข้อมือซ้าย สำหรับท่าปลดปลอก
            const wr = x[i].clone().add(d1).addScaledVector(d2, .86); ik.gl = wr.add(V(0, .055, .035).applyQuaternion(S ? Q().setFromAxisAngle(Y0, S.root[3] * D) : Q())); }
        } else if (S) { ik[b] = q2; ik[c] = S['q' + sd].clone(); } else { const e = euler(g('footr_' + sd, 0), g('footr_' + sd, 1), g('footr_' + sd, 2)); ik[b] = q2; ik[c] = loc ? q[0].clone().multiply(e) : e; }
        continue;
      }
      if (ik[i]) { q[i].copy(ik[i]); continue; }
      const f = g('open_' + sd, 0); qc.copy(this.fist[i]).slerp(this.open[i], clamp(f, 0, 1.2)); q[i].copy(q[p]).multiply(qc);
    }
    return r;
  }
}
