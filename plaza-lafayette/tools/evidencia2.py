"""Mapa de evidencia a color de las capas LiDAR (capas.npz) con el inventario oficial encima.

Rojo = vegetación baja y bordes (0,25 a 1,1 m); verde = brillo del suelo (césped claro, senda media, tierra oscura);
azul = lo que hay a la altura del tronco (1,1 a 2,6 m). Círculos = árboles del inventario; cuadrados = farolas 2019;
rombos = farolas de la otra capa.

Uso: python -I evidencia2.py <capas.npz> <ciudad.json> <salida_prefijo> <x0> <y0> <lado_m> [px_por_m]
"""
import json
import sys

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

capas, ciudad, salida = sys.argv[1:4]
X0, Y0, LADO = float(sys.argv[4]), float(sys.argv[5]), float(sys.argv[6])
ESC = int(sys.argv[7]) if len(sys.argv) > 7 else 20
Z = np.load(capas)
MEDIO, PASO = float(Z["medio"]), float(Z["paso"])
C = json.load(open(ciudad, encoding="utf-8"))


def recorte(a):
    c0, c1 = int((X0 + MEDIO) / PASO), int((X0 + LADO + MEDIO) / PASO)
    f0, f1 = int((MEDIO - (Y0 + LADO)) / PASO), int((MEDIO - Y0) / PASO)
    return a[f0:f1, c0:c1]


def norma(a, lo, hi):
    return np.clip((a - lo) / (hi - lo), 0, 1)


b = Z["brillo"]
lo, hi = np.percentile(b[Z["visto"] > 0.05], (3, 97))
verde = norma(recorte(b), lo, hi) * (recorte(Z["visto"]) > 0.02)
rojo = norma(ndimage.gaussian_filter(recorte(Z["bajo"]), 0.6), 0, 0.8)
azul = norma(ndimage.gaussian_filter(recorte(Z["tronco"]), 0.6), 0, 0.6)
rgb = np.dstack([np.maximum(rojo, verde * 0.35), verde * 0.8, np.maximum(azul, verde * 0.35)])
lado_px = int(LADO * ESC)
im = Image.fromarray((rgb * 255).astype(np.uint8)).resize((lado_px, lado_px), Image.NEAREST)
d = ImageDraw.Draw(im)
pix = lambda px, py: ((px - X0) * ESC, (Y0 + LADO - py) * ESC)
v = np.ceil(X0 / 5) * 5
while v < X0 + LADO:
    d.line([pix(v, Y0), pix(v, Y0 + LADO)], fill=(70, 70, 30) if v % 10 else (120, 120, 40), width=1)
    if v % 10 == 0:
        d.text((pix(v, 0)[0] + 2, 2), f"x{v:.0f}", fill=(255, 255, 0))
    v += 5
v = np.ceil(Y0 / 5) * 5
while v < Y0 + LADO:
    d.line([pix(X0, v), pix(X0 + LADO, v)], fill=(70, 70, 30) if v % 10 else (120, 120, 40), width=1)
    if v % 10 == 0:
        d.text((2, pix(0, v)[1] + 2), f"y{v:.0f}", fill=(255, 255, 0))
    v += 5
COD = {"Southern Live Oak": "LO", "American Sycamore": "SY", "Texas Red Oak; Nuttall Oak": "NU", "Cherrybark Oak": "CH",
       "Southern Magnolia": "MG", "Yaupon": "YA", "Hybrid Holly Species": "HO", "Dahoon Holly": "DH",
       "Crape Myrtle (including hybrids)": "CM", "Ornamental Pear": "PE", "Chinese Elm": "EL", "Trident Maple": "MA",
       "Date Palm": "PA", "Magnolia Bay, Florida Sweet Bay": "SB", "Chinese Pistache": "PI", "Bald Cypress": "CY",
       "Cucumber Magnolia": "CU"}
POSTE = {"CBD (Cantilever Support)": "C", "CBD (Post Top)": "P", "Steel Fluted (Post Top)": "F", "Steel (Round)": "R",
         "Steel (Square Tapered)": "S"}
dentro = lambda t: X0 < t["x"] < X0 + LADO and Y0 < t["y"] < Y0 + LADO
for i, t in enumerate(C["arboles"]):
    if dentro(t):
        u, w = pix(t["x"], t["y"])
        d.ellipse([u - 10, w - 10, u + 10, w + 10], outline=(255, 255, 255), width=2)
        d.text((u + 12, w - 12), f"{COD.get(t.get('COMMON'), '??')}{i}", fill=(255, 255, 255))
for i, f in enumerate(C["farolas"]):
    if dentro(f):
        u, w = pix(f["x"], f["y"])
        d.rectangle([u - 7, w - 7, u + 7, w + 7], outline=(255, 220, 0), width=2)
        d.text((u + 9, w + 2), f"{POSTE.get(f.get('PoleType'), '?')}{i}", fill=(255, 220, 0))
for i, f in enumerate(C["farolas_b"]):
    if dentro(f):
        u, w = pix(f["x"], f["y"])
        d.polygon([(u, w - 8), (u + 8, w), (u, w + 8), (u - 8, w)], outline=(0, 255, 255))
im.save(f"{salida}.png")
print(f"{salida}.png {lado_px}px")
