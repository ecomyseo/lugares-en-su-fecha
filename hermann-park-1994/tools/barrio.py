"""Calles y aparcamientos de alrededor del parque (dentro del cuadro del suelo), confirmados en la ortofoto del 23/01/1995.

- Calles: eje de OpenStreetMap solo para situarlas; se pinta el tramo únicamente si la aérea de 1995 enseña firme en él.
- Aparcamientos y patios: manchas de firme de la aérea (datos/suelo/firme_1995.png) de más de 250 m2 que no son calle ni edificio.
Dentro del parque no pinta nada: ahí manda datos/suelo/calco_1995.json.
Lo llama tools/suelo_plano.py. Anota lo hecho en datos/suelo/barrio_1995.json.
"""
import json
import sys
from pathlib import Path

import cv2
import numpy as np

R = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(R / 'tools'))
from lamina import base  # noqa: E402
import suelo_1981  # noqa: E402

ANCHO = {'primary': 11, 'secondary': 10, 'tertiary': 10, 'residential': 8, 'unclassified': 8, 'service': 6, 'primary_link': 7, 'secondary_link': 7}


def parque(calco):
    """El contorno del parque por los ejes de las calles que lo cierran."""
    l = {x['id']: np.asarray(x['puntos'], float) for x in calco['lineas']}
    mac = l['macgregor_s'][l['macgregor_s'][:, 0] < 840]
    alm = l['almeda'][::-1]
    h = l['hermann_dr'][::-1]
    return np.concatenate([[[4, 300]], l['main_sur_b'][::-1], l['main_sur'], [[-480, -621]], l['cambridge'], l['macgregor_s_o'], mac, alm[alm[:, 1] < -540], h[h[:, 0] < 950]])


def pintar(t, calco, clases, px, linea, X0, Y1, E):
    ASFALTO, HORMIGON, HIERBAS = clases['asfalto'], clases['hormigon'], clases['hierbas']
    HH, W = t.shape
    X1, Y0 = X0 + W / E, Y1 - HH / E
    firme = cv2.imread(str(R / 'datos/suelo/firme_1995.png'), 0) == 255                       # 2 px/m, esquina (-1068, 600)
    libre = np.ones((HH, W), np.uint8)
    cv2.fillPoly(libre, [px(parque(calco))], 0, cv2.LINE_8, 4)
    ya = np.isin(t, (ASFALTO, HORMIGON, clases['senda'], clases['agua'], clases['canal']))
    libre[ya] = 0
    casas = np.zeros((HH, W), np.uint8)
    for e in json.loads((R / 'salida/entorno/edificios.json').read_text(encoding='utf-8'))['resto']:
        cv2.fillPoly(casas, [px(e['p'])], 1, cv2.LINE_8, 4)

    def hay(x, y):
        return firme[np.clip(((600 - y) * 2).astype(int), 0, firme.shape[0] - 1), np.clip(((x + 1068) * 2).astype(int), 0, firme.shape[1] - 1)]

    calles, hechas, no = np.zeros((HH, W), np.uint8), [], 0
    for d in json.loads((R / 'datos/base/vectores_hoy_local.json').read_text(encoding='utf-8'))['elementos']:
        g = d.get('tags', {})
        if d.get('capa') != 'highway' or g.get('highway') not in ANCHO or not d.get('linea') or g.get('tunnel') or g.get('layer', '0') > '0' or g.get('indoor'):
            continue
        q = np.asarray(d['linea'], float)[:, :2]
        s = np.r_[0, np.cumsum(np.hypot(*np.diff(q, axis=0).T))]
        if s[-1] < 12:
            continue
        s, u = np.unique(s, return_index=True)
        k = np.arange(0, s[-1] + 3, 4).clip(0, s[-1])
        q = np.c_[np.interp(k, s, q[u, 0]), np.interp(k, s, q[u, 1])]
        if not ((q[:, 0] > X0 - 20) & (q[:, 0] < X1 + 20) & (q[:, 1] > Y0 - 20) & (q[:, 1] < Y1 + 20)).any():
            continue
        # cuánto firme hay a menos de 3 m del eje; las copas y las sombras de las torres tapan parte de una calle, no de una entrada
        f = np.mean([np.any([hay(q[:, 0] + a, q[:, 1] + b) for a in (-1.5, 0, 1.5) for b in (-1.5, 0, 1.5)], axis=0)])
        if f < (.62 if g['highway'] == 'service' else .4):
            no += 1
            continue
        v = np.r_[False, suelo_1981.calle_1983(d['id'], q), False]
        for a, b in np.flatnonzero(v[1:] != v[:-1]).reshape(-1, 2):       # tramos seguidos que sí van
            if b - a > 1:
                linea(calles, q[a:b], ANCHO[g['highway']])
        hechas.append({'osm': d['id'], 'nombre': g.get('name'), 'clase': g['highway'], 'firme_1995': round(float(f), 2)})
    n0 = np.isin(t, HIERBAS) & (libre > 0)
    c = (calles > 0) & n0 & (casas == 0)
    t[c] = ASFALTO

    # manchas de firme: aparcamientos, patios de carga y explanadas
    sub = firme[int((600 - Y1) * 2):int((600 - Y0) * 2), int((X0 + 1068) * 2):int((X1 + 1068) * 2)].astype(np.uint8)
    el = lambda r: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))
    sub = cv2.morphologyEx(cv2.morphologyEx(sub, cv2.MORPH_CLOSE, el(5)), cv2.MORPH_OPEN, el(8))
    m = cv2.resize(sub, (W, HH), interpolation=cv2.INTER_NEAREST)
    m[(libre == 0) | (calles > 0) | (casas > 0)] = 0
    fuera = np.zeros((HH, W), np.uint8)
    for q in suelo_1981.QUITAR_FIRME:
        cv2.fillPoly(fuera, [px(q)], 1, cv2.LINE_8, 4)
    m[cv2.dilate(fuera, el(5 * E)) > 0] = 0
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, el(12))
    luz = base(X0, X1, Y0, Y1, 1).mean(2)
    zonas = []
    for q in cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0]:
        a = cv2.contourArea(q) / E ** 2
        if a < 250:
            continue
        q = cv2.approxPolyDP(q, 1.8 * E, True)                                                 # lados rectos, como los de un aparcamiento
        k = np.zeros((HH, W), np.uint8)
        cv2.fillPoly(k, [q], 1)
        chico = k[E // 2::E, E // 2::E] > 0
        clara = float(np.median(luz[:chico.shape[0], :chico.shape[1]][chico])) if chico.any() else 0
        t[(k > 0) & np.isin(t, HIERBAS) & (libre > 0) & (casas == 0)] = HORMIGON if clara > 165 else ASFALTO
        zonas.append({'m2': round(a), 'luz': round(clara), 'centro': [round(float(v), 1) for v in (X0 + q[:, 0, 0].mean() / E, Y1 - q[:, 0, 1].mean() / E)]})
    (R / 'datos/suelo/barrio_1995.json').write_text(json.dumps({'calles': hechas, 'zonas': zonas}, ensure_ascii=False, indent=1), encoding='utf-8')
    print(f'barrio: {len(hechas)} calles confirmadas en 1995 ({no} de hoy sin firme en la aérea, fuera), {len(zonas)} aparcamientos y patios')
