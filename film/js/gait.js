// เดินและวิ่งจากโมชันแคปเจอร์คนจริง (CMU, ดู Tools/build_mocap.py) ปรับตามความเร็วจริงของตัวละครทุกขณะ
//  ช้า = เดิน  เร็วขึ้น = จ็อก -> วิ่ง -> สปรินต์ (ก้าวยาวขึ้น ลอยนานขึ้น เท้าแตะสั้นลง)  ออกตัว/เบรก = เอนตัวตามแรงจริง
import { V, flow, clamp, lerp, ss, TAU } from './core.js';
import { Pk, Mn } from './moves.js';
import { qe, LEN } from './stick.js';

let G; const C = 44, WALK = {};
export const setGait = (d) => { G = d; for (const w of ['min', 'pok']) for (const k of ['walk', 'run', 'fast']) { const q = d[w][k], n = d.n; q.D = Float64Array.from(q.d.flat()); q.S = q.T * q.v; q.m = Array.from({ length: C }, (_, c) => { let s = 0; for (let i = 0; i < n; i++) s += q.D[i * C + c]; return s / n; }); let sx = 0, sy = 0; for (let i = 0; i < n; i++) if (q.D[i * C + 27]) { sx += Math.cos(i / n * TAU); sy += Math.sin(i / n * TAU); } q.mid = Math.atan2(sy, sx) / TAU; q.du = q.m[27]; } };
const samp = (q, ph, c) => { const n = G.n, x = (ph - Math.floor(ph)) * n, i = Math.floor(x) % n, u = x - Math.floor(x); return lerp(q.D[i * C + c], q.D[((i + 1) % n) * C + c], u); };

/** จังหวะโยกตัวของนักมวยจริงขณะตั้งการ์ด (วนทุก 5 วินาที): [ตำแหน่งสะโพก 3, มุมสะโพก 3, มุมอก 3] */
export function guard(t, out) { const q = G.guard, n = q.d.length, x = (((t * q.hz) % n) + n) % n, i = Math.floor(x), u = x - i, a = q.d[i], b = q.d[(i + 1) % n]; for (let c = 0; c < 9; c++) out[c] = lerp(a[c], b[c], u); return out; }

/** ค่าผสมของคลิปที่ความเร็ว v: น้ำหนักเดิน/จ็อก/วิ่ง ความยาวรอบก้าว และส่วนเกินเหนือคลิปเร็วสุด */
function mix(who, v) {
  const g = G[who], run = ss(1.7, 2.5, v), f = clamp((v - g.run.v) / (g.fast.v - g.run.v)), w = [1 - run, run * (1 - f), run * f], e = ss(0, 4.5, v - g.fast.v);
  const Sw = g.walk.S * Math.sqrt(Math.max(v, .2) / g.walk.v), Sr = v < g.fast.v ? lerp(g.run.S * Math.pow(Math.max(v, .5) / g.run.v, .6), g.fast.S, f) : Math.min(6.2, g.fast.S + (v - g.fast.v) * .34);
  return { q: [g.walk, g.run, g.fast], w, S: lerp(Sw, Sr, run), Sn: lerp(g.walk.S, lerp(g.run.S, g.fast.S, f), run), e, run };
}

/** ท่าเดิน/วิ่งต่อเนื่องตามราก  o = {ph เฟสเริ่ม, hunch ห่อไหล่, look, open, lean เอนเพิ่ม(องศา)} */
export function gait(who, root, t0, t1, o = {}) {
  const at = (t) => flow(root, clamp(t, t0, t1)), h = 1 / 240, out = [], spd = (t, d) => { const a = Math.max(t0, t - d), b = Math.min(t1, t + d), p = at(a), q = at(b); return Math.hypot(q[0] - p[0], q[1] - p[1], q[2] - p[2]) / Math.max(1e-6, b - a); };
  let ph = o.ph ?? 0, n = 0, th = null;
  for (let t = t0; t <= t1 + 1e-6; t += h, n++) {
    const v = spd(t, .02), M = mix(who, v), acc = (spd(Math.min(t1, t + .07), .04) - spd(Math.max(t0, t - .07), .04)) / Math.max(.02, Math.min(t1, t + .07) - Math.max(t0, t - .07)), tl = clamp(Math.atan2(acc * .8, 9.81) * 57.3, -13, 17) + M.e * (o.lean ?? 6); th = th === null ? tl : th + (tl - th) * (1 - Math.exp(-h * 9));
    if (n % 3 === 0) {
      const q0 = M.q[2], d = q0.du, e = M.e; let u = ph; // เร็วเกินคลิป: บีบช่วงเท้าแตะให้สั้นลง ช่วงลอยยาวขึ้น
      if (M.S > q0.S * 1.02) { const d2 = d * q0.S * (1 + .14 * e) / M.S / 2, k = clamp((d / 2 - d2) * 2 * TAU / Math.sin(2 * TAU * d2), 0, .92); u += k * Math.sin(2 * TAU * (ph - q0.mid)) / (2 * TAU); }
      const s = (c) => M.w[0] * samp(M.q[0], u, c) + M.w[1] * samp(M.q[1], u, c) + M.w[2] * samp(M.q[2], u, c), m = (c) => M.w[0] * M.q[0].m[c] + M.w[1] * M.q[1].m[c] + M.w[2] * M.q[2].m[c], dv = (c, k) => m(c) + (s(c) - m(c)) * k;
      const a = ss(0, .8, v), sk = clamp(Math.min(M.S, M.Sn * 1.14) / M.Sn, .4, 1.14), ln = Math.sin(th / 57.3), lk = o.look ?? [0, 0], R = 1 + .35 * e, calm = lerp(.55, 1, a);
      const P = { gait: 1, hips: [s(2) * a - .017, s(0) * lerp(.6, 1, a), lerp(-.03, s(1) + .025 - .884, a) - .35 * (1 - Math.cos(th / 57.3))], hips_r: [dv(3, R) * calm, s(4) + th * .8, dv(5, 1.1) * calm], spine: [dv(6, R) * calm, s(7) + th * .30 + (o.hunch ?? 0), dv(8, 1) * calm], knee_l: [s(26), s(24), s(25)], knee_r: [s(26 + 16), s(24 + 16), s(25 + 16)], ct: [], wrist_l: null, wrist_r: null, twist_l: 0, twist_r: 0, open: o.open ?? (who === 'min' ? lerp(.75, 1, e) : .12), look: lk };
      const qc = qe(...P.hips_r).multiply(qe(...P.spine)); let j = 0;
      for (const [d2, o2, sg] of [['l', 0, 1], ['r', 16, -1]]) {
        const sh = V(sg * LEN.sho, -.03, 0).applyQuaternion(qc), ak = 1 + .55 * e, H = [12, 13, 14].map((c) => dv(c + o2, c === 12 ? 1 : ak)); if (M.run) H[0] += sg * .05 * M.run; // มือไม่บังหน้าอก
        P['hand_' + d2] = [sh.z + H[2], sh.x + H[0], sh.y + H[1]]; P['elbow_' + d2] = [s(17 + o2), s(15 + o2) + sg * .02, s(16 + o2)];
        const up = s(19 + o2) - .077, pitch = s(22 + o2); let bp = u - q0.mid + d / 2 + .17 + (j ? .5 : 0); bp -= Math.round(bp); const kn = e * Math.exp(-((bp / .10) ** 2)); // สปรินต์ยกเข่าสูง
        P['foot_' + d2] = [lerp(-.02 * sg, s(20 + o2) * sk, a) - .38 * ln + .09 * kn, lerp(.09 * sg, s(18 + o2) * .9, a), .077 + Math.max(0, up) * a * (1 + .22 * e) + .12 * kn]; P['footr_' + d2] = [s(21 + o2) * .8, pitch * a, 0]; P.ct.push(a < .12 ? 1 : s(27 + o2)); j++;
      }
      out.push([t, (who === 'min' ? Mn : Pk)(P), 'lin']);
    }
    ph += v * h / M.S;
  }
  out[0][2] = undefined; return out;
}
