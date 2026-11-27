import { Fish } from './Fish.js';
import { SpatialGrid } from './SpatialGrid.js';
import { WORLD, DEFAULTS, PRESETS, SIMULATION_HZ, FIXED_STEP } from './config.js';
import { vec, add, sub, scale, dot, length, distance, normalize, limit, steer } from './Vector.js';
import { moveSafely, overlapsObstacle } from './collision.js';

export class Simulation {
  constructor({ random = Math.random, params = {} } = {}) {
    this.world = { ...WORLD };
    this.params = { ...DEFAULTS, ...params };
    this.random = random;
    this.fishes = [];
    this.obstacles = [];
    this.grid = new SpatialGrid(this.params.neighborRadius);
    this.scenario = 'reef';
    this.time = 0; this.tick = 0; this.nextId = 0;
    this.generateObstacles();
    this.setFishCount(this.params.fishCount);
  }
  randomBetween(min, max) { return min + this.random() * (max - min); }
  freePosition() {
    for (let attempt = 0; attempt < 3000; attempt++) {
      const point = vec(this.randomBetween(25, this.world.width - 25), this.randomBetween(25, this.world.height - 25));
      if (this.obstacles.every(o => distance(point, o) > o.radius + 15)) return point;
    }
    for (let x = 15; x < this.world.width - 15; x += 12) {
      for (let y = 15; y < this.world.height - 15; y += 12) {
        if (this.obstacles.every(o => distance(vec(x, y), o) > o.radius + 12)) return vec(x, y);
      }
    }
    throw new Error('Недостаточно свободного места для рыбы.');
  }
  setFishCount(count) {
    this.params.fishCount = count;
    if (this.fishes.length > count) this.fishes.length = count;
    while (this.fishes.length < count) {
      const angle = this.randomBetween(-Math.PI, Math.PI), speed = this.randomBetween(45, 90);
      this.fishes.push(new Fish(this.nextId++, this.freePosition(), vec(Math.cos(angle) * speed, Math.sin(angle) * speed), this.random));
    }
  }
  reset() {
    this.fishes = []; this.time = 0; this.tick = 0; this.nextId = 0;
    this.setFishCount(this.params.fishCount);
  }
  applyPreset(name) {
    this.scenario = name;
    Object.assign(this.params, PRESETS[name]);
    this.generateObstacles();
    this.reset();
  }
  canPlace(o) {
    const margin = o.radius + 28;
    return o.x >= margin && o.x <= this.world.width - margin
      && o.y >= margin && o.y <= this.world.height - margin
      && this.obstacles.every(other => distance(other, o) > other.radius + o.radius + 28);
  }
  generateObstacles() {
    this.obstacles = [];
    const desired = this.params.obstacleCount, size = this.params.obstacleSize;
    for (let i = 0; i < desired; i++) {
      for (let attempt = 0; attempt < 600; attempt++) {
        let obstacle;
        if (this.scenario === 'passage' && attempt === 0 && i < 10) {
          obstacle = { x: this.world.width * (i % 2 ? 0.57 : 0.43), y: 75 + Math.floor(i / 2) * 138, radius: size };
        } else {
          const radius = size * this.randomBetween(0.8, 1.2);
          obstacle = { x: this.randomBetween(radius + 35, this.world.width - radius - 35), y: this.randomBetween(radius + 35, this.world.height - radius - 35), radius };
        }
        if (this.canPlace(obstacle)) {
          this.obstacles.push({ ...obstacle, seed: this.random() * 1000 }); break;
        }
      }
    }
    this.params.obstacleCount = this.obstacles.length;
    this.relocateOverlappingFish();
  }
  relocateOverlappingFish() {
    for (const fish of this.fishes) {
      if (overlapsObstacle(fish, this.obstacles)) { fish.position = this.freePosition(); fish.trail = []; }
    }
  }
  addObstacle(point) {
    if (this.obstacles.length >= 24) return 'Можно разместить не более 24 камней.';
    const obstacle = { ...point, radius: this.params.obstacleSize, seed: this.random() * 1000 };
    if (!this.canPlace(obstacle)) return 'Выберите место дальше от края и других камней.';
    this.obstacles.push(obstacle);
    this.params.obstacleCount = this.obstacles.length;
    this.relocateOverlappingFish();
    return 'Камень добавлен. Косяк адаптируется к новой среде.';
  }
  removeObstacle(point) {
    const index = this.obstacles.findIndex(o => distance(point, o) <= o.radius + 8);
    if (index < 0) return 'Нажмите на камень, удерживая Shift.';
    this.obstacles.splice(index, 1);
    this.params.obstacleCount = this.obstacles.length;
    return 'Камень удалён.';
  }
  boids(fish) {
    const p = this.params;
    let center = vec(), meanVelocity = vec(), separation = vec(), count = 0;
    for (const other of this.grid.nearby(fish.position, p.neighborRadius)) {
      if (other === fish) continue;
      const offset = sub(fish.position, other.position), d = length(offset);
      if (d >= p.neighborRadius) continue;
      center = add(center, other.position); meanVelocity = add(meanVelocity, other.velocity); count++;
      if (d < p.separationRadius) {
        const away = d < 1e-6 ? vec(fish.id < other.id ? -1 : 1, 0) : scale(offset, 1 / (d * d));
        separation = add(separation, away);
      }
    }
    return {
      cohesion: count ? steer(sub(scale(center, 1 / count), fish.position), fish.velocity, p.maxSpeed, p.maxForce) : vec(),
      alignment: count ? limit(sub(scale(meanVelocity, 1 / count), fish.velocity), p.maxForce) : vec(),
      separation: steer(separation, fish.velocity, p.maxSpeed, p.maxForce),
    };
  }
  obstacleAvoidance(fish) {
    const p = this.params, forward = normalize(fish.velocity);
    const lookAhead = p.obstacleDetection + length(fish.velocity) * 0.35;
    let force = vec();
    for (const obstacle of this.obstacles) {
      const toObstacle = sub(obstacle, fish.position), d = length(toObstacle);
      const safeRadius = obstacle.radius + fish.radius + 22;
      if (d > lookAhead + obstacle.radius) continue;
      const along = dot(toObstacle, forward);
      const closest = add(fish.position, scale(forward, Math.max(0, Math.min(lookAhead, along))));
      const clearance = d - obstacle.radius - fish.radius;
      if (distance(closest, obstacle) < safeRadius || clearance < 35) {
        let outward = normalize(sub(closest, obstacle));
        if (length(outward) < 1e-6) outward = vec(-forward.y, forward.x);
        const cross = forward.x * toObstacle.y - forward.y * toObstacle.x;
        const tangent = scale(vec(-forward.y, forward.x), cross >= 0 ? -1 : 1);
        const urgency = Math.max(0.15, 1 - Math.max(0, clearance) / lookAhead);
        force = add(force, scale(steer(add(scale(outward, 1.5), tangent), fish.velocity, p.maxSpeed, p.maxForce), urgency));
      }
    }
    return limit(force, p.maxForce * 1.5);
  }
  boundaryForce(fish) {
    const margin = 85, direction = vec(), { x, y } = fish.position;
    if (x < margin) direction.x += (margin - x) / margin;
    if (x > this.world.width - margin) direction.x -= (x - this.world.width + margin) / margin;
    if (y < margin) direction.y += (margin - y) / margin;
    if (y > this.world.height - margin) direction.y -= (y - this.world.height + margin) / margin;
    return scale(steer(direction, fish.velocity, this.params.maxSpeed, this.params.maxForce), 2.5);
  }
  step(dt = FIXED_STEP) {
    if (!Number.isFinite(dt) || dt <= 0) return;
    if (dt > FIXED_STEP + 1e-9) {
      const steps = Math.ceil(dt / FIXED_STEP);
      for (let i = 0; i < steps; i++) this.step(dt / steps);
      return;
    }
    this.grid.cellSize = this.params.neighborRadius;
    this.grid.rebuild(this.fishes);
    const p = this.params;
    // Две фазы: силы по одному снимку среды, затем перемещение всех рыб.
    const accelerations = this.fishes.map(fish => {
      fish.forces = { ...this.boids(fish), avoidance: this.obstacleAvoidance(fish) };
      let total = this.boundaryForce(fish);
      for (const rule of ['cohesion', 'alignment', 'separation', 'avoidance']) total = add(total, scale(fish.forces[rule], p[rule]));
      return limit(total, p.maxAcceleration);
    });
    this.fishes.forEach((fish, i) => {
      fish.velocity = limit(add(fish.velocity, scale(accelerations[i], dt)), p.maxSpeed);
      if (length(fish.velocity) < p.minSpeed) {
        const heading = length(fish.velocity) > 1e-6 ? normalize(fish.velocity) : vec(Math.cos(fish.phase), Math.sin(fish.phase));
        fish.velocity = scale(heading, p.minSpeed);
      }
      moveSafely(fish, dt, this.obstacles, this.world);
      if (this.tick % Math.round(SIMULATION_HZ / 15) === 0) {
        fish.trail.push({ ...fish.position });
        if (fish.trail.length > 24) fish.trail.shift();
      }
    });
    this.time += dt; this.tick++;
  }
  stats() {
    return {
      count: this.fishes.length, obstacles: this.obstacles.length,
      speed: this.fishes.reduce((sum, f) => sum + length(f.velocity), 0) / Math.max(1, this.fishes.length),
      overlaps: this.fishes.filter(f => overlapsObstacle(f, this.obstacles)).length,
    };
  }
}
