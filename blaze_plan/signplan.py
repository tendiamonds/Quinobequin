"""Wenakeening-style sign plans: at each post, a blade per blazed trail (its name, a disc
in its color, its arrows) and wayfinding blades (to parking, to the rail trail).

routes: [{"key", "name", "kind": loop|cut|connector|trail, "color", "edges": [...],
          "ends": (route key or destination name at one end, at the other)  (connectors)}]
dests: [{"name", "nodes": [...], "max_m"}]   (where wayfinding blades point)
    With "exits", a destination's blades are only where you'd decide to head for it: on
    each loop (and main trail), the post where the way there leaves it (its post nearest
    the destination by the trails), if within EXIT_M. For its own loop, that's where its
    way in meets the loop. Without, each post points to the nearest of each kind within max_m.
"""
import itertools
import math
from collections import defaultdict


def bearing_from(net, eid, n, look=25.0):
    """Which way an edge leaves node n (degrees, 0 = north, clockwise)"""
    e = net.edges[eid]
    p = e["xy"] if e["u"] == n else e["xy"][::-1]
    d = 0.0
    q = p[-1]
    for a, b in zip(p[:-1], p[1:]):
        d += math.hypot(*(b - a))
        if d >= look:
            q = b
            break
    v = q - p[0]
    return math.degrees(math.atan2(v[0], v[1])) % 360


ARROW = {"ahead": "↑", "left": "←", "right": "→", "back": "↓",
         "ahead-left": "↖", "ahead-right": "↗", "back-left": "↙", "back-right": "↘",
         # bent: along to a junction that way, then up or down (drawn as an L on the page)
         "left>ahead": "←↑", "left>back": "←↓", "right>ahead": "→↑", "right>back": "→↓",
         # or up or down first, then that way (by hand: F2, C8)
         "ahead>left": "↑←", "back>left": "↓←", "ahead>right": "↑→", "back>right": "↓→"}
ARROW_ORDER = ["left>ahead", "left>back", "ahead>left", "back>left", "left", "ahead-left", "back-left", "ahead",
               "back", "ahead-right", "right", "back-right", "ahead>right", "back>right", "right>ahead", "right>back"]

CENTER = {"ahead": 0, "ahead-right": 45, "right": 90, "back-right": 135, "back": 180,
          "back-left": 225, "left": 270, "ahead-left": 315}
FOUR = ["ahead", "right", "back", "left"]
WORST_DEG = 70      # a straight arrow no further than this off its trail; past it, a diagonal


def warp(rel):
    """rel in a space where 35 and 145 degrees fall on the 45s: alone, a trail is ahead (or
    back) within 35 degrees of it, else right or left"""
    r = (rel + 180) % 360 - 180
    s, r = (1 if r >= 0 else -1), abs(r)
    w = r * 45 / 35 if r <= 35 else 45 + (r - 35) * 90 / 110 if r <= 145 else 135 + (r - 145) * 45 / 35
    return (s * w) % 360


def off(deg, arrow):
    return abs((deg - CENTER[arrow] + 180) % 360 - 180)


def best(ways, options, taken):
    """The trails' arrows, one each, none the same and none taken: the least total cost, by
    trying them all (a post has a few trails). options(eid, rel): [(arrow, cost)]"""
    opts = [[(x, c) for x, c in options(eid, rel) if x not in taken] for eid, rel in ways]
    top = None
    for pick in itertools.product(*opts):
        xs = [x for x, _ in pick]
        if len(set(xs)) < len(xs):
            continue
        c = sum(c for _, c in pick)
        if top is None or c < top[0]:
            top = (c, xs)
    return None if top is None else {eid: x for (eid, _), x in zip(ways, top[1])}


def side_options(side, rel):
    """A trail leaving at a junction to one side of the post: on that way (if it goes on),
    or that way then up or down, by how it leaves there"""
    return [(side, off(warp(rel), side)), (side + ">ahead", off(warp(rel), "ahead")),
            (side + ">back", off(warp(rel), "back"))]


def assign_arrows(blades, hand=None, sides=None):
    """Each blade's arrows from its ways [(trail, degrees relative to facing)]. Up, down,
    left or right (Jason, 2026-12-14): each trail out of the post its own of the four, the
    best fit for all of them; a diagonal only under extreme need (more than four trails, or
    a straight arrow more than WORST_DEG off its trail). A trail on two blades has the same
    arrow on both. hand: {trail: arrow}, set by hand. sides: {trail: "left" or "right"}, a
    trail leaving at a junction to that side of the post (a bent arrow, side_options)"""
    hand, sides = hand or {}, sides or {}
    rel_of = {}
    for b in blades:
        for eid, rel in b["ways"]:
            rel_of.setdefault(eid, rel)
    ways = [(eid, rel) for eid, rel in rel_of.items() if eid not in hand]
    taken = set(hand.values())
    four = lambda eid, rel: side_options(sides[eid], rel) if eid in sides else [(x, off(warp(rel), x)) for x in FOUR]
    pick = best(ways, four, taken)
    if pick is None or any(dict(four(eid, rel))[pick[eid]] > WORST_DEG for eid, rel in ways):
        # extreme need: the eight, a straight arrow still better where it's near
        pick = best(ways, lambda eid, rel: four(eid, rel) if eid in sides else
                    [(x, off(rel, x) + (0 if x in FOUR else 25)) for x in CENTER], taken)
    assert pick is not None, ("more trails than arrows", rel_of)
    pick.update(hand)
    for b in blades:
        o = {eid: pick[eid] for eid, _ in b.pop("ways")}
        b["arrows"] = sorted(set(o.values()), key=ARROW_ORDER.index)
        if "pair_of" in b:          # a connector's two diamonds at each arrow
            b["pairs"] = {o[eid]: pair for eid, pair in b.pop("pair_of").items() if eid in o}


EXIT_M = 3000      # a loop's blade to a way out: only if it's this near, by the trails
ONE_POST_M = 20    # junctions this close by the blazed trails have one post between them (the
                   # forest's 40: forest.py, Jason, 2026-12-15, Grand Junction, F5-F6-F7, one post)


# a post turned to face the other way: each arrow's opposite
TURN = {"ahead": "back", "back": "ahead", "left": "right", "right": "left", "ahead-left": "back-right",
        "back-right": "ahead-left", "ahead-right": "back-left", "back-left": "ahead-right"}
turned = lambda a: ">".join(TURN[x] for x in a.split(">"))


def plan(net, routes, dests, posts=None, faces=None, hand=None, ways=None, one_post_m=ONE_POST_M, together=None,
         turn=True):
    """faces: {post: the way you face reading it (degrees)}, where a post stands already;
    hand: {post: {trail: arrow}}, arrows set by hand; ways: {post: [destination names]}, its
    blades to them, where they're given (a post as it stands); together: {(destination
    names): one blade's text}, where their blades would all point the same way; turn: face
    a post for its arrows (a T from a corner, ups not downs: Jason, 2026-12-15), but for
    those standing already (faces; turn False: all of them, Wenakeening's)"""
    route_of = defaultdict(list)
    for r in routes:
        for eid in r["edges"]:
            route_of[eid].append(r)
    blazed = set(route_of)
    nodes_on = defaultdict(set)
    for eid in blazed:
        for n in (net.edges[eid]["u"], net.edges[eid]["v"]):
            nodes_on[n].add(eid)
    if posts is None:
        posts = []
        for n, es in nodes_on.items():
            keys = {r["key"] for eid in es for r in route_of[eid]}
            # where blazed trails meet: come together, part or end, not where two that share
            # a stretch both go on along it (Jason, 2026-12-15: Miller Hill's M6 and M8)
            sets = [frozenset(r["key"] for r in route_of[eid]) for eid in es]
            count = defaultdict(int)
            for st in sets:
                for k in st:
                    count[k] += 1
            meet = len(set(sets)) > 1 or any(c != 2 for c in count.values())
            # and where one forks (Jason, 2026-12-15: Miller Hill's Orange Trail, its spur
            # from the lot becoming its loop)
            fork = any(c >= 3 for c in count.values())
            if (len(keys) >= 2 and meet) or fork or net.nodes[n].get("entry"):
                posts.append(n)
    on_loop = lambda n: any(r["kind"] in ("loop", "trail") for eid in nodes_on[n] for r in route_of[eid])
    # junctions within ONE_POST_M by the blazed trails (no post between), neither a way in:
    # one post, at the one nearest all the others (else on a loop, with more blazed trails)
    group_of = {n: {n} for n in posts}
    for n in posts:
        if net.nodes[n].get("entry"):
            continue
        dist, _ = net.dijkstra(n, net.L, allowed=blazed)
        for m in posts:
            if m != n and dist.get(m, 9e9) <= one_post_m and not net.nodes[m].get("entry") and \
                    group_of[m] is not group_of[n]:
                g = group_of[n] | group_of[m]
                for x in g:
                    group_of[x] = g
    members, inner = {}, {}
    for g in {id(g): g for g in group_of.values()}.values():
        far, between = {}, set()
        for n in g:
            dist, back = net.dijkstra(n, net.L, allowed=blazed)
            far[n] = max(dist.get(m, 9e9) for m in g)
            for m in g - {n}:                    # the junctions on the way between them, too
                x = m
                while x != n:
                    x = net.other(back[x], x)
                    between.add(x)
        hub = min(g, key=lambda n: (far[n], not on_loop(n), -len(nodes_on[n]), not net.nodes[n].get("entry"), str(n)))
        members[hub] = [hub] + sorted(g - {hub}, key=str)
        inner[hub] = between - g
    posts = list(members)
    hub_of = {m: h for h, ms in members.items() for m in ms}
    # wayfinding: shortest way by the trails to each destination
    way = {}
    for d in dests:
        dist, back = net.dijkstra(set(d["nodes"]), net.L)
        way[d["name"]] = (dist, back, d)
    by_exits = any(d.get("exits") for d in dests)
    exits = defaultdict(set)      # post: the ways out to point to there
    for r in routes:
        if not by_exits or r["kind"] not in ("loop", "trail"):
            continue
        on = {x for eid in r["edges"] for x in (net.edges[eid]["u"], net.edges[eid]["v"]) if x in hub_of}
        for name, (dist, back, d) in way.items() if on else ():
            x = min(on, key=lambda m: dist.get(m, 9e9))
            if dist.get(x, 9e9) <= EXIT_M:
                exits[hub_of[x]].add(name)       # a post standing for several junctions: at any of them
    out = {}
    for n in posts:
        group = set(members[n]) | inner[n]     # its junctions, and those between them on its trail
        # the trails at the post: (trail, the junction it's at), but for those between the junctions
        inc = [(eid, at) for at in members[n] for eid, m in net.adj[at] if m not in group]
        if not inc:
            continue
        # the post faces you coming in on a trail that ends or branches off here (a route with
        # only that one trail at the post), so the trails through it read both ways across
        # it; the busiest such, else the busiest
        count = defaultdict(int)
        for eid, _ in inc:
            for r in route_of.get(eid, []):
                count[r["key"]] += 1
        stem = lambda ea: ea[0] in blazed and all(count[r["key"]] == 1 for r in route_of[ea[0]])
        app, app_at = max(inc, key=lambda ea: (ea[0] in blazed, stem(ea), net.heat[ea[0]]))
        if net.nodes[n].get("entry"):
            face = bearing_from(net, app, app_at)                  # at a way in: facing you as you walk in
        else:
            face = (bearing_from(net, app, app_at) + 180) % 360  # the way you're walking as you come in
        # a T (three blazed ways at one junction): one way left, one right, the third up or
        # down (Jason, 2026-12-15; t_face)
        # its ways: the blazed trails, and the first step to each way out it has a blade to
        names = ways[n] if ways and n in ways else sorted(exits.get(n, ())) if by_exits else []
        outs = {way[nm][1].get(n) for nm in names if nm in way} - {None}
        tee = (t_face(net, [eid for eid, _ in inc if eid in blazed or eid in outs], members[n][0], face, route_of)
               if turn and len(members[n]) == 1 and not net.nodes[n].get("entry") else None)   # a way in: as you walk in
        tee_arrows = {}
        if tee is not None:
            face, tee_arrows = tee
        if faces and n in faces:
            face, tee, tee_arrows = faces[n], None, {}
        # junctions along one loop (or the Main Trail): the post in the middle, read facing
        # across it; a trail leaving at a junction to one side, a bent arrow (Jason, 2026-12-15)
        spine = along_one_loop(net, members[n], route_of, blazed)
        sides, stand_xy = {}, None
        if spine:
            path, stand = spine
            a, b = net.nodes[path[0]]["xy"], net.nodes[path[-1]]["xy"]
            theta = math.degrees(math.atan2(*(b - a))) % 360          # bearing from one end to the other
            off_spine = [bearing_from(net, eid, at) for eid, at in inc
                         if not any(r["kind"] in ("loop", "trail") for r in route_of.get(eid, []))]
            # facing so the end path[0] is on your left (or the other way round): the side
            # trails mostly ahead of you, away from the trail you stand on
            fa = (theta - 90) % 360
            if sum(math.cos(math.radians(x - fa)) for x in off_spine) < 0:
                fa = (fa + 180) % 360
            if not (faces and n in faces):
                face = fa
            if stand is None:                    # between two: halfway along the trail between them
                stand_xy = halfway(net, path, blazed)
                here = stand_xy
            else:
                here = net.nodes[stand]["xy"]
            right = (math.sin(math.radians(face + 90)), math.cos(math.radians(face + 90)))
            for eid, at in inc:
                if at != stand:
                    v = net.nodes[at]["xy"] - here
                    sides[eid] = "right" if v[0] * right[0] + v[1] * right[1] > 0 else "left"
        blades = []
        by_route = defaultdict(list)
        for eid, at in inc:
            for r in route_of.get(eid, []):
                by_route[r["key"]].append((r, eid, at))
        for key, lst in by_route.items():
            r = lst[0][0]
            if r["kind"] == "connector":
                # a connector's blade: its blaze at each arrow, the two diamonds, the color of
                # the area that way first; and where it leads, "To College Rock Loop", as the
                # Land Trust's "To Upper Charles Rail Trail" (Jason, 2026-12-25: its two areas,
                # "Beaver Brook–College Rock", didn't fit a 3 x 16 in blade). Its two areas
                # where its arrows lead to both ends (none do now: a connector's blades are at
                # its ends)
                pair_of, tos = {}, []
                for _, eid, at in lst:
                    to = connector_end(net, r, eid, at)
                    other = r["ends"][1] if to is r["ends"][0] else r["ends"][0]
                    pair_of[eid] = [to.get("color"), other.get("color")]
                    tos.append(to["name"])
                text = ("To " + tos[0].replace("The ", "the ", 1) if len(set(tos)) == 1
                        else r.get("blade") or r["name"])
                blades.append({"text": text, "kind": "connector", "color": None, "pair_of": pair_of,
                               "ways": [(eid, bearing_from(net, eid, at) - face) for _, eid, at in lst]})
            elif r["kind"] == "spur":
                # a blade per place it leads: "to" whatever is at that end (a spur's in its
                # loop's color both ways)
                for _, eid, at in lst:
                    to = connector_end(net, r, eid, at)
                    blades.append({"text": "To " + to["name"], "kind": r["kind"],
                                   "color": r["color"] if r["kind"] == "spur" else to.get("color"),
                                   "ways": [(eid, bearing_from(net, eid, at) - face)]})
            else:
                blades.append({"text": r["name"], "color": r["color"], "kind": r["kind"],
                               "ways": [(eid, bearing_from(net, eid, at) - face) for _, eid, at in lst]})
                if "triangle" in (r.get("blaze") or ""):
                    blades[-1]["shape"] = "triangle"     # its marker a triangle, as its blazes (Miller Hill)
        # one blade per place: two connectors to the same loop, both ways on one blade
        merged = {}
        for b in blades:
            key = (b["kind"], b["text"])
            if key in merged:
                merged[key]["ways"] = merged[key]["ways"] + b["ways"]
                if "pair_of" in b:       # each way's diamonds, its own connector's
                    merged[key]["pair_of"] = {**merged[key]["pair_of"], **b["pair_of"]}
            else:
                merged[key] = dict(b)
        blades = list(merged.values())
        def way_blade(name):
            dist, back, d = way[name]
            eid = back.get(n)        # the first step from n on the way there: out of the post's junctions
            at = n
            while eid is not None and net.other(eid, at) in group:
                at = net.other(eid, at)
                eid = back.get(at)
            if n in d["nodes"] and ways and n in ways:
                # given, at the place itself (a way in at the post): toward its street where
                # the data says where that is (drive_to), along the trail going that way if one
                # does; else behind you, walking in
                to = net.nodes[n].get("props", {}).get("drive_to")
                if to:
                    from heat import xy as xy_of
                    (x, y), = xy_of([to])
                    q = net.nodes[n]["xy"]
                    toward = math.degrees(math.atan2(x - q[0], y - q[1])) % 360
                    along = min(net.adj[n], key=lambda em: abs((bearing_from(net, em[0], n) - toward + 180) % 360 - 180))
                    if abs((bearing_from(net, along[0], n) - toward + 180) % 360 - 180) <= 45:
                        return {"text": name, "color": None, "kind": "way", "m": 0,
                                "ways": [(along[0], bearing_from(net, along[0], n) - face)]}
                    return {"text": name, "color": None, "kind": "way", "ways": [("here:" + name, toward - face)], "m": 0}
                return {"text": name, "color": None, "kind": "way", "ways": [("here:" + name, 180.0)], "m": 0}
            if eid is None or n in d["nodes"]:
                return None
            return {"text": name, "color": None, "kind": "way", "ways": [(eid, bearing_from(net, eid, at) - face)],
                    "m": round(dist[n])}
        if by_exits:
            near = [] if net.nodes[n].get("entry") else sorted(exits.get(n, ()), key=lambda nm: way[nm][0].get(n, 9e9))
        else:
            near = sorted((dist.get(n, 9e9), name) for name, (dist, back, d) in way.items()
                          if n not in d["nodes"] and dist.get(n, 9e9) <= d.get("max_m", 2500))
            kinds = {}
            for _, name in near:                             # the nearest of each kind (parking, rail trail)
                kinds.setdefault(way[name][2].get("kind", "parking"), name)
            near = [] if net.nodes[n].get("entry") else list(kinds.values())
        if ways and n in ways:
            near = ways[n]
        for name in near:
            b = way_blade(name)
            if b:
                blades.append(b)
        said = {b["text"].replace("To ", "", 1) for b in blades if b["kind"] in ("connector", "spur")}
        blades = [b for b in blades if not (b["kind"] == "way" and b["text"].replace("To ", "", 1) in said)]
        mine = {eid: a for m in members[n] for eid, a in (hand or {}).get(m, {}).items()}   # any of its junctions'
        mine = {**tee_arrows, **mine}            # a T's arrows as t_face found them (by hand first)
        assign_arrows(blades, hand=mine, sides=sides)
        for names, text in (together or {}).items():
            same = [b for b in blades if b["kind"] == "way" and b["text"] in names]
            if len(same) == len(names) and len({tuple(b["arrows"]) for b in same}) == 1:
                one = dict(same[0], text=text, to=sorted(names), m=min(b["m"] for b in same))
                blades = [one if b is same[0] else b for b in blades if b is same[0] or b not in same]
        # always an up rather than only downs (Jason, 2026-12-15): a post whose arrows have a
        # down and no up faces the other way, but for one standing already
        parts = {x for b in blades for a in b["arrows"] for x in a.replace("-", ">").split(">")}
        if turn and not (faces and n in faces) and "back" in parts and "ahead" not in parts:
            for b in blades:
                b["arrows"] = sorted((turned(a) for a in b["arrows"]), key=ARROW_ORDER.index)
                if "pairs" in b:
                    b["pairs"] = {turned(a): pr for a, pr in b["pairs"].items()}
            out_turned = True
        else:
            out_turned = False
        order = {"loop": 0, "trail": 0, "cut": 1, "connector": 2, "spur": 2, "way": 3}
        blades.sort(key=lambda b: (order[b["kind"]], b["text"]))
        out[n] = {"face_from": app, "blades": blades}
        if tee is not None:
            out[n]["tee"] = True                     # read from a corner of its T, its stem up
        if out_turned:
            out[n]["turned"] = True                  # faced the other way, for an up
        if stand_xy is not None:
            out[n]["xy"] = [float(stand_xy[0]), float(stand_xy[1])]   # where it stands, between its junctions
        if len(members[n]) > 1:
            out[n]["with"] = members[n][1:]          # the junctions it stands for too
    return out


STEM_DOWN = 30     # a T's cost for its stem behind you, not ahead (Jason, 2026-12-15: up reads better)
ACROSS_OTHER = 40  # and for two trails' ways left and right, not one trail's, where one's could be


def t_face(net, eids, n, face, route_of):
    """At a T, three ways from junction n: the facing (degrees, by 5s) with one way left, one
    right and the third up or down, each arrow within WORST_DEG of its way; of those, the
    stem up (the post in a corner of the T: Jason, 2026-12-15), one trail's two ways left
    and right (the trail you're on read straight across), the closest fit. None that does,
    or not a T: None. Returns (the facing, {way: its arrow})"""
    eids = sorted(set(eids))
    if len(eids) != 3:
        return None
    bs = [bearing_from(net, e, n) for e in eids]
    keys = [{r["key"] for r in route_of.get(e, [])} for e in eids]
    could = any(keys[i] & keys[j] for i, j in ((0, 1), (0, 2), (1, 2)))
    best_f = None
    for f in range(0, 360, 5):
        # the three ways each its own arrow, as the signs have them: left, right, up or down
        for arrows in itertools.permutations(FOUR, 3):
            if "left" not in arrows or "right" not in arrows:
                continue
            devs = [off(warp(b - f), x) for b, x in zip(bs, arrows)]
            lr = [i for i, x in enumerate(arrows) if x in ("left", "right")]
            stem = 3 - sum(lr)
            one_trail = bool(keys[lr[0]] & keys[lr[1]])
            # a Y whose base and one arm are one trail: that trail across, the other arm up
            # or down however near its arm (Jason, 2026-12-15), up to 90 degrees off it
            if max(devs[i] for i in lr) > WORST_DEG or devs[stem] > (90 if one_trail else WORST_DEG):
                continue
            cost = sum(devs) + (STEM_DOWN if arrows[stem] == "back" else 0)
            cost += ACROSS_OTHER if could and not one_trail else 0
            if best_f is None or cost < best_f[0]:
                best_f = (cost, float(f), dict(zip(eids, arrows)))
    return None if best_f is None else best_f[1:]


def along_one_loop(net, group, route_of, blazed):
    """Where a post's junctions lie in a line along one loop (or the Main Trail): (the
    junctions in order along it, the one in the middle where the post stands, or None for
    halfway between two); else None"""
    if len(group) < 2:
        return None
    g = set(group)
    loopish = lambda eid: any(r["kind"] in ("loop", "trail") for r in route_of.get(eid, []))
    # the trail between them: the shortest blazed ways from one to the next, all on one loop
    nb = defaultdict(set)
    for x in g:
        dist, back = net.dijkstra(x, net.L, allowed=blazed)
        for y in g - {x}:
            n, es, via = y, [], []
            while n != x:
                es.append(back[n])
                n = net.other(back[n], n)
                via.append(n)
            if not set(via[:-1]) & g:            # next to each other along it: no other junction between
                if not all(loopish(e) for e in es):
                    return None
                nb[x].add(y)
    ends = [x for x in g if len(nb[x]) == 1]
    if len(ends) != 2 or any(len(nb[x]) > 2 for x in g):
        return None
    path, prev = [min(ends, key=str)], None
    while len(path) < len(g):
        nxt = [y for y in nb[path[-1]] if y != prev]
        prev = path[-1]
        path.append(nxt[0])
    return path, (path[1] if len(path) == 3 else None)


def halfway(net, path, blazed):
    """The point halfway along the blazed trail through path's junctions (page meters)"""
    pts = []
    for x, y in zip(path, path[1:]):
        dist, back = net.dijkstra(x, net.L, allowed=blazed, target=y)
        n, seg = y, []
        while n != x:
            e = net.edges[back[n]]
            seg.append(e["xy"] if e["v"] == n else e["xy"][::-1])
            n = net.other(back[n], n)
        for s in reversed(seg):
            pts.extend(list(s))
    import numpy as np
    pts = np.array(pts)
    seglen = np.hypot(*np.diff(pts, axis=0).T)
    half, run = seglen.sum() / 2, 0.0
    for p, q, L in zip(pts[:-1], pts[1:], seglen):
        if run + L >= half:
            return p + (q - p) * ((half - run) / max(L, 1e-9))
        run += L
    return pts[-1]


def connector_end(net, r, eid, n):
    """What a connector leads to, leaving n by eid: the end of the connector that way"""
    edges = set(r["edges"])
    cur, via = net.other(eid, n), eid
    seen = {n}
    while True:
        seen.add(cur)
        nxt = [x for x, m in net.adj[cur] if x in edges and x != via and m not in seen]
        if not nxt:
            break
        via = nxt[0]
        cur = net.other(via, cur)
    a, b = r["ends"]
    for end in (a, b):
        if cur in end["nodes"]:
            return end
    for end in (a, b):
        if n not in end["nodes"]:
            return end
    return b


def blade_text(b):
    arrows = " ".join(ARROW[a] for a in b["arrows"])
    return "%s %s" % (b["text"], arrows)
