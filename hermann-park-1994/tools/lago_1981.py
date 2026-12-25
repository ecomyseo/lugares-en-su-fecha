"""Lago McGovern antes de la remodelación (estado de octubre de 1981), calcado sobre la aérea de 1981
que reproduce PBworks «The Secret» (no se guarda en el proyecto: derechos de terceros).

Uso: python -X utf8 tools/lago_1981.py
Genera datos/lago_1981.json. Los vértices están en píxeles del recorte de trabajo (z): aérea de
907 x 753 px ampliada al doble (b), recortada en (420, 520) y ampliada otra vez al doble.
Ajuste a metros locales con tres puntos comunes con datos/base/orto_1983 (obelisco, cúpula del
acuario y cruce del camino del noroeste): escala 0,256 m/px de b, norte arriba; residuo de unos 3 m.
"""
import json
from pathlib import Path

import numpy as np
from pyproj import Transformer

RAIZ = Path(__file__).resolve().parents[1]
T = json.loads((RAIZ / 'datos/base/transformaciones.json').read_text(encoding='utf-8'))
INVERSA = Transformer.from_crs(T['sistema']['proj4'], 'EPSG:4326', always_xy=True)


def local(p):
    b = np.asarray(p, float) / 2 + (420, 520)
    return np.column_stack([8.3 + (b[:, 0] - 950) * .256, -582 + (1438 - b[:, 1]) * .256])


# sentido de las agujas del reloj, desde la punta del brazo noroeste
LAGO = """290,190 340,160 410,150 450,200 470,280 478,330 482,420 492,500 505,560 530,605 570,640 620,660
690,665 760,655 815,630 845,590 862,520 868,440 872,370 870,310 890,250 930,222 990,215 1060,232
1120,262 1175,298 1215,335 1245,385 1275,450 1310,500 1350,570 1400,640 1440,690 1480,730 1515,765
1570,790 1630,790 1690,760 1740,730 1775,735 1775,800 1762,900 1750,1000 1748,1100 1735,1190
1700,1260 1660,1330 1600,1330 1555,1345 1500,1395 1430,1450 1360,1505 1280,1535 1180,1548
1050,1550 940,1545 860,1525 800,1515 755,1490 730,1450 700,1420 665,1360 620,1300 580,1230
530,1180 450,1160 380,1140 340,1100 320,1040 275,990 240,960 232,900 245,850 270,790 300,720
320,660 340,580 355,500 350,420 320,360 290,300"""

P = local([[float(v) for v in s.split(',')] for s in LAGO.split()])


def suave(p, paso=1.0):
    """Spline de Catmull-Rom cerrada, remuestreada cada `paso` metros."""
    q = []
    n = len(p)
    for i in range(n):
        a, b, c, d = (p[(i + k - 1) % n] for k in range(4))
        for t in np.linspace(0, 1, 12, endpoint=False):
            q.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    q = np.array(q + q[:1])
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(q, axis=0).T))]
    n = int(round(s[-1] / paso))
    t = np.arange(n) * s[-1] / n
    return np.column_stack([np.interp(t, s, q[:, 0]), np.interp(t, s, q[:, 1])])


def area(p):
    return abs(np.dot(p[:, 0], np.roll(p[:, 1], -1)) - np.dot(p[:, 1], np.roll(p[:, 0], -1))) / 2


if __name__ == '__main__':
    q = suave(P)
    lon, lat = INVERSA.transform(q[:, 0], q[:, 1])
    d = json.loads((RAIZ / 'datos/lago_1995.json').read_text(encoding='utf-8'))   # los estanques no cambian
    d.update(fecha_imagen='1981 (mes desconocido)',
             fuente='Aérea de 1981 reproducida en thesecret.pbworks.com, «Hermann Park History» (solo calco)',
             precision_m=4)
    d['elementos']['lago_mcgovern'] = {
        'cerrado': True, 'puntos': [[round(float(a), 7), round(float(o), 7)] for a, o in zip(lat, lon)],
        'area_m2': round(float(area(q)))}
    (RAIZ / 'datos/lago_1981.json').write_text(json.dumps(d, ensure_ascii=False), encoding='utf-8')
    print(len(q), 'puntos', round(area(q)), 'm2', q.min(0).round(1), q.max(0).round(1))
