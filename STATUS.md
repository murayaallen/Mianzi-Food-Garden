# Mianzi Food Garden — status

_Updated 19/12/2026 — preview v3 · booking sheet · festive posters_

## Festive-season posters (15/12/2026)

Four 4:5 posters (2160 × 2700 px, Instagram/WhatsApp/Facebook), same information on each,
one per client background photo (`background 1–4.jpeg`, received 15/12/2026): pool, day
garden, garden lights, fire pit. **Type: Bold Script, chosen 15/12/2026**: Great Vibes *Festive*
+ Montserrat (SIL OFL, `posters/fonts/`). Output `posters/out/script/poster-*.png`, side by side in
`posters/out/sheet-script.jpg`. Build: `python posters/posters.py`. Classic (Playfair) and Engraved
(Cinzel + Cormorant) were shown and dropped; do not reopen.
**Ready to post:** `posters/final/`: `Mianzi Festive Season 1–4 - <name>.jpg` (2160 × 2700,
print/WhatsApp) plus `(1080x1350).jpg` copies (Instagram/Facebook native size). `posters.py` now
writes these itself once every check passes (`--no-export` for drafts).
**Not in git (public repo):** the client's fairy-light `.avif` (Freepik) and `images.jfif` (tree, unknown
origin), and their cut-outs. Without them the posters build with no fairy lights (a note says so);
to bring the lights back, copy the `.avif` across and convert it to `posters/deco/src/fairy-lights.png`.
The finals of 19/12/2026 were built on the machine that has them, so the fairy lights are back.

- **Redesign (15/12/2026, client's brief):**
  - **Brand big and bold:** seal 200 px and wordmark 126 px high (at 1080 wide), the wordmark
    thickened with a stroke, "FOOD GARDEN" in 700 weight, a dark pool behind so the garland
    never eats it. The check fails if the brand drops below 8 % (wordmark) / 12 % (seal) of the height.
  - **Seal with a plate:** the grove stands on a plate with the ember under it (food over the
    fire). `brand.py` shape `sealp`, posters only: it is in `SHAPES`, not `MARKS`, so the site
    still carries the locked Garden Seal. Roll it out to the site only if the client asks.
  - **See-through programme card:** the shade and the card are both much lighter; the words
    carry their own shadow. Poster 4 has a soft dark veil over the grey face-blur patch that
    the darker card used to hide.
  - **Layout: Date tiles, client's pick 19/12/2026** (`DEFAULT_LAYOUT` in `posters.py`; exported to `final/`).
    One 960 px column on the brand's left edge: centred headings alike, the season items on one row
    (24 px, ember diamonds) with the menu under them, three equal event tiles, every line on one line.
    The other iterations (Marquee, Timeline, Gold ribbon) and the old card ("ledger") stay in `LAYOUTS`;
    `--iterations` redraws them into `posters/out/iterations/`.
  - **Type and copy (client, 19/12/2026, after the tiles pick):** two type sizes only, 52 px (Season, dates,
    phone) and 28 px (everything else); "Festive" and the logo lockup are the only exceptions. Distinction
    is by gold, weight and capitals. The sign-off is Montserrat now, not script. `check()` fails on a third
    size (`data-two-sizes`). Copy: "Competitive games" (was pool; cue icon kept), "Midnight fireworks
    display", place just "Embu".
  - **Legibility vs photo (client, 19/12/2026: "some text is not visible", then "now the background is barely
    visible"):** darkness only where the words are: a tight glow behind each heading, frosted cards (the photo
    blurred 5 px behind a .5 tint), a soft pool behind "Season", brighter gold on dates and headings. No
    full-width wash. The build measures contrast (words hidden, each line against the brightest 5 % behind
    it, shadow ignored); `MIN_CONTRAST = 4.5` (WCAG AA). 7:1 was reached once but blacked out the photos.
    Finals, weakest line: 5.6 / 6.1 / 8.6 / 5.3 : 1.
  - **Programme (client, 19/12/2026, second brief):** the card has two parts.
    *Throughout the festive season:* great music · competitive games · your favourite food (goat ribs,
    nyama choma, kienyeji chicken, soup), with gold icons (music note added in `posters.py`).
    *Special events:* Thu 24 Dec, Christmas Eve, midnight fireworks display · Fri 25 Dec, Christmas Day, "Christmas in the garden" (added on request; the line under it is ours, confirm with the client) · Thu 31 Dec, New Year's Eve,
    fireworks display. Data: `SEASON_LABEL`, `ALL_SEASON`, `FARE`, `EVENTS_LABEL`, `PROGRAMME`.
    The render check now also fails if any line in the card comes within 25 px of its edge
    (proven against the first draft, where "Competitive pool" touched the rule).
  - **Small print removed:** the kicker, "under the trees at…", the programme header, the offer
    line (nyama choma · fire pits · cold drinks · pool) and the plus code. Nothing on the poster
    is under 18 px at 1080 wide now.

- **Professional pass (15/12/2026, client's call):** lit tree removed; random glow dots and the
  fence silhouettes gone; every title line on one left edge; schedule as a ruled table (double
  gold hairline, solid row rules, diamond markers on the two main nights); bottom band with a
  double gold rule and a vertical divider between booking and location. The check now also fails
  if a bauble touches the title, the cluster touches the schedule, or a set's fonts did not load.

- **Content** follows the client's sample (`sample concept.jpeg`, another venue's flyer, kept
  out of git): Sun 20 Mugithi Night · Thu 24 Christmas Eve · Fri 25 Christmas Party · Sat 26
  Boxing Day · Sun 27 Mugithi Sunday · Thu 31 Crossover Night · Fri 1 Jan New Year Party.
  Weekdays checked against the 2026/27 calendar in `verify()`.
- **Left off on purpose:** the sample's artist and DJ (that venue's line-up). If Mianzi has
  its own act, set `HEADLINER` in `posters/posters.py` and rebuild: it prints under the schedule.
- Phone, name, area and plus code come from `build/facts.py`. The render check fails on
  text outside the safe area, clipped event names, panel/band collisions, a missing fact
  or a font that did not load.
- Poster 4's photo is mirrored: the guest (and the blur patch over their face in the
  original) sits behind the schedule panel; the fire pit is in the open.
- (Superseded by the redesign: the seven-night schedule and the offer line are gone.)
- **Real decorations (15/12/2026):** the drawn lights, baubles and star are replaced by
  photographs, all CC0 from Wikimedia Commons (credits in `posters/deco/CREDITS.md`): a fir
  garland and corner with cones, bronze baubles and bells; two red baubles on gold threads;
  a silver/champagne cluster on the band. (The lit paper star beside the headline was removed
  at the client's request, 15/12/2026.)
  `posters/decorations.py` cuts them from `posters/deco/src/` and reruns when a source changes.
  The render check now also fails if the cluster touches the location text.
- **Client images added (15/12/2026):** golden fairy lights draped over the top garland
  (screen-blended; the file's fake checkerboard "transparency" is crushed out). The lit tree
  (`images.jfif`) is cut but **no longer used** (removed 15/12/2026).
  **Licence open:** the lights look like a Freepik download (credit needed unless Premium).
  See `posters/deco/CREDITS.md`.
- **No contact button (15/12/2026, client's call):** the orange pill is gone; the number is set
  large in the set's display face under a "Book a table · WhatsApp or call" label with small
  WhatsApp and phone icons. Type enlarged throughout (events 29–36 px, dates 38–42 px at 1080 wide).

## Booking sheet (03/12/2026)

- Every **Book a table** button (header, floating phone button, CTA bands, home/visit
  cards) now opens a short sheet: **Day** (Today / Tomorrow / another day with a date
  picker, no past dates), **Time** (Lunch / Afternoon / Evening, pre-picked from the
  clock), **Guests** (stepper), **Seating** (under the trees / by the fire / near the
  screen / anywhere), name, optional note. A live line sums it up ("Saturday 12 December ·
  Evening · 5 guests"); **Send on WhatsApp** opens a chat with the booking written out.
  Name is remembered on the device. Bottom sheet on phones, centred card on desktop.
- Without JS, or Ctrl/Cmd-click, the buttons are still plain WhatsApp links. The footer
  "WhatsApp us" and the visit card's "Message on WhatsApp" stay plain (general chat).
- Verified headless at 320, 390 and 1440: validation, date picker, stepper, the composed
  message and the number (`wa.me/254725967235`), focus returns to the button on close.
- **Menu tabs on phones** read Grill · Plates · Sides · Bar and fit at 320 px with no
  sideways scroll (screen readers still hear the full names).
- `check.py` all pass; `mobile.cjs` all clean (8 pages × 6 viewports).

## Location confirmed (02/12/2026)

From the client's Google Maps pin: listing "MIANZI FOOD GARDEN, Embu", plus code
**CGW4+C7 Embu**, GEO **-0.55394, 37.50569** (Manyatta, Embu County; about 6 km ESE of
Embu town centre). `facts.py` now carries `AREA = "Embu"`, `COUNTY`, `PLUS_CODE`, `GEO`
and `MAPS_CID`. Every "Get directions" / "Open in Google Maps" button opens the listing
itself (`maps.google.com/?cid=…`); JSON-LD gains address region, geo and `hasMap`.
`verify()` fails if GEO drifts outside the plus-code cell. Still owed: the directions
sentence (road, turn-off, landmark).

## Logo locked: Garden Seal (02/12/2026)

`design.DEFAULT_LOGO = "seal"`, `LOGO_LOCKED = True`: previews now carry only the seal
(no logo picker, no remembered override; `/brand` shows the chosen mark, palettes still
switchable). Favicons, app icons and the share card re-rendered from it. `facts.LOGO`
confirmed. The other ten concepts stay in `brand.MARKS` as the archive.

**Contact confirmed (03/12/2026):** phone/WhatsApp **+254 725 967 235**; email
**alcarhireservices@gmail.com** (interim, "for now": swap for a domain address when
`DOMAIN` is live). Every Book/WhatsApp button, call link, footer and JSON-LD now carry them.

## Mobile pass and staging on GitHub Pages (02/12/2026)

- **`build/mobile.cjs`** audits every page at 320, 360, 390, 414, 768 and 844×390
  (landscape): overflow, elements past the screen edge, tap targets under 40 px, text
  under 12 px, unequal gutters. Result: **all clean, 8 pages × 6 viewports**.
- Fixed on the way: events page overflowed at 320 px (an unwrappable button set the
  single-column grid's min-content; grids are now `minmax(0, 1fr)` and buttons wrap
  under 420 px); text links, footer links, phone/email and the copy button now have
  40–44 px hit areas without changing the visual rhythm; labels raised to 12 px; hero
  kicker stays on one line at 320 px; the preview's Design button shares the bottom row
  with Book a table on phones.
- **Preview builds are noindex** on every page and `robots.txt` disallows everything;
  release builds are indexable (bar brand/credits/404). `check.py` enforces both ways.
- **Staging:** `.github/workflows/pages.yml` pushes `site/` to the `gh-pages` branch on
  every push to `main`; Pages serves that branch: https://murayaallen.github.io/Mianzi-Food-Garden/
  (.htaccess does nothing there; clean URLs still work because Pages serves `menu.html`
  for `/menu`.) The live site is still the release zip on `public_html`.

## Live map and local search (02/12/2026)

- **Map embed** (`build.map_stage()`): Google's keyless embed of the listing, lazy-loaded,
  in a gold frame with the listing bar *under* the map, never over Google's logo or
  attribution. Full size in "Getting here" on `/visit`, slimmer under the visit cards on
  the home page. Buttons: **Start directions** (turn-by-turn to the pin) and **View the
  listing** (`?cid=`). CSP `frame-src` allows only `www.google.com` and `maps.google.com`.
  Verified live (`build/probe.cjs`): renders at 390 and 1440 px, no console or CSP errors.
- **Way-finding** on `/visit`: area, plus code with a Copy button, parking.
- **Embu in the copy:** titles and descriptions of home, menu, events, gallery and visit;
  hero kicker "Mianzi Food Garden · Embu"; new first FAQ "Where exactly are you?"; JSON-LD
  description. Footer "Embu, Embu County" links to the map.
- **Phones:** dish cards (home "From the grill", menu "On the table") sit two to a row.
- Google's listing shows **4.3 ★ from 6 reviews** (02/12/2026). Not quoted on the site:
  too few to lead with, and it drifts. Ask the client to gather reviews; revisit at ~25.

## Logo iterations, round 2 (02/12/2026)

11 marks on `/brand` (4 originals + Bamboo M refined, The Gate, Bamboo Torch, Leaf M,
Culm Ring, Garden Arch, Monogram Seal). Review sheet:
`brand-sheets/logo-iterations-2026-12-02.png`. Which mark shows is generated CSS
(`brand.logo_css()`). Icons and the share card now render through `build/raster.cjs`
(CDP); Edge's `--screenshot` switch stopped writing files.

## v3 (02/12/2026): food, a calmer site, and the photo-quality problem

- **Food photography.** 15 stock photos in `stock/` (credits in `stock/CREDITS.md` and on
  `/credits`): goat choma, pork ribs, wings, beef fry & ugali, chicken & pilau, mukimo,
  ugali & sukuma, pilau, chips, fried fish, grill shots. Kenyan dishes from Wikimedia
  Commons (CC0 / CC BY-SA 4.0), grill items from Unsplash. They appear on the home page
  ("From the grill") and the menu ("On the table"); never in the gallery, which stays the
  venue only. The menu foot says dish photos are illustrative.
- **Draft menu extended:** pork choma, chicken wings, beef fry, chicken & pilau, fried
  tilapia, mukimo & chicken; sides now include pilau and chips. Still `Pending`.
- **Calmer by default.** `design.EFFECTS` is the motion budget. Off: page curtain, header
  hide/progress, word-by-word headlines, image wipes, parallax, fireflies, leaf shadows,
  card tilt. On: day/night hero with embers, gentle fade-ups, fence dividers. Removed from
  the home page: ticker, pinned "day at Mianzi", statement band, film (moved to the
  gallery), marquees (now a still mosaic). Events "spaces" no longer stack; a plain grid.
- **Photo quality.** Audit: day shots sharpness 1,900–3,700; night shots 370–1,550
  (night-mode smear, lens flare). Policy in `build/photos.py`:
  - Tier A (day): any size.
  - Tier B (8 night shots with a clear subject): small cards only, or a softened backdrop
    behind text (`-bd.webp`: night hero, events band).
  - 9 photos retired (`photos.RETIRED`), guarded by `check.py`.
  - Where a section leaned on weak night photos it now uses gradient art: "What's on"
    cards, and the heroes of gallery, brand, credits and 404.


## Built

| Page | State |
|---|---|
| `/` Home | Day/night hero (embers at night) · ticker · Karibu · **A day at Mianzi** (pinned scroll story, noon → late, sun dial) · What's on bento (tilt + glint) · walk-the-garden film · statement band (scroll-driven) · grill on night · private hire · gallery marquees · visit · closing CTA |
| `/menu` | Draft menu card · sticky section tabs · **The choma ritual** (3 steps) |
| `/events` | Event types · **The spaces** (5 cards that stack as you scroll) · On camera · facilities · booking steps + enquiry form → WhatsApp |
| `/gallery` | 30 photos · Day / Night / Food & events filter (cards re-deal) · lightbox |
| `/visit` | Hours · find us · talk to us · getting here · 9 FAQs |
| `/brand` | **Brand sheet** (noindex): 4 logo concepts, wordmark, 4 palettes, type, share card. In a release it shows only the chosen identity. |
| `/404` | Real 404, noindex |

### v2 additions
- **Identity:** four complete marks (Bamboo M · Lantern · Grove · Garden Seal), a custom wordmark cut from Fraunces with leaf-dotted i's, new favicons/app icons and share card rendered from the same SVG.
- **Palettes:** Bamboo & Ember (default) · Lantern Green · Clay & Charcoal · Midnight Garden. Every colour on the site is a token; all four pass the contrast checks in `design.verify()`.
- **Design panel** (preview only, bottom-left): switch palette and logo live across the whole site; list and highlight the facts still owed.
- **Motion:** bamboo-curtain page transitions, header that hides on the way down with a progress hairline, headlines rising word by word, images opening like windows, multi-speed parallax, hero fade/parallax on scroll, marquees that speed up with the scroll, pinned day arc, stacking space cards, rotating plate ring.
- **Atmosphere:** fireflies in night sections, pointer-following lantern glow, dappled leaf-shadow over day sections, bamboo-fence dividers (two rows of poles), embers in the night hero.

### Verified 23/11/2026
- `build/check.py` — all checks pass on 7 pages (links, images, alt, one h1, meta, canonical ∈ sitemap, CSP hash, retired claims, image budgets; brand and 404 noindex and out of the sitemap).
- `build/shoot.cjs` — every page at 390 px and 1440 px: no overflow, no console or CSP errors.
- Live probes: arc steps and sun dial at three scroll depths (desktop and phone), all four palette/logo combinations, reduced-motion rendering, gallery loads 30/30 images.
- `build/build.py --dry-release` — release output carries one mark, no Design panel, no stored-choice override; inline-script hash matches the CSP.

## Decide with the client
1. ~~**Logo**~~ — **Garden Seal chosen and locked 02/12/2026** (`design.LOGO_LOCKED`).
2. **Palette** — Bamboo & Ember is the default; three complete alternatives on `/brand`.
Set both in `build/design.py` (`DEFAULT_LOGO`, `DEFAULT_PALETTE`), then `python build/media.py --force` (icons, share card) and `python build/build.py`.

## Waiting on the client (blocks `--release`)

| Fact in `build/facts.py` | Needed |
|---|---|
| `DIRECTIONS` | Road, turn-off and nearest landmark (the pin is in; see below) |
| `HOURS` | Opening hours per day (placeholder 11:00–23:00 / Fri–Sat to 01:00) |
| `MENU` | Real items and prices — a photo of the menu boards is enough |
| `DOMAIN` | e.g. `mianzifoodgarden.co.ke` |
| `SOCIAL` | Instagram / Facebook / TikTok links |
| `EVENT_CAPACITY`, `EVENT_EXTRAS` | Capacity; sound, tents, set menus offered |

Copy to confirm in passing: walk-ins welcome (FAQ), choma sold by weight and the choma ritual steps (menu), the five space names on `/events` (descriptive, not official). Worth asking for: Google reviews to quote, and daylight food photos — there is still only one food photo.

## Next
1. Client picks logo + palette on `/brand` (staging zip or screenshots)
2. Fill `facts.py` → `build.py --release` → `check.py --release` → `zip.py`
3. Upload to `public_html`; verify HTTPS, `/menu`, `/nope` → 404
4. Google Business Profile + Search Console + sitemap
