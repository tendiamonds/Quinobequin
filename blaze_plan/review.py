"""The blaze and sign plan on one map page. Usage:
  review.py heat.pkl forest.json hm.json design.json OUT.html [--public] [PLAN.json]
Without --public, the local review page (strava_review/, gitignored): each trail drawn as
wide as it's used, and the share of use the blazed trails carry, from Strava tracks.
With --public, the plan alone (no use counts, which are never published), for
blaze_plan/index.html, and the plan's data as PLAN.json."""
import json
import os
import math
import sys
from collections import defaultdict

import numpy as np

from net import Net, FOREST
from heat import lonlat
from design_more import loop_order

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from build_map import POSTED_SIGNS as POSTED   # noqa: E402  the temporary signs on the ground, by data number
import plans                                   # noqa: E402  the two plans' names
from land import Land                          # noqa: E402  whose land a post is on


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
        o.update({k: r[k] for k in ("full", "role", "blade", "blazed_now") if r.get(k)})
        o["lines"] = lines
        o["km"] = round(net.length(r["edges"]) / 1000, 2)
        if r.get("ends"):
            o["ends"] = r["ends"]
        return o

    def with_sides(routes):
        """On a stretch blazed trails share, each one's blaze on the side its loop lies
        (Jason, 2026-12-21: the College Rock Loop's purple north of the Beaver Brook Loop's
        yellow on Gulley): a loop's "inside", for each line, 1 where its inside is to the
        line's left as it runs (on the ground, north up), -1 to its right; 0 for a line
        no other trail shares, or a trail not a loop (the renderers put it on the other side)"""
        key = lambda ln: (min(tuple(ln[0]), tuple(ln[-1])), max(tuple(ln[0]), tuple(ln[-1])), len(ln))
        count = {}
        for r in routes:
            if r["kind"] != "connector":
                for ln in r["lines"]:
                    count[key(ln)] = count.get(key(ln), 0) + 1
        for r in routes:
            if r["kind"] == "connector":
                continue
            c = math.cos(math.radians(r["lines"][0][0][0]))
            xy = lambda q: (q[1] * c, q[0])
            segs = [(xy(a), xy(b)) for ln in r["lines"] for a, b in zip(ln, ln[1:])]

            def inside(x, y):
                n = 0
                for (x1, y1), (x2, y2) in segs:
                    if (y1 > y) != (y2 > y) and x < x1 + (y - y1) * (x2 - x1) / (y2 - y1):
                        n += 1
                return n % 2 == 1

            sides = []
            for ln in r["lines"]:
                if r["kind"] != "loop" or count[key(ln)] < 2:
                    sides.append(0)
                    continue
                i = max(1, len(ln) // 2)
                (x1, y1), (x2, y2) = xy(ln[i - 1]), xy(ln[i])
                d = math.hypot(x2 - x1, y2 - y1) or 1e-12
                e = 3 / 111000          # 3 m to the left of the line's middle
                mx, my = (x1 + x2) / 2 - (y2 - y1) / d * e, (y1 + y2) / 2 + (x2 - x1) / d * e
                sides.append(1 if inside(mx, my) else -1)
            if any(sides):
                r["inside"] = sides

        # A stretch shared by trails that aren't all loops (Miller Hill's): each on the side it
        # goes off to where they fork (Jason, 2026-12-21), by how far left it turns there, at
        # the end where they differ most; on the line as each has it
        groups = defaultdict(list)
        for i, r in enumerate(routes):
            if r["kind"] != "connector":
                for li, ln in enumerate(r["lines"]):
                    groups[key(ln)].append((i, li))
        c = math.cos(math.radians(routes[0]["lines"][0][0][0])) if routes and routes[0]["lines"] else 1
        xy = lambda q: (q[1] * c, q[0])
        far = lambda ln, k=3: ln[min(k, len(ln) - 1)]    # a few points along, for a steadier direction

        def turn(i, k, at, came):
            """Route i, walking its shared stretch on from point at (arriving from came), till
            it leaves the stretch: how far left it turns there (radians), None if it ends"""
            r = routes[i]
            seen = set()
            while True:
                nxt = [ln for ln in r["lines"] if key(ln) not in seen and key(ln) != k and
                       (tuple(ln[0]) == at or tuple(ln[-1]) == at)]
                if not nxt:
                    return None
                ln = nxt[0] if tuple(nxt[0][0]) == at else nxt[0][::-1]
                if len(groups[key(ln)]) > 1 and {g for g, _ in groups[key(ln)]} == {g for g, _ in groups[k]}:
                    seen.add(key(ln))
                    came, at = ln[-2], tuple(ln[-1])
                    continue
                (x0, y0), (x1, y1), (x2, y2) = xy(came), xy(at), xy(far(ln))
                d, v = (x1 - x0, y1 - y0), (x2 - x1, y2 - y1)
                return math.atan2(d[0] * v[1] - d[1] * v[0], d[0] * v[0] + d[1] * v[1])

        for k, members in groups.items():
            if len(members) < 2 or all(routes[i]["kind"] == "loop" for i, _ in members):
                continue
            a0, a1 = k[0], k[1]                              # the line as keyed: from a0 to a1
            fwd = lambda i, li: tuple(routes[i]["lines"][li][0]) == a0
            line = lambda i, li: routes[i]["lines"][li] if fwd(i, li) else routes[i]["lines"][li][::-1]
            ends = []
            for at_end in (True, False):
                t = []
                for i, li in members:
                    ln = line(i, li)
                    if at_end:
                        a = turn(i, k, a1, ln[-2])
                    else:
                        a = turn(i, k, a0, ln[1])
                        a = None if a is None else -a        # walking back: its left is the line's right
                    t.append(a)
                if all(x is not None for x in t):
                    ends.append((max(t) - min(t), t))
            if not ends:
                continue
            _, t = max(ends)
            for (i, li), a in zip(members, t):
                r = routes[i]
                r.setdefault("inside", [0] * len(r["lines"]))
                r["inside"][li] = round(a if fwd(i, li) else -a, 3)
        return routes

    def north_to_south(routes):
        """The forest's routes listed north to south (Jason, 2026-12-21): the loops and the
        Main Trail by how far north each lies; the cross trails, extensions and spurs by
        their loop, in that order, then north to south; connectors grouped by the two areas
        they join, the groups by their ends' places in that order, West, Center, East in each"""
        lat = lambda r: sum(q[0] for ln in r["lines"] for q in ln) / max(1, sum(len(ln) for ln in r["lines"]))
        mains = sorted((r for r in routes if r["kind"] in ("loop", "trail")), key=lat, reverse=True)
        rank = {r["area"]: i for i, r in enumerate(mains)}
        rank_name = {r["name"]: i for i, r in enumerate(mains)}
        area_of = lambda r: r["area"] if r.get("area") else r["key"].split("-")[-1].split(":")[0]
        side = lambda r: next((i for i, w in enumerate(("West", "Center", "East")) if " %s Connector" % w in r["name"]), 0)
        def key(r):
            if r["kind"] in ("loop", "trail"):
                return (0, rank[r["area"]], 0, 0)
            if r["kind"] == "connector":
                ends = sorted(rank_name.get(e["name"], len(mains)) for e in r["ends"])
                return (3, ends[0], ends[1], side(r))
            return ({"cut": 1, "spur": 2}.get(r["kind"], 4), rank.get(area_of(r), len(mains)), -lat(r), 0)
        return sorted(routes, key=key)

    land = Land()
    num = lambda k: int(k) if str(k).lstrip("-").isdigit() else k

    def neighbors(posts, routes):
        """Each post's next posts along each blazed route: [{route, kind, color, to, m}]"""
        node_post = {}
        for k, v in posts.items():
            node_post[num(k)] = v.get("id") or str(k)
            for m in v.get("with", []):
                node_post[m] = node_post[num(k)]
        out = defaultdict(list)
        for r in routes:
            adj = defaultdict(list)
            for e in r["edges"]:
                adj[net.edges[e]["u"]].append(e)
                adj[net.edges[e]["v"]].append(e)
            for n, pid in node_post.items():
                for e in adj.get(n, []):
                    cur, via, d, seen = net.other(e, n), e, net.L[e], {n}
                    while cur not in node_post and cur not in seen:
                        seen.add(cur)
                        nxt = [x for x in adj[cur] if x != via]
                        if not nxt:
                            break
                        via = nxt[0]
                        d += net.L[via]
                        cur = net.other(via, cur)
                    to = node_post.get(cur)
                    if to == pid:
                        continue                 # between a post's own junctions
                    row = {"route": r.get("full") or r["name"], "kind": r["kind"], "color": r.get("color"), "to": to, "m": round(d)}
                    if row not in out[pid]:
                        out[pid].append(row)
        return out

    def posts_json(posts, routes):
        out = []
        nb = neighbors(posts, routes)
        loop_of = {r.get("area"): r for r in routes if r["kind"] == "loop"}
        letter = {"C": "C", "A": "A", "B": "B", "F": "F", "R": "R", "D": "A2"}
        for k, v in posts.items():
            n = num(k)
            node = net.nodes[n]
            (lo, la), = lonlat([v["xy"] if v.get("xy") else node["xy"]])    # a post between junctions: there
            pid = v.get("id")
            area = loop_of.get(letter.get((pid or " ")[0])) if pid else None
            # nothing of today's numbered plan but its temporary signs, there now (Jason, 2026-12-11)
            o = {"ll": [round(float(la), 6), round(float(lo), 6)], "n": n, "entry": bool(node.get("entry")),
                 "parking": bool(node.get("parking")), "posted": POSTED.get(n), "id": pid, "blades": v["blades"],
                 "next": nb.get(pid or str(k), [])}
            props = node.get("props", {})
            if props.get("post"):
                # a numbered post stands here (on the junction's post_dir side): the signs could go on it
                o["numbered"] = props["post"]
                o["side"] = props.get("post_dir")
            if v.get("tee"):
                o["tee"] = True                # a T, read from a corner: its stem up
            if v.get("xy"):
                o["between"] = True            # it stands between its junctions, on the trail joining them
            if v.get("plate_add"):
                o["plate_add"] = True          # Wenakeening: a number plate we'd add
            if v.get("new_post"):
                o["new_post"] = True           # and a post where there's none: at a way in
                o["entry"] = o["parking"] = True
            o.update(land.post(float(lo), float(la), n))
            # a logo plate under the number for each CR holder, and NEMBA's on its own land
            o["logos"] = [h for h in (o.get("cr_holders") or "").split(" and ") if h] + (
                ["NEMBA"] if "New England Mountain Bike" in (o.get("owner") or "") else [])
            if area:
                o["area"] = {"name": area["name"], "color": area["color"]}
            out.append(o)
        return out
    # loop options: each loop, and the two loops each cross-cut makes of it
    opts = {}
    for z, eids in de["loops"].items():
        order, at, Ltot = loop_order(net, eids)
        o = []
        for p in [r["edges"] for r in fo["routes"] if r["kind"] == "cut" and r.get("area") == z]:   # as built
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
            "forest": {"routes": with_sides(north_to_south([route_json(r) for r in fo["routes"]])), "posts": posts_json(fo["posts"], fo["routes"]),
                       "options": opts, "stats": stats},
            "M": {"routes": with_sides([route_json(r) for r in hm["M"]["routes"]]), "posts": posts_json(hm["M"]["posts"], hm["M"]["routes"]),
                  "unblazed_km": round(hm["M"]["unblazed_m"] / 1000, 1)},
            "H": {"routes": with_sides([route_json(r) for r in hm["H"]["routes"]]), "posts": posts_json(hm["H"]["posts"], hm["H"]["routes"]),
                  "unblazed_km": round(hm["H"]["unblazed_m"] / 1000, 1)},
            "W": {"routes": with_sides([route_json(r) for r in hm["W"]["routes"]]), "posts": posts_json(hm["W"]["posts"], hm["W"]["routes"])}}
    data["public"] = public
    html = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "review_template.html"), encoding="utf-8").read()
    html = html.replace("<!--ROBOTS-->", "")      # the About page links to it
    for k, v in (("%%LOOPS_STATUS%%", plans.status("LOOPS")), ("%%ZONES_STATUS%%", plans.status("ZONES")),
                 ("%%LOOPS%%", plans.LOOPS), ("%%ZONES%%", plans.ZONES),
                 ("%%DIGITS%%", json.dumps({k: v for k, v in json.load(open(os.path.join(
                     os.path.dirname(os.path.abspath(__file__)), "digits.json"), encoding="utf-8")).items() if k != "_"}))):
        html = html.replace(k, v)
    open(out, "w", encoding="utf-8").write(html.replace("/*DATA*/null", json.dumps(data, ensure_ascii=False, separators=(",", ":"))))
    if plan_out:
        plan = {k: v for k, v in data.items() if k != "trails"}
        plan["about"] = ("The %s for the Upper Charles Forest's blazes and signs (December 2026; %s), "
                         "and sign plans for Miller Hill and Highland; see blaze_plan/README.md" % (
                             plans.LOOPS, plans.status("LOOPS")))
        json.dump(plan, open(plan_out, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    print(out)


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if a != "--public"]
    main(*args[:5], public="--public" in sys.argv, plan_out=args[5] if len(args) > 5 else None)
