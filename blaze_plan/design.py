"""A blank-slate blaze design for the Upper Charles Forest: a main loop per area, cross-
cuts that shorten each, and connectors that join the loops (and the entrances to them),
chosen from how the trails are used (heat.pkl: Strava tracks matched to our trails).
Usage: design.py heat.pkl OUT.json [PREVIEW.png]
"""
import json
import math
import sys
from collections import defaultdict

import numpy as np

from net import Net, FOREST

AREAS = ["C", "A", "B", "F", "R"]             # chosen in this order: most data first (no NEMBA loop: Jason)
MAIN_FROM = 305                              # the Main Trail, blazed from the junction south of N16 (Jason)
MAIN_TOWARD = 307                            # N16: the way it goes from there
MAIN_TRAIL = "The Main Trail"
# Places are intersections' data numbers (permanent; sign labels move with every build)
REQUIRED = [[140, 141, 142, 31, 8],         # trails to blaze (Jason, 2026-12-10): Middle Sister to the Rocky Woods Loop
            [141, 6],                       # Three Sisters West
            "Burial By-pass",
            [45, 53],                       # Right Turn Clyde
            [137, 136],                     # Krusher
            "Challenger", "Dennis Playground",
            [121, 206, 207, 122],           # Town Forest Trail to Holliston Highway
            "7-11",
            [46, 45, 124],                  # Deer Way and Holliston Highway inside the Adams Loop (Jason, 2026-12-11)
            [113, 650],                     # Log Run's last 12 m to the College Rock Loop, where Battle Scar joins it
                                            # (drawn on it till 2026-12-11): College Rock to Beaver Brook that way
            "Battle Scar",                  # and Battle Scar, as before
            [110, 183, 184]]                # The Gigg, across the Rocky Woods Loop (Jason, 2026-12-15:
                                            # "Giggity", as OSM, and so the map's tiles, name it)
# Loops set by hand, by the places round them, placed before the rest are chosen (Jason,
# 2026-12-11): the Middle Loop shares only its Town Forest Trail stretch with the Adams
# Loop, and keeps out of the Adams Loop's middle
# The Rocky Woods Loop (Jason, 2026-12-15): by the East Cross Trail (Giggity, R2-R5 as
# numbered then) at its east end, not round by Fairbanks; and on the west by Three Sisters
# West and Middle Sister (R3-R6-R8-R4), so the Main Trail goes on from R1 to Fairbanks (F7)
LOOPS_BY_HAND = {"A2": [209, 125, 114, 355, 145, 146, 209],
                 "R": [8, 202, 184, 108, 109, 110, 255, 201, 22, 200, 6, 141, 8],
                 # the Adams Loop (Jason, 2026-12-15): round by what was its Southeast Extension
                 # (A5 to A3 by the Town Forest Trail), not by A4
                 "A": [173, 449, 121, 459, 206, 207, 208, 204, 46, 209, 125, 124, 149, 18, 19, 55, 172, 173],
                 # the Beaver Brook Loop (Jason, 2026-12-21): shares Gulley with the College Rock
                 # Loop (16-113-112) instead of crossing it by North Star and Uberberm, a new
                 # trail, where Gulley is a main one; loops share a boundary, not overlap
                 "B": [14, 470, 15, 16, 113, 112, 11, 351, 353, 150, 116, 354, 454, 137, 471, 14]}
# and these after the fill (blazed first, they'd change what it finds: this one took the
# place of the black cross trail it leads to): the Main Trail to Fairbanks' black cross
# trail, down One Ledges (Jason, 2026-12-10)
REQUIRED_LATE = [[111, 337, 325, 328, 131]]   # Nemba Way, One Ledges, Three Ledges
AREA_NAMES = {"A": "Adams", "B": "Beaver Brook", "C": "College Rock", "F": "Fairbanks", "N": "NEMBA", "R": "Rocky Woods"}
LOOP_LEN = (1800, 6500, 3800)                # min, max, best (m)
MAIN_SHARE = 0.05                            # a main loop may share this much of its length with those before it
EXTRA_SHARE = 0.15                           # a loop added where busy trails are left: this much


def popularity(net):
    """Each edge's use, 0..1, against its own area's busy trails (so a quiet area's best
    trails count as well used there); an area with little data gets a flat 0.5 floor"""
    w = np.zeros(len(net.edges))
    by = defaultdict(list)
    for e in net.edges:
        by[e["zone"][:1]].append(e["id"])
    for z, ids in by.items():
        h = net.heat[ids].astype(float)
        ref = np.percentile(h, 85) if len(h) else 1
        if ref < 5:                          # too little data to say: everything middling
            w[ids] = 0.5 + 0.5 * np.minimum(1, h / 5)
        else:
            w[ids] = np.minimum(1, h / ref)
    return w


def ring_xy(net, cyc):
    """A loop's outline (page meters), its edges in order"""
    eids = list(cyc)
    adj = defaultdict(list)
    for eid in eids:
        e = net.edges[eid]
        adj[e["u"]].append(eid)
        adj[e["v"]].append(eid)
    start = net.edges[eids[0]]["u"]
    n, used, pts = start, set(), []
    for _ in range(len(eids)):
        nxt = next((x for x in adj[n] if x not in used), None)
        if nxt is None:
            break
        used.add(nxt)
        e = net.edges[nxt]
        p = e["xy"] if e["u"] == n else e["xy"][::-1]
        pts.append(p)
        n = net.other(nxt, n)
    return np.vstack(pts) if pts else np.zeros((0, 2))


def compactness(net, cyc):
    p = ring_xy(net, cyc)
    if len(p) < 4:
        return 0
    x, y = p[:, 0], p[:, 1]
    area = abs(np.dot(x, np.roll(y, 1)) - np.dot(y, np.roll(x, 1))) / 2
    L = net.length(cyc)
    return 4 * math.pi * area / (L * L)


def structural_loops(net, w, edges_ok):
    """For each edge, it and the most-used way back round to its start"""
    cost = {e["id"]: e["len"] * (1.6 - w[e["id"]]) for e in net.edges}
    out = set()
    for eid in edges_ok:
        e = net.edges[eid]
        dist, back = net.dijkstra(e["v"], cost, banned={eid}, allowed=edges_ok, target=e["u"])
        if e["u"] in dist:
            cyc = frozenset(net.path_edges(back, e["u"]) + [eid])
            if len(cyc) > 2:
                out.add(cyc)
    return out


def pair_loops(net, w, edges_ok, lo=700, hi=3500):
    """For pairs of junctions lo..hi m apart: the most-used way between them, and the
    most-used other way (sharing no trail or junction with it): a loop through both"""
    cost = {e["id"]: e["len"] * (1.6 - w[e["id"]]) for e in net.edges}
    deg = defaultdict(int)
    for eid in edges_ok:
        deg[net.edges[eid]["u"]] += 1
        deg[net.edges[eid]["v"]] += 1
    hubs = [n for n, d in deg.items() if d >= 3]
    inc = defaultdict(set)
    for eid in edges_ok:
        inc[net.edges[eid]["u"]].add(eid)
        inc[net.edges[eid]["v"]].add(eid)
    out = set()
    for a in hubs:
        dist, back = net.dijkstra(a, cost, allowed=edges_ok)
        far, _ = net.dijkstra(a, net.L, allowed=edges_ok)
        for b in hubs:
            if b == a or str(b) < str(a) or not (lo <= far.get(b, 0) <= hi):
                continue
            p1 = net.path_edges(back, b)
            inner = set(net.node_walk(p1) or [])
            inner.discard(a)
            inner.discard(b)
            banned = set(p1) | {x for n in inner for x in inc[n]}
            d2, b2 = net.dijkstra(a, cost, banned=banned, allowed=edges_ok, target=b)
            if b in d2:
                cyc = frozenset(p1 + net.path_edges(b2, b))
                if len(cyc) > 2:
                    out.add(cyc)
    return out


def is_simple_cycle(net, cyc):
    deg = defaultdict(int)
    for eid in cyc:
        e = net.edges[eid]
        deg[e["u"]] += 1
        deg[e["v"]] += 1
    return all(d == 2 for d in deg.values())


def main(heat_path, out_path, png=None):
    net = Net(heat_path)
    w = popularity(net)
    south = beyond_powerline(net)
    forest = {e["id"] for e in net.edges
              if e["zone"] and set(e["zone"]) <= FOREST and not e["rail"] and not e["props"].get("closed")
              and e["id"] not in south and e["zone"] != "N"}
    print("left out: %.1f km past the powerline, %.1f km of NEMBA's land" % (
        net.length(south) / 1000, net.length([e["id"] for e in net.edges if e["zone"] == "N" and e["id"] not in south]) / 1000))
    entrances = [k for k, n in net.nodes.items()
                 if n.get("entry") and (n["zone"] in FOREST or (not n["zone"] and n.get("props", {}).get("lot")))]
    # how far each node is from an entrance, by the trails
    L = net.L
    to_entry, _ = net.dijkstra(set(entrances), L)

    acts = net.activity_loops()
    cands = {c: n for c, n in acts.items() if c <= forest and is_simple_cycle(net, c)}
    for c in structural_loops(net, w, forest) | pair_loops(net, w, forest):
        if is_simple_cycle(net, c):
            cands.setdefault(c, 0)
    print("candidate loops: %d (%d from activities)" % (len(cands), sum(1 for v in cands.values() if v)))

    def score(cyc, count, z):
        Ltot = net.length(cyc)
        inz = sum(net.edges[e]["len"] for e in cyc if net.edges[e]["zone"][:1] == z) / Ltot
        if inz < 0.55 or not (LOOP_LEN[0] <= Ltot <= LOOP_LEN[1]):
            return 0
        use = sum(w[e] * net.edges[e]["len"] for e in cyc) / Ltot
        fit = math.exp(-((Ltot - LOOP_LEN[2]) / 2200) ** 2)
        nodes = {net.edges[e]["u"] for e in cyc} | {net.edges[e]["v"] for e in cyc}
        d = min(to_entry.get(n, 9e9) for n in nodes)
        near = math.exp(-d / 800)
        round_ = (0.3 + compactness(net, cyc)) ** 0.5
        return use ** 1.5 * fit * (0.5 + 0.5 * near) * round_ * (1 + 0.15 * math.log1p(count)) * inz

    from fill import sign_path
    loops = {z: frozenset(sign_path(net, labs)) for z, labs in LOOPS_BY_HAND.items()}
    by_hand = set().union(*loops.values()) if loops else set()
    taken = set()                       # the main loops' sharing is with each other; a loop by hand is as asked
    for z, cyc in loops.items():
        print("%s loop (by hand): %.1f km, %d edges" % (z, net.length(cyc) / 1000, len(cyc)))
    for z in AREAS:
        if z in loops:                  # set by hand: taken in its turn, as its own pick would be
            taken |= loops[z]
            continue
        best = None
        for cyc, count in cands.items():
            if sum(net.edges[e]["len"] for e in cyc & taken) > MAIN_SHARE * net.length(cyc):
                continue
            s = score(cyc, count, z)
            if s > 0 and (best is None or s > best[0]):
                best = (s, cyc, count)
        if best:
            s, cyc, count = best
            loops[z] = cyc
            taken |= cyc
            print("%s loop: %.1f km, %d edges, use %.2f, round %.2f, run %dx, score %.3f" % (
                z, net.length(cyc) / 1000, len(cyc), sum(w[e] * net.edges[e]["len"] for e in cyc) / net.length(cyc),
                compactness(net, cyc), count, s))
        else:
            print("%s: no loop" % z)
    taken |= by_hand
    # More loops where busy trails are left: the best loop sharing little with the rest
    for k in range(4):
        best = None
        for cyc, count in cands.items():
            Lc = net.length(cyc)
            if not (LOOP_LEN[0] <= Lc <= 5000):
                continue
            shared = sum(net.edges[e]["len"] for e in cyc & taken)
            if shared > EXTRA_SHARE * Lc:
                continue
            new = cyc - taken
            use = sum(w[e] * net.edges[e]["len"] for e in new) / max(1, net.length(new))
            heat_new = sum(net.heat[e] * net.edges[e]["len"] for e in new)
            if use < 0.6:
                continue
            s = heat_new * (0.3 + compactness(net, cyc)) ** 0.5
            if best is None or s > best[0]:
                best = (s, cyc, use)
        if not best:
            break
        s, cyc, use = best
        zc = defaultdict(float)
        for e in cyc:
            zc[net.edges[e]["zone"][:1]] += net.edges[e]["len"]
        z = max(zc, key=zc.get)
        name = z + str(sum(1 for x in loops if x[0] == z) + 1)
        while name in loops:
            name = name[0] + str(int(name[1:]) + 1)
        loops[name] = cyc
        taken |= cyc
        print("%s loop (more): %.1f km, use %.2f, round %.2f" % (name, net.length(cyc) / 1000, use, compactness(net, cyc)))
    # The Main Trail round NEMBA's land: from the junction south of N16, on along it to the
    # first loop it meets
    main_edges = main_trail(net, loops)
    print("Main Trail: %.1f km, from J%s" % (net.length(main_edges) / 1000, MAIN_FROM))
    from design_more import cross_cuts, connectors
    cuts = cross_cuts(net, w, loops, forest, ring_xy, per_km=1.0, min_use=0.15)
    lines = dict(loops, NM=frozenset(main_edges))
    conns = connectors(net, w, lines, forest | set(main_edges), entrances, cuts)
    from fill import fill, add_required, sign_path
    def paths(lst):
        return [("%s" % ("-".join(map(str, x)) if isinstance(x, list) else x),
                 sign_path(net, x) if isinstance(x, list) else
                 [e["id"] for e in sorted(net.edges, key=lambda e: e["id"]) if e["name"] == x])
                for x in lst]
    required, late = paths(REQUIRED), paths(REQUIRED_LATE)
    for what, p in required:
        forest |= set(p)
    add_required(net, w, loops, cuts, conns, main_edges, forest, required)
    fill(net, w, loops, cuts, conns, main_edges, forest, ring_xy)
    for what, p in late:
        forest |= set(p)
    add_required(net, w, loops, cuts, conns, main_edges, forest, late)
    json.dump({"loops": {z: sorted(c) for z, c in loops.items()},
               "main": main_edges,
               "forest": sorted(forest | set(main_edges)),
               "cuts": {z: [list(p) for p in lst] for z, lst in cuts.items()},
               "connectors": [{"ends": [a, b], "edges": p} for a, b, p in conns]}, open(out_path, "w"))
    forest |= set(main_edges)
    blazed = set().union(*loops.values()) | {e for l in cuts.values() for p in l for e in p} | \
        {e for a, b, p in conns for e in p} | set(main_edges)
    tot = sum(net.edges[e]["len"] for e in forest)
    tot_use = sum(net.edges[e]["len"] * net.heat[e] for e in forest)
    print("blazed %.1f of %.1f km (%.0f%%), %.0f%% of the use (track-km)" % (
        net.length(blazed) / 1000, tot / 1000, 100 * net.length(blazed) / tot,
        100 * sum(net.edges[e]["len"] * net.heat[e] for e in blazed) / tot_use))
    if png:
        preview(net, w, dict(loops, NM=main_edges), cuts, conns, png)


def beyond_powerline(net):
    """The edges on or past (south of) the power line: its trail, extended at both ends"""
    pw = [e for e in net.edges if e["name"] == "Powerlines"]
    pts = np.vstack([e["xy"] for e in sorted(pw, key=lambda e: e["id"])])
    pts = pts[np.argsort(pts[:, 0])]
    x, y = pts[:, 0], pts[:, 1]

    def line_y(px):
        if px < x[0]:
            k = (y[min(20, len(y) - 1)] - y[0]) / max(1e-6, x[min(20, len(x) - 1)] - x[0])
            return y[0] + k * (px - x[0])
        if px > x[-1]:
            k = (y[-1] - y[max(0, len(y) - 21)]) / max(1e-6, x[-1] - x[max(0, len(x) - 21)])
            return y[-1] + k * (px - x[-1])
        return np.interp(px, x, y)
    out = set(e["id"] for e in pw)
    for e in net.edges:
        m = e["xy"][len(e["xy"]) // 2]
        if m[1] < line_y(m[0]) + 5:
            out.add(e["id"])
    return out


def main_trail(net, loops):
    on = {n for c in loops.values() for e in c for n in (net.edges[e]["u"], net.edges[e]["v"])}
    eids = sorted((e for e in net.edges if e["name"] == MAIN_TRAIL), key=lambda e: e["id"])
    walk, n = [], MAIN_FROM
    first = next(e for e in eids if {e["u"], e["v"]} == {MAIN_FROM, MAIN_TOWARD})
    for _ in range(len(eids)):
        nxt = first if not walk else next((e for e in eids if n in (e["u"], e["v"]) and e["id"] not in walk), None)
        if nxt is None:
            break
        walk.append(nxt["id"])
        n = net.other(nxt["id"], n)
        if n in on:
            break
    return walk


COLORS = {"NM": (140, 60, 200), "A": (220, 40, 40), "B": (30, 100, 220), "C": (240, 190, 0), "F": (240, 120, 0), "N": (140, 60, 200), "B2": (230, 90, 160), "R2": (120, 75, 40), "C2": (0, 170, 190), "A2": (120, 75, 40), "F2": (230, 90, 160), "N2": (0, 170, 190),
          "R": (20, 150, 70)}


def preview(net, w, loops, cuts, conns, png, scale=0.35):
    from PIL import Image, ImageDraw
    allxy = np.vstack([e["xy"] for e in net.edges if e["zone"] and set(e["zone"]) <= FOREST | {""}])
    x0, y0 = allxy.min(0) - 100
    x1, y1 = allxy.max(0) + 100
    W, H = int((x1 - x0) * scale), int((y1 - y0) * scale)
    im = Image.new("RGB", (W, H), "white")
    dr = ImageDraw.Draw(im)

    def P(p):
        return [((x - x0) * scale, (y1 - y) * scale) for x, y in p]
    for e in net.edges:
        dr.line(P(e["xy"]), fill=(185, 185, 185) if not e["rail"] else (60, 60, 60), width=1 + int(3 * w[e["id"]]))
    for z, cyc in loops.items():
        for eid in cyc:
            dr.line(P(net.edges[eid]["xy"]), fill=COLORS[z], width=6)
    for z, lst in cuts.items():
        for path in lst:
            for eid in path:
                dr.line(P(net.edges[eid]["xy"]), fill=(90, 90, 90), width=5)
                dr.line(P(net.edges[eid]["xy"]), fill=(255, 255, 255), width=3)
    for a, b, path in conns:
        ca, cb = COLORS.get(a, (0, 0, 0)), COLORS.get(b, (0, 0, 0))
        for eid in path:
            p = net.edges[eid]["xy"]
            for k in range(0, len(p) - 1, 8):     # 40 m dashes, one end's color, then the other's
                dr.line(P(p[k:k + 9]), fill=ca if (k // 8) % 2 == 0 else cb, width=4)
    for k, n in net.nodes.items():
        if n.get("entry"):
            (x, y), = P([n["xy"]])
            dr.rectangle([x - 5, y - 5, x + 5, y + 5], outline=(0, 0, 0), width=2)
    im.save(png)
    print("preview", png, W, H)


if __name__ == "__main__":
    main(*sys.argv[1:4])
