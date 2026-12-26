"""Pinta de una vez las láminas para revisar los cuadros de 50 m, repartidas en las 8 zonas del parque.

    python -X utf8 tools/laminas_zona.py [Z1 Z2 ...]

Cada lámina: 200 x 150 m (12 cuadros), 4 px/m, en cuatro partes con la misma rejilla de 50 m:
    arriba izquierda, el juego | arriba derecha, la aérea del 17/02/1983 (la que manda, por ser la más cercana a 1981)
    abajo izquierda, la aérea del 23/01/1995 | abajo derecha, diferencias (rojo: el juego tiene verde y la aérea no; azul: al revés) con los árboles del juego
Las dos aéreas son infrarrojas: la vegetación viva sale roja. Salen en datos/revision/laminas/<zona>_<nn>.jpg, con su lista en indice.json.
"""
import json
import math
import sys
from pathlib import Path

import cv2
import numpy as np

R = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(R / 'tools'))
import copa  # noqa: E402
import planta  # noqa: E402
from lamina import base  # noqa: E402

SAL = R / 'datos/revision/laminas'
ZONAS = {'Z1': (-500, 0, -100, 450), 'Z2': (0, 1050, -100, 450), 'Z3': (-500, -100, -700, -100), 'Z4': (-100, 250, -700, -100),
         'Z5': (250, 1050, -700, -100), 'Z6': (-500, 200, -1150, -700), 'Z7': (200, 1050, -1150, -700), 'Z8': (-500, 1050, -1700, -1150)}
ANCHO, ALTO, E = 200, 150, 4.0


def rejilla(im, x0, y1, titulo):
    x1, y0 = x0 + im.shape[1] / E, y1 - im.shape[0] / E
    for x in range(math.ceil(x0 / 50) * 50, int(x1) + 1, 50):
        cv2.line(im, (int((x - x0) * E), 0), (int((x - x0) * E), im.shape[0]), (0, 230, 255), 1)
        cv2.putText(im, str(x), (int((x - x0) * E) + 3, im.shape[0] - 5), 0, .45, (0, 0, 0), 3, cv2.LINE_AA)
        cv2.putText(im, str(x), (int((x - x0) * E) + 3, im.shape[0] - 5), 0, .45, (255, 255, 255), 1, cv2.LINE_AA)
    for y in range(math.ceil(y0 / 50) * 50, int(y1) + 1, 50):
        cv2.line(im, (0, int((y1 - y) * E)), (im.shape[1], int((y1 - y) * E)), (0, 230, 255), 1)
        cv2.putText(im, str(y), (3, int((y1 - y) * E) - 4), 0, .45, (0, 0, 0), 3, cv2.LINE_AA)
        cv2.putText(im, str(y), (3, int((y1 - y) * E) - 4), 0, .45, (255, 255, 255), 1, cv2.LINE_AA)
    cv2.putText(im, titulo, (im.shape[1] // 2 - 40, 18), 0, .6, (0, 0, 0), 4, cv2.LINE_AA)
    cv2.putText(im, titulo, (im.shape[1] // 2 - 40, 18), 0, .6, (255, 255, 255), 1, cv2.LINE_AA)
    return im


def main():
    SAL.mkdir(parents=True, exist_ok=True)
    p = np.load(planta.REV / 'planta.npz')
    p = {k: p[k] for k in ('im', 'cl')}
    cu = json.loads((planta.REV / 'cuadros.json').read_text(encoding='utf-8'))['cuadros']
    inst = json.loads((R / 'salida/arboles/instancias.json').read_text(encoding='utf-8'))['instancias']
    rad = copa.radios()
    arb = np.array([(q[0], q[1], rad.get(n, 1.0) * q[4] * .95) for n, l in inst.items() for q in l])
    f = SAL / 'indice.json'
    indice = json.loads(f.read_text(encoding='utf-8')) if f.exists() else {}
    for z in sys.argv[1:] or ZONAS:
        x0, x1, y0, y1 = ZONAS[z]
        lista, n = [], 0
        for yt in range(y1, y0, -ALTO):
            for xl in range(x0, x1, ANCHO):
                a, b, c, d = xl, min(xl + ANCHO, x1), max(yt - ALTO, y0), yt
                claves = [f'{x}_{y}' for x in range(a, b, 50) for y in range(c, d, 50) if f'{x}_{y}' in cu]
                if not claves:
                    continue
                juego, a95, dif = planta.comparar(p, a, b, c, d, E)
                a83 = base(a, b, c, d, E, 'orto_1983.png')
                for x, y, r in arb[(arb[:, 0] > a - 8) & (arb[:, 0] < b + 8) & (arb[:, 1] > c - 8) & (arb[:, 1] < d + 8)]:
                    cv2.circle(dif, (int((x - a) * E), int((d - y) * E)), max(1, int(r * E)), (90, 220, 90), 1, cv2.LINE_AA)
                cuatro = [rejilla(np.ascontiguousarray(i), a, d, t) for i, t in ((juego, 'JUEGO'), (a83, '1983'), (a95, '1995'), (dif, 'DIFERENCIAS'))]
                q = [np.pad(i, ((0, 6), (0, 6), (0, 0))) for i in cuatro]
                nombre = f'{z}_{n:02d}.jpg'
                cv2.imwrite(str(SAL / nombre), np.vstack([np.hstack(q[:2]), np.hstack(q[2:])]), [cv2.IMWRITE_JPEG_QUALITY, 88])
                lista.append({'lamina': str(SAL / nombre).replace('\\', '/'), 'x': [a, b], 'y': [c, d], 'cuadros': claves,
                              'peores': [k for k in claves if cu[k].get('sobra_verde', 0) + cu[k].get('falta_verde', 0) > .2]})
                n += 1
        indice[z] = lista
        f.write_text(json.dumps(indice, ensure_ascii=False, indent=1), encoding='utf-8')
        print(z, len(lista), 'láminas', sum(len(q['cuadros']) for q in lista), 'cuadros', flush=True)


if __name__ == '__main__':
    main()
