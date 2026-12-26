"""datos/edificios.json: todos los edificios del North End, sus muelles y Charlestown Navy Yard.

    python -X utf8 tools/edificios.py

Planta: MassGIS (roofprints). Año, plantas y dirección: parcelas de MassGIS. Altura: láser USGS 2013 (percentil 90 sobre el suelo).
Todo es de hoy y sirve para situar; «existia_1981» sale del año de la tasación y de datos/base/cambios_1981.json (con su prueba).
"""
import collections
import json
from pathlib import Path

import numpy as np
from shapely.geometry import Point, Polygon, shape
from shapely.ops import transform
from shapely.strtree import STRtree

import geo
from cota import cota

R = Path(__file__).resolve().parents[1]
B = R / 'datos/base'

# Contornos a mano sobre la aérea (metros locales)
BARRIO = Polygon([(-373, -112), (-312, -212), (-308, -396), (-281, -504), (-219, -573), (-119, -650), (-12, -712), (88, -750), (196, -781),
                  (300, -781), (550, -750), (550, -150), (388, 80), (-35, 65), (-219, 27), (-312, -73)])
# Tierra adentro de Commercial Street; lo que queda fuera (orilla y muelles) es de Olmsted
INTERIOR = Polygon([(-373, -112), (-360, -130), (-250, -97), (-150, -70), (-40, -75), (60, -112), (150, -190), (232, -270), (268, -380),
                    (268, -500), (245, -600), (205, -710), (196, -781), (88, -750), (-12, -712), (-119, -650), (-219, -573), (-281, -504),
                    (-308, -396), (-312, -212)])
NAVY = Polygon([(-400, 230), (500, 230), (500, 850), (-400, 850)])
HITOS = [  # (x, y, nombre): los que hace Clio; centros de OSM en metros locales
    (75, -542, 'Casa de Paul Revere'), (69, -530, 'Casa Pierce-Hichborn'), (55, -545, "Mariners' House"), (15, -257, 'Old North Church'),
    (154, -362, "St. Stephen's Church"), (28, -431, "St. Leonard's Church"), (125, -550, 'Sacred Heart Church'), (25, -286, 'Clough House'),
    (-32, -107, 'Casa de Ozias Goodwin'),
]


def a_loc(g):
    return transform(lambda x, y, z=None: geo.a_local(np.array(y), np.array(x)), g)


def leer(n):
    return json.loads((B / n).read_text(encoding='utf-8'))


OSM_HITOS = {"St. Leonard's Church": "St. Leonard's Church", 'Old Saint Stephens Church': "St. Stephen's Church",
             'Sacred Heart Catholic Church': 'Sacred Heart Church', 'Old North Church': 'Old North Church', 'Paul Revere House': 'Casa de Paul Revere',
             'Clough House': 'Clough House', 'Ozias Goodwin House': 'Casa de Ozias Goodwin'}


def contornos_hitos():
    r = []
    for e in leer('osm_hoy.json')['elements']:
        n = OSM_HITOS.get(e.get('tags', {}).get('name'))
        if n and 'building' in e['tags']:
            gs = [e['geometry']] if 'geometry' in e else [m['geometry'] for m in e.get('members', []) if m.get('role') == 'outer']
            for g in gs:
                if len(g) > 2:
                    r.append((Polygon([geo.a_local(p['lat'], p['lon']) for p in g]).buffer(0), n))
    return r


def nube():
    """Puntos del láser en metros locales (x, y, z, clase), solo primeros retornos o suelo/edificio."""
    f = B / 'laser_local.npz'
    if f.exists():
        d = np.load(f)
        return d['x'], d['y'], d['z']
    import laspy
    from pyproj import CRS, Transformer
    xs, ys, zs = [], [], []
    for l in sorted((B / 'originales/laser').glob('*.laz')):
        las = laspy.read(l)
        crs = las.header.parse_crs()
        if crs is None:                     # los de 2013 van sin CRS: NAD83 UTM 19N, metros
            crs = CRS.from_epsg(26919)
        h = crs.sub_crs_list[0] if crs.is_compound else crs
        x, y = np.asarray(las.x), np.asarray(las.y)
        x, y = Transformer.from_crs(h, geo._loc, always_xy=True).transform(x, y)
        m = (x > -800) & (x < 800) & (y > -1050) & (y < 950) & (np.asarray(las.return_number) == 1) \
            & ~np.isin(np.asarray(las.classification), (7, 18))
        xs.append(x[m].astype(np.float32))
        ys.append(y[m].astype(np.float32))
        zs.append(np.asarray(las.z)[m].astype(np.float32))
        print(l.name, int(m.sum()), h.name)
    x, y, z = map(np.concatenate, (xs, ys, zs))
    if len(list((B / "originales/laser").glob("*.laz"))) >= 7:
        np.savez_compressed(f, x=x, y=y, z=z)
    return x, y, z


def main():
    huellas = leer('huellas.geojson')['features']
    parcelas = leer('parcelas.geojson')['features']
    geos = [a_loc(shape(p['geometry'])) for p in parcelas]
    arbol = STRtree(geos)
    cambios = leer('cambios_1981.json') if (B / 'cambios_1981.json').exists() else {}
    hitos = [(Point(a, b), n) for a, b, n in HITOS if n in ('Casa Pierce-Hichborn', "Mariners' House")]
    contornos = contornos_hitos()

    x, y, z = nube()
    orden = np.argsort(x)
    x, y, z = x[orden], y[orden], z[orden]
    from shapely import contains_xy

    salida = []
    for f in huellas:
        g = a_loc(shape(f['geometry']))
        for pol in getattr(g, 'geoms', [g]):
            if pol.area < 12:
                continue
            c = pol.representative_point()
            if BARRIO.contains(c):
                zona = 'barrio'
            elif NAVY.contains(c):
                zona = 'astillero'
            else:
                continue
            dentro = [parcelas[i]['properties'] for i in arbol.query(c, predicate='intersects')]
            anos = [int(p['YEAR_BUILT']) for p in dentro if p.get('YEAR_BUILT') and 1600 < int(p['YEAR_BUILT']) < 2027]
            ano = collections.Counter(anos).most_common(1)[0][0] if anos else None
            pisos = [float(p['STORIES']) for p in dentro if p.get('STORIES') not in (None, '', ' ') and 0 < float(p['STORIES']) < 40]
            pisos = float(np.median(pisos)) if pisos else None
            dirs = [p for p in dentro if p.get('FULL_STR')]
            calle = dirs[0]['FULL_STR'].title() if dirs else None
            numero = str(dirs[0].get('ADDR_NUM') or '').strip() or None if dirs else None

            x0, y0, x1, y1 = pol.bounds
            i, j = np.searchsorted(x, x0), np.searchsorted(x, x1)
            m = (y[i:j] >= y0) & (y[i:j] <= y1)
            px, py, pz = x[i:j][m], y[i:j][m], z[i:j][m]
            chica = pol.buffer(-.5)
            m = contains_xy(chica if not chica.is_empty else pol, px, py)
            borde = np.array(pol.buffer(2.5).exterior.coords)
            zs = float(np.percentile(cota(borde[:, 0], borde[:, 1]), 15))
            zs = max(zs, 1.8)                       # sobre pilotes: la tarima del muelle, no el fondo
            alto, origen = None, None
            if m.sum() >= 4:
                h = float(np.percentile(pz[m], 85)) - zs
                if h > 2:
                    alto, origen = h, 'láser USGS 2013'
            if alto is None:
                alto, origen = (pisos or 2) * 3.2 + .6, 'plantas de la tasación' if pisos else 'supuesta'
            plantas = int(round(pisos)) if pisos else max(1, int(round((alto - .6) / 3.2)))

            nombre = next((n for o, n in contornos if o.contains(c)), None) or next((n for p, n in hitos if pol.distance(p) < 2.5), None)
            if zona == 'astillero':
                pieza = 'astillero'
            elif nombre:
                pieza = 'historicos'
            else:
                pieza = 'barrio' if INTERIOR.contains(c) else 'muelles'

            s = Polygon(pol.exterior).simplify(.25)
            coords = list(s.exterior.coords)[:-1]
            if not s.exterior.is_ccw:
                coords.reverse()
            existia, prueba = True, None
            if ano and ano > 1981:
                existia, prueba = False, f'tasación de Boston: año {ano}'
            elif ano:
                prueba = f'tasación de Boston: año {ano}; planta de hoy (MassGIS)'
            else:
                prueba = 'supuesto: sin año en la tasación'
            sid = f['properties']['STRUCT_ID']
            salida.append(dict(id=0, struct=sid, p=[[round(a, 2), round(b, 2)] for a, b in coords], z_suelo=round(zs, 2),
                               alto=round(alto, 1), alto_de=origen, plantas=plantas, calle=calle, numero=numero, ano=ano,
                               nombre=nombre, existia_1981=existia, prueba=prueba, pieza=pieza))
    # identificador estable: de norte a sur y de oeste a este
    salida.sort(key=lambda e: (-round(e['p'][0][1] / 50), e['p'][0][0], e['p'][0][1]))
    for n, e in enumerate(salida, 1):
        e['id'] = n
        cb = cambios.get(e['struct'])
        if cb:
            e.update(cb)
    salida += leer('extras.json') if (B / 'extras.json').exists() else []      # huellas que hoy no existen
    (R / 'datos/edificios.json').write_text(json.dumps(salida, ensure_ascii=False, separators=(',', ':')).replace('},{', '},\n{'), encoding='utf-8')
    c = collections.Counter((e['pieza'], e['existia_1981']) for e in salida)
    print(len(salida), 'edificios', dict(c))
    print('sin año', sum(e['ano'] is None for e in salida), 'altura de', collections.Counter(e['alto_de'] for e in salida))
    print('hitos', [(e['id'], e['nombre'], e['alto']) for e in salida if e['nombre']])


if __name__ == '__main__':
    main()
