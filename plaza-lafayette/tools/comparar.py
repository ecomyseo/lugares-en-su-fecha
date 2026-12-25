"""Pone la foto de referencia y el render uno encima del otro."""
import sys

from PIL import Image, ImageDraw

ref, ren, destino = sys.argv[1:4]
a = Image.open(ref).convert("RGB")
b = Image.open(ren).convert("RGB").resize(a.size)
lienzo = Image.new("RGB", (a.width, a.height * 2 + 8), (255, 255, 255))
lienzo.paste(a, (0, 0))
lienzo.paste(b, (0, a.height + 8))
d = ImageDraw.Draw(lienzo)
for y, texto in ((a.height - 22, "REFERENCIA (tu captura)"), (a.height + 8 + a.height - 22, "BLENDER")):
    d.rectangle([4, y - 2, 4 + 7 * len(texto), y + 14], fill=(0, 0, 0))
    d.text((8, y), texto, fill=(255, 255, 255))
lienzo.save(destino)
