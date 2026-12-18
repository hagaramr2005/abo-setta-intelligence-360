/** Dependency-free Chromium acceptance checks against a locally started Windows instance. */
import assert from 'node:assert/strict';
import { spawn } from 'node:child_process';
import { mkdir, mkdtemp, readFile, writeFile } from 'node:fs/promises';
import { once } from 'node:events';
import { join, resolve } from 'node:path';
import { parseArgs } from 'node:util';
import { setTimeout as delay } from 'node:timers/promises';

const { values } = parseArgs({ options: {
  base: { type: 'string', default: 'http://127.0.0.1:8765' },
  executable: { type: 'string', default: 'C:/Program Files/Google/Chrome/Application/chrome.exe' },
  output: { type: 'string', default: 'runtime/browser-governed' },
} });
const base = new URL(values.base);
assert.ok(['localhost', '127.0.0.1'].includes(base.hostname) && base.protocol === 'http:', 'Use a local instance');
await mkdir(values.output, { recursive: true });
const profile = await mkdtemp(resolve(values.output, 'chromium-'));
const browser = spawn(values.executable, [
  '--headless=new', '--disable-extensions', '--no-first-run', '--no-default-browser-check', '--disable-background-networking',
  '--window-size=1440,1000', '--remote-debugging-port=0', '--user-data-dir=' + profile, 'about:blank',
], { stdio: ['ignore', 'ignore', 'pipe'], windowsHide: true });
const diagnostics = [];
browser.stderr.on('data', chunk => { if (diagnostics.length < 10) diagnostics.push(String(chunk)); });
browser.on('error', error => process.stderr.write(error.message + '\n'));

async function until(test, label, seconds = 20) {
  const end = Date.now() + seconds * 1000;
  do {
    const result = await test();
    if (result) return result;
    await delay(100);
  } while (Date.now() <= end);
  throw new Error('Timed out waiting for ' + label);
}

let socket;
try {
  const port = await until(async () => {
    if (browser.exitCode !== null) throw new Error('Chromium exited before startup. ' + diagnostics.join(''));
    try { return (await readFile(join(profile, 'DevToolsActivePort'), 'utf8')).split('\n')[0].trim(); }
    catch { return null; }
  }, 'Chromium startup');
  const targets = await (await fetch('http://127.0.0.1:' + port + '/json/list')).json();
  const target = targets.find(item => item.type === 'page' && item.url === 'about:blank') || targets.find(item => item.type === 'page');
  assert.ok(target, 'No Chromium page target');
  socket = new WebSocket(target.webSocketDebuggerUrl);
  await until(() => socket.readyState === WebSocket.OPEN, 'DevTools connection', 8);
  const pending = new Map();
  const errors = [];
  let id = 0;
  socket.addEventListener('message', event => {
    const response = JSON.parse(event.data);
    if (response.method === 'Runtime.exceptionThrown') errors.push(response.params.exceptionDetails.text);
    const request = pending.get(response.id);
    if (!request) return;
    clearTimeout(request.timer);
    pending.delete(response.id);
    if (response.error) request.reject(new Error(response.error.message));
    else request.resolve(response.result);
  });
  const send = (method, params = {}) => new Promise((resolve, reject) => {
    const current = ++id;
    const timer = setTimeout(() => {
      pending.delete(current);
      reject(new Error('DevTools request timed out: ' + method));
    }, 15000);
    pending.set(current, { resolve, reject, timer });
    socket.send(JSON.stringify({ id: current, method, params }));
  });
  async function evaluate(expression) {
    const result = await send('Runtime.evaluate', { expression, awaitPromise: true, returnByValue: true });
    if (result.exceptionDetails) throw new Error(result.exceptionDetails.exception?.description || result.exceptionDetails.text);
    return result.result?.value;
  }
  const click = (selector) => evaluate('document.querySelector(' + JSON.stringify(selector) + ').click()');
  const visible = (selector) => until(() => evaluate('Boolean(document.querySelector(' + JSON.stringify(selector) + ')?.getClientRects().length)'), selector);
  const screenshot = async (name) => {
    await delay(350);
    const result = await send('Page.captureScreenshot', { format: 'png' });
    await writeFile(join(values.output, name + '.png'), Buffer.from(result.data, 'base64'));
  };
  const setValue = (selector, value) => evaluate('(() => { const field = document.querySelector(' + JSON.stringify(selector) +
    '); field.value = ' + JSON.stringify(value) + '; field.dispatchEvent(new Event("change", {bubbles:true})); })()');

  await send('Runtime.enable');
  await send('Network.enable');
  await send('Page.enable');
  await send('Page.addScriptToEvaluateOnNewDocument', {source: `
    globalThis.aboTiming = {lcp: null, cls: 0, interactions: []};
    new PerformanceObserver(list => {
      for (const entry of list.getEntries()) aboTiming.lcp = entry.startTime;
    }).observe({type:'largest-contentful-paint', buffered:true});
    let shiftStart = 0, recentShift = 0, shiftSum = 0;
    new PerformanceObserver(list => {
      for (const entry of list.getEntries()) {
        if (entry.hadRecentInput) continue;
        if (entry.startTime - recentShift >= 1000 || entry.startTime - shiftStart >= 5000) {
          shiftStart = entry.startTime; shiftSum = 0;
        }
        recentShift = entry.startTime; shiftSum += entry.value;
        aboTiming.cls = Math.max(aboTiming.cls, shiftSum);
      }
    }).observe({type:'layout-shift', buffered:true});
    try {
      new PerformanceObserver(list => {
        for (const entry of list.getEntries()) if (entry.interactionId) aboTiming.interactions.push(entry.duration);
      }).observe({type:'event', durationThreshold:16, buffered:true});
    } catch {}
  `});
  await send('Emulation.setDeviceMetricsOverride', {width:1440, height:1000, deviceScaleFactor:1, mobile:false});
  const navigation = await send('Page.navigate', {url: base.origin + '/#home'});
  assert.equal(navigation.errorText, undefined, navigation.errorText);
  await visible('.overture');
  await click('.ledger-fold summary');
  await until(() => evaluate('document.querySelector(".operation-identity img")?.naturalWidth > 0 && document.querySelector(".brand img")?.naturalWidth > 0'), 'Abo Setta logo');
  await visible('.account-lane');
  await click('.ledger-fold summary');
  await screenshot('home-desktop');
  const qa = {initialTiming: await evaluate('aboTiming'), views: {}, browser: await evaluate('navigator.userAgent')};
  assert.equal(await evaluate('document.documentElement.dir'), 'rtl');
  assert.equal(await evaluate('document.querySelector(".brand strong").textContent'), 'أبو ستة');
  assert.equal(await evaluate('document.querySelector(".operation-identity strong").textContent'), 'أبو ستة');
  assert.equal(await evaluate(`(() => {
    const app = document.querySelector('#app');
    let text = app.innerText;
    for (const code of app.querySelectorAll('[data-record-code]')) text = text.replaceAll(code.textContent, '');
    return /[A-Za-z]/.test(text);
  })()`), false);
  assert.equal(await evaluate(`(async () => {
    const data = await fetch('/api/v1/view/home').then(response=>response.json());
    return document.querySelector('.lead-value > strong').textContent.includes(new Intl.NumberFormat('ar-EG').format(data.operating_brief.sales.amount)) &&
      document.querySelector('.purchases-lane').textContent.includes(new Intl.NumberFormat('ar-EG').format(data.operating_brief.purchases.amount));
  })()`), true);
  await click('[data-palette]');
  await visible('#palette[open]');
  await click('[data-dismiss]');
  await click('[data-scope]');
  const storyControl = await evaluate(`(() => {
    const r = document.querySelector('[data-action="more"]').getBoundingClientRect();
    return {x:r.x+r.width/2, y:r.y+r.height/2};
  })()`);
  await send('Input.dispatchMouseEvent', {type:'mousePressed', button:'left', clickCount:1, ...storyControl});
  await send('Input.dispatchMouseEvent', {type:'mouseReleased', button:'left', clickCount:1, ...storyControl});
  await delay(150);
  qa.initialTiming = await evaluate('aboTiming');

  async function navigate(route, selector = '.data-view:not([aria-busy="true"])', expectError = false) {
    await evaluate('location.hash = ' + JSON.stringify(route));
    await until(() => evaluate('Boolean(document.querySelector("[data-page=' + route + '][aria-current=page]"))'), route, 30);
    await visible(selector);
    assert.equal(await evaluate('Boolean(document.querySelector(".data-view .empty [data-action=retry]"))'), expectError, route);
  }
  await click('[data-action=more]');
  await click('.workspace-fold summary');
  await visible('.story-card');
  await click('[data-action=story-evidence]');
  await visible('#table-invoices tbody');
  assert.equal(await evaluate('location.hash'), '#sales');
  await navigate('store', '.department-card');
  await click('[data-action=department]');
  await visible('.product-card');
  assert.equal(await evaluate('new URLSearchParams(location.search).has("category")'), true);
  await visible('.scope-pill');
  await click('[data-action=product-evidence]');
  await visible('#drawer[open] .commerce-details, #drawer[open] .drawer-body');
  await click('[data-action=close-drawer]');
  await click('[data-action=clear]');
  await until(() => evaluate('!location.search && document.querySelector(".data-view")?.getAttribute("aria-busy") === "false"'), 'cleared filters');
  await navigate('assistant', '#ask-form');
  await click('[data-action=ask-suggestion]');
  await visible('.chat-turn a');
  assert.equal(await evaluate('document.querySelector(".chat-turn > a").hash'), '#inventory');
  await screenshot('assistant-desktop');
  await navigate('decisions', '[data-action=decision-review]');
  await click('[data-action=decision-review]');
  await visible('#drawer[open] [data-form=decision]');
  await screenshot('decision-review-desktop');
  await click('[data-action=close-drawer]');
  await navigate('sales', '#table-invoices tbody');
  const record = await evaluate('document.querySelector("#table-invoices tbody tr").innerText');
  assert.ok(record.length > 20);
  const sourceRecord = await evaluate(`(async () => {
    const data = await fetch('/api/v1/view/sales').then(response => response.json());
    return data.tables.find(table => table.key === 'invoices').rows[0];
  })()`);
  const displayedNumber = await evaluate('document.querySelector("#table-invoices tbody tr [data-record-code]").textContent');
  assert.equal(displayedNumber, String(sourceRecord.number));
  assert.equal(await evaluate('document.querySelector("#table-invoices [data-sort=number] [data-record-code]").textContent'), 'Number');
  assert.equal(await evaluate('document.querySelector("#table-invoices tbody tr [data-record-code]").dir'), 'ltr');
  await click('#table-invoices tbody tr [data-row]');
  await visible('#drawer[open] .record-fields');
  assert.equal(await evaluate(`([...document.querySelectorAll('#drawer .record-fields dd [data-record-code]')].some(el => el.textContent === ${JSON.stringify(String(sourceRecord.id))}))`), true);
  await click('[data-action=close-drawer]');
  await send('Browser.setDownloadBehavior', {behavior:'allow', downloadPath:resolve(values.output)});
  const exportName = await evaluate('document.querySelector("#table-invoices h2").textContent + ".csv"');
  await click('#table-invoices [data-action=export-arabic]');
  await until(async () => { try {
    const csv = await readFile(join(values.output, exportName), 'utf8');
    return csv.includes('"Number"') && csv.includes('"' + sourceRecord.number + '"');
  } catch { return false; } }, 'Arabic CSV with original record number');
  await navigate('invoice_review', '#table-invoice_review_queue tbody');
  await setValue('[data-invoice-review-filter]', 'branch');
  await click('#table-invoice_review_queue tbody [data-row]');
  await visible('#drawer[open] [data-form=invoice-link]');
  await click('[data-action=close-drawer]');
  await click('[data-action=language]');
  assert.equal(await evaluate('document.documentElement.dir'), 'ltr');
  if (await evaluate('Boolean(document.querySelector(".filters"))')) await click('[data-scope]');
  await navigate('home', '.overture');
  assert.match(await evaluate('document.querySelector(".hero-copy h1").textContent'), /business/i);
  await screenshot('home-english');
  await click('[data-action=language]');
  assert.equal(await evaluate('document.documentElement.dir'), 'rtl');
  await navigate('executive', '.operation-cover');
  await screenshot('executive-desktop');
  await click('.workspace-fold summary');
  await visible('.plot');
  assert.equal(await evaluate(`(() => {
    const points = [...document.querySelectorAll('.plot')][0].querySelectorAll('.plot-hot circle');
    return points.length > 1 && Number(points[0].getAttribute('cx')) > Number(points[points.length-1].getAttribute('cx'));
  })()`), true);
  await click('.chart-card [data-table-jump=invoices]');
  await visible('#table-invoices tbody');

  const routes = ['home','store','catalog','assistant','decisions','executive','sales','finance','customers','suppliers',
    'inventory','forecast','actions','invoice_review','quality','etl','warehouse','reports','engineering','profiling',
    'taxonomy','representatives','intelligence','universe','timeline','dna','leakage','radar','twin','memory','landscape','affinity','predict','experiments'];
  await navigate('universe','.orbit button');
  await click('.orbit button');
  await click('[data-set=isolate]');
  assert.equal(await evaluate('document.querySelectorAll(".orbit button").length'),0);
  await click('[data-set=isolate]');
  await navigate('twin','[data-slider=price]');
  const beforeTwin = await evaluate('document.querySelector(".studio .big").textContent');
  await evaluate('document.querySelector("[data-slider=price]").value=20');
  await evaluate('document.querySelector("[data-slider=price]").dispatchEvent(new Event("input",{bubbles:true}))');
  assert.notEqual(await evaluate('document.querySelector(".studio .big").textContent'),beforeTwin);
  await click('[data-set=resetTwin]');
  await navigate('leakage','.flow');
  await click('[data-value=steps]');
  await visible('.waterfall');
  await navigate('timeline','.ribbon');
  await click('.ribbon button');
  await visible('.ribbon .selected');
  await navigate('landscape','.land button');
  await click('.land button');
  await click('[data-set=openDNA]');
  await visible('.fingerprint');
  await click('[data-focus]');
  assert.equal(await evaluate('getComputedStyle(document.querySelector(".dock")).display'),'none');
  await click('[data-focus]');
  if (await evaluate('Boolean(document.querySelector(".filters"))')) await click('[data-scope]');
  for (const width of [390, 768, 1440]) {
    await send('Emulation.setDeviceMetricsOverride', {width, height:width===390?844:1000, deviceScaleFactor:1, mobile:width===390});
    await delay(300);
    qa.views[width] = {};
    for (const route of routes) {
      await navigate(route);
      const metrics = await evaluate(`({
        width:innerWidth, layout:document.documentElement.clientWidth, scroll:document.documentElement.scrollWidth,
        title:document.querySelector('#main h1')?.textContent,
        assets:[...document.querySelectorAll('main img')].filter(img => img.getClientRects().length && img.loading !== 'lazy').map(img=>({loaded:img.complete && img.naturalWidth>0}))
      })`);
      if (metrics.scroll > width + 2 || metrics.width > width + 2) {
        const overflow = await evaluate(`[...document.querySelectorAll('main *')].filter(el => !el.closest('.table-scroll, .story-track') && el.nodeType === 1)
          .map(el => ({name:el.tagName,class:el.getAttribute('class'),x:el.getBoundingClientRect().x,w:el.getBoundingClientRect().width}))
          .filter(el => el.w > ${width} || el.x < -2).slice(0,18)`);
        assert.fail(JSON.stringify({route, width, ...metrics, overflow}));
      }
      assert.ok(metrics.title, route);
      if(width===1440 && ['universe','twin','landscape','timeline','dna','predict'].includes(route)) await screenshot(route+'-desktop');
      if (route === 'customers' || route === 'inventory') {
        const labels = route === 'customers'
          ? ['عملاء بحاجة إلى متابعة', 'حصة أعلى خمسة عملاء من المبيعات']
          : ['شراء من مورد', 'الكمية بعد الحركة', 'موقع المخزون'];
        await until(() => evaluate(`(() => {
          const content = document.querySelector('#main').textContent;
          return ${JSON.stringify(labels)}.every(label => content.includes(label));
        })()`), `Arabic business labels on ${route}`);
        if (width === 1440) await screenshot(route + '-desktop');
      }
      qa.views[width][route] = metrics;
      if (['home','executive','store','catalog','invoice_review'].includes(route) && width !== 1440) {
        await screenshot(route + '-' + width);
      }
    }
  }
  if (await evaluate('Boolean(document.querySelector(".filters"))')) await click('[data-scope]');
  await navigate('home', '.overture');
  await send('Network.setBlockedURLs', {urls:['*/api/v1/view/catalog*']});
  await navigate('catalog', '.data-view .empty [data-action=retry]', true);
  await send('Network.setBlockedURLs', {urls:[]});
  await click('[data-action=retry]');
  await visible('.product-card');
  qa.networkRecovery = true;
  await navigate('executive', '.operation-cover');
  await send('Emulation.setEmulatedMedia', {media:'print'});
  assert.equal(await evaluate('getComputedStyle(document.querySelector(".dock")).display'), 'none');
  assert.deepEqual(errors, []);
  qa.finalTiming = await evaluate('aboTiming');
  await writeFile(join(values.output, 'browser-qa.json'), JSON.stringify(qa, null, 2));
  console.log('Passed workflows and verified 34 routes at 390, 768 and 1440 pixels.');
} catch (error) {
  if (diagnostics.length) console.error(diagnostics.join(''));
  throw error;
} finally {
  socket?.close();
  if (browser.exitCode === null && browser.pid) {
    browser.kill();
    await Promise.race([once(browser, 'exit'), delay(3000)]);
  }
}
