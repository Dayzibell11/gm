// บทนำ — เมืองเงียบ สองคนเดินเข้าหากัน
import { V, D, TAU, ss, rmp, lerp, clamp, hsh, hash, track, flow, E } from './core.js';
import { K, COL } from './director.js';
import { seq, gait, Mn, Pk } from './moves.js';
import { cam, drift, Qx } from './kit.js';
const m = COL.min, p = COL.pok, S0 = K('STAND');
export const dustW = { cl: [.72, .56, .45], cd: [.34, .23, .30] };
/** เดิน: ใช้วงก้าวเดียวกับวิ่ง แต่ลำตัวตั้ง แขนแกว่งสวนขา ปลายเท้ายกเตี้ย */
export const walk = (who, root, t0, t1, o = {}) => gait(who, root, t0, t1, { ph: o.ph, lean: 6 }).map(([t, q, e]) => {
  const c = q.hips_r[0] / -15, k = who === 'min' ? 1 : 1.12, low = (f) => [f[0], f[1] * 1.3, .077 + (f[2] - .077) * .42], b = who === 'min' ? Mn : Pk;
  return [t, b({ hips: [0, 0, -.045 + .02 * Math.cos(Math.atan2(q.hips_r[2] / 4, c) * 2)], hips_r: [-7 * c, o.lean ?? 3, q.hips_r[2] * .6], spine: [13 * c, o.hunch ?? 2, 0], foot_l: low(q.foot_l), foot_r: low(q.foot_r), footr_l: q.footr_l, footr_r: q.footr_r, knee_l: [1, .08, .1], knee_r: [1, -.08, .1], hand_l: [.03 - .20 * c * k, .235, -.505 + .02 * c * c], hand_r: [.03 + .20 * c * k, -.235, -.505 + .02 * c * c], elbow_l: [-1, .12, 0], elbow_r: [-1, -.12, 0], twist_l: 0, twist_r: 0, wrist_l: null, wrist_r: null, open: who === 'min' ? 1 : .25, look: o.look ?? [0, 0] }), e];
});
const puff = (X, n, seed) => { const T = X.S.tracks[n].stick; for (let t = Math.max(.1, X.a - .8); t < X.a; t += 1 / 30) for (const d of 'lr') { const y = (q) => T.at(q)['f' + d].y; if (y(t) <= .1 && y(t - 1 / 30) > .1) X.fx.smoke(X.pos(n, 'foot_' + d, t).setY(X.W(0, 0, 0).y), X.a - t, { n: 4, r: .35, size: .13, life: .7, seed: t * 9 + seed, ...dustW }); } };

export const act0 = () => {
  const rM = [[0, [-15, 0, .2, 90]], [2.9, [-11.2, 0, .2, 90], 'lin']], rP = [[0, [12.6, 0, -.2, -90]], [2.7, [9.0, 0, -.2, -90], 'lin']];
  const cM = [[0, [-5.7, 0, 0, 90]], [2.2, [-3.15, 0, 0, 90], 'lin'], [2.7, [-3.0, 0, 0, 90], 'out2'], [3.3, [-3.0, 0, 0, 90]]], cP = [[0, [5.9, 0, 0, -90]], [2.35, [3.15, 0, 0, -90], 'lin'], [2.8, [3.0, 0, 0, -90], 'out2'], [3.3, [3.0, 0, 0, -90]]];
  return [
    { name: 'city', whole: 1, len: 4.6, snd: [[.2, 'wind', .5]],
      cam: cam([[0, [44, 38, -62], [-14, 10, 14], 60, -8], [1.7, [7.5, 21, -40], [-12, 8, 8], 68, 9], [2.5, [8.4, 15.2, -27], [-11, 5, 6], 74, 0], [3.3, [7.6, 6.0, -13.5], [-10, 3.2, 4], 82, -7], [4.6, [2.6, .42, -3.4], [-9, 2.4, 1.2], 88, 0]]),
      fx: (X) => { drift(X, V(5, .3, .5), 50); for (let i = 0; i < 9; i++) X.fx.smoke(V(-16 + i * 4 + X.a * 1.8, 0, -5 + (i % 4) * 3), X.a * .5 + .6, { n: 4, r: 1.6, size: .4, life: 6, seed: i, up: .4, ...dustW }); }, post: (X, O) => { O.fade.value = 1 - ss(0, 1.1, X.v); } },
    { name: 'walkM', whole: 1, len: 2.9, min: { root: rM, pose: walk('min', rM, 0, 3.0) },
      cam: (a) => { const x = track([[0, -15], [2.9, -11.2, 'lin']], a), v = flow([[0, [1.35, .13, .62, .1, .28, 0, 86, 8]], [1.1, [1.15, .34, .66, .0, .55, .08, 80, 3]], [2.0, [.92, .95, .58, .0, .92, .12, 66, -3]], [2.9, [.98, 1.36, .44, .0, 1.42, 0, 56, -7]]], a); return { p: V(x + v[0], v[1], v[2] + .2), l: V(x + v[3], v[4], v[5] + .2), fov: v[6], roll: v[7] }; },
      act: { wind: () => V(1.6, .1, .3), flut: .45 }, opt: (a) => ({ min: { face: 'calm', bandP: 1.4 + .8 * Math.max(0, Math.sin(a * 4)) } }), fx: (X) => { puff(X, 'min', 1); drift(X, V(4, .3, .4), 34); } },
    { name: 'walkP', whole: 1, len: 2.7, pok: { root: rP, pose: walk('pok', rP, 0, 2.8, { lean: 5, hunch: 6 }) }, min: { root: [[0, [-9.5, 0, .1, 90]], [2.7, [-5.9, 0, .1, 90], 'lin']], pose: walk('min', [[0, [-9.5, 0, .1, 90]], [2.7, [-5.9, 0, .1, 90], 'lin']], 0, 2.8, { ph: .3 }) },
      cam: (a) => { const x = track([[0, 12.6], [2.7, 9.0, 'lin']], a), v = flow([[0, [.72, .62, .30, 88, -9]], [1.4, [.66, .74, .44, 84, -3]], [2.7, [.92, 1.30, .52, 76, 5]]], a); return { p: V(x + v[0], v[1], v[2]), l: V(x - 5, 1.15 - .1 * a, -.35), fov: v[3], roll: v[4] }; },
      act: { wind: () => V(1.4, .1, .3), flut: .4 }, opt: (a) => ({ pok: { face: 'focus', bandP: 1.4 + .8 * Math.max(0, Math.sin(a * 4 + 1)) }, min: { face: 'calm' } }), fx: (X) => { puff(X, 'pok', 3); drift(X, V(4, .3, .4), 34); } },
    { name: 'cross', whole: 1, len: 3.3, min: { root: cM, pose: [...walk('min', cM, 0, 2.45), ...seq('min', [[2.75, S0], [3.3, S0]])] }, pok: { root: cP, pose: [...walk('pok', cP, 0, 2.55, { lean: 5, hunch: 6, ph: .2 }), ...seq('pok', [[2.85, S0], [3.3, S0]])] },
      cam: cam([[0, [1.6, .5, 14.5], [0, 2.3, 0], 34, -2], [3.3, [-.6, .32, 11.0], [0, 1.9, 0], 38, 1]]), act: { wind: () => V(2.4, .2, .3), flut: .5 }, opt: () => ({ min: { face: 'calm' }, pok: { face: 'focus' } }), fx: (X) => { puff(X, 'min', 1); puff(X, 'pok', 3); drift(X, V(7, .3, .4), 60); for (let i = 0; i < 4; i++) X.fx.smoke(V(-7 + i * 4 + X.a * 2.4, 0, -3 - i * 2), X.a * .6 + .3, { n: 4, r: 1.4, size: .32, life: 4, seed: i, up: .3, ...dustW }); } },
    // กล้องถอยแบบเวอร์ติโก: ฉากหลังบีบเข้าหา มินขนาดเท่าเดิม
    { name: 'stare', whole: 1, len: 2.7, snd: [[.3, 'grip', .6]], min: { root: [-3.0, 0, 0, 90], pose: seq('min', [[0, S0], [2.7, S0]]) }, pok: { root: [3.0, 0, .0, -90], pose: seq('pok', [[0, S0], [1.6, S0], [2.7, { ...S0, hand_l: [.06, .28, .86], hand_r: [.06, -.28, .86], open: 0 }]]) },
      cam: (a) => { const d = track([[0, 12.5], [2.4, 6.55]], a); return { p: V(-3 + d, 1.40, track([[0, -1.25], [2.4, -.52]], a)), l: V(-3, 1.22, -.02), fov: 2 * Math.atan(2.55 / d) / D, roll: track([[0, 0], [2.7, -5]], a) }; }, act: { wind: () => V(2.4, .2, .3), flut: .5 }, opt: (a) => ({ min: { face: a < 1.7 ? 'calm' : 'focus', bandP: 1.5 }, pok: { face: 'focus', bandP: 1.5 } }),
      fx: (X) => drift(X, V(7, .3, .3), 40), post: (X, O) => { O.vig.value = .35 + .3 * ss(.5, 2.4, X.a); O.fade.value = ss(2.4, 2.68, X.v); } },
  ];
};
