// วาดหน้าสดทุกเฟรมจากเท็กซ์เจอร์เดิม: คิ้ว เปลือกตา ม่านตา ปาก
import * as THREE from 'three';
const S = 1024; // พิกัดอ้างอิง 1000
const CFG = {
  Min: { brow: [200, 322, 235, 52], eye: [205, 385, 205, 145], mouth: [380, 765, 240, 95], skin: '#f9d4b0', line: '#24140e', iris: [322, 468], mx: 500, my: 800, lid: '#1c0e0a' },
  Pokpong: { brow: [175, 340, 258, 64], eye: [192, 398, 222, 128], mouth: [395, 790, 210, 80], skin: '#f4c79e', line: '#16161a', iris: [315, 470], mx: 500, my: 815, lid: '#121214' },
};
export class Face {
  constructor(name, img, tint) {
    this.c = CFG[name]; this.name = name; this.img = img; this.tint = tint; this.cv = document.createElement('canvas'); this.cv.width = this.cv.height = S; this.g = this.cv.getContext('2d', { willReadFrequently: false });
    const g = this.g; g.drawImage(img, 0, 0, S, S); const k = S / 1000; const cfg = this.c; const px = g.getImageData(5, 5, 1, 1).data; this.skin = `rgb(${px[0]},${px[1]},${px[2]})`;
    const cut = r => { const c = document.createElement('canvas'); c.width = r[2] * 2; c.height = r[3] * 2; const x = c.getContext('2d'); const q = img.width / 1000; x.drawImage(img, r[0] * q, r[1] * q, r[2] * q, r[3] * q, 0, 0, c.width, c.height); return c; };
    const mir = r => [1000 - r[0] - r[2], r[1], r[2], r[3]];
    this.parts = { browL: cut(cfg.brow), browR: cut(mir(cfg.brow)), eyeL: cut(cfg.eye), eyeR: cut(mir(cfg.eye)), mouth: cut(cfg.mouth) };
    for (const k2 in this.parts) this.key(this.parts[k2], px);
    this.mir = mir; this.tex = new THREE.CanvasTexture(this.cv); this.tex.flipY = false; this.tex.colorSpace = THREE.SRGBColorSpace; this.tex.anisotropy = 4; this.last = '';
  }
  key(c, px) { const x = c.getContext('2d'), d = x.getImageData(0, 0, c.width, c.height), a = d.data; for (let i = 0; i < a.length; i += 4) { const e = Math.abs(a[i] - px[0]) + Math.abs(a[i + 1] - px[1]) + Math.abs(a[i + 2] - px[2]); if (e < 40) a[i + 3] = Math.max(0, e - 8) * 8; } x.putImageData(d, 0, 0); }
  // e: open(0..1.15) angry(-1..1) browY mouth('rest','smile','grit','yell','open','pain','small') amt glow lookX lookY
  draw(e) {
    const { open = 1, angry = 0, browY = 0, mouth = 'rest', amt = 1, glow = 0, lookX = 0, lookY = 0 } = e; const key = [open.toFixed(2), angry.toFixed(2), browY.toFixed(1), mouth, amt.toFixed(2), glow.toFixed(2)].join(); if (key === this.last) return; this.last = key;
    const g = this.g, c = this.c; g.setTransform(S / 1000, 0, 0, S / 1000, 0, 0); g.globalAlpha = 1; g.fillStyle = this.skin; g.fillRect(0, 0, 1000, 1000);
    for (const sd of [-1, 1]) {
      const er = sd < 0 ? c.eye : this.mir(c.eye), ep = sd < 0 ? this.parts.eyeL : this.parts.eyeR, cx = er[0] + er[2] / 2, base = er[1] + er[3] * .80; const o = Math.max(0, open);
      if (o > .16) {
        g.save(); g.translate(cx, base); g.rotate(-sd * angry * .07 * Math.min(1, o + .2)); g.scale(1, o); g.drawImage(ep, -er[2] / 2, -er[3] * .80, er[2], er[3]);
        if (glow > 0) { // ม่านตาเรืองแสง
          const ix = (sd < 0 ? c.iris[0] : 1000 - c.iris[0]) - cx, iy = c.iris[1] - base; g.beginPath(); g.ellipse(ix, iy, 42, 50, 0, 0, 7); g.clip(); const r = g.createRadialGradient(ix, iy, 4, ix, iy, 52); r.addColorStop(0, '#ffffff'); r.addColorStop(.4, this.tint.eye); r.addColorStop(1, this.tint.aura); g.globalAlpha = Math.min(1, glow); g.fillStyle = r; g.fillRect(ix - 60, iy - 60, 120, 120);
        }
        g.restore();
      } else { g.save(); g.translate(cx, base - 18); g.rotate(-sd * angry * .10); g.strokeStyle = c.lid; g.lineCap = 'round'; g.lineWidth = 11; g.beginPath(); g.moveTo(-er[2] * .42, -6); g.quadraticCurveTo(0, 26, er[2] * .42, -6); g.stroke(); g.restore(); }
      const br = sd < 0 ? c.brow : this.mir(c.brow), bp = sd < 0 ? this.parts.browL : this.parts.browR, bx = br[0] + br[2] / 2, by = br[1] + br[3] / 2 + browY + (angry > 0 ? angry * 26 : angry * 8);
      g.save(); g.translate(bx - sd * Math.max(0, angry) * 10, by); g.rotate(-sd * angry * .24); g.drawImage(bp, -br[2] / 2, -br[3] / 2, br[2], br[3]); g.restore();
    }
    if (angry > .6) { g.strokeStyle = c.line; g.lineWidth = 4; g.globalAlpha = (angry - .6) * 1.6; for (const s of [-1, 1]) { g.beginPath(); g.moveTo(500 + s * 17, 352); g.quadraticCurveTo(500 + s * 11, 375, 500 + s * 20, 396); g.stroke(); } g.globalAlpha = 1; }
    const x = c.mx, y = c.my; g.lineCap = g.lineJoin = 'round'; g.strokeStyle = c.line;
    const path = (p) => { g.beginPath(); g.moveTo(p[0], p[1]); for (let i = 2; i < p.length; i += 4) g.quadraticCurveTo(p[i], p[i + 1], p[i + 2], p[i + 3]); g.closePath(); };
    if (mouth === 'rest') g.drawImage(this.parts.mouth, ...c.mouth);
    else if (mouth === 'yell' || mouth === 'open') {
      const w = (mouth === 'yell' ? 92 : 58) * (0.7 + .3 * amt), h = (mouth === 'yell' ? 104 : 50) * amt, t = y - 46;
      const lip = [x - w, t + 8, x, t - 16, x + w, t + 8, x + w * .90, t + h, x, t + h * 1.10, x - w * .90, t + h, x - w, t + 8]; path(lip); g.fillStyle = '#4a1412'; g.fill(); g.save(); g.clip();
      g.fillStyle = '#c4574c'; g.beginPath(); g.ellipse(x, t + h * 1.12, w * .62, h * .36, 0, 0, 7); g.fill(); g.fillStyle = '#fbf7f2'; g.fillRect(x - w, t - 30, w * 2, 30 + 22 * Math.min(1, amt + .2));
      g.restore(); path(lip); g.lineWidth = 8; g.stroke(); // ต้องวาดเส้นทางริมฝีปากใหม่ ไม่งั้นจะไปลากขอบลิ้นเป็นวงกลมที่คาง
    } else if (mouth === 'grit') {
      const w = 84, h = 46 * (.6 + .4 * amt), t = y - 26; path([x - w, t, x, t - 10, x + w, t, x + w * 1.06, t + h * .6, x + w * .82, t + h, x, t + h + 5, x - w * .82, t + h, x - w * 1.06, t + h * .6, x - w, t]); g.fillStyle = '#fbf7f2'; g.fill(); g.lineWidth = 8; g.stroke();
      g.lineWidth = 3.5; g.beginPath(); g.moveTo(x - w * .95, t + h * .5); g.quadraticCurveTo(x, t + h * .46, x + w * .95, t + h * .5); for (let i = -3; i <= 3; i++) { g.moveTo(x + i * 22, t - 3); g.lineTo(x + i * 21, t + h); } g.stroke();
    } else if (mouth === 'smile') { g.lineWidth = 9; g.beginPath(); g.moveTo(x - 92, y - 26); g.quadraticCurveTo(x - 10, y + 22, x + 100, y - 40); g.stroke(); g.lineWidth = 6; g.beginPath(); g.moveTo(x + 92, y - 52); g.lineTo(x + 108, y - 30); g.stroke(); }
    else if (mouth === 'pain') { const w = 66, t = y - 22; path([x - w, t + 16, x - 10, t - 20, x + w, t + 6, x + w * .7, t + 42, x, t + 34, x - w * .8, t + 46, x - w, t + 16]); g.fillStyle = '#4a1412'; g.fill(); g.save(); g.clip(); g.fillStyle = '#fbf7f2'; g.fillRect(x - w, t - 22, w * 2, 24); g.restore(); g.lineWidth = 8; g.stroke(); }
    else if (mouth === 'small') { g.lineWidth = 8; g.beginPath(); g.moveTo(x - 42, y - 12); g.quadraticCurveTo(x, y - 20, x + 42, y - 12); g.stroke(); }
    this.tex.needsUpdate = true;
  }
}
