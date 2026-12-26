"""Huellas de la pieza sobre la ortofoto de 1995. python -X utf8 salida/entorno/lamina.py x0 x1 y0 y1 salida.png [px/m]

Magenta: edificios con nombre. Amarillo: huella de OSM confirmada. Verde: calcada del lidar. Cian: tableros de puente (eje).
"""
import json
import sys
from pathlib import Path

import cv2
import numpy as np

A = Path(__file__).resolve()
sys.path.insert(0, str(A.parents[2] / "tools"))
from lamina import base  # noqa: E402

x0, x1, y0, y1 = map(float, sys.argv[1:5])
e = float(sys.argv[6]) if len(sys.argv) > 6 else 2
d = json.loads((A.parent / "edificios.json").read_text(encoding="utf-8"))
im = base(x0, x1, y0, y1, e)


def traza(p, color, cerrada=True):
    q = np.asarray(p, float)
    q = np.round(np.c_[(q[:, 0] - x0) * e, (y1 - q[:, 1]) * e] * 8).astype(np.int32)
    cv2.polylines(im, [q], cerrada, color, 1, cv2.LINE_AA, 3)


for n in d["nombrados"]:
    traza(n["p"], (255, 0, 255))
for n in d["resto"]:
    traza(n["p"], (0, 255, 255) if n["fuente"] == "osm" else (0, 255, 0))
for n in d["puentes"]:
    traza(n["extremos"], (255, 255, 0), False)
cv2.imwrite(sys.argv[5], im)
