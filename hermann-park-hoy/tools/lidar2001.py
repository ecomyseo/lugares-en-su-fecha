"""Descarga del lidar HCFCD de Harris County (octubre y noviembre de 2001, NOAA Digital Coast 102)
solo las teselas COPC que tocan Hermann Park. Lee la cabecera de cada tesela (una petición corta)
para conocer su extensión.

Uso: python tools/lidar2001.py
"""
import json
import re
import struct
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import laspy
import requests
from pyproj import CRS, Transformer

B = 'https://noaa-nos-coastal-lidar-pds.s3.amazonaws.com'
RAIZ = Path(__file__).resolve().parents[1]
DESTINO = RAIZ / 'datos/base/originales/lidar2001'
BBOX = (-95.402, 29.705, -95.376, 29.727)

S = requests.Session()
S.headers['User-Agent'] = 'map-research/1.0'


def listar():
    claves, token = [], None
    while True:
        p = {'list-type': '2', 'prefix': 'laz/geoid18/102/'}
        if token:
            p['continuation-token'] = token
        x = S.get(B, params=p, timeout=120).text
        claves += re.findall(r'<Key>(.*?)</Key>', x)
        m = re.search(r'<NextContinuationToken>(.*?)</NextContinuationToken>', x)
        if not m:
            return claves
        token = m.group(1)


def extension(clave):
    h = S.get(f'{B}/{clave}', headers={'Range': 'bytes=0-374'}, timeout=120).content
    maxx, minx, maxy, miny = struct.unpack('<4d', h[179:211])
    return clave, minx, miny, maxx, maxy


def main():
    DESTINO.mkdir(parents=True, exist_ok=True)
    claves = listar()
    laz = [c for c in claves if c.endswith('.laz')]
    print('teselas:', len(laz), 'otros:', [c for c in claves if not c.endswith('.laz')])
    primera = DESTINO / 'muestra.copc.laz'
    primera.write_bytes(S.get(f'{B}/{laz[0]}', timeout=300).content)
    with laspy.open(primera) as f:
        crs = f.header.parse_crs()
    primera.unlink()
    print('CRS:', crs.name if crs else None)
    crs = crs or CRS.from_epsg(4269)
    if crs.is_compound:
        crs = crs.sub_crs_list[0]
    t = Transformer.from_crs(4326, crs, always_xy=True)
    xs, ys = zip(*(t.transform(a, b) for a in (BBOX[0], BBOX[2]) for b in (BBOX[1], BBOX[3])))
    with ThreadPoolExecutor(8) as ex:
        ext = list(ex.map(extension, laz))
    dentro = [e[0] for e in ext
              if e[1] <= max(xs) and e[3] >= min(xs) and e[2] <= max(ys) and e[4] >= min(ys)]
    print('en el parque:', len(dentro))
    for c in dentro:
        ruta = DESTINO / c.rsplit('/', 1)[-1]
        if not ruta.exists():
            ruta.write_bytes(S.get(f'{B}/{c}', timeout=600).content)
    (DESTINO / 'teselas.json').write_text(json.dumps([f'{B}/{c}' for c in dentro], indent=1))


if __name__ == '__main__':
    main()
