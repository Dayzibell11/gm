// กล้อง แสง ท้องฟ้า และวัสดุทั้งหมด
import { THREE, V, clamp, lerp } from './util.js';

export const SUN = V(-0.45, 0.64, 0.62).normalize(); // ทิศชี้ไปหาดวงอาทิตย์

const SRGB = 'vec3 lin(vec3 c){return mix(c/12.92,pow((c+.055)/1.055,vec3(2.4)),step(.04045,c));}';

/** วัสดุตัวละคร: cel-shade สองระดับ + ขอบสว่าง + แฟลชตอนโดนตี (สูตรเดียวกับ M_Toon ฉบับ Unreal) */
export function toonMaterial(map) {
  return new THREE.ShaderMaterial({
    uniforms: THREE.UniformsUtils.merge([THREE.UniformsLib.fog, {
      map: { value: null }, sun: { value: SUN.clone() }, glow: { value: new THREE.Color('#4cc4ff') }, glowPower: { value: 1.6 },
      hair: { value: V(1, 1, 1) }, shirt: { value: V(1, 1, 1) }, accent: { value: V(1, 1, 1) }, flash: { value: new THREE.Vector4(1, 1, 1, 0) }, light: { value: V(1, 1, 1) },
    }]),
    fog: true,
    vertexShader: `
      attribute vec4 base; attribute vec4 shade; varying vec3 vB, vS, vN, vE; varying vec2 vT; varying float vK;
      #include <common>
      #include <skinning_pars_vertex>
      #include <fog_pars_vertex>
      ${SRGB}
      void main(){
        #include <skinbase_vertex>
        #include <beginnormal_vertex>
        #include <skinnormal_vertex>
        #include <begin_vertex>
        #include <skinning_vertex>
        #include <project_vertex>
        #include <fog_vertex>
        vB=lin(base.rgb); vS=lin(shade.rgb); vK=floor(shade.a*255./40.+.5); vT=uv;
        vN=mat3(modelMatrix)*objectNormal; vE=cameraPosition-(modelMatrix*vec4(transformed,1.)).xyz;
      }`,
    fragmentShader: `
      uniform sampler2D map; uniform vec3 sun, glow, hair, shirt, accent, light; uniform float glowPower; uniform vec4 flash;
      varying vec3 vB, vS, vN, vE; varying vec2 vT; varying float vK;
      #include <common>
      #include <fog_pars_fragment>
      void main(){
        vec3 n=normalize(vN); float lit=clamp((dot(n,sun)-.02)*16.,0.,1.);
        vec3 c=texture2D(map,vT).rgb*mix(vS,vB,lit);
        float rim=clamp((pow(1.-clamp(dot(n,normalize(vE)),0.,1.),4.)-.35)*8.,0.,1.)*lit*.16;
        c+=rim;
        if(vK>3.5) c*=accent; else if(vK>2.5) c*=shirt; else if(vK>1.5) c*=hair;
        c*=light;
        if(vK>.5&&vK<1.5) c=glow*glowPower;
        c=mix(c,flash.rgb,clamp(flash.a,0.,1.)*.8);
        gl_FragColor=vec4(c,1.);
        #include <colorspace_fragment>
        #include <fog_fragment>
      }`,
  }).also((m) => { m.uniforms.map.value = map; });
}
THREE.Material.prototype.also = function (fn) { fn(this); return this; };

let whiteTex;
export function whiteTexture() {
  if (!whiteTex) { whiteTex = new THREE.DataTexture(new Uint8Array([255, 255, 255, 255]), 1, 1); whiteTex.needsUpdate = true; }
  return whiteTex;
}

/** เส้นขอบแบบขยายผิวออกแล้ววาดเฉพาะด้านหลัง ไกลขึ้นเส้นหนาขึ้นนิดให้ยังเห็น */
export function inkMaterial(thickness) {
  return new THREE.ShaderMaterial({
    side: THREE.BackSide, fog: true,
    uniforms: THREE.UniformsUtils.merge([THREE.UniformsLib.fog, { thick: { value: thickness } }]),
    vertexShader: `
      attribute vec4 base; uniform float thick; varying float vI;
      #include <common>
      #include <skinning_pars_vertex>
      #include <fog_pars_vertex>
      void main(){
        #include <skinbase_vertex>
        #include <beginnormal_vertex>
        #include <skinnormal_vertex>
        #include <begin_vertex>
        #include <skinning_vertex>
        vI=base.a; float d=distance(cameraPosition,(modelMatrix*vec4(transformed,1.)).xyz);
        transformed+=normalize(objectNormal)*thick*base.a*clamp(d/4.,1.,3.5);
        #include <project_vertex>
        #include <fog_vertex>
      }`,
    fragmentShader: `
      varying float vI;
      #include <common>
      #include <fog_pars_fragment>
      void main(){ if(vI<.05) discard; gl_FragColor=vec4(.010,.006,.008,1.);
        #include <colorspace_fragment>
        #include <fog_fragment>
      }`,
  });
}

/** วัสดุฉาก: รับแสงและเงาจริง สีมาจาก vertex กระจกสะท้อนท้องฟ้าแบบประหยัด */
export function envMaterial(skyUniforms) {
  const m = new THREE.MeshLambertMaterial({ vertexColors: true });
  m.onBeforeCompile = (s) => {
    s.uniforms.skyTop = skyUniforms.top; s.uniforms.skyLow = skyUniforms.low;
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute vec4 mat; varying vec3 vMat, vWN, vWP;\n' + SRGB)
      .replace('#include <color_vertex>', '#include <color_vertex>\nvColor.rgb=lin(vColor.rgb); vMat=mat.rgb;')
      .replace('#include <project_vertex>', `#include <project_vertex>
        { vec4 q=vec4(transformed,1.); vec3 o=objectNormal;
          #ifdef USE_INSTANCING
          q=instanceMatrix*q; o=mat3(instanceMatrix)*o;
          #endif
          vWP=(modelMatrix*q).xyz; vWN=mat3(modelMatrix)*o; }`);
    s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vMat, vWN, vWP; uniform vec3 skyTop, skyLow;')
      .replace('#include <opaque_fragment>', `
        { vec3 v=normalize(vWP-cameraPosition), r=reflect(v,normalize(vWN));
          float f=pow(1.-clamp(dot(-v,normalize(vWN)),0.,1.),3.);
          float gloss=(1.-vMat.r)*vMat.g;
          vec3 sky=mix(skyLow,skyTop,smoothstep(-.05,.6,r.y));
          float band=smoothstep(.02,.0,abs(fract((vWP.x+vWP.z)*.09+vWP.y*.13)-.5)-.09);
          outgoingLight=mix(outgoingLight,sky*(.75+.5*band),gloss*(.38+.6*f));
          outgoingLight+=diffuseColor.rgb*vMat.b*5.*.55; }
        #include <opaque_fragment>`);
  };
  return m;
}

export const fxMaterial = () => new THREE.ShaderMaterial({
  transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.NormalBlending,
  uniforms: { color: { value: new THREE.Color() }, opacity: { value: 1 }, power: { value: 1.4 } },
  vertexShader: `varying vec3 vN,vE; void main(){ vec4 w=modelMatrix*vec4(position,1.); vN=mat3(modelMatrix)*normal; vE=cameraPosition-w.xyz; gl_Position=projectionMatrix*viewMatrix*w; }`,
  fragmentShader: `uniform vec3 color; uniform float opacity,power; varying vec3 vN,vE;
    void main(){ float f=1.-abs(dot(normalize(vN),normalize(vE))); vec3 c=mix(color,vec3(1.),.06+.22*f)*power; gl_FragColor=vec4(c,opacity);
      #include <colorspace_fragment>
    }`,
});

const SKY = {
  day: { top: new THREE.Color('#2f7fd6'), low: new THREE.Color('#cfe8f7'), cloud: new THREE.Color('#ffffff'), sun: new THREE.Color('#fff0d2'), power: 3.0, sky: new THREE.Color('#cfe4ff'), ground: new THREE.Color('#a7947f'), amb: 1.55, light: V(1, 1, 1) },
  danger: { top: new THREE.Color('#2a1636'), low: new THREE.Color('#e8705a'), cloud: new THREE.Color('#7d3a4d'), sun: new THREE.Color('#ff8a63'), power: 2.3, sky: new THREE.Color('#d29ac0'), ground: new THREE.Color('#5d3440'), amb: 1.25, light: V(1, .86, .86) },
};

export class View {
  constructor(canvas) {
    this.canvas = canvas;
    this.renderer = new THREE.WebGLRenderer({ canvas, antialias: true, powerPreference: 'high-performance' });
    this.renderer.shadowMap.enabled = true;
    this.renderer.shadowMap.type = THREE.PCFSoftShadowMap;
    this.renderer.toneMapping = THREE.NoToneMapping;
    this.scene = new THREE.Scene();
    this.camera = new THREE.PerspectiveCamera(60, 1, 0.08, 900);
    this.scene.fog = new THREE.Fog(0xcfe8f7, 45, 420);
    this.skyUniforms = { top: { value: new THREE.Color() }, low: { value: new THREE.Color() } };
    this.charLight = V(1, 1, 1);
    this.quality = 1;
    this.slow = 0;

    this.sun = new THREE.DirectionalLight(0xffffff, 3);
    this.sun.castShadow = true;
    const c = this.sun.shadow.camera;
    c.left = c.bottom = -26; c.right = c.top = 26; c.near = 1; c.far = 140;
    this.sun.shadow.mapSize.set(2048, 2048);
    this.sun.shadow.bias = -0.0004; this.sun.shadow.normalBias = 0.04;
    this.hemi = new THREE.HemisphereLight(0xffffff, 0x888888, 1.5);
    this.scene.add(this.sun, this.sun.target, this.hemi);

    this.sky = new THREE.Mesh(new THREE.SphereGeometry(700, 32, 16), new THREE.ShaderMaterial({
      side: THREE.BackSide, depthWrite: false, fog: false,
      uniforms: { ...this.skyUniforms, cloud: { value: new THREE.Color() }, sunC: { value: new THREE.Color() }, sun: { value: SUN }, time: { value: 0 } },
      vertexShader: 'varying vec3 d; void main(){ d=position; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }',
      fragmentShader: `uniform vec3 top,low,cloud,sunC,sun; uniform float time; varying vec3 d;
        float h(vec2 p){return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453);}
        float n(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h(i),h(i+vec2(1,0)),f.x),mix(h(i+vec2(0,1)),h(i+vec2(1,1)),f.x),f.y);}
        float fb(vec2 p){float a=0.,w=.5;for(int i=0;i<5;i++){a+=w*n(p);p=p*2.03+7.;w*=.5;}return a;}
        void main(){ vec3 v=normalize(d); float y=v.y; vec3 c=mix(low,top,smoothstep(-.02,.55,y));
          if(y>.01){ vec2 p=v.xz/(y+.16)*1.5+time*.006; float f=fb(p), g=fb(p+sun.xz*.22);
            float m=smoothstep(.50,.60,f)*smoothstep(.02,.16,y); float shade=smoothstep(-.02,.10,f-g);
            c=mix(c,mix(cloud*mix(vec3(1.),low,.35)*.82,cloud,shade),m*.92); }
          float s=max(dot(v,sun),0.); c+=sunC*(pow(s,900.)*4.+pow(s,24.)*.18);
          gl_FragColor=vec4(c,1.);
          #include <colorspace_fragment>
        }`,
    }));
    this.sky.renderOrder = -10; this.sky.frustumCulled = false;
    this.scene.add(this.sky);
    this.setMood(0);
    this.resize();
  }

  /** 0 = กลางวันปกติ, 1 = ฟ้าแดงตอนโดนแฮก */
  setMood(k) {
    this.mood = k;
    const a = SKY.day, b = SKY.danger, mix = (o, x, y) => o.copy(x).lerp(y, k);
    mix(this.skyUniforms.top.value, a.top, b.top); mix(this.skyUniforms.low.value, a.low, b.low);
    mix(this.sky.material.uniforms.cloud.value, a.cloud, b.cloud); mix(this.sky.material.uniforms.sunC.value, a.sun, b.sun);
    mix(this.sun.color, a.sun, b.sun); this.sun.intensity = lerp(a.power, b.power, k);
    mix(this.hemi.color, a.sky, b.sky); mix(this.hemi.groundColor, a.ground, b.ground); this.hemi.intensity = lerp(a.amb, b.amb, k);
    this.scene.fog.color.copy(this.skyUniforms.low.value); this.charLight.copy(a.light).lerp(b.light, k);
  }

  resize() {
    const w = Math.max(2, this.canvas.clientWidth || innerWidth), h = Math.max(2, this.canvas.clientHeight || innerHeight);
    this.renderer.setPixelRatio(Math.min(devicePixelRatio || 1, 2) * this.quality);
    this.renderer.setSize(w, h, false);
    this.camera.aspect = w / h;
    this.camera.updateProjectionMatrix();
    this.w = w; this.h = h;
  }

  /** มุมมองแนวตั้งที่ปรับตามจอ: จอตั้งต้องกว้างขึ้นไม่งั้นมองไม่เห็นศัตรู */
  setFov(horizontalAt169, minWide = 52) {
    const v = 2 * Math.atan(Math.tan(horizontalAt169 * Math.PI / 360) / (16 / 9));
    const minH = 2 * Math.atan(Math.tan(v / 2) * this.camera.aspect), need = minWide * Math.PI / 180;
    const fov = (minH < need ? 2 * Math.atan(Math.tan(need / 2) / this.camera.aspect) : v) * 180 / Math.PI;
    if (Math.abs(fov - this.camera.fov) > .01) { this.camera.fov = clamp(fov, 20, 88); this.camera.updateProjectionMatrix(); }
  }

  /** ลดความละเอียดเองถ้าเครื่องไม่ไหว */
  autoQuality(realDt) {
    if (this.fixedQuality || document.hidden) return;
    this.slow = clamp(this.slow + (realDt > 1 / 38 ? realDt : realDt < 1 / 52 ? -realDt * .5 : 0), 0, 3);
    if (this.slow < 1.6) return;
    this.slow = 0;
    if (this.quality > .55) { this.quality -= .15; this.resize(); }
    else if (this.sun.castShadow) { this.sun.castShadow = false; }
  }

  render(focus, time) {
    this.sky.position.copy(this.camera.position);
    this.sky.material.uniforms.time.value = time;
    // เงาเดินตามจุดสนใจ ขยับทีละช่องของแผนที่เงาเพื่อไม่ให้ขอบเงาสั่น
    const s = 52 / this.sun.shadow.mapSize.x * 8;
    this.sun.target.position.set(Math.round(focus.x / s) * s, 0, Math.round(focus.z / s) * s);
    this.sun.position.copy(this.sun.target.position).addScaledVector(SUN, 70);
    this.renderer.render(this.scene, this.camera);
  }
}
