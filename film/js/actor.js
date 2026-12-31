// ตัวละครหนึ่งตัว: ผิวแบบอนิเมะ เส้นหมึก สเมียร์ ผมกับเสื้อพลิ้ว ปลอกข้อมือ สีหน้า เงาติดตา ออร่า
import { THREE, V, clamp, lerp, ss, noise, D, geometry } from './core.js';
import { IDX } from './rig.js';

const SRGB = 'vec3 lin(vec3 c){return mix(c/12.92,pow((c+.055)/1.055,vec3(2.4)),step(.04045,c));}';
export const G = { // ค่ากลางของฉาก ใช้ร่วมกันทุกวัสดุ
  sun: { value: V(-.62, .42, .66).normalize() }, light: { value: V(1, 1, 1) }, shadeTint: { value: V(1, 1, 1) }, fogC: { value: new THREE.Color('#ffb27a') }, fogD: { value: .0022 },
  L0: { value: new THREE.Vector4(0, -99, 0, 1) }, C0: { value: V() }, L1: { value: new THREE.Vector4(0, -99, 0, 1) }, C1: { value: V() }, L2: { value: new THREE.Vector4(0, -99, 0, 1) }, C2: { value: V() },
  time: { value: 0 }, px: { value: .0015 },
};
export const LIGHTS = `uniform vec4 L0,L1,L2; uniform vec3 C0,C1,C2;
 vec3 cel1(vec4 L,vec3 C,vec3 p,vec3 n){ vec3 d=L.xyz-p; float r=length(d), a=clamp(1.-r/L.w,0.,1.); a*=a; float k=dot(n,d/r); return C*a*(smoothstep(.05,.12,k)*.85+smoothstep(-.55,-.45,k)*.18); }`;

const VERT = (ink, rigid) => `
  attribute vec4 base, shade; varying vec3 vB,vS,vN,vP; varying vec2 vT; varying float vK,vF;
  uniform float px; uniform float inkW;
  ${rigid ? '' : `attribute vec4 soft, skinIndex, skinWeight; attribute vec3 viewR, viewL;
  uniform mat4 B[49]; uniform mat4 Bp[49]; uniform vec2 view; uniform float smear, time, flut, puff; uniform vec3 sway, headC;`}
  ${SRGB}
  float h1(vec3 p){return fract(sin(dot(p,vec3(12.9898,78.233,37.719)))*43758.5453);}
  void main(){
    ${rigid ? 'vec4 w=modelMatrix*vec4(position,1.); vec3 p=w.xyz, n=normalize(mat3(modelMatrix)*normal); vF=0.;' : `
    vec3 l=position+viewR*view.x+viewL*view.y; ivec4 j=ivec4(skinIndex+.5);
    mat4 m=B[j.x]*skinWeight.x+B[j.y]*skinWeight.y+B[j.z]*skinWeight.z+B[j.w]*skinWeight.w;
    vec3 p=(m*vec4(l,1.)).xyz, n=normalize(mat3(m)*normal);
    if(shade.a<.02&&abs(position.x)>.09&&position.y>1.19&&position.y<1.47) p-=n*.011;
    if(soft.x>0.){ vec3 c=(B[4]*vec4(headC,1.)).xyz; vec3 q=p-c; float R=length(q); vec3 s=sway*soft.x*(.85+.3*sin(l.x*17.+l.z*13.+l.y*9.));
      s+=flut*soft.x*vec3(sin(time*21.+l.y*34.+l.x*20.),.7*sin(time*17.+l.x*41.),sin(time*19.+l.z*37.))*.022; vec3 rd=q/max(R,1e-4); s-=rd*min(dot(s,rd),0.); float a=min(length(s),R*.8); s=length(s)>1e-5?normalize(s)*a:s; vec3 t=q+s; p=c+normalize(t)*(R+.25*max(0.,length(t)-R)); }
    if(soft.y>0.){ p+=sway*soft.y*.55+n*soft.y*(puff+flut*.016*(1.+.7*sin(time*23.+l.y*46.+l.x*30.)+.5*sin(time*31.+l.z*60.+l.y*20.))); }
    if(abs(shade.a*255./30.-3.)<.3) p+=n*.0045; if(smear>0.){ mat4 k=Bp[j.x]*skinWeight.x+Bp[j.y]*skinWeight.y+Bp[j.z]*skinWeight.z+Bp[j.w]*skinWeight.w; vec3 d=p-(k*vec4(l,1.)).xyz; float L=length(d);
      if(L>.09){ float bk=clamp(-dot(n,d)/L*1.6,0.,1.)*(1.-smoothstep(1.36,1.42,position.y)*.9); vec3 a=abs(d/L); vec3 u=cross(d/L,a.y<.7?vec3(0,1,0):vec3(1,0,0)); float ln=.3+.7*h1(vec3(floor(dot(p,u)*26.),floor(dot(p,cross(u,d/L))*26.),1.)); p-=d/L*min(L-.09,.7)*smoothstep(.09,.3,L)*bk*ln*smear; } }
    vF=soft.x;`}
    ${ink ? `float dist=distance(cameraPosition,p); p+=n*clamp(px*inkW*dist,.0009,.05)*base.a*(1.+${rigid ? '0.' : 'clamp(1.-dist,0.,1.)*.5'});` : ''}
    vB=lin(base.rgb); vS=lin(shade.rgb); vK=floor(shade.a*255./30.+.5); vT=uv; vN=n; vP=p; ${ink ? 'vF=base.a;' : ''}
    gl_Position=projectionMatrix*viewMatrix*vec4(p,1.);
  }`;

const FRAG = `
  uniform sampler2D map, face; uniform vec3 sun, light, shadeTint, glow, rimC, fogC; uniform float fogD, glowP, glare; uniform vec4 flash; uniform float faceLit;
  varying vec3 vB,vS,vN,vP; varying vec2 vT; varying float vK,vF; ${LIGHTS}
  void main(){
    if(vK>5.5&&vK<6.5&&faceLit<.5) discard;
    vec3 n=normalize(vN), v=normalize(cameraPosition-vP); float isFace=step(4.5,vK)*step(vK,5.5);
    float lit=clamp((dot(n,sun)-.02)*18.,0.,1.); lit=mix(lit,clamp((dot(normalize(vec3(n.x,n.y*.25+.1,n.z)),normalize(vec3(sun.x,.12,sun.z)))+.10)*14.,0.,1.),isFace);
    vec3 t=isFace>.5?texture2D(face,vT).rgb:texture2D(map,vT).rgb;
    vec3 c=t*mix(vS*shadeTint,vB,lit)*light;
    { vec3 e=cel1(L0,C0,vP,n)+cel1(L1,C1,vP,n)+cel1(L2,C2,vP,n); float q=max(e.r,max(e.g,e.b)); e*=min(1.,.42/max(q,1e-4)); c=mix(c,c*.55+t*vB*.1,min(q,1.)*.5)+t*vB*e; }
    float f=pow(1.-clamp(dot(n,v),0.,1.),3.); float rim=smoothstep(.30,.36,f);
    c+=rim*(rimC*(.35+.65*lit)+light*.10*lit)*(1.-isFace*.5);
    if(vK>1.5&&vK<2.5){ float hl=smoothstep(.86,.9,dot(normalize(n*vec3(1.,.55,1.)+vec3(0,.35,0)),normalize(v+vec3(0,.55,0)))); c+=hl*.10*light; }
    if(vK>.5&&vK<1.5) c=glow*glowP; if(vK>6.5) c=mix(glow,vec3(1.),.6)*glowP*1.6;
    c=mix(c,flash.rgb,flash.a);
    float fg=1.-exp(-length(cameraPosition-vP)*fogD); c=mix(c,fogC,fg);
    gl_FragColor=vec4(c,0.);
  }`;
const INKF = `uniform vec3 inkC, fogC; uniform float fogD, faceLit; varying float vK,vF; varying vec3 vP; void main(){ if(vF<.05) discard; float fg=1.-exp(-length(cameraPosition-vP)*fogD); gl_FragColor=vec4(mix(inkC,fogC,fg),0.); }`;
const DEPTHF = `#include <packing>
 void main(){ gl_FragColor=packDepthToRGBA(gl_FragCoord.z); }`;
/** ภาพติดตา: เงาสีเดียวของร่าง */
const GHOSTF = `uniform vec3 col; uniform float op; varying vec3 vN,vP; void main(){ float f=1.-abs(dot(normalize(vN),normalize(cameraPosition-vP))); float k=smoothstep(.15,.9,f); gl_FragColor=vec4(col*(.25+1.6*k)*op,op*.35); }`;
/** ออร่าเปลวเกาะตัว */
const AURAV = VERT(false, false).replace('gl_Position=', `
   { float up=.35+.65*clamp(n.y*.5+.6,0.,1.); vec3 q=p*vec3(5.,3.2,5.)-vec3(0.,time*9.,0.); float a=sin(q.x+sin(q.y*1.3))*sin(q.y+q.z*.7)*sin(q.z+sin(q.x)); float b=sin(q.x*2.3+q.y*2.)*sin(q.z*2.1-q.y*1.7);
     float e=thickA*(.35+max(0.,a)*1.5+max(0.,b)*.7); p+=n*e*.55+vec3(0.,1.,0.)*e*up*1.7; vA=e/thickA; vP=p; }
   gl_Position=`).replace('void main(){', 'uniform float thickA; varying float vA; void main(){');
const AURAF = `uniform vec3 colA,colB; uniform float op; varying vec3 vN,vP; varying float vA; void main(){ float k=clamp(vA*.55,0.,1.); vec3 c=mix(colB*.42,colA*.62,k); gl_FragColor=vec4(c*op,op*.7*(1.-k*.5)); }`;

export const PREMUL = { transparent: true, depthWrite: false, blending: THREE.CustomBlending, blendEquation: THREE.AddEquation, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor, premultipliedAlpha: true };

export class Actor {
  constructor(name, packs, rig, map, faces, scene, look) {
    this.name = name; this.rig = rig; this.faces = faces; this.look = look; this.group = new THREE.Group(); scene.add(this.group);
    const mats = () => Array.from({ length: 49 }, () => new THREE.Matrix4());
    const U = this.U = {
      ...G, map: { value: map }, face: { value: faces.calm }, B: { value: mats() }, Bp: { value: mats() }, view: { value: new THREE.Vector2() }, smear: { value: 0 }, flut: { value: .2 }, puff: { value: 0 }, sway: { value: V() },
      headC: { value: V(0, 1.585, -.005) }, glow: { value: V(...look.band) }, glowP: { value: 1.5 }, rimC: { value: V(0, 0, 0) }, flash: { value: new THREE.Vector4(1, 1, 1, 0) }, faceLit: { value: 1 }, inkW: { value: 2.1 }, inkC: { value: V(.012, .008, .014) }, glare: { value: 0 },
    };
    const g = geometry(packs.body, packs.body.meta), sm = (o) => new THREE.ShaderMaterial({ uniforms: U, ...o });
    this.body = new THREE.Mesh(g, sm({ vertexShader: VERT(false), fragmentShader: FRAG })); this.line = new THREE.Mesh(g, sm({ vertexShader: VERT(true), fragmentShader: INKF, side: THREE.BackSide }));
    this.body.castShadow = true; this.body.customDepthMaterial = sm({ vertexShader: VERT(false), fragmentShader: DEPTHF });
    this.AU = { ...U, thickA: { value: .1 }, colA: { value: V(...look.col) }, colB: { value: V(...look.hot) }, op: { value: 1 } };
    this.aura = new THREE.Mesh(g, new THREE.ShaderMaterial({ uniforms: this.AU, vertexShader: AURAV, fragmentShader: AURAF, side: THREE.BackSide, ...PREMUL, depthWrite: true })); this.aura.renderOrder = 3;
    this.ghosts = [0, 1, 2, 3].map(() => { const u = { ...U, B: { value: mats() }, col: { value: V(...look.col) }, op: { value: 0 } }; const m = new THREE.Mesh(g, new THREE.ShaderMaterial({ uniforms: u, vertexShader: VERT(false), fragmentShader: GHOSTF, ...PREMUL })); m.renderOrder = 2; m.u = u; return m; });
    this.group.add(this.body, this.line, this.aura, ...this.ghosts); for (const m of this.group.children) m.frustumCulled = false;
    // ปลอกข้อมือสองข้าง ข้างละสองซีก
    this.band = {};
    for (const s of 'lr') {
      const w = packs.body.meta.wrist[s], b = { bone: rig.ix[w.bone], M: new THREE.Matrix4().compose(V(...w.t), new THREE.Quaternion(...w.q), V(w.s, w.s, w.s)), half: {}, obj: new THREE.Group() };
      for (const h of 'LR') {
        const m = packs.band.meta.half[h], gg = geometry(packs.band, m); gg.setAttribute('uv', new THREE.BufferAttribute(new Float32Array(gg.attributes.position.count * 2).fill(.9), 2));
        const a = new THREE.Group(); const mm = [new THREE.Mesh(gg, sm({ vertexShader: VERT(false, true), fragmentShader: FRAG })), new THREE.Mesh(gg, sm({ vertexShader: VERT(true, true), fragmentShader: INKF, side: THREE.BackSide }))]; mm.forEach((x) => { x.frustumCulled = false; }); mm[0].castShadow = true; a.add(...mm);
        a.position.set(...m.pivot); b.half[h] = { g: a, open: Math.sign(m.open[1]) }; b.obj.add(a);
      }
      b.obj.matrixAutoUpdate = false; this.group.add(b.obj); this.band[s] = b;
    }
    this.r = rig.out(); this.rp = rig.out(); this.tmp = rig.out(); this.root = new THREE.Matrix4();
  }

  /** เมทริกซ์รากโลก จาก [x,y,z,yaw,pitch,roll] หมุนรอบสะโพก */
  static rootM(v, o = new THREE.Matrix4()) {
    const q = new THREE.Quaternion().setFromEuler(new THREE.Euler((v[4] ?? 0) * D, v[3] * D, (v[5] ?? 0) * D, 'YXZ')), c = V(0, .9, 0);
    return o.makeRotationFromQuaternion(q).setPosition(c.clone().applyQuaternion(q).multiplyScalar(-1).add(V(v[0], v[1] + .9, v[2])));
  }
  evalAt(st, r) { this.rig.solve(st.pose, r, st.grow); return Actor.rootM(st.root); }
  bone(name, r = this.r, M = this.root, off = null) { const i = this.rig.ix[name], p = off ? V(...off).multiplyScalar(r.S[i]).applyQuaternion(r.Q[i]).add(r.X[i]) : r.X[i].clone(); return p.applyMatrix4(M); }
  /** ตำแหน่งกระดูกในเวลาอื่น */
  boneAt(state, name, off) { const M = this.evalAt(state, this.tmp); return this.bone(name, this.tmp, M, off); }
  static skin(r, M, head, out) {
    const m = new THREE.Matrix4(), t = new THREE.Matrix4(), s = V();
    for (let i = 0; i < out.length; i++) { m.compose(r.X[i], r.Q[i], s.setScalar(r.S[i])); m.multiply(t.makeTranslation(-head[i].x, -head[i].y, -head[i].z)); out[i].multiplyMatrices(M, m); }
  }

  /** states(t) คืน {pose, root, grow}; a = เวลาในฉาก */
  update(states, a, dt, o, cam) {
    const U = this.U, st = states(a); this.st = st;
    this.root = this.evalAt(st, this.r).clone(); Actor.skin(this.r, this.root, this.rig.head, U.B.value);
    U.smear.value = o.smear ?? 0; if (U.smear.value > 0) { const q = states(a - dt); const M = this.evalAt({ ...q, root: q.root.map((v, i) => (i < 3 ? lerp(v, st.root[i], .8) : v)) }, this.rp); Actor.skin(this.rp, M, this.rig.head, U.Bp.value); }
    // ผมกับเสื้อ: สปริงตามความเร่งของหัว คิดย้อนหลังทุกเฟรมจึงไม่ขึ้นกับลำดับการวาด
    const n = 34, h = 1 / 45, wind = o.wind ?? (() => V(.25, 0, .1)); let x = V(), v = V(), p0 = null, p1 = null; const hp = V(), f = V();
    for (let i = n; i >= 0; i--) {
      const s = states(Math.max(o.t0 ?? 0, a - i * h)), R = s.root; // หัวโดยประมาณจากรากกับสะโพก เร็วกว่าคิดทั้งตัว
      hp.set(s.pose[IDX.hips + 1] + Math.sin(s.pose[IDX.spine + 1] * D + s.pose[IDX.hips_r + 1] * D) * 0, 1.5 + s.pose[IDX.hips + 2], s.pose[IDX.hips] + Math.sin((s.pose[IDX.spine + 1] + s.pose[IDX.hips_r + 1]) * D) * .55).applyMatrix4(Actor.rootM(R));
      if (p0) { f.copy(p0).sub(hp).multiplyScalar(1 / h * .62); const w = wind(a - i * h); f.x += w.x; f.y += w.y; f.z += w.z; f.clampLength(0, 6.5); const k = 190, c = 13; v.addScaledVector(f.multiplyScalar(.075).sub(x), k * h).multiplyScalar(Math.max(0, 1 - c * h)); x.addScaledVector(v, h); }
      p0 = (p0 ?? V()).copy(hp);
    }
    U.sway.value.copy(x).clampLength(0, .17); U.flut.value = o.flut ?? .25; U.puff.value = o.puff ?? 0;
    const face = o.face ?? 'calm'; U.face.value = this.faces[face] ?? this.faces.calm; U.faceLit.value = face === 'calm' ? 1 : 0;
    U.rimC.value.set(...(o.rim ?? [0, 0, 0])); U.flash.value.set(...(o.flash ?? [1, 1, 1, 0]));
    // แก้รูปหน้าตามมุมมอง (โมเดลมี morph มาให้)
    const hi = this.rig.ix.head, qh = this.r.Q[hi], loc = cam.position.clone().applyMatrix4(this.root.clone().invert()).sub(this.r.X[hi]).applyQuaternion(qh.clone().invert()), yw = Math.atan2(loc.x, loc.z) / D, w = (y) => ss(12, 42, y) * (1 - .6 * ss(62, 95, y)) * (1 - ss(120, 150, y));
    U.view.value.set(w(-yw), w(yw));
    // ปลอก
    const B = o.band ?? {};
    for (const s of 'lr') {
      const b = this.band[s], q = B[s] ?? { on: true, open: 0 }; b.obj.visible = q.on !== false; if (!b.obj.visible) continue;
      if (q.world) b.obj.matrix.copy(q.world); else b.obj.matrix.multiplyMatrices(U.B.value[b.bone], b.M);
      for (const h of 'LR') b.half[h].g.rotation.set(0, b.half[h].open * (q.open ?? 0) * D, 0);
      b.obj.matrixWorldNeedsUpdate = true;
    }
    const bc = o.bandC ?? this.look.band; U.glow.value.set(...bc); U.glowP.value = o.bandP ?? 1.5;
    this.aura.visible = (o.aura ?? 0) > .01; if (this.aura.visible) { this.AU.thickA.value = .04 + .085 * o.aura; this.AU.op.value = Math.min(1, o.aura) * (o.auraOp ?? 1); }
    this.ghosts.forEach((g, i) => { const k = o.ghost ?? 0; g.visible = k > .02; if (g.visible) { const M = this.evalAt(states(Math.max(o.t0 ?? 0, a - (i + 1) * (o.ghostGap ?? .05))), this.rp); Actor.skin(this.rp, M, this.rig.head, g.u.B.value); g.u.op.value = k * (1 - i / 4.5) * .55; } });
    this.group.visible = o.show !== false; this.line.visible = !o.noInk;
  }
}
/** ชิ้นส่วนร่างขนาดยักษ์เป็นพลังงาน (หมัดยักษ์ของปกป้อง) */
export class Titan {
  constructor(actor, bones, scene) {
    const src = actor.body.geometry, si = src.attributes.skinIndex.array, sw = src.attributes.skinWeight.array, ok = new Set(bones.map((b) => actor.rig.ix[b])), id = src.index.array, keep = [];
    const inn = (v) => { let s = 0; for (let k = 0; k < 4; k++) if (ok.has(si[v * 4 + k])) s += sw[v * 4 + k]; return s > 140; };
    for (let i = 0; i < id.length; i += 3) if (inn(id[i]) && inn(id[i + 1]) && inn(id[i + 2])) keep.push(id[i], id[i + 1], id[i + 2]);
    const g = new THREE.BufferGeometry(); for (const k in src.attributes) g.setAttribute(k, src.attributes[k]); g.setIndex(keep); this.actor = actor;
    this.items = Array.from({ length: 14 }, () => {
      const u = { ...actor.U, B: { value: Array.from({ length: 49 }, () => new THREE.Matrix4()) }, smear: { value: 0 }, colA: { value: V() }, colB: { value: V() }, op: { value: 1 }, diss: { value: 0 }, elb: { value: V() }, elen: { value: 1 } };
      const m = new THREE.Mesh(g, new THREE.ShaderMaterial({ uniforms: u, vertexShader: VERT(false), ...PREMUL, depthWrite: true, side: THREE.FrontSide, fragmentShader: `uniform vec3 colA,colB,elb; uniform float op,time,diss,elen; varying vec3 vN,vP; varying float vK;
        float h(vec3 p){return fract(sin(dot(p,vec3(127.1,311.7,74.7)))*43758.5453);} float nn(vec3 p){vec3 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(mix(h(i),h(i+vec3(1,0,0)),f.x),mix(h(i+vec3(0,1,0)),h(i+vec3(1,1,0)),f.x),f.y),mix(mix(h(i+vec3(0,0,1)),h(i+vec3(1,0,1)),f.x),mix(h(i+vec3(0,1,1)),h(i+vec3(1,1,1)),f.x),f.y),f.z);}
        void main(){ vec3 n=normalize(vN),v=normalize(cameraPosition-vP); float f=1.-abs(dot(n,v)); float s=nn(vP*2.2-vec3(0,time*5.,0)), s2=nn(vP*6.+time*3.); float ds=diss+.95*(1.-smoothstep(.0,.9,distance(vP,elb)/elen)); if(s*.7+s2*.3<ds) discard;
          float band=smoothstep(.62,.66,s2)*.5+smoothstep(.5,.54,s)*.35; float lit=smoothstep(.1,.16,dot(n,normalize(vec3(.2,.9,.3))));
          vec3 c=mix(colB*.42,colB,lit); c=mix(c,colA,smoothstep(.50,.66,f)*.7+band*.38); c+=colA*pow(f,3.)*1.3; float e=smoothstep(.09,.0,s*.7+s2*.3-ds)*step(.001,ds); c+=colA*e*1.6; gl_FragColor=vec4(c*op,op*.86); }` }));
      m.u = u; m.visible = false; m.frustumCulled = false; m.renderOrder = 4; scene.add(m); return m;
    });
    this.n = 0;
  }
  begin() { this.n = 0; for (const m of this.items) m.visible = false; }
  /** วาดจาก state โดยขยาย k เท่ารอบจุด pivot (กระดูก) ไปวางที่ at */
  put(st, k, pivot, at, colA, colB, op, diss = 0, turn = null) {
    const m = this.items[this.n++]; if (!m) return; const A = this.actor, r = A.tmp, M = A.evalAt(st, r), c = A.bone(pivot, r, M); if (turn && turn.isVector3) { const d = c.clone().sub(A.bone('lowerarm_' + pivot.slice(-1), r, M)).normalize(); turn = new THREE.Quaternion().setFromUnitVectors(d, turn.clone().normalize()); } // เล็งแขนไปตามเวกเตอร์
    const X = new THREE.Matrix4().makeTranslation(at.x, at.y, at.z); if (turn) X.multiply(new THREE.Matrix4().makeRotationFromQuaternion(turn)); X.scale(V(k, k, k)).multiply(new THREE.Matrix4().makeTranslation(-c.x, -c.y, -c.z)).multiply(M);
    Actor.skin(r, X, A.rig.head, m.u.B.value); m.u.colA.value.set(...colA); m.u.colB.value.set(...colB); m.u.op.value = op; m.u.diss.value = diss; const s = pivot.slice(-1), e = A.bone('lowerarm_' + s, r, X); m.u.elb.value.copy(e); m.u.elen.value = Math.max(.01, e.distanceTo(A.bone('hand_' + s, r, X))); m.visible = op > .01;
  }
}
