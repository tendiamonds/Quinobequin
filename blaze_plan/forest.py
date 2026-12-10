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
    dests = [{"name": "Adams Street Parking", "nodes": [node_by_sign(net, "A1")], "max_m": 2500, "kind": "parking"},
             {"name": "College Rock Park Parking", "nodes": [node_by_sign(net, "C1")], "max_m": 2500, "kind": "parking"},
             {"name": "Dunster Road Parking", "nodes": [node_by_sign(net, "F1")], "max_m": 2500, "kind": "parking"},
             {"name": "Rail Trail Parking (Route 85)", "nodes": [node_by_sign(net, "Rail Trail Parking (Route 85)")],
              "max_m": 2500, "kind": "parking"},
             {"name": "To Upper Charles Rail Trail", "nodes": sorted(rail_nodes, key=str), "max_m": 900, "kind": "rail"}]
    p = signplan.plan(net, routes, dests)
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
