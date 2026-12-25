"""Hoja de contacto para mirar varios renders de una vez. Uso: python hoja.py <salida.jpg> <columnas> <ancho> <imágenes...>"""
import sys
from pathlib import Path

from PIL import Image, ImageDraw

sal, cols, w = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
ims = []
for f in sys.argv[4:]:
    if not Path(f).exists():
        print("falta", f)
        continue
    im = Image.open(f).convert("RGB")
    im = im.resize((w, int(w * im.height / im.width)), Image.LANCZOS)
    ImageDraw.Draw(im).text((6, 4), Path(f).stem, fill=(255, 255, 0))
    ims.append(im)
filas = [ims[i:i + cols] for i in range(0, len(ims), cols)]
hoja = Image.new("RGB", (w * cols, sum(max(i.height for i in f) for f in filas)))
y = 0
for f in filas:
    for k, i in enumerate(f):
        hoja.paste(i, (k * w, y))
    y += max(i.height for i in f)
hoja.save(sal, quality=86)
print(sal, hoja.size)
