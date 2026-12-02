/* ============================================================
   build/mobile.cjs — mobile responsiveness audit (needs serve.mjs on 8340).

     node build/mobile.cjs [page ...]          default: every page
     MOBILE_WIDTHS=320,390 node build/mobile.cjs menu

   For each page at each viewport it scrolls the whole page (so reveals
   fire and lazy content lays out), then reports:
     - overflow   document wider than the viewport, and the culprits
     - offscreen  visible elements poking past the left/right edge that no
                  ancestor clips
     - tap        buttons, links styled as buttons, inputs, summaries
                  smaller than 40 px in either direction (inline text links
                  in running copy are exempt)
     - tiny text  visible text set below 12 px
     - gutters    left vs right gutter of the main containers differ
   Exit code 1 if anything is found.
   ============================================================ */
'use strict';
const { spawn } = require('child_process');
const fs = require('fs');
const path = require('path');
const os = require('os');

const PAGES = process.argv.slice(2).length ? process.argv.slice(2)
  : ['index', 'menu', 'events', 'gallery', 'visit', 'brand', 'credits', '404'];
const WIDTHS = (process.env.MOBILE_WIDTHS || '320,360,390,414,768,844x390')
  .split(',').map((s) => { const [w, h] = s.split('x').map(Number); return { w, h: h || (w >= 700 ? 1024 : 800) }; });
const BROWSERS = [
  'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',
  'C:/Program Files/Microsoft/Edge/Application/msedge.exe',
  'C:/Program Files/Google/Chrome/Application/chrome.exe',
  '/usr/bin/google-chrome', '/usr/bin/chromium',
];
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

const AUDIT = `(() => {
  const vw = document.documentElement.clientWidth, out = { overflow: null, offscreen: [], tap: [], tiny: [], gutters: [] };
  const name = (el) => el.tagName.toLowerCase() + (el.id ? '#' + el.id : '') +
    (el.classList.length ? '.' + [...el.classList].slice(0, 3).join('.') : '');
  const visible = (el) => { const s = getComputedStyle(el); if (s.display === 'none' || s.visibility === 'hidden' || +s.opacity === 0) return false;
    const r = el.getBoundingClientRect(); return r.width > 0 && r.height > 0; };
  const clipped = (el) => { for (let p = el.parentElement; p && p !== document.body; p = p.parentElement) {
      const s = getComputedStyle(p); if (/(hidden|clip|auto|scroll)/.test(s.overflowX)) return true; if (s.position === 'fixed') return true; } return false; };
  const sw = document.documentElement.scrollWidth;
  if (sw > vw + 1) out.overflow = sw;
  const all = [...document.body.querySelectorAll('*')];
  for (const el of all) {
    if (el.closest('[aria-hidden="true"], .sprite, svg, .design-panel, [hidden], iframe, noscript, .lightbox:not(.is-open)')) continue;
    if (!visible(el)) continue;
    const r = el.getBoundingClientRect(), sx = window.scrollX;
    if ((r.right > vw + 1 || r.left < -1) && !clipped(el)) out.offscreen.push(name(el) + ' [' + Math.round(r.left) + '..' + Math.round(r.right) + ']');
    const tag = el.tagName;
    const interactive = /^(BUTTON|INPUT|SELECT|TEXTAREA|SUMMARY)$/.test(tag) || (tag === 'A' && el.getAttribute('href'));
    if (interactive) {
      const s = getComputedStyle(el);
      const inline = tag === 'A' && s.display === 'inline' && el.parentElement && /^(P|LI|SPAN|DD|TD|SMALL|FIGCAPTION|LABEL)$/.test(el.parentElement.tagName)
        && (el.parentElement.textContent.trim().length > el.textContent.trim().length + 2);
      if (!inline && (r.width < 40 || r.height < 40) && el.type !== 'hidden') out.tap.push(name(el) + ' ' + Math.round(r.width) + 'x' + Math.round(r.height) + ' "' + (el.textContent || el.getAttribute('aria-label') || '').trim().slice(0, 24) + '"');
    }
    // Exempt: the logo lockup's "FOOD GARDEN", screen-reader text, and the /brand spec sheet's swatch codes.
    const own = [...el.childNodes].some((n) => n.nodeType === 3 && n.textContent.trim())
      && !el.closest('.brand-sub, .sr-only') && !/\\/brand$/.test(location.pathname);
    if (own) { const fs = parseFloat(getComputedStyle(el).fontSize); if (fs < 12) out.tiny.push(name(el) + ' ' + fs.toFixed(1) + 'px "' + el.textContent.trim().slice(0, 24) + '"'); }
  }
  for (const c of document.querySelectorAll('main .container')) {
    if (!visible(c)) continue; const r = c.getBoundingClientRect(); const pl = parseFloat(getComputedStyle(c).paddingLeft), pr = parseFloat(getComputedStyle(c).paddingRight);
    const L = r.left + pl, R = vw - r.right + pr; if (Math.abs(L - R) > 2) out.gutters.push(name(c) + ' L' + Math.round(L) + ' R' + Math.round(R));
  }
  const uniq = (a) => [...new Set(a)];
  out.offscreen = uniq(out.offscreen); out.tap = uniq(out.tap); out.tiny = uniq(out.tiny); out.gutters = uniq(out.gutters);
  return out;
})()`;

(async () => {
  const bin = BROWSERS.find((b) => fs.existsSync(b));
  if (!bin) { console.error('no Edge/Chrome found'); process.exit(2); }
  const port = 9700 + Math.floor(Math.random() * 90);
  const prof = fs.mkdtempSync(path.join(os.tmpdir(), 'mz-mobile-'));
  const br = spawn(bin, ['--headless=new', '--disable-gpu', '--hide-scrollbars', '--no-first-run',
    `--remote-debugging-port=${port}`, `--user-data-dir=${prof}`, 'about:blank'], { stdio: 'ignore' });
  let found = 0;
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
    const evaluate = async (expression) => (await send('Runtime.evaluate', { expression, returnByValue: true, awaitPromise: true })).result.result.value;
    await send('Page.enable');
    for (const pg of PAGES) {
      for (const { w, h } of WIDTHS) {
        await send('Emulation.setDeviceMetricsOverride', { width: w, height: h, deviceScaleFactor: 1, mobile: w < 900 });
        await send('Emulation.setTouchEmulationEnabled', { enabled: w < 900 });
        await send('Page.navigate', { url: 'http://127.0.0.1:8340/' + (pg === 'index' ? '' : pg === '404' ? 'nope-404' : pg) });
        for (let i = 0; i < 40; i++) { await sleep(150); if (await evaluate('document.readyState') === 'complete') break; }
        await evaluate(`(async () => { document.documentElement.style.scrollBehavior = 'auto';
          for (let y = 0; y < document.documentElement.scrollHeight; y += innerHeight * .8) { scrollTo(0, y); await new Promise(r => setTimeout(r, 90)); }
          scrollTo(0, 0); await new Promise(r => setTimeout(r, 400)); })()`);
        const a = await evaluate(AUDIT);
        const n = (a.overflow ? 1 : 0) + a.offscreen.length + a.tap.length + a.tiny.length + a.gutters.length;
        found += n;
        console.log(`${pg.padEnd(8)} ${String(w + 'x' + h).padEnd(9)} ${n ? n + ' issue(s)' : 'clean'}`);
        if (a.overflow) console.log(`    overflow: document ${a.overflow}px > ${w}px`);
        a.offscreen.slice(0, 20).forEach((x) => console.log('    offscreen: ' + x));
        a.tap.slice(0, 40).forEach((x) => console.log('    tap: ' + x));
        a.tiny.slice(0, 30).forEach((x) => console.log('    tiny: ' + x));
        a.gutters.slice(0, 5).forEach((x) => console.log('    gutter: ' + x));
      }
    }
    ws.close();
  } finally { br.kill(); }
  console.log(found ? `\n${found} finding(s).` : '\nAll clean.');
  process.exit(found ? 1 : 0);
})().catch((e) => { console.error(e.message); process.exit(1); });
