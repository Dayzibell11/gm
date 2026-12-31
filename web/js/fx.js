// เอฟเฟกต์รูปทรงแบน ๆ + กระสุน ใช้วัตถุซ้ำจากกองกลาง
import { THREE, V, rand, clamp, lerp, randDir, COLOR, flat, yawOf } from './util.js';
import { fxMaterial } from './render.js';

const POOL = 220;
const _d = V(), _e = new THREE.Euler();

export class Fx {
  constructor(game) {
    this.game = game; this.live = []; this.free = [];
    this.group = new THREE.Group(); game.view.scene.add(this.group);
    this.shots = [];
  }
  spawn(o) {
    let f = this.free.pop();
    if (!f) {
      if (this.live.length >= POOL) return;
      f = { mesh: new THREE.Mesh(this.game.world.geo.SM_FX_Sphere, undefined), mat: fxMaterial(), pos: V(), vel: V(), from: V(), to: V(), spin: V() };
      f.mesh.frustumCulled = false; this.group.add(f.mesh);
    }
    f.life = o.life; f.age = -(o.delay ?? 0); f.opacity = o.opacity ?? 1; f.gravity = o.gravity ?? 0; f.solid = !!o.solid; f.face = !!o.face;
    f.pos.copy(o.pos); f.vel.copy(o.vel ?? _d.set(0, 0, 0)); f.from.copy(o.from); f.to.copy(o.to); f.spin.copy(o.spin ?? _d.set(0, 0, 0));
    f.mesh.geometry = this.game.world.geo['SM_FX_' + o.mesh];
    f.mesh.material = f.solid ? this.game.world.material : f.mat;
    f.mesh.castShadow = f.solid; f.mesh.renderOrder = f.solid ? 0 : 5;
    f.mesh.rotation.set(0, o.yaw ?? 0, 0); if (o.quat) f.mesh.quaternion.copy(o.quat);
    f.mat.uniforms.color.value.copy(o.color ?? COLOR.white); f.mat.uniforms.power.value = o.power ?? 1.25; f.roll = o.roll ?? 0;
    f.mesh.visible = false; this.live.push(f);
  }
  update(dt) {
    for (let i = this.live.length - 1; i >= 0; i--) {
      const f = this.live[i], m = f.mesh;
      f.age += dt;
      if (f.age < 0) continue;
      const t = clamp(f.age / f.life, 0, 1);
      if (t >= 1) { m.visible = false; this.live.splice(i, 1); this.free.push(f); continue; }
      m.visible = true;
      const e = f.solid ? t * t : 1 - (1 - t) ** 3;
      m.scale.lerpVectors(f.from, f.to, e);
      f.vel.y -= f.gravity * dt; f.pos.addScaledVector(f.vel, dt);
      if (f.gravity && f.pos.y < .06) { f.pos.y = .06; f.vel.multiply(_d.set(.5, -.3, .5)); f.spin.multiplyScalar(.5); }
      m.position.copy(f.pos);
      if (f.face) { m.quaternion.copy(this.game.view.camera.quaternion); m.rotateZ(f.roll); }
      else if (f.solid) { m.rotateX(f.spin.x * dt); m.rotateY(f.spin.y * dt); }
      f.mat.uniforms.opacity.value = f.opacity * (1 - t * t);
    }
    this.updateShots(dt);
  }
  clear() { for (const s of this.shots) this.group.remove(s.mesh); this.shots.length = 0; }

  impact(pos, dir, color, strength = 1) {
    const s = clamp(strength, .4, 2.5), u = (v) => V(v, v, v);
    this.spawn({ mesh: 'Star', pos, color: COLOR.white, life: .13 + .04 * s, from: u(.12 * s), to: u(.75 * s), face: true, roll: rand(0, 6.3), power: 1.6 });
    this.spawn({ mesh: 'Sphere', pos, color, life: .2, from: u(.08 * s), to: u(.42 * s), opacity: .55 });
    for (let i = 0; i < Math.round(4 * s); i++) {
      const v = randDir().multiplyScalar(.75).add(dir).normalize();
      this.spawn({ mesh: 'Bolt', pos, color, life: rand(.16, .32), from: V(.1, .1, .34).multiplyScalar(s * .7), to: V(.01, .01, .1), vel: v.clone().multiplyScalar(rand(4.2, 11) * s), yaw: yawOf(v.x, v.z) });
    }
  }
  shockwave(pos, color, radius, life) {
    const p = V(pos.x, pos.y + .08, pos.z), a = V(.3, 1, .3);
    this.spawn({ mesh: 'Ring', pos: p, color, life, from: a, to: V(radius, 1, radius) });
    this.spawn({ mesh: 'Wall', pos, color, life: life * .8, from: V(.3, 2.4, .3), to: V(radius * .92, .2, radius * .92), opacity: .5 });
    this.spawn({ mesh: 'Ring', pos: V(pos.x, pos.y + .12, pos.z), color: COLOR.white, life, delay: .07, from: a, to: V(radius * .7, 1, radius * .7) });
  }
  slash(pos, yaw, color, radius) {
    this.spawn({ mesh: 'Slash', pos, color, life: .18, from: V(radius * .7, radius * .7, radius * .7), to: V(radius, radius, radius), opacity: .75, yaw });
  }
  debris(pos, count, size, force) {
    for (let i = 0; i < count; i++) {
      const d = randDir(); d.y = Math.abs(d.y) + .4;
      const s = size * rand(.4, 1.1);
      this.spawn({ mesh: 'Shard', solid: true, pos, life: rand(.9, 1.7), from: V(s, s, s), to: V(s * .05, s * .05, s * .05), vel: d.multiplyScalar(force * rand(.5, 1.1)), spin: V(rand(-10, 10), rand(-10, 10), 0), gravity: 15, yaw: rand(0, 6) });
    }
  }
  telegraph(pos, color, radius, life) {
    this.spawn({ mesh: 'Ring', pos: V(pos.x, pos.y + .06, pos.z), color, life, from: V(radius * 1.7, 1, radius * 1.7), to: V(radius, 1, radius), opacity: .85 });
  }
  beam(pos, color) { this.spawn({ mesh: 'Wall', pos, color, life: 1.1, from: V(1, 2, 1), to: V(.15, 30, .15), opacity: .6 }); }

  // ---------------------------------------------------------------- กระสุน
  launch(by, team, pos, dir, hit, speed, color, scale = 1, homing = null) {
    const mat = fxMaterial(); mat.uniforms.color.value.copy(color); mat.uniforms.power.value = 1.7; mat.uniforms.opacity.value = .9;
    const mesh = new THREE.Mesh(this.game.world.geo.SM_FX_Bolt, mat);
    mesh.scale.setScalar(.7 * scale); mesh.position.copy(pos); this.group.add(mesh);
    this.shots.push({ by, team, hit, vel: dir.clone().normalize().multiplyScalar(speed), color, r: .26 * scale, homing, age: 0, mesh, pos: pos.clone(), passed: new Set() });
  }
  deflect(by, range) {
    let n = 0;
    for (const s of this.shots) {
      if (s.team !== 'bots' || s.pos.distanceTo(by.center()) > range) continue;
      const t = by.findTarget(26, by.fwd());
      const d = t ? t.aim().sub(s.pos) : by.fwd();
      s.team = 'heroes'; s.by = by; s.hit = { ...s.hit, damage: s.hit.damage * 2 }; s.homing = null; s.age = 0; s.color = COLOR.cyan; s.passed.clear();
      s.vel.copy(d.normalize().multiplyScalar(Math.max(s.vel.length() * 1.5, 16))); s.mesh.material.uniforms.color.value.copy(COLOR.cyan); n++;
    }
    return n;
  }
  updateShots(dt) {
    const g = this.game;
    for (let i = this.shots.length - 1; i >= 0; i--) {
      const s = this.shots[i];
      s.age += dt;
      let dead = s.age > 3.2;
      if (s.homing?.targetable() && s.age < .6) {
        const sp = s.vel.length(), goal = s.homing.aim().sub(s.pos).normalize(), cur = s.vel.clone().normalize(), ang = cur.angleTo(goal), max = 2.97 * dt;
        if (ang > 1e-3) s.vel.copy(cur.lerp(goal, Math.min(1, max / ang)).normalize().multiplyScalar(sp));
      }
      const next = s.pos.clone().addScaledVector(s.vel, dt);
      if (!dead) {
        for (const t of g.hittables(s.team)) {
          if (s.passed.has(t) || !t.sweep(s.pos, next, s.r)) continue;
          const f = flat(s.vel);
          if (!t.receive({ ...s.hit, by: s.by, team: s.team, point: s.pos.clone(), push: f.multiplyScalar(s.hit.force ?? 2.6) })) { s.passed.add(t); continue; } // หลบทัน กระสุนทะลุไป
          if (s.by?.isHero) { g.audio.at('hit_light', s.pos, .7); if (!t.isProp) g.notifyHeroHit(s.by, t, s.hit.damage, 1); }
          dead = true; break;
        }
        if (!dead && (g.world.ray(s.pos, next, .02) < 1 || next.y < .02 || g.world.area.props.some((p) => p.alive && next.y < p.height && p.inside(next.x, next.z)))) {
          const prop = g.world.area.props.find((p) => p.alive && next.y < p.height && p.inside(next.x, next.z));
          if (prop) prop.receive({ ...s.hit, by: s.by, team: s.team, push: flat(s.vel) });
          dead = true;
        }
        if (dead) this.impact(s.pos, s.vel.clone().normalize().negate(), s.color, s.r / .26);
      }
      s.pos.copy(next); s.mesh.position.copy(next); s.mesh.lookAt(next.x + s.vel.x, next.y + s.vel.y, next.z + s.vel.z);
      if (dead) { this.group.remove(s.mesh); s.mesh.material.dispose(); this.shots.splice(i, 1); }
    }
  }
}
