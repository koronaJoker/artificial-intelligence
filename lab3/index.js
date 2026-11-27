import { Simulation } from './src/Simulation.js';
import { Renderer } from './src/Renderer.js';
import { Controls } from './src/Controls.js';
import { FIXED_STEP } from './src/config.js';

const simulation = new Simulation();
const renderer = new Renderer(document.querySelector('#myCanvas'), simulation);
const controls = new Controls(simulation, renderer);
let previousTime = 0, accumulator = 0, lastStats = 0;
const fixedStep = FIXED_STEP;
function frame(time) {
  const elapsed = previousTime ? Math.min((time - previousTime) / 1000, 0.1) : 0;
  previousTime = time;
  if (!controls.paused) {
    accumulator += elapsed;
    while (accumulator >= fixedStep) {
      simulation.step(fixedStep);
      accumulator -= fixedStep;
    }
  } else accumulator = 0;
  renderer.draw(time / 1000);
  if (time - lastStats > 300) { controls.updateStats(); lastStats = time; }
  requestAnimationFrame(frame);
}
requestAnimationFrame(frame);
