"""Lo que el motor web (D:/dev/motor-web) necesita de Hermann Park:

    python -X utf8 tools/zona_web.py
    (desde D:/dev/motor-web)  node fabrica/piezas/fabrica.mjs D:/dev/hermann-park-1994/web
    python fabrica/luz/cielo.py D:/dev/hermann-park-1994/web/luz_zona.json --provisional      o el horneado entero con hornear.py

web/zona.json, web/luz_zona.json, web/datos/luz/perfil.bin y web/mandos/ (plano, nombres, sonidos, lugares).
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

R = Path(__file__).resolve().parents[1]
WEB, SAL = R / 'web', R / 'salida'
CX, CY, CZ = 120.0, -560.0, 12.0
AZ, ALT = 233.7, 32.9                              # sábado 17 de octubre de 1981, 16:00 (21:00 UTC)
D = np.load(R / 'datos/suelo/tipos.npz')
T, X0, Y1, RES, NOM = D['t'], float(D['x0']), float(D['y1']), float(D['res']), [str(n) for n in D['nombres']]
Y0, X1 = Y1 - T.shape[0] * RES, X0 + T.shape[1] * RES
leer = lambda n: json.loads((R / n).read_text(encoding='utf-8'))


def vista(nombre, titulo, ojo, mira, fov_h=70):
    p = [ojo[0], ojo[1], round(cota(*ojo[:2]) + ojo[2], 2)]
    q = [mira[0], mira[1], round(cota(*mira[:2]) + mira[2], 2)]
    return {'nombre': nombre, 'titulo': titulo, 'pos': p, 'mira': q, 'fov': round(2 * math.degrees(math.atan(math.tan(math.radians(fov_h) / 2) * 9 / 16)), 1), 'fov_h': fov_h}


VISTAS = [
    vista('salida', 'El lago McGovern desde la orilla sur', (10, -544.3, 1.65), (0, -430, 1.0), 75),
    vista('lago_oeste', 'El lago desde el muelle del oeste', (-101, -470, 1.65), (30, -450, 1.0), 70),
    vista('puente_tren', 'El puente del tren y el de peatones', (-52, -418, 1.65), (-84, -395, 1.2), 62),
    vista('estanque', 'El estanque largo hacia Sam Houston', (4, -290, 1.65), (2, -3, 8), 60),
    vista('sam_houston', 'Sam Houston desde el césped', (2, -40, 1.65), (1, -3, 7), 62),
    vista('teatro', 'Miller Outdoor Theatre desde la colina', (150, -190, 1.65), (212, -262, 4), 70),
    vista('museo', 'Museo de Ciencias Naturales', (168, -48, 1.65), (130, 25, 7), 78),
    vista('zoo', 'La entrada del zoológico', (36, -603, 1.65), (45, -624, 2.4), 74),
    vista('golf', 'El campo de golf', (455, -540, 1.65), (640, -470, 3), 70),
    vista('tren_estacion', 'La estación del tren', (125, -547, 1.65), (145, -525, 2), 72),
    vista('bayou', 'Brays Bayou', (330, -1505, 1.65), (250, -1545, -6), 75),
    vista('cenital_lago', 'El lago a vista de pájaro', (5, -462, 210), (5, -460, 0), 62),
    vista('cenital_norte', 'El norte del parque a vista de pájaro', (90, -122, 420), (90, -120, 0), 62),
    vista('cenital_golf', 'El golf a vista de pájaro', (420, -802, 620), (420, -800, 0), 62),
    vista('cenital_zoo', 'El zoo a vista de pájaro', (-30, -862, 380), (-30, -860, 0), 62),
]


def zona():
    piezas = [p.parent.name for p in sorted(SAL.glob('*/instancias.json')) if p.parent.name != 'comun']
    andar = ['suelo/suelo_verde', 'suelo/suelo_firme']
    for f in SAL.glob('*/instancias.json'):
        if f.parent.name in ('suelo', 'comun', 'arboles'):
            continue
        for n in json.loads(f.read_text(encoding='utf-8')).get('mallas', {}):
            if any(k in n for k in ('suelo', 'pavimento', 'paseo', 'muelle', 'terraza', 'tablero', 'pasarela', 'plataforma', 'escalinata', 'andén', 'anden', 'grada')):
                andar.append(f'{f.parent.name}/{n}')
    return {
        'nombre': 'Hermann Park, 1981', 'desvio': 0.0, 'centro': [CX, CY, CZ],
        'radios': {'detalle': 3000, 'medio': 4000},
        'sol': {'azimut': AZ, 'altura': ALT, 'azimut_cuadricula': AZ, 'momento_utc': '1981-10-17T21:00:00Z'},
        'inicio': [10, -544.3, round(cota(10, -544.3), 2)],     # muelles del sur
        'limite': [[-470, -1620], [980, -1620], [980, 390], [-470, 390]],
        'vistas': VISTAS, 'recorridos': [], 'solidos': [],
        'surtidores': leer('datos/surtidores.json')['surtidores'],
        'anillos': anillos(),
        'fechas': {'aqui': '1981', 'otra': 'hoy', 'ruta': 'hoy/'},                # tecla O: pasa a hermann-park-hoy, servido en web/hoy (motor-web/src/mandos/fecha.js)
        # tecla N: noche de invierno con el cielo exacto (motor-web/src/mandos/sirio.js). Sin hoja, los que salen pelados en la aérea de enero (especies.json)
        'sirio': {'lat': 29.7215907, 'lon': -95.3909695, 'utc': -6, 'pos': [10, -544.3], 'desde': '1981-12-01', 'hasta': '1982-03-20', 'dia': '1982-01-15',
                  'dias': ['1981-12-01', '1981-12-21', '1982-01-01', '1982-01-15', '1982-02-01', '1982-02-14', '1982-03-01', '1982-03-20'],
                  'estrellas': 'estrellas.json', 'lejosPelado': 'lejos_pelado.png', 'sinHoja': '^(olmo|pacana|nigra|sicomoro|ambar)', 'sinHojaDesde': {'^calvo': '1982-01-01'},   # el ciprés calvo guarda la hoja, ya óxido, hasta fin de año
                   'sinGente': '^gente'},
        'fabrica': {
            'radios': {'*': 99999}, 'fuera': [],
            'niveles': {'suelo/': [110, 320], 'arboles/': [24, 85]}, 'cortes': [80, 240], 'celdas': [360, 360, 360],
            'radio_min': {'90': 1.0, '240': 5}, 'distancia_max': {'arboles/mata': 90}, 'tope_objeto': 14000, 'alcance_por_radio': 260,
            'colision': {'paso': .6, 'capas': 2}, 'instanciar': ['arboles/', 'zoo/', 'tren/', 'teatro/', 'vehiculos/', 'mobiliario/', 'gente/', 'aves/'],
            'suelo': andar, 'alturas': {'medio': 1200, 'paso': 2, 'mallas': andar},
            'troncos': {'mallas': ['arboles/'], 'radio': .35, 'alto_min': 3},
            'vetos': [], 'rampas': [], 'recortes': [], 'matas': ['mata_cerca_a', 'mata_cerca_b', 'mata_lejos_a', 'mata_lejos_b'],
            'texel': {'min': .0022, 'por_metro': .0016, 'lado_sin_uso': 256, 'normal_suelo': .6, 'rugosidad': .5}, 'rejillas_alfa': {},
        },
    }, piezas


def luz(piezas):
    paso = 8.0
    nx, ny = int((X1 - X0) / paso) + 1, int((Y1 - Y0) / paso) + 1
    X, Y = np.meshgrid(X0 + np.arange(nx) * paso, Y0 + np.arange(ny) * paso)
    z = cota(X.ravel(), Y.ravel()).reshape(X.shape)
    z = cv2.GaussianBlur(z.astype(np.float32), (0, 0), 1.2, borderType=cv2.BORDER_REPLICATE)
    (WEB / 'datos/luz').mkdir(parents=True, exist_ok=True)
    (z - CZ).astype('<f4').tofile(WEB / 'datos/luz/perfil.bin')
    return {
        'nombre': 'hermann_park', 'salida': str(SAL).replace('\\', '/'), 'web': str(WEB).replace('\\', '/'), 'centro': [CX, CY, CZ],
        'sol': {'azimut': AZ, 'altura': ALT}, 'exposicion': 1.0, 'niebla_densidad': .00011, 'niebla_altura': 300,
        'marco': {'origen': [-CX, -CY], 'cos': 1.0, 'sen': 0.0, 'perfil': {'f': 'luz/perfil.bin', 'origen': [X0, Y0], 'paso': paso, 'n': [nx, ny]}},
        'foco': [CX, CY], 'radio_detalle': 200, 'radio_arboles': 9000, 'radio_obra': 9000, 'pieza_arboles': 'arboles', 'nivel_obra': 1, 'hilos': 3,
        'piezas': {p: '' for p in piezas},
        'rejillas': [{'nombre': 'media', 'desde': [X0, Y0, 1.2], 'hasta': [X1, Y1, 4.7], 'paso': [10, 10, 3.5]},
                     {'nombre': 'alta', 'desde': [X0, Y0, 8], 'hasta': [X1, Y1, 40], 'paso': [26, 26, 16]}],
        'muestras': {'media': 48, 'alta': 32}, 'vistas': {}, 'puntos': {},
    }


def mandos():
    M = WEB / 'mandos'
    (M / 'sonido').mkdir(parents=True, exist_ok=True)
    # plano dibujado con los tipos de suelo de 1994, copas y edificios
    col = {'cesped': (178, 200, 150), 'pradera': (192, 216, 160), 'green': (160, 208, 140), 'bosque': (150, 176, 128), 'tierra': (214, 196, 160), 'arena': (236, 224, 188), 'senda': (244, 240, 230), 'hormigon': (248, 246, 240),
           'asfalto': (222, 220, 216), 'plaza': (236, 226, 214), 'edificio': (176, 150, 138), 'agua': (140, 184, 206), 'canal': (226, 224, 216)}
    k = np.array([col[n] for n in NOM], np.uint8)
    im = cv2.resize(k[T], None, fx=.4, fy=.4, interpolation=cv2.INTER_AREA)
    e = .4 / RES
    copas = im.copy()
    for a in leer('salida/arboles/especies.json') if (SAL / 'arboles/especies.json').exists() else []:
        c = (int((a['x'] - X0) * e), int((Y1 - a['y']) * e))
        cv2.circle(copas, c, max(2, int(a['alto_m'] * .28 * e)), (104, 142, 92), -1, cv2.LINE_AA)
    im = cv2.addWeighted(copas, .55, im, .45, 0)
    for x, y, _, c, _ in sorted(anillos()['lista'], key=lambda q: q[3] != 'amarillo'):          # los liquidámbares, con el color de su círculo
        p = (int((x - X0) * e), int((Y1 - y) * e))
        cv2.circle(im, p, 4 if c == 'amarillo' else 8, {'rojo': (214, 40, 24), 'azul': (28, 92, 220), 'amarillo': (240, 190, 20)}[c], -1, cv2.LINE_AA)
    cv2.imwrite(str(M / 'plano.jpg'), im[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 88])
    n = 2100
    bx, by = math.floor(CX - n / 2), math.floor(CY - n / 2)
    X, Y = np.meshgrid(bx + np.arange(n) + .5, by + np.arange(n) + .5)
    i, j = ((Y1 - Y) / RES).astype(int), ((X - X0) / RES).astype(int)
    d = (i >= 0) & (i < T.shape[0]) & (j >= 0) & (j < T.shape[1])
    b = np.ones((n, n), np.uint8)
    b[d] = np.isin(T[i[d], j[d]], [NOM.index(q) for q in ('cesped', 'pradera', 'green', 'bosque', 'tierra', 'arena')])
    b.tofile(M / 'blando.bin')
    caja = lambda t, x0, y0, x1, y1: {'n': t, 'p': [x0, y0, x1, y0, x1, y1, x0, y1]}
    tramos = [{'n': t, 'p': [v for q in l['puntos'][::6] for v in q]} for l in leer('datos/suelo/calco_1995.json')['lineas'] for i_, t in
              (('fannin', 'Fannin Street'), ('main_norte', 'Main Street'), ('hermann_dr', 'Hermann Drive'), ('cambridge', 'Cambridge Street'), ('macgregor_n', 'North MacGregor Way'), ('macgregor_s', 'South MacGregor Way'), ('almeda', 'Almeda Road'),
               ('zoo_circle', 'Zoo Circle Drive'), ('golf_course_dr', 'Golf Course Drive')) if l['id'] == i_]
    datos = {
        'plano': {'f': 'mandos/plano.jpg', 'marco': {'origen': [X0, Y1], 'cos': 1.0, 'sen': 0.0, 'ancho_m': X1 - X0, 'alto_m': Y1 - Y0}},
        'rotulos': [{'n': t, 'p': [x, y]} for t, x, y in (('Lago', 0, -460), ('Estanque largo', 2, -200), ('Sam Houston', 2, 10), ('Miller Outdoor Theatre', 215, -235), ('Museo de Ciencias Naturales', 140, 70), ('Zoo', -30, -860),
                                                        ('Campo de golf', 480, -760), ('Jardín japonés', -140, -240), ('Garden Center', 300, 5), ('Brays Bayou', 560, -1230))],
        'blando': {'f': 'mandos/blando.bin', 'origen': [bx, by], 'n': n},
        'fuente': [-65, -483, 13],
        'lugares': {'zonas': [caja('Lago McGovern', -120, -570, 110, -360), caja('Estanque largo', -30, -300, 34, -100), caja('Glorieta de Sam Houston', -56, -60, 58, 54), caja('Miller Outdoor Theatre', 90, -340, 280, -130),
                              caja('Museo de Ciencias Naturales', 60, -60, 225, 110), caja('Zoológico de Houston', -250, -1230, 150, -575), caja('Jardín japonés', -230, -325, -45, -160), caja('Campo de golf', 380, -1390, 890, -200)], 'tramos': tramos},
    }
    (M / 'mandos.json').write_text(json.dumps(datos, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
    for f in Path('D:/dev/central-park-1981/web/mandos/sonido').iterdir():
        if not (M / 'sonido' / f.name).exists():
            shutil.copy(f, M / 'sonido' / f.name)


def anillos():
    """Círculo en el pie de todos los liquidámbares (datos/liquidambar.json): rojo o azul los identificados hoy, amarillo los supuestos."""
    j, sal = leer('datos/liquidambar.json'), []
    pies = np.array([q[:2] for q in leer('salida/arboles/instancias.json')['instancias']['ambar']])
    A = [a for a in leer('salida/arboles/especies.json') if a['modelo'] == 'ambar']
    alto = lambda x, y: min(A, key=lambda a: (a['x'] - x) ** 2 + (a['y'] - y) ** 2)['alto_m']
    color = ['amarillo'] * len(pies)
    for m in j['marcas']:
        d = np.hypot(pies[:, 0] - m['x'], pies[:, 1] - m['y'])
        assert d.min() < 3, ('ya no hay liquidámbar en', m['id'], d.min())
        color[int(d.argmin())] = m['color']
    sal = [[float(x), float(y), round(float(cota(x, y)), 2), c, alto(x, y)] for (x, y), c in zip(pies, color)]
    sal += [[m['x'], m['y'], round(float(cota(m['x'], m['y'])), 2), m['color'], 0] for m in j['sin_arbol']]
    return {'nombre': 'liquidámbares', 'leyenda': [['#e5382a', 'Identificado; pudo estar en 1981'], ['#2f74e8', 'Identificado hoy; en 1983 no estaba'], ['#f0b21c', 'Supuesto: especie sin comprobar']],
            'radio': 1.8, 'colores': {'rojo': [2.6, .12, .05], 'azul': [.05, .5, 2.8], 'amarillo': [1.5, .72, .01]}, 'lista': sal}


def pagina():
    o = Path('D:/dev/san-francisco-1980/web')
    t = (o / 'index.html').read_text(encoding='utf-8')
    a, b = t.index('\t// el sonido de la calle'), t.index('\twindow.juego =')
    t = t[:a] + t[b:]
    a, b = t.index('\t// la gente que anda'), t.index("\tconst r = await fetch('zona.json'")      # los caminantes son de San Francisco
    t = t[:a] + t[b:]
    for x, y in (('CALIFORNIA STREET 1980', 'HERMANN PARK 1981'), ('California Street 1980', 'Hermann Park 1981'), ('San Francisco 1980: California Street', 'Houston 1981: Hermann Park'), ('SAN FRANCISCO, SÁBADO 6 DE SEPTIEMBRE, 16:00', 'HOUSTON, SÁBADO 17 DE OCTUBRE, 16:00'),
                 ("nombre: 'san-francisco-1980'", "nombre: 'hermann-park-1981'"), ('{motor, mandos, sonido, ver', '{motor, mandos, ver')):
        t = t.replace(x, y)
    corte = "\tconst {crearMandos} = await import('/src/mandos/index.js');\n"
    assert t.count(corte) == 1, 'ha cambiado la página de San Francisco'
    t = t.replace(corte, "\tif (zona.surtidores && q.get('chorros') !== '0') (await import('/src/motor/surtidores.js')).ponerSurtidores(motor, zona.surtidores);\n" + corte)
    corte = "\twindow.juego ="
    assert t.count(corte) == 1, 'ha cambiado la página de San Francisco'
    t = t.replace(corte, "\tconst sirio = zona.sirio ? await (await import('/src/mandos/sirio.js')).ponerSirio(motor, mandos, zona) : null;\n"
                         "\tif (zona.anillos) (await import('/src/mandos/anillos.js')).ponerAnillos(motor, mandos, zona.anillos);\n"
                         "\tif (zona.fechas) (await import('/src/mandos/fecha.js')).ponerFechas(motor, mandos, zona.fechas);\n" + corte)
    t = t.replace('{motor, mandos, ver', '{motor, mandos, sirio, ver')
    shutil.copy(R / 'datos/estrellas.json', WEB / 'estrellas.json')
    (WEB / 'index.html').write_text(t, encoding='utf-8')
    s = (o / 'jugar_web.bat').read_text(encoding='utf-8')
    s = s.replace('San Francisco 1980', 'Hermann Park 1981').replace('San Francisco, California Street, sábado 6 de septiembre de 1980', 'Hermann Park, Houston, sábado 17 de octubre de 1981')
    (WEB / 'jugar_web.bat').write_text(s, encoding='utf-8', newline='\r\n')
    return [x for x in ('San Francisco', 'California', 'septiembre') if x.lower() in t.lower()]


if __name__ == '__main__':
    WEB.mkdir(exist_ok=True)
    z, piezas = zona()
    (WEB / 'zona.json').write_text(json.dumps(z, ensure_ascii=False, indent=1), encoding='utf-8')
    (WEB / 'luz_zona.json').write_text(json.dumps(luz(piezas), ensure_ascii=False, indent=1), encoding='utf-8')
    mandos()
    import lugares
    lugares.main()                                       # el plano con sus lugares (tecla M)
    print('piezas', piezas, '| restos de la página de origen:', pagina(), '| por donde se anda:', len(z['fabrica']['suelo']))
