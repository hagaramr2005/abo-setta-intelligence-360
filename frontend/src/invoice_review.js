import { escapeHtml as h } from './content.js';

const kinds = {
  branch: 'فرع الفاتورة',
  representative: 'دور الاسم المسجّل',
  product_alias: 'ربط وصف بصنف',
  split_line: 'تفصيل بند مجمّع',
};

const option = (value, label, selected, rawCode = false) => `<option value="${h(value)}"${value === selected ? ' selected' : ''}${rawCode ? ' data-record-code' : ''}>${h(label)}</option>`;
const hidden = (name, value) => `<input type="hidden" name="${name}" value="${h(value)}">`;
const field = (label, control, attributes = '') => `<label class="field" ${attributes}><span>${label}</span>${control}</label>`;
const selector = (name, rows, suggested, label = 'اختر من القائمة') => `<select name="${name}" required>
  ${option('', label, suggested)}${rows.map(row => option(row.id, row.code ? `${row.name} · ${row.code}` : row.name, suggested, Boolean(row.code))).join('')}</select>`;

export function reviewFilter(index, selected) {
  return `<label class="field review-filter"><span>نوع المراجعة</span><select data-invoice-review-filter="${index}">
    ${option('', 'كل الحالات', selected)}${Object.entries(kinds).map(([key, title]) => option(key, title, selected)).join('')}</select></label>`;
}

function component(products) {
  return `<fieldset class="component-fields"><legend>مكوّن من البند</legend>
    ${field('الصنف', selector('component_product', products, '', 'اختر صنفًا من الكتالوج'))}
    ${field('الكمية الموثقة', '<input type="text" name="component_quantity" inputmode="decimal" required maxlength="16">')}
    ${field('سعر الوحدة الموثق بالجنيه', '<input type="text" name="component_price" inputmode="decimal" required maxlength="16">')}
    <button type="button" class="button subtle" data-component-remove>إزالة المكوّن</button>
  </fieldset>`;
}

export function reviewLinkForm(resource, row, data, ctx) {
  if (!['invoice_review_queue', 'invoice_review_approved'].includes(resource)) return '';
  if (!data?.review_choices || !(row.kind in kinds)) return '';
  const choices = data.review_choices;
  const approved = resource === 'invoice_review_approved';
  const fields = [hidden('subject', row.id), hidden('kind', row.kind), hidden('expected_revision', row.revision)];
  if (approved) {
    fields.push(hidden('decision', 'clear'));
    fields.push('<p>إلغاء الربط بيرجّع عرض السجل لحالته الأصلية وبيسجّل القرار في سجل المراجعة.</p>');
  } else if (row.kind === 'branch') {
    fields.push(hidden('decision', 'confirm'));
    fields.push(field('الفرع المؤكّد', selector('target_id', choices.branches, row.suggested_id ?? '')));
  } else if (row.kind === 'representative') {
    const recorder = row.source === 'recorded_rep_label' || row.source === 'entry_operator_approved';
    fields.push(field('الدور حسب الدليل', `<select name="decision" required data-link-role>
      ${option('', 'اختر الدور', '')}
      ${option('confirm', 'مندوب البيع')}
      ${recorder ? option('entry_operator', 'مسجّل الفاتورة فقط') : ''}
    </select>`));
    fields.push(field('مندوب البيع المؤكّد', selector('target_id', choices.representatives, ''), 'data-link-representative'));
  } else if (row.kind === 'product_alias') {
    fields.push(hidden('decision', 'confirm'));
    fields.push(field('الصنف المطابق للوصف', selector('target_id', choices.products, '', 'اختر صنفًا من الكتالوج')));
    fields.push(field('وحدات الكمية', `<select name="unit" required>
      ${option('', 'اختار حسب المستند', '')}${option('standard', 'الوحدة مطابقة للصنف')}
      ${option('amount_only', 'القيمة معروفة والوحدة غير مؤكدة')}</select>`));
  } else if (row.kind === 'split_line') {
    fields.push(hidden('decision', 'confirm'));
    fields.push(`<p>مبلغ البند الأصلي ${h(ctx.format(row.source_amount, 'EGP'))}. أدخل الكمية وسعر الوحدة من المستند اللي بيثبت التفصيل.</p>`);
    fields.push(`<div data-review-components>${component(choices.products)}${component(choices.products)}</div>
      <button type="button" class="button secondary" data-component-add>أضف مكوّن</button>
      <p class="muted" data-component-total aria-live="polite"></p>`);
  }
  fields.push(field(approved ? 'سبب الإلغاء' : 'مرجع المستند ودليل الاعتماد',
    '<textarea name="evidence" minlength="3" maxlength="500" rows="3" required placeholder="رقم المستند أو وصف الدليل المتاح"></textarea>'));
  fields.push(`<label class="review-confirm"><input type="checkbox" name="approved" required>
    <span>${approved ? 'أؤكّد إلغاء القرار الحالي' : 'راجعت المستند وأؤكّد القرار'}</span></label>`);
  return `<form class="drawer-form" data-form="invoice-link">
    <h3>${approved ? 'إلغاء الربط' : kinds[row.kind]}</h3>${fields.join('')}
    <button class="button primary" type="submit">${approved ? 'تأكيد الإلغاء' : 'حفظ الاعتماد'}</button>
  </form>`;
}

const numberText = value => String(value || '').trim().replace(/[٠-٩۰-۹]/g, digit => String(digit.charCodeAt(0) % 16)).replaceAll('٫', '.');

function components(form) {
  return Array.from(form.querySelectorAll('.component-fields')).map(row => ({
    product_id: row.querySelector('[name=component_product]').value,
    quantity: numberText(row.querySelector('[name=component_quantity]').value),
    unit_price: numberText(row.querySelector('[name=component_price]').value),
  }));
}

export function reviewLinkPayload(form, snapshot) {
  const values = new FormData(form);
  return {
    action: 'link_invoice', snapshot, request_key: crypto.randomUUID(),
    kind: values.get('kind'), subject: values.get('subject'), decision: values.get('decision'),
    approved: values.has('approved'), expected_revision: values.get('expected_revision') || null,
    target_id: values.get('target_id') || null, unit: values.get('unit') || null,
    evidence: values.get('evidence'), components: components(form),
  };
}

export function reviewLinkRole(select) {
  const group = select.form.querySelector('[data-link-representative]');
  const salesperson = select.value === 'confirm';
  group.hidden = !salesperson;
  group.querySelector('select').disabled = !salesperson;
}

export function reviewLinkComponents(form, target, products, ctx) {
  const container = form.querySelector('[data-review-components]');
  if (!container) return;
  if (target.matches('[data-component-add]') && container.children.length < 12) {
    container.insertAdjacentHTML('beforeend', component(products));
    container.lastElementChild.querySelector('select').focus();
  }
  if (target.matches('[data-component-remove]') && container.children.length > 2) {
    target.closest('fieldset').remove();
    container.lastElementChild.querySelector('select').focus();
  }
  form.querySelector('[data-component-add]').disabled = container.children.length >= 12;
  for (const remove of container.querySelectorAll('[data-component-remove]')) {
    remove.disabled = container.children.length <= 2;
  }
  const value = components(form).reduce((sum, part) => sum + Math.round(Number(part.quantity) * Number(part.unit_price) * 100), 0) / 100;
  form.querySelector('[data-component-total]').textContent = Number.isFinite(value)
    ? `إجمالي المكونات ${ctx.format(value, 'EGP')}` : 'اكتب كمية وسعر صالحين لكل مكوّن.';
}
