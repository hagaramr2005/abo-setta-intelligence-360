import {escapeHtml as h} from './content.js';
import {icon} from './icons.js';

const sum = values => values.reduce((a,b)=>a+Number(b || 0),0);
const knownSum = values => values.some(v=>v!=null) ? sum(values) : null;
const ratio = (a,b) => b && a != null ? a/b : null;
const text = ctx => (ar,en) => ctx.index ? ar : en;
const money = (ctx,value) => ctx.format(value,'EGP');
const pc = (ctx,value) => value==null ? '—' : ctx.format(value*100,'%');
const button = (key,value,label,active=false) => `<button class="os-chip" data-set="${key}" data-value="${h(value)}" aria-pressed="${active}">${h(label)}</button>`;
const jump = (page,label) => `<a class="os-link" href="#${page}">${h(label)} ${icon('upRight',16)}</a>`;
const panel = (title,content,style='') => `<section class="os-panel ${style}"><h2>${h(title)}</h2>${content}</section>`;
const list = rows => `<dl class="os-list">${rows.map(([name,value])=>`<div><dt>${h(name)}</dt><dd>${h(value??'—')}</dd></div>`).join('')}</dl>`;
const choice = (key,label,items,current) => `<label class="os-choice">${h(label)}<select data-choice="${key}">${items.map(([id,title])=>`<option value="${h(id)}" ${String(id)===String(current)?'selected':''}>${h(title)}</option>`).join('')}</select></label>`;
const range = (key,label,min,max,value,step=1) => `<label class="os-range"><span>${h(label)}</span><output>${h(value)}</output><input type="range" data-slider="${key}" min="${min}" max="${max}" step="${step}" value="${value}"></label>`;
const noEvidence = ctx => `<p class="os-note">${text(ctx)('الدليل المتاح غير كافٍ لهذا النطاق.','Insufficient evidence in this scope.')}</p>`;
const productName = (p,ctx) => p.name + (p.catalog?'':text(ctx)(' · وصف بيع',' · sales label'));
const category = (p,ctx) => (ctx.index?p.category_ar:p.category) || ctx.label('Unclassified');
const invoiceLink = row => `<button class="os-chip" data-action="invoice-evidence" data-id="${h(row.id)}"><bdi dir="ltr" data-record-code>${h(row.number)}</bdi></button>`;

export function ribbon(points,ctx,selected=-1,mini=false) {
  if (!points.length) return noEvidence(ctx);
  const peak = Math.max(1,...points.map(p=>Math.abs(p.sales)));
  const coords = points.map((p,i)=>[8+(ctx.index?points.length-1-i:i)*584/Math.max(1,points.length-1),112-Math.max(0,p.sales)*94/peak]);
  const path = coords.map(([x,y],i)=>i?`L${x} ${y}`:`M${x} ${y}`).join(' ');
  const tip = p => ctx.date(p.date)+' · '+money(ctx,p.sales);
  return `<div class="ribbon ${mini?'mini':''}"><svg viewBox="0 0 600 120" preserveAspectRatio="none" aria-hidden="true">
    ${[20,66,112].map(y=>`<path d="M0 ${y}H600" stroke="currentColor" opacity=".18" stroke-dasharray="4 6"/>`).join('')}
    <path d="${path} L${coords.at(-1)[0]} 118 L${coords[0][0]} 118Z" fill="currentColor" opacity=".11"/>
    <path d="${path}" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round" stroke-width="2.6" vector-effect="non-scaling-stroke"/></svg>
    ${coords.map(([x,y],i)=>`<button data-point="${i}" aria-label="${h(tip(points[i]))}" title="${h(tip(points[i]))}" style="left:${x/6}%;top:${y/1.2}%" class="${i===selected?'selected':''} ${points[i].unusual?'spike':''}"></button>`).join('')}</div>
    <div class="ribbon-axis"><span>${ctx.date(points[0].date)}</span><span>${ctx.date(points.at(-1).date)}</span></div>`;
}

export function front(state,ctx) {
  const d=state.data, t=text(ctx), brief=d.operating_brief, rows=d.history||[];
  const picked=rows[state.studio?.point];
  const recent=rows.slice(-5), prior=rows.slice(-10,-5);
  const current=sum(recent.map(r=>r.sales)), before=sum(prior.map(r=>r.sales));
  const delta=prior.length===5?ratio(current-before,before):null;
  return `<section class="overture">
    <div class="silk"><div class="hero-copy">
      <div class="eyebrow">${icon('calendar',16)} ${ctx.date(brief.start)} — ${ctx.date(brief.end)}</div>
      <h1>${t('نبض التجارة','Business pulse')}</h1>
      <p>${t('مبيعات العملاء بعد الخصم','Customer sales after discounts')}</p>
      <strong>${money(ctx,brief.sales.amount)}</strong>
      <div class="hero-links">${jump('universe',t('استكشف عالم التجارة','Explore the universe'))}${jump('assistant',t('اسأل المساعد','Ask the copilot'))}</div>
    </div></div>
    <div class="pulse"><header><h2>${t('حركة المبيعات','Sales rhythm')}</h2>${jump('timeline',t('رحلة الزمن','Time machine'))}</header>
      <div class="readout" aria-live="polite">${picked?ctx.date(picked.date)+' · '+money(ctx,picked.sales):ctx.format(rows.length)+' '+t('يوم بيع مرصود','observed sales days')}</div>
      ${ribbon(rows,ctx,Number(state.studio?.point??-1),true)}
      ${delta!=null?`<p><b>${pc(ctx,delta)}</b> ${t('تغيّر آخر خمسة أيام بيع مرصودة عن الخمسة السابقة','change over the last five observed sales days versus the previous five')}</p>`:''}
    </div>
    <div class="launch">
      ${[['dna','basket',t('بصمة الصنف','Product DNA'),'embellishments'],['landscape','inventory',t('خريطة المخزون','Inventory landscape'),'textiles'],['affinity','lines',t('علاقات السلة','Basket links'),'fasteners']].map(([key,symbol,label,image])=>`<a href="#${key}"><img src="/cover-${image}-320.webp" alt=""><span>${label}</span>${icon('upRight',18)}</a>`).join('')}
    </div>
    <div class="signal"><header>${icon('bolt',21)} ${t('أولوية المتابعة','Follow-up priority')}</header>
      <strong>${brief.sales.open!=null?money(ctx,brief.sales.open):ctx.format(brief.attention.stock_risk)}</strong>
      <p>${brief.sales.open!=null?t('رصيد مفتوح على فواتير العملاء','Open customer invoice balance'):t('أصناف تحتاج إلى جرد','Items needing a count')}</p>
      ${jump('radar',t('رادار الفرص','Opportunity radar'))}</div>
    </section>
    <div class="explore-bar">${[['leakage','مسارات الربح','Profit flows'],['predict','مختبر التنبؤ','Predictions'],['twin','محاكاة قرار','Simulate a decision'],['experiments','معمل التجارب','Experiments'],['memory','ذاكرة القرارات','Memory']].filter(([key])=>state.session.role==='owner'||!['memory','experiments'].includes(key)).map(([key,ar,en])=>jump(key,t(ar,en))).join('')}</div>`;
}

function connections(d,ctx) {
  const t=text(ctx), nodes=new Map();
  function add(key,label,kind,value,record) {
    if (!nodes.has(key)) nodes.set(key,{key,label,kind,value,record,edges:new Set()});
    return key;
  }
  function connect(a,b) {
    nodes.get(a).edges.add(b);
    nodes.get(b).edges.add(a);
  }
  const root=add('sales',t('المبيعات','Sales'),t('إيراد البضائع','Revenue'),money(ctx,d.summary.sales));
  for(const p of d.products) {
    const item=add('p:'+p.id,p.name,p.catalog?t('صنف','Product'):t('وصف بيع','Sales description'),p.sku,p);
    connect(item,add('c:'+p.category_id,category(p,ctx),t('الفئة','Category')));
    if(p.variant) connect(item,add('v:'+p.id+':'+p.variant,p.variant,t('متغير','Variant')));
    if(p.quantity!=null) connect(item,add('s:'+p.id,t('مخزون ','Stock · ')+p.name,t('الرصيد','Balance'),ctx.format(p.quantity)));
    for(const vendor of p.suppliers||[]) connect(item,add('u:'+vendor.id,vendor.name,t('مورّد','Supplier')));
  }
  const groups=new Map();
  for(const r of d.invoices) for(const line of r.lines) {
    const id=nodes.get('p:'+line.key)?.record?.category_id;
    if(id && line.sales!=null) groups.set(id,(groups.get(id)||0)+line.sales);
  }
  for(const [id,total] of [...groups].sort((a,b)=>b[1]-a[1])) {
    const key='c:'+id;
    nodes.get(key).value=t('مبيعات البنود · ','Line revenue · ')+money(ctx,total);
    connect(root,key);
  }
  for(const r of d.invoices) {
    const doc=add('i:'+r.id,r.number,t('فاتورة','Invoice'),money(ctx,r.net),r);
    if(r.net!=null) connect(doc,root);
    if(r.customer_id && r.customer_id!=='__unknown__') connect(doc,add('b:'+r.customer_id,r.customer,t('عميل','Customer')));
    for(const l of r.lines) {
      connect(doc,'p:'+l.key);
      if(l.cost!=null && l.sales!=null) {
        const profit=add('g:'+r.id+':'+l.key,t('ربح البنود','Line profit'),t('جزئي','Partial'),money(ctx,sum(r.lines.filter(x=>x.key===l.key&&x.cost!=null&&x.sales!=null).map(x=>x.sales-x.cost))));
        connect(profit,doc);
        connect(profit,'p:'+l.key);
      }
    }
  }
  return nodes;
}

function orbit(center,neighbors,key) {
  return `<div class="orbit">
    <svg viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true">${neighbors.map((row,i)=>{
      const angle=i*2*Math.PI/neighbors.length;
      return `<path d="M50 50 Q${50+22*Math.cos(angle+.38)} ${50+22*Math.sin(angle+.38)} ${50+35*Math.cos(angle)} ${50+35*Math.sin(angle)}" stroke="currentColor" stroke-width=".28" fill="none"/>`;
    }).join('')}</svg>
    <strong>${h(center)}</strong>
    ${neighbors.map((row,i)=>{
      const angle=i*2*Math.PI/neighbors.length;
      return `<button data-set="${key}" data-value="${h(row.key)}" style="left:${50+35*Math.cos(angle)}%;top:${50+35*Math.sin(angle)}%" title="${h(row.label)}"><small>${h(row.kind)}</small>${h(row.label)}</button>`;
    }).join('')}</div>`;
}

function universe(d,s,ctx) {
  const t=text(ctx), nodes=connections(d,ctx), center=nodes.get(s.node)||nodes.get('sales');
  const adjacent=[...center.edges].map(key=>nodes.get(key));
  const offset=Number(s.offset||0), isolated=s.isolate==='yes';
  return `<div class="split wide"><section class="space">
    ${choice('node',t('انتقل إلى كيان','Jump to entity'),[...nodes.values()].map(n=>[n.key,n.kind+' · '+n.label]),center.key)}
    ${orbit(center.label,isolated?[]:adjacent.slice(offset,offset+8),'node')}
    <div class="os-tools">${button('isolate',isolated?'no':'yes',isolated?t('إظهار الروابط','Reveal links'):t('عزل العنصر','Isolate'),isolated)}
    ${!isolated&&adjacent.length>8?button('offset',(offset+8>=adjacent.length?0:offset+8),t('روابط أخرى','More links')):''}
    ${button('node','sales',t('العودة للمبيعات','Reset to sales'))}</div></section>
    ${panel(center.kind,`<h3>${h(center.label)}</h3><strong class="big">${h(center.value)}</strong>
      ${center.key.startsWith('p:')?button('openDNA',center.record.id,t('افتح البصمة','Open DNA')):''}
      ${center.key.startsWith('i:')?invoiceLink(center.record):''}
      <p>${ctx.format(adjacent.length)} ${t('روابط موثّقة','verified links')}</p>
      <div class="scroll-list">${adjacent.map(n=>button('node',n.key,n.kind+' · '+n.label)).join('')}</div>
      <small>${t('روابط الفئة تشمل التصنيف بالوصف. يظهر الربح والمتغير عند وجود تكلفة أو متغير موثّق.','Categories include description rules. Profit and variants require recorded costs or variant data.')}</small>`)}
    </div>`;
}

function changeStory(now,prev,ctx) {
  if(!prev.length || now.length!==prev.length) return '';
  const t=text(ctx);
  function windowStats(rows) {
    const sales=sum(rows.map(r=>r.sales)), orders=sum(rows.map(r=>r.orders));
    const branches=new Map();
    for(const row of rows) for(const [id,item] of Object.entries(row.branches||{})) {
      branches.set(id,{name:item.name,sales:(branches.get(id)?.sales||0)+item.sales});
    }
    return {sales,orders,average:ratio(sales,orders),branches};
  }
  const a=windowStats(now), b=windowStats(prev);
  if(a.average==null || b.average==null) return '';
  const volume=(a.orders-b.orders)*b.average;
  const changes=[...a.branches].filter(([id])=>b.branches.has(id)).map(([id,r])=>
    [ctx.label(r.name),r.sales-b.branches.get(id).sales]).sort((x,y)=>Math.abs(y[1])-Math.abs(x[1]));
  const dates=rows=>ctx.date(rows[0].date)+' — '+ctx.date(rows.at(-1).date);
  return panel(t('إيه اللي اتغيّر؟','What changed?'),`<p>${dates(now)} ${t('مقابل','vs')} ${dates(prev)}</p>
    ${list([[t('فرق المبيعات','Revenue change'),money(ctx,a.sales-b.sales)],
    [t('تغيّر عدد الفواتير بمتوسط الفاتورة السابق','Order change at prior average ticket'),money(ctx,volume)],
    [t('تغيّر متوسط الفاتورة بعدد الفواتير الحالي','Ticket change at current volume'),money(ctx,(a.average-b.average)*a.orders)]])}
    ${changes.length?`<h3>${t('فرق المبيعات للفروع المرصودة في الفترتين','Sales change for branches observed in both windows')}</h3>${list(changes.map(([name,v])=>[name,money(ctx,v)]))}`:''}
    <p>${t('ده تفصيل حسابي للفرق بين أيام البيع المسجلة. راجع الفواتير قبل استنتاج السبب.','This breaks down observed selling days arithmetically. Review invoices before attributing causes.')}</p>
    ${jump('sales',t('راجع الفواتير','Review invoices'))}`);
}

function trend(d,s,ctx) {
  const t=text(ctx), rows=d.history;
  if(!rows.length) return noEvidence(ctx);
  const i=Math.min(rows.length-1,Number(s.point??rows.length-1)), row=rows[i];
  const n=Number(s.window||5), now=rows.slice(Math.max(0,i-n+1),i+1), prev=rows.slice(Math.max(0,i+1-2*n),Math.max(0,i+1-n));
  const a=sum(now.map(r=>r.sales)), b=prev.length===n?sum(prev.map(r=>r.sales)):null;
  const bills=d.invoices.filter(r=>r.date===row.date);
  const branches=[...new Set(bills.map(r=>r.branch))].map(name=>[ctx.label(name),money(ctx,knownSum(bills.filter(r=>r.branch===name).map(r=>r.net)))]);
  const future=d.revenue.predictions;
  return `<div class="split wide">${panel(t('أيام البيع المرصودة','Observed selling days'),`<strong class="big">${money(ctx,row.sales)}</strong>
    ${ribbon(rows,ctx,i)}${range('point',t('يوم البيع','Observation'),0,rows.length-1,i)}
    <div class="os-tools">${[1,3,5,7].map(w=>button('window',w,ctx.format(w)+' '+t('أيام','days'),n===w)).join('')}</div>
    ${list([[t('الفترة حتى اليوم المختار','Window ending on selection'),money(ctx,a)],[t('الفترة السابقة بنفس عدد أيام البيع','Prior equal selling-day window'),money(ctx,b)],[t('التغير','Change'),pc(ctx,b==null?null:ratio(a-b,b))]])}
    <p>${t('النقاط المرجانية تتجاوز ثلاثة انحرافات مطلقة وسيطة عن وسيط آخر ٧ إلى ١٤ مشاهدة.','Coral points differ from the previous 7–14 observations by over three median absolute deviations.')}</p>`,'pine')}
    ${panel(ctx.date(row.date),`<p>${ctx.format(row.orders)} ${t('فاتورة مسعّرة','priced invoices')}</p>${list(branches)}
    <div class="os-tools">${bills.map(invoiceLink).join('')}</div>${jump('sales',t('تفاصيل المبيعات','Sales detail'))}`)}</div>
    ${changeStory(now,prev,ctx)}
    ${panel(t('بعد آخر مشاهدة · تقديرات مشروطة بالنشاط','Beyond the last observation · conditional estimates'),future.length?`<div class="future">${future.map(p=>`<div>${h(p.step)}<strong>${money(ctx,p.forecast)}</strong><small>${p.lower==null?'—':ctx.format(p.lower)+' – '+ctx.format(p.upper)}</small></div>`).join('')}</div>${jump('predict',t('فحص الاختبار التاريخي','Inspect validation'))}`:noEvidence(ctx),'future-panel')}`;
}

function itemStats(d,p) {
  const bills=d.invoices.filter(r=>r.lines.some(l=>l.key===p.id));
  const lines=bills.flatMap(r=>r.lines.filter(l=>l.key===p.id));
  const units=knownSum(lines.map(l=>l.units)), sales=knownSum(lines.map(l=>l.sales));
  const cost=lines.length&&lines.every(l=>l.cost!=null&&l.sales!=null)?sum(lines.map(l=>l.cost)):null;
  const customers=new Set(bills.map(r=>r.customer_id).filter(id=>id&&id!=='__unknown__'));
  const rules=d.rules.filter(r=>r.a===p.id||r.b===p.id).sort((a,b)=>b.count-a.count);
  const prices=lines.filter(l=>l.sales!=null&&l.units>0).map(l=>l.sales/l.units);
  return {bills,lines,units,sales,cost,customers,rules,prices};
}

function dna(d,s,ctx) {
  const t=text(ctx), p=d.products.find(item=>item.id===s.item)||d.products.find(item=>!item.catalog)||d.products[0];
  if(!p) return noEvidence(ctx);
  const stats=itemStats(d,p), {bills,units,sales,cost,customers,rules,prices}=stats;
  const pred=d.product_forecasts[p.id]?.predictions[0];
  const axes=[[t('حصة الفواتير','Invoice share'),ratio(bills.length,d.summary.orders)],[t('حصة المبيعات','Revenue share'),ratio(sales,d.summary.sales)],
    [t('العملاء المعروفون لكل فاتورة','Distinct buyers per invoice'),ratio(customers.size,bills.length)],
    [t('أقوى تلازم متكرر','Top repeated pairing'),rules.length?ratio(rules[0].count,bills.length):null],
    [t('تغطية التكلفة','Cost coverage'),ratio(stats.lines.filter(l=>l.cost!=null).length,stats.lines.length)]];
  const axis=Number(s.axis||0);
  const arms=axes.map(([,value],i)=>{
    const angle=i*2*Math.PI/axes.length;
    const length=110*Math.sqrt(Math.max(0,Math.min(1,value||0)));
    return [150+length*Math.sin(angle),150-length*Math.cos(angle)];
  });
  const seasons=new Map();
  for(const line of stats.lines) {
    const month=String(line.date).slice(0,7);
    if(line.sales!=null) seasons.set(month,(seasons.get(month)||0)+line.sales);
  }
  return `${choice('item',t('صنف أو وصف مسجل','Catalog item or description'),d.products.map(x=>[x.id,productName(x,ctx)]),p.id)}
    <div class="split">${panel(p.name,`<p>${h(category(p,ctx))} · ${p.catalog?t('سجل صنف','Catalog item'):t('وصف مستقل عن المخزون','Unlinked invoice description')}</p>
      <svg class="fingerprint" viewBox="0 0 300 300" role="img" aria-label="${t('حصص على مقياس الجذر التربيعي','Square root scale shares')}">
        ${[22,44,66,88,110].map(r=>`<circle cx="150" cy="150" r="${r}" fill="none" stroke="currentColor" opacity=".25"/>`).join('')}
        ${arms.map(([x,y],i)=>`<g transform="rotate(${i*72} 150 150)"><path d="M150 150V40" stroke="currentColor" opacity=".4"/><text x="150" y="25" text-anchor="middle" fill="currentColor" transform="rotate(${-i*72} 150 20)">${ctx.format(i+1)}</text></g>`).join('')}
        <polygon points="${arms.map(pt=>pt.join(',')).join(' ')}" fill="#dcb67766" stroke="#f6cc83" stroke-width="2"/>
        ${arms.map(([x,y],i)=>`<circle cx="${x}" cy="${y}" r="${i===axis?9:4}" fill="${i===axis?'#ffae81':'#ffdd99'}"/>`).join('')}</svg>
        <div class="os-tools">${axes.map(([label],i)=>button('axis',i,ctx.format(i+1)+' · '+label,i===axis)).join('')}</div>
        <p aria-live="polite">${axes[axis][0]} <strong>${pc(ctx,axes[axis][1])}</strong></p>
        ${button('openNode','p:'+p.id,t('تتبّع العلاقات','Explore relationships'))}`,'pine')}
      ${panel(t('سلوك الشراء والتكلفة','Purchase and cost profile'),`${list([
        [t('المبيعات','Revenue'),money(ctx,sales)],[t('الكمية المباعة','Sold units'),ctx.format(units)],
        [t('مجمل الربح','Gross profit'),money(ctx,cost==null?null:sales-cost)],
        [t('سرعة المخزون','Velocity'),ctx.format(p.velocity)],[t('الرصيد','Stock'),ctx.format(p.quantity)],
        [t('فواتير متكررة لنفس العملاء المعروفين','Repeat invoices from known buyers'),ctx.format(bills.filter(b=>customers.has(b.customer_id)).length-customers.size)],
        [t('نطاق سعر الوحدة بعد الخصم','Net unit price range'),prices.length?money(ctx,Math.min(...prices))+' – '+money(ctx,Math.max(...prices)):null],
        [t('مستندات مرتجع مرتبطة','Linked return documents'),ctx.format(p.returns)],
        [t('طلب يوم بيع الصنف التالي','Next item selling-day demand'),ctx.format(pred?.forecast)]
      ])}<h3>${t('المبيعات حسب الشهر','Sales by month')}</h3>${list([...seasons].sort().map(([m,v])=>[m,money(ctx,v)]))}
      <p>${t('الشرطة تعني نقص الدليل. قياس حساسية السعر يتطلب تجربة مضبوطة، والموسمية تحتاج دورات متكررة.','A dash marks missing evidence. Sensitivity needs a controlled price test and seasonality needs repeated cycles.')}</p>
      <p>${!p.catalog?t('راجع مطابقة الوصف بكود الصنف قبل قرارات التوريد.','Verify the catalog link before replenishment.'):p.quantity===0?t('راجع الجرد الفعلي قبل الشراء.','Check physical count before ordering.'):t('راجع تكلفة البيع وربط البنود.','Verify sale costs and item links.')}</p>
      ${rules.length?button('openPair',p.id,t('استكشف المنتجات المصاحبة','Explore pairings')):''}
      <div class="os-tools">${bills.slice(0,6).map(invoiceLink).join('')}</div>`)}</div>`;
}

function affinity(d,s,ctx) {
  const t=text(ctx), names=new Map(d.products.map(p=>[p.id,p.name]));
  const keys=[...new Set(d.rules.flatMap(r=>[r.a,r.b]))];
  if(!keys.length) return noEvidence(ctx);
  const item=keys.includes(s.pair)?s.pair:keys[0];
  const rules=d.rules.filter(r=>r.a===item||r.b===item).map(r=>({...r,other:r.a===item?r.b:r.a,confidence:r.a===item?r.forward:r.reverse}));
  const active=rules.find(r=>r.other===s.related)||rules[0];
  const evidence=d.invoices.filter(r=>[item,active.other].every(key=>r.lines.some(l=>l.key===key&&l.units)));
  return `<div class="split wide"><div class="space">
    ${choice('pair',t('ابدأ من','Starting item'),keys.map(k=>[k,names.get(k)]),item)}
    ${orbit(names.get(item),rules.slice(0,8).map(r=>({key:r.other,label:names.get(r.other),kind:pc(ctx,r.confidence)})),'related')}
    ${choice('related',t('الصنف المصاحب','Paired item'),rules.map(r=>[r.other,names.get(r.other)]),active.other)}
    </div>${panel(t('فرصة بيع مشترك','Cross-sell evidence'),`<h3>${h(names.get(item))} + ${h(names.get(active.other))}</h3>
    ${list([[t('السلال المفصّلة','Itemized baskets'),ctx.format(d.documents)],[t('مرات الشراء معًا','Together'),ctx.format(active.count)],
      [t('حصة السلال','Support'),pc(ctx,active.support)],[t('احتمال المصاحب مع الصنف','Confidence'),pc(ctx,active.confidence)],[t('قوة الارتباط','Lift'),ctx.format(active.lift)]])}
    <p>${active.lift>1?t('جرّب عرضهما معًا وقارن النتائج بفترة مماثلة.','Test adjacent placement against a comparable period.'):t('لا يظهر ارتباط أعلى من المصادفة.','No positive association above independence.')}</p>
    <small>${t('الحد الأدنى فاتورتان. الأوصاف اليدوية تظل مستقلة عن أكواد المخزون.','Minimum two invoices. Manual descriptions are distinct from stock codes.')}</small>
    <div class="os-tools">${button('pair',active.other,t('اعكس اتجاه العلاقة','Reverse direction'))}${button('openDNA',item,t('البصمة','Profile'))}</div>
    <div class="os-tools">${evidence.map(invoiceLink).join('')}</div>`)}</div>`;
}

function leakage(d,s,ctx) {
  const t=text(ctx), m=d.summary;
  if(m.subtotal==null) return noEvidence(ctx);
  const adjustments=m.adjusted==null?null:m.sales-m.adjusted;
  const stages=[
    [t('قيمة البضائع','Subtotal'),m.subtotal,'sales'],
    [t('خصومات الفواتير','Invoice discounts'),m.discount,'discount'],
    [t('المبيعات بعد الخصم','Merchandise sales'),m.sales,'sales'],
    [t('تسوية المرتجعات','Return adjustment'),adjustments,'returns'],
    [t('بعد المرتجعات','After returns'),m.adjusted,'returns'],
  ];
  const selected=stages[Number(s.stage??1)], max=Math.max(1,m.subtotal,m.sales,m.adjusted);
  const width=Math.max(0,Math.min(150,150*m.discount/max));
  const evidence=d.invoices.filter(r=>selected[2]==='discount'?r.discount>0:r.net!=null).sort((a,b)=>b.discount-a.discount);
  const flow=`<svg class="flow" viewBox="0 0 600 230" aria-label="${t('توزيع إجمالي البضائع','Subtotal allocation')}" role="img">
    <path d="M30 34 C280 34 310 12 570 12 V${162-width} C310 ${162-width} 280 ${184-width} 30 ${184-width}Z" fill="#59bb9c" opacity=".78" data-set="stage" data-value="2"/>
    <path d="M30 ${184-width} C300 ${184-width} 300 ${209-width} 570 ${209-width} V209 C300 209 300 184 30 184Z" fill="#ffb379" data-set="stage" data-value="1"/>
    <rect x="23" y="34" width="10" height="150" fill="#e9d8ae"/><rect x="568" y="12" width="10" height="${150-width}" fill="#a6efc6"/>
    <rect x="568" y="${209-width}" width="10" height="${width}" fill="#ffab84"/></svg>`;
  return `<div class="split wide">${panel(t('من البضائع إلى صافي البيع','From merchandise to net sales'),`<div class="os-tools">${button('flow','stream',t('تدفّق القيمة','Sankey'),s.flow!=='steps')}${button('flow','steps',t('التغيّر التراكمي','Waterfall'),s.flow==='steps')}</div>
    ${s.flow==='steps'?`<div class="waterfall">${stages.map(([label,value],i)=>{
      const floor=i===1?m.sales:i===3?Math.min(m.sales,m.adjusted):0;
      return `<button data-set="stage" data-value="${i}" aria-label="${h(label)}"><i style="bottom:${floor/max*95}%;height:${Math.abs(value||0)/max*95}%"></i></button>`;
    }).join('')}</div>`:flow}
    <div class="os-tools">${stages.map(([label,value],i)=>button('stage',i,label+' · '+money(ctx,value),stages[i]===selected)).join('')}</div>
    <p>${t('الخصومات والمرتجعات تخفض المبيعات. إثبات خسارة الربح يحتاج تكلفة تاريخية.','Discounts and returns affect sales. Profit loss requires historic costs.')}</p>`,'pine')}
    ${panel(selected[0],`<strong class="big">${money(ctx,selected[1])}</strong>
      ${list([[t('تغطية التكلفة','Cost coverage'),ctx.format(m.costs.coverage,'%')],[t('الربح على البنود المغطاة فقط','Gross profit on costed lines'),money(ctx,m.costs.gross_profit)],[t('مصروفات الفترة والفرع','Period and branch expenses'),money(ctx,m.expenses)]])}
      ${selected[2]==='returns'?jump('finance',t('فحص المرتجعات','Inspect returns')):`<div class="scroll-list">${evidence.map(r=>`<div>${invoiceLink(r)} ${money(ctx,selected[2]==='discount'?r.discount:r.net)}</div>`).join('')}</div>`}
      ${range('recover',t('فرضية خفض الخصومات ٪','Assumed discount reduction %'),0,100,s.recover??10)}
      <p>${t('فرصة تقديرية بثبات الحجم','Scenario at constant volume')} · ${money(ctx,m.discount*(s.recover??10)/100)}</p>${jump('twin',t('اختبر الفرضيات','Test assumptions'))}`)}</div>`;
}

function radar(d,s,ctx,state) {
  const t=text(ctx), m=d.summary, share=Number(s.capture??10)/100;
  const ops=[];
  function add(name,value,urgency,confidence,effort,risk,target,reason) {
    if(value>0) ops.push({name,value,urgency,confidence,effort,risk,target,reason,score:value*share*urgency*confidence/(effort*risk)});
  }
  add(t('مراجعة التحصيل','Review collections'),m.balance,3,3,2,1,'finance',t('سيولة محتملة من الأرصدة المفتوحة','Potential cash from open balances'));
  add(t('ضبط الخصومات','Review discounts'),m.discount,2,2,2,2,'leakage',t('خصومات مسجلة، مع افتراض ثبات الطلب','Recorded discounts assuming stable demand'));
  for(const rule of d.rules.filter(r=>r.lift>1)) {
    const a=d.products.find(p=>p.id===rule.a), b=d.products.find(p=>p.id===rule.b);
    const base=d.invoices.filter(r=>r.lines.some(l=>l.key===rule.a)&&!r.lines.some(l=>l.key===rule.b));
    const prices=d.invoices.flatMap(r=>r.lines).filter(l=>l.key===rule.b&&l.sales>0&&l.units>0).map(l=>l.sales/l.units);
    if(!prices.length) continue;
    add(a.name+' + '+b.name,base.length*sum(prices)/prices.length,1,rule.count>=5?2:1,2,3,'affinity',
      t('بيع وحدة مصاحبة بمتوسط سعرها في جزء من السلال المتبقية','One add-on at average unit price in a share of eligible baskets')+' · '+ctx.format(base.length)+' / '+ctx.format(rule.count)+' '+t('معًا','together'));
    if(ops.at(-1)?.name===a.name+' + '+b.name) Object.assign(ops.at(-1),{pair:rule.a,related:rule.b});
  }
  ops.sort((a,b)=>b.score-a.score);
  const active=ops[Number(s.op)]||ops[0];
  if(!active) return noEvidence(ctx);
  return `<div class="split wide">${panel(t('الأولوية حسب الأثر المرجّح','Weighted priority'),`${range('capture',t('نسبة التحقق المفترضة ٪','Assumed capture %'),1,100,s.capture??10)}
    <div class="scroll-list rankings">${ops.map((op,i)=>`<button data-set="op" data-value="${i}" aria-pressed="${op===active}"><span>${h(op.name)}</span><strong>${money(ctx,op.value*share)}</strong><i style="width:${100*op.score/ops[0].score}%"></i></button>`).join('')}</div>`)}
    ${panel(active.name,`<strong class="big">${money(ctx,active.value*share)}</strong><p>${h(active.reason)}</p>
    ${list([[t('الإلحاح','Urgency'),active.urgency],[t('الثقة','Confidence'),active.confidence],[t('المجهود','Effort'),active.effort],[t('المخاطر','Risk'),active.risk]])}
    <p>${t('درجات تقديرية من ١ إلى ٣. الترتيب حسب الأثر × الإلحاح × الثقة ÷ المجهود ÷ المخاطر. الفرص تتداخل ولا تُجمع.','Judgment scores from 1 to 3. Rank by impact × urgency × confidence ÷ effort ÷ risk. Opportunities overlap.')}</p>
    ${active.pair?button('opPair',active.pair,t('افحص السلة','Inspect baskets')).replace('<button ',`<button data-related="${h(active.related)}" `):jump(active.target,t('افحص الأدلة','Inspect evidence'))}
    ${state.session.role==='owner'?jump('experiments',t('صمّم تجربة','Design experiment')):''}`,'pine')}</div>`;
}

function twin(d,s,ctx) {
  const t=text(ctx), m=d.summary;
  if(m.sales==null||!m.subtotal) return noEvidence(ctx);
  const baseCost=m.costs.coverage===100?m.costs.cogs:null;
  const rates=[
    ['price','تغيير السعر ٪','Price change %',-50,100,0],['discount','خصم إضافي ٪','Additional discount %',0,60,0],
    ['stock','تغيير كمية المخزون ٪','Stock quantity change %',-100,100,0],
    ['supplier','تغيير تكلفة المورد ٪','Supplier cost change %',-50,100,0],
    ['marketing','ميزانية تسويق إضافية','Extra marketing budget',0,50000,0,100],
    ['overhead','تغيير المصروفات ٪','Expense change %',-100,100,0],
    ['mix','حصة التشكيلة المتاحة ٪','Retained assortment %',0,100,100],
    ['response','استجابة الطلب المفترضة ٪','Assumed demand response %',-80,100,0],
    ['uncertainty','نطاق عدم اليقين ٪','Demand uncertainty %',0,50,10]];
  if(baseCost==null) rates.push(['cost','تكلفة مفترضة كنسبة من البيع ٪','Assumed cost as % of sales',0,100,60]);
  const v=Object.fromEntries(rates.map(([key,,,,,start])=>[key,Number(s[key]??start)]));
  const cost=baseCost??m.sales*v.cost/100, expenses=m.expenses??0;
  const baseline=m.sales-cost-expenses;
  function scenario(delta) {
    const volume=Math.max(0,Math.min(1+v.stock/100,1+(v.response+delta)/100))*v.mix/100;
    const revenue=m.sales*(1+v.price/100)*(1-v.discount/100)*volume;
    const contribution=revenue-cost*volume*(1+v.supplier/100)-v.marketing-expenses*(1+v.overhead/100);
    return {revenue,contribution};
  }
  const center=scenario(0);
  const cases=[scenario(-v.uncertainty),center,scenario(v.uncertainty)].sort((a,b)=>a.contribution-b.contribution);
  const max=Math.max(1,...cases.map(row=>Math.abs(row.contribution)),Math.abs(baseline));
  return `<div class="split">${panel(t('متغيرات المحاكاة','Simulation controls'),`${rates.map(([key,ar,en,min,max,start,step])=>range(key,t(ar,en),min,max,v[key],step)).join('')}${button('resetTwin','',t('استعادة الافتراضات','Reset assumptions'))}`)}
    ${panel(t('محاكاة · فائض تشغيلي تقديري','Simulation · modeled operating surplus'),`<strong class="big">${money(ctx,center.contribution)}</strong>
    ${list([[t('المبيعات المتوقعة في السيناريو','Scenario revenue'),money(ctx,center.revenue)],[t('فرق الفائض عن الأساس','Surplus change'),money(ctx,center.contribution-baseline)]])}
    ${[[t('الأساس','Baseline'),baseline],[t('الأدنى','Worst'),cases[0].contribution],[t('المركزي','Central'),center.contribution],[t('الأعلى','Best'),cases.at(-1).contribution]].map(([name,value])=>`<div class="meter">${name} · ${money(ctx,value)}<i style="width:${Math.abs(value)*100/max}%;background:${value<0?'#ee997f':'#dbbb78'}"></i></div>`).join('')}
    <p>${t('نفترض أن كمية الأساس تغطي الطلب الحالي وأن المبيعات تتناسب مع التشكيلة المتاحة. غيّر الاستجابة لتقدير أثر التسويق والسعر.','Baseline stock covers current demand. Sales scale with retained range. Set the demand response to model marketing and price effects.')}</p>
    <p>${t('مصروفات الفترة والفرع بالكامل، وغيابها محسوب بصفر. حدود السيناريو حسب استجابة الطلب.','Full period and branch expenses, zero if missing. Bounds reflect demand assumptions.')}</p>
    ${baseCost==null?`<p>${t('التكلفة مفترضة لنقص التغطية. كل النتائج محاكاة.','Incomplete cost coverage. All results use a cost assumption.')}</p>`:''}`,'pine')}</div>`;
}

function landscape(d,s,ctx) {
  const t=text(ctx), items=d.products.filter(p=>p.catalog);
  const modes=[['reference_value',t('رأس المال المرجعي','Reference capital')],['velocity',t('سرعة البيع','Velocity')],['sales',t('المبيعات','Sales')],['margin',t('هامش الربح','Margin')],['coverage_days',t('أيام التغطية','Coverage days')],['idle',t('أيام منذ الحركة','Days since movement')],['quantity',t('الرصيد','Quantity')]];
  const mode=s.metric||'reference_value';
  if(!items.length) return noEvidence(ctx);
  items.sort((a,b)=>(b[mode]??-Infinity)-(a[mode]??-Infinity));
  const max=Math.max(1,...items.map(p=>Math.abs(p[mode]||0)));
  const selected=items.find(p=>p.id===s.tile)||items[0];
  const fmt=p=>ctx.format(p[mode],mode==='margin'?'%':['reference_value','sales'].includes(mode)?'EGP':'');
  return `<div class="os-tools">${modes.map(([key,label])=>button('metric',key,label,mode===key)).join('')}${jump('inventory',t('عرض الجداول','Open tables'))}</div>
    <div class="split wide">${panel(t('توزيع الأصناف','Item distribution'),`<p>${t('الأكبر مساحة أعلى قيمة مطلقة. المرجاني للخطر والرمادي لنقص البيانات. العمر هنا منذ آخر حركة موثقة.','Area follows magnitude. Coral marks stock risk, gray means missing data. Age is time since last movement.')}</p>
    <div class="land">${items.map(p=>{
      const size=p[mode]==null?1:1+Math.round(Math.sqrt(Math.abs(p[mode])/max)*3);
      return `<button data-set="tile" data-value="${h(p.id)}" style="--size:${size}" title="${h(p.name+' · '+fmt(p))}" aria-pressed="${p===selected}" class="${['Zero recorded stock','Negative stock','Potential stockout'].includes(p.risk)?'risk':p[mode]==null?'absent':''}">${h(p.name)}<small>${fmt(p)}</small></button>`;
    }).join('')}</div>`)}
    ${panel(selected.name,`<p>${h(ctx.label(selected.risk||'—'))}</p>${list(modes.map(([key,label])=>[label,ctx.format(selected[key],key==='margin'?'%':'')]))}
    ${button('openDNA',selected.id,t('بصمة الصنف','Product DNA'))}${jump('inventory',t('الأرصدة والحركات','Balances and movements'))}`,'pine')}</div>`;
}

function predictive(d,s,ctx) {
  const t=text(ctx), retention=d.retention;
  const models=[['revenue',t('مبيعات يوم نشط','Active-day revenue')],['demand',t('وحدات يوم بيع مفصّل','Itemized selling-day units')]];
  const perItem=Object.entries(d.product_forecasts);
  const key=s.model||'revenue';
  const f=d.product_forecasts[key]||d[key]||d.revenue;
  const stock=d.products.filter(p=>p.catalog&&p.coverage_days!=null);
  const product=d.products.find(p=>p.id===key);
  const labels=[...models,...perItem.map(([id])=>[id,d.products.find(p=>p.id===id)?.name||id])];
  const method=name=>ctx.index?({'Naive':'آخر قيمة','Moving average (5 observations)':'متوسط خمس مشاهدات','Exponential smoothing (α=0.30)':'تمهيد أسي','Seasonal naive (7 days)':'الموسم الأسبوعي'})[name]||ctx.label(name):name;
  return `<div class="split wide">${panel(t('الاختبار الزمني','Rolling validation'),`${choice('model',t('السلسلة','Series'),labels,key)}
    ${f.selected?`<strong class="big">${ctx.format(f.predictions[0]?.forecast,key==='revenue'?'EGP':'')}</strong>
    <p>${t('المشاهدة التالية عند حدوث نشاط','Next observation conditional on activity')} · ${h(method(f.selected))}</p>
    <p>${t('متوسط الخطأ المطلق مقابل القيم اللاحقة','Mean absolute error against subsequent actuals')} · ${ctx.format(f.holdout)} ${t('مشاهدات','observations')}</p>
    ${list(f.models.map(m=>[method(m.method),ctx.format(m.mae)]))}
    ${product?button('openDNA',product.id,t('فحص الصنف','Inspect item')):''}
    ${jump('forecast',t('النتائج التفصيلية للإيرادات','Detailed revenue results'))}`:noEvidence(ctx)}
    <p>${t('يحتاج التقدير إلى ١٢ مشاهدة على الأقل، والموسمية الأسبوعية إلى ٤٢ يومًا متتاليًا. الأيام الغائبة لا تُحسب كصفر.','Requires 12 observations. Weekly seasonality requires 42 consecutive days. Missing days are excluded.')}</p>`,'pine')}
    ${panel(t('الاحتفاظ بالعملاء','Customer retention'),retention?`<strong class="big">${pc(ctx,retention.estimate)}</strong>
      <p>${t('عودة عميل معروف خلال سبعة أيام بيع مرصودة','Known customer return over seven observed selling days')}</p>
      ${list([[t('خطأ الاحتمال التربيعي للنموذج','Logistic Brier score'),pc(ctx,retention.loss)],[t('خطأ المعدل التاريخي','Prior Brier score'),pc(ctx,retention.baseline)],[t('عملاء الاختبار','Test buyers'),ctx.format(retention.count)]])}
      <p>${retention.loss<retention.baseline?t('اختير الانحدار اللوجستي','Logistic model selected'):t('اختير المعدل التاريخي','Historical prior selected')}</p>`:noEvidence(ctx)+`<p>${t('يلزم تاريخ أطول لتكوين عينات تدريب واختبار مستقلة زمنيًا.','More history is needed for separate training and test windows.')}</p>`)}</div>
    <div class="split">${panel(t('نفاد المخزون','Stock depletion'),stock.length?list(stock.map(p=>[p.name,ctx.format(p.coverage_days,'days')])):noEvidence(ctx)+jump('inventory',t('فحص سرعة البيع والربط','Inspect stock links')))}
    ${panel(t('إشارات تحتاج تحققًا','Anomaly review'),`<div class="scroll-list">${d.signals.map(signal=>`<details><summary>${h(ctx.label(signal.title))} · ${h(ctx.label(signal.method))}</summary><p>${h(ctx.label(signal.evidence))}</p></details>`).join('')||noEvidence(ctx)}</div>${jump('actions',t('مركز الإجراءات','Action center'))}`)}</div>`;
}

function experiments(d,s,ctx,state) {
  const t=text(ctx);
  const options=rows=>`<option value="">${t('الكل','All')}</option>${rows.filter(r=>r.value!=='__unknown__').map(r=>`<option value="${h(r.value)}">${h(ctx.label(r.label))}</option>`).join('')}`;
  const kinds={promotion:t('عرض','Promotion'),price:t('تسعير','Pricing'),bundle:t('حزمة','Bundle'),display:t('عرض المنتجات','Merchandising')};
  return `<div class="split">${panel(t('تصميم تجربة','Design an experiment'),`<form class="os-form" id="experiment" data-request="${crypto.randomUUID()}">
    <label>${t('اسم التجربة','Name')}<input name="name" minlength="2" maxlength="120" required></label>
    <label>${t('النوع','Type')}<select name="kind">${Object.entries(kinds).map(([key,value])=>`<option value="${key}">${value}</option>`).join('')}</select></label>
    <label>${t('الفرضية والتغيير','Hypothesis and change')}<textarea name="assumption" minlength="3" maxlength="500" required></textarea></label>
    <label>${t('الفرع','Branch')}<select name="branch">${options(state.meta.filters.branches)}</select></label>
    <label>${t('الصنف أو الوصف','Product or description')}<select name="product">${options(state.meta.filters.products)}</select></label>
    <label>${t('تاريخ البداية','Start')}<input type="date" name="start" required></label>
    <label>${t('المدة بالأيام','Days')}<input type="number" min="1" max="180" name="days" value="7" required></label>
    <label>${t('هدف تغير المبيعات ٪','Sales change target %')}<input type="number" min="-100" max="10000" step="any" name="target" required></label>
    <button class="button primary">${t('حفظ التجربة','Save experiment')}</button><p role="status"></p></form>`)}
    ${panel(t('سجل التجارب','Experiment history'),`<p>${t('المقارنة مع فترة سابقة مساوية للمدة المرصودة. راجع تغطية الأيام، فالفرق وحده لا يثبت السببية.','Compared with the immediately preceding equal calendar window. Check day coverage. Changes alone do not establish causation.')}</p>
      ${d.experiments.map(e=>`<article class="entry"><small>${kinds[e.kind]} · ${ctx.date(e.start)} — ${ctx.date(e.end)}</small><h3>${h(e.name)}</h3><p>${h(e.assumption)}</p>
      <small>${h([e.branch_name,e.product_name].filter(Boolean).join(' · '))}</small>
      ${list([[t('أيام انقضت من المدة','Elapsed days'),ctx.format(e.elapsed)+' / '+ctx.format(e.days)],[t('الهدف','Target'),ctx.format(e.target,'%')],[t('الأساس','Baseline'),money(ctx,e.before.sales)],[t('أثناء التجربة','During experiment'),money(ctx,e.during.sales)],[t('أيام البيع قبل وأثناء','Selling days before / during'),ctx.format(e.before.days)+' / '+ctx.format(e.during.days)],[t('التغير المرصود','Observed change'),pc(ctx,e.during.sales==null?null:ratio(e.during.sales-e.before.sales,e.before.sales))]])}</article>`).join('')||t('لم تُسجّل تجارب بعد.','No experiments recorded yet.')}`,'pine')}</div>`;
}

function memory(d,s,ctx) {
  const t=text(ctx);
  const states={pending:'بانتظار المراجعة',approved:'معتمد',rejected:'مرفوض',under_review:'قيد المراجعة',completed:'مكتمل',postponed:'مؤجل'};
  const events=[...d.events,...d.experiments.map(e=>({...e,created_at:e.created,subject:e.name,note:t('تصميم تجربة','Experiment created')}))].sort((a,b)=>b.created_at.localeCompare(a.created_at));
  return panel(t('سجل الأعمال عبر الزمن','Business journal'),`<p>${t('القيم المتوقعة والفعلية للقرارات يدوّنها صاحب القرار. التغيرات المرصودة لا تثبت السبب.','Decision estimates and actuals are owner-entered. Observed differences do not establish cause.')}</p>
    ${events.map(e=>`<article class="entry"><small>${ctx.date(e.created_at)} · ${h(ctx.index?states[e.state]:e.state?.replaceAll('_',' '))}</small><h3>${h(ctx.label(e.subject||e.decision_id))}</h3>
      <p>${h(e.note)}</p><p>${h(e.proposal)} ${h(e.assumption)}</p>
      ${e.kind?jump('experiments',t('عرض النتيجة','View outcome')):list([[t('المتوقع','Expected'),money(ctx,e.expected)],[t('الفعلي','Actual'),money(ctx,e.actual)],[t('الفرق','Difference'),money(ctx,e.expected!=null&&e.actual!=null?e.actual-e.expected:null)]])}</article>`).join('')||t('سيظهر أول قرار بعد حفظه.','Saved decisions will appear here.')}
    <div class="os-tools">${jump('decisions',t('مركز القرارات','Decisions'))}${jump('experiments',t('معمل التجارب','Experiments'))}</div>`,'journal');
}

export function investigation(result,ctx) {
  const d=result?.canvas;
  if(!d) return '';
  const t=text(ctx), m=d.summary, intent=result.intent;
  const inventory=intent==='inventory', finance=intent==='performance', forecast=intent==='forecast';
  const rows=d.history, now=rows.slice(-5), prior=rows.slice(-10,-5);
  const diff=prior.length===5?sum(now.map(p=>p.sales))-sum(prior.map(p=>p.sales)):null;
  const top=d.leaders||[];
  const blocks=[];
  if(!inventory) blocks.push(panel(t('مسار المبيعات','Sales path'),ribbon(rows,ctx,-1,true)+list([[t('فرق آخر خمس مشاهدات عن سابقتها','Latest five vs previous five'),money(ctx,diff)]])+jump('timeline',t('قارن الفترات','Compare windows'))));
  if(!inventory) blocks.push(changeStory(now,prior,ctx));
  if(finance&&m.costs.coverage!==100) blocks.unshift(panel(t('هل الربح انخفض؟','Did profit fall?'),
    t('تكلفة البنود المسجلة غير مكتملة. لا يمكن تأكيد اتجاه الربح من المبيعات وحدها.','Recorded costs are incomplete. Sales alone cannot establish a profit trend.')+jump('leakage',t('افحص التغطية','Check coverage'))));
  if(finance||intent==='receivables') blocks.push(panel(t('أدلة مالية','Financial evidence'),list([[t('الخصومات','Discounts'),money(ctx,m.discount)],[t('تغطية التكلفة','Cost coverage'),ctx.format(m.costs.coverage,'%')],[t('الأرصدة المفتوحة','Open balances'),money(ctx,m.balance)],[t('مصروفات الفترة والفرع','Period and branch expenses'),money(ctx,m.expenses)]])+jump('leakage',t('تحقيق الربح','Investigate profit'))));
  if(forecast) blocks.push(panel(t('المشاهدة المقبلة','Next observation'),money(ctx,d.revenue.predictions[0]?.forecast)+jump('predict',t('الاختبار','Validation'))));
  if(inventory) blocks.push(panel(t('توزيع الرصيد','Stock distribution'),list((result.products||[]).map(p=>[p.name,ctx.format(p.quantity)]))+jump('landscape',t('الخريطة','Landscape'))));
  if(top.length&&!inventory) blocks.push(panel(t('أعلى البنود بالقيمة','Leading line sales'),list(top.map(row=>[row.name,money(ctx,row.sales)]))+jump('dna',t('بصمة الصنف','Product DNA'))));
  return `<div class="investigation">${blocks.join('')}</div>`;
}

export function studioView(state,ctx) {
  const pages={universe,timeline:trend,dna,leakage,radar,twin,memory,landscape,affinity,predict:predictive,experiments};
  return `<div class="studio">${pages[state.page.key](state.data,state.studio||{},ctx,state)}</div>`;
}
