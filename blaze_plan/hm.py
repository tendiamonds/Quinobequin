"""Sign plans for Highland (H) and Miller Hill (M) in Wenakeening's style, from the
trails as they're named (H) and blazed (M) in our data. Usage: hm.py heat.pkl OUT.json"""
import json
import sys
from collections import defaultdict

from net import Net
import signplan

HEX = {"white": "#ffffff", "blue": "#1e6fd9", "yellow": "#f2c200", "orange": "#f07800", "red": "#d62828",
       "blue_triangles": "#1e6fd9", "orange_triangles": "#f07800", "yellow_dots": "#f2c200"}
M_NAMES = {"orange": "Orange Trail", "orange_triangles": "Orange Triangle Trail", "blue": "Blue Trail",
           "blue_triangles": "Blue Triangle Trail", "white": "White Trail", "yellow_dots": "Yellow Dot Trail",
           "yellow": "Yellow Stripe Trail"}
PARKING = {"H": [("Highland Town Forest Parking", 589), ("Highland Street Parking (H5)", 523)],
           "M": [("Burnap Road Parking", 620)]}


def trail_chains(net, z):
    by = defaultdict(list)
    for e in net.edges:
        if net.nodes[e["u"]]["zone"] == z or net.nodes[e["v"]]["zone"] == z:
            by[e["trail"]].append(e)
    for ti, es in by.items():
        es.sort(key=lambda e: e["id"])
        yield ti, es, [es[0]["u"]] + [e["v"] for e in es]


def routes_for(net, z):
    routes = defaultdict(set)
    for ti, es, seq in trail_chains(net, z):
        if z == "H":
            nm = es[0]["name"]
            if nm.endswith(" Trail"):
                routes[nm].update(e["id"] for e in es)
        else:
            for color, a, b in es[0]["props"].get("blazes") or []:
                i = 0 if a == "start" else seq.index(a) if a in seq else None
                j = len(seq) - 1 if b == "end" else seq.index(b) if b in seq else None
                if i is None or j is None:
                    print("  %s trail %d: blaze %s %s-%s not on it" % (z, ti, color, a, b))
                    continue
                i, j = min(i, j), max(i, j)
                routes[color].update(e["id"] for e in es[i:j])
    out = []
    for key, eids in routes.items():
        if z == "H":
            color = key.split()[0].lower()
            name = key
        else:
            color, name = key, M_NAMES.get(key, key)
        out.append({"key": z + ":" + key, "name": name, "kind": "trail", "color": HEX.get(color, "#888"),
                    "blaze": color, "edges": sorted(eids)})
    return out


def main(heat, out):
    net = Net(heat)
    res = {}
    for z in "HM":
        routes = routes_for(net, z)
        dests = [{"name": nm, "nodes": [n], "max_m": 2500} for nm, n in PARKING[z]]
        p = signplan.plan(net, routes, dests)
        zone_edges = [e for e in net.edges if net.nodes[e["u"]]["zone"] == z or net.nodes[e["v"]]["zone"] == z]
        blazed = set(x for r in routes for x in r["edges"])
        unbl = [e for e in zone_edges if e["id"] not in blazed]
        print("== %s: %d routes, %.1f of %.1f km on them; %d posts, %d blades" % (
            z, len(routes), net.length(blazed) / 1000, net.length([e["id"] for e in zone_edges]) / 1000, len(p),
            sum(len(v["blades"]) for v in p.values())))
        for r in routes:
            print("   %-24s %.2f km" % (r["name"], net.length(r["edges"]) / 1000))
        for n, v in sorted(p.items(), key=lambda kv: str(net.nodes[kv[0]].get("sign") or kv[0])):
            lab = net.nodes[n].get("sign") or ("J%s" % n)
            print("   %-5s %s" % (lab, " | ".join(signplan.blade_text(b) for b in v["blades"])))
        res[z] = {"routes": routes, "posts": {str(k): v for k, v in p.items()},
                  "unblazed_m": round(net.length([e["id"] for e in unbl]))}
    json.dump(res, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=0)


if __name__ == "__main__":
    main(*sys.argv[1:3])
