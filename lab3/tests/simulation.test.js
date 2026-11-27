import test from 'node:test';
import assert from 'node:assert/strict';
import { Simulation } from '../src/Simulation.js';
import { Fish } from '../src/Fish.js';
import { vec, distance, length } from '../src/Vector.js';
import { moveSafely } from '../src/collision.js';
import { SIMULATION_HZ } from '../src/config.js';

function seeded(seed = 1234) {
  return () => { seed = (Math.imul(1664525, seed) + 1013904223) >>> 0; return seed / 4294967296; };
}
function assertSafe(sim) {
  assert.equal(sim.stats().overlaps, 0, 'Рыбы пересекли препятствия');
  for (const f of sim.fishes) {
    assert.ok(Number.isFinite(f.position.x) && Number.isFinite(f.position.y));
    assert.ok(Number.isFinite(f.velocity.x) && Number.isFinite(f.velocity.y));
    assert.ok(length(f.velocity) <= sim.params.maxSpeed + 1e-7);
    assert.ok(f.position.x >= f.radius && f.position.x <= sim.world.width - f.radius);
    assert.ok(f.position.y >= f.radius && f.position.y <= sim.world.height - f.radius);
  }
}

test('Три правила Boids реагируют на соседа, но игнорируют далёкую рыбу', () => {
  const sim = new Simulation({ random: seeded(), params: { fishCount: 0, obstacleCount: 0 } });
  const fish = new Fish(0, vec(300, 300), vec(0, 0));
  const neighbor = new Fish(1, vec(320, 300), vec(0, 70));
  sim.fishes = [fish, neighbor, new Fish(2, vec(900, 600), vec(-100, 0))];
  sim.grid.rebuild(sim.fishes);
  const forces = sim.boids(fish);
  assert.ok(forces.cohesion.x > 0);
  assert.equal(forces.cohesion.y, 0);
  assert.equal(forces.alignment.x, 0);
  assert.ok(forces.alignment.y > 0);
  assert.ok(forces.separation.x < 0);
});

test('Прогнозирование препятствий даёт боковой вектор до контакта', () => {
  const sim = new Simulation({ random: seeded(), params: { fishCount: 0, obstacleCount: 0 } });
  const fish = new Fish(0, vec(300, 300), vec(100, 0));
  sim.obstacles = [{ x: 390, y: 300, radius: 25 }];
  const force = sim.obstacleAvoidance(fish);
  assert.ok(length(force) > 0);
  assert.ok(Math.abs(force.y) > 0);
  assert.ok(force.x < 0);
  fish.position = vec(100, 100);
  assert.equal(length(sim.obstacleAvoidance(fish)), 0);
});

test('Непрерывная проверка не даёт проскочить через камень за большой шаг', () => {
  const fish = new Fish(0, vec(100, 350), vec(1000, 0));
  const obstacle = { x: 300, y: 350, radius: 40 };
  moveSafely(fish, 1, [obstacle], { width: 1100, height: 700 });
  assert.ok(fish.position.x < obstacle.x);
  assert.ok(distance(fish.position, obstacle) >= obstacle.radius + fish.radius);
});

test('500 шагов соответствуют секунде симуляции, включая разбиение большого dt', () => {
  const sim = new Simulation({ params: { fishCount: 0, obstacleCount: 0 } });
  for (let step = 0; step < 500; step++) sim.step();
  assert.equal(sim.tick, 500);
  assert.ok(Math.abs(sim.time - 1) < 1e-9);
  sim.reset();
  sim.step(1);
  assert.equal(sim.tick, 500);
  assert.ok(Math.abs(sim.time - 1) < 1e-9);
});

for (const preset of ['reef', 'passage', 'dense', 'open']) {
  test(`Сценарий ${preset}: 15 секунд без пересечений и выхода за границы`, () => {
    const sim = new Simulation({ random: seeded(), params: { fishCount: 100 } });
    sim.applyPreset(preset);
    assertSafe(sim);
    for (let frame = 0; frame < 15 * SIMULATION_HZ; frame++) { sim.step(); assertSafe(sim); }
  });
}

test('300 рыб, 24 крупных камня, большой радиус соседей и нулевой вес избегания', () => {
  const sim = new Simulation({ random: seeded(44), params: {
    fishCount: 300, obstacleCount: 24, obstacleSize: 50, avoidance: 0, neighborRadius: 180,
    cohesion: 3, alignment: 3, separation: 0,
  } });
  assert.equal(sim.obstacles.length, 24);
  for (let frame = 0; frame < 10 * SIMULATION_HZ; frame++) { sim.step(); assertSafe(sim); }
});

test('Добавление камня прямо на рыбу безопасно переносит её', () => {
  const sim = new Simulation({ random: seeded(), params: { fishCount: 10, obstacleCount: 0 } });
  sim.fishes[0].position = vec(550, 350);
  sim.addObstacle(vec(550, 350));
  assert.equal(sim.obstacles.length, 1);
  assertSafe(sim);
  assert.ok(sim.addObstacle(vec(550, 350)).includes('Выберите'));
  assert.equal(sim.obstacles.length, 1);
  sim.removeObstacle(vec(550, 350));
  assert.equal(sim.obstacles.length, 0);
});

test('Новая геометрия, смена количества рыб, сброс и длинный dt сохраняют инварианты', () => {
  const sim = new Simulation({ random: seeded() });
  sim.params.obstacleSize = 65; sim.params.obstacleCount = 24; sim.generateObstacles();
  sim.setFishCount(300); assertSafe(sim);
  sim.step(0.5); assertSafe(sim);
  sim.setFishCount(10); assert.equal(sim.fishes.length, 10);
  sim.reset(); assertSafe(sim); assert.equal(sim.time, 0);
});

test('Совпадение позиций рыб не порождает NaN', () => {
  const sim = new Simulation({ random: seeded(), params: { fishCount: 2, obstacleCount: 0 } });
  sim.fishes.forEach(f => { f.position = vec(400, 300); f.velocity = vec(); });
  sim.step(); assertSafe(sim);
  assert.ok(distance(sim.fishes[0].position, sim.fishes[1].position) > 0);
});
