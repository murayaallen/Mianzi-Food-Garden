"""Festive-season posters: one programme, four backgrounds.

    python posters/posters.py            # -> posters/out/script/*.png (2160 x 2700, 4:5) + posters/out/sheet-script.jpg
                                         #    and, when every check passes, posters/final/*.jpg

Single source of truth is PROGRAMME below plus build/facts.py (name, phone, place).
verify() runs on import: a programme out of order or overlapping, a range that spans two
months, or a phone number that differs from facts.py stops the build. Weekdays are worked
out from the dates, never typed.
Rendering is headless Edge over CDP (posters/render.cjs), then check() reads the
rendered layout back: nothing off the canvas, no text wider than its column, the brand
big enough, the panel clear of the title and the band, no decoration over the words.

Redesign 15/12/2026 (client): brand lockup big and bold, the seal drawn with a plate under
the bamboo (brand.py "sealp", posters only), a see-through programme card, three entries
instead of seven, and the small print (offer line, plus code, kicker, panel header) removed.
"""
import ast
import datetime as dt
import json
import subprocess
import sys
from html import escape as esc
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / "build"))
import facts as F          # noqa: E402
import brand               # noqa: E402
import decorations         # noqa: E402

# ---------------------------------------------------------------------------
# The information (same on all four)
# ---------------------------------------------------------------------------
PROGRAMME = [   # (first day, last day or None, title, line under it)
    (dt.date(2026, 12, 20), dt.date(2026, 12, 24), "Good Food & Music", "Celebrating the year together"),
    (dt.date(2026, 12, 25), None, "Christmas Day", "Celebrations & fireworks"),
    (dt.date(2026, 12, 31), None, "New Year’s Eve", "Countdown & New Year fireworks"),
]
HEADLINER = None   # e.g. "Live: <artist> · Blend by <DJ>" once the client confirms who plays
PHONE = F.PHONE
PLACE = f"{F.AREA}, {F.COUNTY}"
BOOK = "Book on WhatsApp or call"
SIGN_OFF = "Bring the whole family."

VARIANTS = [   # (slug, photo, object-position, accent tint over the photo[, options])
    # Poster 4 is mirrored: the guest (and the blur patch over their face in the original)
    # moves behind the programme, and the fire pit comes into the open side. The card is
    # see-through now, so a soft dark veil sits on the grey patch (x y in poster px).
    ("poster-1-pool", "background 1.jpeg", "62% 50%", "rgba(120, 20, 20, .28)"),
    ("poster-2-garden", "background 2.jpeg", "58% 45%", "rgba(30, 60, 20, .30)"),
    ("poster-3-lights", "background 3.jpeg", "72% 55%", "rgba(90, 40, 10, .22)"),
    ("poster-4-fire", "background 4.jpeg", "68% 62%", "rgba(110, 15, 15, .20)", dict(flip=True, veil=(510, 726))),
]
FINAL_NAMES = {"poster-1-pool": "Pool", "poster-2-garden": "Garden",
               "poster-3-lights": "Garden Lights", "poster-4-fire": "Fire Pit"}

WD = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")
MON = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")


def verify():
    prev = None
    for first, last, title, line in PROGRAMME:
        assert title.strip() and line.strip(), first
        if last:
            assert last > first, f"{first}: range ends before it starts"
            assert (last.year, last.month) == (first.year, first.month), f"{first}: a range must stay in one month"
        if prev:
            assert first > prev, f"{first}: programme out of order or overlapping"
        prev = last or first
    assert PHONE == "+254 725 967 235" and str(PHONE) == str(F.PHONE), "phone differs from facts.py"
    assert "Pending" not in type(F.AREA).__name__ and "Pending" not in type(F.COUNTY).__name__
    for _, photo, *_ in VARIANTS:
        assert (ROOT / photo).exists(), photo
    assert set(FINAL_NAMES) == {v[0] for v in VARIANTS}


verify()


# ---------------------------------------------------------------------------
# Pieces
# ---------------------------------------------------------------------------
def _icons():
    """ICONS from build.py, read as a literal. Only that block is parsed: build.py itself
    needs Python 3.12 (f-strings), the posters run on 3.11 too."""
    src = (ROOT / "build" / "build.py").read_text(encoding="utf-8")
    i = src.find("\nICONS = {")
    j = src.find("\n}", i)
    if i < 0 or j < 0:
        raise SystemExit("ICONS not found in build.py")
    return ast.literal_eval(src[i + len("\nICONS = "):j + 2])


ICONS = _icons()


def icon(name, cls="ic"):
    return (f'<svg class="{cls}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" '
            f'stroke-linecap="round" stroke-linejoin="round">{ICONS[name]}</svg>')


def sprite():
    """The site's sprite (for the wordmark), with a stroke hook so the poster can set it bolder."""
    s = (ROOT / "site" / "index.html").read_text(encoding="utf-8")
    i = s.index('<svg class="sprite"')
    j = s.index("</svg>", s.index('<symbol id="wm"')) + 6
    plain = '<path style="fill:var(--wm-fill)"'
    assert plain in s[i:j], "wordmark path not found in the site sprite"
    return s[i:j].replace(plain, '<path style="fill:var(--wm-fill);stroke:var(--wm-fill);'
                                 'stroke-width:var(--wm-bold,0);stroke-linejoin:round"')


def seal():
    """The Garden Seal with the plate (brand.py "sealp"), coloured by --mk-c/-l/-e."""
    return f'<svg class="mk" viewBox="0 0 64 64" aria-hidden="true">{brand._symbol_body("sealp")}</svg>'


def when(first, last):
    if last:
        return f"{first.day}–{last.day}", f"{WD[first.weekday()]}–{WD[last.weekday()]} · {MON[first.month - 1]}"
    return str(first.day), f"{WD[first.weekday()]} · {MON[first.month - 1]}"


def programme_rows():
    rows = []
    for first, last, title, line in PROGRAMME:
        num, label = when(first, last)
        rows.append(f'''<li class="row">
  <span class="when"><b>{num}</b><span>{esc(label)}</span></span>
  <span class="what"><strong>{esc(title)}</strong><span>{esc(line)}</span></span>
</li>''')
    return "".join(rows)


DECO = "../deco/"     # relative to posters/_html/
FONTS = "../fonts/"
BAND = 196            # height of the bottom band
CLUSTER_W = 330       # the silver cluster on the band (1400 x 851 source); clear of the 760 px card


def decor():
    """Real decorations (posters/decorations.py): fir garland and corner, fairy lights draped
    over them when the client's file is on this machine, two red baubles on gold threads,
    the silver cluster on the band."""
    def hang(x, top, width, tilt, flip=False):
        h = round(width * 978 / 700)
        fl = " scaleX(-1)" if flip else ""
        return (f'<i class="thread" style="left:{x - 1}px;top:36px;height:{top - 32}px"></i>'
                f'<img class="deco bauble" src="{DECO}red-bauble.png" alt="" '
                f'style="left:{x - width / 2:.0f}px;top:{top}px;width:{width}px;height:{h}px;transform:rotate({tilt}deg){fl}">')
    fairy = (f'<img class="deco fairy" src="{DECO}fairy-lights.png" alt="">'
             if (HERE / "deco" / "fairy-lights.png").exists() else "")
    cluster_h = round(CLUSTER_W * 851 / 1400)
    return f"""<img class="deco garland" src="{DECO}fir-garland.png" alt="">
  <img class="deco corner" src="{DECO}fir-corner.png" alt="">
  {fairy}
  {hang(866, 168, 122, -4)}
  {hang(1002, 300, 88, 5, flip=True)}
  <img class="deco cluster" src="{DECO}silver-cluster.png" alt="" style="top:{1350 - BAND - cluster_h + 12}px;width:{CLUSTER_W}px">"""


# ---------------------------------------------------------------------------
# Type system: Great Vibes + Montserrat (SIL OFL, posters/fonts/). Chosen 15/12/2026 over
# Classic (Playfair Display) and Engraved (Cinzel + Cormorant), which were dropped.
# ---------------------------------------------------------------------------
def face(family, file, weight="400", style="normal"):
    return (f"@font-face {{ font-family: '{family}'; src: url('{FONTS}{file.replace('[', '%5B').replace(']', '%5D')}') "
            f"format('truetype'); font-weight: {weight}; font-style: {style}; }}")


FONT_SETS = {
    "script": dict(
        label="Bold Script — Great Vibes + Montserrat",
        need=["Great Vibes", "Montserrat"],
        faces=[face("Great Vibes", "GreatVibes-Regular.ttf"),
               face("Montserrat", "Montserrat[wght].ttf", "100 900")],
        css="""
:root { --sans: 'Montserrat'; --script: 'Great Vibes'; }
.head .sub { font: 700 32px/1 var(--sans); letter-spacing: .37em; text-transform: uppercase; }
.festive { font: 400 188px/.98 var(--script); margin-left: -8px; padding: 0 40px 0 8px; }
.season { margin-top: -8px; font: 500 52px/1 var(--sans); letter-spacing: .52em; text-transform: uppercase; }
.when b { font: 500 60px/1 var(--sans); letter-spacing: -.01em; }
.when span { font: 700 18px/1 var(--sans); letter-spacing: .14em; text-transform: uppercase; }
.what strong { font: 700 42px/1.05 var(--sans); }
.what span { font: 500 25px/1.2 var(--sans); }
.headliner { font: 600 24px/1.2 var(--sans); }
.c-text small { font: 700 19px/1 var(--sans); letter-spacing: .16em; text-transform: uppercase; }
.c-text strong { font: 500 58px/1 var(--sans); letter-spacing: .01em; }
.where .pin { font: 600 30px/1.1 var(--sans); }
.where .fam { font: 400 46px/1 var(--script); }
"""),
}

CSS = r"""
:root { --night:#0B130E; --gold:#D8B46A; --gold-2:#C39A4E; --gold-pale:#EBD9AE; --ember:#E8692B; --ember-2:#F59A4A; --cream:#F6F0E4;
  --hair: rgba(216,180,106,.5); --hair-soft: rgba(216,180,106,.2);
  --lift: 0 2px 12px rgba(0,0,0,.85), 0 1px 3px rgba(0,0,0,.7); }
* { box-sizing: border-box; margin: 0; padding: 0; }
html, body { width: 2160px; height: 2700px; overflow: hidden; background: var(--night); }
.sprite { position: absolute; width: 0; height: 0; overflow: hidden; }   /* inline, it adds a line box above the poster */
.poster { zoom: 2; position: relative; width: 1080px; height: 1350px; overflow: hidden;
  font-family: var(--sans), sans-serif; color: var(--cream); background: var(--night);
  font-variant-numeric: lining-nums; -webkit-font-smoothing: antialiased; }
.photo { position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; filter: saturate(1.06) contrast(1.05); }
.tint { position: absolute; inset: 0; mix-blend-mode: multiply; }
/* Lighter than before: dark at the top for the brand and title, then the photo shows through
   behind the programme. The words carry their own shadow (--lift) instead. */
.shade { position: absolute; inset: 0;
  background:
    linear-gradient(90deg, rgba(8,14,10,.62) 0%, rgba(8,14,10,.44) 40%, rgba(8,14,10,.16) 66%, rgba(8,14,10,.04) 84%, rgba(8,14,10,.16) 100%),
    linear-gradient(180deg, rgba(8,14,10,.86) 0%, rgba(8,14,10,.5) 22%, rgba(8,14,10,0) 40%, rgba(8,14,10,0) 72%, rgba(8,14,10,.7) 88%); }
.glow { position: absolute; inset: 0; mix-blend-mode: screen;
  background: radial-gradient(ellipse 55% 38% at 80% 28%, rgba(232,105,43,.18), transparent 70%); }
.frame { position: absolute; inset: 22px; border: 1px solid rgba(216,180,106,.6); pointer-events: none; z-index: 5; }
.frame::after { content: ""; position: absolute; inset: 5px; border: 1px solid rgba(216,180,106,.22); }
.deco { position: absolute; display: block; pointer-events: none; }
.garland { left: 0; top: -12px; width: 1080px; filter: brightness(.92) saturate(1.05) drop-shadow(0 10px 18px rgba(0,0,0,.55)); }
.corner { right: 0; top: 0; width: 520px; filter: drop-shadow(-8px 12px 22px rgba(0,0,0,.6)); }
.thread { position: absolute; width: 2px; background: linear-gradient(180deg, #8A6A2C, #E9C97F); box-shadow: 0 0 4px rgba(0,0,0,.6); }
.bauble { filter: drop-shadow(0 14px 18px rgba(0,0,0,.6)); transform-origin: 50% 0; }
.fairy { left: 0; top: -14px; width: 1080px; mix-blend-mode: screen; }
.cluster { right: -18px; z-index: 3; filter: drop-shadow(0 16px 20px rgba(0,0,0,.65)); }
.veil { position: absolute; inset: 0; pointer-events: none;
  background: radial-gradient(ellipse 125px 140px at var(--vx) var(--vy), rgba(6,10,8,.8), rgba(6,10,8,.55) 45%, rgba(6,10,8,0) 100%); }

/* brand: big seal, bold wordmark, a dark pool behind so the garland never eats it */
.head { position: absolute; left: 60px; top: 84px; z-index: 4; display: flex; align-items: center; gap: 26px; }
.head::before { content: ""; position: absolute; z-index: -1; left: -120px; top: -110px; right: -160px; bottom: -90px;
  background: radial-gradient(closest-side, rgba(6,11,8,.82), rgba(6,11,8,.55) 55%, rgba(6,11,8,0)); }
.head .mk { width: 200px; height: 200px; flex: none; border-radius: 50%;
  background: radial-gradient(closest-side, rgba(8,14,10,.92) 93%, rgba(8,14,10,0) 100%);
  --mk-c: var(--gold); --mk-l: var(--gold-pale); --mk-e: var(--ember);
  filter: drop-shadow(0 8px 18px rgba(0,0,0,.6)); }
.head .wm-wrap { display: flex; flex-direction: column; align-items: flex-start; }
.head .wordmark { height: 126px; width: auto; aspect-ratio: 5510.25/1731.38; overflow: visible;
  --wm-fill: var(--cream); --wm-leaf: var(--ember); --wm-bold: 34;
  filter: drop-shadow(0 4px 14px rgba(0,0,0,.7)); }
.head .sub { margin-top: 8px; margin-left: 6px; color: var(--gold); text-shadow: var(--lift); white-space: nowrap; }

/* title: one left edge */
.title { position: absolute; left: 72px; top: 326px; z-index: 3; }
.festive { display: block; width: max-content;
  background: linear-gradient(180deg, #FFF1C9 0%, #EBCB7E 42%, #B98A35 100%); -webkit-background-clip: text; background-clip: text; color: transparent;
  filter: drop-shadow(0 6px 18px rgba(0,0,0,.6)); }
.season { display: block; color: var(--cream); text-shadow: 0 6px 24px rgba(0,0,0,.6), 0 1px 3px rgba(0,0,0,.5); white-space: nowrap; }

/* programme: a see-through card, the words lifted by shadow */
.panel { position: absolute; left: 60px; top: 584px; width: 700px; padding: 6px 30px; z-index: 2;
  background: linear-gradient(180deg, rgba(8,14,10,.30), rgba(8,14,10,.20));
  border: 1px solid rgba(216,180,106,.7); }
.panel::after { content: ""; position: absolute; inset: 5px; border: 1px solid rgba(216,180,106,.25); pointer-events: none; }
.rows { list-style: none; }
.row { display: grid; grid-template-columns: 184px minmax(0,1fr); column-gap: 24px; align-items: center; padding: 24px 0; }
.row + .row { border-top: 1px solid rgba(216,180,106,.38); }
.when, .what { text-shadow: var(--lift); }
.when b { display: block; color: #F2CF86; white-space: nowrap; }
.when span { display: block; margin-top: 10px; color: var(--gold-pale); white-space: nowrap; }
.what strong { display: block; color: var(--cream); white-space: nowrap; }
.what span { display: block; margin-top: 10px; color: #F3E6C4; white-space: nowrap; }
.headliner { padding: 14px 0 12px; border-top: 1px solid rgba(216,180,106,.38); text-align: center; color: var(--gold-pale); text-shadow: var(--lift); }

/* band: booking and place, nothing smaller than 19 px */
.band { position: absolute; left: 0; right: 0; bottom: 0; height: 196px;
  background: linear-gradient(180deg, #0C150F, #070D09); border-top: 1px solid rgba(216,180,106,.7); }
.band::before { content: ""; position: absolute; left: 0; right: 0; top: 5px; height: 1px; background: rgba(216,180,106,.22); }
.band-body { position: absolute; inset: 0; padding: 0 70px 12px; display: flex; align-items: center; }
.b-grid { flex: 1; display: grid; grid-template-columns: minmax(0,1fr) 1px auto; column-gap: 34px; align-items: center; }
.b-rule { align-self: stretch; background: linear-gradient(180deg, transparent, var(--hair) 18%, var(--hair) 82%, transparent); }
.c-text small { display: flex; align-items: center; gap: 12px; color: var(--gold); margin-bottom: 16px; white-space: nowrap; }
.c-text small .ic { width: 26px; height: 26px; flex: none; }
.c-text strong { display: block; color: var(--cream); white-space: nowrap; text-shadow: 0 4px 18px rgba(0,0,0,.5); }
.c-text strong em { font-style: normal; color: var(--gold); }
.where .pin { display: flex; align-items: center; gap: 10px; color: var(--cream); white-space: nowrap; }
.where .pin .ic { width: 32px; height: 32px; color: var(--gold); flex: none; }
.where .fam { margin-top: 14px; color: var(--gold); white-space: nowrap; }
"""


def page(slug, photo, pos, tint, fset, opts=None):
    opts = opts or {}
    flip = opts.get("flip")
    veil = (f'<div class="veil" style="--vx:{opts["veil"][0]}px;--vy:{opts["veil"][1]}px"></div>'
            if opts.get("veil") else "")
    head = f'<p class="headliner">{esc(HEADLINER)}</p>' if HEADLINER else ""
    fs = FONT_SETS[fset]
    style = "\n".join(fs["faces"]) + CSS + fs["css"]
    return f"""<!doctype html><html lang="en-GB"><head><meta charset="utf-8"><title>{slug} · {fset}</title><style>{style}</style></head>
<body>{sprite()}
<div class="poster" data-poster>
  <img class="photo" src="../../{photo.replace(' ', '%20')}" style="object-position:{pos}{";transform:scaleX(-1)" if flip else ""}" alt="">
  <div class="tint" style="background:{tint}"></div>
  <div class="shade"></div><div class="glow"></div>{veil}
  {decor()}
  <div class="head">{seal()}
    <div class="wm-wrap"><svg class="wordmark" viewBox="0 0 5510.25 1731.38"><use href="#wm"/></svg><span class="sub">Food Garden</span></div></div>
  <div class="title" data-fit>
    <span class="festive">Festive</span>
    <span class="season">Season</span>
  </div>
  <section class="panel" data-panel>
    <ol class="rows">{programme_rows()}</ol>{head}
  </section>
  <div class="band" data-band>
    <div class="band-body">
      <div class="b-grid">
        <div class="c-text"><small>{icon("whatsapp")}{icon("phone")}{esc(BOOK)}</small>
          <strong><em>+254</em> {esc(PHONE.replace("+254 ", ""))}</strong></div>
        <i class="b-rule"></i>
        <div class="where">
          <span class="pin">{icon("pin")}{esc(PLACE)}</span>
          <p class="fam">{esc(SIGN_OFF)}</p>
        </div>
      </div>
    </div>
  </div>
  <div class="frame"></div>
</div>
</body></html>"""


CHECK_JS = r"""(async () => {
  await document.fonts.ready;
  await Promise.all([...document.images].map(i => i.complete ? 0 : new Promise(r => { i.onload = i.onerror = r; })));
  const P = document.querySelector('[data-poster]').getBoundingClientRect();
  if (Math.abs(P.top) > .5 || Math.abs(P.left) > .5) throw new Error('poster is offset on the canvas: ' + P.top + ',' + P.left);
  const box = (s) => document.querySelector(s).getBoundingClientRect();
  const ink = (el) => { const r = document.createRange(); r.selectNodeContents(el); return r.getBoundingClientRect(); };
  const hit = (A, B) => !(A.right < B.left || A.left > B.right || A.bottom < B.top || A.top > B.bottom);
  const out = { problems: [] };
  for (const el of document.querySelectorAll('.poster *')) {
    if (el.closest('svg') || el.matches('.photo,.tint,.shade,.glow,.frame,.band,.band-body')) continue;
    const r = el.getBoundingClientRect(); if (!r.width) continue;
    if (r.left < P.left + 40 || r.right > P.right - 40 || r.top < P.top || r.bottom > P.bottom - 30)
      if (el.textContent.trim()) out.problems.push('outside safe area: ' + el.className + ' ' + el.textContent.trim().slice(0, 30));
    if (el.scrollWidth > el.clientWidth + 1 && getComputedStyle(el).overflow !== 'visible') out.problems.push('clipped: ' + el.className + ' ' + el.textContent.trim().slice(0, 30));
  }
  // Lines are nowrap and overflow visibly, so compare the ink with the column it sits in.
  for (const el of document.querySelectorAll('.when > *, .what > *, .c-text small, .c-text strong, .where .pin, .where .fam'))
    if (ink(el).right > el.getBoundingClientRect().right + 1) out.problems.push('wider than its column: ' + el.textContent.trim().slice(0, 30));
  const pa = box('[data-panel]'), bd = box('[data-band]'), ti = box('[data-fit]'), hd = box('.head');
  if (pa.bottom > bd.top - 12) out.problems.push(`panel (${Math.round(pa.bottom)}) runs into the band (${Math.round(bd.top)})`);
  if (ti.bottom > pa.top - 8) out.problems.push(`title (${Math.round(ti.bottom)}) runs into the panel (${Math.round(pa.top)})`);
  if (hd.bottom > ink(document.querySelector('.festive')).top) out.problems.push('the brand runs into the title');
  const wm = box('.head .wordmark'), mk = box('.head .mk');
  if (wm.height < P.height * .08 || mk.height < P.height * .12) out.problems.push('the brand is smaller than the brief (wordmark 8%, seal 12% of the height)');
  for (const s of ['.festive', '.season', '.head .wm-wrap', '.head .mk'])
    for (const b of document.querySelectorAll('.bauble'))
      if (hit(ink(document.querySelector(s)), b.getBoundingClientRect())) out.problems.push('a bauble covers ' + s);
  const cl = box('.cluster');
  if (hit(cl, ink(document.querySelector('.where .pin'))) || hit(cl, ink(document.querySelector('.where .fam')))) out.problems.push('silver cluster covers the location text');
  if (hit(cl, pa)) out.problems.push('silver cluster covers the programme');
  out.fonts = [...document.fonts].filter(f => f.status === 'loaded').map(f => f.family.replace(/["']/g, '') + ' ' + f.style).filter((v, i, a) => a.indexOf(v) === i);
  out.text = document.querySelector('[data-poster]').innerText.replace(/\s+/g, ' ');
  return out;
})()"""


def sheet(pngs, dest, cols, width=540):
    """Contact sheet: the posters side by side, scaled to `width` each."""
    from PIL import Image
    ims = [Image.open(p).convert("RGB") for p in pngs]
    h = round(width * ims[0].height / ims[0].width)
    gap = 24
    rows = -(-len(ims) // cols)
    out = Image.new("RGB", (cols * width + (cols + 1) * gap, rows * h + (rows + 1) * gap), (20, 24, 21))
    for k, im in enumerate(ims):
        out.paste(im.resize((width, h), Image.LANCZOS), (gap + (k % cols) * (width + gap), gap + (k // cols) * (h + gap)))
    out.save(dest, quality=90)
    return dest


def export(pngs):
    """posters/final/: the 2160 x 2700 JPG (print, WhatsApp) and a 1080 x 1350 copy (Instagram/Facebook)."""
    from PIL import Image
    final = HERE / "final"
    final.mkdir(exist_ok=True)
    for n, ((slug, *_), png) in enumerate(zip(VARIANTS, pngs), 1):
        base = f"Mianzi Festive Season {n} - {FINAL_NAMES[slug]}"
        im = Image.open(png).convert("RGB")
        im.save(final / f"{base}.jpg", quality=92, optimize=True, dpi=(300, 300))
        im.resize((1080, 1350), Image.LANCZOS).save(final / f"{base} (1080x1350).jpg", quality=90, optimize=True)
    return final


def main(sets):
    html_dir, out_dir = HERE / "_html", HERE / "out"
    html_dir.mkdir(exist_ok=True)
    (html_dir / "check.js").write_text(CHECK_JS, encoding="utf-8")
    if decorations.stale():
        print('decorations:', ', '.join(decorations.build()))
    if not decorations.have_fairy_lights():
        print("note: no fairy lights on this machine (see decorations.LOCAL_ONLY); building without them")
    need = ([PHONE, PLACE, "Food Garden", "Festive", "Season", BOOK]
            + [t for _, _, t, line in PROGRAMME] + [line for *_, line in PROGRAMME]
            + [when(a, b)[0] for a, b, *_ in PROGRAMME])
    failed = False
    for fset in sets:
        print(f"\n{FONT_SETS[fset]['label']}")
        (out_dir / fset).mkdir(parents=True, exist_ok=True)
        pngs = []
        for slug, photo, pos, tint, *opts in VARIANTS:
            h = html_dir / f"{fset}-{slug}.html"
            h.write_text(page(slug, photo, pos, tint, fset, opts[0] if opts else None), encoding="utf-8")
            png = out_dir / fset / f"{slug}.png"
            r = subprocess.run(["node", str(HERE / "render.cjs"), str(h), str(png), str(html_dir / "check.js")],
                               capture_output=True, text=True, encoding="utf-8")   # node writes UTF-8; Windows would guess cp1252
            if r.returncode:
                raise SystemExit(r.stderr)
            rep = json.loads(r.stdout)
            probs = rep["problems"] + [f"missing on poster: {m}" for m in need if m.lower() not in rep["text"].lower()]
            probs += [f"{f} did not load" for f in FONT_SETS[fset]["need"] if not any(x.startswith(f) for x in rep["fonts"])]
            failed |= bool(probs)
            pngs.append(png)
            print(f"  {slug:18} {'OK' if not probs else 'PROBLEMS'}  fonts: {', '.join(rep['fonts'])}")
            for p in probs:
                print("     ", p)
        sheet(pngs, out_dir / f"sheet-{fset}.jpg", cols=4)
        if fset == "script" and not failed and "--no-export" not in sys.argv:
            print("final:", export(pngs))
    if failed:
        raise SystemExit("poster check failed")


if __name__ == "__main__":
    pick = [a for a in sys.argv[1:] if not a.startswith("--")] or list(FONT_SETS)
    bad = [p for p in pick if p not in FONT_SETS]
    if bad:
        raise SystemExit(f"unknown type system {bad}; choose from {list(FONT_SETS)}")
    main(pick)
