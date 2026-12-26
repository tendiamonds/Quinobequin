"""
Build the Upper Charles Forest website (4 pages):
  index.html  — landing page
  map.html    — interactive Leaflet map
  zones.html  — zone-by-zone intersection report
  owners.html — owner-grouped intersection report

All pages cross-link: intersection labels link to the map,
owner names link to the owner page, zone badges link to the zone page.
"""

import datetime
import heapq
import json
import math
import os
import re
import statistics
from collections import OrderedDict, defaultdict

from reports import build_reports_page
from crs import CRS, holders_text, sign_checks, sign_crs
import plans
from trailmap import build_map_page, build_trail_int_map, curve_trails, dist_m, maps_menu_html

PROJ = os.path.dirname(os.path.abspath(__file__))
SITE = "https://tendiamonds.github.io/Quinobequin/"   # where the site is published
TOWNS = {136: "Holliston", 139: "Hopkinton", 177: "Medway", 185: "Milford"}

EXIT_POINTS = {
    "A": (-71.4845932, 42.1782725),
    "B": (-71.5056, 42.1796),
    "C": (-71.498, 42.196),
    "R": (-71.493, 42.171),
    "N": (-71.500, 42.171),
    "F": (-71.485, 42.170),
    # Holliston's other trails (2026-11-24, NOTES item 11), at their 1s
    "H": (-71.450144, 42.215056),
    "M": (-71.4549046, 42.2015405),
    "W": (-71.441916, 42.182352),
}
F_G_GROUP = {36, 178, 213, 214, 176, 4, 129, 1, 245, 135, 9, 175, 10, 248, 130}
# Each zone's 1, by data number: the entrance (or hub) everything else in the zone counts
# out from, so renumbering never moves it (Jason, 2026-10-23)
ZONE_ONES = {"A": 361, "B": 127, "C": 41, "R": 108, "N": 337, "F": 360,
             "H": 589, "M": 620, "W": 562}   # H the Highland Town Forest lot, M the Burnap Road lot, W the rail trail (Jason, 2026-11-25, 26)
# Signs numbered in an order of our own, by data number: they take the numbers they'd get
# anyway, in this order, so neighbors go together where distance from the 1 would split
# them. The build checks it keeps the routing rule (load_and_process: hand_order).
HAND_ORDER = {"M": [592, 593, 485]}   # Beatrice Lane, Pinecrest Road, then east of it (Jason, 2026-11-26)
# A zone's signs in another town, numbered after the rest, so each town's numbers are one
# block, as the zones were first numbered by hand (Jason, 2026-11-26): W's in Medway, R's
# in Milford, N's one in Holliston
TOWN_LAST = {"W": "Medway", "R": "Milford", "N": "Holliston"}

# The temporary signs up in zone A, numbered from an earlier plan: what each reads, by
# the data number of where it stands (some are at junctions the plan no longer signs), so
# the map can show it beside today's number. Drop this when the real signs go up.
POSTED_SIGNS = {173: "A1", 449: "A2", 172: "A2a", 121: "A3", 459: "A4", 206: "A5", 207: "A6", 208: "A7",
                453: "A8", 122: "A9", 123: "A10", 55: "A11", 54: "A12", 53: "A13", 204: "A14", 46: "A15",
                45: "A16", 19: "A17", 18: "A18", 149: "A19", 124: "A20", 125: "A21", 209: "A22", 146: "A23"}

PUBLIC_ORDER = [
    "Town of Holliston",
    "Town of Hopkinton",
    "Town of Milford",
]

ZONE_COLORS = {
    "A": "#e74c3c", "B": "#3498db", "C": "#2ecc71",
    "R": "#f39c12", "N": "#9b59b6", "F": "#1abc9c",
    "H": "#c49a0c", "M": "#e84393", "W": "#8d6e63",
}

ZONE_NAMES = {
    "A": "Adams Town Forest",
    "B": "Beaver Brook Woods",
    "C": "College Rock Park",
    "R": "Rocky Woods",
    "N": "NEMBA Land",
    "F": "Fairbanks",
    # Holliston's other trails (2026-11-24): proposed, not signed yet
    "H": "Highland Town Forest",
    "M": "Miller Hill",
    "W": "Wenakeening Woods",
}


def town_lines():
    """The town lines, for "Welcome to Milford!" (uc_towns.py downloads them), each with its
    seal from seals/ (white, made from the shirts' seals) where there is one"""
    path = os.path.join(PROJ, "uc_data", "towns.json")
    towns = json.load(open(path, encoding="utf-8")) if os.path.exists(path) else []
    for t in towns:
        seal = "seals/%s.png" % t["name"].lower()
        if os.path.exists(os.path.join(PROJ, seal)):
            t["seal"] = seal
    return towns


def region():
    """This site's settings for the shared map app (trailmap.py)"""
    return {
        "name": "Upper Charles Forest",
        "zones": {z: {"name": ZONE_NAMES[z], "color": ZONE_COLORS[z]} for z in ZONE_COLORS},
        "view": {"center": [42.178, -71.498], "zoom": 14},
        # All the zones; it opens on the Upper Charles Forest itself
        "bounds": [[42.156, -71.518], [42.218, -71.426]],
        "openBounds": [[42.156, -71.518], [42.201, -71.483]],
        "storagePrefix": "vtn",   # kept from when this was the Vietnam Trail Network map
        "dem": os.path.join(PROJ, "elevation_cache", "upper_charles.tif"),
        # The prototype signs up now use an abandoned numbering, so no "I'm at this sign"
        "report": {"email": "tendiamonds@gmail.com", "name": "Jason Breslau", "signReports": False},
        "checks": sign_checks(),
        "towns": town_lines(),
        # Hilltops beside the trails (from the lidar, 2026-11-04; trailmap finds each true
        # top and its height). Names are OpenStreetMap's, where it has one (Condo Rock's is its
        # trail's).
        # Information kiosks not at an intersection (the rest are an intersection's `kiosk`):
        # College Rock's, on the College Rock Lot Trail just west of the summit (Jason, 2026-12-23)
        "kiosks": [{"lon": -71.4999616, "lat": 42.1944895}],
        "summits": [
            {"name": "Rocky Woods Range", "lat": 42.16791, "lon": -71.50136},   # on Nemba Way: the forest's highest
            {"name": None, "lat": 42.17834, "lon": -71.48936},                  # by A17, just off Right Turn Clyde
            {"name": None, "lat": 42.18358, "lon": -71.50061},                  # on Battle Scar
            {"name": None, "lat": 42.17685, "lon": -71.48523},                  # on the Driveway Access Trail, by Adams Street
            {"name": "College Rock", "lat": 42.194540, "lon": -71.499507},      # College Rock Park (OSM's peak)
            {"name": None, "lat": 42.17328, "lon": -71.50423},                  # on the Charles River Loop, west of Condo Rock (2026-11-26)
            {"name": "Condo Rock", "lat": 42.17374, "lon": -71.50189},          # the top of its trail, by Middle Sister (2026-11-26)
        ],
        "zonesPage": True,
        "nav": nav_html("map"),
        # Blazed trails, from NEMBA's 2012 map (uc_blazes.py), corrected from the ground;
        # which stretches each marks is in trails_selected.geojson ("blazes", intersection to
        # intersection: see blazes_to_meters). Junction to junction since 2026-11-26: Miller
        # Hill's blazes turn off at junctions with no sign
        "blazeStops": "junctions",
        "blazes": {
            "red": {"name": "Red-blazed trail", "marks": "red blazes", "color": "#e53935", "style": "blazes"},
            "green": {"name": "Green-blazed trail", "marks": "green blazes", "color": "#43a047", "style": "blazes"},
            "orange": {"name": "Orange-blazed trail", "marks": "orange blazes", "color": "#fb8c00", "style": "blazes"},
            "blue": {"name": "Blue-blazed trail", "marks": "blue blazes", "color": "#1e88e5", "style": "blazes"},
            "yellow": {"name": "Yellow-blazed trail", "marks": "yellow blazes", "color": "#fdd835", "style": "blazes"},
            # Miller Hill's (2026-11-26, from the walk and its kiosk map): its long trail is
            # yellow dots, beside a yellow-striped one; and triangles, apart from the rectangles
            "yellow_dots": {"name": "Yellow Dot trail", "marks": "yellow dots", "color": "#fdd835", "style": "dots"},
            "white": {"name": "White-blazed trail", "marks": "white blazes", "color": "#ffffff", "style": "blazes"},
            "orange_triangles": {"name": "Orange Triangle trail", "marks": "orange triangles", "color": "#fb8c00", "style": "arrows"},
            "blue_triangles": {"name": "Blue Triangle trail", "marks": "blue triangles", "color": "#29b6f6", "style": "arrows"},
        },
        # Double or single track, also from the 2012 map (trails_selected.geojson "widths");
        # the map app calls double track easy going and single track moderate
        "widths": {"wide": "Double track", "narrow": "Single track"},
        "terrain": ["Easy", "Moderate", "Challenging", "Difficult"],
    }


def slugify(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


def proper_case(s):
    if not s:
        return s
    words = s.split()
    result = []
    small = {"of", "the", "and", "at", "in", "on", "for", "to", "a", "an"}
    suffix_upper = {"LLC", "LP", "LLP", "PC", "PA", "II", "III", "IV"}
    for i, w in enumerate(words):
        wu = w.upper()
        if wu in suffix_upper:
            result.append(wu)
        elif wu in ("INC.", "INC"):
            result.append("Inc.")
        elif wu in ("TRUSTEE", "TRUSTEES", "TTEE"):
            result.append("Trustee" if wu != "TRUSTEES" else "Trustees")
        elif w.lower() in small and i > 0:
            result.append(w.lower())
        else:
            result.append(w.capitalize())
    return " ".join(result)


def point_in_polygon(px, py, coords_ring):
    n = len(coords_ring)
    inside = False
    j = n - 1
    for i in range(n):
        xi, yi = coords_ring[i]
        xj, yj = coords_ring[j]
        if ((yi > py) != (yj > py)) and (px < (xj - xi) * (py - yi) / (yj - yi) + xi):
            inside = not inside
        j = i
    return inside


def parcel_at(lon, lat, parcels):
    """The parcel the point is in, or None (a road, or land we have no parcel for)"""
    for feat in parcels["features"]:
        geom = feat["geometry"]
        if geom["type"] == "Polygon":
            if point_in_polygon(lon, lat, geom["coordinates"][0]):
                return feat
        elif geom["type"] == "MultiPolygon":
            for poly in geom["coordinates"]:
                if point_in_polygon(lon, lat, poly[0]):
                    return feat
    return None


def into_land(lon, lat, trails, step_m=15, end_m=3):
    """For a sign at a trail's end: the point step_m along that trail, away from the end.
    An entrance's point is often in the road (between the parcels on either side), and
    the land it's the way into is the land its trail goes into. None if no trail ends
    here."""
    for trail in trails["features"]:
        g = trail["geometry"]
        for line in (g["coordinates"] if g["type"] == "MultiLineString" else [g["coordinates"]]):
            for path in (line, line[::-1]):
                if dist_m(lon, lat, path[0][0], path[0][1]) > end_m:
                    continue
                walked = 0
                for a, b in zip(path, path[1:]):
                    walked += dist_m(a[0], a[1], b[0], b[1])
                    if walked >= step_m:
                        return b[0], b[1]
                return path[-1][0], path[-1][1]
    return None


def find_parcel(lon, lat, parcels, trails=None):
    """The parcel a sign stands on: the one it's in; else (in a road) the one its trail
    goes into; else the one with the nearest corner, within 100 m"""
    here = parcel_at(lon, lat, parcels)
    if here:
        return here
    inland = into_land(lon, lat, trails) if trails else None
    there = parcel_at(inland[0], inland[1], parcels) if inland else None
    if there:
        return there
    best_dist = 100
    best = None
    for feat in parcels["features"]:
        geom = feat["geometry"]
        if geom["type"] == "Polygon":
            rings = [geom["coordinates"]]
        elif geom["type"] == "MultiPolygon":
            rings = list(geom["coordinates"])
        else:
            continue
        for poly in rings:
            for c in poly[0]:
                d = math.sqrt(((lon - c[0]) * 82000) ** 2 + ((lat - c[1]) * 111000) ** 2)
                if d < best_dist:
                    best_dist = d
                    best = feat
    return best


def classify_owner(parcel_feat):
    if not parcel_feat:
        return "Unknown", "Unknown", False
    pp = parcel_feat["properties"]
    raw_owner = (pp.get("OWNER1") or "").strip()
    town_id = pp.get("TOWN_ID")
    town = TOWNS.get(town_id, "Unknown")
    loc_id = pp.get("LOC_ID") or ""

    if town == "Holliston":
        upper = raw_owner.upper()
        if upper in ("HOLLISTON, TOWN OF", "TOWN OF HOLLISTON",
                     "CONSERVATION COMMISSION", "UNKNOWN", ""):
            return "Town of Holliston", town, True
        if "HOLLISTON" in upper and "TOWN" in upper:
            return "Town of Holliston", town, True
        if not raw_owner:
            return "Town of Holliston", town, True

    if town == "Hopkinton":
        upper = raw_owner.upper()
        if "HOPKINTON" in upper or "TOWN" in upper:
            return "Town of Hopkinton", town, True

    if town == "Milford":
        upper = raw_owner.upper()
        if "MILFORD" in upper and "TOWN" in upper:
            return "Town of Milford", town, True
        if "TOWN OF MILFORD" in upper:
            return "Town of Milford", town, True
        if "NEMBA" in upper or "NEW ENGLAND MOUNTAIN BIKE" in upper:
            return "New England Mountain Bike Association Inc.", town, False
        if "NEW ENGLAND POWER" in upper:
            return "New England Power Co", town, False

    if town == "Medway":
        upper = raw_owner.upper()
        if "MEDWAY" in upper and "TOWN" in upper:
            return "Town of Medway", town, True

    return proper_case(raw_owner) if raw_owner else "Unknown", town, False


# ---------------------------------------------------------------------------
# Data loading & processing
# ---------------------------------------------------------------------------

def build_trail_graph(ints, trails, routing=False):
    """Build adjacency graph from trail segments snapped to intersections. With routing,
    as the map's directions go: no closed trail, and each trail's route_cost multiplies
    its length."""
    SNAP_DIST = 20
    int_pts = {}
    for feat in ints["features"]:
        lon, lat = feat["geometry"]["coordinates"]
        int_pts[id(feat)] = (lon, lat, feat)

    def cumulative_distances(coords):
        cum = [0.0]
        for i in range(1, len(coords)):
            cum.append(cum[-1] + dist_m(coords[i-1][0], coords[i-1][1],
                                         coords[i][0], coords[i][1]))
        return cum

    graph = defaultdict(list)
    for trail in trails["features"]:
        geom = trail["geometry"]
        if geom["type"] == "LineString":
            coords = geom["coordinates"]
        elif geom["type"] == "MultiLineString":
            coords = []
            for part in geom["coordinates"]:
                coords.extend(part)
        else:
            continue
        if len(coords) < 2 or (routing and trail["properties"].get("closed")):
            continue
        cost = (trail["properties"].get("route_cost") or 1) if routing else 1

        cum = cumulative_distances(coords)
        hits = []
        for fid, (ilon, ilat, feat) in int_pts.items():
            best_d = float("inf")
            best_cum = 0
            for j, c in enumerate(coords):
                d = dist_m(ilon, ilat, c[0], c[1])
                if d < best_d:
                    best_d = d
                    best_cum = cum[j]
            if best_d < SNAP_DIST:
                hits.append((best_cum, fid))

        hits.sort()
        for i in range(len(hits) - 1):
            cum1, fid1 = hits[i]
            cum2, fid2 = hits[i+1]
            if fid1 == fid2:
                continue
            seg_len = (cum2 - cum1) * cost
            if seg_len > 0:
                graph[fid1].append((fid2, seg_len))
                graph[fid2].append((fid1, seg_len))

    return graph


def dijkstra(graph, start_nodes):
    dist = {}
    pq = []
    for s in start_nodes:
        dist[s] = 0
        heapq.heappush(pq, (0, s))
    while pq:
        d, u = heapq.heappop(pq)
        if d > dist.get(u, float("inf")):
            continue
        for v, w in graph.get(u, []):
            nd = d + w
            if nd < dist.get(v, float("inf")):
                dist[v] = nd
                heapq.heappush(pq, (nd, v))
    return dist


RENUMBER = True   # no signs are up yet: number afresh each build (turn off once they are)


def renumber(feats):
    """Where this build's numbers differ from the ones in the data, carry the change to
    everything keyed by number: the data's own "sign"s (intersections_zoned.geojson), the
    sign list (sign_logos.csv, which also drops the rows of signs taken out), and the
    T-shirt notes (tshirt_signs.md, local)."""
    moves = {f["properties"]["sign"]: f["properties"]["label"] for f in feats
             if f["properties"].get("sign") and f["properties"]["sign"] != f["properties"]["label"]}
    new = {f["properties"]["number"]: f["properties"]["label"] for f in feats}
    if not moves and all(f["properties"].get("sign") for f in feats):
        return
    path = os.path.join(PROJ, "intersections_zoned.geojson")
    data = json.load(open(path, encoding="utf-8"))
    for f in data["features"]:
        num = f["properties"].get("number")
        if num in new and not f["properties"].get("no_sign"):
            f["properties"]["sign"] = new[num]
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(json.dumps(data, indent=2) + "\n")
    # All at once, so R8->R7 and R7->R6 don't run into each other
    swap = lambda m: moves.get(m.group(0), m.group(0))
    # (a number in backticks is just a number, like `A4` paper, and stays as it is)
    pattern = re.compile(r"(?<!`)\b[%s]\d+\b(?!`)" % "".join(ZONE_NAMES))
    signs = os.path.join(PROJ, "sign_logos.csv")
    lines = open(signs, encoding="utf-8", newline="").read().splitlines(keepends=True)
    # A sign taken out (made a junction) has no "sign" any more: its row goes
    still = {f["properties"]["sign"] for f in feats if f["properties"].get("sign")}
    out = [lines[0]] + [moves.get(l.split(",", 1)[0], l.split(",", 1)[0]) + "," + l.split(",", 1)[1] for l in lines[1:]
                        if l.split(",", 1)[0] in still]
    with open(signs, "w", encoding="utf-8", newline="") as fh:
        fh.write("".join(out))
    shirts = os.path.join(PROJ, "tshirt_signs.md")
    if os.path.exists(shirts):
        text = open(shirts, encoding="utf-8").read()
        with open(shirts, "w", encoding="utf-8") as fh:
            fh.write(pattern.sub(swap, text))
    print("Renumbered %d intersection(s): %s" % (len(moves), ", ".join("%s->%s" % kv for kv in sorted(moves.items())) or "only new ones"))


def load_and_process():
    # who owns the land at each intersection: the assessors' parcels near them (MassGIS)
    with open(os.path.join(PROJ, "uc_data", "parcels.geojson"), encoding="utf-8") as f:
        parcels = json.load(f)
    with open(os.path.join(PROJ, "intersections_zoned.geojson")) as f:
        ints = json.load(f)
    with open(os.path.join(PROJ, "trails_selected.geojson")) as f:
        trails = json.load(f)

    # Until the signs go up (RENUMBER), every build numbers each zone afresh, in its order
    # out from the zone's exit, so adding or removing trails and intersections keeps the
    # numbers tidy; renumber() then carries what's keyed by number along. Once they're up,
    # labels are printed on signs, so never change: each sign's label is frozen in the data
    # ("sign"), and only a new intersection without one is numbered, after the highest
    # label in its zone. Signless intersections (a post with no sign like Post 4, or a
    # landmark on a trail like Teetering Rock) aren't numbered at all. Distances are the
    # map's own routing (through every junction, by route_cost, never along a closed
    # trail), so the way the map sends you from any sign to its zone's 1 only ever passes
    # lower numbers.
    signed = {"features": [f for f in ints["features"] if not f["properties"].get("no_sign")]}
    graph = build_trail_graph(ints, trails, routing=True)

    by_zone = {}
    feat_by_id = {}
    for feat in signed["features"]:
        z = feat["properties"]["zone"]
        by_zone.setdefault(z, []).append(feat)
        feat_by_id[id(feat)] = feat

    town_rings = {t["name"]: t["rings"] for t in town_lines()}

    def town_last(ordered, town, z):
        # The zone's signs in the town after the rest, each part in its own order, unless
        # one of the rest has a town sign on its way out (the routing rule): then as built
        def inside(f):
            lon, lat = f["geometry"]["coordinates"][:2]
            return any(point_in_polygon(lon, lat, ring) for ring in town_rings.get(town, []))
        rest = [f for f in ordered if not inside(f)]
        last = [f for f in ordered if inside(f)]
        from_one = dijkstra(graph, [id(ordered[0])])
        for b in last:
            d = dijkstra(graph, [id(b)])
            for a in rest:
                if id(a) in d and id(a) in from_one and abs(from_one[id(a)] - from_one[id(b)] - d[id(a)]) < 0.5:
                    print("  WARNING: TOWN_LAST: zone %s's #%d has #%d (%s) on its way out; left as built" % (
                        z, a["properties"]["number"], b["properties"]["number"], town))
                    return ordered
        return rest + last

    def hand_order(ordered, nums):
        # The signs in nums take the numbers they'd have anyway, in nums' order, unless one
        # would then come before a sign on its own way out (the routing rule): then as built
        by_num = {f["properties"]["number"]: f for f in ordered}
        want = [by_num[n] for n in nums if n in by_num]
        from_one = dijkstra(graph, [id(ordered[0])])
        for i, a in enumerate(want):
            d = dijkstra(graph, [id(a)])
            for b in want[i + 1:]:
                if id(b) in d and abs(from_one[id(a)] - from_one[id(b)] - d[id(b)]) < 0.5:
                    print("  WARNING: HAND_ORDER puts #%d before #%d, on its way out; left as built" % (
                        a["properties"]["number"], b["properties"]["number"]))
                    return ordered
        slots = sorted(i for i, f in enumerate(ordered) if f in want)
        ordered = list(ordered)
        for i, f in zip(slots, want):
            ordered[i] = f
        return ordered

    def order_subgroup(pts, ex, ey, one=None):
        # counted out from the zone's 1 (ZONE_ONES), or else the sign nearest its exit
        anchored = [f for f in pts if f["properties"]["number"] == one]
        exit_feat = anchored[0] if anchored else min(pts, key=lambda f: dist_m(
            f["geometry"]["coordinates"][0], f["geometry"]["coordinates"][1], ex, ey))
        dists = dijkstra(graph, [id(exit_feat)])
        reachable = [(f, dists[id(f)]) for f in pts if id(f) in dists]
        unreachable = [f for f in pts if id(f) not in dists]
        reachable.sort(key=lambda pair: pair[1])
        unreachable.sort(key=lambda f: dist_m(
            f["geometry"]["coordinates"][0], f["geometry"]["coordinates"][1], ex, ey))
        return [f for f, _ in reachable] + unreachable

    for z in ZONE_NAMES:
        pts = by_zone.get(z, [])
        ex, ey = EXIT_POINTS[z]

        if z == "F":
            main_pts = [f for f in pts if f["properties"]["number"] not in F_G_GROUP]
            tail_pts = [f for f in pts if f["properties"]["number"] in F_G_GROUP]
            ordered = order_subgroup(main_pts, ex, ey, ZONE_ONES[z]) + order_subgroup(tail_pts, ex, ey)
        else:
            ordered = order_subgroup(pts, ex, ey, ZONE_ONES[z])
        if z in TOWN_LAST:
            ordered = town_last(ordered, TOWN_LAST[z], z)
        if z in HAND_ORDER:
            ordered = hand_order(ordered, HAND_ORDER[z])
        if ordered and ordered[0]["properties"]["number"] != ZONE_ONES[z]:
            print("  WARNING: zone %s's 1 (data #%d) isn't in the data any more" % (z, ZONE_ONES[z]))

        taken = [int(f["properties"]["sign"][1:]) for f in ordered if f["properties"].get("sign")]
        n = 0 if RENUMBER else max(taken, default=0)
        for feat in ordered:
            if feat["properties"].get("sign") and not RENUMBER:
                feat["properties"]["label"] = feat["properties"]["sign"]
            else:
                n += 1
                feat["properties"]["label"] = "%s%d" % (z, n)
    if RENUMBER:
        renumber(signed["features"])
    for feat in ints["features"]:
        if feat["properties"].get("no_sign"):
            feat["properties"]["label"] = feat["properties"].get("code") or "P%d" % feat["properties"]["post"]

    rows = []
    on_cr = sign_crs()
    to_check = {c["label"]: c for c in sign_checks()}
    for feat in ints["features"]:
        lon, lat = feat["geometry"]["coordinates"]
        parcel = find_parcel(lon, lat, parcels, trails)
        owner, town, is_public = classify_owner(parcel)
        feat["properties"]["owner"] = owner
        feat["properties"]["town"] = town
        feat["properties"]["is_public"] = is_public
        cr = on_cr.get(feat["properties"]["label"])
        check = to_check.get(feat["properties"]["label"])
        if check:
            feat["properties"]["check"] = check["question"]
        if cr:
            feat["properties"]["cr"] = cr
            feat["properties"]["cr_holders"] = holders_text(cr)
        if feat["properties"].get("no_sign"):
            continue   # the zone and owner pages list signs
        rows.append({
            "label": feat["properties"]["label"],
            "zone": feat["properties"]["zone"],
            "owner": owner,
            "town": town,
            "is_public": is_public,
            "cr": cr,
        })

    rows.sort(key=lambda r: (r["zone"], int(r["label"][1:])))
    return ints, trails, rows


# ---------------------------------------------------------------------------
# Shared HTML pieces
# ---------------------------------------------------------------------------

COMMON_CSS = """
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
         color: #222; line-height: 1.5; }
  a { color: #2980b9; text-decoration: none; }
  a:hover { text-decoration: underline; }
"""

PAGE_CSS = COMMON_CSS + """
  .container { max-width: 960px; margin: 0 auto; padding: 24px 20px; }
  h1 { font-size: 24px; margin-bottom: 4px; }
  .subtitle { color: #666; margin-bottom: 24px; font-size: 14px; }
  h2 { font-size: 18px; margin: 28px 0 12px; padding-bottom: 6px; border-bottom: 2px solid #eee; }
  nav.topnav { background: #2c3e50; padding: 10px 20px; display: flex; gap: 18px;
               align-items: center; flex-wrap: wrap; }
  @media (max-width: 420px) { nav.topnav { gap: 12px; padding: 10px 12px; } nav.topnav a { font-size: 13px; } }   /* one row on a phone */
  nav.topnav a { color: #ecf0f1; font-size: 14px; font-weight: 500; }
  nav.topnav a:hover { color: white; text-decoration: none; }
  nav.topnav .brand { font-weight: 700; font-size: 15px; margin-right: 12px; }
  table.report { width: 100%; border-collapse: collapse; margin: 12px 0 24px; font-size: 13px; }
  .container h3 { font-size: 16px; margin: 22px 0 8px; color: #2c3e50; }
  .sample-posts { display: flex; gap: 14px; flex-wrap: wrap; margin: 10px 0; }
  .sample-post { background: #f4f1e8; border-radius: 4px; padding: 8px; width: 270px; }
  .sample-id { display: flex; flex-direction: column; align-items: center; justify-content: center; width: 46px; height: 46px; margin: 6px auto 0; background: #173d2b; color: #fff; font: 700 15px/1 Arial, Helvetica, sans-serif; border-radius: 2px; }
  .sample-id .town { font: 700 6.5px/1 Arial, Helvetica, sans-serif; letter-spacing: 0.3px; margin-bottom: 4px; text-transform: uppercase; }
  /* a sign on the top of its post, to scale: a 4x4's 3.5 in face is the plate's width (46 px) */
  .postwrap { position: relative; width: 210px; margin: 4px auto 0; padding: 13px 0 26px; display: flex; flex-direction: column; align-items: stretch; }
  .postwrap .postbar { position: absolute; top: 0; bottom: 0; left: 50%; width: 46px; margin-left: -23px; border-radius: 2px 2px 0 0;
    background: linear-gradient(#8a6a42, #9c7a4f 6px, #9c7a4f 75%, rgba(156, 122, 79, 0)); }
  .postwrap > :not(.postbar) { position: relative; }
  /* the numbered post's number, as it's routed into the wood (digits.json) */
  .postwrap .postnum { align-self: center; display: flex; gap: 3px; margin: 0 0 8px; }
  .postwrap .postnum svg { display: block; overflow: visible; }
  /* to scale as the plates (13.1 px an inch): a blade 3 x 16 in, 1 in apart, the top one 1 in
     below the post's top, as the Land Trust's (measured, Jason, 2026-12-25; the width at one
     post, the 12-13 photos the same at the others) */
  .postwrap .blade { min-width: 0; height: 39px; box-sizing: border-box; margin: 0; }
  .postwrap .blade + .blade { margin-top: 13px; }
  /* one line, never wrapped, in lettering as wide as the Land Trust's (their caps about 0.7 in,
     "To Upper Charles Rail Trail" 11.2 in long, from the 12-13 photos; Jason, 2026-12-25) */
  .postwrap .blade .t { white-space: nowrap; font-size: 12px; letter-spacing: -0.3px; }
  /* a blade whose text and marks don't fit its 16 in */
  .postwrap .blade.toolong { outline: 2px dashed #d32f2f; outline-offset: 2px; }
  .toolong-note { color: #b71c1c; font-size: 12px; margin: 6px 0 0; }
  .postwrap .sample-id, .postwrap .sample-logo { align-self: center; }
  .sample-logo img { max-width: 40px; max-height: 40px; display: block; }
  .sample-logo img.trustees { max-height: 26px; }   /* its tall "t" looked huge at full size (Jason) */
  .sample-logo.img { background: #173d2b; border-color: #173d2b; }   /* the logos are white marks, for the signs' dark green */
  /* a post's logos on one plate (Jason, 2026-12-15): stacked, the plate the same size */
  .sample-logo.img { flex-direction: column; gap: 4px; }
  .sample-logo.many img { max-height: 16px; }
  .sample-logo.many img.trustees { max-height: 20px; }
  .sample-logo { display: flex; align-items: center; justify-content: center; text-align: center; width: 46px; height: 46px; box-sizing: border-box; margin: 4px auto 0; background: #fff; color: #173d2b; border: 1.5px solid #173d2b; font: 700 8px/1.1 Arial, Helvetica, sans-serif; border-radius: 2px; }
  .blade { background: #173d2b; color: #fff; font: 700 13px/1 Arial, Helvetica, sans-serif; display: grid; align-items: center;
           grid-template-columns: 1fr auto 1fr; gap: 6px; padding: 4px 6px; margin: 3px 0; border-radius: 1px; }
  /* the text centered on the blade (Jason, 2026-12-25), the arrows at its ends; off center
     only as far as it must be to clear the arrows on one side */
  .blade .t { text-align: center; }
  .blade .sd { display: flex; align-items: center; gap: 6px; }
  .blade .sd.r { justify-content: flex-end; }
  .disc { width: 20px; height: 20px; border-radius: 50%; display: inline-flex; align-items: center; justify-content: center;
          font: 700 13px/1 Arial, sans-serif; flex: none; }
  .diamond { width: 15px; height: 15px; transform: rotate(45deg); display: inline-flex; align-items: center; justify-content: center; margin: 0 3px; flex: none; }
  .diamond span { transform: rotate(-45deg); font: 700 12px/1 Arial, sans-serif; }
  .pair { display: inline-flex; align-items: center; gap: 3px; flex: none; }
  .pair i { display: block; width: 10px; height: 10px; transform: rotate(45deg); border: 1px solid #fff; margin: 0 2px; }
  .cdia { width: 17px; height: 17px; transform: rotate(45deg); display: inline-flex; align-items: center; justify-content: center; margin: 0 5px; flex: none; border: 1px solid #fff; }
  .cdia > span { transform: rotate(-45deg); font: 700 13px/1 Arial, sans-serif; display: flex; }
  .cdia svg { width: 12px; height: 12px; }
  .plain { font: 700 15px/1 Arial, sans-serif; }
  table.plans { width: 100%; border-collapse: collapse; margin: 10px 0 18px; font-size: 14px; }
  table.plans th, table.plans td { text-align: left; vertical-align: top; padding: 7px 10px; border-bottom: 1px solid #eee; }
  table.plans tr:first-child th { background: #f7f7f7; border-bottom: 2px solid #ddd; }
  table.plans th { width: 22%; color: #555; font-weight: 600; }
  table.plans tr:first-child th + th { width: 39%; color: #222; }
  table.report th { text-align: left; padding: 8px 10px; background: #f7f7f7;
                    border-bottom: 2px solid #ddd; font-size: 12px; color: #555;
                    text-transform: uppercase; letter-spacing: 0.5px; }
  table.report td { padding: 7px 10px; border-bottom: 1px solid #eee; vertical-align: top; }
  table.report tr:hover { background: #fafafa; }
  .tag { display: inline-block; padding: 2px 8px; border-radius: 10px;
         font-size: 11px; font-weight: 600; }
  .tag-public { background: #d5f5e3; color: #1e8449; }
  .tag-private { background: #fadbd8; color: #922b21; }
  .tag-zone { color: white; padding: 2px 10px; border-radius: 10px;
              font-size: 11px; font-weight: 600; }
  .int-links { display: flex; flex-wrap: wrap; gap: 4px; }
  .int-links a { display: inline-block; padding: 1px 6px; border-radius: 4px;
                 font-size: 12px; font-weight: 600; background: #eee; color: #333; }
  .int-links a:hover { background: #d5e8f7; text-decoration: none; }
  .section-public { }
  .section-private { margin-top: 32px; }
"""


def nav_html(active, root=""):
    """The site's top bar; root: the way from the page to the site's root ("" or "../")"""
    items = [
        ("index.html", "Home"),
        ("map.html", "Map"),
        ("zones.html", "Zones"),
        ("owners.html", "Owners"),
    ]
    parts = ['<nav class="topnav">']
    for href, label in items:
        style = "color:white;text-decoration:underline" if label.lower() == active else ""
        parts.append('<a href="%s%s" style="%s">%s</a>' % (root, href, style, label))
    parts.append(maps_menu_html("uc", root))
    parts.append("</nav>")
    return "\n".join(parts)


def int_link(label):
    return '<a href="map.html?int=%s">%s</a>' % (label, label)


def int_links_html(labels):
    sorted_labels = sorted(labels, key=lambda l: (l[0], int(l[1:])))
    return '<span class="int-links">%s</span>' % " ".join(int_link(l) for l in sorted_labels)


def owner_link(owner):
    return '<a href="owners.html#%s">%s</a>' % (slugify(owner), owner)


def zone_link(zone):
    color = ZONE_COLORS[zone]
    name = ZONE_NAMES.get(zone, "")
    return '<a href="zones.html#zone-%s" class="tag tag-zone" style="background:%s">%s: %s</a>' % (
        zone, color, zone, name)


# ---------------------------------------------------------------------------
# Page builders
# ---------------------------------------------------------------------------

def blade_html(b):
    """One blade of a Blazed Loops Plan signpost, as its map draws it"""
    # a bent arrow (Jason, 2026-12-15): along that way to the junction, then up or down there
    bent = {"left>ahead": "M12 11H4V3M1 6l3-3.5L7 6", "left>back": "M12 3H4V11M1 8l3 3.5L7 8",
            "right>ahead": "M2 11H10V3M7 6l3-3.5L13 6", "right>back": "M2 3H10V11M7 8l3 3.5L13 8",
            "ahead>left": "M10 13V5H3M6 2L2.5 5L6 8", "back>left": "M10 1V9H3M6 6L2.5 9L6 12", "ahead>right": "M4 13V5H11M8 2l3.5 3L8 8", "back>right": "M4 1V9H11M8 6l3.5 3L8 12"}
    bent_svg = lambda a: ('<svg viewBox="0 0 14 14" width="14" height="14" style="display:block"><path d="%s" fill="none" '
                          'stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>' % bent[a])
    arrow = {"ahead": "&uarr;", "left": "&larr;", "right": "&rarr;", "back": "&darr;", "ahead-left": "&nwarr;",
             "ahead-right": "&nearr;", "back-left": "&swarr;", "back-right": "&searr;"}
    arrow.update({a: bent_svg(a) for a in bent})
    ink = lambda c: "#1b2a33" if (c or "").lower() in ("#ffffff", "#f2c200") else "#fff"

    def mark(a):
        if b["kind"] == "way":
            return '<span class="plain">%s</span>' % arrow[a]
        if b["kind"] == "connector":
            # each arrow inside the diamond of the area it goes to (Jason, 2026-12-16); where it
            # leaves the post, the other area's diamond plain beside it, on the text's side;
            # where it goes through, one diamond at each arrow
            to, fro = [c or "#777" for c in ((b.get("pairs") or {}).get(a) or [None, None])]
            dia = '<span class="cdia" style="background:%s;color:%s"><span>%s</span></span>' % (to, ink(to), arrow[a])
            if len(b["arrows"]) > 1:
                return dia
            plain = '<i style="background:%s"></i>' % fro
            return '<span class="pair">%s</span>' % (dia + plain if "left" in a else plain + dia)
        return ('<span class="disc" style="background:%s;color:%s;%s">%s</span>'
                % (b["color"], ink(b["color"]), "border:1px solid #999" if b["color"] == "#ffffff" else "", arrow[a]))
    left = "".join(mark(a) for a in b["arrows"] if "left" in a)
    right = "".join(mark(a) for a in b["arrows"] if "left" not in a)
    return ('<div class="blade"><span class="sd">%s</span><span class="t">%s</span><span class="sd r">%s</span></div>'
            % (left, b["text"], right))


def loops_plan():
    try:
        return json.load(open(os.path.join(PROJ, "blaze_plan", "plan.json"), encoding="utf-8"))["forest"]
    except (OSError, ValueError, KeyError):
        return None


def loops_section_html():
    """About's section on the Blazed Loops Plan, to match the Numbered Zones Plan's"""
    f = loops_plan()
    L = plans.LOOPS
    head = '  <h2 id="loops-plan">The %s</h2>\n  <p class="subtitle">%s</p>\n' % (
        L, "An option for discussion. It would mean reblazing the forest; until then, the interactive map shows the %s, whose blazes are on the ground." % plans.ZONES)
    if not f:
        return head + "  <p>(Not built.)</p>"
    posts = {p["id"]: p for p in f["posts"]}
    letters = {}
    for p in f["posts"]:
        if p.get("area"):
            letters.setdefault(p["area"]["name"], p["id"][0])
    rows = []
    for r in f["routes"]:
        if r["kind"] in ("loop", "trail"):
            sw = '<span class="tag tag-zone" style="background:%s;color:%s">%s</span>' % (
                r["color"], "#1b2a33" if r["color"].lower() in ("#ffffff", "#f2c200") else "#fff", letters.get(r["name"], "&nbsp;"))
            rows.append('      <tr><td>%s</td><td>%s</td><td>%.1f km</td></tr>' % (sw, r["name"], r["km"]))
    # About's sample signs, by data number (labels move): A2, C6 and F9 as numbered 2026-12-14,
    # a spur's way in, a parking blade, and The Trustees' and DCR's plate
    samples = [p["id"] for n in (173, 648, 133) for p in f["posts"] if p.get("n") == n]
    # the numbered post's number as it's routed into the wood (blaze_plan/digits.json)
    digits = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "blaze_plan", "digits.json"), encoding="utf-8"))
    post_num = lambda n: '<div class="postnum" title="%s">%s</div>' % (n, "".join(
        '<svg viewBox="0 0 10 16" width="15" height="24">%s</svg>' % "".join(
            '<path d="%s" fill="none" stroke="%s" stroke-width="%s" stroke-linecap="round" stroke-linejoin="round"/>' % (digits[c], k, w)
            for k, w in (("#3e2a12", 2.6), ("#ffd54f", 1.9))) for c in str(n) if c in digits and c != "_"))
    # on the top of its post, to scale, as on the plan's page; the logos as logos
    logo_file = {"The Trustees": "trustees.png", "DCR": "dcr_2026.png", "NEMBA": "nemba.png"}
    # all of a post's logos on one plate (Jason, 2026-12-15: The Trustees and DCR together)
    def logos(ls):
        im = [l for l in ls if l in logo_file]
        return (('<div class="sample-logo img%s">%s</div>' % (" many" if len(im) > 1 else "", "".join(
            '<img src="tshirt_art/logos/%s" class="%s" alt="%s" title="%s">' % (logo_file[l], logo_file[l][:-4], l, l) for l in im)))
                if im else "") + "".join('<div class="sample-logo">%s</div>' % l for l in ls if l not in logo_file)
    sample_html = "".join('<div class="sample-post"><div class="postwrap"><div class="postbar"></div>%s%s<div class="sample-id"><span class="town">%s</span>%s</div>%s</div></div>' % (
        post_num(posts[i]["numbered"]) if posts[i].get("numbered") else "",
        "".join(blade_html(b) for b in posts[i]["blades"]), posts[i].get("town") or "", i,
        logos(posts[i].get("logos", []))) for i in samples)
    n_cuts = sum(1 for r in f["routes"] if r["kind"] == "cut" and r.get("role", "cross") == "cross")
    n_ext = sum(1 for r in f["routes"] if r["kind"] == "cut" and r.get("role") == "extension")
    return head + """  <h3 id="loops-print">Print the Map</h3>
  <p>The %s as a map to print, made fresh with every change to it:</p>
  <ul style="margin:8px 0 8px 20px">
    <li><a href="upper_charles_map_plan_11x17.pdf">11 &times; 17 in</a> (tabloid, for a printer at
    home or the office)</li>
    <li>Letter, a sheet for each loop, about twice the tabloid&rsquo;s scale (to hand out at a
    trailhead or print at home): <a href="upper_charles_map_plan_college_rock.pdf">College Rock</a>,
    <a href="upper_charles_map_plan_beaver_brook.pdf">Beaver Brook</a>,
    <a href="upper_charles_map_plan_adams.pdf">Adams</a>,
    <a href="upper_charles_map_plan_middle.pdf">Middle</a>,
    <a href="upper_charles_map_plan_rocky_woods.pdf">Rocky Woods and the Main Trail</a>,
    <a href="upper_charles_map_plan_fairbanks.pdf">Fairbanks</a></li>
    <li>Holliston&rsquo;s other trails, letter, with the plan&rsquo;s signposts for them:
    <a href="miller_hill_map.pdf">Miller Hill</a>, <a href="highland_map.pdf">Highland</a>; and
    Wenakeening Woods, <a href="https://storage.googleapis.com/juniper-media-library/117/2025/12/Wenakeening-map-2024-3.pdf">the Land Trust&rsquo;s own map</a></li>
  </ul>

  <h3>Blazing Philosophy</h3>
  <p>The forest reblazed from scratch, so that every blaze says what kind of trail you&rsquo;re on,
  and a few loops make it easy to understand where you are and to find and remember your way:</p>
  <ul style="margin:8px 0 8px 20px">
    <li><strong>Loops</strong>: a main loop in each part of the forest, each its own color, solid
    blazes. The loops were picked from GPS tracks of how the trails are used (the most-used
    trails, about 2 to 6 km round, near a way in), then adjusted by hand.</li>
    <li><strong>Cross trails</strong> (%d) and <strong>extensions</strong> (%d): more trails
    within a loop&rsquo;s area. An extension is a detour, at least twice the way round; the
    others are cross trails. Named by direction (the East Cross Trail, the Southeast Cross
    Trail). White where a loop has one; where it has more, each its own color, none the color
    of a trail it meets.</li>
    <li><strong>Connectors</strong>: join the areas the loops cover to one another, with two
    diamonds, one above the other, in the colors of the areas at its ends: on top the one
    you&rsquo;re headed to, below the one you&rsquo;re coming from, so from the other way they&rsquo;re the
    other way up (&ldquo;follow the diamonds with blue on top to Beaver Brook&rdquo;).</li>
    <li><strong>Spurs</strong>: from a way in (parking, the rail trail) to its loop, in the
    loop&rsquo;s color both ways, as dots.</li>
  </ul>
  <p>Everything else stays open and on the map, unblazed. Nothing past the power line; in
  NEMBA&rsquo;s land, only the Main Trail round it. <a href="blaze_plan/">See it on a map</a>, and
  click any trail to pick it out.</p>
  <table class="zone-table">
    <thead><tr><th>Posts</th><th>Loop</th><th>Length</th></tr></thead>
    <tbody>
%s
    </tbody>
  </table>

  <h3>Sign Design</h3>
  <p>A signpost wherever blazed trails meet, and at each way in, with:</p>
  <ul style="margin:8px 0 8px 20px">
    <li>The town&rsquo;s name and its number under it, on a small plate (about 3&frac12; inches square)
    under the blades, so it sits quietly on the 4&times;4 post: the letter of its loop and a
    number (e.g. A2, F9), numbered from the loop&rsquo;s way in and round it.</li>
    <li>A blade for each blazed trail there, the one you&rsquo;re on too, not only the one that
    leaves it: its name, a disc in its blaze color, and an arrow
    each way it goes; a connector&rsquo;s blade, where it leads
    (&ldquo;To College Rock Loop&rdquo;) and its two diamonds at each arrow, the color of
    the area that way first.</li>
    <li>All the blades on one face of the post, so you read them all at once, and none edge-on
    or from the back.</li>
    <li>Blades to parking and the rail trail, where you&rsquo;d decide to head for one: where the
    way there leaves a loop.</li>
    <li>Under the number, a plate of the same size with the logos of the organizations that
    hold a conservation restriction on the land it stands on (The Trustees, DCR; both on
    one plate where it&rsquo;s both), and NEMBA&rsquo;s on its land: a few designs, each used on
    every post that needs it.</li>
  </ul>
  <p><strong>A proven idea.</strong> Wenakeening Woods, nearby in Holliston, has new signs much
  like these: blazed trails named on blades, with their colors and arrows, and the way to
  parking and the rail trail. These go a step further: every blazed trail at every post,
  all on one face. Number plates like these could be added to its posts, too.
  Miller Hill and Highland could have the same, from their blazes
  as they are (<a href="blaze_plan/">their plans are on the map</a> too).</p>
  <p style="margin-top:16px">Sample signposts (click any post on <a href="blaze_plan/">the map</a> for its own):</p>
  <div class="sample-posts">%s</div>
""" % (L, n_cuts, n_ext, "\n".join(rows), sample_html)


def two_plans_html(rows):
    """About's section on the two sign plans (plans.py): what each is, side by side"""
    zones_n = sum(1 for r in rows if r["zone"] in "ABCFNR")
    loops = None
    try:
        loops = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "blaze_plan", "plan.json"),
                               encoding="utf-8"))["forest"]
    except (OSError, ValueError, KeyError):
        pass
    Z, L = plans.ZONES, plans.LOOPS
    if loops:
        n_posts = len(loops["posts"])
        n_blades = sum(len(p["blades"]) for p in loops["posts"])
        n_loops = sum(1 for r in loops["routes"] if r["kind"] == "loop")
        loops_signs = "%d signposts, each with a blade for each blazed trail there (%d blades)" % (n_posts, n_blades)
        loops_blaze = "The forest reblazed from scratch: %d loops, with cross trails, connectors and spurs (%s km)" % (
            n_loops, loops["stats"]["blazed_km"])
    else:
        loops_signs = loops_blaze = "(not built)"
    row = lambda what, z, l: "<tr><th>%s</th><td>%s</td><td>%s</td></tr>" % (what, z, l)
    return """  <h2>Two Sign Plans</h2>
  <p>We&rsquo;re weighing two options for the forest&rsquo;s signs. Both are for discussion;
  neither is adopted.</p>
  <ul style="margin:8px 0 8px 20px">
    <li>The <strong>%s</strong>: a numbered sign at every intersection, in zones lettered by
    place. It matches the temporary signs in the Adams Town Forest, and its blazes are the
    ones on the ground today, so it&rsquo;s the one on this site&rsquo;s interactive map, which
    you use in the field. It stays on the map until the forest is reblazed.</li>
    <li>The <strong>%s</strong>: like the new signs at Wenakeening Woods. The forest reblazed as
    a few color-coded loops, with a signpost wherever blazed trails meet naming each trail,
    with its color and arrows, and pointing the way to parking and the rail trail.</li>
  </ul>
  <table class="plans">
  <tr><th></th><th>%s</th><th>%s</th></tr>
  %s
  %s
  %s
  %s
  %s
  %s
  %s
  %s
  </table>""" % (
        Z, L, Z, L,
        row("Finding your way", "The number on the nearest sign: where you are on the map",
            "Follow a loop&rsquo;s color; the signposts say which trail goes where"),
        row("On the ground now", "Its blazes, and temporary signs in the Adams Town Forest",
            "Nothing yet: it would mean reblazing the forest"),
        row("Signs in the forest", "%d intersection signs" % zones_n, loops_signs),
        row("Blazes", "As they are on the ground today", loops_blaze),
        row("On a map", '<a href="map.html">The trail map</a>, with every sign; <a href="zones.html">the zones</a>',
            '<a href="blaze_plan/">The plan&rsquo;s map</a>, with every signpost; <a href="blaze_plan/">the loops</a>'),
        row("To print", '<a href="upper_charles_map_11x17.pdf">11 &times; 17 in</a>, '
            '<a href="upper_charles_map.pdf">24 &times; 36 in poster</a>',
            '<a href="upper_charles_map_plan_11x17.pdf">11 &times; 17 in</a>; letter, '
            '<a href="#loops-print">a sheet for each loop</a>'),
        row("Owners", '<a href="owners.html">Owner report</a>', '<a href="blaze_plan/owners.html">Owner report</a>'),
        row("More", '<a href="#zones-plan">The %s, below</a>' % Z, '<a href="#loops-plan">The %s, below</a>' % L))


def build_landing(rows, posted=()):
    """index.html, the About page. posted: the temporary signs, [(what the sign reads,
    the map's label there, whether the plan signs that spot)], for their table."""
    total = len(rows)
    public_count = sum(1 for r in rows if r["is_public"])
    private_count = total - public_count
    owners = set(r["owner"] for r in rows)

    html = """<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<link rel="icon" href="favicon.svg" type="image/svg+xml">
<link rel="icon" href="favicon.ico" sizes="48x48">
<link rel="apple-touch-icon" href="apple-touch-icon.png">
<link rel="manifest" href="manifest.webmanifest">
<meta name="theme-color" content="#2c3e50">
<title>Upper Charles Forest</title>
<style>PAGE_CSS
  .hero { text-align: center; padding: 48px 20px 32px; }
  .hero h1 { font-size: 32px; margin-bottom: 8px; }
  .hero .sub { color: #666; font-size: 16px; margin-bottom: 32px; }
  .cards { display: grid; grid-template-columns: repeat(auto-fit, minmax(260px, 1fr));
           gap: 16px; max-width: 860px; margin: 0 auto; padding: 0 20px; }
  .card { border: 1px solid #e0e0e0; border-radius: 8px; padding: 20px;
          transition: box-shadow 0.15s; }
  .card:hover { box-shadow: 0 2px 12px rgba(0,0,0,0.1); }
  .card h3 { font-size: 16px; margin-bottom: 6px; }
  .cards-label { max-width: 860px; margin: 18px auto 8px; padding: 0 20px; font-weight: 700; color: #2c3e50; font-size: 15px; }
  .cards-label span { font-weight: 400; color: #777; font-size: 13px; }
  .card p { color: #555; font-size: 13px; margin-bottom: 12px; }
  .card a.btn { display: inline-block; padding: 6px 16px; border-radius: 4px;
                background: #2980b9; color: white; font-size: 13px; font-weight: 600; }
  .card a.btn:hover { background: #2471a3; text-decoration: none; }
  .about { max-width: 700px; margin: 40px auto; padding: 0 20px 48px; font-size: 14px;
           color: #444; line-height: 1.7; }
  .about h2 { font-size: 18px; margin-bottom: 12px; color: #222; }
  .stats { display: flex; gap: 32px; justify-content: center; margin: 24px 0 36px;
           flex-wrap: wrap; }
  .stat { text-align: center; }
  .stat .num { font-size: 28px; font-weight: 700; color: #2c3e50; }
  .stat .lbl { font-size: 12px; color: #888; text-transform: uppercase; letter-spacing: 0.5px; }
  .zone-table { width: 100%; border-collapse: collapse; margin: 12px 0 20px; font-size: 13px; }
  .posted-tag { display: inline-block; padding: 0 4px; background: #fff; color: #333; font: 700 12px/16px sans-serif;
    border: 1px solid #555; border-radius: 2px; box-shadow: 0 1px 2px rgba(0,0,0,0.3); }
  .posted-list { display: flex; flex-wrap: wrap; gap: 8px 18px; margin: 8px 0 16px; font-size: 13px; }
  .posted-pair { white-space: nowrap; }
  .zone-table th { text-align: left; padding: 8px 10px; background: #f7f7f7;
                   border-bottom: 2px solid #ddd; font-size: 12px; color: #555;
                   text-transform: uppercase; letter-spacing: 0.5px; }
  .zone-table td { padding: 7px 10px; border-bottom: 1px solid #eee; }
</style>
</head>
<body>
NAV_PLACEHOLDER
<div class="hero">
  <h1>Upper Charles Forest</h1>
  <p class="sub">Holliston, Hopkinton &amp; Milford, Massachusetts</p>
  <div class="stats">
    <div class="stat"><div class="num">TOTAL_COUNT</div><div class="lbl">Intersections</div></div>
    <div class="stat"><div class="num">OWNER_COUNT</div><div class="lbl">Landowners</div></div>
    <div class="stat"><div class="num">6</div><div class="lbl">Zones</div></div>
    <div class="stat"><div class="num">PUBLIC_PCT%</div><div class="lbl">Public Land</div></div>
  </div>
</div>
PLAN_CARDS
<div class="cards">
  <div class="card">
    <h3>Interactive Map</h3>
    <p>Explore all trails and numbered intersections. Click any marker to see
    owner, town, and zone information.</p>
    <a class="btn" href="map.html">Open Map</a>
  </div>
  <div class="card">
    <h3>Zone Report</h3>
    <p>Intersections organized by zone (A through F), showing which landowners
    are in each zone.</p>
    <a class="btn" href="zones.html">View Zones</a>
  </div>
  <div class="card">
    <h3>Owner Report</h3>
    <p>All public and private landowners and which intersections fall on their
    parcels.</p>
    <a class="btn" href="owners.html">View Owners</a>
  </div>
</div>
ZONES_CARDS_END
<div class="about">
  <h2>About This Project</h2>
  <p>The Holliston Town Forest Committee is developing a wayfinding sign system for
  trail intersections in the forest area spanning Holliston, Milford, and Hopkinton,
  near the headwaters of the Charles River. We call it the Upper Charles Forest; riders
  have long known these trails as &ldquo;Vietnam.&rdquo;</p>

  <p>This project is a collaboration with the Holliston Conservation Commission,
  The Trustees of Reservations, the New England Mountain Bike Association,
  the Hopkinton Trails Committee, and the Milford Conservation Commission.</p>

  <p>The Upper Charles Forest is about 1,300 acres of woods at the headwaters of the Charles
  River, where Holliston, Hopkinton and Milford meet. Its 38 miles of trail wind past
  boulder-strewn uplands, vernal pools, wetlands and quiet streams, across land with many
  owners:</p>
  <ul style="margin:8px 0 8px 20px">
    <li><strong>Holliston:</strong> about 600 acres of town conservation land, including the
    Adams Street Town Forest, the 85 acres added to it in 2013 (protected by a conservation
    restriction held by The Trustees), the 210-acre David Reed Fairbanks conservation area
    (with a conservation restriction co-held by The Trustees and DCR), and Rocky Woods; and
    Wenakeening Woods, the Upper Charles Conservation Land Trust&rsquo;s, 99 acres of it with a
    conservation restriction held by The Trustees.</li>
    <li><strong>Milford:</strong> about 175 acres of town land, with some 6 miles of trail.</li>
    <li><strong>Hopkinton:</strong> College Rock Park, the network&rsquo;s front door off Route 85.</li>
    <li><strong>NEMBA:</strong> 49 acres owned by the New England Mountain Bike Association, with
    more than 5 miles of trail packed into them.</li>
    <li><strong>Private landowners:</strong> about 400 acres of woodlots, farmland and the power
    line corridor, whose owners let the trails pass. Please stay on the trails, and respect
    posted land.</li>
  </ul>

  <h2>Share the Map</h2>
  <div style="display:flex;gap:18px;align-items:center;flex-wrap:wrap">
    <img src="qr.svg" alt="A QR code for the map, tendiamonds.github.io/Quinobequin/map.html" style="width:160px;height:160px">
    <p style="flex:1;min-width:220px">Point a phone&rsquo;s camera at this code to open
    <a href="map.html">the map</a>. It works in the phone&rsquo;s browser, with nothing to
    install.</p>
  </div>

TWO_PLANS
ZONES_SECTION_START
  <h3>Print the Map</h3>
  <p>The forest&rsquo;s trails, blazes and signs as a map to print, made fresh with every change
  to the map:</p>
  <ul style="margin:8px 0 8px 20px">
    <li><a href="upper_charles_map_11x17.pdf">11 &times; 17 in</a> (tabloid, for a printer at
    home or the office)</li>
    <li><a href="upper_charles_map.pdf">24 &times; 36 in poster</a> (for a kiosk or a print
    shop&rsquo;s plotter)</li>
  </ul>

  <h3>Zoning Philosophy</h3>
  <p>The full area is divided into 6 regions spanning across three towns. The regions are
  broken up by how they feel connected in the woods &mdash; they are loosely based on actual
  parcels in the area, but not a 1-to-1 matchup. The regions do not adhere to town boundaries
  either, so some regions span multiple towns. Every sign is in exactly one town and exactly one
  region.</p>

  <p>Several non-town organizations have overlapping concerns in the area, including
  The Trustees of Reservations, New England Mountain Bike Association, and DCR.
  Signs that fall on an organization&rsquo;s parcel will carry that organization&rsquo;s
  logo or name, so each sign accurately reflects who manages the land it stands on.</p>

  <p>As we reach out to private parcel owners whose land the trail network crosses,
  we will offer them the option to add a small image or logo to the corner of the
  signs on their parcels.</p>

  <table class="zone-table">
    <thead><tr><th>Zone</th><th>Name</th><th>Towns</th></tr></thead>
    <tbody>
      <tr><td><a href="zones.html#zone-A" class="tag tag-zone" style="background:#e74c3c">A</a></td>
          <td>Adams Town Forest</td><td>Holliston</td></tr>
      <tr><td><a href="zones.html#zone-B" class="tag tag-zone" style="background:#3498db">B</a></td>
          <td>Beaver Brook Woods</td><td>Milford, Holliston</td></tr>
      <tr><td><a href="zones.html#zone-C" class="tag tag-zone" style="background:#2ecc71">C</a></td>
          <td>College Rock Park</td><td>Hopkinton, Holliston, Milford</td></tr>
      <tr><td><a href="zones.html#zone-R" class="tag tag-zone" style="background:#f39c12">R</a></td>
          <td>Rocky Woods</td><td>Holliston, Milford</td></tr>
      <tr><td><a href="zones.html#zone-N" class="tag tag-zone" style="background:#9b59b6">N</a></td>
          <td>NEMBA Land</td><td>Milford, Holliston</td></tr>
      <tr><td><a href="zones.html#zone-F" class="tag tag-zone" style="background:#1abc9c">F</a></td>
          <td>Fairbanks</td><td>Holliston, Milford</td></tr>
      <tr><td colspan="3" style="padding-top:10px"><em>Proposed: Holliston&rsquo;s other trail
          systems, not signed yet</em></td></tr>
      <tr><td><a href="zones.html#zone-H" class="tag tag-zone" style="background:#c49a0c">H</a></td>
          <td>Highland Town Forest (with Mellen Street, Poitras Memorial Land and the Daniels Property)</td><td>Holliston</td></tr>
      <tr><td><a href="zones.html#zone-M" class="tag tag-zone" style="background:#e84393">M</a></td>
          <td>Miller Hill</td><td>Holliston</td></tr>
      <tr><td><a href="zones.html#zone-W" class="tag tag-zone" style="background:#8d6e63">W</a></td>
          <td>Wenakeening Woods (with Idylbrook Conservation Land)</td><td>Holliston, Medway</td></tr>
    </tbody>
  </table>

  <h3>Sign Design</h3>
  <p>Each intersection would have a sign with the following elements:</p>
  <ul style="margin:8px 0 8px 20px">
    <li>A letter-number combination that uniquely identifies the intersection (e.g. A1, C14).
    The letter corresponds to the zone; lower numbers are generally closer to parking areas.</li>
    <li>The name of the town the intersection is in</li>
    <li>The name of the zone</li>
    <li>The town seal</li>
    <li>The logos of the organizations that hold a conservation restriction on the land
    the sign stands on, if any</li>
  </ul>
  <p><strong>A proven idea.</strong> The DCR&rsquo;s Blue Hills Reservation, south of Boston,
  uses a similar approach across its 125 miles of trail: six sections, a four-digit number at
  each marked intersection, and a first digit that tells you which section you&rsquo;re in
  (<a href="https://friendsofthebluehills.org/understanding-the-blue-hills-trail-number-system/">Friends
  of the Blue Hills explain it here</a>). We arrived at our design on our own, with one
  difference: Blue Hills numbers rise as you head north or east, while ours fall as you head
  toward a way out. Because their signs are already up, we&rsquo;ve also built
  <a href="bluehills/">our map for the Blue Hills</a>, a preview of how this map will work
  once our signs are in place.</p>
  <p style="margin-top:16px">Sample signs:</p>
  <div style="display:flex;gap:12px;flex-wrap:wrap;margin:12px 0">
    <img src="sign_samples/A7.png" alt="Sample sign A7: Holliston, Adams Town Forest" style="width:200px">
    <img src="sign_samples/B3.png" alt="Sample sign B3: Milford, Beaver Brook Woods" style="width:200px">
    <img src="sign_samples/C2.png" alt="Sample sign C2: Hopkinton, College Rock Park" style="width:200px">
    <img src="sign_samples/R5.png" alt="Sample sign R5: Holliston, Rocky Woods, with The Trustees and DCR logos" style="width:200px">
    <img src="sign_samples/N1.png" alt="Sample sign N1: Milford, NEMBA Land, with the NEMBA logo" style="width:200px">
    <img src="sign_samples/F4.png" alt="Sample sign F4: Holliston, Fairbanks, with The Trustees and DCR logos" style="width:200px">
  </div>

  <h3>Temporary Signs</h3>
  <p>Before any real signs go up, we&rsquo;ve put up temporary ones at intersections around
  the Adams Street Town Forest, to try the idea out on the trail. They&rsquo;re numbered from
  an earlier version of the plan. We&rsquo;ve renumbered the zone since, as the plan took
  shape, so most of them read differently from the map: the sign reading
  <span class="posted-tag">TEMP_EX_SIGN</span>, for instance, stands at the intersection the
  map calls TEMP_EX_MAP. TEMP_AT_JUNCTIONS If this plan is chosen, the real signs will match the map.</p>
  <p style="margin-top:10px">The map shows them, so you can find your way by either number:</p>
  <ul style="margin:8px 0 8px 20px">
    <li>Close in, a small white tag beside an intersection&rsquo;s dot shows what its temporary
    sign reads, like this: <span class="posted-tag">TEMP_EX_SIGN</span></li>
    <li>Tap the intersection, and its details say &ldquo;Sign now: TEMP_EX_SIGN&rdquo;.</li>
    <li>Out on the trail, the map says where you are by both: &ldquo;You are at TEMP_EX_MAP (its
    temporary sign reads TEMP_EX_SIGN)&rdquo;.</li>
  </ul>
  <p style="margin-top:10px">Each temporary sign, and the map&rsquo;s number for where it stands:</p>
  <div class="posted-list">TEMP_SIGNS</div>

ZONES_SECTION_END
  <h2>Entry Kiosks</h2>
  <p>Kiosks at major entry points will have a full map of the area, a description of the
  signage system, and descriptions and logos for all towns and organizations represented.
  Entry points include:</p>
  <ul style="margin:8px 0 8px 20px">
    <li>College Rock Park</li>
    <li>Adams Street Parking Lot</li>
    <li>Dunster Road Trailhead</li>
    <li>The "Milford Byway" connection to the Milford Rail Trail</li>
    <li>The "Chicken Run" connection to the Milford Rail Trail side path</li>
  </ul>

  <h2>Land Ownership</h2>
  <p>The Holliston land in the network is town-owned conservation land. Parts of it are also
  under conservation restrictions (CRs), which keep it protected permanently and are
  enforced by their holders:</p>
  <ul style="margin:8px 0 8px 20px">
    <li><strong>Adams Street Town Forest Additions</strong> &mdash; 85.6 acres added to the
    Town Forest in 2013, with a CR held by The Trustees of Reservations. The original
    Town Forest isn&rsquo;t under a CR.</li>
    <li><strong>Fairbanks</strong> &mdash; the 210-acre David Reed Fairbanks conservation
    area, with a CR co-held by The Trustees and DCR</li>
    <li><strong>Wenakeening Woods</strong> &mdash; 99 acres of the Upper Charles Conservation
    Land Trust&rsquo;s land, with a CR held by The Trustees</li>
  </ul>
  <p>See the <a href="owners.html">Owner Report</a> for the full breakdown of all public
  and private parcels the trail network crosses.</p>

  <h2>Contact</h2>
  <p>This project is led by the Holliston Town Forest Committee. If you have questions or
  comments, please email
  <a href="mailto:townforest@holliston.k12.ma.us">townforest@holliston.k12.ma.us</a>.</p>

  <h2>Data Sources</h2>
  <p>OpenStreetMap (trails), MassGIS (parcels), Holliston assessor records via Tyler/iasWorld
  (deed research).</p>
</div>
</body>
</html>"""

    pct = int(round(100 * public_count / total)) if total else 0
    i, j = html.index("ZONES_SECTION_START\n"), html.index("ZONES_SECTION_END\n")
    zones_sec = ('  <h2 id="zones-plan">The %s</h2>\n  <p class="subtitle">%s</p>\n' % (
        plans.ZONES, "An option for discussion. It matches the temporary signs, and it&rsquo;s the one on the interactive map you use in the field: its blazes are the ones on the ground today.") + html[i + len("ZONES_SECTION_START\n"):j])
    html = html[:i] + "PLAN_SECTIONS\n" + html[j + len("ZONES_SECTION_END\n"):]
    secs = [zones_sec, loops_section_html()]
    html = html.replace("PLAN_SECTIONS", "\n".join(secs if plans.is_current("ZONES") else secs[::-1]))
    html = html.replace("TWO_PLANS", two_plans_html(rows))
    i, j = html.index("PLAN_CARDS\n"), html.index("ZONES_CARDS_END\n")
    label = lambda which: '<div class="cards-label">The %s <span>(%s)</span></div>' % (
        plans.name(which), "on the interactive map" if plans.is_current(which) else plans.status(which))
    zones_cards = label("ZONES") + html[i + len("PLAN_CARDS\n"):j]
    loops_cards = label("LOOPS") + """<div class="cards">
  <div class="card">
    <h3>Plan Map</h3>
    <p>The loops, cross trails, connectors and spurs. Click any signpost to see its signs,
    owner, and the trails to the next posts.</p>
    <a class="btn" href="blaze_plan/">Open the Plan</a>
  </div>
  <div class="card">
    <h3>The Loops</h3>
    <p>A loop in each part of the forest, each its own color, and how the blazes and
    signposts work.</p>
    <a class="btn" href="#loops-plan">View the Loops</a>
  </div>
  <div class="card">
    <h3>Owner Report</h3>
    <p>All public and private landowners and which signposts and blazes fall on their
    parcels.</p>
    <a class="btn" href="blaze_plan/owners.html">View Owners</a>
  </div>
</div>
"""
    cards = [zones_cards, loops_cards]
    html = html[:i] + "".join(cards if plans.is_current("ZONES") else cards[::-1]) + html[j + len("ZONES_CARDS_END\n"):]
    html = html.replace("NAV_PLACEHOLDER", nav_html("home"))
    html = html.replace("TOTAL_COUNT", str(total))
    html = html.replace("OWNER_COUNT", str(len(owners)))
    html = html.replace("PUBLIC_PCT", str(pct))
    html = html.replace("PAGE_CSS", PAGE_CSS)
    # The example and the count, from the signs as they are now (numbers can change)
    ex = next(((sign, label) for sign, label, signed in posted if signed and sign != label), ("A3", "A5"))
    at_junctions = sum(1 for p in posted if not p[2])
    count = "One stands at a junction" if at_junctions == 1 else "%s stand at junctions" % (
        {2: "Two", 3: "Three", 4: "Four"}.get(at_junctions, str(at_junctions)))
    html = html.replace("TEMP_EX_SIGN", ex[0]).replace("TEMP_EX_MAP", ex[1])
    html = html.replace("TEMP_AT_JUNCTIONS", count + " the plan no longer gives a sign." if at_junctions else "")
    html = html.replace("TEMP_SIGNS", "".join(
        '<span class="posted-pair"><span class="posted-tag">%s</span> &rarr; %s</span>' % (
            sign, ('<a href="map.html?int=%s">%s</a>' % (label, label)) if signed else "a junction with no sign planned")
        for sign, label, signed in posted))

    with open(os.path.join(PROJ, "index.html"), "w", encoding="utf-8") as f:
        f.write(html)
    print("Wrote index.html")


def build_zones_page(rows):
    lines = ["""<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<link rel="icon" href="favicon.svg" type="image/svg+xml">
<link rel="icon" href="favicon.ico" sizes="48x48">
<link rel="apple-touch-icon" href="apple-touch-icon.png">
<link rel="manifest" href="manifest.webmanifest">
<meta name="theme-color" content="#2c3e50">
<title>Zone Report — Upper Charles Forest</title>
<style>""", PAGE_CSS, """</style>
</head>
<body>""", nav_html("zones"), """
<div class="container">
<h1>Zone Report</h1>
<p class="subtitle">Intersections grouped by zone, with owners combined within each zone.</p>
"""]

    for zone in ZONE_NAMES:
        zone_rows = [r for r in rows if r["zone"] == zone]
        color = ZONE_COLORS[zone]
        zname = ZONE_NAMES.get(zone, "")
        lines.append('<h2 id="zone-%s"><span class="tag tag-zone" style="background:%s">%s</span> %s &mdash; %d intersections</h2>'
                     % (zone, color, zone, zname, len(zone_rows)))
        lines.append('<table class="report"><thead><tr><th>Owner</th><th>Town</th><th>Intersections</th></tr></thead><tbody>')

        groups = OrderedDict()
        for r in zone_rows:
            key = (r["owner"], r["town"])
            groups.setdefault(key, []).append(r["label"])

        for (owner, town), labels in groups.items():
            lines.append('<tr><td>%s</td><td>%s</td><td>%s</td></tr>'
                         % (owner_link(owner), town, int_links_html(labels)))

        lines.append("</tbody></table>")

    lines.append("</div></body></html>")

    with open(os.path.join(PROJ, "zones.html"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    print("Wrote zones.html")


def build_owners_page(rows):
    owner_groups = OrderedDict()
    for r in rows:
        key = r["owner"]
        if key not in owner_groups:
            owner_groups[key] = {
                "owner": key,
                "towns": set(),
                "labels": [],
                "is_public": r["is_public"],
            }
        g = owner_groups[key]
        g["towns"].add(r["town"])
        g["labels"].append(r["label"])

    public = [g for g in owner_groups.values() if g["is_public"]]
    private = [g for g in owner_groups.values() if not g["is_public"]]

    public.sort(key=lambda g: (
        PUBLIC_ORDER.index(g["owner"]) if g["owner"] in PUBLIC_ORDER else 99,
    ))
    private.sort(key=lambda g: g["owner"])

    total_pub = sum(len(g["labels"]) for g in public)
    total_priv = sum(len(g["labels"]) for g in private)
    # the Blazed Loops Plan's posts on the same land, for its column (blaze_plan/plan.json):
    # all four of its areas, as its owner report (Jason, 2026-12-16)
    loops_by = defaultdict(int)
    try:
        plan = json.load(open(os.path.join(PROJ, "blaze_plan", "plan.json"), encoding="utf-8"))
        for view in ("forest", "M", "H", "W"):
            for p in plan.get(view, {}).get("posts", []):
                loops_by[p.get("owner")] += 1
                if p.get("cr"):
                    loops_by[p["cr"]] += 1
    except (OSError, ValueError, KeyError):
        pass

    def loops_link(name):
        n = loops_by.get(name, 0)
        return ('<a href="blaze_plan/owners.html#%s">%d post%s</a>' % (slugify(name), n, "" if n == 1 else "s")) if n else "none"

    lines = ["""<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<link rel="icon" href="favicon.svg" type="image/svg+xml">
<link rel="icon" href="favicon.ico" sizes="48x48">
<link rel="apple-touch-icon" href="apple-touch-icon.png">
<link rel="manifest" href="manifest.webmanifest">
<meta name="theme-color" content="#2c3e50">
<title>Owner Report — Upper Charles Forest</title>
<style>""", PAGE_CSS, """</style>
</head>
<body>""", nav_html("owners"), """
<div class="container">
<h1>Owner Report</h1>
<p class="subtitle">The """ + plans.ZONES + """ (""" + plans.status("ZONES") + """): TOTAL intersections across OWNER_CT owners. For the """ + plans.LOOPS + """,
see <a href="blaze_plan/owners.html">its owner report</a>; each owner here links to them there.</p>
"""]

    # The CRs: land still owned as listed below, with the holders' logos on its signs
    lines.append('<h2>Conservation Restrictions</h2>')
    lines.append('<p>A conservation restriction doesn&rsquo;t change who owns the land; the holders '
                 'enforce it. Signs on CR land carry the holders&rsquo; logos.</p>')
    lines.append('<table class="report"><thead><tr><th>Restriction</th><th>Held by</th><th>Intersections</th><th>%s</th></tr></thead><tbody>'
                 % plans.LOOPS)
    for name, cr in CRS.items():
        labels = [r["label"] for r in rows if r["cr"] == name]
        lines.append('<tr id="%s"><td><strong>%s</strong><br><span style="font-size:12px;color:#666">%s.<br>%s</span></td>'
                     '<td>%s</td><td>%s</td><td>%s</td></tr>' % (slugify(name), name, cr["land"][0].upper() + cr["land"][1:], cr["recorded"],
                                                      holders_text(name), int_links_html(labels), loops_link(name)))
    lines.append("</tbody></table>")

    lines.append('<div class="section-public">')
    lines.append('<h2>Public Parcels <span class="tag tag-public">%d intersections</span></h2>' % total_pub)
    lines.append('<table class="report"><thead><tr><th>Owner</th><th>Town</th><th>Intersections</th><th>%s</th></tr></thead><tbody>'
                 % plans.LOOPS)
    for g in public:
        town = ", ".join(sorted(g["towns"]))
        slug = slugify(g["owner"])
        zones_in = sorted(set(l[0] for l in g["labels"]))
        zone_tags = " ".join(zone_link(z) for z in zones_in)
        lines.append('<tr id="%s"><td><strong>%s</strong><br>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>'
                     % (slug, g["owner"], zone_tags, town, int_links_html(g["labels"]), loops_link(g["owner"])))
    lines.append("</tbody></table></div>")

    lines.append('<div class="section-private">')
    lines.append('<h2>Private Parcels <span class="tag tag-private">%d intersections</span></h2>' % total_priv)
    lines.append('<table class="report"><thead><tr><th>Owner</th><th>Town</th><th>Intersections</th><th>%s</th></tr></thead><tbody>'
                 % plans.LOOPS)
    for g in private:
        town = ", ".join(sorted(g["towns"]))
        slug = slugify(g["owner"])
        zones_in = sorted(set(l[0] for l in g["labels"]))
        zone_tags = " ".join(zone_link(z) for z in zones_in)
        lines.append('<tr id="%s"><td><strong>%s</strong><br>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>'
                     % (slug, g["owner"], zone_tags, town, int_links_html(g["labels"]), loops_link(g["owner"])))
    lines.append("</tbody></table></div>")

    lines.append("</div></body></html>")

    html = "\n".join(lines)
    html = html.replace("TOTAL", str(total_pub + total_priv))
    html = html.replace("OWNER_CT", str(len(public) + len(private)))

    with open(os.path.join(PROJ, "owners.html"), "w", encoding="utf-8") as f:
        f.write(html)
    print("Wrote owners.html")





def write_qr(url, path):
    """A QR code for url, as an SVG (the About page's, for the map). Without segno
    (pip install segno), the one there stays."""
    try:
        import segno
    except ImportError:
        print("  WARNING: no segno, so %s wasn't remade" % path)
        return
    segno.make(url, error="m").save(path, kind="svg", border=4, light="#fff", omitsize=True, xmldecl=False)


def blazes_to_meters(ints, trails):
    """trails_selected.geojson keeps each trail's blazes as runs from intersection to
    intersection along it, by the intersections' data numbers ("start" or "end" for a
    trail end with none): [color, from, to], and a direction if it's marked one way. So
    extending or trimming a trail, or renumbering, leaves them be. The app wants meters
    along the trail."""
    tim = build_trail_int_map(ints, trails)
    label_of = {f["properties"]["number"]: f["properties"]["label"] for f in ints["features"] if "number" in f["properties"]}
    for ti, f in enumerate(trails["features"]):
        runs = f["properties"].get("blazes")
        info = tim.get(ti)
        if not runs or not info:
            continue
        pos = {}
        for label, d in info["ints"]:
            pos.setdefault(label, []).append(d)

        def at(end):
            if end in ("start", "end"):
                return [0 if end == "start" else info["length"]]
            return pos.get(label_of.get(end), [])

        out = []
        for r in runs:
            a_s, b_s = at(r[1]), at(r[2])
            if not a_s or not b_s:
                print("  WARNING: %s's %s blaze runs from #%s to #%s, but %s isn't on it any more; left out" % (
                    f["properties"].get("name") or f["properties"]["id"], r[0], r[1], r[2], "#%s" % (r[1] if not a_s else r[2])))
                continue
            # (a loop can pass a sign twice: the nearest pair)
            a, b = min(((x, y) for x in a_s for y in b_s), key=lambda p: abs(p[1] - p[0]))
            way = r[3] if len(r) > 3 else None
            if a > b:
                a, b, way = b, a, (-way if way else way)
            out.append([r[0], a, b] + ([way] if way else []))
        f["properties"]["blazes"] = out


BRIDGES_JSON = os.path.join(PROJ, "bridges.json")
BRIDGE_SNAP_M = 20    # a report's ends must both be this close to the trail it's put on
                      # (Miller Hill's M13-J238 bridge is 16 m off our line)
BRIDGE_SAME_M = 3     # reports are one bridge where one's middle is on the other (this slack)
BRIDGE_POINT_M = 20   # a report with no length, this close to a measured one, is that one


def project_on(coords, lon, lat):
    """Where (lon, lat) is nearest trail line coords: (meters off, meters along), measured
    as the app does (dist_m)"""
    best, along = (float("inf"), 0.0), 0.0
    for (x0, y0), (x1, y1) in zip(coords, coords[1:]):
        dx, dy = (x1 - x0) * 82000, (y1 - y0) * 111000
        seg = math.hypot(dx, dy)
        t = 0.0 if seg == 0 else max(0.0, min(1.0, ((lon - x0) * 82000 * dx + (lat - y0) * 111000 * dy) / seg**2))
        off = math.hypot((lon - x0) * 82000 - t * dx, (lat - y0) * 111000 - t * dy)
        if off < best[0]:
            best = (off, along + t * seg)
        along += seg
    return best


def bridges_on_trails(trails):
    """Each trail's bridges from every report in bridges.json (all kept raw: each walk
    reports every bridge again). A report goes on the trail both its ends are nearest;
    reports on a trail that overlap are one bridge, its ends the median of theirs along
    the trail (so one bad reading doesn't move it). A report with no length (both ends
    taken at one spot: no_length) counts only where no measured one is near. Sets each
    trail's `bridges` (a report marked retired, its trail off the map, skipped) to [[from m, to m, feet or None, reports, last date, kind?], ...]
    (kind "stones" for stepping stones, "logs" a row of logs, from a report's kind; none for a
    bridge, and only reports of a kind are one, or those marked `same`); feet is
    the median of the reports' lengths (end to end, as walked), or of the lengths by eye
    (eye_ft) where the GPS can't measure one that short, and the stretch is at least that
    long, about its middle."""
    with open(BRIDGES_JSON, encoding="utf-8") as fh:
        reports = json.load(fh)["reports"]
    lines = [[c for part in (f["geometry"]["coordinates"] if f["geometry"]["type"] == "MultiLineString"
                             else [f["geometry"]["coordinates"]]) for c in part] for f in trails["features"]]
    placed = {}
    for r in reports:
        if r.get("retired"):
            continue                # its trail is off the map (kept as the walk's record)
        (la, lo), (lb, lob) = r["a"], r["b"]
        best = None
        for ti, coords in enumerate(lines):
            if trails["features"][ti]["properties"].get("road") or len(coords) < 2:
                continue
            (da, sa), (db, sb) = project_on(coords, lo, la), project_on(coords, lob, lb)
            if max(da, db) <= BRIDGE_SNAP_M and (best is None or max(da, db) < best[0]):
                best = (max(da, db), ti, min(sa, sb), max(sa, sb))
        if best is None:
            print("  WARNING: the bridge reported %s (%s) isn't on a trail; left off" % (r["where"], r["date"]))
            continue
        placed.setdefault(best[1], []).append({"s0": best[2], "s1": best[3], "point": bool(r.get("no_length")),
                                               "m": dist_m(lo, la, lob, lb), "r": r})
    n = 0
    for ti, rs in placed.items():
        groups = []
        for x in sorted((x for x in rs if not x["point"]), key=lambda x: x["s0"]):
            mid = (x["s0"] + x["s1"]) / 2
            # one crossing: reports of the same kind (stones, logs and a bridge can be back to back:
            # Middle Earth's, 2026-12-23) where one's middle is on another
            # (or reports marked the same: one bridge whose ends were taken differently, Jason)
            same = x["r"].get("same")
            g = next((g for g in groups if same and any(y["r"].get("same") == same for y in g)), None) or next(
                (g for g in groups if g[0]["r"].get("kind") == x["r"].get("kind") and any(
                                               y["s0"] - BRIDGE_SAME_M <= mid <= y["s1"] + BRIDGE_SAME_M or
                                               x["s0"] - BRIDGE_SAME_M <= (y["s0"] + y["s1"]) / 2 <= x["s1"] + BRIDGE_SAME_M
                                               for y in g)), None)
            if g is None:
                groups.append([x])
            else:
                g.append(x)
        for x in (x for x in rs if x["point"]):
            if not any(y["s0"] - BRIDGE_POINT_M <= x["s0"] <= y["s1"] + BRIDGE_POINT_M for g in groups for y in g):
                groups.append([x])
        out = []
        for g in groups:
            s0, s1 = statistics.median(y["s0"] for y in g), statistics.median(y["s1"] for y in g)
            eye = [y["r"]["eye_ft"] for y in g if y["r"].get("eye_ft")]
            walked = [y["m"] * 3.28084 for y in g if not y["point"]]
            feet = statistics.median(eye) if eye else statistics.median(walked) if walked else None
            if feet and s1 - s0 < feet / 3.28084:
                mid, half = (s0 + s1) / 2, feet / 3.28084 / 2
                s0, s1 = max(0.0, mid - half), mid + half
            kind = next((y["r"]["kind"] for y in g if y["r"].get("kind")), None)
            out.append([round(s0, 1), round(s1, 1), round(feet) if feet else None, len(g), max(y["r"]["date"] for y in g)] +
                       ([kind] if kind else []))
        trails["features"][ti]["properties"]["bridges"] = sorted(out)
        n += len(out)
    print("Bridges: %d, from %d reports" % (n, len(reports)))


SHARED_JSON = os.path.join(PROJ, "upper_charles.json")


def write_shared(ints, trails):
    """upper_charles.json: the signs and trails as this build has them, for other sites
    that show them (a NEMBA chapter's trail work app), so they always have our numbering
    and names. Version v: fields are added freely, never renamed or removed without a new v.
      signs   each sign: id (its data number: permanent, while labels can change until the
              signs are up), label, zone, lat, lon, entrance, and temporary: what the
              temporary sign standing there reads, where one does (POSTED_SIGNS)
      temporary_signs
              every temporary sign (Kevin, 2026-12-16: his app shows them): text (what it
              reads), id (the data number where it stands), sign (today's label there, or
              null at a junction the plan no longer signs), lat, lon; empty once the real
              signs are up
      trails  each trail: id (permanent: our reports carry it), our name, the signs along
              it in order, its blazes (key, from label, to label: "start"/"end" for a trail
              end), and its line [[lon, lat], ...]
    Leaves out junctions and everything else that's only for building (owners aren't in
    this data)."""
    signs = [f for f in ints["features"] if not f["properties"].get("no_sign")]
    label_of = {f["properties"]["number"]: f["properties"]["label"] for f in ints["features"]}
    signed = {f["properties"]["label"] for f in signs}
    tim = build_trail_int_map(ints, trails)
    blazes = region()["blazes"]
    out_trails = []
    for ti, f in enumerate(trails["features"]):
        p, g = f["properties"], f["geometry"]
        lines = g["coordinates"] if g["type"] == "MultiLineString" else [g["coordinates"]]
        out_trails.append({
            "id": p["id"], "name": p.get("pdf_name") or p.get("name") or "",
            "signs": [lbl for lbl, _ in tim.get(ti, {"ints": []})["ints"] if lbl in signed],
            "blazes": [{"key": r[0], "name": blazes[r[0]]["name"] if r[0] in blazes else r[0],
                        "from": label_of.get(r[1], r[1]), "to": label_of.get(r[2], r[2])}
                       for r in p.get("blazes", [])],
            "line": [[round(c[0], 6), round(c[1], 6)] for line in lines for c in line]})
    data = {
        "v": 1, "area": "Upper Charles Forest", "map": SITE + "map.html",
        "updated": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "zones": {z: ZONE_NAMES[z] for z in sorted(ZONE_NAMES)},
        "signs": [{"id": f["properties"]["number"], "label": f["properties"]["label"], "zone": f["properties"]["zone"],
                   "lat": round(f["geometry"]["coordinates"][1], 6), "lon": round(f["geometry"]["coordinates"][0], 6),
                   "entrance": bool(f["properties"].get("entry")),
                   **({"temporary": f["properties"]["posted_sign"]} if f["properties"].get("posted_sign") else {})}
                  for f in signs],
        "temporary_signs": [{"text": f["properties"]["posted_sign"], "id": f["properties"]["number"],
                             "sign": None if f["properties"].get("no_sign") else f["properties"]["label"],
                             "lat": round(f["geometry"]["coordinates"][1], 6),
                             "lon": round(f["geometry"]["coordinates"][0], 6)}
                            for f in sorted((f for f in ints["features"] if f["properties"].get("posted_sign")),
                                            key=lambda f: f["properties"]["number"])],
        "trails": out_trails,
    }
    with open(SHARED_JSON, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(data, fh, separators=(",", ":"))
        fh.write("\n")
    print("Wrote upper_charles.json (%d signs, %d temporary, %d trails)" % (
        len(data["signs"]), len(data["temporary_signs"]), len(out_trails)))


# ---------------------------------------------------------------------------

def main():
    ints, trails, rows = load_and_process()
    print("Processed %d intersections" % len(rows))
    here = {f["properties"].get("number"): f for f in ints["features"]}
    for n, text in POSTED_SIGNS.items():
        if n in here:
            here[n]["properties"]["posted_sign"] = text
        else:
            print("  WARNING: the temporary sign %s stands at data #%d, which isn't in the data any more" % (text, n))

    # (in the order the signs read: A1, A2, A2a, A3, ...)
    order = lambda t: (int("".join(c for c in t[1:] if c.isdigit())), t)
    build_landing(rows, [(text, here[n]["properties"]["label"], not here[n]["properties"].get("no_sign"))
                         for n, text in sorted(POSTED_SIGNS.items(), key=lambda kv: order(kv[1])) if n in here])
    write_qr(SITE + "map.html", os.path.join(PROJ, "qr.svg"))
    write_shared(ints, trails)
    # Most lines are Trailforks GPS tracks, a point every dozen meters or so: drawn as
    # curves through those points, not zigzags (before anything measures along them)
    print("Trails drawn as curves (lines move at most %.1f m)" % curve_trails(trails))
    blazes_to_meters(ints, trails)
    bridges_on_trails(trails)
    # The printable maps, a kiosk poster and two tabloids, one of them the Blazed Loops
    # Plan (pdf_map.py; it needs pymupdf)
    try:
        import pdf_map
    except ImportError as e:
        print("  PDF maps not made (%s)" % e)
    else:
        pdf_map.build(ints, trails, region(), PROJ)
    build_map_page(ints, trails, region(), PROJ)
    build_zones_page(rows)
    build_owners_page(rows)
    build_reports_page(os.path.join(PROJ, "reports.html"), title="Reports — Upper Charles Forest", css=PAGE_CSS,
                       nav=nav_html("reports"), storage_prefix=region()["storagePrefix"],
                       email=region()["report"]["email"], name=region()["report"]["name"],
                       blazes=region()["blazes"], checks=sign_checks(),
                       checks_intro="Signs to check on the next walk, nearest first. On the map, they have a ? badge.")


if __name__ == "__main__":
    main()
