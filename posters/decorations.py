"""Real Christmas decorations for the posters, cut from CC0 photographs.

    python posters/decorations.py        # posters/deco/src/*.jpg -> posters/deco/*.png

Sources (credits in posters/deco/CREDITS.md) are stored downscaled in deco/src.
Each cut-out is reproducible from its source; posters.py rebuilds them when a source
is newer than its output.

  lit-star.png       the lit paper star, on black (placed with mix-blend-mode: screen)
  red-bauble.png     a red matte bauble with its cap and loop, transparent
  silver-cluster.png silver and champagne baubles, a glitter star, white pine cones, transparent
  fir-garland.png    fir branches with bronze baubles and bells, fading out downwards
  fir-corner.png     the same tree, fading out from the top-right corner
"""
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter
from scipy import ndimage

HERE = Path(__file__).resolve().parent
SRC, OUT = HERE / "deco" / "src", HERE / "deco"


def load(name):
    return np.asarray(Image.open(SRC / name).convert("RGB")).astype(np.float32)


def crop(a, x0, y0, x1, y1):
    h, w = a.shape[:2]
    return a[int(y0 * h):int(y1 * h), int(x0 * w):int(x1 * w)]


def smooth(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


def save_rgba(rgb, alpha, name, width):
    im = Image.fromarray(np.dstack([np.clip(rgb, 0, 255), np.clip(alpha * 255, 0, 255)]).astype(np.uint8), "RGBA")
    bb = im.getchannel("A").point(lambda v: 255 if v > 6 else 0).getbbox()
    if bb:
        im = im.crop(bb)
    if im.width > width:
        im = im.resize((width, round(im.height * width / im.width)), Image.LANCZOS)
    im.save(OUT / name, optimize=True)
    return im.size


def lit_star():
    a = crop(load("lit-star.jpg"), .33, .02, .97, .98)
    h, w = a.shape[:2]
    # Crush the dark beams behind the star to true black; screen-blending then adds only light.
    lum = a.max(axis=2)
    keep = smooth(55, 120, lum)[..., None]
    yy, xx = np.mgrid[0:h, 0:w]
    cx, cy = w * .48, h * .52
    r = np.hypot((xx - cx) / (w * .5), (yy - cy) / (h * .5))
    vig = (1 - smooth(.86, 1.0, r))[..., None]
    rgb = a * keep * vig
    im = Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8), "RGB")
    im = im.resize((1100, round(1100 * h / w)), Image.LANCZOS)
    im.save(OUT / "lit-star.png", optimize=True)
    return im.size


def red_bauble():
    a = load("red-bauble.jpg")
    h, w = a.shape[:2]
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    red = (r > g + 35) & (r > b + 10)
    red = ndimage.binary_opening(red, iterations=3)
    lab, n = ndimage.label(red)
    big = lab == (np.argmax(ndimage.sum(red, lab, range(1, n + 1))) + 1)
    ys, xs = np.nonzero(big)
    cx, cy = (xs.min() + xs.max()) / 2, (ys.min() + ys.max()) / 2
    rad = (xs.max() - xs.min()) / 2
    # Centre and radius from the filled red area; x .97 trims the pale rim (the wall reflected in the glass).
    filled = ndimage.binary_fill_holes(big)
    cy, cx = ndimage.center_of_mass(filled)
    rad = np.sqrt(filled.sum() / np.pi) * .97
    yy, xx = np.mgrid[0:h, 0:w]
    rr = np.hypot(xx - cx, yy - cy)
    ball = 1 - smooth(rad - 2.5, rad + .5, rr)
    # Cap and loop: model the wall around them as a smooth quadratic, keep what stands out.
    x0, x1, y0, y1 = int(cx - rad * .6), int(cx + rad * .6), int(cy - rad * 1.8), int(cy - rad * .92)
    reg = a[y0:y1, x0:x1]
    hh, ww = reg.shape[:2]
    v, u = np.mgrid[0:hh, 0:ww] / np.array([hh, ww])[:, None, None]
    basis = np.stack([np.ones_like(u), u, v, u * u, v * v, u * v], -1)
    inner = np.abs(u - .5) < .26
    fit = np.stack([np.linalg.lstsq(basis[~inner], reg[..., c][~inner], rcond=None)[0] for c in range(3)], -1)
    d = np.linalg.norm(reg - basis @ fit, axis=2)
    m = ndimage.binary_opening((d > 30) & inner, iterations=1)
    counts = m.sum(axis=1)
    cap_top = int(np.argmax(counts > counts.max() * .5))
    capm = np.zeros_like(m)
    capm[cap_top:] = ndimage.binary_fill_holes(ndimage.binary_closing(m[cap_top:], iterations=3))
    capm[:cap_top + 4] |= ndimage.binary_closing(m[:cap_top + 4], iterations=1)   # the wire loop, hole kept open
    capm = ndimage.binary_closing(capm, structure=np.ones((5, 1)))                    # join the seam
    below = np.zeros_like(capm); below[cap_top:] = True
    lab, n = ndimage.label(capm & below)
    if n:                                                         # drop specks under the loop line only
        sizes = ndimage.sum(capm & below, lab, range(1, n + 1))
        capm = (capm & ~below) | np.isin(lab, 1 + np.nonzero(sizes >= sizes.max() * .08)[0])
    capm &= np.abs(u - .5) * 1.2 < .27                            # cap and loop width only (box is +-.6 rad)
    gy, gx = np.mgrid[y0:y1, x0:x1]
    rim = (np.hypot(gx - cx, gy - cy) > rad * .96) & (np.hypot(gx - cx, gy - cy) < rad * 1.05) & (np.abs(gx - cx) > rad * .12)
    capm &= ~rim                                                  # the pale rim band, except at the neck
    cap = np.zeros((h, w), np.float32)
    cap[y0:y1, x0:x1] = ndimage.gaussian_filter(capm.astype(np.float32), .9)
    alpha = np.maximum(ball, cap * (rr > rad * .8))
    sub = (slice(y0, int(cy + rad + 6)), slice(int(cx - rad - 6), int(cx + rad + 6)))
    return save_rgba(a[sub], alpha[sub], "red-bauble.png", 700)


def silver_cluster():
    a = crop(load("silver-flatlay.jpg"), 0, .22, .84, 1.0)
    bg = np.median(load("silver-flatlay.jpg")[:300, -900:].reshape(-1, 3), axis=0)
    d = np.linalg.norm(a - bg, axis=2)
    soft = smooth(30, 75, d)
    solid = ndimage.binary_fill_holes(ndimage.binary_closing(d > 45, iterations=4))
    solid = ndimage.binary_opening(solid, iterations=3)
    core = ndimage.gaussian_filter(ndimage.binary_erosion(solid, iterations=3).astype(np.float32), 1.2)
    alpha = np.maximum(soft, core) * ndimage.gaussian_filter(solid.astype(np.float32), 1.0)
    hh, ww = alpha.shape
    yy, xx = np.mgrid[0:hh, 0:ww]
    alpha *= smooth(0, .16, xx / ww) * smooth(0, .12, (hh - yy) / hh)      # the photo's own edges cut items: fade them
    # The flat-lay was lit from above: lift the shadows a touch so it sits on a dark poster.
    return save_rgba(a * 1.04, alpha, "silver-cluster.png", 1400)


def fir(name, box, fade, width):
    a = crop(load("fir-ornaments.jpg"), *box)
    h, w = a.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w]
    if fade == "down":
        alpha = 1 - smooth(.42, 1.0, yy / h)
        edge = smooth(0, .06, xx / w) * smooth(0, .06, 1 - xx / w)
        alpha = alpha * np.maximum(edge, .999)        # full bleed left/right
    else:   # from the top-right corner
        dist = np.hypot((w - xx) / w, yy / h * 1.08)
        alpha = 1 - smooth(.5, 1.0, dist)
    # Warm the cool teal grade towards the poster's ember and gold.
    rgb = a * np.array([1.08, 1.02, .9]) + np.array([6, 3, 0])
    return save_rgba(rgb, alpha, name, width)


def fairy_lights():
    """Client-supplied garland of golden bulbs. Its 'transparent' background is a checkerboard
    baked into the pixels (lum 19-33): crush it to black, then the layer is screen-blended."""
    a = np.asarray(Image.open(SRC / "fairy-lights.png").convert("RGB")).astype(np.float32)
    lum = a.max(axis=2)
    keep = smooth(42, 90, lum)[..., None]
    im = Image.fromarray(np.clip(a * keep, 0, 255).astype(np.uint8), "RGB")
    im = im.resize((im.width * 2, im.height * 2), Image.LANCZOS)     # 740 px source; the blend forgives softness
    im.save(OUT / "fairy-lights.png", optimize=True)
    return im.size


def lit_tree():
    """Client-supplied lit tree on a plain wall (365 x 547): cut from the wall, mirrored so the
    branches reach into the poster from the right edge."""
    a = np.asarray(Image.open(SRC / "lit-tree.png").convert("RGB")).astype(np.float32)
    h, w = a.shape[:2]
    # The wall is neutral and mid-bright (r-b 25-33, lum 140-190); the tree is dark needles,
    # golden tips and warm bulbs. Key on that, then close small gaps so bulbs stay inside.
    lum, rb = a.mean(axis=2), a[..., 0] - a[..., 2]
    alpha = np.maximum(1 - smooth(85, 120, lum), smooth(40, 58, rb))
    solid = ndimage.binary_fill_holes(ndimage.binary_closing(alpha > .5, iterations=2))   # bulbs are as bright as the wall
    alpha = np.maximum(alpha, ndimage.gaussian_filter(solid.astype(np.float32), .8))
    alpha = ndimage.gaussian_filter(alpha, .5)
    yy, xx = np.mgrid[0:h, 0:w]
    alpha *= smooth(0, .08, yy / h) * smooth(0, .1, (h - yy) / h)       # soft top and bottom
    im = Image.fromarray(np.dstack([a, np.clip(alpha * 255, 0, 255)]).astype(np.uint8), "RGBA").transpose(Image.FLIP_LEFT_RIGHT)
    im = im.resize((w * 2, h * 2), Image.LANCZOS)
    im.save(OUT / "lit-tree.png", optimize=True)
    return im.size


# Not in git: the client's fairy-light image is a Freepik download (no redistribution), so its
# source and cut-out stay on the machine that has them. lit_star() and lit_tree() are kept but
# no longer built: both were removed from the posters at the client's request (15/12/2026).
LOCAL_ONLY = {"src/fairy-lights.png": "the client's christmas-fairy-light-garland-*.avif, converted to PNG"}
USED = ("red-bauble.png", "silver-cluster.png", "fir-garland.png", "fir-corner.png", "fairy-lights.png")


def require_local():
    missing = [f"posters/deco/{k} ({v})" for k, v in LOCAL_ONLY.items() if not (OUT / k).exists()]
    if missing and not (OUT / "fairy-lights.png").exists():
        raise SystemExit("kept out of git, copy it onto this machine first: " + "; ".join(missing))


def build():
    OUT.mkdir(exist_ok=True)
    return {
        "red-bauble.png": red_bauble(),
        "silver-cluster.png": silver_cluster(),
        "fir-garland.png": fir("fir-garland.png", (0, .02, 1.0, .24), "down", 2160),
        "fir-corner.png": fir("fir-corner.png", (.34, 0, 1.0, .82), "corner", 1300),
        # with only the cut-out on this machine, keep it rather than fail
        "fairy-lights.png": fairy_lights() if (SRC / "fairy-lights.png").exists() else Image.open(OUT / "fairy-lights.png").size,
    }


def stale():
    require_local()
    outs = [OUT / n for n in USED]
    newest = max(p.stat().st_mtime for p in list(SRC.glob("*.*")) + [Path(__file__)])
    return any(not p.exists() or p.stat().st_mtime < newest for p in outs)


if __name__ == "__main__":
    for k, v in build().items():
        print(f"{k:20} {v[0]} x {v[1]}")
