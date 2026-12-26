"""Suelo de hoy, paso 1: plano de tipos a 0,25 m y cotas a 0,5 m. Sustituye a suelo_plano.py en el parque actual.

    python -X utf8 tools/hoy_suelo.py [vista.png]
    -> datos/suelo/tipos.npz, altura.npz, bayou.json, aguas.json, datos/lago_1981.json (mismo formato, con las aguas de hoy), datos/base/terreno.npz

Trazado: OpenStreetMap (consulta del 24/12/2026). Lo que el mapa no dice (césped, tierra, firme sin dibujar) sale de la aérea NAIP de 2022.
Relieve: láser de 2001, posterior a la obra del lago; las dos colinas de los jardines del Centenario (2014) se levantan aparte.
"""
import json
import sys

import cv2
import numpy as np
from scipy.ndimage import gaussian_filter1d, map_coordinates

import geo
from mapa_hoy import R, foto, leer, piezas
from suelo_plano import (AGUA, ARENA, ASFALTO, BOSQUE, CANAL, CESPED, EDIFICIO, GREEN, HH, HORMIGON, NOMBRES, PLAZA, PRADERA, SENDA, TIERRA, W, X0, X1, Y0, Y1, E, linea, poli, px)

CARRIL = {'motorway': 3.7, 'motorway_link': 4.5, 'primary': 3.4, 'primary_link': 4.5, 'secondary': 3.4, 'secondary_link': 4.5, 'tertiary': 3.5, 'tertiary_link': 4.5, 'residential': 4, 'unclassified': 3.6, 'service': 5, 'track': 3}
CARRILES = {'motorway': 4, 'primary': 3, 'secondary': 2, 'tertiary': 2, 'residential': 2, 'unclassified': 2}
NIVEL = {1516138: ('lago', 11.40), 39148472: ('largo', 11.35), 251576438: ('golf_norte', 10.75), 251576436: ('golf_central', 10.72), 1431071329: ('barcas', 11.40)}
FUENTES = {293353943, 425467684, 1431338722, 106294907, 429789664, 1105058581}                # vasos pequeños: los hacen otras piezas o van como lámina baja


def numero(v, defecto):
    try:
        return float(str(v).split()[0].replace(',', '.').rstrip('m'))
    except (ValueError, IndexError):
        return defecto


def dentro(q, margen=0):
    return len(q) and q[:, 0].max() > X0 - margen and q[:, 0].min() < X1 + margen and q[:, 1].max() > Y0 - margen and q[:, 1].min() < Y1 + margen


def main():
    P = piezas()
    t = np.zeros((HH, W), np.uint8)
    # ---- lo que enseña la aérea de 2022
    rgb, ir = foto()
    M = np.float32([[1 / E / .5, 0, (X0 + 1068) / .5], [0, 1 / E / .5, (600 - Y1) / .5]])
    lleva = lambda a: cv2.warpAffine(a, M, (W, HH), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REPLICATE)
    c = lleva(rgb).astype(np.float32)
    n = lleva(ir).astype(np.float32)
    ndvi = cv2.GaussianBlur((n - c[..., 0]) / (n + c[..., 0] + 1), (0, 0), 2)
    gris = c.mean(-1)
    calido = cv2.GaussianBlur(c[..., 0] - c[..., 2], (0, 0), 3)
    pelado = (ndvi < .06).astype(np.uint8)
    pelado = cv2.morphologyEx(pelado, cv2.MORPH_OPEN, np.ones((7, 7), np.uint8))
    k, eti, est, _ = cv2.connectedComponentsWithStats(pelado, connectivity=4)
    grande = np.isin(eti, np.flatnonzero(est[:, 4] > 60 * E * E)) & (eti > 0)
    t[grande & (calido > 16)] = TIERRA
    firme_foto = grande & (calido <= 16) & (gris > 70)
    # arbolado cerrado: vegetación oscura y con textura
    tex = np.sqrt(np.maximum(cv2.blur(gris ** 2, (17, 17)) - cv2.blur(gris, (17, 17)) ** 2, 0))
    copa = ((ndvi > .12) & (gris < 92) & (tex > 6)).astype(np.float32)
    dens = cv2.resize(cv2.GaussianBlur(cv2.resize(copa, (W // 8, HH // 8), interpolation=cv2.INTER_AREA), (0, 0), 3.5), (W, HH))
    ruido = cv2.resize(np.random.default_rng(2022).random((HH // 24 + 2, W // 24 + 2), np.float32), (W, HH), interpolation=cv2.INTER_CUBIC)
    t[(dens + .3 * (ruido - .5) > .62) & (t == CESPED)] = BOSQUE

    def pinta(p, v):
        k = np.zeros((HH, W), np.uint8)
        for q in p['anillos']:
            poli(k, q)
        for q in p['huecos']:
            poli(k, q, 0)
        t[k > 0] = v

    U = [p for p in P if (len(p['linea']) and dentro(p['linea'])) or any(dentro(q) for q in p['anillos'])]
    de = lambda **q: [p for p in U if p['anillos'] and any(p['tags'].get(a) in b for a, b in q.items())]
    for p in de(landuse=('grass', 'recreation_ground'), leisure=('garden', 'pitch', 'dog_park')):
        k = np.zeros((HH, W), np.uint8)
        for q in p['anillos']:
            poli(k, q)
        t[(k > 0) & (t != BOSQUE)] = CESPED
    for p in de(natural=('scrub', 'shrubbery', 'wood', 'wetland'), landuse=('forest', 'flowerbed')):
        pinta(p, BOSQUE)
    for p in de(golf=('fairway', 'tee')):
        pinta(p, PRADERA)
    for p in de(golf=('green',)):
        pinta(p, GREEN)
    for p in de(golf=('bunker',), natural=('sand',)):
        pinta(p, ARENA)
    for p in de(leisure=('playground', 'fitness_station', 'outdoor_seating')):
        pinta(p, PLAZA)
    t[firme_foto & (t == CESPED)] = HORMIGON
    for p in de(amenity=('parking',)):
        if p['tags'].get('parking') not in ('multi-storey', 'underground'):
            pinta(p, ASFALTO)
    for p in de(highway=('pedestrian', 'footway', 'service'), man_made=('quay', 'pier'), railway=('platform',)):
        if p['tags'].get('area') == 'yes' or p['tags'].get('highway') == 'pedestrian' or 'highway' not in p['tags']:
            pinta(p, ASFALTO if p['tags'].get('highway') == 'service' else PLAZA)
    # ---- calles y sendas, de menos a más
    puentes = []
    for v, clases in ((SENDA, ('path', 'footway', 'cycleway', 'steps', 'pedestrian', 'track')), (ASFALTO, ('service', 'residential', 'unclassified', 'tertiary_link', 'tertiary', 'secondary_link', 'secondary', 'primary_link', 'primary', 'motorway_link', 'motorway'))):
        for clase in clases:
            for p in U:
                g = p['tags']
                if g.get('highway') != clase or len(p['linea']) < 2 or g.get('area') == 'yes' or g.get('tunnel') or g.get('indoor') == 'yes' or g.get('layer', '0').startswith('-'):
                    continue
                if clase == 'footway' and g.get('footway') == 'crossing':
                    continue
                if v == SENDA:
                    ancho = numero(g.get('width'), {'footway': 1.8 if g.get('footway') == 'sidewalk' else 2.6, 'path': 2.0, 'cycleway': 3.2, 'steps': 3.0, 'pedestrian': 5.0, 'track': 3.0}[clase])
                    s = g.get('surface', '')
                    vale = PLAZA if 'paving' in s or 'brick' in s else TIERRA if s in ('dirt', 'ground', 'gravel', 'fine_gravel', 'compacted', 'unpaved', 'woodchips') else SENDA
                else:
                    carriles = numero(g.get('lanes'), CARRILES.get(clase, 1) if g.get('oneway') != 'yes' or clase in ('motorway', 'primary') else max(1, CARRILES.get(clase, 1) - 1) + .6)
                    ancho = numero(g.get('width'), carriles * CARRIL[clase] + (3 if clase == 'motorway' else .6))
                    if clase == 'service':
                        ancho = {'parking_aisle': 6.2, 'driveway': 4.0}.get(g.get('service'), 5.6)
                    vale = ASFALTO
                if g.get('bridge') and clase.startswith('motorway'):
                    continue
                if g.get('bridge'):
                    puentes.append((p['linea'], ancho, vale))
                linea(t, p['linea'], ancho, vale)
    for p in U:
        if p['tags'].get('golf') == 'cartpath' and len(p['linea']) > 1:
            linea(t, p['linea'], 2.4, SENDA)

    # ---- edificios
    for p in de(building=tuple({q['tags']['building'] for q in U if 'building' in q['tags']})):
        if p['tags']['building'] not in ('roof', 'no') and p['tags'].get('layer', '0')[0] != '-':
            pinta(p, EDIFICIO)

    # ---- cotas a 0,5 m
    z = cv2.GaussianBlur(cv2.imread(str(R / 'datos/base/terreno.tif'), cv2.IMREAD_UNCHANGED), (0, 0), 1.6)
    h2, w2 = HH // 2, W // 2
    z = cv2.warpAffine(z, np.float32([[.5, 0, X0 + 1068 - .25], [0, .5, 600 - Y1 - .25]]), (w2, h2), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP).astype(np.float32)
    yy, xx = np.mgrid[0:h2, 0:w2]
    xx, yy = X0 + (xx + .5) * .5, Y1 - (yy + .5) * .5
    for x, y, r, alto in ((292, -3, 24, 9.1), (369, -145, 16, 2.6)):                   # The Mount: 30 pies, con senda en espiral; Pine Hill: alto supuesto
        d = np.hypot(xx - x, yy - y)
        base = float(np.median(z[(d > r) & (d < r + 6)]))
        k = np.clip((d - 3) / (r - 3), 0, 1)
        z = np.where(d < r, np.maximum(z, base + alto * (1 - k * k * (3 - 2 * k))), z)

    # ---- aguas de hoy
    aguas, elem, islas = {'_nota': 'Aguas de hoy: contorno de OpenStreetMap; niveles del lago y los estanques, del láser de 2001; los demás, la cota más baja de su orilla menos 0,25 m (supuesto).'}, {}, []
    for p in sorted(de(natural=('water',)), key=lambda p: p['id']):
        if p['id'] in FUENTES or p['tags'].get('water') == 'river' or p['tags'].get('water') == 'stream':
            continue
        q = max(p['anillos'], key=lambda a: cv2.contourArea(a.astype(np.float32)))
        if cv2.contourArea(q.astype(np.float32)) < 25 or not dentro(q, -5):
            continue
        nombre, nivel = NIVEL.get(p['id'], (f"agua_{p['id']}", None))
        if nivel is None:
            k = np.zeros((HH, W), np.uint8)
            poli(k, q)
            b = cv2.dilate(k, np.ones((13, 13), np.uint8)) - k
            nivel = round(float(np.percentile(z[cv2.resize(b, (w2, h2), interpolation=cv2.INTER_NEAREST) > 0], 15)) - .25, 2)
        aguas[nombre] = {'nivel': nivel, 'poligono': nombre}
        elem[nombre] = {'puntos': [[round(float(v), 8) for v in geo.a_latlon(*a)] for a in q], 'fuente': f"OpenStreetMap {p['id']}"}
        k = np.zeros((HH, W), np.uint8)
        poli(k, q)
        for h in p['huecos']:
            poli(k, h, 0)
            islas.append((h, nivel))
        t[(k > 0)] = AGUA
        d = cv2.resize(cv2.distanceTransform(k, cv2.DIST_L2, 5) / E, (w2, h2), interpolation=cv2.INTER_AREA)
        fuera = cv2.resize(cv2.distanceTransform(1 - k, cv2.DIST_L2, 5) / E, (w2, h2), interpolation=cv2.INTER_AREA)
        z = np.where(d > .3, nivel - .25 - np.minimum(d * .45, 1.25), z)
        borde = nivel + (.32 if nombre in ('lago', 'largo') else .15)
        cerca = np.clip(fuera / 5, 0, 1)
        z = np.where((d <= .3) & (fuera < 5), borde * (1 - cerca) + np.maximum(z, borde) * cerca, z)
    for q, nivel in islas:                                                    # islas: arboladas, un metro sobre el agua en el centro
        k = np.zeros((HH, W), np.uint8)
        poli(k, q)
        t[k > 0] = BOSQUE
        d = cv2.resize(cv2.distanceTransform(k, cv2.DIST_L2, 5) / E, (w2, h2), interpolation=cv2.INTER_AREA)
        z = np.where(d > .1, nivel + .2 + np.minimum(d * .16, .9), z)
    aguas['bayou'] = {'nivel': 2.2, 'poligono': None}
    (R / 'datos/suelo/aguas.json').write_text(json.dumps(aguas, ensure_ascii=False, indent=1), encoding='utf-8')
    (R / 'datos/lago_1981.json').write_text(json.dumps({'nota': 'Aguas de HOY (el nombre del fichero es el que leen los guiones comunes)', 'elementos': elem}, ensure_ascii=False), encoding='utf-8')
    for q, ancho, v in puentes:                                               # las pasarelas las hace otra pieza: bajo ellas, agua
        pass

    # ---- Brays Bayou, como en 1981: cauce medido
    q = np.asarray(json.loads((R / 'datos/suelo/bayou.json').read_text(encoding='utf-8'))['eje'], float)
    dist = np.full((HH, W), 255, np.uint8)
    cv2.polylines(dist, [px(q)], False, 0, 1, cv2.LINE_8, 4)
    dist = cv2.distanceTransform(dist, cv2.DIST_L2, 5) / E
    d2 = cv2.resize(dist, (w2, h2), interpolation=cv2.INTER_AREA)
    z = np.where(d2 < 18, np.minimum(z, np.where(d2 < 9, 1.3, 1.3 + (d2 - 9) * .55)), z)
    t[dist < 9 + .9 / .55] = AGUA
    t[(dist >= 9 + .9 / .55) & (dist < 16.5)] = CANAL
    z1 = cv2.resize(z.astype(np.float32), (W, HH), interpolation=cv2.INTER_LINEAR)
    t[(dist < 45) & (z1 < 9.0) & np.isin(t, (ASFALTO, HORMIGON))] = CESPED

    # ---- calzadas: rasante alisada
    z = z.astype(np.float32)
    cal = cv2.resize((t == ASFALTO).astype(np.float32), (w2, h2), interpolation=cv2.INTER_AREA)
    den = cv2.GaussianBlur(cal, (0, 0), 7)
    lisa = cv2.GaussianBlur(z * cal, (0, 0), 7) / np.maximum(den, 1e-3)
    p = cv2.GaussianBlur((cal > .5).astype(np.float32), (0, 0), 1.5)
    z = z * (1 - p) + np.where(den > .02, lisa, z) * p

    np.savez_compressed(R / 'datos/suelo/tipos.npz', t=t, x0=X0, y1=Y1, res=1 / E, nombres=NOMBRES)
    np.savez_compressed(R / 'datos/suelo/altura.npz', z=z.astype(np.float32), x0=X0, y1=Y1, res=.5)
    np.savez_compressed(R / 'datos/base/terreno.npz', a=z.astype(np.float32), x0=X0, y1=Y1, paso=.5)
    u, k = np.unique(t, return_counts=True)
    print({NOMBRES[i]: round(n / E / E) for i, n in zip(u, k)}, 'z', z.min(), z.max(), 'aguas', len(elem), 'islas', len(islas), 'puentes', len(puentes))
    col = np.array([[90, 150, 90], [90, 190, 120], [80, 230, 120], [60, 90, 70], [90, 130, 160], [170, 220, 235], [190, 200, 205], [215, 220, 222], [95, 95, 95], [170, 180, 200], [60, 60, 160], [150, 100, 40], [200, 200, 180]], np.uint8)
    v = cv2.resize(col[t], None, fx=.25, fy=.25, interpolation=cv2.INTER_AREA)
    cv2.imwrite(sys.argv[1] if len(sys.argv) > 1 else str(R / 'datos/suelo/tipos_vista.png'), v)


if __name__ == '__main__':
    main()
