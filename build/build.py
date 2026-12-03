"""
Mianzi Food Garden — the site generator.

    python build/build.py            preview build: placeholders allowed, Design panel shown
    python build/build.py --release  refuses while any fact in facts.py is Pending

Reads build/facts.py (business facts), build/design.py (palettes, default logo),
build/photos.py (the photo register), build/brand.py (marks, wordmark, fence) and
build/media-manifest.json (sizes, written by media.py). Writes every page of site/
plus palettes.css, fence.svg, sitemap.xml, robots.txt, site.webmanifest and .htaccess.
The output is committed: a deploy never depends on someone remembering to run this.

Hand-written, not generated: site/css/site.css, site/js/site.js, build/htaccess.conf.
"""
import datetime
import hashlib
import html
import json
import os
import re
import sys
from urllib.parse import quote_plus

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SITE = os.path.join(ROOT, "site")
sys.path.insert(0, HERE)

import facts as F  # noqa: E402  (verify() runs here)
from facts import val, is_pending  # noqa: E402
from photos import PHOTOS, GALLERY  # noqa: E402
import brand  # noqa: E402
import design as D  # noqa: E402  (verify() runs here too: palette contrast)

# --dry-release renders exactly what a release would, placeholders and all, into
# build/.cache/release-dry/ instead of site/: a way to inspect the release path
# (one mark, no Design panel, no stored choices) before the client's facts arrive.
DRY = "--dry-release" in sys.argv
RELEASE = "--release" in sys.argv or DRY
OUT = os.path.join(HERE, ".cache", "release-dry") if DRY else SITE
if RELEASE and not DRY and F.pending_items():
    sys.exit("Release build refused — still pending in facts.py:\n  "
             + "\n  ".join(f"{k}: {w}" for k, w in F.pending_items()))

MANIFEST = json.load(open(os.path.join(HERE, "media-manifest.json")))
MEDIA = MANIFEST["photos"]
FILM = MANIFEST["film"]
YEAR = datetime.date.today().year
PAL = D.PALETTES[D.DEFAULT_PALETTE]

esc = html.escape

# The one inline script, run before first paint (a separate file could not beat
# the parser to it): day or night by the visitor's clock; in a preview build,
# also the palette and logo picked in the Design panel. The CSP allows it by hash.
_DAYPART = ("var m;try{m=sessionStorage.getItem('mianzi-daypart')}catch(e){}"
            "if(m!=='day'&&m!=='night'){var t=new Date(),h=t.getHours()+t.getMinutes()/60;m=(h>=18.5||h<6)?'night':'day'}"
            "d.setAttribute('data-daypart',m);")
LOGO_FIXED = RELEASE or D.LOGO_LOCKED
_CHOICE = ("try{var p=localStorage.getItem('mz-palette');if(p)d.setAttribute('data-palette',p)}catch(e){}"
           if LOGO_FIXED else
           "try{var p=localStorage.getItem('mz-palette'),l=localStorage.getItem('mz-logo');"
           "if(p)d.setAttribute('data-palette',p);if(l)d.setAttribute('data-logo',l)}catch(e){}")
INLINE_SCRIPT = ("(function(d){d.className=d.className.replace('no-js','js');" + _DAYPART
                 + ("" if RELEASE else _CHOICE) + "})(document.documentElement)")


def csp():
    import base64
    h = base64.b64encode(hashlib.sha256(INLINE_SCRIPT.encode("utf-8")).digest()).decode()
    return ("default-src 'self'; "
            f"script-src 'self' 'sha256-{h}'; "
            "style-src 'self' 'unsafe-inline'; img-src 'self' data:; font-src 'self'; "
            "media-src 'self'; connect-src 'self'; frame-src https://www.google.com https://maps.google.com; object-src 'none'; "
            "frame-ancestors 'self'; base-uri 'self'; form-action 'self'; manifest-src 'self'")


# ===========================================================================
# Small helpers
# ===========================================================================

def asset_v(rel):
    """?v=<hash> so a month-long cache never serves stale CSS/JS after an update."""
    with open(os.path.join(SITE, rel), "rb") as f:
        return rel + "?v=" + hashlib.sha1(f.read()).hexdigest()[:10]


ICONS = {
    "arrow": '<path d="M5 12h14M13 6l6 6-6 6"/>',
    "arrow-ur": '<path d="M7 17L17 7M8.5 7H17v8.5"/>',
    "whatsapp": '<path d="M20.5 11.6a8.5 8.5 0 0 1-12.6 7.4L3.5 20.5l1.5-4.3A8.5 8.5 0 1 1 20.5 11.6z"/>'
                '<path fill="currentColor" stroke="none" d="M9 8.6c.2-.5.5-.6.8-.6h.5c.2 0 .4.1.5.4l.7 1.7c.1.2 0 .5-.1.6l-.5.6c-.1.2-.1.4 0 .6.6 1 1.4 1.8 2.4 2.4.2.1.4.1.6 0l.6-.5c.2-.1.4-.2.6-.1l1.7.7c.3.1.4.3.4.5v.5c0 .3-.1.6-.6.8-.6.3-1.6.5-2.9-.1-1.6-.7-3.5-2.6-4.2-4.2-.6-1.3-.4-2.3-.1-2.9z"/>',
    "phone": '<path d="M5 4h3l1.5 4-2 1.3a11 11 0 0 0 7.2 7.2l1.3-2 4 1.5v3a2 2 0 0 1-2.2 2A17 17 0 0 1 3 6.2 2 2 0 0 1 5 4z"/>',
    "mail": '<rect x="3" y="5" width="18" height="14" rx="2"/><path d="M3.5 6.5l8.5 6 8.5-6"/>',
    "pin": '<path d="M12 21s-7-6.2-7-11.5a7 7 0 0 1 14 0C19 14.8 12 21 12 21z"/><circle cx="12" cy="9.5" r="2.5"/>',
    "clock": '<circle cx="12" cy="12" r="8.5"/><path d="M12 7.5V12l3 2"/>',
    "sun": '<circle cx="12" cy="12" r="4"/><path d="M12 2.5v2M12 19.5v2M4.6 4.6L6 6M18 18l1.4 1.4M2.5 12h2M19.5 12h2M4.6 19.4L6 18M18 6l1.4-1.4"/>',
    "moon": '<path d="M20 14.5A8.5 8.5 0 0 1 9.5 4a8.5 8.5 0 1 0 10.5 10.5z"/>',
    "play": '<path fill="currentColor" stroke="none" d="M8 5.5v13l11-6.5z"/>',
    "pause": '<path fill="currentColor" stroke="none" d="M7.5 5h3.2v14H7.5zM13.3 5h3.2v14h-3.2z"/>',
    "fire": '<path d="M12 21c-4 0-6.5-2.7-6.5-6.2 0-3.6 2.7-5.6 3.6-8.8.9 1.6 1.8 2.6 3 3.1.1-2.3 1-4.6 2.9-6.1-.2 3.1 1.5 4.7 2.7 6.6.9 1.4 1.3 2.8 1.3 4.6C19 18.3 16.2 21 12 21z"/><path d="M12 21c-1.7 0-2.8-1.1-2.8-2.6 0-1.6 1.3-2.4 2-3.9.8 1.2 2.2 1.8 2.6 3.3.4 1.6-.4 3.2-1.8 3.2z"/>',
    "leaf": '<path d="M5 19c0-8 5-13 15-14-1 10-6 15-14 15"/><path d="M5 19l7-7"/>',
    "tree": '<path d="M12 21v-6M12 15c-4 0-7-2-7-5.2C5 6.5 8 4 12 4s7 2.5 7 5.8C19 13 16 15 12 15z"/>',
    "cake": '<path d="M4 20h16M5 20v-7a2 2 0 0 1 2-2h10a2 2 0 0 1 2 2v7"/><path d="M5 15c1.5 1 3 1 4.5 0s3-1 4.5 0 3 1 4.5 0"/><path d="M12 11V8M12 5.6c-.8-.6-.8-1.6 0-2.6.8 1 .8 2 0 2.6z"/>',
    "briefcase": '<rect x="3" y="7" width="18" height="13" rx="2"/><path d="M8.5 7V5.5A1.5 1.5 0 0 1 10 4h4a1.5 1.5 0 0 1 1.5 1.5V7M3 12.5h18"/>',
    "people": '<circle cx="9" cy="8" r="3.2"/><path d="M3 19.5c.5-3.3 3-5.3 6-5.3s5.5 2 6 5.3"/><circle cx="17" cy="9" r="2.5"/><path d="M16.5 14.3c2.3.2 4 1.9 4.5 4.7"/>',
    "mic": '<rect x="9" y="3" width="6" height="11" rx="3"/><path d="M5.5 11a6.5 6.5 0 0 0 13 0M12 17.5V21M8.5 21h7"/>',
    "ball": '<circle cx="12" cy="12" r="8.5"/><path d="M12 7.6l3.2 2.3-1.2 3.8h-4l-1.2-3.8z"/><path d="M12 7.6V3.5M15.2 9.9l3.9-1.3M14 13.7l2.4 3.4M10 13.7l-2.4 3.4M8.8 9.9L4.9 8.6"/>',
    "car": '<path d="M4 16.5v-3.2l1.8-4.6a2 2 0 0 1 1.9-1.2h8.6a2 2 0 0 1 1.9 1.2l1.8 4.6v3.2zM6.5 16.5V19M17.5 16.5V19M4 12.8h16"/>',
    "plug": '<path d="M9 3v5M15 3v5M6.5 8h11v3a5.5 5.5 0 0 1-11 0zM12 16.5V21"/>',
    "utensils": '<path d="M7 3v8M4.5 3v5a2.5 2.5 0 0 0 5 0V3M7 11v10M17 21V3c-2.2 1-3.5 3.6-3.5 7v3H17"/>',
    "glass": '<path d="M6 3h12l-1.5 7a4.5 4.5 0 0 1-9 0zM12 14.5V21M8.5 21h7"/>',
    "cue": '<circle cx="8" cy="16" r="4"/><path d="M11 13L21 3"/><circle cx="17" cy="17.5" r="2.5"/>',
    "lantern": '<path d="M9 3h6M10 3v2M14 3v2M8 5h8v14H8zM8 19h8v2H8z"/><circle cx="12" cy="9" r=".8"/><circle cx="12" cy="12.5" r=".8"/><circle cx="12" cy="16" r=".8"/><circle cx="10" cy="10.8" r=".6"/><circle cx="14" cy="10.8" r=".6"/><circle cx="10" cy="14.2" r=".6"/><circle cx="14" cy="14.2" r=".6"/>',
    "check": '<path d="M5 12.5l4.5 4.5L19 7.5"/>',
    "star": '<path fill="currentColor" stroke="none" d="M12 3.5l2.6 5.3 5.9.9-4.3 4.1 1 5.8L12 16.9l-5.2 2.7 1-5.8L3.5 9.7l5.9-.9z"/>',
    "chev-l": '<path d="M15 5l-7 7 7 7"/>',
    "chev-r": '<path d="M9 5l7 7-7 7"/>',
    "chev-d": '<path d="M6 9l6 6 6-6"/>',
    "close": '<path d="M6 6l12 12M18 6L6 18"/>',
    "minus": '<path d="M6 12h12"/>',
    "plus": '<path d="M12 6v12M6 12h12"/>',
    "screen": '<rect x="3" y="4.5" width="18" height="12" rx="1.5"/><path d="M12 16.5V20M8 20h8"/>',
    "calendar": '<rect x="3.5" y="5" width="17" height="15.5" rx="2"/><path d="M3.5 10h17M8 3v4M16 3v4"/>',
    "route": '<path d="M12 2.8l9.2 9.2-9.2 9.2L2.8 12z"/><path d="M9.5 14.5v-2.5a1.5 1.5 0 0 1 1.5-1.5h4M13 8.5l2 2-2 2"/>',
    "key": '<circle cx="8" cy="15" r="4.5"/><path d="M11.3 11.7L20 3M16 7l2.5 2.5M18.5 4.5L21 7"/>',
    "scale": '<path d="M12 3v18M5 7h14M5 7l-3 7a3.5 3.5 0 0 0 6 0zM19 7l-3 7a3.5 3.5 0 0 0 6 0zM8 21h8"/>',
    "expand": '<path d="M4 9V4h5M20 9V4h-5M4 15v5h5M20 15v5h-5"/>',
    "instagram": '<rect x="3.5" y="3.5" width="17" height="17" rx="5"/><circle cx="12" cy="12" r="4"/><circle cx="17.3" cy="6.7" r=".9" fill="currentColor"/>',
    "facebook": '<path d="M14 21v-7.5h2.6l.4-3H14V8.7c0-.9.3-1.5 1.6-1.5H17V4.5c-.3 0-1.2-.1-2.3-.1-2.3 0-3.8 1.4-3.8 3.9v2.2H8.3v3H11V21"/>',
    "tiktok": '<path d="M14 3.5v11.2a3.3 3.3 0 1 1-3.3-3.3M14 3.5c.4 2.6 2.2 4.3 4.8 4.5"/>',
}


def icon(name, cls="ic"):
    return (f'<svg class="{cls}" viewBox="0 0 24 24" aria-hidden="true" focusable="false" fill="none" '
            f'stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round">'
            f'{ICONS[name]}</svg>')


def img(slug, sizes="100vw", cls="", eager=False, high=False, alt=None, extra=""):
    """A responsive <img> from the manifest. Width/height always set: no layout shift."""
    m = MEDIA[slug]
    widths = m["widths"]
    srcset = ", ".join(f"img/{slug}-{w}.webp {w}w" for w in widths)
    small = widths[0]
    a = esc(PHOTOS[slug]["alt"] if alt is None else alt)
    pos = PHOTOS[slug].get("pos", "50% 50%")
    style = f"background-color:{m['avg']}" + (f";object-position:{pos}" if pos != "50% 50%" else "")
    attrs = [f'src="img/{slug}-{small}.webp"', f'srcset="{srcset}"', f'sizes="{sizes}"',
             f'width="{m["w"]}"', f'height="{m["h"]}"', f'alt="{a}"', f'style="{style}"',
             'decoding="async"', 'loading="eager"' if eager else 'loading="lazy"']
    if high:
        attrs.append('fetchpriority="high"')
    if cls:
        attrs.insert(0, f'class="{cls}"')
    return f"<img {' '.join(attrs)}{extra}>"


def pend(value, field):
    """Render a fact. Pending ones carry a marker the Design panel can light up."""
    text = esc(str(val(value)))
    if is_pending(value) and not RELEASE:
        return f'<span class="is-pending" data-pending="{esc(field)}">{text}</span>'
    return text


def wa(text):
    return esc(F.wa_href(text))


WA_BOOK = "Hello Mianzi Food Garden, I would like to book a table."
WA_EVENT = "Hello Mianzi Food Garden, I would like to ask about hosting an event."
WA_GRILL = "Hello Mianzi Food Garden, what is on the grill today?"

FX = D.EFFECTS
DOTS = '<span class="eyebrow-dots" aria-hidden="true"></span>'
AMBIENT = '<div class="ambient" data-ambient aria-hidden="true"><canvas></canvas></div>' if FX["ambient"] else ""
DAPPLE = '<div class="dapple" aria-hidden="true"><span></span><span></span></div>' if FX["dapple"] else ""
FENCE = '<div class="fence" aria-hidden="true"></div>' if FX["fence"] else ""


def finalise(html_text):
    """Strip the markup of every effect switched off in design.EFFECTS. The generator
    writes the full vocabulary; this is the one place the budget is enforced."""
    t = html_text
    if not FX["split"]:
        t = t.replace(" data-split", " data-reveal")
    if not FX["clip"]:
        t = t.replace(" data-clip", "")
    if not FX["parallax"]:
        t = re.sub(r' data-(?:speed|spin|drift)="[^"]*"', "", t).replace(" data-parallax", "")
    if not FX["tilt"]:
        t = t.replace(" data-tilt", "").replace('<span class="glare" aria-hidden="true"></span>', "")
    if not FX["embers"]:
        t = t.replace('<canvas class="embers" data-embers></canvas>', "")
    if not FX["reveal"]:
        t = re.sub(r" data-reveal(?:-group)?(?=[\s>])", "", t)
    if not RELEASE and 'name="robots"' not in t:
        # A preview (staging, GitHub Pages) carries placeholder facts: never let it be indexed.
        t = t.replace('<link rel="canonical"', '<meta name="robots" content="noindex, nofollow">\n<link rel="canonical"', 1)
    return t


def backdrop(slug, eager=False):
    """The softened copy of a tier-B night photo, for use behind text only."""
    m = MEDIA[slug]
    return (f'<img src="img/{slug}-bd.webp" width="{m["w"]}" height="{m["h"]}" alt="" '
            f'style="background-color:{m["avg"]};object-position:{PHOTOS[slug].get("pos", "50% 50%")}" '
            f'decoding="async" loading="{"eager" if eager else "lazy"}">')


def eyebrow(text, extra=""):
    return f'<p class="eyebrow" data-reveal{extra}>{DOTS}{text}</p>'


def maps_href():
    # The listing itself (name, reviews, route) beats a bare coordinate search.
    if getattr(F, "MAPS_CID", None):
        return f"https://maps.google.com/?cid={F.MAPS_CID}"
    g = val(F.GEO)
    if g:
        return f"https://www.google.com/maps/search/?api=1&query={g[0]},{g[1]}"
    return "https://www.google.com/maps/search/?api=1&query=" + quote_plus(F.NAME)


def directions_href():
    """Turn-by-turn from wherever the visitor is, to the pin."""
    g = val(F.GEO)
    if g:
        return f"https://www.google.com/maps/dir/?api=1&destination={g[0]},{g[1]}"
    return maps_href()


def map_embed_src():
    """Google's keyless embed of the listing, framed on the pin at street zoom."""
    g = val(F.GEO)
    q = quote_plus(f"{F.NAME}, {val(F.AREA)}")
    return f"https://www.google.com/maps?q={q}&ll={g[0]},{g[1]}&z=15&output=embed"


def map_stage(cls=""):
    """The live map in a gold frame, with the listing bar under it (never over Google's logo)."""
    return f"""<div class="map-stage{' ' + cls if cls else ''}" data-reveal>
      <div class="map-frame">
        <iframe title="Map showing {F.NAME}, {pend(F.AREA, "AREA")}" src="{map_embed_src()}" loading="lazy"
          referrerpolicy="no-referrer-when-downgrade" allowfullscreen></iframe>
      </div>
      <div class="map-card on-dark">
        <span class="map-pin" aria-hidden="true"><span class="map-ring"></span><span class="map-ring r2"></span>{mark()}</span>
        <div class="map-copy">
          <p class="map-title">{F.NAME}</p>
          <p class="map-sub">{pend(F.AREA, "AREA")}, {F.COUNTY} · <span class="map-code">{F.PLUS_CODE}</span></p>
        </div>
        <div class="map-actions">
          <a class="btn btn-ember btn-sm" href="{directions_href()}" target="_blank" rel="noopener">{icon("route")}Start directions</a>
          <a class="btn-line" href="{maps_href()}" target="_blank" rel="noopener">View the listing{icon("arrow-ur")}</a>
        </div>
      </div>
    </div>"""


def hours_dl(cls="hours"):
    rows = "".join(f"<div><dt>{esc(d)}</dt><dd>{esc(o)} – {esc(c)}</dd></div>" for d, o, c in val(F.HOURS))
    flag = ' data-pending="HOURS"' if is_pending(F.HOURS) and not RELEASE else ""
    return f'<dl class="{cls}"{flag}>{rows}</dl>'


# ---- Identity --------------------------------------------------------------

def latin_face(family, italic=False):
    import re
    css = open(os.path.join(SITE, "css", "fonts.css"), encoding="utf-8").read()
    blocks = re.split(r"/\*\s*([a-z-]+)\s*\*/", css)[1:]
    for i in range(0, len(blocks), 2):
        b = blocks[i + 1]
        if blocks[i] == "latin" and family in b and (("italic" in b) == italic):
            return re.search(r"url\(\.\./fonts/([^)]+)\)", b).group(1)
    sys.exit(f"fonts.css has no latin {family} face; run node build/vendor-fonts.mjs")


FRAUNCES_LATIN = latin_face("Fraunces")
FRAUNCES_PATH = os.path.join(SITE, "fonts", FRAUNCES_LATIN)
WORDMARK = brand.wordmark_ref(FRAUNCES_PATH)
SPRITE_MARKS = [D.DEFAULT_LOGO] if LOGO_FIXED else list(brand.MARKS)
SPRITE = brand.sprite(SPRITE_MARKS, FRAUNCES_PATH)


def mark(name=None):
    """The mark, by reference to the page's sprite. Preview builds carry all four,
    so the Design panel can swap them live; a release carries only the chosen one."""
    if name:
        return brand.mark_ref(name)
    if LOGO_FIXED:
        return brand.mark_ref(D.DEFAULT_LOGO)
    return '<span class="mk-set">' + "".join(brand.mark_ref(n) for n in brand.MARKS) + "</span>"


def brand_lockup():
    return (f'<span class="brand-mark">{mark()}</span>'
            f'<span class="brand-word">{WORDMARK}<span class="brand-sub">Food Garden</span></span>')


def ring_text(text, cls="ring", r=78):
    """Circular text on an SVG path — the rotating badges. r in a 200-unit box."""
    import math
    pid = cls.split()[-1] + "-path"
    return (f'<svg class="{cls}" viewBox="0 0 200 200" aria-hidden="true" focusable="false">'
            f'<defs><path id="{pid}" d="M100 100m-{r} 0a{r} {r} 0 1 1 {2 * r} 0a{r} {r} 0 1 1-{2 * r} 0"/></defs>'
            f'<text><textPath href="#{pid}" textLength="{2 * math.pi * r - 2:.0f}" lengthAdjust="spacing">{esc(text)}</textPath></text></svg>')


# ===========================================================================
# Page shell
# ===========================================================================

NAV = [("menu", "Menu"), ("events", "Events"), ("gallery", "Gallery"), ("visit", "Visit")]


def head(page, title, desc, preload=""):
    url = F.site_url("" if page == "index" else page)
    ld = json.dumps(schema(page), ensure_ascii=False, separators=(",", ":"))
    return f"""<!doctype html>
<html lang="en-KE" class="no-js" data-palette="{D.DEFAULT_PALETTE}" data-logo="{D.DEFAULT_LOGO}" data-fx="{' '.join(k for k, v in FX.items() if v)}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{url}">
<meta name="theme-color" content="{PAL['night']}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="{F.NAME}">
<meta property="og:locale" content="en_KE">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{F.site_url('img/og.jpg')}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="Guests round the fire pit at {F.NAME} at night">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="favicon.svg" type="image/svg+xml">
<link rel="icon" href="favicon.ico" sizes="any">
<link rel="apple-touch-icon" href="apple-touch-icon.png">
<link rel="manifest" href="site.webmanifest">
<link rel="preload" href="fonts/{FRAUNCES_LATIN}" as="font" type="font/woff2" crossorigin>
{preload}<link rel="stylesheet" href="{asset_v('css/fonts.css')}">
<link rel="stylesheet" href="{asset_v('css/palettes.css')}">
<link rel="stylesheet" href="{asset_v('css/site.css')}">
<script>{INLINE_SCRIPT}</script>
<script type="application/ld+json">{ld}</script>
</head>
"""


def header(page):
    def cur(slug):
        return (slug if slug != "./" else "index") == page
    links = "".join(f'<li><a href="{slug}"{" aria-current=\"page\"" if cur(slug) else ""}>{label}</a></li>'
                    for slug, label in NAV)
    dlinks = "".join(
        f'<li><a href="{slug}"{" aria-current=\"page\"" if cur(slug) else ""}>'
        f'<span class="d-no">0{i + 1}</span><span class="d-label">{label}</span>{icon("arrow")}</a></li>'
        for i, (slug, label) in enumerate([("./", "Home")] + NAV))
    slats = "".join(f'<i style="--i:{i}"></i>' for i in range(7))
    curtain = (f'<div class="curtain on-dark" aria-hidden="true">{slats}<span class="curtain-mark">{mark()}</span></div>'
               if FX["curtain"] else "")
    progress = '<span class="progress" data-progress aria-hidden="true"></span>' if FX["header_hide"] else ""
    hide = " data-hide" if FX["header_hide"] else ""
    return f"""<body class="page-{page}">
{SPRITE}
{curtain}
<a class="skip" href="#main">Skip to content</a>
<header class="site-header on-dark" data-header{hide}>
  <div class="container header-inner">
    <a class="brand" href="./" aria-label="{F.NAME}, home">{brand_lockup()}</a>
    <nav class="nav" aria-label="Main"><ul>{links}</ul></nav>
    <a class="btn btn-ember btn-sm header-cta" href="{wa(WA_BOOK)}" target="_blank" rel="noopener" data-book>{icon("whatsapp")}<span>Book a table</span></a>
    <button class="burger" type="button" aria-expanded="false" aria-controls="drawer" data-burger>
      <span class="burger-lines" aria-hidden="true"><span></span><span></span></span><span class="sr-only">Open menu</span>
    </button>
  </div>
  {progress}
</header>
<div class="drawer on-dark" id="drawer" data-drawer hidden>
  <div class="drawer-inner">
    <nav aria-label="Mobile"><ul class="drawer-nav">{dlinks}</ul></nav>
    <div class="drawer-foot">
      <a class="btn btn-ember" href="{wa(WA_BOOK)}" target="_blank" rel="noopener" data-book>{icon("whatsapp")}Book on WhatsApp</a>
      <a class="btn btn-ghost" href="{F.tel_href()}">{icon("phone")}Call {pend(F.PHONE, "PHONE")}</a>
      <p class="drawer-note">{icon("pin")}{pend(F.AREA, "AREA")}</p>
    </div>
  </div>
</div>
"""


def design_panel():
    """Preview builds only: switch palette and logo live, and see what is still owed."""
    pals = "".join(
        f'<button type="button" class="dp-pal" data-set-palette="{k}" aria-pressed="{str(k == D.DEFAULT_PALETTE).lower()}">'
        f'<span class="dp-sw">' + "".join(f'<i style="background:{p[c]}"></i>' for c in ("night", "forest", "gold", "ember", "cream")) +
        f'</span>{esc(p["name"])}</button>' for k, p in D.PALETTES.items())
    logos = "".join(
        f'<button type="button" class="dp-logo" data-set-logo="{k}" aria-pressed="{str(k == D.DEFAULT_LOGO).lower()}">'
        f'{brand.mark_ref(k)}{esc(m["name"])}</button>' for k, m in brand.MARKS.items())
    items = "".join(f"<li><code>{esc(k)}</code> {esc(w)}</li>" for k, w in F.pending_items())
    return f"""
<aside class="design-panel" data-design>
  <button type="button" class="dp-toggle" aria-expanded="false" aria-controls="dp-body"><span class="pp-dot"></span><span class="dp-long">Preview · Design options</span><span class="dp-short">Design</span></button>
  <div class="dp-body" id="dp-body" hidden>
    <section><h3>Palette</h3><div class="dp-pals">{pals}</div></section>
    {"" if LOGO_FIXED else f'<section><h3>Logo</h3><div class="dp-logos">{logos}</div></section>'}
    <section class="dp-pending">
      <div class="dp-row"><h3>{len(F.pending_items())} details to confirm</h3>
        <label class="dp-switch"><input type="checkbox" data-show-pending> Highlight</label></div>
      <ol>{items}</ol>
    </section>
    <a class="dp-link" href="brand">Open the brand sheet {icon("arrow")}</a>
  </div>
</aside>"""


def footer():
    soc = val(F.SOCIAL)
    socials = "".join(
        f'<a href="{esc(u)}" target="_blank" rel="noopener" aria-label="{n.title()}">{icon(n)}</a>'
        for n, u in soc.items())
    links = "".join(f'<li><a href="{s}">{l}</a></li>' for s, l in [("./", "Home")] + NAV)
    panel = design_panel() if not RELEASE else ""
    return f"""<footer class="site-footer theme-night on-dark">
  {AMBIENT}
  <div class="bamboo-rule" aria-hidden="true"></div>
  <div class="container footer-grid">
    <div class="f-brand">
      <a class="brand brand-lg" href="./" aria-label="{F.NAME}, home">{brand_lockup()}</a>
      <p>A bamboo-walled food garden. Shaded lawns by day, fire pits and lanterns by night, and a grill that keeps going in between.</p>
      <div class="socials">{socials}</div>
    </div>
    <nav class="f-col" aria-label="Footer"><h2>Explore</h2><ul>{links}</ul></nav>
    <div class="f-col"><h2>Hours</h2>{hours_dl("hours hours-compact")}</div>
    <div class="f-col"><h2>Get in touch</h2>
      <ul class="f-contact">
        <li>{icon("pin")}<a href="visit#getting-here">{pend(F.AREA, "AREA")}, {F.COUNTY}</a></li>
        <li>{icon("phone")}<a href="{F.tel_href()}">{pend(F.PHONE, "PHONE")}</a></li>
        <li>{icon("whatsapp")}<a href="{wa(WA_BOOK)}" target="_blank" rel="noopener">WhatsApp us</a></li>
        <li>{icon("mail")}<a href="mailto:{esc(val(F.EMAIL))}">{pend(F.EMAIL, "EMAIL")}</a></li>
      </ul>
    </div>
  </div>
  <div class="container footer-base">
    <p>© {YEAR} {F.NAME}</p>
    <p><a href="credits">Photo credits</a> · <span class="f-meaning"><em>Mianzi</em> · bamboo, in Swahili</span></p>
  </div>
</footer>
{booker()}
<a class="fab" href="{wa(WA_BOOK)}" target="_blank" rel="noopener" data-book data-fab>{icon("whatsapp")}<span>Book a table</span></a>{panel}
<script src="{asset_v('js/site.js')}" defer></script>
</body>
</html>
"""


def schema(page):
    org = {
        "@context": "https://schema.org",
        "@type": "Restaurant",
        "@id": F.site_url("#restaurant"),
        "name": F.NAME,
        "url": F.site_url(""),
        "image": [F.site_url("img/og.jpg"), F.site_url("img/day-lawn-1400.webp")],
        "logo": F.site_url("img/icon-512.png"),
        "description": "A bamboo-walled food garden and grill in Embu, Kenya: shaded lawn seating by day, "
                       "fire pits, lanterns and match screenings by night, and private hire for events.",
        "servesCuisine": ["Kenyan", "Nyama choma", "Grill"],
        "hasMenu": F.site_url("menu"),
        "amenityFeature": [{"@type": "LocationFeatureSpecification", "name": n, "value": True}
                           for n, _ in F.FEATURES],
    }
    # Only confirmed facts go into structured data. A placeholder phone number
    # in JSON-LD is how a wrong number ends up in Google's knowledge panel.
    if not is_pending(F.PHONE):
        org["telephone"] = "+" + F.phone_digits()
    if not is_pending(F.EMAIL):
        org["email"] = val(F.EMAIL)
    if not is_pending(F.AREA):
        org["address"] = {"@type": "PostalAddress", "addressLocality": val(F.AREA),
                          "addressRegion": F.COUNTY, "addressCountry": "KE"}
        org["hasMap"] = maps_href()
    if not is_pending(F.GEO) and val(F.GEO):
        g = val(F.GEO)
        org["geo"] = {"@type": "GeoCoordinates", "latitude": g[0], "longitude": g[1]}
    if not is_pending(F.HOURS):
        org["openingHours"] = [f"{d} {o}-{c}" for d, o, c in val(F.HOURS)]
    if not is_pending(F.SOCIAL):
        org["sameAs"] = list(val(F.SOCIAL).values())
    if page == "index":
        return [org, {"@context": "https://schema.org", "@type": "WebSite", "name": F.NAME, "url": F.site_url("")}]
    names = dict(NAV)
    return [org, {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": 1, "name": "Home", "item": F.site_url("")},
        {"@type": "ListItem", "position": 2, "name": names.get(page, page.title()), "item": F.site_url(page)},
    ]}]


def page_hero(slug, eyebrow_html, title_html, lede, actions="", art=None):
    """slug: a tier-A photo. art: a gradient scene instead ('ember' | 'grove' | 'dusk'),
    for pages whose best photo is not good enough to stand full-bleed."""
    if art:
        media = f'<div class="page-hero-media hero-art hero-art-{art}" aria-hidden="true"><span class="hero-art-dots"></span></div>'
    else:
        media = f'<div class="page-hero-media">{img(slug, eager=True, high=True)}<div class="shade"></div></div>'
    return f"""<section class="page-hero theme-night{' page-hero-art' if art else ''}" data-hero>
  {media}
  <div class="container page-hero-inner">
    <p class="eyebrow" data-reveal>{DOTS}{eyebrow_html}</p>
    <h1 class="display display-xl" data-split>{title_html}</h1>
    <p class="lede" data-reveal>{lede}</p>
    {f'<div class="cta-row" data-reveal>{actions}</div>' if actions else ''}
  </div>
  <div class="bamboo-rule bamboo-rule-bottom" aria-hidden="true"></div>
</section>"""


def booker():
    """The booking sheet: day, time, guests, seating, name -> a written WhatsApp message.
    Opened by any [data-book] link; without JS (or <dialog>) those links go straight to WhatsApp."""
    def chips(name, items, checked=None):
        return "".join(
            f'<label class="bk-chip"><input type="radio" name="{name}" value="{esc(v)}"'
            f'{" checked" if v == checked else ""}>'
            f'<span>{icon(ic) if ic else ""}{esc(t)}</span></label>'
            for v, t, ic in items)
    day = chips("day", [("today", "Today", None), ("tomorrow", "Tomorrow", None), ("other", "Another day", "calendar")], "today")
    time = chips("time", [("Lunch", "Lunch", "sun"), ("Afternoon", "Afternoon", "leaf"), ("Evening", "Evening", "moon")])
    seat = chips("seat", [("Under the trees", "Under the trees", "tree"), ("By the fire", "By the fire", "fire"),
                          ("Near the screen", "Near the screen", "screen"), ("Anywhere", "Anywhere", None)], "Anywhere")
    return f"""<dialog class="booker" data-booker aria-labelledby="bk-title">
  <form class="booker-sheet" data-booker-form novalidate>
    <div class="booker-head">
      <span class="booker-mark on-dark" aria-hidden="true">{mark()}</span>
      <div>
        <p class="booker-kicker">Book a table</p>
        <h2 class="booker-title" id="bk-title">A table <em>under the trees.</em></h2>
      </div>
      <button class="booker-close" type="button" data-booker-close aria-label="Close">{icon("close")}</button>
    </div>
    <fieldset class="bk-group"><legend>Day</legend>
      <div class="bk-chips">{day}</div>
      <div class="field bk-date" data-bk-date hidden><label for="bk-date" class="sr-only">Pick a day</label><input id="bk-date" name="date" type="date"></div>
    </fieldset>
    <fieldset class="bk-group"><legend>Time</legend>
      <div class="bk-chips bk-chips-3">{time}</div>
    </fieldset>
    <fieldset class="bk-group bk-guests-row"><legend>Guests</legend>
      <div class="bk-stepper">
        <button type="button" data-bk-step="-1" aria-label="One guest fewer">{icon("minus")}</button>
        <input id="bk-guests" name="guests" type="number" inputmode="numeric" min="1" max="200" value="2" aria-label="Number of guests">
        <button type="button" data-bk-step="1" aria-label="One guest more">{icon("plus")}</button>
      </div>
    </fieldset>
    <fieldset class="bk-group"><legend>Where would you like to sit?</legend>
      <div class="bk-chips bk-chips-2">{seat}</div>
    </fieldset>
    <div class="bk-pair">
      <div class="field"><label for="bk-name">Your name</label><input id="bk-name" name="name" autocomplete="name" required></div>
      <div class="field"><label for="bk-notes">Anything we should know? <span class="opt">(optional)</span></label><input id="bk-notes" name="notes" placeholder="A birthday, the match…"></div>
    </div>
    <p class="form-error" data-form-error role="alert" hidden></p>
    <p class="bk-summary" data-bk-summary aria-live="polite"></p>
    <button class="btn btn-ember btn-block" type="submit">{icon("whatsapp")}Send on WhatsApp</button>
    <p class="bk-alt">It opens WhatsApp with your message written; send it and we will confirm. Rather talk? <a href="{F.tel_href()}">Call {pend(F.PHONE, "PHONE")}</a></p>
  </form>
</dialog>"""


def cta_band(title_html="Your table is <em>under the trees.</em>",
             lede="Message us to book a table, plan an event or ask what is on tonight. Or just come by."):
    return f"""<section class="cta-band theme-night on-dark">
  {AMBIENT}
  <div class="cta-glow" aria-hidden="true"></div>
  <div class="container cta-inner">
    <span class="cta-mark" data-reveal>{mark()}</span>
    <h2 class="display display-xl" data-split>{title_html}</h2>
    <p class="lede" data-reveal>{lede}</p>
    <div class="cta-row center" data-reveal>
      <a class="btn btn-ember btn-lg" href="{wa(WA_BOOK)}" target="_blank" rel="noopener" data-book>{icon("whatsapp")}Book on WhatsApp</a>
      <a class="btn btn-ghost btn-lg" href="{F.tel_href()}">{icon("phone")}Call {pend(F.PHONE, "PHONE")}</a>
    </div>
  </div>
</section>"""


def preload_img(slug, media=None):
    m = MEDIA[slug]
    srcset = ", ".join(f"img/{slug}-{w}.webp {w}w" for w in m["widths"])
    mq = f' media="{media}"' if media else ""
    return f'<link rel="preload" as="image" type="image/webp" imagesrcset="{srcset}" imagesizes="100vw"{mq}>\n'


def section_head(eyebrow_text, title_html, lede=None, center=False):
    cls = "section-head center" if center else ("section-head split" if lede else "section-head")
    lede_html = f'<p class="lede" data-reveal>{lede}</p>' if lede else ""
    return (f'<div class="{cls}"><div>{eyebrow(eyebrow_text)}'
            f'<h2 class="display display-lg" data-split>{title_html}</h2></div>{lede_html}</div>')


# ===========================================================================
# Home
# ===========================================================================

SIGNATURE_DISHES = [
    ("food-choma-goat", "Mbuzi choma", "Goat over charcoal, by the half or whole kilo"),
    ("food-pork-ribs", "Pork choma", "Ribs and belly, grilled until the fat crisps"),
    ("food-wings", "Chicken wings", "Sticky, charred and made for sharing"),
    ("food-beef-fry", "Beef fry & ugali", "Slow tomato and onion sauce, kachumbari on the side"),
    ("food-chicken-pilau", "Chicken & pilau", "Grilled chicken on spiced pilau rice"),
    ("food-mukimo", "Mukimo", "Potato, peas, maize and greens, mashed together"),
]

# What's on: gradient cards, not photos. The night shots behind these moments are the
# softest in the set, so the cards carry colour and an icon instead.
WHATS_ON = [
    ("fire", "ember", "Fire-pit evenings", "When the sun drops, the fires go up. Pull a chair into the circle and stay a while.", "gallery#night", "See the nights"),
    ("ball", "dusk", "Match nights", "The big games on a screen out on the lawn, with a fire going beside you.", "events", "Book a watch party"),
    ("cue", "felt", "Pool under the lights", "A table under the bamboo canopy for anyone who fancies their chances.", "gallery", "See the garden"),
    ("tree", "grove", "Long lunches in the shade", "Wide trees, cool grass and nowhere you need to be until the evening.", "visit", "Plan your visit"),
]

MOSAIC = ["day-lawn", "day-kitchen", "night-firepit", "event-day", "night-pool"]


def dish_cards(items, sizes="(min-width: 1100px) 30vw, 45vw"):
    return "".join(f"""
      <article class="dish" data-reveal>
        <div class="dish-media">{img(s, sizes=sizes)}</div>
        <div class="dish-body"><h3>{esc(t)}</h3><p>{esc(d)}</p></div>
      </article>""" for s, t, d in items)


def page_home():
    day_preload = preload_img("day-lawn", "(min-width: 701px), (orientation: landscape)")
    out = [head("index",
                f"{F.NAME}, Embu · Garden grill, bar & events",
                "A bamboo-walled food garden in Embu: shaded lawns by day, fire pits, lanterns and nyama choma "
                "by night. Book a table, host an event or come and watch the match.",
                day_preload),
           header("index"), '<main id="main">']

    tall = ", ".join(f"img/day-lawn-tall-{w}.webp {w}w" for w in MEDIA["day-lawn-tall"]["widths"])
    out.append(f"""
<section class="hero theme-night" data-hero data-daynight>
  <div class="hero-media" aria-hidden="true">
    <picture class="hero-img is-day">
      <source media="(max-width: 700px) and (orientation: portrait)" srcset="{tall}" sizes="100vw">
      {img("day-lawn", eager=True, high=True, alt="")}
    </picture>
    <picture class="hero-img is-night">{backdrop("night-firepit", eager=True)}</picture>
    <canvas class="embers" data-embers></canvas>
    <div class="hero-shade"></div>
    <div class="hero-vignette"></div>
  </div>
  <div class="container hero-inner">
    <h1 class="hero-title" data-reveal>
      <span class="hero-kicker">{DOTS}{F.NAME} · {val(F.AREA)}</span>
      <span class="hero-line" data-for="day">Long lunches<br><em>in the shade.</em></span>
      <span class="hero-line" data-for="night">Fire, lanterns<br><em>&amp; nyama choma.</em></span>
    </h1>
    <p class="hero-lede" data-reveal>
      <span data-for="day">A bamboo-walled garden of deep lawns and wide shade trees, with a grill that keeps going and a table waiting for you.</span>
      <span data-for="night">When the lanterns come on and the fires are lit, the grill gets busy and the garden comes alive after dark.</span>
    </p>
    <div class="cta-row" data-reveal>
      <a class="btn btn-ember btn-lg" href="{wa(WA_BOOK)}" target="_blank" rel="noopener" data-book>{icon("whatsapp")}Book a table</a>
      <a class="btn btn-ghost btn-lg" href="menu">See the menu{icon("arrow")}</a>
    </div>
  </div>
  <div class="daynight" role="radiogroup" aria-label="See the garden by day or by night" data-reveal>
    <span class="daynight-label">See it by</span>
    <div class="daynight-track">
      <span class="daynight-knob" aria-hidden="true"></span>
      <button type="button" role="radio" aria-checked="true" data-set="day">{icon("sun")}<span>Day</span></button>
      <button type="button" role="radio" aria-checked="false" data-set="night">{icon("moon")}<span>Night</span></button>
    </div>
  </div>
  <div class="hero-facts">
    <div class="container hero-facts-inner">
      <p>{icon("tree")}<span><strong>Garden seating</strong> under the trees</span></p>
      <p>{icon("fire")}<span><strong>Fire pits</strong> after dark</span></p>
      <p>{icon("ball")}<span><strong>Match nights</strong> on the lawn</span></p>
      <p>{icon("car")}<span><strong>Parking</strong> on site</span></p>
    </div>
  </div>
</section>""")

    # ---- Karibu --------------------------------------------------------------
    out.append(f"""
<section class="section theme-day intro has-fence" id="karibu">
  {DAPPLE}
  <div class="container intro-grid">
    <div class="intro-copy">
      {eyebrow("Karibu")}
      <h2 class="display display-lg" data-split><em>Mianzi</em> is Swahili<br>for bamboo.</h2>
      <p class="lede" data-reveal>Step through the gate and the road falls away. Bamboo walls wrap a garden of deep lawns and wide shade trees, lantern posts glow along the paths, and the grill keeps going from lunch until the last fire burns low.</p>
      <ul class="promises" data-reveal-group>
        <li data-reveal><span class="promise-ic">{icon("tree")}</span><div><strong>Shade by day</strong><span>Tables spread under the trees, with room to breathe between them.</span></div></li>
        <li data-reveal><span class="promise-ic">{icon("fire")}</span><div><strong>Fire by night</strong><span>Canopied fire pits, lantern posts and trees traced in coloured light.</span></div></li>
        <li data-reveal><span class="promise-ic">{icon("people")}</span><div><strong>Room for everyone</strong><span>Couples, families, the whole office, the whole fellowship.</span></div></li>
      </ul>
    </div>
    <div class="intro-art">
      <figure class="frame frame-a" data-clip>{img("day-sky", sizes="(min-width: 960px) 34vw, 80vw")}</figure>
      <figure class="frame frame-b" data-clip>{img("day-kitchen", sizes="(min-width: 960px) 24vw, 56vw")}</figure>
      <div class="badge on-dark" aria-hidden="true">{ring_text("MIANZI · FOOD GARDEN · KARIBU · ")}<span class="badge-mark">{mark()}</span></div>
    </div>
  </div>
  {FENCE}
</section>""")

    # ---- The food ---------------------------------------------------------------
    draft = ' data-pending="MENU"' if is_pending(F.MENU) and not RELEASE else ""
    out.append(f"""
<section class="section theme-night food on-dark">
  {AMBIENT}
  <div class="food-glow" aria-hidden="true"></div>
  <div class="container">
    {section_head("From the grill", "Charcoal, smoke <em>&amp; good company.</em>", "Nyama choma by the kilo, pork off the grill, wings, beef fry and ugali, mukimo and pilau, and the bar is never far away.")}
    <div class="dish-grid"{draft}>{dish_cards(SIGNATURE_DISHES)}
    </div>
    <div class="cta-row food-cta" data-reveal>
      <a class="btn btn-ember" href="menu">See the full menu{icon("arrow")}</a>
      <a class="btn-line" href="{wa(WA_GRILL)}" target="_blank" rel="noopener">Ask what is on the grill today{icon("arrow-ur")}</a>
    </div>
  </div>
</section>""")

    # ---- What's on: gradient cards ---------------------------------------------
    cards = "".join(f"""
      <a class="wcard wcard-{g}" href="{href}" data-reveal>
        <span class="wcard-ic">{icon(ic)}</span>
        <h3>{t}</h3>
        <p>{d}</p>
        <span class="wcard-cta">{cta}{icon("arrow")}</span>
      </a>""" for ic, g, t, d, href, cta in WHATS_ON)
    out.append(f"""
<section class="section theme-paper whats-on has-fence">
  <div class="container">
    {section_head("What's on", "From noon <em>to late.</em>", "Lunch in the shade, the match on the lawn, a game of pool, then the fire pits once the sun goes down.")}
    <div class="wcards" data-reveal-group>{cards}
    </div>
  </div>
  {FENCE}
</section>""")

    # ---- Events band ------------------------------------------------------------
    chips = "".join(f"<li>{icon(ic)}{esc(t)}</li>" for ic, t, _ in F.EVENT_TYPES)
    out.append(f"""
<section class="events-band theme-night">
  <div class="events-media" aria-hidden="true">{backdrop("event-night")}<div class="shade"></div></div>
  <div class="container events-inner">
    <div class="glass events-card" data-reveal>
      <p class="eyebrow">{DOTS}Private hire</p>
      <h2 class="display display-lg" data-split>Host it <em>under the trees.</em></h2>
      <p class="lede">Birthdays, team days, fellowship gatherings, panels and shoots. Take a corner of the lawn or the whole garden, with the grill, the bar and the fire pits working for your guests.</p>
      <ul class="chips">{chips}</ul>
      <div class="cta-row">
        <a class="btn btn-ember" href="{wa(WA_EVENT)}" target="_blank" rel="noopener">{icon("whatsapp")}Enquire on WhatsApp</a>
        <a class="btn btn-ghost" href="events">Events &amp; hire{icon("arrow")}</a>
      </div>
    </div>
  </div>
</section>""")

    # ---- The garden: a still mosaic ----------------------------------------------
    cells = "".join(f'<figure class="mz-cell mz-{i}" data-reveal>{img(s, sizes="(min-width: 960px) 40vw, 92vw" if i == 0 else "(min-width: 960px) 22vw, 46vw")}</figure>'
                    for i, s in enumerate(MOSAIC))
    out.append(f"""
<section class="section theme-paper garden">
  <div class="container">
    {section_head("The garden in pictures", "Daylight <em>to firelight.</em>", "Lawns, shade, lantern posts and the fire. Have a look around before you visit.")}
    <div class="mosaic">{cells}</div>
    <div class="center gallery-band-cta" data-reveal><a class="btn btn-dark" href="gallery">Open the gallery{icon("arrow")}</a></div>
  </div>
</section>""")

    out.append(visit_cards(head_html=section_head(
        "Visit", "Find your way <em>to the garden.</em>",
        "Walk in, or message ahead and we will hold a table under the trees, or by the fire."), with_map=True))
    out.append(cta_band())
    out.append("</main>")
    out.append(footer())
    return "".join(out)


def visit_cards(head_html="", fence=True, with_map=False):
    return f"""
<section class="section theme-day visit-band{' has-fence' if fence else ''}">
  {DAPPLE}
  <div class="container">{head_html}
    <div class="visit-cards" data-reveal-group>
      <article class="vcard" data-reveal>
        <span class="vcard-ic">{icon("clock")}</span>
        <h3>Opening hours</h3>
        {hours_dl()}
        <p class="vcard-note">East Africa Time (EAT).</p>
      </article>
      <article class="vcard" data-reveal>
        <span class="vcard-ic">{icon("pin")}</span>
        <h3>Find us</h3>
        <p class="vcard-big">{pend(F.AREA, "AREA")}<span class="vcard-sub">{F.COUNTY} · <span class="map-code">{F.PLUS_CODE}</span></span></p>
        <p class="vcard-note">{pend(F.DIRECTIONS, "DIRECTIONS")}</p>
        <a class="btn-line" href="{directions_href()}" target="_blank" rel="noopener">Get directions{icon("arrow-ur")}</a>
      </article>
      <article class="vcard vcard-accent" data-reveal>
        <span class="vcard-ic">{icon("whatsapp")}</span>
        <h3>Talk to us</h3>
        <p class="vcard-big"><a href="{F.tel_href()}">{pend(F.PHONE, "PHONE")}</a></p>
        <p class="vcard-note"><a href="mailto:{esc(val(F.EMAIL))}">{pend(F.EMAIL, "EMAIL")}</a></p>
        <a class="btn btn-ember btn-sm" href="{wa(WA_BOOK)}" target="_blank" rel="noopener">{icon("whatsapp")}Message on WhatsApp</a>
      </article>
    </div>
    {map_stage("map-slim") if with_map else ""}
  </div>
  {FENCE if fence else ''}
</section>"""


# ===========================================================================
# Menu
# ===========================================================================

def page_menu():
    out = [head("menu", f"Menu · Nyama choma, grill & bar in Embu · {F.NAME}",
                "Nyama choma by the kilo, pork choma, chicken wings, beef fry, mukimo, ugali, pilau and cold "
                "drinks from the bar, served in a bamboo-walled garden in Embu.",
                preload_img("food-choma-goat")),
           header("menu"), '<main id="main">']
    out.append(page_hero("food-choma-goat", "The menu", "Off the grill, <em>from the bar.</em>",
                         "Charcoal, smoke and cold drinks. Pick your cut and it goes straight onto the fire.",
                         f'<a class="btn btn-ember" href="{wa(WA_GRILL)}" target="_blank" rel="noopener">{icon("whatsapp")}Ask what is on today</a>'))
    sections = val(F.MENU)
    short = {"Off the grill": "Grill", "From the bar": "Bar"}   # phones: all four tabs fit, no sideways scroll

    def tab_label(t):
        return (f'<span class="t-long">{esc(t)}</span><span class="t-short" aria-hidden="true">{esc(short[t])}</span>'
                if t in short else esc(t))
    tabs = "".join(f'<li><a href="#{s["id"]}">{tab_label(s["title"])}</a></li>' for s in sections)
    blocks = []
    for s in sections:
        rows = []
        for it in s["items"]:
            price = it["price"]
            right = (f'<span class="mi-price">KES {price:,}</span>' if isinstance(price, int)
                     else f'<span class="mi-price">{esc(str(price))}</span>' if price else "")
            unit = f'<p class="mi-meta">{esc(it["unit"])}</p>' if it.get("unit") else ""
            lead = f'<span class="mi-dots" aria-hidden="true"></span>{right}' if right else ""
            star = (f'<span class="mi-star" title="House favourite">{icon("star")}<span class="sr-only">House favourite</span></span>'
                    if it.get("star") else "")
            rows.append(f"""<li class="mi" data-reveal>
          <div class="mi-head"><span class="mi-name">{esc(it['name'])}{star}</span>{lead}</div>
          {unit}<p>{esc(it['desc'])}</p></li>""")
        banner = ""  # the plates grid above carries the photos; the card stays a printed menu
        blocks.append(f"""
      <section class="menu-sec" id="{s['id']}" aria-labelledby="{s['id']}-h">
        {banner}
        <header class="menu-sec-head">
          <p class="eyebrow">{esc(s['kicker'])}</p>
          <h2 id="{s['id']}-h" class="display" data-split>{esc(s['title'])}</h2>
          <p class="menu-note" data-reveal>{esc(s['note'])}</p>
        </header>
        <ul class="menu-items" data-reveal-group>{''.join(rows)}</ul>
      </section>""")
    priced = any(it["price"] for s in sections for it in s["items"])
    price_note = "Prices in Kenya shillings. " if priced else ""
    draft = ""
    if is_pending(F.MENU) and not RELEASE:
        draft = ('<p class="menu-draft" data-pending="MENU">Draft menu for preview. Items and prices '
                 'are being confirmed with the kitchen.</p>')
    plates = [("food-choma-goat", "Mbuzi choma", "Goat over charcoal"),
              ("food-pork-ribs", "Pork choma", "Ribs and belly off the grill"),
              ("food-wings", "Chicken wings", "Sticky and charred"),
              ("food-beef-fry", "Beef fry & ugali", "With kachumbari"),
              ("food-mukimo", "Mukimo", "With chicken and kachumbari"),
              ("food-chicken-pilau", "Chicken & pilau", "On spiced rice")]
    flag_m = ' data-pending="MENU"' if is_pending(F.MENU) and not RELEASE else ""
    out.append(f"""
<section class="section theme-night food on-dark menu-plates">
  <div class="food-glow" aria-hidden="true"></div>
  <div class="container">
    {section_head("On the table", "The plates <em>people come back for.</em>", "A first look at the grill and the kitchen. Ask what is on the fire today; the choma changes with what comes in.")}
    <div class="dish-grid"{flag_m}>{dish_cards(plates)}
    </div>
  </div>
</section>""")
    out.append(f"""
<section class="section theme-paper menu-page has-fence">
  <div class="container">
    <nav class="menu-tabs" aria-label="Menu sections" data-menu-tabs><ul>{tabs}</ul></nav>
    <div class="menu-layout">
      <div class="menu-card">
        <div class="menu-card-frame" aria-hidden="true"></div>
        {draft}{''.join(blocks)}
        <p class="menu-foot">{icon("leaf")}{price_note}Ask about anything you do not see; the grill takes requests. Dish photographs are illustrative.</p>
      </div>
      <aside class="menu-aside">
        <figure class="frame frame-tall" data-clip>{img("food-grill-smoke", sizes="(min-width: 960px) 30vw, 90vw")}
          <figcaption>Straight off the charcoal</figcaption></figure>
        <div class="aside-card on-dark" data-reveal>
          {icon("people", "ic ic-lg")}
          <h3>Feeding a crowd?</h3>
          <p>Tell us your numbers and we will have the choma, the sides and the drinks ready when you arrive.</p>
          <a class="btn btn-dark btn-sm" href="events">Events &amp; group bookings{icon("arrow")}</a>
        </div>
      </aside>
    </div>
  </div>
  {FENCE}
</section>""")

    flag = ' data-pending="MENU"' if is_pending(F.MENU) and not RELEASE else ""
    steps = [("scale", "Choose your cut", "Goat or beef, by the half kilo or the whole. Ask what is best today."),
             ("fire", "Over the charcoal", "Straight onto the grill and turned slowly until it is charred outside and juicy within."),
             ("utensils", "To the table", "Chopped to share, with kachumbari and your choice of ugali or chips.")]
    lis = "".join(f'<li data-reveal><div class="ritual-ic">{icon(ic)}</div><span class="ritual-no">0{i + 1}</span><h3>{t}</h3><p>{d}</p></li>'
                  for i, (ic, t, d) in enumerate(steps))
    out.append(f"""
<section class="section theme-night ritual on-dark">
  {AMBIENT}
  <div class="lantern-field" aria-hidden="true"></div>
  <div class="container">
    {section_head("The choma ritual", "Pick it, weigh it, <em>fire it.</em>", center=True)}
    <ol class="ritual-steps"{flag} data-reveal-group>
      <li class="ritual-line" aria-hidden="true"><svg viewBox="0 0 100 6" preserveAspectRatio="none"><path d="M0 3 H100"/></svg></li>
      {lis}
    </ol>
  </div>
</section>""")
    out.append(cta_band("Hungry yet? <em>Come round.</em>",
                        "Message us to book a table, or to ask what is on the grill tonight."))
    out.append("</main>")
    out.append(footer())
    return "".join(out)


# ===========================================================================
# Events
# ===========================================================================

SPACES = [
    ("day-lawn", "The <em>lawn</em>", "Deep grass under wide shade trees, with tables spread so every group has room. Where lunches run long and meetings move outdoors.",
     ["Shade", "Open seating", "Daytime"]),
    ("night-firepit", "The fire <em>circle</em>", "Canopied fire pits with benches and chairs drawn round. The heart of the garden once the sun goes down.",
     ["Fire pits", "Evenings", "Groups"]),
    ("night-pool", "The pool <em>canopy</em>", "A pool table under a bamboo-walled canopy, lit for night play, with chairs along the rail.",
     ["Pool", "Covered", "Night play"]),
    ("night-match", "The screen <em>corner</em>", "A screen out on the lawn for the big matches, close enough to the fire to keep you warm.",
     ["Football", "Watch parties"]),
    ("day-kitchen", "The kitchen <em>&amp; bar</em>", "The bamboo-walled kitchen and bar under the blue roof, where the grill does its work.",
     ["Grill", "Bar"]),
]


def page_events():
    out = [head("events", f"Garden event venue in Embu · Private hire · {F.NAME}",
                "Hire the garden in Embu for birthdays, corporate team days, church gatherings, panels, "
                "launches and watch parties. Shaded lawns, fire pits, grill and bar on site.",
                preload_img("event-day")),
           header("events"), '<main id="main">']
    out.append(page_hero("event-day", "Events &amp; private hire", "Gather <em>under the trees.</em>",
                         "A garden walled in bamboo, with shade for the afternoon, fire for the evening, and the grill and the bar on hand all the way through.",
                         f'<a class="btn btn-ember" href="{wa(WA_EVENT)}" target="_blank" rel="noopener">{icon("whatsapp")}Enquire on WhatsApp</a>'
                         f'<a class="btn btn-ghost" href="#enquire">Send your details{icon("arrow")}</a>'))

    cards = "".join(f"""
      <article class="ecard" data-reveal>
        <span class="ecard-ic">{icon(ic)}</span>
        <span class="ecard-no">0{i + 1}</span>
        <h3>{esc(t)}</h3>
        <p>{esc(d)}</p>
      </article>""" for i, (ic, t, d) in enumerate(F.EVENT_TYPES))
    out.append(f"""
<section class="section theme-day has-fence">
  {DAPPLE}
  <div class="container">
    {section_head("Made for gatherings", "Whatever you are <em>celebrating.</em>", "Small table or the whole garden, morning meeting or a night round the fire. Tell us the occasion and we will shape the space around it.")}
    <div class="ecards" data-reveal-group>{cards}
    </div>
  </div>
  {FENCE}
</section>""")

    spaces = "".join(f"""
      <article class="space" data-reveal>
        <div class="space-media">{img(s, sizes="(min-width: 960px) 62vw, 92vw")}</div>
        <div class="space-body">
          <span class="space-no">0{i + 1} / 0{len(SPACES)}</span>
          <h3>{t}</h3>
          <p>{d}</p>
          <ul class="space-tags">{''.join(f'<li>{esc(x)}</li>' for x in tags)}</ul>
        </div>
      </article>""" for i, (s, t, d, tags) in enumerate(SPACES))
    out.append(f"""
<section class="section theme-night spaces on-dark">
  {AMBIENT}
  <div class="container">
    {section_head("The spaces", "One garden, <em>five corners.</em>", "Book the part of the garden that suits the occasion, or take it all.")}
    <div class="spaces-grid" data-reveal-group>{spaces}
    </div>
  </div>
</section>""")

    out.append(f"""
<section class="section theme-day filmed has-fence">
  {DAPPLE}
  <div class="container filmed-grid">
    <figure class="frame frame-wide" data-clip data-speed="-0.04">{img("event-panel", sizes="(min-width: 960px) 52vw, 92vw")}
      <figcaption>A panel discussion recorded on the lawn</figcaption></figure>
    <div class="filmed-copy">
      {eyebrow("On camera")}
      <h2 class="display display-lg" data-split>A set that <em>dresses itself.</em></h2>
      <p class="lede" data-reveal>Panel discussions have been recorded on these lawns. Dappled shade, green lawn and a bamboo backdrop look good on any camera, with power on hand and space for the crew.</p>
      <a class="btn btn-dark" href="{wa('Hello Mianzi Food Garden, I would like to ask about filming or a launch at the garden.')}" target="_blank" rel="noopener" data-reveal>{icon("whatsapp")}Ask about a shoot or launch</a>
    </div>
  </div>
  {FENCE}
</section>""")

    facilities = [
        ("tree", "Open lawns in the shade", "Room to seat a crowd together, under wide trees that keep the afternoon cool."),
        ("fire", "Fire pits", "Canopied fire pits, with chairs and benches drawn round, lit as the evening comes in."),
        ("lantern", "Lantern-lit after dark", "Bamboo lantern posts, wall lamps and trees traced in coloured light."),
        ("utensils", "Grill & bar on site", "Choma, chicken, sides and cold drinks served straight to your guests."),
        ("plug", "Power around the garden", "Sockets along the bamboo walls for sound, screens and cameras."),
        ("car", "Parking on site", "A shaded car park, so your guests arrive and leave easily."),
    ]
    flist = "".join(f'<li data-reveal><span class="fac-ic">{icon(ic)}</span><div><h3>{esc(t)}</h3><p>{d}</p></div></li>'
                    for ic, t, d in facilities)
    out.append(f"""
<section class="section theme-night facilities on-dark">
  {AMBIENT}
  <div class="lantern-field" aria-hidden="true"></div>
  <div class="container fac-grid">
    <div class="fac-art">
      <figure class="frame frame-a" data-clip data-speed="-0.04">{img("night-circle", sizes="(min-width: 960px) 36vw, 86vw")}</figure>
      <figure class="frame frame-b" data-clip data-speed="0.08">{img("event-sound-tall", sizes="(min-width: 960px) 20vw, 46vw")}</figure>
    </div>
    <div>
      {eyebrow("What the garden gives you")}
      <h2 class="display display-lg" data-split>Everything in place, <em>before you arrive.</em></h2>
      <ul class="fac-list" data-reveal-group>{flist}</ul>
    </div>
  </div>
</section>""")

    options = "".join(f"<option>{esc(t)}</option>" for _, t, _ in F.EVENT_TYPES) + "<option>Something else</option>"
    out.append(f"""
<section class="section theme-paper enquire has-fence" id="enquire">
  <div class="container enquire-grid">
    <div class="steps">
      {eyebrow("How booking works")}
      <h2 class="display display-lg" data-split>Three messages <em>and you are set.</em></h2>
      <ol class="step-list" data-reveal-group>
        <li data-reveal><span class="step-no">1</span><div><h3>Tell us the plan</h3><p>The date, roughly how many guests, and what you are celebrating.</p></div></li>
        <li data-reveal><span class="step-no">2</span><div><h3>We shape it with you</h3><p>Which part of the garden, the food and drinks, the fire pits, the screen. Come and walk the space if you like.</p></div></li>
        <li data-reveal><span class="step-no">3</span><div><h3>Confirm and arrive</h3><p>We have it set up and the grill going when your guests walk in.</p></div></li>
      </ol>
    </div>
    <form class="enquiry" data-enquiry novalidate data-reveal>
      <div class="enquiry-head">
        <h2 class="enquiry-title">Plan your event</h2>
        <p>Fill this in and it opens WhatsApp with your message ready to send.</p>
      </div>
      <div class="field"><label for="f-name">Your name</label><input id="f-name" name="name" autocomplete="name" required></div>
      <div class="field"><label for="f-phone">Phone</label><input id="f-phone" name="phone" type="tel" autocomplete="tel" inputmode="tel" placeholder="07XX XXX XXX" required></div>
      <div class="field-row">
        <div class="field"><label for="f-date">Date</label><input id="f-date" name="date" type="date" required></div>
        <div class="field"><label for="f-guests">Guests</label><input id="f-guests" name="guests" type="number" min="1" inputmode="numeric" placeholder="e.g. 40" required></div>
      </div>
      <div class="field"><label for="f-type">Occasion</label><select id="f-type" name="type">{options}</select></div>
      <div class="field"><label for="f-notes">Anything else <span class="opt">(optional)</span></label><textarea id="f-notes" name="notes" rows="3" placeholder="Time, food, the fire pits, the screen…"></textarea></div>
      <p class="form-error" data-form-error role="alert" hidden></p>
      <button class="btn btn-ember btn-block" type="submit">{icon("whatsapp")}Send on WhatsApp</button>
      <p class="enquiry-alt">Prefer email? <a href="mailto:{esc(val(F.EMAIL))}?subject={quote_plus('Event enquiry')}" data-enquiry-mail>Send it by email instead</a></p>
    </form>
  </div>
  {FENCE}
</section>""")
    out.append(cta_band("Your guests, <em>our garden.</em>",
                        "Message us with a date and a headcount, and we will take it from there."))
    out.append("</main>")
    out.append(footer())
    return "".join(out)


# ===========================================================================
# Gallery
# ===========================================================================

def page_gallery():
    out = [head("gallery", f"Gallery · The garden by day and by night · {F.NAME}, Embu",
                "Photos of the bamboo-walled garden in Embu: shaded lawns in the afternoon, fire pits, lanterns and "
                "coloured light after dark, the grill, and events on the lawn.",
                ),
           header("gallery"), '<main id="main">']
    out.append(page_hero(None, "Gallery", "Daylight <em>to firelight.</em>",
                         f"{len(GALLERY)} photographs from one garden, taken from noon to late.", art="dusk"))
    filters = [("all", "All"), ("day", "Day"), ("night", "Night"), ("events", "Events")]
    counts = {t: sum(1 for s in GALLERY if PHOTOS[s]["tag"] == t) for t, _ in filters[1:]}
    counts["all"] = len(GALLERY)
    chips = "".join(f'<button type="button" class="chip-btn" data-filter="{t}" aria-pressed="{str(t == "all").lower()}">'
                    f'{l}<span class="chip-count">{counts[t]}</span></button>' for t, l in filters)
    cells = "".join(
        f"""<figure class="g-cell" data-tag="{PHOTOS[s]['tag']}" data-reveal>
        <button type="button" class="g-open" data-index="{i}"><span class="sr-only">Open photo: </span>
          {img(s, sizes="(min-width: 1100px) 30vw, (min-width: 640px) 45vw, 92vw")}
          <span class="g-zoom" aria-hidden="true">{icon("expand")}</span>
        </button>
      </figure>""" for i, s in enumerate(GALLERY))
    data = json.dumps([dict(src=f"img/{s}-{MEDIA[s]['widths'][-1]}.webp", alt=PHOTOS[s]["alt"],
                            w=MEDIA[s]["w"], h=MEDIA[s]["h"]) for s in GALLERY], ensure_ascii=False)
    out.append(f"""
<section class="section theme-night gallery-page" id="all">
  {AMBIENT}
  <span id="night" class="anchor" aria-hidden="true"></span><span id="day" class="anchor" aria-hidden="true"></span>
  <div class="container">
    <div class="g-toolbar" role="toolbar" aria-label="Filter photos" data-reveal>{chips}</div>
    <div class="g-grid" data-gallery>{cells}
    </div>
  </div>
  <script type="application/json" id="gallery-data">{data}</script>
</section>
<section class="section theme-day film">
  <div class="container film-grid">
    <div class="film-copy">
      {eyebrow("Walk the garden")}
      <h2 class="display display-lg" data-split>The lawn, <em>on film.</em></h2>
      <p class="lede" data-reveal>A slow walk across the lawn on a bright afternoon. This is what is waiting on the other side of the bamboo.</p>
    </div>
    <div class="film-frame" data-reveal>
      <div class="film-screen">
        <video data-film muted loop playsinline preload="none" poster="{FILM['poster']}" width="{FILM['w']}" height="{FILM['h']}" aria-label="A walk across the garden lawn in the afternoon">
          <source src="{FILM['mp4']}" type="video/mp4">
        </video>
        <button class="film-toggle" type="button" data-film-toggle aria-label="Play the film">{icon("play", "ic ic-play")}{icon("pause", "ic ic-pause")}</button>
      </div>
      <div class="film-post film-post-l" aria-hidden="true"></div>
      <div class="film-post film-post-r" aria-hidden="true"></div>
    </div>
  </div>
</section>
<dialog class="lightbox" data-lightbox aria-label="Photo viewer">
  <div class="lb-stage"><img class="lb-img" src="data:image/gif;base64,R0lGODlhAQABAAAAACH5BAEKAAEALAAAAAABAAEAAAICTAEAOw==" width="1" height="1" alt="" data-lb-img></div>
  <p class="lb-caption" data-lb-caption></p>
  <p class="lb-count" data-lb-count></p>
  <button class="lb-btn lb-close" type="button" data-lb-close aria-label="Close">{icon("close")}</button>
  <button class="lb-btn lb-prev" type="button" data-lb-prev aria-label="Previous photo">{icon("chev-l")}</button>
  <button class="lb-btn lb-next" type="button" data-lb-next aria-label="Next photo">{icon("chev-r")}</button>
</dialog>""")
    out.append(cta_band("Better <em>in person.</em>",
                        "Photos only get you so far. Come and find a table under the trees."))
    out.append("</main>")
    out.append(footer())
    return "".join(out)


# ===========================================================================
# Visit
# ===========================================================================

FAQS = [
    ("Where exactly are you?",
     "In Embu County, a short drive out of Embu town. Search “Mianzi Food Garden” in Google Maps, or enter the "
     f"plus code <strong>{F.PLUS_CODE}</strong> in Maps or a taxi app: it drops you at the gate. The map above has the pin."),
    ("Do I need to book?",
     "Walk in any time we are open. For a group, or a table by the fire on a busy night, message us on WhatsApp and we will hold one for you."),
    ("Is it indoors or outdoors?",
     "Almost everything is out on the lawn, under the trees. The pool table sits under a bamboo-walled canopy, and the kitchen and bar are under cover."),
    ("Is there parking?",
     "Yes. There is a shaded car park on site, so you can drive straight in."),
    ("Is the garden lit at night?",
     "It is. Bamboo lantern posts stand across the lawn, lamps run along the bamboo walls, and several trees are traced in coloured light."),
    ("Do you show football?",
     "The big matches go up on a screen out on the lawn, with the fire pits lit beside you. Message us to check what is showing."),
    ("Can I hire the garden for an event?",
     "Yes: birthdays, team days, church and fellowship gatherings, panels, launches and shoots. See Events &amp; hire, or message us with your date and numbers."),
    ("Is there power for a laptop, screen or sound?",
     "There are sockets along the bamboo walls. Tell us what you are bringing and we will point you to the nearest one."),
    ("Is there a pool table?",
     "There is, under the bamboo canopy and lit for night play."),
    ("Can I ask what is on the grill today?",
     "Please do. Send us a WhatsApp and we will tell you what is on the fire."),
]


def page_visit():
    out = [head("visit", f"Visit · Hours, map & directions in Embu · {F.NAME}",
                "Find Mianzi Food Garden in Embu County: live map, plus code CGW4+C7 Embu, opening hours and "
                "parking. Book a table or ask about events on WhatsApp.",
                preload_img("day-tables")),
           header("visit"), '<main id="main">']
    out.append(page_hero("day-tables", "Visit us", "Karibu <em>Mianzi.</em>",
                         "Hours, directions and the quickest way to reach us. The gate is open; the shade is free.",
                         f'<a class="btn btn-ember" href="{wa(WA_BOOK)}" target="_blank" rel="noopener" data-book>{icon("whatsapp")}Book a table</a>'
                         f'<a class="btn btn-ghost" href="{directions_href()}" target="_blank" rel="noopener">{icon("route")}Get directions</a>'))
    out.append(visit_cards())
    faq = "".join(f"""
      <details class="faq" data-reveal>
        <summary><span>{q}</span>{icon("chev-d")}</summary>
        <div class="faq-body"><p>{a}</p></div>
      </details>""" for q, a in FAQS)
    out.append(f"""
<section class="section theme-night getting-here on-dark" id="getting-here">
  {AMBIENT}
  <div class="lantern-field" aria-hidden="true"></div>
  <div class="container">
    <div class="gh-grid">
      <div>
        {eyebrow("Getting here")}
        <h2 class="display display-lg" data-split>Drive in, <em>park in the shade.</em></h2>
        <p class="lede" data-reveal>{pend(F.DIRECTIONS, "DIRECTIONS")}</p>
        <dl class="wayfind" data-reveal>
          <div><dt>{icon("pin")}Area</dt><dd>{pend(F.AREA, "AREA")}, {F.COUNTY}</dd></div>
          <div><dt>{icon("route")}Plus code</dt><dd><span class="map-code">{F.PLUS_CODE}</span>
            <button class="copy-btn" type="button" data-copy="{F.PLUS_CODE}" aria-label="Copy the plus code {F.PLUS_CODE}"><span data-copy-label>Copy</span></button></dd></div>
          <div><dt>{icon("car")}Parking</dt><dd>Shaded, on site</dd></div>
        </dl>
        <p class="wayfind-note" data-reveal>Paste the plus code into Google Maps or a taxi app and it drops you at the gate.</p>
      </div>
      <figure class="frame frame-tall gh-photo" data-clip data-speed="-0.05">{img("parking", sizes="(min-width: 960px) 40vw, 92vw")}
        <figcaption>The car park, under the trees</figcaption></figure>
    </div>
    {map_stage()}
  </div>
</section>
<section class="section theme-day faqs has-fence">
  {DAPPLE}
  <div class="container faq-grid">
    <div>
      {eyebrow("Good to know")}
      <h2 class="display display-lg" data-split>Questions, <em>answered.</em></h2>
      <p class="lede" data-reveal>Anything else, just ask. We reply on WhatsApp.</p>
      <a class="btn btn-dark" href="{wa('Hello Mianzi Food Garden, I have a question.')}" target="_blank" rel="noopener" data-reveal>{icon("whatsapp")}Ask us</a>
    </div>
    <div class="faq-list">{faq}
    </div>
  </div>
  {FENCE}
</section>""")
    out.append(cta_band())
    out.append("</main>")
    out.append(footer())
    return "".join(out)


# ===========================================================================
# Brand sheet (noindex; options in preview, the chosen identity in release)
# ===========================================================================

def page_brand():
    h = head("brand", f"Brand sheet · {F.NAME}", "Logo, wordmark, colour and type for Mianzi Food Garden.")
    h = h.replace('<link rel="canonical"', '<meta name="robots" content="noindex, nofollow">\n<link rel="canonical"', 1)
    out = [h, header("brand"), '<main id="main">']
    marks_shown = list(brand.MARKS) if not LOGO_FIXED else [D.DEFAULT_LOGO]
    pals_shown = list(D.PALETTES) if not RELEASE else [D.DEFAULT_PALETTE]
    intro = ("The identity in use: mark, wordmark, colour and type." if RELEASE else
             f"The Garden Seal is the chosen mark. {len(D.PALETTES)} complete palettes remain to choose from: pick one "
             "with the buttons and the whole site switches with you." if LOGO_FIXED else
             f"{len(brand.MARKS)} logo concepts and {len(D.PALETTES)} complete palettes. Pick one of each with the buttons; the whole site "
             "switches with you, and the choice is remembered on this device.")
    out.append(f"""<section class="page-hero page-hero-art theme-night" data-hero>
  <div class="page-hero-media hero-art hero-art-ember" aria-hidden="true"><span class="hero-art-dots"></span></div>
  <div class="container page-hero-inner">
    <p class="eyebrow" data-reveal>{DOTS}Brand sheet</p>
    <h1 class="display display-xl" data-split>Bamboo, <em>leaf &amp; ember.</em></h1>
    <p class="lede" data-reveal>{intro}</p>
  </div>
</section>""")

    cards = []
    for k in marks_shown:
        m = brand.MARKS[k]
        use = (f'<button type="button" class="btn btn-dark btn-sm" data-set-logo="{k}">Use this mark</button>' if not LOGO_FIXED else "")
        cards.append(f"""
      <article class="bs-mark" data-mark-card="{k}" data-reveal>
        <div class="bs-stage"><div class="bs-dark on-dark">{mark(k)}</div><div class="bs-light">{mark(k)}</div></div>
        <div class="bs-lockup on-dark">{mark(k)}<div>{WORDMARK}<small>Food Garden</small></div>
          <div class="bs-icons"><span>{mark(k)}</span><span>{mark(k)}</span></div></div>
        <div class="bs-info"><h3>{esc(m['name'])}</h3><p>{esc(m['note'])}</p>{use}</div>
      </article>""")
    out.append(f"""
<section class="section theme-day">
  <div class="container">
    {section_head("The mark", f"{len(brand.MARKS)} ways to say <em>Mianzi.</em>" if not LOGO_FIXED else "The <em>mark.</em>",
                  "Each concept shown on night and on cream, in the full lockup, and at app-icon and favicon size.")}
    <div class="bs-marks">{''.join(cards)}</div>
  </div>
</section>
<section class="section theme-paper">
  <div class="container">
    {section_head("The wordmark", "Cut from Fraunces, <em>dotted with leaves.</em>")}
    <div class="bs-wordmark on-dark" data-reveal>{WORDMARK}
      <p>Set in Fraunces at weight 520, optical size 110. Both i's lose their dots to small leaves, in ember: the bamboo and the fire in one word.</p></div>
  </div>
</section>""")

    pcards = []
    for k in pals_shown:
        p = D.PALETTES[k]
        chips = "".join(f'<span><i style="background:{p[c]}"></i>{n}<br>{p[c]}</span>' for c, n in
                        (("night", "Night"), ("forest", "Forest"), ("gold", "Gold"), ("ember", "Ember"), ("cream", "Cream"), ("ink", "Ink")))
        use = (f'<button type="button" class="btn btn-ember btn-sm" data-set-palette="{k}">Use this palette</button>' if not RELEASE else "")
        pcards.append(f"""
      <article class="bs-pal pal-{k}" data-pal-card="{k}" data-reveal>
        <div class="bs-pal-hero on-dark">
          <div class="bs-lock">{mark()}{WORDMARK}</div>
          <h3>Fire, lanterns<br><em>&amp; nyama choma.</em></h3>
          <span class="btn btn-ember">{icon("whatsapp")}Book a table</span>
        </div>
        <div class="bs-pal-body">
          <h4>{esc(p['name'])}</h4>
          <p>{esc(p['mood'])}</p>
          <div class="bs-chips">{chips}</div>
          {use}
        </div>
      </article>""")
    out.append(f"""
<section class="section theme-day">
  <div class="container">
    {section_head("Colour", "Four complete <em>palettes.</em>" if not RELEASE else "The <em>palette.</em>",
                  "Every surface, line, text tone and button on the site comes from one of these. Each is checked for contrast: body text and links on cream, gold on night, and the white button label.")}
    <div class="bs-pals">{''.join(pcards)}</div>
  </div>
</section>
<section class="section theme-paper">
  <div class="container">
    {section_head("Type", "Two families, <em>two voices.</em>")}
    <div class="bs-type">
      <div data-reveal><p class="eyebrow">Display · Fraunces</p><p class="big">Long lunches <em>in the shade.</em></p><p>A soft, warm serif with an italic that carries the brand's accent. Headlines, dish names, prices.</p></div>
      <div data-reveal><p class="eyebrow">Text · DM Sans</p><p class="sans">Book a table on WhatsApp</p><p>Clean and friendly at small sizes. Body text, buttons, labels and the tracked small capitals.</p></div>
    </div>
  </div>
</section>
<section class="section theme-day">
  <div class="container bs-share">
    <div>{eyebrow("In the wild")}<h2 class="display display-lg" data-split>How a shared link <em>looks.</em></h2>
      <p class="lede" data-reveal>Every page shares with this card on WhatsApp, Facebook and X, drawn from the mark, the wordmark and the fire-pit photograph.</p></div>
    <div class="bs-bubble" data-reveal><img src="img/og.jpg" width="1200" height="630" alt="The share card: the Mianzi mark and wordmark over the fire pit at night" loading="lazy">
      <div><strong>{F.NAME} · Garden grill, bar &amp; events under the trees</strong><small>{esc(val(F.DOMAIN))}</small></div></div>
  </div>
</section>""")
    out.append("</main>")
    out.append(footer())
    return "".join(out)


# ===========================================================================
# Photo credits (noindex): the attribution CC BY-SA asks for
# ===========================================================================

def page_credits():
    h = head("credits", f"Photo credits · {F.NAME}", "Credits and licences for the photographs on this site.")
    h = h.replace('<link rel="canonical"', '<meta name="robots" content="noindex">\n<link rel="canonical"', 1)
    out = [h, header("credits"), '<main id="main">']
    out.append(page_hero(None, "Credits", "Photo <em>credits.</em>",
                         "Who took the pictures, and the licences they are used under.", art="grove"))
    rows = "".join(
        f"""<tr><td>{img(sl, sizes="96px", cls="cr-thumb")}</td><td><strong>{esc(PHOTOS[sl]['alt'])}</strong></td>
        <td>{esc(PHOTOS[sl]['stock']['author'])}, via <a href="{esc(PHOTOS[sl]['stock']['page'])}" target="_blank" rel="noopener">{esc(PHOTOS[sl]['stock']['site'])}</a></td>
        <td><a href="{esc(PHOTOS[sl]['stock']['licence_url'])}" target="_blank" rel="noopener">{esc(PHOTOS[sl]['stock']['licence'])}</a></td></tr>"""
        for sl in sorted((k for k, v in PHOTOS.items() if v.get("stock")), key=lambda k: PHOTOS[k]["stock"]["site"]))
    out.append(f"""
<section class="section theme-day credits">
  <div class="container">
    <div class="credits-copy">
      <p class="lede">Photographs of the garden, the lawns, the fire pits and our events are our own. The food photographs are stock photography, used under the licences below; they show dishes like ours rather than our own plates, and will be replaced as we photograph the kitchen.</p>
      <p>Wikimedia Commons images have been resized, cropped and re-encoded for the web. Images under CC BY-SA 4.0 are shared, as changed, under the same licence.</p>
    </div>
    <div class="credits-table-wrap">
      <table class="credits-table">
        <thead><tr><th><span class="sr-only">Photo</span></th><th>Shows</th><th>Photographer &amp; source</th><th>Licence</th></tr></thead>
        <tbody>{rows}</tbody>
      </table>
    </div>
  </div>
</section>""")
    out.append("</main>")
    out.append(footer())
    return "".join(out)


# ===========================================================================
# 404
# ===========================================================================

def page_404():
    # Root-absolute paths: this page is served for any missing URL, at any depth.
    h = head("404", f"Page not found · {F.NAME}", "This path leads into the bamboo.")
    h = h.replace('<head>', '<head>\n<base href="/">', 1).replace(
        '<link rel="canonical"', '<meta name="robots" content="noindex">\n<link rel="canonical"', 1)
    out = [h, header("404"), '<main id="main">']
    out.append(f"""
<section class="page-hero page-hero-full page-hero-art theme-night" data-hero>
  <div class="page-hero-media hero-art hero-art-grove" aria-hidden="true"><span class="hero-art-dots"></span></div>
  {AMBIENT}
  <div class="container page-hero-inner center">
    <p class="eyebrow">{DOTS}404 · Not found</p>
    <h1 class="display display-xl" data-split>This path leads <em>into the bamboo.</em></h1>
    <p class="lede">The page you were after is not here. The garden is, though.</p>
    <div class="cta-row center">
      <a class="btn btn-ember" href="./">Back to the garden{icon("arrow")}</a>
      <a class="btn btn-ghost" href="menu">See the menu</a>
    </div>
  </div>
</section>""")
    out.append("</main>")
    out.append(footer())
    return "".join(out)


# ===========================================================================
# Files
# ===========================================================================

def write(rel, text):
    p = os.path.join(OUT, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    if rel.endswith(".html"):
        text = finalise(text)
    with open(p, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    return rel, len(text.encode("utf-8"))


def main():
    # Generated assets first: the pages stamp their hashes.
    written = [write("css/palettes.css", D.palettes_css() + brand.logo_css()), write("img/fence.svg", brand.fence_svg())]
    pages = {
        "index.html": page_home(),
        "menu.html": page_menu(),
        "events.html": page_events(),
        "gallery.html": page_gallery(),
        "visit.html": page_visit(),
        "brand.html": page_brand(),
        "credits.html": page_credits(),
        "404.html": page_404(),
    }
    written += [write(k, v) for k, v in pages.items()]

    today = datetime.date.today().isoformat()
    urls = [("", "1.0"), ("menu", "0.9"), ("events", "0.9"), ("visit", "0.8"), ("gallery", "0.7")]
    sm = "".join(f"  <url><loc>{F.site_url(u)}</loc><lastmod>{today}</lastmod><priority>{p}</priority></url>\n"
                 for u, p in urls)
    written.append(write("sitemap.xml", f'<?xml version="1.0" encoding="UTF-8"?>\n'
                         f'<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{sm}</urlset>\n'))
    tpl = open(os.path.join(HERE, "htaccess.conf"), encoding="utf-8").read()
    written.append(write(".htaccess", tpl.replace("{CSP}", csp())))
    rules = ("Allow: /\nDisallow: /brand\nDisallow: /credits" if RELEASE
             else "Disallow: /   # preview build: placeholder facts, not for search engines")
    written.append(write("robots.txt", f"User-agent: *\n{rules}\n\nSitemap: {F.site_url('sitemap.xml')}\n"))
    written.append(write("site.webmanifest", json.dumps({
        "name": F.NAME, "short_name": F.SHORT, "start_url": "./", "display": "standalone",
        "background_color": PAL["night"], "theme_color": PAL["night"],
        "icons": [{"src": "img/icon-192.png", "sizes": "192x192", "type": "image/png"},
                  {"src": "img/icon-512.png", "sizes": "512x512", "type": "image/png"}],
    }, indent=2) + "\n"))

    mode = "DRY RELEASE" if DRY else "RELEASE" if RELEASE else "preview"
    print(f"  {mode} build -> {os.path.relpath(OUT, ROOT)}/   palette '{D.DEFAULT_PALETTE}', logo '{D.DEFAULT_LOGO}'")
    for rel, n in written:
        print(f"    {rel:20s} {n / 1024:6.1f} KB")
    if not RELEASE:
        print(f"  {len(F.pending_items())} facts pending (listed in the Design panel)")


if __name__ == "__main__":
    main()
