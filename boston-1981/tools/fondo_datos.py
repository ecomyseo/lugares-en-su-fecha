"""Datos del centro de Boston (detrás de la Central Artery): huellas, año de tasación, altura láser y nombres de OSM.

    python -X utf8 tools/fondo_datos.py     -> datos/base/fondo.json
"""
import collections
import json
import sys
from pathlib import Path

import numpy as np
from shapely import contains_xy
from shapely.geometry import Point, Polygon, shape
from shapely.strtree import STRtree

R = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(R / 'tools'))
import descarga  # noqa: E402
import geo  # noqa: E402
from edificios import BARRIO, a_loc  # noqa: E402

B = R / 'datos/base'
CAJA = (-800.0, -1900.0, 600.0, -650.0)


CHARLESTOWN = (-800.0, 150.0, -400.0, 950.0)


def charlestown():
    """Casas de Charlestown entre la Navy Yard y el borde del mapa -> datos/base/charlestown.json (planta, alto sobre el suelo y año)."""
    from cota import cota
    descarga.CAJA = CHARLESTOWN
    if not (B / 'charlestown_huellas.geojson').exists():
        descarga.arcgis('Building_Structures', 'charlestown_huellas')
        descarga.arcgis('Massachusetts_Property_Tax_Parcels', 'charlestown_parcelas')
    par = json.loads((B / 'charlestown_parcelas.geojson').read_text(encoding='utf-8'))['features']
    arbol = STRtree([a_loc(shape(p['geometry'])) for p in par])
    ya = json.loads((R / 'datos/edificios.json').read_text(encoding='utf-8'))
    ya = ya if isinstance(ya, list) else ya['edificios']
    otros = STRtree([Polygon(e.get('xy') or e.get('planta') or e['p']).buffer(0) for e in ya])
    d = np.load(B / 'laser_local.npz')
    x, y, z = d['x'], d['y'], d['z']
    m = (x > CHARLESTOWN[0]) & (x < CHARLESTOWN[2]) & (y > CHARLESTOWN[1]) & (y < CHARLESTOWN[3])
    x, y, z = x[m], y[m], z[m]
    o = np.argsort(x)
    x, y, z = x[o], y[o], z[o]
    salida, fuera = [], 0
    for f in json.loads((B / 'charlestown_huellas.geojson').read_text(encoding='utf-8'))['features']:
        g = a_loc(shape(f['geometry']))
        for pol in getattr(g, 'geoms', [g]):
            c = pol.representative_point()
            if pol.area < 35 or not (CHARLESTOWN[0] < c.x < CHARLESTOWN[2] and CHARLESTOWN[1] < c.y < CHARLESTOWN[3]) or len(otros.query(c, predicate='intersects')):
                continue
            anos = [int(par[i]['properties']['YEAR_BUILT']) for i in arbol.query(c, predicate='intersects')
                    if par[i]['properties'].get('YEAR_BUILT') and 1600 < int(par[i]['properties']['YEAR_BUILT']) < 2027]
            ano = collections.Counter(anos).most_common(1)[0][0] if anos else None
            if ano and ano > 1981:
                fuera += 1
                continue
            x0, y0, x1, y1 = pol.bounds
            i, j = np.searchsorted(x, x0), np.searchsorted(x, x1)
            k = (y[i:j] >= y0) & (y[i:j] <= y1)
            k2 = contains_xy(pol, x[i:j][k], y[i:j][k])
            h = float(np.percentile(z[i:j][k][k2], 75)) - float(cota(c.x, c.y)) if k2.sum() >= 8 else 7.0
            s = Polygon(pol.exterior).simplify(.6)
            co = list(s.exterior.coords)[:-1]
            if not s.exterior.is_ccw:
                co.reverse()
            salida.append(dict(p=[[round(a, 1), round(b, 1)] for a, b in co], alto=round(min(max(h, 3.0), 22.0), 1), base=round(float(cota(c.x, c.y)), 2), ano=ano))
    (B / 'charlestown.json').write_text(json.dumps(salida), encoding='utf-8')
    print(len(salida), 'casas en Charlestown,', fuera, 'fuera por posteriores a 1981')


def main():
    charlestown()
    descarga.CAJA = CAJA
    if not (B / 'fondo_huellas.geojson').exists():
        descarga.arcgis('Building_Structures', 'fondo_huellas')
        descarga.arcgis('Massachusetts_Property_Tax_Parcels', 'fondo_parcelas')
    lo0, la0, lo1, la1 = descarga.caja_geo()
    if not (B / 'fondo_osm.json').exists():
        q = f'[out:json][timeout:120];(way["building"]["name"]({la0},{lo0},{la1},{lo1});relation["building"]["name"]({la0},{lo0},{la1},{lo1}););out tags geom;'
        r = descarga.S.post('https://overpass-api.de/api/interpreter', data={'data': q}, timeout=180)
        r.raise_for_status()
        (B / 'fondo_osm.json').write_bytes(r.content)
    nombres = []
    for e in json.loads((B / 'fondo_osm.json').read_text(encoding='utf-8'))['elements']:
        g = e.get('geometry') or max((m.get('geometry', []) for m in e.get('members', []) if m.get('role') == 'outer'), key=len, default=[])
        if len(g) > 3:
            nombres.append((Polygon([geo.a_local(p['lat'], p['lon']) for p in g]).buffer(0), e['tags']['name'], e['tags'].get('start_date')))
    parcelas = json.loads((B / 'fondo_parcelas.geojson').read_text(encoding='utf-8'))['features']
    arbol = STRtree([a_loc(shape(p['geometry'])) for p in parcelas])

    import laspy
    from pyproj import CRS, Transformer
    tr = Transformer.from_crs(CRS.from_epsg(26919), geo._loc, always_xy=True)
    xs, ys, zs = [], [], []
    for l in sorted((B / 'originales/laser').glob('*905.laz')) + sorted((B / 'originales/laser').glob('*920.laz')):
        las = laspy.read(l)
        x, y = tr.transform(np.asarray(las.x), np.asarray(las.y))
        m = (x > CAJA[0]) & (x < CAJA[2]) & (y > CAJA[1]) & (y < CAJA[3]) & (np.asarray(las.return_number) == 1) \
            & ~np.isin(np.asarray(las.classification), (7, 18))
        xs.append(x[m].astype(np.float32))
        ys.append(y[m].astype(np.float32))
        zs.append(np.asarray(las.z)[m].astype(np.float32))
    x, y, z = map(np.concatenate, (xs, ys, zs))
    o = np.argsort(x)
    x, y, z = x[o], y[o], z[o]

    salida = []
    for f in json.loads((B / 'fondo_huellas.geojson').read_text(encoding='utf-8'))['features']:
        g = a_loc(shape(f['geometry']))
        for pol in getattr(g, 'geoms', [g]):
            c = pol.representative_point()
            if pol.area < 80 or BARRIO.contains(c) or c.y > -650:
                continue
            dentro = [parcelas[i]['properties'] for i in arbol.query(c, predicate='intersects')]
            anos = [int(p['YEAR_BUILT']) for p in dentro if p.get('YEAR_BUILT') and 1600 < int(p['YEAR_BUILT']) < 2027]
            x0, y0, x1, y1 = pol.bounds
            i, j = np.searchsorted(x, x0), np.searchsorted(x, x1)
            m = (y[i:j] >= y0) & (y[i:j] <= y1)
            px, py, pz = x[i:j][m], y[i:j][m], z[i:j][m]
            m = contains_xy(pol, px, py)
            if m.sum() < 8:
                continue
            h = float(np.percentile(pz[m], 80)) - 3.0
            if h < 4:
                continue
            nom = [(n, s) for q, n, s in nombres if q.contains(c)]
            s = Polygon(pol.exterior).simplify(.8)
            co = list(s.exterior.coords)[:-1]
            if not s.exterior.is_ccw:
                co.reverse()
            salida.append(dict(p=[[round(a, 1), round(b, 1)] for a, b in co], alto=round(h, 1),
                               ano=collections.Counter(anos).most_common(1)[0][0] if anos else None,
                               nombre=nom[0][0] if nom else None, osm_ano=nom[0][1] if nom else None))
    (B / 'fondo.json').write_text(json.dumps(salida, ensure_ascii=False), encoding='utf-8')
    print(len(salida), 'edificios')
    for e in sorted(salida, key=lambda e: -e['alto']):
        if e['alto'] > 45:
            c = np.mean(e['p'], axis=0).round()
            print(e['alto'], e['ano'], e['nombre'], e['osm_ano'], c.tolist())


if __name__ == '__main__':
    main()
