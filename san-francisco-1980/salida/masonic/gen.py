"""Rehace toda la pieza masonic. Escribe en _tmp y sustituye de una vez para no dejar nunca ficheros a medias.

    nice -n 15 python -X utf8 salida/masonic/gen.py [--rapido]
"""
import json
import os
import shutil
import sys
import time
from pathlib import Path

AQUI = Path(__file__).parent
sys.path.insert(0, str(AQUI))
from comun import Pieza  # noqa: E402
import huntington  # noqa: E402
import masonico  # noqa: E402
import resto  # noqa: E402
import tex  # noqa: E402

t0 = time.time()
pz = Pieza("masonic")
tex.materiales(pz)
masonico.construir(pz)
huntington.construir(pz)
resto.c1055(pz)
resto.garaje(pz)
resto.c1021(pz)
resto.morsehead(pz)
tmp = AQUI / "_tmp"
shutil.rmtree(tmp, ignore_errors=True)
pz.dir = tmp
avisos = pz.guardar(oclusion="--rapido" not in sys.argv, rayos=28, fuerza=.8)
for f in tmp.iterdir():
    os.replace(f, AQUI / f.name)
tmp.rmdir()
print(f"hecho en {time.time() - t0:.0f} s, {len(avisos)} avisos")
