import {connectStudio} from './interaction.js';
import { request } from './api.js';
import { escapeHtml as h, locale, pages } from './content.js?v=os1';
import { icon } from './icons.js';
import { bilingual, catalogResults, conversation, decisionForm, pageLink } from './commerce.js?v=os1';
import { arabicText, keepArabic, westernDigits } from './arabic.js?v=os1';
import { reviewLinkComponents, reviewLinkForm, reviewLinkPayload, reviewLinkRole } from './invoice_review.js?v=os1';
import { heatmap, local, operationForm, operationPayload, profileEvidence, rowOperation, subcategoryOptions } from './governance.js';
import { canOpen, detailObject, fieldHeading, fieldLabel, fieldText, fieldValue, identifierField, queryString, renderMain, renderShell, rowFields, statusCell, tableData, tableViewState } from './views.js?v=os1';

const app = document.querySelector('#app');
const drawer = document.querySelector('#drawer');
const notice = document.querySelector('#notice');
const allowedResources = new Set(['invoices', 'customers', 'suppliers', 'inventory', 'alerts', 'issues', 'stock', 'partner_invoices', 'purchases']);
const pageFilters = new Set(['branch', 'category', 'customer', 'product', 'supplier', 'representative', 'status', 'start', 'end', 'horizon', 'lead_time']);

function currentPage(role, fallback = 'home') {
  return pages.find(({ key }) => key === location.hash.slice(1) && canOpen(role, key)) || pages.find(({ key }) => key === fallback);
}

function urlFilters() {
  return Object.fromEntries([...new URLSearchParams(location.search)].filter(([key]) => pageFilters.has(key)));
}

function writeFilters() {
  const query = queryString(state.filters);
  history.replaceState(null, '', `${location.pathname}${query ? `?${query}` : ''}${location.hash}`);
}

const state = {
  language: localStorage.getItem('abo-language') === 'en' ? 'en' : 'ar', page: currentPage(), data: null, meta: null, filters: urlFilters(), tableState: {},
  more: false, loading: true, error: false, mutating: false, printRequested: false, comparison: [],
};
let controller;
let drawerRequest;
let toastTimer;
let chartsModule;
let catalogTimer;
let tableSearchTimer;

const context = () => locale(state.language);
const tr = (key) => context().translate(key);
const scoped = (url) => {
  const query = queryString(state.filters);
  return `${url}${query ? `?${query}` : ''}`;
};

function render() {
  document.documentElement.classList.toggle('presentation-mode', Boolean(state.presentation));
  document.documentElement.lang = state.language;
  document.documentElement.dir = context().index ? 'rtl' : 'ltr';
  document.title = `${state.page.name[context().index]} · ${bilingual(context(), 'ABU SITTA OS — The Living Business Intelligence System', 'أبو ستة · نظام ذكاء الأعمال الحيّ')}`;
  document.querySelector('#skip-link').textContent = tr('skip');
  const update = () => { app.innerHTML = state.session?.required && !state.session.role ? loginForm() : renderShell(state, context()); };
  if (state.transition && !state.loading && document.startViewTransition && !matchMedia('(prefers-reduced-motion: reduce)').matches) {
    state.transition = false;
    return document.startViewTransition(update).updateCallbackDone;
  } else update();
}

function renderView() {
  const main = app.querySelector('#main');
  if (main) main.innerHTML = renderMain(state, context());
  else render();
}

async function reload(refreshMeta = false) {
  if (state.session?.required && !state.session.role) return;
  writeFilters();
  controller?.abort();
  const task = new AbortController();
  controller = task;
  const needsMeta = !state.meta || refreshMeta;
  const options = { signal: task.signal };
  state.loading = true;
  state.error = false;
  if (!state.data) render();
  else app.querySelector('.data-view')?.setAttribute('aria-busy', 'true');
  const [view, metadata] = await Promise.allSettled([
    request(scoped(`/api/v1/view/${encodeURIComponent(state.page.key)}`), options), needsMeta ? request('/api/v1/meta', options) : Promise.resolve(state.meta),
  ]);
  if (task.signal.aborted) return;
  let chartRenderer = state.chartRenderer;
  let chartError = false;
  if (view.status === 'fulfilled' && view.value.charts?.length && !chartRenderer) {
    try {
      chartsModule ||= import('./charts.js');
      chartRenderer = (await chartsModule).renderChart;
    } catch { chartError = true; chartsModule = null; }
  }
  if (task.signal.aborted) return;
  state.chartRenderer = chartRenderer;
  state.chartError = chartError;
  if (metadata.status === 'fulfilled') state.meta = metadata.value;
  if (view.status === 'rejected' && view.reason.status === 401) {
    state.session = {required:true, role:null};
    state.data = state.meta = null;
    state.loading = false;
    render();
    return;
  }
  if (view.status === 'fulfilled') { state.data = view.value; state.stale = false; }
  else if (state.data?.page === state.page.key) state.stale = true;
  else { state.data = null; state.error = true; }
  state.loading = false;
  await render();
  if (task.signal.aborted) return;
  if (state.pendingTable) {
    const pending = state.pendingTable;
    state.pendingTable = null;
    jumpToTable(pending);
  }
  if (state.printRequested && state.page.key === 'executive') {
    state.printRequested = false;
    if (state.data?.source_loaded) printReport();
  }
}

function showToast(message, bad = false) {
  notice.textContent = message;
  notice.classList.toggle('bad', bad);
  notice.hidden = false;
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => { notice.hidden = true; }, 4200);
}

function renderTableContents(index) {
  const slot = document.querySelector(`#table-data-${index}`);
  if (slot) slot.innerHTML = tableData(state.data.tables[index], index, tableViewState(state, index), context());
}

function jumpToTable(table) {
  const section = document.getElementById(`table-${table}`);
  if (!section) return;
  if (drawer.open) drawer.close();
  const fold = section.closest('details');
  if (fold) fold.open = true;
  section.scrollIntoView({ behavior: 'smooth', block: 'start' });
  section.querySelector('input')?.focus({ preventScroll: true });
}

function drawerLayout(title, subtitle, content, identifierTitle = false) {
  drawer.innerHTML = `<header><div><p>${state.meta?.demo_mode ? "DEMO MODE · " : ""}${h(subtitle)}</p><h2 id="drawer-title">${identifierTitle ? `<bdi dir="ltr" data-record-code>${h(title)}</bdi>` : h(title)}</h2></div><button type="button" class="icon-button" data-action="close-drawer" aria-label="${h(tr('close'))}">${icon('close', 21)}</button></header><div class="drawer-body">${content}</div>`;
  if (!drawer.open) drawer.showModal();
  drawer.querySelector('header button').focus();
}

function detailFields(detail) {
  return Object.entries(detail).filter(([key]) => /formula|detail|coverage|exclusion|source|eligibility|definition/i.test(key));
}

function showKpi(index) {
  const kpi = state.data?.kpis?.[index];
  if (!kpi) return;
  const ctx = context();
  const title = ctx.index && kpi.label_ar ? kpi.label_ar : ctx.label(kpi.label);
  const first = state.data?.tables?.[0]?.key;
  const evidence = kpi.table || kpi.table_key || first;
  const details = Object.fromEntries(detailFields(kpi).filter(([key]) => !key.endsWith('_ar')));
  if (ctx.index && kpi.detail_ar) details.detail = kpi.detail_ar;
  drawerLayout(title, tr('metric'), `<p class="drawer-kpi">${h(ctx.format(kpi.value, kpi.unit))}</p>${detailObject(details, ctx)}${evidence ? `<button type="button" class="button secondary" data-table-jump="${h(evidence)}">${icon('arrow', 15)} ${h(tr('fullTable'))}</button>` : ''}`);
}

function identify(row, table) {
  return row.id ?? row.alert_id ?? row.issue_id ?? row.record_id ?? row.invoice_id ?? row.customer_id ?? row.supplier_id ?? row.product_id ?? row[table.key === 'tables' ? 'name' : 'key'];
}

function alertReview(row, id) {
  const chosen = String(row.review_status || row.status || 'open').toLowerCase();
  const options = ['open', 'acknowledged', 'resolved'];
  return `<form class="drawer-form" data-form="review" data-id="${h(id)}"><h3>${h(tr('review'))}</h3><label class="field"><span>${h(tr('review'))}</span><select name="status">${options.map((value) => `<option value="${value}"${value === chosen ? ' selected' : ''}>${h(tr(value))}</option>`).join('')}</select></label><label class="field"><span>${h(tr('assign'))}</span><input name="owner" maxlength="100" value="${h(row.owner || '')}"></label><label class="field"><span>${h(tr('reviewNote'))}</span><textarea name="note" rows="3" maxlength="500"></textarea></label><button type="submit" class="button primary">${icon('check', 17)} ${h(tr('saveReview'))}</button></form>`;
}

function qualityCorrection(row, id) {
  const isSafe = row.can_apply === true || row.auto_correctable === true || /^(auto[_ -]?(correctable|correction)|automatically correctable|safe)$/i.test(row.classification || '');
  const applied = /applied|resolved/i.test(row.review_status || '');
  if (!isSafe || applied) return '';
  return `<form class="drawer-form" data-form="correction" data-id="${h(id)}"><p>${h(tr('correctionText'))}</p><button type="submit" class="button primary">${icon('check', 17)} ${h(tr('apply'))}</button></form>`;
}

async function showRow(tableIndex, rowIndex) {
  const table = state.data?.tables?.[tableIndex];
  const row = table?.rows?.[rowIndex];
  if (!row) return;
  const ctx = context();
  const id = identify(row, table);
  const resource = table.resource || table.key;
  const lookup = resource === 'tables' ? (row.table || row.name || id) : id;
  const external = lookup !== undefined && lookup !== null && (allowedResources.has(resource) || resource === 'tables');
  const managed = reviewLinkForm(resource, row, state.data, ctx) || rowOperation(resource, row, state, ctx);
  const evidence = resource === 'field_profiles' ? profileEvidence(row, ctx) : '';
  const actions = resource === 'alerts' && id != null ? alertReview(row, id) : resource === 'issues' && id != null ? qualityCorrection(row, id) : '';
  const displayName = row.name || row.label || row.title || row.customer || row.field || row.description;
  const recordCode = row.invoice_number || row.number || row.reference || id;
  const title = displayName || recordCode || tr('rowDetail');
  drawerLayout(title, ctx.index && table.title_ar ? table.title_ar : ctx.label(table.title), `${rowFields(row, table.columns, ctx)}${evidence}${managed}${actions}${external ? `<div id="remote-evidence" class="remote-evidence"><p role="status">${h(tr('loading'))}</p></div>` : ''}`, !displayName && recordCode != null);
  const linkForm = drawer.querySelector('[data-form=invoice-link]');
  if (linkForm) reviewLinkComponents(linkForm, linkForm, state.data.review_choices.products, ctx);
  if (!external) return;
  drawerRequest?.abort();
  drawerRequest = new AbortController();
  const signal = drawerRequest.signal;
  const url = resource === 'tables' ? `/api/warehouse/${encodeURIComponent(lookup)}?offset=0&limit=100` : scoped(`/api/detail/${encodeURIComponent(resource)}/${encodeURIComponent(id)}`);
  try {
    const detail = await request(url, { signal });
    const slot = drawer.querySelector('#remote-evidence');
    if (!signal.aborted && slot) {
      const traces = resource === 'tables' && (detail.rows || []).some(row => row.source_position) ? `<div class="governance-links">${detail.rows.slice(0, 25).filter(row => row.source_position).map(row => `<button class="button secondary small" data-action="lineage" data-trace-table="${h(detail.table)}" data-trace-position="${h(row.source_position)}">${h(local('sourceLineage', ctx))} · <bdi dir="ltr" data-record-code>${h(row.source_position)}</bdi></button>`).join('')}</div><div id="lineage-result" aria-live="polite"></div>` : '';
      slot.innerHTML = `<h3>${h(tr('evidence'))}</h3>${traces}${detailObject(detail, context())}`;
    }
  } catch {
    const slot = drawer.querySelector('#remote-evidence');
    if (!signal.aborted && slot) slot.innerHTML = `<p>${h(tr('noDetail'))}</p>`;
  }
}

function showChartPoint(element) {
  const chart = state.data?.charts?.[Number(element.dataset.chart)];
  const row = chart?.rows?.[Number(element.dataset.point)];
  if (!row) return;
  const ctx = context();
  const value = row[chart.x];
  const title = ctx.index && chart.title_ar ? chart.title_ar : ctx.label(chart.title);
  const date = typeof value === 'string' && /^\d{4}-\d{2}-\d{2}$/.test(value);
  const datedEvidence = date && /daily/.test(chart.key || '') && state.data?.tables?.some(({key}) => key === 'invoices');
  const table = chart.table || state.data?.tables?.find(({key}) => key === 'invoices')?.key;
  drawerLayout(date ? ctx.date(value) : ctx.label(value ?? title), title, `${rowFields(row, [], ctx)}${datedEvidence ? `<button type="button" class="button secondary" data-chart-date="${h(value)}">${icon('arrow', 15)} ${h(tr('fullTable'))}</button>` : table ? `<button type="button" class="button secondary" data-table-jump="${h(table)}">${icon('arrow', 15)} ${h(tr('fullTable'))}</button>` : ''}`);
}

async function mutate(url, payload, success) {
  if (state.mutating) return false;
  state.mutating = true;
  renderView();
  const buttons = drawer.querySelectorAll('button[type=submit]');
  buttons.forEach((button) => { button.disabled = true; });
  try {
    await request(url, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(payload) });
    if (drawer.open) drawer.close();
    showToast(tr(success));
    return true;
  } catch (error) {
    showToast(url === '/api/operations' && /[\u0600-\u06ff]/.test(error.message) ? error.message : tr('errorAction'), true);
    return false;
  } finally {
    state.mutating = false;
    buttons.forEach((button) => { button.disabled = false; });
    await reload(true);
  }
}

function printReport() {
  showToast(tr('printReady'));
  const details = [...app.querySelectorAll('details:not([open])')];
  details.forEach((element) => { element.open = true; });
  try { window.print(); }
  finally { details.forEach((element) => { element.open = false; }); }
}

function exportArabicTable(table) {
  const ctx = context();
  const cell = (value, identifier = false) => {
    let text = identifier ? String(value ?? '') : arabicText(value);
    if (/^\s*[=+\-@]/.test(text) || /^[\r\n\t]/.test(text)) text = "'" + text;
    return '"' + text.replaceAll('"', '""') + '"';
  };
  const columns = table.columns;
  const header = columns.map(column => cell(fieldLabel(column, ctx), identifierField(column.key)));
  const rows = table.rows.map(row => columns.map(column => {
    const identifier = identifierField(column.key);
    const value = fieldValue(row, column, ctx);
    return cell(identifier ? fieldText(value, column, ctx) : ctx.format(value, column.unit), identifier);
  }));
  if (state.data.demo_mode) {
    header.unshift(cell('نوع البيانات'));
    for (const row of rows) row.unshift(cell('بيانات اصطناعية للعرض'));
  }
  const blob = new Blob(['\ufeff', [header, ...rows].map(row => row.join(',')).join('\r\n')], {type: 'text/csv;charset=utf-8'});
  const address = URL.createObjectURL(blob);
  const link = document.createElement('a');
  link.href = address;
  link.download = arabicText(table.title_ar || table.title) + '.csv';
  link.click();
  setTimeout(() => URL.revokeObjectURL(address), 1000);
}

async function command(action, element) {
  const workspaceAction = workspaceActions[action];
  if (workspaceAction) { await workspaceAction(element); return; }
  if (action.startsWith('operation-')) {
    const ctx = context();
    const key = action.slice('operation-'.length);
    const form = operationForm(key, state, ctx);
    if (form) drawerLayout(local(key, ctx), state.page.name[ctx.index], form);
    return;
  }
  if (action === 'lineage') {
    const target = drawer.querySelector('#lineage-result');
    if (!target) return;
    target.textContent = tr('loading');
    try {
      const qs = new URLSearchParams({ position: element.dataset.tracePosition });
      const result = await request(`/api/lineage/${encodeURIComponent(element.dataset.traceTable)}?${qs}`);
      const ctx = context();
      target.innerHTML = `<h3>${h(local('sourceProjection', ctx))}</h3>${detailObject(result.payload, ctx)}<h3>${h(local('changeList', ctx))}</h3>${detailObject(result.changes, ctx)}`;
    } catch { target.textContent = tr('noDetail'); }
    return;
  }
  if (action === 'copilot') {
    const target = document.getElementById('copilot-result');
    const selected = document.getElementById('copilot-intent')?.value;
    if (!target || !selected) return;
    const button = app.querySelector('[data-action="copilot"]');
    button.disabled = true;
    target.textContent = tr('loading');
    try {
      const params = new URLSearchParams(queryString(state.filters));
      params.set('intent', selected); params.set('language', state.language);
      if (selected === 'lineage') {
        const entity = document.querySelector('#copilot-entity')?.value.trim();
        const position = document.querySelector('#copilot-position')?.value.trim();
        if (entity) params.set('entity', entity);
        if (position) params.set('position', position);
      }
      const result = await request(`/api/copilot?${params}`);
      const ctx = context();
      if (!target.isConnected) return;
      target.innerHTML = `<p><strong>${h(result.answer)}</strong></p><p>${h(result.scope.start || '—')} — ${h(result.scope.end || '—')}</p><dl>${result.metrics.map(m=>`<div><dt>${h(m.label)}</dt><dd>${h(ctx.format(m.value,m.unit))}</dd></div>`).join('')}</dl>${result.evidence_rows?.length ? `<div class="table-scroll"><table><thead><tr>${result.evidence_columns.map(c => `<th>${fieldHeading(c, ctx)}</th>`).join('')}</tr></thead><tbody>${result.evidence_rows.map(row => `<tr>${result.evidence_columns.map(c => `<td>${statusCell(fieldValue(row, c, ctx), c, ctx)}</td>`).join('')}</tr>`).join('')}</tbody></table></div>` : ''}${result.limitations.map(n=>`<p>${h(n)}</p>`).join('')}<a href="#${h(result.page)}">${ctx.index ? 'فتح التقرير الداعم' : 'Open supporting report'}</a>`;
    } catch { target.textContent = tr('errorText'); }
    finally { button.disabled = false; }
    return;
  }
  if (action === 'export-arabic') {
    const table = state.data?.tables?.[Number(element.dataset.exportTable)];
    if (table?.exportable !== false && table) exportArabicTable(table);
    return;
  }
  if (action === 'more') {
    state.more = !state.more;
    renderView();
    app.querySelector('[data-action=more]')?.focus();
  }
  if (action === 'clear') {
    state.filters = {};
    state.catalogPage = 0;
    state.tableState = {};
    state.data = null;
    renderView();
    await reload();
  }
  if (action === 'retry') await (state.session ? reload(true) : bootstrap());
  if (action === 'etl') await runPipeline();
  if (action === 'close-drawer') drawer.close();
  if (action === 'print') printReport();
  if (action === 'presentation') {
    state.presentation = !state.presentation;
    render();
    app.querySelector('[data-action=presentation]')?.focus();
  }
  if (action === 'print-executive') {
    state.printRequested = true;
    location.hash = 'executive';
  }
}

function onClick(event) {
  const element = event.target.closest('[data-action], [data-page], [data-kpi], [data-chart-date], [data-chart], [data-sort], [data-page-table], [data-row], [data-table-jump]');
  if (!element || element.disabled) return;
  const data = element.dataset;
  if (data.action) { if (element.tagName === 'A') event.preventDefault(); void command(data.action, element); return; }
  if (data.page && data.page === state.page.key) {
    if (location.hash !== `#${data.page}`) location.hash = data.page;
  }
  if (data.kpi !== undefined) showKpi(Number(data.kpi));
  if (data.chart !== undefined) showChartPoint(element);
  if (data.chartDate) {
    state.filters.start = data.chartDate;
    state.filters.end = data.chartDate;
    state.data = null;
    drawer.close();
    void reload().then(() => jumpToTable('invoices'));
  }
  if (data.row !== undefined) void showRow(Number(data.table), Number(data.row));
  if (data.tableJump) jumpToTable(data.tableJump);
  if (data.sort) {
    const index = Number(data.table);
    const view = tableViewState(state, index);
    view.direction = view.sort === data.sort ? -view.direction : 1;
    view.sort = data.sort;
    view.page = 0;
    renderTableContents(index);
    document.getElementById(`table-data-${index}`)?.querySelector(`[data-sort="${CSS.escape(data.sort)}"]`)?.focus();
  }
  if (data.pageTable !== undefined) {
    const index = Number(data.pageTable);
    const view = tableViewState(state, index);
    view.page += Number(data.delta);
    renderTableContents(index);
    (document.querySelector(`#table-data-${index} [data-delta="${data.delta}"]:not(:disabled)`) || document.querySelector(`#table-data-${index} [data-delta]:not(:disabled)`))?.focus();
  }
}

app.addEventListener('click', onClick);
app.addEventListener('load', event => {
  if (event.target.matches?.('img[data-cover]')) event.target.classList.add('loaded');
}, true);

function navigate(page, filters = state.filters, evidence = null) {
  if (!canOpen(state.session?.role, page)) return;
  state.filters = filters;
  if (Object.values(filters).some(Boolean)) state.scopeOpen = true;
  state.pendingTable = evidence;
  state.tableState = {};
  writeFilters();
  if (drawer.open) drawer.close();
  if (state.page.key === page) {
    state.data = null;
    void reload();
  } else location.hash = page;
}

function updateCatalog() {
  const target = document.querySelector('#catalog-results');
  if (target && state.data?.products) target.innerHTML = catalogResults(state, context());
}

function swipeStory(delta) {
  const track = document.querySelector('.story-track');
  if (!track) return;
  const width = track.firstElementChild?.getBoundingClientRect().width || track.clientWidth;
  track.scrollBy({ left: delta * (width + 16) * (context().index ? -1 : 1),
    behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'instant' : 'smooth' });
}

async function ask(question) {
  if (state.asking || !question.trim()) return;
  state.chat ||= [];
  const prior = [...state.chat].reverse().find(turn => turn.result?.intent)?.result.intent;
  const turn = { question: question.trim(), filters: {...state.filters} };
  state.chat = [...state.chat.slice(-11), turn];
  state.asking = true;
  const target = document.querySelector('#conversation');
  const button = document.querySelector('#ask-form button');
  if (button) button.disabled = true;
  if (target) target.innerHTML = conversation(state, context());
  try {
    const query = new URLSearchParams(queryString(turn.filters));
    query.set('question', turn.question);
    query.set('language', state.language);
    if (prior) query.set('prior', prior);
    turn.result = await request(`/api/v1/copilot?${query}`);
  } catch { turn.error = true; }
  finally {
    state.asking = false;
    if (button) button.disabled = false;
    if (target?.isConnected) target.innerHTML = conversation(state, context());
  }
}

function jsonRequest(url, body) {
  return request(url, {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(body)});
}

async function runPipeline() {
  if (state.mutating) return;
  state.mutating = true;
  renderView();
  showToast(tr('etlRunning'));
  try {
    let job = await jsonRequest('/api/v1/etl/jobs', {});
    while (job.status === 'running') {
      await new Promise(resolve => window.setTimeout(resolve, 1200));
      job = await request('/api/v1/etl/jobs');
    }
    showToast(tr(job.status === 'failed' ? 'errorAction' : 'etlSuccess'), job.status === 'failed');
    await reload(true);
  } catch { showToast(tr('errorAction'), true); }
  finally { state.mutating = false; render(); }
}

const workspaceActions = {
  language: () => {
    state.language = context().index ? 'en' : 'ar';
    localStorage.setItem('abo-language', state.language);
    if (drawer.open) drawer.close();
    render();
    app.querySelector('[data-action=language]')?.focus();
  },
  logout: async () => {
    try { await jsonRequest('/api/v1/session/logout', {}); }
    catch { showToast(tr('errorAction'), true); return; }
    state.data = state.meta = null;
    state.session.role = null;
    state.chat = [];
    state.studio = {};
    render();
  },
  'story-prev': () => swipeStory(-1),
  'ops-branch': (button) => navigate('sales', {...state.filters, branch: button.dataset.branch}, 'invoices'),
  'story-next': () => swipeStory(1),
  'story-evidence': (button) => {
    const story = state.data.stories[Number(button.dataset.story)];
    if (!story) return;
    const filters = {...state.filters};
    if (story.subject?.id) filters.category = story.subject.id;
    navigate(story.page, filters, story.table);
  },
  department: (button) => navigate('catalog', {...state.filters, category: button.dataset.category, product: ''}),
  'department-sales': (button) => navigate('sales', {...state.filters, category: button.dataset.category, product: ''}, 'invoices'),
  'catalog-prev': () => { state.catalogPage--; updateCatalog(); },
  'catalog-next': () => { state.catalogPage = (state.catalogPage || 0) + 1; updateCatalog(); },
  'decisions-more': () => { state.decisionLimit = (state.decisionLimit || 12) + 12; renderView(); },
  'invoice-evidence': async (button) => {
    const ctx = context();
    try {
      const result = await request(scoped(`/api/v1/detail/invoices/${encodeURIComponent(button.dataset.id)}`));
      drawerLayout(bilingual(ctx, 'Invoice evidence', 'دليل الفاتورة'), state.page.name[ctx.index], detailObject(result, ctx));
    } catch { showToast(tr('noDetail'), true); }
  },
  'product-evidence': (button) => {
    const row = state.data.products.find(item => item.id === button.dataset.product);
    if (!row) return;
    const ctx = context();
    drawerLayout(ctx.label(row.name), bilingual(ctx, 'Catalog record', 'سجل الصنف'), detailObject({
      category: ctx.index ? row.category_ar : row.category, sku: row.sku, quantity: row.quantity,
      sales: ctx.format(row.sales, 'EGP'), stock_days: row.coverage_days, reorder_quantity: row.reorder_quantity,
      reference_value: ctx.format(row.reference_value, 'EGP'), snapshot_date: ctx.date(row.snapshot_date)
    }, ctx) + `<div class="editorial-actions">${canOpen(state.session?.role,'dna')?`<button class="button secondary" data-set="openDNA" data-value="${h(row.id)}">${ctx.index?'بصمة الصنف':'Product DNA'}</button>`:''}${pageLink('inventory', bilingual(ctx, 'Open stock evidence', 'افتح سجلات المخزون'), `data-action="product-stock" data-product="${h(row.id)}"`)}
    ${canOpen(state.session?.role, 'sales') ? pageLink('sales', bilingual(ctx, 'Open linked transactions', 'افتح معاملات الصنف'), `data-action="product-sales" data-product="${h(row.id)}"`) : ''}</div>`);
  },
  'product-stock': (button) => navigate('inventory', {...state.filters, product: button.dataset.product}, 'stock'),
  'product-sales': (button) => navigate('sales', {...state.filters, product: button.dataset.product}, 'invoices'),
  'decision-review': async (button) => {
    const row = state.data.decisions.find(item => item.id === button.dataset.id);
    if (!row) return;
    const ctx = context();
    try {
      const result = await request(scoped(`/api/v1/decisions/${encodeURIComponent(row.id)}`));
      drawerLayout(ctx.label(row.subject), bilingual(ctx, 'Decision evidence', 'أدلة القرار'),
        decisionForm(row, result.events, ctx, ['owner','manager'].includes(state.session?.role)));
    } catch { showToast(tr('noDetail'), true); }
  },
  'ask-suggestion': (button) => ask(button.dataset.question),
  'chat-evidence': (button) => navigate(button.hash.slice(1), JSON.parse(button.dataset.filters), button.dataset.target),
};

drawer.addEventListener('click', event => {
  const link = event.target.closest('a[data-action^="product-"]');
  if (!link) return;
  event.preventDefault();
  void command(link.dataset.action, link);
});

function loginForm() {
  const ctx = context();
  const t = (en, ar) => bilingual(ctx, en, ar);
  return `<main class="signin"><form id="login-form" class="card"><h1>${h(t('Sign in to Abo Setta', 'تسجيل الدخول إلى أبو ستة'))}</h1>
    <label class="field"><span>${h(t('Username', 'اسم المستخدم'))}</span><input name="username" autocomplete="username" required maxlength="80"></label>
    <label class="field"><span>${h(t('Password', 'كلمة المرور'))}</span><input name="password" type="password" autocomplete="current-password" required maxlength="256"></label>
    <p id="login-error" role="alert" hidden>${h(t('Sign-in failed.', 'تعذر تسجيل الدخول.'))}</p>
    <button type="submit" class="button primary">${h(t('Sign in', 'دخول'))}</button>
    <button type="button" data-action="language" class="button subtle">${h(t('العربية', 'الواجهة الإنجليزية'))}</button></form></main>`;
}

async function bootstrap() {
  try {
    state.session = await request('/api/v1/session');
    state.defaultPage = {manager:'store', technical:'quality'}[state.session.role] || 'home';
    state.page = currentPage(state.session.role, state.defaultPage);
    if (state.session.required && !state.session.role) { render(); return; }
    if (location.hash && location.hash.slice(1) !== state.page.key) location.hash = state.page.key;
  } catch {
    state.error = true;
    render();
    return;
  }
  await reload(true);
}

app.addEventListener('submit', async event => {
  if (event.target.id === 'ask-form') {
    event.preventDefault();
    const input = event.target.elements.question;
    void ask(input.value);
    input.value = '';
  }
  if (event.target.id === 'login-form') {
    event.preventDefault();
    const form = event.target;
    const button = form.querySelector('[type=submit]');
    button.disabled = true;
    try {
      await jsonRequest('/api/v1/session/login', Object.fromEntries(new FormData(form)));
      await bootstrap();
    } catch {
      form.querySelector('#login-error').hidden = false;
    } finally { button.disabled = false; }
  }
});
drawer.addEventListener('click', onClick);
drawer.addEventListener('click', (event) => {
  if (event.target !== drawer) return;
  const rect = drawer.getBoundingClientRect();
  if (event.clientX < rect.left || event.clientX > rect.right || event.clientY < rect.top || event.clientY > rect.bottom) drawer.close();
});
drawer.addEventListener('close', () => drawerRequest?.abort());

drawer.addEventListener('submit', (event) => {
  if (!event.target.dataset.form) return;
  event.preventDefault();
  const { form, id } = event.target.dataset;
  if (form === 'review') {
    const payload = Object.fromEntries(new FormData(event.target));
    void mutate(scoped(`/api/alerts/${encodeURIComponent(id)}/review`), payload, 'reviewSaved');
  }
  if (form === 'operations') void mutate('/api/operations', operationPayload(event.target, state), 'operationsSaved');
  if (form === 'invoice-link') void mutate('/api/operations', reviewLinkPayload(event.target, state.data.snapshot), 'operationsSaved');
  if (form === 'decision') {
    const fields = new FormData(event.target);
    void mutate(scoped(`/api/v1/decisions/${encodeURIComponent(id)}`), {
      state: fields.get('state'), note: fields.get('note'), confirmed: true,
      assumption: fields.get('assumption') || '', proposal: fields.get('proposal') || '',
      expected: fields.get('expected') || null, actual: fields.get('actual') || null,
      expected_revision: Number(event.target.dataset.revision), data_version: state.data.data_version,
    }, 'operationsSaved');
  }
  if (form === 'correction') void mutate(`/api/quality/${encodeURIComponent(id)}/apply`, {}, 'correctionSaved');
});

drawer.addEventListener('click', (event) => {
  const target = event.target.closest('[data-component-add], [data-component-remove]');
  if (target) reviewLinkComponents(target.form, target, state.data.review_choices.products, context());
});

drawer.addEventListener('input', (event) => {
  if (event.target.closest('[data-review-components]')) reviewLinkComponents(event.target.form, event.target, state.data.review_choices.products, context());
});

drawer.addEventListener('change', (event) => {
  if (event.target.matches('[data-link-role]')) reviewLinkRole(event.target);
  if (event.target.matches('[data-review-status]')) {
    const canonical = event.target.form.querySelector('[data-canonical]');
    if (canonical) {
      canonical.closest('label').hidden = event.target.value !== 'approve_alias';
      canonical.hidden = canonical.closest('label').hidden;
      canonical.required = !canonical.hidden;
    }
  }
  if (!event.target.matches('[data-taxonomy-category]')) return;
  const child = event.target.form.elements.subcategory;
  child.innerHTML = subcategoryOptions(state.data?.taxonomy_options, event.target.value, '', context());
});

app.addEventListener('change', (event) => {
  if (event.target.id === 'copilot-intent') {
    document.getElementById('copilot-lineage').hidden = event.target.value !== 'lineage';
    return;
  }
  if (event.target.matches('[data-heatmap]')) {
    state.profileCollection = event.target.value;
    document.getElementById('missing-heatmap').outerHTML = heatmap(state, context());
    document.querySelector('[data-heatmap]')?.focus();
    return;
  }
  const reviewTable = event.target.dataset.invoiceReviewFilter;
  if (reviewTable !== undefined) {
    const index = Number(reviewTable);
    const view = tableViewState(state, index);
    view.reviewKind = event.target.value;
    view.page = 0;
    renderTableContents(index);
    return;
  }
  const compare = event.target.dataset.compare;
  if (compare !== undefined) {
    state.comparison[Number(compare)] = event.target.value;
    renderView();
    app.querySelector(`[data-compare="${compare}"]`)?.focus();
    return;
  }
  const key = event.target.dataset.filter;
  if (!pageFilters.has(key)) return;
  const dateField = ['start', 'end'].includes(key);
  const input = dateField ? westernDigits(event.target.value).trim().replaceAll('/', '-') : event.target.value;
  if (dateField && input && !/^\d{4}-\d{2}-\d{2}$/.test(input)) {
    event.target.value = arabicText(state.filters[key] || '');
    showToast('اكتب التاريخ بالترتيب سنة ثم شهر ثم يوم.', true);
    return;
  }
  const next = { ...state.filters, [key]: input };
  if (next.start && next.end && next.start > next.end) {
    event.target.value = dateField ? arabicText(state.filters[key] || '') : state.filters[key] || '';
    showToast(tr('rangeError'), true);
    return;
  }
  state.filters = next;
  state.catalogPage = 0;
  state.tableState = {};
  state.data = null;
  void reload();
});

app.addEventListener('input', (event) => {
  if (event.target.id === 'catalog-search') {
    state.catalogSearch = event.target.value;
    state.catalogPage = 0;
    clearTimeout(catalogTimer);
    catalogTimer = setTimeout(updateCatalog, 100);
    return;
  }
  if (event.target.dataset.search === undefined) return;
  const index = Number(event.target.dataset.search);
  const view = tableViewState(state, index);
  view.search = event.target.value;
  view.page = 0;
  clearTimeout(tableSearchTimer);
  tableSearchTimer = setTimeout(() => { if (event.target.isConnected) renderTableContents(index); }, 100);
});

app.addEventListener('keydown', (event) => {
  if (event.key === 'Escape' && state.presentation) void command('presentation');
  const point = event.target.closest('.plot-hot');
  if (point && (event.key === 'Enter' || event.key === ' ')) {
    event.preventDefault();
    showChartPoint(point);
  }
});

async function displayTooltip(event) {
  const point = event.target.closest('.plot-hot');
  if (!point || event.relatedTarget?.closest?.('.plot-hot') === point) return;
  chartsModule ||= import('./charts.js');
  const { chartTooltip } = await chartsModule;
  if (point.isConnected) chartTooltip(point, state.data?.charts?.[Number(point.dataset.chart)], context());
}

function hideTooltip(event) {
  const point = event.target.closest('.plot-hot');
  if (!point || event.relatedTarget?.closest?.('.plot-hot') === point) return;
  const tooltip = point.closest('.line-chart')?.querySelector('.chart-tooltip');
  if (tooltip) tooltip.hidden = true;
}

app.addEventListener('focusin', displayTooltip);
app.addEventListener('pointerover', displayTooltip);
app.addEventListener('focusout', hideTooltip);
app.addEventListener('pointerout', hideTooltip);

document.querySelector('#skip-link').addEventListener('click', (event) => {
  event.preventDefault();
  app.querySelector('#main')?.focus();
});

window.addEventListener('hashchange', () => {
  state.presentation = false;
  const next = currentPage(state.session?.role, state.defaultPage);
  if (next === state.page) return;
  if (drawer.open) drawer.close();
  state.page = next;
  if(next.key!=='timeline') delete state.studio.point;
  state.stale = false;
  state.catalogPage = 0;
  state.data = null;
  state.tableState = {};
  window.scrollTo(0, 0);
  state.transition = true;
  void reload().then(() => app.querySelector('#main')?.focus({ preventScroll: true }));
});


for (const root of [app, drawer]) {
  root.addEventListener('invalid', (event) => {
    const field = event.target;
    if (!field.setCustomValidity) return;
    if (field.validity.valueMissing) field.setCustomValidity('أكمل الحقل المطلوب.');
    else if (field.validity.tooShort) field.setCustomValidity('اكتب تفاصيل أكتر في الحقل.');
    else if (!field.validity.customError) field.setCustomValidity('راجع القيمة المكتوبة في الحقل.');
  }, true);
  const clearValidation = (event) => event.target.setCustomValidity?.('');
  root.addEventListener('input', clearValidation);
  root.addEventListener('change', clearValidation);
}
connectStudio(app,drawer,state,render,renderView,reload,navigate);
keepArabic(app, drawer, notice);

void bootstrap();
window.setInterval(async () => {
  if (document.hidden || state.loading || state.mutating || drawer.open || !state.session?.role) return;
  try {
    const next = await request('/api/v1/freshness');
    if (state.stale || state.error || next.data_version !== state.meta?.data_version) await reload(true);
  } catch {
    if (state.data && !state.stale) {
      state.stale = true;
      renderView();
    }
  }
}, 30000);
