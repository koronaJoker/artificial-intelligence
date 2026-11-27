import { add, sub, scale, dot, length, normalize, distance } from './Vector.js';

// Непрерывное пересечение отрезка движения с окружностью,
// расширенной на радиус рыбы. Предотвращает проскок через камень.
export function firstHit(position, movement, obstacle, fishRadius) {
  const radius = obstacle.radius + fishRadius + 0.5;
  const offset = sub(position, obstacle);
  const a = dot(movement, movement);
  if (a < 1e-12) return null;
  const b = 2 * dot(offset, movement);
  const c = dot(offset, offset) - radius * radius;
  if (c < -1e-7) return 0;
  const discriminant = b * b - 4 * a * c;
  if (discriminant < 0) return null;
  const t = (-b - Math.sqrt(discriminant)) / (2 * a);
  return t >= -1e-9 && t <= 1 ? Math.max(0, t) : null;
}
export function moveSafely(fish, dt, obstacles, world) {
  let position = { ...fish.position }, movement = scale(fish.velocity, dt);
  // После контакта скользим по касательной. Если лимит контактов
  // исчерпан, остаток движения отбрасывается безопасно.
  for (let iteration = 0; iteration < 6 && length(movement) > 1e-7; iteration++) {
    let earliest = 2, target = null;
    for (const obstacle of obstacles) {
      const t = firstHit(position, movement, obstacle, fish.radius);
      if (t !== null && t < earliest) { earliest = t; target = obstacle; }
    }
    if (!target) { position = add(position, movement); break; }
    position = add(position, scale(movement, Math.max(0, earliest - 1e-5)));
    let normal = normalize(sub(position, target));
    if (length(normal) < 1e-9) normal = { x: 1, y: 0 };
    const inward = dot(fish.velocity, normal);
    if (inward < 0) fish.velocity = sub(fish.velocity, scale(normal, inward));
    dt *= 1 - earliest;
    movement = scale(fish.velocity, dt);
  }
  const r = fish.radius + 1;
  if (position.x < r || position.x > world.width - r) fish.velocity.x *= -1;
  if (position.y < r || position.y > world.height - r) fish.velocity.y *= -1;
  position.x = Math.max(r, Math.min(world.width - r, position.x));
  position.y = Math.max(r, Math.min(world.height - r, position.y));
  fish.position = position;
}
export function overlapsObstacle(fish, obstacles) {
  return obstacles.some(o => distance(fish.position, o) < o.radius + fish.radius - 1e-6);
}
