/* ============================================================
   build/probe.cjs — look at one part of a live page (needs serve.mjs).

     node build/probe.cjs <page, e.g. visit | index> <selector> <out.png> [width=1440] [height=900] [wait-ms=4000]

   Scrolls <selector> to the middle of the viewport, waits (lazy images,
   iframes, reveals), then captures the viewport and prints console errors,
   CSP violations and failed requests. For things a full-page capture can't
   judge: embeds, pinned sections, lazy media.
   ============================================================ */
'use strict';
const { spawn } = require('child_process');
const fs = require('fs');
const path = require('path');
const os = require('os');

const [, , page = '/', sel = 'body', out = 'probe.png', w = '1440', h = '900', wait = '4000'] = process.argv;
const BROWSERS = [
  'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',
  'C:/Program Files/Microsoft/Edge/Application/msedge.exe',
  'C:/Program Files/Google/Chrome/Application/chrome.exe',
  '/usr/bin/google-chrome', '/usr/bin/chromium',
];
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

(async () => {
  const bin = BROWSERS.find((b) => fs.existsSync(b));
  if (!bin) { console.error('no Edge/Chrome found'); process.exit(2); }
  const port = 9800 + Math.floor(Math.random() * 90);
  const prof = fs.mkdtempSync(path.join(os.tmpdir(), 'mz-probe-'));
  const br = spawn(bin, ['--headless=new', '--disable-gpu', '--hide-scrollbars', '--no-first-run',
    `--remote-debugging-port=${port}`, `--user-data-dir=${prof}`, 'about:blank'], { stdio: 'ignore' });
  const problems = [];
  try {
    let list;
    for (let i = 0; i < 80 && !list; i++) {
      try { list = await (await fetch(`http://127.0.0.1:${port}/json/list`)).json(); } catch { await sleep(150); }
    }
    const ws = new WebSocket(list.find((t) => t.type === 'page').webSocketDebuggerUrl);
    let id = 0; const pend = new Map();
    ws.onmessage = (ev) => {
      const m = JSON.parse(ev.data);
      if (m.id && pend.has(m.id)) { pend.get(m.id)(m); pend.delete(m.id); return; }
      if (m.method === 'Runtime.exceptionThrown') problems.push('exception: ' + m.params.exceptionDetails.text);
      if (m.method === 'Log.entryAdded' && m.params.entry.level === 'error') problems.push('log: ' + m.params.entry.text);
      if (m.method === 'Runtime.consoleAPICalled' && m.params.type === 'error') problems.push('console: ' + m.params.args.map((a) => a.value).join(' '));
    };
    await new Promise((r) => { ws.onopen = r; });
    const send = (method, params = {}) => new Promise((r) => { const i = ++id; pend.set(i, r); ws.send(JSON.stringify({ id: i, method, params })); });
    await send('Page.enable'); await send('Runtime.enable'); await send('Log.enable');
    await send('Emulation.setDeviceMetricsOverride', { width: +w, height: +h, deviceScaleFactor: 1, mobile: +w < 700 });
    await send('Page.navigate', { url: 'http://127.0.0.1:8340/' + path.basename(page).replace(/^index$/, '') });
    let r;
    for (let i = 0; i < 40; i++) {
      await sleep(250);
      r = await send('Runtime.evaluate', { returnByValue: true, expression: `(() => {
      document.documentElement.style.scrollBehavior = 'auto';
      const el = document.querySelector(${JSON.stringify(sel)});
      if (!el) return 'missing';
      el.scrollIntoView({ block: 'center' });
      return 'ok';
    })()` });
      if (r.result && r.result.result && r.result.result.value === 'ok') break;
    }
    if (!(r.result && r.result.result && r.result.result.value === 'ok')) problems.push('selector not found: ' + sel);
    await sleep(+wait);
    const shot = await send('Page.captureScreenshot', { format: 'png' });
    fs.writeFileSync(out, Buffer.from(shot.result.data, 'base64'));
    ws.close();
  } finally { br.kill(); }
  console.log(problems.length ? problems.join('\n') : 'no console errors');
})().catch((e) => { console.error(e.message); process.exit(1); });
