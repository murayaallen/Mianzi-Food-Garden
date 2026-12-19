"""
Mianzi Food Garden — the identity.

Four complete mark concepts, a custom wordmark and the bamboo-fence divider,
all drawn as SVG from one place. Pages inline them; build/raster.py renders
the favicons and the share card from the same SVG through headless Edge, so
the pixels and the vectors can never disagree.

Marks (64-unit box). Shapes carry a role class, never a colour:
  c  culm (bamboo gold)   l  leaf (pale gold)   e  ember   h  hole / cut-out
CSS colours the roles per palette; standalone files get literal fills.

    monogram  Bamboo M: two culms, two leaves for the V, a flame where they meet.  (default)
    lantern   The perforated bamboo lantern post from the garden itself, base aglow.
    grove     Three cut culms with nodes and leaves: the refined original.
    seal      A round stamp for signage, stickers and the menu.
"""
import math
import os

GOLD, GOLD_PALE, EMBER, NIGHT = "#D8B46A", "#EBD9AE", "#E8692B", "#0B130E"

MARKS = {
    "monogram": dict(name="Bamboo M", note="Two culms, two leaves for the V, and a flame where they meet. Reads as an M at any size; the most ownable of the four."),
    "lantern": dict(name="The Lantern", note="The garden's own perforated bamboo lantern post, its base glowing ember like the real ones after dark."),
    "grove": dict(name="Grove", note="Three cut culms with nodes and two leaves. Quiet and botanical; the refined original."),
    "seal": dict(name="Garden Seal", note="A round stamp: rings around the grove. Built for signage, stickers, coasters and the menu card."),
    # ---- Iterations, round 2 (02/12/2026) ----
    "monogram2": dict(name="Bamboo M, refined", note="The Bamboo M slimmed down: narrower culms with three nodes, a deeper V and a smaller flame. Lighter and more elegant on the menu and signage."),
    "gate": dict(name="The Gate", note="Two bamboo posts and a bamboo lintel: the garden gate, with the fire glowing through it. 'Step through the gate and the road falls away.'"),
    "torch": dict(name="Bamboo Torch", note="One cut culm with a flame rising from it, and a leaf at the node. The bamboo and the fire in a single upright symbol."),
    "leafm": dict(name="Leaf M", note="An M drawn entirely in bamboo leaves, with an ember at the join. Softer and more botanical than the culm M."),
    "ring": dict(name="Culm Ring", note="A bamboo stem seen end-on: the hollow ring, a leaf breaking out of it and an ember inside. Modern and very simple at small sizes."),
    "arch": dict(name="Garden Arch", note="An arched badge framing the grove and the flame. Reads like a sign over a garden entrance; good for the gate and the menu cover."),
    "sealm": dict(name="Monogram Seal", note="The Bamboo M inside the double ring of the seal. One mark that works as both stamp and app icon."),
}

GAP = 2.2      # node gap between segments
LIP = 1.3      # node ring height


# ---------------------------------------------------------------------------
# Primitives
# ---------------------------------------------------------------------------

def f(v):
    return f"{v:.2f}".rstrip("0").rstrip(".")


def culm(x, w, top_l, top_r, bottom, nodes, rx=1.4):
    """A bamboo culm: angled cut at the top, rounded foot, gaps and rings at each node."""
    parts = []
    bounds = [(top_l, top_r)] + [(n + GAP / 2, n + GAP / 2) for n in nodes]
    ends = [n - GAP / 2 for n in nodes] + [bottom]
    for i, ((tl, tr), y1) in enumerate(zip(bounds, ends)):
        if i == 0:
            d = (f"M{f(x)} {f(tl)}L{f(x + w)} {f(tr)}L{f(x + w)} {f(y1 - rx)}"
                 f"Q{f(x + w)} {f(y1)} {f(x + w - rx)} {f(y1)}L{f(x + rx)} {f(y1)}Q{f(x)} {f(y1)} {f(x)} {f(y1 - rx)}Z")
        else:
            y0 = tl
            d = (f"M{f(x)} {f(y0 + rx)}Q{f(x)} {f(y0)} {f(x + rx)} {f(y0)}L{f(x + w - rx)} {f(y0)}"
                 f"Q{f(x + w)} {f(y0)} {f(x + w)} {f(y0 + rx)}L{f(x + w)} {f(y1 - rx)}"
                 f"Q{f(x + w)} {f(y1)} {f(x + w - rx)} {f(y1)}L{f(x + rx)} {f(y1)}Q{f(x)} {f(y1)} {f(x)} {f(y1 - rx)}Z")
            # the ring that marks a node
            parts.append(f'<rect class="c" x="{f(x - .9)}" y="{f(y0)}" width="{f(w + 1.8)}" height="{LIP}" rx=".6"/>')
        parts.insert(0, f'<path class="c" d="{d}"/>')
    return parts


def leaf(base, tip, width, bend=0.0, cls="l"):
    """A lance leaf from base to tip; widest a third of the way along."""
    (bx, by), (tx, ty) = base, tip
    L = math.hypot(tx - bx, ty - by)
    dx, dy = (tx - bx) / L, (ty - by) / L
    nx, ny = -dy, dx
    w = width / 2

    def p(along, side):
        return (bx + dx * L * along + nx * (w * side + bend), by + dy * L * along + ny * (w * side + bend))
    a1, a2, b1, b2 = p(.22, 1.25), p(.68, .8), p(.68, -.8), p(.22, -1.25)
    d = (f"M{f(bx)} {f(by)}C{f(a1[0])} {f(a1[1])} {f(a2[0])} {f(a2[1])} {f(tx)} {f(ty)}"
         f"C{f(b1[0])} {f(b1[1])} {f(b2[0])} {f(b2[1])} {f(bx)} {f(by)}Z")
    return f'<path class="{cls}" d="{d}"/>'


def plate(cx, y, w, depth, ry=1.3):
    """A serving plate seen from the side: pale rim on top, shallow gold dish, small foot."""
    x0, x1 = cx - w / 2, cx + w / 2
    return [
        f'<path class="c" d="M{f(x0)} {f(y)}H{f(x1)}C{f(x1)} {f(y + depth * .42)} {f(cx + w * .3)} {f(y + depth)} {f(cx)} {f(y + depth)}'
        f'C{f(cx - w * .3)} {f(y + depth)} {f(x0)} {f(y + depth * .42)} {f(x0)} {f(y)}Z"/>',
        f'<ellipse class="l" cx="{f(cx)}" cy="{f(y)}" rx="{f(w / 2)}" ry="{f(ry)}"/>',
        f'<rect class="c" x="{f(cx - w * .17)}" y="{f(y + depth + .5)}" width="{f(w * .34)}" height="1.4" rx=".7"/>',
    ]


def flame(cx, cy, r, cls="e"):
    """A teardrop flame, point up."""
    d = (f"M{f(cx)} {f(cy - 2.15 * r)}C{f(cx + .4 * r)} {f(cy - 1.35 * r)} {f(cx + r)} {f(cy - .95 * r)} {f(cx + r)} {f(cy)}"
         f"C{f(cx + r)} {f(cy + .62 * r)} {f(cx + .55 * r)} {f(cy + r)} {f(cx)} {f(cy + r)}"
         f"C{f(cx - .55 * r)} {f(cy + r)} {f(cx - r)} {f(cy + .62 * r)} {f(cx - r)} {f(cy)}"
         f"C{f(cx - r)} {f(cy - .95 * r)} {f(cx - .4 * r)} {f(cy - 1.35 * r)} {f(cx)} {f(cy - 2.15 * r)}Z")
    return f'<path class="{cls}" d="{d}"/>'


# ---------------------------------------------------------------------------
# The four marks
# ---------------------------------------------------------------------------

def _monogram():
    s = []
    s += culm(8.5, 10.5, 15.0, 9.0, 57.5, [27.5, 42.5])
    s += culm(45.0, 10.5, 9.0, 15.0, 57.5, [27.5, 42.5])
    s.append(leaf((19.6, 11.2), (32.6, 47.2), 9.6, bend=-.4))
    s.append(leaf((44.4, 11.2), (31.4, 47.2), 9.6, bend=.4))
    s.append(flame(32, 53.4, 3.5))
    return s


def _lantern():
    s = []
    x, w = 23.0, 18.0
    s += culm(x, w, 14.5, 10.5, 59.0, [29.0, 44.0], rx=1.6)
    cx = x + w / 2
    # perforations: alternating rows of 3 and 4, like the garden's lamp posts;
    # the lowest band glows ember, as the real ones do after dark
    bands = [(16.6, 27.0), (31.6, 42.0), (46.6, 57.4)]
    for bi, (y0, y1) in enumerate(bands):
        rows = 3
        for r in range(rows):
            y = y0 + (y1 - y0) * (r + .5) / rows + (1.2 if bi == 0 and r == 0 else 0)
            offs = (-4.4, 0, 4.4) if r % 2 == 0 else (-6.2, -2.1, 2.1, 6.2)
            for o in offs:
                if bi == 0 and r == 0 and abs(o) > 4:
                    continue
                cls = "e" if bi == 2 else "h"
                s.append(f'<circle class="{cls}" cx="{f(cx + o)}" cy="{f(y)}" r="1.2"/>')
    s.append(leaf((41.2, 30.0), (60.5, 15.5), 6.6, bend=.3))
    s.append(leaf((22.8, 45.2), (5.0, 33.5), 5.4, bend=-.2))
    s.append(flame(32, 5.6, 2.1))
    return s


def _grove(dx=0.0, dy=0.0):
    s = []
    s += culm(11.5, 8.5, 24.0, 20.5, 58.0, [37.5, 48.0])
    s += culm(27.75, 8.5, 7.5, 4.0, 58.0, [19.0, 31.5, 44.5])
    s += culm(44.0, 8.5, 16.0, 12.5, 58.0, [28.5, 42.0])
    s.append(leaf((36.4, 19.8), (60.5, 7.5), 7.0, bend=.2))
    s.append(leaf((11.6, 37.8), (2.0, 21.0), 6.2, bend=-.2))
    s.append(leaf((52.6, 42.6), (62.5, 33.0), 4.4))
    return s


def _seal():
    s = ['<circle class="c-stroke" cx="32" cy="32" r="30" fill="none" stroke-width="2.4"/>',
         '<circle class="c-stroke" cx="32" cy="32" r="25.6" fill="none" stroke-width=".8"/>']
    inner = "".join(_grove())
    s.append(f'<g transform="translate(15.2 13.2) scale(.525)">{inner}</g>')
    s.append(flame(32, 50.6, 1.9))
    return s


def _seal_plate():
    """The Garden Seal with the grove standing on a plate and the ember under it: food over
    the fire. Festive posters only (15/12/2026); not in MARKS, so the site keeps the seal."""
    s = ['<circle class="c-stroke" cx="32" cy="32" r="30" fill="none" stroke-width="2.4"/>',
         '<circle class="c-stroke" cx="32" cy="32" r="25.6" fill="none" stroke-width=".8"/>']
    inner = "".join(_grove())
    s.append(f'<g transform="translate(16 9.4) scale(.5)">{inner}</g>')
    s += plate(32, 38.6, 36, 4.4)
    s.append(flame(32, 50.4, 1.8))
    return s


def _monogram2():
    s = []
    s += culm(10.0, 8.4, 14.0, 9.5, 58.0, [23.5, 35.5, 47.0], rx=1.2)
    s += culm(45.6, 8.4, 9.5, 14.0, 58.0, [23.5, 35.5, 47.0], rx=1.2)
    s.append(leaf((18.6, 11.0), (32.6, 49.0), 7.2, bend=-.3))
    s.append(leaf((45.4, 11.0), (31.4, 49.0), 7.2, bend=.3))
    s.append(flame(32, 55.2, 2.6))
    return s


def _gate():
    s = []
    # posts
    s += culm(9.0, 8.6, 22.0, 22.0, 60.0, [35.0, 48.0])
    s += culm(46.4, 8.6, 22.0, 22.0, 60.0, [35.0, 48.0])
    # lintel: a horizontal culm, in three segments with node rings
    for x0, x1 in ((3.0, 22.5), (24.7, 39.3), (41.5, 61.0)):
        s.append(f'<rect class="c" x="{f(x0)}" y="13" width="{f(x1 - x0)}" height="7.4" rx="1.6"/>')
    for x in (22.5, 39.3):
        s.append(f'<rect class="c" x="{f(x + 0.2)}" y="12.1" width="1.4" height="9.2" rx=".6"/>')
    s.append(leaf((30.0, 12.6), (18.0, 1.5), 6.0, bend=-.2))
    s.append(leaf((34.0, 12.6), (46.5, 2.5), 6.0, bend=.2))
    s.append(flame(32, 52.0, 4.6))
    return s


def _torch():
    s = []
    s += culm(25.0, 14.0, 26.5, 22.5, 61.0, [38.5, 50.0], rx=1.8)
    s.append(flame(32, 15.0, 6.6))
    s.append(flame(32, 16.6, 3.0, cls="l"))
    s.append(leaf((39.2, 39.6), (58.5, 27.0), 7.2, bend=.3))
    s.append(leaf((24.8, 51.0), (7.0, 42.0), 5.6, bend=-.2))
    return s


def _leafm():
    return [
        leaf((11.5, 59.0), (13.5, 6.0), 9.0, bend=-.6, cls="c"),
        leaf((52.5, 59.0), (50.5, 6.0), 9.0, bend=.6, cls="c"),
        leaf((15.5, 9.0), (32.4, 45.0), 8.4, bend=-.3),
        leaf((48.5, 9.0), (31.6, 45.0), 8.4, bend=.3),
        flame(32, 53.0, 3.2),
    ]


def _ring():
    return [
        '<circle class="c-stroke" cx="29" cy="35" r="17.5" fill="none" stroke-width="8.5"/>',
        '<circle class="c-stroke" cx="29" cy="35" r="11.6" fill="none" stroke-width=".9" opacity=".55"/>',
        leaf((40.5, 21.5), (61.0, 5.0), 9.0, bend=.4),
        flame(29, 37.5, 4.4),
    ]


def _arch():
    inner = "".join(_grove())
    return [
        '<path class="c-stroke" fill="none" stroke-width="2.4" stroke-linejoin="round" d="M8.5 61.5V29.5a23.5 23.5 0 0 1 47 0v32z"/>',
        '<path class="c-stroke" fill="none" stroke-width=".8" d="M12.8 57.4V30a19.2 19.2 0 0 1 38.4 0v27.4z"/>',
        f'<g transform="translate(17.6 18.8) scale(.45)">{inner}</g>',
        flame(32, 52.6, 1.9),
    ]


def _sealm():
    inner = "".join(_monogram())
    return [
        '<circle class="c-stroke" cx="32" cy="32" r="30" fill="none" stroke-width="2.4"/>',
        '<circle class="c-stroke" cx="32" cy="32" r="25.6" fill="none" stroke-width=".8"/>',
        f'<g transform="translate(15.4 14.6) scale(.52)">{inner}</g>',
    ]


SHAPES = {"monogram": _monogram, "lantern": _lantern, "grove": _grove, "seal": _seal,
          "monogram2": _monogram2, "gate": _gate, "torch": _torch, "leafm": _leafm,
          "ring": _ring, "arch": _arch, "sealm": _sealm, "sealp": _seal_plate}


def logo_css():
    """Which mark a [data-logo] shows. Generated, so a new concept needs no CSS edit."""
    sel = ",\n".join([":root:not([data-logo]) .mk-set > .mk-monogram"] +
                      [f'[data-logo="{k}"] .mk-set > .mk-{k}' for k in MARKS])
    return f"\n/* GENERATED by build/build.py from build/brand.py — which mark is showing */\n{sel} {{ display: block; }}\n"


def mark_svg(name, cls="mk", title=None, bg=False, colours=None):
    """Inline SVG for one mark. colours=None: role classes, coloured by CSS.
    colours=dict(c=, l=, e=, h=): literal fills, for standalone files."""
    body = "".join(SHAPES[name]())
    if colours:
        for role, col in colours.items():
            body = body.replace(f'class="{role}"', f'fill="{col}"')
        body = body.replace('class="c-stroke"', f'stroke="{colours["c"]}"')
    t = f"<title>{title}</title>" if title else ""
    aria = 'role="img"' if title else 'aria-hidden="true" focusable="false"'
    back = f'<rect width="64" height="64" rx="15" fill="{bg}"/>' if bg else ""
    inner = body if not bg else f'<g transform="translate(6.4 6.4) scale(.8)">{body}</g>'
    return (f'<svg class="{cls} mk-{name}" viewBox="0 0 64 64" xmlns="http://www.w3.org/2000/svg" {aria}>'
            f"{t}{back}{inner}</svg>")


LITERAL = dict(c=GOLD, l=GOLD_PALE, e=EMBER, h=NIGHT)


# ---------------------------------------------------------------------------
# Wordmark: "Mianzi" cut from Fraunces, the i's dotted with leaves
# ---------------------------------------------------------------------------

_WORDMARK = None


def wordmark_paths(woff2):
    """(viewBox width, height, path data) of the wordmark, in font units scaled to 100 high."""
    global _WORDMARK
    if _WORDMARK:
        return _WORDMARK
    from fontTools.ttLib import TTFont
    from fontTools.varLib.instancer import instantiateVariableFont
    from fontTools.pens.svgPathPen import SVGPathPen
    from fontTools.pens.transformPen import TransformPen
    from fontTools.pens.boundsPen import BoundsPen

    font = TTFont(woff2)
    axes = {a.axisTag for a in font["fvar"].axes}
    loc = {"wght": 520}
    if "opsz" in axes:
        loc["opsz"] = 110
    font = instantiateVariableFont(font, loc)
    gs = font.getGlyphSet()
    cmap = font.getBestCmap()
    upm = font["head"].unitsPerEm
    dotless = cmap.get(0x131)

    def bounds(g):
        bp = BoundsPen(gs)
        gs[g].draw(bp)
        return bp.bounds

    # Where the dot of an i sits: the part of 'i' above the dotless stem.
    ib, db = bounds(cmap[ord("i")]), bounds(dotless)
    dot_cy = (db[3] + ib[3]) / 2 + (ib[3] - db[3]) * .12
    dot_h = (ib[3] - db[3]) * .62

    pen = SVGPathPen(gs, ntos=lambda v: str(round(v)))
    x = 0
    tracking = upm * 0.004
    kern = {("M", "i"): 28, ("z", "i"): -4}
    leaves = []
    text = "Mianzi"
    for i, ch in enumerate(text):
        g = dotless if ch == "i" else cmap[ord(ch)]
        tp = TransformPen(pen, (1, 0, 0, -1, x, 0))
        gs[g].draw(tp)
        if ch == "i":
            gb = bounds(g)
            cx = x + (gb[0] + gb[2]) / 2
            leaves.append((cx, dot_cy))
        x += gs[g].width + tracking
        if i + 1 < len(text):
            x += kern.get((ch, text[i + 1]), 0) * upm / 1000
    d = pen.getCommands()
    asc = ib[3] + dot_h * 1.2
    desc = 0
    scale = 100 / (asc - desc)
    # leaves: base lower-left, tip upper-right, in font units (y flipped)
    leaf_paths = []
    for cx, cy in leaves:
        L = dot_h * 1.55
        ang = math.radians(-38)
        bx, by = cx - math.cos(ang) * L * .42, -cy - math.sin(ang) * L * .42
        tx, ty = cx + math.cos(ang) * L * .58, -cy + math.sin(ang) * L * .58
        leaf_paths.append(leaf((bx, by), (tx, ty), dot_h * .78, cls="wl"))
    width = x
    _WORDMARK = (width, asc, d, leaf_paths, scale)
    return _WORDMARK


def wordmark_svg(woff2, cls="wordmark", title=None):
    w, asc, d, leaves, scale = wordmark_paths(woff2)
    pad = asc * .04
    t = f"<title>{title}</title>" if title else ""
    aria = 'role="img"' if title else 'aria-hidden="true" focusable="false"'
    return (f'<svg class="{cls}" viewBox="{f(-pad)} {f(-asc)} {f(w + 2 * pad)} {f(asc + pad * 2)}" '
            f'xmlns="http://www.w3.org/2000/svg" {aria}>{t}<path class="wm" d="{d}"/>{"".join(leaves)}</svg>')


# ---------------------------------------------------------------------------
# The bamboo fence — section divider, used as a CSS mask
# ---------------------------------------------------------------------------

def fence_svg(width=720, height=100, seed=7):
    """A palisade: poles of uneven height with angled cuts, tight together, like the garden's own."""
    import random
    rnd = random.Random(seed)
    x, out = 0.0, []
    while x < width - 4:
        w = rnd.uniform(10, 17)
        top = rnd.uniform(6, 30) + (6 if rnd.random() < .25 else 0)
        slope = rnd.choice([-1, 1]) * rnd.uniform(1.5, 6)
        tl, tr = top + max(0, slope), top + max(0, -slope)
        x1 = min(x + w, width)
        out.append(f"M{f(x)} {f(tl)}L{f(x1)} {f(tr)}L{f(x1)} {height}L{f(x)} {height}Z")
        x = x1 + rnd.uniform(1.0, 2.0)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" preserveAspectRatio="none">'
            f'<path fill="#000" d="{"".join(out)}"/></svg>')


# ---------------------------------------------------------------------------
# Sprite: every shape defined once per page, referenced with <use>
# ---------------------------------------------------------------------------
# Inside a <use> the document's selectors cannot reach the cloned shapes, so the
# roles become custom properties, which do inherit through: --mk-c/-l/-e/-h for
# the mark, --wm-fill/--wm-leaf for the wordmark. CSS sets them per context.

ROLE_STYLE = {"c": "fill:var(--mk-c)", "l": "fill:var(--mk-l)", "e": "fill:var(--mk-e)", "h": "fill:var(--mk-h)"}


def _symbol_body(name):
    body = "".join(SHAPES[name]())
    for role, st in ROLE_STYLE.items():
        body = body.replace(f'class="{role}"', f'style="{st}"')
    return body.replace('class="c-stroke"', 'style="stroke:var(--mk-c)"')


def _wm_box(woff2):
    w, asc, d, leaves, _ = wordmark_paths(woff2)
    pad = asc * .04
    return pad, w + 2 * pad, asc + pad * 2


def sprite(names, woff2):
    w, asc, d, leaves, _ = wordmark_paths(woff2)
    pad, vw, vh = _wm_box(woff2)
    wl = "".join(leaves).replace('class="wl"', 'style="fill:var(--wm-leaf)"')
    syms = "".join(f'<symbol id="mk-{n}" viewBox="0 0 64 64">{_symbol_body(n)}</symbol>' for n in names)
    syms += (f'<symbol id="wm" viewBox="{f(-pad)} {f(-asc)} {f(vw)} {f(vh)}">'
             f'<path style="fill:var(--wm-fill)" d="{d}"/>{wl}</symbol>')
    return f'<svg class="sprite" aria-hidden="true" focusable="false" width="0" height="0">{syms}</svg>'


def mark_ref(name, cls="mk"):
    return (f'<svg class="{cls} mk-{name}" viewBox="0 0 64 64" aria-hidden="true" focusable="false">'
            f'<use href="#mk-{name}"/></svg>')


def wordmark_ref(woff2, cls="wordmark"):
    # The symbol maps its own viewBox; the referencing <svg> must start at 0 0, or the
    # glyphs land shifted by the symbol's origin.
    pad, vw, vh = _wm_box(woff2)
    return (f'<svg class="{cls}" viewBox="0 0 {f(vw)} {f(vh)}" style="aspect-ratio:{f(vw)}/{f(vh)}" '
            f'aria-hidden="true" focusable="false"><use href="#wm"/></svg>')
