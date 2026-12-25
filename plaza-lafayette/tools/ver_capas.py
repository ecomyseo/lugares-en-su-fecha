"""Enseña las capas oficiales rasterizadas (calzada, edificios, parques) recortadas y con rejilla.

Uso: python -I ver_capas.py <carpeta_ciudad> <salida.png> [medio_m]
Las imágenes cubren de -200 a 200 m a 10 px por metro.
"""
import sys

import numpy as np
from PIL import Image, ImageDraw

Image.MAX_IMAGE_PIXELS = None
carpeta, salida = sys.argv[1:3]
MEDIO = float(sys.argv[3]) if len(sys.argv) > 3 else 100.0
lienzo = None
for nombre, color in (("parques", (40, 160, 40)), ("calzada", (120, 120, 130)), ("edificios", (200, 170, 120))):
    a = np.array(Image.open(f"{carpeta}/{nombre}.png").convert("RGBA"))
    ppm = a.shape[0] / 400.0
    c0, c1 = int((200 - MEDIO) * ppm), int((200 + MEDIO) * ppm)
    a = a[c0:c1, c0:c1]
    print(nombre, "píxeles opacos", int((a[..., 3] > 0).sum()), "colores", len(np.unique(a.reshape(-1, 4), axis=0)))
    if lienzo is None:
        lienzo = np.zeros(a.shape[:2] + (3,), np.uint8)
    # se conserva el dibujo original (relleno y contorno) teñido
    gris = a[..., :3].mean(-1) / 255.0
    for k in range(3):
        lienzo[..., k] = np.where(a[..., 3] > 0, (color[k] * (0.45 + 0.55 * gris)).astype(np.uint8), lienzo[..., k])
im = Image.fromarray(lienzo).resize((1600, 1600), Image.LANCZOS)
d = ImageDraw.Draw(im)
esc = 1600 / (2 * MEDIO)
v = -int(MEDIO // 20) * 20
while v <= MEDIO:
    d.line([((v + MEDIO) * esc, 0), ((v + MEDIO) * esc, 1600)], fill=(255, 255, 0), width=1)
    d.line([(0, (MEDIO - v) * esc), (1600, (MEDIO - v) * esc)], fill=(255, 255, 0), width=1)
    d.text(((v + MEDIO) * esc + 2, 2), str(v), fill=(255, 255, 0))
    d.text((2, (MEDIO - v) * esc + 2), str(v), fill=(255, 255, 0))
    v += 20
im.save(salida)
