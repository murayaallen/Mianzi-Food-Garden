"""
Mianzi Food Garden — design options: the palettes.

Four complete palettes, each a full token set (not just an accent swap): every
surface, text tone, line and button on the site reads from these. build.py
writes them to site/css/palettes.css, the brand page draws its swatch cards
from them, and the preview's Design panel switches between them live.

DEFAULT is what a release build ships with. Change it here once the client
has chosen; nothing else needs touching.

Contrast was checked for every palette: body ink on cream >= 4.5:1, the ink
accent (`gold_ink`) on cream >= 4.5:1, gold on night >= 7:1, and white on the
middle of the button gradient >= 4.5:1.
"""

DEFAULT_PALETTE = "ember"
DEFAULT_LOGO = "seal"
# Chosen by the client 02/12/2026. Locked: previews carry only this mark too (no logo
# picker, no remembered override). The other concepts stay in brand.MARKS as the archive.
LOGO_LOCKED = True

# The motion and atmosphere budget. v2 had everything on; the client asked for a
# calmer first site, so most of it is off. Each switch removes the effect's markup
# from the build (the CSS/JS stay, inert), so turning one back on is a one-word change.
EFFECTS = dict(
    embers=True,        # sparks rising in the night hero
    fence=True,         # bamboo-fence edge where a light section meets a dark one
    reveal=True,        # gentle fade-up as sections arrive
    curtain=False,      # bamboo-curtain page transitions
    header_hide=False,  # header slides away on the way down, progress hairline
    split=False,        # headlines rising word by word
    clip=False,         # images opening like windows
    parallax=False,     # multi-speed layers, hero drift on scroll
    ambient=False,      # fireflies and pointer glow in night sections
    dapple=False,       # leaf shadow drifting over day sections
    tilt=False,         # card tilt and glint
)

PALETTES = {
    "ember": dict(
        name="Bamboo & Ember",
        mood="Night forest, bamboo gold and firelight. Warm, grounded, the garden after dark.",
        night="#0B130E", night_2="#101B14", night_3="#16261B", night_up="#1C3022",
        forest="#1F3A28", forest_2="#2B4A33",
        gold="#D8B46A", gold_2="#C39A4E", gold_pale="#EBD9AE", gold_ink="#7E5F24",
        ember="#E8692B", ember_2="#F59A4A", btn_top="#D2622B", btn_bottom="#B04419",
        cream="#F6F0E4", cream_2="#F2E8D6", paper="#FBF7EE", card="#FFFDF8",
        ink="#16201A", ink_2="#39443B", ink_3="#5B665A",
        on_dark="#F4EEE2", on_dark_2="#CFC8B8", on_dark_3="#A39D8D",
        leaf="#7FA64B", firefly="#F3E3A0",
    ),
    "lantern": dict(
        name="Lantern Green",
        mood="Deep emerald and lantern amber. Fresher and greener, the garden at golden hour.",
        night="#071A16", night_2="#0B221C", night_3="#102E26", night_up="#153A30",
        forest="#12433A", forest_2="#1B5546",
        gold="#F0B54A", gold_2="#D99A2B", gold_pale="#F7DDA0", gold_ink="#80530A",
        ember="#E0603A", ember_2="#F28A5E", btn_top="#D9622F", btn_bottom="#AA4118",
        cream="#F2F1E6", cream_2="#E9E8D9", paper="#F8F7EF", card="#FFFFFA",
        ink="#0E1F1A", ink_2="#2F4540", ink_3="#4F655E",
        on_dark="#EEF3EC", on_dark_2="#C5D0C8", on_dark_3="#93A39A",
        leaf="#8DBF4F", firefly="#E6F59A",
    ),
    "clay": dict(
        name="Clay & Charcoal",
        mood="Warm charcoal, terracotta and brass. Earthy and smoky, the grill at full heat.",
        night="#141110", night_2="#1B1715", night_3="#241E1B", night_up="#2D2621",
        forest="#3A2C24", forest_2="#4A382D",
        gold="#D6A75C", gold_2="#BF8E43", gold_pale="#EED7AE", gold_ink="#76511C",
        ember="#C8583A", ember_2="#E07B57", btn_top="#C2532F", btn_bottom="#923819",
        cream="#F3E9DA", cream_2="#ECDFCA", paper="#F8F1E6", card="#FFFBF4",
        ink="#221A15", ink_2="#4A3D34", ink_3="#6A5B4F",
        on_dark="#F4EBDF", on_dark_2="#D3C6B5", on_dark_3="#A89A89",
        leaf="#8C9A4B", firefly="#F6D9A0",
    ),
    "midnight": dict(
        name="Midnight Garden",
        mood="Ink blue, gold and coral, taken from the lit trees. Cool and electric, the garden at its liveliest.",
        night="#0A0F1C", night_2="#0E1526", night_3="#141D33", night_up="#1A2540",
        forest="#1E2B4A", forest_2="#2A3A60",
        gold="#E2BE74", gold_2="#C9A24F", gold_pale="#F1DFB4", gold_ink="#7A5C1C",
        ember="#F0644A", ember_2="#FF8A6E", btn_top="#D8553E", btn_bottom="#A63521",
        cream="#F4F1EA", cream_2="#EBE6DA", paper="#FAF8F3", card="#FFFFFC",
        ink="#121828", ink_2="#364058", ink_3="#56607A",
        on_dark="#EEF0F6", on_dark_2="#C4C9D8", on_dark_3="#9298AE",
        leaf="#7FA64B", firefly="#C8E0FF",
    ),
}


def _rgb(hex_):
    h = hex_.lstrip("#")
    return " ".join(str(int(h[i:i + 2], 16)) for i in (0, 2, 4))


def _lum(hex_):
    def ch(v):
        v = v / 255
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    h = hex_.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    return 0.2126 * ch(r) + 0.7152 * ch(g) + 0.0722 * ch(b)


def contrast(a, b):
    la, lb = sorted((_lum(a), _lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def _mix(a, b, t=0.5):
    ha, hb = a.lstrip("#"), b.lstrip("#")
    return "#" + "".join(f"{round(int(ha[i:i + 2], 16) * (1 - t) + int(hb[i:i + 2], 16) * t):02X}" for i in (0, 2, 4))


def verify():
    errs = []
    for key, p in PALETTES.items():
        checks = [
            ("ink on cream", p["ink"], p["cream"], 7.0),
            ("ink_3 on cream", p["ink_3"], p["cream"], 4.5),
            ("gold_ink on cream", p["gold_ink"], p["cream"], 4.5),
            ("gold on night", p["gold"], p["night"], 7.0),
            ("on_dark_3 on night", p["on_dark_3"], p["night"], 4.5),
            ("white on button", "#FFFFFF", _mix(p["btn_top"], p["btn_bottom"]), 4.5),
        ]
        for label, fg, bg, need in checks:
            c = contrast(fg, bg)
            if c < need:
                errs.append(f"{key}: {label} {c:.2f}:1 < {need}:1")
    if DEFAULT_PALETTE not in PALETTES:
        errs.append(f"DEFAULT_PALETTE {DEFAULT_PALETTE!r} is not a palette")
    if errs:
        raise SystemExit("design.py failed verify():\n  " + "\n  ".join(errs))


def palettes_css():
    """One block per palette. Hex tokens for solid colour, rgb channels for alpha."""
    out = ["/* GENERATED by build/build.py from build/design.py — do not edit. */"]
    rgb_keys = ["night", "night_3", "forest", "gold", "gold_pale", "gold_ink", "ember", "ink",
                "on_dark", "cream", "card", "firefly"]
    for i, (key, p) in enumerate(PALETTES.items()):
        sel = f':root[data-palette="{key}"], .pal-{key}' + (", :root" if key == DEFAULT_PALETTE else "")
        lines = [f"  --{k.replace('_', '-')}: {v};" for k, v in p.items() if k not in ("name", "mood")]
        lines += [f"  --{k.replace('_', '-')}-rgb: {_rgb(p[k])};" for k in rgb_keys]
        # derived tokens are declared here too, so a .pal-* card recomputes them
        lines += ["  --line-dark: rgb(var(--gold-rgb) / .18);", "  --line-light: rgb(var(--forest-rgb) / .13);",
                  "  --ember-deep: var(--btn-bottom);"]
        out.append(f"{sel} {{\n" + "\n".join(lines) + "\n}")
    return "\n".join(out) + "\n"


verify()
