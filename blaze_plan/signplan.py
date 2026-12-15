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
         "ahead-left": "↖", "ahead-right": "↗", "back-left": "↙", "back-right": "↘"}
ARROW_ORDER = ["left", "ahead-left", "back-left", "ahead", "back", "ahead-right", "right", "back-right"]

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


def best(ways, arrows, cost, taken):
    """The trails' arrows, one each, none of them taken: the least total cost, by trying them
    all (a post has a few trails)"""
    free = [x for x in arrows if x not in taken]
    if len(ways) > len(free):
        return None
    top = None
    for pick in itertools.permutations(free, len(ways)):
        c = sum(cost(rel, x) for (_, rel), x in zip(ways, pick))
        if top is None or c < top[0]:
            top = (c, pick)
    return {eid: x for (eid, _), x in zip(ways, top[1])}


def assign_arrows(blades, hand=None):
    """Each blade's arrows from its ways [(trail, degrees relative to facing)]. Up, down,
    left or right (Jason, 2026-12-14): each trail out of the post its own of the four, the
    best fit for all of them; a diagonal only under extreme need (more than four trails, or
    a straight arrow more than WORST_DEG off its trail). A trail on two blades has the same
    arrow on both. hand: {trail: arrow}, set by hand"""
    hand = hand or {}
    rel_of = {}
    for b in blades:
        for eid, rel in b["ways"]:
            rel_of.setdefault(eid, rel)
    ways = [(eid, rel) for eid, rel in rel_of.items() if eid not in hand]
    taken = set(hand.values())
    pick = best(ways, FOUR, lambda rel, x: off(warp(rel), x), taken)
    if pick is None or any(off(warp(rel), pick[eid]) > WORST_DEG for eid, rel in ways):
        # extreme need: the eight, a straight arrow still better where it's near
        pick = best(ways, list(CENTER), lambda rel, x: off(rel, x) + (0 if x in FOUR else 25), taken)
    assert pick is not None, ("more trails than arrows", rel_of)
    pick.update(hand)
    for b in blades:
        o = {eid: pick[eid] for eid, _ in b.pop("ways")}
        b["arrows"] = sorted(set(o.values()), key=ARROW_ORDER.index)
        if "pair_of" in b:          # a connector's two diamonds at each arrow
            b["pairs"] = {o[eid]: pair for eid, pair in b.pop("pair_of").items() if eid in o}


EXIT_M = 3000      # a loop's blade to a way out: only if it's this near, by the trails
ONE_POST_M = 20    # junctions this close, joined by a blazed trail, have one post between them


def plan(net, routes, dests, posts=None, faces=None, hand=None, ways=None):
    """faces: {post: the way you face reading it (degrees)}, where a post stands already;
    hand: {post: {trail: arrow}}, arrows set by hand; ways: {post: [destination names]}, its
    blades to them, where they're given (a post as it stands)"""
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
            if len(keys) >= 2 or net.nodes[n].get("entry"):
                posts.append(n)
    # posts this close, joined by a blazed trail, are one: at the one on a loop (else with more
    # blazed trails), its blades both junctions'
    on_loop = lambda n: any(r["kind"] in ("loop", "trail") for eid in nodes_on[n] for r in route_of[eid])
    members, taken = {}, set()
    for n in sorted(posts, key=lambda n: (on_loop(n), len(nodes_on[n]), bool(net.nodes[n].get("entry"))), reverse=True):
        if n in taken:
            continue
        members[n] = [n]
        taken.add(n)
        for eid in sorted(nodes_on[n]):
            m = net.other(eid, n)
            if m in posts and m not in taken and net.L[eid] <= ONE_POST_M and not net.nodes[m].get("entry"):
                members[n].append(m)
                taken.add(m)
    posts = list(members)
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
        on = {x for eid in r["edges"] for x in (net.edges[eid]["u"], net.edges[eid]["v"]) if x in posts}
        for name, (dist, back, d) in way.items() if on else ():
            x = min(on, key=lambda m: dist.get(m, 9e9))
            if dist.get(x, 9e9) <= EXIT_M:
                exits[x].add(name)
    out = {}
    for n in posts:
        group = set(members[n])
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
        if faces and n in faces:
            face = faces[n]
        blades = []
        by_route = defaultdict(list)
        for eid, at in inc:
            for r in route_of.get(eid, []):
                by_route[r["key"]].append((r, eid, at))
        for key, lst in by_route.items():
            r = lst[0][0]
            if r["kind"] == "connector":
                # a named trail's blade (Jason, 2026-12-14): its name, and its blaze at each
                # arrow, the two diamonds, the color of the area that way first
                pair_of = {}
                for _, eid, at in lst:
                    to = connector_end(net, r, eid, at)
                    other = r["ends"][1] if to is r["ends"][0] else r["ends"][0]
                    pair_of[eid] = [to.get("color"), other.get("color")]
                blades.append({"text": r.get("blade") or r["name"], "kind": "connector", "color": None, "pair_of": pair_of,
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
        # one blade per place: two connectors to the same loop, both ways on one blade
        merged = {}
        for b in blades:
            key = (b["kind"], b["text"])
            if key in merged:
                merged[key]["ways"] = merged[key]["ways"] + b["ways"]
            else:
                merged[key] = dict(b)
        blades = list(merged.values())
        def way_blade(name):
            dist, back, d = way[name]
            eid = back.get(n)        # the first step from n on the way there
            if n in d["nodes"] and ways and n in ways:
                # given, at the place itself (a lot by the post): behind you, walking in
                return {"text": name, "color": None, "kind": "way", "ways": [("here:" + name, 180.0)], "m": 0}
            if eid is None or n in d["nodes"]:
                return None
            return {"text": name, "color": None, "kind": "way", "ways": [(eid, bearing_from(net, eid, n) - face)],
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
        assign_arrows(blades, hand=(hand or {}).get(n))
        order = {"loop": 0, "trail": 0, "cut": 1, "connector": 2, "spur": 2, "way": 3}
        blades.sort(key=lambda b: (order[b["kind"]], b["text"]))
        out[n] = {"face_from": app, "blades": blades}
        if len(members[n]) > 1:
            out[n]["with"] = members[n][1:]          # the junctions it stands for too
    return out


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
