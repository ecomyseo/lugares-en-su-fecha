"""python -X utf8 _girado.py foto salida.jpg cx cy semilado : ortofoto girada a la cuadrícula (arriba = norte de cuadrícula), rejilla 10 m."""
import sys

import numpy as np
from PIL import Image, ImageDraw

from _osm import geo

F = geo.Foto(sys.argv[1])
cx, cy, r = map(float, sys.argv[3:6])
A = np.radians(-28.9)
U = np.array([np.cos(A), np.sin(A)])
V = np.array([-U[1], U[0]])
N = 1000
q = []
for u, v in ((-r, r), (-r, -r), (r, -r), (r, r)):
    p = np.array([cx, cy]) + U * u + V * v
    q += [float(t) for t in F.pixel(*p)]
im = F.im.transform((N, N), Image.QUAD, q, Image.BICUBIC).convert("RGB")
d = ImageDraw.Draw(im)
for t in range(int(-r // 10) * 10, int(r) + 1, 10):
    s = (t + r) * N / (2 * r)
    d.line([(s, 0), (s, 12)], fill=(255, 0, 0))
    d.line([(0, N - s), (12, N - s)], fill=(255, 0, 0))
    d.text((s - 6, 14), str(t), fill=(255, 0, 0))
    d.text((14, N - s - 5), str(t), fill=(255, 0, 0))
im.save(sys.argv[2], quality=90)
