import { escapeHtml as h } from './content.js';
import { icon } from './icons.js';
import { aboSettaLogo, companyName, coverAssets } from './assets.js';

export const workspace = new Set(['home', 'store', 'catalog', 'decisions', 'assistant']);
export const bilingual = (ctx, en, ar) => ctx.index ? ar : en;
const pair = (ctx, value) => value?.[ctx.index] || '';
const dateRange = (ctx, start, end) => start && end ? `${ctx.date(start)} – ${ctx.date(end)}` : ctx.translate('noDates');

export function pageLink(page, label, attrs = '') {
  return `<a class="button secondary" href="#${page}" ${attrs}>${h(label)} ${icon('arrow', 15)}</a>`;
}

function storyCard(story, index, ctx) {
  const label = bilingual(ctx, 'Open evidence', 'افتح الدليل');
  const attrs = `data-action="story-evidence" data-story="${index}"`;
  return `<article class="story-card story-${h(story.kind)}" data-story-card>
    <span class="story-symbol" aria-hidden="true">${icon(({sales:'trend',stock:'inventory',cash:'finance',opportunity:'basket'})[story.kind], 22)}</span>
    <h3>${h(pair(ctx, story.title))}</h3><strong>${h(ctx.format(story.value, story.unit))}</strong>
    ${story.subject ? `<div class="story-subject">${h(ctx.index ? story.subject.label_ar : story.subject.label)}</div>` : ''}
    <p>${h(pair(ctx, story.explanation))}</p><p class="story-action">${h(pair(ctx, story.action))}</p>
    <div class="story-foot"><small>${h(dateRange(ctx, story.start, story.end))}</small>${pageLink(story.page, label, attrs)}</div>
    <details><summary>${h(bilingual(ctx, 'Source and coverage', 'المصدر والتغطية'))}</summary><p>${h(pair(ctx, story.limit))}</p><small>${h(bilingual(ctx, 'Observed through', 'آخر تاريخ مرصود'))} ${h(ctx.date(story.freshness))}</small></details>
  </article>`;
}

function stories(state, ctx) {
  return `<section class="commerce-section"><div class="commerce-heading"><h2>${h(bilingual(ctx, 'Business stories', 'قصص من بيانات تجارتك'))}</h2><div class="story-buttons"><button class="icon-button" data-action="story-prev" aria-label="${h(ctx.translate('previous'))}">${icon('chevron', 17)}</button><button class="icon-button" data-action="story-next" aria-label="${h(ctx.translate('next'))}">${icon('arrow', 18)}</button></div></div>
    <div class="story-track" tabindex="0" aria-label="${h(bilingual(ctx, 'Business stories', 'قصص التجارة'))}">${(state.data.stories || []).map((story, index) => storyCard(story, index, ctx)).join('')}</div></section>`;
}

function home(state, ctx) {
  const data = state.data;
  const sales = data.stories.find(row => row.kind === 'sales');
  const stock = data.stories.find(row => row.kind === 'stock');
  const headline = sales
    ? bilingual(ctx, 'Your business at a glance.', 'حكاية تجارتك في لمحة')
    : bilingual(ctx, 'Review the selected scope.', 'راجع نطاق التحليل');
  return `<section class="editorial-hero"><div class="editorial-copy"><div class="editorial-brand">${aboSettaLogo()}<span>${companyName}<small>${h(bilingual(ctx, 'Abo Setta', 'أبو ستة'))}</small></span></div>
    <span class="editorial-period">${icon('calendar', 17)} ${h(dateRange(ctx, data.start, data.end))}</span>
    <h1>${h(headline)}</h1><p>${sales ? h(bilingual(ctx,
      `You recorded ${ctx.format(data.summary.orders)} customer invoices in this scope.`,
      `اتسجّلت ${ctx.format(data.summary.orders)} فاتورة عملاء في الفترة دي.`)) : h(ctx.translate('noRows'))}</p>
    <p>${stock?.value ? h(bilingual(ctx, `${ctx.format(stock.value)} products have stock signals to check.`,
      `فيه ${ctx.format(stock.value)} صنف محتاج مراجعة رصيد.`)) : h(bilingual(ctx, 'Explore the departments and their available evidence.', 'استكشف الأقسام والأدلة المتاحة لكل فئة.'))}</p>
    <div class="editorial-actions">${pageLink('store', bilingual(ctx, 'Explore your store', 'استكشف متجرك'))}${pageLink('assistant', bilingual(ctx, 'Ask the assistant', 'اسأل المساعد'))}</div>
    <small>${h(bilingual(ctx, 'Latest recorded observation', 'آخر تاريخ مرصود'))} ${h(ctx.date(data.data_freshness))}</small>
  </div><div class="editorial-image"><picture><source media="(max-width: 580px)" srcset="/atelier-640.webp"><img src="/atelier-1200.webp" width="1200" height="614" alt="${h(bilingual(ctx, 'Illustration of fabric and tailoring supplies', 'صورة توضيحية لأقمشة وإكسسوارات خياطة'))}" fetchpriority="high" decoding="async"></picture><span>${h(bilingual(ctx, 'Illustrative image', 'صورة توضيحية'))}</span></div></section>
  ${stories(state, ctx)}<section class="commerce-section"><div class="commerce-heading"><h2>${h(bilingual(ctx, 'Recently recorded invoices', 'أحدث فواتير مسجلة'))}</h2>${pageLink('sales', bilingual(ctx, 'All sales', 'كل المبيعات'))}</div>
    <ul class="activity-list">${data.recent.map(row => `<li><button class="activity-row" data-action="invoice-evidence" data-id="${h(row.id)}"><span>${h(ctx.label(row.number))}<small>${h(ctx.date(row.date))}</small></span><strong>${h(ctx.format(row.net, 'EGP'))}</strong>${icon('arrow', 16)}</button></li>`).join('')}</ul></section>`;
}

function store(state, ctx) {
  const {data} = state;
  const cover = (row) => {
    const asset = coverAssets[row.id];
    return asset ? `<img src="${asset.small}" srcset="${asset.small} 320w, ${asset.large} 640w"
      sizes="(max-width: 580px) 50vw, 260px" width="320" height="170" alt="" loading="lazy" decoding="async"
      data-cover="${h(asset.id)}">` : '';
  };
  return `<section class="commerce-section"><div class="commerce-heading"><h2>${h(bilingual(ctx, 'Explore departments', 'أقسام المتجر'))}</h2><p>${h(bilingual(ctx, 'Store map by product category', 'خريطة الأقسام حسب فئة الصنف'))}</p></div>
  <div class="department-grid">${data.departments.map((row, index) => `<article class="department-card">
    <button data-action="department" data-category="${h(row.id)}"><span class="department-cover tone-${index % 4}" aria-hidden="true">${icon(['basket', 'lines', 'inventory', 'quality'][index % 4], 30)}${cover(row)}</span>
      <span class="department-copy"><strong>${h(ctx.index ? row.label_ar || row.label : row.label)}</strong><small>${h(bilingual(ctx, `${ctx.format(row.products)} catalog items`, `${ctx.format(row.products)} صنف في الكتالوج`))}</small></span>${icon('arrow', 15)}</button>
    <dl><div><dt>${h(bilingual(ctx, 'Attributed sales', 'مبيعات الفئة المسعّرة'))}</dt><dd>${h(ctx.format(row.sales, 'EGP'))}</dd></div>
    <div><dt>${h(bilingual(ctx, 'Stock signals', 'إشارات المخزون'))}</dt><dd>${h(ctx.format(row.risk_count))}</dd></div>
    <div><dt>${h(bilingual(ctx, 'Slow movement', 'حركة بطيئة'))}</dt><dd>${h(ctx.format(row.slow_count))}</dd></div></dl>
    <button class="text-link" data-action="department-sales" data-category="${h(row.id)}">${h(bilingual(ctx, 'Inspect transactions', 'افحص الفواتير'))}</button></article>`).join('')}</div><small>${h(bilingual(ctx, 'Department covers are illustrative.', 'صور الأقسام توضيحية.'))}</small></section>`;
}

export function productCard(row, ctx) {
  return `<article class="product-card"><div class="product-heading"><span class="story-symbol" aria-hidden="true">${icon('basket', 20)}</span><div>
    <small>${h(ctx.label(ctx.index ? row.category_ar : row.category))}</small><h3>${h(ctx.label(row.name))}</h3></div></div>
    <dl><div><dt>${h(bilingual(ctx, 'Recorded units in stock', 'الرصيد المسجّل'))}</dt><dd>${h(ctx.format(row.quantity))}</dd></div>
    <div><dt>${h(bilingual(ctx, 'Linked sales', 'المبيعات المرتبطة'))}</dt><dd>${h(ctx.format(row.sales, 'EGP'))}</dd></div>
    <div><dt>${h(bilingual(ctx, 'Gross margin', 'هامش الربح الإجمالي'))}</dt><dd>${h(ctx.format(row.margin, '%'))}</dd></div></dl>
    <small class="product-risk">${h(row.risk ? ctx.label(row.risk) : bilingual(ctx, 'No stock record in scope', 'لا يوجد رصيد مسجل في النطاق'))}</small>
    <button type="button" class="button secondary" data-action="product-evidence" data-product="${h(row.id)}">${h(bilingual(ctx, 'Product evidence', 'أدلة الصنف'))} ${icon('arrow', 15)}</button></article>`;
}

const PAGE_SIZE = 12;
export function catalogResults(state, ctx) {
  const term = (state.catalogSearch || '').trim().toLocaleLowerCase();
  const rows = state.data.products.filter(row => !term || [row.name, row.sku, row.category, row.category_ar].some(value =>
    value && [String(value), ctx.label(value)].some(text => text.toLocaleLowerCase().includes(term))));
  const pages = Math.max(1, Math.ceil(rows.length / PAGE_SIZE));
  const page = Math.min(state.catalogPage || 0, pages - 1);
  return `<p class="result-count" role="status">${h(ctx.format(rows.length))} ${h(bilingual(ctx, 'matching items', 'صنف مطابق'))}</p>
    <div class="product-grid">${rows.slice(page * PAGE_SIZE, (page + 1) * PAGE_SIZE).map(row => productCard(row, ctx)).join('')}</div>
    ${pages > 1 ? `<div class="catalog-pages"><button class="button secondary" data-action="catalog-prev" ${page === 0 ? 'disabled' : ''}>${h(ctx.translate('previous'))}</button><span>${h(ctx.format(page + 1))} / ${h(ctx.format(pages))}</span><button class="button secondary" data-action="catalog-next" ${page + 1 === pages ? 'disabled' : ''}>${h(ctx.translate('next'))}</button></div>` : ''}`;
}

function catalog(state, ctx) {
  return `<section class="commerce-section"><div class="commerce-heading"><label class="field"><span>${h(bilingual(ctx, 'Search for a product or code', 'ابحث باسم الصنف أو الكود'))}</span><input type="search" id="catalog-search" value="${h(state.catalogSearch || '')}" maxlength="100"></label></div>
    <div id="catalog-results">${catalogResults(state, ctx)}</div></section>`;
}

export const decisionNames = {
  pending: ['Pending', 'بانتظار المراجعة'], under_review: ['Under review', 'قيد المراجعة'],
  approved: ['Approved', 'معتمد'], rejected: ['Rejected', 'مرفوض'],
  postponed: ['Postponed', 'مؤجل'], completed: ['Completed', 'مكتمل'],
};
const transitions = {
  pending: ['under_review', 'rejected', 'postponed'], under_review: ['approved','rejected','postponed'],
  postponed: ['under_review', 'rejected'], approved: ['completed', 'under_review'],
  rejected: ['under_review'], completed: [],
};

function decisions(state, ctx) {
  const rows = state.data.decisions;
  const limit = state.decisionLimit || 12;
  return `<section class="commerce-section"><div class="commerce-heading"><h2>${h(bilingual(ctx, 'Proposed business decisions', 'قرارات العمل المقترحة'))}</h2><span>${ctx.format(rows.length)}</span></div>
    <div class="product-grid">${rows.slice(0, limit).map(row => `<article class="product-card"><small>${h(ctx.label(row.kind))} · ${h(pair(ctx, decisionNames[row.state || "pending"]))}</small><h3>${h(ctx.label(row.subject))}</h3><p>${h(pair(ctx, row.action))}</p>
    <button class="button secondary" data-action="decision-review" data-id="${h(row.id)}">${h(bilingual(ctx, 'Review decision', 'راجع القرار'))} ${icon('arrow', 16)}</button></article>`).join('')}</div>
    ${!rows.length ? `<p>${h(ctx.translate('noRows'))}</p>` : ''}
    ${rows.length > limit ? `<button class="button secondary" data-action="decisions-more">${h(bilingual(ctx, 'Show more decisions', 'عرض قرارات أكثر'))}</button>` : ''}</section>`;
}

export function decisionForm(row, events, ctx, canEdit) {
  const latest = events.at(-1);
  const state = latest?.state || 'pending';
  const options = transitions[state];
  const t = (en, ar) => bilingual(ctx, en, ar);
  return `<dl class="commerce-details"><div><dt>${h(t('Current state','الحالة الحالية'))}</dt><dd>${h(pair(ctx, decisionNames[state]))}</dd></div>
    <div><dt>${h(t('Recorded units','الوحدات المسجلة'))}</dt><dd>${h(ctx.format(row.quantity))}</dd></div>
    <div><dt>${h(t('Suggested replenishment units','الكمية الاسترشادية للشراء'))}</dt><dd>${h(ctx.format(row.reorder_quantity))}</dd></div>
    <div><dt>${h(t('Assumed lead time','مهلة التوريد المفترضة'))}</dt><dd>${h(ctx.format(row.lead_time, 'days'))}</dd></div>
    <div><dt>${h(t('Snapshot date','تاريخ رصيد المخزون'))}</dt><dd>${h(ctx.date(row.snapshot_date))}</dd></div></dl>
    ${row.evidence ? `<p>${h(ctx.label(row.evidence))}</p>` : ''}<p>${h(pair(ctx, row.uncertainty))}</p>
    ${events.length ? `<details><summary>${h(t('Decision history','سجل القرار'))}</summary><ol>${events.map(event => `<li>${h(pair(ctx, decisionNames[event.state]))} · ${h(ctx.date(event.created_at))} · ${h(ctx.label(event.actor))}<p>${h(ctx.label(event.note))}</p></li>`).join('')}</ol></details>` : ''}
    ${canEdit && options.length ? `<form class="drawer-form" data-form="decision" data-id="${h(row.id)}" data-revision="${latest?.revision || 0}">
    <label class="field"><span>${h(t('Next state','الحالة التالية'))}</span><select name="state" required>${options.map(key => `<option value="${key}">${h(pair(ctx, decisionNames[key]))}</option>`).join('')}</select></label>
    <label class="field"><span>${h(t('Reason for this decision','سبب القرار'))}</span><textarea name="note" required minlength="4" maxlength="500"></textarea></label>
    <label><input type="checkbox" required> ${h(t('Confirm saving this decision to the audit history','أؤكد حفظ القرار في سجل المراجعة'))}</label>
    <button class="button primary" type="submit">${h(t('Save decision','احفظ القرار'))}</button></form>` : ''}`;
}

function assistant(state, ctx) {
  const suggestions = ctx.index ? ['أجيب بضاعة إيه الأسبوع الجاي؟', 'إيه المنتجات اللي قربت تخلص؟', 'ليه المبيعات قلت؟', 'فلوسي متجمدة في إيه؟'] :
    ['What should I replenish?', 'Which products have stock risks?', 'How are sales changing?', 'Which customers have open collections?'];
  return `<section class="assistant-room"><div class="commerce-heading"><h2>${h(bilingual(ctx, 'Ask about your business', 'اسأل عن تجارتك'))}</h2></div>
    <p>${h(bilingual(ctx, 'Answers use local analytical rules and the selected filters.', 'الإجابات بتستخدم قواعد التحليل المحلية والمرشحات المختارة.'))}</p>
    <div class="question-suggestions">${suggestions.map(question => `<button class="button secondary" data-action="ask-suggestion" data-question="${h(question)}">${h(question)}</button>`).join('')}</div>
    <div id="conversation" class="conversation" aria-live="polite">${conversation(state, ctx)}</div>
    <form id="ask-form" class="ask-form"><label class="field"><span>${h(bilingual(ctx, 'Your question', 'سؤالك'))}</span><input name="question" maxlength="180" required placeholder="${h(bilingual(ctx, 'Ask about sales, stock or collections', 'اكتب سؤال عن المبيعات أو المخزون أو التحصيل'))}"></label>
    <button class="button primary" type="submit">${h(bilingual(ctx, 'Ask', 'اسأل'))} ${icon('arrow', 16)}</button></form></section>`;
}

export function conversation(state, ctx) {
  return (state.chat || []).map(({question, result, error, filters}) => `<article class="chat-turn"><p class="chat-question">${h(ctx.label(question))}</p>
    <p>${h(error ? ctx.translate('errorText') : result?.answer || ctx.translate('loading'))}</p>
    ${result?.freshness ? `<small>${h(dateRange(ctx, result.scope?.start, result.scope?.end))} · ${h(bilingual(ctx, 'Latest observation', 'آخر تاريخ مرصود'))} ${h(ctx.date(result.freshness))}</small>` : ''}
    ${result?.metrics?.length ? `<dl>${result.metrics.filter(metric => metric.value != null).slice(0, 4).map(metric => `<div><dt>${h(ctx.label(metric.label))}</dt><dd>${h(ctx.format(metric.value, metric.unit))}</dd></div>`).join('')}</dl>` : ''}
    ${result?.products?.length ? `<ul>${result.products.map(row => `<li>${h(ctx.label(row.name))} · ${h(ctx.format(row.quantity))} · ${h(ctx.label(row.risk || '—'))}</li>`).join('')}</ul>` : ''}
    ${result?.page ? pageLink(result.page, bilingual(ctx, 'Open supporting report', 'افتح التقرير الداعم'),
      `data-action="chat-evidence" data-filters="${h(JSON.stringify(filters || {}))}" data-target="${h(result.evidence_table || '')}"`) : ''}
    </article>`).join('');
}

export function renderCommerce(state, ctx) {
  return { home, store, catalog, decisions, assistant }[state.page.key](state, ctx);
}
