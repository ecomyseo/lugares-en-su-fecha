"""Primer vistazo al LiDAR y a OpenStreetMap."""
import collections
import sys
import xml.etree.ElementTree as ET

import laspy
import numpy as np

d = sys.argv[1]
with laspy.open(f"{d}/lidar2021.laz") as f:
    h = f.header
    crs = h.parse_crs()
    print("PUNTOS", h.point_count, "| CRS", crs.name if crs else None)
    print("X", h.mins[0], h.maxs[0], "| Y", h.mins[1], h.maxs[1], "| Z", h.mins[2], h.maxs[2])
    las = f.read()
print("CLASES", dict(collections.Counter(np.asarray(las.classification).tolist())))

raiz = ET.parse(f"{d}/osm.xml").getroot()
cuenta = collections.Counter()
nombres = []
for el in raiz:
    t = {x.get("k"): x.get("v") for x in el.findall("tag")}
    for k in ("natural", "building", "highway", "historic", "amenity", "leisure", "man_made", "barrier", "artwork_type", "railway"):
        if k in t:
            cuenta[f"{k}={t[k]}"] += 1
    if t.get("name") and el.tag != "node" and ("building" in t or "leisure" in t):
        nombres.append((t.get("name"), t.get("building:levels"), t.get("height")))
    if t.get("name") and ("historic" in t or t.get("tourism") == "artwork"):
        nombres.append((t.get("name"), "monumento", None))
print("OSM", dict(cuenta.most_common(40)))
print("NOMBRES", nombres)
