"""
The Upper Charles Forest as a printable PDF map, in the style of the Land Trust's
Wenakeening Woods map (Jason, 2026-12-09): a title band, the trails as black dots on a
band of their blaze color, every sign as on the web map (zone A's temporary signs too,
each a white tag saying what it reads), parking, bridges, and a quiet
base of contours (the lidar), water, wetlands, roads, buildings and stone walls
(OpenStreetMap: uc_data/osm_base.json, uc_osm_base.py), with a legend, scale and north
arrow. Just the forest (zones A B C F N R), not Holliston's other trails. The poster also
has a More information panel: the two kiosk flyers, short (flyer/, not published), the
phone map with its QR code and the signs, temporary ones too; it goes at the top right, or
wherever it covers no trail or sign.

build_map.py calls build(ints, trails, region, out_dir) after numbering, so the PDFs
always match the map; it writes one per size in SIZES: a kiosk poster and a tabloid, and a
tabloid of the Blazed Loops Plan (blaze_plan/plan.json: its loops, cross trails and
connectors as bands, its signposts with its numbers; the plan's own lines, fixed when it
was made, on today's trails).
Sizes differ only in the page and how big things are drawn (STYLE scaled by each size's
text and line factors); the same drawing code makes them all.

Fonts: Gill Sans (as on the Wenakeening map) from Windows' fonts where it's installed,
else Helvetica.
"""
import datetime
import json
import math
import os
from collections import defaultdict

import numpy as np
import pymupdf

import elevation
from trailmap import dist_m, find_summits

PROJ = os.path.dirname(os.path.abspath(__file__))
BASE_JSON = os.path.join(PROJ, "uc_data", "osm_base.json")
OPENSPACE = os.path.join(PROJ, "openspace.geojson")
PARCELS = os.path.join(PROJ, "uc_data", "parcels.geojson")

FOREST_ZONES = "ABCFNR"
MARGIN_M = 220          # map shown past the forest's outermost signs
SITE = "tendiamonds.github.io/Quinobequin"

# Each size: the page (inches, portrait) and how big text and lines are drawn, as a factor
# of the poster's (factors of 1 were drawn for a 33 x 46 at 1:3,700). The poster is 24 x 36,
# the printer's largest (Jason, 2026-12-10). The tabloid's text about half the size.
# flyers: More information, the kiosk flyers short, on the map (not on the tabloids: Jason).
# plan: the Blazed Loops Plan's routes and posts instead of today's blazes and signs.
SIZES = [
    {"name": "poster", "page": (24, 36), "file": "upper_charles_map.pdf", "text": 0.78, "line": 0.72,
     "flyers": True},
    {"name": "tabloid", "page": (11, 17), "file": "upper_charles_map_11x17.pdf", "text": 0.5, "line": 0.42},
    {"name": "tabloid, the Blazed Loops Plan", "page": (11, 17), "file": "upper_charles_map_plan_11x17.pdf",
     "text": 0.5, "line": 0.42, "plan": "blaze_plan/plan.json"},
]
# The Blazed Loops Plan on letter paper, a sheet for each loop (Jason, 2026-12-21: to hand
# out at a trailhead or print at home; the Main Trail with the Rocky Woods Loop, beside it):
# the loop whole, with its cross trails and spurs, at about twice the tabloid's scale, the
# tabloid's text and lines, upright or sideways, whichever is bigger; the rest of the forest,
# faded, to the page's edge, a connector named where it leaves for another loop, and a
# small map of the whole forest with this sheet's part on it. Areas: the plan's (a route's
# area, a spur's from its key, a connector's from its ends).
for _file, _areas, _loops in (
        ("college_rock", ("C",), "College Rock Loop"),
        ("beaver_brook", ("B",), "Beaver Brook Loop"),
        ("adams", ("A",), "Adams Loop"),
        ("middle", ("A2",), "Middle Loop"),
        ("rocky_woods", ("R", "NM"), "Rocky Woods Loop and the Main Trail"),
        ("fairbanks", ("F",), "Fairbanks Loop")):
    SIZES.append({"name": "letter, the %s" % _loops, "page": (8.5, 11),
                  "file": "upper_charles_map_plan_%s.pdf" % _file, "text": 0.5, "line": 0.42,
                  "plan": "blaze_plan/plan.json", "sheet": {"areas": _areas, "loops": _loops}})
SHEET_PAD_M = 90       # map shown past a sheet's own trails
# Miller Hill and Highland on letter paper (Jason, 2026-12-23): another of the plan's views
# (`view`: its trails as blazed, its signposts), framed on its trails (`AREA_PAD_M` past
# them), upright or sideways, whichever is bigger. (Wenakeening has the Land Trust's own map.)
AREA_PAD_M = 120
# Miller Hill's trails sit on the frame's south edge, the room the page has to spare above
# them, for the legend (`south_edge`; centered, too much of it went south of the trails).
for _view, _file, _name, _left, _south in (
        ("M", "miller_hill_map.pdf", "Miller Hill",
         "Miller Hill's trails as blazed (the kiosk map's, 2024); the signposts are the %s's (December %d), %s.",
         True),
        ("H", "highland_map.pdf", "Highland",
         "Highland's trails as OpenStreetMap names them, the blazes not yet checked on the ground; the signposts "
         "are the %s's (December %d), %s, not yet numbered.", False)):
    SIZES.append({"name": "letter, %s" % _name, "page": (8.5, 11), "file": _file, "text": 0.5, "line": 0.42,
                  "plan": "blaze_plan/plan.json", "view": _view, "title": "%s Trail Map" % _name,
                  "left_fmt": _left, "clear_panels": True, "south_edge": _south})
SHEET_FADE = 0.6       # the white over the rest of the forest
SHEET_BUF = 28         # points: a sheet's own part, past its trails
POST = (0.09, 0.24, 0.17)        # the plan's signposts: the blades' dark green
WHITE_EDGE, WHITE_EDGE_W = (0.38, 0.38, 0.38), 1.8   # a white blaze band's edge (when it was fainter, on paper a white trail looked unblazed: Jason)

INK = (0.2, 0.18, 0.15)
BAND = (0.86, 0.91, 0.72)       # the title band and legend's light green
BAND_DARK = (0.33, 0.27, 0.17)  # its dark brown
WATER = (0.80, 0.89, 0.95)
WATER_LINE = (0.55, 0.75, 0.88)
WETLAND = (0.90, 0.95, 0.96)
WETLAND_MARK = (0.55, 0.72, 0.80)
OPEN_SPACE = (0.94, 0.965, 0.92)
ROAD = (0.89, 0.89, 0.89)
ROAD_EDGE = (0.80, 0.80, 0.80)
BUILDING = (0.84, 0.84, 0.84)
WALL = (0.70, 0.65, 0.57)         # stone walls, a chain of stones as on the Land Trust's map (Jason, 2026-12-23),
                                  # filled, warm and soft, no outline: not like a white-blazed or unblazed trail
PROPERTY = (0.42, 0.42, 0.42)      # property lines, dash-dot (theirs too)
CONTOUR = (0.84, 0.84, 0.84)
CONTOUR_INDEX = (0.74, 0.74, 0.74)
LABEL = (0.18, 0.18, 0.18)
ROAD_LABEL = (0.45, 0.45, 0.45)
WATER_LABEL = (0.25, 0.48, 0.66)
PARKING = (0.62, 0.45, 0.10)
BRIDGE_WOOD = (0.61, 0.48, 0.31)
BRIDGE_RAIL = (0.36, 0.27, 0.15)
LOG_WOOD = (0.48, 0.36, 0.23)       # a row of logs (the map's #7b5b3a)

CONTOUR_FT, INDEX_FT = 10, 50

# Sizes on the poster, in points (scaled for the others)
STYLE = {
    "trail_dot": 1.7, "trail_gap": 3.6, "blaze_band": 4.6,
    "rail_trail": 2.6, "road_link": 1.1,
    "road": {"highway": 11, "major": 8, "minor": 6, "service": 3},
    "stream": 0.9, "contour": 0.35, "contour_index": 0.7, "wall_r": 0.95, "wall_step": 2.7,
    "town_line": 2.4,
    "trail_label": 9.5, "road_label": 9, "water_label": 9, "town_label": 16, "summit_label": 9,
    "sign_text": 7.5, "parking": 11, "bridge": 4.8,
}


def rgb(hexcolor):
    h = hexcolor.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


# ---------------------------------------------------------------------------
# Fonts
# ---------------------------------------------------------------------------

FONT_FILES = {"reg": "GIL_____.TTF", "bold": "GILB____.TTF", "ital": "GILI____.TTF"}
FONT_FALLBACK = {"reg": "helv", "bold": "hebo", "ital": "heit"}


class Fonts:
    """The fonts, each by its role ("reg", "bold", "ital"): a pymupdf.Font to measure with,
    and what to insert it as on a page"""

    def __init__(self):
        folder = os.path.join(os.environ.get("WINDIR", "C:/Windows"), "Fonts")
        self.files, self.font = {}, {}
        for role, name in FONT_FILES.items():
            path = os.path.join(folder, name)
            if os.path.exists(path):
                self.files[role] = path
                self.font[role] = pymupdf.Font(fontfile=path)
            else:
                self.font[role] = pymupdf.Font(FONT_FALLBACK[role])

    def add_to(self, page, prefix):
        """The fonts on page, named with prefix (each page its own: a page holding another
        page with the same names would use the other's)"""
        for role in FONT_FILES:
            if role in self.files:
                page.insert_font(fontname=prefix + role, fontfile=self.files[role])

    def name(self, role, prefix):
        return prefix + role if role in self.files else FONT_FALLBACK[role]

    def width(self, text, role, size, spacing=0):
        return self.font[role].text_length(text, fontsize=size) + spacing * max(len(text) - 1, 0)


# ---------------------------------------------------------------------------
# Where things go on the page
# ---------------------------------------------------------------------------

class View:
    """Lon/lat to points on a map frame w x h (points, y down), north up, the box
    (west, south, east, north) fitted in and centered; or, south_edge, its south on the
    frame's bottom edge (the room to spare all above it)"""

    def __init__(self, box, w, h, south_edge=False):
        west, south, east, north = box
        self.lon0, self.lat0 = (west + east) / 2, (south + north) / 2
        phi = math.radians(self.lat0)
        self.kx = 111320 * math.cos(phi)
        self.ky = 111132.95 - 559.82 * math.cos(2 * phi)
        bw, bh = (east - west) * self.kx, (north - south) * self.ky
        self.s = min(w / bw, h / bh)          # points per meter
        self.w, self.h = w, h
        if south_edge:
            self.lat0 = south + h / 2 / (self.ky * self.s)

    def pt(self, lon, lat):
        return (self.w / 2 + (lon - self.lon0) * self.kx * self.s,
                self.h / 2 - (lat - self.lat0) * self.ky * self.s)

    def pts(self, coords):
        return [self.pt(c[0], c[1]) for c in coords]

    def lonlat(self, x, y):
        return (self.lon0 + (x - self.w / 2) / self.s / self.kx, self.lat0 - (y - self.h / 2) / self.s / self.ky)

    def box(self, pad=0):
        west, north = self.lonlat(-pad, -pad)
        east, south = self.lonlat(self.w + pad, self.h + pad)
        return west, south, east, north

    def scale(self):
        return 1 / self.s / (0.0254 / 72)     # 1 : this


def flat(geom):
    if geom["type"] == "MultiLineString":
        return [c for part in geom["coordinates"] for c in part]
    return geom["coordinates"]


def cumulative(coords):
    out = [0.0]
    for a, b in zip(coords, coords[1:]):
        out.append(out[-1] + dist_m(a[0], a[1], b[0], b[1]))
    return out


def slice_line(coords, cum, a, b):
    """The stretch of coords from a to b meters along (cum: cumulative())"""
    def at(d):
        i = max(0, min(len(cum) - 2, int(np.searchsorted(cum, d)) - 1))
        seg = cum[i + 1] - cum[i] or 1
        t = max(0.0, min(1.0, (d - cum[i]) / seg))
        p, q = coords[i], coords[i + 1]
        return i, [p[0] + t * (q[0] - p[0]), p[1] + t * (q[1] - p[1])]
    ia, pa = at(a)
    ib, pb = at(b)
    return [pa] + [c for c in coords[ia + 1:ib + 1]] + [pb]


def page_length(p):
    return sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(p, p[1:]))


def simplify(p, tol):
    """Douglas-Peucker, for lines with many more points than the page can show"""
    if len(p) < 3:
        return p
    a = np.asarray(p, dtype=float)
    keep = np.zeros(len(a), dtype=bool)
    keep[0] = keep[-1] = True
    stack = [(0, len(a) - 1)]
    while stack:
        i, j = stack.pop()
        if j <= i + 1:
            continue
        seg = a[j] - a[i]
        L = math.hypot(*seg) or 1e-9
        r = a[i + 1:j] - a[i]
        d = np.abs(seg[0] * r[:, 1] - seg[1] * r[:, 0]) / L
        k = int(np.argmax(d))
        if d[k] > tol:
            m = i + 1 + k
            keep[m] = True
            stack += [(i, m), (m, j)]
    return [tuple(x) for x in a[keep]]


def smooth_axis(a, k, axis):
    """a averaged over k (odd) neighbors along axis, its ends held"""
    r = k // 2
    pad = [(0, 0)] * a.ndim
    pad[axis] = (r, r)
    b = np.pad(a, pad, mode="edge")
    n = a.shape[axis]
    return sum(np.take(b, range(i, i + n), axis=axis) for i in range(k)) / k


def gaussian(z, sigma):
    """z blurred (sigma in cells), both ways"""
    r = int(3 * sigma)
    w = np.exp(-0.5 * (np.arange(-r, r + 1) / sigma) ** 2)
    w /= w.sum()
    for axis in (0, 1):
        pad = [(0, 0), (0, 0)]
        pad[axis] = (r, r)
        b = np.pad(z, pad, mode="edge")
        n = z.shape[axis]
        z = sum(wi * np.take(b, range(i, i + n), axis=axis) for i, wi in enumerate(w))
    return z


def point_in_ring(x, y, ring):
    """Whether (x, y) is inside ring; or, for arrays x and y, which of them are"""
    r = np.asarray(ring, dtype=float)
    x0, y0 = r[:, 0], r[:, 1]
    x1, y1 = np.roll(x0, -1), np.roll(y0, -1)
    X, Y = np.atleast_1d(x)[:, None], np.atleast_1d(y)[:, None]
    with np.errstate(divide="ignore", invalid="ignore"):
        cross = ((y0 > Y) != (y1 > Y)) & (X < (x1 - x0) * (Y - y0) / (y1 - y0) + x0)
    inside = cross.sum(axis=1) % 2 == 1
    return inside if np.ndim(x) else bool(inside[0])


# ---------------------------------------------------------------------------
# Contours from the lidar
# ---------------------------------------------------------------------------

# Marching squares: each cell's corners above the level (top left 8, top right 4, bottom
# right 2, bottom left 1) give the edges its line crosses
CASES = {1: ["LB"], 2: ["BR"], 3: ["LR"], 4: ["TR"], 5: ["TR", "LB"], 6: ["TB"], 7: ["LT"],
         8: ["LT"], 9: ["TB"], 10: ["LT", "BR"], 11: ["TR"], 12: ["LR"], 13: ["BR"], 14: ["LB"]}


def contour_lines(z, level):
    """Lines (lists of (row, col), fractional) where grid z crosses level"""
    R, C = z.shape
    b = z > level
    case = b[:-1, :-1] * 8 + b[:-1, 1:] * 4 + b[1:, 1:] * 2 + b[1:, :-1] * 1
    edge = {"T": lambda i, j: 2 * (i * C + j), "B": lambda i, j: 2 * ((i + 1) * C + j),
            "L": lambda i, j: 2 * (i * C + j) + 1, "R": lambda i, j: 2 * (i * C + j + 1) + 1}
    e1, e2 = [], []
    for c, pairs in CASES.items():
        i, j = np.nonzero(case == c)
        if not len(i):
            continue
        for pr in pairs:
            e1.append(edge[pr[0]](i, j))
            e2.append(edge[pr[1]](i, j))
    if not e1:
        return []
    e1, e2 = np.concatenate(e1), np.concatenate(e2)
    ids = np.unique(np.concatenate([e1, e2]))
    k, horiz = ids // 2, ids % 2 == 0
    i, j = k // C, k % C
    i2, j2 = np.where(horiz, i, np.minimum(i + 1, R - 1)), np.where(horiz, np.minimum(j + 1, C - 1), j)
    za, zb = z[i, j], z[i2, j2]
    t = np.clip((level - za) / np.where(zb == za, 1e-9, zb - za), 0, 1)
    rows, cols = i + np.where(horiz, 0, t), j + np.where(horiz, t, 0)
    where = {int(e): (float(r), float(c)) for e, r, c in zip(ids, rows, cols)}
    # Join the cells' pieces into lines, end to end
    nbr = {}
    for a, b2 in zip(e1.tolist(), e2.tolist()):
        nbr.setdefault(a, []).append(b2)
        nbr.setdefault(b2, []).append(a)
    seen, lines = set(), []
    for start in list(nbr):
        if start in seen or len(nbr[start]) == 2:
            continue
        lines.append(walk(start, nbr, seen))
    for start in list(nbr):          # closed loops: every point has two neighbors
        if start not in seen:
            lines.append(walk(start, nbr, seen))
    return [[where[e] for e in line] for line in lines if len(line) > 2]


def walk(start, nbr, seen):
    line, prev, cur = [start], None, start
    seen.add(start)
    while True:
        nxt = [n for n in nbr[cur] if n != prev and n not in seen]
        if not nxt:
            if line[0] in nbr[cur] and len(line) > 2:
                line.append(line[0])
            return line
        prev, cur = cur, nxt[0]
        seen.add(cur)
        line.append(cur)


def contours(view, dem):
    """Every contour in view: [(feet, is_index, page points), ...]"""
    if not (dem and os.path.exists(dem)):
        return []
    z, w, s, e, n = elevation.georeference(dem)
    rows, cols = z.shape
    dx, dy = (e - w) / cols, (n - s) / rows
    west, south, east, north = view.box(pad=20)
    c0, c1 = max(0, int((west - w) / dx)), min(cols, int((east - w) / dx) + 2)
    r0, r1 = max(0, int((n - north) / dy)), min(rows, int((n - south) / dy) + 2)
    step = max(1, int(round(6 / (dx * view.kx))))            # a point every 6 m or so
    grid = gaussian(z[r0:r1, c0:c1], 2.0)[::step, ::step] * 3.28084
    out = []
    lo, hi = math.ceil(grid.min() / CONTOUR_FT) * CONTOUR_FT, grid.max()
    for ft in np.arange(lo, hi, CONTOUR_FT):
        for line in contour_lines(grid, ft):
            p = [view.pt(w + (c0 + c * step + 0.5) * dx, n - (r0 + r * step + 0.5) * dy) for r, c in line]
            p = simplify(p, 0.25)
            if page_length(p) > 6:
                out.append((int(ft), int(ft) % INDEX_FT == 0, p))
    return out


# ---------------------------------------------------------------------------
# Labels: a grid of what's taken on the page, and text set along lines
# ---------------------------------------------------------------------------

class Taken:
    """Which bits of the frame are taken (by lines, signs, labels), a cell per point"""

    def __init__(self, w, h, res=1.0):
        self.res = res
        self.a = np.zeros((int(h / res) + 2, int(w / res) + 2), dtype=bool)
        self.keep = None   # a copy of a once the trails and signs are in (draw_map)

    def _ij(self, pts):
        q = np.asarray(pts) / self.res
        j, i = q[:, 0].astype(int), q[:, 1].astype(int)
        ok = (i >= 0) & (j >= 0) & (i < self.a.shape[0]) & (j < self.a.shape[1])
        return i, j, ok

    def free(self, pts):
        i, j, ok = self._ij(pts)
        return ok.all() and not self.a[i, j].any()

    def take(self, pts, grow=0):
        i, j, ok = self._ij(pts)
        i, j = i[ok], j[ok]
        g = int(round(grow / self.res))
        for di in range(-g, g + 1):
            for dj in range(-g, g + 1):
                self.a[np.clip(i + di, 0, self.a.shape[0] - 1), np.clip(j + dj, 0, self.a.shape[1] - 1)] = True

    def take_line(self, p, width):
        """A line's points, every point or so, and as wide as width"""
        pts = []
        for a, b in zip(p, p[1:]):
            n = max(1, int(math.hypot(b[0] - a[0], b[1] - a[1]) / self.res))
            t = np.linspace(0, 1, n + 1)[:, None]
            pts.append(np.asarray(a) + t * (np.asarray(b) - np.asarray(a)))
        if pts:
            self.take(np.vstack(pts), grow=width / 2)

    def take_rect(self, r, grow=0):
        xs = np.arange(r[0], r[2] + self.res, self.res)
        ys = np.arange(r[1], r[3] + self.res, self.res)
        X, Y = np.meshgrid(xs, ys)
        self.take(np.column_stack([X.ravel(), Y.ravel()]), grow)

    def rect_free(self, r):
        xs = np.arange(r[0], r[2] + self.res, self.res)
        ys = np.arange(r[1], r[3] + self.res, self.res)
        X, Y = np.meshgrid(xs, ys)
        return self.free(np.column_stack([X.ravel(), Y.ravel()]))


def resample(p, step):
    """A line's points every step (points) along it, smoothed a little"""
    a = np.asarray(p, dtype=float)
    seg = np.hypot(*np.diff(a, axis=0).T)
    cum = np.concatenate([[0], np.cumsum(seg)])
    if cum[-1] < step * 2:
        return a
    d = np.arange(0, cum[-1], step)
    out = np.column_stack([np.interp(d, cum, a[:, 0]), np.interp(d, cum, a[:, 1])])
    k = 5
    if len(out) > 2 * k:
        sm = smooth_axis(out, k, 0)
        sm[:k // 2 + 1], sm[-(k // 2 + 1):] = out[:k // 2 + 1], out[-(k // 2 + 1):]
        out = sm
    return out


def offset_path(p, off):
    """Path p moved off points to the left of its direction (y down), point by point"""
    d = np.gradient(p, axis=0)
    n = np.hypot(d[:, 0], d[:, 1])
    n[n == 0] = 1
    normal = np.column_stack([d[:, 1] / n, -d[:, 0] / n])
    o = p + normal * off
    cum = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(o, axis=0).T))])
    return o, cum


def layout(o, cum, start, text, font, size, spacing):
    """Each letter of text along path o (cum: its lengths), from start: (x, y, letter,
    angle in degrees, advance), or None if it runs off the end"""
    out, d = [], start
    for ch in text:
        adv = font.text_length(ch, fontsize=size)
        if d + adv > cum[-1]:
            return None
        x0, y0 = np.interp(d, cum, o[:, 0]), np.interp(d, cum, o[:, 1])
        x1, y1 = np.interp(d + adv, cum, o[:, 0]), np.interp(d + adv, cum, o[:, 1])
        out.append((float(x0), float(y0), ch, math.degrees(math.atan2(y1 - y0, x1 - x0)), adv))
        d += adv + spacing
    return out


class Labeler:
    def __init__(self, page, fonts, taken, prefix):
        self.page, self.fonts, self.taken, self.prefix = page, fonts, taken, prefix
        self.placed, self.missed = 0, []
        self.shape = None

    def text_along(self, path, text, role, size, color, offset, spacing=0, halo=True, max_turn=0.30,
                   total_turn=1.1, prefer=0.5, ok=None):
        """Set text along a page path, beside it (either side, upright), where it's free and
        bends little under it; prefer: where along it (0..1) to try first; ok: a test of
        the text's middle (x, y), if any. True if placed."""
        font = self.fonts.font[role]
        width = self.fonts.width(text, role, size, spacing)
        step = max(0.8, size / 6)
        p = resample(path, step)
        if len(p) < 4 or (len(p) - 1) * step < width * 1.05:
            return False
        L = (len(p) - 1) * step
        cap = size * 0.72
        ways = {}
        for direction in (1, -1):
            q = p if direction == 1 else p[::-1]
            for side in (1, -1):
                ways[direction, side] = offset_path(q, offset if side == 1 else -(offset + cap))
        starts = np.arange(0, L - width, step * 2)
        starts = starts[np.argsort(np.abs(starts + width / 2 - prefer * L))]
        for s0 in starts:
            for (direction, side), (o, cum) in ways.items():
                n0 = int((s0 if direction == 1 else L - s0 - width) / step)
                if n0 < 0 or n0 >= len(cum):
                    continue
                g = layout(o, cum, cum[n0], text, font, size, spacing)
                if not g:
                    continue
                ang = np.radians([x[3] for x in g])
                mean = math.atan2(float(np.mean(np.sin(ang))), float(np.mean(np.cos(ang))))
                if abs(mean) > math.pi / 2:      # upside down: the other way along it
                    continue
                turn = np.abs((np.diff(ang) + math.pi) % (2 * math.pi) - math.pi)
                if turn.max(initial=0) > max_turn or turn.sum() > total_turn:
                    continue
                samples = []
                for x, y, ch, a, adv in g:
                    ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
                    for u in np.linspace(0, adv, max(2, int(adv / 1.0) + 1)):
                        for h in np.linspace(0, cap, 6):
                            samples.append((x + ca * u + sa * h, y + sa * u - ca * h))
                samples = np.asarray(samples)
                if ok and not ok(*samples.mean(axis=0)):
                    continue
                if not self.taken.free(samples):
                    continue
                if turn.sum() < 0.12:             # straight enough: set as one, evenly spaced
                    self.text(g[0][0], g[0][1], text, role, size, color, math.degrees(mean), halo, spacing)
                else:
                    self.glyphs([(x, y, ch, a) for x, y, ch, a, adv in g if ch != " "], role, size, color, halo)
                self.taken.take(samples, grow=size * 0.25)
                return True
        return False

    def text(self, x, y, s, role, size, color, angle=0, halo=True, spacing=0):
        """Text with its baseline starting at (x, y), turned angle degrees (clockwise, as
        the page's y runs down); spacing: extra points between letters"""
        if not spacing:
            self.glyphs([(x, y, s, angle)], role, size, color, halo)
            return
        ca, sa = math.cos(math.radians(angle)), math.sin(math.radians(angle))
        glyphs = []
        for ch in s:
            if ch != " ":
                glyphs.append((x, y, ch, angle))
            adv = self.fonts.width(ch, role, size) + spacing
            x, y = x + ca * adv, y + sa * adv
        self.glyphs(glyphs, role, size, color, halo)

    def glyphs(self, pieces, role, size, color, halo):
        """Pieces of text [(x, y, text, angle)]: all their white halos first, so one's halo
        doesn't cover the one before it"""
        name = self.fonts.name(role, self.prefix)
        if self.shape is None:
            self.shape = self.page.new_shape()
        for part in (("halo", "fill") if halo else ("fill",)):
            for x, y, s, angle in pieces:
                pivot = pymupdf.Point(x, y)
                kw = dict(fontsize=size, fontname=name, morph=(pivot, pymupdf.Matrix(-angle)) if angle else None)
                if part == "halo":
                    self.shape.insert_text(pivot, s, color=(1, 1, 1), render_mode=1, border_width=0.22, **kw)
                else:
                    self.shape.insert_text(pivot, s, color=color, **kw)

    def flush(self):
        """Put the text so far on the page (it's kept in one shape: a page's insert_text
        gets slower with every call), over everything drawn before"""
        if self.shape is not None:
            self.shape.commit()
            self.shape = None


# ---------------------------------------------------------------------------
# The map
# ---------------------------------------------------------------------------

def forest_box(ints):
    pts = [f["geometry"]["coordinates"] for f in ints["features"]
           if f["properties"].get("zone") in FOREST_ZONES and not f["properties"].get("no_sign")]
    lons, lats = [p[0] for p in pts], [p[1] for p in pts]
    pad_lon, pad_lat = MARGIN_M / 82000, MARGIN_M / 111000
    return min(lons) - pad_lon, min(lats) - pad_lat, max(lons) + pad_lon, max(lats) + pad_lat


def visible(view, p, pad=30):
    return any(-pad <= x <= view.w + pad and -pad <= y <= view.h + pad for x, y in p)


def dist_to_lines(pts, lines):
    """Each point's distance to the nearest of lines' segments (page points)"""
    pts = np.asarray(pts, dtype=float)
    best = np.full(len(pts), np.inf)
    for q in lines:
        q = np.asarray(q, dtype=float)
        a, b = q[:-1], q[1:]
        ab = b - a
        L2 = np.maximum((ab ** 2).sum(1), 1e-12)
        t = np.clip(((pts[:, None, :] - a[None]) * ab[None]).sum(2) / L2[None], 0, 1)
        near = a[None] + t[..., None] * ab[None]
        best = np.minimum(best, np.sqrt(((pts[:, None, :] - near) ** 2).sum(2)).min(1))
    return best


def town_lines_once(view, towns, tol_m=15):
    """The towns' outlines as page lines, a border two towns share only once: each
    town's segments along an earlier town's outline (within tol_m) left off"""
    out, done = [], []
    for t in towns:
        for ring in t["rings"]:
            p = view.pts(ring)
            if done and len(p) > 1:
                mids = [((a[0] + b[0]) / 2, (a[1] + b[1]) / 2) for a, b in zip(p, p[1:])]
                keep = dist_to_lines(mids, done) > tol_m * view.s
                run = None
                for i, k in enumerate(keep):
                    if k:
                        run = run or [p[i]]
                        run.append(p[i + 1])
                    elif run:
                        out.append(run)
                        run = None
                if run:
                    out.append(run)
            else:
                out.append(p)
            done.append(p)
    return out


def line(shape, p, width, color, dashes=None, cap=1, join=1, opacity=1):
    if len(p) < 2:
        return
    shape.draw_polyline(p)
    shape.finish(width=width, color=color, fill=None, lineCap=cap, lineJoin=join, dashes=dashes,
                 closePath=False, stroke_opacity=opacity)


def area(shape, p, fill, color=None, width=0):
    if len(p) < 3:
        return
    shape.draw_polyline(p)
    shape.finish(width=width, color=color, fill=fill, closePath=True)


def draw_map(page, view, data, size, fonts):
    """The map itself on page (its frame: the page's own rect, so whatever runs past is
    cut off when it's placed)"""
    kl, kt = size["line"], size["text"]
    W = lambda key: STYLE[key] * kl
    T = lambda key: STYLE[key] * kt
    sh = page.new_shape()
    base = data["base"]
    drawn = data["drawn"] = set()     # what's on the page, for the legend (only what's used)

    # Protected land, a faint green; then water and wetlands
    for ring in data["open_space"]:
        p = view.pts(ring)
        if visible(view, p):
            area(sh, p, OPEN_SPACE)
            drawn.add("open")
    for f in base:
        if f["kind"] == "wetland" and "ring" in f:
            p = view.pts(f["ring"])
            if visible(view, p):
                area(sh, p, WETLAND)
                drawn.add("wetland")
    for f in base:
        if f["kind"] == "water" and "ring" in f:
            p = view.pts(f["ring"])
            if visible(view, p):
                area(sh, p, WATER)
                drawn.add("water")
    sh.commit()

    # Marsh marks in the wetlands: little tufts on a staggered grid
    sh = page.new_shape()
    gap = 14 * kl
    for f in base:
        if f["kind"] != "wetland" or "ring" not in f:
            continue
        p = view.pts(f["ring"])
        if not visible(view, p):
            continue
        xs, ys = [q[0] for q in p], [q[1] for q in p]
        grid = [(x, y) for row, y in enumerate(np.arange(min(ys) + gap / 2, max(ys), gap * 0.8))
                for x in np.arange(min(xs) + (gap / 2 if row % 2 else 0), max(xs), gap)
                if -gap < x < view.w + gap and -gap < y < view.h + gap]
        if not grid:
            continue
        gx, gy = np.array(grid).T
        w = 2.2 * kl
        for x, y in zip(gx[point_in_ring(gx, gy, p)], gy[point_in_ring(gx, gy, p)]):
            sh.draw_line((x - w, y), (x + w, y))
            sh.draw_line((x - w * 0.5, y - 1.6 * kl), (x - w * 0.5, y))
            sh.draw_line((x + w * 0.5, y - 1.6 * kl), (x + w * 0.5, y))
    sh.finish(width=0.45 * kl, color=WETLAND_MARK, closePath=False)
    sh.commit()

    # Contours
    sh = page.new_shape()
    for ft, index, p in data["contours"]:
        if not index:
            line(sh, p, STYLE["contour"] * kl, CONTOUR)
    for ft, index, p in data["contours"]:
        if index:
            line(sh, p, STYLE["contour_index"] * kl, CONTOUR_INDEX)
    sh.commit()
    if data["contours"]:
        drawn.add("contour")

    # Property lines: dash-dot, as on the Land Trust's map
    sh = page.new_shape()
    for p in data.get("property") or []:
        line(sh, p, 0.6 * kl, PROPERTY, dashes="[%g %g %g %g] 0" % (6 * kl, 1.6 * kl, 1.2 * kl, 1.6 * kl), cap=0)
        drawn.add("property")
    sh.commit()

    # Buildings, streams, roads, walls
    sh = page.new_shape()
    for f in base:
        if f["kind"] == "building" and "ring" in f:
            p = view.pts(f["ring"])
            if visible(view, p, 0):
                area(sh, p, BUILDING)
    for f in base:
        if f["kind"] == "stream" and "line" in f:
            p = view.pts(f["line"])
            if visible(view, p):
                line(sh, p, W("stream"), WATER_LINE)
                drawn.add("water")
    sh.commit()
    roads = [(f, view.pts(f["line"])) for f in base if f["kind"].startswith("road_") and "line" in f]
    roads = [(f, p) for f, p in roads if visible(view, p)]
    order = ["service", "minor", "major", "highway"]
    sh = page.new_shape()
    for cls in order:
        for f, p in roads:
            if f["kind"] == "road_" + cls:
                line(sh, p, STYLE["road"][cls] * kl + 1.0 * kl, ROAD_EDGE)
    for cls in order:
        for f, p in roads:
            if f["kind"] == "road_" + cls:
                line(sh, p, STYLE["road"][cls] * kl, ROAD)
    sh.commit()
    sh = page.new_shape()
    for f in base:
        if f["kind"] == "wall" and "line" in f:
            p = view.pts(f["line"])
            if not visible(view, p):
                continue
            q = resample(p, STYLE["wall_step"] * kl)
            for x, y in q:
                sh.draw_circle((x, y), STYLE["wall_r"] * kl)
            drawn.add("wall")
    sh.finish(width=0, color=None, fill=WALL, closePath=False)
    sh.commit()

    # Town lines, each once (two towns' outlines share it: drawn twice, the dashes fill
    # each other's gaps and it looks solid)
    sh = page.new_shape()
    for p in town_lines_once(view, data["towns"]):
        if visible(view, p):
            line(sh, p, W("town_line"), (0.1, 0.1, 0.1), dashes="[%g %g] 0" % (16 * kl, 7 * kl), cap=0)
            drawn.add("town")
    sh.commit()

    # Trails: blaze bands, then the dots (the rail trail as long dashes)
    taken = Taken(view.w, view.h, res=1.0 if kl >= 0.9 else 0.5)
    trails = data["trails"]
    sh = page.new_shape()
    for kind, color, other, p, side in data.get("plan") or []:
        if not visible(view, p):
            continue
        drawn.add({"cut": "cut", "connector": "conn", "spur": "spur"}.get(kind, "blaze"))
        wb = W("blaze_band") * (0.7 if kind == "cut" else 1)
        taken.take_line(p, wb + 0.6 * kl)
        if side:                        # double blazed: its share of the band, on its side
            k, n = side
            wb = W("blaze_band") * 1.2 / n
            p = offset_line(p, (k - (n - 1) / 2) * wb)
        if kind == "spur":
            line(sh, p, wb * 1.15, color, dashes="[0 %g] 0" % (wb * 1.7), cap=1)
            continue
        if color == (1, 1, 1):
            line(sh, p, wb + WHITE_EDGE_W * kl, WHITE_EDGE, cap=0)
        if kind == "connector":
            line(sh, p, wb, color, cap=0)
        else:
            blaze_band(sh, p, wb, color, other, kl)
        if kind == "connector":
            line(sh, p, wb, other, dashes="[%g %g] 0" % (7 * kl, 7 * kl), cap=0)
        elif kind == "spur":            # spurs: the loop's color as dots (drawn over the band's halo)
            pass
        elif sum(color) < 0.5:          # black: a white core, so the trail's dots still show
            line(sh, p, wb * 0.5, (1, 1, 1), cap=0)
    for t in trails:
        for color, p in t["bands"]:
            if visible(view, p):
                line(sh, p, W("blaze_band"), color, cap=0)
                if color == (1, 1, 1):
                    line(sh, p, W("blaze_band") + WHITE_EDGE_W * kl, WHITE_EDGE, cap=0)
                    line(sh, p, W("blaze_band"), (1, 1, 1), cap=0)
    sh.commit()
    sh = page.new_shape()
    for t in trails:
        p = t["page"]
        if not visible(view, p):
            continue
        drawn.add(t["kind"])            # rail, road, closed, trail
        if t["kind"] == "rail":
            line(sh, p, W("rail_trail"), (0, 0, 0), dashes="[%g %g] 0" % (11 * kl, 5 * kl), cap=0)
        elif t["kind"] == "road":
            line(sh, p, W("road_link"), (0.45, 0.45, 0.45), dashes="[%g %g] 0" % (4 * kl, 3 * kl), cap=0)
        elif t["kind"] == "closed":
            line(sh, p, W("trail_dot"), (0.85, 0.45, 0.5), dashes="[%g %g] 0" % (0.01, W("trail_gap") * 1.6))
        else:
            line(sh, p, W("trail_dot"), (0, 0, 0), dashes="[0 %g] 0" % W("trail_gap"))
        taken.take_line(p, (W("blaze_band") if t["bands"] else W("trail_dot")) + 0.6 * kl)
    sh.commit()

    # Bridges: brown planks across the trail and a dark rail each side
    sh = page.new_shape()
    for b in data["bridges"]:
        p = b["page"]
        if not visible(view, p, 0):
            continue
        drawn.add("bridge")
        if page_length(p) < 7 * kl:
            mx, my = p[len(p) // 2]
            (ax, ay), (bx, by) = p[0], p[-1]
            L = math.hypot(bx - ax, by - ay) or 1
            ux, uy = (bx - ax) / L, (by - ay) / L
            h = 3.5 * kl
            p = [((ax + bx) / 2 - ux * h, (ay + by) / 2 - uy * h), ((ax + bx) / 2 + ux * h, (ay + by) / 2 + uy * h)]
        if b["stones"]:
            for x, y in resample(p, 2.6 * kl):
                sh.draw_circle((x, y), 1.4 * kl)
            sh.finish(width=0.4 * kl, color=(0.38, 0.38, 0.38), fill=(0.62, 0.62, 0.62), closePath=False)
            continue
        if b["logs"]:                 # a row of logs: thick brown logs across, no rails
            line(sh, p, W("bridge") + 1.6 * kl, LOG_WOOD, dashes="[%g %g] 0" % (0.9 * kl, 0.6 * kl), cap=0)
            continue
        line(sh, p, W("bridge") + 1.6 * kl, BRIDGE_RAIL, cap=0)
        line(sh, p, W("bridge"), BRIDGE_WOOD, cap=0)
        line(sh, p, W("bridge"), (1, 1, 1), dashes="[%g %g] 0" % (0.5 * kl, 1.3 * kl), cap=0, opacity=0.55)
    sh.commit()

    fonts.add_to(page, "m")
    lab = Labeler(page, fonts, taken, "m")

    # Signs (and parking), first: labels go around them
    signs = []
    for s in data["signs"]:
        x, y = view.pt(s["lon"], s["lat"])
        if not (-10 <= x <= view.w + 10 and -10 <= y <= view.h + 10):
            continue
        size_ = T("sign_text")
        w = fonts.width(s["label"], "bold", size_) + size_ * 0.8
        h = size_ * 1.35
        r = (x - w / 2, y - h / 2, x + w / 2, y + h / 2)
        signs.append((s, r, size_))
        taken.take_rect(r, grow=1.0 * kt)
        drawn.add(("entry" if s["entrance"] else "sign", s["color"]))
    parking = []
    for pk in data["parking"]:
        x, y = view.pt(pk[0], pk[1])
        if 0 <= x <= view.w and 0 <= y <= view.h:
            ps = T("parking")
            r = (x - ps / 2, y - ps / 2, x + ps / 2, y + ps / 2)
            # (a lot at an entrance sign goes just beside it, not over it)
            for _, sr, _ in signs:
                if r[0] < sr[2] and sr[0] < r[2] and r[1] < sr[3] and sr[1] < r[3]:
                    gap = 1.5 * kt
                    r = (sr[2] + gap, (sr[1] + sr[3] - ps) / 2, sr[2] + gap + ps, (sr[1] + sr[3] + ps) / 2)
            parking.append(r)
            taken.take_rect(r, grow=1.0 * kt)
            drawn.add("parking")
    # Kiosks: an "i" in a brown circle, beside its lot's P (as on the Land Trust's map), or at it
    kiosks = []
    for kq in data.get("kiosks") or []:
        x, y = view.pt(kq["lon"], kq["lat"])
        if not (0 <= x <= view.w and 0 <= y <= view.h):
            continue
        ks = T("parking")
        r = (x - ks / 2, y - ks / 2, x + ks / 2, y + ks / 2)
        if kq["at_lot"]:
            lot = min(parking, key=lambda q: math.hypot((q[0] + q[2]) / 2 - x, (q[1] + q[3]) / 2 - y), default=None)
            if lot:
                r = (lot[2] + 1.2 * kt, lot[1], lot[2] + 1.2 * kt + ks, lot[3])
        for _, sr, _ in signs:                 # not over a sign
            if r[0] < sr[2] and sr[0] < r[2] and r[1] < sr[3] and sr[1] < r[3]:
                r = (sr[2] + 1.5 * kt, (sr[1] + sr[3] - ks) / 2, sr[2] + 1.5 * kt + ks, (sr[1] + sr[3] + ks) / 2)
        kiosks.append(r)
        taken.take_rect(r, grow=1.0 * kt)
        drawn.add("kiosk")
    # The temporary signs up now (zone A's, numbered from an earlier plan): a small white
    # tag beside the sign, saying what it reads, as on the web map (beside the spot, at a
    # junction the plan doesn't sign)
    tags = []
    for ps_ in data["posted"]:
        x, y = view.pt(ps_["lon"], ps_["lat"])
        if not (0 <= x <= view.w and 0 <= y <= view.h):
            continue
        size_ = T("sign_text") * 0.92
        w, h = fonts.width(ps_["text"], "bold", size_) + size_ * 0.5, size_ * 1.25
        pill = next((r for s, r, _ in signs if abs(s["lon"] - ps_["lon"]) < 1e-7 and abs(s["lat"] - ps_["lat"]) < 1e-7), None)
        a = pill or (x - 2 * kt, y - 2 * kt, x + 2 * kt, y + 2 * kt)
        g, my = 1.2 * kt, (a[1] + a[3]) / 2
        spots = [(a[2] + g, my - h / 2), (a[0] - g - w, my - h / 2), (a[2] - w / 2, a[1] - g - h),
                 (a[2] - w / 2, a[3] + g), (a[0] - w / 2, a[1] - g - h), (a[0] - w / 2, a[3] + g)]
        r = next(((x0, y0, x0 + w, y0 + h) for x0, y0 in spots if taken.rect_free((x0, y0, x0 + w, y0 + h))),
                 (spots[0][0], spots[0][1], spots[0][0] + w, spots[0][1] + h))
        tags.append((ps_, r, size_, None if pill else (x, y)))
        taken.take_rect(r, grow=0.8 * kt)
    summits = []
    for sm in data["summits"]:
        x, y = view.pt(sm["lon"], sm["lat"])
        if 0 <= x <= view.w and 0 <= y <= view.h:
            summits.append((sm, x, y))
            drawn.add("summit")
            taken.take_rect((x - 3 * kt, y - 3 * kt, x + 3 * kt, y + 3 * kt))
    taken.keep = taken.a.copy()   # trails and signs: what the page's panels mustn't cover

    # Names: the rail trail and the towns, then trails (longest first), roads and water
    for t in trails:
        if t["kind"] == "rail" and visible(view, t["page"], 0):
            lab.text_along(t["page"], "UPPER CHARLES RAIL TRAIL", "reg", T("trail_label") * 1.05, LABEL,
                           W("rail_trail") + 2 * kl, spacing=T("trail_label") * 0.35)
    # Each town's name beside its line, inside it, in spaced capitals
    for t in data["towns"]:
        for ring in t["rings"]:
            p = view.pts(ring)
            if not visible(view, p, 0):
                continue
            inside = lambda x, y, ring=p: point_in_ring(x, y, ring)
            spots = []
            for prefer in (0.25, 0.75, 0.5):
                if any(abs(prefer - q) < 0.3 for q in spots):
                    continue
                if lab.text_along([q for q in p if -50 < q[0] < view.w + 50 and -50 < q[1] < view.h + 50],
                                  t["name"].upper(), "reg", T("town_label"), (0.25, 0.25, 0.25), W("town_line") / 2 + 3 * kl,
                                  spacing=T("town_label") * 0.45, halo=True, max_turn=0.08, total_turn=0.25,
                                  prefer=prefer, ok=inside):
                    spots.append(prefer)
    names = {}
    for t in trails:
        if t["kind"] in ("trail", "closed") and t["name"]:
            names.setdefault(t["name"], []).append(t)
    repeat = 0.30 * view.h                 # another label for the same name this far apart
    seen = set()
    for name, pieces in sorted(names.items(), key=lambda kv: -sum(page_length(x["page"]) for x in kv[1])):
        placed = []
        for t in sorted(pieces, key=lambda x: -page_length(x["page"])):
            p = t["page"]
            if not visible(view, p, 0) or page_length(p) < fonts.width(name, "ital", T("trail_label")) * 1.1:
                continue
            seen.add(name)
            mid = p[len(p) // 2]
            if any(math.hypot(mid[0] - q[0], mid[1] - q[1]) < repeat for q in placed):
                continue
            off = (W("blaze_band") if t["bands"] or data.get("plan") else W("trail_dot")) / 2 + 2.8 * kl
            # (where it won't fit, a little smaller, round a bend)
            if (lab.text_along(p, name, "ital", T("trail_label"), LABEL, off) or
                    lab.text_along(p, name, "ital", T("trail_label") * 0.85, LABEL, off, max_turn=0.4, total_turn=1.6)):
                placed.append(mid)
        if placed:
            lab.placed += 1
        elif name in seen:
            lab.missed.append(name)
    done = set()
    for f, p in sorted(roads, key=lambda fp: -page_length(fp[1])):
        nm = f.get("name")
        if not nm or f["kind"] == "road_service" or nm in done or not visible(view, p, 0):
            continue
        if lab.text_along(p, nm.upper(), "reg", T("road_label"), ROAD_LABEL, -T("road_label") * 0.36,
                          spacing=T("road_label") * 0.3, halo=False):
            done.add(nm)
    for f in base:
        nm = f.get("name")
        if f["kind"] == "stream" and nm and nm not in done:
            p = view.pts(f["line"])
            if visible(view, p, 0) and lab.text_along(p, nm, "ital", T("water_label"), WATER_LABEL, 1.5 * kl):
                done.add(nm)
        elif f["kind"] == "water" and nm and nm not in done and "ring" in f:
            p = view.pts(f["ring"])
            xs, ys = [q[0] for q in p], [q[1] for q in p]
            cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
            w = fonts.width(nm, "ital", T("water_label"))
            r = (cx - w / 2, cy - T("water_label") * 0.7, cx + w / 2, cy)
            if 0 < r[0] and r[2] < view.w and 0 < r[1] and r[3] < view.h and max(xs) - min(xs) > w and taken.rect_free(r):
                lab.text(r[0], r[3], nm, "ital", T("water_label"), WATER_LABEL, halo=False)
                taken.take_rect(r)
                done.add(nm)

    # Summits: a small triangle, the name and height
    for sm, x, y in summits:
        a = 3.2 * kt
        sh = page.new_shape()
        sh.draw_polyline([(x, y - a), (x + a * 0.9, y + a * 0.6), (x - a * 0.9, y + a * 0.6)])
        sh.finish(color=(0.35, 0.28, 0.18), fill=(0.35, 0.28, 0.18), closePath=True, width=0)
        sh.commit()
        txt = ((sm["name"] + " ") if sm.get("name") else "") + "%d ft" % round(sm["ele"] * 3.28084)
        size_ = T("summit_label")
        w = fonts.width(txt, "ital", size_)
        for rx, ry in ((x + a + 1.5 * kt, y + size_ * 0.35), (x - a - 1.5 * kt - w, y + size_ * 0.35),
                       (x - w / 2, y - a - 2 * kt), (x - w / 2, y + a + size_ * 0.9)):
            r = (rx, ry - size_ * 0.72, rx + w, ry + size_ * 0.15)
            if taken.rect_free(r):
                lab.text(rx, ry, txt, "ital", size_, (0.35, 0.28, 0.18))
                taken.take_rect(r)
                break

    # Signs on top: a pill in the zone's color, as on the web map (an entrance's ringed)
    lab.flush()
    sh = page.new_shape()
    for s, r, size_ in signs:
        rect = pymupdf.Rect(*r)
        if s["entrance"]:
            sh.draw_rect(rect + (-1.1 * kt, -1.1 * kt, 1.1 * kt, 1.1 * kt), radius=0.3)
            sh.finish(color=None, fill=(0.1, 0.1, 0.1), width=0)
        sh.draw_rect(rect, radius=0.3)
        sh.finish(color=(1, 1, 1), fill=s["color"], width=0.5 * kt)
    for r in parking:
        sh.draw_rect(pymupdf.Rect(*r), radius=0.12)
        sh.finish(color=(1, 1, 1), fill=PARKING, width=0.5 * kt)
    for r in kiosks:
        sh.draw_circle(((r[0] + r[2]) / 2, (r[1] + r[3]) / 2), (r[2] - r[0]) / 2)
        sh.finish(color=(1, 1, 1), fill=PARKING, width=0.5 * kt)
    for ps_, r, size_, dot in tags:
        if dot:
            sh.draw_circle(dot, 1.8 * kt)
            sh.finish(color=(1, 1, 1), fill=(0.62, 0.62, 0.62), width=0.6 * kt)
        sh.draw_rect(pymupdf.Rect(*r), radius=0.15)
        sh.finish(color=(0.33, 0.33, 0.33), fill=(1, 1, 1), width=0.6 * kt)
    sh.commit()
    for ps_, r, size_, dot in tags:
        lab.text(r[0] + size_ * 0.25, (r[1] + r[3]) / 2 + size_ * 0.34, ps_["text"], "bold", size_, (0.2, 0.2, 0.2), halo=False)
    for s, r, size_ in signs:
        w = fonts.width(s["label"], "bold", size_)
        lab.text((r[0] + r[2]) / 2 - w / 2, (r[1] + r[3]) / 2 + size_ * 0.34, s["label"], "bold", size_, (1, 1, 1), halo=False)
    for r in parking:
        ps = r[2] - r[0]
        w = fonts.width("P", "bold", ps * 0.82)
        lab.text((r[0] + r[2]) / 2 - w / 2, (r[1] + r[3]) / 2 + ps * 0.29, "P", "bold", ps * 0.82, (1, 1, 1), halo=False)
    for r in kiosks:
        ks = r[2] - r[0]
        w = fonts.width("i", "bold", ks * 0.82)
        lab.text((r[0] + r[2]) / 2 - w / 2, (r[1] + r[3]) / 2 + ks * 0.29, "i", "bold", ks * 0.82, (1, 1, 1), halo=False)
    lab.flush()
    print("  trail names: %d placed, %d not (%s)" % (lab.placed, len(lab.missed), ", ".join(lab.missed[:12])))
    return taken


def plan_bands(plan, view):
    """The plan's routes as bands under the trails: (kind, color, other color, page line,
    side), side (k, n) where n blazed trails share the line (double blazed, Jason,
    2026-12-21: both, side by side), the line then running the same way for each"""
    def key(ln):
        a, b = tuple(ln[0]), tuple(ln[-1])
        return (min(a, b), max(a, b), len(ln))
    routes = plan["forest"]["routes"]
    sharing = defaultdict(list)
    for i, r in enumerate(routes):
        if r["kind"] != "connector":
            for ln in r["lines"]:
                sharing[key(ln)].append(i)
    # each on the side its loop lies (review.py's inside: 1, its loop to the line's left as it
    # runs), left first, as the plan's page
    def side_of(j, k):
        R = routes[j]
        li = next(x for x, l2 in enumerate(R["lines"]) if key(l2) == k)
        s = (R.get("inside") or [0] * len(R["lines"]))[li]
        return s if tuple(R["lines"][li][0]) <= tuple(R["lines"][li][-1]) else -s
    for k in sharing:
        sharing[k].sort(key=lambda j: -side_of(j, k))
    out = []
    for i, r in enumerate(routes):
        for ln in r["lines"]:
            if r["kind"] == "connector":
                pts = view.pts([(q[1], q[0]) for q in ln])
                a, b = [rgb(e["color"]) if e.get("color") else (0.45, 0.45, 0.45) for e in r["ends"]]
                out.append(("connector", a, b, pts, None))
                continue
            by = sharing[key(ln)]
            if len(by) > 1 and tuple(ln[0]) > tuple(ln[-1]):   # each shared line one way, as on the page
                ln = ln[::-1]
            pts = view.pts([(q[1], q[0]) for q in ln])
            out.append((r["kind"], rgb(r["color"]), blaze_style(r), pts, (by.index(i), len(by)) if len(by) > 1 else None))
    return out


def blaze_style(r):
    """A trail blazed in triangles or dots (Miller Hill's), so told from a solid blaze of its
    color: "triangle", "dot", or None"""
    b = r.get("blaze") or ""
    return "triangle" if "triangle" in b else "dot" if "dot" in b and r["kind"] != "spur" else None


def blaze_band(sh, p, wb, color, style, kl):
    """A blaze band: solid; triangles, long square dashes of its color on white; dots, its
    color's dots on white (both edged, so the white shows)"""
    if not style:
        line(sh, p, wb, color, cap=0)
        return
    line(sh, p, wb + WHITE_EDGE_W * kl, WHITE_EDGE, cap=0)
    line(sh, p, wb, (1, 1, 1), cap=0)
    if style == "triangle":
        line(sh, p, wb, color, dashes="[%g %g] 0" % (wb * 1.6, wb * 0.9), cap=0)
    else:
        line(sh, p, wb * 0.85, color, dashes="[0 %g] 0" % (wb * 1.3), cap=1)


def offset_line(p, d):
    """Page line p moved d to its left"""
    p = np.asarray(p, float)
    t = np.gradient(p, axis=0)
    t /= np.maximum(np.hypot(t[:, 0], t[:, 1]), 1e-9)[:, None]
    return [tuple(q) for q in p + d * np.column_stack([-t[:, 1], t[:, 0]])]


def plan_posts(plan, ints):
    """The plan's signposts, drawn as signs are, with the plan's numbers (ringed at a way in)"""
    return [{"label": p.get("id") or "", "lon": p["ll"][1], "lat": p["ll"][0], "entrance": bool(p.get("entry")), "color": POST}
            for p in plan["forest"]["posts"]]


def property_lines(view, trails):
    """The lines of the parcels the map's trails cross (the assessors', uc_data/parcels.geojson;
    no names), as page lines, each boundary once (two parcels share it: drawn once, so its
    dash-dot runs on), joined end to end (Jason, 2026-12-23: as the Land Trust's map has)"""
    if not os.path.exists(PARCELS):
        return []
    with open(PARCELS, encoding="utf-8") as fh:
        feats = json.load(fh)["features"]
    pts = np.array([q for t in trails if t["kind"] != "road" for q in t["page"]
                    if -50 <= q[0] <= view.w + 50 and -50 <= q[1] <= view.h + 50])
    if not len(pts):
        return []
    rings = []
    for f in feats:
        g = f.get("geometry") or {}
        polys = [g["coordinates"]] if g.get("type") == "Polygon" else g.get("coordinates", []) if g.get("type") == "MultiPolygon" else []
        for poly in polys:
            ring = view.pts(poly[0])
            r = np.asarray(ring)
            near = pts[(pts[:, 0] >= r[:, 0].min()) & (pts[:, 0] <= r[:, 0].max()) &
                       (pts[:, 1] >= r[:, 1].min()) & (pts[:, 1] <= r[:, 1].max())]
            if len(near) and point_in_ring(near[:, 0], near[:, 1], ring).any() and visible(view, ring):
                rings.append(ring)
    key = lambda q: (round(q[0], 1), round(q[1], 1))
    edges = {}
    for ring in rings:
        for a, b in zip(ring, ring[1:] + ring[:1]):
            ka, kb = key(a), key(b)
            if ka != kb:
                edges[frozenset((ka, kb))] = (a, b)
    nbr = defaultdict(list)
    for e in edges:
        a, b = tuple(e)
        nbr[a].append(b)
        nbr[b].append(a)
    seen, out = set(), []
    for e in list(edges):
        if e in seen:
            continue
        a, b = tuple(e)
        seen.add(e)
        line_ = [a, b]
        for end in (0, 1):                 # on from each end, through points where only two meet
            while True:
                tip = line_[-1] if end else line_[0]
                prev = line_[-2] if end else line_[1]
                nxt = [q for q in nbr[tip] if q != prev and frozenset((tip, q)) not in seen]
                if len(nbr[tip]) != 2 or not nxt:
                    break
                seen.add(frozenset((tip, nxt[0])))
                if end:
                    line_.append(nxt[0])
                else:
                    line_.insert(0, nxt[0])
        out.append(line_)
    return out


def map_data(ints, trails, region, view, plan=None):
    """What the map draws, in page points for view (with plan, the Blazed Loops Plan's
    blazes and posts instead of today's)"""
    blazes = region.get("blazes", {})
    out_trails, bridges = [], []
    for f in trails["features"]:
        pr = f["properties"]
        c = flat(f["geometry"])
        if len(c) < 2:
            continue
        p = view.pts(c)
        name = pr.get("pdf_name") or pr.get("name") or ""
        kind = ("rail" if "Rail Trail" in name and name.startswith("Upper Charles") else
                "road" if pr.get("road") else "closed" if pr.get("closed") else "trail")
        cum = cumulative(c)
        bands = []
        for r in pr.get("blazes") or []:
            col = blazes.get(r[0], {}).get("color")
            if col and r[2] > r[1]:
                bands.append((rgb(col), view.pts(slice_line(c, cum, r[1], r[2]))))
        for b in pr.get("bridges") or []:
            bridges.append({"page": view.pts(slice_line(c, cum, b[0], b[1])), "stones": len(b) > 5 and b[5] == "stones",
                            "logs": len(b) > 5 and b[5] == "logs"})
        out_trails.append({"name": name, "kind": kind, "page": p, "bands": bands})
    zones = region.get("zones", {})
    signs, parking, posted = [], [], []
    for f in ints["features"]:
        pr = f["properties"]
        lon, lat = f["geometry"]["coordinates"][:2]
        if pr.get("posted_sign"):
            posted.append({"text": pr["posted_sign"], "lon": lon, "lat": lat, "junction": bool(pr.get("no_sign"))})
        if not pr.get("no_sign"):
            signs.append({"label": pr["label"], "lon": lon, "lat": lat, "entrance": bool(pr.get("entry")),
                          "color": rgb(zones.get(pr.get("zone"), {}).get("color", "#777777"))})
        if pr.get("parking") or pr.get("lot"):
            lon, lat = pr.get("drive_to") or (lon, lat)
            if not any(dist_m(lon, lat, q[0], q[1]) < 40 for q in parking):
                parking.append((lon, lat))
    with open(BASE_JSON, encoding="utf-8") as fh:
        base = json.load(fh)["features"]
    open_space = []
    if os.path.exists(OPENSPACE):
        with open(OPENSPACE, encoding="utf-8") as fh:
            for f in json.load(fh)["features"]:
                g = f["geometry"]
                polys = [g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"] if g["type"] == "MultiPolygon" else []
                open_space += [poly[0] for poly in polys]
    if plan:
        for t in out_trails:
            t["bands"] = []
        signs, posted = plan_posts(plan, ints), []
    # Information kiosks (an intersection's kiosk: beside its lot's P, or at it; and the
    # region's, at a spot of their own)
    kiosks = [{"lon": k["lon"], "lat": k["lat"], "at_lot": False} for k in region.get("kiosks", [])]
    for f in ints["features"]:
        pr = f["properties"]
        if pr.get("kiosk"):
            lon, lat = f["geometry"]["coordinates"][:2]
            at_lot = bool((pr.get("parking") or pr.get("lot")) and pr.get("drive_to"))
            kiosks.append({"lon": (pr["drive_to"] if at_lot else (lon, lat))[0],
                           "lat": (pr["drive_to"] if at_lot else (lon, lat))[1], "at_lot": at_lot})
    return {"trails": out_trails, "bridges": bridges, "signs": signs, "parking": parking, "posted": posted, "base": base,
            "plan": plan_bands(plan, view) if plan else None, "plan_routes": plan["forest"]["routes"] if plan else None,
            "open_space": open_space, "towns": region.get("towns", []), "kiosks": kiosks,
            "property": property_lines(view, out_trails),
            "summits": find_summits(region.get("summits", []), region.get("dem")),
            "contours": contours(view, region.get("dem"))}


# ---------------------------------------------------------------------------
# The page around the map: title band, legend, scale, north arrow, footer
# ---------------------------------------------------------------------------

def small_caps(lab, x, y, text, size, color, spacing):
    """Text in small capitals (as the Wenakeening map's title): each word's first letter
    full size, the rest 78%"""
    fonts = lab.fonts
    for word in text.split():
        lab.text(x, y, word[0].upper(), "reg", size, color, halo=False)
        x += fonts.width(word[0].upper(), "reg", size) + spacing
        rest = word[1:].upper()
        for ch in rest:
            lab.text(x, y, ch, "reg", size * 0.78, color, halo=False)
            x += fonts.width(ch, "reg", size * 0.78) + spacing
        x += fonts.width(" ", "reg", size) * 1.4
    return x


def small_caps_width(fonts, text, size, spacing):
    w = 0
    for word in text.split():
        w += fonts.width(word[0].upper(), "reg", size) + spacing
        w += sum(fonts.width(ch, "reg", size * 0.78) + spacing for ch in word[1:].upper())
        w += fonts.width(" ", "reg", size) * 1.4
    return w


def emptiest_corner(taken, w, h, cw, ch, avoid=()):
    best = None
    for name, (x, y) in {"bl": (0, h - ch), "br": (w - cw, h - ch), "tl": (0, 0), "tr": (w - cw, 0)}.items():
        if name in avoid:
            continue
        r = taken.a[int(y / taken.res):int((y + ch) / taken.res), int(x / taken.res):int((x + cw) / taken.res)]
        score = r.mean() if r.size else 1
        if best is None or score < best[0]:
            best = (score, name, x, y)
    return best[1:]


def legend(page, lab, fonts, x0, y0, data, region, size):
    """The legend box, at (x0, y0) on page; returns its rect. With page None, only
    measures it (to find a corner it fits)."""
    kt, kl = size["text"], size["line"]
    fs = 15 * kt
    row = fs * 1.75
    pad = fs * 0.9
    tab = fs * 2.0
    sym = fs * 3.2
    used = {r for t in data["trails"] for r, _ in t["bands"]}
    blz = [(k, v) for k, v in region.get("blazes", {}).items() if rgb(v["color"]) in used and v.get("style") == "blazes"]
    zones = region.get("zones", {})
    # only what the map draws (Jason, 2026-12-23: trimmed to what's used; with no record of
    # it, everything)
    drawn = data.get("drawn")
    has = lambda k: drawn is None or k in drawn
    signs_drawn = {k for k in (drawn or ()) if isinstance(k, tuple)}
    items = [("head", "Trails")]
    if data.get("plan_routes"):
        rs = data["plan_routes"]
        items += [("trail", None, "Trail, unblazed")]
        items += [("blaze" + ("_" + blaze_style(r) if blaze_style(r) else ""), rgb(r["color"]), r["name"])
                  for r in rs if r["kind"] in ("loop", "trail")]
        # a map whose cross trails each have their own color (Wenakeening's) lists them by name
        if size.get("cuts_by_name"):
            items += [("blaze", rgb(r["color"]), r["name"]) for r in rs if r["kind"] == "cut"]
        elif has("cut"):
            items += [("cut", None, "Cross trail or extension (a detour)")]
        if has("conn"):
            items += [("conn", None, "Connector: two diamonds, the area ahead's color on top")]
        if has("spur") and any(r["kind"] == "spur" for r in rs):
            items += [("spur", None, "Spur: from a way in, its loop's color")]
    else:
        items += [("trail", None, "Trail")]
        items += [("blaze", rgb(v["color"]), v["name"]) for k, v in blz]
    items += [it for it in (("rail", None, "Upper Charles Rail Trail"), ("road", None, "Trail along a road"),
                            ("closed", None, "Closed (impassable)"), ("bridge", None, "Bridge or boardwalk")) if has(it[0])]
    items += [("head", "Signs")]
    if data.get("plan_routes"):
        unnumbered = data["signs"] and not any(s["label"] for s in data["signs"])   # Highland's, so far
        items += [it for it in (("post", None, "Signpost, not yet numbered: a blade for each blazed trail" if unnumbered
                                 else "Signpost: its number, and a blade for each blazed trail"),
                                ("postentry", None, "Signpost at a way in"))
                  if drawn is None or ("sign" if it[0] == "post" else "entry") in {k[0] for k in signs_drawn}]
    else:
        items += [("sign", rgb(zones[z]["color"]), "%s  %s" % (z, zones[z]["name"])) for z in FOREST_ZONES if z in zones
                  if drawn is None or any(c == rgb(zones[z]["color"]) for _, c in signs_drawn)]
        if drawn is None or "entry" in {k[0] for k in signs_drawn}:
            items += [("entry", None, "Entrance sign")]
    if data["posted"]:
        items += [("posted", None, "Temporary sign up now (older number)")]
    items += [it for it in (("parking", None, "Parking"), ("kiosk", None, "Information kiosk")) if has(it[0])]
    if not size.get("sheet"):     # a letter sheet: no room, and they're clear without
        mp = [it for it in (("summit", None, "Hilltop, its height"), ("water", None, "Pond or stream"),
                            ("wetland", None, "Swamp or marsh"), ("wall", None, "Stone wall"),
                            ("contour", None, "Contours every %d ft" % CONTOUR_FT), ("open", None, "Conservation land"),
                            ("property", None, "Property line"), ("town", None, "Town line")) if has(it[0])]
        items += [("head", "Map")] + mp if mp else []
    width = tab + pad * 2 + sym + fs * 0.6 + max(fonts.width(it[-1], "reg", fs) for it in items if it[0] != "head")
    height = pad * 2 + sum(row * (1.25 if it[0] == "head" else 1) for it in items)
    rect = pymupdf.Rect(x0, y0, x0 + width, y0 + height)
    if page is None:
        return rect
    sh = page.new_shape()
    sh.draw_rect(rect)
    sh.finish(color=(0.5, 0.5, 0.5), fill=(1, 1, 1), width=0.8 * kl)
    sh.draw_rect(pymupdf.Rect(x0, y0, x0 + tab, rect.y1))
    sh.finish(color=None, fill=BAND_DARK, width=0)
    sh.commit()
    # "LEGEND" up the tab, as on the Wenakeening map
    word = "LEGEND"
    lw = fonts.width(word, "bold", fs * 1.1, fs * 0.5)
    lab.text(x0 + tab * 0.66, (y0 + rect.y1) / 2 + lw / 2, word, "bold", fs * 1.1, (1, 1, 1), angle=-90,
             halo=False, spacing=fs * 0.5)
    y = y0 + pad
    sx = x0 + tab + pad
    tx = sx + sym + fs * 0.6
    for it in items:
        if it[0] == "head":
            lab.text(sx, y + row * 0.85, it[1].upper(), "bold", fs * 0.9, BAND_DARK, halo=False)
            y += row * 1.25
            continue
        kind, color, text = it
        my = y + row / 2
        sh = page.new_shape()
        a, b = (sx, my), (sx + sym, my)
        if kind == "trail":
            line(sh, [a, b], STYLE["trail_dot"] * kl * 1.2, (0, 0, 0), dashes="[0 %g] 0" % (STYLE["trail_gap"] * kl * 1.2))
        elif kind.startswith("blaze"):
            if color == (1, 1, 1):
                line(sh, [a, b], STYLE["blaze_band"] * kl * 1.2 + WHITE_EDGE_W * kl, WHITE_EDGE, cap=0)
            blaze_band(sh, [a, b], STYLE["blaze_band"] * kl * 1.2, color, kind[6:] or None, kl)
            line(sh, [a, b], STYLE["trail_dot"] * kl * 1.2, (0, 0, 0), dashes="[0 %g] 0" % (STYLE["trail_gap"] * kl * 1.2))
        elif kind in ("cut", "conn"):
            wb = STYLE["blaze_band"] * kl * 1.2 * (0.7 if kind == "cut" else 1)
            if kind == "cut":
                line(sh, [a, b], wb + WHITE_EDGE_W * kl, WHITE_EDGE, cap=0)
                line(sh, [a, b], wb, (1, 1, 1), cap=0)
            else:
                line(sh, [a, b], wb, (0.84, 0.16, 0.16), cap=0)
                line(sh, [a, b], wb, (0.12, 0.44, 0.85), dashes="[%g %g] 0" % (7 * kl, 7 * kl), cap=0)
            line(sh, [a, b], STYLE["trail_dot"] * kl * 1.2, (0, 0, 0), dashes="[0 %g] 0" % (STYLE["trail_gap"] * kl * 1.2))
        elif kind == "spur":
            wb = STYLE["blaze_band"] * kl * 1.2
            line(sh, [a, b], wb * 1.15, (0.84, 0.16, 0.16), dashes="[0 %g] 0" % (wb * 1.7), cap=1)
            line(sh, [a, b], STYLE["trail_dot"] * kl * 1.2, (0, 0, 0), dashes="[0 %g] 0" % (STYLE["trail_gap"] * kl * 1.2))
        elif kind in ("post", "postentry"):
            sz = STYLE["sign_text"] * kt * 1.2
            lbl = "C7" if kind == "post" else "A1"
            w = fonts.width(lbl, "bold", sz) + sz * 0.8
            r = pymupdf.Rect(sx + sym / 2 - w / 2, my - sz * 0.675, sx + sym / 2 + w / 2, my + sz * 0.675)
            if kind == "postentry":
                sh.draw_rect(r + (-1.1 * kt, -1.1 * kt, 1.1 * kt, 1.1 * kt), radius=0.3)
                sh.finish(color=None, fill=(0.1, 0.1, 0.1), width=0)
            sh.draw_rect(r, radius=0.3)
            sh.finish(color=(1, 1, 1), fill=POST, width=0.5 * kt)
            sh.commit()
            lab.text(r.x0 + sz * 0.4, my + sz * 0.34, lbl, "bold", sz, (1, 1, 1), halo=False)
            sh = page.new_shape()
        elif kind == "rail":
            line(sh, [a, b], STYLE["rail_trail"] * kl * 1.2, (0, 0, 0), dashes="[%g %g] 0" % (11 * kl, 5 * kl), cap=0)
        elif kind == "road":
            line(sh, [a, b], ROAD_W(kl), ROAD_EDGE)
            line(sh, [a, b], ROAD_W(kl) - kl, ROAD)
            line(sh, [a, b], STYLE["road_link"] * kl * 1.2, (0.45, 0.45, 0.45), dashes="[%g %g] 0" % (4 * kl, 3 * kl), cap=0)
        elif kind == "closed":
            line(sh, [a, b], STYLE["trail_dot"] * kl * 1.2, (0.85, 0.45, 0.5), dashes="[0.01 %g] 0" % (STYLE["trail_gap"] * kl * 1.9))
        elif kind == "bridge":
            m = (sx + sym * 0.25, my), (sx + sym * 0.75, my)
            line(sh, [a, b], STYLE["trail_dot"] * kl * 1.2, (0, 0, 0), dashes="[0 %g] 0" % (STYLE["trail_gap"] * kl * 1.2))
            line(sh, list(m), STYLE["bridge"] * kl * 1.2 + 1.6 * kl, BRIDGE_RAIL, cap=0)
            line(sh, list(m), STYLE["bridge"] * kl * 1.2, BRIDGE_WOOD, cap=0)
            line(sh, list(m), STYLE["bridge"] * kl * 1.2, (1, 1, 1), dashes="[%g %g] 0" % (0.5 * kl, 1.3 * kl), cap=0, opacity=0.55)
        elif kind in ("sign", "entry"):
            sz = STYLE["sign_text"] * kt * 1.2
            lbl = text.split()[0] + "1" if kind == "sign" else "A1"
            w = fonts.width(lbl, "bold", sz) + sz * 0.8
            r = pymupdf.Rect(sx + sym / 2 - w / 2, my - sz * 0.675, sx + sym / 2 + w / 2, my + sz * 0.675)
            if kind == "entry":
                sh.draw_rect(r + (-1.1 * kt, -1.1 * kt, 1.1 * kt, 1.1 * kt), radius=0.3)
                sh.finish(color=None, fill=(0.1, 0.1, 0.1), width=0)
            sh.draw_rect(r, radius=0.3)
            sh.finish(color=(1, 1, 1), fill=color or rgb(region["zones"]["A"]["color"]), width=0.5 * kt)
            sh.commit()
            lab.text(r.x0 + sz * 0.4, my + sz * 0.34, lbl, "bold", sz, (1, 1, 1), halo=False)
            sh = page.new_shape()
        elif kind == "posted":
            sh.commit()
            posted_sample(page, lab, fonts, sx + sym / 2, my, STYLE["sign_text"] * kt * 1.2, region, kt)
            sh = page.new_shape()
        elif kind == "parking":
            ps = STYLE["parking"] * kt * 1.1
            r = pymupdf.Rect(sx + sym / 2 - ps / 2, my - ps / 2, sx + sym / 2 + ps / 2, my + ps / 2)
            sh.draw_rect(r, radius=0.12)
            sh.finish(color=None, fill=PARKING, width=0)
            sh.commit()
            w = fonts.width("P", "bold", ps * 0.82)
            lab.text(r.x0 + ps / 2 - w / 2, my + ps * 0.29, "P", "bold", ps * 0.82, (1, 1, 1), halo=False)
            sh = page.new_shape()
        elif kind == "kiosk":
            ps = STYLE["parking"] * kt * 1.1
            sh.draw_circle((sx + sym / 2, my), ps / 2)
            sh.finish(color=None, fill=PARKING, width=0)
            sh.commit()
            w = fonts.width("i", "bold", ps * 0.82)
            lab.text(sx + sym / 2 - w / 2, my + ps * 0.29, "i", "bold", ps * 0.82, (1, 1, 1), halo=False)
            sh = page.new_shape()
        elif kind == "property":
            line(sh, [a, b], 0.6 * kl * 1.2, PROPERTY, dashes="[%g %g %g %g] 0" % (6 * kl, 1.6 * kl, 1.2 * kl, 1.6 * kl), cap=0)
        elif kind == "summit":
            q = 3.2 * kt * 1.2
            cx = sx + sym / 2
            sh.draw_polyline([(cx, my - q), (cx + q * 0.9, my + q * 0.6), (cx - q * 0.9, my + q * 0.6)])
            sh.finish(color=None, fill=(0.35, 0.28, 0.18), closePath=True, width=0)
        elif kind == "water":
            sh.draw_rect(pymupdf.Rect(sx, my - fs * 0.45, sx + sym * 0.55, my + fs * 0.45), radius=0.3)
            sh.finish(color=None, fill=WATER, width=0)
            line(sh, [(sx + sym * 0.6, my + fs * 0.3), (sx + sym * 0.8, my - fs * 0.1), (sx + sym, my + fs * 0.2)],
                 STYLE["stream"] * kl * 1.3, WATER_LINE)
        elif kind == "wetland":
            sh.draw_rect(pymupdf.Rect(sx, my - fs * 0.5, sx + sym, my + fs * 0.5))
            sh.finish(color=None, fill=WETLAND, width=0)
            for x in (sx + sym * 0.25, sx + sym * 0.7):
                w = 2.2 * kl
                sh.draw_line((x - w, my + 2), (x + w, my + 2))
                sh.draw_line((x - w * 0.5, my + 2 - 1.6 * kl), (x - w * 0.5, my + 2))
                sh.draw_line((x + w * 0.5, my + 2 - 1.6 * kl), (x + w * 0.5, my + 2))
            sh.finish(width=0.45 * kl, color=WETLAND_MARK, closePath=False)
        elif kind == "wall":
            for x, yy in resample([a, b], STYLE["wall_step"] * kl * 1.2):
                sh.draw_circle((x, yy), STYLE["wall_r"] * kl * 1.2)
            sh.finish(width=0, color=None, fill=WALL, closePath=False)
        elif kind == "contour":
            line(sh, [(sx, my - fs * 0.25), (sx + sym, my - fs * 0.35)], STYLE["contour"] * kl * 1.3, CONTOUR)
            line(sh, [(sx, my + fs * 0.25), (sx + sym, my + fs * 0.15)], STYLE["contour_index"] * kl * 1.3, CONTOUR_INDEX)
        elif kind == "open":
            sh.draw_rect(pymupdf.Rect(sx, my - fs * 0.5, sx + sym, my + fs * 0.5))
            sh.finish(color=(0.8, 0.85, 0.78), fill=OPEN_SPACE, width=0.4 * kl)
        elif kind == "town":
            line(sh, [a, b], STYLE["town_line"] * kl, (0.1, 0.1, 0.1), dashes="[%g %g] 0" % (16 * kl, 7 * kl), cap=0)
        sh.commit()
        lab.text(tx, my + fs * 0.33, text, "reg", fs, INK, halo=False)
        y += row
    return rect


def ROAD_W(kl):
    return STYLE["road"]["minor"] * kl


def posted_sample(page, lab, fonts, cx, my, sz, region, kt):
    """A zone A sign with its temporary sign's tag, as the map draws them, centered on
    (cx, my) at text size sz; returns the rects of the pill and the tag"""
    lbl, tg = "A9", "A3"
    w = fonts.width(lbl, "bold", sz) + sz * 0.8
    tw = fonts.width(tg, "bold", sz * 0.92) + sz * 0.46
    gap = sz * 0.12
    x0 = cx - (w + tw + gap) / 2
    r = pymupdf.Rect(x0, my - sz * 0.675, x0 + w, my + sz * 0.675)
    t = pymupdf.Rect(r.x1 + gap, my - sz * 0.575, r.x1 + gap + tw, my + sz * 0.575)
    sh = page.new_shape()
    sh.draw_rect(r, radius=0.3)
    sh.finish(color=(1, 1, 1), fill=rgb(region["zones"]["A"]["color"]), width=0.5 * kt)
    sh.draw_rect(t, radius=0.15)
    sh.finish(color=(0.33, 0.33, 0.33), fill=(1, 1, 1), width=0.6 * kt)
    sh.commit()
    lab.text(r.x0 + sz * 0.4, my + sz * 0.34, lbl, "bold", sz, (1, 1, 1), halo=False)
    lab.text(t.x0 + sz * 0.23, my + sz * 0.31, tg, "bold", sz * 0.92, (0.2, 0.2, 0.2), halo=False)
    return r, t


# ---------------------------------------------------------------------------
# The kiosk flyers, short, in one panel styled as the legend: the phone map (with its
# QR code) and the signs (the temporary ones too). With page None, it only measures.
# ---------------------------------------------------------------------------

INFO_W = 8.4   # inches on the poster (scaled by the size's text factor)


def wrap(fonts, text, role, size, width):
    lines, cur = [], ""
    for word in text.split():
        t = (cur + " " + word).strip()
        if cur and fonts.width(t, role, size) > width:
            lines.append(cur)
            cur = word
        else:
            cur = t
    return lines + ([cur] if cur else [])


def qr_modules(url):
    """The QR code's dark modules, a list of rows of 0/1 (no border); None without segno"""
    try:
        import segno
    except ImportError:
        return None
    return [list(row) for row in segno.make(url, error="m").matrix]


def draw_qr(page, q, x0, y0, side):
    n = len(q)
    cell = side / n
    sh = page.new_shape()
    for i, row in enumerate(q):
        j = 0
        while j < n:
            if row[j]:
                k = j
                while k < n and row[k]:
                    k += 1
                sh.draw_rect(pymupdf.Rect(x0 + j * cell, y0 + i * cell, x0 + k * cell, y0 + (i + 1) * cell))
                j = k
            else:
                j += 1
    sh.finish(color=None, fill=(0, 0, 0), width=0)
    sh.commit()


def info_panel(page, lab, fonts, x0, y0, data, region, size):
    """More information, as the legend's box: the map on your phone (QR code, what it
    does, the address) and the signs (the plan; zone A's temporary ones, with an
    example). Returns its rect."""
    kt, kl = size["text"], size["line"]
    fs = 15 * kt
    lh = fs * 1.25
    pad = fs * 0.9
    tab = fs * 2.0
    w = INFO_W * 72 * kt
    sx = x0 + tab + pad
    cw = x0 + w - pad - sx
    draw = page is not None
    if draw:
        # The box first: its height is measured
        rect = info_panel(None, lab, fonts, x0, y0, data, region, size)
        word = "MORE INFORMATION"
        ww = fonts.width(word, "bold", fs * 1.1, fs * 0.5)
        sh = page.new_shape()
        sh.draw_rect(rect)
        sh.finish(color=(0.5, 0.5, 0.5), fill=(1, 1, 1), width=0.8 * kl)
        sh.draw_rect(pymupdf.Rect(x0, y0, x0 + tab, rect.y1))
        sh.finish(color=None, fill=BAND_DARK, width=0)
        sh.commit()
        lab.text(x0 + tab * 0.66, (y0 + rect.y1) / 2 + ww / 2, word, "bold", fs * 1.1, (1, 1, 1), angle=-90,
                 halo=False, spacing=fs * 0.5)

    def head(y, text):
        if draw:
            lab.text(sx, y + lh * 0.85, text.upper(), "bold", fs * 0.9, BAND_DARK, halo=False)
        return y + lh * 1.25

    def para(y, text, x, width, role="reg", color=INK):
        for ln in wrap(fonts, text, role, fs, width):
            y += lh
            if draw:
                lab.text(x, y, ln, role, fs, color, halo=False)
        return y

    def bullet(y, text, x, width):
        if draw:
            sh = page.new_shape()
            sh.draw_circle((x + fs * 0.3, y + lh - fs * 0.3), fs * 0.17)
            sh.finish(color=None, fill=BAND_DARK, width=0)
            sh.commit()
        return para(y, text, x + fs * 1.0, width - fs * 1.0) + fs * 0.2

    # The map on your phone: the code, and beside it what the map does
    y = head(y0 + pad, "The map on your phone")
    q = qr_modules("https://%s/map.html" % SITE)
    qm = fs * 0.6                         # with the box's white, about 4 modules quiet
    qs = 1.9 * 72 * kt if q else 0
    tx = sx + (qs + qm + pad if q else 0)
    tw = sx + cw - tx
    if q and draw:
        draw_qr(page, q, sx + qm, y + qm, qs)
    ty = y
    for it in ("Where you are, on every trail", "Directions to anywhere, or a loop as long as you like",
               "Report a tree down or a sign missing", "Free, with nothing to install"):
        ty = bullet(ty, it, tx, tw)
    ty = para(ty + fs * 0.3, "Point your phone’s camera at the code, or go to" if q else "On your phone, go to",
              tx, tw, "ital")
    ty = para(ty, SITE, tx, tw + fs * 4, "bold", BAND_DARK)
    y = max(ty, y + qs + qm * 2) + fs * 0.6

    # The signs: the plan, and the temporary ones up now
    y = head(y, "The signs")
    y = para(y, "The Holliston Town Forest Committee, with the towns of Hopkinton and Milford and the "
                "forest’s landowners, is weighing two options for the forest’s signs. This map shows "
                "one, numbered signs at the trail intersections; the other, reblazing the forest as "
                "loops, is on the website.", sx, cw)
    if data["posted"]:
        y = para(y + fs * 0.4, "In the Adams Town Forest, temporary signs are up now, a test run. They use an "
                               "earlier numbering, so most don’t match this map. On it, a white tag beside a "
                               "sign says what the sign there reads:", sx, cw)
        sz = fs * 1.45
        cap = fs * 0.85
        my = y + sz * 1.0
        cy = my + sz * 0.8 + cap
        if draw:
            r, t = posted_sample(page, lab, fonts, sx + cw / 2, my, sz, region, kt)
            left, right = "This map’s number", "The sign there now"
            lab.text((r.x0 + r.x1) / 2 - fonts.width(left, "ital", cap) - sz * 0.3, cy, left, "ital", cap, INK, halo=False)
            lab.text((t.x0 + t.x1) / 2 + sz * 0.3, cy, right, "ital", cap, INK, halo=False)
            sh = page.new_shape()
            for a, b in (((r.x0 + r.x1) / 2, (r.x0 + r.x1) / 2 - sz * 0.25),
                         ((t.x0 + t.x1) / 2, (t.x0 + t.x1) / 2 + sz * 0.25)):
                sh.draw_polyline([(a, r.y1 + sz * 0.12), (a, cy - cap * 0.35), (b, cy - cap * 0.35)])
            sh.finish(color=(0.45, 0.45, 0.45), width=0.6 * kl, closePath=False)
            sh.commit()
        y = para(cy + cap * 0.3, "If this numbering is chosen, the permanent signs will match the map.", sx, cw)

    ww = fonts.width("MORE INFORMATION", "bold", fs * 1.1, fs * 0.5)
    return pymupdf.Rect(x0, y0, x0 + w, max(y + pad, y0 + ww + pad * 4))


def hard_mask(taken, keep_out):
    """What a panel mustn't cover: trails and signs (taken.keep), and the rects in keep_out"""
    res = taken.res
    hard = taken.keep.copy()
    for r in keep_out:
        hard[max(0, int(r[1] / res)):int(r[3] / res) + 1, max(0, int(r[0] / res)):int(r[2] / res) + 1] = True
    return hard


def top_right_spot(taken, w, h, cw, ch, keep_out=()):
    """The highest place at the map's top right where a box cw x ch covers no trail, sign
    or rect in keep_out, in the top half; (x, y) or None"""
    res = taken.res
    hard = hard_mask(taken, keep_out)
    x = w - cw
    cols = hard[:, int(x / res):int(w / res) + 1].any(axis=1)
    ny = int(ch / res) + 1
    for i in range(0, int(h / 2 / res) - ny):
        if not cols[i:i + ny].any():
            return x, i * res
    return None


def clearest_spot(taken, w, h, cw, ch, keep_out=()):
    """Where on the map (w x h) a box cw x ch covers no trail or sign (taken.keep), none
    of the rects in keep_out, and the least of the rest drawn (labels): (share of it
    covered, x, y), nearer the frame's edge on a tie; None if there's no such place"""
    res = taken.res
    hard = hard_mask(taken, keep_out)
    ny, nx = int(ch / res) + 1, int(cw / res) + 1
    H, W = min(int(h / res), hard.shape[0]), min(int(w / res), hard.shape[1])
    if ny >= H or nx >= W:
        return None
    step = max(1, int(round(4 / res)))
    Y, X = np.meshgrid(np.arange(0, H - ny, step), np.arange(0, W - nx, step), indexing="ij")

    def box_sums(m):
        S = np.pad(m.astype(np.int64).cumsum(0).cumsum(1), ((1, 0), (1, 0)))
        return S[Y + ny, X + nx] - S[Y, X + nx] - S[Y + ny, X] + S[Y, X]

    share = box_sums(taken.a) / (nx * ny)
    edge = np.minimum(np.minimum(X, W - nx - X), np.minimum(Y, H - ny - Y)) / max(W, H)
    score = np.where(box_sums(hard) > 0, np.inf, share + 0.01 * edge)
    i = np.unravel_index(np.argmin(score), score.shape)
    if not np.isfinite(score[i]):
        return None
    return float(share[i]), float(X[i] * res), float(Y[i] * res)


def scale_bar(page, lab, fonts, x, y, view, size):
    """Meters above, feet below, as on the Wenakeening map; (x, y) its left end"""
    kt, kl = size["text"], size["line"]
    fs = 11 * kt
    target = 0.22 * view.w / view.s          # about a fifth of the map's width, in meters
    nice_m = max(v for v in (100, 200, 250, 500, 1000) if v <= max(target, 100))
    nice_ft = max(v for v in (250, 500, 1000, 2000, 2500, 5000) if v * 0.3048 <= nice_m * 1.15)
    bar = 5 * kl
    sh = page.new_shape()
    for units, total, per, yy, below in (("m", nice_m, 1, y, False), ("ft", nice_ft, 0.3048, y + bar, True)):
        n = 4 if total % 4 == 0 else 5
        seg = total / n
        for i in range(n):
            x0 = x + i * seg * per * view.s
            sh.draw_rect(pymupdf.Rect(x0, yy, x0 + seg * per * view.s, yy + bar))
            sh.finish(color=(0, 0, 0), fill=(0, 0, 0) if i % 2 == 0 else (1, 1, 1), width=0.6 * kl)
        for i in range(n + 1):
            v = int(round(i * seg))
            t = str(v)
            w = fonts.width(t, "reg", fs)
            tx = x + i * seg * per * view.s - w / 2
            lab.text(tx, yy + bar + fs * 1.05 if below else yy - fs * 0.35, t, "reg", fs, INK, halo=False)
        end = x + total * per * view.s
        last = fonts.width(str(int(round(total))), "reg", fs) / 2   # in line with the numbers, past the last
        lab.text(end + last + fs * 0.5, yy + bar + fs * 1.05 if below else yy - fs * 0.35,
                 "Meters" if units == "m" else "Feet", "reg", fs, INK, halo=False)
    sh.commit()
    return x + max(nice_m, nice_ft * 0.3048) * view.s + fs * 5


def north_arrow(page, cx, cy, r, size):
    sh = page.new_shape()
    sh.draw_circle((cx, cy), r)
    sh.finish(color=None, fill=(0.1, 0.1, 0.1), width=0)
    sh.draw_polyline([(cx, cy - r * 0.72), (cx + r * 0.42, cy + r * 0.5), (cx, cy + r * 0.25), (cx - r * 0.42, cy + r * 0.5)])
    sh.finish(color=None, fill=(1, 1, 1), closePath=True, width=0)
    sh.commit()


# ---------------------------------------------------------------------------
# A sheet of part of the forest (letter, the Blazed Loops Plan)
# ---------------------------------------------------------------------------

def route_area(r):
    return r["key"].split("-")[-1].split(":")[0] if r["kind"] == "spur" else r.get("area")


def sheet_routes(plan, areas):
    """A sheet's own routes (its areas' loops, the Main Trail, cross trails, spurs, and the
    connectors between them), and the connectors leaving for another sheet's: (route, the
    other end's name)"""
    routes = plan["forest"]["routes"]
    area_of = {r["name"]: r["area"] for r in routes if r["kind"] in ("loop", "trail")}
    own, leaving = [], []
    for r in routes:
        if r["kind"] == "connector":
            ins = [area_of.get(e["name"]) in areas for e in r["ends"]]
            if all(ins):
                own.append(r)
            elif any(ins):
                leaving.append((r, r["ends"][ins.index(False)]["name"]))
        elif route_area(r) in areas:
            own.append(r)
    return own, leaving


def sheet_box(own, pad=SHEET_PAD_M):
    lats = [q[0] for r in own for ln in r["lines"] for q in ln]
    lons = [q[1] for r in own for ln in r["lines"] for q in ln]
    pad_lon, pad_lat = pad / 82000, pad / 111000
    return min(lons) - pad_lon, min(lats) - pad_lat, max(lons) + pad_lon, max(lats) + pad_lat


def hull(pts):
    """The convex hull, counterclockwise (Andrew's monotone chain)"""
    pts = sorted(set(pts))
    if len(pts) < 3:
        return pts
    cross = lambda o, a, b: (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lo, hi = [], []
    for q in pts:
        while len(lo) > 1 and cross(lo[-2], lo[-1], q) <= 0:
            lo.pop()
        lo.append(q)
    for q in reversed(pts):
        while len(hi) > 1 and cross(hi[-2], hi[-1], q) <= 0:
            hi.pop()
        hi.append(q)
    return lo[:-1] + hi[:-1]


def sheet_ring(view, own, buf):
    """The sheet's own part of the page: round its own trails (not the connectors), buf
    past them"""
    pts = [view.pt(q[1], q[0]) for r in own if r["kind"] != "connector" for ln in r["lines"] for q in ln]
    h = hull(pts)
    return hull([(x + buf * math.cos(a), y + buf * math.sin(a)) for x, y in h
                 for a in np.linspace(0, 2 * math.pi, 16, endpoint=False)])


def fade_outside(page, ring):
    sh = page.new_shape()
    sh.draw_rect(page.rect)
    sh.draw_polyline(ring + [ring[0]])
    sh.finish(color=None, fill=(1, 1, 1), fill_opacity=SHEET_FADE, even_odd=True, closePath=True, width=0)
    sh.commit()


def inside(ring, x, y):
    """Whether (x, y), arrays, are inside ring (even-odd)"""
    x, y = np.asarray(x, float), np.asarray(y, float)
    out = np.zeros(np.broadcast(x, y).shape, bool)
    for (x1, y1), (x2, y2) in zip(ring, ring[1:] + ring[:1]):
        if y1 == y2:
            continue
        hit = ((y1 > y) != (y2 > y)) & (x < x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        out ^= hit
    return out


def clear_outside(taken, ring):
    """The faded part counts as empty, so the legend and the rest go there first"""
    H, W = taken.a.shape
    Y, X = np.mgrid[0:H, 0:W]
    out = ~inside(ring, (X + 0.5) * taken.res, (Y + 0.5) * taken.res)
    taken.a[out] = False
    if taken.keep is not None:
        taken.keep[out] = False


def leaving_labels(page, fonts, taken, view, leaving, ring, size):
    """Where a connector leaves the sheet's part for another's: "to" the loop it goes to,
    in italic, just past the edge of the fade"""
    kt = size["text"]
    fs = 13 * kt
    lab = Labeler(page, fonts, taken, "m")
    done, rects = [], []
    for r, to in leaving:
        for ln in r["lines"]:
            p = view.pts([(q[1], q[0]) for q in ln])
            ins = inside(ring, [q[0] for q in p], [q[1] for q in p])
            for i in range(1, len(p)):
                if ins[i - 1] == ins[i]:
                    continue
                o, q = (p[i], p[i - 1]) if ins[i - 1] else (p[i - 1], p[i])   # o outside, q in
                if not (0 <= o[0] <= view.w and 0 <= o[1] <= view.h):
                    continue
                if any(n == to and math.hypot(o[0] - a, o[1] - b) < fs * 8 for n, a, b in done):
                    continue
                done.append((to, o[0], o[1]))
                text = "to the %s" % (to[4:] if to.startswith("The ") else to)
                w = fonts.width(text, "ital", fs)
                dx, dy = o[0] - q[0], o[1] - q[1]
                x = o[0] + fs * 0.6 if dx >= 0 else o[0] - w - fs * 0.6
                y = o[1] + (fs * 1.2 if dy > 0 else -fs * 0.5)
                x = min(max(x, 2), view.w - w - 2)
                lab.text(x, y, text, "ital", fs, INK)
                rects.append((x - 2, y - fs, x + w + 2, y + fs * 0.4))
    lab.flush()
    return rects


def locator(page, lab, fonts, x0, y0, w, plan, view, own, sheet, size):
    """The whole forest, small, in a box: its loops and the Main Trail grey, this sheet's
    in their colors, the sheet's map outlined; returns its height (with page None, only
    that)"""
    kt, kl = size["text"], size["line"]
    fs = 11 * kt
    pad = fs * 0.8
    routes = [r for r in plan["forest"]["routes"] if r["kind"] in ("loop", "trail")]
    lats = [q[0] for r in routes for ln in r["lines"] for q in ln]
    lons = [q[1] for r in routes for ln in r["lines"] for q in ln]
    box = (min(lons), min(lats), max(lons), max(lats))
    small = View(box, w - 2 * pad, 10 ** 6)
    bh = (box[3] - box[1]) * small.ky * small.s
    small = View(box, w - 2 * pad, bh)
    h = bh + 2 * pad + fs * 1.6
    if page is None:
        return h
    sh = page.new_shape()
    sh.draw_rect(pymupdf.Rect(x0, y0, x0 + w, y0 + h))
    sh.finish(color=(0.5, 0.5, 0.5), fill=(1, 1, 1), width=0.8 * kl)
    sh.commit()
    ox, oy = x0 + pad, y0 + pad + fs * 1.6
    mine = {r["key"] for r in own}
    for grey in (True, False):
        sh = page.new_shape()
        for r in routes:
            if (r["key"] in mine) == grey:
                continue
            for ln in r["lines"]:
                pts = [(ox + a, oy + b) for a, b in small.pts([(q[1], q[0]) for q in ln])]
                sh.draw_polyline(pts)
                sh.finish(color=(0.7, 0.7, 0.7) if grey else rgb(r["color"]), width=(0.9 if grey else 1.5) * kl / 0.42,
                          closePath=False, lineCap=1, lineJoin=1)
        sh.commit()
    west, south, east, north = view.box()
    a, b = small.pt(west, north)
    c, d = small.pt(east, south)
    sh = page.new_shape()
    sh.draw_rect(pymupdf.Rect(max(ox + a, x0 + 1), max(oy + b, oy - pad * 0.5), min(ox + c, x0 + w - 1), min(oy + d, y0 + h - 1)))
    sh.finish(color=INK, width=1.0 * kl / 0.42)
    sh.commit()
    lab.text(x0 + pad, y0 + pad + fs * 0.8, "THIS SHEET, IN THE FOREST", "bold", fs * 0.9, BAND_DARK, halo=False)
    return h


def sheet_page(size):
    """A sheet's letter page (or an area's), upright or sideways: whichever shows its part bigger"""
    with open(os.path.join(PROJ, size["plan"]), encoding="utf-8") as fh:
        plan = json.load(fh)
    if size.get("view"):
        west, south, east, north = sheet_box(plan[size["view"]]["routes"], AREA_PAD_M)
    else:
        west, south, east, north = sheet_box(sheet_routes(plan, size["sheet"]["areas"])[0])
    bw, bh = (east - west) * 82000, (north - south) * 111000
    fit = lambda w, h: min((w - 0.5) / bw, (h - 1.6) / bh)
    return (8.5, 11) if fit(8.5, 11) >= fit(11, 8.5) else (11, 8.5)


def build_one(ints, trails, region, out_dir, size, fonts):
    PW, PH = size["page"][0] * 72, size["page"][1] * 72
    kt, kl = size["text"], size["line"]
    m = 0.5 * 72 * (0.6 if kt < 1 else 1)
    band_h = 1.55 * 72 * kt
    foot_h = 0.6 * 72 * kt * (1.4 if size.get("sheet") else 1)
    frame = pymupdf.Rect(m, m + band_h + 0.12 * 72 * kt, PW - m, PH - m - foot_h)
    plan = None
    if size.get("plan"):
        with open(os.path.join(PROJ, size["plan"]), encoding="utf-8") as fh:
            plan = json.load(fh)
    sheet = size.get("sheet")
    own, leaving = sheet_routes(plan, sheet["areas"]) if sheet else (None, None)
    if size.get("view"):              # another of the plan's areas: its trails and posts, as the forest's
        v = plan[size["view"]]
        plan = {"forest": {"routes": v["routes"], "posts": [p for p in v["posts"] if not p.get("new_post")]}}
    box = (sheet_box(own) if sheet else sheet_box(plan["forest"]["routes"], AREA_PAD_M) if size.get("view")
           else forest_box(ints))
    view = View(box, frame.width, frame.height, size.get("south_edge", False))
    data = map_data(ints, trails, region, view, plan)
    if sheet:
        data["plan_routes"] = [r for r in own if r["kind"] in ("loop", "trail")] + \
            [r for r in plan["forest"]["routes"] if r["kind"] not in ("loop", "trail")]

    # The map on a page of its own, the frame's size, placed into the frame (cut off there)
    mdoc = pymupdf.open()
    mpage = mdoc.new_page(width=frame.width, height=frame.height)
    taken = draw_map(mpage, view, data, size, fonts)
    if sheet:
        ring = sheet_ring(view, own, SHEET_BUF)
        fade_outside(mpage, ring)
        clear_outside(taken, ring)
        leaving_rects = leaving_labels(mpage, fonts, taken, view, leaving, ring, size)
        # in the legend: the sheet's own loops, and any other drawn in its own part (sharing a stretch)
        near = {r["key"] for r in plan["forest"]["routes"] if r["kind"] in ("loop", "trail") and any(
            inside(ring, [x for x, _ in view.pts([(q[1], q[0]) for q in ln])], [y for _, y in view.pts([(q[1], q[0]) for q in ln])]).any()
            for ln in r["lines"])}
        mine = {r["key"] for r in own}
        data["plan_routes"] = [r for r in plan["forest"]["routes"] if r["kind"] in ("loop", "trail") and r["key"] in mine | near] + \
            [r for r in plan["forest"]["routes"] if r["kind"] not in ("loop", "trail")]
    doc = pymupdf.open()
    page = doc.new_page(width=PW, height=PH)
    page.show_pdf_page(frame, mdoc, 0)
    fonts.add_to(page, "p")
    lab = Labeler(page, fonts, None, "p")

    sh = page.new_shape()
    sh.draw_rect(frame)
    sh.finish(color=(0.55, 0.55, 0.55), width=0.8 * kl)
    sh.draw_rect(pymupdf.Rect(0, m, PW, m + band_h))
    sh.finish(color=None, fill=BAND, width=0)
    sh.commit()
    title = size.get("title", "Upper Charles Forest Trail Map")   # a size may name its own (another area's)
    ts = 64 * kt
    tw = small_caps_width(fonts, title, ts, ts * 0.06)
    tx = (PW - tw) / 2
    small_caps(lab, tx, m + band_h * 0.62, title, ts, BAND_DARK, ts * 0.06)
    import plans
    sub = ("The %s: %s" % (plans.LOOPS, plans.status("LOOPS")) if plan else
           "Holliston  \u00b7  Hopkinton  \u00b7  Milford")
    if sheet:
        sub = "The %s  \u00b7  %s" % (sheet["loops"], sub)
    if size.get("view"):
        sub = "Holliston  \u00b7  with the %s's signposts: %s" % (plans.LOOPS, plans.status("LOOPS"))
    sub = size.get("sub", sub)
    ss = 20 * kt
    sw = fonts.width(sub, "reg", ss, ss * 0.12)
    sx = (PW - sw) / 2
    for ch in sub:
        lab.text(sx, m + band_h * 0.88, ch, "reg", ss, BAND_DARK, halo=False)
        sx += fonts.width(ch, "reg", ss) + ss * 0.12

    # Legend and scale in the emptiest corners of the map
    lw = legend(None, lab, fonts, 0, 0, data, region, size)
    inset = 0.25 * 72 * kt
    sb_w, sb_h = 0.3 * view.w, 70 * kt
    placed = list(leaving_rects) if sheet else []

    def spot_for(cw, ch, what):
        """On a sheet: where a box covers none of its own trails and signs (the faded rest
        counts as free) nor what's placed already"""
        found = clearest_spot(taken, view.w, view.h, cw, ch, placed)
        if found is None:
            print("  no clear room on the %s for its %s" % (size["name"], what))
            _, x, y = emptiest_corner(taken, view.w, view.h, cw, ch)
            return x, y
        placed.append((found[1], found[2], found[1] + cw, found[2] + ch))
        return found[1], found[2]

    if sheet or size.get("clear_panels"):
        # the legend smaller till it fits clear of the sheet's own trails (or, clear_panels,
        # any trail or sign, and a gap from them, so it doesn't crowd them)
        gap = inset * (1.6 if size.get("clear_panels") else 0.5)
        for f in (1, 0.85, 0.72):
            lsize = dict(size, text=kt * f, line=kl * f)
            lw = legend(None, lab, fonts, 0, 0, data, region, lsize)
            if clearest_spot(taken, view.w, view.h, lw.width + 2 * gap, lw.height + 2 * gap, placed):
                break
        x, y = spot_for(lw.width + 2 * gap, lw.height + 2 * gap, "legend")
        lx, ly = frame.x0 + x + gap, frame.y0 + y + gap
        legend(page, lab, fonts, lx, ly, data, region, lsize)
        x, y = spot_for(sb_w, sb_h, "scale")
        sx0, sy0 = frame.x0 + x + 8 * kt, frame.y0 + y + 22 * kt
    else:
        corner, cx, cy = emptiest_corner(taken, view.w, view.h, lw.width + inset, lw.height + inset)
        lx = frame.x0 + (inset if corner[1] == "l" else cx)
        ly = frame.y0 + (inset if corner[0] == "t" else cy)
        legend(page, lab, fonts, lx, ly, data, region, size)
        corner2, cx2, cy2 = emptiest_corner(taken, view.w, view.h, sb_w, sb_h, avoid=(corner,))
        sx0 = frame.x0 + (inset if corner2[1] == "l" else cx2 + inset)
        sy0 = frame.y0 + (inset + 20 * kt if corner2[0] == "t" else cy2 + 18 * kt)
    sh = page.new_shape()
    sh.draw_rect(pymupdf.Rect(sx0 - 8 * kt, sy0 - 22 * kt, sx0 + sb_w - inset, sy0 + 40 * kt))
    sh.finish(color=None, fill=(1, 1, 1), fill_opacity=0.85, width=0)
    sh.commit()
    end = scale_bar(page, lab, fonts, sx0, sy0, view, size)
    north_arrow(page, min(end + 22 * kt, sx0 + sb_w - inset - 26 * kt), sy0 + 6 * kt, 17 * kt, size)
    if sheet:
        loc_w = 1.2 * 72
        loc_h = locator(None, lab, fonts, 0, 0, loc_w, plan, view, own, sheet, size)
        x, y = spot_for(loc_w + inset, loc_h + inset, "small map")
        locator(page, lab, fonts, frame.x0 + x + inset / 2, frame.y0 + y + inset / 2, loc_w, plan, view, own, sheet, size)

    # More information (the kiosk flyers, short): at the top right, or else where there's room
    info = False
    if size.get("flyers"):
        keep_out = [(lx - frame.x0, ly - frame.y0, lx - frame.x0 + lw.width, ly - frame.y0 + lw.height),
                    (sx0 - 8 * kt - frame.x0, sy0 - 22 * kt - frame.y0, sx0 + sb_w - inset - frame.x0,
                     sy0 + 40 * kt - frame.y0)]
        r = info_panel(None, lab, fonts, 0, 0, data, region, size)
        cw, ch = r.width + 2 * inset, r.height + 2 * inset
        spot = top_right_spot(taken, view.w, view.h, cw, ch, keep_out)
        if spot is None:
            found = clearest_spot(taken, view.w, view.h, cw, ch, keep_out)
            spot = found and found[1:]
        if spot:
            info_panel(page, lab, fonts, frame.x0 + spot[0] + inset, frame.y0 + spot[1] + inset, data, region, size)
            info = True
        else:
            print("  no room on the %s for More information" % size["name"])

    # Footer
    fs = 10.5 * kt
    today = datetime.date.today()
    import plans
    left = ("Trails, blazes and signs as of %s %d, %d. The sign numbers are the %s's, one of two "
            "options for the forest's signs." % (today.strftime("%B"), today.day, today.year, plans.ZONES))
    temp = ("In the Adams Town Forest, temporary signs from an earlier plan are up now: a white tag"
            " beside a sign says what its temporary sign reads." if data["posted"] and not info else "")
    right = "The live map, with directions from where you are: %s" % SITE
    if plan:
        left = ("The %s (%s %d), %s. On the ground today, the trails are blazed and signed as "
                "the trail map shows them." % (plans.LOOPS, today.strftime("%B"), today.year, plans.status("LOOPS")))
        right = "The %s, with each signpost's blades: %s/blaze_plan/" % (plans.LOOPS, SITE)
    if size.get("left_fmt"):
        left = size["left_fmt"] % (plans.LOOPS, today.year, plans.status("LOOPS"))
    left, right = size.get("left", left), size.get("right", right)
    drawn = data.get("drawn") or set()   # its sources, only those it draws
    credit = ("Scale 1:%s.  Base map \u00a9 OpenStreetMap contributors" % format(int(round(view.scale(), -2)), ",") +
              ("; contours from USGS 3DEP lidar" if "contour" in drawn else "") +
              ("; conservation land from MassGIS" if "open" in drawn else "") +
              ("; property lines from the assessors' parcels (MassGIS)" if "property" in drawn else "") + ".")
    fy = frame.y1 + foot_h * 0.5
    lab.text(frame.x0, fy, left, "reg", fs, INK, halo=False)
    if frame.x0 + fonts.width(left, "reg", fs) + fs * 3 > frame.x1 - fonts.width(right, "bold", fs):
        fy += fs * 1.25
    lab.text(frame.x1 - fonts.width(right, "bold", fs), fy, right, "bold", fs, INK, halo=False)
    if temp:
        fy += fs * 1.25
        lab.text(frame.x0, fy, temp, "reg", fs, INK, halo=False)
    lab.text(frame.x0, fy + fs * 1.25, credit, "reg", fs * 0.85, (0.4, 0.4, 0.4), halo=False)

    lab.flush()
    path = os.path.join(out_dir, size["file"])
    import plans
    doc.set_metadata({"title": size.get("title", "Upper Charles Forest Trail Map") + (": the %s" % plans.LOOPS if plan else "") +
                      (", the %s" % sheet["loops"] if sheet else ""),
                      "subject": "Holliston, Hopkinton and Milford, MA",
                      "creator": "pdf_map.py (Quinobequin)"})
    try:
        doc.save(path, garbage=4, deflate=True)
    except (RuntimeError, pymupdf.mupdf.FzErrorBase) as e:   # open in a PDF viewer, say: the build goes on
        print("  WARNING: %s not written (%s); close it and build again" % (size["file"], e))
        return None, view.scale()
    return path, view.scale()


def build(ints, trails, region, out_dir, sizes=None):
    fonts = Fonts()
    out = []
    for size in sizes or SIZES:
        if size.get("plan") and not os.path.exists(os.path.join(PROJ, size["plan"])):
            print("  WARNING: no %s, so no %s" % (size["plan"], size["file"]))
            continue
        if size.get("sheet") or size.get("view"):
            size = dict(size, page=sheet_page(size))
        path, scale = build_one(ints, trails, region, out_dir, size, fonts)
        if not path:
            continue
        out.append(path)
        print("PDF map: %s (%s x %s in, 1:%d)" % (os.path.basename(path), size["page"][0], size["page"][1], round(scale, -2)))
    return out
