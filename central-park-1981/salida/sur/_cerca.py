"""Edificios y elementos de OSM cerca de cada sitio de la pieza. Guarda _huellas.json."""
import json
from pathlib import Path

import numpy as np

from _osm import D, NOD, local, geo

SITIOS = {  # nombre: (lat, lon, radio)
    "dairy": (40.76911, -73.97370, 30), "ajedrez": (40.76912, -73.97463, 30), "carrusel": (40.76994, -73.97525, 30),
    "tavern": (40.77228, -73.97726, 80), "zoo": (40.76770, -73.97175, 110), "arsenal": (40.76719, -73.97151, 30),
    "ninos": (40.76847, -73.97050, 45), "reloj": (40.76811, -73.97117, 15), "wollman": (40.76774, -73.97447, 60),
    "heckscher": (40.76866, -73.97738, 60), "aventura": (40.77334, -73.97749, 40), "pulitzer": (40.76409, -73.97358, 40),
    "maine": (40.76825, -73.98100, 20), "colon": (40.76807, -73.98190, 40), "campos": (40.77009, -73.97701, 100),
}
out = {}
for n, (lat, lon, r) in SITIOS.items():
    cx, cy = (float(v) for v in geo.a_local(lon, lat))
    els = []
    for e in D["vias"] + D["puntos"]:
        t = e["tags"]
        if "lon" in e:
            p = local([(e["lon"], e["lat"])])
        else:
            ll = [NOD[str(i)] for i in e.get("nodos", []) if str(i) in NOD]
            if not ll:
                continue
            p = local(ll)
        c = p.mean(0)
        if np.hypot(c[0] - cx, c[1] - cy) > r:
            continue
        if any(k in t for k in ("building", "attraction", "amenity", "leisure", "barrier", "historic", "tourism", "man_made", "water", "natural", "railway")):
            els.append({"id": e["id"], "t": {k: v for k, v in t.items() if not k.startswith(("name:", "addr"))}, "p": p.round(2).tolist()})
    out[n] = {"c": [cx, cy], "el": els}
Path(__file__).with_name("_huellas.json").write_text(json.dumps(out), encoding="utf-8")
for n, v in out.items():
    print("##", n, "c=(%.0f,%.0f)" % tuple(v["c"]))
    for e in v["el"]:
        t = e["t"]
        if not ({"building", "attraction", "historic", "man_made"} & set(t) or t.get("leisure") or t.get("amenity") in ("fountain", "clock")):
            continue
        p = np.array(e["p"])
        print("  ", e["id"], {k: t[k] for k in ("name", "building", "leisure", "historic", "attraction", "amenity", "man_made", "height") if k in t},
              len(p), "(%.0f,%.0f)" % tuple(p.mean(0)), "%.0fx%.0f" % tuple(np.ptp(p, axis=0)))
