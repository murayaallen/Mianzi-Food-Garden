"""
Mianzi Food Garden — the upload archive.

    python build/zip.py              release zip (refuses a preview build)
    python build/zip.py --preview    staging zip of the preview build, placeholders and all

Zips site/ so that index.html and .htaccess sit at the TOP of the archive:
"Extract here" in the DirectAdmin file manager must produce public_html/index.html,
not public_html/site/index.html — a working site at the wrong address.

Written with zipfile, not Compress-Archive, because of .htaccess: a leading dot
hides it from several Windows archive tools, and without it every clean URL 404s.
It is added by name and checked for by name after the fact.
"""
import os
import sys
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SITE = os.path.join(ROOT, "site")
DIST = os.path.join(ROOT, "dist")
PREVIEW = "--preview" in sys.argv
OUT = os.path.join(DIST, "mianzi-food-garden-" + ("PREVIEW" if PREVIEW else "website") + ".zip")

REQUIRED = [".htaccess", "index.html", "menu.html", "events.html", "gallery.html", "visit.html",
            "404.html", "robots.txt", "sitemap.xml", "site.webmanifest", "favicon.ico", "favicon.svg",
            "apple-touch-icon.png", "css/site.css", "css/fonts.css", "js/site.js", "img/og.jpg",
            "video/garden-walk.mp4", "css/palettes.css", "img/fence.svg", "img/dapple.webp", "brand.html", "credits.html"]

index = open(os.path.join(SITE, "index.html"), encoding="utf-8").read()
if "data-design" in index and not PREVIEW:
    sys.exit("site/ is a preview build (placeholders inside). Fill build/facts.py, run\n"
             "  python build/build.py --release && python build/check.py --release\n"
             "or pass --preview for a staging zip.")

entries = []
for base, dirs, files in os.walk(SITE):
    dirs.sort()
    for name in sorted(files):
        full = os.path.join(base, name)
        entries.append((full, os.path.relpath(full, SITE).replace(os.sep, "/")))

missing = [r for r in REQUIRED if r not in {rel for _, rel in entries}]
if missing:
    sys.exit("Refusing to build the archive. Missing:\n  " + "\n  ".join(missing))

os.makedirs(DIST, exist_ok=True)
STORE = {".webp", ".jpg", ".png", ".woff2", ".ico", ".mp4"}
raw = 0
with zipfile.ZipFile(OUT, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as z:
    for full, rel in entries:
        raw += os.path.getsize(full)
        z.write(full, rel, compress_type=zipfile.ZIP_STORED if os.path.splitext(rel)[1] in STORE
                else zipfile.ZIP_DEFLATED)

with zipfile.ZipFile(OUT) as z:
    bad = z.testzip()
    names = z.namelist()
if bad or ".htaccess" not in names or "index.html" not in names:
    sys.exit(f"Archive failed its read-back: bad={bad}")

print(f"  {OUT}")
print(f"  {len(names)} files · {os.path.getsize(OUT) / 1048576:.1f} MB · .htaccess and index.html at the top")
