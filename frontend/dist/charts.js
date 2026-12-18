import { escapeHtml as h } from './content.js';
import { icon } from './icons.js';

const palette = ['#9a6a25', '#3063b5', '#278179', '#7b6db6', '#6288aa'];

function seriesFor(chart) {
  if (!chart.series?.length) {
    return Array.isArray(chart.y) ? chart.y.map((key) => ({ key, label: key })) : [{ key: chart.y, label: chart.series_label || chart.y }];
  }
  return chart.series.map((series) => typeof series === 'string' ? {key: series, label: series} : {key: series.key || series.value || series.field, label: series.label || series.name || series.key});
}

function seriesLabel(label, ctx) {
  const text = String(label || '').replaceAll('_', ' ');
  return ctx.label(text.charAt(0).toUpperCase() + text.slice(1));
}

function unitFor(chart) {
  if (chart.unit) return chart.unit;
  return /sales|revenue|purchase|payments|balances|spend|receivables|expenses|amount/i.test(chart.y) ? 'EGP' : '';
}

function rowLabel(value, ctx) {
  return typeof value === 'string' && /^\d{4}-\d{2}-\d{2}$/.test(value) ? ctx.date(value, 'short') : ctx.label(value);
}

function number(value) {
  return typeof value === 'number' && Number.isFinite(value) ? value : null;
}

function lineChart(chart, rows, series, ctx, chartIndex) {
  const width = 660;
  const height = 220;
  const reverse = Boolean(ctx.index);
  const left = reverse ? 13 : 46;
  const right = width - (reverse ? 46 : 13);
  const top = 14;
  const bottom = height - 39;
  const values = series.flatMap(({key}) => rows.map((row) => number(row[key]))).filter((value) => value !== null);
  if (!values.length) return '';
  const peak = Math.max(...values, 0);
  const low = Math.min(...values, 0);
  const stepSize = (peak - low || 1) / 4;
  const scale = 10 ** Math.floor(Math.log10(stepSize));
  const tick = ([1, 2, 2.5, 5, 10].find((option) => option * scale >= stepSize) || 10) * scale;
  const max = Math.max(Math.ceil(peak / tick) * tick, tick);
  const min = Math.floor(low / tick) * tick;
  const datesAxis = rows.every((row) => typeof row[chart.x] === 'string' && /^\d{4}-\d{2}-\d{2}$/.test(row[chart.x]));
  const coordinates = datesAxis ? rows.map((row) => Date.parse(row[chart.x])) : rows.map((_, index) => index);
  const span = coordinates.at(-1) - coordinates[0];
  const x = (index) => {
    if (!span) return (left + right) / 2;
    const fraction = (coordinates[index] - coordinates[0]) / span;
    return left + (reverse ? 1 - fraction : fraction) * (right - left);
  };
  const y = (value) => bottom - (value - min) / (max - min) * (bottom - top);
  const grid = [];
  for (let i = min; i <= max + tick / 2; i += tick) {
    grid.push(`<text x="${reverse ? right + 8 : left - 8}" y="${y(i) + 4}" text-anchor="${reverse ? 'start' : 'end'}">${h(ctx.format(Math.abs(i) < 1e-12 ? 0 : i, '', true))}</text><path d="M${left} ${y(i)}H${right}" class="grid-line"/>`);
  }
  const slots = Math.min(6, rows.length);
  const dates = Array.from({length: slots}, (_, i) => Math.round(i * (rows.length - 1) / Math.max(1, slots - 1)));
  const axis = dates.map((index) => {
    const value = rows[index][chart.x];
    const label = rowLabel(value, ctx);
    const anchor = rows.length === 1 ? 'middle' : index === 0 ? (reverse ? 'end' : 'start') : index === rows.length - 1 ? (reverse ? 'start' : 'end') : 'middle';
    return `<text x="${x(index)}" y="${bottom + 26}" text-anchor="${anchor}">${h(String(label ?? '').slice(0, 18))}</text>`;
  }).join('');
  const strokes = series.map(({key}, seriesIndex) => {
    const color = palette[seriesIndex % palette.length];
    const paths = [];
    let points = [];
    rows.forEach((row, index) => {
      const value = number(row[key]);
      if (value !== null) points.push([x(index), y(value)]);
      else if (points.length) { paths.push(points); points = []; }
    });
    if (points.length) paths.push(points);
    return paths.map((path) => {
      const coordinates = path.map(([px, py]) => `${px.toFixed(2)},${py.toFixed(2)}`).join(' ');
      if (path.length === 1) return `<circle cx="${path[0][0]}" cy="${path[0][1]}" r="3" fill="${color}"/>`;
      const fill = seriesIndex === 0 && series.length === 1 && min >= 0 ? `<polygon points="${path[0][0]},${bottom} ${coordinates} ${path.at(-1)[0]},${bottom}" fill="url(#area-${chartIndex})"/>` : '';
      return `${fill}<polyline points="${coordinates}" fill="none" stroke="${color}" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" vector-effect="non-scaling-stroke"${/forecast|upper|lower|estimate/i.test(key) ? ' stroke-dasharray="6 4"' : ''}/>`;
    }).join('');
  }).join('');
  const hotZones = rows.map((row, index) => {
    const first = series.find(({key}) => number(row[key]) !== null);
    if (!first) return '';
    const firstEdge = index === 0 ? (reverse ? right : left) : (x(index) + x(index - 1)) / 2;
    const lastEdge = index === rows.length - 1 ? (reverse ? left : right) : (x(index) + x(index + 1)) / 2;
    const hitLeft = Math.min(firstEdge, lastEdge);
    const hitRight = Math.max(firstEdge, lastEdge);
    const hitWidth = hitRight - hitLeft;
    const detail = series.map(({key, label}) => row[key] === null || row[key] === undefined ? '' : ` · ${seriesLabel(label, ctx)} ${ctx.format(row[key], unitFor(chart))}`).join('');
    return `<g class="plot-hot" data-chart="${chartIndex}" data-point="${index}" role="button" tabindex="${rows.length <= 44 || dates.includes(index) ? '0' : '-1'}" aria-label="${h(`${rowLabel(row[chart.x], ctx)}${detail}`)}"><path d="M${x(index)} ${top}V${bottom}" class="plot-guide"/><circle cx="${x(index)}" cy="${y(row[first.key])}" r="4" class="plot-point"/><rect x="${hitLeft}" y="${top}" width="${hitWidth || 12}" height="${bottom - top}" fill="transparent"/></g>`;
  }).join('');
  return `<div class="line-chart" dir="ltr"><svg class="plot" viewBox="0 0 ${width} ${height}" preserveAspectRatio="none" aria-label="${h(ctx.index && chart.title_ar ? chart.title_ar : ctx.label(chart.title))}"><defs><linearGradient id="area-${chartIndex}" x1="0" x2="0" y1="0" y2="1"><stop offset="0%" stop-color="#4c7dcc" stop-opacity=".21"/><stop offset="100%" stop-color="#4c7dcc" stop-opacity=".015"/></linearGradient></defs>${grid.join('')}${axis}${strokes}${hotZones}</svg><div class="chart-tooltip" dir="${reverse ? 'rtl' : 'ltr'}" hidden></div></div>`;
}

function barChart(chart, rows, series, ctx, chartIndex) {
  const primary = series[0].key;
  const visible = rows.slice(0, 12);
  const peak = Math.max(1, ...visible.flatMap((row) => series.map(({key}) => Math.abs(number(row[key]) ?? 0))));
  return `<div class="bar-chart">${visible.map((row, index) => {
    const name = rowLabel(row[chart.x], ctx);
    const bars = series.map(({key}, seriesIndex) => `<span class="bar-meter"><i style="--bar:${Math.abs(number(row[key]) ?? 0) / peak * 100}%;--bar-color:${palette[seriesIndex % palette.length]}"></i></span>`).join('');
    return `<button type="button" class="bar-row" data-chart="${chartIndex}" data-point="${index}" title="${h(name)}"><span class="bar-meta"><span>${h(name)}</span><strong>${h(ctx.format(row[primary], unitFor(chart)))}</strong></span>${bars}</button>`;
  }).join('')}</div>`;
}

export function renderChart(chart, index, ctx) {
  const rows = chart.rows || [];
  const series = seriesFor(chart);
  const t = ctx.translate;
  const title = ctx.index && chart.title_ar ? chart.title_ar : ctx.label(chart.title);
  let graph = '';
  if (rows.length && series[0].key) {
    graph = /line|area|time/i.test(chart.kind || chart.type || '') ? lineChart(chart, rows, series, ctx, index) : barChart(chart, rows, series, ctx, index);
  }
  const legend = series.length > 1 ? `<div class="chart-legend">${series.map(({label}, idx) => `<span><i style="background:${palette[idx % palette.length]}"></i>${h(seriesLabel(label, ctx))}</span>`).join('')}</div>` : '';
  const link = chart.table ? `<button class="button secondary small" data-table-jump="${h(chart.table)}">${icon('arrow', 14)}<span>${h(t('fullTable'))}</span></button>` : '';
  return `<section class="card chart-card"><header class="card-heading"><div><h2>${h(title)}</h2>${chart.subtitle ? `<p>${h(ctx.index && chart.subtitle_ar ? chart.subtitle_ar : ctx.label(chart.subtitle))}</p>` : ''}</div>${link}</header>${graph || `<div class="empty compact">${icon('empty', 22)}<p>${h(t('noChart'))}</p></div>`}${graph ? legend : ''}</section>`;
}

export function chartTooltip(point, chart, ctx) {
  const target = point.closest('.line-chart');
  const row = chart?.rows?.[Number(point.dataset.point)];
  if (!target || !row) return;
  const tooltip = target.querySelector('.chart-tooltip');
  const rect = target.getBoundingClientRect();
  const pointRect = point.getBoundingClientRect();
  const offset = pointRect.left + pointRect.width / 2 - rect.left;
  tooltip.innerHTML = `<strong>${h(rowLabel(row[chart.x], ctx))}</strong>${seriesFor(chart).map(({key, label}) => `<span>${h(seriesLabel(label, ctx))} <b>${h(ctx.format(row[key], unitFor(chart)))}</b></span>`).join('')}`;
  tooltip.hidden = false;
  tooltip.style.left = `${Math.max(0, Math.min(rect.width - tooltip.offsetWidth, offset - tooltip.offsetWidth / 2))}px`;
}
