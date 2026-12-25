"""Rehace la pieza entera: python -X utf8 salida/powell_stockton/gen.py [--solo mod1,mod2] [--sin-oclusion] [--prueba carpeta]"""
import argparse
import importlib
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from base import *  # noqa: E402,F403

MODULOS = ["uclub", "norte", "sur", "callejones"]

ap = argparse.ArgumentParser()
ap.add_argument("--solo", default="")
ap.add_argument("--sin-oclusion", action="store_true")
ap.add_argument("--prueba", default="")
ar = ap.parse_args()
pz = Pieza("powell_stockton")
final = pz.dir if not ar.prueba else RAIZ / "salida" / ar.prueba
final.mkdir(parents=True, exist_ok=True)
for nombre in MODULOS:
    if ar.solo and nombre not in ar.solo.split(","):
        continue
    if not (Path(__file__).parent / f"{nombre}.py").exists():
        print("falta", nombre)
        continue
    importlib.import_module(nombre).construir(pz)
# se escribe en una carpeta temporal y se sustituye fichero a fichero: la buena no queda nunca a medias
tmp = final / "_tmp"
tmp.mkdir(exist_ok=True)
if ar.solo:
    for f in ("instancias.json",):
        if (final / f).exists():
            shutil.copy(final / f, tmp / f)
pz.dir = tmp
pz.guardar(oclusion=not ar.sin_oclusion, rayos=24, dist=1.6, fuerza=.7, solo=[m.nombre for m in pz.mallas] if ar.solo else None)
for f in tmp.iterdir():
    f.replace(final / f.name)
tmp.rmdir()
