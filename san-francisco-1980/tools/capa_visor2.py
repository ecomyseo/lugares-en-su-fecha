"""Segunda capa para el visor: bordillos oficiales y lo que OpenStreetMap tiene dentro de los dos parques. Imprime JavaScript corto.

    python -X utf8 tools/capa_visor2.py [s0 s1]
"""
import json
import sys

import cv2
import numpy as np

import geo

s0, s1 = (float(v) for v in sys.argv[1:3]) if len(sys.argv) > 2 else (-40, 760)
bor = []
for p, g in geo.capa("bordillos"):
    for l in geo.lineas(g):
        s, t = geo.a_calle(l[:, 0], l[:, 1])
        ok = (s > s0) & (s < s1) & (np.abs(t) < 75)
        tr = []
        for k in range(len(l)):                       # solo el tramo cercano
            if ok[k]:
                tr.append(l[k])
            if (not ok[k] or k == len(l) - 1) and len(tr) > 1:
                a = np.array(tr)
                if geo.largo(a) > 6:
                    bor.append(cv2.approxPolyDP(np.round(a * 10).astype(np.float32).reshape(-1, 1, 2), 5, False).reshape(-1, 2).astype(int).ravel().tolist())
                tr = []
            elif not ok[k]:
                tr = []
osm = json.loads((geo.DL / "oficial/osm.json").read_text(encoding="utf-8"))["elements"]
cuenta, puntos, lin = {}, [], []
PARQUE = lambda s, t: (5 < s < 62 and 8 < t < 100) or (604 < s < 676 and -100 < t < -8)
for e in osm:
    k = e.get("tags") or {}
    if not k:
        continue
    if e["type"] == "node":
        x, y = (float(v) for v in geo.a_local(e["lon"], e["lat"]))
        s, t = geo.a_calle(x, y)
        if PARQUE(s, t):
            q = next((f"{a}={k[a]}" for a in ("natural", "amenity", "highway", "tourism", "historic", "leisure", "barrier", "man_made", "emergency", "playground") if a in k), "?")
            cuenta[q] = cuenta.get(q, 0) + 1
            puntos.append([int(round(x * 10)), int(round(y * 10)), q.split("=")[-1][:8]])
    elif e["type"] == "way" and e.get("geometry") and any(a in k for a in ("highway", "leisure", "landuse", "natural", "barrier", "amenity", "historic", "man_made")):
        a = np.column_stack(geo.a_local(np.array([v["lon"] for v in e["geometry"]]), np.array([v["lat"] for v in e["geometry"]])))
        s, t = geo.a_calle(a[:, 0], a[:, 1])
        if PARQUE(float(s.mean()), float(t.mean())):
            q = next(f"{b}={k[b]}" for b in ("leisure", "highway", "landuse", "natural", "barrier", "amenity", "historic", "man_made") if b in k)
            cuenta["vía " + q] = cuenta.get("vía " + q, 0) + 1
            lin.append(cv2.approxPolyDP(np.round(a * 10).astype(np.float32).reshape(-1, 1, 2), 3, False).reshape(-1, 2).astype(int).ravel().tolist())
print("window._C=" + json.dumps(bor, separators=(",", ":")) + ";window._O=" + json.dumps(lin, separators=(",", ":")) + ";window._N=" + json.dumps(puntos, separators=(",", ":"), ensure_ascii=False) + ";")
print(cuenta, sum(map(len, bor)) // 2, "vértices de bordillo", file=sys.stderr)
