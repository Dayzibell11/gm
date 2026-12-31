// ท่าเพิ่มเติมและตัวช่วยเขียนคิว
import { V, D, TAU, flow, clamp, ss, hash, hsh, noise, dirOf, lerp, THREE } from './core.js';
import { K, COL } from './director.js';
export const M = (o) => ({ ...K('FM'), ...o }), P = (o) => ({ ...K('FP'), ...o });
export const cam = (keys) => { const k = keys.map(([t, p, l, fov = 60, roll = 0, e]) => [t, [...p, ...l, fov, roll], e]); return (a) => { const v = flow(k, a); return { p: V(v[0], v[1], v[2]), l: V(v[3], v[4], v[5]), fov: v[6], roll: v[7] }; }; };
const UPL = [0, 0, -74], UPR = [0, 0, 74];
export const POSE = {
  // หลบ ปัด การ์ด
  slipL: M({ hips: [.02, .13, -.22], hips_r: [-30, 12, -20], spine: [-6, 18, -12], head: [30, -16, 14], hand_l: [.36, .10, 1.18], hand_r: [.16, -.06, 1.16], foot_l: [.26, .22, .077], foot_r: [-.22, -.12, .10] }),
  slipR: M({ hips: [.02, -.15, -.22], hips_r: [14, 12, 22], spine: [10, 18, 12], head: [-22, -16, -16], hand_l: [.34, .02, 1.22], hand_r: [.22, -.26, 1.12], foot_l: [.24, .10, .077], foot_r: [-.20, -.26, .10] }),
  limbo: M({ hips: [.16, 0, -.26], hips_r: [-10, -34, 0], spine: [0, -36, 0], head: [6, 24, 0], hand_l: [.10, .46, .98], hand_r: [-.10, -.50, .92], elbow_l: [-.6, .6, -.6], elbow_r: [-.6, -.6, -.6], foot_l: [.34, .16, .077], foot_r: [-.12, -.18, .077], knee_l: [1, .3, .2], knee_r: [1, -.3, .2] }),
  duck: P({ hips: [.0, 0, -.44], hips_r: [-24, 30, 0], spine: [-6, 34, 0], head: [20, -34, 0], hand_l: [.34, .16, .98], hand_r: [.26, -.14, .94], foot_l: [.24, .16, .077], foot_r: [-.28, -.16, .11], footr_r: [-20, 40, 0] }),
  cross: P({ hips: [-.05, 0, -.24], hips_r: [-12, 10, 0], spine: [0, 18, 0], head: [8, -14, 0], hand_l: [.36, -.07, 1.40], hand_r: [.39, .09, 1.30], elbow_l: [.1, .8, -1], elbow_r: [.1, -.8, -1], twist_l: 60, twist_r: -60, foot_l: [.24, .14, .077], foot_r: [-.36, -.16, .09], footr_r: [-20, 24, 0] }),
  parryR: M({ hips: [.0, .06, -.16], hips_r: [34, 6, -8], spine: [22, 8, -6], head: [-44, -8, 8], hand_r: [.40, .10, 1.40], hand_l: [.16, .22, 1.10], elbow_r: [.1, -.9, -.6], twist_r: -40, wrist_r: UPR }),
  parryL: M({ hips: [.0, -.06, -.16], hips_r: [-48, 6, 8], spine: [-24, 8, 6], head: [60, -8, -8], hand_l: [.40, -.10, 1.40], hand_r: [.14, -.24, 1.08], elbow_l: [.1, .9, -.6], twist_l: 40, wrist_l: UPL }),
  // ไถลหยุด มือยันพื้น
  skid: P({ hips: [-.10, 0, -.46], hips_r: [-34, 34, 0], spine: [-8, 30, 0], head: [30, -40, 0], hand_l: [.50, .16, .10], hand_r: [-.30, -.44, .94], elbow_l: [-.2, .8, .6], elbow_r: [-1, -.4, .4], foot_l: [.34, .30, .077], foot_r: [-.46, -.22, .10], footr_l: [24, 0, 0], footr_r: [-40, 26, 0], knee_l: [1, .6, .3], knee_r: [1, -.3, 0], open: 1 }),
  heave: P({ hips: [-.02, 0, -.17], hips_r: [-20, 14, 0], spine: [-4, 24, 0], head: [16, -14, 0], hand_l: [.18, .20, .74], hand_r: [.02, -.28, .78], elbow_l: [-.6, 1, 0], elbow_r: [-.8, -1, 0], foot_l: [.20, .15, .077], foot_r: [-.20, -.16, .077] }),
  // ย่อก่อนกระโดด / กลางอากาศ
  coil: P({ hips: [-.04, 0, -.42], hips_r: [-20, 26, 0], spine: [-10, 30, 0], head: [24, -40, 0], hand_l: [.02, .34, .86], hand_r: [-.26, -.34, .82], elbow_l: [-1, .6, .2], elbow_r: [-1, -.5, .2], foot_l: [.18, .14, .077], foot_r: [-.20, -.15, .10] }),
  airWind: P({ hips: [0, 0, 0], hips_r: [-48, -16, 0], spine: [-30, -22, 0], head: [66, 10, 0], hand_r: [-.34, -.30, 1.66], hand_l: [.46, .16, 1.42], elbow_r: [-1, -.6, .4], foot_l: [.24, .12, .62], foot_r: [-.34, -.14, .44], knee_l: [1, .3, .5], knee_r: [1, -.2, 0], footr_l: [0, 30, 0], footr_r: [0, 70, 0] }),
  airSlam: P({ hips: [0, 0, 0], hips_r: [30, 34, 0], spine: [30, 36, 0], head: [-50, -46, 0], hand_r: [.70, -.02, .66], hand_l: [-.30, .40, 1.30], elbow_r: [.1, -1, .3], elbow_l: [-1, .5, .4], twist_r: -90, clav_r: [22, 0], foot_l: [.18, .12, .50], foot_r: [-.46, -.12, .56], knee_r: [1, -.2, -.4], footr_r: [0, 80, 0], footr_l: [0, 40, 0] }),
  slammed: { ...K('P_Skill2', 3), hand_r: [.48, -.05, .10] },
  // บินพุ่ง
  fly: M({ hips: [0, 0, 0], hips_r: [0, 0, 0], spine: [0, -10, 0], head: [0, -40, 0], hand_l: [-.20, .34, .72], hand_r: [-.20, -.34, .72], elbow_l: [-.6, .8, 0], elbow_r: [-.6, -.8, 0], foot_l: [-.06, .10, .09], foot_r: [-.18, -.10, .30], footr_l: [0, 74, 0], footr_r: [0, 84, 0], knee_r: [1, 0, 0] }),
  flyP: P({ hips: [0, 0, 0], hips_r: [20, 0, 0], spine: [24, -6, 0], head: [-34, -38, 0], hand_r: [.62, -.02, 1.62], hand_l: [-.10, .36, .96], clav_r: [20, 10], twist_r: -90, elbow_r: [0, -1, 0], elbow_l: [-1, .7, 0], foot_l: [.12, .10, .36], foot_r: [-.14, -.10, .10], footr_l: [0, 60, 0], footr_r: [0, 82, 0], knee_l: [1, .2, 0] }),
  axeUp: M({ hips: [0, 0, 0], hips_r: [-16, -10, 0], spine: [-6, 18, 0], head: [16, -4, 0], foot_r: [.34, -.04, 1.72], knee_r: [.6, -.5, .6], footr_r: [0, -60, 0], foot_l: [-.14, .10, .34], footr_l: [0, 60, 0], hand_l: [.16, .50, 1.24], hand_r: [-.20, -.46, 1.10] }),
  axeDn: M({ hips: [0, 0, 0], hips_r: [8, 18, 0], spine: [6, 10, 0], head: [-10, -30, 0], foot_r: [.86, 0, .66], knee_r: [.6, -.3, 1], footr_r: [0, 10, 0], foot_l: [-.28, .10, .42], footr_l: [0, 70, 0], hand_l: [-.06, .56, 1.32], hand_r: [-.34, -.48, 1.24] }),
  castUp: M({ ...K('M_Ult', 2) }), castDn: M({ ...K('M_Ult', 4) }), pull: K('M_Skill2', 1), push: K('M_Skill2', 2),
  hurt: K('HitF', 1), knocked: K('Knockdown', 1),
  // ปลดปลอก: แขนซ้ายตั้งหน้าอก มือขวาจับข้อมือ
  unM: { ...K('STAND'), hips: [0, 0, -.05], hips_r: [-10, 0, 0], spine: [4, 8, 0], head: [6, 6, 4], hand_l: [.40, .02, 1.44], elbow_l: [.05, .5, -1], twist_l: 40, wrist_l: null, hand_r: [.40, -.08, 1.34], elbow_r: [-.1, -1, -.35], twist_r: -50, open_l: 1, open_r: .75, grab: 1, foot_l: [.10, .14, .077], foot_r: [-.10, -.14, .077] },
  unP: { ...K('STAND'), hips: [0, 0, -.10], hips_r: [6, 2, 0], spine: [-6, 14, 0], head: [4, 2, 0], hand_l: [.42, -.02, 1.06], elbow_l: [-.1, 1, -.25], twist_l: 95, wrist_l: null, hand_r: [.40, -.10, 1.12], elbow_r: [-.1, -1, -.1], twist_r: -60, open_l: 0, open_r: .5, grab: 1, foot_l: [.12, .18, .077], foot_r: [-.12, -.18, .077] },
};
/** คีย์วิ่ง: ph ต่อเนื่อง 8 คีย์ต่อรอบ */
export function run(t0, t1, hz = 2.5, fist = true, lean = 26) {
  const out = [], n = Math.ceil((t1 - t0) * hz * 8), b = fist ? K('FP') : K('FM');
  for (let i = 0; i <= n; i++) { const a = i / 8 * TAU, s = Math.sin(a), c = Math.cos(a), leg = (x) => [.46 * Math.cos(x) - .02, 0, .085 + .40 * Math.max(0, -Math.sin(x)) ** 1.1 + .05 * Math.max(0, -Math.cos(x))], L = leg(a), R = leg(a + Math.PI);
    out.push([t0 + i / 8 / hz, { ...b, hips: [0, 0, -.13 + .045 * Math.cos(a * 2 + .6)], hips_r: [-16 * c, lean, 0], spine: [30 * c, lean * .55, 0], head: [-14 * c, -lean * 1.25, 0], foot_l: [L[0], .07, L[2]], foot_r: [R[0], -.07, R[2]], footr_l: [0, c < 0 ? 20 + 55 * -c : -18 * c, 0], footr_r: [0, c > 0 ? 20 + 55 * c : 18 * c, 0], knee_l: [1, .05, .2], knee_r: [1, -.05, .2], hand_l: [.10 - .36 * c, .20 - .05 * -c, 1.10 - .20 * c], hand_r: [.10 + .36 * c, -.20 + .05 * c, 1.10 + .20 * c], elbow_l: [-1, .5, -.3], elbow_r: [-1, -.5, -.3], wrist_l: null, wrist_r: null, open: fist ? 0 : 1 }]); }
  return out;
}
/** ออร่าเต็มชุดหลังตัวละคร k = แรง 0..1+ */
export function aura(X, n, k, o = {}) {
  if (k <= 0) return; const { fx, a } = X, c = COL[n], p = X.pos(n, 'pelvis'), g = o.air ? p.clone().add(V(0, -1.0, 0)) : V(p.x, .02, p.z), H = (o.h ?? 3.4) * (.8 + .4 * k), W = (o.w ?? 1.55) * (.8 + .4 * k);
  fx.spell('flame', g, [W, H, 1], { c1: c.hot, c2: c.col, op: Math.min(1, k) * .7, seed: n === 'min' ? 3 : 8, p: [1.25, 0, 0, .7], order: 2 }); if (k > .6) fx.spell('flame', g, [W * 1.8, H * 1.45, 1], { c1: c.col, c2: c.deep, op: .55, seed: 21, p: [.8, 0, 0, 1.1], order: 1 });
  for (let i = 0; i < 26 * k; i++) { const L = hsh(i, .5, 1.1), u = ((a * hsh(i + 7, .8, 1.3) + hash(i + 3) * 9) % L) / L, an = i * 2.4 + a * (n === 'min' ? 5 : .6), r = hsh(i + 5, .35, 1.5) * (1 + u * .5); const q = V(g.x + Math.cos(an) * r, g.y + u * H * hsh(i, .5, 1.1), g.z + Math.sin(an) * r), d = n === 'min' ? V(-Math.sin(an) * .4, .16, Math.cos(an) * .4) : V(0, .22, 0); fx.streak(q.clone().sub(d), q, .03 * (1 - u), c.hot, Math.sin(Math.PI * u) * .8, 1); }
  if (n === 'min') for (let i = 0; i < 3; i++) fx.spell('arc', g.clone().add(V(0, .5 + i * .55, 0)), (1.0 + i * .22) * (o.r ?? 1), { c1: c.hot, c2: c.col, op: .42 * Math.min(1, k), age: .4, seed: i, q: new THREE.Quaternion().setFromEuler(new THREE.Euler(.18 * Math.sin(a * 3 + i), a * (7 - i) + i * 2.1, .16 * Math.cos(a * 2.6 + i))) });
  else for (let i = 0; i < 2 + 2 * k; i++) { const s = Math.floor(a * 14) + i * 31; if (hash(s) > .45) { const d = dirOf(s).setLength(1), q = p.clone().add(V(0, .1, 0)).addScaledVector(d, .25), e = p.clone().add(V(0, .2, 0)).addScaledVector(d, hsh(s + 1, .8, 1.5)); fx.bolt(q, e, { c: c.hot, w: .03, seed: s, n: 6 }); } }
  X.lights.push({ p: p.clone().add(V(0, .3, 0)).add(X.cam.position.clone().sub(p).setY(0).setLength(.5)), c: c.col.map((x) => x * .5 * k), r: 7 + 4 * k });
}
/** ลมปลิวจาง ๆ ในอากาศ เติมชีวิตให้ฉาก */
export function drift(X, dir = V(3, .3, .6), n = 40, c = [1, .85, .66], op = .5) {
  const { fx, a, cam } = X, f = V(0, 0, -1).applyQuaternion(cam.quaternion), o = cam.position.clone().addScaledVector(f, 5);
  for (let i = 0; i < n; i++) { const w = V((hash(i) * 12 + a * dir.x * hsh(i, .7, 1.3)) % 12 - 6, hsh(i + 5, -2, 3.5) + Math.sin(a * 1.5 + i) * .2, (hash(i + 9) * 12 + a * dir.z) % 12 - 6), p = o.clone().add(w); if (p.y < .05) p.y = .05 + hash(i) * .2; fx.streak(p.clone().addScaledVector(dir, -.02), p, .012 + .012 * hash(i + 2), c, op * hsh(i, .3, 1), 0); }
}
export const seg = (a, x, y) => a >= x && a < y;
export const Qx = (x, y, z) => new THREE.Quaternion().setFromEuler(new THREE.Euler(x, y, z, 'YXZ'));
export const Qto = (d) => new THREE.Quaternion().setFromUnitVectors(V(0, 1, 0), d.clone().normalize());
