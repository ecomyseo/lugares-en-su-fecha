"""Escribe datos/edificios.json: las huellas de la CAJA de geo.py con altura y si existían en octubre de 1981.

Huellas: OpenStreetMap (hoy, solo para situar). Altura: nube de puntos USGS 2021 (percentil 90 de lo que no es suelo
dentro de la huella) y, donde falte la nube, la de OpenStreetMap. Uso: python -I edificios.py <carpeta_dl>
"""
import json
import sys
from pathlib import Path

import numpy as np
from matplotlib.path import Path as Poli

sys.path.insert(0, str(Path(__file__).parent))
from cota import cota
from geo import CAJA, E0, N0, Z0, a_local, area

RAIZ = Path(__file__).resolve().parents[1]
DL = Path(sys.argv[1])

# id de OSM -> (año, prueba). Posteriores a octubre de 1981 (o sin terminar entonces): no se construyen.
POSTERIORES = {
    328669529: (1983, 'Poydras Center, 650 Poydras, 1983 (en.wikipedia.org/wiki/Poydras_Center; OSM le pone el nombre del Blake)'),
    328669479: (1983, '400 Poydras Tower, 1983 (OSM start_date; en.wikipedia.org/wiki/400_Poydras_Tower)'),
    328669365: (1984, 'Le Méridien, 333 Poydras, 1984 (OSM start_date)'),
    302490090: (1982, 'Sheraton New Orleans, 1982 (OSM start_date)'),
    328669422: (1983, 'InterContinental, 444 St. Charles: 1983 o 1984 según fuentes'),
    328669397: (1985, 'Place St. Charles, 1985 (en.wikipedia.org/wiki/List_of_tallest_buildings_in_New_Orleans)'),
    328669284: (1984, 'Windsor Court Hotel, 1984 (lista de rascacielos de Nueva Orleans de Wikipedia)'),
    768315860: (1987, '909 Poydras (LL&E Tower), 1987 (en.wikipedia.org/wiki/First_Bank_and_Trust_Tower)'),
    328669321: (2010, '930 Poydras (supuesto: en.wikipedia.org/wiki/930_Poydras, sin año en la búsqueda)'),
}
# id -> (año, nombre, prueba) de los que sí estaban y tienen fecha
ANTERIORES = {
    328669303: (1853, 'Gallier Hall', 'en.wikipedia.org/wiki/Gallier_Hall'),
    328669305: (1915, 'Tribunal de Apelaciones del 5.º Circuito', 'obra terminada en 1915; patios visibles en la aérea de 1978'),
    328669307: (1939, 'F. Edward Hebert Federal Building', 'edificio federal de 1939'),
    328669349: (1969, 'Parc St. Charles (hoy The Blake), 500 St. Charles', 'fichas de hotel: 1969 o 1975; el nombre antiguo es supuesto'),
    328669404: (1972, 'One Shell Square', 'OSM start_date 1972'),
    328669390: (1980, 'Pan-American Life Center', 'OSM start_date 1980'),
}


def huellas():
    for e in json.load(open(DL / 'osm.json', encoding='utf-8'))['elements']:
        t = e.get('tags', {})
        if 'building' not in t:
            continue
        gs = [e['geometry']] if e['type'] == 'way' else [m['geometry'] for m in e['members']
                                                        if m.get('role') == 'outer' and 'geometry' in m]
        for k, g in enumerate(gs):
            p = np.array([a_local(q['lat'], q['lon']) for q in g])
            if len(p) < 4 or not np.allclose(p[0], p[-1]):
                continue
            p = p[:-1]
            c = p.mean(axis=0)
            if CAJA[0] <= c[0] <= CAJA[2] and CAJA[1] <= c[1] <= CAJA[3] and abs(area(p.tolist())) > 20:
                if area(p.tolist()) < 0:
                    p = p[::-1]
                yield e['id'], k, p, c, t


def nube():
    import laspy
    xyz = []
    for f in [*DL.glob('w*.laz'), Path('D:/dev/plaza-lafayette_dl/datos/lidar2021.laz')]:
        try:
            with laspy.open(f) as h:
                for t in h.chunk_iterator(2_000_000):
                    x, y = np.asarray(t.x) - E0, np.asarray(t.y) - N0
                    c = np.asarray(t.classification)
                    m = (np.abs(x) < 460) & (np.abs(y) < 460) & (c == 1)
                    xyz.append(np.column_stack((x[m], y[m], np.asarray(t.z)[m] - Z0)).astype(np.float32))
        except Exception as e:      # noqa: BLE001  una tesela a medio bajar no se usa
            print('sin usar', f.name, str(e)[:80])
    return np.concatenate(xyz)


P = nube()
P = P[np.argsort(P[:, 0])]
res = []
for ident, k, p, c, t in huellas():
    a, b = np.searchsorted(P[:, 0], [p[:, 0].min(), p[:, 0].max()])
    q = P[a:b]
    q = q[(q[:, 1] >= p[:, 1].min()) & (q[:, 1] <= p[:, 1].max())]
    q = q[Poli(p).contains_points(q[:, :2])] if len(q) else q
    z = float(min(cota(p[:, 0], p[:, 1])))
    alto, de = None, ''
    if len(q) > 40:
        alto, de = float(np.percentile(q[:, 2], 90)) - z, 'láser USGS 2021'
    if not alto or alto < 2.5:
        h = t.get('height')
        niveles = t.get('building:levels')
        if h:
            alto, de = float(h), 'OpenStreetMap height'
        elif niveles:
            alto, de = float(niveles) * 3.5, 'OpenStreetMap, plantas x 3,5 m'
        else:
            alto, de = 8.0, 'supuesto'
    ano, nombre, prueba, existia = None, t.get('name', ''), '', True
    if ident in POSTERIORES:
        ano, prueba = POSTERIORES[ident]
        existia = False
    elif ident in ANTERIORES:
        ano, nombre, prueba = ANTERIORES[ident]
    elif t.get('start_date', '')[:4].isdigit():
        ano = int(t['start_date'][:4])
        existia, prueba = ano <= 1981, 'OSM start_date (hoy, sin contrastar)'
    else:
        prueba = 'supuesto: huella de hoy sin fecha; falta comprobarla en fotos de 1976-1991'
    plantas = int(float(t['building:levels'])) if t.get('building:levels') else max(1, round(alto / 3.6))
    res.append({'id': f'osm{ident}' + (f'_{k}' if k else ''), 'p': np.round(p, 2).tolist(), 'z_suelo': round(z, 2),
                'alto': round(alto, 1), 'alto_de': de, 'plantas': plantas, 'calle': t.get('addr:street', ''),
                'numero': t.get('addr:housenumber', ''), 'ano': ano, 'existia_1981': existia, 'nombre': nombre,
                'prueba': prueba})
json.dump(res, open(RAIZ / 'datos' / 'edificios.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
con = [r for r in res if r['existia_1981']]
print('huellas', len(res), 'existían en 1981', len(con), 'con año', sum(r['ano'] is not None for r in con),
      'altura láser', sum(r['alto_de'].startswith('láser') for r in res))
for r in sorted(res, key=lambda r: -r['alto'])[:28]:
    print(r['id'], r['alto'], r['alto_de'][:5], r['ano'], r['existia_1981'], r['nombre'][:30],
          [round(float(v)) for v in np.mean(r['p'], axis=0)])
