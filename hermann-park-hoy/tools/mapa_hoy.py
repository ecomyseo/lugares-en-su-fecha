"""OpenStreetMap de hoy (ODbL) y la aérea NAIP de 2022, en metros del parque. Lo usan suelo_plano.py, edificios_hoy.py y arboles_hoy_todos.py.

    from mapa_hoy import piezas, foto
    piezas() -> [{id, tags, linea [[x, y]], anillos [[[x, y]]], huecos}]        foto() -> (color, infrarrojo)   0,5 m por píxel, x0 -1068, y1 600
"""
import json
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image

import geo

R = Path(__file__).resolve().parents[1]
leer = lambda n: json.loads((R / n).read_text(encoding='utf-8'))
Image.MAX_IMAGE_PIXELS = None


def cerrar(tramos):
    """Une tramos en anillos cerrados; lo que no cierra se descarta."""
    g, sal = [list(map(tuple, t)) for t in tramos if len(t) > 1], []
    while g:
        a = g.pop()
        while a[0] != a[-1]:
            k = next((i for i, q in enumerate(g) if a[-1] in (q[0], q[-1])), None)
            if k is None:
                break
            q = g.pop(k)
            a += (q if q[0] == a[-1] else q[::-1])[1:]
        if a[0] == a[-1] and len(a) > 3:
            sal.append(np.array(a[:-1], float))
    return sal


@lru_cache(1)
def piezas():
    todo = {}
    for f in ('osm_hoy', 'osm_museo_norte', 'lago_osm_actual'):
        for e in leer(f'datos/base/{f}.json')['elements']:
            todo[e['type'], e['id']] = {**todo.get((e['type'], e['id']), {}), **e}
    loc = lambda g: [tuple(round(float(v), 3) for v in geo.a_local(p['lat'], p['lon'])) for p in g if p]
    sal = []
    for (tipo, n), e in todo.items():
        t = e.get('tags', {})
        if tipo == 'way' and e.get('geometry'):
            q = loc(e['geometry'])
            sal.append({'id': n, 'tags': t, 'linea': np.array(q, float), 'anillos': [np.array(q[:-1], float)] if q[0] == q[-1] and len(q) > 3 else [], 'huecos': []})
        elif tipo == 'relation' and t and t.get('type') in ('multipolygon', None):
            m = [x for x in e.get('members', []) if x.get('geometry')]
            sal.append({'id': n, 'tags': t, 'linea': np.zeros((0, 2)), 'anillos': cerrar([loc(x['geometry']) for x in m if x.get('role') != 'inner']), 'huecos': cerrar([loc(x['geometry']) for x in m if x.get('role') == 'inner'])})
        elif tipo == 'node' and t:
            x, y = geo.a_local(e['lat'], e['lon'])
            sal.append({'id': n, 'tags': t, 'linea': np.zeros((0, 2)), 'anillos': [], 'huecos': [], 'punto': (float(x), float(y))})
    return sal


@lru_cache(1)
def foto():
    b = R / 'datos/base'
    return np.asarray(Image.open(b / 'orto_2022.png')), np.asarray(Image.open(b / 'orto_2022_ir.png'))
