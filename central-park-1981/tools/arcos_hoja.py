"""Hoja de contacto: python arcos_hoja.py salida.jpg fichero... (celdas de 620x460 con su nombre)."""
import sys
from pathlib import Path

from PIL import Image, ImageDraw

fs = sys.argv[2:]
col = 3 if len(fs) > 4 else 2
H = Image.new("RGB", (620 * col, 460 * ((len(fs) + col - 1) // col)), (30, 30, 30))
for i, f in enumerate(fs):
    im = Image.open(f).convert("RGB")
    im.thumbnail((620, 460))
    x, y = (i % col) * 620, (i // col) * 460
    H.paste(im, (x, y))
    ImageDraw.Draw(H).text((x + 5, y + 5), Path(f).name, fill=(255, 255, 0))
H.save(sys.argv[1], quality=88)
