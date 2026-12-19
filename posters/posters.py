"""Festive-season posters: one programme, four backgrounds.

    python posters/posters.py            # -> posters/out/script/*.png (2160 x 2700, 4:5) + posters/out/sheet-script.jpg
                                         #    and, when every check passes, posters/final/*.jpg
    python posters/posters.py --iterations   # the four layout iterations -> posters/out/iterations/ (no export)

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
19/12/2026 (client): what runs all season (music, pool, food with the menu) and two special
events (Christmas Eve and New Year's Eve fireworks).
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
# Client's brief, 19/12/2026: what runs all season, then the special events.
SEASON_LABEL = "Throughout the festive season"
ALL_SEASON = [("music", "Great music"), ("cue", "Competitive games"), ("utensils", "Your favourite food")]
FARE = ["Goat ribs", "Nyama choma", "Kienyeji chicken", "Soup"]   # printed under "Your favourite food"
EVENTS_LABEL = "Special events"
PROGRAMME = [   # (first day, last day or None, title, line under it)
    (dt.date(2026, 12, 24), None, "Christmas Eve", "Midnight fireworks display"),
    (dt.date(2026, 12, 25), None, "Christmas Day", "Christmas in the garden"),
    (dt.date(2026, 12, 31), None, "New Year’s Eve", "Fireworks display"),
]
HEADLINER = None   # e.g. "Live: <artist> · Blend by <DJ>" once the client confirms who plays
PHONE = F.PHONE
PLACE = str(F.AREA)   # client, 19/12/2026: just "Embu", not "Embu, Embu County"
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
    assert FARE and all(f.strip() for f in FARE), "FARE is empty"
    assert all(ic in ICONS for ic, _ in ALL_SEASON), "ALL_SEASON names an icon that does not exist"
    assert PHONE == "+254 725 967 235" and str(PHONE) == str(F.PHONE), "phone differs from facts.py"
    assert "Pending" not in type(F.AREA).__name__ and "Pending" not in type(F.COUNTY).__name__
    for _, photo, *_ in VARIANTS:
        assert (ROOT / photo).exists(), photo
    assert set(FINAL_NAMES) == {v[0] for v in VARIANTS}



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
# A music note (Feather icon set, MIT), drawn in the site's icon style; the site has none.
ICONS["music"] = '<path d="M9 18V5l12-2v13"/><circle cx="6" cy="18" r="3"/><circle cx="18" cy="16" r="3"/>'
verify()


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


BAUBLES = [(866, 168, 122, -4, False), (1002, 300, 88, 5, True)]   # (x, top, width, tilt, flip)


def decor(baubles=BAUBLES, cluster=True):
    """Real decorations (posters/decorations.py): fir garland and corner, fairy lights draped
    over them when the client's file is on this machine, two red baubles on gold threads,
    the silver cluster on the band (layouts that use the full width leave it out)."""
    def hang(x, top, width, tilt, flip=False):
        h = round(width * 978 / 700)
        fl = " scaleX(-1)" if flip else ""
        return (f'<i class="thread" style="left:{x - 1}px;top:36px;height:{top - 32}px"></i>'
                f'<img class="deco bauble" src="{DECO}red-bauble.png" alt="" '
                f'style="left:{x - width / 2:.0f}px;top:{top}px;width:{width}px;height:{h}px;transform:rotate({tilt}deg){fl}">')
    fairy = (f'<img class="deco fairy" src="{DECO}fairy-lights.png" alt="">'
             if (HERE / "deco" / "fairy-lights.png").exists() else "")
    cluster_h = round(CLUSTER_W * 851 / 1400)
    cl = (f'<img class="deco cluster" src="{DECO}silver-cluster.png" alt="" '
          f'style="top:{1350 - BAND - cluster_h + 12}px;width:{CLUSTER_W}px">' if cluster else "")
    return f"""<img class="deco garland" src="{DECO}fir-garland.png" alt="">
  <img class="deco corner" src="{DECO}fir-corner.png" alt="">
  {fairy}
  {"".join(hang(x, t, w, a, flip=f) for x, t, w, a, f in baubles)}
  {cl}"""


# ---------------------------------------------------------------------------
# Layouts: the same information arranged five ways. "ledger" is the card the client has
# seen (and the one exported to final/); the other four are the iterations of 19/12/2026.
# ---------------------------------------------------------------------------
WEEKDAY = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")


def _label(text, extra=""):
    return f'<p class="p-label {extra}"><span>{esc(text)}</span></p>'


def _perks(cls="perks"):
    return (f'<ul class="{cls}">' + "".join(f'<li class="perk-{ic}">{icon(ic)}<span>{esc(t)}</span></li>'
                                            for ic, t in ALL_SEASON) + "</ul>")


def _medals():
    return ('<ul class="medals">' + "".join(f'<li><span class="ring">{icon(ic)}</span><span class="t">{esc(t)}</span></li>'
                                            for ic, t in ALL_SEASON) + "</ul>")


def _fare():
    return f'<p class="fare">{" · ".join(esc(f) for f in FARE)}</p>'


def _events(tag, cls, inner, attrs=""):
    """One element per programme entry; `inner(num, label, title, line, first, last)` fills it."""
    return "".join(f'<{tag} class="{cls}"{attrs}>{inner(*when(a, b), t, x, a, b)}</{tag}>' for a, b, t, x in PROGRAMME)


def _when_what(num, lab, title, line, *_):
    return (f'<span class="when"><b>{num}</b><span>{esc(lab)}</span></span>'
            f'<span class="what"><strong>{esc(title)}</strong><span>{esc(line)}</span></span>')


def panel_ledger(head):
    return f"""<section class="panel" data-panel data-card>
    <div class="allseason">{_label(SEASON_LABEL)}{_perks()}{_fare()}</div>
    {_label(EVENTS_LABEL, "p-label-events")}<ol class="rows">{programme_rows()}</ol>{head}</section>"""


def panel_marquee(head):
    return f"""<section class="panel mq" data-panel data-card>
    {_label(SEASON_LABEL, "c")}{_medals()}{_fare()}
    {_label(EVENTS_LABEL, "c p-label-events")}<ol class="cols">{_events("li", "col", _when_what)}</ol>{head}</section>"""


def panel_timeline(head):
    dot = lambda *a: '<i class="dot"></i>' + _when_what(*a)   # noqa: E731
    return f"""<section class="panel tl" data-panel data-card>
    {_label(SEASON_LABEL)}{_perks("pills")}{_fare()}
    {_label(EVENTS_LABEL, "p-label-events")}<ol class="line">{_events("li", "ev", dot)}</ol>{head}</section>"""


def panel_tiles(head):
    def tile(num, lab, title, line, *_):
        return (f'<span class="when"><b>{num}</b><span>{esc(lab)}</span></span><i class="tick"></i>'
                f'<span class="what"><strong>{esc(title)}</strong><span>{esc(line)}</span></span>')
    return f"""<section class="prog tiles" data-panel>
    {_label(SEASON_LABEL, "c")}<div class="panel as" data-card>{_perks()}{_fare()}</div>
    {_label(EVENTS_LABEL, "c p-label-events")}
    <ol class="tilerow">{_events("li", "tile", tile, " data-card")}</ol>{head}</section>"""


def panel_ribbon(head):
    def row(num, lab, title, line, first, last):
        wk = f"{WD[first.weekday()]}–{WD[last.weekday()]}" if last else WEEKDAY[first.weekday()]
        return (f'<span class="when medal"><b>{num}</b><span>{MON[first.month - 1]}</span></span>'
                f'<span class="what"><em class="wk">{wk}</em><strong>{esc(title)}</strong><span>{esc(line)}</span></span>')
    return f"""<section class="prog rb" data-panel>
    {_label(SEASON_LABEL)}{_perks("ribbon")}{_fare()}
    <div class="panel ev" data-card>{_label(EVENTS_LABEL)}<ol class="rows">{_events("li", "rrow", row)}</ol>{head}</div></section>"""


LAYOUTS = {
    "ledger": dict(label="The current card", panel=panel_ledger, css=""),
    "marquee": dict(label="1 Marquee: centred, three event columns", panel=panel_marquee, cluster=False,
                    baubles=[(104, 214, 92, -5, False), (986, 236, 100, 5, True)], css="""
.head { left: 50%; transform: translateX(-50%); }
.title { left: 60px; right: 60px; top: 320px; text-align: center; }
.festive { margin: 0 auto; padding: 0 24px; }
.season { padding-left: .52em; }
.panel.mq { left: 50px; width: 980px; top: 586px; padding: 18px 30px 20px; text-align: center;
  background: linear-gradient(180deg, rgba(8,14,10,.34), rgba(8,14,10,.22)); }
.p-label.c { justify-content: center; }
.p-label.c::before { content: ""; flex: 1; height: 1px; background: linear-gradient(270deg, rgba(216,180,106,.6), rgba(216,180,106,0)); }
.medals { list-style: none; display: grid; grid-template-columns: repeat(3, minmax(0,1fr)); margin-top: 18px; }
.medals li { display: flex; flex-direction: column; align-items: center; gap: 12px; }
.ring { width: 66px; height: 66px; border-radius: 50%; display: grid; place-items: center; border: 1.5px solid rgba(216,180,106,.9);
  background: rgba(8,14,10,.45); box-shadow: inset 0 0 0 5px rgba(8,14,10,.35), inset 0 0 0 6px rgba(216,180,106,.3), 0 6px 16px rgba(0,0,0,.45); }
.ring .ic { width: 30px; height: 30px; color: var(--gold); filter: drop-shadow(0 2px 6px rgba(0,0,0,.8)); }
.medals .t { font: 700 26px/1.1 var(--sans); color: var(--cream); white-space: nowrap; text-shadow: var(--lift); }
.mq .fare { margin: 16px 0 0; }
.mq .p-label-events { margin-top: 20px; padding-top: 20px; }
.cols { list-style: none; display: grid; grid-template-columns: repeat(3, minmax(0,1fr)); margin-top: 16px; }
.col { display: flex; flex-direction: column; align-items: center; padding: 2px 10px; }
.col + .col { border-left: 1px solid rgba(216,180,106,.38); }
.cols .when b { font-size: 68px; }
.cols .what strong { margin-top: 16px; font-size: 30px; }
.cols .what span { font-size: 23px; }
"""),
    "timeline": dict(label="2 Timeline: pills, a gold line through the events", panel=panel_timeline, css="""
.panel.tl { top: 572px; width: 700px; padding: 20px 30px 12px; border-radius: 26px; }
.panel.tl::after { border-radius: 21px; }
.pills { list-style: none; display: flex; flex-wrap: wrap; gap: 10px 12px; margin-top: 16px; }
.pills li { display: flex; align-items: center; gap: 12px; padding: 8px 22px 8px 16px; border: 1px solid rgba(216,180,106,.75);
  border-radius: 999px; background: rgba(8,14,10,.45); font: 700 26px/1.1 var(--sans); color: var(--cream); white-space: nowrap;
  text-shadow: var(--lift); box-shadow: inset 0 0 0 3px rgba(8,14,10,.3), inset 0 0 0 4px rgba(216,180,106,.18); }
.pills .ic { width: 30px; height: 30px; flex: none; color: var(--gold); filter: drop-shadow(0 2px 6px rgba(0,0,0,.8)); }
.tl .fare { margin: 12px 0 0 8px; }
.tl .p-label-events { margin-top: 16px; padding-top: 16px; }
.line { list-style: none; position: relative; padding-left: 46px; margin-top: 2px; }
.line::before { content: ""; position: absolute; left: 10px; top: 46px; bottom: 46px; width: 2px;
  background: linear-gradient(180deg, var(--gold), rgba(216,180,106,.55)); }
.ev { position: relative; display: grid; grid-template-columns: 136px minmax(0,1fr); column-gap: 18px; align-items: center; padding: 8px 0; }
.dot { position: absolute; left: -46px; top: 50%; width: 24px; height: 24px; margin-top: -12px; border-radius: 50%;
  background: radial-gradient(circle, var(--ember-2) 0 28%, #0B130E 32% 50%, var(--gold) 54%);
  box-shadow: 0 0 0 3px rgba(8,14,10,.55), 0 0 16px rgba(232,105,43,.6); }
.line .when b { font-size: 52px; }
.line .what strong { font-size: 40px; }
"""),
    "tiles": dict(label="3 Date tiles: three event cards across the foot", panel=panel_tiles, cluster=False, two_sizes=True, css="""
/* Client's pick, 19/12/2026. One 960 px column on the brand's left edge: two centred headings
   alike, the season card and the three tiles share both edges, every line on one line. */
.prog { position: absolute; z-index: 2; }
.prog.tiles { left: 60px; width: 960px; top: 592px; }
/* Legibility without hiding the photo (client, 19/12/2026: "some text is not visible", then "now the
   background is barely visible"). Darkness only where the words are: a tight glow behind each heading,
   frosted cards (the photo blurred behind them, lightly tinted), a soft pool behind "Season". */
.tiles { --lift: 0 2px 10px rgba(0,0,0,.95), 0 1px 2px rgba(0,0,0,.9); }
.tiles .p-label.c span { padding: 8px 26px; margin: -8px 0; border-radius: 999px;
  background: radial-gradient(closest-side, rgba(6,11,8,.8), rgba(6,11,8,.62) 65%, rgba(6,11,8,0)); }
.tiles .panel.as, .tile { background: linear-gradient(180deg, rgba(8,14,10,.5), rgba(8,14,10,.42));
  -webkit-backdrop-filter: blur(5px) saturate(.9); backdrop-filter: blur(5px) saturate(.9); }
.title::before { content: ""; position: absolute; z-index: -1; left: -60px; right: -40px; top: 30%; bottom: -24px;
  background: radial-gradient(closest-side, rgba(6,11,8,.5), rgba(6,11,8,.3) 60%, rgba(6,11,8,0)); }
.tiles .p-label.c { justify-content: center; gap: 18px; }
.tiles .p-label.c::before { content: ""; flex: 1; height: 1px; background: linear-gradient(270deg, rgba(216,180,106,.65), rgba(216,180,106,0)); }
.tiles .p-label.c::after { background: linear-gradient(90deg, rgba(216,180,106,.65), rgba(216,180,106,0)); }
.tiles .panel.as { position: relative; left: auto; top: auto; width: auto; margin-top: 12px; padding: 20px 30px 18px; text-align: center; }
.tiles .perks { display: flex; flex-wrap: wrap; justify-content: center; align-items: center; row-gap: 12px; margin: 0; }
.tiles .perks .perk-utensils { flex-basis: 100%; justify-content: center; }
.tiles .perks li { gap: 12px; }
.tiles .perks li:nth-child(2)::before { content: ""; width: 8px; height: 8px; margin: 0 14px; flex: none; transform: rotate(45deg);
  background: var(--ember); box-shadow: 0 0 10px rgba(232,105,43,.6); }
.tiles .perks .ic { width: 28px; height: 28px; }
.tiles .fare { margin: 6px 0 0; text-align: center; }
.tiles > .p-label-events { margin-top: 24px; padding-top: 0; border-top: 0; }
/* Type (client, 19/12/2026): two sizes only. "Festive" and the logo lockup stand apart; every
   other line is --t-s or --t-l, and the difference is carried by gold, weight and capitals. */
.poster { --t-s: 28px; --t-l: 52px; }
.season, .tile .when b, .c-text strong { font-size: var(--t-l); }
.p-label, .tiles .perks li, .fare, .tile .when span, .tile .what strong, .tile .what span,
.c-text small, .where .pin, .where .fam { font-size: var(--t-s); }
.p-label { line-height: 1.1; letter-spacing: .12em; color: #F4D58E; }
.tile .when b { color: #FFE2A0; }
.tile .when span { letter-spacing: .1em; color: #F4D58E; }
.tile .what strong { font-weight: 700; color: var(--cream); }
.tile .what span, .fare { font-weight: 500; color: var(--gold-pale); }
.c-text small { text-transform: none; letter-spacing: .01em; margin-bottom: 12px; }
.where .fam { font-family: var(--sans); font-weight: 600; line-height: 1.1; margin-top: 10px; }
.tilerow { list-style: none; display: grid; grid-template-columns: repeat(3, minmax(0,1fr)); gap: 12px; margin-top: 14px; }
.tile { position: relative; display: flex; flex-direction: column; align-items: center; text-align: center; padding: 20px 26px 22px;
  border: 1px solid rgba(216,180,106,.7); }
.tile::after { content: ""; position: absolute; inset: 5px; border: 1px solid rgba(216,180,106,.25); pointer-events: none; }
.tile .when span { margin-top: 10px; }
.tick { position: relative; width: 120px; height: 1px; margin: 13px 0 13px; background: linear-gradient(90deg, transparent, var(--gold), transparent); }
.tick::after { content: ""; position: absolute; left: 50%; top: -4px; width: 8px; height: 8px; margin-left: -4px; transform: rotate(45deg); background: var(--ember); box-shadow: 0 0 10px rgba(232,105,43,.7); }
.tile .what span { margin-top: 8px; line-height: 1.2; text-wrap: balance; }
"""),
    "ribbon": dict(label="4 Gold ribbon: the season on a ribbon, dates in medals", panel=panel_ribbon, css="""
.prog { position: absolute; z-index: 2; }
.prog.rb { left: 50px; width: 980px; top: 574px; }
.rb > .p-label { margin: 0 10px; }
.ribbon { list-style: none; position: relative; display: flex; justify-content: center; align-items: center; height: 74px; margin-top: 12px; padding: 0 56px;
  background: linear-gradient(180deg, #F6DFA0 0%, #D8B46A 50%, #B4893C 100%);
  clip-path: polygon(0 0, 100% 0, calc(100% - 28px) 50%, 100% 100%, 0 100%, 28px 50%); }
.ribbon::before { content: ""; position: absolute; left: 34px; right: 34px; top: 6px; bottom: 6px; border-top: 1px solid rgba(70,46,10,.4); border-bottom: 1px solid rgba(70,46,10,.4); }
.ribbon li { display: flex; align-items: center; gap: 10px; font: 700 22px/1 var(--sans); color: #1B1408; white-space: nowrap; }
.ribbon li + li::before { content: ""; width: 8px; height: 8px; margin: 0 20px; transform: rotate(45deg); background: #7A2E10; }
.ribbon .ic { width: 28px; height: 28px; flex: none; color: #3A2A0E; }
.rb .fare { margin: 12px 0 0; text-align: center; }
.rb .panel.ev { position: relative; left: auto; top: auto; width: 670px; margin-top: 18px; padding: 16px 30px 6px; }
.rrow { display: grid; grid-template-columns: 86px minmax(0,1fr); column-gap: 24px; align-items: center; padding: 8px 0; }
.rrow + .rrow { border-top: 1px solid rgba(216,180,106,.38); }
.rows { margin-top: 6px; }
.medal { width: 86px; height: 86px; border-radius: 50%; display: flex; flex-direction: column; align-items: center; justify-content: center;
  border: 1.5px solid var(--gold); background: rgba(8,14,10,.45); text-shadow: var(--lift);
  box-shadow: inset 0 0 0 5px rgba(8,14,10,.35), inset 0 0 0 6px rgba(216,180,106,.35), 0 6px 16px rgba(0,0,0,.45); }
.medal b { font-size: 40px; }
.medal span { margin-top: 4px; }
.wk { display: block; margin-bottom: 7px; font: 700 18px/1 var(--sans); font-style: normal; letter-spacing: .18em; text-transform: uppercase; color: var(--gold); text-shadow: var(--lift); }
.rb .what strong { font-size: 36px; }
.rb .what span { font-size: 24px; }
"""),
}
ITERATIONS = ["marquee", "timeline", "tiles", "ribbon"]
DEFAULT_LAYOUT = "tiles"   # client's pick, 19/12/2026; this is the one exported to final/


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
.when b { font: 500 54px/1 var(--sans); letter-spacing: -.01em; }
.when span { font: 700 18px/1 var(--sans); letter-spacing: .14em; text-transform: uppercase; }
.what strong { font: 700 42px/1.05 var(--sans); }
.what span { font: 500 25px/1.2 var(--sans); }
.headliner { font: 600 24px/1.2 var(--sans); }
.p-label { font: 700 19px/1 var(--sans); letter-spacing: .16em; text-transform: uppercase; }
.perks li { font: 700 31px/1.1 var(--sans); }
.fare { font: 500 22px/1.3 var(--sans); }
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
.row { display: grid; grid-template-columns: 184px minmax(0,1fr); column-gap: 24px; align-items: center; padding: 13px 0; }
.row + .row { border-top: 1px solid rgba(216,180,106,.38); }
.when, .what { text-shadow: var(--lift); }
.when b { display: block; color: #F2CF86; white-space: nowrap; }
.when span { display: block; margin-top: 8px; color: var(--gold-pale); white-space: nowrap; }
.what strong { display: block; color: var(--cream); white-space: nowrap; }
.what span { display: block; margin-top: 6px; color: #F3E6C4; text-wrap: balance; }
.allseason { padding: 16px 0 16px; text-shadow: var(--lift); }
.p-label { display: flex; align-items: center; gap: 14px; color: var(--gold); text-shadow: var(--lift); white-space: nowrap; }
.p-label::after { content: ""; flex: 1; height: 1px; background: linear-gradient(90deg, rgba(216,180,106,.6), rgba(216,180,106,0)); }
.p-label-events { padding-top: 16px; border-top: 1px solid rgba(216,180,106,.38); }
.perks { list-style: none; display: grid; grid-template-columns: repeat(2, max-content); column-gap: 36px; row-gap: 14px; margin-top: 14px; }
.perks li { display: flex; align-items: center; gap: 14px; color: var(--cream); white-space: nowrap; }
.perks .ic { width: 32px; height: 32px; flex: none; color: var(--gold); filter: drop-shadow(0 2px 6px rgba(0,0,0,.8)); }
.perks .perk-utensils { grid-column: 1 / -1; }
.fare { margin: 8px 0 0 48px; color: var(--gold-pale); }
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


def page(slug, photo, pos, tint, fset, opts=None, layout="ledger"):
    opts = opts or {}
    lay = LAYOUTS[layout]
    flip = opts.get("flip")
    veil = (f'<div class="veil" style="--vx:{opts["veil"][0]}px;--vy:{opts["veil"][1]}px"></div>'
            if opts.get("veil") else "")
    head = f'<p class="headliner">{esc(HEADLINER)}</p>' if HEADLINER else ""
    fs = FONT_SETS[fset]
    style = "\n".join(fs["faces"]) + CSS + fs["css"] + lay["css"]
    return f"""<!doctype html><html lang="en-GB"><head><meta charset="utf-8"><title>{slug} · {fset}</title><style>{style}</style></head>
<body>{sprite()}
<div class="poster" data-poster{" data-two-sizes" if lay.get("two_sizes") else ""}>
  <img class="photo" src="../../{photo.replace(' ', '%20')}" style="object-position:{pos}{";transform:scaleX(-1)" if flip else ""}" alt="">
  <div class="tint" style="background:{tint}"></div>
  <div class="shade"></div><div class="glow"></div>{veil}
  {decor(lay.get("baubles", BAUBLES), lay.get("cluster", True))}
  <div class="head">{seal()}
    <div class="wm-wrap"><svg class="wordmark" viewBox="0 0 5510.25 1731.38"><use href="#wm"/></svg><span class="sub">Food Garden</span></div></div>
  <div class="title" data-fit>
    <span class="festive">Festive</span>
    <span class="season">Season</span>
  </div>
  {lay["panel"](head)}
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
  for (const el of document.querySelectorAll('.when > *, .what > *, .perks li, .pills li, .ribbon li, .medals .t, .fare, .p-label, .c-text small, .c-text strong, .where .pin, .where .fam'))
    if (ink(el).right > el.getBoundingClientRect().right + 1) out.problems.push('wider than its column: ' + el.textContent.trim().slice(0, 30));
  // Everything in a card keeps clear of its inner rule (5 px in) by at least 20 px.
  const S = P.width / 1080, cards = [...document.querySelectorAll('[data-card]')];
  for (const c of cards) { const cb = c.getBoundingClientRect();
    for (const el of c.querySelectorAll('li, p, .what > *, .when > *')) { const k = ink(el); if (!k.width) continue;
      if (k.right > cb.right - 25 * S || k.left < cb.left + 20 * S) out.problems.push('runs into the card edge: ' + el.textContent.trim().slice(0, 30)); } }
  const pa = box('[data-panel]'), bd = box('[data-band]'), ti = box('[data-fit]'), hd = box('.head');
  if (pa.bottom > bd.top - 12) out.problems.push(`panel (${Math.round(pa.bottom)}) runs into the band (${Math.round(bd.top)})`);
  if (ti.bottom > pa.top - 8) out.problems.push(`title (${Math.round(ti.bottom)}) runs into the panel (${Math.round(pa.top)})`);
  if (hd.bottom > ink(document.querySelector('.festive')).top) out.problems.push('the brand runs into the title');
  const wm = box('.head .wordmark'), mk = box('.head .mk');
  if (wm.height < P.height * .08 || mk.height < P.height * .12) out.problems.push('the brand is smaller than the brief (wordmark 8%, seal 12% of the height)');
  for (const s of ['.festive', '.season', '.head .wm-wrap', '.head .mk'])
    for (const b of document.querySelectorAll('.bauble'))
      if (hit(ink(document.querySelector(s)), b.getBoundingClientRect())) out.problems.push('a bauble covers ' + s);
  if (document.querySelector('.cluster')) { const cl = box('.cluster');
    if (hit(cl, ink(document.querySelector('.where .pin'))) || hit(cl, ink(document.querySelector('.where .fam')))) out.problems.push('silver cluster covers the location text');
    if (cards.some(c => hit(cl, c.getBoundingClientRect()))) out.problems.push('silver cluster covers the programme'); }
  // Two type sizes only, outside the "Festive" title and the logo lockup.
  if (document.querySelector('[data-two-sizes]')) {
    const sizes = {};
    for (const el of document.querySelectorAll('.poster *')) {
      if (el.closest('.head, .festive, svg')) continue;
      if (![...el.childNodes].some(n => n.nodeType === 3 && n.textContent.trim())) continue;
      const f = getComputedStyle(el).fontSize; (sizes[f] = sizes[f] || []).push(el.textContent.trim().slice(0, 18));
    }
    out.sizes = sizes;
    if (Object.keys(sizes).length > 2) out.problems.push('more than two type sizes: ' + JSON.stringify(sizes));
  }
  out.fonts = [...document.fonts].filter(f => f.status === 'loaded').map(f => f.family.replace(/["']/g, '') + ' ' + f.style).filter((v, i, a) => a.indexOf(v) === i);
  out.text = document.querySelector('[data-poster]').innerText.replace(/\s+/g, ' ');
  return out;
})()"""


# Contrast (client, 19/12/2026: "some text is not visible ... clearly visible"). Each poster is
# rendered a second time with the words hidden; every line's colour is measured against the
# brightest 5 % of the pixels behind it (shadow ignored, so the real figure is better).
MIN_CONTRAST = 4.5      # WCAG AA; 7:1 (AAA) blacked the photos out (client, 19/12/2026), the shadow adds to this
BOXES_JS = r"""(async () => { await document.fonts.ready;
  await Promise.all([...document.images].map(i => i.complete ? 0 : new Promise(r => { i.onload = i.onerror = r; })));
  const out = [];
  for (const el of document.querySelectorAll('.poster *')) {
    if (el.closest('.head, .festive, svg')) continue;
    for (const n of el.childNodes) { if (n.nodeType !== 3 || !n.textContent.trim()) continue;
      const r = document.createRange(); r.selectNodeContents(n);
      for (const b of r.getClientRects()) out.push({t: n.textContent.trim().slice(0, 28), c: getComputedStyle(el).color, x: b.left, y: b.top, w: b.width, h: b.height}); } }
  return {boxes: out}; })()"""
HIDE_WORDS = ".poster *:not(.festive):not(.wordmark){color:transparent!important;text-shadow:none!important}"


def contrast(html, boxes_js, tmp):
    """[(ratio, text)] for every line on the poster, lowest first."""
    import re
    import numpy as np
    from PIL import Image

    def run(h, png):
        r = subprocess.run(["node", str(HERE / "render.cjs"), str(h), str(png), str(boxes_js)],
                           capture_output=True, text=True, encoding="utf-8")
        if r.returncode:
            raise SystemExit(r.stderr)
        return json.loads(r.stdout)

    def lum(rgb):
        c = np.asarray(rgb, float) / 255
        c = np.where(c <= .03928, c / 12.92, ((c + .055) / 1.055) ** 2.4)
        return c @ [.2126, .7152, .0722]

    boxes = run(html, tmp)["boxes"]
    bare = html.with_name("bare-" + html.name)
    bare.write_text(html.read_text(encoding="utf-8").replace("</style>", HIDE_WORDS + "</style>", 1), encoding="utf-8")
    run(bare, tmp)
    bare.unlink()
    im = np.asarray(Image.open(tmp).convert("RGB"))
    tmp.unlink()
    rows = []
    for b in boxes:
        x0, y0, x1, y1 = int(b["x"]), int(b["y"]), int(b["x"] + b["w"]), int(b["y"] + b["h"])
        bg = float(np.percentile(lum(im[y0:y1, x0:x1].reshape(-1, 3)), 95))
        fg = float(lum([int(v) for v in re.findall(r"\d+", b["c"])[:3]]))
        rows.append(((max(fg, bg) + .05) / (min(fg, bg) + .05), b["t"]))
    return sorted(rows)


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


def main(sets, layouts=(DEFAULT_LAYOUT,)):
    html_dir, out_dir = HERE / "_html", HERE / "out"
    html_dir.mkdir(exist_ok=True)
    (html_dir / "check.js").write_text(CHECK_JS, encoding="utf-8")
    (html_dir / "boxes.js").write_text(BOXES_JS, encoding="utf-8")
    if decorations.stale():
        print('decorations:', ', '.join(decorations.build()))
    if not decorations.have_fairy_lights():
        print("note: no fairy lights on this machine (see decorations.LOCAL_ONLY); building without them")
    need = ([PHONE, PLACE, "Food Garden", "Festive", "Season", BOOK]
            + [t for _, _, t, line in PROGRAMME] + [line for *_, line in PROGRAMME]
            + [when(a, b)[0] for a, b, *_ in PROGRAMME] + FARE
            + [SEASON_LABEL, EVENTS_LABEL] + [t for _, t in ALL_SEASON])
    failed = False
    sheets = []
    for fset, layout in [(f, l) for f in sets for l in layouts]:
        it = layout != DEFAULT_LAYOUT
        print(f"\n{FONT_SETS[fset]['label']}" + (f" · {LAYOUTS[layout]['label']}" if it else ""))
        dest = out_dir / "iterations" / layout if it else out_dir / fset
        dest.mkdir(parents=True, exist_ok=True)
        pngs = []
        for slug, photo, pos, tint, *opts in VARIANTS:
            h = html_dir / f"{fset}-{layout}-{slug}.html"
            h.write_text(page(slug, photo, pos, tint, fset, opts[0] if opts else None, layout), encoding="utf-8")
            png = dest / f"{slug}.png"
            r = subprocess.run(["node", str(HERE / "render.cjs"), str(h), str(png), str(html_dir / "check.js")],
                               capture_output=True, text=True, encoding="utf-8")   # node writes UTF-8; Windows would guess cp1252
            if r.returncode:
                raise SystemExit(r.stderr)
            rep = json.loads(r.stdout)
            probs = rep["problems"] + [f"missing on poster: {m}" for m in need if m.lower() not in rep["text"].lower()]
            probs += [f"{f} did not load" for f in FONT_SETS[fset]["need"] if not any(x.startswith(f) for x in rep["fonts"])]
            low = ""
            if layout == DEFAULT_LAYOUT:
                cr = contrast(h, html_dir / "boxes.js", html_dir / f"_bare-{slug}.png")
                low = f"  contrast ≥ {cr[0][0]:.1f}:1"
                probs += [f"low contrast {r:.1f}:1 (needs {MIN_CONTRAST}): {t}" for r, t in cr if r < MIN_CONTRAST]
            failed |= bool(probs)
            pngs.append(png)
            print(f"  {slug:18} {'OK' if not probs else 'PROBLEMS'}{low}  fonts: {', '.join(rep['fonts'])}")
            for p in probs:
                print("     ", p)
        if it:
            n = ITERATIONS.index(layout) + 1 if layout in ITERATIONS else 0
            sheets.append(sheet(pngs, out_dir / "iterations" / f"Iteration {n} - {layout.title()}.jpg", cols=4))
            continue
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
    main(pick, ITERATIONS if "--iterations" in sys.argv else (DEFAULT_LAYOUT,))
