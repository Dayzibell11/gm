// เมืองแฟนตาซีแบบเดินสำรวจ: พิกัดโลกใช้แบบ Blender (x ตะวันออก, y เหนือ, z ขึ้น) แล้วแปลงเป็น three (x, z, -y) ตอนวาด
import * as THREE from 'three';
const $ = id => document.getElementById(id), D2R = Math.PI / 180, touch = matchMedia('(pointer:coarse)').matches;
const clamp = (v, a, b) => Math.min(b, Math.max(a, v)), lerp = (a, b, t) => a + (b - a) * t;
const fail = m => { $('pct').textContent = m; };
if (touch) document.body.classList.add('touch');

// ------------------------------------------------------------------ โหลดไฟล์พร้อมความคืบหน้า
const FILES = { 'city.bin': 5.7e6, 'tex/bc.jpg': 1.79e6, 'tex/n.jpg': 2.5e6, 'tex/a.jpg': 7.3e4, 'tex/ground.jpg': 1.08e6, 'tex/splat1.jpg': 1.9e5, 'tex/splat2.jpg': 1.1e5 }, got = {}, TOTAL = Object.values(FILES).reduce((a, b) => a + b);
async function load(name) {
  const r = await fetch(name); if (!r.ok) throw Error(name + ' ' + r.status);
  const rd = r.body.getReader(), parts = []; got[name] = 0;
  for (;;) { const { done, value } = await rd.read(); if (done) break; parts.push(value); got[name] += value.length; const q = Object.keys(got).reduce((a, k) => a + Math.min(got[k], FILES[k]), 0) / TOTAL; $('fill').style.width = q * 92 + '%'; $('pct').textContent = 'กำลังโหลดเมือง ' + Math.round(q * 100) + '%'; }
  return new Blob(parts);
}
const pic = async n => createImageBitmap(await load(n));

async function boot() {
  const [bin, bc, nm, al, gr, s1, s2, info] = await Promise.all([load('city.bin'), pic('tex/bc.jpg'), pic('tex/n.jpg'), pic('tex/a.jpg'), pic('tex/ground.jpg'), pic('tex/splat1.jpg'), pic('tex/splat2.jpg'), fetch('tex/info.json').then(r => r.json())]);
  let buf = await bin.arrayBuffer(); const mg = new Uint8Array(buf, 0, 2);
  if (mg[0] === 31 && mg[1] === 139) buf = await new Response(new Blob([buf]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer();
  const hl = new Uint32Array(buf, 0, 1)[0], H = JSON.parse(new TextDecoder().decode(new Uint8Array(buf, 4, hl))), base = 4 + hl; $('pct').textContent = 'กำลังสร้างเมือง'; await new Promise(r => setTimeout(r, 30));
  start(H, buf, base, { bc, nm, al, gr, s1, s2, info });
}

// ------------------------------------------------------------------ texture array
function sheet(img, cols, list, cell, alpha) {
  const src = img.width / cols, out = new Uint8Array(cell * cell * 4 * list.length), cv = document.createElement('canvas'); cv.width = cv.height = cell; const g = cv.getContext('2d', { willReadFrequently: true }); g.imageSmoothingQuality = 'high';
  list.forEach((n, i) => {
    g.drawImage(img, n % cols * src, Math.floor(n / cols) * src, src, src, 0, 0, cell, cell); const d = g.getImageData(0, 0, cell, cell).data;
    if (alpha) { const a = alpha.width / cols; g.drawImage(alpha, n % cols * a, Math.floor(n / cols) * a, a, a, 0, 0, cell, cell); const e = g.getImageData(0, 0, cell, cell).data; for (let k = 0; k < d.length; k += 4) d[k + 3] = e[k]; }
    out.set(d, i * cell * cell * 4);
  });
  return [out, cell, list.length];
}
function arr([data, cell, n], srgb, aniso) {
  const t = new THREE.DataArrayTexture(data, cell, cell, n); t.format = THREE.RGBAFormat; t.wrapS = t.wrapT = THREE.RepeatWrapping; t.minFilter = THREE.LinearMipmapLinearFilter; t.magFilter = THREE.LinearFilter; t.generateMipmaps = true; t.anisotropy = aniso; if (srgb) t.colorSpace = THREE.SRGBColorSpace; t.needsUpdate = true; return t;
}
const TBN = `vec3 bump(vec3 eye, vec3 N, vec2 uv, vec3 m){ vec3 q0=dFdx(eye),q1=dFdy(eye); vec2 a=dFdx(uv),b=dFdy(uv); vec3 p=cross(q1,N),q=cross(N,q0); vec3 T=p*a.x+q*b.x,B=p*a.y+q*b.y; float d=max(dot(T,T),dot(B,B)); float s=d==0.?0.:inversesqrt(d); return normalize(T*s*m.x+B*s*m.y+N*m.z); }`;

function start(H, buf, base, T) {
  const cv = $('view'), R = new THREE.WebGLRenderer({ canvas: cv, antialias: !touch, powerPreference: 'high-performance' }), scene = new THREE.Scene(), cam = new THREE.PerspectiveCamera(70, 1, .08, 1400);
  R.toneMapping = THREE.ACESFilmicToneMapping; R.toneMappingExposure = 1.05; R.shadowMap.enabled = true; R.shadowMap.type = THREE.PCFShadowMap; R.info.autoReset = false;
  const aniso = Math.min(touch ? 2 : 8, R.capabilities.getMaxAnisotropy()), all = H.layers.map((_, i) => i), cell = touch ? 256 : 512, U = { uT: { value: 0 }, uGlow: { value: 1 }, uB: { value: arr(sheet(T.bc, H.cols, all, touch ? 512 : 512, T.al), true, aniso) }, uN: { value: arr(sheet(T.nm, H.cols, all, cell), false, aniso) }, uR: { value: T.info.rough.map(r => new THREE.Vector2(r[0], r[1])) } }, NL = H.layers.length, LF = H.layers.indexOf('Foliage'), LW = H.layers.indexOf('Water');

  // ---------------------------------------------------------------- วัสดุรวม: draw call เดียวต่อ mesh
  function city(two, extra = {}) {
    const m = new THREE.MeshStandardMaterial({ side: two ? THREE.DoubleSide : THREE.FrontSide, ...extra });
    m.onBeforeCompile = s => {
      Object.assign(s.uniforms, U);
      s.vertexShader = s.vertexShader.replace('#include <common>', `#include <common>\nattribute vec4 aC; attribute vec4 aN; varying vec2 vU; varying vec3 vC; flat varying int vL; varying float vG; uniform float uT;`).replace('#include <begin_vertex>', `#include <begin_vertex>\nvU=vec2(uv.x,-uv.y)/2048.; vL=int(aC.w*255.+.5); vC=aC.rgb*aC.rgb; vG=aN.w*127./25.; ${two ? `if(vL==${LF}){ vec3 w=(instanceMatrix*vec4(position,1.)).xyz; transformed.xz+=vec2(sin(uT*1.7+w.x*.5+w.y),cos(uT*1.3+w.z*.5))*.006; }` : ''}`);
      s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>\nprecision highp sampler2DArray; varying vec2 vU; varying vec3 vC; flat varying int vL; varying float vG; uniform sampler2DArray uB,uN; uniform vec2 uR[${NL}]; uniform float uGlow,uT;\n${TBN}`)
        .replace('#include <map_fragment>', `vec2 fu=vU; if(vL==${LW}) fu+=vec2(uT*.03,uT*.05); vec4 tx=texture(uB,vec3(fu,float(vL))); ${two ? 'if(tx.a<.42) discard;' : ''} diffuseColor.rgb*=tx.rgb*vC;`)
        .replace('#include <roughnessmap_fragment>', 'float roughnessFactor=clamp(uR[vL].x,.12,1.);').replace('#include <metalnessmap_fragment>', 'float metalnessFactor=uR[vL].y*.45;')
        .replace('#include <normal_fragment_maps>', `if(vL!=${LF}) normal=bump(-vViewPosition,normal,fu,(texture(uN,vec3(fu,float(vL))).xyz*2.-1.)*vec3(.75,.75,1.));`)
        .replace('#include <emissivemap_fragment>', 'totalEmissiveRadiance+=diffuseColor.rgb*vG*uGlow;');
    };
    m.customProgramCacheKey = () => 'city' + two; return m;
  }
  const veil = (k, speed) => { const m = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, side: THREE.DoubleSide, uniforms: { ...U, uC: { value: new THREE.Color(1, 1, 1) } }, vertexShader: `attribute vec4 aC; varying vec2 vU; flat varying int vL; varying float vD; void main(){ vU=uv/2048.; vL=int(aC.w*255.+.5); vec4 p=modelViewMatrix*instanceMatrix*vec4(position,1.); vD=-p.z; gl_Position=projectionMatrix*p; }`, fragmentShader: `precision highp sampler2DArray; varying vec2 vU; flat varying int vL; varying float vD; uniform sampler2DArray uB; uniform float uT; uniform vec3 uC; void main(){ vec4 t=texture(uB,vec3(vU.x,-vU.y+uT*${speed},float(vL))); float a=t.a*${k === 'smoke' ? '.62*smoothstep(1.,.2,vU.y)*smoothstep(0.,.06,vU.y)' : '.92'}; gl_FragColor=vec4(t.rgb*uC,a); #include <tonemapping_fragment>\n#include <colorspace_fragment>\n }`.replace('; #include', ';\n#include') }); return m; };
  const mats = [city(false), city(true), veil('smoke', '.10'), veil('falls', '-.55'), null]; mats[4] = mats[0];
  const depth = new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking, side: THREE.DoubleSide });
  depth.onBeforeCompile = s => { s.uniforms.uB = U.uB; s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute vec4 aC; varying vec3 vA;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvA=vec3(uv.x/2048.,-uv.y/2048.,floor(aC.w*255.+.5));'); s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nprecision highp sampler2DArray; varying vec3 vA; uniform sampler2DArray uB;').replace('#include <map_fragment>', 'if(texture(uB,vA).a<.42) discard;'); };

  // ---------------------------------------------------------------- ถอดรหัส mesh
  function geo(d) {
    const n = d.n, v = new Uint8Array(buf, base + d.v, n * 20), P = new Int16Array(n * 4), PB = new Uint8Array(P.buffer), N = new Int8Array(n * 4), UV = new Int16Array(n * 2), UB = new Uint8Array(UV.buffer), C = new Uint8Array(n * 4);
    const pl = (j, o, st, off, delta) => { let a = 0, s = j * n; for (let i = 0, k = off; i < n; i++, k += st) { a = delta ? a + v[s + i] & 255 : v[s + i]; o[k] = a; } };
    for (let j = 0; j < 6; j++) pl(j, PB, 8, j, 1); pl(6, C, 4, 3, 0); for (let j = 0; j < 3; j++) pl(8 + j, N, 4, j, 1); { const s = 7 * n; for (let i = 0; i < n; i++) N[i * 4 + 3] = v[s + i] >> 1; } for (let j = 0; j < 4; j++) pl(12 + j, UB, 4, j, 1); for (let j = 0; j < 3; j++) pl(16 + j, C, 4, j, 1);
    const m = d.ni, b = new Uint8Array(buf, base + d.i, m * 3), I = n > 65535 ? new Uint32Array(m) : new Uint16Array(m); let a = 0; for (let i = 0; i < m; i++) { const z = b[i] | b[m + i] << 8 | b[2 * m + i] << 16; a += z >>> 1 ^ -(z & 1); I[i] = a; }
    const g = new THREE.BufferGeometry(), na = new THREE.BufferAttribute(N, 4, true); g.setAttribute('position', new THREE.BufferAttribute(P, 4, true)); g.setAttribute('normal', na); g.setAttribute('aN', na); g.setAttribute('uv', new THREE.BufferAttribute(UV, 2)); g.setAttribute('aC', new THREE.BufferAttribute(C, 4, true)); g.setIndex(new THREE.BufferAttribute(I, 1));
    for (const k in d.g) g.addGroup(d.g[k][0], d.g[k][1], +k); return g;
  }

  // ---------------------------------------------------------------- สิ่งของทั้งเมือง
  const IT = H.items, id = new Uint16Array(buf, base + IT.id, IT.n), F = new Float32Array(buf, base + IT.f, IT.n * 7), inn = new Uint8Array(buf, base + IT.t, IT.n), types = [], q = new THREE.Quaternion(), UP = new THREE.Vector3(0, 1, 0), v3 = new THREE.Vector3(), sc = new THREE.Vector3(), M4 = new THREE.Matrix4();
  const ANIM = n => n.startsWith('NPC_') ? 1 : n === 'WindmillBlades' || n === 'WaterWheel' ? 2 : n === 'Seagull' ? 3 : n === 'RowBoat' || n === 'Ship' ? 4 : 0;
  const pose = (x, y, z, yaw, sx, sy, sz, s) => M4.compose(v3.set(x, z, -y), q.setFromAxisAngle(UP, yaw * D2R), sc.set(sx * s, sz * s, sy * s));
  function inst(d, cap) { const g = geo(d), m = new THREE.InstancedMesh(g, mats, cap); m.instanceMatrix.setUsage(THREE.DynamicDrawUsage); m.frustumCulled = false; m.count = 0; const o = !(d.g[2] || d.g[3]); m.castShadow = m.receiveShadow = o; if (d.g[1]) m.customDepthMaterial = depth; if (!o) m.renderOrder = 5; scene.add(m); return m; }
  H.mesh.forEach((d, i) => types.push({ d, i, n: d.m, L: [], M: null, anim: ANIM(d.m), dyn: [] }));
  for (let i = 0; i < IT.n; i++) { const o = i * 7, t = types[id[i]]; t.L.push({ x: F[o], y: F[o + 1], z: F[o + 2], yaw: F[o + 3], sx: F[o + 4], sy: F[o + 5], sz: F[o + 6], in: inn[i], t }); }
  H.doors.forEach(d => types[d[0]].L.push({ x: d[1], y: d[2], z: d[3], yaw: d[4], sx: 1, sy: 1, sz: 1, in: 0, t: types[d[0]], door: d[5], a: 0 }));
  const walkers = H.walkers.map((w, i) => { const P = w[2], L = [0]; for (let k = 3; k < P.length; k += 3) L.push(L.at(-1) + Math.hypot(P[k] - P[k - 3], P[k + 1] - P[k - 2])); const o = { x: P[0], y: P[1], z: P[2], yaw: 0, sx: w[1], sy: w[1], sz: w[1], in: 0, t: types[w[0]], walk: P, L, off: i * 17.3, sp: .95 + i % 5 * .09 }; types[w[0]].L.push(o); return o; });
  for (const t of types) {
    if (!t.L.length) continue; const n = t.L.length, c = new Float32Array(n * 4); t.mx = new Float32Array(n * 16);
    t.L.forEach((o, i) => { const s = Math.max(o.sx, o.sy, o.sz); pose(o.x, o.y, o.z, o.yaw, o.sx, o.sy, o.sz, t.d.s).toArray(t.mx, i * 16); c.set([o.x, o.z, -o.y, t.d.r * s], i * 4); o.ph = i * 2.399 + o.x; }); t.c = c;
    t.A = inst(t.d, n); if (t.d.lod) { t.B = inst(t.d.lod, n); t.k = t.d.lod.s / t.d.s; }
  }

  // ---------------------------------------------------------------- พื้นดิน + น้ำ + ฟ้า
  const G = H.ground, gz = new Uint16Array(buf, base + G.o, G.n * G.n), W = H.walk, wz = new Uint16Array(buf, base + W.o, W.n * W.n), cellG = 2 * G.half / (G.n - 1), gh = (i, j) => gz[clamp(j, 0, G.n - 1) * G.n + clamp(i, 0, G.n - 1)] / 400 - 20;
  const walkH = (x, y) => { const s = (W.n - 1) / (2 * G.half), u = clamp((x + G.half) * s, 0, W.n - 1.001), v = clamp((y + G.half) * s, 0, W.n - 1.001), i = u | 0, j = v | 0, a = u - i, b = v - j, z = (p, r) => wz[(j + r) * W.n + i + p]; return (z(0, 0) * (1 - a) * (1 - b) + z(1, 0) * a * (1 - b) + z(0, 1) * (1 - a) * b + z(1, 1) * a * b) / 400 - 20; };
  const gs = sheet(T.gr, 4, [0, 1, 2, 3, 4, 5, 6], 512), gn = sheet(T.gr, 4, [8, 9, 10, 11, 12, 13, 14], touch ? 256 : 512), sp = im => { const t = new THREE.CanvasTexture(im); t.flipY = false; t.colorSpace = THREE.NoColorSpace; return t; };
  const tile = ['Grass', 'Dirt', 'Cobble', 'Rock', 'Sand', 'Snow', 'Forest'].map(k => T.info.tile[k]), GU = { gB: { value: arr(gs, true, aniso) }, gN: { value: arr(gn, false, aniso) }, s1: { value: sp(T.s1) }, s2: { value: sp(T.s2) } };
  const ground = new THREE.MeshStandardMaterial({ roughness: .95 });
  ground.onBeforeCompile = s => {
    Object.assign(s.uniforms, GU); s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vW;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvW=position;');
    s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>\nprecision highp sampler2DArray; varying vec3 vW; uniform sampler2DArray gB,gN; uniform sampler2D s1,s2;\n${TBN}\nfloat hs(vec2 p){ return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453); } float ns(vec2 p){ vec2 i=floor(p),f=fract(p); f=f*f*(3.-2.*f); return mix(mix(hs(i),hs(i+vec2(1,0)),f.x),mix(hs(i+vec2(0,1)),hs(i+1.),f.x),f.y); }`)
      .replace('#include <map_fragment>', `vec2 m=vec2(vW.x,vW.z),su=m/${(2 * G.half).toFixed(1)}+.5; vec3 a=texture2D(s1,su).rgb,b=texture2D(s2,su).rgb; float w[7]; w[1]=a.r;w[2]=a.g;w[3]=a.b;w[4]=b.r;w[5]=b.g;w[6]=b.b; float tl[7]=float[7](${tile.map(t => t.toFixed(2)).join(',')}); vec3 col=texture(gB,vec3(m/tl[0],0.)).rgb, nn=texture(gN,vec3(m/tl[0],0.)).xyz; float mac=ns(m*.045)*.6+ns(m*.21)*.4; col*=mix(vec3(.78,.86,.72),vec3(1.16,1.1,1.),mac); vec2 gx=dFdx(m),gy=dFdy(m);
        for(int i=1;i<7;i++) if(w[i]>.01){ float q=tl[i]; col=mix(col,textureGrad(gB,vec3(m/q,float(i)),gx/q,gy/q).rgb*(.86+.26*mac),w[i]); nn=mix(nn,textureGrad(gN,vec3(m/q,float(i)),gx/q,gy/q).xyz,w[i]); } diffuseColor.rgb*=col;`)
      .replace('#include <normal_fragment_maps>', 'normal=bump(-vViewPosition,normal,m,nn*2.-1.);');
  };
  { const k = 7, st = (G.n - 1) / k; for (let ty = 0; ty < k; ty++) for (let tx = 0; tx < k; tx++) { const P = [], N = [], I = []; for (let j = 0; j <= st; j++) for (let i = 0; i <= st; i++) { const a = tx * st + i, b = ty * st + j, h = gh(a, b); P.push(a * cellG - G.half, h, -(b * cellG - G.half)); const nx = gh(a - 1, b) - gh(a + 1, b), ny = gh(a, b - 1) - gh(a, b + 1), l = Math.hypot(nx, ny, 2 * cellG); N.push(nx / l, 2 * cellG / l, -ny / l); if (i < st && j < st) { const o = j * (st + 1) + i, e = o + st + 1; Math.abs(h - gh(a + 1, b + 1)) > Math.abs(gh(a + 1, b) - gh(a, b + 1)) ? I.push(o, o + 1, e, o + 1, e + 1, e) : I.push(o, o + 1, e + 1, o, e + 1, e); } } const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(N, 3)); g.setIndex(I); const m = new THREE.Mesh(g, ground); m.receiveShadow = true; scene.add(m); } }
  const hd = new Float32Array(G.n * G.n); for (let i = 0; i < hd.length; i++) hd[i] = gz[i] / 400 - 20; const ht = new THREE.DataTexture(Uint16Array.from(hd, v => THREE.DataUtils.toHalfFloat(v)), G.n, G.n, THREE.RedFormat, THREE.HalfFloatType); ht.minFilter = ht.magFilter = THREE.LinearFilter; ht.needsUpdate = true;
  const SKY = { uT: U.uT, zen: { value: new THREE.Color() }, hor: { value: new THREE.Color() }, sun: { value: new THREE.Vector3() }, sunC: { value: new THREE.Color() }, nite: { value: 0 } }, NOISE = `float h1(vec2 p){ return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453); } float n1(vec2 p){ vec2 i=floor(p),f=fract(p); f=f*f*(3.-2.*f); return mix(mix(h1(i),h1(i+vec2(1,0)),f.x),mix(h1(i+vec2(0,1)),h1(i+1.),f.x),f.y); } float fb(vec2 p){ float a=.5,s=0.; for(int i=0;i<5;i++){ s+=a*n1(p); p=p*2.03+7.1; a*=.5; } return s; }`;
  const water = new THREE.Mesh(new THREE.PlaneGeometry(1500, 1500).rotateX(-Math.PI / 2).translate(0, -2, 0), new THREE.ShaderMaterial({ uniforms: { ...SKY, hT: { value: ht }, cam: { value: cam.position } }, vertexShader: 'varying vec3 w; void main(){ w=position; gl_Position=projectionMatrix*viewMatrix*vec4(position,1.); }', fragmentShader: `varying vec3 w; uniform float uT,nite; uniform vec3 zen,hor,sun,sunC,cam; uniform sampler2D hT; ${NOISE}
    void main(){ vec2 p=vec2(w.x,-w.z),u=p/${(2 * G.half).toFixed(1)}+.5; float in_=step(0.,u.x)*step(u.x,1.)*step(0.,u.y)*step(u.y,1.),h=mix(-8.,texture2D(hT,u).r,in_),d=clamp(-2.-h,0.,7.); float D=length(cam-w),k=1./(1.+D*.02); vec2 e=vec2(.12,0.); vec2 a=p*.55+uT*vec2(.22,.13),b=p*1.35-uT*vec2(.2,.31); float c0=fb(a)+.5*fb(b); vec3 N=normalize(vec3((c0-fb(a+e)-.5*fb(b+e))*1.6*k,1.,(c0-fb(a+e.yx)-.5*fb(b+e.yx))*1.6*k)); vec3 V=normalize(cam-w),Rf=reflect(-V,N); float f=.03+.97*pow(1.-max(dot(N,V),0.),5.); vec3 col=mix(vec3(.10,.42,.44),vec3(.012,.12,.19),smoothstep(0.,4.5,d))*mix(1.,.12,nite); col*=.85+.5*c0*.5; col=mix(col,mix(hor,zen,clamp(Rf.y*1.6,0.,1.)),clamp(f,0.,.75)); col+=sunC*pow(max(dot(Rf,sun),0.),220.)*1.8; float fo=smoothstep(.55,.0,d)*smoothstep(.45,.75,n1(p*2.2+uT*.4)+.25*sin(d*9.-uT*2.)); col=mix(col,vec3(.9)*mix(1.,.15,nite),fo*.7); float fg=smoothstep(140.,900.,D)*.85; col=mix(col,hor,fg); gl_FragColor=vec4(col,1.);\n#include <tonemapping_fragment>\n#include <colorspace_fragment>\n}` })); water.frustumCulled = false; scene.add(water);
  const dome = new THREE.Mesh(new THREE.SphereGeometry(1000, 32, 20), new THREE.ShaderMaterial({ side: THREE.BackSide, depthWrite: false, uniforms: SKY, vertexShader: 'varying vec3 d; void main(){ d=position; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }', fragmentShader: `varying vec3 d; uniform float uT,nite; uniform vec3 zen,hor,sun,sunC; ${NOISE} void main(){ vec3 n=normalize(d); float y=max(n.y,0.); vec3 c=mix(hor,zen,pow(smoothstep(0.,.75,y),.6)); float s=max(dot(n,sun),0.); c+=sunC*(pow(s,900.)*6.+pow(s,10.)*.14); if(n.y>.02){ vec2 p=n.xz/(n.y+.12)*1.5+uT*.004; float q=smoothstep(.48,.8,fb(p)); c=mix(c,mix(vec3(1.),vec3(.10,.12,.2),nite)*(.86+.2*fb(p*2.+3.)),q*.8*smoothstep(.02,.22,n.y)); vec2 g=floor(n.xz/(n.y+.3)*160.); c+=nite*step(.9965,h1(g))*(1.-q)*.8; } gl_FragColor=vec4(c,1.);\n#include <tonemapping_fragment>\n#include <colorspace_fragment>\n}` })); dome.frustumCulled = false; dome.renderOrder = -1; scene.add(dome);

  const sun = new THREE.DirectionalLight(0xffffff, 3), hemi = new THREE.HemisphereLight(0xffffff, 0x888888, 1); sun.castShadow = true; sun.shadow.mapSize.set(touch ? 1024 : 2048, touch ? 1024 : 2048); const SB = touch ? 32 : 46; Object.assign(sun.shadow.camera, { left: -SB, right: SB, top: SB, bottom: -SB, near: 1, far: 260 }); sun.shadow.bias = -.0006; sun.shadow.normalBias = .05; scene.add(sun, sun.target, hemi); scene.fog = new THREE.Fog(0xffffff, 110, 900);
  const PL = Array.from({ length: touch ? 4 : 7 }, () => { const l = new THREE.PointLight(0xffffff, 0, 13, 1.5); scene.add(l); return l; });
  let night = 0, nightTo = 0, indoor = 0;
  function mood() {
    const c = (o, a, b) => o.set(a).lerp(new THREE.Color(b), night), dir = new THREE.Vector3(-.52, .72, .5).lerp(new THREE.Vector3(.4, .75, -.35), night).normalize(); SKY.sun.value.copy(dir); SKY.nite.value = night;
    c(SKY.zen.value, 0x3f82d6, 0x060d22); c(SKY.hor.value, 0xbdd9ee, 0x1a2a4a); c(SKY.sunC.value, 0xffe9c0, 0x9fb6e8); c(scene.fog.color, 0xbdd9ee, 0x1a2a4a); c(sun.color, 0xffecd0, 0x86a2e0); sun.intensity = lerp(3.3, 1.25, night); c(hemi.color, 0xcfe4ff, 0x54689c); c(hemi.groundColor, 0x9a8a6c, 0x20222c); hemi.intensity = lerp(1.55, 1.5, night) * lerp(1, .72, indoor); if (indoor > .01) { hemi.color.lerp(new THREE.Color(0xffe2bd), indoor * .7); hemi.groundColor.lerp(new THREE.Color(0xa87f58), indoor * .7); } U.uGlow.value = lerp(.5, 1.25, night); mats[2].uniforms.uC.value.setScalar(lerp(1, .16, night)); mats[3].uniforms.uC.value.setScalar(lerp(1, .25, night));
  }

  // ---------------------------------------------------------------- การชน
  const hash = new Map(), HC = 10, key = (x, y) => Math.floor(x / HC) * 4096 + Math.floor(y / HC), put = (o, x0, y0, x1, y1) => { for (let i = Math.floor(x0 / HC); i <= Math.floor(x1 / HC); i++) for (let j = Math.floor(y0 / HC); j <= Math.floor(y1 / HC); j++) { const k = i * 4096 + j; (hash.get(k) || hash.set(k, []).get(k)).push(o); } };
  const SOFT = /^(Grass|Fern|Reeds|Carpet|Smoke|Waterfall|RiverWalls|Bunting|Lantern|Laundry|Candle|Lily|Seagull|WallBanner|Hang|Cushion|Crop|Fire|Float|NPC_Child|Chicken|Cat|Door|Mushroom0|Mug|Flower|Ship|RowBoat|WaterWheel|WindmillBlades|Bush)/, TREE = /^(Oak|Pine|Palm|Blossom|Autumn|Giant)/, NAV = H.nav;
  for (const t of types) { const nv = NAV[t.i], b = t.d.b; if (!nv && (SOFT.test(t.n) || !b)) continue; if (nv) nv.a = new Uint16Array(buf, base + nv.o, nv.w * nv.h * nv.l);
    for (const o of t.L) { if (o.in || o.walk || o.door) continue; const c = Math.cos(o.yaw * D2R), s = Math.sin(o.yaw * D2R); let B = nv ? [nv.i0 * .2, nv.j0 * .2, (nv.i0 + nv.w - 1) * .2, (nv.j0 + nv.h - 1) * .2] : b; if (!nv && TREE.test(t.n)) { const r = Math.min(.45 + t.d.r * .01, (b[2] - b[0]) / 2); B = [-r, -r, r, r]; } const r = Math.max(Math.hypot(B[0] * o.sx, B[1] * o.sy), Math.hypot(B[2] * o.sx, B[3] * o.sy), Math.hypot(B[0] * o.sx, B[3] * o.sy), Math.hypot(B[2] * o.sx, B[1] * o.sy)) + .4; put({ o, c, s, B, nv, h0: t.d.h[2] * o.sz, h1: t.d.h[5] * o.sz }, o.x - r, o.y - r, o.x + r, o.y + r); } }
  let inside = null;
  function stand(x, y, z) {
    const gzv = walkH(x, y); let best = null, here = null; const L = hash.get(key(x, y));
    if (L) for (const e of L) {
      const dx = x - e.o.x, dy = y - e.o.y, lx = (dx * e.c + dy * e.s) / e.o.sx, ly = (-dx * e.s + dy * e.c) / e.o.sy, B = e.B;
      if (e.nv) { const n = e.nv, i = Math.round(lx / .2) - n.i0, j = Math.round(ly / .2) - n.j0; if (i < 0 || j < 0 || i >= n.w || j >= n.h) continue; let hit = null; for (let l = 0; l < n.l; l++) { const a = n.a[(l * n.h + j) * n.w + i]; if (a === 65535) break; const h = a / 200 - 8 + e.o.z; if (Math.abs(h - z) < .62 && (hit === null || Math.abs(h - z) < Math.abs(hit - z))) hit = h; } if (hit === null) { if (z > e.o.z + e.h1 || gzv > e.o.z + e.h1) continue; return null; } if (hit > e.o.z + .1 || hit > gzv) best = Math.max(best ?? -99, hit); const H_ = e.o.t.d.h; if (lx > H_[0] + .4 && lx < H_[3] - .4 && ly > H_[1] + .4 && ly < H_[4] - .4 && hit > e.o.z + .1) here = e.o; }
      else { const r = .3; if (e.o.z + e.h0 > z + 1.6 || e.o.z + e.h1 < z + .25) continue; if (lx > B[0] - r && lx < B[2] + r && ly > B[1] - r && ly < B[3] + r) return null; }
    }
    if (best === null) { if (gzv < -1.75 || Math.abs(x) > G.half - 8 || Math.abs(y) > G.half - 8) return null; best = gzv; } else best = Math.max(best, gzv > best && gzv - best < .6 ? gzv : best);
    if (best - z > .95) return null; stand.in = here; return best;
  }

  // ---------------------------------------------------------------- ผู้เล่น
  const P = { x: 0, y: 0, z: 0, yaw: 0, pitch: 0, eye: 1.62, fly: false, vx: 0, vy: 0, bob: 0 }, K = {}, joy = { x: 0, y: 0 };
  const find = (n, k = 0) => types.find(t => t.n === n).L[k];
  const room = (n, lx, ly, yaw, lz = .25, k = 0) => () => { const o = find(n, k), c = Math.cos(o.yaw * D2R), s = Math.sin(o.yaw * D2R); return [o.x + c * lx - s * ly, o.y + s * lx + c * ly, o.z + lz, o.yaw + yaw]; }, at = (x, y, yaw) => () => [x, y, walkH(x, y), yaw];
  const GO = [['ตลาดกลางเมือง', at(0, -27, 90)], ['ท่าเรือ', at(-3, -124, 235)], ['ถนนสู่ปราสาท', at(0, 82, 90)], ['หอจอมเวท', at(-117, 143, 105)], ['ป่าเอลฟ์', at(-148, 21, 140)], ['โอเอซิสทะเลทราย', at(163, -50, 330)], ['ตลาดทะเลทราย', at(138, -9.5, 5)], ['หมู่บ้านหิมะ', at(138.5, 146, 42)], ['ไร่นาและกังหันลม', at(-141, -48, 232)], ['สะพานข้ามแม่น้ำ', at(44, 0, 20)]];
  const INN = [['โรงเตี๊ยม', room('Tavern', -.9, -2.6, 75)], ['มหาวิหาร', room('Cathedral', 0, -13, 90)], ['ท้องพระโรง', room('CastleKeep', 0, -10.5, 90)], ['วังสุลต่าน', room('Palace', 0, -6.8, 90)], ['หอสมุดจอมเวท', room('MageTower', 0, -3.3, 90)], ['โรงตีเหล็กคนแคระ', room('DwarfForge', 0, -8.4, 90)], ['ร้านปรุงยา', room('Apothecary', 1.3, -2.6, 120)], ['ร้านหนังสือ', room('Bookshop', 1.3, -2.6, 120)], ['บ้านชาวเมือง', room('Townhouse1', -1.0, -3.0, 80)], ['บ้านต้นไม้', room('TreeHouse', 2.9, -1.9, 190, 6)]];
  function go(f) { let [x, y, z, yaw] = f(), n = null; for (let r = 0; r < 3 && n === null; r += .2) for (let a = 0; a < 6.28 && n === null; a += .5) for (const dz of [0, .4, -.4]) { const h = stand(x + Math.cos(a) * r, y + Math.sin(a) * r, z + dz); if (h !== null) { n = h; x += Math.cos(a) * r; y += Math.sin(a) * r; break; } } Object.assign(P, { x, y, z: n ?? z, yaw: yaw * D2R, pitch: 0, fly: false }); P.sz = P.z; inside = stand.in; indoor = inside ? 1 : 0; mood(); $('bfly').setAttribute('aria-pressed', false); show(false); tick = 99; }
  GO[9][1] = at(41, 0, 15);
  const NAME = { Cottage: 'บ้านกระท่อม', Townhouse: 'บ้านชาวเมือง', Bakery: 'ร้านขนมปัง', Apothecary: 'ร้านปรุงยา', GeneralStore: 'ร้านขายของชำ', Bookshop: 'ร้านหนังสือ', Tavern: 'โรงเตี๊ยม', Blacksmith: 'โรงตีเหล็ก', GuildHall: 'หอกิลด์', Cathedral: 'มหาวิหาร', CastleKeep: 'ท้องพระโรง', MageTower: 'หอจอมเวท', Lighthouse: 'ประภาคาร', Windmill: 'กังหันลม', ElvenHouse: 'บ้านเอลฟ์', TreeHouse: 'บ้านต้นไม้', DesertHouse: 'บ้านทะเลทราย', Palace: 'วังสุลต่าน', SnowLodge: 'เรือนหิมะ', DwarfForge: 'โรงตีเหล็กคนแคระ', FisherHouse: 'บ้านชาวประมง', Warehouse: 'โกดังท่าเรือ', Barn: 'ยุ้งฉาง', Watermill: 'กังหันน้ำ', WallTower: 'หอคอยกำแพงเมือง', Gatehouse: 'ประตูเมือง', CityWall: 'บนกำแพงเมือง', CityWallStair: 'บนกำแพงเมือง', StoneBridge: 'สะพานหิน', Pier: 'ท่าเทียบเรือ' };
  const area = (x, y) => y < -114 && Math.abs(x + 20) < 75 ? 'ท่าเรือ' : x > 80 && y > 80 ? 'หมู่บ้านหิมะ' : x > 76 && y < 76 ? 'นครทะเลทราย' : Math.hypot(x, y) < 34 ? 'ตลาดกลางเมือง' : Math.hypot(x, y - 158) < 48 ? 'เนินปราสาท' : Math.hypot(x + 120, y - 155) < 42 ? 'ผาจอมเวท' : x < -116 && y > -34 ? 'ป่าเอลฟ์' : x < -104 && y <= -34 ? 'ไร่นา' : x > 48 && x < 80 ? 'ริมแม่น้ำ' : x > -112 && y > -118 && y < 108 ? 'เมืองเก่า' : 'ชานเมือง';

  // ---------------------------------------------------------------- ปุ่มและการควบคุม
  const say = (m, ms = 7000) => { $('hint').textContent = m; $('hint').style.opacity = 1; clearTimeout(say.t); say.t = setTimeout(() => $('hint').style.opacity = 0, ms); };
  const show = on => { $('map').classList.toggle('on', on); if (on) { document.exitPointerLock?.(); $('me').style.left = (P.x + 280) / 5.6 + '%'; $('me').style.top = (280 - P.y) / 5.6 + '%'; $('bclose').focus(); } else cv.focus(); };
  $('bmap').onclick = () => show(true); $('bclose').onclick = () => show(false);
  const setNight = () => { nightTo = nightTo ? 0 : 1; $('bnight').setAttribute('aria-pressed', !!nightTo); }, setFly = () => { P.fly = !P.fly; if (P.fly) { P.z += 12; P.pitch = -.25; } else { P.z = walkH(P.x, P.y); if (stand(P.x, P.y, P.z) === null) { const o = [P.x, P.y, P.z, P.yaw / D2R]; go(() => o); } } P.sz = P.z; $('bfly').setAttribute('aria-pressed', P.fly); say(P.fly ? 'มองไปทางไหนก็บินไปทางนั้น กดบินชมอีกครั้งเพื่อลงเดิน' : 'ลงเดินแล้ว'); }; $('bnight').onclick = () => { setNight(); cv.focus(); }; $('bfly').onclick = () => { setFly(); cv.focus(); };
  const btn = (n, f, host) => { const b = document.createElement('button'); b.textContent = n; b.onclick = () => go(f); host.append(b); return b; }, h3 = t => { const e = document.createElement('h3'); e.textContent = t; $('list').append(e); };
  h3('เข้าไปข้างใน'); INN.forEach(([n, f]) => btn(n, f, $('list'))); h3('ย่านในเมือง'); GO.forEach(([n, f]) => { btn(n, f, $('list')); const [x, y] = f(), b = btn('', f, $('sheet')); b.ariaLabel = b.title = n; b.style.left = (x + 280) / 5.6 + '%'; b.style.top = (280 - y) / 5.6 + '%'; });
  addEventListener('keydown', e => { if (e.repeat) return; K[e.code] = 1; if (e.code === 'KeyM') show(!$('map').classList.contains('on')); if (e.code === 'Escape') show(false); if (e.code === 'KeyF') setFly(); if (e.code === 'KeyN') setNight(); if (/^(Arrow|Space)/.test(e.code) && document.activeElement === cv) e.preventDefault(); }); addEventListener('keyup', e => K[e.code] = 0); addEventListener('blur', () => { for (const k in K) K[k] = 0; });
  const look = (dx, dy, k) => { P.yaw -= dx * k; P.pitch = clamp(P.pitch - dy * k, -1.45, 1.45); }, ptr = {};
  cv.addEventListener('pointerdown', e => { cv.focus(); const left = e.pointerType !== 'mouse' && e.clientX < innerWidth * .45 && e.clientY > innerHeight * .35; ptr[e.pointerId] = { x: e.clientX, y: e.clientY, x0: e.clientX, y0: e.clientY, left }; cv.setPointerCapture(e.pointerId); if (e.pointerType === 'mouse') try { cv.requestPointerLock()?.catch?.(() => {}); } catch { } });
  cv.addEventListener('pointermove', e => { if (document.pointerLockElement === cv) return look(e.movementX, e.movementY, .0023); const p = ptr[e.pointerId]; if (!p) return; if (p.left) { const dx = clamp((e.clientX - p.x0) / 52, -1, 1), dy = clamp((e.clientY - p.y0) / 52, -1, 1); joy.x = dx; joy.y = -dy; $('stick').firstChild.style.transform = `translate(${dx * 34}px,${dy * 34}px)`; } else look(e.clientX - p.x, e.clientY - p.y, .0052); p.x = e.clientX; p.y = e.clientY; });
  for (const n of ['pointerup', 'pointercancel']) cv.addEventListener(n, e => { if (ptr[e.pointerId]?.left) { joy.x = joy.y = 0; $('stick').firstChild.style.transform = ''; } delete ptr[e.pointerId]; });
  let pr = Math.min(devicePixelRatio, touch ? 1.4 : 1.6); const size = () => { R.setPixelRatio(pr); R.setSize(innerWidth, innerHeight, false); cam.aspect = innerWidth / innerHeight; cam.fov = cam.aspect < 1 ? 82 : 68; cam.updateProjectionMatrix(); }; addEventListener('resize', size); size();

  // ---------------------------------------------------------------- วนวาด
  const fr = new THREE.Frustum(), S = new THREE.Sphere(), lights = H.lights.map(l => ({ x: l[0], y: l[1], z: l[2], e: l[3], c: new THREE.Color(l[4]), k: 0 })); for (const o of types.find(t => t.n === 'LampPost')?.L || []) lights.push({ x: o.x - Math.sin(o.yaw * D2R) * -.45, y: o.y - Math.cos(o.yaw * D2R) * .45, z: o.z + 2.7, e: .8, c: new THREE.Color(0xffc98a), k: 0, out: 1 }); let tick = 0, time = 0, last = 0, slow = 0, frames = 0, tl = 0, act = [];
  function live(o, t, i) {
    const A = t.anim;
    if (o.walk) { const len = o.L.at(-1), d = (time * o.sp + o.off) % len; let k = o.k || 0; if (o.L[k] > d) k = 0; while (o.L[k + 1] < d) k++; o.k = k; const a = (d - o.L[k]) / (o.L[k + 1] - o.L[k] || 1), p = o.walk, b = k * 3; o.x = lerp(p[b], p[b + 3], a); o.y = lerp(p[b + 1], p[b + 4], a); o.z = lerp(p[b + 2], p[b + 5], a) + Math.abs(Math.sin(time * 5.5 + o.ph)) * .045; const want = Math.atan2(p[b + 4] - p[b + 1], p[b + 3] - p[b]) / D2R + 90; let dy = ((want - o.yaw + 540) % 360) - 180; o.yaw += dy * .08; t.c.set([o.x, o.z, -o.y], i * 4); pose(o.x, o.y, o.z, o.yaw + Math.sin(time * 5.5 + o.ph) * 3, o.sx, o.sy, o.sz, t.d.s); }
    else if (A === 1) pose(o.x, o.y, o.z + Math.sin(time * 1.8 + o.ph) * .008, o.yaw + Math.sin(time * .55 + o.ph) * 11, o.sx, o.sy, o.sz * (1 + Math.sin(time * 1.8 + o.ph) * .006), t.d.s);
    else if (A === 2) { pose(o.x, o.y, o.z, o.yaw, o.sx, o.sy, o.sz, t.d.s); M4.multiply(R4.makeRotationZ(time * (t.n === 'WaterWheel' ? .7 : .45) + o.ph)); }
    else if (A === 3) { const a = time * .22 + o.ph, r = 9 + (o.ph * 3 % 12 + 12) % 12; pose(o.x + Math.cos(a) * r, o.y + Math.sin(a) * r, o.z + Math.sin(time * .6 + o.ph) * 1.2, a / D2R + 180, o.sx, o.sy, o.sz * (1 + .5 * Math.sin(time * 6 + o.ph)), t.d.s); }
    else if (A === 4) { pose(o.x, o.y, o.z + Math.sin(time * .9 + o.ph) * .07, o.yaw, o.sx, o.sy, o.sz, t.d.s); M4.multiply(R4.makeRotationZ(Math.sin(time * .7 + o.ph) * .025)); }
    else if (o.door) { const to = Math.hypot(o.x - P.x, o.y - P.y) < 4.2 && Math.abs(o.z - P.z) < 2.5 ? 1 : 0; o.a += clamp(to - o.a, -.05, .05); pose(o.x, o.y, o.z, o.yaw + o.door * (o.a * o.a * (3 - 2 * o.a)), 1, 1, 1, t.d.s); }
  }
  const R4 = new THREE.Matrix4(), tmp = new THREE.Matrix4();
  function cull() {
    cam.updateMatrixWorld(); fr.setFromProjectionMatrix(tmp.multiplyMatrices(cam.projectionMatrix, cam.matrixWorldInverse)); const cx = cam.position.x, cy = cam.position.y, cz = cam.position.z, far = touch ? .7 : 1;
    for (const t of types) {
      if (!t.A) continue; const c = t.c, n = t.L.length, a = t.A.instanceMatrix.array, b = t.B?.instanceMatrix.array, dyn = t.anim || t.n.startsWith('Door'); let na = 0, nb = 0;
      for (let i = 0; i < n; i++) {
        const o = t.L[i], j = i * 4, r = c[j + 3]; let x = c[j], y = c[j + 1], z = c[j + 2]; if (o.walk) { live(o, t, i); x = c[j]; y = c[j + 1]; z = c[j + 2]; } const d = Math.hypot(x - cx, y - cy, z - cz) - r;
        if (d > (o.in ? clamp(r * 22, 12, 42) : t.anim === 1 ? 95 : Math.max(38, r * 75)) * (P.fly && !o.in ? 1.5 : 1) * far) continue;
        if (d > 16) { S.center.set(x, y, z); S.radius = r + (t.anim === 3 ? 22 : 1); if (!fr.intersectsSphere(S)) continue; }
        let m = t.mx, k = i * 16; if (dyn) { if (!o.walk) live(o, t, i); m = M4.elements; k = 0; }
        const lo = b && d > (t.d.bld ? 24 : 34) * far; if (lo) { const e = nb++ * 16, s = t.k; for (let g = 0; g < 12; g++) b[e + g] = m[k + g] * s; b[e + 12] = m[k + 12]; b[e + 13] = m[k + 13]; b[e + 14] = m[k + 14]; b[e + 15] = 1; } else { const e = na++ * 16; for (let g = 0; g < 16; g++) a[e + g] = m[k + g]; }
      }
      up(t.A, na); if (t.B) up(t.B, nb);
    }
  }
  const up = (m, n) => { m.count = n; m.visible = n > 0; if (n) { m.instanceMatrix.clearUpdateRanges(); m.instanceMatrix.addUpdateRange(0, n * 16); m.instanceMatrix.needsUpdate = true; } };
  function move(dt) {
    let f = (K.KeyW || K.ArrowUp ? 1 : 0) - (K.KeyS || K.ArrowDown ? 1 : 0) + joy.y, r = (K.KeyD ? 1 : 0) - (K.KeyA ? 1 : 0) + joy.x; P.yaw += ((K.ArrowLeft ? 1 : 0) - (K.ArrowRight ? 1 : 0)) * dt * 1.9; const l = Math.hypot(f, r); if (l > 1) { f /= l; r /= l; }
    const sp = P.fly ? (K.ShiftLeft ? 60 : 24) : K.ShiftLeft || Math.hypot(joy.x, joy.y) > .97 ? 6.4 : 3.5, c = Math.cos(P.yaw), s = Math.sin(P.yaw), g = 1 - Math.exp(-dt * 10); P.vx = lerp(P.vx, (c * f + s * r) * sp, g); P.vy = lerp(P.vy, (s * f - c * r) * sp, g);
    if (P.fly) { const k = Math.cos(P.pitch); P.x = clamp(P.x + P.vx * k * dt, -270, 270); P.y = clamp(P.y + P.vy * k * dt, -250, 270); P.z = clamp(P.z + f * Math.sin(P.pitch) * sp * dt, walkH(P.x, P.y) + 1, 220); P.sz = P.z; inside = null; return; }
    const v = Math.hypot(P.vx, P.vy); let left = v * dt; if (left < .0005) return; const a0 = Math.atan2(P.vy, P.vx); P.bob += left * 1.9;
    while (left > 0) { const q = Math.min(left, .09); left -= q; let ok = false; for (const t of [0, .35, -.35, .75, -.75, 1.2, -1.2]) { const d = q * Math.cos(t), x = P.x + Math.cos(a0 + t) * d, y = P.y + Math.sin(a0 + t) * d, z = stand(x, y, P.z); if (z !== null) { P.x = x; P.y = y; P.z = z; inside = stand.in; ok = true; break; } } if (!ok) { P.vx *= .3; P.vy *= .3; break; } }
  }
  function lamps(dt) {
    if ((tl -= dt) < 0) { tl = .25; const ex = cam.position.x, ey = -cam.position.z, ez = cam.position.y; for (const l of lights) { const dz = Math.abs(l.z - ez); l.d = Math.hypot(l.x - ex, l.y - ey, dz > 2.6 ? dz * 3 : dz) - l.e; } const want = lights.filter(l => l.d < (l.out ? 34 * night : 26)).sort((a, b) => a.d - b.d).slice(0, PL.length); act = act.filter(l => want.includes(l) || l.k > .02); for (const l of want) if (!act.includes(l) && act.length < PL.length) act.push(l); act.forEach(l => l.to = want.includes(l) ? 1 : 0); }
    PL.forEach((p, i) => { const l = act[i]; if (!l) { p.intensity = 0; return; } l.k += clamp(l.to - l.k, -dt * 5, dt * 3); p.position.set(l.x, l.z, -l.y); p.color.copy(l.c); p.intensity = l.k * (5 + l.e * 7) * (1 + (inside ? .25 : 2.2) * night) * (1 + .05 * Math.sin(time * 9 + l.x)); p.distance = 11 + l.e * 2 + (inside ? 0 : 7 * night); });
  }
  function frame(now) {
    requestAnimationFrame(frame); const raw = (now - last) / 1000; last = now; if (document.hidden) return; const dt = Math.min(raw, .05); time += dt; U.uT.value = time; move(dt); P.sz = lerp(P.sz ?? P.z, P.z, 1 - Math.exp(-dt * 13));
    const nt = night, id_ = indoor; night += clamp(nightTo - night, -dt * .7, dt * .7); indoor += clamp((inside ? 1 : 0) - indoor, -dt * 1.8, dt * 1.8); if (nt !== night || id_ !== indoor) mood();
    cam.position.set(P.x, P.sz + P.eye + (P.fly ? 0 : Math.sin(P.bob * 2) * .022 * Math.min(1, Math.hypot(P.vx, P.vy))), -P.y); cam.rotation.set(P.pitch, P.yaw - Math.PI / 2, 0, 'YXZ'); dome.position.copy(cam.position);
    const gs_ = SB / 24, sx = Math.round(cam.position.x / gs_) * gs_, sz = Math.round(cam.position.z / gs_) * gs_; sun.target.position.set(sx, P.fly ? walkH(P.x, P.y) : P.z, sz); sun.position.copy(SKY.sun.value).multiplyScalar(130).add(sun.target.position); sun.target.updateMatrixWorld();
    lamps(dt); cull(); R.shadowMap.autoUpdate = !touch || frames % 3 === 0; R.info.reset(); R.render(scene, cam); frames++;
    if (++tick > 20) { tick = 0; const n = inside?.t.n.replace(/\d+$/, ''); $('where').textContent = P.fly ? 'บินเหนือ' + area(P.x, P.y) : n ? NAME[n] || area(P.x, P.y) : area(P.x, P.y); }
    slow = lerp(slow, raw, .05); if (frames % 90 === 0 && frames > 120) { if (slow > .036 && pr > .7) { pr = Math.max(.7, pr * .85); size(); } }
  }
  window.__city = { P, go, GO, INN, R, types, stand, walkH, setNight, scene, cam, at, H, get inside() { return inside; } };
  const hot = window.claude?.hot, begin = s => { mood(); if (s?.p) { const p = s.p; go(() => [p[0], p[1], p[2], p[3] / D2R]); if (s.n) setNight(); } else go(GO[0][1]); last = performance.now(); requestAnimationFrame(frame); setTimeout(() => { $('fill').style.width = '100%'; $('load').style.opacity = 0; setTimeout(() => $('load').remove(), 750); say(touch ? 'ลากซ้ายเพื่อเดิน ลากขวาเพื่อมองรอบตัว เดินเข้าหาประตูแล้วประตูจะเปิด' : 'คลิกแล้วขยับเมาส์เพื่อมอง · WASD เดิน · Shift วิ่ง · F บิน · M แผนที่ · เดินเข้าหาประตูแล้วประตูจะเปิด', 12000); }, 400); };
  hot?.snapshot?.(() => ({ p: [P.x, P.y, P.z, P.yaw], n: nightTo })); hot?.ready ? hot.ready(begin) : begin(hot?.data);
}
boot().catch(e => { console.error(e); fail('เปิดเมืองไม่สำเร็จ ลองโหลดหน้าใหม่อีกครั้ง'); });
