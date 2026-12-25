"""Rejilla de coordenadas en píxeles originales, para señalar puntos de una captura.

Uso: python -I rejilla_px.py <origen> <destino>
"""
import sys

from PIL import Image, ImageDraw

im = Image.open(sys.argv[1]).convert("RGB")
d = ImageDraw.Draw(im)
for u in range(0, im.width, 100):
    d.line([(u, 0), (u, im.height)], fill=(255, 0, 255) if u % 500 == 0 else (0, 255, 255), width=1)
    d.rectangle([u + 1, im.height - 18, u + 32, im.height - 4], fill=(0, 0, 0))
    d.text((u + 3, im.height - 16), str(u), fill=(255, 255, 0))
for v in range(0, im.height, 100):
    d.line([(0, v), (im.width, v)], fill=(255, 0, 255) if v % 500 == 0 else (0, 255, 255), width=1)
    d.rectangle([0, v + 1, 30, v + 15], fill=(0, 0, 0))
    d.text((3, v + 3), str(v), fill=(255, 255, 0))
im.save(sys.argv[2])
