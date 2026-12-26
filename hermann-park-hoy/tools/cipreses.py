"""Especie de los árboles que en la ortofoto de enero de 1995 salen sin hoja. La llama salida/arboles/colocar.py: asigna(P, alto2001, sin).

Antes iban todos como «olmo, pacana o roble de agua», sin prueba. Aquí cada uno se cruza con los ejemplares identificados hoy en el
parque (datos/base/especies_hoy.json, iNaturalist, tools/especies_hoy.py):
- «ejemplar»: hay uno identificado en el mismo sitio (hasta el error de su GPS más 3 m) y en 2001 el árbol ya medía lo bastante para ser el mismo;
- «zona»: especie sacada por sorteo entre las caducas identificadas alrededor (el peso cae con la distancia).
Ni una ni otra es una foto de 1981: es una deducción y así consta en especies.json.

    python -X utf8 tools/cipreses.py lámina.png     # los cipreses colocados, sobre las aéreas de 1983 y 1995
"""
import json
import sys
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree

R = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(R / 'tools'))
import geo  # noqa: E402

leer = lambda n: json.loads((R / n).read_text(encoding='utf-8'))
CIPRES = 'Taxodium distichum'
CADUCAS = (CIPRES, 'Ulmus crassifolia', 'Ulmus americana', 'Carya illinoinensis', 'Celtis laevigata', 'Platanus occidentalis', 'Liquidambar styraciflua', 'Quercus stellata', 'Quercus nigra',
           'Quercus phellos', 'Fraxinus pennsylvanica', 'Quercus shumardii')
GENERO = {'Taxodium': CIPRES, 'Platanus': 'Platanus occidentalis', 'Fraxinus': 'Fraxinus pennsylvanica', 'Carya': 'Carya illinoinensis'}
# con qué modelo se dibuja cada una: las que no tienen el suyo van con el más parecido
FAMILIA = {CIPRES: 'calvo', 'Ulmus crassifolia': 'olmo', 'Ulmus americana': 'olmo', 'Celtis laevigata': 'olmo', 'Carya illinoinensis': 'pacana', 'Fraxinus pennsylvanica': 'pacana', 'Platanus occidentalis': 'sicomoro',
           'Liquidambar styraciflua': 'ambar', 'Quercus stellata': 'nigra', 'Quercus nigra': 'nigra', 'Quercus phellos': 'nigra', 'Quercus shumardii': 'nigra'}
ALTO_MIN = 7.0                       # en 2001; un ciprés de 7 m tenía ya más de quince años


def azar(semilla, p):
    """Sorteo atado al sitio del árbol: añadir o quitar otros no le cambia la especie, el modelo ni el giro."""
    return np.random.default_rng([semilla, round((p[0] + 5000) * 10), round((p[1] + 5000) * 10)])


def observadas():
    o = [(q['x'], q['y'], q['error_m'], GENERO.get(q['especie'], q['especie'])) for q in leer('datos/base/especies_hoy.json') if not q['oculta'] and q['error_m'] and q['error_m'] <= 20]
    o = [q for q in o if q[3] in CADUCAS]
    return np.array([q[:2] for q in o]), np.array([q[2] for q in o]), np.array([q[3] for q in o])


def asigna(P, alto, sin):
    """P (n, 2), alto en 2001 y máscara de los que no tenían hoja en enero -> {i: (especie, 'ejemplar' | 'zona')}."""
    O, E, N = observadas()
    I = np.nonzero(sin)[0]
    T = cKDTree(P[I])
    sal = {}
    for k in np.argsort(E):                          # primero el GPS más fino
        for j in sorted(T.query_ball_point(O[k], max(5, E[k] + 3)), key=lambda j: np.hypot(*(P[I[j]] - O[k]))):
            if I[j] not in sal and alto[I[j]] >= ALTO_MIN:
                sal[int(I[j])] = (str(N[k]), 'ejemplar')
                break
    dist = np.hypot(P[I, None, 0] - O[None, :, 0], P[I, None, 1] - O[None, :, 1])
    w = np.exp(-dist / 70)
    Q = np.stack([w[:, N == n].sum(1) + .02 * (N == n).mean() for n in CADUCAS], 1)
    # el ciprés se anota mucho por sus raíces y su color, y bastantes de los de hoy son posteriores a las obras del lago: lejos del agua cuenta poco
    # y en la aérea oblicua de 1982 las copas de la orilla son redondas: ningún ciprés por sorteo, solo donde hay prueba propia (datos/arboles_orilla_1983.json)
    Q[:, 0] = 0
    Q /= Q.sum(1, keepdims=True)
    for j, i in enumerate(I):
        u = azar(1981, P[i]).random()
        if int(i) not in sal:
            sal[int(i)] = (CADUCAS[min(len(CADUCAS) - 1, int(np.searchsorted(np.cumsum(Q[j]), u)))], 'zona')
    return sal


def lamina(fich, x0=-170, x1=170, y0=-590, y1=-340, e=4):
    import cv2
    q = leer('datos/base/transformaciones.json')['orto_1995']
    r, out = q['res'], []
    O, E, N = observadas()
    A = [a for a in leer('salida/arboles/especies.json') if a['especie'].startswith(CIPRES)]
    for n in ('orto_1983', 'orto_1995'):
        im = cv2.imread(str(R / f'datos/base/{n}.png'))
        a = im[int((q['y1'] - y1) / r):int((q['y1'] - y0) / r), int((x0 - q['x0']) / r):int((x1 - q['x0']) / r)]
        a = cv2.resize(a, (int((x1 - x0) * e), int((y1 - y0) * e)), interpolation=cv2.INTER_CUBIC)
        for p, er in zip(O[N == CIPRES], E[N == CIPRES]):
            cv2.circle(a, (int((p[0] - x0) * e), int((y1 - p[1]) * e)), int(max(3, er) * e), (0, 255, 255), 1, cv2.LINE_AA)
        for f in A:
            cv2.circle(a, (int((f['x'] - x0) * e), int((y1 - f['y']) * e)), 6, (0, 255, 0) if 'mismo sitio' in f['prueba'] else (255, 128, 0), 2, cv2.LINE_AA)
        out.append(a)
    cv2.imwrite(fich, np.vstack(out))


if __name__ == '__main__':
    lamina(sys.argv[1])
