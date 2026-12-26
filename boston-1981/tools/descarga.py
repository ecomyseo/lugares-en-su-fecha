"""Baja la base de hoy (solo sirve para situar): aérea MassGIS, huellas, parcelas, OSM, tasación de Boston y láser USGS.

    python -X utf8 tools/descarga.py [aerea|huellas|parcelas|osm|tasacion|laser ...]
"""
import io
import json
import math
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import requests

import geo

R = Path(__file__).resolve().parents[1]
B = R / 'datos/base'
ORIG = B / 'originales'
ORIG.mkdir(parents=True, exist_ok=True)
S = requests.Session()
S.headers['User-Agent'] = 'map-research/1.0'
CAJA = (-800.0, -1050.0, 800.0, 950.0)          # x0, y0, x1, y1 locales
T = 'https://tiles.arcgis.com/tiles/hGdibHYSPO59RG1h/arcgis/rest/services'
F = 'https://services1.arcgis.com/hGdibHYSPO59RG1h/arcgis/rest/services'


def caja_geo():
    la0, lo0 = geo.a_latlon(CAJA[0], CAJA[1])
    la1, lo1 = geo.a_latlon(CAJA[2], CAJA[3])
    return lo0, la0, lo1, la1


def pedir(url, **kw):
    for i in range(4):
        try:
            r = S.get(url, timeout=120, **kw)
            if r.status_code in (403, 401):
                raise SystemExit(f'{r.status_code} en {url}: no se rodea')
            r.raise_for_status()
            return r
        except requests.RequestException as e:
            if i == 3:
                raise
            print('reintento', e)
            time.sleep(3 * (i + 1))


def aerea(servicio='Massachusetts_Aerial_Imagery_2025', nombre='orto_2025', z=19, res=0.25):
    import cv2
    from pyproj import Transformer
    lo0, la0, lo1, la1 = caja_geo()

    def tesela(lon, lat):
        n = 2 ** z
        return (lon + 180) / 360 * n, (1 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2 * n

    tx0, ty0 = map(int, tesela(lo0 - .0005, la1 + .0005))
    tx1, ty1 = map(int, tesela(lo1 + .0005, la0 - .0005))
    mosaico = np.zeros(((ty1 - ty0 + 1) * 256, (tx1 - tx0 + 1) * 256, 3), np.uint8)
    carpeta = ORIG / nombre
    carpeta.mkdir(exist_ok=True)

    def una(c):
        x, y = c
        f = carpeta / f'{z}_{y}_{x}.jpg'
        if not f.exists():
            r = S.get(f'{T}/{servicio}/MapServer/tile/{z}/{y}/{x}', timeout=60)
            if r.status_code != 200:
                return c, None
            f.write_bytes(r.content)
        return c, cv2.imdecode(np.fromfile(f, np.uint8), cv2.IMREAD_COLOR)

    cs = [(x, y) for x in range(tx0, tx1 + 1) for y in range(ty0, ty1 + 1)]
    faltan = 0
    with ThreadPoolExecutor(6) as ex:
        for (x, y), im in ex.map(una, cs):
            if im is None:
                faltan += 1
                continue
            mosaico[(y - ty0) * 256:(y - ty0 + 1) * 256, (x - tx0) * 256:(x - tx0 + 1) * 256] = im
    # a metros locales
    w, h = int((CAJA[2] - CAJA[0]) / res), int((CAJA[3] - CAJA[1]) / res)
    xs = CAJA[0] + (np.arange(w) + .5) * res
    ys = CAJA[3] - (np.arange(h) + .5) * res
    paso = 40
    gx, gy = np.meshgrid(np.append(xs[::paso], xs[-1]), np.append(ys[::paso], ys[-1]))
    lat, lon = geo.a_latlon(gx, gy)
    mx, my = Transformer.from_crs(4326, 3857, always_xy=True).transform(lon, lat)
    mundo = 2 * math.pi * 6378137
    px = (mx + mundo / 2) / mundo * 2 ** z * 256 - tx0 * 256
    py = (mundo / 2 - my) / mundo * 2 ** z * 256 - ty0 * 256
    ii = np.interp(np.arange(w), np.append(np.arange(w)[::paso], w - 1), np.arange(gx.shape[1]))
    jj = np.interp(np.arange(h), np.append(np.arange(h)[::paso], h - 1), np.arange(gx.shape[0]))
    a, b = np.meshgrid(ii.astype(np.float32), jj.astype(np.float32))
    mapx = cv2.remap(px.astype(np.float32), a, b, cv2.INTER_LINEAR)
    mapy = cv2.remap(py.astype(np.float32), a, b, cv2.INTER_LINEAR)
    out = cv2.remap(mosaico, mapx - .5, mapy - .5, cv2.INTER_LINEAR)
    cv2.imwrite(str(B / f'{nombre}.jpg'), out, [cv2.IMWRITE_JPEG_QUALITY, 92])
    (B / f'{nombre}.json').write_text(json.dumps(dict(x0=CAJA[0], y1=CAJA[3], res=res, servicio=f'{T}/{servicio}')), encoding='utf-8')
    print(nombre, out.shape, 'teselas', len(cs), 'sin dato', faltan)


def arcgis(servicio, nombre):
    lo0, la0, lo1, la1 = caja_geo()
    todo, desde = [], 0
    while True:
        r = pedir(f'{F}/{servicio}/FeatureServer/0/query', params=dict(
            where='1=1', geometry=f'{lo0},{la0},{lo1},{la1}', geometryType='esriGeometryEnvelope', inSR=4326, outSR=4326,
            spatialRel='esriSpatialRelIntersects', outFields='*', f='geojson', resultOffset=desde, resultRecordCount=1000)).json()
        fs = r.get('features', [])
        todo += fs
        desde += len(fs)
        if not fs or not (r.get('exceededTransferLimit') or r.get('properties', {}).get('exceededTransferLimit')):
            break
    (B / f'{nombre}.geojson').write_text(json.dumps(dict(type='FeatureCollection', features=todo)), encoding='utf-8')
    print(nombre, len(todo), list(todo[0]['properties']) if todo else r)


def osm():
    lo0, la0, lo1, la1 = caja_geo()
    q = f'[out:json][timeout:120];(nwr({la0},{lo0},{la1},{lo1}););out body geom qt;'
    for u in ('https://overpass-api.de/api/interpreter', 'https://overpass.kumi.systems/api/interpreter'):
        r = S.post(u, data={'data': q}, timeout=180)
        if r.status_code == 200:
            (B / 'osm_hoy.json').write_bytes(r.content)
            print('osm', len(r.json()['elements']))
            return
        print(u, r.status_code, r.text[:200])


def tasacion():
    p = pedir('https://data.boston.gov/api/3/action/package_show', params=dict(id='property-assessment')).json()['result']
    u = next(r['url'] for r in p['resources'] if 'fy2026' in r['url'] and r['url'].endswith('.csv'))
    (ORIG / 'tasacion_fy2026.csv').write_bytes(pedir(u).content)
    print('tasación', (ORIG / 'tasacion_fy2026.csv').stat().st_size)


def laser():
    from pyproj import Transformer
    lo0, la0, lo1, la1 = caja_geo()
    r = pedir('https://tnmaccess.nationalmap.gov/api/v1/products', params=dict(
        bbox=f'{lo0},{la0},{lo1},{la1}', datasets='Lidar Point Cloud (LPC)', max=100)).json()
    d = ORIG / 'laser'
    d.mkdir(exist_ok=True)
    for i in r['items']:
        u = i['downloadURL']
        if 'New_England_CMGP_SANDY' not in u or '19TCG285' in u:
            continue
        f = d / u.rsplit('/', 1)[1]
        if not f.exists():
            f.write_bytes(pedir(u).content)
        print(f.name, f.stat().st_size)


if __name__ == '__main__':
    pasos = dict(aerea=aerea, huellas=lambda: arcgis('Building_Structures', 'huellas'),
                 parcelas=lambda: arcgis('Massachusetts_Property_Tax_Parcels', 'parcelas'), osm=osm, tasacion=tasacion, laser=laser)
    for n in sys.argv[1:] or pasos:
        pasos[n]()
