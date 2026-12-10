"""The trails as a network (junction to junction) and how many tracks use each stretch.
Usage: heat.py PROJ tracks.pkl OUT.pkl

Edges: every trail split at each intersection on it (and its ends). An edge counts for
an activity when the activity's points come within R m of at least COVER of the edge's
samples. Also each activity's path as a sequence of edges.
"""
import json
import math
import os
import pickle
import sys

import numpy as np
from scipy.spatial import cKDTree

LAT0, LON0 = 42.17, -71.47
KX = 111320 * math.cos(math.radians(LAT0))
KY = 110540
R = 12.0
COVER = 0.7
STEP = 5.0


def xy(lonlat):
    a = np.asarray(lonlat, dtype=float)
    return np.column_stack([(a[:, 0] - LON0) * KX, (a[:, 1] - LAT0) * KY])


def lonlat(p):
    p = np.asarray(p)
    return np.column_stack([p[:, 0] / KX + LON0, p[:, 1] / KY + LAT0])


def densify(p, step):
    out = [p[0]]
    for a, b in zip(p[:-1], p[1:]):
        d = np.hypot(*(b - a))
        n = max(1, int(math.ceil(d / step)))
        for k in range(1, n + 1):
            out.append(a + (b - a) * k / n)
    return np.asarray(out)


def build_edges(proj):
    trails = json.load(open(os.path.join(proj, "trails_selected.geojson"), encoding="utf-8"))["features"]
    ints = json.load(open(os.path.join(proj, "intersections_zoned.geojson"), encoding="utf-8"))["features"]
    nodes = {}
    for f in ints:
        pr = f["properties"]
        nodes[pr["number"]] = {"xy": xy([f["geometry"]["coordinates"]])[0], "zone": pr.get("zone", ""),
                               "sign": pr.get("sign"), "entry": bool(pr.get("entry")), "parking": bool(pr.get("parking")),
                               "junction": bool(pr.get("junction") or pr.get("no_sign")), "props": pr}
    nxy = np.array([n["xy"] for n in nodes.values()])
    nkeys = list(nodes)
    ntree = cKDTree(nxy)
    edges = []
    for ti, f in enumerate(trails):
        g = f["geometry"]
        parts = [g["coordinates"]] if g["type"] == "LineString" else g["coordinates"]
        for pi, part in enumerate(parts):
            if len(part) < 2:
                continue
            p = densify(xy(part), 1.0)
            cum = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(p, axis=0).T))])
            hits = []
            for j in set(x for lst in ntree.query_ball_point(p, 10.0) for x in lst):
                k = nkeys[j]
                d = np.hypot(*(p - nodes[k]["xy"]).T)
                i = int(np.argmin(d))
                snap = 6 if nodes[k]["junction"] else 10
                if d[i] < snap:
                    hits.append((cum[i], k))
            hits.sort()
            # trail ends with no intersection: a dead end node of their own
            if not hits or hits[0][0] > 15:
                k = "end_%d_%d_a" % (ti, pi)
                nodes[k] = {"xy": p[0], "zone": "", "sign": None, "entry": False, "parking": False, "junction": True, "dead": True}
                hits.insert(0, (0.0, k))
            if hits[-1][0] < cum[-1] - 15:
                k = "end_%d_%d_b" % (ti, pi)
                nodes[k] = {"xy": p[-1], "zone": "", "sign": None, "entry": False, "parking": False, "junction": True, "dead": True}
                hits.append((cum[-1], k))
            for (c0, a), (c1, b) in zip(hits[:-1], hits[1:]):
                if a == b or c1 - c0 < 1:
                    continue
                seg = p[(cum >= c0) & (cum <= c1)]
                if len(seg) < 2:
                    continue
                edges.append({"id": len(edges), "trail": ti, "name": f["properties"].get("name", ""),
                              "u": a, "v": b, "len": float(c1 - c0), "xy": densify(seg, STEP),
                              "props": f["properties"]})
    return nodes, edges


def main(proj, tracks_path, out):
    nodes, edges = build_edges(proj)
    samples, owner = [], []
    for e in edges:
        s = e["xy"]
        samples.append(s)
        owner += [e["id"]] * len(s)
    samples = np.vstack(samples)
    owner = np.asarray(owner)
    nsamp = np.bincount(owner, minlength=len(edges))
    tree = cKDTree(samples)
    tracks = pickle.load(open(tracks_path, "rb"))
    heat = np.zeros(len(edges), dtype=int)
    paths = []
    for t in tracks:
        p = xy(t["pts"].astype(float))
        hit = np.zeros(len(samples), dtype=bool)
        for lst in tree.query_ball_point(p, R):
            hit[lst] = True
        cov = np.bincount(owner[hit], minlength=len(edges)) / np.maximum(nsamp, 1)
        used = set(np.nonzero(cov >= COVER)[0].tolist())
        heat[list(used)] += 1
        # the path: each point's nearest edge (within R), runs of the same edge kept once
        d, j = tree.query(p, distance_upper_bound=R)
        seq = []
        for dd, jj in zip(d, j):
            if np.isfinite(dd):
                e = int(owner[jj])
                if e in used and (not seq or seq[-1] != e):
                    seq.append(e)
        paths.append({"id": t["id"], "type": t["type"], "date": t["date"], "edges": seq, "used": sorted(used)})
    pickle.dump({"nodes": nodes, "edges": edges, "heat": heat, "paths": paths}, open(out, "wb"))
    tot = sum(e["len"] for e in edges)
    print("edges %d (%.1f km), nodes %d; activities on trails %d" % (len(edges), tot / 1000, len(nodes),
                                                                     sum(1 for p in paths if p["used"])))
    for z in "ABCFNRHMW":
        es = [e for e in edges if nodes[e["u"]]["zone"] == z or nodes[e["v"]]["zone"] == z]
        if es:
            h = np.array([heat[e["id"]] for e in es])
            print(z, "edges %d, km %.1f, heat median %d, max %d, unused %d" % (
                len(es), sum(e["len"] for e in es) / 1000, np.median(h), h.max(), (h == 0).sum()))


if __name__ == "__main__":
    main(*sys.argv[1:4])
