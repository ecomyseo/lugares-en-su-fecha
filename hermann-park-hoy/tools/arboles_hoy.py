"""Árboles de hoy que no estaban en 1981: los enseña la tecla O encima del parque de la época (tools/lago_hoy.py los mete en web/lago_hoy.json).

Un árbol es nuevo si está identificado hoy en ese punto (iNaturalist, GPS de 10 m o menos) y el láser de 2001 no mide allí nada de más de 3 m:
veinte años después de 1981 seguía sin haber árbol. No están todos los de hoy, solo los que alguien ha identificado. La altura es supuesta.
"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

R = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(R / 'tools'))
import geo  # noqa: E402
from cota import cota  # noqa: E402

leer = lambda n: json.loads((R / n).read_text(encoding='utf-8'))
# género -> (modelo del juego, altura supuesta); los que no están son matas o palmitos
MODELO = {'Taxodium': ('calvo_b', 9), 'Pinus': ('taeda_b', 13), 'Quercus': ('nigra_b', 9), 'Platanus': ('sicomoro', 11), 'Ulmus': ('olmo_b', 9), 'Celtis': ('olmo_b', 9),
          'Liquidambar': ('ambar', 10), 'Acer': ('ambar', 8), 'Fraxinus': ('pacana', 10), 'Carya': ('pacana', 11), 'Magnolia': ('vivo_b', 8), 'Magnoliaceae': ('vivo_b', 8), 'Betula': ('olmo_b', 8),
          'Prunus': ('joven', 5), 'Lagerstroemia': ('joven', 5), 'Morus': ('joven', 6), 'Koelreuteria': ('joven', 6), 'Triadica': ('joven', 6), 'Juniperus': ('taeda_j', 7), 'Salix': ('olmo_b', 8),
          'Populus': ('olmo_b', 10), 'Pyrus': ('joven', 6), 'Cercis': ('joven', 5)}


def laser_2001():
    """(x, y, radio) -> cuántos rebotes de más de 3 m hubo en 2001 alrededor; None si no hay dato."""
    Image.MAX_IMAGE_PIXELS = None
    T = leer('datos/base/transformaciones.json')['orto_1995']                    # misma rejilla de 1 m que el terreno
    z, s = (np.array(Image.open(R / 'datos/base' / n)).astype(np.float32) for n in ('terreno.tif', 'superficie_2001.tif'))
    mal = ~np.isfinite(z) | (z < -50) | ~np.isfinite(s) | (s < -50)
    h = np.where(mal, 0, s - z)

    def mira(x, y, r):
        i, j = int(T['y1'] - y), int(x - T['x0'])
        k = int(np.ceil(r))
        v = (slice(max(0, i - k), i + k + 1), slice(max(0, j - k), j + k + 1))
        return None if not h[v].size or mal[v].mean() > .5 else int((h[v] > 3).sum())
    return mira


def nuevos():
    laser = laser_2001()
    sal, vistos = [], []
    A = leer('salida/arboles/especies.json')
    P = np.array([(a['x'], a['y']) for a in A])
    for o in sorted(leer('datos/base/especies_hoy.json'), key=lambda o: o['error_m'] or 99):
        g = o['especie'].split()[0]
        if o['oculta'] or not o['error_m'] or o['error_m'] > 10 or g not in MODELO:
            continue
        x, y = o['x'], o['y']
        if not (-470 < x < 980 and -1620 < y < 390):
            continue
        n = laser(x, y, max(3.0, o['error_m'] * .6))
        if n is None or n > 1 or np.hypot(P[:, 0] - x, P[:, 1] - y).min() < 5:
            continue
        if any(np.hypot(x - a, y - b) < (8 if g == q else 3) for a, b, q in vistos):        # el mismo árbol, anotado por varios
            continue
        vistos.append((x, y, g))
        m, alto = MODELO[g] if o['especie'] != 'Quercus virginiana' else ('vivo_b', 8)
        sal.append([x, y, round(float(cota(np.array([x]), np.array([y]))[0]), 2), m, alto, int(abs(x * 37 + y * 91)) % 360, o['especie']])
    return sal
