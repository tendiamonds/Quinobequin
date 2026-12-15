"""Sign plans for Highland (H) and Miller Hill (M) in Wenakeening's style, from the
trails as they're named (H) and blazed (M) in our data; and Wenakeening's own (W): its posts
as they are, with what we'd add. Usage: hm.py heat.pkl OUT.json"""
import json
import sys
from collections import defaultdict

from net import Net
from heat import xy as xy_of
import signplan

HEX = {"white": "#ffffff", "blue": "#1e6fd9", "yellow": "#f2c200", "orange": "#f07800", "red": "#d62828",
       "blue_triangles": "#1e6fd9", "orange_triangles": "#f07800", "yellow_dots": "#f2c200"}
M_NAMES = {"orange": "Orange Trail", "orange_triangles": "Orange Triangle Trail", "blue": "Blue Trail",
           "blue_triangles": "Blue Triangle Trail", "white": "White Trail", "yellow_dots": "Yellow Dot Trail",
           "yellow": "Yellow Trail"}     # not "Yellow Stripe" (Jason, 2026-12-15): as the Orange Trail
PARKING = {"H": [("Highland Town Forest Parking", 589), ("Highland Street Parking", 523)],
           "M": [("Pinecrest Parking", 620)]}    # the lot behind Pinecrest Golf Course (Jason, 2026-12-15; was Burnap Road)
# Miller Hill's other ways in, by their streets (Jason, 2026-12-15): one blade each, at the post
# where its path leaves the blazed trails (the way in itself, where it's a post), or at a post
# given; by data number: (street, its way in[, the post]). Pinecrest Road's at the Yellow
# Trail's junction with the Yellow Dot (488), where you'd turn for it; Beatrice Lane's
# path isn't blazed, so no blade (Jason: downplayed as a way out)
M_WAYS_IN = [("Highland Street", 486), ("Gorwin Drive", 499), ("Ridge Road", 500),
             ("Pinecrest Road", 593, 488)]
# The posts with a blade to Pinecrest Parking, by hand (Jason, 2026-12-15), by data number: the
# Orange Trail's fork (M2 then), the Orange and White (M4), the Orange and Blue Triangle (M7),
# the White and Yellow Dot (M11), the Blue and Yellow Dot (M16)
M_LOT_AT = [498, 519, 496, 489, 506]
# A trail's blade and the way out it leads to on one (Jason, 2026-12-15: M17 as numbered then),
# where they point alike: {post: (its trail, the way out, the blade's text)}
M_TRAIL_TO = {488: ("Yellow Trail", "Pinecrest Road", "Yellow Trail to Pinecrest Rd")}

# Wenakeening (Jason, 2026-12-15): the Land Trust's trails and blazes, and its posts as they
# are (Jason's walk and photos, 2026-12-13, NOTES item 11), by data number: what's on each
# now. We'd add the blazed trails each is missing (every blazed trail at every post) and a
# number plate; their blades to parking, the rail trail and Idylbrook stay as they are. Not
# Medway's part (its white trail to Idylbrook isn't the Land Trust's).
W_TRAILS = [("Outer Loop", "red", "loop"), ("Upper Cross Trail", "orange", "cut"),
            ("Middle Cross Trail", "blue", "cut"), ("Lower Cross Trail", "yellow", "cut")]
W_DESTS = [("Summer Street Parking", [571, 586]), ("Highland Street Parking", [588]),
           ("To Upper Charles Rail Trail", [639, 640]),
           ("To Idyllbrook Recreation Area", [612])]      # as the blade spells it (Medway: Idylbrook)
W_ONE = 562            # numbered round the loop, clockwise, from the rail trail's way in
# How each post faces, from Jason's photos (2026-12-13; checked 2026-12-15: every cross trail's
# blade ↑): {post: the next junction straight ahead of you reading it}, by data number; the
# cross trails' posts face up their cross trail, W1 the rail trail, W10 the path to the lot
# (its trail end, by the post: "lot"), W8 its face with the rail trail, the Outer Loop ↑ →
W_FACE_TOWARD = {561: 586, 566: 559, 564: 563, 563: 564, 559: 566, 586: 561, 562: 639, 567: 559, 571: "lot"}
# The signs as they are, permanent (Jason, 2026-12-15), from his photos: {post: [(blade,
# kind, arrows, face)]}, face the degrees from the front face round the post (90: a face at
# right angles; 180: the back), arrows as you read each face. W3 and W5 have two faces at
# right angles, W8 two back to back; the blades to Highland Street and Summer Street have no
# disc (not the spurs' red: as they are)
W_SIGNS = {562: [("To Upper Charles Rail Trail", "way", ["ahead"], 0)],                       # broken in two
           561: [("Upper Cross Trail", "cut", ["ahead"], 0)],
           586: [("Upper Cross Trail", "cut", ["ahead"], 0)],
           566: [("Middle Cross Trail", "cut", ["ahead"], 0), ("To Upper Charles Rail Trail", "way", ["ahead"], 90)],
           559: [("Middle Cross Trail", "cut", ["ahead"], 0), ("To Upper Charles Rail Trail", "way", ["ahead"], 0)],
           564: [("Lower Cross Trail", "cut", ["ahead"], 0)],
           563: [("Lower Cross Trail", "cut", ["ahead"], 0)],
           571: [("Summer Street Parking", "way", ["ahead"], 0)],
           576: [("Outer Loop", "loop", ["left", "right"], 0), ("Highland Street Parking", "way", ["right"], 90)],
           557: [("Outer Loop", "loop", ["left", "right"], 0)],
           567: [("Outer Loop", "loop", ["ahead", "right"], 0), ("To Upper Charles Rail Trail", "way", ["ahead"], 0),
                 ("Outer Loop", "loop", ["left"], 180), ("To Idyllbrook Recreation Area", "way", ["ahead"], 180)]}
W_NOW = {n: sorted({b[0] for b in bs}) for n, bs in W_SIGNS.items()}   # each post's blades there now
# The paths from the lots to the loop, as the plan's spurs (Jason, 2026-12-15): red dots, the
# loop's color, from a way in to the loop. [(its way in, where it meets the loop, its name,
# its blaze now)]: the Highland Street path is red now (in the trail data: not the loop), the
# Summer Street path isn't blazed
W_SPURS = [(588, 576, "Highland Street Parking to Outer Loop", "red"),
           (("lot", 571), 571, "Summer Street Parking to Outer Loop", None)]
# A numbered post at every way in (Jason, 2026-12-15): where there's none, a new one, numbered
# after the loop's, the nearest it first (for illustration: where there's a kiosk it might
# carry the sign). {data number: its blades}; the Summer Street lot (by W10, 571) has no
# intersection, so its post is at the end of its path nearest the lot, which isn't blazed
W_NEW = {588: [{"text": "To Outer Loop", "kind": "spur", "color": HEX["red"], "arrows": ["ahead"]}],
         ("lot", 571): [{"text": "To Outer Loop", "kind": "spur", "color": HEX["red"], "arrows": ["ahead"]}]}


def lot_node(net, key):
    """A way in, by data number; or ("lot", a post): the trail end nearest that post's lot"""
    if not isinstance(key, tuple):
        assert net.nodes[key].get("entry"), key
        return key
    lo, la = net.nodes[key[1]]["props"]["drive_to"]
    (x, y), = xy_of([(lo, la)])
    return min((m for m in net.nodes if len(net.adj[m]) == 1),
               key=lambda m: (net.nodes[m]["xy"][0] - x) ** 2 + (net.nodes[m]["xy"][1] - y) ** 2)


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


def blazed_edges(net, z, color):
    out = set()
    for ti, es, seq in trail_chains(net, z):
        for c, a, b in es[0]["props"].get("blazes") or []:
            if c == color and a in seq and b in seq:
                i, j = sorted((seq.index(a), seq.index(b)))
                out.update(e["id"] for e in es[i:j])
    return sorted(out)


def wenakeening(net):
    """Wenakeening's posts as they are, each blade marked now or to add, and the number plates
    we'd add, numbered round the Outer Loop"""
    from design_more import loop_order
    from design import ring_xy
    import numpy as np
    routes = [{"key": "W:" + c, "name": nm, "kind": k, "role": "cross", "area": "W", "color": HEX[c], "blaze": c,
               "edges": blazed_edges(net, "W", c)} for nm, c, k in W_TRAILS]
    # the spurs: the way from the lot to the loop, off the loop's red
    spurs = []
    red = set(routes[0]["edges"])
    for key, at, nm, now in W_SPURS:
        lot = lot_node(net, key)
        dist, back = net.dijkstra(at, net.L)
        es, n = [], lot
        while n != at:
            es.append(back[n])
            n = net.other(back[n], n)
        assert set(es) <= red if now == "red" else not set(es) & red, ("spur", nm)
        red -= set(es)
        spurs.append({"key": "W:spur:%s" % (lot,), "name": nm, "kind": "spur", "area": "W", "color": HEX["red"],
                      "blaze": "red dots", "blazed_now": now, "edges": sorted(es), "at": at})
    routes[0]["edges"] = sorted(red)
    dests = [{"name": nm, "nodes": ns, "max_m": 2500} for nm, ns in W_DESTS]
    ways = {n: [t for t in now if t in dict(W_DESTS)] for n, now in W_NOW.items()}
    # its posts stand already (Jason, 2026-12-15): none turned; each faces as its photo has it
    from signplan import bearing_from
    lot_end = lot_node(net, ("lot", 571))
    faces = {}
    for n, to in W_FACE_TOWARD.items():
        to = lot_end if to == "lot" else to
        eid = next(e for e, m in net.adj[n] if m == to)
        faces[n] = bearing_from(net, eid, n)
    p = signplan.plan(net, routes, dests, posts=sorted(W_NOW), ways=ways, turn=False, faces=faces)
    assert sorted(p) == sorted(W_NOW), "a post merged or lost"
    color = {r["name"]: r["color"] for r in routes}
    for n, v in p.items():
        assert {b["text"] for b in v["blades"]} >= set(W_NOW[n]), ("a blade there now is missing", n)
        # the blades there now, as they are, face by face; then what we'd add, on the front
        now = [{"text": t, "kind": k, "color": color.get(t) if k != "way" else None, "arrows": a, "face": f}
               for t, k, a, f in W_SIGNS[n]]
        v["blades"] = now + [dict(b, add=True, face=0) for b in v["blades"] if b["text"] not in W_NOW[n]]
    loop = routes[0]["edges"]
    order, at, Ltot = loop_order(net, loop)
    ring = ring_xy(net, loop)
    x, y = ring[:, 0], ring[:, 1]
    if np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1)) > 0:
        order = order[::-1]                        # counterclockwise as walked: turn it round
    order = [n for n in order if n in p]
    k = order.index(W_ONE)
    for i, n in enumerate(order[k:] + order[:k]):
        p[n]["id"] = "W%d" % (i + 1)
        p[n]["plate_add"] = True
    assert all("id" in v for v in p.values()), "a post off the loop"
    loop_nodes = {x for e in routes[0]["edges"] for x in (net.edges[e]["u"], net.edges[e]["v"])}
    from_loop, _ = net.dijkstra(loop_nodes, net.L)
    new = []
    for key, blades in W_NEW.items():
        n = lot_node(net, key)
        assert n not in p, n
        new.append((from_loop.get(n, 9e9), str(n), n, blades))
    for i, (_, _, n, blades) in enumerate(sorted(new)):
        p[n] = {"id": "W%d" % (len(order) + i + 1), "plate_add": True, "new_post": True,
                "blades": [dict(b, add=True) for b in blades]}
    return routes + spurs, p


def miller_hill(net, routes, dests, p):
    """Miller Hill's posts again: the lot's blades at the posts given (M_LOT_AT), each
    street's at its one post, and the numbers, M1 at the lot, then by the trails from it"""
    posts = [int(k) if str(k).isdigit() else k for k in p]
    ways = {n: [] for n in posts}
    lot = dests[0]
    dist, _ = net.dijkstra(set(lot["nodes"]), net.L)
    for n in M_LOT_AT:
        assert n in ways, ("no post there", n)
        ways[n].append(lot["name"])
    streets = [{"name": w[0], "nodes": [w[1]], "max_m": 9e9} for w in M_WAYS_IN]
    for s, w in zip(streets, M_WAYS_IN):
        dd, _ = net.dijkstra(set(s["nodes"]), net.L)
        at = w[2] if len(w) > 2 else min(posts, key=lambda m: (dd.get(m, 9e9), str(m)))
        assert at in ways, ("no post there", w)
        ways[at].append(s["name"])
    for n in ways:
        ways[n] = sorted(set(ways[n]))
    p = signplan.plan(net, routes, dests + streets, posts=posts, ways=ways)
    assert sorted(p, key=str) == sorted(posts, key=str), "a post merged or lost"
    for n, (trail, way, text) in M_TRAIL_TO.items():
        bs = p[n]["blades"]
        t = next(b for b in bs if b["text"] == trail)
        w = next(b for b in bs if b["text"] == way)
        assert t["arrows"] == w["arrows"], ("they point apart", n, t["arrows"], w["arrows"])
        t.update(text=text, to=[way])           # the plan page's ways out count it for the way
        bs.remove(w)
    for i, n in enumerate(sorted(p, key=lambda m: (dist.get(m, 9e9), str(m)))):
        p[n]["id"] = "M%d" % (i + 1)
    return p


def main(heat, out):
    net = Net(heat)
    res = {}
    for z in "HM":
        routes = routes_for(net, z)
        dests = [{"name": nm, "nodes": [n], "max_m": 2500} for nm, n in PARKING[z]]
        p = signplan.plan(net, routes, dests)
        if z == "M":
            p = miller_hill(net, routes, dests, p)
        zone_edges = [e for e in net.edges if net.nodes[e["u"]]["zone"] == z or net.nodes[e["v"]]["zone"] == z]
        blazed = set(x for r in routes for x in r["edges"])
        unbl = [e for e in zone_edges if e["id"] not in blazed]
        print("== %s: %d routes, %.1f of %.1f km on them; %d posts, %d blades" % (
            z, len(routes), net.length(blazed) / 1000, net.length([e["id"] for e in zone_edges]) / 1000, len(p),
            sum(len(v["blades"]) for v in p.values())))
        for r in routes:
            print("   %-24s %.2f km" % (r["name"], net.length(r["edges"]) / 1000))
        for n, v in sorted(p.items(), key=lambda kv: (len(kv[1].get("id", "")), kv[1].get("id", ""), str(net.nodes[kv[0]].get("sign") or kv[0]))):
            lab = v.get("id") or net.nodes[n].get("sign") or ("J%s" % n)
            print("   %-5s %s" % (lab, " | ".join(signplan.blade_text(b) for b in v["blades"])))
        res[z] = {"routes": routes, "posts": {str(k): v for k, v in p.items()},
                  "unblazed_m": round(net.length([e["id"] for e in unbl]))}
    routes, p = wenakeening(net)
    print("== W: %d posts, %d blades, %d to add" % (len(p), sum(len(v["blades"]) for v in p.values()),
                                                   sum(1 for v in p.values() for b in v["blades"] if b.get("add"))))
    for n, v in sorted(p.items(), key=lambda kv: int(kv[1]["id"][1:])):
        print("   %-4s %-4s %s" % (v["id"], n, " | ".join(("+" if b.get("add") else "") + signplan.blade_text(b) for b in v["blades"])))
    res["W"] = {"routes": routes, "posts": {str(k): v for k, v in p.items()}}
    json.dump(res, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=0)


if __name__ == "__main__":
    main(*sys.argv[1:3])
