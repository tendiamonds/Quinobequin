# Project notes

The state of the trail-map project: what's open, what's been decided and why, and what we
know about the land. How to build and the working rules are in **CLAUDE.md**. Kept up to
date as things change; dates are when something was learned or decided.

## Open items

1. **Town seals** on the "Welcome to Milford!" banner (2026-11-04): white seals in `seals/`,
   from the shirt art. We're asking the towns for permission before the site is made more
   public; don't publicize it further until they've said yes. Color seals would just
   replace the three files (only Milford's color one is on hand, inside its website logo).
2. **Around R2** the map has a bigger problem than the bypass that was reported. GPX
   recordings covering everything around R2 are coming: bring them in with `import_gpx.py`,
   compare against OSM, then redraw.
3. **A bypass around Challenger** exists; we asked the trail stewards whether to add it.
   If it's added, rerun `add_junctions.py`.
4. **Owner labels overstate the Adams CR.** About 156 acres are labeled "Adams Town Forest
   (Trustees CR)", but the CR covers only the 85.6-acre additions (see below); the rest is
   likely the original Town Forest. Fix by matching our parcels to the CR's sketch map
   (page 18 of the recorded CR), labeling owners "Town of Holliston" with the CR as a
   separate attribute.
5. **Tests.** Checks so far are hand-run Playwright evaluations; automated regression tests
   (routing, loops, breadcrumbs, reports) would help.
6. **Ideas for another day:** "Save track" as GPX (phones stop GPS with the screen off, so
   tracks have gaps; the map fills them along trails, but it can't replace Strava);
   a direction-up map (Leaflet can't rotate: a plugin like leaflet-rotate, or rotating
   the container, which turns labels sideways). **The PDF's look for the phone map**
   (Jason, 2026-12-23, for later): its quiet base (contours, water, wetlands, walls,
   buildings, conservation tint) as our own basemap tiles under the app's trails, signs and
   blazes, which stay live; made by pdf_map.py's base drawing, the forest's box only, about
   zoom 14-19 (a few thousand 256 px tiles, tens of MB), OSM's tiles outside it and farther
   out. Also works offline once cached. Or drawn live in Leaflet from osm_base.json and the
   contours (crisper, heavier on a phone).
7. Expect the conservation commission to ask to rename **Giggity**.
8. **Bridges on the map** (the point of the bridge reports; on the map since 2026-12-05).
   Every bridge gets reported again on every walk (2026-11-17), so the reports pile up on
   purpose: **`bridges.json`** keeps them all raw, with dates (a new report goes there:
   both ends, and `eye_ft` for one too short for the GPS, `no_length` if both ends were
   taken at one spot). The build (`bridges_on_trails`) puts each on the trail both its
   ends are nearest (within 20 m), takes reports on a trail that overlap as one bridge,
   its ends the median of theirs along the trail, and draws it under the trail line like a
   railroad track (Jason): brown planks across, the posts' brown, and a dark brown rail
   each side, from DETAIL_ZOOM; trail details list them with their lengths, and the you-are-here strip
   shows the ones between its two signs where they are (Jason, 2026-12-09). A report with
   `kind` "stones" is stepping stones: grey stones in a line under the trail, wider than it
   (Jason, 2026-12-05; Toejam's, F7–F2). 32 reports make 26. Still
   open: `read_reports.py` could print new ones ready for bridges.json; a newer report
   showing a bridge that changed (all count alike now); the Tow Road B2–B1 bridge has no
   length yet (drawn short); the Miller Hill one is 16 m from our line for its trail (the
   line may be off there); Blue Hills and the Fells (DCR's points layer has bridges and
   boardwalks, OSM marks bridge ways). **`bridges_todo.md`**: the ones still
   to find (OSM's bridges, boardwalks and fords on our trails, not yet reported), by zone;
   check one off there (`[x]`) once reported or found to have none. **`bridges_todo.html`**
   is its field page (linked from nowhere, noindex): its unchecked items, nearest first,
   with a tick kept on the phone; it reads the .md and NOTES each time, so nothing to build.
   Reported so far (2026-11-15): at C17, 33 ft, 42.186392,-71.495415 to
   42.186412,-71.495300; College Rock Run C3–C6, 43 ft, 42.189325,-71.496319 to
   42.189417,-71.496424. 2026-11-17 (zone F): The Main Trail F2–F1, the long boardwalk,
   walked both ways (42.171014,-71.488060 to 42.171077,-71.489099, and
   42.171063,-71.489142 to 42.171025,-71.488077): the ends agree within 4 m and 2 m,
   the lengths within 2 m; averaged, 42.171070,-71.489120 to 42.171019,-71.488068, 285 ft
   (one walk is good to about 4 m an end; worth walking long ones twice); Swampside F11–F2, three: 26 ft
   (42.168486,-71.490564 to 42.168411,-71.490569), 10 ft (42.168103,-71.490512 to
   42.168079,-71.490516) and 39 ft (42.168049,-71.490524 to 42.167946,-71.490565), the
   last two nearly end to end; Fairbanks Trail F7–F9, 108 ft (42.168310,-71.491705 to
   42.168602,-71.491784); Fairbanks Trail F10–F5, 30 ft (42.169555,-71.492966 to
   42.169638,-71.492961). 2026-11-18 (zone A): New Trail A4–A3, 66 ft (42.179592,-71.486991
   to 42.179640,-71.487224); New Trail A19–A14, 33 ft (42.180540,-71.492627 to
   42.180523,-71.492741); Town Forest Trail A21–A17, 69 ft (42.175176,-71.493632 to
   42.175101,-71.493392). 2026-11-21 (zone F): Swamp Bypass F19–F18, one bridge about
   12-15 ft long by eye, walked twice: 3 ft (42.166712,-71.484347 to 42.166705,-71.484339)
   and 7 ft (42.166717,-71.484382 to 42.166704,-71.484359), both short (on a bridge this
   short the GPS, good to about 3 m, can't measure the length: trust the eye); it has a
   broken slat (a Maintenance report); Fairbanks Trail F7–F9 again, 102 ft
   (42.168332,-71.491742 to 42.168607,-71.491786); Toejam F7–F2, 3 ft (42.168973,-71.491265
   to 42.168977,-71.491250), a stone crossing, "more like a bridge than a ford" (drawn as
   stepping stones); The Main Trail F2–F1 a third time, 269 ft
   (42.171087,-71.489159 to 42.171069,-71.488167). 2026-11-22: Knee Jerk F12–F14, 13 ft
   (42.168281,-71.493129 to 42.168295,-71.493175); Knee Jerk F15–F12, two where OSM has two
   fords, 10 ft (42.168461,-71.494084 to 42.168459,-71.494125) and 75 ft (42.168471,-71.494200
   to 42.168440,-71.494475); Charles River Trail by R16, 16 ft (42.174024,-71.503872 to
   42.174067,-71.503863), flooded and not passable (a Maintenance report). 2026-11-25
   (zone B; labels as on today's map, the report's A21 is A20): Charles River Tow Road
   Lower B2–B1, OSM's 30 ft bridge (7 m from OSM's point), but both ends were taken at
   one spot, 42.179054,-71.505889 to 42.179057,-71.505884, so no length: walk it again;
   at B2, 3 ft (42.178280,-71.506143 to 42.178289,-71.506138); Jungle Escape Route
   B2–B3, 7 ft (42.178429,-71.505408 to 42.178426,-71.505379); Holliston Highway B6–A20,
   52 ft (42.179002,-71.501445 to 42.178886,-71.501332); Krusher B14–B13, two: 3 ft
   (42.182805,-71.497097 to 42.182812,-71.497098) and 13 ft (42.182982,-71.497769 to
   42.182981,-71.497816). 2026-11-26 (zone M): on the yellow-striped trail M13-J238, one bridge
   walked both ways: 20 ft (42.196816,-71.450525 to 42.196864,-71.450564); the walk back
   took both ends at one spot (42.196974,-71.450663, 13 m on), so no length from it. 2026-12-05
   (zone C): The Intro C7–C9, 3 ft (42.188635,-71.501679 to 42.188630,-71.501675), OSM's
   short boardwalk at C7 (8 m from its point); College Rock Run C3–C6 again, 36 ft
   (42.189322,-71.496283 to 42.189402,-71.496356; 43 ft on 11/15). 2026-12-20: Middle
   Earth R22–A22, 28 ft (42.175612,-71.499588 to 42.175559,-71.499662). 2026-12-23 (zone R,
   Middle Earth R22–A22): the 28 ft one again, 20 ft (42.175529,-71.499737 to
   42.175560,-71.499677; Jason: a re-recording), its ends taken differently, so end to end
   with the first, not overlapping: both marked `same` in bridges.json (reports marked
   the same are one bridge, whatever their overlap), now one, 24 ft; and, 150 m east, three back
   to back, reported as bridges, then by Jason's note: a stone water crossing, 10 ft
   (`kind` "stones"), a row of logs, 3 ft (**`kind` "logs"**, new: thick brown logs across
   the trail, no rails, on the map, the strip, the legend, trail details and the PDFs), and
   a little bridge, 7 ft. Reports group as one crossing only with their own kind (these
   are 1-3 m apart, within `BRIDGE_SAME_M`). 39 reports make 31.
   **The you-are-here strip draws crossings to its scale** (Jason, 2026-12-23, on the Main
   Trail's boardwalk: "I'm on it. That should show"): each a span from end to end (at
   least 7 px, centered), not an icon at its middle, so on one you're inside it, and the
   line under the strip says so ("on a bridge, 280 ft", "on the row of logs"); on one
   means within 2 m of it (`ON_CROSSING_M`), the nearest if two.
9. **Blue in zone F** (2026-11-17; a route since 2026-11-21): Tonto F3–A16, The Main Trail
   F3–F2 (with the red), Toejam F2–F7, and the Fairbanks Trail F7–F10. Seen on Toejam, and
   just past F7 heading west (twice); nothing seen for the rest of the way, marked anyway as
   the route's way through to the "blue turns left" blaze at F10. Where it goes past F10
   is still to find.
   Elsewhere: one white blaze on Deer Way A15–A17 (2026-11-18), alongside its blue, the
   only white seen anywhere; not marked (Upper Charles has no white). Blue on 7-11
   (2026-11-22, seen facing north from the middle, where a sign was until 2026-11-23):
   marked on all of it, R18–R13, now that it's one stretch sign to sign.
10. **Later: Trailforks reports** (parked 2026-11-16; the trail-cleanup lead, a BVNEMBA admin, asked):
    sync our obstruction reports with Trailforks'. Theirs are public (trail, status,
    description, coordinates; the region's list is
    `trailforks.com/region/vietnam-trail-network/reports/`), but the API needs an app id
    and secret, given "mostly to non-profit trail associations" (apply at
    `trailforks.com/about/api/`; they want the benefit to Trailforks and its community
    explained). We may apply ourselves, as the Town Forest Committee and its partners, or
    with BVNEMBA. Reading their open issues onto the map would be a build step (the secret
    can't be in the page); posting ours to Trailforks needs each person's Trailforks login
    (OAuth) and their POST methods are "under development". Their API page mentions RSS.
    **2026-11-16:** a NEMBA chapter contact has a Trailforks API key and a trail work app
    (`vietnamtrailwork.eaglesnest.app`): trails colored by their Trailforks status,
    Trailforks' reports as pins and planned projects, crew projects, volunteer sign-ups. It
    reads from Trailforks but can't write (can't mark an issue cleared). He suggested
    combining resources. Ways to: his app publishing the open issues as a public file our
    map reads (no key in our page); our obstruction reports going into his "suggest trail
    work" (his Trailforks trail data matches ours: see below). NEMBA wants people reporting
    on Trailforks, one app everywhere. Ours isn't for trail work, and isn't riders against
    walkers: it's the local map for people who don't use Trailforks or AllTrails (new to the
    woods, from town, or who'd rather have a map of this forest); anyone happy with those
    should keep using them.
    **Replied 2026-11-16** (waiting on him): asked whether our reports could go into his
    "suggest trail work" and whether his app could publish its open Trailforks reports as a
    small public file for our map; suggested unifying the shared trail data later. Told him
    the map began as a way to work out which property and town each sign is on (to make
    them right and get permissions), and that our reports are mainly the blaze and
    map-mismatch survey, obstacles a bonus.
    **His proposal (2026-11-16, a PDF spec; not in the repo):** his server takes our reports
    (`POST https://vietnamtrailwork.eaglesnest.app/api/public/reports`, body `{v: 1, source:
    "quinobequin", reports: [...]}`, up to 25 per post; replies `{accepted: [ids], skipped:
    [{id, why}]}`; repeats by id ignored; only from `tendiamonds.github.io`) and publishes
    open issues (`GET .../api/public/issues`: Trailforks reports and his crew's projects, plus
    `yours`: each report we sent, by id, with its status: received, planned, in progress,
    fixed, not taken up). He builds both endpoints first. Decided so far:
    - Only obstruction reports (tree, washout, flooded, other; the app calls them
      Maintenance since 2026-11-18, the kind is still "obstruction"), only from the Upper Charles
      map. Not bridges: ours record bridges that exist, not where one should go (he reads
      them as suggestions). Not notes, blazes, checks. The rule (2026-11-18): the
      **Maintenance** button is exactly what goes to him from Upper Charles, nothing more or
      less. Anything new for the crew (a sign down, once signs are up) is added there as
      another choice, not as a kind of its own.
    - Those obstruction reports go to him **instead of** the email (the crew handles them).
    - Retries: a report is posted once his server answers for it; until then it's tried
      again each time the Reports page opens.
    - One he skips (outside his area) goes in the email, as now, so none are lost.
    - The Reports page says in a line where obstruction reports go. Issues from his feed
      show on the Upper Charles map only, in our own style (borrowing from his icons where
      we have none); if his server is down, nothing extra shows.
    - Testing from localhost would be awkward to set up with him; not needed (test from the
      published site). The Town's site, when the map moves, has to be allowed to post.
    - We're the keeper of the numbering and the names: `upper_charles.json` (build_map.py
      `write_shared`): signs (permanent id, label, zone, location, entrance) and trails
      (permanent id, our name, signs in order, blazes sign to sign, line). His app reads it
      instead of copying map.html. Reports carry `ctx.trailId`; he keeps the match from our
      trail ids to his Trailforks trails.
    - His questions: the formats work. Sign reports stay ours until the signs are up (a
      design question), then go to him (a "Sign down" or "Sign damaged" choice under
      Maintenance). Fixed issues show for about two
      weeks.
    Nothing to build on our side until his two endpoints are live.
    **His reply (2026-12-16): agreed to all of it.** Obstruction reports only, signs once
    they're up; anything outside his area comes back skipped (so it reaches us by email),
    Miller Hill, Highland and Wenakeening included. His app switches to `upper_charles.json`
    and matches on our trail ids. At his request, the file now has the temporary signs
    (were only in map.html): `temporary` on each sign where one stands, and
    `temporary_signs`, all 24 with where they stand (five at junctions the plan no longer
    signs, `sign` null). Still to do: send him the Town's site address when the map moves,
    for him to allow; he'll say when the endpoints are ready to test (then build ours).
    Told him (same day) the file follows the Numbered Zones Plan; with the Blazed Loops
    Plan, the signs (105 posts, other labels) and blazes would change before any go up,
    the trail ids and sign ids (data numbers) not: match on those. That plan's loops,
    cross trails and connectors would go in as a new `routes` list (name, kind, color,
    trail ids; its edges carry their trails); its `plan.json` isn't for him (no stable format).
11. **Signing Holliston's other trails** (raised at the committee meeting, 2026-11-23). From
    OSM (paths and tracks in Holliston outside the Upper Charles area, grouped where they
    connect; a local review map, `holliston_review.html`), the three to plan on
    (2026-11-24). **On the map since 2026-11-24** as zones H, M and W (proposed; the About
    page says so): every OSM way of each (source "osm ..., added 2026-11-24 (zone ...)"),
    a candidate sign wherever three or more ways meet (92 in all), the rest routing
    junctions; each zone's 1 (`ZONE_ONES`) was at first the sign nearest a parking lot OSM
    has; since 2026-11-25 (Jason) H1 is the Highland Town Forest lot on Highland Street
    and W1 the rail trail (was W10); every H and W label moved. **Thinned the same day** (a local review map, `cull_review.html`, with a first cut
    by spacing; Jason's picks went further): 92 down to 37, the 55 taken out made
    junctions as zone N's were, so routes still use them; one added back (M14 now), so 38.
    **Entrances** (Jason, same day; street names from OSM): Highland H5 (parking; the
    lot's name to find), H9 (the unpaved south end of Mellen Street), H11 (Hollis
    Street), H1 (the Highland Town Forest lot, on Highland Street), H14 (Washington Street); Miller Hill M1
    (Burnap Road parking, behind Pinecrest Golf Course: since 2026-11-26 at the lot itself, the trail's end, Jason), M15 (Highland Street, by a service road the heatmap shows
    well used), M10 (Gorwin Drive), M11 (Ridge Road), and from the heatmap M13 (the trail
    end at Pinecrest Road and Fairview Street), M12 (Beatrice Lane, 2026-11-26); Wenakeening W8 and W3 (Summer Street, two
    lots), W1 and W11 (the rail trail), W14 (Timber Ledge Drive: "may be an access point"),
    W5 (Cross Street), W16 (Highland Street parking), and W22 (Idylbrook Park parking,
    Medway; below). Seven of them new signs at trail ends; 50 signs in the three (188 in
    all). To check on the ground: whether M13
    (Pinecrest Road) can be reached without crossing a yard. Settled: the service road from
    Beatrice Lane (OSM 8758995, by the water tank) is a way in (Jason walked it,
    2026-11-26): back on, to J294, with its entrance (M12); the 33 m past J294 was a dead
    end and stays off. W6 (#581) was on this list, whether it's worth
    keeping (it was in the tightest cluster in the new zones); the heatmap settled it
    (Jason, 2026-11-25): it stays.
    The other trail ends at streets (Fairlane Way, Winter Street, Underwood Street, Cross
    Street and more) look like neighbors' paths, not entrances.
    **Checked against the Strava heatmap** (2026-11-25; Jason's screenshots, kept local in
    `strava_review/`, aligned on road intersections; heat measured along each trail):
    Miller Hill's main loops are all well used. Dropped five OSM trails with little or no
    heat (the loop west of J322, the cross-trails inside the loop east of the old M4, which
    went with them, and two stubs east of M14); added the two service roads above and a
    484 m loop west of M3 that isn't in OSM, traced from the heat (`trace_m2_west`:
    replace it with a GPS track). Then (Jason: no driveways or backyard paths) took out
    the Beatrice Lane service road and its entrance, the 144 m past M4 toward the houses
    on Pinecrest Road, the track south of J239 toward the houses off Underwood Street
    (its first 96 m, M14 to J239, stays: it closes the loop from J237), and the trail
    south of it, left unconnected; and put back 60 m of one dropped trail, joining the
    dead end at J257 to the M4-M7 trail.
    Wenakeening (labels as they are after the cull below): every trail well used but the
    77 m from W3 to the Summer Street north lot (kept: the heat goes through the lot).
    Added OSM's track from the Cross Street end south to the trail toward W6 (98% heat,
    beside ours) and a 266 m trail east of W6 down to the trail from W4 to W10, traced
    (`trace_w6_east`: replace with a GPS track). Not added: the tangle of singletrack
    between W1, W5 and W6 (heavy heat, none of it in OSM; a GPS job). **South into
    Medway** (Jason: include it, as the forest takes in Hopkinton and Milford): OSM's tracks south of W12 and W9 through Idylbrook Conservation Land to
    Idylbrook Park, left out at first only because they're over the town line; a second
    screenshot shows heat on nearly all of them. Added 12 (3.8 km; not the 80 m one OSM
    marks access=no, nor a low-heat stub toward Diane Drive), closed the 13 m gap where
    they meet ours (J287 went, the tracks' junction stands), and made nine of the 14 new
    junctions signs: the four-ways first, none within about 80 m of another but the
    four-way 60 m from W22, the entrance (where the two paths from the park's lot split).
    Owners: W22, W23 and W24 the Town of Medway's; **W17, W18, W19, W20 and W21 on a
    private parcel** (a development company's), one more owner to ask.
    **Wenakeening thinned again** (2026-11-25, with the new trails; a local review map,
    `cull_review.html`, with the heatmaps under it; my proposal, Jason's OK): 26 to 24.
    Dropped four (then W12, W4, W14 and W23): two of the four signs within 140 m (the
    other two, W4 and W6, stay), one 83 m from W9, and one 60 m from W22; made signs of two junctions the new trails made, where
    the traced trail meets the trail from W4 to W10 and where the Cross Street track meets
    the trail to W6. Left as they are: W12-W17 (118 m), W19-W20 (132 m), W23-W24 (135 m),
    each its own junction. Medway added to `TOWNS`, the owner rules and the town lines
    (`uc_towns.py`, for "Welcome to Medway").
    **Numbering now follows the map's directions** (2026-11-25, Jason asked whether lower
    numbers still lead out): they didn't everywhere (26 signs, most in W, where the walk
    the map gives you to the zone's 1 climbed before it came down), because renumbering
    measured only through signed intersections and ignored `route_cost` and `closed`.
    `build_trail_graph(..., routing=True)` now goes through every junction as the map
    does; 76 labels moved, in every zone. Every sign now passes only lower numbers on
    its way to its zone's 1, but for F's old G group (`F_G_GROUP`), numbered after the
    rest on purpose. The check also turned up a 15 m break the Miller Hill cut made (the
    trail from M2 to M4 ended at J245; mended).
    **Highland checked against the heatmap** (2026-11-25; Jason's screenshot; aligned on
    roads, then fine-tuned to the trails, which moved the fit by about 20 m). The Town
    Forest parcel and the trail to it from H5 have no heat, as expected: they're new, and
    to be remade in this project (kept). Everything else is well used but three dead
    ends, taken out: the 286 m northeast of the old H8 toward the houses on Winter Street
    (so it was no junction any more, and is a routing junction now; 14 signs in H), a
    stub east of J270 and one south of the White Trail at J269 (OSM has them). The
    trail from H13 to H14 (Washington Street) has light heat a little to the north of
    OSM's line (real, and a real entrance: Jason); the spur from H13 to the edge of the
    land comes out behind the Holliston Historical Society, a way in of a sort; the White Trail's heat runs on east past our end to Washington Street,
    about 25 m, maybe the way in meant there. Left for the remaking: the 8 m gap in the
    Town Forest parcel south of J288.
    **Miller Hill walked** (2026-11-26, Jason's reports and a photo of the kiosk's trail
    map, kept local in `zone_images/`: the trails were re-marked in 2024 as a Girl Scout
    Gold Award project; labels as now). Blazes as the kiosk map has them (rectangles
    unless it says triangles): **orange**, the loop from the lot: M1, M2, then M3 and
    J295 to M5 on the west, J245 and M4 on the east, joined by J322 and J242 (the walk
    reported it red, "maybe orange?": orange); **orange triangles**, the loop west of M3
    (`trace_m2_west`, J293 to J295, and J293 to M3); **blue triangles**, M5 south to
    M8, J321 (the old M5) by J251 and J240 to J246, and J242 by J241, J292, M6 and
    J250 to J246; **blue**, M8 to J247 and J150, M8 west to M11 (Ridge Road) and on
    to M10 (Gorwin Drive) and Ridge Road, J247 to J248, and J250 to M9; **white**, a loop
    off the orange: M4 to J259 and down by J297 to M7, and M4 by J242 and J292 to M6,
    east to J257 and J297; **yellow dots**, the long trail from its southwest end by M10,
    M9 and M7 to M14 (the kiosk calls it "rectangle and circle"; Jason saw dots);
    **yellow stripes**, M13 (Pinecrest Road) to J238. Not on the kiosk map: J241-J240,
    J251-J253-J322, the yellow dots east of M14. Blazes now run junction to junction
    (`blazeStops`; they ran sign to sign, which lost Miller Hill's turns at unsigned
    junctions); in the forest, that drew two as their data says: 7-11's blue J133-R13
    only (it filled out to the next sign), and Top Down's orange C24-J290 (left out
    before). Signs: M5's moved up to J243, where the orange turns off and the blue
    triangles begin ("the intersection should be moved to where it turned blue"; the
    old M5 is J321); M1 is now the lot itself ("Parking - rear of Pinecrest Golf
    Course", the kiosk says), at the trail's end (the old M1, a three-way junction,
    keeps a sign: M2); Beatrice Lane's entrance back (M12). A spur off the yellow dots
    east of M7 (42.195157,-71.450882) is marked private: not on our map (keep it off).
    Then (Jason, same day) the old M6, 40 m from M5, is a junction (J322), and two
    junctions are signs: M6, where the white leaves the blue triangles, and M8, where the
    blue triangles meet the blue rectangles south of M5. 15 signs in M, 191 in all. Then (Jason) M12-M14 in an order of
    their own, so neighbors go together: Beatrice Lane M12, Pinecrest Road M13, the one
    east of it M14 (`HAND_ORDER`; distance from M1 alone had them east, west, east). A
    nearest-next numbering for every zone was tried, but not taken: it moves most labels
    everywhere (18 of A's 22) and didn't give this order.
    **Wenakeening matches the Land Trust's map** (Jason, 2026-12-12, from his contact at
    the Upper Charles Conservation Land Trust: on their property, every trail that isn't on
    their map comes off the interactive map; anything not on it is left off on purpose).
    Done 2026-12-14 (Jason: "exactly the ones I wanted to make"; a bummer, as those trails
    connected the area much better, but the contact's say counts): checked against their
    2024 map and Jason's photos of every sign (below), with whose land each trail is on
    (`uc_data/parcels.geojson`). Off (labels as they were): the whole northeast quadrant
    between the loop and Cross Street, about 1.9 km (by W2, W5 and W6, part theirs, part
    a company's private land: what was left on the private land would be dead ends from
    Cross Street; with it the two heatmap traces, `trace_w6_east` and
    `trace_cross_st_cut`, and the 153 m of Cross Street that led to W5's trails); W15 north
    to W11 at the rail trail (739 m); the Timber Ledge Drive way in, J575 to W14 (139 m,
    over a house lot; and the Outer Loop's 19 m past W14 toward it); and J582 to W17 (Jason:
    it has to go; its last 13 m, J661 to W17, stays: the trail from W12 reaches W17 over it,
    past the Land Trust's own "Private property beyond this sign" post). The Medway trails
    stay (not their land; their signs and kiosk send you on to Idylbrook). W14, W15 and W11
    are unsigned junctions now; W7 (#605, where the heatmap trace met the loop) and five
    junctions left on one trail went; J576, where the Highland Street path meets the loop
    now (the Land Trust's post), is a sign. 24 signs to 18: W1 stays, then old W3, W4, W8,
    W9, W10 are W2-W6, J576 W7, old W12, W13, W16 W8-W10, and Medway's W17-W24 W11-W18.
    Gone: W2, W5, W6, W7, W11, W14, W15; ways in gone: Cross Street (W5), the rail trail
    at Cross Street (W11; the rail trail's Cross Street lot stays), Timber Ledge Drive
    (W14). The plan's pipeline rerun from `heat.py`: the Blazed Loops Plan unchanged. The
    7 ft bridge on the Cross Street track (2026-12-06) is off with its trail (its report
    kept, marked retired: the build skips it). Open: the Outer Loop's corner at old W14 (J565) goes about 25 m
    out past where the 12/13 track cut across; with no sign there now it can follow the
    track (Jason's call). Their names on the new posts are the **Outer Loop Trail** and
    the **Upper, Middle and Lower Cross Trail** (the 2024 map's "Connector" is older; the
    "Trail Improvements" notice says "Cross Trails" too): since 2026-12-14 ours are the
    Outer Loop (Jason: not "Outer Loop Trail", "Trail" is redundant there; this naming is
    one thing he won't propose taking from Wenakeening to the other areas) and the Upper,
    Middle and Lower Cross Trail (as on the signs: "Cross Trail" reads well). Their map shows the way to
    Highland Street leaving at the loop's corner (old W14), but on the ground it's the
    one from J576 (W7) that has the post; we keep that, and Timber Ledge Drive stays off
    (Jason: they don't want it as an entrance; appease them as much as we can).
    **The Medway part matches Medway's Idylbrook map** (2026-12-14, Jason: "as much as we
    can"; laid on ours by three control points, the lots at Highland Street and Summer
    Street and the rail trail kiosk, within a few meters along most trails): off,
    345579614 (J312 to J313, 94 m, a cut across inside the loop south of W15, not on it;
    J312 and J313 went with it); on, OSM's 239265299 (102 m, the spur southwest from the
    south kiosk, at J367 on the white trail; OSM has `access=no`, left off 2026-12-07 as
    likely a neighborhood path, but the map has it); and 146138781 east to the American
    chestnut restoration area, 195 m traced from the map (its line runs 27 m south of ours
    where they're side by side, so the trace is shifted that much north; not walked:
    replace with GPS). Not added: the Wards Lane lot (the map has a P and kiosk by the
    trail there; OSM, as downloaded, has no lot to put it at: where it meets the trail is
    a walk's question). OSM's other paths there (384976090 toward Diane Drive, 384930898
    by the loop) aren't on the map and stay off.
    **Walked 2026-12-13** (Jason's reports, Strava track
    `strava_review/wenakeening_walk_2026-12-13.gpx`, 4.5 km, local; 33 photos of the
    signs, kept local, placed by their EXIF within a meter of the track but one; labels
    in this paragraph as they were): the whole Outer Loop and the W14-W16 corner by Cross
    Street; of the Upper, Middle and Lower Connectors only 6-19%. The Land Trust's posts
    (green blades, white text, a colored arrow disc for a blazed trail): J576 (Outer Loop
    both ways, Highland Street Parking), W12 (Outer Loop), J567 (Outer Loop and To Upper
    Charles Rail Trail on one side, Outer Loop and To Idyllbrook Recreation Area on the
    other), W9 and W4 (Middle Cross Trail, To Upper Charles Rail Trail), W8 (Summer Street
    Parking), W3 and J316 (Upper Cross Trail), W10 and W13 (Lower Cross Trail), W1 (To
    Upper Charles Rail Trail, its blade broken in two: for the contact); "Private property
    beyond this sign" posts at J661 and on the Idylbrook trail south of J567 (with
    the private owner's own sign and the south kiosk, whose notice says "White Blazes - Thru Trail
    to Idylbrook"); kiosks with the 2024 map at Summer Street, Mission Springs, the rail
    trail (a QR box for the map) and the south one. Within 2.6 m of our lines at the median, 7.2 m
    for 90%, 21 m at most (17 m of it near J560). Two bridges, 43 ft on osm_129813854
    (W16 side) and 36 ft on osm_384165747 (W14 side), about 9 m apart: each one's inner
    end is about 7.5 m off our line, toward the other, by the 11 m link between them
    (osm_384165748), so the trail there may run more directly than we have it.
    The Land Trust's new posts are **4x4s** (settled, Jason, 2026-12-14). From photos first: with his wife for scale (5'2", beside the post at J576) the
    post comes out about 5.4 in wide and 5 ft tall, the blades about 4 x 13-14 in; but
    with his hand holding the broken blade at W1 against its post (the hand at the blade's
    depth, so less perspective; a palm about 3.3-3.5 in across) the post is about 3-3.7 in
    (a 4x4) and that blade about 3 in tall and 17 in long. The hand is the better scale
    (his wife likely stood a step behind the post); the post is 1.2-1.4 blade heights wide
    in every photo, so a 3 in blade means a 4x4.
    **Wenakeening walked** (2026-12-06, Jason's reports; labels as they were before the 2026-12-14 cut), with two trail
    maps (both 2024, kept local in `zone_images/`): the Land Trust's ("Wenakeening Woods
    Trail Map", turned about 45 degrees) and Medway's ("Idylbrook Recreation Area to
    Wenakeening Woods Trails", north up; it overlays ours within about 7 m on W8's
    knob, W14, W15 and W16). Every report within 6 m of our lines (one 13 m). The Land
    Trust's trails, and their names on our map (Jason, 2026-12-07; three OSM ways split
    where the name changes, `_1` and `_2`; 163712122 again at W1, `_3` its 51 m on toward the rail trail): the **Outer Loop**, red: W1, W3, J279
    and W8 to W9, by J223 to W12, W13 (OSM's "Yellow", dropped), W14, W10, W7, W4 and
    J316 back to W1 (walked but for W7 to W1, which is from the map); the **Upper
    Connector**, W3 to J316, orange (the map's orange dots; Jason's note at W3, "Yellow to the
    right", was the orange, Jason says); the **Middle Connector**, blue, W9 to W4
    (Jason: blue); the **Lower Connector**, yellow,
    W10 to W13 (Jason, at W10: "Lime Green?"). **White** (Medway, not on the Land Trust's
    map): the W18-W19-W20 triangle and W18 north to J223. The knob loop at W8 (OSM
    276489778, on both maps): its east half isn't real (Jason; taken out, the half
    walked, W8 to J279, stays). A 7 ft bridge on the Cross Street track (W6-J233).
    Jason's two screenshots of the app (kept in his Downloads, 11395 and 11396): north of
    W3 the breadcrumbs go straight north where OSM's line (146138776, 276489777) jogged
    up to 25 m west by J280; the Outer Loop now follows the breadcrumbs (the screenshot
    placed by W3's marker and report 28, 0.09 m a pixel both ways; OSM's points fell on
    its line), and the jog, with J280 and its 21 m to J278, is gone. By the bridge on
    the Cross Street track our line is within about 5 m of the breadcrumbs; the thin grey
    line south from the bridge on the base map is a stone wall (OSM 384977085), not a
    trail.
    The corner by Cross Street (Jason: "the map is pretty off" there): neither map has any
    trail north of the W1-W4-W7-W14 line but W15-W16, where we have OSM's paths (about
    2.5 km, by W2, W5, W6, J233 and up the east side to W11); Jason walked the Cross
    Street track (the bridge). **The heatmap again** (2026-12-07; the 11/25 screenshot
    laid on our map, within 10 m on W8's knob, W14, W15 and W16; heavy heat over 15 m
    from our lines, `strava_review/w_heat_check_2026-12-07.png`): our lines cover nearly
    all of it. Two changes: `trace_w6_east` retraced on the heat's ridge (it ran 15-20 m
    east of it) and from the Cross Street track by Jason's note 4 ("Other trail comes
    back in here?"), not J301 (dropped); and `trace_cross_st_cut`, 68 m across the bend by
    the bridge from his note 1 ("Maybe a trail here?") to the same junction (J347; J348
    at its north end; from the heat, not walked: replace with GPS). **Jason's Strava track
    of the walk** (`strava_review/wenakeening_walk_2026-12-06.gpx`, 4.5 km, local): from
    the rail trail's Cross Street lot by W5 and the Cross Street track to the bridge, down
    to W7, around the Outer Loop, and back by the rail trail. Within 2.6 m of our lines at
    the median, 6.6 m for 90%, 13 m at most. It walked the J347-W7 line, 1-9 m from the
    heat's ridge (8-21 m from the 11/25 trace): that line (still `trace_w6_east`) is now
    the track itself. Two stretches 13 m off, left as they are for the next walk to
    settle: the Outer Loop just past W14 toward W13 (OSM 129813588; the track never comes
    within 17 m of W14's point, so matching it would move the sign) and 36 m south of W3
    (276489777). Left for a walk (Jason plans one, the app's breadcrumbs and Strava
    recording): the singletrack tangle between W1, W2 and W5 (30-60 m bits of heavy heat
    joined by fainter ones, none in OSM). Settled: OSM's 102 m
    track off J223-W18 toward the southwest (239265299, `access=no`) is
    real but stays off: it looked like it went to a neighborhood (Jason, 2026-12-07; on
    since 2026-12-14: Medway's Idylbrook map has it, a dead-end spur).
    Signs now 150-190 m apart at the median (Upper Charles' zones 70-110 m). Next: check
    names and blazes (White, Blue and Yellow Trails at Highland), and walk them (Miller
    Hill east of M7: M14 and M15). Owners from MassGIS parcels (added to
    `uc_data/parcels.geojson`).
    - **Miller Hill (M)** (Chamberlain St to Highland St): 7.3 km since the heatmap, 38
      candidates, 12 signs; 15 after the walk (2026-11-26). All on Town of Holliston land.
    - **Highland Town Forest (H)**, with Mellen Street, Poitras Memorial Land and the
      Daniels Property (north of town; White, Blue and Yellow Trails): 8.1 km, 29, 15 (11
      and four new entrances); 7.7 km and 14 signs after the heatmap. All the Town's; Mellen Street
      has a Mass Audubon CR.
    - **Wenakeening Woods (W)**: 6.6 km, 25, 17 (15 and two new entrances); 11.0 km and 24
      signs with the Medway part, after the second thinning; 8.6 km and 18 signs since it
      matches the Land Trust's map (2026-12-14). Mostly the Upper Charles Conservation Land Trust's land,
      some the Town's, a few on private parcels; in Medway, the Town of Medway's and one
      private parcel.
    About 23 km: about 50 signs at Upper Charles' 2.2 per km (140 on 62.6 km), 44 after the
    thinning and the entrances, so 140 to 184 (182 since two in A and C went). New
    partners to ask, as DCR and The Trustees were: the Upper Charles Conservation Land Trust, and Mass Audubon (the Mellen
    Street CR). OSM's junction counts run high before thinning. The rest are small enough
    for an entrance sign, not numbered ones: by Hopping Brook (4.2 km, mostly track), near Prentice St (2.2 km), Pleasure Point,
    Brentwood, Patoma Park, Factory Pond. Mass Audubon's are left to Mass Audubon (their
    own trails, maps and markers): Waseeka Wildlife Sanctuary, and Broad Hill Wildlife
    Sanctuary (off Highland Street; one 1.3 mi Nature Trail), which is very likely the
    Poitras CRs off Highland Rd (private land, Mass Audubon's CR; OSM has 3.8 km of paths
    and tracks there, more than the sanctuary's trail, some running north to the Ashland
    line). Decided: zones on the Upper Charles map (not a map of their own), its outline in
    patches (`areas.py` `outlines`), opening on the forest itself (`openBounds`).
12. **To do for the new zones** (Jason, 2026-11-25):
    - **The committee worklist** (back burner, Jason, 2026-12-14: to be reviewed as a
      whole later, nothing piecemeal till then): add the new private landowners (owners.html has them):
      the Medway development company's parcel under W11-W15 (W17-W21 before
      2026-12-14; the parcel under the old W2, W5 and W6 is off the map since); and the
      Upper Charles Conservation Land Trust (9 signs in W; a partner to ask, item 11). (H1 looked private
      at first: its point is in Highland Street, and the owner lookup took the parcel
      across the road; it now follows the sign's trail into the land, the Town's.)
    - **A Medway town seal**, white like the others, as `seals/medway.png`: the "Welcome
      to Medway" banner shows it once it's there and the map is rebuilt (item 1; ask
      Medway's permission as for the others).
    - **A contact in Medway** (Conservation, for the Town of Medway's land at W22, W23
      and W24, and maybe as a partner).
13. **Later: numbering neighbors together** (Jason, 2026-11-26). Numbers go out by
    distance from the zone's 1, so signs at about the same distance get neighboring
    numbers wherever they are (Miller Hill's M12-M14 were east, west, east; `HAND_ORDER`
    fixes that one by hand). Tried: numbering nearest-next, each sign the nearest to the
    last whose way out is already numbered. Consecutive numbers come 15-45% closer in
    every zone, but most labels move (18 of A's 22, where temporary signs are up), and it
    still put Beatrice Lane at M8. To look at: a zone at a time, other rules (a branch
    at a time), and whether it's worth it before the signs go up (RENUMBER).
14. **Jason's Strava tracks** (2026-11-26: his export, 2015-2026; 862 activities in
    Upper Charles, 700 of them in the forest, 169 W, 75 M, 7 H). Kept local: the tracks
    in a working folder outside the repo, a review page in `strava_review/` (gitignored:
    our trails, where the tracks went, off-trail clusters, and stretches drawn off).
    Findings: our lines are good (7 stretches 6-9 m off, about GPS error: left be); of 28
    off-trail clusters, 7 are the rail trail (not ours) and one is wandering around on
    top of College Rock (Jason; by the lot, so it looked like a lot);
    trails with none of his activities (62, mostly N and H) only say where he goes, not
    that they're unused. Added (Jason: "those are trails"): seven OSM paths east of
    College Rock around C8, C11, C13 and C14 (OSM 1380865707, 130500783, 306426101,
    1380865706, 1380913337, 1380913335, 1380865712), with 13 junctions; C13-C18 moved
    (Engel's sign is C18 now: the worklist); 130500783 starts 7 m back at J124, where it
    meets the trails, and ends at the loop west of Teeter Totter, a dead end (the loop
    isn't worth including: Jason). Also the rest of Kitchen in F, west from J95 to the Powerlines
    trail (OSM 162500137, three pieces between the trails it crosses; Jason: "a real
    trail, not worth intersections, but may as well connect": junctions, no signs). And
    Condo Rock in R, from Middle Sister to the top (72 m, a dead end: OSM 130212058's
    east end and 1380319243, the top by the lidar at 114 m; Jason: "a trail, at least to
    the top"; the way around the back, down to Middle Sister again, left off). And
    (2026-12-23, Jason's report: "this red trail on OSM seems like the main way now") OSM
    1380319242, a 39 m cut across Middle Sister's 45 m bend by R22, as a section of Middle
    Sister (`osm_1380319242`), with junctions 664 (J368) and 665 (J369) at its ends; the
    old bend kept for now (Jason; Condo Rock starts on it, at J339). The plan rerun from
    `heat.py`: the Middle-Rocky Woods Connector takes the cut, not the bend (the Middle
    Loop doesn't come this way); no post or label moved. And from
    a walk (2026-12-05), two OSM paths from The Intro across to the Cliffwalk north of C7
    (1380865701, 1380913339; Jason: "the osm lines to the cliff walk are real trails"):
    four junctions, no labels moved; OSM's 18 m stub west off The Intro at C7
    (1088174244) left off. Condo Rock's prominence by the lidar is 39 ft, more than
    College Rock's 33 (Rocky Woods Range 165, the two unnamed hills by the Tow Road and
    Adams Street 65 and 54). The hill just west
    of it, on the Charles River Loop by R16 (385 ft, prominence 28 ft, no name found in
    OSM, Trailforks or the 2012 map), is on the map as an unnamed hilltop; Condo Rock is
    labeled too (372 ft). The rail trail's Cross Street lot (Jason: on the north side, just east of the rail
    trail; OSM 1040060989) is L2, a lot like Route 85's L1 (no sign, no zone), with 19 m
    along Cross Street to the crossing and the rail trail from W1's trail past it to W11
    (OSM's line): routes can use the rail trail between W1 and W11, and W's labels moved
    (W23, the rail trail's far end, is W11 now). And Cross Street from the crossing to W5's
    trails (153 m, OSM's street line; Jason: the lot is good access for W5 too).
    And W's Medway signs take its highest numbers, W17-W24 (`TOWN_LAST`, Jason): Holliston's
    are W1-W16, and every route out still passes only lower numbers. The same for every
    zone across a town line, as the first hand numbering had it (Jason): R's Milford signs
    after its Holliston ones (R6 and R7 swapped), and N's one Holliston sign last (N18,
    was N6). Now every zone's towns are one block each: A, H, M Holliston; B Milford then
    Holliston; C Hopkinton, Holliston, Milford; F Holliston, Milford; N Milford, Holliston;
    R Holliston, Milford; W Holliston, Medway.
    Left off: OSM's "Swamp Bypass(Flooded)" (1442933991) beside our Swamp Bypass in F,
    31 of his activities 2020-2026 ("used to be a trail, but it is deeply underwater").
    The review is done (Jason, 2026-11-26: no other candidates). Still possible: redraw
    the traced trails (`trace_m2_west`, `trace_w6_east`) from his tracks, kept for that
    in the working folder (the export's zip copy deleted).
15. **The PDF map** (Jason, 2026-12-09): the forest (zones A B C F N R, not H M W) as a
    printable map in the style of the Land Trust's Wenakeening Woods map (title band, Gill
    Sans, trails as black dots on a band of their blaze color, a legend with a dark tab), with
    every sign as on the web map (numbers included: Jason), zone A's temporary signs as the
    web map shows them (a white tag beside the sign saying what it reads, and a footer line:
    Jason, 2026-12-09, for the kiosk), parking, bridges, hilltops, and a
    quiet base: lidar contours every 10 ft, OSM water, wetlands, roads, buildings and stone
    walls (`uc_data/osm_base.json`, from `uc_osm_base.py`), MassGIS conservation land as a
    tint (outlines only, never owners' names). Legend only, no side panel of prose for now
    (Jason). Two sizes from the same drawing (`pdf_map.py`, `SIZES`): a **24 x 36 in
    poster** for the kiosk (its space is 33 x 46, but 24 x 36 is the printer's largest:
    Jason, 2026-12-10; first drawn at 33 x 46) at 1:4,700, and **11 x 17** at 1:10,300. Every build
    makes both (`upper_charles_map.pdf`, `upper_charles_map_11x17.pdf`), so they match the map;
    names that don't fit are left off (the build prints them: about 15 on the poster, 30 on
    the tabloid). Linked from the About page's "Print the Map" (2026-12-09). The poster also
    carries both kiosk flyers, short, as one **More information** panel styled as the legend
    (Jason, 2026-12-10), at the top right under the scale (else wherever it covers no trail or
    sign): the map on your phone (a QR code to the live map: the kiosk is at an entrance) and
    the signs (the plan; zone A's temporary ones, the white tags with an example; the footer's
    temporary-sign line then goes). Not on the tabloid (Jason): it keeps the footer line.
    **From the Land Trust's Wenakeening map** (Jason, 2026-12-23, after a trial of
    Wenakeening drawn by pdf_map.py, kept local): **property lines**, dash-dot, the
    boundaries of the assessors' parcels the trails cross (uc_data/parcels.geojson, no
    names; each boundary once, joined end to end: `property_lines`); **information
    kiosks**, an "i" in a brown circle beside the lot's P (or at the spot), from an
    intersection's `kiosk` (Wenakeening's five: the rail trail W1, Summer Street's two
    lots, the south kiosk J367 from the 12-13 walk, Highland Street from their 2024 map);
    the forest's four (Jason, same day): A1, F1, the Route 85 rail trail lot (L1), and
    College Rock's, on the College Rock Lot Trail just west of the summit (Jason: "the
    College Rock Connector"; not at an intersection, so region()'s `kiosks`, a spot of its
    own); **stone walls** in their style, a chain of stones, but filled
    in a soft warm stone color with no outline and small gaps (Jason, same day: as grey
    open rings, bolder, they looked like a white-blazed trail's band and an unblazed
    trail's dots); and
    **the legend only what the map draws** (`drawn`, recorded by draw_map: a sheet
    without a closed trail or a road link doesn't list them). Pages may also set their
    own title, subtitle and footer, `clear_panels` (the legend clear of every trail and
    sign) and `cuts_by_name` (each cross trail in the legend by its color), for the
    trial. The trial: the plan's W view (the Land Trust's trails and posts, not our new
    two), OSM's base for it downloaded on its own, letter sideways at 1:5,200; next for it,
    if wanted: their landmarks as labels, a frame turned to the property.
    **Miller Hill and Highland on letter paper** (Jason, 2026-12-23): `miller_hill_map.pdf`
    (1:6,600) and `highland_map.pdf` (1:5,900, sideways), each the plan's view of it (`view`
    in `SIZES`: its trails as blazed, its signposts; Highland's not yet numbered, the legend
    says so), framed on its trails (Miller Hill's on the frame's south edge, `south_edge`:
    centered, the upright page's spare height went half below the trails, and the legend
    crowded them; now it all goes above, for the legend; and these maps keep the legend a gap
    clear of trails and signs, Jason, 2026-12-24); triangle and dot blazes drawn as on the plan's page
    (`blaze_style`: square dashes or dots of the color on white), so Miller Hill's Blue and
    Blue Triangle, Orange and Orange Triangle are told apart. Their base map: OSM's for a
    second box (Miller Hill, Highland, Wenakeening: 42.168,-71.468,42.218,-71.420), added to
    uc_data/osm_base.json (`uc_osm_base.py --add`; the file 1.7 MB to 3.3); no conservation
    tint there (openspace.geojson stops west of them), so the legend and credit leave it
    out (the credit names only the sources a map draws). Linked from the plan's Miller Hill
    and Highland tabs and About's Print the Map. **Wenakeening links to the Land Trust's own
    map** instead (their 2024 PDF, Jason: https://storage.googleapis.com/juniper-media-library/117/2025/12/Wenakeening-map-2024-3.pdf),
    from the plan's Wenakeening tab and About. Miller Hill has no kiosk, but a couple of
    trail map boards (Jason, 2026-12-23: what "the kiosk map" in these notes means; they
    stay off the map).
    **Later, fun** (Jason, 2026-12-23): Teetering Rock (the web map's landmark, R1 in F, by
    `mark`; the PDFs draw no landmarks yet), drawn in the PDF's style. The bridges stay as
    they are (Jason: "great the way they are").
16. **The Blazed Loops Plan: blazes and signs like Wenakeening's** (Jason, 2026-12-10; a
    draft, not adopted: "may be a much better plan than my original"; named 2026-12-11, and
    the numbered plan the Numbered Zones Plan: "be prepared to make this the plan, and the
    Numbered Zones Plan the alternate, as I like this sooo much more". The names and which
    is current are in `plans.py`; About has a "Two Sign Plans" section comparing them, and
    the Blazed Loops Plan's owners page keeps its comparison with the zones' signs). Then
    made an equal option (same day): its owner report laid out like the zones' (`land.py`,
    `owners.py`), each owner and CR linked to the same row in the other report, which has a
    column for it too; a post's panel like the map's sign panel (area, temporary sign, way
    in, owner and CR, hovering lights up the owner's posts, its sign, its trails with the
    next posts; `?post=A7`); About with a card row and a section for each plan (the zones'
    Print the Map, Zoning Philosophy, Sign Design and Temporary Signs; the loops' Print the
    Map, Blazing Philosophy with a table of loops, Sign Design with sample signposts), the
    current first, and the comparison table's rows alike. **Neither is being signed**
    (Jason, same day): both are options for discussion. What sets the zones apart: they
    match the temporary signs, and their blazes are the ones on the ground, so they're on the
    interactive map used in the field until the forest is reblazed. `plans.ON_MAP` (was
    CURRENT) says which the map shows and About puts first; the poster's panel says the
    committee "is weighing two options", and "if this numbering is chosen". Walking Wenakeening and
    Miller Hill: their maps and blazing are better than the forest's, and Wenakeening's new
    signs (cedar posts, dark green blades: a trail's name with a disc in its blaze color and
    arrows, and blades to parking and the rail trail; photos kept local) wouldn't be
    improved by numbered ones. So: the small areas get signs to match Wenakeening; the
    forest's blazing is rethought from a blank slate ("the current blazing is nonsense");
    then maybe the same signs there. The plan, `blaze_plan/` (published,
    https://tendiamonds.github.io/Quinobequin/blaze_plan/; its README says how it's made):
    loops picked from Jason's Strava tracks (the use of each trail, junction to junction;
    the use itself stays local, `strava_review/blaze/`), then by hand. **Vocabulary**: a main
    loop per area, its own color; cross trails leave a loop and come back to it (white where
    a loop has one; where it has more, each its own color: Jason, "better if they weren't
    all white"); connectors are two diamonds, one above the other (below). **Decided** (Jason): nothing in the powerlines area or beyond (the
    Powerlines trail and south of it); no loop in NEMBA's land, only the Main Trail round it,
    from the junction south of N16 to the Rocky Woods Loop; more connectors and cross trails,
    and these blazed: R21-R19-R20-R16-R14, R19-R13, Burial By-pass, A15-A8, B13-B14 (Krusher,
    the trail between them), Challenger, Dennis Playground, A5-A6-A9-A7 (the Town Forest
    Trail, then to A7 by A11), and 7-11 (R18-R13; Jason, 2026-12-10); and a connector from the Main Trail
    to Fairbanks' black cross trail (Cross Trail 4; blue since 2026-12-11) down One Ledges (R9, Nemba Way to N1, One Ledges to N18,
    Three Ledges to F16: Jason, same day), blazed after the fill (`REQUIRED_LATE`: before
    it, it took the black trail's place). Giggity was blazed already (the Rocky Woods Loop,
    R8-R3, and a white cross trail, R3-R1). Also an 11 x 17 of it (`upper_charles_map_plan_11x17.pdf`,
    made by the build), and **letter sheets, one for each loop** (Jason, 2026-12-21: to hand
    out at a trailhead, at town hall, or print at home; `upper_charles_map_plan_<loop>.pdf`,
    `SIZES`' sheets in `pdf_map.py`): College Rock 1:5,600, Beaver Brook 1:4,400, Adams
    1:5,200, Middle 1:5,000, Rocky Woods with the Main Trail 1:4,600 (side by side, and the
    Main Trail too long alone), Fairbanks 1:6,000, about twice the tabloid's 1:10,300, with
    its text and lines; upright or sideways, whichever is bigger. By area, three sheets,
    was tried first: 1:7,500-10,100, the south as wide as the forest (the Main Trail and
    Fairbanks side by side), so no better than the tabloid. Each: the loop whole, with its
    cross trails and spurs; the rest of the forest to the page's edge under a white fade
    (`SHEET_FADE`, past a hull of the loop's trails), so nothing looks cut off; "to the
    Adams Loop" where a connector leaves; a small map of the whole forest with this
    sheet's part outlined; the legend without its Map section, its loops those drawn in
    the sheet's own part (a shared stretch's too), shrunk (to 72%) till it fits clear of
    the sheet's own trails and signs, as the scale and small map (the poster's More
    information placement); Rocky Woods' has no clear room, its legend on the faded
    Fairbanks Loop. About's Print the Map lists them. Its owner report, `blaze_plan/owners.html` (Jason, 2026-12-10: posts need
    permission, blazing less so): each post's owner and CR, each owner's blazed length, and
    today's signs on the same land (70 posts on 9 owners' land, against 138 signs on 14; five
    private owners with signs today would have none; NEMBA 1, against 17). All four areas
    since 2026-12-16 (Jason: the forest, Miller Hill, Highland, Wenakeening; was the forest
    only): 105 posts on 10 owners' land, against all 185 of the zones' signs; the other
    areas' trails named with their area (Miller Hill and Highland both have a Blue, Yellow
    and White Trail), Highland's posts counted, not numbered yet, and the zones' report
    counting all four for its column. Holliston Map 3 Block 2 Lot 4 (84.5 acres, no
    owner or deed on record) is the original Adams Town Forest, with no CR (Jason,
    2026-12-10; today's A4 A7 A8 A10 A12 A15 A16 A18 stand in it, none on CR land): taken
    out of cr_parcels.geojson, where it was the one parcel with no deed. About has a paragraph on it, linking all three (Jason, 2026-12-10; so the
    page isn't noindex any more). **Post numbers** (Jason, same day: letter and number, the
    letter the loop's): numbered from the loop's way in, round it clockwise, then its cross
    trails' posts and the connectors' nearer it than any other loop; where loops meet, the
    first of C A B F R and the Middle Loop. A1, C1 and F1 are where they are today. The
    Middle Loop is X until it has a name (M is Miller Hill's). Now: 6 loops (College Rock, Adams, Beaver Brook, Fairbanks,
    Rocky Woods, and a Middle Loop), 14 cross trails, 30 of 48 km blazed, 67 posts (A1-A15,
    B1-B11, C1-C11, F1-F15, R1-R10, D1-D5 (X until 2026-12-12); since the changes of 2026-12-11). White blazes on the PDFs have a darker edge: on
    paper, Right Turn Clyde and Farm Way (white cross trails) looked unblazed (Jason).
    **Wayfinding** (Jason, 2026-12-10: too many blades to the entrances, and they should be
    where you'd decide: A6, not A7): on each loop and the Main Trail, a blade to each way
    out at the post where the way there leaves it (its post nearest it by the trails),
    within 3 km (`EXIT_M` in signplan.py). For a way out's own loop, that's where its way in
    meets it (A2, C10; the rail trail's X2 and B2, said by their connectors' blades); Dunster
    Road's F1 is on the Fairbanks Loop. So A6 says Dunster Road (leaving the Adams Loop),
    A7 too (leaving the Middle Loop). None to Route 85's rail trail parking: "To Upper
    Charles Rail Trail" says it. 20 such blades on 19 posts, from 83 on 66 (all blades:
    157, from 222). (A first try,
    the nearest three where two loops meet, put them on A7-A10 and not A6.) The forest only; Miller
    Hill and Highland point to their nearest parking, as before. **Arrows** (Jason, same
    day: X4 had two "To Adams Loop" blades, and a loop through a post showed one way): a
    blade shows every way its trail goes from the post, the way you came too; one blade per
    place a connector leads (X4: To Adams Loop → ↓); the post faces you coming in on a trail
    that ends or branches off there, so the trail through it reads both ways. Miller Hill
    and Highland's too. **Arrows up, down, left or right** (Jason, 2026-12-14: diagonals
    only under extreme need): each trail out of a post gets its own of the four, the best
    fit for all of them together (`assign_arrows` in signplan.py; a Y, B6: ← ↑); a diagonal
    only where four can't do it, more than four trails or a straight arrow more than 70°
    off its trail. None now (2026-12-15): R7's went with its post between its junctions
    (below), and F2's and C8's are set by hand as L's, down then left (`ARROWS_BY_HAND`
    in forest.py; at C8 by the junction 12 m behind it where the cross trail leaves: a
    post standing for two junctions has both's hand-set arrows). The L's are side then
    up or down (`left>ahead`), or up or down then side (`back>left`).
    **Cross trail colors** (Jason, 2026-12-11: two white Fairbanks cross trails, 38 m
    apart): each loop's cross trails are colored together (`cut_colors` in forest.py), the
    fewest sharing and those that do farthest apart, then the earliest in CUT_COLORS. None
    share now: Fairbanks white, yellow, purple, blue, black (1-5); Adams yellow, white,
    blue (1-3; were white, black, yellow; since the Middle Loop change, Adams has four:
    white, yellow, black, blue). The page's lists pick a trail out on the map.
    **Named trails kept whole** (Jason, same day: Beaver Brook's two cross trails each had
    part of Krusher): a loop's cross trails are regrouped (`regroup_cuts` in forest.py),
    the same trails, joined by name first; then a connector that ends on a cross trail, where
    its trail goes on along the cross trail to the loop it leads to, goes on to the loop
    (`extend_connectors`; Jason: "allowing connectors to extend through cross trails"). So
    Log Run (C6-B8), Battle Scar (C6-B4), Right Turn Clyde (X4-A14) and Holliston Highway
    (from A15 to A4) are each one connector. Beaver Brook has one cross trail, white, all of
    Krusher (B7-B10, ending on the Battle Scar connector); Adams Cross Trail 1 is the 140 m
    of Firepit, Campfire Trail and Do You Feel Lucky between A15 and A16, both ends on
    connectors (both since changed: the Middle Loop by hand, below). Same trails blazed,
    same posts and numbers. Connectors with no trail (where
    loops touch) are left out; the page listed them as 0 m. Middle Sister stays split (a
    connector each side of the Rocky Woods Loop); loops that follow part of a trail and turn
    off it (Holliston Highway, Milford Byway, Knee Jerk, Giggity, Top Down) are left as
    they are. **Wording** (Jason, same day): connectors join the areas the loops cover to
    one another, not necessarily at the loops; cross trails are more trails within a loop's
    area. So the page, README, About and the PDF's legend say.
    **Private land, held in reserve** (Jason, 2026-12-11: "keep that in our pocket for when
    we find out what the private landowners say"). Nine posts are on private land, NEMBA's
    R10 aside: A5 and C4 within 7 m of town land (the parcel lines aren't that exact); C5,
    C10, R11 25-60 m from it; R3, R7, R8, R9 deep in it (Rocky Woods Cross Trail 2 and the
    7-11 connector make them: unblazing those drops all four, and 7-11 with them). Or as at
    Wenakeening, where the trails go onto private land unblazed, with a sign at the line
    ("private land from here, be respectful"; Jason will photograph it): `blaze_plan/boundary.py`
    (and `boundary_page.py`, a local map). Then 4.6 of 29.8 km unblazed (the Fairbanks
    Loop's south 1.4 km, Rte 85 Realty; Rocky Woods' west 0.85 km and the Main Trail's 0.4;
    the College Rock and Beaver Brook side by C4 and C5, 0.6; most of Adams Cross Trail 3),
    the 9 posts dropped and 23 boundary posts added (84, against 70; maybe 15-18 with the
    mostly private cross trails dropped and the parcel lines checked). An overlay, not a
    redesign: done for real, the loops would be laid out knowing where the gaps are. (Those
    counts are from before the Middle Loop change; with it, 59 kept + 23 = 82, against 68.)
    **The Middle Loop by hand** (Jason, 2026-12-11: it should share only A8-A9 with the Adams
    Loop): `LOOPS_BY_HAND` in design.py, set before the other loops are chosen, its ring by
    data number (plan A8 A9 X3 X2 X5 X4), 2.5 km (was 3.3). The
    main loops' 5% sharing limit (`MAIN_SHARE`) doesn't count a loop by hand: counted, the
    Adams Loop gave up A8-A9 for a worse one, and a second Fairbanks loop appeared. What was
    inside the Adams Loop is Adams's now: Cross Trail 1 all of Holliston Highway inside it
    (A4-A15-A10, white), Cross Trail 2 Deer Way and all of Right Turn Clyde (A7-A15-A14,
    yellow; `REQUIRED` has it); Burial By-pass is Cross Trail 3 (black: four
    cross trails, four colors free there), Town Forest Trail Cross Trail 4 (blue). Firepit,
    Campfire Trail and Do You Feel Lucky are unblazed (they were a 140 m piece between
    connectors), so two posts go; the old X4 is A15. Other loops bent by not sharing: tried
    `MAIN_SHARE` at 10% and 20%; only Beaver Brook changes (it would drop North Star,
    Uberberm and part of Top Down for Battle Scar and Gulley, 171 m shared with College Rock:
    2.0 km, more used, less round). Not done, and not wanted (Jason, same day: the Beaver
    Brook and College Rock loops meeting is fine, their posts' areas don't overlap).
    **North Star at C17** (Jason, same day): it meets Beaver Brook Way at the bend about
    20 m west of C17, not beside it to C17; its line there was doubled. Now it ends at the
    bend, at a new unsigned junction (number 648; `geometry_note` on tf_94); no sign label
    moved. The plan's C4 is that junction now (it was C17); the Beaver Brook and College Rock
    loops share Beaver Brook Way C5-C4, 78 m. **Nothing of the numbered plan** (Jason,
    2026-12-11): the alternate plan mentions nothing of today's numbered plan but its
    temporary signs. Its settings (`REQUIRED`, `REQUIRED_LATE`, `LOOPS_BY_HAND`, the ways in,
    the ways out) are by intersection data number, not today's labels (which every build
    renumbers); the plan came out identical. A post's sign no longer says "today's sign
    C3", only, where one stands, "a temporary sign, A1, stands here now" (`POSTED_SIGNS`);
    the page's note on today's labels is gone, the Main Trail runs "from Cell Tower Trail",
    and Highland's parking is "Highland Street Parking" (was "(H5)"). The owners page still
    sets today's plan beside it (a question for Jason). **No black blazes** (Jason, same
    day): out of `CUT_COLORS`. Burial By-pass is green; Fairbanks Cross Trails 1 and 2 share
    white, 196 m apart (five cross trails, four colors free); Fairbanks 4 yellow, 5 blue;
    Rocky Woods 1 blue, 2 white.
    **Doubled trail ends fixed** (Jason, same day: all 20 on the review page,
    `doubled_ends.py`): each trail end drawn on another trail's line into a junction now
    ends where it leaves it (`geometry_note` on each). 13 got a junction there; 7 were
    trimmed less than 10 m from a sign (C3, F2, F8, N8, R13, and junctions 323, 641), so the
    build still joins them at the sign (its 10 m snap) and only the lines changed. The
    numbered plan renumbered four pairs (R13/R14, C9/C10, C12/C13, C25/C26; none posted).
    In the alternate plan, Battle Scar now meets Log Run 12 m short of the College Rock Loop
    (junction 650), so `REQUIRED` has that 12 m and Battle Scar: Log Run is one connector
    (C6-B8), Battle Scar Beaver Brook Cross Trail 1 (green), Krusher Cross Trail 2 (white).
    **One post for two close junctions** (same day; 40 m in the forest since 2026-12-15,
    below): junctions 20 m or less apart, joined by
    a blazed trail, have one post (`ONE_POST_M` in signplan.py), at the one on a loop, with
    both junctions' blades: C6 (with Battle Scar's junction 12 m off) and R4 (both sides of
    Middle Sister's crossing of the Rocky Woods Loop, 16 m). R numbers after R4 moved down
    one; 67 posts. **7-11 at R18**, the same (Jason, same day):
    it leaves The Main Trail at the bend 16 m east of R18, not at R18; it starts there now
    (junction 649; no label moved). The plan's post is there, R8; R8 and R9 swapped numbers.
    **Spurs** (Jason, same day): the trails from a way in to its loop are a kind of their
    own, not connectors: the loop's color both ways, as dots (cross trails would be dots
    too, but never their loop's color). Four: Adams Street Parking (A1-A2), College Rock
    Park (C1-C2), and the rail trail to the Middle Loop (D1-D2) and to Beaver Brook
    (B1-B2). Their blades have the loop's disc both ways; the page lists them, the PDF draws
    them as dots in the loop's color.
    **The numbered posts** (Jason, 2026-12-12): each of the five stands where the plan has
    a post (1 A15, 2 A6, 3 F2, 4 F6, 5 F12; labels as renumbered below), so the signs could go on them. A post stands on
    one side of its junction (`post_dir`), so its arrows are read standing in the junction
    facing it (`faces` in signplan.py, from forest.py): post 3 is on F2's north
    side, the white and purple cross trails both behind you, ↓ and ↙. Post 4 is on F6's
    south side (Jason, same day: F5 on your left, F7 on your right). At F12 (post 5, west
    of its junction) the blue cross trail is ahead, though its line leaves 50° to the left:
    set by hand (`ARROWS_BY_HAND` in forest.py, post and next intersection by data
    number), the loop ← →. Post 2 (north of A6) is read facing south, the connector to the
    Fairbanks Loop and the Dunster Road Parking blade ↑ (`FACING_BY_HAND`). The post panel says which numbered post stands there,
    its number drawn above the blades as it's routed into the wood (Jason's photo of
    posts 3 and 4, 2026-12-14): each digit one round-ended stroke, a flat-topped 3, an
    open 4 with two uprights (`blaze_plan/digits.json`, drawn by the plan's page and
    About's samples).
    **Post height** (Jason, 2026-12-21; open): the numbered posts are shorter than
    Wenakeening's, and new posts should match Wenakeening's. From Jason's photo beside
    post 3 (2022, kept local) it stands about 40 in; Wenakeening's about 4.5-5 ft (the
    photo at J576, likely a little high). Post 4 (F5, Grand Junction) is the worst: 5
    blades, the number and logo plates and its routed 4, ~29 in of sign, its lowest blade
    ~19 in off the ground on a 40 in post. Jason will measure the posts, then we'll talk
    again. Decided: the numbered posts aren't replaced; where the blades don't fit on
    one, it stays for posterity and a new post goes in at that spot (not much saved by
    reusing them). **All of a post's signs on one face** (a design goal Jason is happy
    with): no plates moved to a side, no number on two faces. A new post at 3 or 4 could
    stand across the trail, so up arrows, not down (Jason, same day). Tried (not kept):
    at F2 (post 3, standing south, `FACING_BY_HAND` 180 "S", its L `ahead>right`) every
    arrow is up or across: the loop ← →, the Center Cross Trail ↑ then →, the East ↑. At
    F5 (post 4, standing north) the Fairbanks-Rocky Woods connector goes ↑, but the loop
    and the West Cross Trail, leaving at Grand Junction's other junctions, become across
    then down (← then ↓, → then ↓): one down for two.
    The plan page's sign mockup draws a numbered post as it stands, to scale, a line
    where the dirt is (`POST_IN` in review_template.html, 40 in from the photo, for all
    five till measured; Jason, 2026-12-21; all of it as to scale as we can: Jason will want
    it when we discuss plans). The lowest plate's bottom: post 4 (F5) 12 in off the
    ground, post 1 (A15) 26, post 2 (A5) 23, post 3 (F2) 19, post 5 (F10) 22. Not yet
    measured: the routed digits (drawn 1.8 in tall) and the gaps between blades (0.5 in).
    Each post's panel has **Print it to scale** (`printSign`, Jason, 2026-12-21: better than
    a screenshot): its sign on a letter page of its own at 1:5 (`PRINT_SCALE`), a numbered
    post with a ruler in inches off the ground, every post a 12 in scale bar. The post and
    the ground drawn there as SVG, not CSS gradients (Jason, same day: post 4 printed with
    them white, a printer leaving backgrounds out); checked printed with backgrounds off.
    The ground there solid, its line a solid strip (no fade, no border: its faded dirt
    didn't print, Jason, same day).
    **Measured** (Jason, 2026-12-23, out of the ground): post 1 (A15) 45¾ in, post 2 (A5)
    46¾, post 3 (F2) 42¼, post 4 (F5) 41¾; post 5 (F10) not yet (drawn at 44, about the
    others', marked not measured). The photo's 40 was low. `POST_IN_BY` in
    review_template.html. The lowest plate's bottom now: post 4 (F5) 14 in off the
    ground, post 3 (F2) 21, post 5 (F10) 26, post 2 (A5) 29, post 1 (A15) 32.
    **Wenakeening's measured** (Jason, 2026-12-25; the map's labels, the plan's in brackets):
    W4 (W10, data 571) 52 in out of the ground, W5 (W9, 559) 52½; the rest drawn at 52, marked
    not measured (`WENA_IN_BY`, by data number). So 4.3 ft, not 4.5-5: still 5-11 in taller
    than the numbered posts. Their blades 16 in wide (W8's: the one measured; Jason meant to
    measure a few). The 12-13 photos say one size: straight on, every blade is 4.4-4.6 times
    its post's width (W8, W5 both, W2, W9: 15.5-16 in on a 3.5 in post), the heights alike;
    the shorter-looking ones are seen at an angle (W3's lower blade is on the face at right
    angles), and W1's 17 by hand is within the error. A tape on one or two more would
    settle it. The plan's page draws the blades' text on one line, never wrapped, in lettering
    as wide as theirs, and outlines in red any blade that doesn't fit (Jason, 2026-12-25).
    The text centered on the blade, not in the room the arrows leave it (Jason, 2026-12-25):
    off center only as far as it must be to clear the arrows on one side (a grid, arrows |
    text | arrows, the two sides sharing the room). 202 of the 230 blades centered; the rest
    (the connectors' "To ..." with their two diamonds, a few long names) 5-17 px off.
    An inch apart (W5), the top one an
    inch below the post's top (W4: "3" 1" from the top", read as 3 in tall, 1 in down).
    The plan's Wenakeening posts are drawn standing now, as the numbered posts (a new one we'd
    add at 52, as tall as theirs). W8's post is on the Wenakeening side of a stone wall
    (Jason): the Land Trust's land, as the owners page has it.
    **Number plates** (Jason, same day): a post's number on a small plate, about 3.5 in
    square, under the blades, quiet on the 4x4 post, with the town's name (Jason, same
    day); Wenakeening's posts could have them too, if it's done there. The logos on a
    plate the same size under it, one per CR holder and NEMBA's on its land; at first
    each on its own plate (a 4x4's face too narrow for two), then (Jason, 2026-12-15)
    **The Trustees and DCR on one plate** where a post has both, stacked: three designs
    (The Trustees; The Trustees and DCR; NEMBA), each approved once (DCR approves any
    design with its logo). 26 posts: 20 The Trustees and
    DCR (Fairbanks CR), 5 The Trustees (Adams Street additions), 1 NEMBA (`logos` in
    plan.json, from the CR). About's Sign Design and samples, and the post panel, show it
    (the logos by name). No town seal (Jason, same day: the plates are too small).
    **The Middle Loop's letter is D** (Jason, same day: while it has no good name, A B C
    D), not X: its posts are D1-D5 (were X1-X5; earlier notes say X).
    **Numbering round the loops** (Jason, same day): a loop's numbers start at the loop
    post nearest its 1 (its way in off the loop), so C2 is where College Rock Park's spur
    meets the loop (was C10), and the numbers go on round from there (C3 was C11, C4 was
    C2, ...); the Fairbanks Loop is numbered the other way round (`COUNTERCLOCKWISE` in
    forest.py): F1 the same, F2 was F13 ... F13 was F2. Earlier notes have the old labels.
    **Connector blazes: two diamonds** (Jason, same day), one above the other, in the
    colors of the areas at its ends: on top the one you're headed to, below the one you're
    coming from, so from the other way they're the other way up. Was one diamond in the
    color of the area ahead (clever, but confusing, most of all where a connector runs on
    a cross trail). The signs' connector blades keep one diamond, the color of where they
    lead.
    **Two sign rules** (Jason, 2026-12-14, from walking Wenakeening's new posts):
    **every blazed trail signed at every post**, the one you're on too, not only the one
    that leaves it (Wenakeening's are like Massachusetts street signs: where a minor trail
    meets a major one, only the minor one is signed, so at a Lower Cross Trail post there's
    no Outer Loop blade); and **all of a post's blades on one face** (at J576 the Highland
    Street Parking blade is at right angles to the Outer Loop's, so from the other way you
    see its back). The plan does both already (every post has a blade for every blazed
    trail through it, the connectors' and spurs' by where they lead: checked, 91 posts);
    About's Sign Design says so now. Jason will suggest both to the Land Trust for
    Wenakeening (with the broken blade at W1, item 11).
    **Wenakeening on the plan** (Jason, 2026-12-15: to propose to the Land Trust): its own
    tab, its 11 posts as they stand (`W_NOW` in hm.py, by data number, from the 12/13 walk)
    and what we'd add, dashed: the Outer Loop on the 8 posts without it (the cross trails'
    posts and the ways in; every blazed trail at every post) and a number plate on each,
    W1-W11 round the Outer Loop clockwise from the rail trail's way in (562), the plan's own
    numbering, not the map's W labels (Jason's pick). Blazed-trail blades only: their blades
    to parking, the rail trail and Idylbrook as they are (the J567 blade's "Idyllbrook" as
    it's spelled). The Land Trust's posts only, not Medway's. The posts are exactly the
    junctions where its blazed trails meet, plus W5 (Highland Street) and W7. And a
    numbered post at every way in (Jason, same day; for illustration: where there's a
    kiosk it might carry the sign; `W_NEW` in hm.py), numbered after the loop's, the
    nearest it first: W12 at the Summer Street (south) lot, at its path's end (no
    intersection there: the trail end nearest the lot), W13 at the Highland Street lot
    (588). **The Highland Street path is blazed red** (Jason, same day; added to the trail
    data, 576 to 588 by 575, 573 and 558). **Both lots' paths as spurs** (Jason, same day):
    red dots, as the plan's spurs, from the way in to the loop (`W_SPURS`): the Highland
    Street path (red now) and the Summer Street path (not blazed), their blades in red
    (W5's and W10's to the lots, as they are but for the red disc; W12's and W13's "To
    Outer Loop"). The rail trail's way in has its post (W1);
    the north Summer Street lot's path meets the loop at W11 after 90 m, no post at the
    lot; Idylbrook's lot is Medway's.
    Arrows from the trail lines, not the photos. The plan's network (`heat.pkl`) was made
    again from today's trails for it (the 12-14 names); the forest's plan came out the same.
    **The Rocky Woods Loop changed** (Jason, 2026-12-15; labels as they were before): set
    by hand (`LOOPS_BY_HAND` in design.py, by data number, in place of the area's own pick),
    1.9 km (was 2.2): its east end by the old East Cross Trail (Giggity, R2-R5), not round
    by Fairbanks (R5-F6-F7-R1-R2); on the west by Three Sisters West and Middle Sister
    (R3-R6-R8-R4, the old West Cross Trail and the Middle Sister piece of the West
    connector). So the Main Trail goes on from R1 to the Fairbanks Loop at F7 (1.3 km,
    was 1.0: it runs to the first loop it meets, and that stretch is named The Main Trail).
    What's left, from the design's own rules: the loop's old R3-R4 stretch is a cross
    trail (the West Cross Trail, white, 185 m); R5-F6 the Fairbanks-Rocky Woods connector
    (348 m); R1-R2 a Main Trail-Rocky Woods connector (41 m, East; the West is now R10-R8,
    75 m, the Center 7-11). And (Jason, same day) **The Gigg** across the loop, a cross
    trail (`REQUIRED` in design.py; Jason called it Giggity, as OSM and so the map's tiles
    name it: ours is The Gigg, NOTES' Decisions): the East Cross Trail, yellow, 529 m,
    from the loop west of old R2 to the loop between old R4 and R5 (two new posts). The R
    posts renumbered round the new loop; 69 posts (was 67). Knock-ons in the Fairbanks
    Loop's cross trail colors (`NEAR_M`, colored area by area, Rocky Woods first): the
    Main Trail's purple now comes within 400 m of the Center Cross Trail, and The Gigg's
    yellow within 400 m of the Fairbanks Extension, so of its five cross trails, with only
    white, yellow and blue free, the Center and the Extension are white, the East and
    the West yellow, the South blue (was: East and West white, Center purple, Extension
    yellow).
    **The Adams Loop takes its Southeast Extension** (Jason, 2026-12-15; labels as they
    were before): set by hand too (`LOOPS_BY_HAND`), 2.8 km (was 2.6), from A5 to A3 by
    the Town Forest Trail, not by A4. A loop set by hand is now taken in its area's turn,
    as its own pick was (else the Beaver Brook Loop, picked after Adams, took Adams'
    trails). The old A3-A4-A5 stretch: Holliston Highway now runs on from A4 to the loop
    at A3 (its own trail; 762 m), and A4-A5, Sudden Impact, is the **Southeast Cross
    Trail** (blue, 191 m). Burial By-pass, the loop's one extension now, is the Adams
    Extension (was North Extension). The A posts renumbered round the loop: old A4 is A14,
    and numbered post 2 stands at A5 (was A6); still 69 posts.
    **The Beaver Brook Loop shares Gulley** (Jason, 2026-12-21; labels as they were
    before): loops share a boundary, not overlap, as the Middle and Adams Loops. It crossed
    the College Rock Loop: its north side, North Star and Uberberm (C6-C9, 449 m, a new
    trail), lay inside College Rock, and College Rock's Gulley (C9-C8-C7, 379 m, a main
    one) inside it, so the Center Connector (Log Run, C8-B8) was all inside Beaver Brook.
    Now set by hand (`LOOPS_BY_HAND`) by Gulley: 2.0 km (was 2.2), sharing C9-C8-C7 with
    College Rock (C7-C6 is College Rock's alone). Log Run is Beaver Brook's **Center Cross
    Trail** (white, 403 m); North Star and Uberberm are dropped, as the design left them
    (Jason: if it drops them, that's probably for the best). Knock-ons in the colors:
    the North Cross Trail (Battle Scar) blue, the South (Krusher) and the College Rock
    Cross Trail green (were green, white, white). The three meet at B11 but stay three:
    each a named trail, kept whole. 65 posts (one fewer: old C6 goes), 29.7 km blazed
    (was 30.2). **Double blazed** (Jason, same day): a stretch two blazed trails share
    is drawn in both colors, side by side (not one over the other, as a connector's two
    colors are), on the PDF (`plan_bands`, `offset_line` in pdf_map.py) and the plan's
    page (`offsetLine` in review_template.html, redrawn at each zoom): Gulley, the Middle
    and Adams Loops' A7-A8, and Miller Hill's White Trail with the Orange (M4-M6) and the
    Blue Triangle (M6-M8). Each color on the side its loop lies (Jason, same day): on
    Gulley the College Rock Loop's purple north of the Beaver Brook Loop's yellow, on A7-A8
    the Adams Loop's blue east of the Middle Loop's red (`with_sides` in review.py, each
    loop's `inside` in plan.json, by which side of the line is inside its ring; both
    renderers sort by it). Where they aren't all loops (Miller Hill's), each on the side it
    goes off to where they fork (Jason, same day), by how far left it turns there, at the
    end where they differ most: the Orange west of the White on M4-M6 (it goes north at M4,
    the White east), the Blue Triangle west of it on M6-M8 (on southwest at M8, the White east).
    On the page, the trails' dark edges are in a pane of their own under every line (a
    shared stretch's one edge for both trails), and a picked trail's white glow under
    that (Jason, same day: the edge had been over the other half, or the glow, by which
    trail drew it): a picked loop on a shared stretch, its half bright, the other faded.
    **North to south** (Jason, same day: the lists' order was hard to follow): the forest's
    routes are listed north to south (`north_to_south` in review.py, so plan.json, the
    page's lists, the PDF's legend and About's table): the loops and the Main Trail by
    how far north each lies (College Rock, Beaver Brook, Adams, Middle, Rocky Woods, the
    Main Trail, Fairbanks); cross trails, extensions and spurs loop by loop in that order,
    north to south in each; connectors grouped by the two areas they join (the three Main
    Trail-Rocky Woods together, West, Center, East), the groups in their ends' order.
    **Against Wenakeening** (2026-12-21; trails from the plan's network, land from the
    parcels the trails cross, 30 m or more, counted whole): Upper Charles 61.1 km of trail
    on ~1,280 acres (680 town), ~4.8 km per 100 acres; Wenakeening 8.1 km on ~290 (89
    the Land Trust's, 24 town, the rest three private parcels with 2.7 km), ~2.8 (~4.0 on
    the Land Trust's and town land). Posts per km blazed: Wenakeening 3.2 (11 on ~3.5 km,
    one every ~310 m), the Blazed Loops Plan 2.2 (65 on 29.7 km, ~460 m). Per 100 acres:
    Wenakeening ~10, the Numbered Zones Plan 11, the Blazed Loops Plan 5. Jason: so
    (1) Upper Charles likely has too many trails; expect the spring trail audit to propose
    closing some (about half its trail km on private or NEMBA land, so those by talks with
    the owners; Strava use could rank town-land candidates for it); (2) the Blazed Loops
    Plan's post density is reasonable. **The Land Trust is trying to close unblazed trails
    at Wenakeening** (its contact, to Jason, 2026-12-21): those inside the Outer Loop and
    to the north, which Jason had left out of the plan. The grey trails on the plan's
    Wenakeening tab stay as they are (Jason: the connectors off the loop, not those being
    closed). So blazed trails only, NEMBA's land
    left out: Upper Charles 29.2 km on ~1,070 acres (640 town, 430 private), ~2.7 km per
    100 acres (3.0 on town land); Wenakeening 3.45 km on the Land Trust's 89 acres (99.1 by
    the CR map), ~3.5-3.9. The plan's blazed network is about right, a little sparser than
    Wenakeening's; what's extra is the unblazed: 47.5 km of trail without NEMBA's, ~18 km
    of it unblazed, ~9 km of that on town land (the audit's to propose), the rest private.
    **Grand Junction, and posts between junctions** (Jason, 2026-12-15; labels as they
    were before): the forest's junctions within 40 m of each other on the blazed trails
    (was 20; `one_post_m` in forest.py, Miller Hill, Highland and Wenakeening stay at 20)
    have one post, so Grand Junction (F5, F6 and F7, 34 m and 27 m apart on the Fairbanks
    Loop; on maps by that name, not on its sign: Jason) is one post at F6, numbered post
    4's junction, and the loop's junctions with the West Cross Trail and 7-11 (R4 and R5,
    36 m) are one. 69 posts to 66. Where a post's junctions lie along one loop (or the
    Main Trail), it stands in the middle (at the middle junction; between two, halfway
    along the trail: `along_one_loop` in signplan.py), read facing across it, and a
    trail leaving at a junction to one side has a **bent arrow**: that way to the
    junction, then up or down there (`left>ahead` and so on, drawn as an L; straight on
    that way, a plain one). R7 (two junctions 16 m apart) too: its two diagonals gone.
    By the trail lines: at Grand Junction the Main Trail goes straight on → and the loop
    bends (→ then ↑); at R7 the Middle connector goes straight on and the loop bends.
    Other merges (to 100 m: 18 posts fewer) weren't wanted (Jason: most of them, no).
    C8 (two junctions 12 m apart on a connector) stays at its junction.
    **Dunster and Adams Parking** (Jason, same day): where the Dunster Road and Adams Street
    Parking blades point the same way, one blade, "Dunster and Adams Parking" (`together`
    in signplan.py, from forest.py): B6, C7, F5 (Grand Junction) and R1. The plan page's
    ways out count it for both. The only other pair pointing alike, College Rock Park
    Parking and the rail trail at A10, stays two.
    **T's read from a corner, the stem up** (Jason, same day: "up arrows make more sense to
    people"): at a junction with three ways (blazed trails, and the first step to a way
    out with a blade there), the post faces so one way is left, one right and the third
    up, the post in a corner of the T (`t_face` in signplan.py: every facing by 5 degrees,
    each arrow within 70 degrees of its way; the stem up rather than down, `STEM_DOWN`;
    one trail's two ways left and right where they could be, `ACROSS_OTHER`; the closest
    fit). Not at a way in (read as you walk in) or a numbered post (its facing as it
    stands), nor a post standing for two junctions. All the T's now: 52 in the forest, 17
    in Miller Hill (M19, the Ridge Road way in, not), 4 in Highland, 10 in Wenakeening.
    **A Y whose base and one arm are one trail is a T** (Jason, same day): that trail left
    and right, the other arm up, however near its arm (up to 90 degrees off it; the
    ways' arrows each its own, as on the signs): C2, the College Rock Loop ← →, its spur
    to the lot ↑. Where a loop turns at the junction instead (its two ways 32-127 degrees
    apart, the other trail going on straight from one of them: A2, A9, B6, F6, R1 and ten
    more), the trail going on is across, the loop's two ways up and one side.
    **Always an up** (Jason, same day): a post whose arrows have a down and none up faces
    the other way (every arrow its opposite; `turned` in signplan.py): C8, the connector
    ↑, the cross trail up then right (its hand-set L turned with it). **Posts standing
    already aren't turned**, by this or the T's: the numbered posts (F2 keeps its downs)
    and all of Wenakeening's (Jason: preexisting, don't move any; `turn=False` in hm.py),
    back to their facing before the T's, their cross trails ↓ from the Outer Loop. Then
    (Jason, same day: "all of the cross trail photos have up arrows") **faced as the photos
    show** (`W_FACE_TOWARD` in hm.py, the junction straight ahead reading each): every
    cross trail's post faces up its cross trail, its blade ↑, so the Outer Loop we'd add
    is ← →; W1 the rail trail ↑, W10 Summer Street Parking ↑, W8's front face the Outer
    Loop ↑ → and the rail trail ↑. Arrows the trail lines don't give, from the photos
    (`W_PHOTO_ARROWS`): W5 (Highland Street Parking →, beside the Outer Loop's ← →), W7,
    and W3's rail trail ↑ (up the Middle Cross Trail). **The signs permanent, face by
    face** (Jason, same day: leave and acknowledge them): each post's blades as the photos
    show (`W_SIGNS` in hm.py: text, kind, arrows, face), W3 and W5 with two faces at right
    angles (W3: the rail trail's blade; W5: Highland Street Parking →), W8 two back to
    back (front: Outer Loop ↑ →, To Upper Charles Rail Trail ↑; back: Outer Loop ←, To
    Idyllbrook Recreation Area ↑), nothing to add at W8; the Highland Street and Summer
    Street blades without a disc, as they are (only the new posts' in the spurs' red).
    The plan's page draws a post with more than one face face by face, with a top view of
    the post; what we'd add on the front. The "all on one face" suggestion is dropped for
    Wenakeening.
    **Miller Hill's signs** (Jason, same day): its lot is **Pinecrest Parking** (was
    "Burnap Road Parking"; the lot behind Pinecrest Golf Course); blades to it at five
    posts, set by hand (`M_LOT_AT`, by data number; Jason, same day: M2, M4, M7, M11 and
    M16 as numbered then; was 13, every post, then 7 by the forest's rule); one blade for each other way in, by its street
    (Highland Street, Gorwin Drive, Ridge Road, Pinecrest Road), at the post where its
    path leaves the blazed trails, or at the way in itself where that's a post; Pinecrest
    Road's at the Yellow Trail's junction with the Yellow Dot, where you'd turn for it,
    not at its end, on one blade with the trail, "Yellow Trail to Pinecrest Rd"
    (`M_TRAIL_TO`); the yellow-striped trail is the **Yellow Trail** (Jason, same day: not
    "Yellow Stripe Trail", as the Orange Trail beside the Orange Triangle Trail); none for Beatrice Lane, its path unblazed (Jason: downplayed as a
    way out) (`M_WAYS_IN` and `miller_hill` in hm.py); and a number on every post,
    **M1-M20**, M1 at the lot,
    then by the trails from it (no loop to go round; the plan's own, though M1 is the
    map's too). A way in's own blade points to its street where the data says where that
    is (`drive_to`), along the trail going that way if one does (Ridge Road with the Blue
    Trail's last stretch; Wenakeening's W10, Summer Street Parking, now ← along its path
    to the lot, was ↓), else behind you.
    **Triangle blazes told apart** (Jason, same day: the Blue and Blue Triangle Trails
    looked alike): on the plan's map a triangle-blazed trail is long square dashes on
    white (was short round ones, which ran together), its swatch alike; on its blades,
    its arrows in a triangle, not a disc (`shape` on the blade, signplan.py).
    **A post only where blazed trails meet** (Jason, same day: what are M6 and M8 for?):
    where they come together, part or end, not along a stretch two share (the White and
    Blue Triangle Trails between M5 and M9 had two: a bend, and an unblazed trail's
    junction); 18 posts to 16. The forest, Highland and Wenakeening came out the same.
    And a post where one blazed trail forks (Jason, same day: the Orange Trail, its spur
    from the lot becoming its loop, M2, with the Pinecrest Parking blade M1 had), which
    added three more: the White, Blue Triangle and Blue Trails' forks (M9, M10, M14); 20.
    **Cross trails and extensions, and their names** (Jason, 2026-12-14): a loop's other
    trails are **cross trails** where they're a shortcut, shorter than the other way
    between their ends on the blazed trails, and **extensions** where they're a longer way
    round (the test, not inside or outside the loop: Burial By-pass is all inside the
    Adams Loop, 1475 m where the loop's way is 79 m; "extension" till a better word comes:
    jug handle, bonus and side loop were the others; spur is taken). By the test: 10 cross
    trails, 4 extensions (Adams' Burial By-pass and Town Forest Trail, Beaver Brook's
    Krusher, only just: 783 m to 749, and Fairbanks' Knee Jerk; Jason, 2026-12-16: Krusher
    reads as a cross trail, so an extension is now a detour **at least twice** the other way
    round, `EXTENSION_AT`; Burial By-pass 19 times, Knee Jerk 3, the closest cross trail
    Krusher, 1.05); Three Sisters West, outside
    the Rocky Woods Loop, is a shortcut. Named by direction, as Wenakeening's Upper, Middle
    and Lower (but those rarely fit here), the loop's name left off everywhere (blades, map,
    lists) but where a loop has just one of a kind (the College Rock Cross Trail; the
    Fairbanks Extension: a bare "Cross
    Trail" reads oddly); trail names kept off but where no direction reads well (Holliston
    Highway, across the Adams Loop's middle, the only one). No "Middle" (the Middle Loop).
    Now: College Rock Cross Trail; Adams: Holliston Highway, East and Southeast Cross Trail,
    Adams Extension; Beaver Brook: North, Center and South Cross Trail; Fairbanks: West, Center,
    East and South Cross Trail, Fairbanks Extension; Rocky Woods: East and West Cross
    Trail. `CUT_NAMES` in forest.py, by the data numbers of each trail's ends (a new one
    warns). The map, the lists and the owner report add the loop's name where it's left
    off ("Adams East Cross Trail", `full`), so the three East Cross Trails stay apart; the
    blades say the short one. **Connector** stays (Jason: still likes it, though some run
    on through cross trails; the two diamonds say which one you're on), named by its two
    ends' areas, in alphabetical order with a dash, "Beaver Brook–College Rock Connector"
    (Jason, 2026-12-14: was "College Rock Loop to Beaver Brook Loop"; "to" read as a
    direction, and the diamonds give that); its blades are a named trail's (Jason, 2026-12-14: were "To
    Beaver Brook Loop"), but short: just its two areas, "Beaver Brook–College Rock", no
    West/Center/East and no "Connector" (the diamonds say that; "To Beaver Brook" both
    ways). **Now where it leads again** (Jason, 2026-12-25): "To College Rock Loop", "To the
    Main Trail", as the Land Trust's "To Upper Charles Rail Trail" (`signplan.py`), since
    "Beaver Brook–College Rock" and its diamonds didn't fit a 3 x 16 in blade on one line
    (106% of it, in the Land Trust's lettering; Main Trail–Rocky Woods and Fairbanks–Rocky
    Woods 93-95%), and every connector blade is at one of its ends, pointing one way (the
    two areas only where a blade's arrows lead to both ends: none now); the longest now "To
    Beaver Brook Loop", 85%. The map and panels keep the connector's full name. And its two
    diamonds at each arrow, so they swap from one arrow to the other:
    the arrow inside the diamond of the area it goes to, as a loop's in its disc, outermost,
    the other area's plain beside it, on the text's side (Jason, 2026-12-16; the arrow was
    beside the two); where a connector goes through a post (B11, the only one now), one
    diamond at each arrow, that way's color.
    **The plan's page** (Jason, 2026-12-14): a trail clicked on the map opens its panel, as
    a post's (kind, blazes, length, what its blades say, its posts in order); each sign is
    drawn on the top of its 4x4 post, brown, to scale (the 3.5 in plates as wide as the
    post; the blades 3 x 16 in, 39 x 210 px, an inch apart, the top one an inch below the
    post's top, as the Land Trust's, measured (Jason, 2026-12-25, at the map's W4, W5 and W8;
    were 3 x 17 by his hand at W1, before that 2.1 x 19 in), the numbered post's yellow number above the
    blades where one stands, else the blades near the top; the logo plates show the logos
    (`tshirt_art/logos/`, white marks, so on dark green plates). About's samples alike.
    Where two areas have more than one, told apart by direction, by how far east each lies
    (Jason, 2026-12-14): the Beaver Brook–College Rock West (Challenger), Center (Log Run)
    and East (Dennis Playground) Connector; the Main Trail–Rocky Woods West (Middle Sister
    to Three Sisters West) and East (7-11) Connector.
    **Colors** (Jason, 2026-12-16; nothing is on the ground, so the best, not the fewest
    changes): DCR's five, as in the Fells and the Blue Hills (red, orange, yellow, green,
    blue), and purple (no pink, too near red; no black, hard to see on the trees). Ranked by how
    alike each two **linked** lines' colors look (a connector or a stretch of trail between
    them), for normal vision and red-green and blue-yellow color blindness (CIEDE2000 on
    Machado 2009's simulation; orange-green is the worst pair, then red-green), not by how
    near they come. The Middle and Adams Loops each their own color; a shared color only
    between one northern line (the Main Trail, Fairbanks, Rocky Woods) and one southern
    (Beaver Brook, College Rock). With DCR's five only, the best was Fairbanks and Beaver
    Brook blue, the Main Trail and College Rock orange, Rocky Woods red, Middle yellow, Adams
    green (score 2.20; its most alike link the Main Trail and Rocky Woods, orange and red);
    swapping either blue-orange pair, 4.60 (orange beside Adams' green). With purple (Jason,
    same day), 0.93: Fairbanks and Beaver Brook **yellow** (1.1 km apart), Rocky Woods and
    College Rock **purple** (1.3 km), the Main Trail **green**, the Middle Loop **red**,
    Adams **blue**; no loop orange (too like red, yellow and green). The most alike link:
    the Main Trail and Fairbanks, green and yellow; all others 25 or more. Purple and blue
    look nearly the same with red-green color blindness (deutan 3); Adams' blue links to
    neither purple loop. The cross trails choose again from white, the five and purple, orange
    among them (Jason, same day): no color twice in a loop, none the color of a line it
    meets, the fewest the color of a line within 400 m, then the least alike to what each
    meets, scored as the loops' (`alike.py`;
    `LOOPS`, `MAIN_COLOR`, `CUT_COLORS`, `cut_colors` in forest.py).
    **Back burner** (Jason, 2026-12-16): cross trails their own shape, so a dot means only a
    spur: an equal-armed plus (Monadnock's White Cross Trail is blazed with white crosses;
    not an X, which reads as closed; a red one may read as first aid), or triangles, as
    Miller Hill's. For now the blazes stay as they are.
    Miller
    Hill's plan is about where its posts go with its blazing as it is (Jason; "Blue Triangle
    Trail" reads fine on a blade); Highland's needs mapping first. Open: names (placeholders
    by place); and the
    landowners', DCR's, The Trustees' and NEMBA's say. The numbered plan (and the zones) stay
    as they are until this is decided.
17. **About, reorganized as a tight comparison** (feedback to Jason, 2026-12-12; to iterate
    on later): more of the two plans side by side in a table, left and right, condensed, so
    you see a nice tight table; the longer explanations behind it, in a popout or a link.
    Not started.

## How the field work goes

We walk the trails with the map and file reports from it (a blaze, by color; maintenance,
like a tree down; a bridge, marked at each end; or a note), then send them in a batch by
email, to Jason Breslau by name. Back where you started, the map offers to send them, then shows
a walk summary picture to save or share. `read_reports.py` lists a pasted email's
reports against what the map has; we apply them to the data (blazes run sign to sign), rebuild, and push
the day's changes together.

## Decisions worth knowing

- **Breadcrumbs are the walk, not the drive (2026-11-26):** a loop planned at home and
  driven to counted the drive (1.9 miles) and kept the planned line on the map, so Jason
  cleared his breadcrumbs. Now breadcrumbs are only kept within 150 m of a trail and never
  at driving speed (over 9 m/s, about 20 mph), measured to the trails, not the map's
  rectangle (which, with H, M and W, takes in most of Holliston, so "you drove away"
  never fired either); and a route planned from an entrance follows you once you're
  there on foot (`goLiveAtStart`), with a banner saying so.
- **OSM first for lines (2026-10-23):** OpenStreetMap's lines sit on the map tiles and
  are mostly traced from imagery; ours were GPS tracks. 146 of the trails use OSM's
  geometry (`uc_osm_geometry.py`, a one-time conversion). Still ours: Dirty Little
  Secret, The Maine Line, the quarry access road, Armageddon, 495 Run B.
- **Names are ours.** OSM has Gintro, Giggity and The Gigg wrong. Ours: Gintro runs into
  R9; "The Gigg" (`tf_56`); "Giggity" (`tf_125`).
- **Signs snap to trails within 10 m** (`trailmap.SIGN_SNAP_M`).
- **The zones** were drawn by feel by the trail regulars, and a connectivity analysis
  (2026-10-13) backed them: 66-86% of each zone's sign-to-sign links stay inside it, and
  zones and the best clustering agree on 86% of sign pairs. The fuzzy edges (B toward C
  and A, N32-N34 toward R, R8/R13/F16/F17 toward N) were checked on the ground and kept.
- **Zone letters stand for their places (2026-11-24):** A Adams Town Forest, B Beaver Brook
  Woods, C College Rock Park, F Fairbanks, and now R Rocky Woods (was D) and N NEMBA Land
  (was E); the numbers didn't change, and these notes, `sign_logos.csv` and
  `tshirt_signs.md` were relabeled with them (an older note's E14 is today's N14). New
  areas take their own letter (item 11). Leave D and E unused for a while, so an old D or
  E label can't be mistaken for a new place. Avoid letters that read as digits (I, O, S,
  Z, G).
- **Blue Hills** is built from DCR's own trail data (2026-10-30), replacing a version
  traced from the park's PDF map. `bluehills_osm_fixes.md` lists where OSM is wrong there.
- **One site, many maps (2026-11-16):** each map stays its own page and its own
  home-screen app (people install the one they use; the QR codes go to `map.html`), joined
  by `areas.json`, the Overview and switching on arrival (CLAUDE.md). An app opened over a
  mile (`AREA_NEAR_M`) from every area starts on the Overview; one opened near another
  area goes to that one's map. Switching on arrival needs a fix within 50 m.
- **Switching by zoom (2026-11-23):** zoomed far out on a map (11), the Overview; zoomed in
  on the Overview (14, trails readable) with the middle of the view in an area, its map.
  The view carries over, so it reads as zooming on. The gap between 11 and 14 keeps it
  from flipping back and forth; no switch while you're following a route; a page's own
  fitting (a map's to a route, a zone or your walk; the Overview's to you or a group of
  maps) doesn't count. A map handed a view keeps it
  (no jump to you on the first fix, no launch redirect).
- **The Middlesex Fells (2026-11-16)** is built from OpenStreetMap, like Saratoga: OSM's
  lines are on the tiles, and its route relations give the marked trails' colors on exactly
  their ways (Skyline and Rock Circuit white, Reservoir and the Rock Circuit Connector
  orange, Cross Fells blue, the Mountain Bike Loop green, Virginia Wood and Crystal Spring
  red, the Historic Trail yellow, Long Pond Nature Trail yellow by DCR's legend). The
  intersections are the Fells' own numbers (grid square and number, C5-17, on posts and on
  DCR's map), from OSM's junction points (259 of them). Only the trails on DCR's map: OSM
  also has the user-created paths DCR is closing, so a path is kept only where it follows
  DCR's statewide trail lines (GPS 2011-2012, all marked legal; no colors or numbers), or
  is a marked trail; and none mostly on water-supply land with no public access
  (MassGIS: Winchester's around its reservoirs, purple on DCR's map, "Restricted; No
  Public Access; Fines Apply", and MWRA's at the Fells Reservoir). DCR's points layer adds
  parking OSM lacks, and has the Fells' bridges and boardwalks for later. Zones: the West
  and East Fells, either side of I-93, as DCR divides it (kept 2026-11-16: the numbers'
  letters are the map grid's columns, strips across the park, not areas). DCR's legend has
  four marked trails OSM lacks or has only a piece of: Wright's Tower, Mustang Loop,
  Cascade, Healthy Heart.
- **Our trails match Trailforks' (2026-11-16).** Compared with Trailforks' lines (from a
  NEMBA chapter contact's app, synced 2026-10-27): 97% of theirs is within 10 m of ours,
  and none of their trails has 100 m we lack, Zone N included (cleaned up earlier). The
  differences are ours on purpose: we leave out the short feature and jump lines on top of
  Rocky Woods Range (207, B-Line and their neighbors, around N6, N8 and N10), and
  keep Rib Breaker south of N14, Lost Trail by F25, the quarry access road and the rail
  trail, which Trailforks doesn't have. No GPX import needed. **Again 2026-11-23,** finer
  (40 m with nothing within 20 m; a local review map, `trailforks_review.html`): added from
  OSM the west side of Whaleback Rock (now the Charles River Trail), Link 7 (R21 to R20,
  north of Three Sisters West) and an unnamed side line off the NEMBA Loop by N10. Left out:
  Trailforks' Connector, a dead end off the White Trail over Beaver Brook toward private
  land, and the archived Down and Up and Rubberstamp. Ours only: Found, Firewall and To
  Firewall by F25, which Trailforks doesn't have.
- **QR codes only at the entrances (2026-11-16),** on the kiosks, not on the trail signs:
  it's an idea some people like, but it makes the signs busy, and people can be wary of QR
  codes everywhere.
  A case in point (2026-12-24): the Miller Hill kiosk map's QR code (2024) is dead. It's a
  dynamic short link (qrco.de, a QR code service), "currently paused" by the service (the
  owner's account lapsed, likely); the Wayback Machine never saved it, and the town's site
  has no Miller Hill map. Only its owner can turn it back on. Ours go straight to our own
  pages (`map.html`), no service between that can lapse.
- **Marks (2026-11-17):** "Mark this spot (just for you)" in the Report sheet drops a flag
  where you stand (to come back for something: a poop bag). Not a report: kept on the
  phone for a day, never sent. Route here goes to the flag itself (a trip ending at a
  point, like a round trip's start). Coming back within about 100 ft, a banner stays up
  with Got it (removes it) and Later until you're 150 ft away; it starts watching only
  once you've walked off. Back where you started lists any still left. Your spot only:
  no marking a spot you tap. **Keeping** one (a bone, a rock formation, to find again):
  a "Keep it" box when you name it, or Keep in the list back where you started (with Go
  back for it and Clear). A kept mark never expires; its banner says just OK (it stays),
  and the back-at-start list leaves it out.
- **Root Canal** is too steep: routes avoid it unless you add it yourself (`route_cost`).
- **Impassable trails (2026-11-22):** a trail marked `closed` (the Charles River Trail by
  R14, flooded at its bridge) is drawn in rose dashes from close in (an ordinary trail from
  farther out), its panel says why, and routes never use it (it can't be added to one, or
  to a loop). Take the mark off once it's passable again. Only the Charles River Trail's
  south part (`tf_29`, J13 to J14) is marked; its north part (`tf_29_n`, J13 to B3) is open.
- **Whaleback Rock is a jughandle (2026-11-23):** just the loop on the east side of the
  rock, off the Charles River Trail. The trail up the west side (from OSM, new) and on north
  to B3 is the Charles River Trail (`tf_29_n`).
- **Following a route (2026-11-22):** the part you've walked isn't drawn (it was grey, over
  the breadcrumbs and hiding them); the breadcrumbs show where you've been. Reverse (and
  Reverse loop) only show until you've set off: partway round, Reverse read as "go back
  the way you came".
- **Thinning the clusters, third round (2026-11-24):** of the signs 250 ft or less apart
  by trail (20 pairs in 14 clusters, none in the new zones; N1/R9 and R3/R4 kept as
  before): out A8 and C19 (labels then; now `J289`, `J290`). 31 labels moved in A, B and
  C; the open items and bridges_todo carry the new ones. 182 signs.
- **Thinning the clusters, second round (2026-11-23):** of the signs 200 ft or less
  apart: out C4, C12, C18, R14, R19 (labels then; now `J129`-`J133`), and a sign added in
  zone N where NEMBA Loop crosses itself, just south of the R14 that went (it was `J54`;
  on Town of Milford land, so it may need the town's OK). 140 signs.
- **Thinning the clusters (2026-11-23):** of the signs 150 ft or less apart by trail, one
  or two went from each cluster but R3/R4 (kept): A11 (the temporary sign posted as A12
  comes down), B8, B11, C13, C20, R11, R21, F24, F28, by their labels then; now junctions
  `J120`-`J128`. 144 signs. Every zone but E renumbered (by distance along the trails, so
  C and D shuffled); the notes were carried along, except the dated CR lists and zones
  analysis.
- **Fewer signs in zone N (2026-11-23):** 29 down to 17. NEMBA's land has its own trail
  signs, so ours there only need to make it read as part of the whole: hubs, the ways in
  (N2, the old N3, is one), and the R9/N1 pair kept on purpose, as the line between the
  areas. Out: the signs on the power line land and the private parcels by Cedar Street,
  where permission isn't likely, and the NEMBA ones in the tight strings. Each is an
  unsigned junction now (`J108`-`J119`), so routes still use it. Zone N renumbered: N1
  stays; old N3 is N2, N4 N3, N7 N4, N10 N5, N11 N6, N9 N7, N12 N8, N16 N9, N17 N10,
  N20 N11, N15 N12, N21 N13, N22 N14, N19 N15, N25 N16, N28 N17.
- **One fewer sign at the Fairbanks Trail cluster (2026-11-21):** three signs stood within
  about 100 ft, 31 m apart; the middle one (data 66, then F9) is now an unsigned junction
  (`J106`), so routing still joins its trails there. The zone F labels past it moved down
  one (then: F10 became F9, through F31 to F30); the notes were carried along, except the
  CR section's dated lists.

## The land and its conservation restrictions

A CR doesn't change who owns the land; its holders enforce it. Signs on CR land carry the
holders' logos (`sign_logos.csv`, `crs.py`). The sign lists below are labels from
2026-10-13; labels move with each build, and `sign_logos.csv` always has today's.


- **Adams Street Town Forest Additions, Holliston CR #28.** Recorded 2013-09-25, Middlesex
  South Bk 62685 Pg 340. Owned by the Town of Holliston; The Trustees are the sole holder.
  11 parcels, 85.6 acres, west of Adams St (Map 4 Block 2 Lots 44, 47, 49, 64-69, 74, 75),
  bought from NSTAR in 2007-2013. It covers only the additions, not the original Town
  Forest. Trail building and marking, and trail-access signs, need no permission; new wood
  roads, kiosks, benches and interpretive signs need The Trustees' written permission
  (60 days' notice by certified mail; silence is approval). Stone walls and granite posts
  are protected. Signs on it: A1 A2 A3 A5 A15 A16 B19 C25 (labels as of 2026-10-13).
- **David Reed Fairbanks conservation area,** about 210 acres south of the Town Forest,
  bought by the town in 2002. Its CR (Bk 40805 Pg 64, state ID 136_CR_20) is held jointly
  by The Trustees and DCR and covers the whole parcel (Map 1-2-35). Signs: R1-R4 and
  F1-F19 for certain; A23 A24 N11 R5 R6 R8 depend on which boundary is right (the state's
  open-space polygon and the assessors' parcel disagree; the CR's recorded plan decides).
- **NEMBA's land ("Vietnam"),** 47 acres next to Fairbanks, owned outright by NEMBA.
- **Wenakeening Woods,** 100+ acres, owned by the Upper Charles Conservation Land Trust;
  The Trustees' CR on 99.1 acres of it in Holliston (their contact, 2026-12-16, with their
  CR map, CR 123: the main block, the strip east of the warehouse, the strip along the
  southwest edge; the green shading on OSM's base map). Its outline in cr_parcels.geojson
  from the state's open-space records (five polygons, 98.5 acres; the Land Trust's 5.3
  acres by Highland Street have no CR). Signs on it: W1, W3-W9 in the Numbered Zones Plan
  (W1-W10 in the Blazed Loops Plan), with The Trustees' logo plate (Jason, same day: as on
  the Adams and Fairbanks posts, though the signs are the Land Trust's own; the plates are
  added, nothing turned or moved); to check on the ground, W8, 9 m inside the line, and
  W10, 7 m outside. Their map's CR 124, by the rail trail, is a separate Trustees CR (the
  state's "Chicken Brook Triangle CR", 3.4 acres, private land): no trail on it.
  **Waldenwoods** (Milford, private, Trustees CR): none of our signs.
- Sources: MassGIS open space (CR holders in `OLI_n_ORG`) and tax parcels (`MAP_PAR_ID`).

## Signs and permissions

- **DCR** (its CR contact, 2026-10-23): recreational signs on the CR need no review at
  400 sq in or smaller. The DCR logo goes only on signs on the Fairbanks CR, and then DCR
  approves the final design. DCR's sign shop doesn't make CR signs; the sign maker DCR
  uses is Voss Signs. DCR's Medfield signs are fine as a model. No DCR logo on shirts.
- **Sign quotes:** Voss Signs (DCR's sign maker) and Alpine Signs (added 2026-11-18).
- **Sign size: 9 x 9 in (2026-11-24),** as DCR's Medfield sign (D3 there, measured from a
  photo with a hand for scale, and the hand against a ruler: 8.5 to 9 in square, so a
  standard 9 in blank; 81 sq in, well under the 400). What the photo shows: aluminum with
  rounded corners, two bolts (top and bottom, centered) on a wooden post, white
  reflective (prismatic) lettering on brown; the number about 4.25 in tall, the two lines
  of text about 0.75 in. `tshirt_art.py` draws the signs this size, square.
- **The Trustees** like the shirt idea but asked for their logo off the shirts.
- **NEMBA:** check before using its land's sign and its logo on the N1 shirt.
- **The towns:** check before using their seals on shirts, and on the map (item 1).

## T-shirts

One shirt per town (2026-11-18; it was one per zone), in the color of one of its zones,
each with one full-size sign, to raise money for the signs: **A7** (Holliston, red),
**C2** (Hopkinton, green), **N1** (Milford, NEMBA's land, purple). The reasoning, the
permissions and what's left before printing are in `tshirt_signs.md`; the art is
`tshirt_art.py`, previewed at `shirts/` (never linked).
