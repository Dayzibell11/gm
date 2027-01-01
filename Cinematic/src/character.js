// โหลด GLB ต้นฉบับแล้วแปลงเป็นตัวละคร cel-shade: รวม mesh, เส้นหมึก, สีหน้าวาดสด, ปลอกข้อมือ 2 ซีกถอดได้
import * as THREE from 'three';
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js';
import { Face } from './face.js';

const lin = h => new THREE.Color(h);
export const shared = { // uniform ที่ใช้ร่วมกันทุกวัสดุตัวละคร
  uSun: { value: new THREE.Vector3(.5, .7, .5).normalize() }, uLit: { value: new THREE.Color(1, 1, 1) }, uDark: { value: new THREE.Color(1, 1, 1) },
  uRim: { value: new THREE.Color(.2, .25, .35) }, uRimDir: { value: new THREE.Vector3(-.6, .3, -.6).normalize() }, uTime: { value: 0 }, uRes: { value: new THREE.Vector2(1920, 1080) }, uGen: { value: 0 }, // 1 = โหมดภาพคีย์ (genga): กระดาษขาว เงาฟ้า เส้นไกด์แดง
};

const vert = ink => /* glsl */`
#include <common>
#include <skinning_pars_vertex>
#include <morphtarget_pars_vertex>
attribute vec3 cBase; attribute vec3 cShade; attribute vec2 cMisc; // misc.x = ความหนาเส้น, misc.y = น้ำหนักการพลิ้ว
varying vec3 vB, vS, vN, vW; varying vec2 vUv2; varying float vH;
uniform vec3 uLag; uniform float uTime, uFlow, uInk; uniform vec2 uRes; uniform float uPull;
void main(){
  vB=cBase; vS=cShade; vUv2=uv; vH=position.y;
  #include <beginnormal_vertex>
  #include <morphnormal_vertex>
  #include <skinbase_vertex>
  #include <skinnormal_vertex>
  #include <begin_vertex>
  #include <morphtarget_vertex>
  vec3 rest=transformed;
  #include <skinning_vertex>
  vec4 w=modelMatrix*vec4(transformed,1.);
  float k=cMisc.y;
  if(k>0.){ // ผ้ากับผมพลิ้วตามแรงเฉื่อย + ลมออร่า
    float ph=rest.x*23.+rest.y*17.+rest.z*19.;
    vec3 f=uLag*k; f+=uFlow*k*vec3(sin(uTime*17.+ph)*.018, .030+.020*sin(uTime*21.+ph*1.3), cos(uTime*15.+ph)*.018);
    w.xyz+=f;
  }
  vec3 n=normalize(mat3(modelMatrix)*objectNormal);
  vN=n; vW=w.xyz;
  vec4 v=viewMatrix*w;
  ${ink ? `
  float d=clamp(-v.z,.2,60.); float width=uInk*cMisc.x*mix(.0026,.0105,clamp((d-.6)/9.,0.,1.));
  v.xyz+=normalize((viewMatrix*vec4(n,0.)).xyz)*width; v.z-=.0012*d*.3;` : ''}
  gl_Position=projectionMatrix*v;
}`;
const frag = /* glsl */`
#include <common>
varying vec3 vB, vS, vN, vW; varying vec2 vUv2; varying float vH;
uniform vec3 uSun,uLit,uDark,uRim,uRimDir,uAura,uGlowCol,uHitCol; uniform float uAuraK,uHit,uGlowK,uTime,uCosmic; uniform sampler2D map; uniform float uMap,uGlow,uRimK,uFace,uGen,uGenA; uniform vec3 uHeadF;
float h3(vec3 p){p=fract(p*.3183099+.1);p*=17.;return fract(p.x*p.y*p.z*(p.x+p.y+p.z));}
void main(){
  vec3 N=normalize(vN); if(!gl_FrontFacing) N=-N;
  vec3 V=normalize(cameraPosition-vW);
  vec3 b=vB,s=vS;
  if(uMap>.5){ vec3 t=texture2D(map,vUv2).rgb; s=t*(vS/max(vB,vec3(.004))); b=t; }
  vec3 Nl=uFace>.5?normalize(mix(N,uHeadF,.78)):N; float l=smoothstep(-.02,.06,dot(Nl,uSun)+(uFace>.5?.24:0.)); // หน้าใช้แสงเรียบตามทิศศีรษะ ไม่เป็นปื้น
  // ผิวทั้งตัวใช้แค่สองสี (สว่าง/เงา) เงาที่วาดไว้ในเท็กซ์เจอร์นับเป็นเงาสีเดียวกัน หน้า คอ หู แขน จึงตรงกันเสมอ
  float skin=step(vB.b*1.5,vB.r)*step(.45,vB.r); vec3 dk=vB-vS; float pk=skin*(dot(dk,dk)<1e-4?1.:clamp(1.-dot(b-vS,dk)/max(dot(dk,dk),1e-5),0.,1.)); if(skin>.5){ vec3 S2=mix(vS,max(vB,vS),.34)*(dot(dk,dk)<1e-4?1.17:1.); float nr=1.-smoothstep(.02,.14,length(b-vS)); s=mix(max(b*(S2/max(vB,vec3(.004))),min(b,S2)),S2,nr); b=mix(b,S2,nr); }
  vec3 skD=mix(uDark,vec3(dot(uDark,vec3(.3333))),.55); vec3 dT=skin>.5?skD:uDark;
  vec3 c=mix(s*dT,b*mix(uLit,dT,pk),l);
  float fr=1.-max(dot(N,V),0.);
  float r=smoothstep(.62,.72,fr)*smoothstep(-.1,.35,dot(N,uRimDir))*uRimK;
  c+=uRim*r;
  // แสงออร่าย้อมขอบตัว
  float a=pow(fr,2.2); c=mix(c,c*.55+uAura*(.35+1.5*a),uAuraK*(.25+.75*a));
  if(uCosmic>.001){ // ร่างจักรวาล: ดาวระยิบในเงา
    vec3 g=floor(vW*60.); float st=step(.985,h3(g))*(.5+.5*sin(uTime*9.+h3(g+3.)*40.));
    c+=uCosmic*(uAura*st*2.2*(1.-l*.6)+uAura*a*1.3);
  }
  if(uGlow>.5) c=uGlowCol*uGlowK*mix(vec3(1.),vB,.35);
  if(uGen>.5&&uGlow<.5){ // โหมดภาพคีย์ : สีจริงของตัวละคร แต่แบนสองโทน ตัดขอบเงาคม
    float q=dot(Nl,uSun)+(uFace>.5?.72:-.06), L=dot(b,vec3(.3,.59,.11)); float sh=step(q,0.); vec3 f=mix(b,b*mix(vec3(.52,.56,.74),vec3(.62,.60,.78),smoothstep(.1,.6,L)),sh); if(skin>.5) f=mix(b,s,sh);
    f*=mix(uLit,dT,max(sh,pk)); f=mix(f,uRim*(uGenA>.5?vec3(1.,.74,.40):vec3(.55,.86,1.)),step(.74,fr)*step(.30,dot(N,uRimDir))*step(0.,q)*.75*(skin>.5&&uFace>.5?0.:1.)); c=mix(f,uHitCol,uHit);
  }
  c=mix(c,uHitCol,uHit);
  gl_FragColor=vec4(c,uGen>.5?.5:1.);
  #include <colorspace_fragment>
}`;
const inkFrag = `varying vec3 vB;uniform vec3 uInkCol;uniform float uHit,uGen;uniform vec3 uHitCol;void main(){gl_FragColor=vec4(mix(mix(uInkCol,vec3(.02,.022,.06),uGen),vec3(0.),uHit),1.);\n#include <colorspace_fragment>\n}`;

export class Character {
  constructor(name, gltf, tint) {
    this.name = name; this.root = gltf.scene; this.tint = tint; this.bones = {}; this.group = new THREE.Group();
    this.u = {
      uLag: { value: new THREE.Vector3() }, uFlow: { value: 0 }, uInk: { value: 1 }, uAura: { value: new THREE.Color(tint.aura) }, uAuraK: { value: 0 }, uHit: { value: 0 }, uHitCol: { value: new THREE.Color(1, 1, 1) },
      uGlowCol: { value: new THREE.Color(tint.band) }, uGlowK: { value: 1.6 }, uCosmic: { value: 0 }, uRimK: { value: 1 }, uInkCol: { value: lin('#1a1416') }, uPull: { value: 0 }, uGenA: { value: name === 'Pokpong' ? 1 : 0 }, uHeadF: { value: new THREE.Vector3(0, 0, 1) },
    };
    this.root.updateMatrixWorld(true);
    let skel, first; const B = {}; const parts = { body: [], head: [], br: {} };
    this.root.traverse(o => { if (o.isBone) this.bones[o.userData.name || o.name] = o; if (o.isSkinnedMesh) { skel ??= o.skeleton; first ??= o; } });
    this.skel = skel; this.bind = first.bindMatrix.clone();
    const meshes = []; this.root.traverse(o => o.isSkinnedMesh && meshes.push(o));
    for (const m of meshes) { const par = m.parent?.isBone || m.parent === null ? '' : m.parent.name; const nm = this.gname(m); (this.byName ??= {})[nm] = m; this.sort(nm, m, parts); }
    for (const m of meshes) m.removeFromParent();
    this.group.add(this.root); this.meshes = []; this.brace = {};
    this.add('body', mergeGeometries(parts.body), {});
    for (const [nm, g, opt] of parts.head) this.add(nm, g, opt);
    for (const k in parts.br) { this.brace[k] = [this.add('br' + k, mergeGeometries(parts.br[k].solid), { noInk: true }), this.add('brg' + k, mergeGeometries(parts.br[k].glow), { glow: true })]; }
    this.frames = {}; this.lag = new THREE.Vector3(); this.face.draw({});
  }
  gname(m) { return m.userData.name || m.name; }
  geo(m, ink, flow) {
    const g = m.geometry.clone(); const mat = m.material, n = g.attributes.position.count, b = lin(mat.userData.base || '#fff'), s = lin(mat.userData.shade || '#ccc');
    const A = (k, v) => { const a = new Float32Array(n * 3); for (let i = 0; i < n; i++) v.toArray(a, i * 3); g.setAttribute(k, new THREE.BufferAttribute(a, 3)); };
    A('cBase', b); A('cShade', s); const mi = new Float32Array(n * 2), P = g.attributes.position, ol = g.attributes._outline;
    for (let i = 0; i < n; i++) { mi[i * 2] = ol ? ol.getX(i) : ink; mi[i * 2 + 1] = flow ? flow(P.getX(i), P.getY(i), P.getZ(i)) : 0; }
    g.setAttribute('cMisc', new THREE.BufferAttribute(mi, 2));
    if (/^Arm/.test(this.gname(m))) { const N = g.attributes.normal, Q = new Float32Array(n * 3); for (let i = 0; i < n; i++) { const k = .020 * Math.max(0, Math.min(1, (P.getY(i) - 1.185) / .03)); Q[i * 3] = P.getX(i) - N.getX(i) * k; Q[i * 3 + 1] = P.getY(i) - N.getY(i) * k; Q[i * 3 + 2] = P.getZ(i) - N.getZ(i) * k; } g.setAttribute('position', new THREE.BufferAttribute(Q, 3)); } // หดแขนส่วนที่อยู่ในแขนเสื้อ กันผิวทะลุผ้า
    for (const k of Object.keys(g.attributes)) if (!['position', 'normal', 'uv', 'skinIndex', 'skinWeight', 'cBase', 'cShade', 'cMisc'].includes(k)) g.deleteAttribute(k);
    const f = a => { const x = g.attributes[a]; if (x && !(x.array instanceof Float32Array)) { const y = new Float32Array(x.count * x.itemSize); for (let i = 0; i < x.count; i++) for (let c = 0; c < x.itemSize; c++) y[i * x.itemSize + c] = x.getComponent(i, c); g.setAttribute(a, new THREE.BufferAttribute(y, x.itemSize)); } }; f('position'); f('normal'); f('uv'); f('skinWeight');
    const si = g.attributes.skinIndex; g.setAttribute('skinIndex', new THREE.BufferAttribute(Uint16Array.from({ length: si.count * 4 }, (_, i) => si.getComponent(i >> 2, i & 3)), 4));
    if (!g.attributes.uv) g.setAttribute('uv', new THREE.BufferAttribute(new Float32Array(n * 2), 2));
    if (!g.index) g.setIndex([...Array(n).keys()]);
    return g;
  }
  sort(nm, m, parts) {
    const mt = m.material.name; const noInk = /Line|Glow|SkinShade|Smile|Nail|Lace|Button|Buckle|BeltHoles|FaceShade/.test(mt + nm);
    if (nm.startsWith('Bracelet')) { const k = nm.slice(8, 10) + (nm[10] === '.' ? '' : ''); const key = nm.replace(/^Bracelet/, '').replace(/[._]/g, '').slice(0, 2); const p = parts.br[key] ??= { solid: [], glow: [] }; p[/Glow/.test(mt) ? 'glow' : 'solid'].push(this.geo(m, 0)); return; }
    const head = /^(Head|Hair|HairNape|FaceLines.?|FaceShade|FaceSmile)$/.test(nm) || m.material.map;
    const shirt = (x, y, z) => { let k = 0; if (/^(Shirt|ShirtLines|Placket|Buttons)$/.test(nm)) { k = Math.max(0, (1.12 - y) / .2) * .5; const ax = Math.abs(x); if (ax > .17 && y < 1.26) k = Math.max(k, .55 * Math.min(1, (1.26 - y) / .09)); } if (/^Shorts/.test(nm)) k = Math.max(0, (.72 - y) / .2) * .45; if (/^Collar/.test(nm)) k = .1; return Math.min(1, k); };
    const hair = (x, y, z) => { const r = Math.hypot(x, (y - 1.60) * .95, z + .005); return Math.max(0, Math.min(1, (r - .095) / .085)) * (nm === 'HairNape' ? .5 : .75) * (1 - .88 * Math.max(0, Math.min(1, (z - .005) / .05)) * Math.max(0, Math.min(1, (1.69 - y) / .04))); }; // หน้าม้าแทบไม่ขยับ กันจมเข้าหน้าผาก
    if (!head) { parts.body.push(this.geo(m, noInk ? 0 : 1, /^(Shirt|ShirtLines|Placket|Buttons|Shorts|Collar)/.test(nm) ? shirt : null)); return; }
    const g = this.geo(m, noInk ? 0 : 1, /^Hair/.test(nm) ? hair : null);
    parts.head.push([nm, g, { map: m.material.map, morph: m, noInk }]);
  }
  add(nm, geo, o) {
    let map = o.map || null;
    if (nm === 'Head') { this.face = new Face(this.name, map.image, this.tint); map = this.face.tex; }
    const U = { ...shared, ...this.u, map: { value: map }, uMap: { value: map ? 1 : 0 }, uGlow: { value: o.glow ? 1 : 0 }, uFace: { value: /^(Head|Neck|Ear)/.test(nm) ? 1 : 0 } };
    const mat = new THREE.ShaderMaterial({ uniforms: U, vertexShader: vert(false), fragmentShader: frag, side: THREE.DoubleSide });
    const mk = (mt) => { const s = new THREE.SkinnedMesh(geo, mt); s.bind(this.skel, this.bind); s.frustumCulled = false; this.group.add(s); return s; };
    const s = mk(mat); s.name = nm; s.castShadow = true; const out = [s];
    if (!o.noInk && !o.glow) { const k = mk(new THREE.ShaderMaterial({ uniforms: U, vertexShader: vert(true), fragmentShader: inkFrag, side: THREE.BackSide })); k.name = nm + '_ink'; out.push(k); }
    if (o.morph?.morphTargetDictionary) for (const x of out) { x.morphTargetDictionary = o.morph.morphTargetDictionary; x.morphTargetInfluences = [0, 0, 0, 0].slice(0, Object.keys(o.morph.morphTargetDictionary).length); (this.morphs ??= []).push(x); }
    this.meshes.push(...out); return out;
  }
  setPose(names, lq, o, hips) { for (let i = 0; i < names.length; i++) { const b = this.bones[names[i]]; if (b) b.quaternion.set(lq[o + i * 4], lq[o + i * 4 + 1], lq[o + i * 4 + 2], lq[o + i * 4 + 3]); } this.bones[names[0]].position.set(hips[0], hips[1], hips[2]); this.group.updateMatrixWorld(true); }
  faceView(cam) { // morph แก้รูปหน้าตามมุมกล้อง
    const h = this.bones.Head; const p = new THREE.Vector3().setFromMatrixPosition(h.matrixWorld), d = cam.position.clone().sub(p); const q = h.getWorldQuaternion(new THREE.Quaternion()); this.u.uHeadF.value.set(0, 0, 1).applyQuaternion(q);
    d.applyQuaternion(q.invert()); const a = Math.atan2(d.x, d.z) * 57.3; // + = เห็นจากซ้ายของตัวละคร
    const w = x => Math.max(0, 1 - Math.abs(Math.abs(a) - 35) / 30) * (Math.sign(a) === x ? 1 : 0), w9 = x => Math.max(0, Math.min(1, (Math.abs(a) - 50) / 25)) * (Math.sign(a) === x ? 1 : 0);
    for (const m of this.morphs) { const D = m.morphTargetDictionary, I = m.morphTargetInfluences; I[D.View34_L] = w(1); I[D.View34_R] = w(-1); if ('View90_L' in D) { I[D.View90_L] = w9(1); I[D.View90_R] = w9(-1); } }
  }
}
