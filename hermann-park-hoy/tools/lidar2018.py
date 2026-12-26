"""Láser aéreo de 2018 (USGS 3DEP, dominio público) de Hermann Park, para las alturas de hoy de edificios y árboles.

    python -X utf8 tools/lidar2018.py [profundidad]     -> datos/base/superficie_2018.npz: alto (m sobre el suelo), clase, x0, y1, res 1 m

Lee el índice EPT y solo los cubos que tocan el recorte. Los cubos se guardan en datos/base/originales/lidar2018.
"""
import io
import json
import math
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import laspy
import numpy as np
import requests
from pyproj import Transformer

sys.path.insert(0, str(Path(__file__).parent))
import geo  # noqa: E402

R = Path(__file__).resolve().parents[1]
DES = R / 'datos/base/originales/lidar2018'
B = 'https://usgs-lidar-public.s3.us-west-2.amazonaws.com/'
S = requests.Session()
S.headers['User-Agent'] = 'map-research/1.0'
S.mount('https://', requests.adapters.HTTPAdapter(pool_maxsize=24, max_retries=4))


def main(tope):
    x0, y1, an, al = -1068., 600., 2517, 2439                       # el recorte entero, como la aérea y el terreno
    esq = [geo.a_latlon(x, y) for x in (x0, x0 + an) for y in (y1, y1 - al)]
    ida = Transformer.from_crs(4326, 3857, always_xy=True)
    xs, ys = zip(*(ida.transform(lon, lat) for lat, lon in esq))
    caja = min(xs), min(ys), max(xs), max(ys)
    for nom in ('TX_Coastal_B1_2018', 'TX_Coastal_B2_Z15_2018'):
        e = S.get(B + nom + '/ept.json', timeout=60).json()
        b = e['bounds']
        lado = b[3] - b[0]

        def toca(k):
            d, i, j, _ = map(int, k.split('-'))
            c = lado / 2 ** d
            return b[0] + i * c < caja[2] and b[0] + (i + 1) * c > caja[0] and b[1] + j * c < caja[3] and b[1] + (j + 1) * c > caja[1]
        nodos, cola = {}, ['0-0-0-0']
        while cola:
            with ThreadPoolExecutor(16) as ex:
                hs = list(ex.map(lambda k: S.get(f'{B}{nom}/ept-hierarchy/{k}.json', timeout=60).json(), cola))
            cola = []
            for h in hs:
                for k, n in h.items():
                    if int(k.split('-')[0]) <= tope and toca(k):
                        if n == -1:
                            cola.append(k)
                        elif n:
                            nodos[k] = n
        print(nom, len(nodos), 'cubos', sum(nodos.values()) / 1e6, 'M puntos', flush=True)
        if sum(nodos.values()) > 2e6:
            break
    else:
        sys.exit('ningún vuelo cubre el recorte')
    (DES / nom).mkdir(parents=True, exist_ok=True)

    def baja(k):
        f = DES / nom / f'{k}.laz'
        if not f.exists():
            r = S.get(f'{B}{nom}/ept-data/{k}.laz', timeout=120)
            r.raise_for_status()
            f.write_bytes(r.content)
        return f
    with ThreadPoolExecutor(16) as ex:
        fich = list(ex.map(baja, nodos))
    vuelta = Transformer.from_crs(3857, 4326, always_xy=True)
    # de web mercator a metros locales: afín exacta en un recorte tan pequeño (se comprueba)
    g = np.array([(x, y) for x in np.linspace(caja[0], caja[2], 6) for y in np.linspace(caja[1], caja[3], 6)])
    loc = np.array([geo.a_local(la, lo) for lo, la in zip(*vuelta.transform(g[:, 0], g[:, 1]))])
    c0 = g.mean(0)
    M = np.c_[g - c0, ((g - c0) ** 2) * 1e-3, np.ones(len(g))]
    K = np.linalg.lstsq(M, loc, rcond=None)[0]
    print('error de la conversión', np.abs(M @ K - loc).max(), 'm')
    arriba = np.full(al * an, -99., np.float32)
    clase = np.zeros(al * an, np.uint8)
    suma, cuantos = np.zeros(al * an), np.zeros(al * an, np.int32)
    n = 0

    def lee(f):
        las = laspy.read(io.BytesIO(f.read_bytes()))
        return np.asarray(las.x), np.asarray(las.y), np.asarray(las.z), np.asarray(las.classification)
    with ThreadPoolExecutor(3) as ex:
        for x, y, z, c in ex.map(lee, fich):
            q = np.c_[x, y] - c0
            p = np.c_[q, q ** 2 * 1e-3, np.ones(len(q))] @ K
            i, j = ((y1 - p[:, 1])).astype(int), ((p[:, 0] - x0)).astype(int)
            ok = (p[:, 1] < y1) & (p[:, 0] > x0) & (i < al) & (j < an) & ~np.isin(c, (7, 18)) & (z < 260)
            w, z, c = (i * an + j)[ok], z[ok], c[ok]
            o = np.argsort(z)
            w, z, c = w[o], z[o], c[o]
            u, k = np.unique(w[::-1], return_index=True)
            k = len(w) - 1 - k
            mejor = z[k] > arriba[u]
            arriba[u[mejor]], clase[u[mejor]] = z[k][mejor], c[k][mejor]
            s = c == 2
            np.add.at(suma, w[s], z[s])
            np.add.at(cuantos, w[s], 1)
            n += len(z)
    print(f'{n / 1e6:.1f} M puntos; celdas con dato {np.mean(arriba > -90):.3f}, con suelo {np.mean(cuantos > 0):.3f}; clases', np.unique(clase))
    suelo = np.where(cuantos > 0, suma / np.maximum(cuantos, 1), np.nan)
    np.savez_compressed(R / 'datos/base/superficie_2018.npz', arriba=arriba.reshape(al, an), clase=clase.reshape(al, an),
                        suelo=suelo.reshape(al, an).astype(np.float32), x0=x0, y1=y1, res=1.0)
    (DES / 'fuente.json').write_text(json.dumps({'vuelo': nom, 'fuente': B + nom + '/', 'licencia': 'dominio público (USGS 3DEP)'}, ensure_ascii=False), encoding='utf-8')


if __name__ == '__main__':
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 11)
