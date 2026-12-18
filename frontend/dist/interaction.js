import {studioView} from './studio.js';
import {locale} from './content.js';
import {request} from './api.js';

export function connectStudio(app,drawer,state,render,renderView,reload,navigate) {
  const getPalette=()=>app.querySelector('#palette');
  const ar=()=>state.language==='ar';
  state.studio={};
  state.pins=(localStorage.getItem('sitta-pins')||'').split(',').filter(Boolean).slice(0,4);
  state.scopeOpen=Object.values(state.filters).some(Boolean);

  function palette() {
    const modal=getPalette();
    if (!modal || drawer.open) return;
    if (!modal.open) modal.showModal();
    modal.querySelector('input').focus();
  }
  function focusMode() {
    state.focusMode=!state.focusMode;
    document.documentElement.classList.toggle('os-focus',state.focusMode);
    renderView();
    app.querySelector('[data-focus]')?.focus({preventScroll:true});
  }
  function reset() {
    state.focusMode=false;
    document.documentElement.classList.remove('os-focus');
  }
  window.addEventListener('hashchange',reset);
  document.addEventListener('keydown',event=>{
    const modal=getPalette();
    if ((event.key.toLowerCase()==='k'&&(event.ctrlKey||event.metaKey))||
        (event.key==='/'&&!event.target.closest('input,textarea,select,[contenteditable]'))) {
      event.preventDefault();
      palette();
    }
    if(event.key==='Escape'&&state.focusMode&&!modal?.open&&!drawer.open) focusMode();
    if(!modal?.open) return;
    const links=[...modal.querySelectorAll('.command-row:not([hidden]) a')];
    if(event.key==='Enter'&&event.target.matches('input')) {
      event.preventDefault();
      links[0]?.click();
    }
    if(['ArrowDown','ArrowUp'].includes(event.key)&&links.length) {
      event.preventDefault();
      const index=links.indexOf(document.activeElement);
      links[index<0?0:(index+(event.key==='ArrowDown'?1:-1)+links.length)%links.length].focus();
    }
  });
  function update(key,value,selector) {
    const s=state.studio;
    if(key==='openDNA') {s.item=value;drawer.close();location.hash='dna';return;}
    if(key==='openNode') {s.node=value;s.offset=0;s.isolate='no';location.hash='universe';return;}
    if(key==='openPair'||key==='opPair') {
      s.pair=value;s.related=key==='opPair'?selector.dataset.related:'';location.hash='affinity';return;
    }
    if(key==='node') {s.offset=0;s.isolate='no';}
    if(key==='pair') s.related='';
    if(key==='resetTwin') state.studio={};
    else s[key]=value;
    const scroll=app.querySelector('.land')?.scrollTop;
    const el=selector?.matches?.('button,select,input')?selector:null;
    const focus=el&&[...el.attributes].filter(a=>a.name.startsWith('data-')).map(a=>'['+a.name+'="'+CSS.escape(a.value)+'"]').join('');
    if(state.page.key==='home'&&key==='point') {
      const p=state.data.history[value];
      const locale=ar()?'ar-EG':'en-GB';
      app.querySelector('.readout').textContent=new Intl.DateTimeFormat(locale,{dateStyle:'medium',timeZone:'UTC'}).format(new Date(p.date))+' · '+new Intl.NumberFormat(locale).format(p.sales)+(ar()?' جنيه':' EGP');
      app.querySelectorAll('[data-point]').forEach(el=>el.classList.toggle('selected',el.dataset.point===String(value)));
      return;
    }
    renderView();
    if(scroll) app.querySelector('.land').scrollTop=scroll;
    if(focus) app.querySelector(focus)?.focus({preventScroll:true});
  }
  function click(event) {
    const el=event.target.closest('[data-set],.ribbon [data-point],[data-palette],[data-pin],[data-focus],[data-dismiss],[data-scope],#palette a');
    const modal=getPalette();
    if(event.target===modal) modal.close();
    if(!el) return;
    if(el.matches('#palette a,[data-dismiss]')) modal.close();
    if(el.hasAttribute('data-palette')) palette();
    if(el.hasAttribute('data-scope')) {
      state.scopeOpen=!state.scopeOpen;
      el.setAttribute('aria-expanded',String(state.scopeOpen));
      renderView();
      if(state.scopeOpen) app.querySelector('.filters input')?.focus();
    }
    if(el.hasAttribute('data-focus')) focusMode();
    if(el.dataset.pin) {
      const key=el.dataset.pin;
      state.pins=state.pins.includes(key)?state.pins.filter(k=>k!==key):[key,...state.pins].slice(0,4);
      localStorage.setItem('sitta-pins',state.pins.join(','));
      const query=modal.querySelector('input').value;
      render();palette();
      const field=getPalette().querySelector('input');
      field.value=query;
      field.dispatchEvent(new Event('input',{bubbles:true}));
      getPalette().querySelector('[data-pin="'+key+'"]')?.focus();
    }
    if(el.dataset.set) update(el.dataset.set,el.dataset.value,el);
    if(el.dataset.point!=null) {
      if(el.closest('.investigation')) {
        const chats=[...app.querySelectorAll('.chat-turn')];
        const turn=state.chat[chats.indexOf(el.closest('.chat-turn'))];
        state.studio.point=Number(el.dataset.point);
        navigate('timeline',turn.filters);
      } else update('point',Number(el.dataset.point),el);
    }
  }
  app.addEventListener('click',click);
  drawer.addEventListener('click',click);
  app.addEventListener('input',event=>{
    const field=event.target;
    if(field.matches('#palette input')) {
      const query=field.value.toLowerCase().trim();
      for(const row of getPalette().querySelectorAll('.command-row')) row.hidden=!row.dataset.searchable.toLowerCase().includes(query);
      for(const group of getPalette().querySelectorAll('section')) group.hidden=!group.querySelector('.command-row:not([hidden])');
    }
    if(field.dataset.slider) {
      const key=field.dataset.slider;
      state.studio[key]=Number(field.value);
      field.previousElementSibling.textContent=field.value;
      if(state.page.key==='twin'||state.page.key==='radar'||state.page.key==='leakage') {
        const target=field.closest('.studio');
        const next=document.createElement('div');
        next.innerHTML=studioView(state,locale(state.language));
        const sides=target.querySelectorAll('.split > *');
        const nextSides=next.querySelectorAll('.split > *');
        if(state.page.key==='twin') sides[1].replaceWith(nextSides[1]);
        if(state.page.key==='radar') {
          target.querySelector('.rankings').replaceWith(next.querySelector('.rankings'));
          sides[1].replaceWith(nextSides[1]);
        }
        if(state.page.key==='leakage') field.parentElement.nextElementSibling.replaceWith(next.querySelector('[data-slider]').parentElement.nextElementSibling);
      }
    }
  });
  app.addEventListener('change',event=>{
    const field=event.target;
    if(field.dataset.choice) update(field.dataset.choice,field.value,field);
    if(field.dataset.slider==='point') update('point',Number(field.value),field);
  });
  app.addEventListener('submit',async event=>{
    const form=event.target;
    if(form.id!=='experiment') return;
    event.preventDefault();
    const submit=form.querySelector('button');
    if(submit.disabled) return;
    submit.disabled=true;
    const data=Object.fromEntries(new FormData(form));
    data.key=form.dataset.request;
    data.version=state.data.data_version;
    try {
      await request('/api/v1/experiments',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)});
      if(form.isConnected) await reload();
    } catch {
      submit.disabled=false;
      form.querySelector('[role=status]').textContent=ar()?'تعذّر حفظ التجربة. راجع القيم وحداثة البيانات.':'Save failed. Check values and snapshot freshness.';
    }
  });
}
