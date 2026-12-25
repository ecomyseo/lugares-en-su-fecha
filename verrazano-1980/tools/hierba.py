"""Mapa de la hierba en relieve (briznas alrededor del jugador): web/datos/hierba.json y hierba.bin, como en Hermann Park.
Lo lee motor-web/src/materiales/hierba.js.

    python -X utf8 tools/hierba.py          (antes de node tools/fabrica_web.mjs, que lo apunta en mundo.json)

Sale del ráster de tipos y de la altura del suelo (salida/suelo/altura.npz): solo crece en el césped. Las matas son las de salida/cesped.
"""
import json
import shutil
import sys
from pathlib import Path

import cv2
import numpy as np
from matplotlib.path import Path as Contorno

sys.path.insert(0, str(Path(__file__).parent))
from suelo_altura import _datos, altura, tipo  # noqa: E402

R = Path(__file__).resolve().parents[1]
WEB = R / "web/datos"
LADO = 250.0                                      # m a cada lado del origen: de sobra para lo que se anda
PASO_D, PASO_C = .5, 1.0
TEXTURAS = ["cesped_a.png", "cesped_a_n.png", "cesped_a_r.png", "cesped_b.png"]     # la hierba escaneada de Hermann Park (tools/suelo_web.py la tiñe)
ORIGEN_TEX = Path("D:/dev/hermann-park-1994/salida/suelo/tex")


def main():
    cesped = [str(n) for n in _datos()["nombres"]].index("cesped")
    n = int(2 * LADO / PASO_D)
    # una celda lleva hierba solo si todo lo que cae en ella es césped (4 muestras)
    dentro = np.ones((n, n), bool)
    for dx in (.25, .75):
        for dy in (.25, .75):
            X, Y = np.meshgrid(-LADO + (np.arange(n) + dx) * PASO_D, LADO - (np.arange(n) + dy) * PASO_D)
            dentro &= tipo(X, Y) == cesped
    # en el parque mandan los bordes lisos de tools/sendas.py, como en la malla
    s = json.loads((R / "datos/sendas_parque.json").read_text(encoding="utf-8"))
    X, Y = np.meshgrid(-LADO + (np.arange(n) + .5) * PASO_D, LADO - (np.arange(n) + .5) * PASO_D)
    q = np.c_[X.ravel(), Y.ravel()]
    duro = np.zeros(len(q), bool)
    for a in s["anillos"]:
        duro ^= Contorno(a).contains_points(q)
    parque = Contorno(s["parque"]).contains_points(q).reshape(n, n)
    dentro &= ~(parque & duro.reshape(n, n))
    dens = np.where(dentro, cv2.blur(dentro.astype(np.float32), (3, 3)), 0)
    m = int(2 * LADO / PASO_C)
    X, Y = np.meshgrid(-LADO + (np.arange(m) + .5) * PASO_C, LADO - (np.arange(m) + .5) * PASO_C)
    cota = np.round(altura(X, Y) * 100).astype("<i2")
    d8 = np.round(np.clip(dens, 0, 1) * 255).astype(np.uint8)
    WEB.mkdir(parents=True, exist_ok=True)
    (WEB / "hierba.bin").write_bytes(cota.tobytes() + d8.tobytes())
    (WEB / "hierba.json").write_text(json.dumps({"zonas": [{
        "x0": -LADO, "y1": LADO, "alto": .5, "cota": {"n": m, "m": m, "paso": PASO_C, "de": 0},
        "dens": {"n": n, "m": n, "paso": PASO_D, "de": cota.nbytes}}]}), encoding="utf-8")
    for t in TEXTURAS:
        destino = R / "salida/suelo/tex" / t
        if not destino.exists():
            shutil.copy(ORIGEN_TEX / t, destino)
    print(f"hierba: {int(dentro.sum() * PASO_D ** 2)} m2, {(cota.nbytes + d8.nbytes) / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
