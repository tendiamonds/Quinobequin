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


def turn(rel):
    rel = (rel + 180) % 360 - 180
    if abs(rel) <= 35:
        return "ahead"
    if abs(rel) >= 145:
        return "back"
    return "right" if rel > 0 else "left"


ARROW = {"ahead": "↑", "left": "←", "right": "→", "back": "↓",
         "ahead-left": "↖", "ahead-right": "↗", "back-left": "↙", "back-right": "↘"}
ARROW_ORDER = ["left", "ahead-left", "back-left", "ahead", "back", "ahead-right", "right", "back-right"]
# two ways in one direction: a diagonal each side of it
SPLIT = {"ahead": ("ahead-left", "ahead-right"), "back": ("back-right", "back-left"),
         "left": ("back-left", "ahead-left"), "right": ("ahead-right", "back-right")}


def arrows_for(rels):
    """A blade's arrows, from the turns (degrees, relative to facing) of its trail's ways"""
    by = {}
    for rel in rels:
        by.setdefault(turn(rel), []).append(rel)
    out = set()
    for t, lst in by.items():
        if len(lst) == 2:
            out |= set(SPLIT[t])
        else:
            out.add(t)
    return sorted(out, key=ARROW_ORDER.index)


EXIT_M = 3000      # a loop's blade to a way out: only if it's this near, by the trails


def plan(net, routes, dests, posts=None):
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
        inc = [eid for eid, m in net.adj[n]]
        if not inc:
            continue
        # the post faces you coming in on a trail that ends or branches off here (a route with
        # only that one trail at the post), so the trails through it read both ways across
        # it; the busiest such, else the busiest
        at = defaultdict(int)
        for eid in inc:
            for r in route_of.get(eid, []):
                at[r["key"]] += 1
        stem = lambda eid: eid in blazed and all(at[r["key"]] == 1 for r in route_of[eid])
        app = max(inc, key=lambda eid: (eid in blazed, stem(eid), net.heat[eid]))
        if net.nodes[n].get("entry"):
            face = bearing_from(net, app, n)                  # at a way in: facing you as you walk in
        else:
            face = (bearing_from(net, app, n) + 180) % 360  # the way you're walking as you come in
        blades = []
        by_route = defaultdict(list)
        for eid in inc:
            for r in route_of.get(eid, []):
                by_route[r["key"]].append((r, eid))
        for key, lst in by_route.items():
            r = lst[0][0]
            if r["kind"] == "connector":
                # a blade per place it leads: "to" whatever is at that end
                for _, eid in lst:
                    to = connector_end(net, r, eid, n)
                    blades.append({"text": "To " + to["name"], "color": to.get("color"), "kind": "connector",
                                   "rels": [bearing_from(net, eid, n) - face]})
            else:
                blades.append({"text": r["name"], "color": r["color"], "kind": r["kind"],
                               "rels": [bearing_from(net, eid, n) - face for _, eid in lst]})
        # one blade per place: two connectors to the same loop, both ways on one blade
        merged = {}
        for b in blades:
            key = (b["kind"], b["text"])
            if key in merged:
                merged[key]["rels"] += b["rels"]
            else:
                merged[key] = dict(b)
        blades = list(merged.values())
        for b in blades:
            b["arrows"] = arrows_for(b.pop("rels"))
        def way_blade(name):
            dist, back, d = way[name]
            eid = back.get(n)        # the first step from n on the way there
            if eid is None or n in d["nodes"]:
                return None
            return {"text": name, "color": None, "kind": "way", "arrows": [turn(bearing_from(net, eid, n) - face)],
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
        for name in near:
            b = way_blade(name)
            if b:
                blades.append(b)
        said = {b["text"].replace("To ", "", 1) for b in blades if b["kind"] == "connector"}
        blades = [b for b in blades if not (b["kind"] == "way" and b["text"].replace("To ", "", 1) in said)]
        order = {"loop": 0, "trail": 0, "cut": 1, "connector": 2, "way": 3}
        blades.sort(key=lambda b: (order[b["kind"]], b["text"]))
        out[n] = {"face_from": app, "blades": blades}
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
