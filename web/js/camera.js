// กล้องไหล่ขวา ล็อกเป้า กล้องสนทนา และกล้องสั่น
import { V, clamp, lerp, damp, fwdOf, rightOf, wrap, noise1, yawOf } from './util.js';

const _f = V(), _r = V(), _p = V(), _want = V(), _a = V(), _b = V();

export class Cam {
  constructor(view, world) {
    this.view = view; this.world = world; this.yaw = 0; this.pitch = -.17; this.arm = 3.9; this.fov = 72; this.pivot = V(); this.k = 1;
    this.cine = false; this.from = V(); this.look = V(); this.cineFov = 48; this.blend = 0; this.oldPos = V(); this.oldLook = V(); this.trauma = 0; this.shakeAt = 0; this.lookAt = V();
  }
  forward() { const c = Math.cos(this.pitch); return V(Math.sin(this.yaw) * c, Math.sin(this.pitch), Math.cos(this.yaw) * c); }
  reset(yaw) { this.yaw = yaw; this.pitch = -.17; this.snap = true; }
  turn(dx, dy) { this.yaw = wrap(this.yaw - dx); this.pitch = clamp(this.pitch + dy, -1.05, .6); }
  shake(power) { this.trauma = Math.min(1.6, Math.max(this.trauma, power * .8)); }

  /** กล้องภาพยนตร์ ถ้ามีกำแพงคั่นจะขยับเข้ามา */
  frame(from, look, fov = 48) {
    const k = this.world.ray(look, from, .15, true); this.from.copy(look).lerp(from, Math.max(.3, k * .97)); this.from.y = Math.max(this.from.y, .4);
    this.look.copy(look); this.cineFov = fov; this.cine = true; this.blend = 0;
  }
  release(seconds) {
    if (!this.cine) return;
    this.cine = false; this.blend = this.blendTime = seconds; this.oldPos.copy(this.view.camera.position); this.oldLook.copy(this.lookAt); this.snap = true;
  }

  update(dt, hero, game) {
    const cam = this.view.camera, tall = clamp(1.25 - this.view.w / this.view.h, 0, .75);
    if (this.cine) {
      _p.copy(this.from).sub(this.look).multiplyScalar(1 + tall * .55).add(this.look);
      cam.position.copy(_p); this.lookAt.copy(this.look); this.view.setFov(this.cineFov, tall > .2 ? 34 : 30);
    } else if (hero) {
      if (hero.lock) { // กล้องตามเป้าแบบนุ่ม ๆ
        const a = hero.lock.aim(_p), dx = a.x - hero.pos.x, dz = a.z - hero.pos.z, dy = a.y - hero.pos.y - 1.4;
        const k = 1 - Math.exp(-7 * dt), goal = clamp(Math.atan2(dy, Math.hypot(dx, dz)) - .16, -.61, .31);
        this.yaw = wrap(this.yaw + wrap(yawOf(dx, dz) - this.yaw) * k); this.pitch = lerp(this.pitch, goal, k);
      }
      _p.set(hero.pos.x, hero.pos.y + 1.4, hero.pos.z);
      if (this.snap) this.pivot.copy(_p); else { const k = 1 - Math.exp(-14 * dt); this.pivot.lerp(_p, k); if (this.pivot.distanceTo(_p) > .9) this.pivot.sub(_p).setLength(.9).add(_p); }
      let arm = hero.ult ? 5.6 : 3.9; if (hero.lock) arm += 1.9 * Math.max(0, hero.lock.size - 1.2); arm *= 1 + tall * .55;
      this.arm = this.snap ? arm : damp(this.arm, arm, 5, dt);
      this.fov = damp(this.fov, hero.sprint && Math.hypot(hero.vel.x, hero.vel.z) > 5.6 ? 79 : 72, 5, dt);
      const f = this.forward(); rightOf(this.yaw, _r);
      _want.copy(this.pivot).addScaledVector(f, -this.arm).addScaledVector(_r, .48 * (1 - tall)); _want.y = Math.max(.25, _want.y + .18);
      let k = this.world.ray(this.pivot, _want, .22, true);
      if (k < 1) { const back = this.world.ray(_want, this.pivot, .22, true); // แค่เสาไฟคั่น (อ้อมข้าง ๆ แล้วโล่ง) ไม่ต้องพุ่งเข้าหาตัว
        const side = (m) => this.world.ray(_a.copy(this.pivot).addScaledVector(_r, m), _b.copy(_want).addScaledVector(_r, m), .05, true) === 1;
        if (back > 0 && (1 - back - k) * this.arm < .95 && (side(.75) || side(-.75))) k = 1; } this.k = this.snap || k < this.k ? k : damp(this.k, k, 6, dt);
      cam.position.copy(this.pivot).lerp(_want, Math.max(.12, this.k)); this.lookAt.copy(cam.position).addScaledVector(f, 10);
      const near = this.k * this.arm; // หลังชนกำแพง: ยกกล้องข้ามหัวแทนการจมเข้าไปในตัว
      if (near < 1.9) { const up = 1 - near / 1.9; cam.position.y += up * 1.5; this.lookAt.lerp(_want.copy(this.pivot).addScaledVector(f, .7), Math.min(1, up * 1.4)); }
      this.snap = false; this.view.setFov(this.fov);
    }
    if (this.blend > 0) {
      this.blend = Math.max(0, this.blend - dt); const k = 1 - this.blend / this.blendTime, e = k * k * (3 - 2 * k);
      cam.position.lerpVectors(this.oldPos, cam.position, e); this.lookAt.lerpVectors(this.oldLook, this.lookAt, e);
    }
    cam.lookAt(this.lookAt);
    if (this.trauma > 0 && !game.calm) {
      this.trauma = Math.max(0, this.trauma - dt * 3.2); this.shakeAt += dt * 24; const s = this.trauma * this.trauma, t = this.shakeAt;
      cam.position.x += noise1(t) * .07 * s; cam.position.y += noise1(t + 71.3) * .07 * s; cam.rotateX(noise1(t + 13.7) * .022 * s); cam.rotateY(noise1(t + 37.1) * .022 * s);
    }
    cam.updateMatrixWorld();
  }
}
