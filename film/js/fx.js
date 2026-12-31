// วีเอฟเอ็กซ์ทั้งหมด: วาดแบบ "บอกทุกเฟรม" ทุกชิ้นเป็นฟังก์ชันของเวลา ไม่มีสถานะค้าง
import { THREE, V, clamp, lerp, hash, hsh, dirOf, ss, noise, TAU } from './core.js';
import { G, PREMUL, LIGHTS } from './actor.js';

const NZ = `float h2(vec2 p){return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453);}
 float n2(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h2(i),h2(i+vec2(1,0)),f.x),mix(h2(i+vec2(0,1)),h2(i+vec2(1,1)),f.x),f.y);}
 float fb(vec2 p){float a=0.,w=.5;for(int i=0;i<4;i++){a+=w*n2(p);p=p*2.03+7.3;w*=.5;}return a;}
 float n2x(vec2 p,float w){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);float a=mod(i.x,w),b=mod(i.x+1.,w);return mix(mix(h2(vec2(a,i.y)),h2(vec2(b,i.y)),f.x),mix(h2(vec2(a,i.y+1.)),h2(vec2(b,i.y+1.)),f.x),f.y);}`;

class Inst { // กองอินสแตนซ์ที่เขียนใหม่ทุกเฟรม
  constructor(geo, mat, attrs, max, scene, order = 0, extra = null) {
    this.g = new THREE.InstancedBufferGeometry(); this.g.index = geo.index; for (const k in geo.attributes) this.g.setAttribute(k, geo.attributes[k]);
    this.a = {}; for (const [k, n] of Object.entries(attrs)) { const b = new THREE.InstancedBufferAttribute(new Float32Array(max * n), n); b.setUsage(THREE.DynamicDrawUsage); this.g.setAttribute(k, b); this.a[k] = b; }
    this.max = max; this.n = 0; this.m = [mat, ...(extra ? [extra] : [])].map((x) => { const m = new THREE.Mesh(this.g, x); m.frustumCulled = false; m.renderOrder = order; scene.add(m); return m; });
  }
  add(o) { if (this.n >= this.max) return; for (const k in o) this.a[k].array.set(o[k], this.n * this.a[k].itemSize); this.n++; }
  end() { this.g.instanceCount = this.n; for (const m of this.m) m.visible = this.n > 0; for (const k in this.a) { const a = this.a[k]; a.clearUpdateRanges(); a.addUpdateRange(0, this.n * a.itemSize); a.needsUpdate = true; } this.n = 0; }
}
const quad = new THREE.PlaneGeometry(1, 1), SM = (o) => new THREE.ShaderMaterial(o);
const FACEV = `uniform float roll; varying vec2 u; void main(){ u=uv*2.-1.; vec3 c=modelMatrix[3].xyz; float s=length(modelMatrix[0].xyz); vec3 r=vec3(viewMatrix[0][0],viewMatrix[1][0],viewMatrix[2][0]), t=vec3(viewMatrix[0][1],viewMatrix[1][1],viewMatrix[2][1]);
  float a=cos(roll),b=sin(roll); vec2 q=mat2(a,b,-b,a)*u; gl_Position=projectionMatrix*viewMatrix*vec4(c+(r*q.x+t*q.y)*s,1.); }`;
const OBJV = `varying vec2 u; varying vec3 vN,vP,vL; void main(){ u=uv; vL=position; vec4 w=modelMatrix*vec4(position,1.); vP=w.xyz; vN=normalize(mat3(modelMatrix)*normal); gl_Position=projectionMatrix*viewMatrix*w; }`;
const HEAD = `uniform vec3 c1,c2; uniform float op,age,seed,time; uniform vec4 p; varying vec2 u; ${NZ}`;

const arcGeo = (() => { const n = 64, pos = [], uv = [], id = []; for (let i = 0; i <= n; i++) { const a = (i / n - .5) * Math.PI * 1.15; for (let j = 0; j <= 4; j++) { const v = j / 4, w = Math.sin(Math.PI * i / n) ** .8, r = 1 - (1 - v) * .55 * w; pos.push(Math.sin(a) * r, 0, Math.cos(a) * r); uv.push(i / n, v); if (i < n && j < 4) { const q = i * 5 + j; id.push(q, q + 5, q + 1, q + 1, q + 5, q + 6); } } } const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2)); g.setIndex(id); g.computeVertexNormals(); return g; })();
const ringGeo = (() => { const n = 96, pos = [], uv = [], id = []; for (let i = 0; i <= n; i++) { const a = i / n * TAU; for (let j = 0; j <= 1; j++) { pos.push(Math.sin(a), j, Math.cos(a)); uv.push(i / n, j); } if (i < n) { const q = i * 2; id.push(q, q + 1, q + 2, q + 1, q + 3, q + 2); } } const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(pos.map((v, i) => (i % 3 === 1 ? 0 : v)), 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2)); g.setIndex(id); return g; })();
const tubeGeo = new THREE.CylinderGeometry(1, 1, 1, 64, 40, true).translate(0, .5, 0);
const KIND = {
  // ประกายกระแทกทรงดาว
  star: { geo: quad, v: FACEV, f: `void main(){ float r=length(u), a=atan(u.y,u.x)/6.28318+.5; float k=0.; for(int i=0;i<3;i++){ float n=p.x*(1.+float(i)*.7); float c=floor(a*n+seed*3.); float f=abs(fract(a*n+seed*3.)-.5)*2.; float len=.25+.75*h2(vec2(c,seed+float(i))); k=max(k,step(f,1.-r/len)*step(.2,h2(vec2(c,seed*2.+float(i))))); }
      float core=smoothstep(p.y+.04,p.y,r); float hole=smoothstep(age*.9-.05,age*.9+.05,r); float b=max(core,k)*hole; vec3 c=mix(c1,c2,clamp(r*1.6,0.,1.)); gl_FragColor=vec4((c*b+c1*exp(-r*r*9.)*.5)*op,b*op*.9); }` },
  // แสงฟุ้งกลม
  glow: { geo: quad, v: FACEV, f: `void main(){ float r=length(u); float g=exp(-r*r*5.)-.0067; float core=smoothstep(.22*p.x+.02,.12*p.x,r); if(g<0.) discard; gl_FragColor=vec4((c2*g*.8+c1*core)*op,max(core*.8,g*.4)*op); }` },
  // เปลวออร่าหลังตัวละคร
  flame: { geo: quad, v: `uniform float roll; varying vec2 u; void main(){ u=vec2(uv.x*2.-1.,uv.y); vec3 c=modelMatrix[3].xyz; vec3 s=vec3(length(modelMatrix[0].xyz),length(modelMatrix[1].xyz),1.); vec3 r=vec3(viewMatrix[0][0],viewMatrix[1][0],viewMatrix[2][0]); vec3 f=vec3(viewMatrix[0][2],viewMatrix[1][2],viewMatrix[2][2]); vec3 t=normalize(mix(vec3(0,1,0),vec3(viewMatrix[0][1],viewMatrix[1][1],viewMatrix[2][1]),.35)); r=normalize(cross(t,f)); gl_Position=projectionMatrix*viewMatrix*vec4(c+r*u.x*s.x+t*u.y*s.y-f*p.w,1.); }`.replace('uniform float roll;', 'uniform float roll; uniform vec4 p;'),
    f: `void main(){ float y=u.y, x=u.x; float t=time*p.x; float w=fb(vec2(x*2.6+seed,y*2.2-t*2.4)), w2=fb(vec2(x*6.+seed*2.,y*3.6-t*4.2)); float side=abs(x+(w-.5)*.5*y); float shape=mix(.62,.10,pow(y,.75))*(1.+.5*(w-.5)); float tongue=(w2-.42)*1.1*smoothstep(.0,.5,y); float d=shape+tongue*.55-side; float a=smoothstep(0.,.02,d)*(1.-smoothstep(.72,.98,y+(w-.5)*.5)); float inn=smoothstep(.10,.13,d)*(1.-smoothstep(.55,.85,y)); float edge=smoothstep(.0,.05,d)-smoothstep(.05,.10,d);
      vec3 c=mix(c2,c2*.5,inn)+c1*edge*.8+c1*inn*smoothstep(.62,.66,w2)*.35; float foot=smoothstep(0.,.12,y); gl_FragColor=vec4(c*a*op*foot,a*op*foot*mix(.75,.5,inn)); }` },
  // วงคลื่นกระแทกแบน/ทรงกรวย p.x=กรวยเปิด
  ring: { geo: ringGeo, v: `uniform vec4 p; varying vec2 u; void main(){ u=uv; vec3 q=position; float k=q.y; q=vec3(position.x*(1.-p.y*(1.-k)),p.x*k,position.z*(1.-p.y*(1.-k))); gl_Position=projectionMatrix*viewMatrix*modelMatrix*vec4(q,1.); }`,
    f: `void main(){ float n=n2x(vec2(u.x*90.,seed*7.+age*2.),90.), m=n2x(vec2(u.x*24.,seed*3.-age*4.),24.); float v=u.y; float st=step(.35+age*.5,n*.6+m*.4+v*.35); float edge=smoothstep(.86,.95,v); float body=st*pow(v,1.6); float a=max(edge*(1.-age*.6),body)*smoothstep(1.02,.99,v); vec3 c=mix(c2,c1,edge+pow(v,6.)*.5); gl_FragColor=vec4(c*a*op,a*op*.45); }` },
  // ทรงกลมพลังงาน
  shell: { geo: new THREE.SphereGeometry(1, 64, 40), v: OBJV, side: THREE.DoubleSide, f: `varying vec3 vN,vP,vL; void main(){ float f=1.-abs(dot(normalize(vN),normalize(cameraPosition-vP))); vec3 q=vL*p.x; float n=fb(vec2(atan(q.x,q.z)*2.2+seed,q.y*3.-time*p.y))*.6+fb(q.xy*2.+q.z+time*p.y)*.4; float er=smoothstep(age-.02,age+.02,n+.12); float band=smoothstep(.55,.58,n); float rim=pow(f,p.z); vec3 c=c2*(.18+band*.4)+c1*rim*.95+c1*.7*smoothstep(age+.10,age+.02,n+.12)*step(.02,age); float a=er*op; gl_FragColor=vec4(c*a,a*(p.w+rim*.4)); }` },
  // เสี้ยวลมคม
  arc: { geo: arcGeo, v: OBJV, side: THREE.DoubleSide, f: `void main(){ float x=u.x,v=u.y; float n=n2(vec2(x*7.-time*6.+seed*9.,v*16.+seed)), m=n2(vec2(x*20.-time*14.,v*34.+seed*5.)); float tip=smoothstep(0.,.16,x)*smoothstep(1.,.80,x); float edge=smoothstep(.80,.92,v)*tip; float st=smoothstep(.40+age*.45,.52+age*.45,n*.65+m*.35+(v-.5)*.55)*tip*smoothstep(0.,.25,v); float a=max(edge*smoothstep(1.,.7,age),st); vec3 c=mix(c2,c1,edge+smoothstep(.72,.8,n)*.5); gl_FragColor=vec4(c*a*op,a*op*mix(.35,.8,edge)); }` },
  // พายุหมุน p=(รัศมีล่าง,รัศมีบน,รอบเกลียว,ความเร็ว)
  twist: { geo: tubeGeo, side: THREE.DoubleSide, v: `uniform vec4 p; uniform float time,seed; varying vec2 u; varying float vF; void main(){ u=uv; float y=position.y; float r=mix(p.x,p.y,pow(y,1.35))*(1.+.10*sin(y*9.-time*5.+seed*6.)); vec3 q=vec3(position.x*r,y,position.z*r); q.x+=sin(y*3.+time*2.+seed*9.)*p.y*.16*y; q.z+=cos(y*2.4+time*2.3+seed*5.)*p.y*.16*y; vec4 w=modelMatrix*vec4(q,1.); vec3 n=normalize(mat3(modelMatrix)*vec3(position.x,0.,position.z)); vF=abs(dot(n,normalize(cameraPosition-w.xyz))); gl_Position=projectionMatrix*viewMatrix*w; }`,
    f: `varying float vF; void main(){ float x=u.x+u.y*p.z-time*p.w; float n=n2x(vec2(x*9.,u.y*26.+seed*9.),9.), m=n2x(vec2(x*22.,u.y*60.+seed*3.),22.); float s=n*.6+m*.4; float a=smoothstep(.52+age*.5,.56+age*.5,s)*smoothstep(0.,.05,u.y)*smoothstep(1.,.8,u.y); float hi=smoothstep(.70,.74,s); if(gl_FrontFacing) a*=.30; vec3 c=mix(c2,c1*.75,hi); float e=1.-vF; gl_FragColor=vec4(c*a*op*(.55+.6*e),a*op*(.45+.35*hi)); }` },
  // ลำแสงพุ่งขึ้น p.x=เรียว
  pillar: { geo: tubeGeo, side: THREE.DoubleSide, v: `uniform vec4 p; uniform float time; varying vec2 u; varying float vF; void main(){ u=uv; float y=position.y; float r=mix(1.,p.x,y)*(1.+p.y*exp(-y*p.z)); vec4 w=modelMatrix*vec4(position.x*r,y,position.z*r,1.); vF=abs(dot(normalize(mat3(modelMatrix)*vec3(position.x,0.,position.z)),normalize(cameraPosition-w.xyz))); gl_Position=projectionMatrix*viewMatrix*w; }`,
    f: `varying float vF; void main(){ float n=n2x(vec2(u.x*16.,u.y*5.*p.w-time*7.+seed),16.), m=n2x(vec2(u.x*44.,u.y*9.*p.w-time*13.),44.); float s=n*.55+m*.45; float a=smoothstep(.34+age*.6,.42+age*.6,s)*smoothstep(1.,.55,u.y); float core=pow(vF,1.6); float fr=gl_FrontFacing?.35:1.; vec3 c=mix(c2,c1,smoothstep(.55,.75,s)*.6+core*.35); gl_FragColor=vec4(c*(a*.75+core*.35*smoothstep(1.,.4,u.y))*op*fr,(a*.65+core*.35)*op*fr*smoothstep(1.,.6,u.y)); }` },
  // รอยแตกเรืองแสงบนพื้น p.x=ความกว้างของแสง
  crack: { geo: new THREE.PlaneGeometry(2, 2).rotateX(-Math.PI / 2), v: OBJV, side: THREE.DoubleSide, f: `varying vec3 vL; vec2 vo(vec2 x){ vec2 n=floor(x),f=fract(x),mr; float md=8.; vec2 mg; for(int j=-1;j<=1;j++)for(int i=-1;i<=1;i++){ vec2 g=vec2(i,j),o=vec2(h2(n+g+seed),h2(n+g+seed+9.)); vec2 r=g+o-f; float d=dot(r,r); if(d<md){md=d;mr=r;mg=g;} } md=8.; for(int j=-2;j<=2;j++)for(int i=-2;i<=2;i++){ vec2 g=mg+vec2(i,j),o=vec2(h2(n+g+seed),h2(n+g+seed+9.)); vec2 r=g+o-f; if(dot(mr-r,mr-r)>1e-5) md=min(md,dot(.5*(mr+r),normalize(r-mr))); } return vec2(md,h2(n+mg)); }
      void main(){ vec2 q=vL.xz; float r=length(q), a=atan(q.x,q.y); vec2 w=vec2(a*p.y/6.28318*2.+n2(q*4.)*.5,log(r+.05)*p.y*.35); float e=min(vo(w).x,vo(q*p.y*.55+3.).x*1.25); float lim=age+(n2(vec2(a*5.,seed))-.5)*.35; float on=smoothstep(lim,lim-.12,r); float wid=mix(.075,.012,clamp(r,0.,1.)); float ln=smoothstep(wid,wid*.4,e)*on; float halo=smoothstep(wid*5.,0.,e)*on; float dark=(smoothstep(.55*lim,.12*lim,r)*.75+halo*.35)*p.z; vec3 c=c1*ln*p.x+c2*halo*p.x*.35; float al=max(ln*.95,dark); if(al<.01&&p.x<.01) discard; gl_FragColor=vec4(c*op+vec3(.02,.014,.012)*0.,al*op); }` },
  // หลังมือพลัง/ปีกลม
  wing: { geo: new THREE.PlaneGeometry(1, 1, 24, 6).translate(.5, 0, 0), side: THREE.DoubleSide, v: `uniform vec4 p; uniform float time; varying vec2 u; void main(){ u=uv; vec3 q=position; float x=q.x; q.y+=sin(x*2.6)*.55*p.x-x*x*.35*p.x; q.z-=x*x*.5; q.y*=1.; q.y+=sin(time*7.+x*4.)*.04*x; gl_Position=projectionMatrix*viewMatrix*modelMatrix*vec4(q,1.); }`,
    f: `void main(){ float x=u.x,y=u.y; float n=n2(vec2(x*3.-time*3.+seed,y*22.)), m=n2(vec2(x*8.-time*7.,y*46.+seed)); float w=smoothstep(0.,.1,x); float feather=.5+.5*sin(x*26.+y*7.); float ed=mix(.05,.95,pow(x,1.3)*.6); float a=smoothstep(ed*.9,ed*.9+.03,y+feather*.10)*w*smoothstep(1.,.86,x+n*.15); float s=smoothstep(.42,.5,n*.6+m*.4); vec3 c=mix(c2,c1,smoothstep(.62,.7,n)+smoothstep(.93,.98,y)); gl_FragColor=vec4(c*a*(.25+s)*op,a*(.12+.4*s)*op); }` },
};

export class Fx {
  constructor(scene, dscene) {
    this.scene = scene; const T = { time: G.time };
    this.streaks = new Inst(quad, SM({ ...PREMUL, side: THREE.DoubleSide, uniforms: T, vertexShader: `attribute vec3 iA,iB; attribute vec4 iC; attribute vec2 iW; varying vec2 u; varying vec4 c; varying float k; void main(){ u=uv*2.-1.; c=iC; k=iW.y; vec3 p=mix(iA,iB,uv.x); vec3 d=normalize(iB-iA+vec3(1e-5)); vec3 s=normalize(cross(d,cameraPosition-p)); p+=s*u.y*iW.x*.5*smoothstep(.12,1.3,distance(cameraPosition,p)); gl_Position=projectionMatrix*viewMatrix*vec4(p,1.); }`,
      fragmentShader: `varying vec2 u; varying vec4 c; varying float k; void main(){ float x=u.x*.5+.5; float w=k<.5?(1.-pow(abs(u.x),2.)):(k<1.5?x*smoothstep(1.,.93,x):1.); float a=smoothstep(w,w*.35,abs(u.y))*step(.01,w); float core=smoothstep(w*.5,0.,abs(u.y)); gl_FragColor=vec4((c.rgb+vec3(core)*c.rgb*1.2+core*.35*max(c.r,max(c.g,c.b)))*a*c.a,a*c.a*.6); }` }), { iA: 3, iB: 3, iC: 4, iW: 2 }, 6000, scene, 6);
    const pu = { ...G };
    this.puffs = new Inst(quad, SM({ side: THREE.DoubleSide, uniforms: pu, vertexShader: `attribute vec4 iP,iL,iD; attribute vec3 iS; varying vec2 u; varying vec3 cL,cD,vP; flat varying vec3 s; void main(){ u=uv*2.-1.; cL=iL.rgb; cD=iD.rgb; s=iS; vec3 r=vec3(viewMatrix[0][0],viewMatrix[1][0],viewMatrix[2][0]),t=vec3(viewMatrix[0][1],viewMatrix[1][1],viewMatrix[2][1]); vP=iP.xyz+(r*u.x+t*u.y)*iP.w; gl_Position=projectionMatrix*viewMatrix*vec4(vP,1.); }`,
      fragmentShader: `uniform vec3 sun,fogC; uniform float fogD; varying vec2 u; varying vec3 cL,cD,vP; flat varying vec3 s; ${NZ} ${LIGHTS}
        void main(){ float ca=cos(s.x),sa=sin(s.x); vec2 q=mat2(ca,sa,-sa,ca)*u; float b=0.; vec3 n=vec3(0.); float best=-1.;
          for(int i=0;i<11;i++){ float f=float(i); vec2 c=vec2(h2(vec2(f,s.y))-.5,h2(vec2(f+9.,s.y))-.5)*1.25; float R=.17+.27*h2(vec2(f+3.,s.y)); vec2 d=q-c; float z=R*R-dot(d,d); if(z>0.){ z=sqrt(z); if(z>best){ best=z; n=vec3(mat2(ca,-sa,sa,ca)*d,z)/R; } } }
          if(best<0.) discard; float er=fb(q*3.2+s.y*7.); if(er<s.z*1.15-.12) discard;
          vec3 r=vec3(viewMatrix[0][0],viewMatrix[1][0],viewMatrix[2][0]),t=vec3(viewMatrix[0][1],viewMatrix[1][1],viewMatrix[2][1]),f=vec3(viewMatrix[0][2],viewMatrix[1][2],viewMatrix[2][2]); vec3 w=normalize(r*n.x+t*n.y+f*n.z+vec3(0,.12,0)); float k=dot(w,sun)+(er-.5)*.35; vec3 c=mix(cD,mix(cL,cD,.45),smoothstep(-.12,-.08,k)); c=mix(c,cL,smoothstep(.36,.40,k)); c*=mix(.78,1.,smoothstep(.12,.2,n.z));
          { vec3 e=cel1(L0,C0,vP,w)+cel1(L1,C1,vP,w)+cel1(L2,C2,vP,w); float m=max(e.r,max(e.g,e.b)); c+=cL*e*min(1.,.6/max(m,1e-4)); } float fg=1.-exp(-length(cameraPosition-vP)*fogD); gl_FragColor=vec4(mix(c,fogC,fg),1.); }` }), { iP: 4, iL: 4, iD: 4, iS: 3 }, 1400, scene, 1);
    const box = new THREE.IcosahedronGeometry(.62, 0); { const p = box.attributes.position; for (let i = 0; i < p.count; i++) { const v = V().fromBufferAttribute(p, i), k = hsh(Math.round(v.x * 50) + Math.round(v.y * 50) * 7 + Math.round(v.z * 50) * 13, .72, 1.2); p.setXYZ(i, v.x * k, v.y * k, v.z * k); } box.computeVertexNormals(); }
    const rv = (ink) => `attribute vec4 iP,iQ; attribute vec3 iS; attribute vec4 iC; uniform float px; varying vec3 vN,vP,c; vec3 qr(vec4 q,vec3 v){return v+2.*cross(q.xyz,cross(q.xyz,v)+q.w*v);} void main(){ vN=normalize(qr(iQ,normal/iS)); vec3 l=position*iS*iP.w; vP=iP.xyz+qr(iQ,l); c=iC.rgb; ${ink ? 'float d=distance(cameraPosition,vP); vP+=normalize(qr(iQ,l))*clamp(px*1.7*d,.001,.08);' : ''} gl_Position=projectionMatrix*viewMatrix*vec4(vP,1.); }`;
    this.rocks = new Inst(box, SM({ uniforms: G, vertexShader: rv(false), fragmentShader: `uniform vec3 sun,light,shadeTint,fogC; uniform float fogD; varying vec3 vN,vP,c; ${LIGHTS} void main(){ vec3 n=normalize(vN); float k=dot(n,sun); vec3 o=c*mix(vec3(.42,.38,.46)*shadeTint,vec3(1.),smoothstep(0.,.05,k))*light; o+=c*1.4*(cel1(L0,C0,vP,n)+cel1(L1,C1,vP,n)+cel1(L2,C2,vP,n)); float fg=1.-exp(-length(cameraPosition-vP)*fogD); gl_FragColor=vec4(mix(o,fogC,fg),1.); }` }),
      { iP: 4, iQ: 4, iS: 3, iC: 4 }, 2600, scene, 0, SM({ uniforms: G, side: THREE.BackSide, vertexShader: rv(true), fragmentShader: 'void main(){gl_FragColor=vec4(.012,.008,.014,1.);}' }));
    // ริบบิ้นตามรอยมือเท้า
    this.rb = { max: 14000 }; const g = this.rb.g = new THREE.BufferGeometry(); for (const [k, n] of [['position', 3], ['uv', 3], ['c1', 4], ['c2', 4]]) g.setAttribute(k, new THREE.BufferAttribute(new Float32Array(this.rb.max * n), n).setUsage(THREE.DynamicDrawUsage));
    this.rb.m = new THREE.Mesh(g, SM({ ...PREMUL, side: THREE.DoubleSide, uniforms: T, vertexShader: 'attribute vec4 c1,c2; varying vec4 a,b; varying vec3 u; void main(){ a=c1;b=c2;u=vec3(uv); gl_Position=projectionMatrix*viewMatrix*vec4(position,1.); }'.replace('void main', 'attribute vec3 uv3; void main').replace('u=vec3(uv)', 'u=uv3'),
      fragmentShader: `uniform float time; varying vec4 a,b; varying vec3 u; ${NZ} void main(){ float x=u.x,v=u.y; float n=n2(vec2(x*5.-time*3.+u.z,v*14.+u.z*3.)),m=n2(vec2(x*14.+u.z,v*30.)); float s=n*.6+m*.4; float tail=1.-x; float side=smoothstep(0.,.08,v)*smoothstep(1.,.92,v); float edge=smoothstep(.78,.92,v)*side; float body=smoothstep(.62-tail*.55,.70-tail*.55,s)*side; float k=max(edge*tail,body*(.35+.65*v)); vec3 c=mix(b.rgb,a.rgb,clamp(edge*tail+pow(tail,4.)*.7,0.,1.)); gl_FragColor=vec4(c*k*a.a,k*a.a*b.a); }` })); g.setAttribute('uv3', g.attributes.uv); g.deleteAttribute('uv'); this.rb.m.frustumCulled = false; this.rb.m.renderOrder = 5; scene.add(this.rb.m); this.rb.n = 0;
    this.pool = {}; this.used = {}; this.dscene = dscene; this.dpool = []; this.dn = 0;
  }
  begin() { this.used = {}; this.dn = 0; this.rb.n = 0; for (const k in this.pool) for (const m of this.pool[k]) m.visible = false; for (const m of this.dpool) m.visible = false; }
  end() { this.streaks.end(); this.puffs.end(); this.rocks.end(); const g = this.rb.g, n = this.rb.n; g.setDrawRange(0, n); this.rb.m.visible = n > 0; for (const k in g.attributes) { const a = g.attributes[k]; a.clearUpdateRanges(); a.addUpdateRange(0, n * a.itemSize); a.needsUpdate = true; } }

  /** ชิ้นเชดเดอร์: pos เวกเตอร์, s เลขหรือ [x,y,z], q ควอเทอร์เนียน */
  spell(kind, pos, s, { c1, c2, op = 1, age = 0, seed = 0, p = [0, 0, 0, 0], q = null, roll = 0, order = 7 }) {
    if (op <= .003) return; const K = KIND[kind], list = (this.pool[kind] ??= []), i = (this.used[kind] = (this.used[kind] ?? 0) + 1) - 1;
    let m = list[i]; if (!m) { m = new THREE.Mesh(K.geo, SM({ ...PREMUL, side: K.side ?? THREE.DoubleSide, uniforms: { c1: { value: V() }, c2: { value: V() }, op: { value: 1 }, age: { value: 0 }, seed: { value: 0 }, p: { value: new THREE.Vector4() }, roll: { value: 0 }, time: G.time }, vertexShader: K.v, fragmentShader: HEAD + K.f })); m.frustumCulled = false; this.scene.add(m); list.push(m); }
    const u = m.material.uniforms; u.c1.value.set(...c1); u.c2.value.set(...c2); u.op.value = op; u.age.value = age; u.seed.value = seed; u.p.value.set(...p); u.roll.value = roll; m.renderOrder = order;
    m.position.copy(pos); if (typeof s === 'number') m.scale.setScalar(s); else m.scale.set(...s); q ? m.quaternion.copy(q) : m.quaternion.identity(); m.visible = true;
  }
  /** คลื่นบิดภาพ k แรง w ความหนาวง (1 = เลนส์เต็ม) */
  warp(pos, r, k, w = .25) {
    if (Math.abs(k) < .001) return; let m = this.dpool[this.dn]; if (!m) { m = new THREE.Mesh(quad, SM({ transparent: true, depthWrite: false, depthTest: false, blending: THREE.AdditiveBlending, uniforms: { k: { value: 0 }, w: { value: 0 }, roll: { value: 0 } }, vertexShader: FACEV, fragmentShader: `uniform float k,w; varying vec2 u; void main(){ float r=length(u); float a=w>.9?smoothstep(1.,0.,r):smoothstep(1.,1.-w*.5,r)*smoothstep(1.-w,1.-w*.5,r); vec2 d=r>1e-3?u/r:vec2(0.); gl_FragColor=vec4(d*a*k,0.,1.); }` })); m.frustumCulled = false; this.dscene.add(m); this.dpool.push(m); }
    this.dn++; m.material.uniforms.k.value = k; m.material.uniforms.w.value = w; m.position.copy(pos); m.scale.setScalar(r); m.visible = true;
  }
  streak(a, b, w, c, al = 1, taper = 0) { this.streaks.add({ iA: a.toArray(), iB: b.toArray(), iC: [...c, al], iW: [w, taper] }); }
  puff(p, size, rot, seed, dis, cl, cd) { size *= ss(.5, 2.6, p.distanceTo(this.cam.position) - size * .5); if (dis < 1 && size > .01) this.puffs.add({ iP: [p.x, p.y, p.z, size], iL: [...cl, 1], iD: [...cd, 1], iS: [rot, seed, clamp(dis)] }); }
  rock(p, size, q, s, c) { size *= ss(.35, 1.5, p.distanceTo(this.cam.position) - size * .8); if (size < .004) return; this.rocks.add({ iP: [p.x, p.y, p.z, size], iQ: [q.x, q.y, q.z, q.w], iS: s, iC: [...c, 1] }); }
  /** pts: [{a:V,b:V}] ใหม่ -> เก่า ; a โคน b ปลายคม */
  ribbon(pts, c1, c2, op = 1, seed = 0, solid = .55) {
    const A = this.rb.g.attributes, n = pts.length - 1; if (n < 1 || op < .01) return; const put = (p, x, v) => { const i = this.rb.n++; if (i >= this.rb.max) { this.rb.n = this.rb.max; return; } A.position.setXYZ(i, p.x, p.y, p.z); A.uv3.setXYZ(i, x, v, seed); A.c1.setXYZW(i, ...c1, op); A.c2.setXYZW(i, ...c2, solid); };
    for (let i = 0; i < n; i++) { const p = pts[i], q = pts[i + 1], x = i / n, y = (i + 1) / n; put(p.a, x, 0); put(p.b, x, 1); put(q.a, y, 0); put(q.a, y, 0); put(p.b, x, 1); put(q.b, y, 1); }
  }

  // ------------------------------------------------------------------ ชุดสำเร็จ
  sparks(pos, age, o = {}) { // เส้นไฟพุ่งจากจุดกระแทก
    const { n = 40, sp = 9, life = .5, c = [2, 1, .3], seed = 1, g = 9, dir = null, cone = 1, w = .03, len = .05 } = o; if (age < 0 || age > life * 1.4) return;
    for (let i = 0; i < n; i++) { const L = life * hsh(i + seed * 91.7, .45, 1.4); if (age > L) continue; const d = dirOf(i * 1.7 + seed * 53.1); if (dir) d.multiplyScalar(cone).add(dir).normalize(); const v = sp * hsh(i * 2.3 + seed * 17, .25, 1.25), dr = 3.2, x = (t) => { const k = (1 - Math.exp(-dr * t)) / dr; const q = pos.clone().addScaledVector(d, v * k); q.y -= g * t * t * .5; if (q.y < .02) q.y = .02; return q; }; this.streak(x(Math.max(0, age - len * 1.0)), x(age), w * hsh(i + 5, .5, 1.6) * (1 - age / L * .7), c, 1 - (age / L) ** 3, 1); }
  }
  smoke(pos, age, o = {}) { // กลุ่มควันแผ่แบบก้อน
    const { n = 14, r = 1.5, life = 1.2, size = .7, up = .5, seed = 3, flat = .35, cl = [1, .86, .68], cd = [.42, .3, .33], dir = null, ring = false } = o; if (age < 0 || age > life) return;
    for (let i = 0; i < n; i++) { const L = life * hsh(i * 3.1 + seed, .6, 1); if (age > L) continue; const k = age / L, e = 1 - (1 - k) ** 3; const d = dirOf(i * 2.9 + seed * 31); if (ring) { const a = (i + hash(i + seed)) / n * TAU; d.set(Math.cos(a), hsh(i, 0, .35), Math.sin(a)); } d.y = Math.abs(d.y) * flat; if (dir) d.addScaledVector(dir, 1.1); const p = pos.clone().addScaledVector(d, r * e * hsh(i + seed * 7, .5, 1.1)); p.y += up * k * hsh(i + 2, .3, 1.2) + size * .25; this.puff(p, size * hsh(i + seed * 3, .55, 1.2) * (.35 + .95 * e), i * 1.7 + age * hsh(i, -.8, .8), Math.floor(hash(i + seed) * 60), ss(.35, 1, k), cl, cd); }
  }
  debris(pos, age, o = {}) { // ก้อนหินลอยหมุนแล้วตก
    const { n = 24, sp = 7, up = 1.2, size = .16, seed = 5, g = 12, c = [.42, .38, .37], life = 3, dir = null, floor = 0, r0 = .3 } = o; if (age < 0 || age > life) return; const q = new THREE.Quaternion();
    for (let i = 0; i < n; i++) { const d = dirOf(i * 3.7 + seed * 13.3); d.y = Math.abs(d.y) * up + .25; if (dir) d.add(dir); const v = sp * hsh(i + seed * 5, .3, 1.15), s = size * (hash(i * 1.3 + seed) ** 2 * 2.2 + .3), st = pos.clone().add(V(d.x, 0, d.z).multiplyScalar(r0 * hash(i + 77))); let y = st.y + d.y * v * age - g * age * age * .5, t = age; const yy = floor + s * .4; if (y < yy && age > .05) { const T = (d.y * v + Math.sqrt(Math.max(0, (d.y * v) ** 2 + 2 * g * (st.y - yy)))) / g; t = Math.min(age, T + (1 - Math.exp(-4 * Math.max(0, age - T))) * .12); y = yy; } const p = V(st.x + d.x * v * t, y, st.z + d.z * v * t), ax = dirOf(i + seed * 3); q.setFromAxisAngle(ax, t * hsh(i, 3, 13)); const fade = 1 - ss(life * .8, life, age); this.rock(p, s * fade, q, [1, hsh(i + 3, .5, 1), hsh(i + 9, .6, 1.1)], c.map((x) => x * hsh(i + 4, .75, 1.2))); }
  }
  crater(pos, k, o = {}) { // แผ่นพื้นงัดขึ้นเป็นวง k = 0..1 การเติบโต
    const { R = 2.2, n = 26, seed = 2, size = .5, glow = 0, c1 = [3, 2, .8], c2 = [1.6, .5, .08], c = [.36, .33, .34], ring = 2 } = o; if (k <= 0) return; const q = new THREE.Quaternion(), qy = new THREE.Quaternion();
    this.spell('crack', pos.clone().setY(.022 + (seed % 7) * .002), R * 2.3, { c1, c2, age: k, seed, p: [glow, 7, .85, 0], order: 1 });
    for (let j = 0; j < ring; j++) for (let i = 0; i < n; i++) { const a = (i + hsh(i + seed + j * 40, -.35, .35)) / n * TAU, rr = R * (.55 + j * .38 + hsh(i + seed * 2 + j, -.08, .08)), e = E_back(clamp(k * 1.5 - j * .25)), s = size * hsh(i * 2 + seed + j, .55, 1.25) * (1 - j * .25); if (e <= 0) continue; qy.setFromAxisAngle(V(0, 1, 0), a); q.setFromAxisAngle(V(1, 0, 0), -hsh(i + seed, .35, 1.0) * e * (1 - j * .4)); q.premultiply(qy); this.rock(pos.clone().add(V(Math.sin(a) * rr, -.28 * s + (.42 - j * .16) * s * e, Math.cos(a) * rr)), s, q, [hsh(i + 1, 1.0, 1.5), .42, hsh(i + 6, .9, 1.4)], c.map((x) => x * hsh(i + j, .8, 1.15))); }
  }
  bolt(a, b, o = {}) { // สายฟ้าหัก ๆ
    const { c = [1.2, 2.4, 3.2], w = .05, jag = .18, seed = 1, n = 9, branch = 2, op = 1 } = o, L = a.distanceTo(b), pts = [a.clone()]; for (let i = 1; i < n; i++) pts.push(a.clone().lerp(b, i / n + hsh(i + seed * 7, -.03, .03)).addScaledVector(dirOf(i * 5.1 + seed * 23.7), L * jag * hsh(i + seed, .3, 1) * Math.sin(Math.PI * i / n) ** .5)); pts.push(b.clone());
    for (let i = 0; i < n; i++) { const k = 1 - i / n * .4; this.streak(pts[i], pts[i + 1], w * k, c, op, 2); if (branch && i > 0 && hash(i + seed * 3) > 1 - branch * .16) this.bolt(pts[i], pts[i].clone().add(b.clone().sub(a).multiplyScalar(.16)).addScaledVector(dirOf(i + seed * 9), L * .20), { c, w: w * .55, jag: .25, seed: seed + i, n: 4, branch: 0, op: op * .8 }); }
  }
  hit(pos, age, o = {}) { // ชุดกระแทกมาตรฐาน
    const { k: k0 = 1, c1, c2, seed = 1, dir = null } = o, k = k0 ** .75; if (age < 0 || age > 1.2) return;
    if (age < .17) this.spell('star', pos, (.36 + age * 3.4) * k, { c1: [2.6, 2.6, 2.4], c2: c1, op: 1, age: age / .17, seed: seed + Math.floor(age * 30), p: [15, .22, 0, 0], roll: seed, order: 9 });
    if (age < .3) this.spell('glow', pos, 1.15 * k * (1 + age * 2), { c1, c2, op: (1 - age / .3) ** 2 * .7, p: [0, 0, 0, 0], order: 8 });
    if (dir) { const q = new THREE.Quaternion().setFromUnitVectors(V(0, 1, 0), dir.clone().normalize()); for (let i = 0; i < 2; i++) { const a = (age - i * .05) / .38; if (a > 0 && a < 1) this.spell('ring', pos.clone().addScaledVector(dir, .1 + i * .25), (.25 + 1.9 * E_out(a)) * k * (1 - i * .35), { c1, c2, op: 1 - a, age: a, seed: seed + i, p: [.22, .35, 0, 0], q }); } }
    this.sparks(pos, age, { n: Math.round(34 * k), sp: 8 * k ** .6, c: c1, seed, dir, cone: 1.1, w: .028 * k ** .5 }); this.warp(pos, (.4 + age * 7) * k, .05 * (1 - age / .35) * (age < .35 ? 1 : 0), .5);
  }
}
const E_out = (t) => 1 - (1 - t) ** 3, E_back = (t) => 1 + 2.7 * (t - 1) ** 3 + 1.7 * (t - 1) ** 2;
