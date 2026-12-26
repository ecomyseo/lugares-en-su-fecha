"""python -X utf8 tools/orilla_arboles.py <carpeta> : árboles del juego a menos de 28 m del lago, numerados sobre las aéreas de 1983 y 1995, por lados.

Verde vivo: roble vivo · rojo: pino · naranja: ciprés · amarillo: sicómoro · celeste: liquidámbar · blanco: olmo, almez · violeta: robles caducos · gris: pacana, fresno · rosa: joven.
La línea azul es la orilla de 1981.
"""
import json
import sys
from pathlib import Path

import cv2
import numpy as np

R = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(R / 'tools'))
import geo  # noqa: E402

leer = lambda n: json.loads((R / n).read_text(encoding='utf-8'))
COL = {'vivo': (0, 220, 0), 'taed': (40, 40, 255), 'calv': (0, 140, 255), 'sico': (0, 255, 255), 'amba': (255, 220, 60), 'olmo': (255, 255, 255), 'nigr': (255, 60, 200), 'paca': (170, 170, 170), 'jove': (190, 160, 255)}
LADOS = {'noroeste': (-135, -35, -435, -350), 'noreste': (-10, 115, -455, -355), 'oeste': (-135, -35, -530, -430), 'este': (60, 160, -540, -430), 'sur': (-70, 95, -590, -500)}


def main(sal, e=9):
    q = geo.transformacion()
    r = q['res']
    lago = leer('datos/lago_1995.json')['elementos']
    L = np.array([geo.a_local(*c) for c in lago[leer('datos/suelo/aguas.json')['lago']['poligono']]['puntos']], np.float32)
    A = [a for a in leer('salida/arboles/especies.json')]
    A = [(i, a) for i, a in enumerate(A) if -cv2.pointPolygonTest(L, (a['x'], a['y']), True) < 28]
    fotos = [cv2.imread(str(R / f'datos/base/{n}.png')) for n in ('orto_1983', 'orto_1995')]
    for lado, (x0, x1, y0, y1) in LADOS.items():
        out = []
        for im in fotos:
            a = im[int((q['y1'] - y1) / r):int((q['y1'] - y0) / r), int((x0 - q['x0']) / r):int((x1 - q['x0']) / r)]
            a = cv2.resize(a, (int((x1 - x0) * e), int((y1 - y0) * e)), interpolation=cv2.INTER_CUBIC)
            a = cv2.convertScaleAbs(a, alpha=1.25)
            cv2.polylines(a, [np.round((L - [x0, y1]) * [e, -e]).astype(np.int32)], True, (255, 80, 0), 1, cv2.LINE_AA)
            for i, t in A:
                if x0 < t['x'] < x1 and y0 < t['y'] < y1:
                    p = (int((t['x'] - x0) * e), int((y1 - t['y']) * e))
                    c = COL[t['modelo'][:4]]
                    cv2.circle(a, p, int(max(1.5, t['alto_m'] * .3) * e), c, 1, cv2.LINE_AA)
                    cv2.putText(a, f"{i % 10000}", (p[0] - 14, p[1] + 4), 0, .38, c, 1, cv2.LINE_AA)
            out.append(a)
        cv2.imwrite(str(Path(sal) / f'orilla_{lado}.png'), np.hstack(out))
    print(len(A), 'árboles a menos de 28 m')
    for i, t in A:
        print(i, t['x'], t['y'], t['alto_m'], t['modelo'], t['especie'][:28], '|', t['prueba'][:32], '| orilla', round(-cv2.pointPolygonTest(L, (t['x'], t['y']), True), 1))


if __name__ == '__main__':
    main(sys.argv[1])
