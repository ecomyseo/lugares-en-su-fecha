"""Dónde no puede quedar un tronco (rejilla de 1 m sobre la caja de datos/suelo/tipos.npz).

`mascara()` devuelve (firme, obra): firme = calzada, aparcamiento, senda, hormigón, plaza, agua, canal, green y arena del suelo de hoy;
obra = huellas de edificios (entorno y obras) y las cubiertas, a más de 2,2 m del suelo, de las mallas de entorno, museo, zoo, teatro
y monumentos.
"""
import json
import math
from pathlib import Path

import cv2
import numpy as np

import planta
from cota import cota

R = Path(__file__).resolve().parents[1]
X0, X1, Y0, Y1 = -500, 1010, -1660, 420
W, H = X1 - X0, Y1 - Y0
FIRME = ('agua', 'edificio', 'asfalto', 'canal', 'senda', 'hormigon', 'plaza', 'green', 'arena')


def leer(n):
    return json.loads((R / n).read_text(encoding='utf-8'))


def cubiertas(m):
    for pieza in ('entorno', 'museo', 'zoo', 'teatro', 'monumentos'):
        d = leer(f'salida/{pieza}/instancias.json').get('instancias', {})
        for malla, lista in d.items():
            g = next((q for q in (R / 'salida' / pieza / f'{malla}{s}.glb' for s in ('_lod1', '')) if q.exists()), None)
            if not g:
                continue
            prims = planta.glb(g)
            for q in lista:
                gi, e = math.radians(q[3] if len(q) > 3 else 0), q[4] if len(q) > 4 else 1
                e = np.array(e if isinstance(e, list) else (e, e, e))
                co, se = math.cos(gi), math.sin(gi)
                for p, _, ix, mat in prims:
                    if any(s in mat.lower() for s in ('malla', 'red_', 'reja', 'agua', 'cesped', 'arbol', 'hoja')):
                        continue
                    a = p * e
                    T = np.stack([a[:, 0] * co - a[:, 1] * se + q[0], a[:, 0] * se + a[:, 1] * co + q[1], a[:, 2] + q[2]], -1)[ix]
                    n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
                    plano = np.abs(n[:, 2]) > .5 * (np.linalg.norm(n, axis=1) + 1e-12)
                    T = T[plano]
                    if not len(T):
                        continue
                    c = T.mean(1)
                    T = T[c[:, 2] - cota(c[:, 0], c[:, 1]) > 2.2]
                    for t in np.round(np.stack([T[..., 0] - X0 - .5, Y1 - T[..., 1] - .5], -1) * 16).astype(np.int32):
                        cv2.fillConvexPoly(m, t, 1, cv2.LINE_8, 4)


def mascara():
    D = np.load(R / 'datos/suelo/tipos.npz')
    T, paso, NOM = D['t'], int(round(1 / float(D['res']))), [str(n) for n in D['nombres']]
    T1 = T[paso // 2::paso, paso // 2::paso][:H, :W]
    T1 = np.pad(T1, ((0, H - T1.shape[0]), (0, W - T1.shape[1])), mode='edge')
    firme = np.isin(T1, [NOM.index(n) for n in FIRME]).astype(np.uint8)
    obra = np.zeros((H, W), np.uint8)
    for e in [e for k in ('nombrados', 'resto') for e in leer('salida/entorno/edificios.json')[k]] + leer('datos/suelo/obras_1995.json')['huellas']:
        q = np.asarray(e['p'], float)
        cv2.fillPoly(obra, [np.round(np.c_[q[:, 0] - X0 - .5, Y1 - q[:, 1] - .5]).astype(np.int32)], 1)
    cubiertas(obra)
    return firme, obra
