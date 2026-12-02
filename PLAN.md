# Mianzi Food Garden — Website Plan

> *Mianzi* is Swahili for **bamboo**. The garden is walled in it, lit by it (the
> perforated bamboo lantern posts) and named for it. The site is built on that.

---

## 1. What the media tells us

20 unique photos (`media 8` and `media 13` are the same file) and two videos,
all shot on a phone on 16/11/2026.

| What we see | Evidence | What it becomes on the site |
|---|---|---|
| Bamboo-walled garden, deep lawns, wide almond trees | Every daytime shot | The brand idea and the palette |
| Perforated bamboo lantern posts, red-lit bases | `media 7`, `media 8`, night set | A recurring dot-perforation motif |
| Canopied fire pit, guests in circles round it | `media 9`, zip3 21.14 / 21.15 / 21.21 | The night hero; "Fire-pit evenings" |
| LED-strip trees (red, blue, violet) | `media 4`, `media 6`, zip3 21.05 | Night atmosphere, gallery |
| Grill food — chicken & chips | zip3 21.07 | "From the grill"; menu |
| Menu boards on a post ("BEEF", ½ kg / 1 kg rows) | `media 10` (unreadable at this size) | Choma sold by weight — prices still needed |
| Pool table under a bamboo canopy | `media 2` | "Pool under the lights" |
| Football on a screen by the fire | zip3 21.29.39 (1), 21.29.39 | "Match nights" |
| Panel / talk-show recording, sound desk, crowds | zip3 video, 21.12, 21.13 | Events & private hire; media shoots |
| Gravel car park under trees | zip3 21.24 | "On-site parking" |
| 49 s daytime walk-round video | `media 11` | "Walk the garden" film band |

**Two moods, one place.** By day it is shade and green; by night it is fire,
lanterns and coloured light. The site makes that its signature.

---

## 2. Who we are attracting, and what they need

| Visitor | Wants to know | Answered by |
|---|---|---|
| Friends planning a night out | Is it lively? Fire, drinks, football? | Night hero, experiences, gallery |
| Families / weekend lunch | Is it shaded, calm, safe, is there parking? | Day hero, intro, visit page |
| Office / church / group organisers | Can we hire it? How many? Sound, food? | Events page + WhatsApp enquiry |
| Anyone on a phone | Where is it, when is it open, how do I book? | Sticky "Book a table", visit page, footer |

The conversion is a **WhatsApp message** — that is how Kenyan diners book.
Every page has one tap to it. Email is the fallback.

---

## 3. Art direction — "Bamboo & Ember"

| Element | Decision |
|---|---|
| Signature | **Day ↔ Night switch** in the hero. Defaults to the visitor's clock (night after 18:30). Day shows the shaded lawn; night crossfades to the fire pit with rising embers. |
| Palette | Night forest `#0B130E` · forest `#1F3A28` · leaf `#7FA64B` · bamboo gold `#D8B46A` · ember `#E8692B` · cream `#F6F0E4` |
| Rhythm | Sections alternate dark (night) and cream (day), so scrolling the page *is* the day-to-night story |
| Type | **Fraunces** (display, roman + italic) — warm, hospitable, premium. **DM Sans** (body) — friendly, clean at 15–18 px. Both self-hosted. |
| Motifs | 1. Bamboo-culm rule (stalks with nodes) at section seams and footer. 2. Lantern perforation dots from the real lamp posts. 3. Film grain over everything. Used with intent, not on every block. |
| Frames | Photos sit in layered frames: offset gold hairline, inset border on hover, real shadow — never flat tiles |
| Motion | Hero crossfade, push-in and scroll parallax; embers at night; bamboo-curtain page transitions; headlines rising word by word; images opening like windows; a pinned "day at Mianzi" scroll story with a sun dial; stacking space cards; scroll-driven statement lines and marquees. All off under `prefers-reduced-motion`. |
| Logo | No logo supplied. Four complete concepts on `/brand` — **Bamboo M** (default: two culms, leaves for the V, a flame at the join), **Lantern** (the garden's perforated lamp post), **Grove** (three cut culms), **Seal** (round stamp) — and a wordmark outlined from Fraunces with leaf-dotted i's. |
| Palettes | Four complete token sets, switchable live in preview: **Bamboo & Ember** (default), **Lantern Green**, **Clay & Charcoal**, **Midnight Garden**. |
| Atmosphere | Fireflies and a pointer-following lantern glow in night sections; dappled leaf shadow over day sections; bamboo-fence dividers where day turns to night. |

---

## 4. Site map

| URL | Page | Job |
|---|---|---|
| `/` | Home | The whole story in one scroll; gets the booking |
| `/menu` | Menu | Grill, plates & sides, drinks — printed-menu styling |
| `/events` | Events & private hire | Event types, what the garden gives you, how booking works, enquiry form → WhatsApp |
| `/gallery` | Gallery | Day / Night / Food & events filter, full-screen lightbox |
| `/visit` | Visit us | Hours, location, directions, parking, FAQs, contact |
| `/404` | Not found | Branded, real 404 status |

### Home, top to bottom

1. **Hero** — day/night switch, headline, *Book a table* + *See the menu*, three facts strip
2. **Karibu** — "Mianzi is Swahili for bamboo", layered photo pair, rotating badge, three promises
3. **What's on** — bento of five experiences (fire pits, grill, match nights, pool, shaded lunches); swipe deck on phones
4. **Walk the garden** — the walk-round video in a bamboo-framed player
5. **From the grill** — menu teaser on paper, plate in a rotating-text ring
6. **Host it here** — full-bleed night gathering, glass panel, event types, CTA
7. **Gallery marquee** — two rows drifting in opposite directions
8. **Visit** — hours, find us, talk to us
9. **Closing CTA** — ember glow, "Your table is under the trees"

---

## 5. Build — same standard as Vistex and Cloud Paints

- **Zero-build at runtime.** Static HTML/CSS/vanilla JS in `site/`. Upload the folder.
- **One generator, one source of truth.** `build/facts.py` holds every business fact
  (phone, hours, address, menu, domain). `verify()` runs on import. `build/build.py`
  writes every page, sitemap, robots and JSON-LD from it. Output is committed.
- **Unconfirmed facts are typed, not guessed.** Anything the client has not given us is a
  `Pending` value: it renders as a clearly fake placeholder in preview builds, appears in
  the on-page *Preview* pill, and `python build/build.py --release` **refuses to build**
  until it is filled.
- **Media pipeline.** `build/media.py` → WebP at 800 / 1600 px, share card 1200×630,
  walk-round video re-encoded muted for the web with a poster frame.
- **Server parity.** `.htaccess` (clean URLs, real 404, HTTPS, CSP, caching) copied from
  the Cloud Paints rules already proven on LiteSpeed; `build/serve.mjs` mirrors it locally.
- **Checks.** `build/check.py` — links, images, alt text, one `h1`, meta lengths,
  canonical, sitemap, CSP parity, page weight. `build/shoot.mjs` — phone + desktop
  captures with overflow and console-error detection.
- **SEO.** Per-page title / description / canonical / Open Graph; `Restaurant` JSON-LD
  (only confirmed fields are emitted); sitemap + robots in the upload zip; Google Business
  Profile and Search Console at launch.

---

## 6. What we need from the client before launch

| # | Item | Why it blocks |
|---|---|---|
| 1 | Phone / WhatsApp number | Every *Book* button |
| 2 | Exact location + Google Maps pin | Visit page, map, JSON-LD, Google Business Profile |
| 3 | Opening hours (each day) | Hero facts, visit page, footer, JSON-LD |
| 4 | Menu with prices (photo of the boards is enough) | Menu page is currently a draft |
| 5 | Domain name (e.g. `mianzifoodgarden.co.ke`) | Canonicals, sitemap, share cards |
| 6 | Instagram / Facebook / TikTok handles | Footer, JSON-LD `sameAs` |
| 7 | Logo (if one exists) | Replaces the provisional mark |
| 8 | Event capacity; sound / tents / catering offered | Events page specifics |
| 9 | Email address | Enquiry fallback |
| 10 | Daylight food photos (choma platter, drinks) | The weakest set today — one shot of food |

---

## 7. Launch checklist

1. Fill `build/facts.py` → `python build/build.py --release` passes
2. `python build/check.py` and `node build/shoot.mjs` clean
3. `python build/zip.py` → upload to `public_html`, extract here
4. Verify HTTPS, `/menu` clean URL, `/nope` returns 404
5. Google Business Profile (photos, hours, menu link) · Search Console + sitemap
6. Share the link on WhatsApp — check the preview card renders
