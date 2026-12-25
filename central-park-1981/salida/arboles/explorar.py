import json
import sys

import numpy as np

sys.path.insert(0, "D:/dev/central-park-1981/tools")
import geo

o = json.loads((geo.DL / "osm.json").read_text(encoding="utf-8"))
N = o["nodos"]
for v in o["vias"]:
    t = v["tags"]
    nom = t.get("name", "")
    if "Mall" in nom or "Literary" in nom or t.get("natural") == "tree_row" or nom in ("The Ramble", "Cherry Hill", "Pinetum"):
        p = np.array([N[n] for n in v["nodos"] if n in N])
        x, y = geo.a_local(p[:, 0], p[:, 1])
        if abs(x).max() < 900 and abs(y).max() < 1200:
            print(v["id"], nom, {k: t[k] for k in t if k in ("highway", "natural", "width", "area", "genus", "species")}, len(x),
                  [(int(a), int(b)) for a, b in zip(x[:6], y[:6])], (int(x.min()), int(x.max()), int(y.min()), int(y.max())))
px = [p for p in o["puntos"] if p["tags"].get("natural") == "tree"]
x, y = geo.a_local(np.array([p["lon"] for p in px]), np.array([p["lat"] for p in px]))
U = np.array([np.sin(geo.GIRO), np.cos(geo.GIRO)])
m = (abs(x + 30) < 80) & (y > -470) & (y < -200)
print("arboles OSM junto al Mall", m.sum())
