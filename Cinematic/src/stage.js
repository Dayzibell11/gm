// เวที: โหลดทุกอย่าง + อ่านท่าที่อบไว้ + เงา/ออร่า/ปลอกข้อมือร่วง
import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { Character, shared } from './character.js';
import { World, NOISE } from './world.js';
import { FX, v3 } from './fx.js';
import { Post } from './post.js';
export const TINT = { Min: { aura: '#2fa8ff', aura2: '#9ff3ff', eye: '#b6f4ff', band: '#4cc4ff' }, Pokpong: { aura: '#ff6a1c', aura2: '#ffd257', eye: '#ffe694', band: '#4cc4ff' } };
const NM = ['Pokpong', 'Min'];
export class Stage {
  async load(buf, W, H, o = {}) { // buf={Min,Pokpong,env:ArrayBuffer, motion:ArrayBuffer, meta:obj}
    this.W = W; this.H = H; const r = this.r = new THREE.WebGLRenderer({ antialias: false, preserveDrawingBuffer: !!o.keep, powerPreference: 'high-performance', stencil: false }); r.setPixelRatio(1); r.setSize(W, H, false); r.outputColorSpace = THREE.LinearSRGBColorSpace; r.autoClear = false; r.setClearColor(0, 1); r.info.autoReset = true;
    this.scene = new THREE.Scene(); this.cam = new THREE.PerspectiveCamera(35, W / H, .06, 6000); const L = new GLTFLoader(); const [a, b, e] = await Promise.all([L.parseAsync(buf.Pokpong, ''), L.parseAsync(buf.Min, ''), L.parseAsync(buf.env, '')]);
    this.world = new World(r, this.scene, e, o.low); this.fx = new FX(this.scene, this.world); this.post = new Post(r, W, H, o.samples ?? 4); this.C = { Pokpong: new Character('Pokpong', a, TINT.Pokpong), Min: new Character('Min', b, TINT.Min) }; this.meta = buf.meta; this.bin = buf.motion;
    for (const n of NM) { const c = this.C[n]; this.scene.add(c.group); this.extras(c); } this.cache = {}; return this;
  }
  extras(c) {
    // เงาแบนบนพื้น
    const sm = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, stencilWrite: true, stencilRef: 1, stencilFunc: THREE.NotEqualStencilFunc, stencilZPass: THREE.ReplaceStencilOp, polygonOffset: true, polygonOffsetFactor: -4, polygonOffsetUnits: -4, uniforms: { uSun: shared.uSun, k: c.uSh = { value: 1 }, fy: { value: .02 } }, vertexShader: `#include <common>\n#include <skinning_pars_vertex>\nuniform vec3 uSun;uniform float fy;varying float h;void main(){\n#include <skinbase_vertex>\n#include <begin_vertex>\n#include <skinning_vertex>\nvec4 w=modelMatrix*vec4(transformed,1.);float t=max(w.y-fy,0.)/max(uSun.y,.25);h=w.y;w.xyz-=uSun*t;w.y=fy;gl_Position=projectionMatrix*viewMatrix*w;}`, fragmentShader: 'uniform float k;varying float h;void main(){gl_FragColor=vec4(.07,.05,.16,.50*k*clamp(1.-h*.12,.0,1.));}' });
    c.shadow = []; for (const m of c.meshes) if (['body', 'Hair', 'Head'].includes(m.name)) { const s = new THREE.SkinnedMesh(m.geometry, sm); s.bind(c.skel, c.bind); s.frustumCulled = false; s.renderOrder = 2; c.group.add(s); c.shadow.push(s); }
    // เปลือกออร่าเกาะรูปร่าง
    c.ah = { uLag: c.u.uLag, uFlow: c.u.uFlow, uAura: { value: new THREE.Color(c.tint.aura) }, uAura2: { value: new THREE.Color(c.tint.aura2) }, k: { value: 0 }, uTime: shared.uTime, big: { value: 1 }, vel: { value: new THREE.Vector3() } };
    const am = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, side: THREE.BackSide, blending: THREE.AdditiveBlending, uniforms: c.ah, vertexShader: `${NOISE}\n#include <common>\n#include <skinning_pars_vertex>\nattribute vec2 cMisc;uniform vec3 uLag;uniform float uFlow;uniform float uTime,k,big;uniform vec3 vel;varying vec3 vN,vW;varying float n0;void main(){\n#include <beginnormal_vertex>\n#include <skinbase_vertex>\n#include <skinnormal_vertex>\n#include <begin_vertex>\nvec3 rest=transformed;\n#include <skinning_vertex>\nvec4 w=modelMatrix*vec4(transformed,1.);float fk=cMisc.y;if(fk>0.){float ph=rest.x*23.+rest.y*17.+rest.z*19.;w.xyz+=uLag*fk+uFlow*fk*vec3(sin(uTime*17.+ph)*.018,.030+.020*sin(uTime*21.+ph*1.3),cos(uTime*15.+ph)*.018);}vec3 n=normalize(mat3(modelMatrix)*objectNormal);float q=n3(w.xyz*7.+vec3(0.,-uTime*5.,0.));n0=q;w.xyz+=n*(.012+.045*q*big)*min(k,1.6);vec3 up=vec3(0.,1.,0.)-vel*.10;w.xyz+=up*max(dot(n,normalize(up)),0.)*q*q*.16*big*min(k,1.6);vN=n;vW=w.xyz;vec4 v=viewMatrix*w;gl_Position=projectionMatrix*v;vec4 bk=projectionMatrix*vec4(v.xy,v.z-.22,1.);gl_Position.z=bk.z/bk.w*gl_Position.w;}`, fragmentShader: 'uniform vec3 uAura,uAura2;uniform float k;varying vec3 vN,vW;varying float n0;void main(){vec3 V=normalize(cameraPosition-vW);float f=pow(clamp(1.-abs(dot(normalize(vN),V)),0.,1.),1.);float a=(1.-f*.75)*k*.42;gl_FragColor=vec4(mix(uAura,uAura2,n0)*1.25,clamp(a,0.,1.));}' });
    c.hull = []; for (const m of c.meshes) if (['body', 'Hair', 'Head', 'HairNape'].includes(m.name)) { const s = new THREE.SkinnedMesh(m.geometry, am); s.bind(c.skel, c.bind); s.frustumCulled = false; s.renderOrder = 9; c.group.add(s); c.hull.push(s); }
    // ปลอก 4 ซีก -> ซ้าย/ขวา อย่างละ 2
    c.half = { L: [], R: [] }; for (const k in c.brace) { const ms = c.brace[k].flat(); const g = ms[0].geometry; g.computeBoundingBox(); const ctr = g.boundingBox.getCenter(v3()); const sd = ctr.x > 0 ? 'L' : 'R'; const grp = ms.map(m => { const q = new THREE.Mesh(m.geometry, m.material); q.matrixAutoUpdate = false; q.frustumCulled = false; q.visible = false; this.scene.add(q); return q; }); c.half[sd].push({ skin: ms, free: grp, ctr }); }
    for (const sd of 'LR') { const h = c.half[sd]; const mid = h[0].ctr.clone().add(h[1].ctr).multiplyScalar(.5); h.forEach(x => { x.dir = x.ctr.clone().sub(mid).normalize(); x.mid = mid; }); }
    const bi = c.skel.bones.findIndex(b => (b.userData.name || b.name).replace('.', '') === 'HandL'); c.ib = { L: null, R: null }; c.skel.bones.forEach((b, i) => { const n = (b.userData.name || b.name); if (n === 'Hand.L' || n === 'HandL') c.ib.L = [b, c.skel.boneInverses[i]]; if (n === 'Hand.R' || n === 'HandR') c.ib.R = [b, c.skel.boneInverses[i]]; });
  }
  take(n) { return this.cache[n] ??= (() => { const t = this.meta.takes[n], o = { ...t, tr: {} }; for (const w in t.tr) { const d = t.tr[w]; o.tr[w] = { steps: d.steps, main: new Int16Array(this.bin, ...d.main), fing: new Int16Array(this.bin, ...d.fing), hips: new Float32Array(this.bin, ...d.hips), lag: new Float32Array(this.bin, ...d.lag), pts: new Float32Array(this.bin, ...d.pts) }; } return o; })(); }
  // ตำแหน่งจุดบนร่าง (มือ เท้า สะโพก อก หัว) เวลาใดก็ได้
  pt(tk, who, name, t) { const T = this.take(tk), P = (T.tr[who] || T.tr.Pokpong).pts, k = this.meta.pts.indexOf(name), f = Math.max(0, Math.min(T.n - 1.001, t * 60)), i = Math.floor(f), w = f - i, o = (i * 7 + k) * 3, q = o + 21; return v3(P[o] * (1 - w) + P[q] * w, P[o + 1] * (1 - w) + P[q + 1] * w, P[o + 2] * (1 - w) + P[q + 2] * w); }
  vel(tk, who, t) { return this.pt(tk, who, 'Chest', t).sub(this.pt(tk, who, 'Chest', t - .05)).multiplyScalar(20); }
  pose(tk, who, t) {
    const T = this.take(tk), d = T.tr[who] || T.tr.Pokpong, c = this.C[who], m = this.meta; const f = Math.max(0, Math.min(T.n - 1.001, t * 60)), i = Math.floor(f), w = f - i, n = m.main.length; const A = new THREE.Quaternion(), B = new THREE.Quaternion(); const Q = (arr, o, A) => A.set(arr[o], arr[o + 1], arr[o + 2], arr[o + 3]).normalize();
    for (let k = 0; k < n; k++) { Q(d.main, (i * n + k) * 4, A); Q(d.main, ((i + 1) * n + k) * 4, B); c.bones[m.main[k]].quaternion.copy(A.slerp(B, w)); }
    const ff = f / m.fd, fn = m.fing.length, mx = d.fing.length / 4 / fn - 1, fi = Math.min(mx, Math.floor(ff)), fj = Math.min(mx, fi + 1); for (let k = 0; k < fn; k++) { Q(d.fing, (fi * fn + k) * 4, A); Q(d.fing, (fj * fn + k) * 4, B); c.bones[m.fing[k]].quaternion.copy(A.slerp(B, ff - Math.floor(ff))); }
    const h = d.hips, o = i * 3; c.bones.Hips.position.set(h[o] * (1 - w) + h[o + 3] * w, h[o + 1] * (1 - w) + h[o + 4] * w, h[o + 2] * (1 - w) + h[o + 5] * w); c.u.uLag.value.set(d.lag[o], d.lag[o + 1], d.lag[o + 2]); c.group.updateMatrixWorld(true);
  }
}
