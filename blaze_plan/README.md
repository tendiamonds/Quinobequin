# The Blazed Loops Plan: blazes and signs

An option for discussion (December 2026; the other is the Numbered Zones Plan, `../plans.py`):
the Upper Charles Forest blazed from a blank slate as loops, cross trails and connectors,
with signs like Wenakeening Woods' new ones (a blade per blazed trail, its color and
arrows, and blades to parking and the rail trail where the way there leaves each loop;
unlike Wenakeening's, every blazed trail at every post, the one you're on too, and all of
a post's blades on one face: Jason, 2026-12-14);
and sign plans for Miller Hill and Highland from their blazes and names as they are, and
Wenakeening's posts as they stand with what we'd add (`hm.py`).
NOTES.md item 16 has the decisions and what's open.

- `index.html`: the map of it (published, linked from the About page): https://tendiamonds.github.io/Quinobequin/blaze_plan/
- `owners.html`: its owner report, laid out like the Numbered Zones Plan's (`owners.py`,
  after `review.py`): the CRs, then public and private owners, with their posts (linked to
  the map, `?post=A7`), the blazing on their land, and the same owner in the other report.
- `land.py`: whose land a post or a point on a trail is on (owner, town, CR); `review.py`
  puts each post's in `plan.json`, for its panel, both owner reports and About.
- `plan.json`: the same plan as data: routes (name, kind, color, lines), posts (number, blades).
  `pdf_map.py` draws it as an 11 x 17 too (`upper_charles_map_plan_11x17.pdf`, by the build).

## The vocabulary

- **Loops**: a main loop in each part of the forest, each its own color.
- **Cross trails** and **extensions**: more trails within a loop's area. An extension is a
  detour, at least twice as long as the other way between its ends on the blazed trails,
  inside the loop or out (Jason, 2026-12-14: Burial By-pass, inside the Adams Loop, is one;
  2026-12-16: twice, so Beaver Brook's Krusher, 782 m to 748, is a cross trail); the
  others are cross trails. Named by direction, the loop's name left off
  (the East Cross Trail, the Southeast Cross Trail; `CUT_NAMES` in `forest.py`, by the data
  numbers of their ends) but where a loop has just one of a kind (the College Rock Cross
  Trail), and a trail's own name only where no direction reads well (Holliston Highway).
  On the map and in the lists, with the loop's name ("Adams East Cross Trail"). White
  where a loop has one; where it has more, each its own color, none the color of a line it
  meets, as few as can be the color of a loop, cross trail or connector within 400 m.
- **Connectors**: join the areas the loops cover to one another, not necessarily at the
  loops themselves. Two diamonds, one above the other, in its ends' areas' colors (their
  loops'): on top the area you're headed to, below the one you're coming from, so from
  the other way they're the other way up (Jason, 2026-12-12; was one diamond, the color
  of the area ahead). Named by its ends, in alphabetical order with a dash (no direction
  in the name: the diamonds give it), "Beaver Brook–College Rock Connector"; where two areas have more
  than one, West, Center, East by how far east each lies ("Beaver Brook–College Rock
  East Connector"). Its blades are a named trail's, but short, just its two areas
  ("Beaver Brook–College Rock"), and its two diamonds at each arrow, the color of the area that way first (Jason, 2026-12-14; were "To Beaver
  Brook Loop").
- **Spurs**: from a way in (parking, the rail trail) to its loop: the loop's color both
  ways, as dots. Cross trails would be dots too, but never their loop's color, so a dot in
  the loop's own color is a spur.
- Shapes could tell the kinds apart on the trees: loops rectangles, cross trails,
  extensions and spurs dots, connectors diamonds.
- **Signposts** where blazed trails meet and at each way in, numbered by loop: its letter
  (D for the Middle Loop: A B C D while it has no better name), from its way in (the next
  number where its way in meets the loop), clockwise round it (`COUNTERCLOCKWISE`: the
  other way), then the posts on its cross trails and on connectors nearer it than any
  other loop (`number_posts` in `forest.py`). The town, and the number under it, are on a small plate
  (about 3.5 in square) under the blades, with a plate the same size for its logos under
  it. Where a numbered post stands already (five do, each at a plan post), its signs
  could go on it: arrows as you face it (its side, `post_dir`, or `FACING_BY_HAND`).
  `ARROWS_BY_HAND` sets one by hand. Arrows are up, down, left or right, each trail out
  of a post its own; a diagonal only where four can't do it (`assign_arrows`; none now).
  In the forest, junctions within 40 m on the blazed trails share a post (Grand Junction);
  where they lie along one loop it stands in the middle, read across the loop, and a
  trail leaving at a junction to one side has a bent arrow, an L (`along_one_loop`).
  A post only where blazed trails meet, part, end or fork; at a T, read from a corner,
  one way left, one right, its stem up (`t_face`). Dunster Road and Adams Street
  Parking share a blade where they point alike (`together`). Miller Hill's posts are
  numbered M1 on from its lot, its blades to the lot and its streets set in `hm.py`.

## Making it again

The inputs are local and never published: a Strava export (GPS tracks of how the trails
are used) and what's made from it, kept in `strava_review/blaze/` (gitignored). In order:

    python tracks.py EXPORT.zip ../trails_selected.geojson tracks.pkl   # the tracks near our trails
    python heat.py .. tracks.pkl heat.pkl                    # the trails junction to junction; use of each
    python design.py heat.pkl design.json preview.png        # loops, cross trails, connectors
    python forest.py heat.pkl design.json forest.json        # names, colors, the forest's sign plan
    python hm.py heat.pkl hm.json                            # Miller Hill, Highland and Wenakeening's sign plans
    python review.py heat.pkl forest.json hm.json design.json ../strava_review/blaze_plan.html
    python review.py heat.pkl forest.json hm.json design.json index.html --public plan.json
    python owners.py                                         # owners.html, from plan.json
    python boundary.py .. OUT.json                           # what-if: blazes on public land only

(numpy and scipy; `-X utf8` on Windows.) The design's rules are at the top of `design.py`
(the areas, the Main Trail, the trails to blaze: `REQUIRED`) and `forest.py` (names,
colors; how alike two colors look, for normal vision and color blindness, in `alike.py`).
The edges are numbered by `heat.py` from the trail data, so a change to the trails means
running it all again from `heat.py`.

Without `--public`, `review.py` makes the local review page, which also draws each trail
as wide as it's used and says what share of the use the blazed trails carry: that's
Strava data, and stays local.
