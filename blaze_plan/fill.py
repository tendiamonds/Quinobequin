"""More cross trails and connectors: repeatedly the best-used unblazed way between two
points on the loops, their cross trails or the Main Trail (150 m to 1.2 km, its middle
off every blazed trail). Inside one loop it's a cross trail of that loop; else a
connector between the loops at its ends."""
from collections import defaultdict

from design_more import inside


def fill(net, w, loops, cuts, conns, main_edges, forest, ring_xy, n_max=10, min_use=0.5, lo=150, hi=1200):
    cost = {e["id"]: e["len"] * (1.6 - w[e["id"]]) for e in net.edges}
    polys = {z: ring_xy(net, c) for z, c in loops.items()}

    def owners():
        own = defaultdict(set)
        for z, c in loops.items():
            for e in c:
                own[net.edges[e]["u"]].add(z)
                own[net.edges[e]["v"]].add(z)
        for z, lst in cuts.items():
            for p in lst:
                for n in net.node_walk(p) or []:
                    own[n].add(z)
        for e in main_edges:
            own[net.edges[e]["u"]].add("NM")
            own[net.edges[e]["v"]].add("NM")
        return own

    added = []
    for _ in range(n_max):
        blazed = set().union(*loops.values()) | {e for l in cuts.values() for p in l for e in p} | \
            {e for a, b, p in conns for e in p} | set(main_edges)
        bnodes = {n for e in blazed for n in (net.edges[e]["u"], net.edges[e]["v"])}
        own = owners()
        free = forest - blazed
        best = None
        for s in own:
            dist, back = net.dijkstra(s, cost, allowed=free)
            for t in own:
                if t == s or str(t) < str(s) or t not in dist:
                    continue
                p = net.path_edges(back, t)
                walk = net.node_walk(p) or []
                if not p or any(n in bnodes for n in walk[1:-1]):
                    continue
                L = net.length(p)
                if not (lo <= L <= hi):
                    continue
                use = sum(w[e] * net.edges[e]["len"] for e in p) / L
                if use < min_use:
                    continue
                score = use * L
                if best is None or score > best[0]:
                    best = (score, s, t, p, use, L)
        if not best:
            break
        score, s, t, p, use, L = best
        common = [z for z in own[s] & own[t] if z in loops]
        z_in = common[0] if common else None      # back to the same loop, inside it or out: a cross trail
        if z_in:
            cuts.setdefault(z_in, []).append(p)
            kind = "cross trail in %s" % z_in
        else:
            a = sorted(own[s])[0]
            b = sorted(own[t] - {a})[0] if own[t] - {a} else sorted(own[t])[0]
            conns.append((a, b, p))
            kind = "connector %s-%s" % (a, b)
        added.append(kind)
        print("  fill: %s, %.0f m (use %.2f)" % (kind, L, use))
    return added


def sign_path(net, labels):
    """The trails from place to place along labels (intersections' data numbers, or sign
    labels), each leg the shortest way"""
    by = {n.get("sign"): k for k, n in net.nodes.items() if n.get("sign")}
    by.update({k: k for k in net.nodes})
    out = []
    for a, b in zip(labels, labels[1:]):
        direct = [e for e in net.edges if {e["u"], e["v"]} == {by[a], by[b]}]
        if direct:                       # a trail straight from one sign to the other: that one
            prev = net.edges[out[-1]]["name"] if out else None
            same = [e for e in direct if e["name"] == prev]   # of two, the one going on along the same trail
            out.append(min(same or direct, key=lambda e: e["len"])["id"])
            continue
        # else the way along one trail, if one trail joins them; else the shortest way
        best = None
        for name in {e["name"] for eid, m in net.adj[by[a]] for e in [net.edges[eid]] if e["name"]}:
            ok = {e["id"] for e in net.edges if e["name"] == name}
            dist, back = net.dijkstra(by[a], net.L, allowed=ok, target=by[b])
            if by[b] in dist and (best is None or dist[by[b]] < best[0]):
                best = (dist[by[b]], net.path_edges(back, by[b]))
        if best:
            out += best[1]
            continue
        dist, back = net.dijkstra(by[a], net.L, target=by[b])
        out += net.path_edges(back, by[b])
    return out


def add_required(net, w, loops, cuts, conns, main_edges, forest, required):
    """Blaze the trails asked for (required: [(what, path edges)]): each run of them not
    yet blazed, joined at a loose end to the nearest blazed trail, is a cross trail if
    both its ends are on one loop, else a connector"""
    cost = {e["id"]: e["len"] * (1.6 - w[e["id"]]) for e in net.edges}

    def state():
        blazed = set().union(*loops.values()) | {e for l in cuts.values() for p in l for e in p} | \
            {e for a, b, p in conns for e in p} | set(main_edges)
        own = defaultdict(set)
        for z, c in loops.items():
            for e in c:
                own[net.edges[e]["u"]].add(z)
                own[net.edges[e]["v"]].add(z)
        for z, lst in cuts.items():
            for p in lst:
                for n in net.node_walk(p) or []:
                    own[n].add(z)
        for a, b, p in conns:
            for n in net.node_walk(p) or []:
                own[n] |= {x for x in (a, b) if x in loops or x == "NM"}
        for e in main_edges:
            own[net.edges[e]["u"]].add("NM")
            own[net.edges[e]["v"]].add("NM")
        return blazed, own
    for what, path in required:
        blazed, own = state()
        walk = net.node_walk(path)
        if walk is None:
            print("  required %s: not one line" % what)
            continue
        runs, cur = [], []
        for eid in path:
            if eid in blazed:
                if cur:
                    runs.append(cur)
                cur = []
            else:
                cur.append(eid)
        if cur:
            runs.append(cur)
        if not runs:
            print("  required %s: already blazed" % what)
        for run in runs:
            blazed, own = state()
            rw = net.node_walk(run)
            s, t = rw[0], rw[-1]
            for end in ("s", "t"):
                n = s if end == "s" else t
                if n in own:
                    continue
                free = (forest | set(main_edges)) - blazed - set(run)
                dist, back = net.dijkstra(n, cost, allowed=free)
                tgt = min((m for m in own if m in dist), key=lambda m: dist[m], default=None)
                if tgt is None:
                    print("  required %s: a loose end at %s" % (what, net.nodes[n].get("sign") or n))
                    continue
                ext = net.path_edges(back, tgt)
                run = (ext[::-1] + run) if end == "s" else (run + ext)
                rw = net.node_walk(run) or rw
                s, t = rw[0], rw[-1]
            common = [z for z in own.get(s, set()) & own.get(t, set()) if z in loops]
            L = net.length(run)
            if common:
                cuts.setdefault(common[0], []).append(run)
                print("  required %s: cross trail in %s, %.0f m" % (what, common[0], L))
            else:
                a = sorted(own.get(s, {"?"}))[0]
                bs = own.get(t, {"?"}) - {a}
                b = sorted(bs)[0] if bs else a
                conns.append((a, b, run))
                print("  required %s: connector %s-%s, %.0f m" % (what, a, b, L))
