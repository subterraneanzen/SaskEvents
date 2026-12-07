"""Non-music nights at bars (bingo, trivia, drag, art nights), craft fairs and comedy."""
import json
from datetime import date
from pathlib import Path

import pytest

from ingest.models import RawEvent
from ingest.normalize import infer_category, performers_from_title
from ingest.venues import VenueRegistry, is_generic_place

CONFIG = Path(__file__).parent.parent / "config"
SOURCES = {s["id"]: s for s in json.loads((CONFIG / "sources.json").read_text())["sources"]}


@pytest.fixture(scope="module")
def reg():
    return VenueRegistry(json.loads((CONFIG / "venues.json").read_text()))


def ev(title, venue_name=None, description=None, address=None):
    return RawEvent("allevents-comedy", title, "https://allevents.in/x", title, date(2026, 12, 16),
                    venue_name=venue_name, venue_address=address, description=description)


def test_generic_place_names():
    for n in ["Saskatoon, SK", "Saskatoon", "Saskatoon, Saskatchewan, Canada", "SK", "TBA", None, ""]:
        assert is_generic_place(n), n
    for n in ["Black Cat Tavern", "Saskatoon Inn", "801 Broadway Ave", "Prairieland Park Hall E"]:
        assert not is_generic_place(n), n


def test_venue_named_only_in_description(reg):
    # AllEvents "Holiday Themed Drag Trivia": venue field is just the city, the text tags the bar.
    e = ev("Holiday Themed Drag Trivia", "Saskatoon, SK",
           "Join us for drag trivia hosted at @blackcattavern! Teams of up to 6. 19+")
    assert reg.resolve(e) == "black-cat-tavern"
    assert reg.resolve(ev("Punk Rock Bingo", None, "Monthly at the Black Cat Tavern, 801 Broadway")) == "black-cat-tavern"
    # Instagram handle spelled in the text
    assert reg.resolve(ev("Bingo", "Saskatoon", "Info: instagram.com/blackcattavernyxe")) == "black-cat-tavern"


def test_description_match_is_conservative(reg):
    # Two venues named: ambiguous, so no venue is guessed.
    e = ev("Pub crawl", "Saskatoon, SK", "Start at Black Cat Tavern, finish at Amigos Cantina")
    assert reg.resolve(e) != "black-cat-tavern" and reg.resolve(e) != "amigos-cantina"
    # A real venue name is never overridden by a mention in the text.
    e = ev("After-party", "Lydia's Pub", "Warm-up show earlier at the Black Cat Tavern")
    assert reg.resolve(e) != "black-cat-tavern"
    # The more specific of two nested names wins.
    assert reg.resolve(ev("Trivia", "Saskatoon, SK", "Upstairs at Louis' Loft")) == "louis-loft"


def test_street_address_listing_resolves(reg):
    assert reg.resolve(ev("Black Cat Art Night: Specimens part 2", "801 Broadway Ave")) == "black-cat-tavern"


@pytest.mark.parametrize("title,expected", [
    ("Punk Rock Bingo", "community"),
    ("Holiday Themed Drag Trivia", "community"),
    ("Drag Queen Trivia: Halloween Edition", "community"),
    ("Solstice - A Winter Wonderland Drag Show", "community"),
    ("Pub Stumpers Trivia Night at Amigos!", "community"),
    ("POP QUIZ Tuesday at Fox and Hounds", "community"),
    ("Thursday Night Board Games", "community"),
    ("15FirstDates Saskatoon Speed Dating (Age 40-50)", "community"),
    ("Records and Ping Pong", "community"),
    ("Humphrey Vibez Craft Market", "market"),
    ("Christmas Craft Fair", "market"),
    ("Paint Nite: Gingerbread Cookie Cottage", "workshop"),
    ("Black Cat Art Night: Specimens part 2", "arts_culture"),
    ("Canadian Famous Comedy Tour", "comedy"),
    ("The Comedy Pit - A Showcase of CLEAN Stand Up Comedy", "comedy"),
    ("Karaoke Thursdays", "other_music"),
])
def test_bar_night_categories(title, expected):
    # Even at a bar that hosts live music, a bingo or trivia night is not a concert.
    cat, _ = infer_category(title, None, None, "bar", False, music_venue=True)
    assert cat == expected, title


def test_bar_nights_tags():
    _, tags = infer_category("Punk Rock Bingo", None, None, "bar", False, music_venue=True)
    assert "bingo" in tags
    _, tags = infer_category("Christmas Craft Fair", None, None, None, False)
    assert "market" in tags


@pytest.mark.parametrize("title", ["Punk Rock Bingo", "Christmas Craft Fair", "Holiday Themed Drag Trivia",
                                   "Paint Nite: Stack O Snowheads", "Thursday Night Board Games"])
def test_non_music_titles_have_no_performers(title):
    assert performers_from_title(title) == []


def test_non_music_sources_configured():
    for sid in ("allevents-comedy", "allevents-nightlife", "allevents-arts-markets"):
        s = SOURCES[sid]
        assert s["enabled"] and s["adapter"] == "jsonld" and s["tier"] == 4 and s["frequencyHours"] == 24


def test_generic_venue_listing_reads_event_page(reg):
    from ingest.adapters import jsonld

    listing = ev("Holiday Themed Drag Trivia", "Saskatoon, SK")
    listing.source_url = "https://allevents.in/saskatoon/holiday-themed-drag-trivia/1"
    page = """<script type="application/ld+json">{"@type":"Event","name":"Holiday Themed Drag Trivia",
      "startDate":"2026-12-16T19:00:00-06:00","location":{"@type":"Place","name":"Saskatoon, SK"},
      "description":"Holiday drag trivia hosted at @blackcattavern! 19+ I.D. required"}</script>"""

    class R:
        text = page

    class F:
        calls = 0

        def get(self, url, **kw):
            F.calls += 1
            return R()

    assert jsonld.fill_generic_venues([listing, ev("Show", "Art Bar")], F()) == 1
    assert F.calls == 1  # only the listing with a generic venue
    assert "blackcattavern" in listing.description
    assert reg.resolve(listing) == "black-cat-tavern"


def test_generic_place_is_not_made_a_venue(reg):
    assert reg.resolve(ev("Mystery Bingo", "Saskatoon, SK", "Bring a dauber")) is None


def test_generic_venue_uses_meta_description(reg):
    from ingest.adapters import jsonld

    listing = ev("Holiday Themed Drag Trivia", "Saskatoon, SK")
    page = """<html><head><meta property="og:description" content="Drag trivia at @blackcattavern, 7 PM">
      <script type="application/ld+json">{"@type":"Event","name":"Holiday Themed Drag Trivia",
      "startDate":"2026-12-16T19:00:00-06:00","location":{"@type":"Place","name":"Saskatoon, SK"}}</script></head></html>"""

    class F:
        def get(self, url, **kw):
            return type("R", (), {"text": page})()

    jsonld.fill_generic_venues([listing], F())
    assert reg.resolve(listing) == "black-cat-tavern"


def test_generic_address_also_triggers_detail_read(reg):
    from ingest.adapters import jsonld

    listing = ev("Holiday Themed Drag Trivia", "Saskatoon", address="Saskatoon, SK")
    page = '<meta name="description" content="Drag trivia hosted at @blackcattavern">'

    class F:
        def get(self, url, **kw):
            return type("R", (), {"text": page})()

    assert jsonld.fill_generic_venues([listing], F()) == 1
    assert reg.resolve(listing) == "black-cat-tavern"
