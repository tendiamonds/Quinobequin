"""A local map of boundary.json: blazed on public land, unblazed on private, the posts kept and
dropped, the boundary posts. Usage: boundary_page.py PROJECT_DIR boundary.json OUT.html"""
import json
import os
import sys

PROJ, SRC, OUT = sys.argv[1:4]
b = json.load(open(SRC, encoding="utf-8"))
plan = json.load(open(os.path.join(PROJ, "blaze_plan", "plan.json"), encoding="utf-8"))["forest"]
posts = [{"id": p["id"], "ll": p["ll"], "kept": p["id"] in b["posts_kept"]} for p in plan["posts"]]
data = {"kept": [{"c": s["color"], "k": s["kind"], "ll": [[round(x, 6) for x in q] for q in s["ll"]]} for s in b["kept"]],
        "dropped": [{"ll": [[round(x, 6) for x in q] for q in s["ll"]]} for s in b["dropped"]],
        "boundary": [q["ll"] for q in b["boundary"]], "posts": posts}
html = """<!DOCTYPE html><html><head><meta charset="utf-8"><title>Boundary version (local)</title>
<link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css">
<script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
<style>html,body,#map{margin:0;height:100%}
.key{position:absolute;z-index:1000;top:10px;right:10px;background:#fff;padding:8px 10px;font:13px Arial;border-radius:6px;box-shadow:0 1px 6px #0004}
.key div{margin:3px 0}.sw{display:inline-block;width:26px;height:6px;vertical-align:middle;margin-right:6px}
.leaflet-tooltip.pid{background:#173d2b;color:#fff;border:1px solid #fff;font:700 11px Arial;padding:1px 3px;box-shadow:none}
.leaflet-tooltip.pid::before{display:none}.leaflet-tooltip.pid.gone{background:#999;text-decoration:line-through}</style></head>
<body><div id="map"></div><div class="key"><b>Blazes on public land only</b>
<div><span class="sw" style="background:#d62828"></span>Blazed (public or NEMBA land)</div>
<div><span class="sw" style="background:repeating-linear-gradient(90deg,#666 0 5px,transparent 5px 9px)"></span>Unblazed: private land</div>
<div><span class="sw" style="background:#173d2b;width:10px;height:10px"></span>Post kept</div>
<div><span class="sw" style="background:#999;width:10px;height:10px"></span>Post dropped (private land)</div>
<div><span class="sw" style="background:#ffd400;border:2px solid #000;width:8px;height:8px"></span>Boundary sign</div></div>
<script>const D=__DATA__;
const map=L.map('map');L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png',{maxZoom:19,opacity:0.45}).addTo(map);
const all=[];
for(const s of D.dropped){L.polyline(s.ll,{color:'#555',weight:3,dashArray:'5 5'}).addTo(map);}
for(const s of D.kept){const w=s.k==='loop'||s.k==='trail'?6:s.k==='cut'?4:4;
 if(s.c==='#ffffff'||!s.c)L.polyline(s.ll,{color:'#555',weight:w+2}).addTo(map);
 L.polyline(s.ll,{color:s.c||'#d62828',weight:w,dashArray:s.k==='connector'?'8 6':null}).addTo(map);all.push(...s.ll);}
for(const p of D.posts){L.circleMarker(p.ll,{radius:5,color:p.kept?'#173d2b':'#999',weight:2,fillColor:'#fff',fillOpacity:1}).addTo(map)
 .bindTooltip(p.id,{permanent:true,direction:'right',offset:[5,0],className:'pid'+(p.kept?'':' gone')});}
for(const q of D.boundary){L.marker(q,{icon:L.divIcon({className:'',html:'<div style="width:10px;height:10px;background:#ffd400;border:2px solid #000"></div>',iconSize:[14,14]})}).addTo(map);}
map.fitBounds(all,{padding:[10,10]});</script></body></html>"""
open(OUT, "w", encoding="utf-8").write(html.replace("__DATA__", json.dumps(data)))
print(OUT)
