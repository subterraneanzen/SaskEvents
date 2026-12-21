# Event-source inventory and integration assessment

Researched 2026-11-18. Live status of every source is in `feed/saskatoon/report.md`, regenerated each ingest run.
The app's **Settings → Data sources** screen shows the same information.

## The five mandatory sources

| # | Source | Access method | Result | Notes |
|---|---|---|---|---|
| 1 | **Amigos Cantina** – amigoscantina.com/events-and-concerts | HTML list (`li.event-individual`) + per-event pages | ✅ Working | WordPress; robots.txt allows everything. Listing gives title, date/time, poster, Facebook RSVP link; detail page adds description, age ("19+ w/ Valid ID") and ticket link. Prices come from the venue's own ticket site (`tickets.amigoscantina.com`, same platform as Broadway Theatre), integrated as a second official source. Trivia nights are included. |
| 2 | **Black Cat Tavern** – blackcattavern.ca/#events | Elfsight Event Calendar widget JSON | ⚠️ Blocked by robots.txt, so it is respected | The events section is an empty `<div>` filled by an Elfsight widget (id `add1f5aa…`). The widget data (`core.service.elfsight.com/p/boot/`) is complete and well structured: dates, America/Regina times, artwork, ticket links, and band links the venue placed next to each act. The adapter is built and tested against captured data, but **elfsight.com's robots.txt disallows bots on that path**, so the job skips it. Black Cat's ticketed shows now come from Showpass; its bar nights from AllEvents; Winterruption from Broadway Theatre ticketing. The site's WordPress `event` post type is stale (last entries 2025) and is not used. See *Limitations* for options. |
| 3 | **AllEvents – Capitol** – allevents.in/saskatoon/capitol | schema.org JSON-LD embedded in the page | ✅ Working | Treated as an aggregator (tier 4): never marks an event as venue-confirmed. Auto-generated text "artwork" images are discarded. Venue names that include the address are split and matched by street address. An extra AllEvents Saskatoon music page is also monitored. |
| 3b | **AllEvents – non-music nights** – allevents.in/saskatoon/comedy, /parties (+ /trivia, /bingo, /karaoke), /arts (+ /markets) | schema.org JSON-LD, same adapter | ✅ Added Dec 2026 | Brings in what bars and local venues run besides concerts: drag shows and drag trivia, bingo, trivia, karaoke, art nights, paint nights, craft fairs and holiday markets, plus comedy. This is now the main source for Black Cat's non-music nights, since its own calendar is blocked by robots.txt. When a listing's venue is only "Saskatoon, SK", the venue is taken from the description if exactly one known venue is named there (e.g. "hosted at @blackcattavern"). The trivia/bingo/karaoke/markets pages are keyword searches that also return unrelated events; those are categorised normally and can be filtered out in the app. |
| 4 | **Bandsintown – Saskatoon** – bandsintown.com/c/saskatoon-sk | schema.org `MusicEvent` JSON-LD | ❌ HTTP 403 from CI servers | robots.txt allows generic crawlers on city pages and the page carries JSON-LD (verified in a browser). However Cloudflare blocks GitHub's datacenter IPs. The official Bandsintown API is per-artist and needs an `app_id` granted under their terms; it cannot list a city. The adapter stays enabled and records failures, so it starts working if the block is lifted. |
| 5 | **Songkick – Saskatoon** – songkick.com/metro-areas/27391-canada-saskatoon | schema.org `MusicEvent` JSON-LD (2 pages) | ✅ Working (largest source) | Includes venue geo-coordinates, performer profiles and genres; covers The Bassment, Black Cat, Louis', SaskTel Centre, TCU Place and touring shows in Prince Albert and North Battleford. Songkick's partner API is closed to new applicants. robots.txt allows metro pages for generic agents. Songkick's city-centroid placeholder coordinates are detected and ignored. |

## Additional sources

| Source | Status | Why / next step |
|---|---|---|
| Broadway Theatre – broadwaytheatre.ca/events | ✅ Working (tier 1) | Server-rendered list of about 50 events with prices, posters and descriptions. Its ticketing also sells festival shows at other venues (Winterruption at Amigos, Black Cat, Art Bar…). The real venue is read from the card or description, not assumed. |
| Amigos ticket site – tickets.amigoscantina.com/events | ✅ Working (tier 3) | Same platform as Broadway Theatre; adds prices. |
| Sneakers & Lipstick – sneakersandlipstick.com weekend guide | ✅ Adapter added (tier 4) | Saskatoon lifestyle blog on Squarespace with no calendar or feed: events are written up in posts. The `squarespace_blog` adapter reads the weekly *Things to do in Saskatoon: Your Weekend Event Guide* and the newest posts in the *saskatoon events* category. An entry becomes an event only when a date is stated (weekday headers are resolved against the post's own date); nothing is guessed. Good for markets, family and community events. If the site's layout differs from what the parser expects, the report shows *0 events* for this source. |
| Art Bar – artbartheatre.com/main-stage | ✅ Adapter added (tier 1) | GoDaddy site with no event markup. Its Main Stage calendar is a Jump Comedy ticketing widget that loads public JSON (`amplify.jumpcomedy.com/store/widgets/8` and `/9`, same shows). The `jumpcomedy_widget` adapter reads it: every showtime with local start time, current prices (early-bird prices drop out once they expire), sold-out flags and the ticket link (Jump Comedy page, or Showpass/Eventbrite when the venue names them). Age is the venue's stated 19+ policy. About 16 shows / 30 showtimes listed through May 2027 when added. Open mics on the FOH stage are not in the widget. Some promoters' Art Bar shows sold only on Ticket Tailor (Bloom Entertainment) are not collected. |
| Ticketmaster Discovery API | 🔑 Adapter ready, needs key | Free key from developer.ticketmaster.com. Add it as repository secret `TICKETMASTER_API_KEY`; covers SaskTel Centre / TCU Place arena and theatre shows with prices. |
| Saskatoon Public Library (Communico, libnet.info) | ⏸ Disabled | Event pages expose calendar data in America/Regina time; the iCal adapter exists, but the public feed URL was not confirmed. Enable once a feed URL is verified. |
| SaskMusic – Live Music Listings | ⏸ Candidate | Province-wide; strong on small Saskatoon rooms (Somewhere Else, Coors open mics, Finns Pub at the Parktown). Needs an HTML adapter. |
| Tourism Saskatoon – discoversaskatoon.com/calendar-events | ⏸ Candidate | Best source for non-music events (markets, museums, tours, sports, family). Needs an HTML adapter. |
| Showpass public API – showpass.com/api/public/discovery/ | ✅ Working (tier 3, Dec 2026) | Public JSON used by Showpass's own pages and widgets; robots.txt allows `/api/`. Showpass's `venue` field is the organiser that sells the tickets, `location` is where the show is. The `showpass_api` adapter searches `q=saskatoon` plus the Black Cat (18289), Capitol (536) and Coors (608) organiser accounts, keeps Saskatoon locations only, and lets venue matching use the location's name, address and coordinates. This is now the main source for **Black Cat's touring shows**, which promoters (e.g. StepKid Events) sell on Showpass. Adds base ticket prices (fees extra), sold-out flags, ages and doors from the description, and the artists Showpass lists. |
| Eventbrite (The Bassment organizer) | ⏸ Not automated | All Bassment tickets are on Eventbrite. Its API needs a private token; Songkick already lists most Bassment shows. |
| Facebook venue pages / events | ❌ Not possible | The Graph API no longer exposes public Page events to third parties, and scraping is against Facebook's terms. Facebook event links that venues include in their own listings (e.g. Amigos RSVP) are shown in the app. |
| Capitol Music Club website (capitolclubyxe.ca) | ❌ Unreachable during research | Covered via AllEvents and Songkick; tickets on Showpass. |
| The Bassment website (thebassment.ca) | ❌ Not used | Moved to Squarespace; its JSON endpoints (`?format=json`) are disallowed in robots.txt. |

## Access rules followed

* Identified user agent `SaskEventsBot/1.0 (+repo URL; personal non-commercial…)`.
* robots.txt checked for every host before fetching; disallowed paths are skipped and reported, never worked around.
* At most one request per 1.5 s per host; each source is checked once a day.
* Official APIs (Ticketmaster, Nominatim geocoding) follow their own usage terms.
* No logins, private social-media data or paywalled content.

## Adding a source

1. Add an entry to `backend/config/sources.json` (id, name, url, adapter, tier, frequencyHours, enabled).
2. If the site has schema.org JSON-LD or an iCal feed, the existing `jsonld` / `ics` adapters work as is.
3. Otherwise add a small adapter in `backend/ingest/adapters/` and a fixture-based test.
4. Push to `main`: the ingest workflow runs immediately and the report shows how many events it found.

## Artist listening links (MusicBrainz)

Each act gets **Listen & preview** buttons in the app (YouTube, Bandcamp, Spotify, Facebook).

* **Filled button:** opens the act's own page. These links come from a curated record, from the venue listing,
  or from **MusicBrainz**. MusicBrainz is used only when its database already links the exact Songkick or
  Bandsintown profile that the event listing attached to one artist; that artist's Bandcamp, YouTube,
  Facebook, Spotify, SoundCloud and website relations are then added with provenance. Matching is never by name.
* **Outlined button:** a search on that site for the act's name, labelled as a search in the app.

### Links found through the listing itself (`enrich_from_listings`)

Smaller acts rarely have Songkick profiles, so the event listing is used too (code: `ingest/artist_links.py`):

1. **Links in the event description.** Venue pages often add the act's links ("LISTEN: dumpbabes.bandcamp.com").
   A link goes to a performer when its text is the performer's name, when its account name spells the name
   (`dumpbabes` = Dump Babes, `sharptailmusic` = Sharptail), or when it sits in a paragraph that names only that
   act. Ticket, venue, share and Facebook *event* links are skipped. From aggregators (tier 3+) only the
   account-name rule is trusted.
2. **The act's own page.** A linked Bandcamp page (its "band links" list), website or Linktree is read for the
   act's Facebook, Instagram, YouTube and other profiles (robots.txt respected). If a site links two Facebook
   pages, only the one whose account name matches the act is kept.
3. **Stated hometown.** "Two-time JUNO winners from Winnipeg", "a Regina-based band", "(Calgary, AB)": the place
   is matched against MusicBrainz. Links are added only when **exactly one** MusicBrainz artist with that exact
   name is from that city or its province/state (or, if MusicBrainz records only the country, when no other
   artist anywhere has the name). Such acts show as **Matched from listing**. A clearly stated hometown is shown
   on the artist page even when no profile could be matched.

Facebook itself is never searched or scraped; Facebook links come only from the listing, the act's own pages or
MusicBrainz. Cached in `feed/cache/artist-links.json` for 21 days, at most 150 lookups per run.

Lookups are cached in `feed/cache/musicbrainz.json` (30 days when found, 10 days when not), stay within the
MusicBrainz limit of 1 request per second, and use at most 120 lookups per run. Turn off with `--no-enrich`.
Local acts that MusicBrainz doesn't know can be added by hand to `backend/config/artists.json` with their
Bandcamp/YouTube/Facebook links.
