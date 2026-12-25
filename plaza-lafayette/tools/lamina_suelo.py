"""Referencia (foto libre o captura) y render desde el mismo punto, lado a lado y a la misma altura.

Uso: python -I lamina_suelo.py <carpeta_referencia> <carpeta_renders> <motor> nombre [nombre ...]
"""
import sys
from pathlib import Path

from PIL import Image, ImageDraw

referencia, renders, motor = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
for n in sys.argv[4:]:
    a = Image.open(next(p for p in (referencia / f"{n}.png", referencia / "commons" / f"{n}.jpg") if p.exists())).convert("RGB")
    b = Image.open(renders / f"{n}_{motor}.png").convert("RGB")
    alto = 720
    a = a.resize((round(a.width * alto / a.height), alto))
    b = b.resize((round(b.width * alto / b.height), alto))
    hoja = Image.new("RGB", (a.width + b.width + 10, alto), (0, 0, 0))
    hoja.paste(a, (0, 0))
    hoja.paste(b, (a.width + 10, 0))
    d = ImageDraw.Draw(hoja)
    for x, t in ((8, "REFERENCIA"), (a.width + 18, "MI MODELO (" + motor + ")")):
        d.rectangle([x - 4, alto - 22, x + 6 * len(t) + 8, alto - 6], fill=(0, 0, 0))
        d.text((x, alto - 20), t, fill=(255, 255, 0))
    destino = renders / f"{n}_{motor}_lamina.png"
    hoja.save(destino)
    print(destino)
