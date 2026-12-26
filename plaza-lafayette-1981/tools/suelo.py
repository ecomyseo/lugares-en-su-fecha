"""Plano del suelo de 1981: datos/suelo/poligonos.json (cada tipo sin solaparse) y datos/suelo/tipos.npz (cada 0,5 m).

Uso: python -I suelo.py <carpeta_dl>
Cerca de la plaza (±135 m) la calzada, el ladrillo, el césped, la tierra, las sendas y los parterres salen del plano medido
del proyecto viejo (solo para situar); fuera, de los ejes de OpenStreetMap.
"""
import json
import sys
from pathlib import Path

import numpy as np
import shapely
from matplotlib.path import Path as Poli
from shapely.geometry import LineString, Point, Polygon, box, mapping
from shapely.ops import unary_union

sys.path.insert(0, str(Path(__file__).parent))
from geo import CAJA, a_local

RAIZ = Path(__file__).resolve().parents[1]
DL = Path(sys.argv[1])
NOMBRES = ['cesped', 'tierra', 'senda', 'hormigon', 'ladrillo', 'asfalto', 'edificio', 'parterre', 'via']
PLANO = json.load(open('D:/dev/plaza-lafayette/datos/plano_plaza.json', encoding='utf-8'))
EDIF = json.load(open(RAIZ / 'datos' / 'edificios.json', encoding='utf-8'))
OSM = json.load(open(DL / 'osm.json', encoding='utf-8'))['elements']


def une(lista):
    """Une polígonos [(exterior, huecos)]."""
    return unary_union([shapely.make_valid(Polygon(e, h)) for e, h in lista if len(e) > 2])


def linea(e):
    return LineString([a_local(q['lat'], q['lon']) for q in e['geometry']])


caja = box(*CAJA)
medido = box(-135, -135, 135, 135)
obra = PLANO['obra']

# calzada: borde oficial cerca; fuera, ejes con su ancho por carriles (3,2 m cada uno más 2 m de aparcamiento)
ejes = []
for e in OSM:
    t = e.get('tags', {})
    if t.get('highway') in ('motorway', 'trunk', 'primary', 'secondary', 'tertiary', 'residential', 'unclassified',
                            'motorway_link', 'primary_link', 'secondary_link') and t.get('bridge') != 'yes':
        carriles = int(t.get('lanes', 2) if str(t.get('lanes', 2)).isdigit() else 2)
        ejes.append(linea(e).buffer((carriles * 3.2 + 2) / 2, cap_style='square', join_style='mitre'))
lejos = unary_union(ejes).intersection(caja).difference(medido)
cerca = medido.difference(une(obra['manzanas']))
vias = [linea(e) for e in OSM if e.get('tags', {}).get('railway') == 'tram'
        and e['tags'].get('name') == 'Saint Charles Streetcar']
corredor = unary_union([v.buffer(1.3, cap_style='flat') for v in vias]).intersection(caja)
asfalto = unary_union([lejos, cerca, corredor])      # los carriles van siempre sobre calzada

edificio = une([(r['p'], []) for r in EDIF if r['existia_1981']]).intersection(caja).difference(asfalto)

# vía del tranvía de St. Charles (sube por St. Charles Avenue; OpenStreetMap la sitúa, el recorrido es el de 1981)
via = unary_union([v.buffer(1.1, cap_style='flat') for v in vias]).intersection(asfalto)

# el parque: solo la manzana central
parque_m = max((Polygon(e, h) for e, h in obra['manzanas'] if Polygon(e).contains(Point(0, 0))), key=lambda p: p.area)
cesped = une(obra['cesped']).intersection(parque_m)
circulos = PLANO['circulos']
discos = unary_union([Point(c['x'], c['y']).buffer(c['radio_parterre'], 48) for c in circulos])
paseos = unary_union([une(obra['paseos'])] + [Point(c['x'], c['y']).buffer(c['radio_paseo'], 48) for c in circulos])
paseos = paseos.intersection(parque_m).difference(discos)
ladrillo = une(obra['ladrillo']).intersection(parque_m)          # solo la acera de la plaza (supuesto para 1981)
mata = unary_union([une(obra['parterres']).intersection(cesped), discos])
tierra = une(obra['tierra']).intersection(cesped)

capas, hecho = {}, Polygon()
for nombre, g in (('via', via), ('asfalto', asfalto), ('edificio', edificio), ('parterre', mata), ('senda', paseos),
                  ('ladrillo', ladrillo), ('tierra', tierra), ('cesped', cesped), ('hormigon', caja)):
    g = shapely.set_precision(shapely.make_valid(g.intersection(caja)), .01)
    capas[nombre] = shapely.set_precision(g.difference(hecho), .01)
    hecho = shapely.set_precision(unary_union([hecho, g]), .01)


def partes(g):
    for p in getattr(g, 'geoms', [g]):
        if p.geom_type == 'Polygon' and p.area > .05:
            yield p
        elif hasattr(p, 'geoms'):
            yield from partes(p)


res, n = .5, int((CAJA[2] - CAJA[0]) / .5)
x = CAJA[0] + (np.arange(n) + .5) * res
y = CAJA[3] - (np.arange(n) + .5) * res
t = np.full((n, n), NOMBRES.index('hormigon'), np.uint8)
for nombre, g in capas.items():
    for p in partes(g):
        x0, y0, x1, y1 = p.bounds
        j0, j1 = np.searchsorted(x, [x0, x1])
        i0, i1 = np.searchsorted(-y, [-y1, -y0])
        if j1 <= j0 or i1 <= i0:
            continue
        gx, gy = np.meshgrid(x[j0:j1], y[i0:i1])
        q = np.column_stack((gx.ravel(), gy.ravel()))
        m = Poli(np.asarray(p.exterior.coords)).contains_points(q)
        for h in p.interiors:
            m &= ~Poli(np.asarray(h.coords)).contains_points(q)
        t[i0:i1, j0:j1][m.reshape(gx.shape)] = NOMBRES.index(nombre)
np.savez_compressed(RAIZ / 'datos' / 'suelo' / 'tipos.npz', t=t, x0=CAJA[0], y1=CAJA[3], res=res,
                    nombres=np.array(NOMBRES))
json.dump({k: [mapping(p) for p in partes(g)] for k, g in capas.items()},
          open(RAIZ / 'datos' / 'suelo' / 'poligonos.json', 'w'))
for i, nombre in enumerate(NOMBRES):
    print(f'{nombre:9s} {int((t == i).sum()) * res * res:9.0f} m2')
print('vías', [[tuple(round(v) for v in c) for c in (vv.coords[0], vv.coords[-1])] for vv in vias])
