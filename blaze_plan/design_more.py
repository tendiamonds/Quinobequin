"""Cross-cuts and connectors for design.py"""
from collections import defaultdict

import numpy as np


def inside(poly, pts):
    """Which of pts are inside the polygon poly (ray casting)"""
    x, y = pts[:, 0][:, None], pts[:, 1][:, None]
    ax, ay = poly[:, 0][None], poly[:, 1][None]
    bx, by = np.roll(poly[:, 0], -1)[None], np.roll(poly[:, 1], -1)[None]
    cond = (ay > y) != (by > y)
    xint = ax + (y - ay) * (bx - ax) / np.where(by == ay, 1e-9, by - ay)
    return (cond & (x < xint)).sum(1) % 2 == 1


def loop_order(net, cyc):
    """A loop's nodes in order round it, with the distance to each from the first"""
    eids = list(cyc)
    adj = defaultdict(list)
    for eid in eids:
        e = net.edges[eid]
        adj[e["u"]].append(eid)
        adj[e["v"]].append(eid)
    n = net.edges[eids[0]]["u"]
    order, at, used, d = [], {}, set(), 0.0
    for _ in range(len(eids)):
        order.append(n)
        at[n] = d
        nxt = next((x for x in adj[n] if x not in used), None)
        if nxt is None:
            break
        used.add(nxt)
        d += net.edges[nxt]["len"]
        n = net.other(nxt, n)
    return order, at, d


def cross_cuts(net, w, loops, forest, ring_xy, per_km=0.4, min_use=0.3):
    """Inside each loop, the best-used ways across it: from one point on it to another,
    on trails off every loop, that split it into two loops each a fair share of it"""
    cost = {e["id"]: e["len"] * (1.6 - w[e["id"]]) for e in net.edges}
    on_loops = set().union(*loops.values())
    loop_nodes = {n for c in loops.values() for e in c for n in (net.edges[e]["u"], net.edges[e]["v"])}
    out = {}
    for z, cyc in loops.items():
        poly = ring_xy(net, cyc)
        order, at, Ltot = loop_order(net, cyc)
        inner = {eid for eid in forest - on_loops if inside(poly, net.edges[eid]["xy"]).mean() > 0.8}
        chosen = []
        want = max(1, int(round(Ltot / 1000 * per_km)))
        used_edges = set()
        for _ in range(want):
            best = None
            for a in order:
                dist, back = net.dijkstra(a, cost, allowed=inner - used_edges)
                for b in order:
                    if b == a or b not in dist or str(b) < str(a):
                        continue
                    p = net.path_edges(back, b)
                    if not p:
                        continue
                    walk = net.node_walk(p)
                    if walk is None or any(n in loop_nodes for n in walk[1:-1]):
                        continue
                    arc = abs(at[a] - at[b])
                    arc = min(arc, Ltot - arc)
                    pl = net.length(p)
                    if arc < 0.2 * Ltot or pl > 0.6 * Ltot or pl < 120:
                        continue
                    use = sum(w[e] * net.edges[e]["len"] for e in p) / pl
                    s = use * (0.5 + 0.5 * arc / (Ltot / 2))
                    if best is None or s > best[0]:
                        best = (s, p, arc, pl)
            if not best or best[0] < min_use:
                break
            s, p, arc, pl = best
            chosen.append(p)
            used_edges |= set(p)
            print("  %s cross-cut %.0f m (use %.2f): loops of %.1f and %.1f km" % (
                z, pl, s, (arc + pl) / 1000, (Ltot - arc + pl) / 1000))
        out[z] = chosen
    return out


EXTRA_MAX_M = 1500    # an extra connector: no longer than this,
EXTRA_USE = 0.35      # and at least this well used


def connectors(net, w, loops, forest, entrances, cuts):
    """The best-used ways between loops (a spanning tree, cheapest first, and any other
    short and well used), and from each entrance off the blazed trails to the nearest"""
    cost = {e["id"]: e["len"] * (1.6 - w[e["id"]]) for e in net.edges}
    on_loops = set().union(*loops.values())
    cut_edges = {e for l in cuts.values() for p in l for e in p}
    nodes_of = {z: {n for e in c for n in (net.edges[e]["u"], net.edges[e]["v"])} for z, c in loops.items()}
    ok = {e for e in forest} - on_loops - cut_edges
    pair = {}
    zs = list(loops)
    for i, a in enumerate(zs):
        dist, back = net.dijkstra(nodes_of[a], cost, allowed=ok)
        for b in zs[i + 1:]:
            t = min((n for n in nodes_of[b] if n in dist), key=lambda n: dist[n], default=None)
            if t is None:
                continue
            p = net.path_edges(back, t)
            walk = net.node_walk(p) or []
            if any(n in nodes_of[c] for c in zs if c not in (a, b) for n in walk[1:-1]):
                continue                      # through another loop: that's two connectors
            pair[(a, b)] = (dist[t], p)
    group = {z: z for z in zs}

    def find(z):
        while group[z] != z:
            z = group[z]
        return z
    out = []
    for (a, b), (c, p) in sorted(pair.items(), key=lambda kv: kv[1][0]):
        if find(a) != find(b):
            group[find(a)] = find(b)
            out.append((a, b, p))
            print("  connector %s-%s: %.0f m" % (a, b, net.length(p)))
    have = {(a, b) for a, b, p in out}
    used = {e for a, b, p in out for e in p}
    for (a, b), (c, p) in sorted(pair.items(), key=lambda kv: kv[1][0]):
        L = net.length(p)
        if (a, b) not in have and L < EXTRA_MAX_M and sum(w[e] * net.edges[e]["len"] for e in p) / max(1, L) > EXTRA_USE:
            out.append((a, b, p))
            used |= set(p)
            print("  connector %s-%s (extra, well used): %.0f m" % (a, b, L))
    # a second way between neighbors: another well-used one, sharing no trail with the first
    for (a, b), (c, p) in sorted(pair.items(), key=lambda kv: kv[1][0]):
        if net.length(p) > EXTRA_MAX_M:
            continue
        dist, back = net.dijkstra(nodes_of[a], cost, allowed=ok - used)
        t = min((n for n in nodes_of[b] if n in dist), key=lambda n: dist[n], default=None)
        if t is None:
            continue
        q = net.path_edges(back, t)
        Lq = net.length(q)
        walk = net.node_walk(q) or []
        if any(n in nodes_of[c] for c in zs if c not in (a, b) for n in walk[1:-1]):
            continue
        if q and Lq < EXTRA_MAX_M and sum(w[e] * net.edges[e]["len"] for e in q) / Lq > EXTRA_USE:
            out.append((a, b, q))
            used |= set(q)
            print("  connector %s-%s (a second way): %.0f m" % (a, b, Lq))
    blazed = set().union(*nodes_of.values())
    for a, b, p in out:
        blazed |= set(net.node_walk(p) or [])
    for p in [q for l in cuts.values() for q in l]:
        blazed |= set(net.node_walk(p) or [])
    for en in entrances:
        if en in blazed:
            continue
        dist, back = net.dijkstra(en, cost, allowed=ok | on_loops | cut_edges)
        t = min((n for n in blazed if n in dist), key=lambda n: dist[n], default=None)
        if t is None:
            continue
        p = [e for e in net.path_edges(back, t) if e not in on_loops and e not in cut_edges]
        if p:
            lab = net.nodes[en].get("sign") or net.nodes[en].get("props", {}).get("lot") or str(en)
            dest = next((z for z, ns in nodes_of.items() if t in ns), "trails")
            out.append(("in:" + lab, dest, p))
            print("  from %s to %s: %.0f m" % (lab, dest, net.length(p)))
    return out
