"""Render junto a la foto de referencia -> renders/bethesda_cmp_<vista>.jpg"""
from pathlib import Path

from PIL import Image, ImageDraw

R = Path("D:/dev/central-park-1981/renders")
F = Path("D:/dev/central-park-1981/referencia")
for vista, num in (("plaza", "019"), ("fuente", "028"), ("bow", "029"), ("alicia", "002"), ("concha", "075")):
    foto = Image.open(next(F.glob(num + "_*"))).convert("RGB")
    ren = Image.open(R / f"bethesda_{vista}.jpg").convert("RGB")
    foto = foto.resize((round(foto.width * 540 / foto.height), 540))
    ren = ren.resize((round(ren.width * 540 / ren.height), 540))
    h = Image.new("RGB", (ren.width + foto.width + 8, 540))
    h.paste(ren, (0, 0))
    h.paste(foto, (ren.width + 8, 0))
    ImageDraw.Draw(h).text((ren.width + 12, 4), "F" + num, fill=(255, 255, 0))
    h.save(R / f"bethesda_cmp_{vista}.jpg", quality=90)
    print(vista, h.size)
