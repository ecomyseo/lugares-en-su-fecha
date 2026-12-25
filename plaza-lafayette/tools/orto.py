"""Prepara la ortofoto: recorte en color, índice de vegetación y marcas de los datos oficiales encima.

Uso: python -I orto.py <naip.tif> <ciudad.json> <salida_dir> [medio_m]
La ortofoto cubre de -200 a 200 m; aquí se recorta a ±medio (por defecto 90) y se amplía.
"""
import json
import sys

import numpy as np
from PIL import Image, ImageDraw

Image.MAX_IMAGE_PIXELS = None
tif, ciudad, salida = sys.argv[1:4]
MEDIO = float(sys.argv[4]) if len(sys.argv) > 4 else 90.0
im = Image.open(tif)
a = np.array(im)
print("ortofoto", a.shape, a.dtype, "media por banda", a.reshape(-1, a.shape[-1]).mean(0).round(1))
N = a.shape[0]
ppm = N / 400.0
c0, c1 = int((200 - MEDIO) * ppm), int((200 + MEDIO) * ppm)
rec = a[c0:c1, c0:c1].astype(float)
rgb = rec[..., :3]
ndvi = (rec[..., 3] - rec[..., 0]) / np.maximum(rec[..., 3] + rec[..., 0], 1)
np.save(f"{salida}/orto_ndvi.npy", ((a[..., 3].astype(float) - a[..., 0]) / np.maximum(a[..., 3].astype(float) + a[..., 0], 1)).astype(np.float32))
lado = 1800
esc = lado / (2 * MEDIO)


def pix(x, y):
    return (x + MEDIO) * esc, (MEDIO - y) * esc


def rejilla(d):
    paso = 20 if MEDIO > 60 else 10
    v = -int(MEDIO // paso) * paso
    while v <= MEDIO:
        d.line([pix(v, -MEDIO), pix(v, MEDIO)], fill=(255, 255, 0, 70), width=1)
        d.line([pix(-MEDIO, v), pix(MEDIO, v)], fill=(255, 255, 0, 70), width=1)
        d.text((pix(v, 0)[0] + 2, 2), str(v), fill=(255, 255, 0))
        d.text((2, pix(0, v)[1] + 2), str(v), fill=(255, 255, 0))
        v += paso


color = Image.fromarray(np.clip(rgb * 1.25, 0, 255).astype(np.uint8)).resize((lado, lado), Image.LANCZOS)
color.save(f"{salida}/orto_color.png")
marcas = color.copy()
d = ImageDraw.Draw(marcas, "RGBA")
rejilla(d)
D = json.load(open(ciudad, encoding="utf-8"))
COLOR = {"Southern Live Oak": (0, 255, 0), "American Sycamore": (255, 0, 0), "Texas Red Oak; Nuttall Oak": (255, 160, 0),
         "Cherrybark Oak": (255, 90, 0), "Southern Magnolia": (255, 0, 255), "Yaupon": (120, 120, 255)}
for t in D["arboles"]:
    if abs(t["x"]) < MEDIO and abs(t["y"]) < MEDIO:
        px, py = pix(t["x"], t["y"])
        d.ellipse([px - 7, py - 7, px + 7, py + 7], outline=COLOR.get(t.get("COMMON"), (0, 255, 255)), width=2)
for f in D["farolas"]:
    if abs(f["x"]) < MEDIO and abs(f["y"]) < MEDIO:
        px, py = pix(f["x"], f["y"])
        d.rectangle([px - 4, py - 4, px + 4, py + 4], outline=(255, 255, 255), width=2)
marcas.save(f"{salida}/orto_marcas.png")
falso = np.stack([rec[..., 3], rec[..., 0], rec[..., 1]], -1)
Image.fromarray(np.clip(falso, 0, 255).astype(np.uint8)).resize((lado, lado), Image.LANCZOS).save(f"{salida}/orto_infrarrojo.png")
print("NDVI percentiles", np.percentile(ndvi, (5, 25, 50, 75, 95)).round(2))
