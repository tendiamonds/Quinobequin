"""The trail network from heat.pkl, for the blaze design: adjacency, shortest paths,
activity loops. Imported by design.py."""
import heapq
import pickle
from collections import defaultdict

import numpy as np

FOREST = set("ABCFNR")
RAIL = "Upper Charles Rail Trail"


class Net:
    def __init__(self, path):
        d = pickle.load(open(path, "rb"))
        self.nodes, self.edges, self.heat, self.paths = d["nodes"], d["edges"], d["heat"], d["paths"]
        self.adj = defaultdict(list)            # node -> [(edge id, other node)]
        for e in self.edges:
            if e["props"].get("closed"):
                continue
            self.adj[e["u"]].append((e["id"], e["v"]))
            self.adj[e["v"]].append((e["id"], e["u"]))
        self.L = {e["id"]: e["len"] for e in self.edges}
        for e in self.edges:
            e["zone"] = self.zone_of(e)
            e["rail"] = e["name"] == RAIL

    def zone_of(self, e):
        zu, zv = self.nodes[e["u"]]["zone"], self.nodes[e["v"]]["zone"]
        if zu and zv and zu != zv:
            return zu + zv
        return zu or zv or ""

    def other(self, eid, n):
        e = self.edges[eid]
        return e["v"] if e["u"] == n else e["u"]

    def dijkstra(self, src, cost, banned=(), allowed=None, target=None):
        """Distances and back-pointers from src (a node or a set of nodes)"""
        srcs = src if isinstance(src, (set, frozenset, list, tuple)) else [src]
        dist, back = {}, {}
        h = [(0.0, s, None) for s in srcs]
        heapq.heapify(h)
        while h:
            d, n, via = heapq.heappop(h)
            if n in dist:
                continue
            dist[n], back[n] = d, via
            if n == target:
                break
            for eid, m in self.adj[n]:
                if eid in banned or (allowed is not None and eid not in allowed) or m in dist:
                    continue
                heapq.heappush(h, (d + cost[eid], m, eid))
        return dist, back

    def path_edges(self, back, n):
        out = []
        while back.get(n) is not None:
            eid = back[n]
            out.append(eid)
            n = self.other(eid, n)
        return out[::-1]

    def length(self, eids):
        return sum(self.edges[e]["len"] for e in eids)

    def node_walk(self, eids):
        """The nodes along a chain of edges (None where it breaks)"""
        if not eids:
            return []
        e0 = self.edges[eids[0]]
        if len(eids) > 1:
            e1 = self.edges[eids[1]]
            start = e0["u"] if e0["v"] in (e1["u"], e1["v"]) else e0["v"]
        else:
            start = e0["u"]
        walk = [start]
        for eid in eids:
            e = self.edges[eid]
            if walk[-1] == e["u"]:
                walk.append(e["v"])
            elif walk[-1] == e["v"]:
                walk.append(e["u"])
            else:
                return None
        return walk

    def activity_loops(self, min_len=800, max_len=9000):
        """Every simple loop closed in an activity's path: {frozenset(edges): count}"""
        loops = defaultdict(int)
        for p in self.paths:
            seq = [e for e in p["edges"] if not self.edges[e]["props"].get("closed")]
            # mend small gaps (a short edge the matching missed) by the shortest way
            mended = []
            for e in seq:
                if mended:
                    a = self.edges[mended[-1]]
                    b = self.edges[e]
                    if not {a["u"], a["v"]} & {b["u"], b["v"]}:
                        gap = self.short_gap(a, b)
                        if gap is None:
                            mended.append(None)
                        else:
                            mended += gap
                mended.append(e)
            # walk each unbroken run; cut out loops as nodes repeat
            run = []
            for e in mended + [None]:
                if e is None:
                    self._loops_in(run, loops, min_len, max_len)
                    run = []
                else:
                    run.append(e)
        return loops

    def short_gap(self, a, b, limit=150):
        best = None
        for x in (a["u"], a["v"]):
            dist, back = self._near(x, self.L, limit)
            for y in (b["u"], b["v"]):
                if y in dist and (best is None or dist[y] < best[0]):
                    best = (dist[y], self.path_edges(back, y))
        return best[1] if best else None

    def _near(self, x, L, limit):
        dist, back = {}, {}
        h = [(0.0, x, None)]
        while h:
            d, n, via = heapq.heappop(h)
            if n in dist or d > limit:
                continue
            dist[n], back[n] = d, via
            for eid, m in self.adj[n]:
                if m not in dist:
                    heapq.heappush(h, (d + L[eid], m, eid))
        return dist, back

    def _loops_in(self, run, loops, min_len, max_len):
        """Walk run (edges in the order an activity took them), backing up where the GPS
        jittered onto a neighbor and back, and record each loop as a node repeats"""
        if not run:
            return
        e0 = self.edges[run[0]]
        starts = [e0["u"], e0["v"]]
        best = None
        for s0 in starts:
            nodes, edges = [s0], []
            for eid in run:
                e = self.edges[eid]
                cur = nodes[-1]
                if edges and eid == edges[-1]:
                    continue
                if cur in (e["u"], e["v"]):
                    nodes.append(self.other(eid, cur))
                    edges.append(eid)
                elif len(nodes) >= 2 and nodes[-2] in (e["u"], e["v"]):
                    nodes.pop()
                    edges.pop()
                    nodes.append(self.other(eid, nodes[-1]))
                    edges.append(eid)
                else:
                    nodes.append(None)
                    edges.append(None)
                    nodes.append(e["v"])
                    edges.append(eid)
            if best is None or edges.count(None) < best[1].count(None):
                best = (nodes, edges)
        nodes, edges = best
        # split at breaks, then cut loops out of each piece
        piece_n, piece_e = [nodes[0]], []
        for n, eid in zip(nodes[1:], edges):
            if eid is None:
                self._cut(piece_n, piece_e, loops, min_len, max_len)
                piece_n, piece_e = [], []
                continue
            if not piece_n:
                piece_n = [self.other(eid, n)]
            piece_n.append(n)
            piece_e.append(eid)
        self._cut(piece_n, piece_e, loops, min_len, max_len)

    def _cut(self, walk, run, loops, min_len, max_len):
        if len(run) < 3:
            return
        stack_n, stack_e, pos = [walk[0]], [], {walk[0]: 0}
        for eid, n in zip(run, walk[1:]):
            if n in pos:
                i = pos[n]
                cyc = stack_e[i:] + [eid]
                if len(set(cyc)) == len(cyc) and len(cyc) > 2:
                    L = self.length(cyc)
                    if min_len <= L <= max_len:
                        loops[frozenset(cyc)] += 1
                for m in stack_n[i + 1:]:
                    pos.pop(m, None)
                stack_n, stack_e = stack_n[:i + 1], stack_e[:i]
            else:
                pos[n] = len(stack_n)
                stack_n.append(n)
                stack_e.append(eid)
