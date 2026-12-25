"""Amplía la referencia y le pone una rejilla de coordenadas para medir el árbol."""
import sys

from PIL import Image, ImageDraw

origen, destino = sys.argv[1], sys.argv[2]
im = Image.open(origen).convert("RGB")
esc = 1.6
g = im.resize((int(im.width * esc), int(im.height * esc)), Image.LANCZOS)
d = ImageDraw.Draw(g)
for u in range(0, im.width, 50):
    x = u * esc
    d.line([(x, 0), (x, g.height)], fill=(255, 0, 255) if u % 100 == 0 else (0, 255, 255), width=1)
    if u % 100 == 0:
        d.text((x + 2, g.height - 12), str(u), fill=(255, 255, 0))
for v in range(0, im.height, 50):
    y = v * esc
    d.line([(0, y), (g.width, y)], fill=(255, 0, 255) if v % 100 == 0 else (0, 255, 255), width=1)
    d.text((2, y + 2), str(v), fill=(255, 255, 0))
g.save(destino)
