"""Pieza «fondo»: python -X utf8 salida/fondo/gen.py   (rehace texturas, mallas e instancias.json)."""
import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import numpy as np

import cercanos
import ciudad
import paisaje
import tex
from lib import AQUI


def main():
    tex.todo()
    ciudad.recorta_anos()
    mallas, instancias, origen = {}, {}, {}

    def pon(nombre, niveles, sombra, obj=None):
        for i, m in enumerate(niveles):
            m.glb(AQUI / (f"{nombre}.glb" if i == 0 else f"{nombre}_lod{i}.glb"))
        mallas[nombre] = {"lods": len(niveles), "colision": "ninguna", "sombra": sombra, "distancia_max": 0, "pantallas": [1.0, .25, .08][:len(niveles)]}
        instancias[nombre] = [[0, 0, 0, 0, 1]]
        origen[nombre] = [m.triangulos() for m in niveles]

    for nombre, niveles, oid in cercanos.construye():
        pon(nombre, niveles, True, oid)
    for nombre, m, sombra in ciudad.construye():
        pon(nombre, [m], sombra)
    for nombre, m in paisaje.construye():
        pon(nombre, [m], False)
    buenas = {f"{n}.glb" if i == 0 else f"{n}_lod{i}.glb" for n, m in mallas.items() for i in range(m["lods"])}
    for f in AQUI.glob("fondo_*.glb"):                    # mallas de una pasada anterior que ya no existen
        if f.name not in buenas:
            f.unlink()
    (AQUI / "instancias.json").write_text(json.dumps({"mallas": mallas, "instancias": instancias}, indent=0), encoding="utf-8")
    (AQUI / "triangulos.json").write_text(json.dumps(origen, indent=0), encoding="utf-8")
    for i in range(3):
        print("nivel", i, "triángulos", sum(v[min(i, len(v) - 1)] for v in origen.values()))
    print("mallas", len(mallas))


if __name__ == "__main__":
    main()
