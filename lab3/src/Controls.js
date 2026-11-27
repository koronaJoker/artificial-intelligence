export class Controls {
  constructor(simulation, renderer) {
    this.simulation = simulation; this.renderer = renderer; this.paused = false;
    this.ranges = [...document.querySelectorAll('input[type="range"]')];
    for (const input of this.ranges) {
      input.addEventListener('input', () => {
        const value = Number(input.value), key = input.id;
        if (key === 'fishCount') simulation.setFishCount(value);
        else simulation.params[key] = value;
        if (key === 'obstacleCount' || key === 'obstacleSize') {
          simulation.generateObstacles();
          this.notice('Среда обновлена. Рыбы внутри новых камней перенесены в свободную воду.');
        } else this.notice('Изменения применяются сразу.');
        this.sync();
      });
    }
    document.querySelector('#scenario').addEventListener('change', event => {
      simulation.applyPreset(event.target.value); this.sync(); this.notice('Сценарий загружен. Начинается новый эксперимент.');
    });
    document.querySelector('#pause').addEventListener('click', () => this.togglePause());
    document.querySelector('#step').addEventListener('click', () => { if (this.paused) simulation.step(); this.updateStats(); });
    document.querySelector('#reset').addEventListener('click', () => { simulation.reset(); this.updateStats(); this.notice('Рыбы созданы заново. Параметры эксперимента сохранены.'); });
    document.querySelector('#shuffle').addEventListener('click', () => { simulation.generateObstacles(); simulation.reset(); this.sync(); this.notice('Создана новая расстановка камней и рыб.'); });
    document.querySelector('#trails').addEventListener('change', event => { renderer.showTrails = event.target.checked; });
    document.querySelector('#debug').addEventListener('change', event => { renderer.showDebug = event.target.checked; });
    renderer.canvas.addEventListener('pointermove', event => { renderer.pointer = renderer.toWorld(event); });
    renderer.canvas.addEventListener('pointerleave', () => { renderer.pointer = null; });
    renderer.canvas.addEventListener('click', event => {
      const point = renderer.toWorld(event);
      this.notice(event.shiftKey ? simulation.removeObstacle(point) : simulation.addObstacle(point));
      this.sync();
    });
    window.addEventListener('keydown', event => {
      if (event.code !== 'Space' || event.repeat || event.target.closest('input,select,button,a')) return;
      event.preventDefault(); this.togglePause();
    });
    this.sync();
  }
  notice(text) { document.querySelector('#notice').textContent = text; }
  togglePause() {
    this.paused = !this.paused;
    const button = document.querySelector('#pause');
    button.textContent = this.paused ? '▷' : 'Ⅱ';
    button.setAttribute('aria-label', this.paused ? 'Продолжить симуляцию' : 'Приостановить симуляцию');
    button.title = this.paused ? 'Продолжить (Пробел)' : 'Пауза (Пробел)';
    document.querySelector('#step').disabled = !this.paused;
    document.querySelector('#status-text').textContent = this.paused ? 'Симуляция на паузе' : 'Симуляция запущена';
    document.querySelector('#status-dot').style.background = this.paused ? '#d1a45c' : '#5aaa80';
  }
  sync() {
    const weights = ['cohesion', 'alignment', 'separation', 'avoidance'];
    for (const input of this.ranges) {
      const value = this.simulation.params[input.id];
      input.value = value;
      const suffix = ['neighborRadius', 'obstacleDetection', 'obstacleSize'].includes(input.id) ? ' px' : '';
      document.querySelector(`#${input.id}-value`).textContent = (weights.includes(input.id) ? value.toFixed(1) : value) + suffix;
      input.style.setProperty('--progress', `${(value - Number(input.min)) / (Number(input.max) - Number(input.min)) * 100}%`);
    }
    this.updateStats();
  }
  updateStats() {
    const stats = this.simulation.stats();
    for (const [id, value] of Object.entries({ 'stat-fish': stats.count, 'stat-obstacles': stats.obstacles, 'stat-speed': stats.speed.toFixed(0), 'stat-overlaps': stats.overlaps })) {
      document.getElementById(id).firstChild.textContent = `${value} `;
    }
  }
}
