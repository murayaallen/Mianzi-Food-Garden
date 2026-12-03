"""
Mianzi Food Garden — the single source of truth.

Every business fact the site states lives here and nowhere else: the build
reads it, the pages render it, the checks grep the output against it.

Anything the client has not confirmed is wrapped in Pending(...). A Pending
value renders as an obviously fake placeholder in a preview build and is
listed in the on-page "Preview" pill; `python build/build.py --release`
refuses to build while any remain. Nothing on this site is guessed and then
quietly shipped.

verify() runs on import, so a malformed fact fails loudly before a page is written.
"""
import re


class Pending:
    """A fact still owed by the client. `value` is the placeholder shown in previews."""

    def __init__(self, value, what):
        self.value, self.what = value, what

    def __str__(self):
        return str(self.value)

    def __repr__(self):
        return f"Pending({self.what!r})"


def val(x):
    return x.value if isinstance(x, Pending) else x


def is_pending(x):
    return isinstance(x, Pending)


# ---------------------------------------------------------------------------
# Identity
# ---------------------------------------------------------------------------
NAME = "Mianzi Food Garden"
SHORT = "Mianzi"
# Swahili: mianzi = bamboo. The garden is walled and lit with it.
TAGLINE = "Food garden · Grill · Bar"

DOMAIN = Pending("mianzifoodgarden.co.ke", "Domain name for the site")
LOGO = "Garden Seal"   # chosen from the /brand concepts, 02/12/2026 (design.DEFAULT_LOGO)

# ---------------------------------------------------------------------------
# Contact
# ---------------------------------------------------------------------------
# Display form, Kenyan style. The wa.me / tel: forms are derived, never typed.
PHONE = "+254 725 967 235"             # confirmed 03/12/2026; also the WhatsApp number
# Interim address supplied 03/12/2026 ("for now"); swap for a domain address once DOMAIN is live.
EMAIL = "alcarhireservices@gmail.com"

SOCIAL = Pending({
    "instagram": "https://www.instagram.com/",
    "facebook": "https://www.facebook.com/",
    "tiktok": "https://www.tiktok.com/",
}, "Instagram / Facebook / TikTok handles")

# ---------------------------------------------------------------------------
# Location
# ---------------------------------------------------------------------------
# From the client's Google Maps pin (02/12/2026): the listing "MIANZI FOOD GARDEN, Embu",
# plus code CGW4+C7 Embu (= 6GFVCGW4+C7). It sits in Manyatta, Embu County, about 6 km
# east-south-east of Embu town centre.
AREA = "Embu"
COUNTY = "Embu County"
PLUS_CODE = "CGW4+C7 Embu"
GEO = (-0.5539917, 37.50569)          # the listing's own pin (inside the plus-code cell)
MAPS_CID = "4361033931483069728"      # the Google Maps listing itself (reviews, photos, route)
DIRECTIONS = Pending("Road, turn-off and landmark to be confirmed",
                     "Directions: road, turn-off and nearest landmark")

# ---------------------------------------------------------------------------
# Hours — (label, opens, closes) in 24 h, East Africa Time
# ---------------------------------------------------------------------------
HOURS = Pending([
    ("Monday – Thursday", "11:00", "23:00"),
    ("Friday – Saturday", "11:00", "01:00"),
    ("Sunday", "11:00", "23:00"),
], "Opening hours for each day")

# ---------------------------------------------------------------------------
# What the photographs show — stated as fact on the site
# ---------------------------------------------------------------------------
FEATURES = [
    ("Garden seating", "Tables spread across deep lawns under wide shade trees"),
    ("Fire pits", "Canopied fire pits for the evening, with seats drawn round"),
    ("Grill & bar", "Choma, chicken and chips, cold drinks"),
    ("Match screenings", "The big games on screen, out on the lawn"),
    ("Pool table", "Under the bamboo canopy, lit for night play"),
    ("On-site parking", "A shaded car park on site"),
]

# ---------------------------------------------------------------------------
# Menu — DRAFT. Built from what the photos show (chicken & chips; a menu
# board headed BEEF with ½ kg / 1 kg rows) and the standard Kenyan garden
# grill. Prices are None until the client sends the boards.
# ---------------------------------------------------------------------------
MENU = Pending([
    dict(id="grill", title="Off the grill", kicker="Nyama choma", photo="food-choma-goat",
         note="Choma is sold by weight. Pick your cut and it goes straight onto the charcoal.",
         items=[
             dict(name="Mbuzi choma", desc="Goat, slow over charcoal, served with kachumbari", unit="½ kg · 1 kg", price=None, star=True, photo="food-choma-goat"),
             dict(name="Beef choma", desc="Prime cuts off the grill, salted and charred", unit="½ kg · 1 kg", price=None, photo="food-grill-fire"),
             dict(name="Pork choma", desc="Pork ribs and belly, grilled slow until the fat crisps", unit="½ kg · 1 kg", price=None, star=True, photo="food-pork-ribs"),
             dict(name="Kuku choma", desc="Grilled chicken, smoky and juicy", unit="Quarter · half · whole", price=None, photo="food-choma-grill"),
             dict(name="Chicken wings", desc="Sticky, charred and made for sharing", unit="6 · 12", price=None, photo="food-wings"),
         ]),
    dict(id="plates", title="Plates", kicker="From the kitchen", photo="food-beef-fry",
         note="Full plates for one, or order a few and share them round.",
         items=[
             dict(name="Beef fry", desc="Beef in a slow tomato, onion and dhania sauce, with ugali", unit=None, price=None, star=True, photo="food-beef-fry"),
             dict(name="Chicken & pilau", desc="Grilled chicken on spiced pilau rice", unit=None, price=None, photo="food-chicken-pilau"),
             dict(name="Fried tilapia", desc="Whole fish, fried crisp, with ugali and greens", unit=None, price=None, photo="food-fish-ugali"),
             dict(name="Mukimo & chicken", desc="Mashed potato, peas, maize and greens, with chicken and kachumbari", unit=None, price=None, photo="food-mukimo"),
         ]),
    dict(id="sides", title="Sides", kicker="To go with it", photo="food-ugali-sukuma",
         note="Add a side or two to share round the table.",
         items=[
             dict(name="Ugali", desc="Firm and fresh, made to order", unit=None, price=None, photo="food-ugali"),
             dict(name="Sukuma wiki", desc="Sautéed greens", unit=None, price=None, photo="food-ugali-sukuma"),
             dict(name="Pilau", desc="Rice cooked in spice and stock", unit=None, price=None, photo="food-pilau"),
             dict(name="Chips", desc="Plain or masala, straight from the fryer", unit=None, price=None, photo="food-chips"),
             dict(name="Mukimo", desc="Mashed potato, peas, maize and greens", unit=None, price=None),
             dict(name="Kachumbari", desc="Tomato, onion, dhania and chilli, cut fresh", unit=None, price=None),
             dict(name="Chapati", desc="Soft, layered, rolled by hand", unit=None, price=None),
         ]),
    dict(id="drinks", title="From the bar", kicker="Cold, and hot", photo=None,
         note="Ask at the bar for what is on today.",
         items=[
             dict(name="Cold beers & ciders", desc="Kenyan favourites and imports, ice-cold", unit=None, price=None),
             dict(name="Wines & spirits", desc="By the glass, the bottle or the tot", unit=None, price=None),
             dict(name="Sodas & water", desc="Chilled", unit=None, price=None),
             dict(name="Fresh juices", desc="Passion, mango and seasonal fruit", unit=None, price=None),
             dict(name="Dawa & hot drinks", desc="Honey, lemon and ginger for the cool evenings; tea and coffee", unit=None, price=None),
         ]),
], "Menu items and prices (current page is a draft)")

# ---------------------------------------------------------------------------
# Events
# ---------------------------------------------------------------------------
EVENT_TYPES = [
    ("cake", "Birthdays & celebrations", "Reserve a corner of the lawn or the whole garden, with the grill and the fire pits working for your guests."),
    ("briefcase", "Corporate & team days", "Get the team out of the office: meetings in the shade, then food and the fire once the work is done."),
    ("people", "Church & fellowship gatherings", "Open lawns with room to sit everyone together, in the shade or round the fire."),
    ("mic", "Panels, launches & shoots", "Panel discussions have been recorded on these lawns, with power on hand around the garden."),
    ("ball", "Watch parties", "Book the screen and a fire pit for your group on the big match nights."),
    ("leaf", "Family days & reunions", "Space to spread out, shade for the old, lawn for the young, and food for everyone."),
]
EVENT_CAPACITY = Pending(None, "Event capacity (seated / standing)")
EVENT_EXTRAS = Pending(None, "What events include: sound, tents, chairs, set menus")

# ---------------------------------------------------------------------------
# Derived forms — never typed by hand
# ---------------------------------------------------------------------------

def phone_digits():
    return re.sub(r"\D", "", val(PHONE))


def tel_href():
    return "tel:+" + phone_digits()


def wa_href(text=None):
    from urllib.parse import quote
    base = "https://wa.me/" + phone_digits()
    return base + ("?text=" + quote(text) if text else "")


def site_url(path=""):
    return "https://" + val(DOMAIN) + "/" + path.lstrip("/")


def pending_items():
    """(name, what) for every unconfirmed fact, in file order."""
    return [(k, v.what) for k, v in globals().items() if isinstance(v, Pending)]


# ---------------------------------------------------------------------------
# verify() — runs on import
# ---------------------------------------------------------------------------

def _in_plus_code(g, code):
    """True if (lat, lng) lies inside a 10-digit Open Location Code cell."""
    al, code = "23456789CFGHJMPQRVWX", code.replace("+", "")
    lat, lng, res = -90.0, -180.0, 20.0
    for i in range(0, 10, 2):
        lat += al.index(code[i]) * res
        lng += al.index(code[i + 1]) * res
        if i < 8:
            res /= 20
    return lat <= g[0] < lat + res and lng <= g[1] < lng + res


def verify():
    errs = []
    d = phone_digits()
    if not re.fullmatch(r"254[17]\d{8}", d):
        errs.append(f"PHONE must be a Kenyan mobile (+254 7xx / 1xx), got {val(PHONE)!r}")
    if not re.fullmatch(r"[a-z0-9-]+(\.[a-z0-9-]+)+", val(DOMAIN)):
        errs.append(f"DOMAIN must be a bare host name, got {val(DOMAIN)!r}")
    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[a-z]{2,}", val(EMAIL)):
        errs.append(f"EMAIL looks wrong: {val(EMAIL)!r}")
    for label, o, c in val(HOURS):
        for t in (o, c):
            if not re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d", t):
                errs.append(f"HOURS {label}: {t!r} is not HH:MM")
    g = val(GEO)
    if g is not None and not (len(g) == 2 and -5 < g[0] < 5 and 33 < g[1] < 42):
        errs.append(f"GEO {g!r} is not in Kenya")
    if g is not None and not _in_plus_code(g, "6GFV" + PLUS_CODE.split()[0]):
        errs.append(f"GEO {g!r} is outside plus code {PLUS_CODE}")
    ids = [s["id"] for s in val(MENU)]
    if len(ids) != len(set(ids)):
        errs.append("MENU section ids repeat")
    for s in val(MENU):
        for it in s["items"]:
            p = it["price"]
            if p is not None and not (isinstance(p, (int, str)) and str(p).strip()):
                errs.append(f"MENU {it['name']}: price must be an int (KES) or a text like '650 / 1,200'")
    if errs:
        raise SystemExit("facts.py failed verify():\n  " + "\n  ".join(errs))


verify()
