// คีย์บอร์ด/เมาส์ จอย และจอสัมผัส แปลงเป็นคำสั่งเดียวกัน
import { V, clamp, fwdOf, rightOf } from './util.js';

const KEYS = { Space: 'jump', KeyC: 'dodge', KeyQ: 'skill1', KeyR: 'skill2', KeyX: 'ult' };
const PAD = { 0: 'jump', 1: 'dodge', 2: 'light', 3: 'heavy', 5: 'ult', 6: 'skill1', 7: 'skill2' };

export class Input {
  constructor(game, canvas, touchRoot) {
    this.game = game; this.canvas = canvas; this.down = new Set(); this.pad = []; this.stick = V(); this.touchRun = false; this.sens = 1; this.device = 'keys';
    this.touch = matchMedia('(pointer: coarse)').matches && !matchMedia('(any-pointer: fine)').matches;
    this.lockable = 'requestPointerLock' in canvas; this.wasLocked = false;
    document.body.classList.toggle('touch', this.touch);
    this.bindKeys(); this.bindMouse(); this.bindTouch(touchRoot);
    addEventListener('blur', () => this.release());
  }
  release() { this.down.clear(); this.stick.set(0, 0, 0); this.game.interactHeld = false; if (this.game.player) this.game.player.wantsBlock = false; }
  use(device) { if (this.device !== device) { this.device = device; document.body.dataset.device = device; } }

  // ---- คำสั่งร่วม
  act(a) { this.game.player?.press(a); }
  block(on) { const p = this.game.player; if (!p) return; if (on && !p.wantsBlock) p.blockStart = this.game.time; p.wantsBlock = on; }
  sprintPress() { const g = this.game; if (g.fighting() && g.enemiesAlive()) this.act('dodge'); }
  lock() {
    const g = this.game, p = g.player; if (!g.playable() || !p) return;
    if (p.lock) { p.lock = null; return; }
    p.lock = p.findTarget(19, g.cam.forward()); if (p.lock) g.audio.ui('lock', .5);
  }

  bindKeys() {
    addEventListener('keydown', (e) => {
      const g = this.game; if (e.target.matches?.('input,select')) return;
      if (['Tab', 'Space', 'ArrowUp', 'ArrowDown', 'ArrowLeft', 'ArrowRight'].includes(e.code)) e.preventDefault();
      if (e.ctrlKey || e.metaKey || e.altKey) return;
      this.use('keys'); g.audio.unlock();
      if (e.repeat) return;
      this.down.add(e.code);
      if (e.code === 'Escape' || e.code === 'KeyP') return g.togglePause();
      if (e.code === 'KeyM') return g.toggleMute();
      if (g.menu) {
        if (['ArrowUp', 'KeyW'].includes(e.code)) g.menuMove(-1); else if (['ArrowDown', 'KeyS'].includes(e.code)) g.menuMove(1);
        else if (['Enter', 'NumpadEnter', 'Space', 'KeyE'].includes(e.code)) { e.preventDefault(); g.menuConfirm(); }
        return;
      }
      if (KEYS[e.code]) this.act(KEYS[e.code]);
      else if (e.code === 'KeyF') this.block(true); else if (e.code === 'KeyT') this.lock(); else if (e.code === 'Tab') g.swap(); else if (e.code === 'KeyE') g.interact(true);
      else if (e.code.startsWith('Shift')) this.sprintPress();
    });
    addEventListener('keyup', (e) => { this.down.delete(e.code); if (e.code === 'KeyF') this.block(false); if (e.code === 'KeyE') this.game.interact(false); });
  }

  grab() { // จับเมาส์ ถ้าเบราว์เซอร์ไม่ให้ก็ยังหันกล้องด้วยการเลื่อนเมาส์ได้
    if (this.touch || !this.lockable || document.pointerLockElement || this.device !== 'keys') return;
    try { const p = this.canvas.requestPointerLock(); p?.catch?.(() => { this.lockFailed = true; }); } catch { this.lockFailed = true; }
  }
  free() { if (document.pointerLockElement) { this.freeing = true; document.exitPointerLock(); } }

  bindMouse() {
    const c = this.canvas;
    c.addEventListener('contextmenu', (e) => e.preventDefault());
    addEventListener('mousedown', (e) => {
      if (e.target !== c) return;
      const g = this.game; e.preventDefault(); this.use('keys'); g.audio.unlock(); if (g.menu) return;
      if (!document.pointerLockElement && this.lockable && !this.lockFailed) { this.grab(); return; }
      if (e.button === 0) this.act('light'); else if (e.button === 2) this.act('heavy'); else if (e.button === 1) this.lock(); else if (e.button === 3 || e.button === 4) this.act('dodge');
    });
    addEventListener('mousemove', (e) => {
      if (this.touch || !this.game.playable() || !(document.pointerLockElement || this.lockFailed) || Math.abs(e.movementX) > 400) return;
      this.game.cam.turn(e.movementX * .0023 * this.sens, -e.movementY * .0021 * this.sens);
    });
    addEventListener('wheel', () => { if (this.game.playable()) this.game.audio.unlock(); }, { passive: true });
    document.addEventListener('pointerlockchange', () => {
      const on = !!document.pointerLockElement; document.body.classList.toggle('locked', on);
      if (!on && this.wasLocked && !this.freeing && this.game.playable()) this.game.openPause(); // กด Esc ตอนเมาส์ถูกจับ
      this.wasLocked = on; this.freeing = false; if (!on) this.release(); else if (this.game.menu) this.free(); // ได้เมาส์มาช้ากว่าเมนูที่เพิ่งเปิด
    });
    document.addEventListener('pointerlockerror', () => { this.lockFailed = true; });
  }

  bindTouch(root) {
    const g = this.game, knob = root.querySelector('.knob'), ring = root.querySelector('.ring'); let move = null, look = null;
    this.canvas.addEventListener('pointerdown', (e) => {
      if (e.pointerType === 'mouse') return;
      if (!this.touch) { this.touch = true; document.body.classList.add('touch'); }
      this.use('touch'); g.audio.unlock(); e.preventDefault(); if (!g.playable()) return;
      if (e.clientX < innerWidth * .45 && !move) { move = { id: e.pointerId, x: e.clientX, y: e.clientY }; ring.style.cssText = `left:${e.clientX}px;top:${e.clientY}px`; ring.classList.add('on'); }
      else if (!look) look = { id: e.pointerId, x: e.clientX, y: e.clientY };
    });
    addEventListener('pointermove', (e) => {
      if (move?.id === e.pointerId) {
        const dx = e.clientX - move.x, dy = e.clientY - move.y, l = Math.hypot(dx, dy), k = l > 52 ? 52 / l : 1; knob.style.transform = `translate(${dx * k}px,${dy * k}px)`;
        const m = l < 9 ? 0 : Math.min(1, l / 48); this.stick.set(l ? dx / l * m : 0, 0, l ? -dy / l * m : 0); this.touchRun = l > 84;
      } else if (look?.id === e.pointerId) { if (g.playable()) g.cam.turn((e.clientX - look.x) * .0062 * this.sens, -(e.clientY - look.y) * .0048 * this.sens); look.x = e.clientX; look.y = e.clientY; }
    });
    const end = (e) => { if (move?.id === e.pointerId) { move = null; this.stick.set(0, 0, 0); this.touchRun = false; ring.classList.remove('on'); knob.style.transform = ''; } if (look?.id === e.pointerId) look = null; };
    addEventListener('pointerup', end); addEventListener('pointercancel', end);
    for (const b of root.querySelectorAll('button')) {
      const a = b.dataset.a;
      b.addEventListener('pointerdown', (e) => {
        e.preventDefault(); b.classList.add('on'); this.use('touch'); g.audio.unlock(); b.setPointerCapture?.(e.pointerId);
        if (a === 'block') this.block(true); else if (a === 'lock') this.lock(); else if (a === 'swap') g.swap(); else if (a === 'use') g.interact(true); else if (a === 'pause') g.togglePause(); else this.act(a);
      });
      const up = () => { b.classList.remove('on'); if (a === 'block') this.block(false); if (a === 'use') g.interact(false); };
      b.addEventListener('pointerup', up); b.addEventListener('pointercancel', up); b.addEventListener('contextmenu', (e) => e.preventDefault());
    }
  }

  readPad(dt) {
    const p = [...(navigator.getGamepads?.() ?? [])].find((x) => x?.connected && x.mapping === 'standard'); if (!p) return V();
    const g = this.game, dead = (v) => (Math.abs(v) < .16 ? 0 : (v - Math.sign(v) * .16) / .84), now = p.buttons.map((b) => b.pressed || b.value > .5), hit = (i) => now[i] && !this.pad[i], up = (i) => !now[i] && this.pad[i];
    if (now.some(Boolean) || p.axes.some((a) => Math.abs(a) > .4)) this.use('pad');
    if (g.menu) {
      const y = dead(p.axes[1]), n = Math.abs(y) > .6 ? Math.sign(y) : 0; if (hit(12)) g.menuMove(-1); if (hit(13)) g.menuMove(1); if (n && n !== this.padY) g.menuMove(n); this.padY = n;
      if (hit(0)) g.menuConfirm(); if (hit(9)) g.togglePause();
    } else {
      for (const [i, a] of Object.entries(PAD)) if (hit(i)) this.act(a);
      if (hit(4)) this.block(true); if (up(4)) this.block(false); if (hit(11)) this.lock(); if (hit(12)) g.interact(true); if (up(12)) g.interact(false); if (hit(15)) g.swap(); if (hit(9)) g.togglePause(); if (hit(10)) this.padRun = !this.padRun;
      if (g.playable()) g.cam.turn(dead(p.axes[2]) * 3.2 * dt * this.sens, -dead(p.axes[3]) * 2.2 * dt * this.sens);
    }
    this.pad = now; const s = V(dead(p.axes[0]), 0, -dead(p.axes[1])); if (s.lengthSq() < .1) this.padRun = false; return s;
  }

  update(dt) {
    const g = this.game, k = this.down, s = this.readPad(dt), p = g.player;
    s.x += (k.has('KeyD') ? 1 : 0) - (k.has('KeyA') ? 1 : 0) + this.stick.x; s.z += (k.has('KeyW') ? 1 : 0) - (k.has('KeyS') ? 1 : 0) + this.stick.z;
    if (s.lengthSq() > 1) s.normalize();
    if (g.playable()) g.cam.turn(((k.has('ArrowRight') ? 1 : 0) - (k.has('ArrowLeft') ? 1 : 0)) * 2.4 * dt, ((k.has('ArrowUp') ? 1 : 0) - (k.has('ArrowDown') ? 1 : 0)) * 1.4 * dt);
    if (!p) return;
    p.input.copy(fwdOf(g.cam.yaw)).multiplyScalar(s.z).addScaledVector(rightOf(g.cam.yaw), s.x);
    p.sprint = p.input.lengthSq() > .2 && (k.has('ShiftLeft') || k.has('ShiftRight') || this.touchRun || !!this.padRun);
  }
}
