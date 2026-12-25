"""Pieza «kearny»: rehace todo de una vez.   nice -n 15 python -X utf8 salida/kearny/gen.py [nombres de mallas]"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from comunk import *  # noqa: E402,F403
import torres  # noqa: E402
import casas  # noqa: E402

pz = Pieza("kearny")
for f in (torres.hartford, torres.international, torres.bajo, torres.bank, torres.calle_1979, casas.pacific, casas.fireman, casas.vecinos):
    f(pz)
pz.guardar(rayos=24, solo=sys.argv[1:] or None)
