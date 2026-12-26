"""Bordillo y muro del estanque Jones y del lago McGovern como están hoy: python -X utf8 salida/orillas/gen.py

El contorno es el de datos/lago_1981.json (aguas de hoy, OpenStreetMap) repartido cada 2 m. Deja salida/lago/orilla.json, que lee tools/suelo_malla.py
para llevar el suelo a ras de la coronación. Estanque: vaso con borde de piedra desde la obra de 2003 (TCLF). Lago: canto de hormigón, supuesto.
"""
import json
import sys
from pathlib import Path

import numpy as np

AQUI = Path(__file__).parent
R = AQUI.parents[1]
sys.path.insert(0, str(R / 'tools'))
sys.path.insert(0, str(R / 'blender'))
from kit import *  # noqa: E402,F403
import geo  # noqa: E402

V = np.array([0, 0, 1.0])
AGUAS = json.loads((R / 'datos/suelo/aguas.json').read_text(encoding='utf-8'))
ELE = json.loads((R / 'datos/lago_1981.json').read_text(encoding='utf-8'))['elementos']
# nombre: altura sobre el agua, ancho de la piedra, color de la piedra y del muro
BORDES = {'largo': (.32, .60, '#c9c1b1', '#a39b8c'), 'lago': (.30, .40, '#b8b3a8', '#96917f')}


def contorno(nombre, paso=2.0):
    """Contorno cerrado antihorario (la tierra, a la derecha de la marcha), repartido sin comerse las esquinas."""
    p = np.array([geo.a_local(*q) for q in ELE[nombre]['puntos']])
    if np.allclose(p[0], p[-1]):
        p = p[:-1]
    p = p if geo.area(p) > 0 else p[::-1]
    q = []
    for a, b in zip(p, np.roll(p, -1, 0)):
        n = max(1, int(round(np.linalg.norm(b - a) / paso)))
        q += [a + (b - a) * k / n for k in range(n)]
    return np.array(q)


def main():
    pz = Pieza('orillas')
    sale = {'estado': 'hoy', 'nota': 'contornos (x, y, cota de la coronación); el terreno llega a esa cota por fuera'}
    for nombre, (alto, ancho, piedra, muro) in BORDES.items():
        P, nivel = contorno(nombre), AGUAS[nombre]['nivel']
        z = nivel + alto
        sale['contorno_lago' if nombre == 'lago' else 'contorno_estanque_largo'] = [[round(float(x), 3), round(float(y), 3), round(z, 3)] for x, y in P]
        paso = 45
        for k in range(int(np.ceil(len(P) / paso))):
            idx = [(k * paso + j) % len(P) for j in range(min(paso, len(P) - k * paso) + 1)]
            m = pz.malla(f'orilla_hoy_{nombre}_{k:02d}')
            L = np.column_stack([P[idx], np.full(len(idx), z)])
            with m.en(0, 1):
                m.barrido(L, V, [(ancho + .02, -.40), (ancho, -.015), (ancho - .015, 0), (-.025, 0), (-.045, -.015), (-.045, -.12), (0, -.13)], 'c_piedra', piedra, cerrado=False, tapas=False, suave=35)
            with m.en(2):
                m.barrido(L, V, [(ancho, -.3), (ancho, 0), (-.04, 0), (-.04, -.13)], 'c_piedra', piedra, cerrado=False, tapas=False, suave=35)
            for a_, b_, c in ((-1.4, -.05, '#4b4d42'), (-.05, .06, '#6f6d5f'), (.06, alto - .12, muro)):
                m.cuad([[[*P[b], nivel + a_], [*P[a], nivel + a_], [*P[a], nivel + b_], [*P[b], nivel + b_]] for a, b in zip(idx[:-1], idx[1:])], 'c_hormigon', c)
    (R / 'salida/lago/orilla.json').write_text(json.dumps(sale, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
    pz.guardar(rayos=16, dist=1.0, fuerza=.7)
    print({n: len(contorno(n)) for n in BORDES})


if __name__ == '__main__':
    main()
