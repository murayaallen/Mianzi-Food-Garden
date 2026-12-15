/* ============================================================
   posters/render.cjs — render one poster page (2160 x 2700) through
   headless Edge over CDP, run the layout check, print its JSON.

     node posters/render.cjs <poster.html> <out.png> <check.js>

   Called by posters/posters.py. Same browser route as build/raster.cjs.
   ============================================================ */
'use strict';
const { spawn } = require('child_process');
const fs = require('fs');
const path = require('path');
const os = require('os');

const [, , page, out, checkFile] = process.argv;
const w = 2160, h = 2700;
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
  const port = 9900 + Math.floor(Math.random() * 90);
  const prof = fs.mkdtempSync(path.join(os.tmpdir(), 'mz-raster-'));
  const br = spawn(bin, ['--headless=new', '--disable-gpu', '--hide-scrollbars', '--no-first-run',
    `--remote-debugging-port=${port}`, `--user-data-dir=${prof}`, 'about:blank'], { stdio: 'ignore' });
  try {
    let list;
    for (let i = 0; i < 80 && !list; i++) {
      try { list = await (await fetch(`http://127.0.0.1:${port}/json/list`)).json(); } catch { await sleep(150); }
    }
    const ws = new WebSocket(list.find((t) => t.type === 'page').webSocketDebuggerUrl);
    let id = 0; const pend = new Map();
    ws.onmessage = (ev) => { const m = JSON.parse(ev.data); if (m.id && pend.has(m.id)) { pend.get(m.id)(m); pend.delete(m.id); } };
    await new Promise((r) => { ws.onopen = r; });
    const send = (method, params = {}) => new Promise((r) => { const i = ++id; pend.set(i, r); ws.send(JSON.stringify({ id: i, method, params })); });
    await send('Page.enable');
    await send('Emulation.setDeviceMetricsOverride', { width: +w, height: +h, deviceScaleFactor: 1, mobile: false });
    await send('Page.navigate', { url: 'file:///' + path.resolve(page).replace(/\\/g, '/') });
    await sleep(800);
    const ev = await send('Runtime.evaluate', { expression: fs.readFileSync(checkFile, 'utf8'), awaitPromise: true, returnByValue: true });
    if (!ev.result || !ev.result.result || ev.result.exceptionDetails) throw new Error('check failed: ' + JSON.stringify(ev.result).slice(0, 400));
    await sleep(300);
    const shot = await send('Page.captureScreenshot', { format: 'png', clip: { x: 0, y: 0, width: +w, height: +h, scale: 1 } });
    fs.writeFileSync(out, Buffer.from(shot.result.data, 'base64'));
    process.stdout.write(JSON.stringify(ev.result.result.value));
    ws.close();
  } finally { br.kill(); }
})().catch((e) => { console.error(e.message); process.exit(1); });
