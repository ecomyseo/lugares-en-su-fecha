"""Lo que el motor web (D:/dev/motor-web) necesita de Lafayette Square, 1981:

    sh tools/montar.sh zona fabrica luz

Escribe web/zona.json, web/luz_zona.json, web/datos/luz/perfil.bin, web/index.html y web/mandos/ (plano, nombres, sonidos, lugares).
"""
import json
import math
import shutil
import sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
from cota import cota  # noqa: E402
from geo import a_local, sol  # noqa: E402

R = Path(__file__).resolve().parents[1]
WEB, SAL = R / 'web', R / 'salida'
CX, CY, CZ = 0.0, 0.0, 0.0
AZ, ALT = (round(float(v), 2) for v in sol(1981, 10, 17, 21))              # sábado 17 de octubre de 1981, 16:00 (21:00 UTC)
D = np.load(R / 'datos/suelo/tipos.npz')
T, X0, Y1, RES, NOM = D['t'], float(D['x0']), float(D['y1']), float(D['res']), [str(n) for n in D['nombres']]
Y0, X1 = Y1 - T.shape[0] * RES, X0 + T.shape[1] * RES
OSM = Path('D:/dev/plaza-lafayette-1981_dl/pilie/osm.json')
leer = lambda n: json.loads((R / n).read_text(encoding='utf-8'))


def vista(nombre, titulo, ojo, mira, fov_h=70):
    p = [ojo[0], ojo[1], round(float(cota(*ojo[:2])) + ojo[2], 2)]
    q = [mira[0], mira[1], round(float(cota(*mira[:2])) + mira[2], 2)]
    return {'nombre': nombre, 'titulo': titulo, 'pos': p, 'mira': q, 'fov': round(2 * math.degrees(math.atan(math.tan(math.radians(fov_h) / 2) * 9 / 16)), 1), 'fov_h': fov_h}


VISTAS = [
    vista('salida', 'Henry Clay y Gallier Hall desde el centro de la plaza', (24, -6, 1.65), (-60, 14, 5), 72),
    vista('clay', 'La estatua de Henry Clay', (-13, 3, 1.65), (0, 0, 5), 65),
    vista('franklin', 'Benjamin Franklin, del lado de Camp Street', (54, -12.500, 1.65), (43, -10, 3), 65),
    vista('mcdonogh', 'John McDonogh, del lado de St. Charles Avenue', (-53, 13, 1.65), (-43, 10.500, 2.500), 65),
    vista('gallier', 'Gallier Hall desde la acera de la plaza', (-55, 19, 1.65), (-92, 27, 8), 78),
    vista('tranvia', 'El tranvía de St. Charles', (-56, -8, 1.65), (-64, 12, 1.8), 70),
    vista('tribunal', 'El Tribunal de Apelaciones desde la plaza', (47, -28, 1.65), (95, -50, 8), 75),
    vista('norte', 'North Maestri Place y Poydras Street', (30, 20, 1.65), (10, 90, 10), 75),
    vista('cenital', 'La plaza a vista de pájaro', (0, -1, 190), (0, 0, 0), 62),
]


def zona():
    piezas = [p.parent.name for p in sorted(SAL.glob('*/instancias.json')) if p.parent.name != 'comun']
    andar = [f'suelo/{n}' for n in leer('salida/suelo/instancias.json')['mallas']]
    return {
        'nombre': 'Lafayette Square, 1981', 'desvio': 0.0, 'centro': [CX, CY, CZ],
        'radios': {'detalle': 3000, 'medio': 4000},
        'sol': {'azimut': AZ, 'altura': ALT, 'azimut_cuadricula': AZ, 'momento_utc': '1981-10-17T21:00:00Z'},
        'inicio': [24, -6, round(float(cota(24, -6)), 2)],
        'limite': [[-400, -400], [400, -400], [400, 400], [-400, 400]],
        'vistas': VISTAS, 'recorridos': [], 'solidos': [],
        'fabrica': {
            'radios': {'*': 99999}, 'fuera': [],
            'niveles': {'suelo/': [90, 260], 'arboles/': [30, 95]}, 'cortes': [80, 240], 'celdas': [360, 360, 360],
            'radio_min': {'90': 1.0, '240': 5}, 'distancia_max': {'arboles/mata': 90}, 'tope_objeto': 14000, 'alcance_por_radio': 260,
            'colision': {'paso': .6, 'capas': 2}, 'instanciar': ['arboles/', 'vehiculos/', 'mobiliario/'], 'unicas': ['arboles/', 'monumentos/'],
            'suelo': andar, 'alturas': {'medio': 420, 'paso': 1, 'mallas': andar},
            'troncos': {'mallas': ['arboles/'], 'radio': .4, 'alto_min': 3},
            'vetos': [], 'rampas': [], 'recortes': [], 'matas': ['mata_cerca_a', 'mata_cerca_b', 'mata_lejos_a', 'mata_lejos_b'],
            'texel': {'min': .0022, 'por_metro': .0016, 'lado_sin_uso': 256, 'normal_suelo': .6, 'rugosidad': .5}, 'rejillas_alfa': {},
        },
    }, piezas


def luz(piezas):
    paso = 6.0
    nx, ny = int((X1 - X0) / paso) + 1, int((Y1 - Y0) / paso) + 1
    X, Y = np.meshgrid(X0 + np.arange(nx) * paso, Y0 + np.arange(ny) * paso)
    z = cv2.GaussianBlur(cota(X.ravel(), Y.ravel()).reshape(X.shape).astype(np.float32), (0, 0), 1.2, borderType=cv2.BORDER_REPLICATE)
    (WEB / 'datos/luz').mkdir(parents=True, exist_ok=True)
    (z - CZ).astype('<f4').tofile(WEB / 'datos/luz/perfil.bin')
    return {
        'nombre': 'lafayette_1981', 'salida': str(SAL).replace('\\', '/'), 'web': str(WEB).replace('\\', '/'), 'centro': [CX, CY, CZ],
        'sol': {'azimut': AZ, 'altura': ALT}, 'exposicion': 1.0, 'niebla_densidad': .00011, 'niebla_altura': 300,
        'marco': {'origen': [-CX, -CY], 'cos': 1.0, 'sen': 0.0, 'perfil': {'f': 'luz/perfil.bin', 'origen': [X0, Y0], 'paso': paso, 'n': [nx, ny]}},
        'foco': [CX, CY], 'radio_detalle': 150, 'radio_arboles': 9000, 'radio_obra': 9000, 'pieza_arboles': 'arboles', 'nivel_obra': 1, 'hilos': 3,
        'piezas': {p: '' for p in piezas},
        'rejillas': [{'nombre': 'media', 'desde': [X0, Y0, 1.2], 'hasta': [X1, Y1, 8.2], 'paso': [6, 6, 3.5]},
                     {'nombre': 'alta', 'desde': [X0, Y0, 12], 'hasta': [X1, Y1, 60], 'paso': [16, 16, 16]}],
        'muestras': {'media': 48, 'alta': 32}, 'vistas': {}, 'puntos': {},
    }


# nombre de la calle en OpenStreetMap -> el que se enseña
CALLES = {'Saint Charles Avenue': 'St. Charles Avenue', 'Camp Street': 'Camp Street', 'North Maestri Street': 'North Maestri Place', 'South Maestri Street': 'South Maestri Place',
          'Poydras Street': 'Poydras Street', 'Girod Street': 'Girod Street', 'Magazine Street': 'Magazine Street', 'Carondelet Street': 'Carondelet Street', 'Lafayette Street': 'Lafayette Street',
          'Baronne Street': 'Baronne Street', 'Church Street': 'Church Street', 'Capdeville Street': 'Capdeville Street', 'Natchez Street': 'Natchez Street', 'Penn Street': 'Penn Street', 'Carroll Street': 'Carroll Street'}


def calles():
    sal = []
    for e in json.loads(OSM.read_text(encoding='utf-8'))['elements']:
        t = e.get('tags', {})
        n = CALLES.get(t.get('name'))
        if not n or not t.get('highway') or t['highway'] in ('footway', 'cycleway', 'service') or not e.get('geometry'):
            continue
        p = [a_local(q['lat'], q['lon']) for q in e['geometry']]
        if any(abs(a) < 440 and abs(b) < 440 for a, b in p):
            sal.append({'n': n, 'p': [round(float(v), 1) for q in p for v in q]})
    return sal


def mandos():
    M = WEB / 'mandos'
    (M / 'sonido').mkdir(parents=True, exist_ok=True)
    col = {'cesped': (178, 200, 150), 'tierra': (214, 196, 160), 'senda': (244, 240, 230), 'hormigon': (240, 238, 232), 'ladrillo': (222, 190, 172), 'asfalto': (206, 204, 200),
           'edificio': (176, 150, 138), 'parterre': (196, 170, 178), 'via': (150, 140, 132)}
    k = np.array([col[n] for n in NOM], np.uint8)
    im = cv2.resize(k[T], None, fx=2, fy=2, interpolation=cv2.INTER_LINEAR)
    e = 2 / RES
    copas = im.copy()
    for a in leer('datos/arboles_1981.json')['arboles']:
        cv2.circle(copas, (int((a['x'] - X0) * e), int((Y1 - a['y']) * e)), max(3, int(a['radio'] * e)), (104, 142, 92), -1, cv2.LINE_AA)
    im = cv2.addWeighted(copas, .6, im, .4, 0)
    cv2.imwrite(str(M / 'plano.jpg'), im[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 88])
    n = 840
    b = np.isin(T[::2, ::2][::-1], [NOM.index(q) for q in ('cesped', 'tierra', 'parterre')]).astype(np.uint8)      # de sur a norte, un metro
    assert b.shape == (n, n)
    b.tofile(M / 'blando.bin')
    caja = lambda t, x0, y0, x1, y1: {'n': t, 'p': [x0, y0, x1, y0, x1, y1, x0, y1]}
    datos = {
        'plano': {'f': 'mandos/plano.jpg', 'marco': {'origen': [X0, Y1], 'cos': 1.0, 'sen': 0.0, 'ancho_m': X1 - X0, 'alto_m': Y1 - Y0}},
        'rotulos': [{'n': t, 'p': [x, y]} for t, x, y in (('Lafayette Square', 0, 22), ('Gallier Hall', -99, 29), ('Tribunal de Apelaciones', 121, -65), ('Edificio Hébert', -7, -95), ('Edificio Hale Boggs', 166, 12), ('One Shell Square', -50, 221))],
        'blando': {'f': 'mandos/blando.bin', 'origen': [X0, Y0], 'n': n},
        'fuente': [99999, 99999, 0],                          # aquí no hay agua que suene
        'lugares': {'zonas': [{'n': 'Lafayette Square', 'p': [-40, 66, 66, 42.5, 41, -66, -65.5, -41]}, caja('Gallier Hall', -130, 10, -72, 55)], 'tramos': calles()},
    }
    (M / 'mandos.json').write_text(json.dumps(datos, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
    for f in Path('D:/dev/central-park-1981/web/mandos/sonido').iterdir():
        if not (M / 'sonido' / f.name).exists():
            shutil.copy(f, M / 'sonido' / f.name)


def pagina():
    o = Path('D:/dev/san-francisco-1980/web')
    t = (o / 'index.html').read_text(encoding='utf-8')
    a, b = t.index('\t// el sonido de la calle'), t.index('\twindow.juego =')
    t = t[:a] + t[b:]
    a, b = t.index('\t// la gente que anda'), t.index("\tconst r = await fetch('zona.json'")      # los caminantes son de San Francisco
    t = t[:a] + t[b:]
    for x, y in (('CALIFORNIA STREET 1980', 'LAFAYETTE SQUARE 1981'), ('San Francisco 1980: California Street', 'Nueva Orleans 1981: Lafayette Square'),
                 ('SAN FRANCISCO, SÁBADO 6 DE SEPTIEMBRE, 16:00', 'NUEVA ORLEANS, SÁBADO 17 DE OCTUBRE, 16:00'),
                 ("nombre: 'san-francisco-1980'", "nombre: 'plaza-lafayette-1981'"), ('{motor, mandos, sonido, ver', '{motor, mandos, ver')):
        assert x in t, x
        t = t.replace(x, y)
    (WEB / 'index.html').write_text(t, encoding='utf-8')
    s = (o / 'jugar_web.bat').read_text(encoding='utf-8')
    s = s.replace('San Francisco 1980', 'Lafayette Square 1981').replace('San Francisco, California Street, sábado 6 de septiembre de 1980', 'Lafayette Square, Nueva Orleans, sábado 17 de octubre de 1981')
    (WEB / 'jugar_web.bat').write_text(s, encoding='utf-8', newline='\r\n')
    return [x for x in ('San Francisco', 'California', 'septiembre') if x.lower() in (t + s).lower()]


if __name__ == '__main__':
    WEB.mkdir(exist_ok=True)
    z, piezas = zona()
    (WEB / 'zona.json').write_text(json.dumps(z, ensure_ascii=False, indent=1), encoding='utf-8')
    (WEB / 'luz_zona.json').write_text(json.dumps(luz(piezas), ensure_ascii=False, indent=1), encoding='utf-8')
    mandos()
    import lugares
    lugares.main()                                       # el plano con sus lugares (tecla M)
    print('piezas', piezas, '| restos de la página de origen:', pagina(), '| por donde se anda:', len(z['fabrica']['suelo']))
