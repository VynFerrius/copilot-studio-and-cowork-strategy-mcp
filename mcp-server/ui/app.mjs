import { App } from '@modelcontextprotocol/ext-apps';

const app = new App({ name: 'Strategy Finanzas', version: '1.0.0' }, {});
const SVG = 'http://www.w3.org/2000/svg';
const $ = id => document.getElementById(id);
const nf1 = new Intl.NumberFormat('es-ES', { maximumFractionDigits: 1, minimumFractionDigits: 1, useGrouping: 'always' });
const nf0 = new Intl.NumberFormat('es-ES', { maximumFractionDigits: 0, useGrouping: 'always' });
const meur = v => (v === null || v === undefined ? '—' : `${nf1.format(v)} M€`);
const pct = v => (v === null || v === undefined ? '—' : `${v > 0 ? '+' : ''}${nf1.format(v)} %`);
const pp = v => `${nf1.format(v)} p.p.`;
const MONTHS = ['ene', 'feb', 'mar', 'abr', 'may', 'jun', 'jul', 'ago', 'sep', 'oct', 'nov', 'dic'];
const mlabel = p => `${MONTHS[Number(p.slice(5, 7)) - 1]} ${p.slice(2, 4)}`;
const SEM = { verde: ['En plan', 'ok'], ambar: ['Vigilar', 'warn'], rojo: ['Rojo', 'bad'], critico: ['Crítico', 'crit'] };
const short = u => ({ 'Tecnologías de la Información': 'TI', 'Defensa y Seguridad': 'Defensa' }[u] ?? u);

let data = null;
let tab = 0;
let busy = false;

function h(tag, props = {}, ...kids) {
  const n = document.createElement(tag);
  for (const [k, v] of Object.entries(props)) {
    if (v === undefined || v === null || v === false) continue;
    if (k === 'class') n.className = v;
    else if (k === 'text') n.textContent = v;
    else if (k === 'style') n.style.cssText = v;
    else if (k.startsWith('on')) n.addEventListener(k.slice(2), v);
    else n.setAttribute(k, v);
  }
  n.append(...kids.flat().filter(x => x !== null && x !== undefined && x !== false));
  return n;
}
function s(tag, attrs = {}, ...kids) {
  const n = document.createElementNS(SVG, tag);
  for (const [k, v] of Object.entries(attrs)) n.setAttribute(k, v);
  n.append(...kids.flat().filter(Boolean));
  return n;
}
const badge = sem => h('span', { class: `badge ${SEM[sem]?.[1] ?? 'ok'}`, text: SEM[sem]?.[0] ?? sem });
const kpi = (label, value, sub, cls = '') => h('div', { class: `kpi ${cls}` }, h('div', { class: 'kl', text: label }), h('div', { class: 'kv num', text: value }), sub ? h('div', { class: 'ks', text: sub }) : null);
const card = (title, ...kids) => h('section', { class: 'card' }, title ? h('h3', { text: title }) : null, ...kids);

/* Buttons continue the conversation: the agent answers with a new panel. */
async function ask(prompt, fallback) {
  if (busy) return;
  busy = true;
  setStatus('Enviando a la conversación…');
  try {
    const r = await app.sendMessage({ role: 'user', content: [{ type: 'text', text: prompt }] });
    if (r?.isError) throw new Error('rechazado');
    setStatus('Pregunta enviada al agente ✓');
  } catch (e) {
    busy = false;
    if (fallback) return call(fallback.tool, fallback.args ?? {});
    setStatus('No se pudo enviar la pregunta.', true);
  } finally { busy = false; }
}
const chip = (label, prompt, fallback, cls = '') => h('button', { class: `chip ${cls}`, onclick: () => void ask(prompt, fallback), text: label });

/* ---------- charts ---------- */
function lineChart(points, series, { height = 190, fmt = v => nf0.format(v) } = {}) {
  const W = 640, H = height, L = 44, R = 12, T = 14, B = 26;
  const vals = points.flatMap(p => series.map(se => p[se.key])).filter(v => v !== null && v !== undefined);
  let min = Math.min(0, ...vals), max = Math.max(...vals);
  if (max === min) max = min + 1;
  const pad = (max - min) * 0.08; max += pad; if (min < 0) min -= pad;
  const x = i => L + (i * (W - L - R)) / Math.max(1, points.length - 1);
  const y = v => T + (H - T - B) * (1 - (v - min) / (max - min));
  const uid = Math.random().toString(36).slice(2, 7);
  const g = s('svg', { viewBox: `0 0 ${W} ${H}`, class: 'chart', role: 'img' });
  const defs = s('defs');
  series.forEach((se, i) => defs.append(s('linearGradient', { id: `g${uid}${i}`, x1: 0, y1: 0, x2: 0, y2: 1 },
    s('stop', { offset: '0%', 'stop-color': se.color, 'stop-opacity': '0.28' }), s('stop', { offset: '100%', 'stop-color': se.color, 'stop-opacity': '0' }))));
  g.append(defs);
  for (let k = 0; k <= 4; k++) {
    const v = min + ((max - min) * k) / 4;
    g.append(s('line', { x1: L, x2: W - R, y1: y(v), y2: y(v), class: 'grid' }), s('text', { x: L - 6, y: y(v) + 4, class: 'axis', 'text-anchor': 'end' }, fmt(v)));
  }
  if (min < 0) g.append(s('line', { x1: L, x2: W - R, y1: y(0), y2: y(0), class: 'zero' }));
  const step = Math.ceil(points.length / 8);
  points.forEach((p, i) => { if ((i % step === 0 && points.length - 1 - i >= step / 2) || i === points.length - 1) g.append(s('text', { x: x(i), y: H - 6, class: 'axis', 'text-anchor': 'middle' }, p.label)); });
  series.forEach((se, i) => {
    const pts = points.map((p, j) => [x(j), y(p[se.key] ?? 0)]);
    const d = pts.map((q, j) => `${j ? 'L' : 'M'}${q[0].toFixed(1)},${q[1].toFixed(1)}`).join('');
    if (se.area) g.append(s('path', { d: `${d}L${pts.at(-1)[0]},${y(min)}L${pts[0][0]},${y(min)}Z`, fill: `url(#g${uid}${i})` }));
    g.append(s('path', { d, fill: 'none', stroke: se.color, 'stroke-width': se.dash ? 2 : 2.6, 'stroke-dasharray': se.dash ? '5 5' : '', 'stroke-linecap': 'round', 'stroke-linejoin': 'round' }));
    const last = pts.at(-1);
    if (!se.dash) g.append(s('circle', { cx: last[0], cy: last[1], r: 4, fill: '#fff', stroke: se.color, 'stroke-width': 2.5 }));
  });
  return h('div', {}, g, h('div', { class: 'legend' }, series.map(se => h('span', {}, h('i', { style: `background:${se.color};${se.dash ? 'opacity:.55' : ''}` }), se.name))));
}
function hbars(items, { value, label, color = () => 'var(--blue)', fmt = meur, onclick, ref } = {}) {
  const max = Math.max(...items.map(i => Math.abs(value(i))), ...(ref ? items.map(i => Math.abs(ref(i))) : [0]), 0.0001);
  return h('div', { class: 'hbars' }, items.map(i => h(onclick ? 'button' : 'div', { class: `hbar ${onclick ? 'click' : ''}`, onclick: onclick ? () => onclick(i) : undefined },
    h('div', { class: 'hl', text: label(i) }),
    h('div', { class: 'ht' }, h('i', { style: `width:${(Math.abs(value(i)) / max) * 100}%;background:${color(i)}` }),
      ref ? h('b', { style: `left:${(Math.abs(ref(i)) / max) * 100}%` }) : null),
    h('div', { class: 'hv num', text: fmt(value(i)) }))));
}
function divergent(items, { value, label, onclick }) {
  const max = Math.max(...items.map(i => Math.abs(value(i))), 0.0001);
  return h('div', { class: 'div' }, items.map(i => {
    const v = value(i), w = (Math.abs(v) / max) * 50;
    return h(onclick ? 'button' : 'div', { class: `drow ${onclick ? 'click' : ''}`, onclick: onclick ? () => onclick(i) : undefined },
      h('div', { class: 'hl', text: label(i) }),
      h('div', { class: 'dt' }, h('i', { class: v < 0 ? 'neg' : 'pos', style: v < 0 ? `right:50%;width:${w}%` : `left:50%;width:${w}%` }), h('span', { class: 'mid' })),
      h('div', { class: `hv num ${v < 0 ? 'tneg' : 'tpos'}`, text: pct(v) }));
  }));
}
function waterfall(steps) {
  const W = 640, H = 220, L = 10, R = 10, T = 20, B = 40;
  let run = 0; const bars = [];
  steps.forEach(st => {
    if (st.tipo === 'base') { bars.push({ ...st, from: 0, to: st.valor }); run = st.valor; }
    else { bars.push({ ...st, from: run, to: run + st.valor }); run += st.valor; }
  });
  const vals = bars.flatMap(b => [b.from, b.to]);
  const min = Math.min(0, ...vals), max = Math.max(...vals) * 1.1;
  const bw = (W - L - R) / bars.length;
  const y = v => T + (H - T - B) * (1 - (v - min) / (max - min));
  const g = s('svg', { viewBox: `0 0 ${W} ${H}`, class: 'chart' });
  bars.forEach((b, i) => {
    const top = y(Math.max(b.from, b.to)), hgt = Math.max(2, Math.abs(y(b.from) - y(b.to)));
    const fill = b.tipo === 'base' ? (i === 0 ? '#9DB8E8' : '#0B3D91') : (b.valor < 0 ? '#E5484D' : '#2BA36B');
    g.append(s('rect', { x: L + i * bw + bw * 0.18, y: top, width: bw * 0.64, height: hgt, rx: 6, fill }));
    g.append(s('text', { x: L + i * bw + bw / 2, y: top - 6, class: 'val', 'text-anchor': 'middle' }, `${b.tipo === 'delta' && b.valor > 0 ? '+' : ''}${nf1.format(b.valor)}`));
    g.append(s('text', { x: L + i * bw + bw / 2, y: H - 18, class: 'axis', 'text-anchor': 'middle' }, b.concepto));
    if (i < bars.length - 1) g.append(s('line', { x1: L + i * bw + bw * 0.82, x2: L + (i + 1) * bw + bw * 0.18, y1: y(b.to), y2: y(b.to), class: 'conn' }));
  });
  return g;
}
function donut(items, { value, label, colors }) {
  const total = items.reduce((a, i) => a + value(i), 0) || 1;
  const R = 70, C = 2 * Math.PI * R; let off = 0;
  const g = s('svg', { viewBox: '0 0 200 200', class: 'donut' });
  g.append(s('circle', { cx: 100, cy: 100, r: R, fill: 'none', stroke: '#EEF3FB', 'stroke-width': 26 }));
  items.forEach((it, i) => {
    const len = (value(it) / total) * C;
    g.append(s('circle', { cx: 100, cy: 100, r: R, fill: 'none', stroke: colors[i], 'stroke-width': 26, 'stroke-dasharray': `${len} ${C - len}`, 'stroke-dashoffset': -off, transform: 'rotate(-90 100 100)' }));
    off += len;
  });
  g.append(s('text', { x: 100, y: 98, 'text-anchor': 'middle', class: 'dbig' }, nf0.format(total)), s('text', { x: 100, y: 120, 'text-anchor': 'middle', class: 'axis' }, 'M€ pendientes'));
  return h('div', { class: 'donutwrap' }, g, h('div', { class: 'dleg' }, items.map((it, i) => h('div', {}, h('i', { style: `background:${colors[i]}` }), h('span', { text: label(it) }), h('b', { class: 'num', text: meur(value(it)) }), h('em', { text: `${nf0.format((value(it) / total) * 100)} %` })))));
}
function funnel(rows) {
  const max = Math.max(...rows.map(r => r.importe), 1);
  const shades = ['#C9DBF7', '#9DBDF0', '#5E95E6', '#2F6FD6', '#0B3D91'];
  return h('div', { class: 'funnel' }, rows.map((r, i) => h('div', { class: 'frow' },
    h('div', { class: 'fbar', style: `width:${32 + (r.importe / max) * 68}%;background:${shades[i]};color:${i > 1 ? '#fff' : '#0B2A5B'}` },
      h('span', { text: r.etapa }), h('b', { class: 'num', text: `${nf0.format(r.importe)} M€` })),
    h('div', { class: 'fmeta num', text: `${r.oportunidades} op. · pond. ${nf0.format(r.ponderado)} M€` }))));
}
function table(cols, rows, onrow) {
  return h('div', { class: 'tw' }, h('table', {}, h('thead', {}, h('tr', {}, cols.map(c => h('th', { class: c.num ? 'r' : '', text: c.t })))),
    h('tbody', {}, rows.map(r => h('tr', { class: onrow ? 'click' : '', onclick: onrow ? () => onrow(r) : undefined }, cols.map(c => {
      const v = c.v(r); return h('td', { class: c.num ? 'r num' : '' }, v instanceof Node ? v : String(v ?? '—'));
    }))))));
}
function tabs(names, render) {
  return [h('nav', { class: 'tabs' }, names.map((n, i) => h('button', { class: i === tab ? 'on' : '', onclick: () => { tab = i; draw(); }, text: n }))), render(tab)];
}
function header(title, sub, right) {
  return h('header', { class: 'top' }, h('div', {}, h('div', { class: 'eyebrow' }, h('span', { class: 'logo', text: 'B' }), 'Strategy · Finanzas de gestión'), h('h1', { text: title }), sub ? h('div', { class: 'sub', text: sub }) : null), right ?? null);
}
const unitAsk = (u, ano) => ask(`¿Por qué ${u} se desvía en ${ano}?`, { tool: 'panel_unidad', args: { unidad_de_negocio: u } });
const projAsk = id => ask(`Enséñame la ficha del proyecto ${id}`, { tool: 'panel_proyecto', args: { proyecto: id } });
const back = () => chip('← Resumen', 'Enséñame el resumen financiero del año', { tool: 'panel_resumen_financiero' }, 'ghost');

/* ---------- views ---------- */
function vResumen(d) {
  const t = d.total;
  const tr = d.tendencia.map(p => ({ ...p, label: mlabel(p.periodo) }));
  return [
    header(d.titulo, `Acumulado ${d.periodo} · real frente a presupuesto`, badge(t.semaforo)),
    h('div', { class: 'kpis' },
      kpi('Ingresos', meur(t.ingresos), `${pct(t.desvIngresosPct)} vs ppto · ${pct(t.crecIngresosPct)} interanual`),
      kpi('EBITDA', meur(t.ebitda), `${pct(t.desvEbitdaPct)} vs ppto (${nf1.format(t.desvEbitda)} M€)`, t.desvEbitda < 0 ? 'down' : 'up'),
      kpi('Margen EBITDA', `${nf1.format(t.margenPct)} %`, `ppto ${nf1.format((100 * t.ebitdaPpto) / t.ingresosPpto)} %`),
      kpi('Cartera', meur(t.cartera), `book-to-bill ${nf1.format(t.bookToBill)}x`)),
    ...tabs(['Unidades', 'Tendencia', 'Alertas'], i => i === 0
      ? card('EBITDA por unidad · desviación frente a presupuesto',
        divergent(d.unidades, { value: u => u.desvEbitdaPct, label: u => short(u.nombre), onclick: u => unitAsk(u.nombre, d.ano) }),
        table([{ t: 'Unidad', v: u => short(u.nombre) }, { t: 'Ingresos', num: 1, v: u => meur(u.ingresos) }, { t: 'EBITDA', num: 1, v: u => meur(u.ebitda) },
          { t: 'Ppto', num: 1, v: u => meur(u.ebitdaPpto) }, { t: 'Desv.', num: 1, v: u => pct(u.desvEbitdaPct) }, { t: 'Margen', num: 1, v: u => `${nf1.format(u.margenPct)} %` }, { t: '', v: u => badge(u.semaforo) }],
        d.unidades, u => unitAsk(u.nombre, d.ano)))
      : i === 1 ? card('Evolución mensual del grupo (M€)',
        lineChart(tr, [{ key: 'ingresos', name: 'Ingresos real', color: '#1E6FE0', area: true }, { key: 'ingresosPpto', name: 'Ingresos ppto', color: '#0B3D91', dash: true }]),
        lineChart(tr, [{ key: 'ebitda', name: 'EBITDA real', color: '#5AA9FF', area: true }, { key: 'ebitdaPpto', name: 'EBITDA ppto', color: '#0B3D91', dash: true }], { height: 160 }))
        : card('Alertas según la Política de Control Presupuestario',
          d.alertas.length ? d.alertas.map(a => h('div', { class: 'alert' }, badge(a.semaforo), h('div', { class: 'grow' }, h('strong', { text: a.nombre }),
            h('div', { class: 'muted', text: `EBITDA ${meur(a.ebitda)} vs ${meur(a.ebitdaPpto)} · ${pct(a.desvEbitdaPct)} · ${a.semaforo === 'critico' ? 'comité extraordinario en 24 h' : 'alerta al CFO en 48 h'}` })),
          chip('Preparar alerta', `Prepara la alerta para el CFO de ${a.nombre}`, null, 'ghost'))) : h('p', { class: 'muted', text: 'Sin unidades en rojo.' }),
          h('h4', { text: 'Proyectos con más margen en riesgo' }),
          d.proyectosRiesgo.map(p => h('button', { class: 'mini click', onclick: () => projAsk(p.id) }, h('span', { text: `${p.id} · ${p.nombre}` }), h('b', { class: 'num tneg', text: `−${nf1.format(p.impacto)} M€` }))))),
    h('div', { class: 'actions' },
      chip('🔎 Proyectos en riesgo', 'Enséñame los proyectos en riesgo', { tool: 'panel_proyectos_riesgo' }),
      chip('💶 Tesorería y cobros', 'Enséñame la tesorería y los cobros', { tool: 'panel_tesoreria_cobros' }),
      chip('📈 Pipeline', 'Enséñame el pipeline comercial', { tool: 'panel_pipeline' }),
      chip('📝 Informe de cierre', 'Prepara el informe de cierre de noviembre para el CFO', null, 'primary')),
  ];
}
function projTable(list) {
  return table([{ t: 'Proyecto', v: p => h('div', {}, h('strong', { text: p.id }), h('div', { class: 'muted small', text: p.nombre })) },
    { t: 'Cliente', v: p => p.cliente }, { t: 'Contratado', num: 1, v: p => meur(p.contratado) },
    { t: 'Margen', num: 1, v: p => h('span', {}, h('span', { class: 'muted', text: `${nf1.format(p.margenPpto)} → ` }), h('b', { class: p.margenPrevisto < 0 ? 'tneg' : '', text: `${nf1.format(p.margenPrevisto)} %` })) },
    { t: 'Erosión', num: 1, v: p => pp(p.erosion) }, { t: 'Impacto', num: 1, v: p => h('b', { class: 'tneg', text: `−${nf1.format(p.impacto)} M€` }) },
    { t: '', v: p => (p.perdida ? h('span', { class: 'badge crit', text: 'Pérdida' }) : h('span', { class: 'badge warn', text: p.riesgo })) }],
  list, p => projAsk(p.id));
}
function vUnidad(d) {
  const t = d.total;
  const tr = d.tendencia.map(p => ({ ...p, label: mlabel(p.periodo) }));
  return [
    header(d.titulo, `Acumulado ${d.periodo}`, badge(t.semaforo)),
    h('div', { class: 'kpis' },
      kpi('Ingresos', meur(t.ingresos), `${pct(t.desvIngresosPct)} vs ppto`),
      kpi('EBITDA', meur(t.ebitda), `ppto ${meur(t.ebitdaPpto)}`, t.desvEbitda < 0 ? 'down' : 'up'),
      kpi('Desviación EBITDA', `${nf1.format(t.desvEbitda)} M€`, pct(t.desvEbitdaPct), t.desvEbitda < 0 ? 'down' : 'up'),
      kpi('Margen EBITDA', `${nf1.format(t.margenPct)} %`, `ppto ${nf1.format((100 * t.ebitdaPpto) / t.ingresosPpto)} %`)),
    ...tabs(['Puente EBITDA', 'Regiones', 'Tendencia', 'Proyectos'], i => i === 0
      ? card('Del EBITDA presupuestado al real (M€)', waterfall(d.puente), h('p', { class: 'muted', text: 'Volumen = menos/más ingresos al margen de contribución presupuestado. Margen de ventas = coste de ventas por encima/debajo del previsto para el volumen real. Rojo resta, verde suma.' }))
      : i === 1 ? card('Desviación de EBITDA por región',
        divergent(d.regiones, { value: r => r.desvEbitdaPct, label: r => r.nombre, onclick: r => ask(`Analiza ${d.unidad} en ${r.nombre}: por país, partidas y desde cuándo se desvía`) }),
        h('h4', { text: 'Países con mayor impacto (desviación de EBITDA)' }),
        hbars(d.paises, { value: p => p.desvEbitda, label: p => p.nombre, color: p => (p.desvEbitda < 0 ? 'var(--red)' : 'var(--green)'), fmt: v => `${nf1.format(v)} M€` }))
        : i === 2 ? card('EBITDA mensual real vs presupuesto (M€)',
          lineChart(tr, [{ key: 'ebitda', name: 'EBITDA real', color: '#1E6FE0', area: true }, { key: 'ebitdaPpto', name: 'EBITDA ppto', color: '#0B3D91', dash: true }]),
          lineChart(tr, [{ key: 'ingresos', name: 'Ingresos real', color: '#5AA9FF', area: true }, { key: 'ingresosPpto', name: 'Ingresos ppto', color: '#0B3D91', dash: true }], { height: 150 }))
          : card('Proyectos en riesgo de la unidad', projTable(d.proyectosRiesgo))),
    h('div', { class: 'actions' },
      chip('🚨 Preparar alerta al CFO', `Prepara la alerta para el CFO de ${d.unidad} con el contenido mínimo de la política`, null, 'primary'),
      chip('🔎 Proyectos de la unidad', `Enséñame los proyectos en riesgo de ${d.unidad}`, { tool: 'panel_proyectos_riesgo', args: { unidad_de_negocio: d.unidad } }),
      chip('📈 Pipeline de la unidad', `Enséñame el pipeline de ${d.unidad}`, { tool: 'panel_pipeline', args: { unidad_de_negocio: d.unidad } }),
      back()),
  ];
}
function riskMap(list) {
  const W = 640, H = 240, L = 40, B = 28, T = 14, R = 16;
  const my = Math.max(...list.map(p => p.erosion), 5) * 1.1, mz = Math.max(...list.map(p => p.contratado), 1);
  const g = s('svg', { viewBox: `0 0 ${W} ${H}`, class: 'chart' });
  for (let k = 0; k <= 4; k++) {
    const yy = T + ((H - T - B) * k) / 4;
    g.append(s('line', { x1: L, x2: W - R, y1: yy, y2: yy, class: 'grid' }), s('text', { x: L - 6, y: yy + 4, class: 'axis', 'text-anchor': 'end' }, nf0.format(my * (1 - k / 4))));
  }
  g.append(s('text', { x: W - R, y: H - 6, class: 'axis', 'text-anchor': 'end' }, 'avance 100 % →'), s('text', { x: L, y: H - 6, class: 'axis' }, '0 %'));
  list.forEach(p => {
    const c = s('circle', { cx: L + ((W - L - R) * Math.min(p.avance, 100)) / 100, cy: T + (H - T - B) * (1 - p.erosion / my), r: 5 + 16 * Math.sqrt(p.contratado / mz),
      fill: p.perdida ? 'rgba(229,72,77,.5)' : 'rgba(30,111,224,.4)', stroke: p.perdida ? '#E5484D' : '#1E6FE0', 'stroke-width': 1.5, class: 'bubble' });
    c.append(s('title', {}, `${p.id} · ${p.nombre} · erosión ${nf1.format(p.erosion)} p.p. · ${meur(p.contratado)}`));
    c.addEventListener('click', () => projAsk(p.id));
    g.append(c);
  });
  return h('div', {}, g, h('div', { class: 'legend' }, h('span', {}, h('i', { style: 'background:#1E6FE0' }), 'Erosión > 4 p.p.'), h('span', {}, h('i', { style: 'background:#E5484D' }), 'Pérdida esperada'), h('span', { class: 'muted', text: 'Tamaño = contratado · vertical = erosión (p.p.)' })));
}
function vProyectos(d) {
  return [
    header(d.titulo, 'Erosión de margen > 4 p.p. o pérdida esperada (política DEF-POL-014)'),
    h('div', { class: 'kpis' }, kpi('Proyectos mostrados', String(d.proyectos.length)), kpi('Margen en riesgo', meur(d.totalImpacto), 'suma de los mostrados', 'down'),
      kpi('Con pérdida esperada', String(d.conPerdida), 'requieren provisión', d.conPerdida ? 'down' : ''),
      kpi('Peor tipo de contrato', d.porTipo[0]?.tipo ?? '—', d.porTipo[0] ? `erosión media ${pp(d.porTipo[0].erosionMedia)}` : '')),
    ...tabs(['Ranking', 'Mapa de riesgo', 'Por unidad'], i => i === 0 ? card('Proyectos por impacto en margen', projTable(d.proyectos))
      : i === 1 ? card('Mapa de riesgo · pulsa una burbuja para ver la ficha', riskMap(d.proyectos))
        : card('Margen en riesgo por unidad',
          hbars(d.porUnidad, { value: r => r.impacto, label: r => `${short(r.unidad)} · ${r.proyectos} proy.`,
            onclick: r => ask(`Enséñame los proyectos en riesgo de ${r.unidad}`, { tool: 'panel_proyectos_riesgo', args: { unidad_de_negocio: r.unidad } }) }),
          h('h4', { text: 'Erosión media por tipo de contrato (proyectos abiertos)' }),
          hbars(d.porTipo, { value: r => r.erosionMedia, label: r => r.tipo, fmt: v => pp(v), color: () => '#5AA9FF' }))),
    h('div', { class: 'actions' }, chip('🚨 Alerta de proyectos con pérdida', 'Prepara una alerta para el CFO con los proyectos con pérdida esperada y la provisión necesaria', null, 'primary'), back()),
  ];
}
function vProyecto(d) {
  const p = d.proyecto;
  const seg = d.seguimiento.map(x => ({ ...x, label: mlabel(x.periodo), ppto: p.margenPpto, eac: p.margenPrevisto }));
  return [
    header(p.id, `${p.nombre} · ${p.cliente} · ${p.unidad} · ${p.pais}`,
      p.perdida ? h('span', { class: 'badge crit', text: 'Pérdida esperada' }) : h('span', { class: `badge ${p.estado === 'En riesgo' ? 'bad' : 'ok'}`, text: p.estado })),
    h('div', { class: 'kpis' }, kpi('Contratado', meur(p.contratado), p.tipo),
      kpi('Margen previsto', `${nf1.format(p.margenPrevisto)} %`, `ppto ${nf1.format(p.margenPpto)} % · media unidad ${nf1.format(d.mediaUnidad.margen)} %`, p.margenPrevisto < p.margenPpto - 4 ? 'down' : ''),
      kpi('Avance', `${nf1.format(p.avance)} %`, `${p.hitosRetrasados} hitos retrasados`, p.hitosRetrasados ? 'down' : ''),
      p.pendienteFacturar >= 0 ? kpi('Pendiente de facturar', meur(p.pendienteFacturar), `facturado ${meur(p.facturado)}`)
        : kpi('Facturado por adelantado', meur(-p.pendienteFacturar), `facturado ${meur(p.facturado)}`)),
    h('div', { class: 'progress' }, h('div', { class: 'pl' }, h('span', { text: `Coste incurrido ${meur(p.costeIncurrido)} de ${meur(p.costeEstimado)} estimados` }), h('span', { class: 'muted', text: '▲ avance' })),
      h('div', { class: 'pt' }, h('i', { style: `width:${Math.min(100, (100 * p.costeIncurrido) / p.costeEstimado)}%` }), h('b', { style: `left:${Math.min(100, p.avance)}%` }))),
    ...tabs(['Margen acumulado', 'Ingreso y coste', 'Cobros'], i => i === 0
      ? card('Margen acumulado mensual frente a presupuesto (%)', lineChart(seg, [{ key: 'margenAcum', name: 'Margen acumulado', color: '#1E6FE0', area: true }, { key: 'ppto', name: 'Margen presupuestado', color: '#0B3D91', dash: true }, { key: 'eac', name: 'Margen previsto a terminación', color: '#E5484D', dash: true }], { fmt: v => nf1.format(v) }))
      : i === 1 ? card('Ingreso reconocido y coste por mes (M€)', lineChart(seg, [{ key: 'ingreso', name: 'Ingreso', color: '#1E6FE0', area: true }, { key: 'coste', name: 'Coste', color: '#E5484D' }], { fmt: v => nf1.format(v) }))
        : card('Facturas pendientes del proyecto', d.facturas.length ? table([{ t: 'Factura', v: f => f.factura }, { t: 'Vence', v: f => f.vence }, { t: 'Importe', num: 1, v: f => meur(f.importe) },
          { t: 'Días vencido', num: 1, v: f => f.dias }, { t: 'Estado', v: f => h('span', { class: `badge ${f.dias > 90 ? 'bad' : f.dias > 0 ? 'warn' : 'ok'}`, text: f.estado }) }], d.facturas) : h('p', { class: 'muted', text: 'Sin facturas pendientes.' }))),
    h('div', { class: 'meta', text: `Gestor: ${p.gestor} · ${p.inicio} → ${p.fin} · riesgo ${p.riesgo}` }),
    h('div', { class: 'actions' }, chip('🧾 Provisión y plan de acción', `Para el proyecto ${p.id}, cuantifica la provisión necesaria y propón un plan de acción`, null, 'primary'),
      chip('← Proyectos en riesgo', 'Enséñame los proyectos en riesgo', { tool: 'panel_proyectos_riesgo' }, 'ghost')),
  ];
}
function vTesoreria(d) {
  const serie = d.serie.map(x => ({ ...x, label: `${MONTHS[Number(x.fecha.slice(5, 7)) - 1]}` }));
  const tension = d.sociedades.filter(x => x.tension);
  return [
    header(d.titulo, `Caja a ${d.fechaCaja} · cobros con corte ${d.corteCobros}`, tension.length ? h('span', { class: 'badge bad', text: `${tension.length} sociedades en tensión` }) : badge('verde')),
    h('div', { class: 'kpis' }, kpi('Caja del grupo', meur(d.cajaTotal)), kpi('Crédito dispuesto', meur(d.creditoTotal), tension.map(x => x.sociedad.replace('Corvalia ', '')).join(' · '), d.creditoTotal > 0 ? 'down' : ''),
      kpi('Cuentas por cobrar', meur(d.totalCobrar)), kpi('Vencido > 90 días', meur(d.vencido90), `${nf0.format((100 * d.vencido90) / d.totalCobrar)} % del total`, 'down')),
    ...tabs(['Sociedades', 'Evolución de caja', 'Antigüedad', 'Deudores'], i => i === 0
      ? card('Saldo de caja por sociedad (M€)', hbars(d.sociedades, { value: x => x.saldo, label: x => x.sociedad.replace('Corvalia ', ''), color: x => (x.tension ? 'var(--red)' : 'var(--blue)'), fmt: v => `${nf1.format(v)} M€` }),
        tension.length ? h('div', { class: 'note', text: `⚠️ ${tension.map(x => x.sociedad).join(' y ')} tienen saldo negativo y tiran de línea de crédito (${meur(tension.reduce((a, x) => a + x.creditoDispuesto, 0))}).` }) : null)
      : i === 1 ? card('Caja agregada del grupo en 2026 (M€)', lineChart(serie, [{ key: 'saldo', name: 'Saldo de caja', color: '#1E6FE0', area: true }, { key: 'credito', name: 'Crédito dispuesto', color: '#E5484D' }]))
        : i === 2 ? card('Antigüedad de la deuda de clientes', donut(d.aging, { value: a => a.importe, label: a => a.tramo, colors: ['#0B3D91', '#1E6FE0', '#5AA9FF', '#F5A524', '#E5484D'] }))
          : card('Mayores deudores con vencido > 90 días', table([{ t: 'Cliente', v: x => x.cliente }, { t: 'País', v: x => x.pais },
            { t: 'Rating', v: x => h('span', { class: `badge ${['BB', 'B'].includes(x.rating) ? 'bad' : 'info'}`, text: x.rating }) },
            { t: 'Vencido', num: 1, v: x => meur(x.vencido) }, { t: 'En disputa', num: 1, v: x => meur(x.disputa) }], d.deudores,
          x => ask(`Analiza la deuda del cliente ${x.cliente}: facturas, proyectos y propuesta de reclamación`)))),
    h('div', { class: 'actions' }, chip('📨 Nota para Tesorería', 'Prepara una nota para Tesorería corporativa con las sociedades en tensión y los 5 clientes a reclamar', null, 'primary'), back()),
  ];
}
function vPipeline(d) {
  return [
    header(d.titulo, 'Oportunidades abiertas · importe ponderado por probabilidad'),
    h('div', { class: 'kpis' }, kpi('Pipeline total', meur(d.totalImporte)), kpi('Ponderado', meur(d.totalPonderado)),
      kpi('Ponderado con cierre 2027', meur(d.ponderado2027)),
      kpi('Cobertura 2027', d.cobertura2027Pct === null ? '—' : `${nf0.format(d.cobertura2027Pct)} %`, `sobre ingresos 2026 (${meur(d.ingresos2026)})`)),
    ...tabs(['Embudo', 'Trimestres', 'Top oportunidades'], i => i === 0 ? card('Embudo por etapa', funnel(d.embudo))
      : i === 1 ? card('Importe ponderado por trimestre de cierre (M€)', hbars(d.trimestres, { value: t => t.ponderado, label: t => t.trimestre, ref: t => t.importe, fmt: v => `${nf0.format(v)} M€` }),
        h('p', { class: 'muted', text: 'Barra = ponderado · marca = importe total.' }))
        : card('Mayores oportunidades por importe ponderado', table([{ t: 'Oportunidad', v: o => h('div', {}, h('strong', { text: o.id }), h('div', { class: 'muted small', text: o.nombre })) },
          { t: 'Cliente', v: o => o.cliente }, { t: 'Etapa', v: o => h('span', { class: 'badge info', text: `${o.etapa} · ${o.prob} %` }) },
          { t: 'Importe', num: 1, v: o => meur(o.importe) }, { t: 'Cierre', v: o => o.cierre }], d.top,
        o => ask(`Cuéntame la oportunidad ${o.id} y la relación con el cliente ${o.cliente}`)))),
    h('div', { class: 'actions' }, chip('👥 ¿Tenemos capacidad?', `¿Tenemos plantilla para ejecutar el pipeline${d.unidad ? ` de ${d.unidad}` : ''}? Analiza utilización y rotación`, null, 'primary'), back()),
  ];
}

const views = { resumen: vResumen, unidad: vUnidad, proyectos: vProyectos, proyecto: vProyecto, tesoreria: vTesoreria, pipeline: vPipeline };
function draw() {
  const main = $('content');
  main.replaceChildren();
  if (!data) return;
  main.append(...(views[data.vista] ?? (() => []))(data).filter(Boolean));
  $('source').textContent = `${data.fuente} · consulta ${String(data.consultado).replace('T', ' ').replace('Z', ' UTC')}`;
}
function show(d) { if (data?.vista !== d.vista || data?.titulo !== d.titulo) tab = 0; data = d; draw(); }
function unpack(r) {
  if (r.isError) throw new Error(r.content?.find(x => x.type === 'text')?.text ?? 'Error de la herramienta.');
  if (r.structuredContent) return r.structuredContent;
  throw new Error('La herramienta no devolvió datos para el panel.');
}
function setStatus(t, err = false) { $('status').textContent = t; $('status').className = err ? 'error' : ''; }
async function call(name, args) {
  if (busy) return;
  busy = true; setStatus('Consultando Strategy…');
  try { show(unpack(await app.callServerTool({ name, arguments: args }))); setStatus('Datos en directo de Strategy'); }
  catch (e) { setStatus(e.message, true); }
  finally { busy = false; }
}
app.ontoolresult = r => { try { show(unpack(r)); setStatus(''); } catch (e) { setStatus(e.message, true); } };
if (window.parent === window && window.__PREVIEW__) { tab = window.__TAB__ ?? 0; data = window.__PREVIEW__; draw(); }
try { await app.connect(); } catch (e) { if (!window.__PREVIEW__) setStatus(`No se pudo conectar al host: ${e.message}`, true); }

