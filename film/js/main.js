import { THREE, pack, texture } from './core.js';
import { Rig } from './rig.js';
import { Actor, Titan, G } from './actor.js';
import { Fx } from './fx.js';
import { Stage } from './stage.js';
import { Post } from './post.js';
import { joints, sketch } from './stick.js';
import { setGait } from './gait.js';
import { Director, setPoses, COL } from './director.js';

const q = new URLSearchParams(location.search), W = +(q.get('w') ?? 1280), H = Math.round(W * 9 / 16), cv = document.getElementById('c');
const renderer = new THREE.WebGLRenderer({ canvas: cv, antialias: false, preserveDrawingBuffer: true }); renderer.setPixelRatio(1); renderer.setSize(W, H, false); renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFSoftShadowMap; renderer.outputColorSpace = THREE.LinearSRGBColorSpace; renderer.autoClear = false;
const [bm, bp, band, env, level, poses, tm, tp] = await Promise.all([pack('assets/min'), pack('assets/pokpong'), pack('assets/bracelet'), pack('../web/assets/env'), fetch('../web/assets/level.json').then((r) => r.json()), fetch('assets/poses.json').then((r) => r.json()), texture('assets/min.webp'), texture('assets/pokpong.webp')]);
const EX = ['calm', 'focus', 'angry', 'shout', 'pain', 'smirk', 'shut', 'xfocus', 'xangry', 'xshout', 'xsmirk'], faces = async (n) => Object.fromEntries(await Promise.all(EX.map(async (e) => [e, await texture(`assets/${n}_${e}.webp`)])));
const [fm, fp] = await Promise.all([faces('min'), faces('pokpong')]);
setPoses(poses); setGait(await fetch('assets/gait.json').then((r) => r.json())); renderer.autoClear = true;
const stage = new Stage(renderer, env, level), rig = (m) => new Rig(m, poses.fist, poses.open);
const L = { min: { band: [.3, 1.6, 2.6], col: COL.min.col, hot: COL.min.hot }, pok: { band: [.3, 1.6, 2.6], col: COL.pok.col, hot: COL.pok.hot } };
const actors = { min: new Actor('min', { body: bm, band }, rig(bm.meta), tm, fm, stage.scene, L.min), pok: new Actor('pok', { body: bp, band }, rig(bp.meta), tp, fp, stage.scene, L.pok) };
const arm = (s) => ['lowerarm_' + s, 'hand_' + s, ...['thumb', 'index', 'middle', 'ring', 'pinky'].flatMap((f) => [1, 2, 3].map((i) => `${f}_0${i}_${s}`))];
const titan = { r: new Titan(actors.pok, arm('r'), stage.scene), l: new Titan(actors.pok, arm('l'), stage.scene) };
const cam = new THREE.PerspectiveCamera(60, 16 / 9, .04, 1500), fx = new Fx(stage.scene, stage.dscene), post = new Post(renderer, W, H, +(q.get('aa') ?? 4));
fx.cam = cam; const dir = new Director({ stage, actors, titan, cam, fx, post });
const { shots, world } = await import('./shots.js'); dir.world = world; dir.setShots(shots());
// เสียง: ตำแหน่งซ้ายขวาตามกล้องของช็อต และจังหวะเท้าจากโครง stickman
const panAt = (S, a, get) => { try { const st = {}; for (const n of ['min', 'pok']) if (S.tracks[n]) st[n] = S.state(n); const c = S.cam(a, { a, S, st, pos: (n, b, t = a, o) => actors[n].boneAt(st[n](Math.max(0, t)), b, o) }), q = get(); if (!q) return [0, 4]; const f = c.l.clone().sub(c.p).normalize(), r = f.clone().cross(new THREE.Vector3(0, 1, 0)).normalize(), v = q.clone().sub(c.p), d = v.length(); return [+(v.dot(r) / d).toFixed(2), +d.toFixed(1)]; } catch (e) { return [0, 5]; } };
const foley = () => dir.shots.flatMap((S) => ['min', 'pok'].filter((n) => S.tracks[n]).flatMap((n) => { S.state(n)(0); const T = S.tracks[n].stick, R = T.R, out = []; for (const [a, b] of T.o.slide) if (S.start + S.video(a) < S.start + S.dur) out.push({ e: 'skid', who: n, t: S.start + S.video(a), d: S.video(Math.min(b, S.len)) - S.video(a), pan: panAt(S, a, () => T.at(a).pel) }); const sl = (t) => T.o.slide.some(([a, b]) => t >= a - .05 && t < b);
  for (const d of 'lr') for (let i = 12; i < R.length; i++) { const t = i / 240 - .1; if (t < .02 || t > S.len || sl(t)) continue; const y = (j) => R[j]['f' + d].y; const hit = R[i].ct ? R[i]['g' + d] && !R[i - 1]['g' + d] && R[i - 1].ct : y(i) <= .118 && y(i - 1) > .118; if (hit) { let v = 0, top = 0; for (let k = 1; k < 10; k++) { v = Math.max(v, (y(i - k) - y(i - k + 1)) * 240); top = Math.max(top, y(i - k)); } const h = Math.hypot(R[i].pel.x - R[i - 6].pel.x, R[i].pel.z - R[i - 6].pel.z) * 40; out.push({ e: 'step', who: n, t: S.start + S.video(t), v: +(v + h * .25).toFixed(2), pan: panAt(S, t, () => T.at(t)['f' + d]) }); } } return out; }));
window.film = { foley, dir, G, renderer, length: dir.length, info: dir.shots.map((s, i) => [i, s.name, +s.start.toFixed(3), +s.dur.toFixed(3)]), hits: dir.shots.flatMap((s) => [...s.hits.map((h) => ({ t: s.start + s.video(h.t), k: h.k ?? 1, c: h.c ?? 'pok', s: h.snd, by: h.by, b: h.bone, p: h.part, pan: panAt(s, h.t, h.by ? () => actors[h.by].boneAt(s.state(h.by)(h.t), h.bone) : () => (typeof h.at === 'function' ? null : h.at)) })), ...(s.snd ?? []).map(([t, n, g]) => ({ t: s.start + s.video(t), n, g }))]),
  stick(T, W2 = 960, ql = .88) { const c = (film.pc ??= document.createElement('canvas')); if (c.width !== W2) { c.width = W2; c.height = Math.round(W2 * 9 / 16); } dir.pencil = c.getContext('2d'); dir.frame(T); dir.pencil = null; return c.toDataURL('image/jpeg', ql).split(',')[1]; },
  /** โมเดลจริงกับกระดูก stickman ทับกัน ใช้ตรวจว่าข้อต่อตรง */
  bones(T, ql = .9) { dir.frame(T); const c = (film.bc ??= document.createElement('canvas')); c.width = cv.width; c.height = cv.height; const g = c.getContext('2d'); g.drawImage(cv, 0, 0); const S = dir.S; for (const n of ['min', 'pok']) if (S.tracks[n]) { const J = joints(actors[n], S.state(n)(dir.a)); sketch(g, c.width, c.height, cam, J, '#fff', .034, .9); sketch(g, c.width, c.height, cam, J, n === 'min' ? '#0a6cff' : '#ff4a00', .020, 1); } return c.toDataURL('image/jpeg', ql).split(',')[1]; },
  /** ภาพซ้อนจังหวะ มองข้างตรง ๆ ไว้ตรวจเส้นโค้งและน้ำหนัก */
  strobe(name, t0, t1, n, o = {}) { const S = dir.shots.find((s) => s.name === name), W2 = o.w ?? 1600, H2 = o.h ?? 420, c = document.createElement('canvas'); c.width = W2; c.height = H2; const g = c.getContext('2d'); g.fillStyle = '#f7f3ea'; g.fillRect(0, 0, W2, H2); const k = new THREE.PerspectiveCamera(16, W2 / H2, .1, 200), gap = o.gap ?? 2.4, tot = gap * n, dist = tot / 2 / Math.tan(8 * Math.PI / 180) / (W2 / H2); k.position.set(tot / 2 - gap / 2, o.y ?? 1.0, dist); k.lookAt(tot / 2 - gap / 2, o.y ?? 1.0, 0); k.updateMatrixWorld(); k.matrixWorldInverse.copy(k.matrixWorld).invert();
    const f = 1 / Math.tan(8 * Math.PI / 180) * H2 / 2, X = (x) => W2 / 2 + (x - k.position.x) / dist * f, Y = (y) => H2 / 2 - (y - k.position.y) / dist * f; g.strokeStyle = '#bbb'; g.beginPath(); g.moveTo(0, Y(0)); g.lineTo(W2, Y(0)); g.stroke();
    for (let i = 0; i < n; i++) { const t = t0 + (t1 - t0) * i / Math.max(1, n - 1), cx = o.cx != null ? o.cx : ['min', 'pok'].filter((q) => S.tracks[q]).map((q) => S.state(q)(t).pel.x).reduce((a, b, _, l) => a + b / l.length, 0), cy = o.fly ? ['min', 'pok'].filter((q) => S.tracks[q]).map((q) => S.state(q)(t).pel.y - .8).reduce((a, b, _, l) => a + b / l.length, 0) : 0; g.fillStyle = '#777'; g.font = '13px sans-serif'; g.fillText(t.toFixed(2), X(i * gap) - 12, H2 - 6); for (const q of ['min', 'pok']) if (S.tracks[q]) { const J = joints(actors[q], S.state(q)(t)); for (const p of Object.values(J)) { p.x += i * gap - cx; p.y -= cy; } sketch(g, W2, H2, k, J, q === 'min' ? '#1479d6' : '#e8590c', .05); } }
    return c.toDataURL('image/jpeg', .9).split(',')[1]; },
  shot(T, type = 'image/jpeg', ql = .92) { dir.frame(T); return cv.toDataURL(type, ql).split(',')[1]; } };
if (q.has('play')) { const t0 = performance.now(), sp = +(q.get('sp') ?? 1); (function f() { dir.frame(((performance.now() - t0) / 1000 * sp) % dir.length); requestAnimationFrame(f); })(); }
