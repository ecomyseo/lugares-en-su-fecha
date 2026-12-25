"""Cobertura y brillo del suelo del LiDAR, ampliados, con las farolas oficiales encima.

Uso: python -I ver_planta.py <planta.npz> <farolas_ciudad.json> <salida.png>
"""
import json
import sys

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

z = np.load(sys.argv[1])
b, n = z["brillo"], z["cuenta"]
# media de vecindad ancha y, donde no llegó el láser, el dato más cercano
peso = ndimage.gaussian_filter(n, 4)
val = ndimage.gaussian_filter(ndimage.gaussian_filter(b, 0.1) * (n > 0), 4) / np.maximum(ndimage.gaussian_filter((n > 0) * 1.0, 4), 1e-6)
_, (fy, fx) = ndimage.distance_transform_edt(peso < 0.02, return_indices=True)
val = val[fy, fx]
g = np.clip(val / np.percentile(val[n > 0], 97) * 255, 0, 255).astype(np.uint8)
rgb = np.stack([g, g, g], -1)
rgb[peso < 0.02] = (rgb[peso < 0.02] * 0.5 + np.array((90, 0, 0))).astype(np.uint8)  # rojo: sin dato
im = Image.fromarray(rgb).resize((1600, 1600), Image.NEAREST)
d = ImageDraw.Draw(im)
for f in json.load(open(sys.argv[2], encoding="utf-8")):
    px, py = (f["x"] + 80) * 10, (80 - f["y"]) * 10
    d.ellipse([px - 5, py - 5, px + 5, py + 5], outline=(0, 255, 255), width=2)
for v in range(0, 1601, 100):
    d.line([(v, 0), (v, 12)], fill=(255, 255, 0))
    d.text((v + 2, 14), str(v), fill=(255, 255, 0))
    d.line([(0, v), (12, v)], fill=(255, 255, 0))
    d.text((14, v - 5), str(v), fill=(255, 255, 0))
im.save(sys.argv[3])
