"""
Mianzi Food Garden — media pipeline.

    python build/media.py           render whatever is missing or stale
    python build/media.py --force   render everything again

Reads the client's originals (never modifies them) and writes the web
renditions into site/:

    site/img/<slug>-<w>.webp     800 px and full width (max 1600) per photo
    site/img/og.jpg              1200x630 share card (WhatsApp / Facebook preview)
    site/video/garden-walk.mp4   muted, looping cut of the walk-round film
    site/img/garden-walk.webp    its poster frame
    site/favicon.svg / .ico, apple-touch-icon.png, icon-192/512.png

and build/media-manifest.json, which build.py reads for every width, height
and placeholder colour — so no page ever guesses an image's size.
"""
import io
import math
import json
import os
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SITE = os.path.join(ROOT, "site")
IMG = os.path.join(SITE, "img")
VID = os.path.join(SITE, "video")
CACHE = os.path.join(HERE, ".cache")
MANIFEST = os.path.join(HERE, "media-manifest.json")

sys.path.insert(0, HERE)
from photos import PHOTOS, FILM  # noqa: E402
import brand  # noqa: E402

WIDTHS = (800, 1400)
PORTRAIT_WIDTHS = (600, 1200)
# Grass and foliage are about the worst case for any codec; the large size
# trades a little quality for roughly half the bytes, and it only ever
# paints full-bleed, where the eye reads light and shape, not blades.
QUALITY = {"small": 76, "large": 64}
FORCE = "--force" in sys.argv


def ffmpeg():
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except ImportError:
        sys.exit("ffmpeg not found: pip install imageio-ffmpeg")


# The client sent two zips; their contents are unpacked on demand into
# _source/ (git-ignored), so a fresh clone needs nothing but the zips.
ZIPS = {"_source/zip1/": "media 1.zip", "_source/zip3/": "media 3.zip"}


def unpack(rel):
    import zipfile
    for prefix, z in ZIPS.items():
        dest = os.path.join(ROOT, prefix)
        if rel.startswith(prefix) and not os.path.isdir(dest):
            with zipfile.ZipFile(os.path.join(ROOT, z)) as zf:
                zf.extractall(dest)
            print(f"  unpacked {z} -> {prefix}")


def src_path(rel):
    unpack(rel)
    p = os.path.join(ROOT, rel)
    if not os.path.exists(p):
        sys.exit(f"missing source: {rel}")
    return p


def load(spec):
    """An original as a PIL image. 'frame:<video>@<sec>' pulls a still from a film."""
    if spec.startswith("frame:"):
        video, sec = spec[6:].rsplit("@", 1)
        os.makedirs(CACHE, exist_ok=True)
        out = os.path.join(CACHE, os.path.basename(video) + f"@{sec}.png")
        if not os.path.exists(out):
            subprocess.run([ffmpeg(), "-hide_banner", "-loglevel", "error", "-y", "-ss", sec,
                            "-i", src_path(video), "-frames:v", "1", out], check=True)
        return Image.open(out).convert("RGB"), os.path.getmtime(src_path(video))
    p = src_path(spec)
    return ImageOps.exif_transpose(Image.open(p)).convert("RGB"), os.path.getmtime(p)


def avg_colour(im):
    c = im.resize((1, 1), Image.BOX).getpixel((0, 0))
    # darken slightly so the placeholder never flashes brighter than the photo
    return "#%02x%02x%02x" % tuple(int(v * 0.8) for v in c)


def render_photo(slug, spec, old):
    im, mtime = load(spec["src"])
    W, H = im.size
    # Portraits carry a third more pixels per width; they get a narrower small size.
    widths = sorted({min(w, W) for w in (PORTRAIT_WIDTHS if H > W else WIDTHS)})
    files = [os.path.join(IMG, f"{slug}-{w}.webp") for w in widths]
    if spec.get("backdrop"):
        files.append(os.path.join(IMG, f"{slug}-bd.webp"))
    fresh = (not FORCE and old and old.get("widths") == widths
             and all(os.path.exists(f) and os.path.getmtime(f) >= mtime for f in files))
    if fresh:
        return old
    for w, f in zip(widths, files):
        h = round(H * w / W)
        r = im if w == W else im.resize((w, h), Image.LANCZOS)
        if w == widths[0]:
            r = r.filter(ImageFilter.UnsharpMask(radius=1.0, percent=35, threshold=3))
        r.save(f, "WEBP", quality=QUALITY["small"] if w == widths[0] else QUALITY["large"], method=6)
    if spec.get("backdrop"):
        # A tier-B night shot used behind text: soften it a touch, so the phone's
        # night-mode smear reads as atmosphere rather than as a fault, and cap it at
        # 1400 px, where softness costs nothing.
        bw = min(1400, W)
        b = im.resize((bw, round(H * bw / W)), Image.LANCZOS).filter(ImageFilter.GaussianBlur(2.4))
        b.save(files[-1], "WEBP", quality=60, method=6)
    print(f"  img  {slug:20s} {W}x{H} -> {', '.join(str(w) for w in widths)}{' + backdrop' if spec.get('backdrop') else ''}")
    return dict(w=W, h=H, widths=widths, avg=avg_colour(im), alt=spec["alt"],
                tag=spec["tag"], pos=spec.get("pos", "50% 50%"), backdrop=bool(spec.get("backdrop")))


def render_film():
    out = os.path.join(VID, FILM["out"] + ".mp4")
    poster = os.path.join(IMG, FILM["out"] + ".webp")
    src = src_path(FILM["src"])
    if FORCE or not os.path.exists(out) or os.path.getmtime(out) < os.path.getmtime(src):
        # Muted (the phone audio is wind and chatter), H.264 for every browser,
        # faststart so it begins playing before the whole file arrives.
        subprocess.run([ffmpeg(), "-hide_banner", "-loglevel", "error", "-y",
                        "-ss", str(FILM["start"]), "-t", str(FILM["length"]), "-i", src,
                        "-an", "-vf", "scale=848:-2,fps=25,hqdn3d=2:2:4:4", "-c:v", "libx264",
                        "-preset", "slow", "-crf", "29", "-maxrate", "850k", "-bufsize", "1700k", "-profile:v", "high", "-pix_fmt", "yuv420p",
                        "-movflags", "+faststart", out], check=True)
        frame = os.path.join(CACHE, "poster.png")
        os.makedirs(CACHE, exist_ok=True)
        subprocess.run([ffmpeg(), "-hide_banner", "-loglevel", "error", "-y", "-ss", "0.2",
                        "-i", out, "-frames:v", "1", frame], check=True)
        Image.open(frame).convert("RGB").save(poster, "WEBP", quality=80, method=6)
        print(f"  film {FILM['out']}.mp4  {os.path.getsize(out) / 1024:.0f} KB")
    p = Image.open(poster)
    return dict(w=p.width, h=p.height, mp4=f"video/{FILM['out']}.mp4",
                poster=f"img/{FILM['out']}.webp", kb=round(os.path.getsize(out) / 1024))


def latin_face(prefix, italic=False):
    """The latin (not latin-ext) woff2 of a family, picked by which @font-face names it."""
    css = open(os.path.join(SITE, "css", "fonts.css"), encoding="utf-8").read()
    import re
    blocks = re.split(r"/\*\s*([a-z-]+)\s*\*/", css)[1:]
    for i in range(0, len(blocks), 2):
        if blocks[i] != "latin":
            continue
        b = blocks[i + 1]
        if prefix in b and (("italic" in b) == italic):
            m = re.search(r"url\(\.\./fonts/([^)]+)\)", b)
            return os.path.join(SITE, "fonts", m.group(1))
    sys.exit(f"no latin face for {prefix}")


def render_share_card(photo_slug):
    """1200x630 — what a WhatsApp or Facebook link preview shows. Drawn in HTML with the
    real mark and wordmark, photographed by headless Edge."""
    import design
    import raster
    out = os.path.join(IMG, "og.jpg")
    p = design.PALETTES[design.DEFAULT_PALETTE]
    photo = os.path.join(IMG, f"{photo_slug}-{max(json.load(open(MANIFEST))['photos'][photo_slug]['widths'])}.webp")         if os.path.exists(MANIFEST) else None
    sans = latin_face("DM Sans")
    serif = latin_face("Fraunces")
    mark = brand.mark_svg(design.DEFAULT_LOGO, colours=dict(c=p["gold"], l=p["gold_pale"], e=p["ember"], h=p["night"]))
    wm = brand.wordmark_svg(serif)
    html = f"""<!doctype html><html><head><style>
@font-face {{ font-family: S; src: url({raster.data_uri(sans, 'font/woff2')}); font-weight: 300 700; }}
html, body {{ margin: 0; width: 1200px; height: 630px; overflow: hidden; background: {p['night']}; }}
.bg {{ position: absolute; inset: 0; background: url({raster.data_uri(photo, 'image/webp')}) 70% 50% / cover; }}
.shade {{ position: absolute; inset: 0; background:
  linear-gradient(90deg, {p['night']} 0%, {p['night']}f2 30%, {p['night']}99 55%, {p['night']}00 80%),
  linear-gradient(0deg, {p['night']}cc, transparent 40%); }}
.lockup {{ position: absolute; left: 84px; top: 150px; display: flex; flex-direction: column; gap: 26px; }}
.row {{ display: flex; align-items: center; gap: 30px; }}
.mk {{ width: 128px; height: 128px; }}
.wordmark {{ height: 112px; }} .wm {{ fill: {p['on_dark']}; }} .wl {{ fill: {p['ember']}; }}
.sub {{ font: 600 25px S; letter-spacing: .42em; color: {p['gold']}; margin: 4px 0 0 4px; }}
.tag {{ font: 400 28px S; color: {p['on_dark_2']}; margin-left: 4px; }}
.rule {{ position: absolute; left: 0; right: 0; bottom: 0; height: 12px; background:
  repeating-linear-gradient(90deg, transparent 0 132px, rgba(70,46,12,.55) 132px 134px, transparent 134px 136px),
  linear-gradient(180deg, #8A6A2C, #E4C886 30%, #D2AE63 55%, #A98439 80%, #6E531F); }}
</style></head><body><div class="bg"></div><div class="shade"></div>
<div class="lockup"><div class="row">{mark}<div>{wm}<div class="sub">FOOD GARDEN</div></div></div>
<div class="tag">Grill &middot; Bar &middot; Fire pits &middot; Events</div></div><div class="rule"></div></body></html>"""
    png = os.path.join(CACHE, "og.png")
    os.makedirs(CACHE, exist_ok=True)
    raster.render(html, png, 1200, 630)
    Image.open(png).convert("RGB").crop((0, 0, 1200, 630)).save(out, "JPEG", quality=86, optimize=True, progressive=True)
    print(f"  og.jpg {os.path.getsize(out) / 1024:.0f} KB")


def render_icons():
    """favicon.svg, .ico, apple-touch-icon and the manifest icons, from the default mark."""
    import design
    import raster
    p = design.PALETTES[design.DEFAULT_PALETTE]
    cols = dict(c=p["gold"], l=p["gold_pale"], e=p["ember"], h=p["night"])
    svg = brand.mark_svg(design.DEFAULT_LOGO, bg=p["night"], colours=cols).replace('class="mk mk-', 'data-mark="')
    open(os.path.join(SITE, "favicon.svg"), "w", encoding="utf-8").write(svg)
    os.makedirs(CACHE, exist_ok=True)
    for size, dest in ((180, os.path.join(SITE, "apple-touch-icon.png")),
                       (192, os.path.join(IMG, "icon-192.png")),
                       (512, os.path.join(IMG, "icon-512.png")),
                       (256, os.path.join(CACHE, "ico.png"))):
        html = (f'<html><body style="margin:0;width:{size}px;height:{size}px;overflow:hidden">'
                f'<style>svg{{width:{size}px;height:{size}px;display:block}}</style>{svg}</body></html>')
        tmp = os.path.join(CACHE, f"icon-{size}.png")
        raster.render(html, tmp, size, size, transparent=True)
        Image.open(tmp).convert("RGBA").crop((0, 0, size, size)).save(dest)
    Image.open(os.path.join(CACHE, "ico.png")).save(os.path.join(SITE, "favicon.ico"),
                                                    sizes=[(16, 16), (32, 32), (48, 48), (64, 64)])
    print(f"  icons from the '{design.DEFAULT_LOGO}' mark: favicon.svg/.ico, apple-touch-icon, 192, 512")


def render_dapple():
    """Leaf shadows for the day sections: soft, blurred, tileable-ish. Generated, not photographed."""
    import random
    out = os.path.join(IMG, "dapple.webp")
    if os.path.exists(out) and not FORCE:
        return
    rnd = random.Random(11)
    W, H = 1400, 900
    im = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(im)
    for _ in range(26):                       # clusters of leaves along unseen branches
        cx, cy = rnd.uniform(-100, W + 100), rnd.uniform(-100, H + 100)
        spread = rnd.uniform(60, 190)
        for _ in range(rnd.randint(14, 34)):
            x, y = rnd.gauss(cx, spread), rnd.gauss(cy, spread * .7)
            L, w = rnd.uniform(34, 86), rnd.uniform(.32, .5)
            a = rnd.uniform(0, math.pi)
            pts = []
            for k in range(24):
                t = k / 23 * 2 * math.pi
                px, py = math.cos(t) * L / 2, math.sin(t) * L / 2 * w * (1 - .35 * math.cos(t))
                pts.append((x + px * math.cos(a) - py * math.sin(a), y + px * math.sin(a) + py * math.cos(a)))
            d.polygon(pts, fill=255)
    im = im.filter(ImageFilter.GaussianBlur(9)).filter(ImageFilter.GaussianBlur(7))
    rgba = Image.new("RGBA", (W, H), (20, 40, 18, 0))
    rgba.putalpha(im.point(lambda v: int(v * .85)))
    # Blurred to nothing finer than ~15 px, so half size loses nothing and CSS scales it back.
    rgba = rgba.resize((W // 2, H // 2), Image.LANCZOS)
    rgba.save(out, "WEBP", quality=80, alpha_quality=100, method=6)
    print(f"  dapple.webp {os.path.getsize(out) / 1024:.0f} KB")


def main():
    os.makedirs(IMG, exist_ok=True)
    os.makedirs(VID, exist_ok=True)
    old = json.load(open(MANIFEST)) if os.path.exists(MANIFEST) else {}
    photos = {s: render_photo(s, spec, old.get("photos", {}).get(s)) for s, spec in PHOTOS.items()}
    film = render_film()
    render_dapple()
    json.dump(dict(photos=photos, film=film), open(MANIFEST, "w"), indent=1)
    render_share_card("night-firepit")
    render_icons()
    json.dump(dict(photos=photos, film=film), open(MANIFEST, "w"), indent=1)

    # Renditions from an earlier width setting would otherwise ride along in
    # the upload. They are moved aside, not deleted.
    keep = {f"{s}-{w}.webp" for s, p in photos.items() for w in p["widths"]}
    keep |= {f"{s}-bd.webp" for s, p in photos.items() if p.get("backdrop")}
    keep |= {"og.jpg", "icon-192.png", "icon-512.png", "dapple.webp", FILM["out"] + ".webp"}
    stale = [f for f in os.listdir(IMG) if f not in keep]
    if stale:
        aside = os.path.join(CACHE, "stale")
        os.makedirs(aside, exist_ok=True)
        for f in stale:
            os.replace(os.path.join(IMG, f), os.path.join(aside, f))
        print(f"  moved {len(stale)} stale renditions -> build/.cache/stale")

    total = sum(os.path.getsize(os.path.join(IMG, f)) for f in os.listdir(IMG))
    print(f"  {len(photos)} photos - site/img {total / 1048576:.1f} MB - manifest -> build/media-manifest.json")


if __name__ == "__main__":
    main()
