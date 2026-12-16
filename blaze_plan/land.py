"""Whose land a place is on, for the Blazed Loops Plan's posts and blazes: the owner, town,
public or private (build_map's parcel lookups, MassGIS), and the conservation restriction
(cr_parcels.geojson; where a sign stands today, the CR land sign_logos.csv says, checked in
the field). Shared by review.py (each post's panel), owners.py (the owner report) and,
through plan.json, the Numbered Zones Plan's owner report."""
import csv
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.dirname(HERE)
sys.path.insert(0, PROJ)
import build_map as bm          # noqa: E402
from crs import CRS             # noqa: E402


def cr_of_parcel(props):
    """Which CR a CR parcel is under (cr_parcels.geojson), by its deed, or named (the
    state's open-space outlines)"""
    if props.get("CR"):
        return props["CR"]
    if props.get("MAP_PAR_ID") == "001.0-0002-0035.0":
        return "Fairbanks CR"
    if props.get("LS_BOOK") == "50653":
        return "Adams Street Town Forest Additions CR"
    m = (props.get("MAP_PAR_ID") or "").split("-")
    where = ("Holliston Map %s Block %s Lot %s" % tuple(str(int(float(x))) for x in m[:3])) if len(m) >= 3 else "a parcel"
    return "A CR parcel whose CR isn't identified (%s)" % where


def point_in(lon, lat, geom):
    polys = [geom["coordinates"]] if geom["type"] == "Polygon" else geom["coordinates"]
    return any(bm.point_in_polygon(lon, lat, poly[0]) for poly in polys)


class Land:
    def __init__(self):
        j = lambda *p: json.load(open(os.path.join(PROJ, *p), encoding="utf-8"))
        self.parcels = j("uc_data", "parcels.geojson")
        self.trails = j("trails_selected.geojson")
        self.ints = j("intersections_zoned.geojson")
        self.crp = j("cr_parcels.geojson")["features"]
        self.label_of = {f["properties"]["number"]: f["properties"].get("sign") for f in self.ints["features"]}
        self.logos = {}
        with open(os.path.join(PROJ, "sign_logos.csv"), encoding="utf-8") as f:
            for row in csv.DictReader(f):
                self.logos[row["sign"]] = row.get("CR land") or ""

    def cr_at(self, lon, lat, number=None):
        """The CR at a place (number: its intersection's, for the field checks)"""
        lab = self.label_of.get(number)
        if lab and lab in self.logos:
            return self.logos[lab] or None
        f = next((f for f in self.crp if point_in(lon, lat, f["geometry"])), None)
        return cr_of_parcel(f["properties"]) if f else None

    def cr_on(self, lon, lat):
        """The CR a point on a trail is on (no field check: trails, not signs)"""
        f = next((f for f in self.crp if point_in(lon, lat, f["geometry"])), None)
        return cr_of_parcel(f["properties"]) if f else None

    def post(self, lon, lat, number=None):
        """A post's land: {owner, town, public, cr, cr_holders}"""
        name, town, public = bm.classify_owner(bm.find_parcel(lon, lat, self.parcels, self.trails))
        cr = self.cr_at(lon, lat, number)
        return {"owner": name, "town": town, "public": bool(public), "cr": cr,
                "cr_holders": " and ".join(CRS[cr]["holders"]) if cr in CRS else None}

    def at(self, lon, lat):
        """A point on a trail: (owner, town, public), or None off every parcel"""
        par = bm.parcel_at(lon, lat, self.parcels)
        return bm.classify_owner(par) if par else None
