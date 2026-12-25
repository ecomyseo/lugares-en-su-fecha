"""Rehace entera la pieza «fairmont»: python -X utf8 salida/fairmont/gen.py
Escribe en una carpeta temporal y sustituye los ficheros al final, para no dejar la pieza a medias."""
import os
import shutil
import sys
import time
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))

from comun import *  # noqa: E402,F403
import anexos  # noqa: E402
import historico  # noqa: E402
import jardines  # noqa: E402


def main():
    t0 = time.time()
    pz = Pieza("fairmont")
    pz.material("fairmont_cesped", tipo="suelo", a="cesped_a", b="cesped_b", ea=.57, eb=.45, me=.34, hojas=.2, macro=.6, Brillo=.15, color_vertice=True, lado_m=1.7, media=[.1355, .1161, .0322])  # el de la plaza
    historico.construir(pz)
    anexos.construir(pz)
    jardines.construir(pz)
    for m in pz.mallas:                                   # suciedad del zócalo y de debajo de la cornisa
        if m.nombre in ("california", "mason", "norte_este"):
            caja = lambda z0, z1: ((-200, -10, z0), (20, 120, z1))
            m.manchas(caja(Z0 + 27.0, Z0 + 29.05), .22, "#6b6355", True)
            m.manchas(caja(Z0 - 1.5, Z0 + 1.6), .18, "#5d564a", False)
    pz.dir = AQUI / "_tmp"
    avisos = pz.guardar()
    for f in (AQUI / "_tmp").iterdir():
        os.replace(f, AQUI / f.name)
    (AQUI / "_tmp").rmdir()
    (AQUI / "tex").mkdir(exist_ok=True)                   # la fábrica y la luz buscan las texturas del césped en la propia pieza
    for f in (AQUI.parent / "parque/tex").glob("cesped_[ab]*.png"):
        shutil.copy2(f, AQUI / "tex" / f.name)
    print(f"{time.time() - t0:.0f} s, {len(avisos)} avisos")


if __name__ == "__main__":
    main()
