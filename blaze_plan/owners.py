"""The Blazed Loops Plan's owner report (owners.html), as rich as the Numbered Zones Plan's
(owners.html at the site's root) and laid out the same: the conservation restrictions, then
public and private owners, each with the posts on their land (linked to the plan's map),
the blazing across it, and the same owner in the other plan's report. All four areas: the
forest, Miller Hill, Highland and Wenakeening (Jason, 2026-12-16). Run after review.py
(it reads plan.json, where review.py put each post's land, from land.py):

    python owners.py

Owners' names are public record, as on the other report; they never go on signs, flyers
or maps.
"""
import json
import os
import sys
from collections import OrderedDict, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.dirname(HERE)
sys.path.insert(0, PROJ)
import build_map as bm          # noqa: E402
import plans                    # noqa: E402
from crs import CRS, holders_text   # noqa: E402
from land import Land           # noqa: E402

# the plan's areas (plan.json's views), with the name each is tagged and its trails told by
# (Miller Hill and Highland both have a Blue, a Yellow and a White Trail)
AREAS = (("forest", None), ("M", "Miller Hill"), ("H", "Highland"), ("W", "Wenakeening"))
AREA_TAG = "#607d8b"
STEP = 2                        # route points are about 5 m apart: every other one


def km(m):
    return "%.1f km" % (m / 1000) if m >= 950 else "%d m" % (round(m / 10) * 10)


def sort_ids(ids):
    return sorted(ids, key=lambda s: (s[0], int(s[1:]) if s[1:].isdigit() else 0))


def post_links(ids, unnumbered=None):
    """The posts, linked; and those not numbered yet (Highland's), counted by area"""
    more = ["%d at %s, not numbered yet" % (n, a) for a, n in (unnumbered or {}).items()]
    if not ids and not more:
        return "&ndash;"
    return '<span class="int-links">%s</span>' % " ".join(
        ['<a href="./?post=%s">%s</a>' % (i, i) for i in sort_ids(ids)] + more)


def blazed_html(b):
    if not b:
        return "&ndash;"
    tot = sum(b.values())
    parts = ", ".join("%s %s" % (n, km(m)) for n, m in sorted(b.items(), key=lambda kv: -kv[1]) if m >= 20)
    return "<strong>%s</strong><div class=\"note\">%s</div>" % (km(tot), parts)


def main():
    land = Land()
    full = json.load(open(os.path.join(HERE, "plan.json"), encoding="utf-8"))
    views = [(full[v], tag) for v, tag in AREAS if v in full]
    plan = {"posts": [p for v, _ in views for p in v["posts"]]}
    owners = OrderedDict()

    def owner(name, town, public):
        g = owners.setdefault(name, {"owner": name, "towns": set(), "public": public, "posts": [],
                                     "unnumbered": defaultdict(int),
                                     "areas": OrderedDict(), "blazed": defaultdict(float), "zones": []})
        if town:
            g["towns"].add(town)
        return g

    crs_posts, crs_blazed = defaultdict(list), defaultdict(lambda: defaultdict(float))
    crs_unnumbered = defaultdict(lambda: defaultdict(int))
    for v, tag in views:
        for p in v["posts"]:
            g = owner(p["owner"], p["town"], p["public"])
            if p.get("id"):
                g["posts"].append(p["id"])
            else:
                g["unnumbered"][tag] += 1
            if p.get("area"):
                g["areas"][p["area"]["name"]] = p["area"]["color"]
            elif tag:
                g["areas"][tag] = AREA_TAG
            if p.get("cr"):
                if p.get("id"):
                    crs_posts[p["cr"]].append(p["id"])
                else:
                    crs_unnumbered[p["cr"]][tag] += 1
    unknown = 0.0
    for r, tag in [(r, tag) for v, tag in views for r in v["routes"]]:
        rname = (r.get("full") or r["name"]) + (" (%s)" % tag if tag else "")
        for ln in r["lines"]:
            pts = ln[::STEP] + ([ln[-1]] if (len(ln) - 1) % STEP else [])
            for a, b in zip(pts, pts[1:]):
                d = bm.dist_m(a[1], a[0], b[1], b[0])
                mlat, mlon = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
                at = land.at(mlon, mlat)
                if not at:
                    unknown += d
                    continue
                name, town, public = at
                owner(name, town, public)["blazed"][rname] += d
                cr = land.cr_on(mlon, mlat)
                if cr:
                    crs_blazed[cr][rname] += d
    # the Numbered Zones Plan's signs, on the same land, for its column
    zones_by_cr = defaultdict(int)
    for f in land.ints["features"]:
        pr = f["properties"]
        if pr.get("no_sign") or not pr.get("zone"):
            continue
        lon, lat = f["geometry"]["coordinates"][:2]
        name, town, public = bm.classify_owner(bm.find_parcel(lon, lat, land.parcels, land.trails))
        owner(name, town, public)["zones"].append(pr["sign"])
        cr = land.cr_at(lon, lat, pr["number"])
        if cr:
            zones_by_cr[cr] += 1
    write(owners, crs_posts, crs_unnumbered, crs_blazed, zones_by_cr, unknown, plan)


def write(owners, crs_posts, crs_unnumbered, crs_blazed, zones_by_cr, unknown, plan):
    Z, L = plans.ZONES, plans.LOOPS
    groups = [g for g in owners.values() if g["posts"] or g["unnumbered"] or g["blazed"] or g["zones"]]
    public = sorted((g for g in groups if g["public"]), key=lambda g: (
        bm.PUBLIC_ORDER.index(g["owner"]) if g["owner"] in bm.PUBLIC_ORDER else 99))
    private = sorted((g for g in groups if not g["public"]), key=lambda g: g["owner"])
    n_posts = len(plan["posts"])
    n_owners = sum(1 for g in groups if g["posts"] or g["unnumbered"])
    blazed_total = sum(sum(g["blazed"].values()) for g in groups)

    def zones_link(slug, n):
        return ('<a href="../owners.html#%s">%d sign%s</a>' % (slug, n, "" if n == 1 else "s")) if n else "none"

    def area_tags(g):
        return " ".join('<span class="tag tag-zone" style="background:%s">%s</span>' % (c, n.replace(" Loop", ""))
                        for n, c in g["areas"].items())

    h = ["""<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<link rel="icon" href="../favicon.svg" type="image/svg+xml">
<link rel="icon" href="../favicon.ico" sizes="48x48">
<link rel="apple-touch-icon" href="../apple-touch-icon.png">
<meta name="theme-color" content="#2c3e50">
<title>Owner Report: the """ + L + """ | Upper Charles Forest</title>
<style>""", bm.PAGE_CSS, """
  .note { color: #666; font-size: 12px; }
</style>
</head>
<body>""", bm.nav_html("owners", "../"), """
<div class="container">
<h1>Owner Report: the """ + L + """</h1>
<p class="subtitle">The <a href="./">""" + L + """</a> (""" + plans.status("LOOPS") + """): """ + str(n_posts) + """
signposts across """ + str(n_owners) + """ owners, and """ + km(blazed_total) + """ of blazed trail. For the
""" + Z + """, see <a href="../owners.html">its owner report</a>; each owner here links to them there.</p>
<p><strong>What needs permission.</strong> A signpost is a thing put up on someone&rsquo;s land,
so each needs its owner&rsquo;s permission, and on land under a conservation restriction, the
holders&rsquo; as well; their logos would go on it, as on the """ + Z + """&rsquo;s signs.
Blazing is paint on trees along trails already there, a lighter ask, but still the
owner&rsquo;s call, and the holders&rsquo; on CR land.</p>
<p class="note">Owners from the assessors&rsquo; parcels (MassGIS); where a sign stands today, the CR
land is as checked in the field. A post&rsquo;s parcel is the one it stands in (at a way in from a
road, the one its trail goes into). Click a post for it on the plan&rsquo;s map, with its signs.</p>
"""]
    h.append("<h2>Conservation Restrictions</h2>")
    h.append("<p>A conservation restriction doesn&rsquo;t change who owns the land; the holders enforce it. "
             "Signposts on CR land would carry the holders&rsquo; logos.</p>")
    h.append('<table class="report"><thead><tr><th>Restriction</th><th>Held by</th><th>Signposts</th><th>Blazed</th>'
             '<th>%s</th></tr></thead><tbody>' % Z)
    for name in list(CRS) + [c for c in set(crs_posts) | set(crs_unnumbered) | set(crs_blazed) if c not in CRS]:
        cr = CRS.get(name)
        desc = ('<br><span style="font-size:12px;color:#666">%s.<br>%s</span>' % (cr["land"][0].upper() + cr["land"][1:], cr["recorded"])
                if cr else "")
        h.append('<tr id="%s"><td><strong>%s</strong>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>' % (
            bm.slugify(name), name, desc, holders_text(name) if cr else "?", post_links(crs_posts.get(name, []), crs_unnumbered.get(name)),
            blazed_html(crs_blazed.get(name)), zones_link(bm.slugify(name), zones_by_cr.get(name, 0))))
    h.append("</tbody></table>")
    for title, lst, cls in (("Public Parcels", public, "public"), ("Private Parcels", private, "private")):
        np_ = sum(len(g["posts"]) + sum(g["unnumbered"].values()) for g in lst)
        h.append('<div class="section-%s"><h2>%s <span class="tag tag-%s">%d signposts</span></h2>' % (cls, title, cls, np_))
        h.append('<table class="report"><thead><tr><th>Owner</th><th>Town</th><th>Signposts</th><th>Blazed</th>'
                 '<th>%s</th></tr></thead><tbody>' % Z)
        for g in lst:
            slug = bm.slugify(g["owner"])
            h.append('<tr id="%s"><td><strong>%s</strong><br>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>' % (
                slug, g["owner"], area_tags(g), ", ".join(sorted(g["towns"])), post_links(g["posts"], g["unnumbered"]),
                blazed_html(g["blazed"]), zones_link(slug, len(g["zones"]))))
        h.append("</tbody></table></div>")
    h.append('<p class="note">A few tens of meters of blazing on a parcel may be only where the parcel lines, '
             'which aren&rsquo;t exact, cross a trail near its edge.%s</p>' % (
                 " %s of blazing crosses no parcel we have (roads, mostly)." % km(unknown) if unknown > 20 else ""))
    h.append("</div></body></html>")
    open(os.path.join(HERE, "owners.html"), "w", encoding="utf-8").write("\n".join(h))
    print("owners.html: %d posts, %s blazed, %d owners with posts; the %s %d signs" % (
        n_posts, km(blazed_total), n_owners, Z, sum(len(g["zones"]) for g in groups)))


if __name__ == "__main__":
    main()
