"""python ver_foto.py x y medio salida.jpg : recortes de foto1996, foto2001 y foto1951 alrededor de (x, y)."""
import sys
from pathlib import Path

from PIL import Image

sys.path.insert(0, "D:/dev/central-park-1981/tools")
import geo

x, y, m = map(float, sys.argv[1:4])
hoja = Image.new("RGB", (2100, 700))
for k, n in enumerate(("foto1996", "foto2001", "foto1951")):
    hoja.paste(geo.Foto(n).recorte(x - m, y - m, x + m, y + m, 700).convert("RGB"), (k * 700, 0))
hoja.save(sys.argv[4], quality=90)
