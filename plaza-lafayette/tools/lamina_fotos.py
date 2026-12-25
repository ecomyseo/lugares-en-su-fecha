"""Foto libre y render desde el mismo punto, lado a lado.

Uso: python -I lamina_fotos.py <carpeta_commons> <carpeta_renders> nombre [nombre ...]
"""
import sys
from pathlib import Path

from PIL import Image, ImageDraw

fotos, renders = Path(sys.argv[1]), Path(sys.argv[2])
nombres = [a for a in sys.argv[3:] if a != "--unreal"]
motor = "unreal" if "--unreal" in sys.argv else "blender"
for n in nombres:
    a = Image.open(fotos / f"{n}.jpg").convert("RGB").resize((960, 720))
    b = Image.open(renders / f"{n}_{motor}.png").convert("RGB").resize((960, 720))
    hoja = Image.new("RGB", (1930, 720), (0, 0, 0))
    hoja.paste(a, (0, 0))
    hoja.paste(b, (970, 0))
    d = ImageDraw.Draw(hoja)
    for x, t in ((8, "FOTO (Wikimedia Commons, Ktkvtsh, CC BY 4.0)"), (978, "MI MODELO (" + motor + ")")):
        d.rectangle([x - 4, 6, x + 6 * len(t) + 8, 22], fill=(0, 0, 0))
        d.text((x, 8), t, fill=(255, 255, 0))
    destino = renders / (f"{n}_lamina.png" if motor == "blender" else f"{n}_lamina_unreal.png")
    hoja.save(destino)
    print(destino)
