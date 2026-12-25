"""Hojas de contacto de una carpeta de fotos, para revisarlas de un vistazo.

Uso: python -I hojas_contacto.py <carpeta_fotos> <carpeta_salida>
"""
import sys
from pathlib import Path

from PIL import Image, ImageDraw

origen, salida = Path(sys.argv[1]), Path(sys.argv[2])
salida.mkdir(parents=True, exist_ok=True)
Image.MAX_IMAGE_PIXELS = 60_000_000
fotos = sorted(origen.glob("*.jpg"))
ANCHO, ALTO, COL, FIL = 640, 430, 3, 4
for n in range(0, len(fotos), COL * FIL):
    hoja = Image.new("RGB", (ANCHO * COL, ALTO * FIL), (20, 20, 20))
    d = ImageDraw.Draw(hoja)
    for k, f in enumerate(fotos[n:n + COL * FIL]):
        im = Image.open(f).convert("RGB")
        im.thumbnail((ANCHO - 6, ALTO - 6))
        x, y = (k % COL) * ANCHO, (k // COL) * ALTO
        hoja.paste(im, (x + 3, y + 3))
        d.rectangle([x + 3, y + 3, x + 40, y + 18], fill=(0, 0, 0))
        d.text((x + 8, y + 5), f.stem, fill=(255, 255, 0))
    nombre = salida / f"hoja{n // (COL * FIL)}.jpg"
    hoja.save(nombre, quality=88)
    print(nombre)
