"""Rehace toda la pieza «plaza».   nice -n 15 python -X utf8 salida/plaza/gen.py [--sin-oclusion]
Escribe en _tmp y sustituye fichero a fichero, para no dejar nunca la pieza a medias."""
import shutil
import sys
import time
from pathlib import Path

AQUI = Path(__file__).parent
sys.path.insert(0, str(AQUI))
import base  # noqa: E402,F401
from kit import Pieza  # noqa: E402

import casas  # noqa: E402
import estatua  # noqa: E402
import muros  # noqa: E402
import mueble  # noqa: E402
import suelo  # noqa: E402
import tex  # noqa: E402

t0 = time.time()
pz = Pieza("plaza")
tex.materiales(pz)
suelo.construir(pz)
muros.construir(pz)
estatua.construir(pz)
estatua.memorial(pz)
casas.construir(pz)
mueble.construir(pz)
tmp = AQUI / "_tmp"
tmp.mkdir(exist_ok=True)
pz.dir = tmp
# suelo=False: el terreno medido asoma por encima de la losa y la oscurecería
pz.guardar(oclusion="--sin-oclusion" not in sys.argv, suelo=False)
for f in tmp.iterdir():
    f.replace(AQUI / f.name)
shutil.rmtree(tmp)
print(f"{time.time() - t0:.0f} s")
