"""Superpone el inventario de árboles (y los calcos) al plano del suelo del LiDAR.

Uso: python -I sobre_planta.py <planta_suelo.png> <arboles_ciudad.json> <salida.png>
"""
import json
import sys

from PIL import Image, ImageDraw

MEDIO = 80.0
COLOR = {"Southern Live Oak": (0, 255, 0), "American Sycamore": (255, 0, 0), "Texas Red Oak; Nuttall Oak": (255, 160, 0),
         "Cherrybark Oak": (255, 100, 0), "Southern Magnolia": (255, 0, 255), "Hybrid Holly Species": (0, 160, 255),
         "Dahoon Holly": (0, 255, 255), "Yaupon": (90, 90, 255), "Crape Myrtle (including hybrids)": (255, 130, 180),
         "Ornamental Pear": (255, 255, 0), "Date Palm": (160, 110, 60)}
im = Image.open(sys.argv[1]).convert("RGB")
esc = im.width / (2 * MEDIO)
d = ImageDraw.Draw(im)
for a in json.load(open(sys.argv[2], encoding="utf-8")):
    px, py = (a["x"] + MEDIO) * esc, (MEDIO - a["y"]) * esc
    c = COLOR.get(a["nombre"], (255, 255, 255))
    d.ellipse([px - 6, py - 6, px + 6, py + 6], outline=c, width=3)
for k, (n, c) in enumerate(COLOR.items()):
    d.rectangle([1420, 20 + k * 22, 1590, 40 + k * 22], fill=(0, 0, 0))
    d.text((1426, 24 + k * 22), n[:26], fill=c)
im.save(sys.argv[3])
