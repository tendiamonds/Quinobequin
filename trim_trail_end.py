"""A trail drawn on top of another for its first stretch, where it really leaves that one
at a bend: start it at the bend. Drops the trail's leading points that lie on the other
trail's line (within ON_M), starting it at the last of them, snapped to the other trail's
nearest vertex; shifts its widths (meters along it) by what's dropped. Then run
add_junctions.py for the junction there. Usage:
    python trim_trail_end.py . TRAIL_ID OTHER_ID "geometry note" [--end]
--end: the trail's end, not its start."""
import json
import math
import os
import sys

ON_M = 4.0
proj, tid, oid, note = sys.argv[1:5]
at_end = "--end" in sys.argv
path = os.path.join(proj, "trails_selected.geojson")
d = json.load(open(path, encoding="utf-8"))
by = {f["properties"]["id"]: f for f in d["features"]}
t, o = by[tid], by[oid]
tc = t["geometry"]["coordinates"][::-1] if at_end else t["geometry"]["coordinates"]
oc = o["geometry"]["coordinates"]
lat0 = tc[0][1]
kx, ky = 111320 * math.cos(math.radians(lat0)), 110540
m = lambda a, b: math.hypot((a[0] - b[0]) * kx, (a[1] - b[1]) * ky)


def to_line(p):
    best = 9e9
    for a, b in zip(oc, oc[1:]):
        ax, ay = (a[0] - p[0]) * kx, (a[1] - p[1]) * ky
        bx, by_ = (b[0] - p[0]) * kx, (b[1] - p[1]) * ky
        dx, dy = bx - ax, by_ - ay
        u = max(0.0, min(1.0, -(ax * dx + ay * dy) / (dx * dx + dy * dy or 1)))
        best = min(best, math.hypot(ax + u * dx, ay + u * dy))
    return best


k = 0
while k + 1 < len(tc) and to_line(tc[k + 1]) <= ON_M:
    k += 1
assert k >= 1, "the trail leaves the other at its first point already"
snap = min(oc, key=lambda q: m(q, tc[k]))
dropped = sum(m(a, b) for a, b in zip(tc[:k], tc[1:k + 1]))
print("%s: dropped %d points, %.0f m on %s; now %s at %s (%.1f m from its old point there)" % (
    t["properties"]["name"], k, dropped, o["properties"]["name"], "ends" if at_end else "starts", snap, m(snap, tc[k])))
new = [list(snap)] + tc[k + 1:]
t["geometry"]["coordinates"] = new[::-1] if at_end else new
total = sum(m(a, b) for a, b in zip(new, new[1:]))
if t["properties"].get("widths"):
    ws = []
    for w in t["properties"]["widths"]:
        a, b = w[1], w[2]
        if at_end:
            a, b = min(a, total), min(b, total)
        else:
            a, b = max(0.0, a - dropped), max(0.0, b - dropped)
        if b > a:
            ws.append([w[0], round(a, 1), round(min(b, total), 1)])
    t["properties"]["widths"] = ws
t["properties"]["geometry_note"] = note
open(path, "w", encoding="utf-8").write(json.dumps(d, indent=2) + "\n")
