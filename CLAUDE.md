# Mianzi Food Garden — project memory

Read this first. Then `STATUS.md` for what is open, `PLAN.md` for the why.

## What this is

Marketing website for **Mianzi Food Garden**, a bamboo-walled garden restaurant,
grill and bar in Kenya (*mianzi* = bamboo, Swahili). Client of Allen's
consultancy. Goal: attract diners and event bookings; conversion is a
**WhatsApp message**.

Started 23/11/2026. Media received 17/11/2026 (shot 16/11/2026 on a phone).

## Layout

| Path | What |
|---|---|
| `site/` | **The website.** Upload its contents to `public_html`. Committed. |
| `build/facts.py` | Single source of truth for every business fact. `verify()` on import. |
| `build/design.py` | The four palettes + `DEFAULT_PALETTE` / `DEFAULT_LOGO`. `verify()` checks contrast. Writes `site/css/palettes.css`. |
| `build/brand.py` | The four marks, the wordmark (cut from Fraunces), the fence, the per-page SVG sprite. |
| `build/raster.py` | Headless Edge: renders icons and the share card from the same SVG/HTML. |
| `build/photos.py` | Photo register: slug → source, alt, gallery tag, quality tier, stock credits; `RETIRED`. |
| `stock/` | Stock food photos (credited). Source files, committed. |
| `build/build.py` | Writes all pages, sitemap, robots, manifest, `.htaccess` (from `htaccess.conf`). |
| `build/media.py` | Client originals → WebP renditions, video, share card, icons. |
| `build/check.py` | Post-build checks (links, images, h1, meta, CSP hash, retired claims, budgets). |
| `build/serve.mjs` | Local server mirroring `.htaccess` (port 8340); re-reads the CSP on every request. |
| `build/shoot.cjs` | Headless Edge captures at 390 px and 1440 px; overflow + console errors. |
| `build/probe.cjs` | Scrolls one selector into view on the live page, waits, captures the viewport + console errors. For embeds, lazy media, pinned sections. Takes a bare page name (`visit`), since Git Bash rewrites `/visit`. |
| `build/mobile.cjs` | Mobile audit: 6 viewports, overflow/offscreen/tap targets/tiny text/gutters. Must say "All clean". |
| `.github/workflows/pages.yml` | Pushes `site/` to `gh-pages` (Pages staging) on push to `main`. No Pages settings needed. |
| `build/raster.cjs` | Renders an HTML file to PNG over CDP (icons, share card), called by `raster.py`. |
| `build/zip.py` | Upload zip with `.htaccess` at the top. Refuses a preview build. |
| `posters/posters.py` | Festive posters: `SCHEDULE` + facts → 4 PNGs (4:5) in the chosen Bold Script type (Great Vibes + Montserrat, `FONT_SETS`) via `posters/render.cjs`, layout-checked. One schedule, four backgrounds; `LAYOUTS` holds five arrangements; `DEFAULT_LAYOUT = "tiles"` is exported (client's pick 19/12/2026), the rest redraw with `--iterations`. Fonts (OFL) in `posters/fonts/`. |
| `posters/decorations.py` | Cuts the real CC0 decoration photos (`posters/deco/src/`) into the poster layers. Credits in `posters/deco/CREDITS.md`. |
| `media *.jpeg/.mp4/.zip` | Client originals. Never modified. Zips unpack to `_source/` on demand. |

Hand-written: `site/css/site.css`, `site/js/site.js`, `build/htaccess.conf`.
Everything else in `site/` is generated — edit the generator, not the output.

## Settled decisions — do not re-litigate

- **Art direction "Bamboo & Ember."** Night forest `#0B130E`, cream `#F6F0E4`,
  bamboo gold `#D8B46A`, ember `#E8692B`. Fraunces (display) + DM Sans (body),
  self-hosted. Sections alternate night/day.
- **Day ↔ Night hero switch** is the signature. Defaults to the visitor's clock
  (night from 18:30 to 06:00), remembered for the session.
- **Options live in one build, not three sites.** Four palettes × four marks, switched
  live by the preview's Design panel and shown side by side on `/brand`. The client
  picks; `design.py` records the pick; a release ships only that.
- **Pending facts are typed, never guessed.** `Pending(...)` in `facts.py` renders a
  fake-looking placeholder in preview, lights up in the Preview pill, and blocks
  `--release`. JSON-LD only ever carries confirmed facts.
- **No unverified claims in copy.** Removed and guarded by `check.py` RETIRED list:
  "inclusive of VAT", "kitchen closes", "talk shows", "every evening",
  "inside the grounds", "almond" (tree species not confirmed).
- **CSP allows the one inline script by hash**, not `unsafe-inline`. `build.py`
  stamps the hash into `.htaccess`; `serve.mjs` reads the policy from that file.
- **Logo: Garden Seal, chosen and locked 02/12/2026** (`design.DEFAULT_LOGO`, `LOGO_LOCKED`).
  Previews and releases carry only the seal. Do not reopen the concept round.
- **Logo concepts** (`build/brand.py`): Bamboo M (default) · Lantern · Grove · Seal.
  Marks carry role classes (culm/leaf/ember/hole), never colours; CSS colours them
  per palette and context through `--mk-c/-l/-e/-h`. A client logo replaces them in
  `brand.py`; icons and share card re-render via `media.py --force`.
- **Wordmark** is outlined from Fraunces (wght 520, opsz 110) with both i's dotted by
  ember leaves. It is a vector, not live text; the link carries the accessible name.
- **Motion budget:** every effect is off under `prefers-reduced-motion`; scroll-linked
  work shares one rAF pass; canvases run only while on screen.
- **Photo policy (v3):** client photos carry a quality tier in `photos.py`. A = day,
  any size. B = night (phone night-mode smear): small cards or softened backdrops only,
  never a large feature. Retired photos stay listed in `RETIRED` and `check.py` fails if
  one reappears. Weak-photo sections use gradient art instead.
- **Stock food** lives in `stock/` with credits (`stock/CREDITS.md`, `/credits`). Never in
  the gallery. Replace with the kitchen's own photos when they exist.
- **Effects budget:** `design.EFFECTS`. The client asked for a calmer site; most motion
  is off. `build.finalise()` strips the markup of switched-off effects.
- **Location** is confirmed from the client's Maps pin: Embu, Embu County, plus code
  CGW4+C7 Embu, GEO -0.5539917, 37.50569, listing CID in `facts.MAPS_CID`. `verify()`
  fails if GEO leaves the plus-code cell. Directions sentence still `Pending`.
- **Map embed** sits in a frame with its info bar *below*, never overlaid: Google's logo
  and attribution must stay visible. CSP `frame-src` is Google only.
- **Booking = a sheet that writes the WhatsApp message.** `[data-book]` links open
  `build.booker()` (a `<dialog>`); no JS means a plain wa.me link. Hours are still `Pending`,
  so the time choice is Lunch/Afternoon/Evening, never clock slots, until hours are confirmed.
- **Menu is a draft** built from what the photos show + the standard Kenyan garden
  grill. Prices are `None` and are not rendered until supplied.

- **Festive programme is posters only, not on the website** (client's call, 16/12/2026). A festive
  section with bookable night tickets was built and removed; do not re-propose it.
- **Poster type: Bold Script** (Great Vibes + Montserrat), chosen 15/12/2026 over Classic and
  Engraved. No lit tree, no glow dots, no fence on the posters.
- **Poster layout: Date tiles** (client, 19/12/2026), over Marquee, Timeline, Gold ribbon and the old card.
- **Poster type: two sizes only** (client, 19/12/2026): 52 px and 28 px; only "Festive" and the logo lockup differ.
  Contrast (gold, weight, capitals) marks the hierarchy, not size. Place reads just "Embu".
- **Posters (client, 15/12/2026):** brand lockup big and bold, the seal with a plate under the
  bamboo (`brand.py` `sealp`, posters only; the site keeps the locked seal), a see-through
  programme card, no small print. Keep every poster text at 18 px or more at 1080 wide.

## Layout lessons already paid for

- Text over photo tiles needs a heavy bottom gradient (`.tile::before`, .97 → 0 at 72%);
  the plate and pool-table photos are bright and washed the captions out.
- Portrait photos at 800 px blew the 220 KB budget → portraits render at 600/1200.
- Grass and foliage compress badly; large renditions are 1400 px at q64.
- `shoot.cjs`: the borrowed Viwanda script waited on `.intro` (a loader there); here
  `.intro` is a real section, so that wait is disabled.
- Long menu units ("Quarter · half · whole") squeezed names in the two-column menu;
  units now sit on their own line under the dish name.

- A `<use>` of a `<symbol>` renders from 0,0 of the referencing SVG. Giving that SVG
  the symbol's own (offset) viewBox pushed the wordmark down a full ascender onto
  "Food Garden". Referencing SVGs now use `0 0 w h` plus `aspect-ratio`.
- Section-theme ink leaks into photo cards: bento cards on the paper section
  inherited dark text. Cards set their own `color`.
- The photo layer of a card must sit under its caption gradient (`.tile-media{z-index:-1}`).
- Fence nodes drawn as gaps read as a barcode; plain poles with a second, taller row
  behind read as a palisade. The mask tile is a fixed 720 px wide so poles stay
  bamboo-thick on phones.
- `shoot.cjs` must scroll with `scroll-behavior: auto`, or the smooth scroll never
  reaches the lower sections and their reveals never fire. Pinned and sticky sections
  (the day arc, the spaces) can't be judged from a full-page capture; probe them live
  at several scroll depths.
- A local server that read the CSP once at start blocked the new inline script after a
  rebuild. It reads `.htaccess` per request now.

- A `<span>`/`<button>` inside a `theme-day` section inherits the day ink: a dark bar in a
  light section (the home map bar) needs `on-dark` on the bar itself, or the mark and
  `btn-line` go dark-on-dark.

- A single-column grid of `1fr` is `minmax(auto, 1fr)`: one `white-space: nowrap` button
  set its min-content and pushed the events page to 324 px at 320. Use `minmax(0, 1fr)`.
- Bigger tap areas on inline links without moving anything: padding plus equal negative
  margin (`.btn-line`), with the underline drawn at `calc(100% - 8px)`.
- Repo: `github.com/murayaallen/Mianzi-Food-Garden` (public, for free Pages). Staging:
  `murayaallen.github.io/Mianzi-Food-Garden/`. Previews are noindex + robots-blocked.

## Commands

```bash
python build/media.py        # after adding/changing photos (incremental; --force to redo)
python build/build.py        # preview build   ·   --release once facts.py has no Pending
python build/build.py --dry-release   # what a release would ship, into build/.cache/release-dry/
python build/check.py        # must pass        ·   --release before uploading
node build/serve.mjs         # http://127.0.0.1:8340/
node build/shoot.cjs <out>   # needs the server; SHOOT_DAYPART=night for the night hero
node build/mobile.cjs        # mobile audit, every page × 6 viewports (needs the server)
node build/probe.cjs visit .map-stage out.png 390 844   # one section, live
python build/zip.py          # dist/mianzi-food-garden-website.zip  (--preview for staging)
```
