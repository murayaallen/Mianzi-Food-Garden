"""
Mianzi Food Garden — the photo register.

Every photograph the site uses, once: where it came from, what it shows (alt
text), which gallery filter it belongs to, and how good it is. build/media.py
renders these into site/img; build/build.py places them. A slug that is not in
here cannot appear on the site.

Two sources:
  · the client's own phone photos (16/11/2026). `media 13.jpeg` is a byte-identical
    copy of `media 8.jpeg` and is not listed.
  · stock food photography (stock/), licensed for commercial use and credited on
    /credits. It stands in for the kitchen's own dish photos until they exist, and
    is never shown in the gallery, which is the venue only.

Quality tiers (from the 30/11/2026 audit: sharpness = Laplacian variance at 800 px)
  A  crisp daylight shots (sharpness 1,900–3,700). Any size, full-bleed included.
  B  night shots, smeared by the phone's night mode (sharpness 370–1,550) but with a
     clear subject. Small cards (<= ~520 px painted) or as a darkened backdrop
     behind text. Never a large feature image.
Photos below B are retired: listed in RETIRED for the record, never rendered.
"""

Z1 = "_source/zip1/WhatsApp Image 2026-11-16 at "
Z3 = "_source/zip3/WhatsApp Image 2026-11-16 at "

# tag: day | night | events (gallery filter) | food (stock; never in the gallery)
# pos: CSS object-position, where the subject is not centred
# backdrop: also render a softened, darkened copy for use behind text
PHOTOS = {
    # ---- Day (A) ----------------------------------------------------------
    "day-lawn": dict(src="media 10.jpeg", tag="day", tier="A",
        alt="Tables and chairs on a sunlit lawn under wide shade trees, with the bamboo fence behind"),
    "day-lawn-tall": dict(src=Z1 + "19.48.52 (1).jpeg", tag="day", tier="A",
        alt="A spreading shade tree over a table set out on the lawn"),
    "day-sky": dict(src=Z1 + "19.48.50.jpeg", tag="day", tier="A", pos="50% 70%",
        alt="Shade trees against a bright sky above the garden tables"),
    "day-garden": dict(src=Z1 + "19.48.49.jpeg", tag="day", tier="A",
        alt="A bamboo lantern post and garden tables on the green lawn"),
    "day-tables": dict(src=Z1 + "19.48.50 (1).jpeg", tag="day", tier="A",
        alt="A garden table under a tree, with the bamboo fence and kitchen in the distance"),
    "day-kitchen": dict(src=Z1 + "19.48.51.jpeg", tag="day", tier="A", pos="70% 50%",
        alt="The bamboo-walled kitchen and bar under a blue roof, seen through the trees"),
    "day-trees-tall": dict(src=Z1 + "19.48.52 (2).jpeg", tag="day", tier="A",
        alt="Shade trees and a table on the lawn beside a bamboo lantern post"),
    "day-path-tall": dict(src=Z1 + "19.48.52.jpeg", tag="day", tier="A",
        alt="Bamboo lantern posts across the lawn leading to the kitchen"),
    "parking": dict(src=Z3 + "21.24.00.jpeg", tag="day", tier="A",
        alt="Cars parked under the trees in the gravel car park"),

    # ---- Night (B) ----------------------------------------------------------
    "night-firepit": dict(src="media 9.jpeg", tag="night", tier="B", pos="62% 50%", backdrop=True,
        alt="Guests in a circle round the canopied fire pit on the lawn at night"),
    "night-pool": dict(src="media 2.jpeg", tag="night", tier="B",
        alt="A game of pool under the bamboo canopy at night"),
    "night-red-tree": dict(src="media 4.jpeg", tag="night", tier="B",
        alt="A tree traced in red light above tables on the night lawn"),
    "night-blue-tree": dict(src="media 6.jpeg", tag="night", tier="B",
        alt="Blue light traced along the branches of a tree over the tables"),
    "night-lanterns": dict(src="media 7.jpeg", tag="night", tier="B",
        alt="Bamboo lantern posts glowing red and white across the lawn"),
    "night-violet": dict(src=Z3 + "21.05.58.jpeg", tag="night", tier="B",
        alt="Friends gathered round a fire under violet tree lights"),
    "night-circle": dict(src=Z3 + "21.14.41.jpeg", tag="night", tier="B",
        alt="Guests round a fire pit under the trees at night"),
    "night-match": dict(src=Z3 + "21.29.39 (1).jpeg", tag="night", tier="B", pos="60% 60%",
        alt="Guests watching football on a screen beside the fire pit"),

    # ---- Events --------------------------------------------------------------
    "event-day": dict(src=Z3 + "21.12.21.jpeg", tag="events", tier="A",
        alt="A daytime gathering seated under the trees, with camera and sound kit set up"),
    "event-sound-tall": dict(src=Z3 + "21.13.16.jpeg", tag="events", tier="A",
        alt="A sound desk set up on the lawn for a daytime event"),
    "event-night": dict(src=Z3 + "21.21.43.jpeg", tag="events", tier="B", backdrop=True,
        alt="A large group seated round the fire for an evening gathering"),
    # A frame from the client's panel video: sharp, but only 848 px wide (A, small)
    "event-panel": dict(src="frame:_source/zip3/WhatsApp Video 2026-11-16 at 21.11.18.mp4@15", tag="events", tier="A",
        alt="A panel discussion being filmed on the lawn under the trees"),
}

# ---- Stock food photography ------------------------------------------------------
# credit: (author, licence, licence URL, source page). Wikimedia files were resized
# and re-encoded, which /credits states, as CC BY-SA asks.
WM = "Wikimedia Commons"
CC0 = ("CC0 1.0", "https://creativecommons.org/publicdomain/zero/1.0/")
BYSA = ("CC BY-SA 4.0", "https://creativecommons.org/licenses/by-sa/4.0/")
UNSPLASH = ("Unsplash Licence", "https://unsplash.com/license")


def stock(file, alt, author, lic, page, pos="50% 50%", site=WM):
    return dict(src=f"stock/{file}.jpg", tag="food", tier="A", pos=pos, alt=alt,
                stock=dict(author=author, licence=lic[0], licence_url=lic[1], page=page, site=site))


U = "https://unsplash.com/photos/"
C = "https://commons.wikimedia.org/wiki/File:"
PHOTOS.update({
    "food-choma-goat": stock("choma-goat", "Goat nyama choma browning on a charcoal grill",
                             "safaritravelplus", CC0, C + "Nyama_choma_barbeque.jpg"),
    "food-choma-grill": stock("choma-grill", "Marinated meat searing on a charcoal grill",
                              "Ken Gitau (Kengitau254)", BYSA, C + "Nyama_choma_in_nairobi_kenya.jpg"),
    "food-beef-fry": stock("beef-fry", "Beef fry with slices of ugali and kachumbari",
                           "Superchilum", BYSA, C + "Kenyan_beef_fry.jpg"),
    "food-mukimo": stock("mukimo", "Mukimo served with chicken and kachumbari",
                         "Jaymuiaphotography", BYSA, C + "Mukimo_and_Kachumbari.jpg", pos="60% 60%"),
    "food-ugali-sukuma": stock("ugali-sukuma", "Ugali with sukuma wiki",
                               "Bukulu Steven", BYSA, C + "Ugali_na_Sukumawiki.JPG"),
    "food-ugali": stock("ugali", "A round of ugali on a plate", "safaritravelplus", CC0, C + "Ugali_Posho.jpg"),
    "food-chicken-pilau": stock("chicken-pilau", "Grilled chicken with spiced rice",
                                "Mohammad Fahim", UNSPLASH, U + "pvqcYluq7UI", site="Unsplash"),
    "food-pilau": stock("pilau", "A bowl of pilau", "Keesha's Kitchen", UNSPLASH, U + "_VixlesGVIc", site="Unsplash"),
    "food-fish-ugali": stock("fish-ugali", "Fried fish with ugali and an avocado salad",
                             "Keesha's Kitchen", UNSPLASH, U + "sJAHun5GHMo", site="Unsplash"),
    "food-wings": stock("wings", "Chicken wings in a sticky sauce", "Diego Arenas de Rodrigo",
                        UNSPLASH, U + "3ZTF8_zVIeU", site="Unsplash", pos="50% 55%"),
    "food-pork-ribs": stock("pork-ribs", "Grilled pork ribs on a wooden board", "Arturo Rey",
                            UNSPLASH, U + "4DFFRT9v8EY", site="Unsplash"),
    "food-chips": stock("chips", "Chips in a wire basket", "Mitchell Luo", UNSPLASH, U + "ChXHveqrb28",
                        site="Unsplash", pos="45% 55%"),
    "food-grill-fire": stock("grill-fire", "Meat over open flame, turned with tongs", "Paul Hermann",
                             UNSPLASH, U + "jeiqzOgwwKU", site="Unsplash", pos="50% 65%"),
    "food-spread": stock("spread", "A table of rice dishes and vegetables", "Keesha's Kitchen",
                         UNSPLASH, U + "eaSIzdS8pv0", site="Unsplash"),
    "food-grill-smoke": stock("grill-smoke", "Smoke rising off meat on a charcoal grill", "Chantal Lim",
                              UNSPLASH, U + "3xujHCBSTKw", site="Unsplash"),
})

# Retired after the quality audit: too dark, too soft, flare across the subject, or
# (food-chicken) superseded by proper food photography. Kept here so nobody re-adds them.
RETIRED = {
    "night-palm-tall": "media 12.jpeg — half the frame clipped to black",
    "night-fence": "media 5.jpeg — soft, lens-flare streaks",
    "night-tables": "media 8.jpeg / media 13.jpeg — soft, lens-flare streaks",
    "night-fire": "21.15.16 — motion blur",
    "night-leaves-tall": "21.18.49 — soft, no subject",
    "night-canopy-tall": "21.19.08 — soft, no subject",
    "night-screen-tall": "21.29.38 — dark, soft",
    "night-screen": "21.29.39 — dark, soft",
    "food-chicken-tall": "21.07.11 — soft snapshot; replaced by stock food photography",
}

# The walk-round film: media 11.mp4, 49.7 s, 848x478. The site plays a muted,
# looping cut of the opening pan across the lawn, at a modest size.
FILM = dict(src="media 11.mp4", start=0.0, length=18.0, out="garden-walk")

# Gallery: the venue only, best first. Night (B) shots sit between day shots so the
# grid never shows a run of soft photos together.
GALLERY = [
    "day-lawn", "night-firepit", "day-sky", "day-kitchen", "night-blue-tree",
    "event-day", "day-tables", "night-match", "day-lawn-tall", "night-pool",
    "day-garden", "night-lanterns", "event-sound-tall", "day-path-tall", "night-violet",
    "event-panel", "day-trees-tall", "night-red-tree", "parking", "night-circle", "event-night",
]

assert len(GALLERY) == len(set(GALLERY)), "gallery lists a photo twice"
assert set(GALLERY) <= set(PHOTOS), "gallery names a photo that is not registered"
assert not any(PHOTOS[s]["tag"] == "food" for s in GALLERY), "stock food is not the venue: keep it out of the gallery"
assert not set(RETIRED) & set(PHOTOS), "a retired photo is still registered"
