"""La Central Artery elevada (I-93) de 1981: tablero, vigas verdes, petos, mediana, pórticos, pilares, carteles y dos rampas.

    python -X utf8 tools/autopista.py          -> salida/autopista/

Eje: por el corredor que hoy ocupa el Greenway (la autopista se soterró debajo) y, al norte, hacia el puente alto de Charlestown.
El trazado exacto, la altura del tablero, la separación de pilares y la posición de las rampas son supuestos (ver NOTAS.md).
"""
import collections
import json
import sys
from pathlib import Path

import numpy as np
from shapely.geometry import LineString, Point, Polygon, shape
from shapely.ops import unary_union

R = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(R / 'tools'))
sys.path.insert(0, str(R / 'blender'))
import geo  # noqa: E402
from cota import cota  # noqa: E402
from kit import escribir_glb, hexa  # noqa: E402

SAL = R / 'salida/autopista'
EJE = [(250, -910), (90, -822), (-55, -745), (-175, -668), (-258, -588), (-312, -490), (-338, -385), (-355, -285), (-385, -195),
       (-445, -95), (-525, 45), (-600, 190), (-660, 330)]
RAMPAS = [  # (eje, altura en el primer punto, altura en el último; None = la del tablero)
    ([(-20, -735), (-140, -668), (-215, -600)], .3, None),
    ([(-372, -418), (-378, -320), (-392, -235)], .3, None),
]
ANCHO, ALTO, CANTO, VANO = 27.0, 11.5, 1.8, 24.0
VERDE = '#4d7a62'

prims = collections.defaultdict(list)


def cara(ranura, q, color='#ffffff', lado=3.0):
    """Cuadrilátero q (4 puntos, antihorario visto desde fuera)."""
    q = np.asarray(q, float)
    n = np.cross(q[1] - q[0], q[2] - q[0])
    n /= max(np.linalg.norm(n), 1e-9)
    e = int(np.argmax(np.abs(n)))
    ij = [k for k in range(3) if k != e]
    uv = q[:, ij] / lado * [1, -1]
    for t in ((0, 1, 2), (0, 2, 3)):
        prims[ranura].append((q[list(t)], np.tile(n, (3, 1)), uv[list(t)], np.tile(hexa(color), (3, 1))))


def barra(ranura, a, b, ancho, z0a, z1a, z0b, z1b, color, lado=3.0, tapas=True):
    """Prisma de a a b (en planta) con su sección: de z0 a z1 en cada extremo."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = (b - a) / np.linalg.norm(b - a)
    n = np.array([-d[1], d[0]]) * ancho / 2
    A, B, C, D = a - n, b - n, b + n, a + n
    p = lambda v, z: (v[0], v[1], z)
    cara(ranura, [p(A, z0a), p(B, z0b), p(B, z1b), p(A, z1a)], color, lado)
    cara(ranura, [p(C, z0b), p(D, z0a), p(D, z1a), p(C, z1b)], color, lado)
    cara(ranura, [p(A, z1a), p(B, z1b), p(C, z1b), p(D, z1a)], color, lado)
    cara(ranura, [p(A, z0a), p(D, z0a), p(C, z0b), p(B, z0b)], color, lado)
    if tapas:
        cara(ranura, [p(D, z0a), p(A, z0a), p(A, z1a), p(D, z1a)], color, lado)
        cara(ranura, [p(B, z0b), p(C, z0b), p(C, z1b), p(B, z1b)], color, lado)


def tramos(eje, paso):
    l = LineString(eje)
    s = np.r_[np.arange(0, l.length, paso), l.length]
    p = np.array([l.interpolate(v).coords[0] for v in s])
    t = np.gradient(p, axis=0)
    t /= np.linalg.norm(t, axis=1, keepdims=True)
    return s, p, np.c_[-t[:, 1], t[:, 0]]


def tablero(eje, ancho, alturas, pilares, edificios, calzadas, mediana=True):
    s, p, n = tramos(eje, 8.0)
    z = np.array([float(cota(*q)) for q in p])
    z = np.convolve(np.pad(z, 4, mode='edge'), np.ones(9) / 9, 'valid')
    z0, z1 = alturas
    h = np.interp(s, [0, s[-1]], [ALTO if z0 is None else z0, ALTO if z1 is None else z1])
    Z = z + h
    for i in range(len(s) - 1):
        def v(j, d, dz):
            q = p[j] + n[j] * d
            return (q[0], q[1], Z[j] + dz)
        w = ancho / 2
        cara('autopista_asfalto', [v(i, -w, 0), v(i + 1, -w, 0), v(i + 1, w, 0), v(i, w, 0)], '#565552', 3.0)
        cara('autopista_hormigon', [v(i, -w, -.3), v(i, w, -.3), v(i + 1, w, -.3), v(i + 1, -w, -.3)], '#8a867c')
        for lado in (-1, 1):
            a, b = p[i] + n[i] * lado * (w - .2), p[i + 1] + n[i + 1] * lado * (w - .2)
            barra('autopista_hormigon', a, b, .4, Z[i] - .3, Z[i] + 1.0, Z[i + 1] - .3, Z[i + 1] + 1.0, '#a9a396', tapas=False)
            if h[i] > CANTO + .5:
                a, b = p[i] + n[i] * lado * (w - .7), p[i + 1] + n[i + 1] * lado * (w - .7)
                barra('autopista_acero', a, b, .5, Z[i] - CANTO, Z[i] - .3, Z[i + 1] - CANTO, Z[i + 1] - .3, VERDE)
        if mediana:
            barra('autopista_hormigon', p[i], p[i + 1], .5, Z[i], Z[i] + .85, Z[i + 1], Z[i + 1] + .85, '#a9a396', tapas=False)
            for d in (-w / 3 - .5, -w * 2 / 3 + .5, w / 3 + .5, w * 2 / 3 - .5):
                if i % 2 == 0:
                    cara('autopista_pintura', [v(i, d - .08, .015), v(i + 1, d - .08, .015), v(i + 1, d + .08, .015), v(i, d + .08, .015)], '#e8e6da')
    puestos = 0
    if pilares:
        L = LineString(eje)
        for c in np.arange(VANO / 2, L.length, VANO):
            q = np.array(L.interpolate(c).coords[0])
            d = np.array(L.interpolate(min(c + 1, L.length)).coords[0]) - np.array(L.interpolate(max(c - 1, 0)).coords[0])
            d /= np.linalg.norm(d)
            m = np.array([-d[1], d[0]])
            hz = float(np.interp(c, s, h))
            zt = float(np.interp(c, s, Z))
            if hz < 3.5:
                continue
            # viga de coronación y dos fustes; si un fuste cae en una calzada o en una casa, se corre hacia dentro o se quita
            barra('autopista_acero', q - m * (ancho / 2 - .4), q + m * (ancho / 2 - .4), 1.3, zt - CANTO - 1.2, zt - CANTO,
                  zt - CANTO - 1.2, zt - CANTO, VERDE)
            for lado in (-1, 1):
                for quita in (2.5, 4.5, 6.5, 8.5):
                    f = q + m * lado * (ancho / 2 - quita)
                    if not calzadas.intersects(Point(f).buffer(.8)) and not edificios.intersects(Point(f).buffer(.8)):
                        suelo = float(cota(*f))
                        barra('autopista_acero', f - d * .45, f + d * .45, .9, suelo - .3, zt - CANTO - 1.2, suelo - .3, zt - CANTO - 1.2, VERDE, tapas=False)
                        barra('autopista_hormigon', f - d * .75, f + d * .75, 1.5, suelo - .3, suelo + .5, suelo - .3, suelo + .5, '#a9a396')
                        puestos += 1
                        break
    return s, p, n, Z, puestos


PUENTE = [(-352, -128), (-384, -73), (-504, 156), (-540, 228)]     # North Washington Street Bridge de 1900 (eje del actual)


def puente():
    """Puente de Charlestown de 1981: tablero bajo de vigas de acero sobre pilas de sillería, con barandilla."""
    s, p, n = tramos(PUENTE, 6.0)
    z = np.interp(s, [0, 60, s[-1] - 50, s[-1]], [float(cota(*PUENTE[0])), 5.6, 5.6, float(cota(*PUENTE[-1]))])
    for i in range(len(s) - 1):
        def v(j, d, dz):
            q = p[j] + n[j] * d
            return (q[0], q[1], z[j] + dz)
        cara('autopista_asfalto', [v(i, -10, 0), v(i + 1, -10, 0), v(i + 1, 10, 0), v(i, 10, 0)], '#5a5854', 3.0)
        cara('autopista_hormigon', [v(i, -10, -.4), v(i, 10, -.4), v(i + 1, 10, -.4), v(i + 1, -10, -.4)], '#77736a')
        for lado in (-1, 1):
            def seg(d, ancho, b0, b1, color, ranura='autopista_acero'):
                barra(ranura, p[i] + n[i] * lado * d, p[i + 1] + n[i + 1] * lado * d, ancho, z[i] + b0, z[i] + b1,
                      z[i + 1] + b0, z[i + 1] + b1, color, tapas=False)
            seg(8.4, 3.2, -.1, .14, '#9a968c', 'autopista_hormigon')        # acera
            seg(10.2, .5, -1.9, -.1, '#5d6660')                             # viga lateral
            seg(10.1, .12, 1.05, 1.17, '#4a534e')                           # pasamanos
            for k in np.arange(0, 6, 1.5):
                q = p[i] + (p[i + 1] - p[i]) * k / 6 + n[i] * lado * 10.1
                barra('autopista_acero', q - (.05, 0), q + (.05, 0), .1, z[i], z[i] + 1.1, z[i], z[i] + 1.1, '#4a534e')
    L = LineString(PUENTE)
    for c in np.arange(45, L.length - 30, 32):
        q = np.array(L.interpolate(c).coords[0])
        if float(cota(*q)) > -2:
            continue
        d = np.array(L.interpolate(c + 1).coords[0]) - q
        d /= np.linalg.norm(d)
        m = np.array([-d[1], d[0]])
        zt = float(np.interp(c, s, z)) - 1.9
        barra('autopista_hormigon', q - m * 11.5, q + m * 11.5, 3.0, -4.0, zt, -4.0, zt, '#8f8a7e')


def tobin():
    """Puente Tobin (1950), al fondo por el norte: celosía verde de tres vanos sobre pilas. Silueta de lejos; posición y medidas aproximadas."""
    c = np.array(geo.a_local(42.3848, -71.0473))
    d = np.array([np.sin(np.radians(28)), np.cos(np.radians(28))])
    m = np.array([-d[1], d[0]])
    paso, z = 26.0, 42.0
    for s in np.arange(-640, 640, paso):
        def alto(v):                       # cordón superior: sube sobre las dos pilas principales
            return z + 6 + 26 * np.exp(-((abs(v) - 122) / 75) ** 2) if abs(v) < 260 else z
        a, b = c + d * s, c + d * (s + paso)
        barra('autopista_acero', a, b, 16, z - 3, z, z - 3, z, VERDE, tapas=False)
        for lado in (-7.5, 7.5):
            if abs(s) < 260:
                barra('autopista_acero', a + m * lado, b + m * lado, 1.4, alto(s) - 1.2, alto(s), alto(s + paso) - 1.2, alto(s + paso), VERDE)
                barra('autopista_acero', a + m * lado, a + m * lado + d * 1.2, 1.2, z, alto(s), z, alto(s), VERDE, tapas=False)
                barra('autopista_acero', a + m * lado, b + m * lado, .9, z, z + 1, alto(s + paso) - 1, alto(s + paso), VERDE, tapas=False)
        if int(round((s + 640) / paso)) % 3 == 0 or abs(abs(s) - 122) < paso / 2:
            barra('autopista_acero', a - m * 7, a + m * 7, 4, -4, z - 3, -4, z - 3, VERDE)


def cartel(p, n, z, d_lado):
    """Pórtico con cartel verde."""
    a, b = p + n * d_lado * .5, p + n * d_lado * (ANCHO / 2 - .2)
    for q in (a, b):
        barra('autopista_acero', q - (.15, 0), q + (.15, 0), .3, z, z + 6.2, z, z + 6.2, '#8d9296')
    barra('autopista_acero', a, b, .3, z + 5.9, z + 6.2, z + 5.9, z + 6.2, '#8d9296')
    m = (a + b) / 2
    barra('autopista_cartel', m - n * 4.5, m + n * 4.5, .25, z + 4.6, z + 7.2, z + 4.6, z + 7.2, '#1f6b46')


def main():
    eds = json.loads((R / 'datos/edificios.json').read_text(encoding='utf-8'))
    edificios = unary_union([Polygon(e['p']).buffer(0) for e in eds if e['existia_1981']])
    capas = json.loads((R / 'datos/suelo/capas.json').read_text(encoding='utf-8'))
    calzadas = unary_union([Polygon(a[0], a[1:]).buffer(0) for a in capas['calzada']])
    s, p, n, Z, pil = tablero(EJE, ANCHO, (None, None), True, edificios, calzadas)
    for c in (180.0, 520.0, 820.0):
        i = int(np.searchsorted(s, c))
        for lado in (-1, 1):
            cartel(p[i], n[i], Z[i], lado)
    for eje, z0, z1 in RAMPAS:
        pil += tablero(eje, 8.0, (z0, z1), True, edificios, calzadas, mediana=False)[4]
    SAL.mkdir(parents=True, exist_ok=True)
    total, mallas = 0, {}

    def vuelca(nombre):
        nonlocal total
        escribir_glb(SAL / f'{nombre}.glb', {k: tuple(np.array([t[i] for t in v]) for i in range(4)) for k, v in prims.items()})
        total += sum(len(x) for x in prims.values())
        mallas[nombre] = dict(lods=1, colision='compleja', sombra=True, distancia_max=0, pantallas=[1.0, .25, .08])
        prims.clear()

    vuelca('central_artery')
    puente()
    vuelca('puente_charlestown')
    tobin()
    vuelca('puente_tobin')
    (SAL / 'instancias.json').write_text(json.dumps(dict(mallas=mallas, instancias={k: [[0, 0, 0, 0, 1]] for k in mallas})), encoding='utf-8')
    (SAL / 'materiales.json').write_text(json.dumps({
        'autopista_asfalto': dict(tipo='opaco', color=[1, 1, 1], color_vertice=True, lado_m=3.0, rugosidad=.9),
        'autopista_hormigon': dict(tipo='opaco', color=[1, 1, 1], color_vertice=True, lado_m=3.0, rugosidad=.85),
        'autopista_acero': dict(tipo='opaco', color=[1, 1, 1], color_vertice=True, lado_m=3.0, rugosidad=.55),
        'autopista_pintura': dict(tipo='opaco', color=[1, 1, 1], color_vertice=True, lado_m=1.0, rugosidad=.6),
        'autopista_cartel': dict(tipo='opaco', color=[1, 1, 1], color_vertice=True, lado_m=1.0, rugosidad=.5)}, indent=1), encoding='utf-8')
    choca = [e['id'] for e in eds if e['existia_1981'] and Polygon(e['p']).intersects(LineString(EJE).buffer(ANCHO / 2))]
    e = SAL / 'ESTADO.txt'
    v = int(e.read_text().strip()[1:]) + 1 if e.exists() else 1
    e.write_text(f'v{v}\n')
    print('triángulos', total, 'pilares', pil, 'longitud', round(LineString(EJE).length), 'm; edificios bajo el tablero', choca)


if __name__ == '__main__':
    main()
