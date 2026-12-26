"""Edificios: huella, altura y fachadas según la época y el tipo. El aspecto de las fachadas es siempre supuesto: ningún registro lo da."""
import hashlib

import numpy as np
from shapely.geometry import LineString, Polygon
from shapely.geometry.polygon import orient

from .malla import lineal

LADRILLOS = [(150, 72, 52), (128, 58, 44), (164, 96, 68), (118, 74, 56), (180, 130, 92), (140, 88, 72)]
PIEDRAS = [(196, 184, 160), (178, 170, 152), (210, 200, 178), (156, 130, 108)]
HORMIGONES = [(178, 174, 166), (158, 156, 150), (196, 188, 172)]
NOMBRES_COLOR = {'brick': 'ladrillo', 'stone': 'sillar', 'concrete': 'liso', 'glass': 'liso', 'plaster': 'liso', 'stucco': 'liso', 'limestone': 'sillar', 'sandstone': 'sillar'}


def azar(texto):
    return np.random.default_rng(int(hashlib.sha1(texto.encode()).hexdigest()[:8], 16))


def estilo(e):
    """Material, color y ritmo de huecos según tipo, año y altura."""
    r = azar(e['id'])
    ano, alto, tipo = e.get('ano'), e['alto'], e.get('tipo')
    s = {'vuelo': 0.35, 'planta': 3.3, 'vano': 2.3, 'ancho': 1.15, 'alto_v': 1.85, 'antepecho': 0.85, 'recerco': True, 'cornisa': True, 'bajo': 0.0}
    if tipo == 'iglesia':
        s.update(mat='sillar', color=PIEDRAS[r.integers(len(PIEDRAS))], planta=min(12, alto - 1), vano=3.6, ancho=1.3, alto_v=min(6, alto * 0.45), antepecho=2.6, nombre='piedra de templo')
    elif ano and ano >= 1975 and alto > 18:
        s.update(mat='liso', color=(120, 128, 134), planta=3.6, vano=2.0, ancho=1.75, alto_v=2.6, antepecho=0.6, recerco=False, cornisa=False, bajo=4.2, nombre='muro cortina')
    elif ano and 1945 <= ano:
        ladrillo = r.random() < 0.5
        s.update(mat='ladrillo' if ladrillo else 'liso', color=(196, 186, 170) if ladrillo else HORMIGONES[r.integers(len(HORMIGONES))],
                 planta=3.1, vano=2.9, ancho=1.9, alto_v=1.5, antepecho=0.95, recerco=False, cornisa=False, nombre='posguerra')
    elif ano and ano < 1940 and alto >= 30:
        s.update(mat='sillar', color=PIEDRAS[r.integers(len(PIEDRAS))], planta=3.5, bajo=4.5, nombre='torre de piedra y terracota')
    else:
        s.update(mat='ladrillo', color=LADRILLOS[r.integers(len(LADRILLOS))], nombre='ladrillo con ventanas de guillotina')
    m = NOMBRES_COLOR.get((e.get('material') or '').lower())
    if m:
        s['mat'] = m
    if tipo in ('retail', 'commercial', 'office') and tipo != 'iglesia':
        s['bajo'] = s['bajo'] or 4.0
    if str(e.get('color') or '').startswith('#') and len(e['color']) == 7:
        s['color'] = tuple(int(e['color'][i:i + 2], 16) for i in (1, 3, 5))
    s['color'] = tuple(float(v) for v in np.clip(np.array(s['color']) * r.uniform(0.92, 1.08), 0, 255))
    return s


def _lin(c, k=1.0):
    return (*np.clip(lineal(c) * k / 0.68, 0, 1.4), 1.0)      # la textura es gris claro (0,68 en lineal)


def fachada(m, p0, p1, z0, zs, alto, s, nivel, tapiada=False):
    """Un lado de la huella, de izquierda a derecha visto desde fuera. z0: pie del muro; zs: suelo; alto: sobre zs."""
    p0, p1 = np.array(p0, float), np.array(p1, float)
    largo = float(np.linalg.norm(p1 - p0))
    u = (p1 - p0) / largo
    n = np.array((u[1], -u[0]))
    cima = zs + alto
    col = _lin(s['color'])

    def P(a, b, c=0.0):
        q = p0 + u * a + n * c
        return (q[0], q[1], b)

    def paño(a0, a1, b0, b1, c=0.0, mat=None, color=None):
        if a1 - a0 < 1e-3 or b1 - b0 < 1e-3:
            return
        m.cuad(mat or s['mat'], P(a0, b0, c), P(a1, b0, c), P(a1, b1, c), P(a0, b1, c), [(a0 / 2, -b0 / 2), (a1 / 2, -b0 / 2), (a1 / 2, -b1 / 2), (a0 / 2, -b1 / 2)], color or col)

    pisos = []
    b = zs + s['bajo']
    while b + s['antepecho'] + s['alto_v'] + 0.35 <= cima - 0.3:
        pisos.append((b + s['antepecho'], b + s['antepecho'] + s['alto_v']))
        b += s['planta']
    vanos = int((largo - 0.5) // s['vano'])
    if tapiada or vanos < 1 or nivel >= 2:
        paño(0, largo, z0, cima)
        if nivel >= 2 and vanos >= 1 and not tapiada:
            for b0, b1 in pisos:
                paño(0.5, largo - 0.5, b0, b1, 0.03, 'vidrio_ventana', (1, 1, 1, 1))
        return
    paso = largo / vanos
    ancho = min(s['ancho'], paso - 0.35)
    huecos_a = [(paso * (i + 0.5) - ancho / 2, paso * (i + 0.5) + ancho / 2) for i in range(vanos)]
    filas = list(pisos)
    if s['bajo']:
        filas.insert(0, (zs + 0.45, zs + s['bajo'] - 0.7))
    y = z0
    prof = 0.18
    for f, (b0, b1) in enumerate(filas):
        paño(0, largo, y, b0)
        a = 0.0
        tienda = bool(s['bajo']) and f == 0
        lista = [(paso * i + 0.25, paso * (i + 1) - 0.25) for i in range(vanos)] if tienda else huecos_a
        for a0, a1 in lista:
            paño(a, a0, b0, b1)
            a = a1
            carp = _lin((222, 216, 204) if s['cornisa'] else (90, 92, 96))
            if nivel == 0:
                # jambas, dintel y alféizar; detrás, el vidrio y su carpintería
                for esquinas in (((a0, b0), (a0, b1)), ((a1, b1), (a1, b0)), ((a0, b1), (a1, b1)), ((a1, b0), (a0, b0))):
                    (xa, ya), (xb, yb) = esquinas
                    m.cuad(s['mat'], P(xa, ya, 0), P(xa, ya, -prof), P(xb, yb, -prof), P(xb, yb, 0), color=col)
                paño(a0, a1, b0, b1, -prof, 'vidrio_ventana', (1, 1, 1, 1))
                for x0, x1, y0, y1 in ((a0, a1, b0, b0 + 0.07), (a0, a1, b1 - 0.07, b1), (a0, a0 + 0.07, b0, b1), (a1 - 0.07, a1, b0, b1),
                                       (a0, a1, (b0 + b1) / 2 - 0.03, (b0 + b1) / 2 + 0.03))[3 if not tienda else 0:]:
                    paño(x0, x1, y0, y1, -prof + 0.03, 'carpinteria', carp)
                if s['recerco'] and not tienda:
                    piedra = _lin((200, 190, 170))
                    for bb, hh in ((b0 - 0.14, 0.14), (b1, 0.24)):
                        paño(a0 - 0.1, a1 + 0.1, bb, bb + hh, 0.06, 'liso', piedra)
                        m.cuad('liso', P(a0 - 0.1, bb + hh, 0.06), P(a1 + 0.1, bb + hh, 0.06), P(a1 + 0.1, bb + hh, 0), P(a0 - 0.1, bb + hh, 0), color=piedra)
            else:
                paño(a0, a1, b0, b1, -0.02, 'vidrio_ventana', (1, 1, 1, 1))
        paño(a, largo, b0, b1)
        y = b1
    paño(0, largo, y, cima)


def cornisa(m, p0, p1, z, vuelo, alto, color):
    p0, p1 = np.array(p0, float), np.array(p1, float)
    u = (p1 - p0) / np.linalg.norm(p1 - p0)
    n = np.array((u[1], -u[0]))
    a, b = p0 - u * vuelo * 0.5, p1 + u * vuelo * 0.5
    c, d = a + n * vuelo, b + n * vuelo
    m.cuad('liso', (*c, z - alto), (*d, z - alto), (*d, z), (*c, z), color=color)
    m.cuad('liso', (*c, z), (*d, z), (*p1, z + 0.02), (*p0, z + 0.02), color=color)
    m.cuad('liso', (*p0, z - alto - 0.15), (*p1, z - alto - 0.15), (*d, z - alto), (*c, z - alto), color=color)


def arco(m, poli, zs, alto, nivel):
    """Arco triunfal sobre el rectángulo mínimo de la huella: dos pilas, un vano de medio punto y el ático."""
    r = np.array(poli.minimum_rotated_rectangle.exterior.coords)[:4]
    if np.linalg.norm(r[1] - r[0]) < np.linalg.norm(r[2] - r[1]):
        r = np.roll(r, -1, 0)
    o, largo, fondo = r[0], np.linalg.norm(r[1] - r[0]), np.linalg.norm(r[2] - r[1])
    u, v = (r[1] - r[0]) / largo, (r[2] - r[1]) / fondo
    if u[0] * v[1] - u[1] * v[0] < 0:
        o, v = o + v * fondo, -v
    col = _lin((206, 200, 188))

    def P(a, c, b):
        q = o + u * a + v * c
        return (q[0], q[1], b)

    vano, imposta = largo * 0.46, alto * 0.45
    a0, a1, radio = (largo - vano) / 2, (largo + vano) / 2, vano / 2
    techo = zs + alto
    n = 16 if nivel == 0 else 6
    curva = [(largo / 2 - radio * np.cos(t), zs + imposta + radio * np.sin(t)) for t in np.linspace(0, np.pi, n + 1)]
    for c, orden in ((0.0, 1), (fondo, -1)):
        def q(pts):
            pts = pts if orden > 0 else pts[::-1]
            m.cuad('sillar', *[P(a, c, b) for a, b in pts], [(a / 2, -b / 2) for a, b in pts], col)
        q([(0, zs - 1), (a0, zs - 1), (a0, techo), (0, techo)])
        q([(a1, zs - 1), (largo, zs - 1), (largo, techo), (a1, techo)])
        for (xa, ya), (xb, yb) in zip(curva[:-1], curva[1:]):
            q([(xa, ya), (xb, yb), (xb, techo), (xa, techo)])
    interior = [(a0, zs - 1)] + curva + [(a1, zs - 1)]
    for (xa, ya), (xb, yb) in zip(interior[:-1], interior[1:]):
        m.cuad('sillar', P(xa, 0, ya), P(xa, fondo, ya), P(xb, fondo, yb), P(xb, 0, yb), color=col)
    m.cuad('sillar', P(0, fondo, zs - 1), P(0, 0, zs - 1), P(0, 0, techo), P(0, fondo, techo), color=col)
    m.cuad('sillar', P(largo, 0, zs - 1), P(largo, fondo, zs - 1), P(largo, fondo, techo), P(largo, 0, techo), color=col)
    m.cuad('liso', P(0, 0, techo), P(largo, 0, techo), P(largo, fondo, techo), P(0, fondo, techo), color=col)
    for x, y in ((0, largo),):
        for pa, pb in ((P(x, 0, 0), P(y, 0, 0)), (P(y, fondo, 0), P(x, fondo, 0))):
            cornisa(m, pa[:2], pb[:2], techo - alto * 0.18, 0.6, 0.7, col)


def construir(m, e, zs, z0, vecinos, nivel):
    """e: edificio de escena.json; zs: cota del suelo (alta); z0: pie del muro (cota más baja menos un margen); vecinos: unión de las demás huellas."""
    poli = orient(Polygon(e['p'], e.get('huecos') or []), 1.0)
    if e['tipo'] == 'arco':
        arco(m, poli, zs, e['alto'], nivel)
        return 'arco de piedra'
    s = estilo(e)
    alto = e['alto']
    for anillo in [poli.exterior, *poli.interiors]:
        pts = list(anillo.coords)
        for a, b in zip(pts[:-1], pts[1:]):
            largo = ((b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2) ** 0.5
            if largo < 0.05:
                continue
            u = ((b[0] - a[0]) / largo, (b[1] - a[1]) / largo)
            medio = LineString([(a[0] + u[1] * 0.4, a[1] - u[0] * 0.4), (b[0] + u[1] * 0.4, b[1] - u[0] * 0.4)])
            tapada = vecinos is not None and vecinos.intersection(medio).length > 0.6 * medio.length      # medianera
            fachada(m, a, b, z0, zs, alto, s, nivel, tapada)
            if s['cornisa'] and not tapada and nivel < 2 and largo > 2:
                cornisa(m, a, b, zs + alto, s['vuelo'], 0.45, _lin((172, 160, 140)))
    # azotea y antepecho
    import shapely
    for t in shapely.constrained_delaunay_triangles(poli).geoms:
        q = np.array(orient(t, 1.0).exterior.coords)[:3]
        m.anadir('liso', [(x, y, zs + alto - 0.02) for x, y in q], q / 2, [(0, 1, 2)], _lin((92, 88, 86)))
    return s['nombre']
