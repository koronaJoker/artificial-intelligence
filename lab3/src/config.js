export const WORLD = { width: 1100, height: 700 };
export const SIMULATION_HZ = 500;
export const FIXED_STEP = 1 / SIMULATION_HZ;
export const DEFAULTS = {
  fishCount: 120, neighborRadius: 80, separationRadius: 28,
  cohesion: 0.8, alignment: 1, separation: 1.5, avoidance: 2.5,
  obstacleCount: 7, obstacleSize: 36, obstacleDetection: 110,
  minSpeed: 32, maxSpeed: 100, maxForce: 90, maxAcceleration: 260,
};
export const PRESETS = {
  reef: { obstacleCount: 7, obstacleSize: 36 },
  passage: { obstacleCount: 10, obstacleSize: 43 },
  dense: { obstacleCount: 20, obstacleSize: 42 },
  open: { obstacleCount: 0, obstacleSize: 36 },
};
