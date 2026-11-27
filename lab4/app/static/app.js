/*
 * Клиент нечёткой модели.
 * Вся нечёткая арифметика выполняется на сервере (/api/evaluate),
 * клиент только отображает результат и рисует функции принадлежности.
 */

const KEYS = ['load', 'delay', 'errors'];
const COLORS = ['#34d399', '#fbbf24', '#f87171'];
const DEFAULTS = { load: 40, delay: 45, errors: 1.2 };
const STEPS = { load: 1, delay: 1, errors: 0.1 };

const STATE_CLASS = {
  'нормальное': 'normal',
  'перегруженное': 'overloaded',
  'критическое': 'critical',
};

let model = null;
let last = null;
let timer = null;
let surfaceData = null;
let surfaceErrors = null;
let surfaceToken = 0;
let lastScenario = null;
let scenarioBusy = false;

const $ = (id) => document.getElementById(id);
const num = (v) => Number(v).toFixed(2).replace(/\.?0+$/, '');

/* ------------------------------- запуск ------------------------------- */

async function init() {
  const res = await fetch('/api/model');
  model = await res.json();
  buildControls();
  buildCharts();
  $('run-scenario').addEventListener('click', runScenario);
  await calculate();
  redrawCharts();
}

async function calculate() {
  if (!model) return;
  const payload = readInputs();
  if (!payload) return;

  try {
    const res = await fetch('/api/evaluate', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    });
    const data = await res.json();
    if (!res.ok) {
      showError(data.detail || 'Не удалось выполнить расчёт.');
      return;
    }
    render(data);
  } catch (err) {
    showError('Сервер недоступен. Проверьте, что приложение запущено.');
  }
}

/* ----------------------------- управление ----------------------------- */

function buildControls() {
  const wrap = $('controls');
  wrap.innerHTML = '';

  KEYS.forEach((key) => {
    const v = model.variables[key];
    const block = document.createElement('div');
    block.className = 'ctrl';
    block.innerHTML = `
      <div class="ctrl-head">
        <label for="num-${key}">${v.label}</label>
        <div class="num-wrap" id="wrap-${key}">
          <input type="number" id="num-${key}" min="${v.min}" max="${v.max}"
                 step="${STEPS[key]}" value="${DEFAULTS[key]}">
          <span class="unit">${v.unit}</span>
        </div>
      </div>
      <input type="range" id="rg-${key}" min="${v.min}" max="${v.max}"
             step="${STEPS[key]}" value="${DEFAULTS[key]}">
      <div class="scale"><span>${v.min}</span><span>${v.max}</span></div>
      <div class="chips" id="chips-${key}"></div>
    `;
    wrap.appendChild(block);
  });

  KEYS.forEach((key) => {
    const range = $('rg-' + key);
    const input = $('num-' + key);
    syncFill(range);

    range.addEventListener('input', () => {
      input.value = range.value;
      syncFill(range);
      markInvalid(key, false);
      showError('');
      scheduleCalculate();
    });

    input.addEventListener('input', () => {
      const value = Number(input.value);
      if (input.value === '' || Number.isNaN(value)) {
        markInvalid(key, true);
        return;
      }
      if (value >= model.variables[key].min && value <= model.variables[key].max) {
        range.value = value;
        syncFill(range);
        markInvalid(key, false);
        showError('');
        scheduleCalculate();
      }
    });
  });

  $('calc').addEventListener('click', () => {
    clearTimeout(timer);
    calculate();
  });

  $('reset').addEventListener('click', () => {
    KEYS.forEach((key) => {
      $('rg-' + key).value = DEFAULTS[key];
      $('num-' + key).value = DEFAULTS[key];
      syncFill($('rg-' + key));
      markInvalid(key, false);
    });
    showError('');
    clearTimeout(timer);
    calculate();
  });
}

function syncFill(range) {
  const min = Number(range.min);
  const max = Number(range.max);
  const pct = ((Number(range.value) - min) / (max - min)) * 100;
  range.style.setProperty('--fill', pct + '%');
}

function scheduleCalculate() {
  clearTimeout(timer);
  timer = setTimeout(calculate, 220);
}

function readInputs() {
  const values = {};
  for (const key of KEYS) {
    const v = model.variables[key];
    const input = $('num-' + key);
    const raw = input.value.trim().replace(',', '.');
    const value = Number(raw);

    if (raw === '' || !Number.isFinite(value)) {
      markInvalid(key, true);
      showError(`${v.label}: введите число.`);
      return null;
    }
    if (value < v.min || value > v.max) {
      markInvalid(key, true);
      showError(`${v.label}: допустимый диапазон ${v.min}–${v.max} ${v.unit}.`);
      return null;
    }
    markInvalid(key, false);
    values[key] = value;
  }
  showError('');
  return values;
}

function markInvalid(key, invalid) {
  const wrap = $('wrap-' + key);
  if (wrap) wrap.classList.toggle('invalid', invalid);
}

function showError(message) {
  const box = $('form-error');
  if (!message) {
    box.hidden = true;
    box.textContent = '';
    return;
  }
  box.hidden = false;
  box.textContent = message;
}

/* ------------------------------ отрисовка ----------------------------- */

function render(data) {
  last = data;
  const cls = STATE_CLASS[data.label] || '';

  const label = $('state-label');
  label.textContent = data.label;
  label.className = 'state-label ' + cls;

  $('state-value').textContent = data.centroid.toFixed(1);

  const fired = data.rules.filter((r) => r.fired).length;
  const chip = $('state-chip');
  chip.className = 'chip';
  chip.textContent = `сработало правил: ${fired} из ${data.rules.length}`;

  const bar = $('state-bar');
  bar.className = 'bar-fill ' + cls;
  bar.style.width = Math.max(2, Math.min(100, data.centroid)) + '%';

  $('interpretation').textContent = data.interpretation;

  $('recommendations').innerHTML = data.recommendations
    .map((text) => `<li>${text}</li>`)
    .join('');

  KEYS.forEach((key) => {
    const rows = data.fuzzification[key];
    $('chips-' + key).innerHTML = rows
      .map(
        (row, i) => `
        <span class="term-chip">
          <span class="dot" style="background:${COLORS[i]}"></span>
          ${row.term} <b>${row.mu.toFixed(2)}</b>
        </span>`
      )
      .join('');
  });

  renderFuzz(data);
  renderRules(data);
  redrawCharts();
  syncSurface(data.inputs.errors);
}

function renderFuzz(data) {
  const html = KEYS.map((key) => {
    const v = model.variables[key];
    const rows = data.fuzzification[key]
      .map(
        (row, i) => `
        <tr>
          <td><span class="dot" style="background:${COLORS[i]}"></span> ${row.term}</td>
          <td class="num">${row.mu.toFixed(2)}</td>
          <td class="bar-cell">
            <div class="mini-bar"><i style="width:${row.mu * 100}%;background:${COLORS[i]}"></i></div>
          </td>
        </tr>`
      )
      .join('');
    return `
      <div class="fuzz-block">
        <div class="fuzz-head">${v.label} = <b>${num(data.inputs[key])} ${v.unit}</b></div>
        <table class="tbl">${rows}</table>
      </div>`;
  }).join('');
  $('fuzz-table').innerHTML = html;
}

function renderRules(data) {
  const rows = [...data.rules]
    .sort((a, b) => b.strength - a.strength || a.id - b.id)
    .map(
      (rule) => `
      <div class="rule-row ${rule.fired ? 'on' : 'off'}">
        <div class="rule-id">${rule.id}</div>
        <div class="rule-text" title="${rule.text}">${rule.text}</div>
        <div class="rule-strength">
          <div class="mini-bar"><i style="width:${rule.strength * 100}%;background:var(--accent)"></i></div>
          <span>${rule.strength.toFixed(2)}</span>
        </div>
        <div class="rule-tag">${rule.fired ? 'да' : '—'}</div>
      </div>`
    )
    .join('');

  const agg = model.output.terms
    .map(
      (term, i) => `
      <div class="agg-item">
        <div class="name"><span class="dot" style="background:${COLORS[i]}"></span> ${term.name}</div>
        <div class="val">${data.aggregated[term.name].toFixed(2)}</div>
      </div>`
    )
    .join('');

  $('rules-table').innerHTML = `<div class="rules-list">${rows}</div>`;
  $('aggregation').innerHTML = `
    <h3>Агрегация по выходным термам</h3>
    <div class="agg-grid">${agg}</div>
    <div class="centroid">
      Дефаззификация центроидом: <b>${data.centroid.toFixed(1)}</b> —
      центр тяжести агрегированной функции принадлежности.
    </div>`;
}

/* -------------------------------- графики ------------------------------ */

function buildCharts() {
  const wrap = $('charts');
  wrap.innerHTML = '';
  [...KEYS, 'state'].forEach((key) => {
    const v = key === 'state' ? model.output : model.variables[key];
    const legend = v.terms
      .map(
        (t, i) => `<span><i style="background:${COLORS[i]}"></i>${t.name}</span>`
      )
      .join('');
    const div = document.createElement('div');
    div.className = 'chart';
    div.innerHTML = `
      <div class="chart-head">
        <span>${v.label}</span>
        <div class="legend">${legend}</div>
      </div>
      <canvas id="cv-${key}"></canvas>`;
    wrap.appendChild(div);
  });

  window.addEventListener('resize', () => {
    clearTimeout(window.__resizeTimer);
    window.__resizeTimer = setTimeout(redrawCharts, 120);
  });
}

function redrawCharts() {
  if (!model) return;
  KEYS.forEach((key) => drawInputChart(key));
  drawStateChart('state');
  drawSurface();
  if (lastScenario) drawHistogram(lastScenario.histogram);
}

function chartContext(canvas, height) {
  const dpr = window.devicePixelRatio || 1;
  const width = canvas.clientWidth || 320;
  canvas.width = Math.max(1, Math.round(width * dpr));
  canvas.height = Math.round(height * dpr);
  const ctx = canvas.getContext('2d');
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  ctx.clearRect(0, 0, width, height);
  return { ctx, width, height };
}

function makeScales(variable, pad, width, height) {
  const W = width - pad.l - pad.r;
  const H = height - pad.t - pad.b;
  return {
    W,
    H,
    X: (x) => pad.l + ((x - variable.min) / (variable.max - variable.min)) * W,
    Y: (y) => pad.t + (1 - y) * H,
  };
}

function drawGrid(ctx, variable, pad, width, height, X, Y) {
  ctx.strokeStyle = '#1b2942';
  ctx.fillStyle = '#8ba0c2';
  ctx.font = '11px "Segoe UI", system-ui, sans-serif';
  ctx.lineWidth = 1;

  [0, 0.5, 1].forEach((y) => {
    ctx.beginPath();
    ctx.setLineDash([3, 4]);
    ctx.moveTo(pad.l, Y(y));
    ctx.lineTo(width - pad.r, Y(y));
    ctx.stroke();
    ctx.setLineDash([]);
    ctx.textAlign = 'right';
    ctx.fillText(String(y), pad.l - 8, Y(y) + 4);
  });

  ctx.textAlign = 'center';
  ctx.fillText(num(variable.min), pad.l, height - 6);
  ctx.fillText(num(variable.max), width - pad.r, height - 6);
}

function strokeTerm(ctx, term, X, Y) {
  ctx.beginPath();
  term.vertices.forEach((p, i) => {
    if (i === 0) ctx.moveTo(X(p[0]), Y(p[1]));
    else ctx.lineTo(X(p[0]), Y(p[1]));
  });
  ctx.stroke();
}

function fillTermBase(ctx, term, X, Y, color) {
  ctx.beginPath();
  ctx.moveTo(X(term.points[0]), Y(0));
  term.vertices.forEach((p) => ctx.lineTo(X(p[0]), Y(p[1])));
  ctx.lineTo(X(term.points[3]), Y(0));
  ctx.closePath();
  ctx.fillStyle = color + '12';
  ctx.fill();
}

function drawMarker(ctx, x, label, color, pad, Y) {
  ctx.save();
  ctx.setLineDash([5, 4]);
  ctx.strokeStyle = color;
  ctx.lineWidth = 1.4;
  ctx.beginPath();
  ctx.moveTo(x, pad.t);
  ctx.lineTo(x, Y(0));
  ctx.stroke();
  ctx.restore();

  ctx.fillStyle = color;
  ctx.font = '600 11px "Segoe UI", system-ui, sans-serif';
  ctx.textAlign = x > pad.l + 40 ? 'right' : 'left';
  ctx.fillText(label, x + (x > pad.l + 40 ? -6 : 6), pad.t + 10);
}

function drawInputChart(key) {
  const canvas = $('cv-' + key);
  if (!canvas) return;

  const variable = model.variables[key];
  const { ctx, width, height } = chartContext(canvas, 160);
  const pad = { l: 34, r: 12, t: 12, b: 22 };
  const { X, Y } = makeScales(variable, pad, width, height);

  drawGrid(ctx, variable, pad, width, height, X, Y);

  variable.terms.forEach((term, i) => {
    fillTermBase(ctx, term, X, Y, COLORS[i]);
    ctx.strokeStyle = COLORS[i];
    ctx.lineWidth = 1.8;
    strokeTerm(ctx, term, X, Y);
  });

  if (!last) return;

  const value = last.inputs[key];
  const rows = last.fuzzification[key];

  variable.terms.forEach((term, i) => {
    const mu = rows[i].mu;
    if (mu > 0.001) {
      ctx.beginPath();
      ctx.arc(X(value), Y(mu), 3.5, 0, Math.PI * 2);
      ctx.fillStyle = COLORS[i];
      ctx.fill();
      ctx.strokeStyle = '#0b1526';
      ctx.lineWidth = 2;
      ctx.stroke();
    }
  });

  drawMarker(ctx, X(value), `${num(value)} ${variable.unit}`, '#dbe7ff', pad, Y);
}

function clippedTermPath(ctx, term, level, X, Y) {
  const [a, b, c, d] = term.points;
  const h = level;
  const left = a + h * (b - a);
  const right = d - h * (d - c);

  ctx.beginPath();
  ctx.moveTo(X(a), Y(0));
  ctx.lineTo(X(left), Y(h));
  ctx.lineTo(X(b), Y(h));
  ctx.lineTo(X(c), Y(h));
  ctx.lineTo(X(right), Y(h));
  ctx.lineTo(X(d), Y(0));
  ctx.closePath();
}

function drawStateChart(key) {
  const canvas = $('cv-' + key);
  if (!canvas) return;

  const variable = model.output;
  const { ctx, width, height } = chartContext(canvas, 160);
  const pad = { l: 34, r: 12, t: 12, b: 22 };
  const { X, Y } = makeScales(variable, pad, width, height);

  drawGrid(ctx, variable, pad, width, height, X, Y);

  variable.terms.forEach((term, i) => {
    fillTermBase(ctx, term, X, Y, COLORS[i]);

    const level = last ? last.aggregated[term.name] : 0;
    if (level > 0.001) {
      clippedTermPath(ctx, term, level, X, Y);
      ctx.fillStyle = COLORS[i] + '55';
      ctx.fill();
      ctx.strokeStyle = COLORS[i];
      ctx.lineWidth = 1.4;
      ctx.stroke();
    } else {
      ctx.strokeStyle = COLORS[i];
      ctx.globalAlpha = 0.5;
      ctx.lineWidth = 1.4;
      strokeTerm(ctx, term, X, Y);
      ctx.globalAlpha = 1;
    }
  });

  if (last) {
    const x = X(last.centroid);
    ctx.save();
    ctx.strokeStyle = '#dbe7ff';
    ctx.lineWidth = 1.8;
    ctx.beginPath();
    ctx.moveTo(x, pad.t + 4);
    ctx.lineTo(x, Y(0));
    ctx.stroke();
    ctx.restore();

    ctx.fillStyle = '#dbe7ff';
    ctx.font = '600 11px "Segoe UI", system-ui, sans-serif';
    ctx.textAlign = x > pad.l + 60 ? 'right' : 'left';
    ctx.fillText(`центроид ${last.centroid.toFixed(1)}`, x + (x > pad.l + 60 ? -6 : 6), pad.t + 10);
  }
}

/* --------------------------- доп. анализ ---------------------------- */

function syncSurface(errors) {
  if (surfaceErrors !== null && Math.abs(errors - surfaceErrors) < 0.001) {
    drawSurface();
    return;
  }
  loadSurface(errors);
}

async function loadSurface(errors) {
  const token = ++surfaceToken;
  try {
    const res = await fetch('/api/surface', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ errors, steps: 24 }),
    });
    if (!res.ok || token !== surfaceToken) return;
    surfaceData = await res.json();
    surfaceErrors = errors;
    const label = $('surface-errors');
    if (label) label.textContent = `${Number(errors).toFixed(1)} %`;

    const flat = surfaceData.z.flat();
    $('surface-min').textContent = Math.min(...flat).toFixed(1);
    $('surface-max').textContent = Math.max(...flat).toFixed(1);

    drawSurface();
  } catch (err) {
    /* поверхность не критична для основного сценария */
  }
}

function heatColor(value) {
  const t = Math.max(0, Math.min(100, value)) / 100;
  const stops = [
    [52, 211, 153],
    [251, 191, 36],
    [248, 113, 113],
  ];
  const segment = t <= 0.5 ? 0 : 1;
  const k = t <= 0.5 ? t * 2 : (t - 0.5) * 2;
  const from = stops[segment];
  const to = stops[segment + 1];
  const rgb = from.map((c, i) => Math.round(c + (to[i] - c) * k));
  return `rgb(${rgb[0]}, ${rgb[1]}, ${rgb[2]})`;
}

function drawSurface() {
  const canvas = $('cv-surface');
  if (!canvas || !surfaceData) return;

  const dpr = window.devicePixelRatio || 1;
  const width = canvas.clientWidth || 420;
  const height = 300;
  canvas.width = Math.max(1, Math.round(width * dpr));
  canvas.height = Math.round(height * dpr);
  const ctx = canvas.getContext('2d');
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  ctx.clearRect(0, 0, width, height);

  const pad = { l: 38, r: 10, t: 10, b: 26 };
  const W = width - pad.l - pad.r;
  const H = height - pad.t - pad.b;
  const { x, y, z } = surfaceData;
  const cols = x.length;
  const rows = y.length;
  const cw = W / cols;
  const ch = H / rows;

  const flat = z.flat();
  const zMin = Math.min(...flat);
  const zMax = Math.max(...flat);
  const span = zMax - zMin || 1;

  for (let j = 0; j < rows; j++) {
    for (let i = 0; i < cols; i++) {
      const px = pad.l + i * cw;
      const py = pad.t + H - (j + 1) * ch;
      ctx.fillStyle = heatColor(((z[j][i] - zMin) / span) * 100);
      ctx.fillRect(px, py, cw + 0.6, ch + 0.6);
    }
  }

  ctx.strokeStyle = 'rgba(255, 255, 255, 0.12)';
  ctx.lineWidth = 1;
  ctx.strokeRect(pad.l, pad.t, W, H);

  ctx.fillStyle = '#8ba0c2';
  ctx.font = '11px "Segoe UI", system-ui, sans-serif';
  ctx.textAlign = 'right';
  ctx.fillText('0', pad.l - 8, pad.t + H - 2);
  ctx.fillText('200', pad.l - 8, pad.t + 10);

  ctx.textAlign = 'center';
  ctx.fillText('0', pad.l, height - 8);
  ctx.fillText('100', pad.l + W, height - 8);
  ctx.fillText('загрузка, %', pad.l + W / 2, height - 8);

  ctx.save();
  ctx.translate(12, pad.t + H / 2);
  ctx.rotate(-Math.PI / 2);
  ctx.textAlign = 'center';
  ctx.fillText('задержка, мс', 0, 0);
  ctx.restore();

  if (last) {
    const mx = pad.l + (last.inputs.load / 100) * W;
    const my = pad.t + H - (last.inputs.delay / 200) * H;
    ctx.beginPath();
    ctx.arc(mx, my, 5.5, 0, Math.PI * 2);
    ctx.fillStyle = '#ffffff';
    ctx.fill();
    ctx.lineWidth = 2.5;
    ctx.strokeStyle = '#0b1526';
    ctx.stroke();
  }
}

async function runScenario() {
  if (scenarioBusy) return;
  scenarioBusy = true;

  const button = $('run-scenario');
  button.disabled = true;
  button.textContent = 'Считаем…';

  try {
    const res = await fetch('/api/scenario', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ runs: 1000 }),
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || 'Ошибка расчёта');
    lastScenario = data;
    renderScenario(data);
  } catch (err) {
    $('scenario-body').innerHTML =
      '<p class="muted">Не удалось выполнить сценарный анализ.</p>';
  } finally {
    scenarioBusy = false;
    button.disabled = false;
    button.textContent = 'Ещё 1000 прогонов';
  }
}

function renderScenario(data) {
  const order = ['нормальное', 'перегруженное', 'критическое'];
  const rows = order
    .map((label, i) => {
      const item =
        data.distribution.find((d) => d.label === label) || { count: 0, share: 0 };
      return `
        <div class="dist-row">
          <span class="dist-label"><span class="dot" style="background:${COLORS[i]}"></span>${label}</span>
          <div class="dist-bar"><i style="width:${item.share}%;background:${COLORS[i]}"></i></div>
          <span class="dist-val">${item.count} · ${item.share.toFixed(1)} %</span>
        </div>`;
    })
    .join('');

  $('scenario-body').innerHTML = `
    <div class="scenario-dist">${rows}</div>
    <div class="stats">
      <div><span>среднее</span><b>${data.mean.toFixed(1)}</b></div>
      <div><span>медиана</span><b>${Number(data.median).toFixed(1)}</b></div>
      <div><span>минимум</span><b>${data.min.toFixed(1)}</b></div>
      <div><span>максимум</span><b>${data.max.toFixed(1)}</b></div>
    </div>
    <canvas id="cv-hist"></canvas>
    <p class="hint">
      ${data.runs} случайных испытаний. Худший случай: загрузка ${data.worst.load} %,
      задержка ${data.worst.delay} мс, ошибки ${data.worst.errors} % →
      ${data.worst.centroid.toFixed(1)} («${data.worst.label}»).
    </p>`;

  drawHistogram(data.histogram);
}

function drawHistogram(histogram) {
  const canvas = $('cv-hist');
  if (!canvas || !histogram) return;

  const dpr = window.devicePixelRatio || 1;
  const width = canvas.clientWidth || 420;
  const height = 120;
  canvas.width = Math.max(1, Math.round(width * dpr));
  canvas.height = Math.round(height * dpr);
  const ctx = canvas.getContext('2d');
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  ctx.clearRect(0, 0, width, height);

  const pad = { l: 10, r: 10, t: 14, b: 20 };
  const W = width - pad.l - pad.r;
  const H = height - pad.t - pad.b;
  const maxCount = Math.max(...histogram.map((h) => h.count), 1);
  const bw = W / histogram.length;

  histogram.forEach((bin, i) => {
    const barHeight = (bin.count / maxCount) * H;
    ctx.fillStyle = heatColor((bin.from + bin.to) / 2);
    ctx.globalAlpha = 0.75;
    ctx.fillRect(pad.l + i * bw + 2, pad.t + H - barHeight, bw - 4, barHeight);
    ctx.globalAlpha = 1;
  });

  ctx.fillStyle = '#8ba0c2';
  ctx.font = '10px "Segoe UI", system-ui, sans-serif';
  ctx.textAlign = 'left';
  ctx.fillText(String(maxCount), pad.l, pad.t - 3);
  ctx.textAlign = 'center';
  ctx.fillText('0', pad.l, height - 5);
  ctx.fillText('50', pad.l + W / 2, height - 5);
  ctx.fillText('100', pad.l + W, height - 5);
}

init();
