"""The blaze and sign plan on one map page. Usage:
  review.py heat.pkl forest.json hm.json design.json OUT.html [--public] [PLAN.json]
Without --public, the local review page (strava_review/, gitignored): each trail drawn as
wide as it's used, and the share of use the blazed trails carry, from Strava tracks.
With --public, the plan alone (no use counts, which are never published), for
blaze_plan/index.html, and the plan's data as PLAN.json."""
import json
import os
import sys

import numpy as np

from net import Net, FOREST
from heat import lonlat
from design_more import loop_order


def ll(p):
    return [[round(float(b), 6), round(float(a), 6)] for a, b in lonlat(p)]


def main(heat, forest_p, hm_p, design_p, out, public=False, plan_out=None):
    net = Net(heat)
    fo = json.load(open(forest_p, encoding="utf-8"))
    hm = json.load(open(hm_p, encoding="utf-8"))
    de = json.load(open(design_p))
    hmax = max(1, np.percentile(net.heat, 95))
    trails = [{"ll": ll(e["xy"][::2] if len(e["xy"]) > 4 else e["xy"]), "rail": e["rail"]} for e in net.edges]
    if not public:
        for t, e in zip(trails, net.edges):
            t["h"] = round(min(1.0, net.heat[e["id"]] / hmax), 2)

    def route_json(r):
        lines = [ll(net.edges[e]["xy"]) for e in r["edges"]]
        o = {k: r.get(k) for k in ("key", "name", "kind", "color", "blaze", "area")}
        o["lines"] = lines
        o["km"] = round(net.length(r["edges"]) / 1000, 2)
        if r.get("ends"):
            o["ends"] = r["ends"]
        return o

    def posts_json(posts):
        out = []
        for k, v in posts.items():
            n = int(k) if k.lstrip("-").isdigit() else k
            node = net.nodes[n]
            (lo, la), = lonlat([node["xy"]])
            out.append({"ll": [round(float(la), 6), round(float(lo), 6)], "label": node.get("sign") or "junction",
                        "blades": v["blades"]})
        return out
    # loop options: each loop, and the two loops each cross-cut makes of it
    opts = {}
    for z, eids in de["loops"].items():
        order, at, Ltot = loop_order(net, eids)
        o = []
        for p in de["cuts"].get(z, []):
            walk = net.node_walk(p) or []
            if walk and walk[0] in at and walk[-1] in at:
                arc = abs(at[walk[0]] - at[walk[-1]])
                pl = net.length(p)
                o.append([round((arc + pl) / 1000, 1), round((Ltot - arc + pl) / 1000, 1)])
        opts[z] = {"km": round(Ltot / 1000, 1), "splits": o}
    forest_edges = set(de["forest"])
    blazed = {e for r in fo["routes"] for e in r["edges"]}
    stats = {"km": round(net.length(forest_edges) / 1000, 1), "blazed_km": round(net.length(blazed) / 1000, 1)}
    if not public:
        stats["use"] = round(100 * sum(net.heat[e] * net.edges[e]["len"] for e in blazed) /
                             sum(net.heat[e] * net.edges[e]["len"] for e in forest_edges))
    data = {"trails": trails,
            "forest": {"routes": [route_json(r) for r in fo["routes"]], "posts": posts_json(fo["posts"]),
                       "options": opts, "stats": stats},
            "M": {"routes": [route_json(r) for r in hm["M"]["routes"]], "posts": posts_json(hm["M"]["posts"]),
                  "unblazed_km": round(hm["M"]["unblazed_m"] / 1000, 1)},
            "H": {"routes": [route_json(r) for r in hm["H"]["routes"]], "posts": posts_json(hm["H"]["posts"]),
                  "unblazed_km": round(hm["H"]["unblazed_m"] / 1000, 1)}}
    data["public"] = public
    html = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "review_template.html"), encoding="utf-8").read()
    html = html.replace("<!--ROBOTS-->", '<meta name="robots" content="noindex, nofollow">' if public else "")
    open(out, "w", encoding="utf-8").write(html.replace("/*DATA*/null", json.dumps(data, ensure_ascii=False, separators=(",", ":"))))
    if plan_out:
        plan = {k: v for k, v in data.items() if k != "trails"}
        plan["about"] = ("An alternate plan for the Upper Charles Forest's blazes and signs (a draft, December 2026), "
                         "and sign plans for Miller Hill and Highland; see blaze_plan/README.md")
        json.dump(plan, open(plan_out, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    print(out)


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if a != "--public"]
    main(*args[:5], public="--public" in sys.argv, plan_out=args[5] if len(args) > 5 else None)
