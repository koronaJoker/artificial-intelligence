// Входные объекты не модифицируются.
export const vec = (x = 0, y = 0) => ({ x, y });
export const add = (a, b) => vec(a.x + b.x, a.y + b.y);
export const sub = (a, b) => vec(a.x - b.x, a.y - b.y);
export const scale = (a, n) => vec(a.x * n, a.y * n);
export const dot = (a, b) => a.x * b.x + a.y * b.y;
export const length = a => Math.hypot(a.x, a.y);
export const distance = (a, b) => length(sub(a, b));
export const normalize = a => length(a) > 1e-9 ? scale(a, 1 / length(a)) : vec();
export const limit = (a, max) => length(a) > max ? scale(normalize(a), max) : a;
export function steer(direction, velocity, maxSpeed, maxForce) {
  if (length(direction) < 1e-9) return vec();
  return limit(sub(scale(normalize(direction), maxSpeed), velocity), maxForce);
}
