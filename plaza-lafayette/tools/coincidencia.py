"""Compara foto, Blender y Unreal: láminas lado a lado y % de zonas que coinciden.

La medida parte la imagen en celdas y mira si en cada una hay lo mismo (cielo, vegetación, ladrillo,
pared clara u oscuro). No cuenta los coches ni los rótulos de Google.
Uso: python -I coincidencia.py <carpeta_referencia> <carpeta_renders>
"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

REF, REN = sys.argv[1], sys.argv[2]
# rectángulos (en píxeles de la foto) que no se comparan: interfaz y coches
IGNORAR = {
    "so_norte": [(0, 0, 370, 190), (990, 50, 1570, 120), (2320, 10, 2557, 70), (0, 1285, 300, 1372)],
    "maestri_este": [(550, 780, 760, 980), (1040, 800, 1340, 990), (930, 770, 1040, 850), (620, 1120, 1015, 1320)],
    "hebert": [(200, 950, 1500, 1292), (1340, 860, 2042, 1292)],
}
CLASES = ("cielo", "vegetación", "ladrillo", "claro", "oscuro")


def clases(im):
    a = np.asarray(im.convert("RGB"), float)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    luz = a.mean(axis=2)
    c = np.where(luz > 105, 3, 4)
    c[(r > g * 1.22) & (r > b * 1.22) & (luz > 45)] = 2
    c[(g >= r * 0.98) & (g > b * 1.12)] = 1
    c[((b > r * 1.06) & (b >= g) & (luz > 135)) | (luz > 236)] = 0
    return c


def por_celdas(c, cols=80, filas=52):
    """Clase mayoritaria en cada celda."""
    h, w = c.shape
    res = np.zeros((filas, cols), int)
    for j in range(filas):
        for i in range(cols):
            trozo = c[j * h // filas:(j + 1) * h // filas, i * w // cols:(i + 1) * w // cols]
            res[j, i] = np.bincount(trozo.ravel(), minlength=5).argmax()
    return res


totales = {}
for nombre, zonas in IGNORAR.items():
    foto = Image.open(f"{REF}/{nombre}.png").convert("RGB")
    w, h = foto.width // 2, foto.height // 2
    foto = foto.resize((w, h))
    util = Image.new("L", (w, h), 255)
    d = ImageDraw.Draw(util)
    for x0, y0, x1, y1 in zonas:
        d.rectangle([x0 // 2, y0 // 2, x1 // 2, y1 // 2], fill=0)
    vale = por_celdas((np.asarray(util) > 0).astype(int)) == 1
    cf = por_celdas(clases(foto))
    partes = [("FOTO", foto)]
    for motor in ("blender", "unreal"):
        ruta = f"{REN}/{nombre}_{motor}.png"
        if not os.path.exists(ruta):
            continue
        im = Image.open(ruta).convert("RGB").resize((w, h))
        cm = por_celdas(clases(im))
        nota = 100 * (cm == cf)[vale].mean()
        por_clase = {CLASES[k]: round(100 * (cm == k)[vale & (cf == k)].mean()) for k in range(5) if (vale & (cf == k)).sum() > 40}
        totales.setdefault(motor, []).append(nota)
        print(f"{nombre} {motor}: {nota:.0f} % | {por_clase}")
        partes.append((f"{motor.upper()} {nota:.0f} %", im))
    lamina = Image.new("RGB", (w * len(partes) + 6 * (len(partes) - 1), h), (255, 255, 255))
    for k, (rotulo, im) in enumerate(partes):
        lamina.paste(im, (k * (w + 6), 0))
        d = ImageDraw.Draw(lamina)
        d.rectangle([k * (w + 6) + 4, h - 20, k * (w + 6) + 14 + 7 * len(rotulo), h - 4], fill=(0, 0, 0))
        d.text((k * (w + 6) + 9, h - 18), rotulo, fill=(255, 255, 255))
    lamina.save(f"{REN}/{nombre}_lamina.png")
print("MEDIA", {m: f"{np.mean(v):.0f} %" for m, v in totales.items()})
