"""
Mianzi Food Garden — HTML/SVG to PNG through headless Edge (or Chrome).

The favicons, app icons and the WhatsApp share card are drawn in SVG/HTML
with the site's own fonts, then photographed here, so the raster files are
exactly the vectors on the site. Fonts and images are inlined as data URIs:
a file:// page is not allowed to fetch them otherwise.
"""
import base64
import os
import subprocess
import tempfile

BROWSERS = [
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    "/usr/bin/google-chrome", "/usr/bin/chromium",
]


def browser():
    for b in BROWSERS:
        if os.path.exists(b):
            return b
    raise SystemExit("No Edge/Chrome found for rasterising icons and the share card.")


def data_uri(path, mime):
    with open(path, "rb") as fh:
        return f"data:{mime};base64," + base64.b64encode(fh.read()).decode()


def render(html, out, width, height, transparent=False):
    """Screenshot an HTML string at width x height into out (PNG)."""
    tmp = tempfile.mkdtemp(prefix="mz-raster-")
    page = os.path.join(tmp, "page.html")
    with open(page, "w", encoding="utf-8") as fh:
        fh.write(html)
    # Over the DevTools protocol (build/raster.cjs): Edge's --screenshot switch stopped
    # writing files after a browser update.
    here = os.path.dirname(os.path.abspath(__file__))
    args = ["node", os.path.join(here, "raster.cjs"), page, out, str(width), str(height)]
    if transparent:
        args.append("1")
    subprocess.run(args, check=True, timeout=120)
    if not os.path.exists(out):
        raise SystemExit(f"rasterise failed: {out}")
    return out
