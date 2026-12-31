// โหลดไฟล์ใน assets/ พร้อมความคืบหน้าจริง
import { THREE } from './util.js';

const BASE = new URL('../assets/', import.meta.url);
const TYPES = { float32: Float32Array, int16: Int16Array, uint16: Uint16Array, uint32: Uint32Array, int8: Int8Array, uint8: Uint8Array };
const SIZE = { position: 3, normal: 4, uv: 2, base: 4, shade: 4, skinIndex: 4, skinWeight: 4, color: 4, mat: 4 };

export const url = (name) => new URL(name, BASE).href;

async function fetchOk(name) {
  let last;
  for (let i = 0; i < 3; i++) {
    try {
      const r = await fetch(url(name));
      if (r.ok) return r;
      last = new Error(`${name}: ${r.status}`);
    } catch (e) { last = e; }
    await new Promise((d) => setTimeout(d, 400 * (i + 1)));
  }
  throw last;
}

export async function loadAll(onProgress) {
  const sizes = await (await fetchOk('manifest.json')).json();
  const total = Object.values(sizes).reduce((a, b) => a + b, 0);
  let got = 0;
  const step = (n) => { got += n; onProgress(Math.min(1, got / total)); };

  async function buffer(name) {
    const r = await fetchOk(name);
    if (!r.body?.getReader) { const b = await r.arrayBuffer(); step(b.byteLength); return b; }
    const reader = r.body.getReader(), parts = [];
    let n = 0;
    for (;;) {
      const { done, value } = await reader.read();
      if (done) break;
      parts.push(value); n += value.length; step(value.length);
    }
    const out = new Uint8Array(n);
    let at = 0;
    for (const p of parts) { out.set(p, at); at += p.length; }
    return out.buffer;
  }
  const json = async (name) => JSON.parse(new TextDecoder().decode(await buffer(name)));
  // บางโฮสต์ไม่ส่งไฟล์ .bin ให้คนนอก ฉบับแชร์จึงเก็บเป็นข้อความ base64 แทน (Tools/build_web.py share)
  async function binary(name) {
    if (sizes[name + '.bin']) return buffer(name + '.bin');
    const text = new TextDecoder().decode(await buffer(name + '.txt'));
    if (Uint8Array.fromBase64) return Uint8Array.fromBase64(text).buffer;
    const s = atob(text), out = new Uint8Array(s.length);
    for (let i = 0; i < s.length; i++) out[i] = s.charCodeAt(i);
    return out.buffer;
  }
  async function pack(name) {
    const [meta, bin] = await Promise.all([json(name + '.json'), binary(name)]);
    return { meta, view: ([at, n, type]) => new TYPES[type](bin, at, n) };
  }
  async function bitmap(name, type) {
    const b = new Blob([await buffer(name)], { type });
    const img = new Image();
    img.src = URL.createObjectURL(b);
    await img.decode();
    return img;
  }
  async function atlas(name) {
    const t = new THREE.Texture(await bitmap(name + '.webp', 'image/webp'));
    t.flipY = false; t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4; t.needsUpdate = true;
    return t;
  }
  async function grid(name) {
    const img = await bitmap(`grid_${name}.png`, 'image/png');
    const c = document.createElement('canvas');
    c.width = img.width; c.height = img.height;
    const x = c.getContext('2d', { willReadFrequently: true });
    x.drawImage(img, 0, 0);
    return { w: img.width, h: img.height, data: x.getImageData(0, 0, img.width, img.height).data };
  }

  const names = ['min', 'min_lo', 'pokpong', 'pokpong_lo', 'sentinel', 'kerberos', 'anims', 'env'];
  const [packs, level, story, texMin, texPok, ...grids] = await Promise.all([
    Promise.all(names.map(pack)), json('level.json'), json('story.json'), atlas('min'), atlas('pokpong'), grid('campus'), grid('town'), grid('stadium'),
  ]);
  const P = Object.fromEntries(names.map((n, i) => [n, packs[i]]));
  return {
    level, story, anims: P.anims, env: P.env,
    chars: { min: P.min, min_lo: P.min_lo, pokpong: P.pokpong, pokpong_lo: P.pokpong_lo, sentinel: P.sentinel, kerberos: P.kerberos },
    textures: { min: texMin, pokpong: texPok },
    grids: { campus: grids[0], town: grids[1], stadium: grids[2] },
  };
}

/** สร้าง BufferGeometry จาก pack */
export function geometry(pack, desc) {
  const g = new THREE.BufferGeometry();
  for (const [name, ref] of Object.entries(desc.attr)) {
    const norm = !['position', 'skinIndex'].includes(name);
    g.setAttribute(name, new THREE.BufferAttribute(pack.view(ref), SIZE[name], norm));
  }
  g.setIndex(new THREE.BufferAttribute(pack.view(desc.index), 1));
  return g;
}
