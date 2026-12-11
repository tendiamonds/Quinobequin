"""The forest design (design.json) as routes with names and colors in the proposed
vocabulary, and its sign plan. Usage: forest.py heat.pkl design.json OUT.json

Vocabulary: a main loop per area, each its own color (solid rectangle blazes); cross-cuts
white (they're always inside one loop, so white can't be mistaken); connectors in the
color of where they lead (diamonds: facing you, the color of the loop ahead), so a
connector's blazes change color with the way you're going.
"""
import json
import sys

from net import Net
import signplan

LOOPS = {"C": ("College Rock Loop", "#f2c200", "yellow"), "A": ("Adams Loop", "#d62828", "red"),
         "B": ("Beaver Brook Loop", "#1e6fd9", "blue"), "F": ("Fairbanks Loop", "#f07800", "orange"),
         "R": ("Rocky Woods Loop", "#1f9e4a", "green"), "N": ("NEMBA Loop", "#8c3cc8", "purple"),
         "A2": ("Middle Loop", "#e6589f", "pink")}
CUT_COLORS = [("white", "#ffffff"), ("yellow", "#f2c200"), ("blue", "#1e6fd9"), ("black", "#222222"),
              ("green", "#1f9e4a"), ("red", "#d62828"), ("pink", "#e6589f"), ("purple", "#8c3cc8"), ("orange", "#f07800")]
NEAR_M = 400
WAYS_IN = {"C1": "College Rock Park Parking", "A1": "Adams Street Parking", "F1": "Dunster Road Parking",
           "B1": "Upper Charles Rail Trail", "C30": "Upper Charles Rail Trail", "C10": "Adams Street",
           "Rail Trail Parking (Route 85)": "Rail Trail Parking (Route 85)"}


# Each signpost's number: its loop's letter and a number (Jason, 2026-12-10: like today's
# zones). The Middle Loop's letter waits for its name (M is Miller Hill's).
LETTERS = {"C": "C", "A": "A", "B": "B", "F": "F", "R": "R", "A2": "X"}
LOOP_ORDER = ["C", "A", "B", "F", "R", "A2"]   # a post where loops meet takes the first of them


def number_posts(net, posts, routes, d):
    """Number the posts: a post on a loop takes that loop's letter (where two meet, the first
    in LOOP_ORDER), numbered round the loop clockwise from the post nearest a way in (after
    the posts at ways in off the loop, which come first, as today's entrances are 1); a post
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
        if np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1)) > 0:
            order = order[::-1]                       # counterclockwise as walked: turn it round
        mine = [n for n in order if on_loop.get(n) == z]
        if mine:
            start = min(range(len(mine)), key=lambda i: to_entry.get(mine[i], 9e9))
            mine = mine[start:] + mine[:start]
        off = [n for _, _, n in sorted(groups[z])]
        ways_in = [n for n in off if net.nodes[n].get("entry")]        # a way in off the loop: its 1, as today
        seq = ways_in + mine + [n for n in off if n not in ways_in]
        for i, n in enumerate(seq, 1):
            posts[n]["id"] = "%s%d" % (LETTERS[z], i)
    missing = [n for n in posts if "id" not in posts[n]]
    if missing:
        print("  posts with no number: %s" % missing)


def node_by_sign(net, label):
    return next(k for k, n in net.nodes.items() if n.get("sign") == label or n.get("props", {}).get("lot") == label)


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
        ends["NM"] = {"name": "The Main Trail", "color": "#8c3cc8", "nodes": nodes}
        routes.append({"key": "trail:NM", "name": "The Main Trail", "kind": "trail", "color": "#8c3cc8",
                       "blaze": "purple", "edges": d["main"], "area": "NM"})
    # Cross trails: white where a loop has one; where it has more, each its own color, none
    # the color of a loop or cross trail near it (within NEAR_M)
    from scipy.spatial import cKDTree
    import numpy as np
    pts_of = lambda eids: np.vstack([net.edges[e]["xy"] for e in eids])
    colored = [(routes[i]["color"], cKDTree(pts_of(r["edges"]))) for i, r in enumerate(routes)]
    for c in d["connectors"]:                       # a connector's diamonds: its ends' loops' colors
        for end in c["ends"]:
            col = LOOPS[end][1] if end in LOOPS else "#8c3cc8" if end == "NM" else None
            if col and c["edges"]:
                colored.append((col, cKDTree(pts_of(c["edges"]))))
    for z, paths in d["cuts"].items():
        mine = []
        for i, p in enumerate(paths):
            base = LOOPS[z][0].replace(" Loop", "")
            name = base + " Cross Trail" + (" %d" % (i + 1) if len(paths) > 1 else "")
            pts = pts_of(p)
            near = {c for c, tree in colored if tree.query(pts, distance_upper_bound=NEAR_M)[0].min() < NEAR_M}
            if len(paths) == 1 and "#ffffff" not in near:
                hexc, blaze = "#ffffff", "white"
            else:
                hexc, blaze = next(((h, b) for b, h in CUT_COLORS if h not in near and h not in mine),
                                   next(((h, b) for b, h in CUT_COLORS if h not in near), ("#ffffff", "white")))
            mine.append(hexc)
            colored.append((hexc, cKDTree(pts)))
            routes.append({"key": "cut:%s:%d" % (z, i), "name": name, "kind": "cut", "color": hexc, "blaze": blaze,
                           "edges": p, "area": z})
    for c in d["connectors"]:
        a, b = c["ends"]
        if a.startswith("in:"):
            lab = a[3:]
            n = node_by_sign(net, lab)
            ea = {"name": WAYS_IN.get(lab, lab), "color": None, "nodes": [n]}
            # the entrance end: the connector's node nearest the entrance
        else:
            ea = ends[a]
        eb = ends.get(b) or {"name": b, "color": None, "nodes": []}
        if a.startswith("in:"):
            walk = net.node_walk(c["edges"]) or []
            if walk and walk[0] != ea["nodes"][0] and walk[-1] != ea["nodes"][0]:
                # the way in starts off the trails' end: count its first node as the entrance end
                ea = dict(ea, nodes=[walk[0] if walk[-1] in eb["nodes"] else walk[-1]] + ea["nodes"])
        routes.append({"key": "conn:%s-%s:%d" % (a, b, len(routes)), "name": "%s to %s" % (ea["name"], eb["name"]), "kind": "connector",
                       "color": None, "edges": c["edges"], "ends": (ea, eb)})
    rail_nodes = {n for e in net.edges if e["rail"] for n in (e["u"], e["v"])}
    # Wayfinding (Jason, 2026-12-10): a blade to a way out where you'd decide on it, where
    # the way there leaves each loop (signplan's "exits"); none to Route 85's rail trail
    # parking: its way is the rail trail's
    by_sign = lambda *labs: [node_by_sign(net, lab) for lab in labs]
    dests = [{"name": "Adams Street Parking", "nodes": by_sign("A1"), "exits": True, "kind": "parking"},
             {"name": "College Rock Park Parking", "nodes": by_sign("C1"), "exits": True, "kind": "parking"},
             {"name": "Dunster Road Parking", "nodes": by_sign("F1"), "exits": True, "kind": "parking"},
             {"name": "To Upper Charles Rail Trail", "nodes": sorted(rail_nodes, key=str), "exits": True,
              "kind": "rail"}]
    p = signplan.plan(net, routes, dests)
    number_posts(net, p, routes, d)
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
