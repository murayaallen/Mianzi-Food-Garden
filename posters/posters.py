"""Festive-season posters: one schedule, four backgrounds.

    python posters/posters.py            # -> posters/out/script/*.png (2160 x 2700, 4:5) + posters/out/sheet-script.jpg

Single source of truth is SCHEDULE below plus build/facts.py (name, phone, place).
verify() runs on import: a weekday that does not match its date, a schedule out of
order, or a phone number that differs from facts.py stops the build.
Rendering is headless Edge over CDP (posters/render.cjs), then check() reads the
rendered layout back: nothing off the canvas, no clipped text, panel clear of the band.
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
import decorations         # noqa: E402

# ---------------------------------------------------------------------------
# The information (same on all four)
# ---------------------------------------------------------------------------
YEAR_LINE = "Christmas · Crossover · New Year"
SCHEDULE = [   # (date, weekday as printed, event)
    (dt.date(2026, 12, 20), "Sun", "Mugithi Night"),
    (dt.date(2026, 12, 24), "Thu", "Christmas Eve"),
    (dt.date(2026, 12, 25), "Fri", "Christmas Party"),
    (dt.date(2026, 12, 26), "Sat", "Boxing Day"),
    (dt.date(2026, 12, 27), "Sun", "Mugithi Sunday"),
    (dt.date(2026, 12, 31), "Thu", "Crossover Night"),
    (dt.date(2027, 1, 1), "Fri", "New Year Party"),
]
HIGHLIGHT = {dt.date(2026, 12, 25), dt.date(2026, 12, 31)}   # starred rows
HEADLINER = None   # e.g. "Live: <artist> · Blend by <DJ>" once the client confirms who plays
OFFER = ["Nyama choma", "Fire pits", "Cold drinks", "Pool"]
PHONE = F.PHONE
PLACE = f"{F.AREA}, {F.COUNTY}"
PLUS = F.PLUS_CODE

VARIANTS = [   # (slug, photo, object-position, accent tint over the photo[, "flip"])
    # Poster 4 is mirrored: the guest (and the blur patch over their face in the original)
    # moves behind the schedule panel, and the fire pit comes into the open side.
    ("poster-1-pool", "background 1.jpeg", "62% 50%", "rgba(120, 20, 20, .28)"),
    ("poster-2-garden", "background 2.jpeg", "58% 45%", "rgba(30, 60, 20, .30)"),
    ("poster-3-lights", "background 3.jpeg", "72% 55%", "rgba(90, 40, 10, .22)"),
    ("poster-4-fire", "background 4.jpeg", "68% 62%", "rgba(110, 15, 15, .20)", "flip"),
]


def verify():
    for d, wd, ev in SCHEDULE:
        assert d.strftime("%a") == wd, f"{d}: printed {wd}, calendar says {d.strftime('%a')}"
        assert ev.strip(), d
    ds = [d for d, _, _ in SCHEDULE]
    assert ds == sorted(ds) and len(set(ds)) == len(ds), "schedule out of order or duplicated"
    assert HIGHLIGHT <= set(ds), "highlighted date not in the schedule"
    assert PHONE == "+254 725 967 235" and str(PHONE) == str(F.PHONE), "phone differs from facts.py"
    assert "Pending" not in type(F.AREA).__name__ and "Pending" not in type(F.PLUS_CODE).__name__
    for _, photo, *_ in VARIANTS:
        assert (ROOT / photo).exists(), photo


verify()


# ---------------------------------------------------------------------------
# Pieces
# ---------------------------------------------------------------------------
def _icons():
    src = (ROOT / "build" / "build.py").read_text(encoding="utf-8")
    for node in ast.parse(src).body:
        if isinstance(node, ast.Assign) and getattr(node.targets[0], "id", "") == "ICONS":
            return ast.literal_eval(node.value)
    raise SystemExit("ICONS not found in build.py")


ICONS = _icons()


def icon(name, cls="ic"):
    return (f'<svg class="{cls}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" '
            f'stroke-linecap="round" stroke-linejoin="round">{ICONS[name]}</svg>')


def sprite():
    s = (ROOT / "site" / "index.html").read_text(encoding="utf-8")
    i = s.index('<svg class="sprite"')
    j = s.index("</svg>", s.index('<symbol id="wm"')) + 6
    return s[i:j]



def schedule_rows():
    rows = []
    for d, wd, ev in SCHEDULE:
        hl = d in HIGHLIGHT
        rows.append(f'''<li class="row{' hl' if hl else ''}">
  <span class="date"><b>{d.day}</b><span><em>{wd}</em><em>{d.strftime("%b")}</em></span></span>
  <span class="ev">{esc(ev)}</span><i class="{'mark' if hl else ''}"></i>
</li>''')
    return "".join(rows)


DECO = "../deco/"     # relative to posters/_html/
FONTS = "../fonts/"


def decor():
    """Real decorations (posters/decorations.py): fir garland and corner, fairy lights draped
    over them, two red baubles on gold threads, the silver cluster on the band."""
    def hang(x, top, width, tilt, flip=False):
        h = round(width * 978 / 700)
        fl = " scaleX(-1)" if flip else ""
        return (f'<i class="thread" style="left:{x - 1}px;top:36px;height:{top - 32}px"></i>'
                f'<img class="deco bauble" src="{DECO}red-bauble.png" alt="" '
                f'style="left:{x - width / 2:.0f}px;top:{top}px;width:{width}px;height:{h}px;transform:rotate({tilt}deg){fl}">')
    return f"""<img class="deco garland" src="{DECO}fir-garland.png" alt="">
  <img class="deco corner" src="{DECO}fir-corner.png" alt="">
  <img class="deco fairy" src="{DECO}fairy-lights.png" alt="">
  {hang(866, 168, 122, -4)}
  {hang(1002, 300, 88, 5, flip=True)}
  <img class="deco cluster" src="{DECO}silver-cluster.png" alt="" style="top:{1350 - BAND - 252}px">"""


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
:root { --sans: 'Montserrat'; --serif: 'Montserrat'; --num: 'Montserrat'; }
.festive { font: 400 214px/.98 'Great Vibes'; margin-left: -8px; padding: 0 40px 0 8px; }
.season { margin-top: -10px; font: 300 56px/1 var(--sans); letter-spacing: .56em; text-transform: uppercase; }
.at { margin-top: 26px; font: 500 16px/1.2 var(--sans); letter-spacing: .26em; text-transform: uppercase; }
.at b { font-weight: 700; }
.ev { font: 500 29px/1 var(--sans); letter-spacing: .01em; }
.date b { font: 300 42px/1 var(--num); }
.c-text strong { font: 500 50px/1 var(--sans); letter-spacing: .01em; }
.where .pin { font: 600 25px/1.1 var(--sans); }
.where .fam { margin-top: 4px; font: 400 36px/1 'Great Vibes'; letter-spacing: 0; }
.p-head em { font: 500 14px/1 var(--sans); letter-spacing: .2em; text-transform: uppercase; }
"""),
}

BAND = 220   # height of the bottom band

CSS = r"""
:root { --night:#0B130E; --gold:#D8B46A; --gold-2:#C39A4E; --gold-pale:#EBD9AE; --ember:#E8692B; --ember-2:#F59A4A; --cream:#F6F0E4;
  --hair: rgba(216,180,106,.5); --hair-soft: rgba(216,180,106,.2); }
* { box-sizing: border-box; margin: 0; padding: 0; }
html, body { width: 2160px; height: 2700px; overflow: hidden; background: var(--night); }
.sprite { position: absolute; width: 0; height: 0; overflow: hidden; }   /* inline, it adds a line box above the poster */
.poster { zoom: 2; position: relative; width: 1080px; height: 1350px; overflow: hidden;
  font-family: var(--sans), sans-serif; color: var(--cream); background: var(--night);
  font-variant-numeric: lining-nums; -webkit-font-smoothing: antialiased; }
.photo { position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; filter: saturate(1.06) contrast(1.05); }
.tint { position: absolute; inset: 0; mix-blend-mode: multiply; }
.shade { position: absolute; inset: 0;
  background:
    linear-gradient(90deg, rgba(8,14,10,.95) 0%, rgba(8,14,10,.88) 40%, rgba(8,14,10,.45) 66%, rgba(8,14,10,.14) 84%, rgba(8,14,10,.3) 100%),
    linear-gradient(180deg, rgba(8,14,10,.72) 0%, rgba(8,14,10,0) 22%, rgba(8,14,10,0) 60%, rgba(8,14,10,.9) 84%); }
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
.cluster { right: -18px; width: 430px; z-index: 3; filter: drop-shadow(0 16px 20px rgba(0,0,0,.65)); }

/* brand */
.head { position: absolute; left: 72px; top: 112px; display: flex; align-items: center; gap: 16px; }
.head .mk { width: 70px; height: 70px; --mk-c: var(--gold); --mk-l: var(--gold-pale); --mk-e: var(--ember); --mk-h: var(--night);
  filter: drop-shadow(0 6px 14px rgba(0,0,0,.5)); }
.head .wm-wrap { display: flex; flex-direction: column; }
.head .wordmark { height: 42px; width: auto; aspect-ratio: 5510.25/1731.38; --wm-fill: var(--cream); --wm-leaf: var(--ember); overflow: visible; }
.head .sub { margin-top: 7px; margin-left: 2px; font: 600 14px/1 var(--sans); letter-spacing: .46em; text-transform: uppercase; color: var(--gold); }

/* title: one left edge for every line */
.title { position: absolute; left: 72px; top: 222px; width: 720px; }
.kicker { display: flex; align-items: center; gap: 14px; font: 600 17px/1 var(--sans); letter-spacing: .3em; text-transform: uppercase; color: var(--gold); }
.kicker::before { content: ""; width: 44px; height: 1px; background: var(--gold); }
.festive { display: block; margin-top: 18px; padding-right: 24px; width: max-content;
  background: linear-gradient(180deg, #FFF1C9 0%, #EBCB7E 42%, #B98A35 100%); -webkit-background-clip: text; background-clip: text; color: transparent;
  filter: drop-shadow(0 6px 18px rgba(0,0,0,.55)); }
.season { display: block; color: var(--cream); text-shadow: 0 6px 24px rgba(0,0,0,.5); }
.at { margin-top: 22px; display: flex; align-items: center; gap: 16px; color: var(--gold-pale); }
.at::before { content: ""; width: 44px; height: 1px; background: var(--gold); flex: none; }
.at b { font-weight: 600; color: var(--cream); font-style: normal; }

/* schedule */
.panel { position: absolute; left: 60px; top: 612px; width: 600px; padding: 22px 30px 14px;
  background: linear-gradient(180deg, rgba(10,18,13,.8), rgba(7,12,9,.88)); backdrop-filter: blur(6px);
  border: 1px solid var(--hair); box-shadow: 0 30px 60px -20px rgba(0,0,0,.75); }
.panel::after { content: ""; position: absolute; inset: 5px; border: 1px solid var(--hair-soft); pointer-events: none; }
.p-head { display: flex; justify-content: space-between; align-items: baseline; padding-bottom: 12px; border-bottom: 1px solid var(--hair); margin-bottom: 4px; }
.p-head span { font: 600 16px/1 var(--sans); letter-spacing: .28em; text-transform: uppercase; color: var(--gold); }
.p-head em { color: var(--gold-pale); }
.rows { list-style: none; }
.row { position: relative; display: grid; grid-template-columns: 128px minmax(0,1fr) 18px; align-items: center; height: 56px; }
.row + .row { border-top: 1px solid var(--hair-soft); }
.date { display: flex; align-items: center; gap: 12px; }
.date b { color: var(--gold); min-width: 50px; text-align: right; }
.date span { display: flex; flex-direction: column; gap: 4px; }
.date em { font: 700 13px/1 var(--sans); font-style: normal; letter-spacing: .2em; text-transform: uppercase; color: var(--gold-pale); }
.date em + em { color: rgba(235,217,174,.55); font-weight: 600; }
.ev { color: var(--cream); white-space: nowrap; overflow: hidden; }
.row.hl { background: linear-gradient(90deg, rgba(216,180,106,.16), rgba(216,180,106,.02) 90%); margin: 0 -24px; padding: 0 24px; }
.row.hl .ev { color: #FFE6B5; }
.row.hl .date b { color: #F2CF86; }
.mark { justify-self: end; width: 9px; height: 9px; transform: rotate(45deg); background: var(--ember-2); box-shadow: 0 0 10px rgba(245,154,74,.7); }
.headliner { margin-top: 10px; text-align: center; font: italic 500 22px/1.2 var(--serif); color: var(--gold-pale); }

/* band */
.band { position: absolute; left: 0; right: 0; bottom: 0; height: 220px;
  background: linear-gradient(180deg, #0C150F, #070D09); border-top: 1px solid rgba(216,180,106,.7); }
.band::before { content: ""; position: absolute; left: 0; right: 0; top: 5px; height: 1px; background: rgba(216,180,106,.22); }
.band-body { position: absolute; inset: 0; padding: 30px 72px 0; }
.offer { display: flex; align-items: center; gap: 18px; font: 600 15px/1 var(--sans); letter-spacing: .24em; text-transform: uppercase; color: var(--gold-pale); }
.offer span { display: inline-flex; align-items: center; gap: 18px; }
.offer span + span::before { content: ""; width: 6px; height: 6px; transform: rotate(45deg); background: var(--gold); }
.b-grid { margin-top: 24px; display: grid; grid-template-columns: minmax(0,1fr) 1px auto; gap: 40px; align-items: center; }
.b-rule { align-self: stretch; background: linear-gradient(180deg, transparent, var(--hair) 18%, var(--hair) 82%, transparent); }
.c-text small { display: flex; align-items: center; gap: 12px; font: 600 15px/1 var(--sans); letter-spacing: .22em; text-transform: uppercase; color: var(--gold); margin-bottom: 14px; }
.c-text small .ic { width: 20px; height: 20px; }
.c-text strong { display: block; color: var(--cream); white-space: nowrap; text-shadow: 0 4px 18px rgba(0,0,0,.5); }
.c-text strong em { font-style: normal; color: var(--gold); }
.where { text-align: left; }
.where .pin { display: flex; align-items: center; gap: 10px; color: var(--cream); }
.where .pin .ic { width: 24px; height: 24px; color: var(--gold); flex: none; }
.where p { margin-top: 10px; font: 500 15px/1.45 var(--sans); color: rgba(235,217,174,.75); letter-spacing: .05em; }
.where .fam { margin-top: 10px; color: var(--gold); }
"""


def page(slug, photo, pos, tint, fset, flip=None):
    offer = "".join(f"<span>{esc(o)}</span>" for o in OFFER)
    head = f'<p class="headliner">{esc(HEADLINER)}</p>' if HEADLINER else ""
    fs = FONT_SETS[fset]
    style = "\n".join(fs["faces"]) + CSS + fs["css"]
    return f"""<!doctype html><html lang="en-GB"><head><meta charset="utf-8"><title>{slug} · {fset}</title><style>{style}</style></head>
<body>{sprite()}
<div class="poster" data-poster>
  <img class="photo" src="../../{photo.replace(' ', '%20')}" style="object-position:{pos}{";transform:scaleX(-1)" if flip else ""}" alt="">
  <div class="tint" style="background:{tint}"></div>
  <div class="shade"></div><div class="glow"></div>
  {decor()}
  <div class="head"><svg class="mk" viewBox="0 0 64 64"><use href="#mk-seal"/></svg>
    <div class="wm-wrap"><svg class="wordmark" viewBox="0 0 5510.25 1731.38"><use href="#wm"/></svg><span class="sub">Food Garden</span></div></div>
  <div class="title" data-fit>
    <span class="kicker">{esc(YEAR_LINE)}</span>
    <span class="festive">Festive</span>
    <span class="season">Season</span>
    <p class="at"><span>under the trees at <b>{esc(F.NAME)}</b></span></p>
  </div>
  <section class="panel" data-panel>
    <div class="p-head"><span>The programme</span><em>Dec {SCHEDULE[0][0].year} – Jan {SCHEDULE[-1][0].year}</em></div>
    <ol class="rows">{schedule_rows()}</ol>{head}
  </section>
  <div class="band" data-band>
    <div class="band-body">
      <div class="offer">{offer}</div>
      <div class="b-grid">
        <div class="c-text"><small>{icon("whatsapp")}{icon("phone")}Book a table · WhatsApp or call</small>
          <strong><em>+254</em> {esc(PHONE.replace("+254 ", ""))}</strong></div>
        <i class="b-rule"></i>
        <div class="where">
          <span class="pin">{icon("pin")}{esc(PLACE)}</span>
          <p>Plus code {esc(PLUS)} · Google Maps</p>
          <p class="fam">Bring the whole family.</p>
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
  const pa = box('[data-panel]'), bd = box('[data-band]'), ti = box('[data-fit]');
  if (pa.bottom > bd.top - 16) out.problems.push(`panel (${Math.round(pa.bottom)}) runs into the band (${Math.round(bd.top)})`);
  if (ti.bottom > pa.top - 8) out.problems.push(`title (${Math.round(ti.bottom)}) runs into the panel (${Math.round(pa.top)})`);
  for (const s of ['.kicker', '.festive', '.season', '.at'])
    for (const b of document.querySelectorAll('.bauble'))
      if (hit(ink(document.querySelector(s)), b.getBoundingClientRect())) out.problems.push('a bauble covers ' + s);
  if (hit(box('.cluster'), ink(document.querySelector('.where')))) out.problems.push('silver cluster covers the location text');
  if (hit(box('.cluster'), pa)) out.problems.push('silver cluster covers the schedule');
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


def main(sets):
    html_dir, out_dir = HERE / "_html", HERE / "out"
    html_dir.mkdir(exist_ok=True)
    (html_dir / "check.js").write_text(CHECK_JS, encoding="utf-8")
    if decorations.stale():
        print('decorations:', ', '.join(decorations.build()))
    need = [F.NAME, PHONE, PLUS] + [ev for _, _, ev in SCHEDULE] + [str(d.day) for d, _, _ in SCHEDULE]
    failed = False
    for fset in sets:
        print(f"\n{FONT_SETS[fset]['label']}")
        (out_dir / fset).mkdir(parents=True, exist_ok=True)
        pngs = []
        for slug, photo, pos, tint, *flip in VARIANTS:
            h = html_dir / f"{fset}-{slug}.html"
            h.write_text(page(slug, photo, pos, tint, fset, flip=flip and flip[0]), encoding="utf-8")
            png = out_dir / fset / f"{slug}.png"
            r = subprocess.run(["node", str(HERE / "render.cjs"), str(h), str(png), str(html_dir / "check.js")],
                               capture_output=True, text=True)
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
    if failed:
        raise SystemExit("poster check failed")


if __name__ == "__main__":
    pick = sys.argv[1:] or list(FONT_SETS)
    bad = [p for p in pick if p not in FONT_SETS]
    if bad:
        raise SystemExit(f"unknown type system {bad}; choose from {list(FONT_SETS)}")
    main(pick)
