// หลังเรนเดอร์: บิดภาพ บลูม เบลอพุ่ง เส้นเร็ว เฟรมกระแทก ปรับสี
import { THREE } from './core.js';
const V2 = `varying vec2 u; void main(){ u=uv; gl_Position=vec4(position.xy,0.,1.); }`;
export class Post {
  constructor(r, w, h, samples = 4) {
    this.r = r; this.w = w; this.h = h; const rt = (a, b, s = 0, d = false) => new THREE.WebGLRenderTarget(Math.max(2, a | 0), Math.max(2, b | 0), { type: THREE.HalfFloatType, samples: s, depthBuffer: d, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter });
    this.main = rt(w, h, samples, true); this.dist = rt(w / 4, h / 4); this.dn = []; this.up = []; for (let i = 0; i < 6; i++) { this.dn.push(rt(w >> (i + 1), h >> (i + 1))); this.up.push(rt(w >> (i + 1), h >> (i + 1))); }
    this.cam = new THREE.Camera(); this.quad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2)); this.quad.frustumCulled = false; this.s = new THREE.Scene(); this.s.add(this.quad);
    const M = (f, u) => new THREE.ShaderMaterial({ vertexShader: V2, fragmentShader: f, uniforms: u, depthTest: false, depthWrite: false });
    this.mD = M(`uniform sampler2D t; uniform vec2 px; uniform float th; varying vec2 u; vec3 s(vec2 o){ return min(texture2D(t,u+o*px).rgb,vec3(12.)); } void main(){ vec3 c=(s(vec2(-.5))+s(vec2(.5))+s(vec2(.5,-.5))+s(vec2(-.5,.5)))*.18+(s(vec2(-1.5,0))+s(vec2(1.5,0))+s(vec2(0,1.5))+s(vec2(0,-1.5)))*.07; if(th>0.){ float m=max(c.r,max(c.g,c.b)); c*=smoothstep(th,th+1.1,m); } gl_FragColor=vec4(c,1.); }`, { t: { value: null }, px: { value: new THREE.Vector2() }, th: { value: 0 } });
    this.mU = M(`uniform sampler2D t,b; uniform vec2 px; uniform float k; varying vec2 u; void main(){ vec3 c=vec3(0.); for(int i=-1;i<=1;i++)for(int j=-1;j<=1;j++) c+=texture2D(t,u+vec2(i,j)*px).rgb*(i==0?2.:1.)*(j==0?2.:1.)/16.; gl_FragColor=vec4(texture2D(b,u).rgb+c*k,1.); }`, { t: { value: null }, b: { value: null }, px: { value: new THREE.Vector2() }, k: { value: 1 } });
    this.O = { t: { value: null }, b: { value: null }, ds: { value: null }, asp: { value: w / h }, seed: { value: 0 }, bloom: { value: .8 }, ctr: { value: new THREE.Vector2(.5, .5) }, blur: { value: 0 }, ca: { value: 0 }, lines: { value: 0 }, lineIn: { value: .35 }, lineC: { value: new THREE.Vector3(1, 1, 1) }, flash: { value: new THREE.Vector4(1, 1, 1, 0) }, imp: { value: 0 }, impA: { value: new THREE.Vector3() }, impB: { value: new THREE.Vector3(1, 1, 1) }, vig: { value: .35 }, fade: { value: 0 }, sat: { value: 1 }, px: { value: new THREE.Vector2(1 / w, 1 / h) }, dir: { value: new THREE.Vector2() }, bar: { value: 0 } };
    this.mC = M(`uniform sampler2D t,b,ds; uniform float asp,seed,bloom,blur,ca,lines,lineIn,imp,vig,fade,sat,bar; uniform vec2 ctr,px,dir; uniform vec3 lineC,impA,impB; uniform vec4 flash; varying vec2 u;
      float h(float n){return fract(sin(n*127.1+seed*3.17)*43758.5453);} float h2(vec2 p){return fract(sin(dot(p,vec2(12.9898,78.233))+seed)*43758.5453);}
      vec4 S(vec2 p){ return texture2D(t,p); }
      float L(vec2 p){ vec3 c=S(p).rgb; return dot(c,vec3(.3,.55,.15)); }
      float rays(float a,float n){ float x=a*n, c=floor(x), f=abs(fract(x)-.5)*2.; float r=h(c); return step(.42,r)*smoothstep(1.,.2,f/(r*r+.12)); }
      vec3 g(vec3 c){ c=max(c,0.); float m=max(c.r,max(c.g,c.b)); if(m<.72) return c; float k=.72+.28*(1.-exp(-(m-.72)/.6)); vec3 h=c*k/m; return mix(h,vec3(k),smoothstep(1.7,7.5,m)*.82); }
      vec3 enc(vec3 c){ return mix(c*12.92,1.055*pow(max(c,1e-5),vec3(1./2.4))-.055,step(.0031308,c)); }
      void main(){ vec2 d=texture2D(ds,u).rg; vec2 p=u-vec2(d.x/asp,d.y); vec2 rc=(p-ctr); rc.x*=asp; float r=length(rc); float an=atan(rc.y,rc.x)/6.28318+.5;
        vec3 c; float mask=1.-S(p).a;
        if(blur>.001||length(dir)>.0005||ca>.0002){ vec3 a=vec3(0.); float w=0.; float j=h2(gl_FragCoord.xy); for(int i=0;i<10;i++){ float k=(float(i)+j)/10.; vec2 q=p+(ctr-p)*k*blur*smoothstep(.02,.6,r)+dir*(k-.5); vec2 o=(q-ctr)*ca*(1.+k); a+=vec3(S(q+o).r,S(q).g,S(q-o).b); w+=1.; } c=a/w; } else c=S(p).rgb;
        c+=texture2D(b,p).rgb*bloom;
        if(lines>.001){ float n=max(rays(an,70.),rays(an+.013,150.)*.8); float in_=lineIn*(.75+.6*h(floor(an*70.)+9.)); float k=n*smoothstep(in_,in_+.55,r)*lines*.62; c=mix(c,lineC,min(k,1.)); }
        float lm=dot(c,vec3(.3,.59,.11)); c=mix(vec3(lm),c,sat); c=mix(c,flash.rgb,flash.a); c=g(c); vec3 o=enc(c);
        o=mix(o,o*o*(3.-2.*o),.22); 
        if(imp>.5){ vec2 q=u; vec2 e=px*1.6; float l=L(q); float gx=L(q+vec2(e.x,0.))-L(q-vec2(e.x,0.)), gy=L(q+vec2(0.,e.y))-L(q-vec2(0.,e.y)); float ed=smoothstep(.10,.22,length(vec2(gx,gy))); float ch=smoothstep(.45,.55,mask);
          float ry=max(rays(an,46.),rays(an+.031,110.)); float far=smoothstep(.10,.5,r); float bg=ry*far; float fig=step(.07,l)*(1.-ed); float bright=smoothstep(1.2,1.5,l); 
          float k=mix(bg*.9+bright,fig,ch); if(imp>1.5&&imp<2.5) k=1.-mix(max(bg,ed*.4)+0.*bright,1.-fig,ch)-bright*0.; if(imp>2.5) k=mix(max(bright,1.-bg*.95),1.-fig,ch); o=mix(impA,impB,clamp(k,0.,1.)); }
        float vg=1.-vig*smoothstep(.45,1.15,length((u-.5)*vec2(asp*.62,1.)*1.25)); o*=mix(1.,vg,step(imp,.5)); o+=(h2(gl_FragCoord.xy*.7)-.5)*.012; o*=1.-fade; if(abs(u.y-.5)>.5-bar) o=vec3(0.);
        gl_FragColor=vec4(o,1.); }`, this.O);
  }
  pass(m, rt) { this.quad.material = m; this.r.setRenderTarget(rt); this.r.render(this.s, this.cam); }
  render(stage, cam) {
    const r = this.r; r.setRenderTarget(this.main); r.setClearColor(0x000000, 1); r.clear(); r.render(stage.scene, cam);
    r.setRenderTarget(this.dist); r.setClearColor(0x000000, 1); r.clear(); r.render(stage.dscene, cam);
    let src = this.main; for (let i = 0; i < 6; i++) { const u = this.mD.uniforms; u.t.value = src.texture; u.px.value.set(1 / src.width, 1 / src.height); u.th.value = i ? 0 : 1.05; this.pass(this.mD, this.dn[i]); src = this.dn[i]; }
    let prev = this.dn[5]; for (let i = 4; i >= 0; i--) { const u = this.mU.uniforms; u.t.value = prev.texture; u.b.value = this.dn[i].texture; u.px.value.set(1 / prev.width, 1 / prev.height); u.k.value = .82; this.pass(this.mU, this.up[i]); prev = this.up[i]; }
    this.O.t.value = this.main.texture; this.O.b.value = prev.texture; this.O.ds.value = this.dist.texture; this.pass(this.mC, null);
  }
}
