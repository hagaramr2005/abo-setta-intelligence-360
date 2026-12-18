import { escapeHtml as h, pages, studioPages } from './content.js';
import { studioView } from './studio.js';
import { icon } from './icons.js';
import { governanceControls } from './governance.js';
import { reviewFilter } from './invoice_review.js?v=os1';
import { bilingual, renderCommerce, workspace } from './commerce.js?v=os1';
import { aboSettaLogo } from './assets.js';
import { amount, operatingWorkspace } from './operations_workspace.js?v=20261218-brand';

const optionFilters = [
  ['branch', 'branches'], ['category', 'categories'], ['customer', 'customers'], ['product', 'products'],
  ['supplier', 'suppliers'], ['representative', 'representatives'], ['status', 'statuses'],
];
const navigationGroups = [
  ['studio', studioPages.map(page => page.key)],
  ['work', ['home', 'executive', 'decisions', 'assistant']],
  ['trade', ['sales', 'finance', 'suppliers', 'customers', 'inventory', 'store', 'catalog', 'representatives', 'forecast', 'intelligence', 'actions']],
  ['governance', ['invoice_review', 'quality', 'taxonomy', 'reports', 'engineering', 'profiling', 'etl', 'warehouse']],
];
const rolePages = {manager: ['store', 'catalog', 'decisions', 'inventory', 'actions', 'taxonomy'], technical: ['quality','etl','warehouse','engineering','profiling'], analyst: pages.map(page => page.key).filter(key => !['decisions','invoice_review','quality','etl','warehouse','engineering','profiling','memory','experiments'].includes(key))};
export const canOpen = (role, key) => !rolePages[role] || rolePages[role].includes(key);
const operational = new Set(['quality', 'etl', 'warehouse', 'engineering', 'profiling', 'invoice_review']);

export function renderShell(state, ctx) {
  const t = ctx.translate;
  const selection = state.meta?.source_loaded ?? state.data?.source_loaded;
  const status = state.error ? 'unavailable' : selection === true ? 'connected' : selection === false ? 'unconnected' : 'connecting';
  const ar = ctx.index;
  const permitted = key => canOpen(state.session?.role, key);
  const link = (key, label, symbol) => {
    const page = pages.find(item => item.key === key);
    if (!page || !permitted(key)) return '';
    return `<a href="#${key}" data-page="${key}" ${state.page.key === key ? 'aria-current="page"' : ''}>${icon(symbol || page.icon,19)}<span>${h(label || page.name[ar])}</span></a>`;
  };
  const pins = state.pins || [];
  const shortcuts = [...new Set([state.defaultPage || 'home', ...pins,'universe','timeline','twin','assistant','inventory','catalog','etl','warehouse','engineering','profiling'])].filter(permitted).slice(0,5);
  const sections = navigationGroups.map(([group, keys]) => {
    const entries = keys.filter(permitted).map(key => {
      const page = pages.find(p => p.key === key);
      const pinned = pins.includes(key);
      return `<div class="command-row" data-searchable="${h(page.name.join(' ')+' '+key)}">${link(key)}<button data-pin="${key}" aria-pressed="${pinned}" aria-label="${ar?'تثبيت':'Pin'} ${h(page.name[ar])}">${pinned?'★':'☆'}</button></div>`;
    });
    return entries.length ? `<section><h3>${group === 'studio' ? (ar?'مساحات الاستكشاف':'Studios') : h(t(group))}</h3>${entries.join('')}</section>` : '';
  }).join('');
  const filterable = !operational.has(state.page.key) && !['memory','experiments'].includes(state.page.key);
  return `<div class="shell" data-route="${state.page.key}">
    <div class="surface">
      <header class="mast">
        <a class="brand" href="#${state.defaultPage || 'home'}">${aboSettaLogo()}<span class="brand-names"><strong>${ar?'أبو ستة':'ABU SITTA OS'}</strong><small>${ar?'نظام ذكاء الأعمال الحيّ':'The Living Business Intelligence System'}</small></span></a>
        <button class="palette-key" data-palette aria-label="${ar?'بحث وتنقل':'Search and navigate'}">${icon('search',18)}<span>${ar?'ابحث عن مساحة أو تقرير':'Find a space or report'}</span><kbd>/</kbd></button>
        <div class="tools"><span class="source-state ${status}" title="${h(t('sourceFoot'))}"><i></i>${h(t(status))}</span>
        ${filterable?`<button data-scope aria-expanded="${!!state.scopeOpen}">${icon('filter',17)}<span>${ar?'تصفية':'Filters'}${Object.values(state.filters).filter(Boolean).length?' •':''}</span></button>`:''}
        <button data-action="language" class="lang-button">${icon('globe',16)} ${ar?'الإنجليزية':'العربية'}</button>
        ${state.session?.required ? `<button data-action="logout">${ar?'خروج':'Sign out'}</button>` : ''}</div>
      </header>
      <main class="main" id="main" tabindex="-1">${renderMain(state, ctx)}</main>
    </div>
    <nav class="dock" aria-label="${h(t('navigation'))}">${shortcuts.map(key=>link(key,key==='home'?(ar?'الرئيسية':'Home'):null)).join('')}<button data-palette>${icon('dashboard',18)}<span>${ar?'كل المساحات':'All spaces'}</span></button></nav>
    <dialog id="palette" aria-label="${ar?'كل المساحات':'All spaces'}"><div class="find">${icon('search')}<input type="search" placeholder="${ar?'ابحث في المساحات والتقارير':'Search spaces and reports'}" aria-label="${ar?'بحث':'Search'}"><button data-dismiss aria-label="${h(t('close'))}">${icon('close')}</button></div>
    <div class="choices">${sections}</div><p>${ar?'ثبّت بالنجمة حتى أربع مساحات في الشريط العائم.':'Star up to four spaces to pin them to your dock.'}</p></dialog>
  </div>`;
}

function selectOptions(name, key, state, ctx) {
  const filterOptions = state.meta?.filters?.[key] || [];
  return filterOptions.map((item) => {
    const value = item.value ?? item.id ?? item;
    const label = (ctx.index && item.label_ar) || item.label || item.name || value;
    return `<option value="${h(value)}"${String(value) === state.filters[name] ? ' selected' : ''}>${h(ctx.label(label))}</option>`;
  }).join('');
}

function selectFilter(name, key, state, ctx) {
  const t = ctx.translate;
  return `<label class="field"><span>${h(t(name))}</span><select name="${name}" data-filter="${name}"><option value="">${h(t(name === 'branch' ? 'allBranches' : 'all'))}</option>${selectOptions(name, key, state, ctx)}</select></label>`;
}

function filterPanel(state, ctx) {
  const t = ctx.translate;
  if (operational.has(state.page.key)) return '';
  const query = state.filters;
  const count = Object.keys(query).filter((key) => query[key] && !['horizon', 'lead_time'].includes(key)).length;
  const active = optionFilters.filter(([key]) => query[key]).map(([key, collection]) => {
    const selection = (state.meta?.filters?.[collection] || []).find(item => String(item.value ?? item.id ?? item) === query[key]);
    const label = (ctx.index && selection?.label_ar) || selection?.label || selection?.name || query[key];
    return `<span class="scope-pill">${h(t(key))} <strong>${h(ctx.label(label))}</strong></span>`;
  });
  return `<section class="filters${state.more ? ' expanded' : ''}" aria-label="${h(t('scope'))}">
    <div class="filter-top"><div class="filter-caption"><span class="filter-icon">${icon('filter', 19)}</span><strong>${h(t('filters'))}</strong>${count ? `<span class="filter-count">${ctx.format(count)}</span>` : ''}</div>
    <div class="filter-controls"><label class="field"><span>${h(t('from'))}</span><input type="text" dir="ltr" inputmode="numeric" name="start" maxlength="10" placeholder="${h(bilingual(ctx, 'Year-month-day', 'سنة-شهر-يوم'))}" data-filter="start" value="${h(ctx.label(query.start || ''))}"></label>
    <label class="field"><span>${h(t('to'))}</span><input type="text" dir="ltr" inputmode="numeric" name="end" maxlength="10" placeholder="${h(bilingual(ctx, 'Year-month-day', 'سنة-شهر-يوم'))}" data-filter="end" value="${h(ctx.label(query.end || ''))}"></label>
    ${selectFilter(...optionFilters[0], state, ctx)}</div>
    <div class="filter-buttons"><button type="button" class="button secondary small" data-action="more" aria-expanded="${state.more}">${icon(state.more ? 'close' : 'filter', 14)}<span>${h(t(state.more ? 'fewer' : 'more'))}</span></button>${count ? `<button type="button" class="button subtle small" data-action="clear">${h(t('clear'))}</button>` : ''}</div></div>
    ${active.length ? `<div class="scope-pills" aria-label="${h(bilingual(ctx, 'Active selections', 'المرشحات المختارة'))}">${active.join('')}</div>` : ''}
    ${query.category || query.product ? `<p class="scope-caption">${h(bilingual(ctx, 'Item amounts are scoped. Whole invoice totals remain reference evidence.', 'القيم حسب البنود المختارة. إجمالي المستند الكامل ظاهر للرجوع إليه.'))}</p>` : ''}
    ${state.more ? `<div class="filter-expanded">${optionFilters.slice(1).filter(([, key]) => state.meta?.filters?.[key]?.length).map(([name, key]) => selectFilter(name, key, state, ctx)).join('')}</div>` : ''}
  </section>`;
}

function pageControls(state, ctx) {
  const t = ctx.translate;
  if (state.page.key === 'forecast' || state.page.key === 'inventory') {
    const options = (values, selected) => values.map((value) => `<option value="${value}"${value === Number(selected) ? ' selected' : ''}>${h(ctx.format(value, 'days'))}</option>`).join('');
    return `<section class="scenario-controls card" aria-label="${h(t('scope'))}">${state.page.key === 'forecast' ? `<label class="field"><span>${h(t('forecastHorizon'))}</span><select data-filter="horizon">${options([7, 14, 21, 28, 30], state.filters.horizon || 7)}</select></label>` : `<label class="field"><span>${h(t('supplierLead'))}</span><select data-filter="lead_time">${options([3, 5, 7, 10, 14, 21, 30], state.filters.lead_time || 14)}</select></label>`}</section>`;
  }
  if (state.page.key === 'etl') {
    const stages = ['raw', 'staging', 'validation', 'model', 'warehouse', 'analytics'];
    const icons = ['reports', 'lines', 'quality', 'etl', 'warehouse', 'dashboard'];
    return `<section class="card pipeline"><header class="card-heading"><h2>${h(t('pipeline'))}</h2></header><ol>${stages.map((stage, i) => `<li><span>${icon(icons[i], 18)}</span>${h(t(stage))}</li>`).join('')}</ol></section>`;
  }
  return '';
}

function kpiIcon(key, index) {
  if (/margin|profit|revenue|cash|paid|purchas|spend|discount|expense|receivable|balance|value|sales/.test(key)) return 'finance';
  if (/customer|representative/.test(key)) return 'customers';
  if (/inventor|stock|unit/.test(key)) return 'inventory';
  if (/quality|valid|uniqu|integrity/.test(key)) return 'quality';
  if (/order|invoice/.test(key)) return 'basket';
  return ['trend', 'basket', 'finance', 'inventory', 'actions', 'quality'][index % 6];
}

function kpiGrid(kpis, ctx, offset = 0) {
  if (!kpis?.length) return '';
  const chosen = Math.max(0, kpis.findIndex(kpi => kpi.key === 'revenue'));
  const renderMetric = (kpi, index, primary = false) => {
    const label = ctx.index && kpi.label_ar ? kpi.label_ar : ctx.label(kpi.label);
    const value = ctx.format(kpi.value, kpi.unit);
    const detail = kpi.delta == null ? '' : `<span class="kpi-change ${kpi.delta < 0 ? 'negative' : 'positive'}">${amount(ctx,kpi.delta,'%')}</span>`;
    return `<button class="report-measure ${primary ? 'report-measure-primary' : ''}" type="button" data-kpi="${index + offset}" aria-label="${h(`${label}: ${value}. ${ctx.translate('evidence')}`)}">
      ${primary ? `<span class="report-measure-icon">${icon(kpiIcon(kpi.key || '', index), 23)}</span>` : ''}
      <span class="report-measure-label">${h(label)}</span><strong>${amount(ctx,kpi.value,kpi.unit)}</strong>${detail}${icon('arrow',14)}
    </button>`;
  };
  return `<div class="report-measures">${renderMetric(kpis[chosen], chosen, true)}<div class="report-measures-list">${kpis.map((kpi,index) => index === chosen ? '' : renderMetric(kpi,index)).join('')}</div></div>`;
}

export function tableViewState(state, index) {
  const table = state.data.tables[index];
  return state.tableState[table.key] ||= { search: '', sort: '', direction: 1, page: 0 };
}

export function identifierField(key) {
  const name = String(key ?? '').replace(/([a-z\d])([A-Z])/g, '$1_$2').toLowerCase();
  return /(^|_)(ids?|skus?|codes?|numbers?|keys?|references?|fingerprints?|checksums?|hashes?|identifiers?)$/.test(name) || name === 'source_position';
}

export function fieldLabel(column, ctx) {
  if (identifierField(column.key)) {
    const source = /[A-Za-z]/.test(column.label || '') ? column.label : column.key;
    return String(source).replace(/([a-z\d])([A-Z])/g, '$1 $2').replaceAll('_', ' ')
      .replace(/\b[a-z]+\b/gi, word => /^(ids?|skus?)$/i.test(word) ? word.toUpperCase() : word.charAt(0).toUpperCase() + word.slice(1));
  }
  return ctx.index && column.label_ar ? column.label_ar : ctx.label(column.label);
}

export function fieldHeading(column, ctx) {
  const label = h(fieldLabel(column, ctx));
  return identifierField(column.key) ? `<bdi dir="ltr" data-record-code>${label}</bdi>` : label;
}

export function fieldValue(row, column, ctx) {
  if (identifierField(column.key)) return row[column.key];
  return ctx?.index && row[column.key + '_ar'] != null ? row[column.key + '_ar'] : row[column.key];
}

export function fieldText(value, column, ctx) {
  if (identifierField(column.key) && value != null && value !== '') {
    if (Array.isArray(value)) return value.map(item => typeof item === 'object' ? JSON.stringify(item) : String(item)).join(', ');
    return typeof value === 'object' ? JSON.stringify(value) : String(value);
  }
  if (Array.isArray(value)) return value.map((item) => typeof item === 'object' ? JSON.stringify(item) : item).join(', ');
  if (value && typeof value === 'object') return JSON.stringify(value);
  if (value && (column.unit === 'date' || column.format === 'date' ||
      (/(^|_)date$/.test(column.key) && /^\d{4}-\d{2}-\d{2}$/.test(String(value))))) return ctx.date(value);
  return ctx.format(value, column.unit || column.format || (column.key === 'percent' ? '%' : ''));
}

export function tablePage(table, view, ctx) {
  const size = 10;
  const search = view.search.trim().toLocaleLowerCase();
  const localizedSearch = ctx.label(search).toLocaleLowerCase();
  const source = table.rows || [];
  const visible = source.map((row, index) => ({ row, index })).filter(({row}) => {
    if (view.reviewKind && row.kind !== view.reviewKind) return false;
    return !search || table.columns.some(column =>
      String(row[column.key] ?? '').toLocaleLowerCase().includes(search) ||
      String(fieldText(fieldValue(row, column, ctx), column, ctx)).toLocaleLowerCase().includes(localizedSearch));
  });
  if (view.sort) visible.sort((a, b) => {
    const left = a.row[view.sort];
    const right = b.row[view.sort];
    if (left == null) return right == null ? 0 : 1;
    if (right == null) return -1;
    return view.direction * (typeof left === 'number' && typeof right === 'number' ? left - right : String(left).localeCompare(String(right), undefined, {numeric: true}));
  });
  const pages = Math.max(1, Math.ceil(visible.length / size));
  view.page = Math.min(view.page, pages - 1);
  return {rows: visible.slice(view.page * size, view.page * size + size), page: view.page, pages, total: visible.length, size};
}

export function statusCell(value, column, ctx) {
  const key = String(value ?? '').toLowerCase();
  const statusColumn = /(^|_)(status|severity|state)$/.test(column.key);
  const variant = /critical|fail|reject|cancel|negative/.test(key) ? 'danger' : /high|open|pending|review/.test(key) ? 'warn' : /paid|resolved|success|valid|applied|complete/.test(key) ? 'okay' : 'muted';
  const formatted = h(fieldText(value, column, ctx));
  if (identifierField(column.key)) return `<bdi dir="ltr" class="table-number" data-record-code>${formatted}</bdi>`;
  if (statusColumn && value != null) return `<span class="chip ${variant}">${formatted}</span>`;
  if (typeof value === 'number' && ['egp', 'currency', 'money'].includes(String(column.unit).toLowerCase())) return amount(ctx, value, column.unit);
  if (typeof value === 'number' || /(^|_)(date|at)$/.test(column.key)) return `<bdi dir="ltr" class="table-number">${formatted}</bdi>`;
  return formatted;
}

export function tableData(table, index, view, ctx) {
  const t = ctx.translate;
  const page = tablePage(table, view, ctx);
  const formatNumber = (number) => ctx.format(number);
  const sortHeader = (column) => {
    const sorted = column.key === view.sort;
    return `<th scope="col"${sorted ? ` aria-sort="${view.direction === 1 ? 'ascending' : 'descending'}"` : ''}><button type="button" data-sort="${h(column.key)}" data-table="${index}">${fieldHeading(column, ctx)} ${icon(sorted ? 'down' : 'sort', 12)}</button></th>`;
  };
  return `<div class="table-scroll" tabindex="0"><table><thead><tr>${table.columns.map(sortHeader).join('')}<th scope="col"><span class="sr-only">${h(t('inspect'))}</span></th></tr></thead><tbody>${page.rows.map(({row, index: rowIndex}) => `<tr>${table.columns.map((column) => `<td>${statusCell(fieldValue(row, column, ctx), column, ctx)}</td>`).join('')}<td class="row-action"><button type="button" class="icon-button" data-table="${index}" data-row="${rowIndex}" aria-label="${h(t('inspect'))}">${icon('arrow', 15)}</button></td></tr>`).join('')}</tbody></table></div>
    ${page.rows.length ? '' : `<div class="empty compact">${icon('empty', 21)}<p>${h(t('noRows'))}</p></div>`}
    <footer class="table-footer"><span>${page.total ? `${formatNumber(page.page * page.size + 1)}–${formatNumber(Math.min(page.total, (page.page + 1) * page.size))} / ` : ''}${formatNumber(page.total)} ${h(t('records'))}</span><div class="pagination"><button type="button" class="icon-button reverse" data-page-table="${index}" data-delta="-1" aria-label="${h(t('previous'))}"${page.page <= 0 ? ' disabled' : ''}>${icon('chevron', 16)}</button><span>${formatNumber(page.page + 1)} / ${formatNumber(page.pages)}</span><button type="button" class="icon-button" data-page-table="${index}" data-delta="1" aria-label="${h(t('next'))}"${page.page + 1 >= page.pages ? ' disabled' : ''}>${icon('chevron', 16)}</button></div></footer>`;
}

export function queryString(filters) {
  return new URLSearchParams(Object.entries(filters).filter(([, value]) => value)).toString();
}

function comparison(state, ctx) {
  const table = state.data.tables?.find(({key}) => key === 'suppliers');
  const rows = table?.rows || [];
  if (rows.length < 2) return '';
  const t = ctx.translate;
  const selection = [state.comparison[0], state.comparison[1]];
  const chosen = selection.map((value, index) => rows.find((row) => row.id === value) || rows[index]);
  const comparisonKeys = new Set(['expenditure', 'share', 'transactions', 'average_purchase', 'linked_payments', 'linked_payment_coverage', 'document_gap', 'products', 'cost_change', 'score']);
  const columns = table.columns.filter(({key}) => comparisonKeys.has(key));
  const label = (column) => ctx.index && column.label_ar ? column.label_ar : ctx.label(column.label);
  return `<section class="card vendor-comparison"><header class="card-heading"><h2>${h(t('compare'))}</h2></header><div class="comparison-inputs">${chosen.map((row, index) => `<label class="field"><span>${h(t(index ? 'secondSupplier' : 'firstSupplier'))}</span><select data-compare="${index}">${rows.map((candidate) => `<option value="${h(candidate.id)}"${row.id === candidate.id ? ' selected' : ''}>${h(candidate.supplier)}</option>`).join('')}</select></label>`).join('')}</div><div class="table-scroll" tabindex="0"><table><thead><tr><th scope="col">${h(t('metric'))}</th>${chosen.map((row) => `<th scope="col">${h(row.supplier)}</th>`).join('')}</tr></thead><tbody>${columns.map((column) => `<tr><th scope="row">${h(label(column))}</th>${chosen.map((row) => `<td>${h(fieldText(row[column.key], column, ctx))}</td>`).join('')}</tr>`).join('')}</tbody></table></div></section>`;
}

function renderTable(table, index, state, ctx) {
  const t = ctx.translate;
  const view = tableViewState(state, index);
  const label = ctx.index && table.title_ar ? table.title_ar : ctx.label(table.title);
  return `<section class="card table-card" id="table-${h(table.key)}"><header class="card-heading table-heading"><div><h2>${h(label)}</h2>${table.subtitle ? `<p>${h(ctx.index && table.subtitle_ar ? table.subtitle_ar : table.subtitle)}</p>` : ''}</div><div class="table-tools">${table.key === 'invoice_review_queue' ? reviewFilter(index, view.reviewKind || '') : ''}<label class="search">${icon('search', 16)}<input type="search" data-search="${index}" value="${h(view.search)}" placeholder="${h(t('search'))}" aria-label="${h(t('search'))}"></label>${table.exportable === false ? '' : `<button type="button" class="button secondary small" data-action="export-arabic" data-export-table="${index}">${icon('download', 16)}<span>تصدير جدول</span></button>`}</div></header><div id="table-data-${index}">${tableData(table, index, view, ctx)}</div></section>`;
}

function actions(state, ctx) {
  const t = ctx.translate;
  if (state.page.key === 'etl') return `<button class="button primary" data-action="etl"${state.mutating ? ' disabled' : ''}>${icon('etl', 17)} ${h(t(state.mutating ? 'etlRunning' : 'etlRun'))}</button>`;
  if (state.page.key === 'reports') return `<button class="button primary" data-action="print-executive">${icon('printer', 17)} ${h(t('openExecutive'))}</button>`;
  if (state.page.key === 'executive') return `<a class="button primary" href="#invoice_review">مراجعة ربط الفواتير</a><button class="button secondary" data-action="presentation" aria-pressed="${Boolean(state.presentation)}">${h(t(state.presentation ? 'exitPresentation' : 'presentation'))}</button><button class="button secondary" data-action="print"${state.data?.source_loaded === true ? '' : ' disabled'}>${icon('printer', 17)} ${h(t('print'))}</button>`;
  return '';
}

function body(state, ctx) {
  const t = ctx.translate;
  if (state.error) return `<section class="card empty">${icon('actions', 27)}<h2>${h(t('error'))}</h2><p>${h(t('errorText'))}</p><button class="button primary" data-action="retry">${h(t('retry'))}</button></section>`;
  if (!state.data) return `<section class="card empty loading" aria-busy="true" role="status"><span class="spinner"></span><p>${h(t('loading'))}</p></section>`;
  if (!state.data.source_loaded && !operational.has(state.page.key)) return `<section class="card empty">${icon('warehouse', 27)}<h2>${h(t('blocked'))}</h2><p>${h(t('blockedText'))}</p><a class="button primary" href="#etl">${h(pages.find(({key}) => key === 'etl').name[ctx.index])}</a></section>`;
  if (studioPages.some(page => page.key === state.page.key)) return studioView(state, ctx);
  if (workspace.has(state.page.key)) return renderCommerce(state, ctx);
  const { kpis = [], charts = [], tables = [], notes = [] } = state.data;
  const executive = state.page.key === 'executive';
  const forecastCharts = state.page.key === 'forecast' ? ' wide-first' : '';
  const chartGrid = (items, offset = 0) => items.length && state.chartRenderer ? `<div class="charts${forecastCharts}">${items.map((chart, index) => state.chartRenderer(chart, index + offset, ctx)).join('')}</div>` : '';
  if (executive) {
    const noteList = notes.length ? `<details class="workspace-fold"><summary>${h(t('definitions'))}</summary><ul>${(ctx.index && state.data.notes_ar?.length ? state.data.notes_ar : notes).map(note => `<li>${h(note)}</li>`).join('')}</ul></details>` : '';
    return `${operatingWorkspace(state, ctx)}
      <details class="workspace-fold"><summary>${h(bilingual(ctx, 'Sales trends', 'اتجاهات المبيعات'))}</summary>${chartGrid(charts)}</details>
      <details class="workspace-fold"><summary>${h(bilingual(ctx, 'Detailed financial and sales measures', 'المؤشرات المالية والتجارية التفصيلية'))}</summary><div class="metric-ledger">${kpis.map((kpi,index) => `<button type="button" data-kpi="${index}"><span>${h(ctx.index && kpi.label_ar ? kpi.label_ar : ctx.label(kpi.label))}</span><strong>${amount(ctx,kpi.value,kpi.unit)}</strong>${icon('arrow',16)}</button>`).join('')}</div></details>
      <section class="workspace-evidence"><h2>${h(bilingual(ctx, 'Supporting records', 'السجلات والأدلة'))}</h2>${tables.map((table,index) => `<details class="workspace-fold evidence-fold"><summary>${h(ctx.index && table.title_ar ? table.title_ar : ctx.label(table.title))}<span>${h(ctx.format(table.rows.length))}</span></summary>${renderTable(table,index,state,ctx)}</details>`).join('')}</section>
      <details class="workspace-fold"><summary>${h(bilingual(ctx, 'Evidence assistant', 'المساعد التنفيذي'))}</summary>${copilotPanel(ctx)}</details>${noteList}`;
  }
  return `${pageControls(state, ctx)}${governanceControls(state, ctx)}${kpiGrid(kpis, ctx)}${state.chartError ? `<p role="status">${h(bilingual(ctx, 'Charts are unavailable. Supporting tables are below.', 'الرسوم غير متاحة. الأدلة موجودة في الجداول تحت.'))}</p>` : ''}${chartGrid(charts)}${state.page.key === 'suppliers' ? comparison(state, ctx) : ''}${tables.map((table, index) => renderTable(table, index, state, ctx)).join('')}${notes.length ? `<details class="card view-notes"><summary>${icon('info', 17)} ${h(t('definitions'))}</summary><ul>${(ctx.index && state.data.notes_ar?.length ? state.data.notes_ar : notes).map((note) => `<li>${h(note)}</li>`).join('')}</ul></details>` : ''}${!(kpis.length || charts.length || tables.length || notes.length) ? `<section class="card empty">${icon('empty', 23)}<p>${h(t('noRows'))}</p></section>` : ''}`;
}

function copilotPanel(ctx) {
  const options = [['categories','Best-selling categories','الفئات الأعلى مبيعًا'],['unclassified','Unclassified products','المنتجات غير المصنفة'],['rep_attention','Representative workload and attribution','عبء المندوبين والإسناد'],['assignments','Customers awaiting assignment','العملاء بانتظار التعيين'],['receivables','Outstanding invoices','الفواتير المفتوحة'],['preprocessing','Completeness before and after ETL','الاكتمال قبل المعالجة وبعدها'],['anomalies','Anomalies for review','الحالات الشاذة للمراجعة'],['lineage','Record transformations','تحويلات السجلات'],['performance','Business performance','أداء الأعمال'],['sales','Sales trends','اتجاهات المبيعات'],['customers','Customer retention','الاحتفاظ بالعملاء'],['suppliers','Supplier exposure','مخاطر الموردين'],['inventory','Inventory risks','مخاطر المخزون'],['priorities','Management priorities','أولويات الإدارة'],['quality','Data quality','جودة البيانات'],['forecast','Forecast reliability','موثوقية التوقعات']];
  return `<section class="card copilot-panel"><div><h2>${ctx.index ? 'المساعد التنفيذي' : 'Executive Copilot'}</h2><p>${ctx.index ? 'مساعد قائم على الأدلة والقواعد دون نموذج لغوي' : 'Offline evidence assistant · deterministic analytics, not generative AI'}</p></div><div class="copilot-controls"><label class="field"><span>${ctx.index ? 'اختر سؤالا' : 'Choose a question'}</span><select id="copilot-intent">${options.map(([key,en,ar])=>`<option value="${key}">${h(ctx.index ? ar : en)}</option>`).join('')}</select></label><button class="button primary" data-action="copilot">${ctx.index ? 'عرض الأدلة' : 'Show evidence'}</button></div><div id="copilot-lineage" class="governance-links" hidden><label class="field"><span>${ctx.index ? 'اسم جدول المستودع' : 'Warehouse table name'}</span><input id="copilot-entity" maxlength="180" placeholder="الفواتير"></label><label class="field"><span>${ctx.index ? 'موضع المصدر' : 'Source position'}</span><input id="copilot-position" maxlength="180" placeholder="0"></label></div><div id="copilot-result" aria-live="polite"></div></section>`;
}

function relatedSpace(state,ctx) {
  const key = ({inventory:'landscape',catalog:'dna',finance:'leakage',sales:'timeline',forecast:'predict',decisions:'memory'})[state.page.key];
  const page = pages.find(item => item.key === key);
  return page && canOpen(state.session.role,key) ? `<a class="button primary" href="#${key}">${icon(page.icon)} ${h(page.name[ctx.index])}</a>` : '';
}

export function renderMain(state, ctx) {
  const name = state.page.name[ctx.index];
  return `${(state.meta?.demo_mode || state.data?.demo_mode) ? `<div class="demo-banner" role="status">وضع العرض التجريبي · بيانات اصطناعية فقط</div>` : ""}${state.page.key === "home" && state.data?.source_loaded && !state.error ? "" : `<div class="page-top"><div><h1>${h(name)}</h1><p>${h(state.page.description[ctx.index])}</p></div><div class="page-actions">${relatedSpace(state,ctx)}${studioPages.some(p=>p.key===state.page.key)?`<button class="button secondary" data-focus>${state.focusMode?(ctx.index?'خروج من التركيز':'Exit focus'):(ctx.index?'ملء الشاشة':'Full canvas')}</button>`:''}${actions(state, ctx)}</div></div>`}
    ${state.scopeOpen && !['memory','experiments'].includes(state.page.key) ? filterPanel(state, ctx) : ''}${state.stale ? `<p class="stale-notice" role="status">${h(bilingual(ctx, 'Showing the last loaded snapshot. Service connection will be checked again.', 'دي آخر لقطة اتحملت. هنعيد التحقق من الاتصال بالخدمة.'))}</p>` : ""}<div class="data-view" aria-busy="${state.loading}">${body(state, ctx)}</div>`;
}

export function rowFields(row, columns, ctx) {
  const known = new Map((columns || []).map((col) => [col.key, col]));
  return `<dl class="record-fields">${Object.entries(row).map(([key, value]) => {
    const human = key.replaceAll('_', ' ');
    const col = known.get(key) || {key, label: human.charAt(0).toUpperCase() + human.slice(1)};
    return `<div><dt>${fieldHeading(col, ctx)}</dt><dd>${statusCell(value, col, ctx)}</dd></div>`;
  }).join('')}</dl>`;
}

export function detailObject(value, ctx, level = 0) {
  if (value === null || value === undefined) return '—';
  if (Array.isArray(value)) return value.length ? `<ol class="detail-list">${value.slice(0, 60).map((item) => `<li>${detailObject(item, ctx, level + 1)}</li>`).join('')}</ol>` : '—';
  if (typeof value !== 'object') return h(ctx.format(value));
  if (level > 4) return h(JSON.stringify(value));
  const primitive = Object.fromEntries(Object.entries(value).filter(([key, item]) => item === null || typeof item !== 'object' || (Array.isArray(item) && identifierField(key))));
  const nested = Object.entries(value).filter(([key, item]) => item && typeof item === 'object' && !Object.hasOwn(primitive, key));
  return `${Object.keys(primitive).length ? rowFields(primitive, [], ctx) : ''}${nested.map(([key, item]) => `<details class="detail-block"><summary>${h(ctx.label(key.replaceAll('_', ' ')))}${Array.isArray(item) ? ` · ${h(ctx.format(item.length))}` : ''}</summary>${detailObject(item, ctx, level + 1)}</details>`).join('')}`;
}

