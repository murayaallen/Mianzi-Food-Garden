"""
Mianzi Food Garden — post-build checks.

    python build/check.py            check the preview build
    python build/check.py --release  also fail on any placeholder left in the output

Reads only what is in site/, the way a visitor or a crawler would. Exit code 1
on any failure, so it can gate an upload.
"""
import base64
import hashlib
import os
import re
import sys
from html.parser import HTMLParser
from urllib.parse import urlsplit

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.join(os.path.dirname(HERE), "site")
RELEASE = "--release" in sys.argv
PAGES = ["index", "menu", "events", "gallery", "visit", "brand", "credits", "404"]

# Claims taken out of the copy because the client has not confirmed them.
# If one creeps back in, the build fails.
RETIRED = [
    "inclusive of VAT", "Kitchen closes", "Talk shows", "every evening",
    "inside the grounds", "almond",
]
# Placeholder fingerprints — allowed in preview, never in a release.
PLACEHOLDERS = ["700 000 000", "254700000000", "to be confirmed", "data-pending", "is-pending",
                "data-design"]

import sys as _s
_s.path.insert(0, HERE)
from photos import RETIRED as RETIRED_PHOTOS  # noqa: E402

fails, notes = [], []


def F_SITEMAP_HAS(name, sitemap):
    return f"/{name}<" in sitemap


def fail(page, msg):
    fails.append(f"{page:8s} {msg}")


class Page(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.links, self.imgs, self.ids, self.h1 = [], [], set(), 0
        self.scripts, self.meta, self.canonical, self.title = [], {}, None, ""
        self._in_title = self._in_script = False
        self._script_type = None
        self._buf = []
        self.srcs = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if "id" in a:
            self.ids.add(a["id"])
        if tag == "a" and "href" in a:
            self.links.append(a["href"])
        if tag == "link" and a.get("rel") == "canonical":
            self.canonical = a.get("href")
        if tag == "link" and a.get("rel") in ("stylesheet", "icon", "apple-touch-icon", "manifest", "preload"):
            if a.get("href"):
                self.srcs.append(a["href"])
        if tag == "img":
            self.imgs.append(a)
        if tag in ("source", "video", "script") and (a.get("src") or a.get("poster")):
            self.srcs.append(a.get("src") or a.get("poster"))
        if tag == "video" and a.get("poster"):
            self.srcs.append(a["poster"])
        if tag == "h1":
            self.h1 += 1
        if tag == "meta" and ("name" in a or "property" in a):
            self.meta[a.get("name") or a.get("property")] = a.get("content", "")
        if tag == "title":
            self._in_title = True
        if tag == "script" and "src" not in a:
            self._in_script, self._script_type, self._buf = True, a.get("type"), []

    def handle_endtag(self, tag):
        if tag == "title":
            self._in_title = False
        if tag == "script" and self._in_script:
            self.scripts.append((self._script_type, "".join(self._buf)))
            self._in_script = False

    def handle_data(self, data):
        if self._in_title:
            self.title += data
        if self._in_script:
            self._buf.append(data)


def exists(rel):
    rel = rel.split("?")[0].split("#")[0]
    if rel in ("", "./", "/"):
        return True
    rel = rel.lstrip("/")
    p = os.path.join(SITE, rel)
    return os.path.isfile(p) or os.path.isfile(p + ".html")


def main():
    htaccess = open(os.path.join(SITE, ".htaccess"), encoding="utf-8").read()
    csp = re.search(r'Content-Security-Policy "([^"]+)"', htaccess).group(1)
    sitemap = open(os.path.join(SITE, "sitemap.xml"), encoding="utf-8").read()
    robots = open(os.path.join(SITE, "robots.txt"), encoding="utf-8").read()
    parsed = {}

    for name in PAGES:
        path = os.path.join(SITE, name + ".html")
        if not os.path.exists(path):
            fail(name, "page missing")
            continue
        text = open(path, encoding="utf-8").read()
        p = Page()
        p.feed(text)
        parsed[name] = (p, text)

        # Structure
        if p.h1 != 1:
            fail(name, f"{p.h1} <h1> elements (want 1)")
        t = p.title.strip()
        if not 20 <= len(t) <= 70:
            fail(name, f"title length {len(t)}: {t!r}")
        desc = p.meta.get("description", "")
        if name not in ("404", "brand", "credits") and not 70 <= len(desc) <= 165:
            fail(name, f"meta description length {len(desc)}")
        for k in ("og:title", "og:description", "og:image", "og:url"):
            if not p.meta.get(k):
                fail(name, f"missing {k}")
        if not p.canonical or not p.canonical.startswith("https://"):
            fail(name, f"canonical {p.canonical!r}")

        # Links
        for href in p.links:
            u = urlsplit(href)
            if u.scheme in ("http", "https", "mailto", "tel"):
                if u.scheme == "https" and "wa.me" in u.netloc and not re.fullmatch(r"/\d{12}", u.path):
                    fail(name, f"bad WhatsApp link {href}")
                continue
            if href.startswith("#"):
                if href[1:] and href[1:] not in p.ids:
                    fail(name, f"in-page anchor {href} has no target")
                continue
            if not exists(href):
                fail(name, f"broken link {href}")

        # Images
        for im in p.imgs:
            for k in ("src", "width", "height", "alt"):
                if k not in im:
                    fail(name, f"<img> without {k}: {im.get('src')}")
            for part in [im.get("src", "")] + [s.strip().split(" ")[0] for s in im.get("srcset", "").split(",") if s.strip()]:
                if part and not part.startswith("data:") and not exists(part):
                    fail(name, f"missing image {part}")
        for s in p.srcs:
            for part in [x.strip().split(" ")[0] for x in s.split(",")]:
                if part and not part.startswith(("http", "data:")) and not exists(part):
                    fail(name, f"missing asset {part}")
        for m in re.finditer(r'srcset="([^"]+)"', text):
            for part in [x.strip().split(" ")[0] for x in m.group(1).split(",")]:
                if not exists(part):
                    fail(name, f"missing srcset file {part}")

        # CSP: every executable inline script must be allowed by hash
        for typ, body in p.scripts:
            if typ in ("application/ld+json", "application/json"):
                continue
            h = base64.b64encode(hashlib.sha256(body.encode("utf-8")).digest()).decode()
            if f"'sha256-{h}'" not in csp:
                fail(name, "inline script not covered by the CSP hash in .htaccess")

        # Retired photos (photos.RETIRED) must never come back
        for slug in RETIRED_PHOTOS:
            if f"img/{slug}-" in text:
                fail(name, f"retired photo back on the page: {slug}")
        # Stock food is not the venue: never in the gallery grid
        if name == "gallery" and "img/food-" in text.split('data-gallery')[1].split('</div>')[0] if 'data-gallery' in text else False:
            fail(name, "stock food photo in the gallery")

        # Copy guards
        for phrase in RETIRED:
            if phrase.lower() in text.lower():
                fail(name, f"retired claim back in the copy: {phrase!r}")
        if RELEASE:
            for ph in PLACEHOLDERS:
                if ph in text:
                    fail(name, f"placeholder in release output: {ph!r}")

        # Sitemap
        if name not in ("404", "brand", "credits"):
            loc = p.canonical
            if loc not in sitemap:
                fail(name, f"canonical not in sitemap: {loc}")

    if "Sitemap:" not in robots:
        fail("robots", "no Sitemap line")
    # A preview must never be indexable (it carries placeholders); a release must be, bar the three.
    for nm, (pg, txt) in parsed.items():
        if nm in ("404", "brand", "credits"):
            continue
        if RELEASE and "noindex" in txt:
            fail(nm, "release page is noindex")
        if not RELEASE and 'name="robots" content="noindex' not in txt:
            fail(nm, "preview page is indexable")
    if RELEASE and "Disallow: /\n" in robots:
        fail("robots", "release robots.txt blocks the whole site")
    if not RELEASE and "Disallow: /   #" not in robots:
        fail("robots", "preview robots.txt does not block crawlers")
    for nm in ("404", "brand", "credits"):
        if "noindex" not in parsed.get(nm, (Page(), ""))[1]:
            fail(nm, "page is indexable")
        if F_SITEMAP_HAS(nm, sitemap):
            fail(nm, "listed in the sitemap")

    # Weight of a first visit to the home page: HTML, CSS, JS, fonts, eager images (smallest)
    p, text = parsed["index"]
    first = len(text.encode())
    for rel in ("css/site.css", "css/fonts.css", "js/site.js"):
        first += os.path.getsize(os.path.join(SITE, rel))
    css = open(os.path.join(SITE, "css", "fonts.css"), encoding="utf-8").read()
    latin = [f for f in re.findall(r"url\(\.\./fonts/([^)]+)\)", css) if "-latin-" in f and "ext" not in f]
    first += sum(os.path.getsize(os.path.join(SITE, "fonts", f)) for f in set(latin))
    for im in p.imgs:
        if im.get("loading") == "eager":
            first += os.path.getsize(os.path.join(SITE, im["src"]))
    notes.append(f"home first view ~{first / 1024:.0f} KB uncompressed (phone widths; gzip shrinks the text ~70%)")

    img_dir = os.path.join(SITE, "img")
    total = sum(os.path.getsize(os.path.join(img_dir, f)) for f in os.listdir(img_dir))
    vid = sum(os.path.getsize(os.path.join(SITE, "video", f)) for f in os.listdir(os.path.join(SITE, "video")))
    notes.append(f"img/ {total / 1048576:.1f} MB across {len(os.listdir(img_dir))} files · video/ {vid / 1048576:.1f} MB")
    heavy = [(f, os.path.getsize(os.path.join(img_dir, f))) for f in os.listdir(img_dir)
             if re.search(r"-(600|800)\.webp$", f) and os.path.getsize(os.path.join(img_dir, f)) > 220 * 1024]
    for f, n in heavy:
        fail("img", f"{f} is {n / 1024:.0f} KB at its small size (budget 220 KB)")

    mode = "release" if RELEASE else "preview"
    print(f"  check ({mode}) · {len(PAGES)} pages")
    for n in notes:
        print("   ", n)
    if fails:
        print(f"  {len(fails)} FAILED")
        for f in fails:
            print("    x", f)
        sys.exit(1)
    print("  all checks passed")


if __name__ == "__main__":
    main()
