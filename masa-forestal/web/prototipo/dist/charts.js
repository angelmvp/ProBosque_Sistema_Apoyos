// Gráficas SVG sin dependencias para HU-MAF-05. Texto siempre en tinta de texto; el color va en las marcas.
const NS = 'http://www.w3.org/2000/svg';
const INK = '#334155', MUTED = '#62746a', GRID = '#e3e8e4', LOSS = '#b35806', GAIN = '#2166ac';
const number = new Intl.NumberFormat('es-MX', { maximumFractionDigits: 0 });
const precise = new Intl.NumberFormat('es-MX', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
const node = (tag, attrs = {}, text) => { const n = document.createElementNS(NS, tag); for (const [k, v] of Object.entries(attrs)) n.setAttribute(k, v); if (text != null) n.textContent = text; return n; };
const titled = (n, text) => { n.append(node('title', {}, text)); return n; };
const yearLabel = (label, space) => space < 44 && /^\d{4}$/.test(label) ? `’${label.slice(2)}` : label; // años abreviados cuando no caben
const fit = (text, px) => { const max = Math.max(8, Math.floor(px / 6.6)); return text.length > max ? `${text.slice(0, max - 1)}…` : text; };
export const formatHa = v => `${precise.format(v)} ha`;
// Etiquetas de eje según el paso: completas mientras el paso sea menor que la unidad compacta.
function compact(v, step = Math.abs(v)) { const a = Math.abs(step); if (a >= 1e5) return `${(v / 1e6).toLocaleString('es-MX', { maximumFractionDigits: 2 })} M`; if (a >= 1e3 && Math.abs(v) >= 1e4) return `${(v / 1e3).toLocaleString('es-MX', { maximumFractionDigits: 1 })} mil`; return number.format(v); }
export function niceTicks(min, max, count = 4) {
  if (!(max > min)) { const pad = Math.abs(max) * .01 || 1; min -= pad; max += pad; }
  const raw = (max - min) / count, mag = 10 ** Math.floor(Math.log10(raw));
  const step = [1, 2, 2.5, 5, 10].map(m => m * mag).find(s => s >= raw);
  const start = Math.floor(min / step) * step, ticks = [];
  for (let v = start; v <= max + step * .5; v += step) ticks.push(Number(v.toPrecision(12)));
  return ticks;
}
function frame(width, height, label) { return node('svg', { viewBox: `0 0 ${width} ${height}`, role: 'img', 'aria-label': label, class: 'chart' }); }
function yAxis(svg, ticks, y, left, right) {
  for (const t of ticks) {
    svg.append(node('line', { x1: left, x2: right, y1: y(t), y2: y(t), stroke: GRID, 'stroke-width': 1 }));
    svg.append(node('text', { x: left - 8, y: y(t) + 4, 'text-anchor': 'end', class: 'chart-tick' }, compact(t, ticks[1] - ticks[0])));
  }
}
const SHAPES = { cambio_repentino: 'M0,-6 L6,5 L-6,5 Z', muestreo: 'M-5,0 a5,5 0 1,0 10,0 a5,5 0 1,0 -10,0', incidente: 'M0,-6 L6,0 L0,6 L-6,0 Z' };
export const MARKER_NAMES = { cambio_repentino: 'Cambio repentino', muestreo: 'Muestreo INFyS', incidente: 'Incidente registrado' };

// Línea de la superficie forestal por año, con huecos donde falta información y marcas de eventos bajo el eje.
export function forestLine(points, markers, label, W = 640) {
  W = Math.max(300, W); const H = 260, L = 62, R = 16, T = 30, B = 62;
  const svg = frame(W, H, label);
  const values = points.filter(p => p.value != null).map(p => p.value);
  const ticks = niceTicks(Math.min(...values), Math.max(...values));
  const y = v => T + (H - T - B) * (1 - (v - ticks[0]) / (ticks.at(-1) - ticks[0]));
  const step = (W - L - R) / Math.max(points.length - 1, 1), x = i => points.length === 1 ? (L + W - R) / 2 : L + i * step;
  yAxis(svg, ticks, y, L, W - R);
  let path = '', open = false;
  points.forEach((p, i) => { if (p.value == null) { open = false; return; } path += `${open ? 'L' : 'M'}${x(i).toFixed(1)},${y(p.value).toFixed(1)} `; open = true; });
  svg.append(node('path', { d: path, fill: 'none', stroke: '#1f8d49', 'stroke-width': 2, 'stroke-linejoin': 'round', 'stroke-linecap': 'round' }));
  const axisY = H - B + 18, markerY = H - B + 40;
  points.forEach((p, i) => {
    svg.append(node('text', { x: x(i), y: axisY, 'text-anchor': 'middle', class: 'chart-tick' }, yearLabel(p.label, step)));
    const hit = titled(node('rect', { x: x(i) - step / 2, y: T, width: Math.max(step, 24), height: H - T - B + 4, fill: 'transparent', class: 'chart-hit' }), p.value == null ? `${p.label}: sin datos (no se interpola)` : `${p.label}: ${formatHa(p.value)}`);
    svg.append(hit);
    if (p.value != null) svg.append(node('circle', { cx: x(i), cy: y(p.value), r: 4.5, fill: '#1f8d49', stroke: '#fff', 'stroke-width': 2, 'pointer-events': 'none' }));
    else svg.append(node('text', { x: x(i), y: T + (H - T - B) / 2, 'text-anchor': 'middle', class: 'chart-gap' }, 'sin datos'));
    const here = markers.filter(m => m.period === p.label);
    here.forEach((m, k) => svg.append(titled(node('path', { d: SHAPES[m.kind], transform: `translate(${x(i) + (k - (here.length - 1) / 2) * 15},${markerY})`, fill: INK, class: 'chart-marker' }), m.label)));
  });
  const lastIndex = points.map(p => p.value != null).lastIndexOf(true);
  if (lastIndex >= 0) svg.append(node('text', { x: x(lastIndex) - 10, y: y(points[lastIndex].value) - 10, 'text-anchor': 'end', class: 'chart-label' }, formatHa(points[lastIndex].value)));
  return svg;
}

// Barras divergentes del cambio anual (pérdida naranja, ganancia azul) alrededor de cero.
export function changeBars(points, label, sudden = [], W = 640) {
  W = Math.max(300, W); const H = 230, L = 54, R = 30, T = 18, B = 30;
  const svg = frame(W, H, label);
  const values = points.filter(p => p.value != null).map(p => p.value);
  const ticks = niceTicks(Math.min(0, ...values), Math.max(0, ...values));
  const y = v => T + (H - T - B) * (1 - (v - ticks[0]) / (ticks.at(-1) - ticks[0]));
  yAxis(svg, ticks, y, L, W - R);
  const slot = (W - L - R) / points.length, bar = Math.min(24, slot * .6);
  svg.append(node('line', { x1: L, x2: W - R, y1: y(0), y2: y(0), stroke: '#94a3b8', 'stroke-width': 1 }));
  const extremes = new Set([values.length ? Math.min(...values) : null, values.length ? Math.max(...values) : null]);
  points.forEach((p, i) => {
    const cx = L + slot * (i + .5);
    svg.append(node('text', { x: cx, y: H - 10, 'text-anchor': 'middle', class: 'chart-tick' }, yearLabel(p.label, slot)));
    if (p.value == null) { svg.append(titled(node('text', { x: cx, y: y(0) - 6, 'text-anchor': 'middle', class: 'chart-gap' }, '—'), `${p.label}: sin datos`)); return; }
    const top = Math.min(y(p.value), y(0)), h = Math.max(Math.abs(y(p.value) - y(0)), p.value === 0 ? 0 : 1), r = Math.min(4, h);
    const up = p.value >= 0, x0 = cx - bar / 2;
    const d = up ? `M${x0},${top + h} V${top + r} Q${x0},${top} ${x0 + r},${top} H${x0 + bar - r} Q${x0 + bar},${top} ${x0 + bar},${top + r} V${top + h} Z`
      : `M${x0},${top} V${top + h - r} Q${x0},${top + h} ${x0 + r},${top + h} H${x0 + bar - r} Q${x0 + bar},${top + h} ${x0 + bar},${top + h - r} V${top} Z`;
    svg.append(titled(node('path', { d, fill: up ? GAIN : LOSS, class: 'chart-bar' }), `${p.label}: ${p.value > 0 ? '+' : ''}${formatHa(p.value)} respecto al año anterior${sudden.includes(p.label) ? ' · cambio repentino' : ''}`));
    if (extremes.has(p.value) && p.value !== 0) svg.append(node('text', { x: cx + bar / 2 + 3, y: up ? top + 10 : top + h - 2, 'text-anchor': 'start', class: 'chart-label' }, `${p.value > 0 ? '+' : '−'}${compact(Math.abs(p.value), ticks[1] - ticks[0])}`));
  });
  return svg;
}

// Dos barras al 100 % (año inicial y final) con el reparto del uso de suelo; segmentos separados por 2 px.
export function shareBars(rows, label, W = 640) {
  W = Math.max(280, W); const rowH = 26, gap = 30, L = 52, R = 8, T = 6;
  const H = T + rows.length * (rowH + gap);
  const svg = frame(W, H, label);
  rows.forEach((row, i) => {
    const top = T + i * (rowH + gap); let x = L; const width = W - L - R;
    svg.append(node('text', { x: L - 10, y: top + rowH / 2 + 4, 'text-anchor': 'end', class: 'chart-tick' }, row.label));
    const segments = row.segments.filter(s => s.pct > 0);
    segments.forEach((s, k) => {
      const w = width * s.pct / 100, visible = Math.max(w - (k < segments.length - 1 ? 2 : 0), 0);
      svg.append(titled(node('rect', { x, y: top, width: visible, height: rowH, rx: Math.min(4, visible / 2), fill: s.color, class: 'chart-bar' }), `${row.label} · ${s.name}: ${precise.format(s.pct)} % (${formatHa(s.value)})`));
      if (w > 64) svg.append(node('text', { x: x + 6, y: top + rowH + 15, class: 'chart-tick' }, `${precise.format(s.pct)} %`));
      x += w;
    });
  });
  return svg;
}

// Barras horizontales de una sola serie (origen probable de la pérdida), valor al final de cada barra.
export function hBars(items, label, color = LOSS, W = 640) {
  W = Math.max(300, W); const barH = 18, gap = 34, L = 2, R = Math.min(190, W * .45), T = 8;
  const H = T + items.length * (barH + gap);
  const svg = frame(W, H, label);
  const max = Math.max(...items.map(i => i.value), 1);
  items.forEach((item, i) => {
    const top = T + i * (barH + gap) + 16, w = Math.max((W - L - R) * item.value / max, 2), r = Math.min(4, w / 2);
    svg.append(titled(node('text', { x: L, y: top - 6, class: 'chart-tick' }, fit(item.label, W - L - 4)), item.label));
    svg.append(titled(node('path', { d: `M${L},${top} H${L + w - r} Q${L + w},${top} ${L + w},${top + r} V${top + barH - r} Q${L + w},${top + barH} ${L + w - r},${top + barH} H${L} Z`, fill: color, class: 'chart-bar' }), `${item.label}: ${formatHa(item.value)}${item.note ? ` · ${item.note}` : ''}`));
    svg.append(node('text', { x: L + w + 8, y: top + barH - 4, class: 'chart-label' }, `${formatHa(item.value)}${item.note ? ` · ${item.note}` : ''}`));
  });
  return svg;
}
