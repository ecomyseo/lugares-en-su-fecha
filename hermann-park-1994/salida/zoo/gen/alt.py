import json

import cv2
import numpy as np

R = "D:/dev/hermann-park-1994"
h = np.load(R + "/salida/zoo/gen/alturas.npy")
inv = json.load(open(R + "/datos/inventario.json", encoding="utf-8"))["elementos"]
ids = {d["id"] for d in json.load(open(R + "/datos/investigacion/zoo.json", encoding="utf-8"))}
for d in inv:
    q = d.get("poligono_local")
    if d["id"] in ids and q and d["tipo"] in ("edificio", "entrada"):
        p = np.array(q)[:, :2]
        m = np.zeros(h.shape, np.uint8)
        cv2.fillPoly(m, [np.round(np.c_[p[:, 0] + 260, -560 - p[:, 1]]).astype(np.int32)], 1)
        v = h[m > 0]
        s = v[v > 1.5]
        print(d["id"], round(len(s) / max(len(v), 1), 2), np.percentile(s, [20, 50, 80, 97]).round(1).tolist() if len(s) else None)
