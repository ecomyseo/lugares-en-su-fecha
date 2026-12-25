"""Texturas del suelo propias de la web y del parque (no tocan las que ya usan Unreal ni los otros juegos):

    python -X utf8 tools/suelo_web.py

cesped_a_web y cesped_b_web: la hierba escaneada con el tono de un césped segado de finales de octubre en Nueva York (verde algo apagado; la
segunda capa, con hojas secas). hex: la baldosa hexagonal de asfalto de 20 cm, copiada de Central Park.
"""
import json
import shutil
from pathlib import Path

import numpy as np
from PIL import Image

R = Path(__file__).resolve().parents[1]
TEX = R / "salida/suelo/tex"
CP = Path("D:/dev/central-park-1981/salida/suelo/tex")


def tono(origen, destino, medio, hojas):
    """Lleva el color medio a `medio` (sRGB) conservando la luz de cada brizna; `hojas` es cuánto queda de las hojas amarillas."""
    a = np.asarray(Image.open(TEX / origen).convert("RGB"), float)
    luz = a @ (.3, .59, .11)
    rel = 1 + (luz / luz.mean() - 1) * .9
    c = np.asarray(medio, float) * rel[..., None]
    hoja = np.clip((a[..., 0] / np.maximum(a[..., 1], 1) - 1.12) * 5, 0, 1)[..., None] * hojas
    c = c * (1 - hoja) + a * hoja
    Image.fromarray(np.clip(c, 0, 255).astype(np.uint8)).save(TEX / destino)
    print(destino, np.asarray(Image.open(TEX / destino), float).mean((0, 1)).round())


def main():
    tono("cesped_a.png", "cesped_a_web.png", (80, 98, 47), .35)
    tono("cesped_b.png", "cesped_b_web.png", (91, 98, 52), .8)
    for n in ("_n", "_r"):
        shutil.copy(TEX / f"cesped_a{n}.png", TEX / f"cesped_a_web{n}.png")
    for n in ("hex.png", "hex_n.png", "hex_r.png"):
        shutil.copy(CP / n, TEX / n)
    f = R / "salida/suelo/materiales.json"
    m = json.loads(f.read_text(encoding="utf-8"))
    m["suelo_hex"] = {"tipo": "opaco", "color": "tex/hex.png", "normal": "tex/hex_n.png", "rugosidad": "tex/hex_r.png", "metal": 0.0,
                      "color_vertice": True}
    f.write_text(json.dumps(m, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
