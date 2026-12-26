"""Paso 4, «montar»: la carpeta web (zona.json, cielo, sondas, mandos, index.html) y la fábrica de motor-web."""
import html
import json
import math
import os
import shutil
import subprocess
import sys
import wave

import numpy as np
import shapely
from PIL import Image, ImageDraw
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union

from . import sol
from .comun import RAIZ, ErrorLugar, apodo, escribir, leer
from .construir import Terreno

COLOR_PLANO = {'fuente': (110, 140, 150), 'agua': (122, 146, 160), 'calzada': (150, 142, 132), 'senda': (228, 218, 196), 'arena': (222, 206, 160), 'tierra': (186, 170, 134),
               'plaza': (212, 202, 182), 'cesped': (166, 172, 122), 'acera': (200, 194, 180), 'base': (214, 206, 186)}


def hay_sol(lugar):
    az, alt = sol.posicion(lugar.momento, lugar.plano.lat0, lugar.plano.lon0)
    if alt < 3:
        raise ErrorLugar(f'A esa hora el sol está a {alt:.1f}°: el motor solo sabe de luz de día (al menos 3° sobre el horizonte)')
    return round(az, 2), round(alt, 2)


def _libre(escena, x, y):
    return not any(Polygon(e['p']).buffer(0.8).contains(Point(x, y)) for e in escena['edificios'])


def vistas(lugar, escena, terreno):
    """Un punto de salida despejado y vistas a la altura de los ojos por las calles y caminos."""
    r = lugar.radio

    def vista(nombre, titulo, a, b, fov=70):
        return {'nombre': nombre, 'titulo': titulo, 'pos': [round(a[0], 2), round(a[1], 2), round(float(terreno(*a)) + 1.65, 2)],
                'mira': [round(b[0], 2), round(b[1], 2), round(float(terreno(*b)) + 3.0, 2)], 'fov': round(2 * math.degrees(math.atan(math.tan(math.radians(fov) / 2) * 9 / 16)), 1), 'fov_h': fov}

    puntos = []
    for c in escena['calles']:
        if c['tipo'] in ('steps', 'service'):
            continue
        linea = LineString(c['p'])
        for d in np.arange(0, linea.length, 12.0):
            p = linea.interpolate(d)
            if math.hypot(p.x, p.y) < r * 0.8 and _libre(escena, p.x, p.y):
                puntos.append((math.hypot(p.x, p.y), p.x, p.y, c))
    puntos.sort(key=lambda q: q[0])
    V, puestos = [], []
    for dist, x, y, c in puntos:
        if any(math.hypot(x - a, y - b) < r * 0.45 for a, b in puestos):
            continue
        hacia = (0.0, 0.0) if dist > 25 else (x, y + 30)
        V.append(vista(f'vista{len(V) + 1}', c.get('nombre') or f'Camino, a {dist:.0f} m del centro', (x, y), hacia))
        puestos.append((x, y))
        if len(V) == 6:
            break
    if not V:
        V = [vista('vista1', 'Centro', (0.0, -10.0), (0.0, 20.0))]
    inicio = V[0]['pos']
    V.append({'nombre': 'cenital', 'titulo': 'A vista de pájaro', 'pos': [0, -1, round(float(terreno(0, 0)) + r * 2.1, 1)], 'mira': [0, 0, round(float(terreno(0, 0)), 1)], 'fov': 52, 'fov_h': 82})
    return V, inicio


def zona(lugar, escena, terreno, web):
    az, alt = hay_sol(lugar)
    r = lugar.radio
    V, inicio = vistas(lugar, escena, terreno)
    z0 = round(float(terreno(0, 0)), 1)
    z = {'nombre': lugar.nombre, 'desvio': 0.0, 'centro': [0.0, 0.0, z0], 'radios': {'detalle': r, 'medio': r * 2},
         'sol': {'azimut': az, 'altura': alt, 'azimut_cuadricula': az, 'momento_utc': lugar.utc.strftime('%Y-%m-%dT%H:%M:%SZ')},
         'inicio': [inicio[0], inicio[1], round(inicio[2] - 1.65, 2)],
         'limite': [[round(r * math.cos(t), 1), round(r * math.sin(t), 1)] for t in np.linspace(0, 2 * math.pi, 49)[:-1]],
         'vistas': V, 'recorridos': [], 'solidos': [],
         'fabrica': {'radios': {'*': 99999}, 'fuera': [], 'niveles': {'arboles/': [28, 90], 'edificios/': [130, 320]}, 'cortes': [80, 240], 'celdas': [120, 240, 480],
                     'radio_min': {'240': 5}, 'distancia_max': {}, 'tope_objeto': 20000, 'alcance_por_radio': 260, 'instanciar': ['arboles/', 'monumentos/'],
                     'suelo': ['suelo/'], 'alturas': {'medio': int(r + 50), 'paso': 1, 'mallas': ['suelo/']}, 'troncos': {'mallas': ['arboles/'], 'radio': 0.3, 'alto_min': 3},
                     'vetos': [], 'rampas': [], 'recortes': [], 'matas': [], 'texel': {'min': 0.0022, 'por_metro': 0.0016, 'lado_sin_uso': 256, 'normal_suelo': 0.6, 'rugosidad': 0.5},
                     'rejillas_alfa': {}}}
    escribir(web / 'zona.json', z)
    return z


def luz(lugar, z, motor, web):
    """Cielo con el sol de la fecha (motor-web/fabrica/luz/cielo.py) y una rejilla de sondas sin horneado (no hace falta Blender ni GPU)."""
    sys.dont_write_bytecode = True                      # motor-web no se toca
    sys.path.insert(0, str(motor / 'fabrica' / 'luz'))
    import cielo
    import comun as luz_comun
    trabajo = lugar.carpeta / 'datos' / 'luz'
    trabajo.mkdir(parents=True, exist_ok=True)
    (web / 'datos' / 'luz').mkdir(parents=True, exist_ok=True)
    L = {'nombre': apodo(lugar.nombre), 'web': web, 'datos': web / 'datos', 'trabajo': trabajo, 'centro': z['centro'], 'sol': z['sol'], 'exposicion': 1.0,
         'niebla_densidad': 0.0002, 'niebla_altura': 300}
    cielo.cielo(L)
    c = leer(trabajo / 'cielo.json')
    cielo_h, s = np.array(c['cielo_horizontal']), np.array(c['sol'])
    abajo = np.array([0.16, 0.14, 0.09]) * (cielo_h + s * luz_comun.hacia_sol(L)[2])
    medio = lugar.radio + 60
    n = 8
    rej = {'nombre': 'zona', 'origen': [-medio, -medio, z['centro'][2] - 5], 'paso': [2 * medio / (n - 1), 2 * medio / (n - 1), 30.0], 'n': [n, n, 3], 'f': 'luz/zona.bin'}
    ab = np.zeros((3, n, n, 3, 4), np.float32)
    ab[..., 0] = (cielo_h + abajo) / 2
    ab[..., 3] = (cielo_h - abajo) / 2
    luz_comun.guardar_rejilla(L, rej, ab)
    luz_comun.escribir_luz(L, [rej])


def sonidos(carpeta):
    """Sonidos sintetizados aquí (ruido filtrado): sin grabaciones de terceros."""
    carpeta.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(1)

    def guardar(nombre, a):
        with wave.open(str(carpeta / f'{nombre}.wav'), 'wb') as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(22050)
            w.writeframes((np.clip(a, -1, 1) * 32767).astype('<i2').tobytes())

    def ruido(s, suave):
        a = np.convolve(rng.standard_normal(int(22050 * s)), np.ones(suave) / suave, 'same')
        return a / np.abs(a).max()

    guardar('viento', ruido(6, 60) * 0.25)
    guardar('ciudad', ruido(6, 220) * 0.3)
    guardar('agua', ruido(4, 5) * 0.3)
    t = np.arange(int(22050 * 0.14)) / 22050
    for pre, suave, vol in (('paso_duro_', 6, 0.45), ('paso_hierba_', 18, 0.3), ('paso_hojas_', 3, 0.25)):
        for i in range(1, 6):
            guardar(f'{pre}{i}', ruido(0.14, suave) * np.exp(-t * 38) * vol)
    for i in range(1, 34):
        t = np.arange(int(22050 * 0.25)) / 22050
        f = rng.uniform(2600, 4800)
        guardar(f'pajaro_{i:02d}', np.sin(2 * math.pi * (f * t + rng.uniform(-900, 900) * t * t)) * np.sin(math.pi * t / 0.25) ** 2 * (0.5 + 0.5 * np.sign(np.sin(2 * math.pi * 14 * t))) * 0.2)
    guardar('pato_01', np.zeros(2205))


def mandos(lugar, escena, terreno, web):
    carpeta = web / 'mandos'
    carpeta.mkdir(parents=True, exist_ok=True)
    sonidos(carpeta / 'sonido')
    medio, n = lugar.radio + 20, 1400
    im = Image.new('RGB', (n, n), COLOR_PLANO['base'])
    g = ImageDraw.Draw(im)

    def px(q):
        return [((x + medio) * n / (2 * medio), (medio - y) * n / (2 * medio)) for x, y, *_ in q]

    capas = {k: shapely.from_geojson(v) for k, v in leer(lugar.carpeta / 'datos' / 'capas.json').items()}

    def pintar(geo, color):
        if geo.geom_type == 'Polygon' and not geo.is_empty:
            g.polygon(px(geo.exterior.coords), fill=color)
            for h in geo.interiors:
                g.polygon(px(h.coords), fill=COLOR_PLANO['base'])
        for h in getattr(geo, 'geoms', []):
            pintar(h, color)

    for k in reversed(list(COLOR_PLANO)):
        pintar(capas.get(k, Polygon()), COLOR_PLANO[k])
    for e in escena['edificios']:
        g.polygon(px(e['p']), fill=(150, 108, 90), outline=(92, 64, 52))
    for a in leer(lugar.carpeta / 'salida' / 'arboles' / 'indice.json')['arboles']:
        (cx, cy), = px([(a['x'], a['y'])])
        r = 2.6 * n / (2 * medio)
        g.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(70, 90, 46))
    im.save(carpeta / 'plano.png', optimize=True)

    lado = int(2 * medio)
    blando_g = unary_union([capas.get(k, Polygon()) for k in ('cesped', 'tierra', 'arena')])
    xs = -medio + np.arange(lado) + 0.5
    X, Y = np.meshgrid(xs, xs)
    shapely.prepare(blando_g)
    shapely.contains_xy(blando_g, X, Y).astype(np.uint8).tofile(carpeta / 'blando.bin')

    nombres, tramos = {}, []
    for c in escena['calles']:
        if c.get('nombre'):
            tramos.append({'n': c['nombre'], 'p': [v for q in c['p'] for v in q]})
            largo = LineString(c['p'])
            m = largo.interpolate(0.5, normalized=True)
            if math.hypot(m.x, m.y) < lugar.radio and largo.length > nombres.get(c['nombre'], (0,))[0]:
                nombres[c['nombre']] = (largo.length, [round(m.x, 1), round(m.y, 1)])
    zonas = [{'n': s['nombre'], 'p': [v for q in s['p'] for v in q]} for s in escena['superficies'] if s.get('nombre')]
    fuentes = [s for s in escena['superficies'] if s['tipo'] == 'fuente']
    f = fuentes[0]['p'][0] if fuentes else [1e5, 1e5]
    escribir(carpeta / 'mandos.json', {'plano': {'f': 'mandos/plano.png', 'x0': -medio, 'x1': medio, 'y0': -medio, 'y1': medio},
                                       'rotulos': [{'n': k, 'p': v[1]} for k, v in nombres.items()],
                                       'blando': {'f': 'mandos/blando.bin', 'origen': [-medio, -medio], 'n': lado},
                                       'fuente': [f[0], f[1], float(terreno(0, 0))], 'lugares': {'zonas': zonas, 'tramos': tramos}})


def pagina(lugar, web):
    meses = ['enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio', 'julio', 'agosto', 'septiembre', 'octubre', 'noviembre', 'diciembre']
    m = lugar.momento
    cuando = f'{m.day} de {meses[m.month - 1]} de {m.year}, {m:%H:%M}'
    p = (RAIZ / 'plantilla' / 'index.html').read_text(encoding='utf-8')
    for k, v in {'@TITULO@': f'{lugar.nombre}, {m.year}', '@CUANDO@': cuando, '@CLAVE@': apodo(f'{lugar.nombre}-{m.year}').replace('_', '-')}.items():
        p = p.replace(k, html.escape(v))
    (web / 'index.html').write_text(p, encoding='utf-8')
    shutil.copy(lugar.carpeta / 'datos' / 'fuentes.json', web / 'fuentes.json')


def fabrica(lugar, motor, web):
    node = shutil.which('node')
    if not node:
        raise ErrorLugar('No encuentro Node.js (hace falta para la fábrica de motor-web)')
    registro = lugar.carpeta / 'datos' / 'fabrica.log'
    with open(registro, 'w', encoding='utf-8') as f:
        r = subprocess.run([node, str(motor / 'fabrica' / 'piezas' / 'fabrica.mjs'), str(web)], stdin=subprocess.DEVNULL, stdout=f, stderr=f,
                           env=dict(os.environ, PYTHONDONTWRITEBYTECODE='1', PYTHONIOENCODING='utf-8'))
    texto = registro.read_text(encoding='utf-8', errors='replace')
    if r.returncode:
        raise ErrorLugar(f'La fábrica ha fallado ({r.returncode}):\n{texto[-2000:]}')
    print(f'  fábrica terminada; registro en {registro}')


def montar(lugar):
    web = lugar.carpeta / 'web'
    web.mkdir(parents=True, exist_ok=True)
    escena = leer(lugar.carpeta / 'datos' / 'escena.json')
    terreno = Terreno(lugar.carpeta / 'datos' / 'terreno.npz')
    motor = lugar.motor_web()
    z = zona(lugar, escena, terreno, web)
    print(f'  sol: azimut {z["sol"]["azimut"]}°, altura {z["sol"]["altura"]}°')
    fabrica(lugar, motor, web)
    luz(lugar, z, motor, web)
    mandos(lugar, escena, terreno, web)
    pagina(lugar, web)
    print(f'  para abrirlo:  node "{motor / "servidor.mjs"}" "{web}"   y después http://127.0.0.1:8765/')
