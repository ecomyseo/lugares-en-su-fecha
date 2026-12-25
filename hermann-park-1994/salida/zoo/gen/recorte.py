"""Recorte ampliado de la aérea de 1995 con rejilla: python recorte.py x0 x1 y0 y1 salida.png [px/m] [json de polígonos]"""
import json
import sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, "D:/dev/hermann-park-1994/tools")
import lamina

x0, x1, y0, y1 = map(float, sys.argv[1:5])
e = float(sys.argv[6]) if len(sys.argv) > 6 else 7
im = lamina.base(x0, x1, y0, y1, e)
l = cv2.cvtColor(im, cv2.COLOR_BGR2LAB)
l[..., 0] = cv2.createCLAHE(1.6, (6, 6)).apply(l[..., 0])
im = cv2.cvtColor(l, cv2.COLOR_LAB2BGR)
im = cv2.addWeighted(im, 1.5, cv2.GaussianBlur(im, (0, 0), e * .7), -.5, 0)


def P(q):
    q = np.asarray(q, float)
    return np.round(np.c_[(q[:, 0] - x0) * e, (y1 - q[:, 1]) * e]).astype(np.int32)


if len(sys.argv) > 7:
    COL = {"senda": (0, 255, 255), "plaza": (255, 255, 255), "tierra": (0, 160, 255), "cesped": (0, 255, 0), "agua": (255, 255, 0), "arena": (255, 0, 255)}
    for d in json.loads(Path(sys.argv[7]).read_text(encoding="utf-8")):
        cv2.polylines(im, [P(d["poligono"])], True, COL.get(d.get("tipo"), (255, 0, 0)), 1, cv2.LINE_AA)
for x in np.arange(np.ceil(x0 / 10) * 10, x1, 10):
    u = int((x - x0) * e)
    cv2.line(im, (u, 0), (u, 8 if x % 50 else im.shape[0]), (200, 200, 200), 1)
    if x % 20 == 0:
        cv2.putText(im, f"{x:.0f}", (u - 10, 20), 0, .4, (255, 255, 255), 1)
for y in np.arange(np.ceil(y0 / 10) * 10, y1, 10):
    v = int((y1 - y) * e)
    cv2.line(im, (0, v), (8 if y % 50 else im.shape[1], v), (200, 200, 200), 1)
    if y % 20 == 0:
        cv2.putText(im, f"{y:.0f}", (10, v + 4), 0, .4, (255, 255, 255), 1)
cv2.imwrite(sys.argv[5], im)
