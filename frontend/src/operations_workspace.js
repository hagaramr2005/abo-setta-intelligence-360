import { escapeHtml as h } from './content.js';
import { icon } from './icons.js';
import { aboSettaLogo } from './assets.js';

const word = (ctx, ar, en) => ctx.index ? ar : en;
export function amount(ctx, value, unit = 'EGP') {
  if (value == null) return '<span class="unavailable-value">—</span>';
  if (['egp', 'currency', 'money'].includes(String(unit).toLowerCase()) && typeof value === 'number') {
    return `<span class="money-value"><bdi dir="ltr" class="amount-value">${h(ctx.format(value))}</bdi><span class="currency-symbol">${ctx.index ? 'جنيه' : 'EGP'}</span></span>`;
  }
  return `<bdi dir="${typeof value === 'number' ? 'ltr' : 'auto'}" class="amount-value">${h(ctx.format(value, unit))}</bdi>`;
}
export const dateText = (ctx, value) => `<bdi dir="ltr">${h(ctx.date(value))}</bdi>`;

function route(ctx, page, ar, en, className = 'workspace-link') {
  return `<a class="${className}" href="#${page}">${h(word(ctx, ar, en))}${icon('arrow', 16)}</a>`;
}

function accountLane(ctx, label, detail, value, documents, page, style, unit = 'EGP') {
  return `<a href="#${page}" class="account-lane ${style}"><span class="account-lane-symbol">${icon(style === 'sales-lane' ? 'trend' : style === 'purchases-lane' ? 'basket' : 'finance', 21)}</span>
    <span class="account-lane-name"><strong>${h(label)}</strong><small>${h(detail)}</small></span>
    <span class="account-lane-number">${amount(ctx, value, unit)}<small>${h(ctx.format(documents))} ${h(word(ctx, 'مستند', 'documents'))}</small></span>
    ${icon('arrow', 17)}</a>`;
}

function attentionLink(ctx, page, title, detail, value, severity, unit = 'count') {
  return `<a class="attention-row" href="#${page}"><i class="attention-dot ${severity}" aria-hidden="true"></i>
    <span><strong>${h(title)}</strong><small>${h(detail)}</small></span><span>${amount(ctx, value, unit)}</span>${icon('arrow', 15)}</a>`;
}

function branchRows(ctx, branches) {
  const maximum = Math.max(1, ...branches.map(branch => branch.sales || 0));
  const ordered = [...branches.filter(branch => branch.id !== '__unknown__'), ...branches.filter(branch => branch.id === '__unknown__')];
  return ordered.length ? ordered.map(branch => `<button type="button" class="branch-line${branch.id === '__unknown__' ? ' branch-unassigned' : ''}" data-action="ops-branch" data-branch="${h(branch.id)}">
    <span class="branch-line-label">${h(branch.id === '__unknown__' ? word(ctx, 'بدون فرع مؤكّد', 'No verified branch') : ctx.label(branch.label))}<small>${h(ctx.format(branch.orders))} ${h(word(ctx, 'فاتورة', 'invoices'))}</small></span>
    <span class="branch-scale"><span style="width:${Math.min(100, Math.max(0, (branch.sales || 0) / maximum * 100))}%"></span></span>
    <strong>${amount(ctx, branch.sales)}</strong>${icon('arrow', 14)}</button>`).join('') :
    `<p class="workspace-empty">${h(ctx.translate('noRows'))}</p>`;
}

export function operatingWorkspace(state, ctx) {
  const brief = state.data.operating_brief;
  if (!brief) return '';
  const {sales, purchases, account_documents: partners, attention, branches, line_scope: lineScope} = brief;
  const t = (ar, en) => word(ctx, ar, en);
  const allowReview = state.session?.role !== 'analyst';
  const reviewPage = allowReview ? 'invoice_review' : 'sales';
  const salesBasis = lineScope ? t('قيمة البنود المتطابقة مع الفواتير', 'Reconciled invoice line amounts') :
    t('قيمة البضائع بعد الخصم', 'Merchandise after discounts');
  const availableAmount = value => value != null;
  const focus = [
    attention.missing_representative > 0 && attentionLink(ctx, reviewPage, t('إسناد مندوبي البيع', 'Assign sales representatives'),
      t('فواتير عملاء بدون مندوب بيع موثّق', 'Customer invoices without a verified representative'), attention.missing_representative, 'caution'),
    attention.missing_branch > 0 && attentionLink(ctx, reviewPage, t('إسناد الفروع', 'Verify branches'),
      t('فواتير عملاء بدون فرع مؤكّد', 'Customer invoices without a verified branch'), attention.missing_branch, 'caution'),
    attention.stock_risk > 0 && attentionLink(ctx, 'inventory', t('مطابقة المخزون', 'Verify stock'),
      t('أرصدة مسجّلة تستدعي الجرد', 'Recorded stock needs a count'), attention.stock_risk, 'urgent'),
    (sales.open || 0) > 0 && attentionLink(ctx, 'finance', t('متابعة التحصيل', 'Follow up collections'),
      t('رصيد مفتوح على فواتير العملاء', 'Open customer document balance'), sales.open, 'normal', 'EGP'),
    attention.item_reconciliation > 0 && attentionLink(ctx, 'finance', t('تسوية بنود الفواتير', 'Reconcile invoice lines'),
      t('مستندات تحتاج مطابقة البنود مع الإجمالي', 'Documents requiring line reconciliation'), attention.item_reconciliation, 'urgent'),
  ].filter(Boolean);
  const heading = state.page.key === 'home' ? 'h1' : 'h2';

  return `<div class="operations-workspace">
    <section class="operation-cover">
      <div class="operation-intro">
        <div class="operation-identity">${aboSettaLogo()}<span><strong>${h(t('أبو ستة', 'Abo Setta'))}</strong><small>${h(t('ذكاء التجزئة ٣٦٠', 'Retail Intelligence 360'))}</small></span></div>
        <${heading}>${h(t('ملخص نشاط أبو ستة', 'Abo Setta business overview'))}</${heading}>
        <div class="operation-period"><span>${h(t('من', 'From'))} ${dateText(ctx, brief.start)}</span><span>${h(t('إلى', 'To'))} ${dateText(ctx, brief.end)}</span></div>
        <div class="lead-value"><span>${h(lineScope ? t('مبيعات البنود المختارة', 'Selected line sales') : t('مبيعات بضائع العملاء بعد الخصم', 'Customer merchandise sales after discounts'))}</span><strong>${amount(ctx, sales.amount)}</strong></div>
        <div class="lead-context"><span>${h(ctx.format(sales.documents))} ${h(t('فاتورة عملاء', 'customer invoices'))}</span>
          ${sales.priced_documents < sales.documents ? `<span>${h(ctx.format(sales.priced_documents))} ${h(t('فاتورة بقيمة قابلة للاحتساب', 'invoices with supported amounts'))}</span>` : ''}
        </div>
        ${route(ctx, 'sales', 'تفاصيل المبيعات', 'Sales details', 'operation-link')}
      </div>
      <div class="operation-ledger">
        <div class="operation-ledger-heading"><h2>${h(t('حركة المستندات', 'Document activity'))}</h2><span>${h(t('حسب نوع المعاملة', 'By transaction type'))}</span></div>
        ${accountLane(ctx, t('بيع للعملاء', 'Customer sales'), salesBasis, sales.amount, sales.documents, 'sales', 'sales-lane')}
        ${accountLane(ctx, t('شراء من الموردين', 'Supplier purchases'), lineScope ? t('قيمة بنود الشراء المختارة', 'Selected purchase line amounts') : t('مستندات الشراء المؤهلة', 'Eligible purchase documents'), purchases.amount, purchases.documents, 'suppliers', 'purchases-lane')}
        ${accountLane(ctx, t('حسابات الموردين والمستوردين', 'Supplier and importer accounts'), lineScope ? t('قيمة البنود في مستندات الحسابات', 'Selected account document lines') : t('مستندات حسابات مستقلة', 'Separate account documents'), partners.amount, partners.documents, 'finance', 'partner-lane')}
        <div class="financial-foot">
          ${lineScope ? `<p>${h(t('الدفعات والأرصدة تخص المستند كاملاً. امسح مرشح الفئة أو الصنف لرؤيتها.', 'Payments and balances belong to whole documents. Clear the category or product filter to see them.'))}</p>` :
            `<dl><div><dt>${h(t('مدفوع العملاء المسجّل', 'Customer payments recorded'))}</dt><dd>${amount(ctx, sales.paid)}</dd></div><div><dt>${h(t('رصيد العملاء المفتوح', 'Open customer balance'))}</dt><dd>${amount(ctx, sales.open)}</dd></div></dl>`}
          ${route(ctx, 'finance', 'المالية والتسويات', 'Finance and reconciliation')}
        </div>
      </div>
    </section>
    <div class="operation-split">
      <section class="operation-section attention-panel"><header><h2>${h(t('أمور تحتاج متابعة', 'What needs attention'))}</h2>${allowReview ? route(ctx, 'decisions', 'مركز القرارات', 'Decision centre') : ''}</header>
        <div class="attention-list">${focus.length ? focus.join('') : `<p class="workspace-empty">${h(t('لا توجد إشارات متابعة ضمن هذا النطاق من البيانات.', 'No follow-up signals in this scope.'))}</p>`}</div>
      </section>
      <section class="operation-section branch-panel"><header><h2>${h(t('أداء الفروع', 'Branch performance'))}</h2><small>${h(t('الفروع المؤكدة والمبيعات غير المسندة', 'Verified branches and unattributed sales'))}</small></header>
        <div class="branch-lines">${branchRows(ctx, branches)}</div>
        ${!availableAmount(attention.cost_coverage) || attention.cost_coverage < 100 ? `<p class="cost-message">${icon('info', 16)} ${h(t('بيانات تكلفة البيع غير مكتملة. هامش الربح يحتاج تكلفة موثّقة.', 'Recorded sales cost coverage is incomplete. Margin requires verified cost.'))}</p>` : ''}
      </section>
    </div>
  </div>`;
}
