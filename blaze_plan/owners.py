"""The alternate plan's owner report (owners.html): whose land each signpost stands on and
each blazed trail crosses, and the conservation restrictions (CRs) on it, beside what
today's numbered plan puts on the same land. Run after review.py (it reads plan.json):

    python owners.py

Uses the build's parcel lookups (build_map.find_parcel, classify_owner: uc_data/parcels.geojson,
MassGIS), the CR parcels (cr_parcels.geojson) and, for a post where a sign stands today,
the CR land sign_logos.csv says (checked in the field). Owners' names are public record, as
on the site's owners page; they never go on signs, flyers or maps.
"""
import csv
import json
import os
import sys
from collections import OrderedDict, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.dirname(HERE)
sys.path.insert(0, PROJ)
import build_map as bm          # noqa: E402
from crs import CRS             # noqa: E402

FOREST = set("ABCFNR")
STEP = 2                        # route points are about 5 m apart: every other one


def cr_of_parcel(props):
    """Which CR a CR parcel is under (cr_parcels.geojson), by its deed"""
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


def main():
    parcels = json.load(open(os.path.join(PROJ, "uc_data", "parcels.geojson"), encoding="utf-8"))
    trails = json.load(open(os.path.join(PROJ, "trails_selected.geojson"), encoding="utf-8"))
    ints = json.load(open(os.path.join(PROJ, "intersections_zoned.geojson"), encoding="utf-8"))
    crp = json.load(open(os.path.join(PROJ, "cr_parcels.geojson"), encoding="utf-8"))["features"]
    plan = json.load(open(os.path.join(HERE, "plan.json"), encoding="utf-8"))["forest"]
    logos = {}
    with open(os.path.join(PROJ, "sign_logos.csv"), encoding="utf-8") as f:
        for row in csv.DictReader(f):
            logos[row["sign"]] = row.get("CR land") or ""

    def cr_at(lon, lat, today_label=None):
        if today_label and today_label in logos:
            return logos[today_label] or None      # field-checked, where a sign stands today
        f = next((f for f in crp if point_in(lon, lat, f["geometry"])), None)
        return cr_of_parcel(f["properties"]) if f else None

    owners = OrderedDict()

    def owner(name, town, public):
        g = owners.setdefault(name, {"owner": name, "towns": set(), "public": public, "posts": [],
                                     "blazed": defaultdict(float), "today": []})
        g["towns"].add(town)
        return g

    # the plan's signposts
    crs_posts, crs_blazed = defaultdict(list), defaultdict(lambda: defaultdict(float))
    for p in plan["posts"]:
        lat, lon = p["ll"]
        par = bm.find_parcel(lon, lat, parcels, trails)
        name, town, public = bm.classify_owner(par)
        owner(name, town, public)["posts"].append(p["id"])
        cr = cr_at(lon, lat, p["label"] if p["label"] != "junction" else None)
        if cr:
            crs_posts[cr].append(p["id"])
    # the blazing: each route's length on each owner's land
    unknown = 0.0
    for r in plan["routes"]:
        for ln in r["lines"]:
            pts = ln[::STEP] + ([ln[-1]] if (len(ln) - 1) % STEP else [])
            for a, b in zip(pts, pts[1:]):
                d = bm.dist_m(a[1], a[0], b[1], b[0])
                mlat, mlon = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
                par = bm.parcel_at(mlon, mlat, parcels)
                if not par:
                    unknown += d
                    continue
                name, town, public = bm.classify_owner(par)
                owner(name, town, public)["blazed"][r["name"]] += d
                cr = next((cr_of_parcel(f["properties"]) for f in crp if point_in(mlon, mlat, f["geometry"])), None)
                if cr:
                    crs_blazed[cr][r["name"]] += d
    # today's numbered plan, for comparison: its signs in the forest
    for f in ints["features"]:
        pr = f["properties"]
        if pr.get("no_sign") or pr.get("zone") not in FOREST:
            continue
        lon, lat = f["geometry"]["coordinates"][:2]
        name, town, public = bm.classify_owner(bm.find_parcel(lon, lat, parcels, trails))
        owner(name, town, public)["today"].append(pr["sign"])
    write(owners, crs_posts, crs_blazed, unknown, plan)


def km(m):
    return "%.1f km" % (m / 1000) if m >= 950 else "%d m" % (round(m / 10) * 10)


def sort_ids(ids):
    return sorted(ids, key=lambda s: (s[0], int(s[1:]) if s[1:].isdigit() else 0))


def blazed_html(b):
    if not b:
        return "&ndash;"
    tot = sum(b.values())
    parts = ", ".join("%s %s" % (n, km(m)) for n, m in sorted(b.items(), key=lambda kv: -kv[1]) if m >= 20)
    return "<strong>%s</strong><div class=\"note\">%s</div>" % (km(tot), parts)


def write(owners, crs_posts, crs_blazed, unknown, plan):
    groups = list(owners.values())
    public = sorted((g for g in groups if g["public"]), key=lambda g: (
        bm.PUBLIC_ORDER.index(g["owner"]) if g["owner"] in bm.PUBLIC_ORDER else 99))
    private = sorted((g for g in groups if not g["public"]), key=lambda g: g["owner"])
    n_posts = len(plan["posts"])
    n_today = sum(len(g["today"]) for g in groups)
    blazed_total = sum(sum(g["blazed"].values()) for g in groups)
    h = ["""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>The alternate plan: owners and permissions | Upper Charles Forest</title>
<link rel="icon" href="../favicon.svg" type="image/svg+xml">
<style>
  body { margin: 0; font: 15px/1.45 -apple-system, "Segoe UI", Roboto, Arial, sans-serif; color: #1b2a33; background: #fafaf7; }
  .wrap { max-width: 980px; margin: 0 auto; padding: 18px 16px 40px; }
  h1 { font-size: 22px; margin: 0 0 4px; }
  h2 { font-size: 16px; margin: 26px 0 6px; text-transform: uppercase; letter-spacing: 0.5px; color: #3d3320; }
  table { border-collapse: collapse; width: 100%; background: #fff; }
  th, td { text-align: left; vertical-align: top; padding: 6px 8px; border-bottom: 1px solid #e3e3dd; }
  th { font-size: 13px; color: #555; border-bottom: 2px solid #ccc; }
  .note { color: #555; font-size: 13px; }
  .ids { font-size: 13px; }
  .tag { display: inline-block; font-size: 12px; padding: 0 6px; border-radius: 3px; color: #fff; vertical-align: middle; }
  .pub { background: #2e7d32; } .priv { background: #8d4b00; }
  a { color: #1e5fa8; }
</style>
</head>
<body><div class="wrap">
<p class="note"><a href="./">&larr; The alternate plan</a> &middot; <a href="../owners.html">Today&rsquo;s plan: owner report</a></p>
<h1>The alternate plan: owners and permissions</h1>
<p>Whose land the alternate plan&rsquo;s POSTS signposts would stand on, and whose land its
BLAZED of blazed trail would cross. A draft for discussion, not adopted.</p>
<p><strong>What needs permission.</strong> A signpost is a thing put up on someone&rsquo;s land,
so each needs its owner&rsquo;s permission, and on land under a conservation restriction
(CR), the holders&rsquo; as well; their logos would go on it, as on today&rsquo;s plan. Blazing
is paint on trees along trails already there, a lighter ask, but still the owner&rsquo;s call,
and the CR holders&rsquo; on CR land. Today&rsquo;s numbered plan has TODAY signs in the
forest, for comparison.</p>
<p class="note">Owners from the assessors&rsquo; parcels (MassGIS); where a sign stands today,
the CR land is as checked in the field. A post&rsquo;s parcel is the one it stands in (at a way
in from a road, the one its trail goes into). Posts are numbered as on the plan&rsquo;s map
(<a href="./">click a post there</a> for what it says).</p>
"""]
    h.append("<h2>Conservation restrictions</h2>")
    h.append('<p class="note">A CR doesn&rsquo;t change who owns the land; the holders enforce it.</p>')
    h.append("<table><tr><th>Restriction</th><th>Held by</th><th>Signposts</th><th>Blazed</th></tr>")
    for name in list(CRS) + [c for c in set(crs_posts) | set(crs_blazed) if c not in CRS]:
        held = " and ".join(CRS[name]["holders"]) if name in CRS else "?"
        posts = sort_ids(crs_posts.get(name, []))
        h.append("<tr><td><strong>%s</strong></td><td>%s</td><td class=\"ids\">%s<div class=\"note\">%d</div></td><td>%s</td></tr>" % (
            name, held, " ".join(posts) or "&ndash;", len(posts), blazed_html(crs_blazed.get(name))))
    h.append("</table>")
    for title, lst, cls in (("Public land", public, "pub"), ("Private land", private, "priv")):
        np_ = sum(len(g["posts"]) for g in lst)
        h.append('<h2>%s <span class="tag %s">%d signposts</span></h2>' % (title, cls, np_))
        h.append("<table><tr><th>Owner</th><th>Town</th><th>Signposts</th><th>Blazed</th><th>Today&rsquo;s plan</th></tr>")
        for g in lst:
            if not (g["posts"] or g["blazed"] or g["today"]):
                continue
            posts = sort_ids(g["posts"])
            h.append("<tr><td><strong>%s</strong></td><td>%s</td><td class=\"ids\">%s<div class=\"note\">%s</div></td>"
                     "<td>%s</td><td class=\"note\">%s</td></tr>" % (
                         g["owner"], ", ".join(sorted(g["towns"])), " ".join(posts) or "&ndash;",
                         "%d post%s" % (len(posts), "" if len(posts) == 1 else "s") if posts else "none",
                         blazed_html(g["blazed"]),
                         "%d sign%s" % (len(g["today"]), "" if len(g["today"]) == 1 else "s") if g["today"] else "none"))
        h.append("</table>")
    h.append('<p class="note">A few tens of meters of blazing on a parcel may be only where the parcel lines, '
             'which aren&rsquo;t exact, cross a trail near its edge.</p>')
    if unknown > 20:
        h.append('<p class="note">%s of blazing crosses no parcel we have (roads, mostly).</p>' % km(unknown))
    h.append("</div></body></html>")
    html = "\n".join(h).replace("POSTS", str(n_posts)).replace("BLAZED", km(blazed_total)).replace("TODAY", str(n_today))
    open(os.path.join(HERE, "owners.html"), "w", encoding="utf-8").write(html)
    print("owners.html: %d posts, %s blazed, %d owners; today's plan %d signs" % (
        n_posts, km(blazed_total), sum(1 for g in groups if g["posts"] or g["blazed"]), n_today))
    for g in public + private:
        if g["posts"] or g["blazed"]:
            print("  %-45s %2d posts  %8s  (today %d)" % (g["owner"][:45], len(g["posts"]), km(sum(g["blazed"].values())), len(g["today"])))
    for c in crs_posts:
        print("  CR %s: %d posts" % (c, len(crs_posts[c])))


if __name__ == "__main__":
    main()
