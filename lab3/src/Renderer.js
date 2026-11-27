import { add, scale, normalize, length } from './Vector.js';

export class Renderer {
  constructor(canvas, simulation) {
    this.canvas = canvas;
    this.ctx = canvas.getContext('2d');
    this.simulation = simulation;
    this.showTrails = true;
    this.showDebug = false;
    this.pointer = null;
    this.resizeObserver = new ResizeObserver(() => this.resize());
    this.resizeObserver.observe(canvas);
    this.resize();
  }
  resize() {
    const rect = this.canvas.getBoundingClientRect();
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    this.canvas.width = Math.round(rect.width * dpr);
    this.canvas.height = Math.round(rect.height * dpr);
  }
  toWorld(event) {
    const rect = this.canvas.getBoundingClientRect();
    const world = this.simulation.world;
    return { x: (event.clientX - rect.left) / rect.width * world.width, y: (event.clientY - rect.top) / rect.height * world.height };
  }
  draw() {
    const ctx = this.ctx, sim = this.simulation, { width, height } = sim.world;
    const time = sim.time;
    ctx.setTransform(this.canvas.width / width, 0, 0, this.canvas.height / height, 0, 0);
    const gradient = ctx.createLinearGradient(0, 0, width, height);
    gradient.addColorStop(0, '#123b40'); gradient.addColorStop(0.6, '#103039'); gradient.addColorStop(1, '#0b242e');
    ctx.fillStyle = gradient; ctx.fillRect(0, 0, width, height);
    this.drawEnvironment(time);
    if (this.showTrails) this.drawTrails();
    for (const obstacle of sim.obstacles) this.drawObstacle(obstacle);
    for (const fish of sim.fishes) this.drawFish(fish, time);
    if (this.showDebug && sim.fishes.length) this.drawDebug(sim.fishes[0]);
    if (this.pointer) {
      ctx.beginPath(); ctx.arc(this.pointer.x, this.pointer.y, sim.params.obstacleSize, 0, Math.PI * 2);
      const allowed = sim.canPlace({ ...this.pointer, radius: sim.params.obstacleSize }) && sim.obstacles.length < 24;
      ctx.strokeStyle = allowed ? '#c0dfb978' : '#eca98988'; ctx.lineWidth = 1;
      ctx.setLineDash([5, 5]); ctx.stroke(); ctx.setLineDash([]);
    }
  }
  drawEnvironment(time) {
    const ctx = this.ctx, { width, height } = this.simulation.world;
    ctx.strokeStyle = '#72b6a609'; ctx.lineWidth = 1;
    for (let x = 0; x < width; x += 55) { ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x, height); ctx.stroke(); }
    for (let y = 0; y < height; y += 55) { ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(width, y); ctx.stroke(); }
    for (let i = 0; i < 60; i++) {
      const x = (i * 137.37 + Math.sin(time * 0.15 + i) * 9) % width;
      const y = (i * 89.71 - time * (1 + i % 3) + height * 1000) % height;
      ctx.fillStyle = i % 3 ? '#79bdbb30' : '#b8dcc044';
      ctx.beginPath(); ctx.arc(x, y, i % 3 ? 0.9 : 1.6, 0, Math.PI * 2); ctx.fill();
    }
    // Мягкие подводные световые полосы.
    ctx.fillStyle = '#80c7ae04';
    for (let i = 0; i < 4; i++) {
      ctx.beginPath(); ctx.moveTo(100 + i * 250, 0); ctx.lineTo(180 + i * 250, 0);
      ctx.lineTo(420 + i * 250, height); ctx.lineTo(220 + i * 250, height); ctx.fill();
    }
  }
  drawTrails() {
    const ctx = this.ctx;
    ctx.lineWidth = 0.9; ctx.strokeStyle = '#93d5b825';
    for (const fish of this.simulation.fishes) {
      if (fish.trail.length < 2) continue;
      ctx.beginPath(); ctx.moveTo(fish.trail[0].x, fish.trail[0].y);
      for (const point of fish.trail) ctx.lineTo(point.x, point.y);
      ctx.lineTo(fish.position.x, fish.position.y); ctx.stroke();
    }
  }
  drawObstacle(o) {
    const ctx = this.ctx;
    ctx.save(); ctx.translate(o.x, o.y);
    const glow = ctx.createRadialGradient(0, 0, o.radius * 0.7, 0, 0, o.radius * 1.8);
    glow.addColorStop(0, '#7da36b12'); glow.addColorStop(1, '#7da36b00');
    ctx.fillStyle = glow; ctx.beginPath(); ctx.arc(0, 0, o.radius * 1.8, 0, Math.PI * 2); ctx.fill();
    const fill = ctx.createLinearGradient(-o.radius, -o.radius, o.radius, o.radius);
    fill.addColorStop(0, '#6d8972'); fill.addColorStop(0.5, '#466458'); fill.addColorStop(1, '#294940');
    // Неровный контур целиком внутри физической окружности камня.
    ctx.beginPath();
    for (let i = 0; i <= 30; i++) {
      const angle = i / 30 * Math.PI * 2;
      const r = o.radius * (0.88 + 0.07 * Math.sin(i * 2.6 + o.seed));
      const x = Math.cos(angle) * r, y = Math.sin(angle) * r;
      if (!i) ctx.moveTo(x, y); else ctx.lineTo(x, y);
    }
    ctx.closePath(); ctx.fillStyle = fill; ctx.fill();
    ctx.strokeStyle = '#8ba18180'; ctx.lineWidth = 1.3; ctx.stroke();
    ctx.save(); ctx.clip();
    ctx.strokeStyle = '#acc1a22b'; ctx.lineWidth = 1;
    for (let i = 0; i < 4; i++) {
      ctx.beginPath(); ctx.ellipse(-o.radius * .16, -o.radius * .15, o.radius * (.3 + i * .15), o.radius * (.2 + i * .14), -.6, 0, Math.PI * 2); ctx.stroke();
    }
    for (let i = 0; i < 9; i++) {
      const a = o.seed + i * 2.4, r = o.radius * (0.2 + (i % 4) * 0.16);
      ctx.fillStyle = '#a2b18740'; ctx.beginPath(); ctx.arc(Math.cos(a) * r, Math.sin(a) * r, 1.5 + i % 3, 0, Math.PI * 2); ctx.fill();
    }
    ctx.restore();
    if (this.showDebug) { ctx.strokeStyle = '#f0b97888'; ctx.setLineDash([3, 4]); ctx.beginPath(); ctx.arc(0, 0, o.radius, 0, Math.PI * 2); ctx.stroke(); }
    ctx.restore();
  }
  drawFish(fish, time) {
    const ctx = this.ctx;
    ctx.save(); ctx.translate(fish.position.x, fish.position.y);
    ctx.rotate(Math.atan2(fish.velocity.y, fish.velocity.x));
    const tail = Math.sin(time * 9 + fish.phase) * 1.1;
    ctx.fillStyle = fish.tone > .8 ? '#d5d9a4' : fish.tone > .4 ? '#98d4bb' : '#66b5ac';
    ctx.beginPath(); ctx.moveTo(-4, 0); ctx.lineTo(-9, -3 + tail); ctx.lineTo(-8, 3 + tail); ctx.closePath(); ctx.fill();
    ctx.beginPath(); ctx.moveTo(8, 0); ctx.quadraticCurveTo(0, -4.8, -5, 0); ctx.quadraticCurveTo(0, 4.8, 8, 0); ctx.fill();
    ctx.fillStyle = '#d1edce70'; ctx.beginPath(); ctx.moveTo(0, 0); ctx.lineTo(-3, -4.5); ctx.lineTo(3, -1); ctx.fill();
    ctx.fillStyle = '#193e3b'; ctx.beginPath(); ctx.arc(5, -0.5, .8, 0, Math.PI * 2); ctx.fill(); ctx.restore();
  }
  drawDebug(fish) {
    const ctx = this.ctx, p = this.simulation.params;
    ctx.save(); ctx.translate(fish.position.x, fish.position.y);
    ctx.setLineDash([4, 5]); ctx.lineWidth = 1;
    ctx.strokeStyle = '#b4d8be60'; ctx.beginPath(); ctx.arc(0, 0, p.neighborRadius, 0, Math.PI * 2); ctx.stroke();
    ctx.strokeStyle = '#e0b38d88'; ctx.beginPath(); ctx.arc(0, 0, p.separationRadius, 0, Math.PI * 2); ctx.stroke();
    ctx.strokeStyle = '#f2b65a50'; ctx.beginPath(); ctx.arc(0, 0, p.obstacleDetection + length(fish.velocity) * .35, 0, Math.PI * 2); ctx.stroke();
    ctx.setLineDash([]);
    const colors = { cohesion: '#9fdeb0', alignment: '#91cdee', separation: '#eec295', avoidance: '#ed9287' };
    for (const [rule, force] of Object.entries(fish.forces)) {
      const end = scale(force, 0.6), normal = normalize(end), side = { x: -normal.y, y: normal.x };
      ctx.strokeStyle = colors[rule]; ctx.lineWidth = 2; ctx.beginPath(); ctx.moveTo(0, 0); ctx.lineTo(end.x, end.y);
      const back = add(end, scale(normal, -6));
      ctx.moveTo(end.x, end.y); ctx.lineTo(back.x + side.x * 3, back.y + side.y * 3);
      ctx.moveTo(end.x, end.y); ctx.lineTo(back.x - side.x * 3, back.y - side.y * 3); ctx.stroke();
    }
    ctx.restore();
    ctx.fillStyle = '#d3dfcd'; ctx.font = '12px Arial';
    ctx.fillText('Рыба № 0: центр · направление · дистанция · обход', 25, this.simulation.world.height - 55);
  }
}
