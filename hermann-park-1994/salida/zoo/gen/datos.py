"""Huellas locales del zoo y mapa de alturas (superficie 2001 - terreno)."""
import json
import sys

import cv2
import numpy as np


R = "D:/dev/hermann-park-1994"
sys.path.insert(0, R + "/tools")
import geo  # noqa: E402

inv = json.load(open(R + "/datos/inventario.json", encoding="utf-8"))["elementos"]
ids = {d["id"] for d in json.load(open(R + "/datos/investigacion/zoo.json", encoding="utf-8"))}
for d in inv:
    if d["id"] in ids:
        q = d.get("poligono_local") or d.get("linea_local")
        if q and len(q) > 8:
            a = np.array(q)[:, :2]
            c = (a.max(0) + a.min(0)) / 2
            print(d["id"], "c", c.round(1).tolist(), "d", (a.max(0) - a.min(0)).round(1).tolist())
        elif q:
            print(d["id"], np.array(q).round().astype(int)[:, :2].tolist())
        else:
            print(d["id"], d.get("x"), d.get("y"))


def raster(f):
    a = cv2.imread(R + "/datos/base/" + f, cv2.IMREAD_UNCHANGED).astype(np.float32)
    a[a < -100] = np.nan
    return a


T = json.load(open(R + "/datos/base/transformaciones.json", encoding="utf-8"))
ds, tr = raster("superficie_2001.tif"), raster("terreno.tif")
print({k: v for k, v in T.items() if "sup" in k or "terr" in k or "lidar" in k}, ds.shape, tr.shape)


x0, x1, y0, y1, p = -260, 200, -1200, -560, 1.0
X, Y = np.meshgrid(np.arange(x0, x1, p) + p / 2, np.arange(y1, y0, -p) - p / 2)


def muestra(a, n):
    t = T.get(n) or T["orto_1995"]
    c, f = (X - t["x0"]) / t["res"] - .5, (t["y1"] - Y) / t["res"] - .5
    return cv2.remap(a, c.astype(np.float32), f.astype(np.float32), cv2.INTER_LINEAR)


h = muestra(ds, "superficie_2001") - muestra(tr, "terreno")
h = np.nan_to_num(h)
np.save(R + "/salida/zoo/gen/alturas.npy", h)
print("alturas", h.shape, np.percentile(h, [50, 90, 99]))
g = (np.clip(h / 12, 0, 1) * 255).astype(np.uint8)
g = cv2.applyColorMap(cv2.resize(g, None, fx=2, fy=2, interpolation=cv2.INTER_NEAREST), cv2.COLORMAP_TURBO)
for x in range(-250, 200, 50):
    cv2.line(g, ((x - x0) * 2, 0), ((x - x0) * 2, g.shape[0]), (255, 255, 255), 1)
    cv2.putText(g, str(x), ((x - x0) * 2 + 2, 14), 0, .4, (255, 255, 255), 1)
for y in range(-1150, -560, 50):
    cv2.line(g, (0, (y1 - y) * 2), (g.shape[1], (y1 - y) * 2), (255, 255, 255), 1)
    cv2.putText(g, str(y), (2, (y1 - y) * 2 - 2), 0, .4, (255, 255, 255), 1)
cv2.imwrite(R + "/salida/zoo/rev/alturas.png", g)
