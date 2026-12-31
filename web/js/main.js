// เริ่มเกมและวนลูปหลัก
import { rightOf } from './util.js';
import { loadAll } from './assets.js';
import { View } from './render.js';
import { World } from './world.js';
import { ClipSet } from './anim.js';
import { Cam } from './camera.js';
import { Audio } from './audio.js';
import { Input } from './input.js';
import { Hud } from './hud.js';
import { Game } from './game.js';

const boot = document.getElementById('boot'), note = boot.querySelector('.note'), fill = boot.querySelector('s');

async function main() {
  const canvas = document.getElementById('view');
  let view;
  try { view = new View(canvas); } catch { note.textContent = 'เบราว์เซอร์นี้เปิดภาพสามมิติ (WebGL 2) ไม่ได้ ลองเปิด hardware acceleration หรือใช้ Chrome, Edge, Safari รุ่นล่าสุด'; return; }
  const assets = await loadAll((k) => { fill.style.transform = `scaleX(${k})`; });
  note.textContent = 'กำลังจัดฉาก'; await new Promise((r) => setTimeout(r, 30));

  const world = new World(view, assets), audio = new Audio(), game = new Game(view, world, assets, new ClipSet(assets.anims), audio);
  game.calm = matchMedia('(prefers-reduced-motion: reduce)').matches;
  game.lowDetail = matchMedia('(pointer: coarse)').matches; if (game.lowDetail) view.sun.shadow.mapSize.set(1024, 1024); game.cam = new Cam(view, world); game.hud = new Hud(game); game.input = new Input(game, canvas, document.getElementById('touch'));
  window.ava = game;
  game.start();
  // คอมไพล์ shader ของทุกด่านตั้งแต่ตอนนี้ จะได้ไม่กระตุกกลางเกม
  for (const a of Object.values(world.areas)) a.group.visible = true; view.renderer.compile(view.scene, view.camera); for (const a of Object.values(world.areas)) a.group.visible = a === world.area;

  new ResizeObserver(() => view.resize()).observe(canvas);
  document.addEventListener('visibilitychange', () => { if (document.hidden && game.playable()) game.openPause(); audio.ctx?.[document.hidden ? 'suspend' : 'resume']?.(); });
  addEventListener('pointerdown', () => audio.unlock(), { capture: true });
  canvas.addEventListener('webglcontextlost', (e) => { e.preventDefault(); boot.classList.remove('done'); note.textContent = 'การ์ดจอหยุดทำงานชั่วคราว โหลดหน้านี้ใหม่เพื่อเล่นต่อ (เซฟยังอยู่)'; });

  let last = performance.now(), clock = 0; const ear = { x: 0, z: 0, rx: 1, rz: 0 }; audio.ear = ear;
  const frame = (now) => {
    const real = Math.min(Math.max(0, now - last) / 1000, .25); last = now; clock += real;
    if (game.manual) return; // ให้สคริปต์ทดสอบเดินเวลาเอง
    game.frame(Math.min(real, .1), clock); view.autoQuality(real);
  };
  game.frame = (dt, t = clock += dt) => {
    game.update(dt); if (game.stage === 'title') game.titleCamera(dt);
    game.cam.update(dt, game.player, game);
    const p = game.player.pos, r = rightOf(game.cam.yaw); ear.x = p.x; ear.z = p.z; ear.rx = r.x; ear.rz = r.z;
    view.render(p, t); game.hud.update(dt);
  };
  view.renderer.setAnimationLoop(frame);
  boot.classList.add('done'); setTimeout(() => boot.classList.contains('done') && (boot.hidden = true), 500);
}
main().catch((e) => { console.error(e); note.textContent = 'โหลดเกมไม่สำเร็จ เช็กอินเทอร์เน็ตแล้วโหลดหน้านี้ใหม่'; });
