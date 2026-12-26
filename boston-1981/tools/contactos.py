"""Hoja de contactos de unas fotos.   python -X utf8 tools/contactos.py salida.jpg foto1 foto2 ..."""
import sys

from PIL import Image, ImageDraw

sal, fs = sys.argv[1], sys.argv[2:]
C, W, H = 5, 400, 320
h = Image.new('RGB', (C * W, H * ((len(fs) + C - 1) // C)), 'white')
d = ImageDraw.Draw(h)
for n, f in enumerate(fs):
    im = Image.open(f).convert('RGB')
    im.thumbnail((W - 4, H - 20))
    x, y = n % C * W, n // C * H
    h.paste(im, (x, y + 18))
    d.text((x + 3, y + 3), f'{n}: {f[-44:]}', fill='black')
h.save(sal, quality=85)
