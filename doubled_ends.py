"""A local review page for trail ends drawn on top of another trail (doubled_ends.py's list):
one item per place, numbered, longest first; click one to zoom there with the two trails
drawn in red and blue over the rest. Usage: python doubled_ends.py . strava_review/doubled_ends.html  (keep the page local)"""
import json
import math
import os
import sys

ON_M, MIN_M = 4.0, 8.0
proj, out = sys.argv[1:3]
trails = json.load(open(os.path.join(proj, "trails_selected.geojson"), encoding="utf-8"))["features"]
ints = json.load(open(os.path.join(proj, "intersections_zoned.geojson"), encoding="utf-8"))["features"]
lat0 = 42.18
kx, ky = 111320 * math.cos(math.radians(lat0)), 110540
P = lambda c: (c[0] * kx, c[1] * ky)
lines = [[P(c) for c in f["geometry"]["coordinates"]] for f in trails]
ipts = [(P(f["geometry"]["coordinates"]), f["properties"].get("sign") or "J%s" % f["properties"]["number"],
         f["properties"].get("zone") or "", f["geometry"]["coordinates"]) for f in ints]


def seg_d(p, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    u = max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / (dx * dx + dy * dy or 1)))
    return math.hypot(p[0] - a[0] - u * dx, p[1] - a[1] - u * dy)


boxes = []
for ln in lines:
    xs, ys = [p[0] for p in ln], [p[1] for p in ln]
    boxes.append((min(xs) - 10, min(ys) - 10, max(xs) + 10, max(ys) + 10))
found = {}
for i, ln in enumerate(lines):
    for end in (0, 1):
        pts = ln if end == 0 else ln[::-1]
        at = min(ipts, key=lambda q: math.hypot(q[0][0] - pts[0][0], q[0][1] - pts[0][1]))
        if math.hypot(at[0][0] - pts[0][0], at[0][1] - pts[0][1]) > 3:
            continue
        for j, other in enumerate(lines):
            b = boxes[j]
            if j == i or not (b[0] <= pts[0][0] <= b[2] and b[1] <= pts[0][1] <= b[3]):
                continue
            on = lambda p: min(seg_d(p, a, c) for a, c in zip(other, other[1:])) <= ON_M
            run, k = 0.0, 0
            while k + 1 < len(pts):
                a, c = pts[k], pts[k + 1]
                L = math.hypot(c[0] - a[0], c[1] - a[1])
                steps = max(1, int(L / 2))
                if not all(on((a[0] + (c[0] - a[0]) * s / steps, a[1] + (c[1] - a[1]) * s / steps)) for s in range(1, steps + 1)):
                    break
                run += L
                k += 1
            if run >= MIN_M:
                key = (frozenset((i, j)), at[1])
                if key not in found or found[key]["m"] < run:
                    found[key] = {"m": round(run), "at": at[1], "zone": at[2], "ll": [at[3][1], at[3][0]], "a": i, "b": j}
name = lambda i: trails[i]["properties"].get("name") or trails[i]["properties"]["id"]
items = sorted(found.values(), key=lambda x: (x["zone"][:1] not in "ABCFNR", -x["m"]))
for n, it in enumerate(items, 1):
    it["n"] = n
    it["an"], it["bn"] = name(it["a"]), name(it["b"])
    it["al"] = [[c[1], c[0]] for c in trails[it["a"]]["geometry"]["coordinates"]]
    it["bl"] = [[c[1], c[0]] for c in trails[it["b"]]["geometry"]["coordinates"]]
base = [[[round(c[1], 6), round(c[0], 6)] for c in f["geometry"]["coordinates"]] for f in trails]
html = """<!DOCTYPE html><html><head><meta charset="utf-8"><title>Trail ends drawn on another trail (local review)</title>
<link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css">
<script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
<style>html,body{margin:0;height:100%;font:14px/1.4 Arial,sans-serif}#wrap{display:flex;height:100%}#map{flex:1}
#side{width:360px;overflow-y:auto;padding:10px 14px;box-sizing:border-box;border-left:1px solid #ccc;background:#fafaf7}
h1{font-size:16px;margin:0 0 6px}.note{color:#555;font-size:13px}.it{padding:5px 6px;cursor:pointer;border-radius:3px}
.it:hover{background:#eef2ea}.it.on{background:#dfe9d8}.n{display:inline-block;min-width:24px;font-weight:700}
.a{color:#c62828;font-weight:700}.b{color:#1565c0;font-weight:700}</style></head><body>
<div id="wrap"><div id="map"></div><div id="side"><h1>Trail ends drawn on another trail</h1>
<div class="note">Where one trail's line runs on top of another's for 8 m or more into a junction. Some are real Y junctions,
where two trails meet at a narrow angle; some are one trail drawn twice, like North Star at C17 and 7-11 at R18. Click one:
the two trails are drawn <span class="a">red</span> and <span class="b">blue</span>, the junction ringed. Tell me the numbers
that are one trail on the ground, and where the trails really part (at a bend, or so many meters from the junction).</div>
<div class="note" style="margin:6px 0"><label><input type="checkbox" id="air"> Aerial photo</label></div>
<div id="list"></div></div></div>
<script>const D=__DATA__;
const map=L.map('map');
const osm=L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png',{maxZoom:19,maxNativeZoom:19,opacity:0.5}).addTo(map);
const air=L.tileLayer('https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}',{maxZoom:21,maxNativeZoom:19,attribution:'Imagery &copy; Esri'});
document.getElementById('air').onchange=e=>{if(e.target.checked){air.addTo(map);osm.remove();}else{osm.addTo(map);air.remove();}};
for(const ln of D.base)L.polyline(ln,{color:'#777',weight:2,opacity:0.8}).addTo(map);
const hl=L.layerGroup().addTo(map);
function show(it){hl.clearLayers();
 L.polyline(it.al,{color:'#c62828',weight:7,opacity:0.75}).addTo(hl);
 L.polyline(it.bl,{color:'#1565c0',weight:3,opacity:1}).addTo(hl);
 L.circleMarker(it.ll,{radius:9,color:'#000',weight:2,fill:false}).bindTooltip(it.at,{permanent:true,direction:'right'}).addTo(hl);
 map.setView(it.ll,19,{animate:false});
 document.querySelectorAll('.it').forEach(x=>x.classList.toggle('on',+x.dataset.n===it.n));}
document.getElementById('list').innerHTML=D.items.map(it=>`<div class="it" data-n="${it.n}"><span class="n">${it.n}</span>
 <span class="a">${it.an}</span> and <span class="b">${it.bn}</span> into ${it.at}: ${it.m} m</div>`).join('');
document.getElementById('list').onclick=e=>{const x=e.target.closest('.it');if(x)show(D.items[+x.dataset.n-1]);};
show(D.items[0]);</script></body></html>"""
data = {"items": [{k: it[k] for k in ("n", "an", "bn", "at", "m", "ll", "al", "bl")} for it in items], "base": base}
open(out, "w", encoding="utf-8").write(html.replace("__DATA__", json.dumps(data)))
print("%s: %d places" % (out, len(items)))
for it in items:
    print("  %2d %-22s and %-22s into %-5s %3d m" % (it["n"], it["an"][:22], it["bn"][:22], it["at"], it["m"]))
