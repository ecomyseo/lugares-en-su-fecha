"""Foto aérea de cada escenario para la tecla V (src/mandos/aerea.js): la endereza al sistema del juego, la mejora y la corta en teselas.

    python -X utf8 fabrica/aerea/aerea.py <escenario> [foto ...]          escenarios: los de FOTOS
    -> <escenario>/web/aerea/aerea.json y <escenario>/web/aerea/<foto>/<nivel>/<i>_<j>.webp

Mejora: se remuestrea al doble con Lanczos, se quita el grano, se deshace el desenfoque (Richardson-Lucy) y se sube el contraste local.
Todo sale de los píxeles de la foto: no se usa ninguna red que invente detalle, porque la foto sirve de prueba.
"""
import importlib.util
import json
import math
import shutil
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import cv2
import numpy as np

cv2.setNumThreads(3)
D = Path('D:/dev')
RADIO = 6378137.0
LADO, BLOQUE, SOLAPE = 512, 1536, 96
CACHE = D / 'motor-web/fabrica/aerea/_teselas'


def geo_de(proyecto):
    esp = importlib.util.spec_from_file_location('geo_' + proyecto.replace('-', '_'), D / proyecto / 'tools/geo.py')
    m = importlib.util.module_from_spec(esp)
    sys.path.insert(0, str(D / proyecto / 'tools'))
    esp.loader.exec_module(m)
    sys.path.pop(0)
    return m


def lonlat(geo, x, y):
    """Metros del juego -> (lon, lat), sea cual sea la función del proyecto."""
    if hasattr(geo, 'a_grados'):
        return geo.a_grados(x, y)
    lat, lon = geo.a_latlon(x, y)
    return lon, lat


def mercator(lon, lat):
    return np.radians(lon) * RADIO, np.arcsinh(np.tan(np.radians(lat))) * RADIO


def teselas(geo, caja, plantilla, z, lado=256):
    """Mosaico de teselas web que cubre la caja: (imagen BGR, función x, y -> columna, fila)."""
    import requests
    n = 2 ** z
    m = 2 * math.pi * RADIO / n / lado

    def pixel(x, y):
        mx, my = mercator(*lonlat(geo, x, y))
        return (mx + math.pi * RADIO) / m, (math.pi * RADIO - my) / m

    xs, ys = np.array([caja[0], caja[2], caja[0], caja[2]]), np.array([caja[1], caja[1], caja[3], caja[3]])
    u, v = pixel(xs, ys)
    i0, i1, j0, j1 = int(u.min() // lado), int(u.max() // lado), int(v.min() // lado), int(v.max() // lado)
    dest = CACHE / f'{abs(hash_txt(plantilla))}_{z}'
    dest.mkdir(parents=True, exist_ok=True)
    s = requests.Session()
    s.headers['User-Agent'] = 'map-research/1.0'
    im = np.zeros(((j1 - j0 + 1) * lado, (i1 - i0 + 1) * lado, 3), np.uint8)

    def una(q):
        i, j = q
        f = dest / f'{i}_{j}.img'
        if not f.exists():
            r = s.get(plantilla.format(z=z, x=i, y=j), timeout=60)
            if r.status_code in (401, 403):
                raise SystemExit(f'{r.status_code}: no se rodea')
            f.write_bytes(r.content if r.ok else b'')
        b = f.read_bytes()
        t = cv2.imdecode(np.frombuffer(b, np.uint8), cv2.IMREAD_COLOR) if b else None
        if t is None:
            return 1
        im[(j - j0) * lado:(j - j0 + 1) * lado, (i - i0) * lado:(i - i0 + 1) * lado] = t
        return 0

    with ThreadPoolExecutor(6) as ex:
        faltan = sum(ex.map(una, [(i, j) for i in range(i0, i1 + 1) for j in range(j0, j1 + 1)]))
    print('  teselas', (i1 - i0 + 1) * (j1 - j0 + 1), 'sin datos', faltan)
    return im, lambda x, y: (np.subtract(pixel(x, y)[0], i0 * lado), np.subtract(pixel(x, y)[1], j0 * lado))


def hash_txt(t):
    import zlib
    return zlib.crc32(t.encode())


def leer(f):
    im = cv2.imdecode(np.fromfile(str(f), np.uint8), cv2.IMREAD_COLOR)
    assert im is not None, f
    return im


def foto_ny(proyecto, nombre):
    def abre(geo, caja):
        f = D / f'{proyecto}_dl'
        j = json.loads((f / f'{nombre}.json').read_text())

        def pixel(x, y):
            mx, my = mercator(*lonlat(geo, x, y))
            return (mx - j['mx0']) / j['mpp'], (j['my1'] - my) / j['mpp']
        return leer(f / f'{nombre}.png'), pixel
    return abre


def recta(fichero, x0, y1, px_m):
    """Foto ya puesta en metros del juego: esquina de arriba a la izquierda y píxeles por metro."""
    return lambda geo, caja: (leer(D / fichero), lambda x, y: ((np.asarray(x) - x0) * px_m, (y1 - np.asarray(y)) * px_m))


def natural(abre):
    """Película infrarroja (rojo = infrarrojo cercano, verde = rojo, azul = verde) a color natural aproximado."""
    def otra(geo, caja):
        im, pixel = abre(geo, caja)
        a = im.astype(np.float32)
        for k in range(3):                                  # las tres capas, con el mismo recorrido
            lo, hi = np.percentile(a[::9, ::9, k][im[::9, ::9].any(-1)], (1, 99))
            a[..., k] = np.clip((a[..., k] - lo) / (hi - lo), 0, 1)
        ir, r, g = a[..., 2], a[..., 1], a[..., 0]
        planta = np.clip((ir - r) * 1.6, 0, 1)              # lo vivo devuelve mucho infrarrojo
        s = np.stack([g * (.92 - .42 * planta), g * (1 - .10 * planta) + .10 * planta * ir, r * (1 - .12 * planta)], -1)
        return (np.clip(s, 0, 1) * 254 + 1).astype(np.uint8), pixel
    return otra


HOU = 'hermann-park-1994/datos/base/'
# id: (nombre, crédito, cómo se abre, metros por píxel de la foto, caja x0, y0, x1, y1)
FOTOS = {
    'hermann-park-1994': {
        '1983': ('17/02/1983', 'La más cercana a 1981 con el lago entero. Un metro por píxel; infrarroja, pasada a color natural.', natural(recta(HOU + 'orto_1983.png', -1068, 600, 1)), 1.0, (-600, -1700, 1100, 590)),
        '1995': ('23/01/1995', 'Ortofoto de enero de 1995, un metro por píxel; infrarroja, pasada a color natural.', natural(recta(HOU + 'orto_1995.png', -1068, 600, 1)), 1.0, (-600, -1700, 1100, 590)),
    },
    'hermann-park-hoy': {
        '2022': ('2022', 'NAIP, Departamento de Agricultura de EE. UU., dominio público.', recta(HOU + 'orto_2022.png', -1068, 600, 2), .5, (-600, -1700, 1100, 590)),
    },
    'verrazano-1980': {
        '1996': ('1996', 'Ortofoto de la ciudad de Nueva York, 23 cm por píxel: la pública más cercana a 1980 con detalle.', foto_ny('verrazano-1980', 'foto1996'), .2266, (-520, -520, 520, 520)),
    },
    'central-park-1981': {
        '1996': ('1996', 'Ortofoto de la ciudad de Nueva York, 23 cm por píxel: la pública más cercana a 1981 con detalle.', foto_ny('central-park-1981', 'foto1996'), .2261, (-560, -680, 640, 560)),
    },
    'san-francisco-1980': {
        '1993': ('1993', 'Ciudad de San Francisco (tile.sf.gov), 30 cm por píxel: la pública más cercana a 1980.',
                 lambda g, c: teselas(g, c, 'https://tile.sf.gov/api/tiles/h1993_pan30cm/{z}/{x}/{y}', 18, 512), .24, (-560, -330, 640, 330)),
    },
    'boston-1981': {
        '1990s': ('años 90', 'MassGIS, ortofotos en blanco y negro 1:5.000 de los años 90: la vertical pública más cercana a 1981.',
                  lambda g, c: teselas(g, c, 'https://tiles.arcgis.com/tiles/hGdibHYSPO59RG1h/arcgis/rest/services/BW_Orthos_Tile_Package/MapServer/tile/{z}/{y}/{x}', 18), .5, (-620, -900, 620, 800)),
    },
    'plaza-lafayette-1981': {
        '1978': ('1978', 'USGS, 1978, dominio público. La copia libre tiene unos 3 m por píxel.', recta('plaza-lafayette-1981/referencia/aerea_1978.jpg', -600, 600, 2), 1.0, (-590, -590, 590, 590)),
    },
}


def mejorar(a, k):
    """a: BGR en coma flotante 0-1; k: píxeles de salida por píxel de la foto."""
    ycc = cv2.cvtColor(a, cv2.COLOR_BGR2YCrCb)
    y = ycc[..., 0]
    # grano: solo se quita lo que está al nivel del ruido medido en las zonas lisas
    alta = y - cv2.GaussianBlur(y, (0, 0), k)
    ruido = float(np.median(np.abs(alta))) * 1.48
    y = cv2.bilateralFilter(y, 0, max(.008, min(.05, 1.6 * ruido)), .8 * k)
    # desenfoque de la cámara y del escaneo
    s, x, obs = .62 * k, np.maximum(y, 1e-3), np.maximum(y, 1e-3)
    for _ in range(9):
        x = x * cv2.GaussianBlur(obs / np.maximum(cv2.GaussianBlur(x, (0, 0), s), 1e-3), (0, 0), s)
    # sin halos: no se sale de lo que hay alrededor
    v = np.ones((int(2 * k) | 1,) * 2, np.uint8)
    lo, hi = cv2.erode(obs, v), cv2.dilate(obs, v)
    m = (hi - lo) * .22
    x = np.clip(x, lo - m, hi + m)
    base = cv2.GaussianBlur(x, (0, 0), 22)
    x = np.clip(base + (x - base) * 1.22, 0, 1)
    ycc[..., 0] = x
    return np.clip(cv2.cvtColor(ycc, cv2.COLOR_YCrCb2BGR), 0, 1)


def hacer(proyecto, ident):
    nombre, credito, abre, res, caja = FOTOS[proyecto][ident]
    t0, geo = time.time(), geo_de(proyecto)
    im, pixel = abre(geo, caja)
    m = round(res / 2, 4)
    W, H = int((caja[2] - caja[0]) / m), int((caja[3] - caja[1]) / m)
    sal = np.zeros((H, W, 3), np.uint8)
    muestra = im[::7, ::7][im[::7, ::7].any(-1)]
    p0, p1 = np.percentile(muestra, (.4, 99.6))

    def bloque(q):
        i, j = q
        x0, x1, y0, y1 = max(0, i - SOLAPE), min(W, i + BLOQUE + SOLAPE), max(0, j - SOLAPE), min(H, j + BLOQUE + SOLAPE)
        # la conversión de coordenadas es suave: basta cada 32 píxeles
        gx, gy = np.linspace(x0, x1, (x1 - x0) // 32 + 2), np.linspace(y0, y1, (y1 - y0) // 32 + 2)
        X, Y = np.meshgrid(caja[0] + gx * m, caja[3] - gy * m)
        u, v = (np.asarray(c, np.float64) for c in pixel(X, Y))
        cx = ((np.arange(x0, x1) + .5 - x0) / (x1 - x0) * (len(gx) - 1)).astype(np.float32)
        cy = ((np.arange(y0, y1) + .5 - y0) / (y1 - y0) * (len(gy) - 1)).astype(np.float32)
        mx, my = np.meshgrid(cx, cy)
        o = u.min(), v.min()
        mu = cv2.remap((u - o[0]).astype(np.float32), mx, my, cv2.INTER_LINEAR) - np.float32(.5)
        mv = cv2.remap((v - o[1]).astype(np.float32), mx, my, cv2.INTER_LINEAR) - np.float32(.5)
        a, b = int(np.floor(o[0])) - 6, int(np.floor(o[1])) - 6
        c, d = int(np.ceil(u.max())) + 7, int(np.ceil(v.max())) + 7
        A, B, C, E = max(a, 0), max(b, 0), min(c, im.shape[1]), min(d, im.shape[0])
        if C - A < 2 or E - B < 2:
            return
        r = cv2.remap(im[B:E, A:C].astype(np.float32), mu + np.float32(o[0] - A), mv + np.float32(o[1] - B), cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_CONSTANT)
        r = mejorar(np.clip((r - p0) / max(p1 - p0, 1), 0, 1).astype(np.float32), 2.0)
        sal[j:min(H, j + BLOQUE), i:min(W, i + BLOQUE)] = (r[j - y0:j - y0 + BLOQUE, i - x0:i - x0 + BLOQUE] * 255 + .5).astype(np.uint8)

    with ThreadPoolExecutor(2) as ex:
        list(ex.map(bloque, [(i, j) for j in range(0, H, BLOQUE) for i in range(0, W, BLOQUE)]))
    web = D / proyecto / 'web/aerea'
    tmp = web / (ident + '_nueva')
    shutil.rmtree(tmp, ignore_errors=True)
    n, capa, tot = 0, sal, 0
    while True:
        (tmp / str(n)).mkdir(parents=True)
        h, w = capa.shape[:2]

        def corta(q):
            i, j = q
            ok, b = cv2.imencode('.webp', capa[j * LADO:(j + 1) * LADO, i * LADO:(i + 1) * LADO], [cv2.IMWRITE_WEBP_QUALITY, 86])
            assert ok
            (tmp / str(n) / f'{i}_{j}.webp').write_bytes(b.tobytes())
            return len(b)
        with ThreadPoolExecutor(3) as ex:
            tot += sum(ex.map(corta, [(i, j) for j in range(math.ceil(h / LADO)) for i in range(math.ceil(w / LADO))]))
        n += 1
        if max(h, w) <= LADO:
            break
        capa = cv2.resize(capa, (math.ceil(w / 2), math.ceil(h / 2)), interpolation=cv2.INTER_AREA)
    fin = web / ident
    if fin.exists():
        shutil.rmtree(fin)
    tmp.rename(fin)
    print(f'{proyecto} {ident}: {W}x{H} px a {m} m, {n} niveles, {tot / 1e6:.1f} MB, {time.time() - t0:.0f} s')
    return {'id': ident, 'nombre': nombre, 'credito': credito, 'm_px': m, 'ancho': W, 'alto': H, 'niveles': n, 'x0': caja[0], 'y1': caja[3], 'v': int(time.time())}


def main():
    proyecto, solo = sys.argv[1], sys.argv[2:]
    f = D / proyecto / 'web/aerea/aerea.json'
    f.parent.mkdir(parents=True, exist_ok=True)
    antes = {q['id']: q for q in json.loads(f.read_text(encoding='utf-8'))['fotos']} if f.exists() else {}
    fotos = [hacer(proyecto, i) if not solo or i in solo or i not in antes else antes[i] for i in FOTOS[proyecto]]
    f.write_text(json.dumps({'fotos': fotos}, ensure_ascii=False, indent=1), encoding='utf-8')


if __name__ == '__main__':
    main()
