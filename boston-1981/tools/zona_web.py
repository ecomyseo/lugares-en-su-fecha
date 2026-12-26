"""Lo que el motor web (D:/dev/motor-web) necesita del North End de Boston, 1981:

    sh tools/montar.sh zona fabrica luz

Escribe web/zona.json, web/luz_zona.json, web/datos/ (hierba y perfil de la luz), web/index.html y web/mandos/ (plano, nombres, sonidos y lugares de la tecla M).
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
CX, CY, CZ = 0.0, -250.0, 0.0
AZ, ALT = 259.3, 46.0                              # sábado 4 de julio de 1981, 16:00 (20:00 UTC), como blender/ver.py
X0, Y0, X1, Y1, RES = -700.0, -950.0, 700.0, 850.0, .5
CP = Path('D:/dev/central-park-1981')
leer = lambda n: json.loads((R / n).read_text(encoding='utf-8'))
NOM = ['agua', 'fondo', 'patio', 'acera', 'muelle', 'ladrillo', 'adoquin', 'calzada', 'hierba', 'edificio']


def px(q):
    q = np.asarray(q, float)
    return np.round(np.c_[(q[:, 0] - X0) / RES, (Y1 - q[:, 1]) / RES]).astype(np.int32)


def tipos():
    """Plano de tipos de suelo, de las capas de tools/suelo_malla.py y las huellas de 1981."""
    t = np.zeros((int((Y1 - Y0) / RES), int((X1 - X0) / RES)), np.uint8)
    capas = leer('datos/suelo/capas.json')
    for k in ('fondo', 'patio', 'acera', 'muelle', 'ladrillo', 'adoquin', 'calzada', 'hierba'):
        m = np.zeros(t.shape, np.uint8)
        for pol in capas[k]:
            uno = np.zeros(t.shape, np.uint8)
            cv2.fillPoly(uno, [px(pol[0])], 1)
            for hueco in pol[1:]:
                cv2.fillPoly(uno, [px(hueco)], 0)
            m |= uno
        t[m > 0] = NOM.index(k)
    for e in leer('datos/edificios.json'):
        if e.get('existia_1981'):
            cv2.fillPoly(t, [px(e['p'])], NOM.index('edificio'))
    return t


def vista(nombre, titulo, ojo, mira, fov_h=70, abs_z=None):
    p = [ojo[0], ojo[1], round(float(cota(*ojo[:2])) + ojo[2], 2)]
    q = [mira[0], mira[1], abs_z if abs_z is not None else round(float(cota(*mira[:2])) + mira[2], 2)]
    return {'nombre': nombre, 'titulo': titulo, 'pos': p, 'mira': q, 'fov': round(2 * math.degrees(math.atan(math.tan(math.radians(fov_h) / 2) * 9 / 16)), 1), 'fov_h': fov_h}


def estorbos():
    """Coches, mobiliario y troncos en planta: (clave, x, y, cos, sen, u0, u1, v0, v1) de cada uno que levante más de medio metro."""
    sal = []
    for pieza in ('vehiculos', 'mobiliario', 'arboles'):
        f = SAL / pieza / 'instancias.json'
        if not f.exists():
            continue
        for malla, puestas in json.loads(f.read_text(encoding='utf-8'))['instancias'].items():
            if pieza == 'arboles':
                caja = (-.35, .35, -.35, .35, 3.0)
            else:
                q = vertices(SAL / pieza / (malla + '.glb'))
                caja = (q[:, 0].min(), q[:, 0].max(), (-q[:, 2]).min(), (-q[:, 2]).max(), q[:, 1].max())
            for i in puestas:
                x, y, _, giro, e = (list(i) + [0, 1])[:5] if len(i) < 5 else i[:5]
                if caja[4] * e > .5:
                    g = math.radians(giro)
                    sal.append((f'{pieza}/{malla}', x, y, math.cos(g), math.sin(g), *(float(v) * e for v in caja[:4])))
    return sal


def tapada(pos, mira, fov_h, cosas, lejos=3.0):
    """Qué se interpone a menos de `lejos` metros en los dos tercios centrales del cuadro (o rodea la cámara a menos de 0,6 m)."""
    rumbo = math.atan2(mira[1] - pos[1], mira[0] - pos[0])
    lejos = min(lejos, .7 * math.hypot(mira[0] - pos[0], mira[1] - pos[1]))
    puntos = [(pos[0] + d * math.cos(a), pos[1] + d * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 24) for d in (0, .3, .6)]
    puntos += [(pos[0] + d * math.cos(a), pos[1] + d * math.sin(a))
               for a in rumbo + np.radians(np.linspace(-fov_h / 3, fov_h / 3, 25)) for d in np.arange(.6, lejos + .01, .2)]
    q = np.array(puntos)
    for clave, x, y, c, s, u0, u1, v0, v1 in cosas:
        if abs(x - pos[0]) > 12 or abs(y - pos[1]) > 12:
            continue
        dx, dy = q[:, 0] - x, q[:, 1] - y
        u, v = dx * c + dy * s, dy * c - dx * s
        if ((u >= u0) & (u <= u1) & (v >= v0) & (v <= v1)).any():
            return f'{clave} en {x:.2f}, {y:.2f}'
    return None


def comprobar_vistas():
    """Para el montaje si una salida o un lugar del mapa queda dentro o detrás de un coche, una farola o un tronco."""
    cosas = estorbos()
    puntos = [(f"vista {v['nombre']}", v['pos'], v['mira'], v['fov_h']) for v in vistas() if v['nombre'] != 'cenital']
    f = WEB / 'mandos/lugares.json'
    if f.exists():
        puntos += [(f"lugar {p['id']}", p['llegada']['pos'], p['llegada']['mira'], 72) for p in json.loads(f.read_text(encoding='utf-8'))['lugares']]
    mal = [f'{n} ({p[0]}, {p[1]}): tapada por {t}' for n, p, m, fov in puntos if (t := tapada(p, m, fov, cosas))]
    if mal:
        raise SystemExit('vistas tapadas: mover la cámara en tools/zona_web.py (vistas o L)\n  ' + '\n  '.join(mal))
    print(f'vistas y lugares despejados: {len(puntos)}')


def vistas():
    return [
        vista('salida', 'La casa de Paul Revere, en North Square', (91, -545, 1.65), (77, -543, 4), 72),
        vista('plaza', 'North Square, los frentes del este', (88, -542.5, 1.65), (104, -552, 7), 75),
        vista('campo', 'El campo Puopolo desde el plato', (33, -61, 1.65), (-30, -20, 5), 78),
        vista('barco', 'El USS Constitution empavesado, desde la orilla del campo', (-40, 28, 1.65), (-159, 424, 0), 50, 18),
        vista('focos', 'El campo con sus focos', (-60, 5, 1.65), (10, -60, 12), 75),
        vista('old_north', 'Old North Church', (-40, -232, 1.65), (1, -247, 21), 95),
        vista('mall', 'Paul Revere Mall y la estatua', (122, -345, 1.65), (100, -330, 4), 72),
        vista('copps', "Copp's Hill Burying Ground", (-122, -78, 1.65), (-160, -100, 0), 72),
        vista('cenital', 'El North End a vista de pájaro', (0, -330, 620), (0, -329, 0), 62),
    ]


def zona():
    piezas = [p.parent.name for p in sorted(SAL.glob('*/instancias.json')) if p.parent.name != 'comun']
    andar = [f'suelo/{n}' for n in leer('salida/suelo/instancias.json')['mallas']]
    andar += ['campo/' + n for n in ('puopolo', 'cuadro', 'langone', 'bochas', 'orilla')]
    andar += ['historicos/' + n for n in ('north_square', 'paul_revere_mall', 'copps_hill', 'copps_terrace', 'rachel_revere_square')]
    return {
        'nombre': 'Boston 1981: North End', 'desvio': 0.0, 'centro': [CX, CY, CZ],
        'radios': {'detalle': 3000, 'medio': 4000},
        'sol': {'azimut': AZ, 'altura': ALT, 'azimut_cuadricula': AZ, 'momento_utc': '1981-07-04T20:00:00Z'},
        'inicio': [*vistas()[0]['pos'][:2], round(float(cota(*vistas()[0]['pos'][:2])), 2)],   # donde se sale
        'limite': [[-600, -880], [600, -880], [600, 200], [-600, 200]],
        'vistas': vistas(), 'recorridos': [], 'solidos': [],
        'fabrica': {
            'radios': {'*': 99999}, 'fuera': [],
            'niveles': {'suelo/': [110, 320], 'arboles/': [28, 90]}, 'cortes': [70, 220], 'celdas': [200, 200, 360],
            'radio_min': {'90': 1.0, '240': 5}, 'distancia_max': {'arboles/mata': 90, 'historicos/lapida': 160}, 'tope_objeto': 14000, 'alcance_por_radio': 240,
            'colision': {'paso': .6, 'capas': 2}, 'instanciar': ['arboles/', 'vehiculos/', 'mobiliario/', 'historicos/lapida'],
            'suelo': andar, 'alturas': {'medio': 900, 'paso': 2, 'mallas': andar},
            'troncos': {'mallas': ['arboles/'], 'radio': .3, 'alto_min': 3},
            'vetos': [], 'rampas': [], 'recortes': [], 'matas': ['mata_cerca_a', 'mata_cerca_b', 'mata_lejos_a', 'mata_lejos_b'],
            'texel': {'min': .0024, 'por_metro': .0016, 'lado_sin_uso': 256, 'normal_suelo': .6, 'rugosidad': .5}, 'rejillas_alfa': {},
        },
    }, piezas


def luz(piezas):
    paso = 8.0
    nx, ny = int((X1 - X0) / paso) + 1, int((Y1 - Y0) / paso) + 1
    X, Y = np.meshgrid(X0 + np.arange(nx) * paso, Y0 + np.arange(ny) * paso)
    z = np.maximum(cota(X.ravel(), Y.ravel()), -.09).reshape(X.shape).astype(np.float32)
    z = cv2.GaussianBlur(z, (0, 0), 1.2, borderType=cv2.BORDER_REPLICATE)
    (WEB / 'datos/luz').mkdir(parents=True, exist_ok=True)
    (z - CZ).astype('<f4').tofile(WEB / 'datos/luz/perfil.bin')
    return {
        'nombre': 'boston_1981', 'salida': str(SAL).replace('\\', '/'), 'web': str(WEB).replace('\\', '/'), 'centro': [CX, CY, CZ],
        'sol': {'azimut': AZ, 'altura': ALT}, 'exposicion': 1.0, 'niebla_densidad': .00011, 'niebla_altura': 300,
        'marco': {'origen': [-CX, -CY], 'cos': 1.0, 'sen': 0.0, 'perfil': {'f': 'luz/perfil.bin', 'origen': [X0, Y0], 'paso': paso, 'n': [nx, ny]}},
        'foco': [CX, CY], 'radio_detalle': 200, 'radio_arboles': 9000, 'radio_obra': 9000, 'pieza_arboles': 'arboles', 'nivel_obra': 1, 'hilos': 3,
        'piezas': {p: '' for p in piezas},
        'rejillas': [{'nombre': 'media', 'desde': [-640, -900, 1.2], 'hasta': [640, 240, 8.2], 'paso': [8, 8, 3.5]},
                     {'nombre': 'alta', 'desde': [X0, Y0, 12], 'hasta': [X1, Y1, 44], 'paso': [24, 24, 16]}],
        'muestras': {'media': 48, 'alta': 32}, 'vistas': {}, 'puntos': {},
    }


def vertices(f):
    """Los vértices de un GLB sin comprimir."""
    b = f.read_bytes()
    n = int.from_bytes(b[12:16], 'little')
    j, dato = json.loads(b[20:20 + n]), b[28 + n:]
    sal = []
    for m in j['meshes']:
        for q in m['primitives']:
            a = j['accessors'][q['attributes']['POSITION']]
            v = j['bufferViews'][a['bufferView']]
            assert a['componentType'] == 5126 and v.get('byteStride', 12) == 12
            sal.append(np.frombuffer(dato, '<f4', a['count'] * 3, v.get('byteOffset', 0) + a.get('byteOffset', 0)).reshape(-1, 3))
    return np.concatenate(sal)


def hierba(t):
    """Briznas alrededor del jugador (motor-web/src/materiales/hierba.js), donde el plano dice hierba."""
    # Copp's Hill, el campo y Langone tienen su propia malla de césped encima; el plano los marca igual como hierba
    dens = (t == NOM.index('hierba')).astype(np.float32)
    for p, m in (('campo', 'cuadro'),):                               # el cuadro de tierra no lleva hierba
        q = vertices(SAL / p / (m + '.glb'))
        cv2.fillConvexPoly(dens, cv2.convexHull(px(np.c_[q[:, 0], -q[:, 2]])), 0)
    franja = np.array([(-56, -45), (-56, -52), (31, -82), (31, -75)], float)      # pavimento entre el muro del campo y la acera (salida/campo/gen.py)
    cv2.fillConvexPoly(dens, px(franja), 0)
    dens = np.where(dens > 0, cv2.blur(dens, (5, 5)), 0)
    nx, ny = int(X1 - X0), int(Y1 - Y0)
    X, Y = np.meshgrid(X0 + np.arange(nx) + .5, Y1 - np.arange(ny) - .5)
    z = np.round(cota(X.ravel(), Y.ravel()).reshape(X.shape) * 100).astype('<i2')
    d = np.round(np.clip(dens, 0, 1) * 255).astype(np.uint8)
    (WEB / 'datos').mkdir(parents=True, exist_ok=True)
    (WEB / 'datos/hierba.bin').write_bytes(z.tobytes() + d.tobytes())
    (WEB / 'datos/hierba.json').write_text(json.dumps({'zonas': [{
        'x0': X0, 'y1': Y1, 'alto': .55, 'cota': {'n': nx, 'm': ny, 'paso': 1.0, 'de': 0},
        'dens': {'n': d.shape[1], 'm': d.shape[0], 'paso': RES, 'de': z.nbytes}}]}), encoding='utf-8')
    s = SAL / 'cesped'
    s.mkdir(exist_ok=True)
    for q in (CP / 'salida/cesped').glob('mata_*.glb'):
        shutil.copy(q, s / q.name)
    shutil.copy(CP / 'salida/cesped/instancias.json', s / 'instancias.json')
    (s / 'materiales.json').write_text(json.dumps({'cesped_brizna': {'tipo': 'hierba', 'segada': True, 'tinte': [0.95, 1.12, 0.72]}}), encoding='utf-8')
    print(f'hierba: {int((d > 12).sum() * RES ** 2)} m²')


# id de la ficha, nombre, original, tipo, (x, y), desde, altura de la mirada (o cota si es del barco), año, autor, resumen
L = [
    ('revere', 'Casa de Paul Revere', 'Paul Revere House', 'edificio', (75, -542), (91, -545), 4, 'hacia 1680', '', 'La casa de madera de Paul Revere, en el 19 de North Square.'),
    ('pierce_hichborn', 'Casa Pierce-Hichborn', 'Pierce-Hichborn House', 'edificio', (64, -557), (80, -551), 5, 'hacia 1711', '', 'De ladrillo, pegada a la de Revere, en el 29 de North Square.'),
    ('mariners_house', "Mariners' House", "Mariners' House", 'edificio', (75, -525), (96, -528), 6, '1847', '', 'Casa de marineros, en el 11 de North Square.'),
    ('sacred_heart', 'Iglesia del Sagrado Corazón', 'Sacred Heart Italian Church', 'edificio', (127, -544), (97, -533), 7, '', '', 'Iglesia de los italianos del barrio, en el 12 de North Square.'),
    ('old_north', 'Old North Church', 'Christ Church', 'edificio', (1, -247), (-40, -232), 21, '1723', '', 'La iglesia de los dos faroles de 1775, en el 193 de Salem Street.'),
    ('st_stephens', "Iglesia de San Esteban", "St. Stephen's Church", 'edificio', (160, -363), (141, -352), 9, '1804', 'Charles Bulfinch', 'En el 401 de Hanover Street.'),
    ('estatua_revere', 'Paul Revere a caballo', 'Paul Revere', 'estatua', (111, -338), (122, -345), 4, '1940', 'Cyrus Dallin', 'Bronce sobre pedestal de granito, en el Paul Revere Mall.'),
    ('copps_hill', "Cementerio de Copp's Hill", "Copp's Hill Burying Ground", 'monumento', (-160, -100), (-122, -78), 1, '1659', '', 'El segundo cementerio de la ciudad.'),
    ('hull_44', 'La casa estrecha', 'Skinny House', 'edificio', None, None, 6, '', '', 'Unos tres metros de frente, en el 44 de Hull Street.'),
    ('campo_puopolo', 'Campo Puopolo', 'Puopolo Field', 'juego', (-20, -25), (33, -61), 3, '', '', 'El campo de béisbol, con sus focos y su grada.'),
    ('barco', 'USS Constitution', 'USS Constitution', 'monumento', (-159, 424), (-40, 28), 18, '1797', '', 'El barco, al otro lado del agua, con las banderas de señales del 4 de julio.'),
]


def enlaces(ficha):
    return [e['enlace'] for e in ficha.get('encontrado', []) if isinstance(e, dict) and str(e.get('enlace', '')).startswith('http')] or ['OpenStreetMap (ODbL): posición']


def mandos(t):
    M = WEB / 'mandos'
    (M / 'sonido').mkdir(parents=True, exist_ok=True)
    col = {'agua': (150, 186, 206), 'fondo': (236, 232, 224), 'patio': (228, 224, 216), 'acera': (246, 244, 238), 'muelle': (206, 186, 160), 'ladrillo': (222, 190, 172), 'adoquin': (200, 194, 188),
           'calzada': (210, 208, 204), 'hierba': (178, 200, 150), 'edificio': (178, 142, 128)}
    im = np.array([col[n] for n in NOM], np.uint8)[t]
    copas = im.copy()
    for a in leer('datos/arboles.json'):
        cv2.circle(copas, tuple(int(v) for v in px([(a['x'], a['y'])])[0]), 7, (104, 142, 92), -1, cv2.LINE_AA)
    im = cv2.addWeighted(copas, .7, im, .3, 0)
    cv2.imwrite(str(M / 'plano.jpg'), im[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 88])
    n = 1800
    b = np.zeros((n, n), np.uint8)
    g = (t[::2, ::2][::-1] == NOM.index('hierba')).astype(np.uint8)          # de sur a norte, un metro
    b[:g.shape[0], :g.shape[1]] = g
    b.tofile(M / 'blando.bin')
    tramos = [{'n': c['nombre'], 'p': [round(float(v), 1) for q in c['eje'] for v in q]} for c in leer('datos/suelo/calles.json')
              if c.get('nombre') and any(abs(x) < 640 and -920 < y < 240 for x, y in c['eje'])]
    caja = lambda s, x0, y0, x1, y1: {'n': s, 'p': [x0, y0, x1, y0, x1, y1, x0, y1]}
    marco = {'origen': [X0, Y1], 'cos': 1.0, 'sen': 0.0, 'ancho_m': X1 - X0, 'alto_m': Y1 - Y0}
    rotulos = [{'n': s, 'p': [x, y]} for s, x, y in (('Casa de Paul Revere', 75, -542), ('Old North Church', 15, -253), ('Campo Puopolo', -20, -25), ("Copp's Hill", -160, -100), ('USS Constitution', -159, 424),
                                                    ('Paul Revere Mall', 95, -325), ('Lincoln Wharf', 335, -274))]
    datos = {'plano': {'f': 'mandos/plano.jpg', 'marco': marco}, 'rotulos': rotulos, 'blando': {'f': 'mandos/blando.bin', 'origen': [X0, Y0], 'n': n},
             'fuente': [-40, 60, 0], 'lugares': {'zonas': [caja('North Square', 78, -570, 102, -520), caja('Campo Puopolo', -90, -75, 45, 15)], 'tramos': tramos}}
    (M / 'mandos.json').write_text(json.dumps(datos, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
    for f in (CP / 'web/mandos/sonido').iterdir():
        if not (M / 'sonido' / f.name).exists():
            shutil.copy(f, M / 'sonido' / f.name)
    huellas = {e.get('id'): e['p'] for e in leer('datos/edificios.json')}
    sal = []
    for i, nom, o, tp, p, desde, alto, ano, autor, resumen in L:
        f = R / 'datos/revision/parcelas' / ('historicos/' if (R / f'datos/revision/parcelas/historicos/{i}.json').exists() else '') / f'{i}.json'
        ficha = json.loads(f.read_text(encoding='utf-8'))
        if p is None:                                              # la casa estrecha: delante de su huella, desde la calzada más cercana
            q = np.array(huellas[ficha['huella']], float)
            c = q.mean(0)
            jj, ii = np.nonzero(t.T == NOM.index('calzada'))
            r = np.c_[X0 + jj * RES, Y1 - ii * RES]
            dist = np.hypot(*(r - c).T)
            lejos = np.where(dist > 11, dist, 1e9)
            p, cosas = tuple(np.round(c, 1).tolist()), estorbos()
            desde = next(d for k in np.argsort(lejos) if not tapada(d := tuple(np.round(r[k], 1).tolist()), p, 72, cosas))
        z = alto if i == 'barco' else round(float(cota(*p)) + alto, 2)
        sin = ficha.get('sin_prueba') or ''
        sal.append({'id': i, 'nombre': nom, 'original': o, 'tipo': tp, 'pos': list(p), 'ano': ano, 'autor': autor, 'resumen': resumen, 'placa': None, 'fotos': [], 'modelo': None,
                    'llegada': {'pos': list(desde), 'mira': [p[0], p[1], z]}, 'fuentes': enlaces(ficha), 'dudas': sin if isinstance(sin, str) else '; '.join(map(str, sin))[:300]})
    (M / 'lugares.json').write_text(json.dumps({'titulo': 'North End', 'subtitulo': 'Plano del barrio · 1981', 'plano': {'f': 'plano.jpg', 'marco': marco}, 'rotulos': rotulos, 'lugares': sal},
                                               ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
    print(len(sal), 'lugares,', len(tramos), 'tramos de calle')


def pagina():
    o = Path('D:/dev/san-francisco-1980/web')
    t = (o / 'index.html').read_text(encoding='utf-8')
    a, b = t.index('\t// el sonido de la calle'), t.index('\twindow.juego =')
    t = t[:a] + t[b:]
    a, b = t.index('\t// la gente que anda'), t.index("\tconst r = await fetch('zona.json'")      # los caminantes son de San Francisco
    t = t[:a] + t[b:]
    for x, y in (('CALIFORNIA STREET 1980', 'NORTH END 1981'), ('San Francisco 1980: California Street', 'Boston 1981: North End'),
                 ('SAN FRANCISCO, SÁBADO 6 DE SEPTIEMBRE, 16:00', 'BOSTON, SÁBADO 4 DE JULIO, 16:00'),
                 ("nombre: 'san-francisco-1980'", "nombre: 'boston-1981'"), ('{motor, mandos, sonido, ver', '{motor, mandos, ver')):
        assert x in t, x
        t = t.replace(x, y)
    (WEB / 'index.html').write_text(t, encoding='utf-8')
    s = (o / 'jugar_web.bat').read_text(encoding='utf-8')
    s = s.replace('San Francisco 1980', 'Boston 1981').replace('San Francisco, California Street, sábado 6 de septiembre de 1980', 'Boston, North End, sábado 4 de julio de 1981')
    (WEB / 'jugar_web.bat').write_text(s, encoding='utf-8', newline='\r\n')
    return [x for x in ('San Francisco', 'California', 'septiembre') if x.lower() in (t + s).lower()]


if __name__ == '__main__':
    WEB.mkdir(exist_ok=True)
    T = tipos()
    hierba(T)
    z, piezas = zona()
    (WEB / 'zona.json').write_text(json.dumps(z, ensure_ascii=False, indent=1), encoding='utf-8')
    (WEB / 'luz_zona.json').write_text(json.dumps(luz(piezas), ensure_ascii=False, indent=1), encoding='utf-8')
    mandos(T)
    print('piezas', piezas, '| restos de la página de origen:', pagina(), '| por donde se anda:', len(z['fabrica']['suelo']))
    comprobar_vistas()
