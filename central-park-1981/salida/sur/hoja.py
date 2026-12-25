"""python -X utf8 hoja.py salida.jpg imagen... : hoja de contacto de dos columnas (800x500 cada celda)."""
import sys
from pathlib import Path

from PIL import Image, ImageDraw

fs = sys.argv[2:]
W = Image.new("RGB", (1600, 500 * ((len(fs) + 1) // 2)), "white")
d = ImageDraw.Draw(W)
for k, f in enumerate(fs):
    f = Path(f)
    if not f.exists():
        f = Path(__file__).parent / "renders" / f"sur_{f.name}.jpg"
    im = Image.open(f).convert("RGB")
    im.thumbnail((800, 500))
    x, y = (k % 2) * 800, (k // 2) * 500
    W.paste(im, (x, y))
    d.text((x + 5, y + 5), f.stem[:30], fill="yellow")
W.save(sys.argv[1], quality=85)
