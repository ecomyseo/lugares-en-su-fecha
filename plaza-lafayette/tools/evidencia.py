"""Mapas de evidencia por zonas: ortofoto + puntos LiDAR a la altura del tronco + inventario oficial + farolas.

Sirve para decidir, árbol por árbol y farola por farola, dónde está cada cosa cuando las fuentes no coinciden.

Uso: python -I evidencia.py <descargas_lidar> <plaza.json> <ciudad.json> <naip.tif> <salida_dir> [lado_m]
Genera evid_<col><fil>.png (20 px por metro) y datos/lidar_bajo.npz con los puntos bajos y las cimas de copa.
"""
import json
import os
import sys

import laspy
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

Image.MAX_IMAGE_PIXELS = None
laz, plaza, ciudad, tif, salida = sys.argv[1:6]
LADO = float(sys.argv[6]) if len(sys.argv) > 6 else 60.0
D = json.load(open(plaza, encoding="utf-8"))
C = json.load(open(ciudad, encoding="utf-8"))
ox, oy, _ = D["origen_utm"]
MEDIO = 100.0

las = laspy.read(f"{laz}/lidar2021.laz")
x, y, z = np.asarray(las.x) - ox, np.asarray(las.y) - oy, np.asarray(las.z)
cl = np.asarray(las.classification)
m = (np.abs(x) < MEDIO) & (np.abs(y) < MEDIO) & ~np.isin(cl, (7, 18))
x, y, z, cl = x[m], y[m], z[m], cl[m]
PASO = 0.5
N = int(2 * MEDIO / PASO)
ix = np.clip(((x + MEDIO) / PASO).astype(int), 0, N - 1)
iy = np.clip(((MEDIO - y) / PASO).astype(int), 0, N - 1)
g = cl == 2
suelo = np.full((N, N), np.inf)
np.minimum.at(suelo, (iy[g], ix[g]), z[g])
_, (fy, fx) = ndimage.distance_transform_edt(~np.isfinite(suelo), return_indices=True)
suelo = ndimage.gaussian_filter(suelo[fy, fx], 2)
h = z - suelo[iy, ix]
chm = np.zeros((N, N))
np.maximum.at(chm, (iy[~g], ix[~g]), h[~g])
chm_s = ndimage.gaussian_filter(chm, 1.5)
cimas = (chm_s == ndimage.maximum_filter(chm_s, 9)) & (chm_s > 5) & (chm_s < 40)
cy_, cx_ = np.nonzero(cimas)
CIMAS = [(cx_[k] * PASO - MEDIO + PASO / 2, MEDIO - cy_[k] * PASO - PASO / 2, chm_s[cy_[k], cx_[k]]) for k in range(len(cx_))]
bajo = (~g) & (h > 0.6) & (h < 2.6)
BX, BY, BH = x[bajo], y[bajo], h[bajo]
medio_ = (~g) & (h >= 2.6) & (h < 9.0)
np.savez_compressed(os.path.join(os.path.dirname(plaza), "lidar_bajo.npz"), x=BX, y=BY, h=BH, cimas=np.array(CIMAS),
                    mx=x[medio_], my=y[medio_], mh=h[medio_])
print("puntos entre 0,6 y 2,6 m:", len(BX), "| cimas de copa:", len(CIMAS))

orto = np.array(Image.open(tif))[..., :3]
PPM_O = orto.shape[0] / 400.0
ESC = 20
ESPECIE = {"Southern Live Oak": ("LO", (0, 255, 0)), "American Sycamore": ("SY", (255, 60, 60)),
           "Texas Red Oak; Nuttall Oak": ("NU", (255, 170, 0)), "Cherrybark Oak": ("CH", (255, 110, 0)),
           "Southern Magnolia": ("MG", (255, 0, 255)), "Yaupon": ("YA", (150, 150, 255)),
           "Hybrid Holly Species": ("HO", (0, 220, 255)), "Dahoon Holly": ("DH", (0, 255, 200)),
           "Crape Myrtle (including hybrids)": ("CM", (255, 150, 200)), "Ornamental Pear": ("PE", (255, 255, 0)),
           "Chinese Elm": ("EL", (200, 255, 120)), "Trident Maple": ("MA", (255, 200, 120)), "Date Palm": ("PA", (210, 160, 90)),
           "Magnolia Bay, Florida Sweet Bay": ("SB", (255, 120, 255)), "Chinese Pistache": ("PI", (255, 230, 150)),
           "Bald Cypress": ("CY", (160, 255, 160)), "Cucumber Magnolia": ("CU", (255, 80, 255))}
POSTE = {"CBD (Cantilever Support)": "C", "CBD (Post Top)": "P", "Steel Fluted (Post Top)": "F", "Steel (Round)": "R",
         "Steel (Square Tapered)": "S"}

k0 = int(MEDIO // LADO) if LADO < MEDIO else 0
centros = [-LADO, 0.0, LADO] if LADO * 1.5 <= MEDIO + 1 else [0.0]
for ci, cx0 in enumerate(centros):
    for fi, cy0 in enumerate(centros[::-1]):
        x0, y1 = cx0 - LADO / 2, cy0 + LADO / 2
        a0, b0 = int((x0 + 200) * PPM_O), int((200 - y1) * PPM_O)
        rec = orto[b0:b0 + int(LADO * PPM_O), a0:a0 + int(LADO * PPM_O)]
        lado_px = int(LADO * ESC)
        im = Image.fromarray((rec * 0.75).astype(np.uint8)).resize((lado_px, lado_px), Image.BICUBIC)
        d = ImageDraw.Draw(im)
        pix = lambda px, py: ((px - x0) * ESC, (y1 - py) * ESC)
        v = np.ceil(x0 / 10) * 10
        while v < x0 + LADO:
            d.line([pix(v, y1), pix(v, y1 - LADO)], fill=(90, 90, 40), width=1)
            d.text((pix(v, 0)[0] + 2, 2), f"x{v:.0f}", fill=(255, 255, 0))
            v += 10
        v = np.ceil((y1 - LADO) / 10) * 10
        while v < y1:
            d.line([pix(x0, v), pix(x0 + LADO, v)], fill=(90, 90, 40), width=1)
            d.text((2, pix(0, v)[1] + 2), f"y{v:.0f}", fill=(255, 255, 0))
            v += 10
        dentro = (BX > x0) & (BX < x0 + LADO) & (BY > y1 - LADO) & (BY < y1)
        for px, py, ph in zip(BX[dentro], BY[dentro], BH[dentro]):
            u, w = pix(px, py)
            t = (ph - 0.6) / 2.0
            d.rectangle([u - 2, w - 2, u + 2, w + 2], fill=(255, int(255 * (1 - t)), 0))
        for px, py, ph in CIMAS:
            if x0 < px < x0 + LADO and y1 - LADO < py < y1:
                u, w = pix(px, py)
                d.line([u - 6, w, u + 6, w], fill=(255, 255, 255), width=1)
                d.line([u, w - 6, u, w + 6], fill=(255, 255, 255), width=1)
                d.text((u + 5, w + 4), f"{ph:.0f}", fill=(255, 255, 255))
        for i, t in enumerate(C["arboles"]):
            if x0 < t["x"] < x0 + LADO and y1 - LADO < t["y"] < y1:
                u, w = pix(t["x"], t["y"])
                cod, col = ESPECIE.get(t.get("COMMON"), ("??", (255, 255, 255)))
                d.ellipse([u - 12, w - 12, u + 12, w + 12], outline=col, width=3)
                d.text((u + 14, w - 12), f"{cod}{i}", fill=col)
        for i, f in enumerate(C["farolas"]):
            if x0 < f["x"] < x0 + LADO and y1 - LADO < f["y"] < y1:
                u, w = pix(f["x"], f["y"])
                d.rectangle([u - 8, w - 8, u + 8, w + 8], outline=(255, 255, 255), width=2)
                d.text((u + 10, w + 2), f"{POSTE.get(f.get('PoleType'), '?')}{f.get('LightPoint', '')}", fill=(255, 255, 255))
        for f in C["farolas_b"]:
            if x0 < f["x"] < x0 + LADO and y1 - LADO < f["y"] < y1:
                u, w = pix(f["x"], f["y"])
                d.polygon([(u, w - 9), (u + 9, w), (u, w + 9), (u - 9, w)], outline=(120, 220, 255))
        im.save(f"{salida}/evid_{ci}{fi}.png")
        print(f"evid_{ci}{fi}.png centro ({cx0:.0f}, {cy0:.0f})")
