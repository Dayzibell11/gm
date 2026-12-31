// เมือง ท้องฟ้า แสง
import { THREE, V, geometry, clamp, lerp } from './core.js';
import { envMaterial } from '../../web/js/render.js';
import { G } from './actor.js';
const C = (h) => new THREE.Color(h);
// เย็นก่อนค่ำ -> พายุพลัง -> ฟ้าเปิด
export const MOOD = {
  dusk: { top: C('#2b4a9b'), mid: C('#e58a6b'), low: C('#ffd08a'), cl: C('#ffd9b0'), cd: C('#a8607c'), sun: C('#ffc98a'), sp: 3.1, sky: C('#b9b4e8'), gr: C('#a06a58'), amb: 1.35, light: V(1.04, .97, .92), sh: V(.92, .86, 1.04), fog: C('#f0a67c'), fd: .0026, vort: 0 },
  storm: { top: C('#0a0d2c'), mid: C('#31296a'), low: C('#c2577a'), cl: C('#5f58a8'), cd: C('#171438'), sun: C('#ff9d8a'), sp: 1.25, sky: C('#6d74c8'), gr: C('#4a3558'), amb: 1.05, light: V(.74, .70, .86), sh: V(.72, .72, 1.05), fog: C('#4a3a72'), fd: .0034, vort: 1 },
  clear: { top: C('#2a5fc0'), mid: C('#ff9f7e'), low: C('#ffe2a6'), cl: C('#ffe6c8'), cd: C('#c97f8c'), sun: C('#ffd59c'), sp: 3.4, sky: C('#c4c4ee'), gr: C('#b07a62'), amb: 1.45, light: V(1.06, 1, .95), sh: V(.94, .88, 1.04), fog: C('#ffc08e'), fd: .0022, vort: 0 },
};
export class Stage {
  constructor(renderer, env, level) {
    this.scene = new THREE.Scene(); this.dscene = new THREE.Scene(); this.fog = this.scene.fog = new THREE.FogExp2(0xffffff, .002);
    const U = this.U = { top: { value: C('#fff') }, mid: { value: C('#fff') }, low: { value: C('#fff') }, cl: { value: C('#fff') }, cd: { value: C('#fff') }, sunC: { value: C('#fff') }, sun: G.sun, time: G.time, vort: { value: 0 }, eye: { value: 0 }, hole: { value: 0 }, tintA: { value: V() }, tintB: { value: V() } };
    this.mat = envMaterial({ top: U.top, low: U.low }); this.newMat = () => envMaterial({ top: U.top, low: U.low }); this.env = env; this.props = {}; this.pn = {}; renderer.localClippingEnabled = true;
    this.sun = new THREE.DirectionalLight(0xffffff, 3); this.sun.castShadow = true; const c = this.sun.shadow.camera; c.left = c.bottom = -24; c.right = c.top = 24; c.near = 1; c.far = 160; this.sun.shadow.mapSize.set(2048, 2048); this.sun.shadow.bias = -.0005; this.sun.shadow.normalBias = .03;
    this.hemi = new THREE.HemisphereLight(0xffffff, 0x888888, 1); this.pl = [0, 1, 2].map(() => new THREE.PointLight(0xffffff, 0, 20, 1.2)); this.scene.add(this.sun, this.sun.target, this.hemi, ...this.pl);
    const geo = {}; const drop = (i) => (i.hp || /Crate|Barrier|TrashBin|TukTuk|Rubble/.test(i.m)) && Math.abs(i.p[0]) < 30 && Math.abs(i.p[2]) < 20;
    const groups = {}; for (const it of level.town.items) if (!drop(it) && !(it.m === 'SM_BusWreck' && Math.abs(it.p[2]) < 9 && Math.abs(it.p[0]) < 40)) (groups[it.m] ??= []).push(it);
    const m4 = new THREE.Matrix4(), q = new THREE.Quaternion(), up = V(0, 1, 0);
    for (const [n, l] of Object.entries(groups)) {
      geo[n] ??= geometry(env, env.meta.meshes[n]); const cells = {}; for (const it of l) (cells[l.length > 6 ? `${Math.sign(it.p[0])},${Math.sign(it.p[2])},${Math.abs(it.p[0]) > 36 || Math.abs(it.p[2]) > 36}` : 0] ??= []).push(it);
      for (const p of Object.values(cells)) { const im = new THREE.InstancedMesh(geo[n], this.mat, p.length); p.forEach((it, i) => im.setMatrixAt(i, m4.compose(V(...it.p), q.setFromAxisAngle(up, it.r), V(...it.s)))); im.computeBoundingSphere(); im.castShadow = !/Ground|Tile|Skyline/.test(n); im.receiveShadow = n !== 'SM_Skyline'; this.scene.add(im); }
    }
    this.sky = new THREE.Mesh(new THREE.SphereGeometry(800, 48, 24), new THREE.ShaderMaterial({ side: THREE.BackSide, depthWrite: false, uniforms: U, vertexShader: 'varying vec3 d; void main(){ d=position; gl_Position=projectionMatrix*viewMatrix*vec4(position+cameraPosition,1.); }',
      fragmentShader: `uniform vec3 top,mid,low,cl,cd,sunC,sun,tintA,tintB; uniform float time,vort,eye,hole; varying vec3 d;
        float h(vec2 p){return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453);} float n(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h(i),h(i+vec2(1,0)),f.x),mix(h(i+vec2(0,1)),h(i+vec2(1,1)),f.x),f.y);}
        float fb(vec2 p){float a=0.,w=.5;for(int i=0;i<5;i++){a+=w*n(p);p=p*2.03+7.;w*=.5;}return a;}
        void main(){ vec3 v=normalize(d); float y=v.y; vec3 c=mix(low,mid,smoothstep(-.02,.20,y)); c=mix(c,top,smoothstep(.12,.62,y));
          float s=max(dot(v,sun),0.); c+=sunC*(smoothstep(.9982,.9988,s)*2.2+pow(s,60.)*.5+pow(s,8.)*.16)*(1.-vort*.7);
          if(y>.005){ vec2 p=v.xz/(y+.14); float r=length(p); float a=atan(p.y,p.x); vec2 q=p; if(vort>.001){ float tw=vort*(1.7/(r+.55))+time*vort*(.55/(r+.5)); float cs=cos(tw),sn=sin(tw); q=mat2(cs,sn,-sn,cs)*p; q*=1.+vort*.25; }
            q=q*mix(1.05,1.5,vort)+vec2(time*.010,0.); float f=fb(q), g=fb(q+sun.xz*.20); float cov=mix(.50,.36,vort); float m=smoothstep(cov,cov+.05,f)*smoothstep(.01,.12,y); if(hole>.001) m*=smoothstep(hole*3.4-.35,hole*3.4+.25,r+(f-.5)*.9);
            float k=f-g; vec3 cc=mix(cd,mix(cd,cl,.5),smoothstep(-.03,-.015,k)); cc=mix(cc,cl,smoothstep(.03,.045,k)); cc+=tintA*exp(-r*r*.7)*(.1+.45*f)+tintB*exp(-r*r*.12)*.12; cc+=vec3(.7,.8,1.)*eye*smoothstep(.5,.0,abs(f-.56)*5.)*.6; c=mix(c,cc,m*.94); if(vort>.01) c+=(tintA*.9+vec3(.1,.15,.25))*exp(-r*r*26.)*vort; }
          c=mix(c,low,smoothstep(.02,-.06,y)*.8); gl_FragColor=vec4(c,1.); }` })); this.sky.renderOrder = -10; this.sky.frustumCulled = false; this.scene.add(this.sky);
  }
  /** ของชิ้นใหญ่ที่ขยับได้ (รถ เสา ตู้) เขียนใหม่ทุกเฟรม  q หมุนรอบกึ่งกลางชิ้น  cut = ระนาบผ่าในพิกัดของชิ้น [nx,ny,nz,d] */
  begin() { this.pn = {}; for (const l of Object.values(this.props)) for (const m of l) m.visible = false; }
  prop(name, pos, q = null, s = 1, cut = null) {
    const key = name + (cut ? '|' : ''), list = (this.props[key] ??= []), i = (this.pn[key] = (this.pn[key] ?? 0) + 1) - 1, B = this.env.meta.meshes['SM_' + name].box; let m = list[i];
    if (!m) { const g = (this.pg ??= {})[name] ??= geometry(this.env, this.env.meta.meshes['SM_' + name]); let mat = this.mat; if (cut) { mat = this.newMat(); mat.clippingPlanes = [new THREE.Plane()]; mat.clipShadows = true; mat.side = THREE.DoubleSide; } m = new THREE.Mesh(g, mat); m.castShadow = m.receiveShadow = true; m.frustumCulled = false; this.scene.add(m); list.push(m); }
    const c = V((B[0][0] + B[1][0]) / 2, (B[0][1] + B[1][1]) / 2, (B[0][2] + B[1][2]) / 2), S = typeof s === 'number' ? V(s, s, s) : V(...s); q ? m.quaternion.copy(q) : m.quaternion.identity(); m.scale.copy(S); m.position.copy(pos).sub(c.multiply(S).applyQuaternion(m.quaternion)); m.visible = true; m.updateMatrixWorld();
    if (cut) m.material.clippingPlanes[0].set(V(cut[0], cut[1], cut[2]), cut[3]).applyMatrix4(m.matrixWorld); return m;
  }
  mood(a, b, k) {
    const m = (n) => a[n].clone().lerp(b[n], k), U = this.U; for (const n of ['top', 'mid', 'low', 'cl', 'cd']) U[n].value.copy(m(n)); U.sunC.value.copy(m('sun')); U.vort.value = lerp(a.vort, b.vort, k);
    this.sun.color.copy(m('sun')); this.sun.intensity = lerp(a.sp, b.sp, k); this.hemi.color.copy(m('sky')); this.hemi.groundColor.copy(m('gr')); this.hemi.intensity = lerp(a.amb, b.amb, k); this.fog.color.copy(m('fog')); this.fog.density = lerp(a.fd, b.fd, k);
    G.light.value.copy(m('light')); G.shadeTint.value.copy(m('sh')); const f = m('fog'); G.fogC.value.copy(f); G.fogD.value = this.fog.density;
  }
  lights(list) { // [{p,c,r}] ใช้ทั้งกับฉากและตัวละคร
    for (let i = 0; i < 3; i++) { const l = list[i], L = G['L' + i].value, K = G['C' + i].value, P = this.pl[i]; if (!l) { L.set(0, -99, 0, 1); K.set(0, 0, 0); P.intensity = 0; continue; } L.set(l.p.x, l.p.y, l.p.z, l.r); K.set(...l.c); P.position.copy(l.p); P.position.y = Math.max(.6, P.position.y); P.distance = l.r * 1.5; const M = Math.max(...l.c, 1e-4); P.color.setRGB(...l.c.map((x) => x / M)); P.intensity = M * l.r * 2.2; }
  }
  frame(focus) { const s = 48 / 2048 * 8; this.sun.target.position.set(Math.round(focus.x / s) * s, 0, Math.round(focus.z / s) * s); this.sun.position.copy(this.sun.target.position).addScaledVector(G.sun.value, 80); this.sun.target.updateMatrixWorld(); }
}
