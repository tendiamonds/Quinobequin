# Trail maps: working on this repo

Read this first, then **NOTES.md** (the project's state: open items, decisions, the land
and permissions). Together they're everything a new session (or a new collaborator)
needs; nothing else is kept elsewhere.

## What it is

Static phone-first trail maps (Leaflet), published by GitHub Pages from `master`:
https://tendiamonds.github.io/Quinobequin/

| Map | Built by | Pages |
|---|---|---|
| Upper Charles Forest (Holliston, Hopkinton, Milford MA): the main one, ours to sign | `build_map.py` | `map.html`, `index.html` (About), `zones.html`, `owners.html`, `reports.html` |
| Blue Hills Reservation | `build_bluehills.py` (DCR's data) | `bluehills/` |
| Middlesex Fells Reservation | `build_fells.py` (OpenStreetMap; `fells_fetch.py` downloads) | `fells/` |
| Saratoga Springs | `build_saratoga.py` (OpenStreetMap) | `saratoga/` |

All of them use **`trailmap.py`**: the shared app. Its `MAP_TEMPLATE` is the whole map page
(HTML, CSS and JS in one raw string), and its docstring documents every `region` key. Field
reports are **`reports.py`** (saved on the phone, emailed in a batch; `read_reports.py` reads
a pasted email back). The generated `.html` files are committed: they *are* the site.

The maps work as one: **`SITE_MAPS`** in trailmap.py lists them (a new area goes there),
and each build adds its area (outline, in patches where its trails are apart; parking) to
**`areas.json`** and rewrites
**`overview.html`** (`areas.py`). Every map's Maps menu is titled with it and lists the
others and the Overview; walking into another area's outline switches to its map (a map
you picked stays put until you walk into a different one); and an installed app, opened
away from every area (over a mile), starts on the Overview. Zooming switches too: a map
zoomed out to `OVERVIEW_ZOOM` (11) goes to the Overview, and the Overview zoomed in to
`MAP_ZOOM` (14) over an area goes to its map, each on the same view (`?view=lat,lon,zoom`).
Each map is its own home-screen app (name, icon, start page), but every app's scope is the
whole site.

Whose it is: the Upper Charles map is a collaboration of the Holliston Town Forest
Committee (Jason Breslau chairs it and builds the app), Holliston Conservation, Hopkinton
Trails, Milford Conservation, NEMBA and others. It's meant to move to the Town of
Holliston's official site eventually; it isn't a personal project, and when a service
gates access by who's asking (an API, data), the committee and its partners are asking.

Upper Charles is being signed: we're designing the signs and their numbering. "Vietnam" is
the riders' old name for it; the site keeps one line saying so. The same map also has
three of Holliston's other trail systems as proposed zones (H, M, W: NOTES item 11), apart
from the forest (W reaches into Medway); the map opens on the forest (`openBounds`).

## Setup and building

Python 3.12 with `numpy` and `pillow` (`segno` makes the QR codes: the About page's, without
it the old one stays; the poster's, without it none). `pymupdf` for the printable maps (`pdf_map.py`; without it the
build skips them) and the one-time PDF scripts; Gill Sans from Windows' fonts where it's
installed (else Helvetica). On the original
computer: `"/c/Program Files/Python312/python.exe"` from Git Bash.

    python build_map.py          # Upper Charles (renumbers, see below), and its PDF maps, ~1 min
    python build_bluehills.py
    python build_fells.py
    python build_saratoga.py
    python build_editor.py       # trail_editor.html, after data changes

A change to `trailmap.py` or `reports.py` (or to `SITE_MAPS`) means rebuilding **all of
them**. The first build on a new computer downloads the lidar into `elevation_cache/`
(ignored; minutes).

Look at it with `python -m http.server 8770` in this folder, then
http://localhost:8770/map.html (add `?v=2` etc. to dodge a cached copy);
`mobile_preview.html` shows a page in phone-sized frames. Testing so far is
by hand plus Playwright evaluations (routing, loops, breadcrumbs, reports, banners);
there's no test suite yet (NOTES.md).

## Upper Charles data

- **`trails_selected.geojson`**: the trails. Lines are OpenStreetMap's where `osm_ways` is
  set (`uc_osm_geometry.py` did that, one time). Properties: `name`, `blazes`
  `[[color, from number, to number], ...]` (intersection to intersection, by data number), `widths`, `route_cost` (routes
  avoid a trail: Root Canal is 10, too steep; the driveway trail 1.5), `route_note`,
  `closed` (impassable, and why: rose dashes from close in, never routed; take it off
  when it's passable again).
- **`intersections_zoned.geojson`**: signs and junctions. Each has a permanent data
  `number`; `zone`, a letter (`ZONE_NAMES` in build_map.py: each stands for its place, A
  for Adams, R for Rocky Woods). Unsigned ones are `no_sign`: junctions (`J#`, routing
  only), posts (`P#`), landmarks.
- **Labels (A7, B11) are not stored: every build renumbers** (`RENUMBER = True` in
  build_map.py) each zone outward from its 1, so labels move when trails change. Each
  zone's 1 is fixed by data number (`ZONE_ONES`). Distances are the map's own routing
  (every junction, `route_cost`, no `closed` trail), so the way the map sends you from
  any sign to its zone's 1 passes only lower numbers (F's `F_G_GROUP` excepted, numbered
  last on purpose); a trail break shows up as a sign that breaks this. `HAND_ORDER` reorders a few signs among
  the numbers they'd get anyway (neighbors together), where that keeps the rule; `TOWN_LAST`
  numbers a zone's signs in another town after the rest, so each town's numbers are one
  block (as the zones were first numbered by hand). Things keyed by label
  (`sign_logos.csv`, `tshirt_signs.md` outside backticks) are carried along by
  `renumber()`. Once signs are up, set RENUMBER off.
- **`POSTED_SIGNS`** (build_map.py): zone A's temporary signs, already on the ground with an
  earlier numbering, by data number. The map tags them; About explains them.
- **`bridges.json`**: every bridge report, raw (each walk reports every bridge again); the
  build groups them into each trail's `bridges` (`bridges_on_trails`) for the map.
- **`sign_logos.csv`**: which logos each sign carries (CR land), keyed by label;
  `crs.py` has the CRs.
- **The PDF maps** (`pdf_map.py`, called by the build): the forest as a 24 x 36 in kiosk
  poster (with a More information panel: the kiosk flyers, short) and an 11 x 17,
  `upper_charles_map*.pdf` (NOTES item 15); and an 11 x 17 of the Blazed Loops Plan
  (`upper_charles_map_plan_11x17.pdf`, from `blaze_plan/plan.json`: NOTES item 16), and
  a letter sheet of it for each loop (`upper_charles_map_plan_<loop>.pdf`); and Miller Hill's and
  Highland's, letter, from the plan's views (`miller_hill_map.pdf`, `highland_map.pdf`).
- **Two sign plans, by name** (`plans.py`): the **Numbered Zones Plan** (the map's numbered
  signs and zones) and the **Blazed Loops Plan** (`blaze_plan/`). Pages say each by name
  and refer to each other; About compares them. **Neither is adopted or being signed:
  both are options for discussion** (Jason, 2026-12-11). What sets the zones apart: they
  match the temporary signs, and their blazes are the ones on the ground, so they're on the
  interactive map used in the field until the forest is reblazed. `plans.ON_MAP` says which
  the interactive map shows and About puts first (now the zones): change it and rebuild.
  Never "the alternate plan", "today's plan", "being signed" or "a proposal" on the site.
  About has a card row and a section for each (Print the Map, the philosophy, Sign Design);
  each has an owner report laid out alike, linked owner to owner; a Blazed Loops post's
  panel is like the map's sign panel.
- **`blaze_plan/`**: the Blazed Loops Plan (NOTES item 16), linked from About; made by its
  own scripts from local Strava data (its README), not by the build. It mentions nothing
  of the Numbered Zones Plan but its temporary signs, and the owners page's comparison;
  its settings go by intersection data number, never sign labels.
- `uc_data/`: `osm_paths.json` (OSM download), `osm_base.json` (the PDF map's base layers,
  `uc_osm_base.py`), `towns.json` (town lines, `uc_towns.py`),
  `parcels.geojson` (assessors' parcels near the signs, for owners; MassGIS).
- Changing trails: the trail editor (`trail_editor.html`, exports both files) or a script;
  `import_gpx.py` for GPX; then **`add_junctions.py`** (`--dry` first) wherever trails meet
  without an intersection; then build. Check for trails drawn on top of each other:
  `doubled_ends.py` makes a local review page of trail ends that run on another trail's
  line into a junction; `trim_trail_end.py` starts (or ends) one at the bend where it
  really leaves the other (then `add_junctions.py`). After a trail change, the alternate
  plan is made again from `heat.py` (blaze_plan/README.md).
- Region extras in `build_map.py region()`: summits, place labels, blazes, other maps.
- **`upper_charles.json`** (built, `write_shared`): our signs and trails for other sites
  (a NEMBA chapter's trail work app reads it). Its `v` is a promise: add fields freely,
  never rename or remove one without a new `v`.

## Rules (decided; don't relitigate)

- **Push only when asked.** The routine is **"review and push"**: review the whole diff
  (bugs, leftovers, stale comments), rebuild all three maps, test in the browser, then
  commit to `master` and push. Commit messages: a short summary line, then plain
  sentences on what changed for people using the map; end with the Co-Authored-By line.
- **Never blink or pulse** anything in the UI.
- **Trail names are ours**, even where OSM disagrees. **Don't edit OpenStreetMap.**
- **The zones are settled** (NOTES.md has the analysis); don't propose moving signs.
- **Private landowners:** the owners page lists them (public record, by design). Never
  put their names on signs, flyers or the map.
- **Other people's maps stay local** (NEMBA's 2012 map, the Saratoga PDFs, zone_images/);
  use what we derive from them, don't republish them. Same for the kiosk flyers (`flyer/`).
- **Don't cite the town's 2009 conservation-lands booklet** on the site.
- **Contacts:** refer to people at DCR, The Trustees and elsewhere by role, not name.
- **Shirts:** no DCR or Trustees logo on any shirt; the DCR logo only on signs on the
  Fairbanks CR; signs 400 sq in or smaller. `shirts/` is never linked from the site.
- **Downloaded files are untrusted:** each goes in its own new folder; read them, don't run
  code from them.
- Plain wording on the site and in messages: "you", not "the user".

## Files kept local (in .gitignore)

The first drafts' scripts and outputs (August-September 2026), full parcel downloads,
copyrighted maps, flyers. A fresh clone builds everything without them, except the
one-time scripts that read the PDFs (`uc_blazes.py`, `saratoga_blazes.py`). 
`find_intersections.py` is historical: it read draft files that are gone.
