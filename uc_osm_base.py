"""
The PDF map's base layers (pdf_map.py) from OpenStreetMap: water, wetlands, streams,
roads, buildings, stone walls and old railroads around the Upper Charles Forest, kept in
uc_data/osm_base.json (like uc_data/osm_paths.json, a one-time download; run again to
refresh). Download the Overpass result yourself (into a new folder), then:

  python uc_osm_base.py DOWNLOADED.json
  python uc_osm_base.py --add DOWNLOADED.json      # another box's, kept with what's there

The query (Overpass, "out geom"; send a User-Agent, or it answers 406):

  [out:json][timeout:120];
  (way["natural"~"water|wetland"](BOX); relation["natural"~"water|wetland"](BOX);
   way["waterway"](BOX); way["highway"](BOX); way["railway"](BOX);
   way["building"](BOX); way["barrier"="wall"](BOX); way["landuse"~"reservoir|basin"](BOX););
  out geom;

with BOX 42.148,-71.522,42.205,-71.470; and, added (--add: kept with what's there) for
Miller Hill, Highland and Wenakeening (2026-12-23), 42.168,-71.468,42.218,-71.420. Each feature kept is {"kind", "name"?, "ring" or
"line": [[lon, lat], ...]} (a multipolygon's outer rings, each its own feature).
"""
import json
import os
import sys

PROJ = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(PROJ, "uc_data", "osm_base.json")

ROADS = {"motorway": "highway", "motorway_link": "highway", "trunk": "highway", "trunk_link": "highway",
         "primary": "major", "primary_link": "major", "secondary": "major", "secondary_link": "major",
         "tertiary": "minor", "tertiary_link": "minor", "unclassified": "minor", "residential": "minor",
         "living_street": "minor", "service": "service"}


def kind_of(tags):
    if tags.get("natural") == "water" or tags.get("landuse") in ("reservoir", "basin"):
        return "water"
    if tags.get("natural") == "wetland":
        return "wetland"
    if tags.get("waterway") in ("stream", "river", "brook", "canal", "ditch", "drain"):
        return "stream"
    if tags.get("highway") in ROADS:
        if tags.get("highway") == "service" and tags.get("service") in ("parking_aisle", "drive-through"):
            return None
        return "road_" + ROADS[tags["highway"]]
    if tags.get("railway") in ("abandoned", "disused", "razed", "dismantled") and "highway" not in tags:
        return "old_railroad"
    if "building" in tags:
        return "building"
    if tags.get("barrier") == "wall":
        return "wall"
    return None


def pts(geom):
    return [[round(p["lon"], 6), round(p["lat"], 6)] for p in geom]


def rings_of(ways):
    """Join a multipolygon's outer member ways into closed rings"""
    left = [w[:] for w in ways if len(w) > 1]
    rings = []
    while left:
        ring = left.pop(0)
        while ring[0] != ring[-1]:
            for i, w in enumerate(left):
                if w[0] == ring[-1]:
                    ring += w[1:]
                elif w[-1] == ring[-1]:
                    ring += w[-2::-1]
                elif w[-1] == ring[0]:
                    ring = w[:-1] + ring
                elif w[0] == ring[0]:
                    ring = w[:0:-1] + ring
                else:
                    continue
                left.pop(i)
                break
            else:
                break   # an open ring: the box cut it; kept as is
        rings.append(ring)
    return rings


def main(path, add=False):
    with open(path, encoding="utf-8") as f:
        elements = json.load(f)["elements"]
    out = []
    if add:
        with open(OUT, encoding="utf-8") as f:
            out = json.load(f)["features"]
    for e in elements:
        tags = e.get("tags", {})
        kind = kind_of(tags)
        if not kind:
            continue
        name = tags.get("name")
        if e["type"] == "way" and "geometry" in e:
            line = pts(e["geometry"])
            area = kind in ("water", "wetland", "building") and line[0] == line[-1]
            if kind in ("water", "wetland", "building") and not area:
                continue   # an area cut open by the box's edge
            feat = {"kind": kind, ("ring" if area else "line"): line}
        elif e["type"] == "relation":
            outers = [pts(m["geometry"]) for m in e.get("members", []) if m.get("role") == "outer" and "geometry" in m]
            for ring in rings_of(outers):
                if ring[0] == ring[-1]:
                    out.append(dict({"kind": kind, "ring": ring}, **({"name": name} if name else {})))
            continue
        else:
            continue
        if name:
            feat["name"] = name
        out.append(feat)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump({"about": "From OpenStreetMap (ODbL), for pdf_map.py; see uc_osm_base.py", "features": out},
                  f, separators=(",", ":"), ensure_ascii=False)
    counts = {}
    for x in out:
        counts[x["kind"]] = counts.get(x["kind"], 0) + 1
    print("%s: %d features %s" % (OUT, len(out), counts))


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if a != "--add"]
    main(args[0], add="--add" in sys.argv)
