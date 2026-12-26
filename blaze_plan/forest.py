"""The forest design (design.json) as routes with names and colors in the proposed
vocabulary, and its sign plan. Usage: forest.py heat.pkl design.json OUT.json

Vocabulary: a main loop per area, each its own color (solid rectangle blazes); cross
trails, more trails within a loop's area (white where it has one), and extensions, those
that are detours, at least twice the other way round (blazed alike); connectors, joining the
areas to one another, not necessarily at the loops, two diamonds one above the other in
the colors of the areas at its ends (on top the one you're headed to, so from the other way
they're the other way up); spurs, from a way in to its loop, the loop's color both ways
(dots).
"""
import json
import sys

from net import Net
import signplan
from alike import alike

# The loops' colors (Jason, 2026-12-16): from DCR's five, as on the ground in the Fells and
# the Blue Hills, and purple (red, orange, yellow, green, blue, purple; no black or pink).
# Ranked over every assignment by how alike the colors of each two linked lines (a
# connector or trail between them) look, for normal vision and for red-green and
# blue-yellow color blindness (CIEDE2000, Machado 2009). The Middle and Adams Loops each
# their own color; a color shared only by one northern line (the Main Trail, Fairbanks,
# Rocky Woods) and one southern (Beaver Brook, College Rock): Fairbanks and Beaver Brook
# yellow, 1.1 km apart, Rocky Woods and College Rock purple, 1.3 km. No loop orange (too
# like red, yellow and green). The most alike linked pair: the Main Trail and Fairbanks,
# green and yellow. Purple and blue look alike with red-green color blindness: Adams' blue
# links to neither purple loop
LOOPS = {"C": ("College Rock Loop", "#8c3cc8", "purple"), "A": ("Adams Loop", "#1e6fd9", "blue"),
         "B": ("Beaver Brook Loop", "#f2c200", "yellow"), "F": ("Fairbanks Loop", "#f2c200", "yellow"),
         "R": ("Rocky Woods Loop", "#8c3cc8", "purple"), "N": ("NEMBA Loop", "#8c3cc8", "purple"),
         "A2": ("Middle Loop", "#d62828", "red")}
MAIN_COLOR, MAIN_BLAZE = "#1f9e4a", "green"     # the Main Trail
# No black (Jason, 2026-12-11: hard to see on the trees); where that leaves too few, two share
CUT_COLORS = [("white", "#ffffff"), ("yellow", "#f2c200"), ("blue", "#1e6fd9"),
              ("green", "#1f9e4a"), ("red", "#d62828"), ("orange", "#f07800"),
              ("purple", "#8c3cc8")]   # white, DCR's five and purple (2026-12-16)
NEAR_M = 400
MEET_M = 15             # lines this close meet: their colors are seen together
# The ways in, by data number
WAYS_IN = {41: "College Rock Park Parking", 361: "Adams Street Parking", 360: "Dunster Road Parking",
           127: "Upper Charles Rail Trail", 362: "Upper Charles Rail Trail", 220: "Adams Street",
           433: "Rail Trail Parking (Route 85)"}
ADAMS_ST, COLLEGE_ROCK, DUNSTER = 361, 41, 360
# Arrows by hand (Jason, 2026-12-12), {post: {the next intersection that way: arrow}}, by
# data number: at numbered post 5 (west of its junction), the blue cross trail is ahead
# At F2 (numbered post 3), the Center Cross Trail behind you, down then left (Jason,
# 2026-12-15: an L, not a diagonal), the East Cross Trail straight down; and at C8 the
# Beaver Brook North Cross Trail, down then left, where it leaves the connector 12 m behind you
# (by the junction it leaves: a post standing for two has both's)
ARROWS_BY_HAND = {239: {477: "ahead"}, 180: {448: "back>left"}, 650: {12: "back>left"}}
# Which way you face reading a numbered post, by hand where it isn't toward its side
# (post_dir): post 2 at A6 stands north of its junction, read facing south
FACING_BY_HAND = {204: "S"}


# Each signpost's number: its loop's letter and a number (Jason, 2026-12-10: like today's
# zones). The Middle Loop is D (Jason, 2026-12-12: A B C D while it has no better name).
LETTERS = {"C": "C", "A": "A", "B": "B", "F": "F", "R": "R", "A2": "D"}
LOOP_ORDER = ["C", "A", "B", "F", "R", "A2"]   # a post where loops meet takes the first of them
# Numbered counterclockwise round the loop, not clockwise (Jason, 2026-12-12)
COUNTERCLOCKWISE = {"F"}
# The names of a loop's cross trails and extensions where it has more than one of a kind
# (Jason, 2026-12-14): by direction, not the trail's name but where no direction reads well;
# the loop's name left off. By the data numbers of the trail's two ends
CUT_NAMES = {(121, 124): "Holliston Highway", (46, 55): "East Cross Trail",
             (18, 19): "North Extension",
             # Beaver Brook (Jason, 2026-12-16: Krusher a cross trail, not an extension)
             (11, 650): "North Cross Trail", (12, 137): "South Cross Trail",
             # and Log Run, a connector till the loop took Gulley (Jason, 2026-12-21)
             (113, 454): "Center Cross Trail",
             # Adams (Jason, 2026-12-15: the loop takes the old Southeast Extension): Sudden Impact
             (122, 208): "Southeast Cross Trail",
             (64, 65): "West Cross Trail", (67, 180): "Center Cross Trail",
             (180, 181): "East Cross Trail", (134, 239): "South Cross Trail",
             # Rocky Woods (Jason, 2026-12-15: the loop changed): its old stretch from R3, and The Gigg
             (200, 458): "West Cross Trail", (110, 184): "East Cross Trail"}


EXTENSION_AT = 2        # an extension: at least this many times the other way round


def name_connectors(net, routes):
    """Connectors between the same two areas told apart by direction (Jason, 2026-12-14):
    West and East, or West, Center and East, by how far east each lies, the word before
    "Connector" ("Beaver Brook–College Rock East Connector")"""
    words = {2: ("West", "East"), 3: ("West", "Center", "East")}
    conns = [r for r in routes if r["kind"] == "connector"]
    for name in {r["name"] for r in conns}:
        same = [r for r in conns if r["name"] == name]
        if len(same) == 1:
            continue
        assert len(same) in words, ("too many connectors one name", name, len(same))
        east = lambda r: sum(x for e in r["edges"] for x in net.edges[e]["xy"][:, 0]) / sum(len(net.edges[e]["xy"]) for e in r["edges"])
        for w, r in zip(words[len(same)], sorted(same, key=east)):
            r["name"] = name.replace(" Connector", " %s Connector" % w)


def name_cuts(net, routes):
    """Each cross trail a cross trail or an extension (role): an extension a detour, at least
    EXTENSION_AT times the other way between its ends on the blazed trails, its own left
    out; else a cross trail (Jason, 2026-12-16: not just shorter or longer; Beaver Brook's
    Krusher, 782 m to 748, is a cross trail). Named "<Loop> Cross Trail" or "<Loop>
    Extension" where its loop has one of the kind, else from CUT_NAMES"""
    blazed = {e for r in routes for e in r["edges"]}
    cuts = [r for r in routes if r["kind"] == "cut"]
    for r in cuts:
        walk = net.node_walk(r["edges"])
        a, b = walk[0], walk[-1]
        dist, _ = net.dijkstra(a, net.L, allowed=blazed - set(r["edges"]), target=b)
        r["role"] = "cross" if b in dist and net.length(r["edges"]) < EXTENSION_AT * dist[b] else "extension"
        r["ends_at"] = frozenset((a, b))
    for r in cuts:
        same = [c for c in cuts if c["area"] == r["area"] and c["role"] == r["role"]]
        if len(same) == 1:
            r["name"] = LOOPS[r["area"]][0].replace(" Loop", "") + (" Cross Trail" if r["role"] == "cross" else " Extension")
        elif r["ends_at"] in {frozenset(k) for k in CUT_NAMES}:
            r["name"] = next(v for k, v in CUT_NAMES.items() if frozenset(k) == r["ends_at"])
        else:
            print("  WARNING: no name for the %s %s (ends %s): add it to CUT_NAMES" % (r["role"], r["name"], sorted(r["ends_at"], key=str)))
        # the full name, for the map and the lists: the loop's name too, where it isn't in it
        # (a trail's own name, Holliston Highway, stands alone)
        base = LOOPS[r["area"]][0].replace(" Loop", "")
        r["full"] = (r["name"] if r["name"].startswith(base) or not r["name"].endswith(("Cross Trail", "Extension"))
                     else base + " " + r["name"])
    for z in {r["area"] for r in cuts}:
        names = [r["name"] for r in cuts if r["area"] == z]
        assert len(names) == len(set(names)), ("two trails one name", z, names)
    fulls = [r["full"] for r in cuts]
    assert len(fulls) == len(set(fulls)), fulls
    for r in cuts:
        del r["ends_at"]


def number_posts(net, posts, routes, d):
    """Number the posts: a post on a loop takes that loop's letter (where two meet, the first
    in LOOP_ORDER), numbered round the loop clockwise (COUNTERCLOCKWISE: the other way) from
    the post nearest its way in off the loop, which comes first, as today's entrances are 1
    (with none, from the post nearest a way in); a post
    on a cross trail, its loop's; any other (connectors, the Main Trail, ways in), the
    nearest loop's by the trails. Those off the loop are numbered after the loop's own,
    nearest the loop first."""
    from design_more import loop_order
    from design import ring_xy
    import numpy as np
    on_loop = {}
    for z in LOOP_ORDER:
        for e in d["loops"].get(z, []):
            for n in (net.edges[e]["u"], net.edges[e]["v"]):
                if n in posts:
                    on_loop.setdefault(n, z)
    cut_of = {}
    for r in routes:
        if r["kind"] == "cut":
            for n in net.node_walk(r["edges"]) or []:
                if n in posts:
                    cut_of.setdefault(n, r["area"])
    near = {}
    for z in LOOP_ORDER:
        if z in d["loops"]:
            nodes = {n for e in d["loops"][z] for n in (net.edges[e]["u"], net.edges[e]["v"])}
            near[z], _ = net.dijkstra(nodes, net.L)
    entries = [k for k, nd in net.nodes.items() if nd.get("entry")]
    to_entry, _ = net.dijkstra(set(entries), net.L)
    groups = {z: [] for z in near}
    for n in posts:
        if n in on_loop:
            continue
        z = cut_of.get(n) or min(near, key=lambda z: near[z].get(n, 9e9))
        groups[z].append((near[z].get(n, 9e9), str(n), n))
    for z in near:
        order, at, Ltot = loop_order(net, d["loops"][z])
        ring = ring_xy(net, d["loops"][z])
        x, y = ring[:, 0], ring[:, 1]
        if (np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1)) > 0) != (z in COUNTERCLOCKWISE):
            order = order[::-1]                       # the other way round as walked: turn it round
        off = [n for _, _, n in sorted(groups[z])]
        ways_in = [n for n in off if net.nodes[n].get("entry")]        # a way in off the loop: its 1, as today
        mine = [n for n in order if on_loop.get(n) == z]
        if mine:
            # from the loop post nearest its 1 (Jason, 2026-12-12: C2 next to C1), else nearest a way in
            dist = net.dijkstra({ways_in[0]}, net.L)[0] if ways_in else to_entry
            start = min(range(len(mine)), key=lambda i: dist.get(mine[i], 9e9))
            mine = mine[start:] + mine[:start]
        seq = ways_in + mine + [n for n in off if n not in ways_in]
        for i, n in enumerate(seq, 1):
            posts[n]["id"] = "%s%d" % (LETTERS[z], i)
    missing = [n for n in posts if "id" not in posts[n]]
    if missing:
        print("  posts with no number: %s" % missing)


def regroup_cuts(net, paths, loop_nodes):
    """One loop's cross trails, the same trails regrouped so a named trail is in one of them:
    its edges joined by name first, then two pieces ending at the same junction off the loop
    (and nothing else ending there) joined into one. Each comes back as edges in walk order."""
    if len(paths) < 2:
        return paths
    E = [e for p in paths for e in p]
    chains = [{"edges": [e], "a": net.edges[e]["u"], "b": net.edges[e]["v"]} for e in E]

    def end_name(c, n):
        e = c["edges"][0] if c["a"] == n else c["edges"][-1]
        return net.edges[e]["name"]

    def join(c, d_, n):
        """c and d_ end at n: one chain, c's other end first"""
        ce = c["edges"] if c["b"] == n else c["edges"][::-1]
        ca = c["a"] if c["b"] == n else c["b"]
        de = d_["edges"] if d_["a"] == n else d_["edges"][::-1]
        db = d_["b"] if d_["a"] == n else d_["a"]
        return {"edges": ce + de, "a": ca, "b": db}

    def merge(rule):
        changed = True
        while changed:
            changed = False
            ends = {}
            for c in chains:
                for n in (c["a"], c["b"]):
                    ends.setdefault(n, []).append(c)
            for n, cs in ends.items():
                if n in loop_nodes:
                    continue
                pair = rule(n, cs)
                if pair and pair[0] is not pair[1]:
                    c, d_ = pair
                    chains.remove(c)
                    chains.remove(d_)
                    chains.append(join(c, d_, n))
                    changed = True
                    break

    def same_name(n, cs):
        for i, c in enumerate(cs):
            for d_ in cs[i + 1:]:
                if end_name(c, n) and end_name(c, n) == end_name(d_, n):
                    return c, d_
        return None
    merge(same_name)
    merge(lambda n, cs: (cs[0], cs[1]) if len(cs) == 2 else None)
    order = {e: i for i, e in enumerate(E)}
    return [c["edges"] for c in sorted(chains, key=lambda c: min(order[e] for e in c["edges"]))]


def extend_connectors(net, d, loop_nodes_of):
    """A connector that ends on a cross trail, where its trail goes on along the cross trail
    to the loop the connector leads to: the connector goes on to the loop, and the cross
    trail gives up that stretch (none left: it's gone). Returns the cuts and connectors."""
    cuts = {z: [list(p) for p in ps] for z, ps in d["cuts"].items()}
    conns = [dict(c, edges=list(c["edges"])) for c in d["connectors"]]
    on_loop = set().union(*(loop_nodes_of(z) for z in d["loops"]))
    for c in conns:
        for at_end in (0, -1):
            walk = net.node_walk(c["edges"]) if c["edges"] else None
            if not walk or walk[at_end] in on_loop:
                continue
            n = walk[at_end]
            last = c["edges"][0] if at_end == 0 else c["edges"][-1]
            name = net.edges[last]["name"]
            if not name:
                continue
            for z, paths in cuts.items():
                if z not in c["ends"]:
                    continue
                for p in paths:
                    w = net.node_walk(p)
                    if not w or n not in w:
                        continue
                    i = w.index(n)
                    for side in (w[i:], w[:i + 1][::-1]):          # n on to one end of the cross trail
                        stretch = [next(e for e in p if {net.edges[e]["u"], net.edges[e]["v"]} == {a, b})
                                   for a, b in zip(side, side[1:])]
                        if stretch and side[-1] in loop_nodes_of(z) and all(net.edges[e]["name"] == name for e in stretch):
                            c["edges"] = (stretch[::-1] + c["edges"]) if at_end == 0 else (c["edges"] + stretch)
                            p[:] = [e for e in p if e not in stretch]
                            c["through"] = "%s (%d m)" % (name, round(sum(net.L[e] for e in stretch)))
                            break
                    if c.get("through"):
                        break
                cuts[z] = [q for q in paths if q]
                if c.get("through"):
                    break
    for z in cuts:                                   # what's left of a cross trail, in walk order
        cuts[z] = [walk_order(net, q) for q in cuts[z]]
    return cuts, conns


def walk_order(net, eids):
    """Edges in the order of a walk along them"""
    w = net.node_walk(eids)
    if not w:
        return eids
    return [next(e for e in eids if {net.edges[e]["u"], net.edges[e]["v"]} == {a, b}) for a, b in zip(w, w[1:])]


def cut_colors(pts, near, meets):
    """One loop's cross trails' colors (Jason, 2026-12-16): each its own, none the color of a
    line it meets (meets[i]); then the fewest the color of a line near it (near[i], within
    NEAR_M); then the least alike to the lines each meets and to each other where they meet,
    as the loops' colors were chosen; then the earliest in CUT_COLORS (white first). Where
    there are too few colors for that, the fewest sharing, those that do as far apart as can
    be"""
    from itertools import combinations, product
    from scipy.spatial import cKDTree
    gap = {(i, j): cKDTree(pts[i]).query(pts[j])[0].min() for i, j in combinations(range(len(pts)), 2)}
    rank = {h: k for k, (b, h) in enumerate(CUT_COLORS)}
    ok = [[h for b, h in CUT_COLORS if h not in m] or ["#ffffff"] for m in meets]

    def score(cs):
        shared = [gap[i, j] for i, j in gap if cs[i] == cs[j]]
        look = (sum(alike(c, m) for c, ms in zip(cs, meets) for m in ms)
                + sum(alike(cs[i], cs[j]) for (i, j), g in gap.items() if g <= MEET_M and cs[i] != cs[j]))
        return (len(shared), -min(shared, default=9e9), sum(c in n for c, n in zip(cs, near)), round(look, 2),
                sum(rank.get(h, 99) for h in cs))
    return list(min(product(*ok), key=score))


def main(heat, design, out):
    net = Net(heat)
    d = json.load(open(design))
    routes = []
    ends = {}
    for z, eids in d["loops"].items():
        name, color, blaze = LOOPS[z]
        nodes = sorted({n for e in eids for n in (net.edges[e]["u"], net.edges[e]["v"])}, key=str)
        ends[z] = {"name": name, "color": color, "nodes": nodes}
        routes.append({"key": "loop:" + z, "name": name, "kind": "loop", "color": color, "blaze": blaze, "edges": eids, "area": z})
    if d.get("main"):
        nodes = sorted({n for e in d["main"] for n in (net.edges[e]["u"], net.edges[e]["v"])}, key=str)
        ends["NM"] = {"name": "The Main Trail", "color": MAIN_COLOR, "nodes": nodes}
        routes.append({"key": "trail:NM", "name": "The Main Trail", "kind": "trail", "color": MAIN_COLOR,
                       "blaze": MAIN_BLAZE, "edges": d["main"], "area": "NM"})
    # Cross trails: white where a loop has one; where it has more, each its own color (Jason,
    # 2026-12-11: two white Fairbanks cross trails 38 m apart; 2026-12-16: no color used twice
    # in a loop), none the color of a line it meets, the fewest the color of a loop, connector
    # or other cross trail near it (within NEAR_M), the least alike to what it meets (cut_colors)
    from scipy.spatial import cKDTree
    import numpy as np
    # Named trails kept whole (Jason, 2026-12-11): a loop's cross trails regrouped by name,
    # then connectors carried on through a cross trail where their trail goes on to the loop
    loop_nodes_of = lambda z: {n for e in d["loops"].get(z, []) for n in (net.edges[e]["u"], net.edges[e]["v"])}
    d = dict(d, cuts={z: regroup_cuts(net, p, loop_nodes_of(z)) for z, p in d["cuts"].items()})
    d["cuts"], d["connectors"] = extend_connectors(net, d, loop_nodes_of)
    pts_of = lambda eids: np.vstack([net.edges[e]["xy"] for e in eids])
    colored = [(routes[i]["color"], cKDTree(pts_of(r["edges"]))) for i, r in enumerate(routes)]
    for c in d["connectors"]:                       # a connector's diamonds: its ends' loops' colors
        for end in c["ends"]:
            col = LOOPS[end][1] if end in LOOPS else MAIN_COLOR if end == "NM" else None
            if col and c["edges"]:
                colored.append((col, cKDTree(pts_of(c["edges"]))))
    blaze_of = {h: b for b, h in CUT_COLORS}
    for z, paths in d["cuts"].items():
        if not paths:
            continue
        pts = [pts_of(p) for p in paths]
        near = [{c for c, tree in colored if tree.query(P, distance_upper_bound=NEAR_M)[0].min() < NEAR_M} for P in pts]
        meets = [{c for c, tree in colored if tree.query(P, distance_upper_bound=MEET_M)[0].min() <= MEET_M} for P in pts]
        colors = cut_colors(pts, near, meets)
        base = LOOPS[z][0].replace(" Loop", "")
        for i, (p, P, hexc) in enumerate(zip(paths, pts, colors)):
            name = base + " Cross Trail" + (" %d" % (i + 1) if len(paths) > 1 else "")
            colored.append((hexc, cKDTree(P)))
            routes.append({"key": "cut:%s:%d" % (z, i), "name": name, "kind": "cut", "color": hexc,
                           "blaze": blaze_of.get(hexc, "white"), "edges": p, "area": z})
    for c in d["connectors"]:
        if not c["edges"]:
            continue                                # loops that touch: no trail between them
        a, b = c["ends"]
        if a.startswith("in:"):
            n = int(a[3:])
            ea = {"name": WAYS_IN.get(n, str(n)), "color": None, "nodes": [n]}
            # the entrance end: the connector's node nearest the entrance
        else:
            ea = ends[a]
        eb = ends.get(b) or {"name": b, "color": None, "nodes": []}
        if a.startswith("in:"):
            walk = net.node_walk(c["edges"]) or []
            if walk and walk[0] != ea["nodes"][0] and walk[-1] != ea["nodes"][0]:
                # the way in starts off the trails' end: count its first node as the entrance end
                ea = dict(ea, nodes=[walk[0] if walk[-1] in eb["nodes"] else walk[-1]] + ea["nodes"])
        if a.startswith("in:"):
            # a spur (Jason, 2026-12-11): from a way in to its loop, the loop's color both
            # ways, as dots
            routes.append({"key": "spur:%s-%s:%d" % (a[3:], b, len(routes)), "name": "%s to %s" % (ea["name"], eb["name"]),
                           "kind": "spur", "color": eb["color"],
                           "blaze": (LOOPS[b][2] if b in LOOPS else MAIN_BLAZE) + " dots", "edges": c["edges"], "ends": (ea, eb)})
            continue
        # named by its ends, in alphabetical order with a dash, no direction in it: "Beaver
        # Brook–College Rock Connector" (Jason, 2026-12-14); its blades, where it leads (To
        # College Rock Loop: signplan.py), or just the two areas, "Beaver Brook–College Rock"
        short = lambda n: n.removeprefix("The ").removesuffix(" Loop")
        pair = "–".join(sorted((short(ea["name"]), short(eb["name"]))))
        routes.append({"key": "conn:%s-%s:%d" % (a, b, len(routes)), "name": pair + " Connector", "blade": pair, "kind": "connector",
                       "color": None, "edges": c["edges"], "ends": (ea, eb)})
    rail_nodes = {n for e in net.edges if e["rail"] for n in (e["u"], e["v"])}
    # Wayfinding (Jason, 2026-12-10): a blade to a way out where you'd decide on it, where
    # the way there leaves each loop (signplan's "exits"); none to Route 85's rail trail
    # parking: its way is the rail trail's
    dests = [{"name": "Adams Street Parking", "nodes": [ADAMS_ST], "exits": True, "kind": "parking"},
             {"name": "College Rock Park Parking", "nodes": [COLLEGE_ROCK], "exits": True, "kind": "parking"},
             {"name": "Dunster Road Parking", "nodes": [DUNSTER], "exits": True, "kind": "parking"},
             {"name": "To Upper Charles Rail Trail", "nodes": sorted(rail_nodes, key=str), "exits": True,
              "kind": "rail"}]
    # The numbered posts (Jason, 2026-12-12): a plan post where one stands could carry its
    # signs, read standing at the junction facing the post (its side: post_dir)
    side = {"N": 0, "NE": 45, "E": 90, "SE": 135, "S": 180, "SW": 225, "W": 270, "NW": 315}
    faces = {n: side[v["props"]["post_dir"]] for n, v in net.nodes.items()
             if v.get("props", {}).get("post") and v["props"].get("post_dir") in side}
    faces.update({n: side[s] for n, s in FACING_BY_HAND.items()})
    # arrows by hand, where the ground knows better than the trail lines: {post: {the next
    # intersection that way: arrow}}, by data number
    hand = {n: {eid: arrow for eid, m in net.adj[n] for to, arrow in tos.items() if m == to}
            for n, tos in ARROWS_BY_HAND.items()}
    for n, tos in ARROWS_BY_HAND.items():
        assert len(hand[n]) == len(tos), ("ARROWS_BY_HAND: no such trail", n, tos)
    name_cuts(net, routes)
    name_connectors(net, routes)
    # junctions within 40 m on the blazed trails one post (Jason, 2026-12-15: Grand Junction,
    # F5-F6-F7, at F6; and R4-R5 as numbered then)
    # and Dunster Road and Adams Street Parking on one blade where they point the same way
    # (Jason, 2026-12-15)
    p = signplan.plan(net, routes, dests, faces=faces, hand=hand, one_post_m=40,
                      together={("Adams Street Parking", "Dunster Road Parking"): "Dunster and Adams Parking"})
    for n, v in p.items():
        texts = [b["text"] for b in v["blades"]]
        assert len(texts) == len(set(texts)), ("two blades alike", n, texts)
    number_posts(net, p, routes, d)
    for c in d["connectors"]:
        if c.get("through"):
            print("  connector through a cross trail: %s" % c["through"])
    print("forest: %d routes, %d posts, %d blades" % (len(routes), len(p), sum(len(v["blades"]) for v in p.values())))
    for n, v in sorted(p.items(), key=lambda kv: str(net.nodes[kv[0]].get("sign") or kv[0]))[:12]:
        lab = net.nodes[n].get("sign") or ("J%s" % n)
        print("   %-5s %s" % (lab, " | ".join(signplan.blade_text(b) for b in v["blades"])))
    for r in routes:
        if "ends" in r:
            r["ends"] = [{k: v for k, v in e.items() if k != "nodes"} for e in r["ends"]]
    json.dump({"routes": routes, "posts": {str(k): v for k, v in p.items()}}, open(out, "w", encoding="utf-8"),
              ensure_ascii=False)


if __name__ == "__main__":
    main(*sys.argv[1:4])
