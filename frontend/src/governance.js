import { escapeHtml as h, pages } from './content.js';
import { westernDigits } from './arabic.js';

const copy = {
  layerFlow: ['Warehouse pipeline', 'خط معالجة المستودع'],
  bronze: ['Bronze · Original backup', 'برونزية · نسخة المصدر'],
  silver: ['Silver · Validated records', 'فضية · سجلات موثقة'],
  gold: ['Gold · Business evidence', 'ذهبية · أدلة الأعمال'],
  map: ['Missing-value heatmap', 'الخريطة الحرارية للقيم المفقودة'],
  collection: ['Source collection', 'مجموعة المصدر'],
  representative: ['Representative', 'المندوب'],
  profile: ['New representative', 'إضافة مندوب'],
  editProfile: ['Edit representative profile', 'تعديل ملف المندوب'],
  name: ['Name', 'الاسم'],
  branch: ['Branch', 'الفرع'],
  territory: ['Territory', 'المنطقة'],
  note: ['Management note', 'ملاحظة الإدارة'],
  active: ['Active', 'نشط'],
  save: ['Save changes', 'حفظ التغييرات'],
  assignment: ['Approve customer assignment', 'اعتماد تعيين العميل'],
  assigned: ['Current assignment', 'التعيين الحالي'],
  confirmUnassign: ['Remove the current assignment', 'إزالة التعيين الحالي'],
  approve: ['Approve', 'اعتماد'],
  target: ['Set monthly target', 'تحديد هدف شهري'],
  amount: ['Target amount (EGP)', 'قيمة الهدف بالجنيه'],
  month: ['Target month', 'شهر الهدف'],
  task: ['Schedule follow-up', 'جدولة متابعة'],
  customer: ['Assigned customer', 'العميل المعيّن'],
  due: ['Due date', 'تاريخ الاستحقاق'],
  taskTitle: ['Task title', 'عنوان المهمة'],
  kind: ['Task type', 'نوع المهمة'],
  followup: ['Customer follow-up', 'متابعة العميل'],
  collectionTask: ['Collection', 'تحصيل'],
  retention: ['Retention', 'احتفاظ'],
  reactivation: ['Reactivation', 'إعادة تنشيط'],
  complete: ['Mark task completed', 'إتمام المهمة'],
  category: ['Category', 'الفئة'],
  subcategory: ['Subcategory', 'الفئة الفرعية'],
  review: ['Record review decision', 'تسجيل قرار المراجعة'],
  reviewed: ['Operations change saved.', 'تم حفظ التغيير.'],
  evidenceNote: ['Review evidence or note', 'دليل أو ملاحظة المراجعة'],
  unclassified: ['Leave unclassified', 'إبقاء المنتج غير مصنف'],
  acknowledged: ['Acknowledge', 'تأكيد الاطلاع'],
  dismissed: ['Dismiss', 'استبعاد'],
  confirmed_error: ['Confirm data error', 'تأكيد خطأ البيانات'],
  approve_alias: ['Approve identity alias', 'اعتماد اسم بديل للكيان'],
  canonical: ['Canonical record', 'السجل المرجعي'],
  needs_resolution: ['Confirm candidate for manual resolution', 'اعتماد مرشح للمعالجة اليدوية'],
  count: ['Frequency by rank', 'التكرار حسب الترتيب'],
  distribution: ['Numeric distribution', 'التوزيع العددي'],
  sourceLineage: ['Inspect source transformations', 'فحص تحويلات المصدر'],
  sourceProjection: ['Approved source projection', 'حقول المصدر المعتمدة'],
  changeList: ['Field transformation audit', 'سجل تحويل الحقول'],
};

export const local = (key, ctx) => copy[key]?.[ctx.index] || ctx.translate(key);
const optional = (ctx) => `<option value="">${h(ctx.translate('all'))}</option>`;
const option = (value, label, selected) => `<option value="${h(value)}"${value === selected ? ' selected' : ''}>${h(label)}</option>`;
const field = (key, html, ctx) => `<label class="field"><span>${h(local(key, ctx))}</span>${html}</label>`;
const input = (name, value = '', other = '') => `<input name="${h(name)}" value="${h(value)}" ${other}>`;
const select = (name, html, extra = '') => `<select name="${h(name)}" ${extra}>${html}</select>`;
const hidden = (name, value) => input(name, value, 'type="hidden"');
const note = (name, value) => `<textarea name="${h(name)}" maxlength="500" rows="3">${h(value)}</textarea>`;
const button = (label, action, ctx) => `<button type="button" class="button secondary" data-action="${action}">${h(local(label, ctx))}</button>`;

function form(action, title, fields, ctx, submit = 'save') {
  return `<form class="drawer-form" data-form="operations" data-command="${h(action)}"><h3>${h(local(title, ctx))}</h3>${fields}<button class="button primary" type="submit">${h(local(submit, ctx))}</button></form>`;
}

export function governanceControls(state, ctx) {
  if (state.page.key === 'engineering') {
    const links = ['profiling', 'warehouse', 'taxonomy', 'intelligence', 'representatives', 'finance', 'quality', 'etl'];
    return `<section class="card pipeline"><header class="card-heading"><h2>${h(local('layerFlow', ctx))}</h2></header>
      <ol>${['bronze', 'silver', 'gold'].map(key => `<li><strong>${h(local(key, ctx))}</strong></li>`).join('')}</ol>
      <nav class="governance-links" aria-label="${h(local('layerFlow', ctx))}">${links.map(key => {
        const page = pages.find(item => item.key === key);
        return `<a class="button secondary small" href="#${key}">${h(page.name[ctx.index])}</a>`;
      }).join('')}</nav></section>`;
  }
  if (state.page.key === 'profiling') return heatmap(state, ctx);
  if (state.page.key === 'representatives' && state.data?.snapshot) {
    const active = state.data.choices.representatives.some(row => row.active);
    const assigned = state.data.choices.assignments.some(row => state.data.choices.representatives.some(rep => rep.id === row.representative_id && rep.active));
    return `<div class="governance-links operation-controls">${button('profile', 'operation-profile', ctx)}${active ? button('target', 'operation-target', ctx) : ''}${assigned ? button('task', 'operation-task', ctx) : ''}</div>`;
  }
  return '';
}

export function heatmap(state, ctx) {
  const entries = state.data?.heatmap || [];
  if (!entries.length) return '';
  const collections = Array.from(new Set(entries.map(row => row.collection)));
  const current = collections.includes(state.profileCollection) ? state.profileCollection : collections[0];
  const tableIndex = state.data.tables.findIndex(table => table.key === 'field_profiles');
  return `<section id="missing-heatmap" class="card heatmap-card"><header class="card-heading"><h2>${h(local('map', ctx))}</h2>
      ${field('collection', select('collection', collections.map(name => option(name, name, current)).join(''), 'data-heatmap'), ctx)}</header>
      <div class="heatmap-grid">${entries.map((row, index) => row.collection === current ?
        `<button type="button" data-row="${index}" data-table="${tableIndex}" data-intensity="${Math.min(4, Math.ceil(row.percent / 25))}"><bdi>${h(row.field)}</bdi><strong>${h(ctx.format(row.percent, '%'))}</strong></button>` : '').join('')}</div></section>`;
}

function profileForm(row, choices, ctx) {
  const branches = choices.branches.map(branch => option(branch.id, branch.name, row.branch_id)).join('');
  return form('profile', row.id ? 'editProfile' : 'profile',
    hidden('id', row.id) + field('name', input('name', row.name, 'required maxlength="160"'), ctx) +
    field('branch', select('branch_id', optional(ctx) + branches), ctx) +
    field('territory', input('territory', row.territory, 'maxlength="160"'), ctx) +
    field('note', note('note', row.note), ctx) +
    field('active', `<input type="checkbox" name="active"${row.active !== false ? ' checked' : ''}>`, ctx), ctx);
}

export function operationForm(action, state, ctx) {
  const choices = state.data?.choices;
  if (!choices) return '';
  if (action === 'profile') return profileForm({}, choices, ctx);
  if (action === 'target') return form('target', 'target',
    field('representative', select('representative_id', choices.representatives.filter(row => row.active).map(row => option(row.id, row.name)).join(''), 'required'), ctx) +
    field('month', input('month', '', 'type="text" inputmode="numeric" maxlength="7" placeholder="سنة-شهر" required'), ctx) +
    field('amount', input('amount', '', 'type="number" step="0.01" min="0.01" max="1000000000" required'), ctx), ctx);
  if (action === 'task') return form('task', 'task',
    field('customer', select('customer_id', choices.assignments.filter(row => choices.representatives.some(rep => rep.id === row.representative_id && rep.active))
      .map(row => option(row.customer_id, row.name)).join(''), 'required'), ctx) +
    field('due', input('due', '', 'type="text" inputmode="numeric" maxlength="10" placeholder="سنة-شهر-يوم" required'), ctx) +
    field('kind', select('kind', [['followup', 'followup'], ['collection', 'collectionTask'], ['retention', 'retention'], ['reactivation', 'reactivation']]
      .map(([value, key]) => option(value, local(key, ctx))).join('')), ctx) +
    field('taskTitle', input('title', '', 'required maxlength="160"'), ctx), ctx);
  return '';
}

export function rowOperation(resource, row, state, ctx) {
  const choices = state.data?.choices;
  if (resource === 'profiles') return profileForm(row, choices, ctx);
  if (resource === 'assignment_queue' || resource === 'assignments') {
    const active = choices.representatives.filter(rep => rep.active);
    const current = row.current_rep ?? (resource === 'assignments' ? row.representative_id : '');
    if (!active.length && !current) return '';
    const options = `<option value="">${h(ctx.index ? 'اختر المندوب' : 'Choose a representative')}</option>` + active.map(rep => option(rep.id, rep.name, row.representative_id)).join('') +
      (current ? option('__remove__', local('confirmUnassign', ctx)) : '');
    return form('assignment', 'assignment', hidden('customer_id', row.id) + hidden('expected_representative_id', current) +
      field('representative', select('representative_id', options, 'required'), ctx), ctx, 'approve');
  }
  if (resource === 'tasks' && !row.completed_at) return form('complete_task', 'complete', hidden('id', row.id), ctx, 'complete');
  if (resource === 'catalog_taxonomy' || resource === 'unclassified_products') {
    const list = state.data.taxonomy_options;
    const selected = row.category || '';
    const categories = option('', local('unclassified', ctx), selected) +
      list.map(category => option(category.id, ctx.index ? category.ar : category.name, selected)).join('') +
      (row.source_category ? option('source', row.source_category, selected) : '');
    return form('review', 'review', hidden('queue', 'taxonomy') + hidden('id', row.id) +
      field('category', select('category', categories, 'data-taxonomy-category'), ctx) +
      field('subcategory', select('subcategory', subcategoryOptions(list, selected, row.subcategory, ctx)), ctx) +
      field('evidenceNote', note('note', row.review_note), ctx), ctx);
  }
  if (resource === 'entity_candidates' || resource === 'anomalies') {
    const options = ['acknowledged', 'dismissed', ...(resource === 'anomalies' ? ['confirmed_error'] : ['needs_resolution', 'approve_alias'])];
    const canonical = resource === 'entity_candidates' ? field('canonical', select('canonical_id', option('', '—') + option(row.left_id, row.left_name) + option(row.right_id, row.right_name), 'data-canonical hidden'), ctx) : '';
    return form('review', 'review', hidden('queue', resource) + hidden('id', row.id) +
      field('review', select('status', options.map(value => option(value, local(value, ctx), row.review_status)).join(''), 'data-review-status'), ctx) +
      canonical + field('evidenceNote', note('note', row.review_note), ctx), ctx);
  }
  return '';
}

export function subcategoryOptions(list, category, current, ctx) {
  return option('', '—', current) + (list?.find(row => row.id === category)?.children || [])
    .map(row => option(row.id, ctx.index ? row.ar : row.name, current)).join('');
}

export function operationPayload(form, state) {
  const action = form.dataset.command;
  const body = Object.fromEntries(new FormData(form));
  for (const [key, value] of Object.entries(body)) {
    if (value === '' || value === '__remove__') body[key] = null;
  }
  for (const key of ['month', 'due', 'amount']) {
    if (typeof body[key] === 'string') body[key] = westernDigits(body[key]).trim().replaceAll('/', '-');
  }
  if (action === 'profile') body.active = form.elements.active.checked;
  if (action === 'assignment') body.approved = true;
  if (action === 'review' && body.queue === 'taxonomy') body.status = body.category ? 'approved' : 'unclassified';
  if (action === 'review' && body.status !== 'approve_alias') delete body.canonical_id;
  if (action === 'task') body.representative_id = state.data.choices.assignments.find(row => row.customer_id === body.customer_id)?.representative_id;
  const key = JSON.stringify(body);
  if (form.dataset.payloadKey !== key) {
    form.dataset.payloadKey = key;
    form.dataset.requestKey = crypto.randomUUID();
  }
  return {...body, action, snapshot: state.data.snapshot, request_key: form.dataset.requestKey};
}

export function profileEvidence(row, ctx) {
  const bars = (title, values) => {
    if (!values.length) return '';
    const max = Math.max(...values.map(([, value]) => value), 1);
    return `<section class="profile-distribution"><h3>${h(local(title, ctx))}</h3>
      ${values.map(([label, value]) => `<div><span>${h(label)}</span><meter min="0" max="${max}" value="${value}" aria-label="${h(label)}"></meter><strong>${h(ctx.format(value))}</strong></div>`).join('')}</section>`;
  };
  const ranks = row.frequencies?.length ? row.frequencies.map(item => [item.label, item.count]) :
    (row.frequency_rank_counts || []).map((value, index) => [ctx.format(index + 1), value]);
  const stats = row.statistics || {};
  const quantiles = ['min', 'p05', 'p25', 'median', 'p75', 'p95', 'max'].filter(key => typeof stats[key] === 'number');
  const values = quantiles.map(key => stats[key]);
  const low = Math.min(...values);
  const high = Math.max(...values);
  const range = high - low || 1;
  const plot = quantiles.length ? `<section class="profile-distribution"><h3>${h(local('distribution', ctx))}</h3>
    ${quantiles.map(key => `<div><span>${h(ctx.label(key))}</span><meter min="0" max="1" value="${(stats[key] - low) / range}" aria-label="${h(key)}"></meter><strong>${h(ctx.format(stats[key]))}</strong></div>`).join('')}</section>` : '';
  const histogram = (row.histogram || []).map(bin => [ctx.format(bin.lower) + ' – ' + ctx.format(bin.upper), bin.count]);
  return plot + bars('distribution', histogram) + bars('count', ranks);
}
