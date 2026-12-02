/* ============================================================
   build/shoot.cjs - visual QA over the DevTools protocol.
   Adapted from the Viwanda Automotive tool.

   Drives a headless Edge (or Chrome) with no npm dependencies -
   Node 22+ ships a global WebSocket. For every page at every width:

     - scrolls the page in viewport-sized steps, so lazy images load
       and reveals fire exactly as they would for a visitor, and
       stitches the steps into one tall PNG (vh units stay honest,
       which a single beyond-viewport capture would not);
     - reports horizontal overflow, with the elements causing it;
     - reports console errors, uncaught exceptions and failed requests.

   Needs the site served:   node build/serve.mjs
   Usage:   node build/shoot.cjs [outDir] [page ...]     (page = '', menu, events ...)
   Env:     SHOOT_BASE=http://127.0.0.1:8340   SHOOT_DAYPART=day|night
   Exit code 1 if any page overflows or throws.
   ============================================================ */
'use strict';
const { spawn } = require('child_process');
const fs = require('fs');
const path = require('path');
const os = require('os');

const BASE = process.env.SHOOT_BASE || 'http://127.0.0.1:8340';
const THEME = 'dark';
const DAYPART = process.env.SHOOT_DAYPART || 'day';
const PORT = 9333 + Math.floor(Math.random() * 400);
const OUT = path.resolve(process.argv[2] || path.join(os.tmpdir(), 'mianzi-shots'));
const ROOT = path.resolve(__dirname, '..', 'site');

const PAGES = process.argv.slice(3).length ? process.argv.slice(3).map(p => p === 'index' ? '' : p)
  : ['', 'menu', 'events', 'gallery', 'visit', 'brand', 'credits', 'nope-404'];

const VIEWS = [
  { name: 'phone',   width: 390,  height: 844, mobile: true,  dpr: 1 },
  { name: 'desktop', width: 1440, height: 900, mobile: false, dpr: 1 },
];

const BROWSERS = [
  'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',
  'C:/Program Files/Microsoft/Edge/Application/msedge.exe',
  'C:/Program Files/Google/Chrome/Application/chrome.exe',
  '/usr/bin/google-chrome', '/usr/bin/chromium',
  '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
];

const sleep = ms => new Promise(r => setTimeout(r, ms));

async function waitJSON(url, tries = 60) {
  for (let i = 0; i < tries; i++) {
    try { const r = await fetch(url); if (r.ok) return r.json(); } catch (e) {}
    await sleep(150);
  }
  throw new Error('browser did not come up: ' + url);
}

function cdp(wsUrl) {
  const ws = new WebSocket(wsUrl);
  let id = 0;
  const pending = new Map();
  const listeners = [];
  ws.onmessage = ev => {
    const m = JSON.parse(ev.data);
    if (m.id && pending.has(m.id)) {
      const { res, rej } = pending.get(m.id); pending.delete(m.id);
      m.error ? rej(new Error(m.error.message)) : res(m.result);
    } else if (m.method) listeners.forEach(fn => fn(m));
  };
  return new Promise((resolve, reject) => {
    ws.onerror = reject;
    ws.onopen = () => resolve({
      send(method, params = {}) {
        return new Promise((res, rej) => {
          const i = ++id; pending.set(i, { res, rej });
          ws.send(JSON.stringify({ id: i, method, params }));
        });
      },
      on(fn) { listeners.push(fn); },
      off(fn) { const k = listeners.indexOf(fn); if (k > -1) listeners.splice(k, 1); },
      once(method, timeout = 15000) {
        return new Promise((res) => {
          const t = setTimeout(() => res(null), timeout);
          listeners.push(function h(m) {
            if (m.method === method) { clearTimeout(t); res(m.params); listeners.splice(listeners.indexOf(h), 1); }
          });
        });
      },
      close() { ws.close(); },
    });
  });
}

/* Runs in the page: what sticks out past the right edge. */
const OVERFLOW_PROBE = `(() => {
  const vw = document.documentElement.clientWidth;
  const sw = document.documentElement.scrollWidth;
  const bad = [];
  if (sw > vw + 1) {
    for (const el of document.querySelectorAll('body *')) {
      const r = el.getBoundingClientRect();
      if (r.width && r.right > vw + 1) {
        const cs = getComputedStyle(el);
        if (cs.position === 'fixed') continue;
        let p = el.parentElement, clipped = false;
        while (p && p !== document.body) {
          const o = getComputedStyle(p).overflowX;
          if (o === 'hidden' || o === 'clip' || o === 'auto' || o === 'scroll') { clipped = true; break; }
          p = p.parentElement;
        }
        if (clipped) continue;
        bad.push((el.tagName.toLowerCase()) + (el.id ? '#' + el.id : '') +
          (el.className && typeof el.className === 'string' ? '.' + el.className.trim().split(/\\s+/).join('.') : '') +
          '  right=' + Math.round(r.right));
      }
    }
  }
  return { vw, sw, bad: bad.slice(0, 8) };
})()`;

async function shootPage(c, page, view, report) {
  const url = BASE + '/' + page;
  await c.send('Page.addScriptToEvaluateOnNewDocument', { source: `try{sessionStorage.setItem('mianzi-daypart','${DAYPART}')}catch(e){}` });
  const errs = [];
  const onMsg = m => {
    if (m.method === 'Runtime.exceptionThrown') {
      const d = m.params.exceptionDetails;
      errs.push('exception: ' + ((d.exception && d.exception.description) || d.text).split('\n')[0]);
    } else if (m.method === 'Runtime.consoleAPICalled' && m.params.type === 'error') {
      errs.push('console.error: ' + m.params.args.map(a => a.value || a.description).join(' '));
    } else if (m.method === 'Log.entryAdded' && m.params.entry.level === 'error') {
      const e = m.params.entry;
      if (!/favicon/.test(e.url || '')) errs.push('log: ' + e.text + (e.url ? '  ' + e.url : ''));
    }
  };
  c.on(onMsg);

  await c.send('Emulation.setDeviceMetricsOverride', {
    width: view.width, height: view.height, deviceScaleFactor: view.dpr, mobile: view.mobile,
  });
  await c.send('Emulation.setTouchEmulationEnabled', { enabled: view.mobile });
  await c.send('Emulation.setEmulatedMedia', {
    features: [{ name: 'prefers-color-scheme', value: THEME },
               { name: 'prefers-reduced-motion', value: 'no-preference' }],
  });

  const loaded = c.once('Page.loadEventFired', 20000);
  await c.send('Page.navigate', { url });
  await loaded;
  await sleep(500);
  /* the intro plays on every load; wait for it to clear as a visitor would */
  for (let i = 0; i < 40; i++) {
    const on = (await c.send('Runtime.evaluate', {
      expression: 'false', returnByValue: true })).result.value;
    if (!on) break;
    await sleep(200);
  }
  await sleep(300);

  /* instant scrolling: smooth scroll would leave every walk step half-way */
  await c.send('Runtime.evaluate', { expression: "document.documentElement.style.scrollBehavior='auto'" });
  /* walk the page once so lazy images load and reveals fire */
  const H = (await c.send('Runtime.evaluate', {
    expression: 'document.documentElement.scrollHeight', returnByValue: true })).result.value;
  for (let y = 0; y < H; y += Math.round(view.height * 0.8)) {
    await c.send('Runtime.evaluate', { expression: `window.scrollTo(0, ${y})` });
    await sleep(170);
  }
  await c.send('Runtime.evaluate', { expression: 'window.scrollTo(0, 0)' });
  /* settle: the site's own failsafe reveals everything, and transitions go
     instant so a crossfade is never caught half-way */
  await c.send('Runtime.evaluate', { expression: `(() => {
    document.documentElement.classList.add('anim-failsafe');
    document.querySelectorAll('[data-reveal],[data-split],[data-clip]').forEach(e => e.classList.add('is-in'));
    const s = document.createElement('style');
    s.textContent = '*,*::before,*::after{transition-duration:0s!important;transition-delay:0s!important}' +
      '*{content-visibility:visible!important}' +
      /* scroll-timeline animations would read as "not yet entered" below the fold */
      '*,*::before,*::after{animation:none!important}';
    document.head.appendChild(s);
  })()` });
  await sleep(700);

  const ov = (await c.send('Runtime.evaluate', { expression: OVERFLOW_PROBE, returnByValue: true })).result.value;
  const tail = (await c.send('Runtime.evaluate', { returnByValue: true, expression: `(() => {
    const f = document.querySelector('footer, .footer, [data-footer] > *');
    if (!f) return 0;
    return Math.round(document.documentElement.scrollHeight - (f.getBoundingClientRect().bottom + scrollY));
  })()` })).result.value;
  if (tail > 4) errs.push('dead space below footer: ' + tail + 'px');
  if (process.env.SHOOT_EVAL) {
    const r = await c.send('Runtime.evaluate', { expression: process.env.SHOOT_EVAL, returnByValue: true, awaitPromise: true });
    console.log('      eval: ' + JSON.stringify(r.result.value, null, 1));
  }
  if (process.env.SHOOT_NOTILES) { c.off(onMsg); report.push({ page, view: view.name, overflow: false, errors: errs }); return; }

  /* one capture of the whole settled page. captureBeyondViewport renders
     past the fold without resizing the layout viewport, so vh units hold
     and there are no seams to misread as layout bugs. */
  const total = (await c.send('Runtime.evaluate', {
    expression: 'document.documentElement.scrollHeight', returnByValue: true })).result.value;
  await c.send('Runtime.evaluate', { expression: 'window.scrollTo(0, 0)' });
  if (!process.env.SHOOT_KEEPFIXED) await c.send('Runtime.evaluate', { expression: `(() => {
    for (const el of document.querySelectorAll('body *')) {
      if (getComputedStyle(el).position === 'fixed' && el.getBoundingClientRect().height < 140)
        el.style.setProperty('display', 'none', 'important');
    }
  })()` });
  /* lazy images below the fold never load in a beyond-viewport capture */
  await c.send('Runtime.evaluate', { awaitPromise: true, expression: `(async () => {
    const imgs = [...document.images];
    imgs.forEach(i => { i.loading = 'eager'; });
    await Promise.race([
      Promise.all(imgs.map(i => i.complete ? 0 : new Promise(r => { i.onload = i.onerror = r; }))),
      new Promise(r => setTimeout(r, 6000))]);
  })()` });
  await sleep(250);
  const shot = await c.send('Page.captureScreenshot', {
    format: 'png', captureBeyondViewport: true,
    clip: { x: 0, y: 0, width: view.width, height: total, scale: 1 } });
  const dir = path.join(OUT, '_tiles');
  fs.mkdirSync(dir, { recursive: true });
  const stem = (page || 'index') + '-' + view.name + '-' + DAYPART;
  const f = path.join(dir, stem + '-00.png');
  fs.writeFileSync(f, Buffer.from(shot.data, 'base64'));
  fs.writeFileSync(path.join(dir, stem + '.json'),
    JSON.stringify({ width: view.width * view.dpr, height: total * view.dpr, vh: view.height * view.dpr,
                     tiles: [{ f, y: 0 }] }));

  c.off(onMsg);

  const line = `${(page || 'index').padEnd(20)} ${view.name.padEnd(8)} h=${String(total).padStart(5)}  ` +
    (ov.sw > ov.vw + 1 ? `OVERFLOW ${ov.sw}>${ov.vw}` : 'no overflow') +
    (errs.length ? `  ERRORS ${errs.length}` : '');
  console.log(line);
  ov.bad.forEach(b => console.log('      overflow: ' + b));
  errs.forEach(e => console.log('      ' + e));
  report.push({ page, view: view.name, overflow: ov.sw > ov.vw + 1, errors: errs, height: total });
}

(async () => {
  const bin = BROWSERS.find(b => fs.existsSync(b));
  if (!bin) { console.error('no Edge/Chrome found'); process.exit(2); }
  fs.mkdirSync(OUT, { recursive: true });
  const prof = fs.mkdtempSync(path.join(os.tmpdir(), 'shoot-'));
  const br = spawn(bin, ['--headless=new', '--disable-gpu', '--hide-scrollbars', '--no-first-run',
    '--no-default-browser-check', `--remote-debugging-port=${PORT}`, `--user-data-dir=${prof}`,
    'about:blank'], { stdio: 'ignore' });

  const report = [];
  try {
    await waitJSON(`http://127.0.0.1:${PORT}/json/version`);
    const targets = await waitJSON(`http://127.0.0.1:${PORT}/json/list`);
    const tgt = targets.find(t => t.type === 'page');
    const c = await cdp(tgt.webSocketDebuggerUrl);
    await c.send('Page.enable'); await c.send('Runtime.enable'); await c.send('Log.enable');
    await c.send('Network.enable');
    await c.send('Network.setCacheDisabled', { cacheDisabled: true });
    for (const page of PAGES) for (const view of VIEWS) {
      try { await shootPage(c, page, view, report); }
      catch (e) { console.log(`${page} ${view.name}  FAILED ${e.message}`); report.push({ page, view: view.name, errors: [e.message] }); }
    }
    c.close();
  } finally {
    br.kill();
  }
  fs.writeFileSync(path.join(OUT, 'report.json'), JSON.stringify(report, null, 2));
  const bad = report.filter(r => r.overflow || (r.errors && r.errors.length));
  console.log(`\n${report.length} captures, ${bad.length} with problems.  Tiles in ${path.join(OUT, '_tiles')}`);
  
  process.exit(bad.length ? 1 : 0);
})();
