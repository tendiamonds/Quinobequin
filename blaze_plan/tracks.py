"""Read a Strava export zip (untrusted data: parsed, never run) and keep the GPS tracks
that come near our trails. Usage: tracks.py EXPORT.zip TRAILS.geojson OUT.pkl

Each kept track: {"id", "type", "date", "name", "pts": float32 array [[lon, lat], ...]}.
"""
import csv
import gzip
import io
import pickle
import struct
import sys
import xml.etree.ElementTree as ET
import zipfile

import numpy as np


def fit_points(b):
    """The record messages' positions from a FIT file (a minimal reader: definitions,
    data and compressed-timestamp headers; developer fields skipped by size)"""
    if len(b) < 12 or b[8:12] != b".FIT":
        return []
    hsize = b[0]
    dsize = struct.unpack_from("<I", b, 4)[0]
    pos, end = hsize, min(len(b), hsize + dsize)
    defs = {}
    pts = []
    while pos < end:
        h = b[pos]
        pos += 1
        if h & 0x80:                       # compressed timestamp: a data message
            local = (h >> 5) & 0x3
            is_def = False
        else:
            local = h & 0x0F
            is_def = bool(h & 0x40)
            dev = bool(h & 0x20)
        if is_def:
            arch = b[pos + 1]
            fmt = ">" if arch == 1 else "<"
            gnum = struct.unpack_from(fmt + "H", b, pos + 2)[0]
            n = b[pos + 4]
            pos += 5
            fields = []
            for _ in range(n):
                fields.append((b[pos], b[pos + 1]))
                pos += 3
            devsize = 0
            if dev:
                nd = b[pos]
                pos += 1
                for _ in range(nd):
                    devsize += b[pos + 1]
                    pos += 3
            defs[local] = (gnum, fmt, fields, devsize)
        else:
            if local not in defs:
                break
            gnum, fmt, fields, devsize = defs[local]
            lat = lon = None
            p = pos
            for fnum, size in fields:
                if gnum == 20 and fnum in (0, 1) and size == 4:
                    v = struct.unpack_from(fmt + "i", b, p)[0]
                    if v != 0x7FFFFFFF:
                        if fnum == 0:
                            lat = v * 180.0 / 2 ** 31
                        else:
                            lon = v * 180.0 / 2 ** 31
                p += size
            pos = p + devsize
            if lat is not None and lon is not None:
                pts.append((lon, lat))
    return pts


def xml_points(b):
    pts = []
    try:
        for _, el in ET.iterparse(io.BytesIO(b.lstrip()), events=("end",)):
            tag = el.tag.split("}")[-1]
            if tag == "trkpt":
                pts.append((float(el.get("lon")), float(el.get("lat"))))
            elif tag == "Position":
                la = lo = None
                for c in el:
                    t = c.tag.split("}")[-1]
                    if t == "LatitudeDegrees" and c.text:
                        la = float(c.text)
                    elif t == "LongitudeDegrees" and c.text:
                        lo = float(c.text)
                if la is not None and lo is not None:
                    pts.append((lo, la))
            if tag in ("trkpt", "Trackpoint"):
                el.clear()
    except ET.ParseError:
        pass
    return pts


def main(zpath, trails_path, out):
    import json
    tr = json.load(open(trails_path, encoding="utf-8"))["features"]
    xs, ys = [], []
    for f in tr:
        g = f["geometry"]
        cs = g["coordinates"] if g["type"] == "LineString" else [c for part in g["coordinates"] for c in part]
        xs += [c[0] for c in cs]
        ys += [c[1] for c in cs]
    pad = 0.003
    box = (min(xs) - pad, min(ys) - pad, max(xs) + pad, max(ys) + pad)
    z = zipfile.ZipFile(zpath)
    meta = {}
    with z.open("activities.csv") as f:
        rd = csv.reader(io.TextIOWrapper(f, encoding="utf-8"))
        head = next(rd)
        ix = {k: head.index(k) for k in ("Activity ID", "Activity Date", "Activity Name", "Activity Type", "Filename")}
        for row in rd:
            if len(row) > ix["Filename"] and row[ix["Filename"]]:
                meta[row[ix["Filename"]]] = {k: row[i] for k, i in ix.items()}
    kept, seen, bad = [], 0, 0
    for name in z.namelist():
        if not name.startswith("activities/") or name.endswith("/"):
            continue
        seen += 1
        b = z.read(name)
        base = name
        if name.endswith(".gz"):
            try:
                b = gzip.decompress(b)
            except OSError:
                bad += 1
                continue
            base = name[:-3]
        if base.endswith(".fit"):
            pts = fit_points(b)
        elif base.endswith(".gpx") or base.endswith(".tcx"):
            pts = xml_points(b)
        else:
            continue
        if not pts:
            bad += 1
            continue
        a = np.asarray(pts, dtype=np.float64)
        inb = (a[:, 0] > box[0]) & (a[:, 0] < box[2]) & (a[:, 1] > box[1]) & (a[:, 1] < box[3])
        if inb.sum() < 20:
            continue
        m = meta.get(name, {})
        kept.append({"id": m.get("Activity ID", name), "type": m.get("Activity Type", ""),
                     "date": m.get("Activity Date", ""), "name": m.get("Activity Name", ""),
                     "pts": a.astype(np.float32)})
    pickle.dump(kept, open(out, "wb"))
    import collections
    print("files %d, unreadable %d, near our trails %d" % (seen, bad, len(kept)))
    print(collections.Counter(k["type"] for k in kept).most_common())


if __name__ == "__main__":
    main(*sys.argv[1:4])
