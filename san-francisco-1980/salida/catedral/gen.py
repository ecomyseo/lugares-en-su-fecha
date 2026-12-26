"""Rehace toda la pieza «catedral» de una vez:  nice -n 15 python -X utf8 salida/catedral/gen.py [--rapido]
Escribe en salida/catedral/_tmp y sustituye los ficheros al final."""
import os
import shutil
import sys
import time
from pathlib import Path

AQUI = Path(__file__).parent
sys.path.insert(0, str(AQUI))
import tex  # noqa: E402
import iglesia  # noqa: E402
from lib_cat import kit  # noqa: E402

t0 = time.time()
foto, media_p, media_v = tex.hacer()
pz = kit.Pieza("catedral")
pz.material("catedral_puertas", tipo="opaco", color="tex/puertas.png", color_vertice=True, lado_m=1.0, media=[1, 1, 1], rugosidad_v=.38, rugosidad=.38, metal=.45)
pz.propios["catedral_puertas"].pop("rugosidad_v")
pz.material("catedral_vidriera", tipo="opaco", color="tex/vidriera.png", color_vertice=True, lado_m=1.6, media=[1, 1, 1], rugosidad=.3, metal=0.0)
pz.material("catedral_dalle", tipo="opaco", color="tex/dalle.png", color_vertice=True, lado_m=.6, media=[.55, .55, .55], rugosidad=.22, metal=0.0)
iglesia.construir(pz, {"foto": foto, "lista": tex.PANELES}, tex.PUERTA, tex.TAM)
for extra in ("casas", "recinto", "terraza"):
    if (AQUI / f"{extra}.py").exists():
        __import__(extra).construir(pz)
import lib_cat  # noqa: E402
for m_ in pz.mallas:
    lib_cat.aligerar(m_)
pz.dir = AQUI / "_tmp"
pz.guardar(oclusion="--rapido" not in sys.argv, rayos=28, solo=[a for a in sys.argv[1:] if a != "--rapido"] or None)
for f in pz.dir.iterdir():
    os.replace(f, AQUI / f.name)
shutil.rmtree(pz.dir)
print(f"{time.time() - t0:.0f} s")
