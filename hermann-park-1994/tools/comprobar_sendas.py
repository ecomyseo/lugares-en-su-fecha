"""Extremos de senda o calzada del calco de 1981 que mueren en el césped: no tocan otra línea, pavimento, edificio ni plaza.

    python -X utf8 tools/comprobar_sendas.py [x0 x1 y0 y1]     (después de tools/suelo_plano.py)

Lista los extremos sueltos dentro del rectángulo (por defecto, el norte del parque). Los de ACEPTADOS se han mirado en
datos/base/orto_1983 y mueren así o salen de la foto bajo el arbolado. Sale con error si aparece otro.
"""
import json
import sys
from pathlib import Path

import cv2
import numpy as np

R = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(R / 'tools'))
sys.dont_write_bytecode = True
import suelo_1981  # noqa: E402

ACEPTADOS = {       # (línea, 0 = principio, 1 = final): por qué se deja
    ('anillo_norte_1983', 0): 'sale del anillo, que no es una línea del calco',
    ('anillo_norte_1983', 1): 'en la aérea de 1983 la senda muere junto a la diagonal oscura (Z2b-07)',
}


def distancia(p, q):
    a, b = q[:-1], q[1:]
    t = np.clip(((p - a) * (b - a)).sum(1) / np.maximum(((b - a) ** 2).sum(1), 1e-9), 0, 1)
    return float(np.linalg.norm(p - a - (b - a) * t[:, None], axis=1).min())


def sueltos(x0, x1, y0, y1):
    calco = suelo_1981.calco_1981(json.loads((R / 'datos/suelo/calco_1995.json').read_text(encoding='utf-8')))
    D = np.load(R / 'datos/suelo/tipos.npz')
    T, X0, Y1, res = D['t'], float(D['x0']), float(D['y1']), float(D['res'])
    duro = np.isin(T, [i for i, n in enumerate(D['nombres']) if str(n) in ('asfalto', 'hormigon', 'senda', 'plaza', 'edificio')])
    lineas = [(l['id'], l['ancho'], np.asarray(l['puntos'], float)) for l in calco['lineas']]
    pavimentos = [np.asarray(z['poligono'], np.float32) for z in calco['zonas'] + calco['parterres'] + suelo_1981.APARCAMIENTOS
                  if z.get('clase') in ('asfalto', 'hormigon', 'senda')]
    sal = []
    for ident, ancho, q in lineas:
        for cual, orden in ((0, q), (1, q[::-1])):
            p = orden[0]
            if not (x0 < p[0] < x1 and y0 < p[1] < y1):
                continue
            if any(i != ident and distancia(p, o) < (ancho + a) / 2 + 1 for i, a, o in lineas):
                continue
            if any(cv2.pointPolygonTest(z, (float(p[0]), float(p[1])), True) > -2 for z in pavimentos) or np.hypot(*(p - (1.5, -3))) < 59:
                continue                                                # plaza, aparcamiento o la glorieta de Sam Houston
            atras = orden[min(int(np.searchsorted(np.cumsum(np.linalg.norm(np.diff(orden, axis=0), axis=1)), 4)) + 1, len(orden) - 1)]
            u = (p - atras) / max(np.linalg.norm(p - atras), 1e-9)
            sigue = [p + u * d for d in np.arange(ancho / 2 + 1, ancho / 2 + 4, .5)]
            if any(duro[int((Y1 - s[1]) / res), int((s[0] - X0) / res)] for s in sigue):
                continue
            sal.append((ident, cual, round(float(p[0]), 1), round(float(p[1]), 1)))
    return sal


if __name__ == '__main__':
    caja = [float(v) for v in sys.argv[1:5]] or [-300, 340, -340, 170]
    S = sueltos(*caja)
    nuevos = [s for s in S if (s[0], s[1]) not in ACEPTADOS]
    for s in S:
        print(*s, ACEPTADOS.get((s[0], s[1]), 'SUELTO'))
    print(f'{len(nuevos)} extremos sueltos sin revisar')
    sys.exit(1 if nuevos else 0)
