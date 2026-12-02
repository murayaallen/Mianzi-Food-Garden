// ============================================================
// MIANZI FOOD GARDEN — local server
// ============================================================
//   node build/serve.mjs [port]          http://127.0.0.1:8340/
//
// A plain static server would not tell you whether the site works,
// because in production .htaccess does real work: clean URLs, the
// real 404, and a strict Content-Security-Policy. This mirrors those
// rules, and reads the CSP *from site/.htaccess itself*, so the policy
// tested here is byte-for-byte the one that ships.
//
// Development tool only. Not in the upload.
// ============================================================

import http from 'node:http';
import zlib from 'node:zlib';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = process.env.MZ_ROOT
  ? path.resolve(process.env.MZ_ROOT)
  : path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..', 'site');
const PORT = Number(process.argv[2]) || 8340;

const TYPES = {
  '.html': 'text/html; charset=utf-8', '.css': 'text/css; charset=utf-8',
  '.js': 'text/javascript; charset=utf-8', '.svg': 'image/svg+xml',
  '.png': 'image/png', '.jpg': 'image/jpeg', '.webp': 'image/webp', '.ico': 'image/x-icon',
  '.woff2': 'font/woff2', '.xml': 'application/xml', '.txt': 'text/plain; charset=utf-8',
  '.mp4': 'video/mp4', '.webmanifest': 'application/manifest+json',
};

// Read on every request, not once at start: a rebuild changes the script hash,
// and a server holding the old policy would block the new page.
const csp = () => {
  const m = fs.readFileSync(path.join(ROOT, '.htaccess'), 'utf8').match(/Content-Security-Policy "([^"]+)"/);
  if (!m) throw new Error('No CSP in site/.htaccess — run python build/build.py');
  // upgrade-insecure-requests would break plain-http localhost; everything else is verbatim.
  return m[1].replace(/;\s*upgrade-insecure-requests/, '');
};
csp();

const security = () => ({
  'X-Content-Type-Options': 'nosniff',
  'Referrer-Policy': 'strict-origin-when-cross-origin',
  'X-Frame-Options': 'SAMEORIGIN',
  'Content-Security-Policy': csp(),
});
const BLOCKED = /\.(md|mjs|py|json|zip|conf|bak)$/i;
const COMPRESS = /^(text\/|application\/(javascript|json|xml|manifest)|image\/svg)/;

const send = (res, code, body, headers = {}) => { res.writeHead(code, { ...security(), ...headers }); res.end(body); };
const redirect = (res, to) => send(res, 301, '', { Location: to, 'Content-Type': 'text/plain' });

const serveFile = (req, res, file, code = 200) => {
  const type = TYPES[path.extname(file).toLowerCase()] || 'application/octet-stream';
  const stat = fs.statSync(file);
  // Video needs byte ranges, or Safari and Chrome refuse to seek or loop it.
  if (type === 'video/mp4' && req.headers.range) {
    const [a, b] = req.headers.range.replace('bytes=', '').split('-');
    const start = Number(a), end = b ? Number(b) : stat.size - 1;
    res.writeHead(206, { ...security(), 'Content-Type': type, 'Accept-Ranges': 'bytes',
      'Content-Range': `bytes ${start}-${end}/${stat.size}`, 'Content-Length': end - start + 1 });
    return fs.createReadStream(file, { start, end }).pipe(res);
  }
  let body = fs.readFileSync(file);
  const headers = { 'Content-Type': type, 'Accept-Ranges': 'bytes' };
  if ((req.headers['accept-encoding'] || '').includes('gzip') && COMPRESS.test(type) && body.length > 512) {
    body = zlib.gzipSync(body, { level: 6 });
    headers['Content-Encoding'] = 'gzip'; headers['Vary'] = 'Accept-Encoding';
  }
  headers['Content-Length'] = body.length;
  send(res, code, body, headers);
};

http.createServer((req, res) => {
  let [pathname, query = ''] = req.url.split('?');
  try { pathname = decodeURIComponent(pathname); } catch { /* leave as-is */ }

  if (BLOCKED.test(pathname) || pathname.includes('..')) return send(res, 403, 'Forbidden', { 'Content-Type': 'text/plain' });
  if (pathname === '/index' || pathname === '/index.html') return redirect(res, '/');
  if (pathname.length > 1 && pathname.endsWith('/')) {
    const dir = path.join(ROOT, pathname);
    if (!(fs.existsSync(dir) && fs.statSync(dir).isDirectory())) return redirect(res, pathname.replace(/\/+$/, ''));
  }
  if (pathname === '/404') return serveFile(req, res, path.join(ROOT, '404.html'), 404);
  if (pathname.endsWith('.html') && pathname !== '/404.html') {
    return redirect(res, pathname.slice(0, -5) + (query ? '?' + query : ''));
  }
  if (pathname === '/') pathname = '/index.html';

  const asFile = path.join(ROOT, pathname);
  const asPage = path.join(ROOT, pathname + '.html');
  if (fs.existsSync(asFile) && fs.statSync(asFile).isFile()) return serveFile(req, res, asFile);
  if (fs.existsSync(asPage) && fs.statSync(asPage).isFile()) return serveFile(req, res, asPage);
  return serveFile(req, res, path.join(ROOT, '404.html'), 404);
}).listen(PORT, '127.0.0.1', () => {
  console.log(`Mianzi Food Garden — serving ${ROOT}`);
  console.log(`  http://127.0.0.1:${PORT}/`);
  console.log('  clean URLs, real 404 and the production CSP are in force.');
});
