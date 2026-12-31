import { THREE, pack, texture } from './core.js';
import { Rig } from './rig.js';
import { Actor, Titan, G } from './actor.js';
import { Fx } from './fx.js';
import { Stage } from './stage.js';
import { Post } from './post.js';
import { Director, setPoses, COL } from './director.js';

const q = new URLSearchParams(location.search), W = +(q.get('w') ?? 1280), H = Math.round(W * 9 / 16), cv = document.getElementById('c');
const renderer = new THREE.WebGLRenderer({ canvas: cv, antialias: false, preserveDrawingBuffer: true }); renderer.setPixelRatio(1); renderer.setSize(W, H, false); renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFSoftShadowMap; renderer.outputColorSpace = THREE.LinearSRGBColorSpace; renderer.autoClear = false;
const [bm, bp, band, env, level, poses, tm, tp] = await Promise.all([pack('assets/min'), pack('assets/pokpong'), pack('assets/bracelet'), pack('../web/assets/env'), fetch('../web/assets/level.json').then((r) => r.json()), fetch('assets/poses.json').then((r) => r.json()), texture('assets/min.webp'), texture('assets/pokpong.webp')]);
const EX = ['calm', 'focus', 'angry', 'shout', 'pain', 'smirk', 'shut', 'xfocus', 'xangry', 'xshout', 'xsmirk'], faces = async (n) => Object.fromEntries(await Promise.all(EX.map(async (e) => [e, await texture(`assets/${n}_${e}.webp`)])));
const [fm, fp] = await Promise.all([faces('min'), faces('pokpong')]);
setPoses(poses); renderer.autoClear = true;
const stage = new Stage(renderer, env, level), rig = (m) => new Rig(m, poses.fist, poses.open);
const L = { min: { band: [.3, 1.6, 2.6], col: COL.min.col, hot: COL.min.hot }, pok: { band: [.3, 1.6, 2.6], col: COL.pok.col, hot: COL.pok.hot } };
const actors = { min: new Actor('min', { body: bm, band }, rig(bm.meta), tm, fm, stage.scene, L.min), pok: new Actor('pok', { body: bp, band }, rig(bp.meta), tp, fp, stage.scene, L.pok) };
const arm = (s) => ['lowerarm_' + s, 'hand_' + s, ...['thumb', 'index', 'middle', 'ring', 'pinky'].flatMap((f) => [1, 2, 3].map((i) => `${f}_0${i}_${s}`))];
const titan = { r: new Titan(actors.pok, arm('r'), stage.scene), l: new Titan(actors.pok, arm('l'), stage.scene) };
const cam = new THREE.PerspectiveCamera(60, 16 / 9, .04, 1500), fx = new Fx(stage.scene, stage.dscene), post = new Post(renderer, W, H, +(q.get('aa') ?? 4));
fx.cam = cam; const dir = new Director({ stage, actors, titan, cam, fx, post });
const { shots, world } = await import('./shots.js'); dir.world = world; dir.setShots(shots());
window.film = { dir, G, renderer, length: dir.length, info: dir.shots.map((s, i) => [i, s.name, +s.start.toFixed(3), +s.dur.toFixed(3)]), hits: dir.shots.flatMap((s) => [...s.hits.map((h) => ({ t: s.start + s.video(h.t), k: h.k ?? 1, c: h.c ?? 'pok', s: h.snd })), ...(s.snd ?? []).map(([t, n, g]) => ({ t: s.start + s.video(t), n, g }))]),
  shot(T, type = 'image/jpeg', ql = .92) { dir.frame(T); return cv.toDataURL(type, ql).split(',')[1]; } };
if (q.has('play')) { const t0 = performance.now(), sp = +(q.get('sp') ?? 1); (function f() { dir.frame(((performance.now() - t0) / 1000 * sp) % dir.length); requestAnimationFrame(f); })(); }
