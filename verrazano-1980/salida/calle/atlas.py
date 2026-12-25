"""Reparto de los atlas de la calle (lo comparten texturas.py y gen.py): nombre -> (x, y, ancho, alto) en píxeles."""
import json
from pathlib import Path

AQUI = Path(__file__).parent
MATERIALES = ["alum", "amarillo", "verde", "negro", "azul", "oliva", "galv", "madera", "hierro", "plata", "gris", "hormigon",
              "rojo", "blanco"]
CALLE = {n: ((i % 8) * 256, (i // 8) * 256, 256, 256) for i, n in enumerate(MATERIALES)}
CALLE.update({
    "stop": (0, 512, 384, 384), "uno_d": (384, 512, 512, 176), "uno_i": (896, 512, 512, 176),
    "aparcar": (1408, 512, 256, 384), "limpieza": (1664, 512, 256, 384),
    "parada": (0, 896, 256, 384), "buzon": (256, 896, 384, 256), "cabina": (640, 896, 512, 128),
    "parq": (1152, 896, 192, 192), "walk": (1344, 896, 192, 192), "dont": (1536, 896, 192, 192),
    "luz_roja": (0, 1280, 128, 128), "luz_verde": (128, 1280, 128, 128), "lente_roja": (256, 1280, 128, 128),
    "lente_ambar": (384, 1280, 128, 128), "lente_verde": (512, 1280, 128, 128), "bombilla": (640, 1280, 128, 128),
})
NOMBRES = json.loads((AQUI / "nombres.json").read_text(encoding="utf-8"))
ROTULOS = {v: ((i % 4) * 512, (i // 4) * 96, 512, 96) for i, v in enumerate(sorted(NOMBRES.values()))}
assert max(y + h for _, y, _, h in ROTULOS.values()) <= 1280, "no caben los rótulos"
for _i in range(4):
    ROTULOS[f"panel{_i}"] = ((_i % 2) * 1024, 1280 + (_i // 2) * 384, 1024, 384)


def uv(celda, atlas=CALLE, margen=3):
    x, y, w, h = atlas[celda]
    return ((x + margen) / 2048, 1 - (y + h - margen) / 2048, (x + w - margen) / 2048, 1 - (y + margen) / 2048)
