// เครื่องมือดูท่า: วาดตัวละครหลายเฟรมเป็นแผ่นเดียว
import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { Character, shared } from './character.js';
const TINT = { Min: { aura: '#39b7ff', eye: '#a8f0ff', band: '#4cc4ff' }, Pokpong: { aura: '#ff7a2a', eye: '#ffe08a', band: '#4cc4ff' } };
const b64 = s => Uint8Array.from(atob(s), c => c.charCodeAt(0)).buffer;
window.init = async (glbs, W, H) => {
  const r = window.R = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true }); r.setSize(W, H, false); r.setClearColor('#a9b8cc'); document.body.append(r.domElement); r.autoClear = false;
  window.S = new THREE.Scene(); window.C = {}; const L = new GLTFLoader();
  for (const n in glbs) { const g = await L.parseAsync(b64(glbs[n]), ''); C[n] = new Character(n, g, TINT[n]); S.add(C[n].group); C[n].group.visible = false; }
  const gr = new THREE.GridHelper(20, 40, 0x556, 0x8893a5); S.add(gr); window.T = THREE; shared.uRes.value.set(W, H);
  return Object.keys(C.Min?.brace || {});
};
// tiles: [{who:[{name,q,h}], cam:[x,y,z], at:[x,y,z], fov, face}]
window.sheet = (names, tiles, cols, w, h) => {
  const cv = document.createElement('canvas'); R.setScissorTest(true); R.clear();
  tiles.forEach((t, i) => {
    const x = (i % cols) * w, y = R.domElement.height - (Math.floor(i / cols) + 1) * h; R.setViewport(x, y, w, h); R.setScissor(x, y, w, h); R.clear();
    const cam = new T.PerspectiveCamera(t.fov || 30, w / h, .05, 200); cam.position.set(...t.cam); cam.lookAt(...t.at); cam.updateMatrixWorld();
    for (const n in C) C[n].group.visible = false;
    for (const p of t.who) { const c = C[p.name]; c.group.visible = true; c.setPose(names, p.q, 0, p.h); c.faceView(cam); if (t.face) c.face.draw(t.face); }
    R.render(S, cam);
  });
  return R.domElement.toDataURL('image/jpeg', .9);
};
