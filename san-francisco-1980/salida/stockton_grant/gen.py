"""Rehace la pieza entera: python -X utf8 salida/stockton_grant/gen.py [--solo mod1,mod2] [--sin-oclusion]"""
import argparse
import importlib
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from base import *  # noqa: E402,F403

MODULOS = ["e720", "singchong", "singfat", "c600", "oeste", "grant", "quincy"]

ap = argparse.ArgumentParser()
ap.add_argument("--solo", default="")
ap.add_argument("--sin-oclusion", action="store_true")
ap.add_argument("--prueba", default="", help="carpeta de prueba en salida/ (para mirar sin tocar la buena)")
ar = ap.parse_args()
pz = Pieza("stockton_grant")
if ar.prueba:
    pz.dir = RAIZ / "salida" / ar.prueba
for nombre in MODULOS:
    if ar.solo and nombre not in ar.solo.split(","):
        continue
    if not (Path(__file__).parent / f"{nombre}.py").exists():
        print("falta", nombre)
        continue
    importlib.import_module(nombre).construir(pz)
pz.guardar(oclusion=not ar.sin_oclusion, rayos=28, dist=2.0)
