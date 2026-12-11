"""A what-if, kept for when the private landowners answer (NOTES item 16): the Blazed Loops Plan
as at Wenakeening, blazes and posts only on public land (and NEMBA's), and a boundary post
where a blazed trail goes onto private land ("private land from here, be respectful"). An
overlay of plan.json, not a redesign. Usage:
    python boundary.py .. OUT.json             # prints the counts
    python boundary_page.py .. OUT.json PAGE.html   # a map of it (keep it local: it names owners)
OUT.json has the kept and unblazed stretches, the boundary points and the posts."""
import json
import os
import sys
from collections import defaultdict

PROJ = sys.argv[1]
sys.path.insert(0, PROJ)
import build_map as bm  # noqa: E402

NOISE_M = 30          # a stretch shorter than this on the other side of a parcel line: the lines aren't exact
SAME_M = 20           # boundary points this close are one post (loops sharing a trail)
ALLOWED = ("New England Mountain Bike",)

parcels = json.load(open(os.path.join(PROJ, "uc_data", "parcels.geojson"), encoding="utf-8"))
trails = json.load(open(os.path.join(PROJ, "trails_selected.geojson"), encoding="utf-8"))
plan = json.load(open(os.path.join(PROJ, "blaze_plan", "plan.json"), encoding="utf-8"))["forest"]


def land(lat, lon):
    """(ok, owner): ok is public or NEMBA land; None where no parcel (roads)"""
    par = bm.parcel_at(lon, lat, parcels)
    if not par:
        return None, None
    name, town, public = bm.classify_owner(par)
    return bool(public or any(a in name for a in ALLOWED)), name


def runs(ln):
    """A line as runs of (ok, owner, points), short runs merged into their neighbors"""
    st = []
    prev = True
    for q in ln:
        ok, nm = land(q[0], q[1])
        if ok is None:
            ok, nm = prev, None
        prev = ok
        st.append((ok, nm))
    out = []
    for i, q in enumerate(ln):
        ok, nm = st[i]
        if out and out[-1][0] == ok:
            out[-1][2].append(q)
            if nm and not out[-1][1]:
                out[-1][1] = nm
        else:
            if out:
                out[-1][2].append(q)              # runs share their end point
            out.append([ok, nm, [q]])
    length = lambda pts: sum(bm.dist_m(a[0], a[1], b[0], b[1]) for a, b in zip(pts, pts[1:]))
    changed = True
    while changed and len(out) > 1:               # merge the shortest run under NOISE_M into its neighbors
        changed = False
        i = min(range(len(out)), key=lambda k: length(out[k][2]))
        if length(out[i][2]) < NOISE_M:
            r = out.pop(i)
            if 0 < i < len(out) + 1 and i - 1 >= 0 and i < len(out) and out[i - 1][0] == out[i][0]:
                a, b = out[i - 1], out.pop(i)
                a[2] += r[2][1:] + b[2][1:]
            elif i - 1 >= 0:
                out[i - 1][2] += r[2][1:]
            else:
                out[0][2] = r[2] + out[0][2][1:]
            changed = True
    return [(ok, nm, pts, length(pts)) for ok, nm, pts in out]


kept, dropped, borders = [], [], []
per_route = {}
private_m = defaultdict(float)
for r in plan["routes"]:
    tot = priv = 0.0
    for ln in r["lines"]:
        rs = runs(ln)
        for k, (ok, nm, pts, L) in enumerate(rs):
            tot += L
            (kept if ok else dropped).append({"route": r["name"], "color": r["color"], "kind": r["kind"], "ll": pts})
            if not ok:
                priv += L
                private_m[nm or "?"] += L
                for end, nb in ((pts[0], rs[k - 1] if k > 0 else None), (pts[-1], rs[k + 1] if k + 1 < len(rs) else None)):
                    if nb and nb[0]:
                        borders.append({"ll": end, "owner": nm, "route": r["name"]})
    per_route[r["name"] + " (" + r["kind"] + ")"] = (tot, priv)
# one post per boundary point (loops sharing a trail cross it together)
posts_b = []
for b in borders:
    if not any(bm.dist_m(b["ll"][0], b["ll"][1], p["ll"][0], p["ll"][1]) < SAME_M for p in posts_b):
        posts_b.append(b)
# the plan's posts: kept if on public or NEMBA land
keep_posts, drop_posts = [], []
for p in plan["posts"]:
    par = bm.find_parcel(p["ll"][1], p["ll"][0], parcels, trails)
    name, town, public = bm.classify_owner(par)
    (keep_posts if public or any(a in name for a in ALLOWED) else drop_posts).append((p["id"], name))
blazed = sum(t for t, _ in per_route.values())
priv = sum(p for _, p in per_route.values())
print("blazed %.1f km; on private land %.1f km (%.0f%%), unblazed in this version" % (blazed / 1000, priv / 1000, 100 * priv / blazed))
for nm, m in sorted(private_m.items(), key=lambda kv: -kv[1]):
    print("   %-45s %5.0f m" % (nm[:45], m))
print("routes with private stretches:")
for nm, (t, p) in sorted(per_route.items(), key=lambda kv: -kv[1][1]):
    if p > 0:
        print("   %-48s %5.0f of %5.0f m private%s" % (nm[:48], p, t, "  (all)" if p > t - 1 else ""))
print("posts dropped (private): %d  %s" % (len(drop_posts), " ".join("%s(%s)" % (i, n.split(",")[0].split(" ")[0]) for i, n in drop_posts)))
print("boundary posts: %d" % len(posts_b))
for b in posts_b:
    near = min(plan["posts"], key=lambda p: bm.dist_m(b["ll"][0], b["ll"][1], p["ll"][0], p["ll"][1]))
    print("   %-36s %-30s nearest post %s %d m" % (b["route"][:36], (b["owner"] or "?")[:30], near["id"],
                                                   bm.dist_m(b["ll"][0], b["ll"][1], near["ll"][0], near["ll"][1])))
print("posts: %d kept + %d boundary = %d, against %d" % (len(keep_posts), len(posts_b), len(keep_posts) + len(posts_b), len(plan["posts"])))
json.dump({"kept": kept, "dropped": dropped, "boundary": posts_b,
           "posts_kept": [i for i, _ in keep_posts], "posts_dropped": [i for i, _ in drop_posts]},
          open(sys.argv[2], "w", encoding="utf-8"))
