"""Rehace toda la pieza mark_stanford. Escribe en _tmp y sustituye de una vez para no dejar nunca ficheros a medias.

    nice -n 15 python -X utf8 salida/mark_stanford/gen.py [--rapido]
"""
import os
import shutil
import sys
import time
from pathlib import Path

os.environ.setdefault("NUMBA_NUM_THREADS", "3")
AQUI = Path(__file__).parent
sys.path.insert(0, str(AQUI))
from comun import Pieza  # noqa: E402
import mark  # noqa: E402

t0 = time.time()
pz = Pieza("mark_stanford")
mark.construir(pz)
for extra in ("entorno", "stanford"):
    if (AQUI / f"{extra}.py").exists():
        __import__(extra).construir(pz)
tmp = AQUI / "_tmp"
shutil.rmtree(tmp, ignore_errors=True)
pz.dir = tmp
avisos = pz.guardar(oclusion="--rapido" not in sys.argv, rayos=24)
for f in sorted(tmp.rglob("*")):
    if f.is_file():
        destino = AQUI / f.relative_to(tmp)
        destino.parent.mkdir(exist_ok=True)
        os.replace(f, destino)
shutil.rmtree(tmp, ignore_errors=True)
for viejo in AQUI.glob("*.glb"):                          # mallas de versiones anteriores
    if viejo.stem.split("_lod")[0] not in pz.inst:
        viejo.unlink()
print(f"hecho en {time.time() - t0:.0f} s, {len(avisos)} avisos")
