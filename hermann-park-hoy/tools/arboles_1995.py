"""python -X utf8 tools/arboles_1995.py : árboles uno a uno -> datos/arboles_1995.json

Altura de copa: láser de 2001 (superficie menos terreno). Presencia en 1995 y hoja en enero: ortofoto infrarroja del 23/01/1995.
Un árbol se acepta si en 1995 su copa ya era oscura o roja (vegetación o su sombra) y no pavimento, césped liso ni agua.
"""
import json
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage as nd

R = Path(__file__).resolve().parents[1]
B = R / "datos/base"
T = json.loads((B / "transformaciones.json").read_text(encoding="utf-8"))["orto_1995"]
Image.MAX_IMAGE_PIXELS = None


def tif(n):
    return np.array(Image.open(B / n)).astype(np.float32)


z, s = tif("terreno.tif"), tif("superficie_2001.tif")
im = np.array(Image.open(B / "orto_1995.png").convert("RGB")).astype(np.float32)
assert z.shape == s.shape == im.shape[:2], (z.shape, s.shape, im.shape)
mal = ~np.isfinite(z) | (z < -50) | ~np.isfinite(s) | (s < -50)
h = np.where(mal, 0, s - z).clip(0, 45)
h = nd.grey_closing(h, size=3)
g = nd.gaussian_filter(h, 1.1)
print("sin dato %.0f %%; copa de más de 3 m: %.1f ha" % (100 * mal.mean(), (h > 3).sum() / 1e4))

ir, ro, ve = im[..., 0], im[..., 1], im[..., 2]
ndvi = nd.gaussian_filter((ir - ro) / (ir + ro + 1), 1.0)
luz = im.mean(-1)
rug = np.sqrt(np.maximum(nd.uniform_filter(luz ** 2, 7) - nd.uniform_filter(luz, 7) ** 2, 0))   # las copas son ásperas; la cubierta y el césped, lisos
rugh = np.sqrt(np.maximum(nd.uniform_filter(h ** 2, 5) - nd.uniform_filter(h, 5) ** 2, 0))

# cimas: el máximo en un radio que crece con la altura
cima = np.zeros(h.shape, bool)
for lo, hi, r in ((3, 7, 2), (7, 12, 3), (12, 18, 4), (18, 45, 5)):
    yy, xx = np.mgrid[-r:r + 1, -r:r + 1]
    m = nd.maximum_filter(g, footprint=(xx * xx + yy * yy) <= r * r + .5)
    cima |= (g == m) & (h >= lo) & (h < hi)
f, c = np.nonzero(cima)

# edificios de hoy fuera del cálculo de copa: altura lisa (cubierta) no es árbol
liso = nd.uniform_filter((rugh < .45).astype(np.float32), 5)
eti = {}
out = []
for i, j in zip(f, c):
    if i < 8 or j < 8 or i >= h.shape[0] - 8 or j >= h.shape[1] - 8 or liso[i, j] > .55:
        continue
    alto = float(h[i - 1:i + 2, j - 1:j + 2].max())
    # radio: media de ocho rumbos hasta que la copa baja al 55 % o vuelve a subir hacia otra
    rs = []
    for a in range(8):
        dx, dy = np.cos(a * np.pi / 4), np.sin(a * np.pi / 4)
        ant, r = alto, 1
        while r < 12:
            v = g[min(max(int(round(i + dy * r)), 0), h.shape[0] - 1), min(max(int(round(j + dx * r)), 0), h.shape[1] - 1)]
            if v < .5 * alto or v < 2 or v > ant + .35:
                break
            ant, r = v, r + 1
        rs.append(r - .3)
    radio = float(np.mean(rs))
    k = max(2, int(radio * .7))
    q = np.s_[max(0, i - k):i + k + 1, max(0, j - k):j + k + 1]
    n, l, ru = float(ndvi[q].mean()), float(luz[q].mean()), float(rug[q].mean())
    habia = l < 105 and (ru > 8 or n > .12 or l < 62)
    if not habia:
        continue
    out.append([round(T["x0"] + j + .5, 1), round(T["y1"] - i - .5, 1), round(alto, 1), round(min(radio, 11), 1), round(n, 2), round(l)])
a = np.array(out)
print("árboles", len(a), "alto medio %.1f" % a[:, 2].mean(), "radio medio %.1f" % a[:, 3].mean())
# dentro del parque
P = json.loads((B / "vectores_hoy_local.json").read_text(encoding="utf-8"))
print(type(P), list(P.keys())[:8] if isinstance(P, dict) else len(P))
(R / "datos/arboles_1995.json").write_text(json.dumps({"columnas": ["x", "y", "alto", "radio_copa", "ndvi_enero", "luz"], "fuente": "láser HCFCD 2001 y ortofoto TOP 23/01/1995",
                                                      "arboles": out}, separators=(",", ":")), encoding="utf-8")
v = Image.fromarray(im.astype(np.uint8))
from PIL import ImageDraw  # noqa: E402
x0, y0, x1, y1 = 760, 700, 1460, 1400
v = v.crop((x0, y0, x1, y1)).resize((1400, 1400), Image.BICUBIC)
d = ImageDraw.Draw(v)
for x, y, al, r, n, l in out:
    u, w = (x - T["x0"] - x0) * 2, (T["y1"] - y - y0) * 2
    if 0 < u < 1400 and 0 < w < 1400:
        d.ellipse([u - r * 2, w - r * 2, u + r * 2, w + r * 2], outline=(255, 255, 0) if n > .12 else (0, 255, 255))
v.save("D:/dev/tmp/houston/arboles.jpg", quality=85)
