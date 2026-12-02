# Mianzi Food Garden — website

Static site for a bamboo-walled garden restaurant, grill and bar.
No framework, no npm, no build step on the server: upload `site/` and it runs.

```bash
node build/serve.mjs          # http://127.0.0.1:8340/  (clean URLs + production CSP)
```

## Change a fact (phone, hours, menu, location…)

Edit `build/facts.py`, then:

```bash
python build/build.py         # rewrites every page from facts.py
python build/check.py         # must say "all checks passed"
```

Unconfirmed facts are `Pending(...)`. While any remain, the site is a preview and
`python build/build.py --release` refuses to run.

## Add or swap a photo

Add it to `build/photos.py` (slug, file, alt text, gallery tag), then
`python build/media.py && python build/build.py`.

## Deploy

```bash
python build/build.py --release && python build/check.py --release
python build/zip.py           # -> dist/mianzi-food-garden-website.zip
```

Upload the zip to `public_html` and *Extract here*. `.htaccess` (clean URLs, real
404, HTTPS, caching, CSP) is inside it and needs `mod_rewrite`, `mod_headers`,
`mod_deflate`, `mod_expires` — DirectAdmin has all four.

See `CLAUDE.md` for decisions and layout, `STATUS.md` for what is open, `PLAN.md`
for the brief and art direction.
