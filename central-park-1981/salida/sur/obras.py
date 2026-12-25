"""Wollman cerrada, parques infantiles, respaldos de béisbol, monumentos, fuente, metro y vallas."""
import math
import random

import numpy as np

from base import B


def solera(lod, contorno):
    """Solera de la pista rota: losas de 4 m descalzadas sobre tierra, con trozos sueltos."""
    m = B()
    rnd = random.Random(7)
    pts = np.array(contorno)

    def dentro(x, y):
        c = False
        for (ax, ay), (bx, by) in zip(pts, np.roll(pts, -1, axis=0)):
            if (ay > y) != (by > y) and x < ax + (y - ay) * (bx - ax) / (by - ay):
                c = not c
        return c

    x0, y0 = pts.min(0)
    x1, y1 = pts.max(0)
    paso = 3.6
    for x in np.arange(x0, x1, paso):
        for y in np.arange(y0, y1, paso):
            if not dentro(x + paso / 2, y + paso / 2):
                continue
            if rnd.random() < 0.07:
                m.ca([(x, y, 0.03), (x + paso, y, 0.03), (x + paso, y + paso, 0.03), (x, y + paso, 0.03)], "arena", (0, 0, 1))
                for _ in range(5 if lod == 0 else 0):
                    cx, cy, s = x + rnd.uniform(0.4, 3), y + rnd.uniform(0.4, 3), rnd.uniform(0.2, 0.7)
                    z = rnd.uniform(0.1, 0.35)
                    a = [(cx - s, cy - s * 0.6), (cx + s * 0.7, cy - s), (cx + s, cy + s * 0.5), (cx - s * 0.3, cy + s)]
                    m.poli(a, 0.02, z, "hormigon", "solera")
                continue
            roto = math.hypot(x - 3, y + 2) < 17
            dz = [0.07 + (rnd.uniform(-0.05, 0.3) if roto and rnd.random() < 0.6 else rnd.uniform(-0.015, 0.02)) for _ in range(4)]
            g = 0.07 if roto else 0.015
            c = [(x + g, y + g), (x + paso - g, y + g), (x + paso - g, y + paso - g), (x + g, y + paso - g)]
            m.ca([(px, py, z) for (px, py), z in zip(c, dz)], "solera", (0, 0, 1))
            for i in range(4):
                j = (i + 1) % 4
                m.ca([(*c[i], -0.05), (*c[j], -0.05), (*c[j], dz[j]), (*c[i], dz[i])], "hormigon",
                    (c[j][1] - c[i][1], c[i][0] - c[j][0], 0))
    for i in range(len(pts)):
        a, b = pts[i], pts[(i + 1) % len(pts)]
        m.viga((*a, 0.1), (*b, 0.1), 0.45, "hormigon", 0.3)
    return m


def valla(lod, L=3.0, alto=2.2):
    """Tramo de valla de malla con poste y tubo superior."""
    m = B()
    u = L / 0.9
    for s in ((0, -1, 0), (0, 1, 0)):
        m.ca([(0, 0, 0.05), (L, 0, 0.05), (L, 0, alto - 0.05), (0, 0, alto - 0.05)], "malla", s, [(0, 0), (u, 0), (u, alto / 0.9), (0, alto / 0.9)])
    m.viga((0, 0, -0.2), (0, 0, alto + 0.05), 0.06, "hierro")
    m.viga((0, 0, alto), (L, 0, alto), 0.045, "hierro")
    return m


def cartel_obra(lod):
    m = B()
    for x in (-0.9, 0.9):
        m.viga((x, 0.03, -0.2), (x, 0.03, 1.7), 0.09, "madera")
    m.box(-1.1, -0.02, 0.85, 1.1, 0.02, 1.9, "madera")
    m.ca([(-1.08, -0.025, 0.87), (1.08, -0.025, 0.87), (1.08, -0.025, 1.88), (-1.08, -0.025, 1.88)], "c_wollman", (0, -1, 0), [(0, 0), (1, 0), (1, 1), (0, 1)])
    return m


def rejilla_beisbol(lod):
    """Respaldo de malla: tres paños en abanico con vuelo superior. El bateador queda en +y."""
    m = B()
    base = [(-5.2, 2.2), (-2.4, 0), (2.4, 0), (5.2, 2.2)]
    for (a, b) in zip(base, base[1:]):
        L = math.dist(a, b)
        u = L / 0.9
        t = ((b[0] - a[0]) / L, (b[1] - a[1]) / L)
        for s in (1, -1):
            out = (-t[1] * s, t[0] * s, 0)
            m.ca([(*a, 0.1), (*b, 0.1), (*b, 4.2), (*a, 4.2)], "malla", out, [(0, 0), (u, 0), (u, 4.6), (0, 4.6)])
            m.ca([(*a, 4.2), (*b, 4.2), (b[0] * 0.8, b[1] + 1.3, 5.2), (a[0] * 0.8, a[1] + 1.3, 5.2)], "malla", (0, -s, s), [(0, 0), (u, 0), (u, 1.8), (0, 1.8)])
        for z in (0.1, 2.1, 4.2):
            m.viga((*a, z), (*b, z), 0.06, "hierro")
        m.viga((a[0] * 0.8, a[1] + 1.3, 5.2), (b[0] * 0.8, b[1] + 1.3, 5.2), 0.06, "hierro")
    for a in base:
        m.viga((*a, -0.3), (*a, 4.2), 0.1, "hierro")
        m.viga((*a, 4.2), (a[0] * 0.8, a[1] + 1.3, 5.2), 0.07, "hierro")
    m.box(-5.5, 5.0, -0.1, -5.1, 11.0, 0.45, "madera")
    m.box(5.1, 5.0, -0.1, 5.5, 11.0, 0.45, "madera")
    return m


def anillo(m, c, r0, r1, z0, z1, mat, n=24, a0=0.0, arco=2 * math.pi):
    m.torno((c[0], c[1], 0), [(r1, z0), (r1, z1), (r0, z1), (r0, z0)], mat, n, a0, arco)


def juegos(lod, semilla=1):
    """Parque de aventuras de los sesenta-setenta: pirámide escalonada, muros circulares de hormigón, túneles, torre de troncos y arena."""
    m = B()
    rnd = random.Random(semilla)
    # arenero redondo con muro
    m.torno((0, 0, 0), [(9.0, 0.02), (0, 0.04)], "arena", 28)
    anillo(m, (0, 0), 9.0, 9.6, -0.2, 0.55, "hormigon", 32, 0.35, 5.5)
    # pirámide escalonada
    for k in range(6):
        s = 3.6 - k * 0.55
        m.box(-s - 1.0, -s + 1.0, -0.1 if k == 0 else k * 0.38, s - 1.0, s + 1.0, (k + 1) * 0.38, "hormigon")
    # montículo con túnel
    m.torno((12.5, 3, 0), [(4.2, -0.2), (3.6, 0.8), (2.4, 1.7), (1.0, 2.15), (0, 2.2)], "hormigon", 20)
    for s in (-1, 1):
        m.torno((12.5 + s * 3.75, 3, 0.0), [(0, 0)], "hueco", 3)
        m.ca([(12.5 + s * 3.95, 3 + 0.75 * math.cos(t), max(0.02, 0.85 * math.sin(t))) for t in np.linspace(0, math.pi, 10)], "hueco", (s, 0, 0.2))
    # torre de maderos apilados
    tx, ty = -12.0, -3.0
    for k in range(9):
        z = 0.12 + k * 0.27
        for d in (-1.5, 1.5):
            if k % 2:
                m.viga((tx - 1.9, ty + d, z), (tx + 1.9, ty + d, z), 0.24, "madera", 0.26)
            else:
                m.viga((tx + d, ty - 1.9, z), (tx + d, ty + 1.9, z), 0.24, "madera", 0.26)
    m.box(tx - 1.7, ty - 1.7, 2.5, tx + 1.7, ty + 1.7, 2.62, "madera", abajo=True)
    # tobogán de chapa
    m.ca([(tx + 1.7, ty - 0.45, 2.6), (tx + 5.4, ty - 0.45, 0.25), (tx + 5.4, ty + 0.45, 0.25), (tx + 1.7, ty + 0.45, 2.6)], "espejo", (0.5, 0, 1))
    for s in (-0.47, 0.47):
        m.viga((tx + 1.7, ty + s, 2.72), (tx + 5.4, ty + s, 0.37), 0.05, "hierro", 0.2)
    # postes para saltar y muros curvos
    for _ in range(22):
        x, y, h = rnd.uniform(-7, 3), rnd.uniform(-11, -8) - 1, rnd.uniform(0.25, 1.1)
        m.torno((x + 8, y - 0.5, 0), [(0.22, -0.2), (0.21, h), (0, h + 0.01)], "madera", 8)
    anillo(m, (-4, 13), 4.0, 4.5, -0.2, 1.1, "hormigon", 20, 0.6, 2.9)
    anillo(m, (7, -6), 2.6, 3.0, -0.2, 0.8, "hormigon", 16, 3.6, 3.5)
    for x in (4.0, 7.0):
        for y in (11.0,):
            for s in (-1, 1):
                m.viga((x, y + s * 0.9, -0.2), (x, y, 2.6), 0.09, "pintura_verde")
    m.viga((4.0, 11.0, 2.6), (7.0, 11.0, 2.6), 0.1, "pintura_verde")
    for x in (4.9, 6.1):
        for s in (-0.2, 0.2):
            m.viga((x + s, 11.0, 2.55), (x + s, 11.0, 0.55), 0.015, "hierro")
        m.box(x - 0.25, 10.88, 0.5, x + 0.25, 11.12, 0.55, "hierro", abajo=True)
    return m


def agua_dattner(lod):
    """Zona de agua de Richard Dattner (1973): canal circular, pilón con surtidor y gradas."""
    m = B()
    anillo(m, (0, 0), 5.0, 5.5, -0.2, 0.35, "hormigon", 32)
    anillo(m, (0, 0), 2.4, 2.8, -0.2, 0.25, "hormigon", 24, 0.5, 5.4)
    m.torno((0, 0, 0), [(5.0, 0.03), (0, 0.035)], "solera", 32)
    m.torno((0, 0, 0), [(0.8, 0), (0.6, 0.6), (0.2, 0.7), (0.15, 1.1), (0, 1.15)], "granito", 12)
    for k in range(4):
        anillo(m, (0, 0), 7.0 + k * 0.5, 7.5 + k * 0.5, -0.2, 0.2 + k * 0.28, "hormigon", 20, 1.9, 1.7)
    return m


def figura(m, x, y, z, h, mat, brazo=0.0):
    """Estatua de pie con ropa talar (simplificada): cuerpo de revolución, cabeza y brazos."""
    s = h / 3.0
    m.torno((x, y, z), [(0.46 * s, 0), (0.36 * s, 0.9 * s), (0.27 * s, 1.5 * s), (0.36 * s, 2.15 * s), (0.30 * s, 2.35 * s), (0.11 * s, 2.45 * s)], mat, 12)
    m.torno((x, y, z + 2.4 * s), [(0.09 * s, 0), (0.2 * s, 0.14 * s), (0.2 * s, 0.34 * s), (0.11 * s, 0.5 * s), (0, 0.53 * s)], mat, 10)
    for d in (-1, 1):
        sube = brazo if d > 0 else 0
        m.tubo([(x, y + d * 0.33 * s, z + 2.2 * s), (x + 0.12 * s, y + d * 0.55 * s, z + (1.7 + sube * 0.9) * s),
                (x + 0.35 * s, y + d * 0.55 * s, z + (1.35 + sube * 1.8) * s)], 0.11 * s, "sur_" + mat, 6, r2=0.06 * s, tapas=True)


def colon(lod):
    """Columbus Circle de 1981: isleta redonda con gradas, pedestal, columna con proas de bronce y Colón de mármol (1892)."""
    m = B()
    n = 32 if lod == 0 else 16
    m.torno((0, 0, 0), [(12.0, -0.4), (12.0, 0.18), (11.4, 0.2)], "granito", n)
    m.torno((0, 0, 0), [(11.4, 0.2), (0, 0.22)], "solera", n)
    for k, r in enumerate((5.0, 4.4, 3.8)):
        m.torno((0, 0, 0.22 + k * 0.28), [(r, 0), (r, 0.28), (0, 0.29)], "granito", 8, math.pi / 8)
    m.box(-2.2, -2.2, 1.0, 2.2, 2.2, 1.6, "granito")
    m.box(-1.75, -1.75, 1.6, 1.75, 1.75, 4.6, "granito")
    m.box(-2.05, -2.05, 4.6, 2.05, 2.05, 5.0, "granito", abajo=True)
    m.torno((0, 0, 5.0), [(1.3, 0), (1.15, 0.4), (0.95, 0.7), (0.88, 5.0), (0.72, 14.4), (0.95, 14.8), (1.25, 15.4), (1.25, 15.6), (0, 15.6)], "granito", 18)
    for z, s in ((8.0, 1), (11.2, -1), (14.0, 1)):
        for d in (-1, 1):
            m.box(min(d * 0.8, d * 1.9), -0.28, z, max(d * 0.8, d * 1.9), 0.28, z + 0.45, "bronce", abajo=True)
            m.viga((d * 1.85, 0, z + 0.3), (d * 2.3, 0, z + 0.75), 0.14, "bronce")
    m.box(-0.9, -0.9, 20.6, 0.9, 0.9, 21.0, "granito")
    figura(m, 0, 0, 21.0, 4.0, "pintura_blanca")
    figura(m, 0, -2.1, 5.0, 1.7, "pintura_blanca", 0.5)     # el genio alado del pedestal
    for d in (-1, 1):
        m.ca([(0, -2.1, 6.1), (d * 1.3, -2.0, 7.0), (d * 0.5, -2.05, 6.0)], "pintura_blanca", (0, -1, 0))
    for y in (-1.77, 1.77):
        m.ca([(-1.3, y, 2.2), (1.3, y, 2.2), (1.3, y, 3.8), (-1.3, y, 3.8)], "bronce", (0, y, 0))
    return m


def maine(lod):
    """Monumento del Maine (1913): pilono de granito con grupos al pie y Columbia dorada en carro de concha tirado por hipocampos."""
    m = B()
    for k in range(3):
        s = 5.6 - k * 0.55
        m.box(-s, -s * 0.8, -0.4 if k == 0 else k * 0.3, s, s * 0.8, (k + 1) * 0.3, "granito")
    m.box(-2.6, -2.0, 0.9, 2.6, 2.0, 2.4, "granito")
    m.box(-1.75, -1.35, 2.4, 1.75, 1.35, 12.0, "caliza")
    for z, s, h in ((2.4, 1.95, 0.3), (10.8, 1.95, 0.25), (12.0, 2.15, 0.45), (12.45, 1.6, 0.6)):
        m.box(-s, -s * 0.8, z, s, s * 0.8, z + h, "caliza", abajo=True)
    for y in (-1.37, 1.37):
        for k in range(10):
            z = 4.2 + k * 0.5
            m.viga((-1.2, y, z), (1.2 - (k % 3) * 0.3, y, z), 0.04, "bronce", 0.1)
    # proa, figuras del pie
    for d in (-1, 1):
        m.ca([(-1.2, d * 2.0, 2.4), (0, d * 3.9, 2.9), (0, d * 2.0, 4.0)], "caliza", (-1, d, 0.3))
        m.ca([(1.2, d * 2.0, 2.4), (0, d * 3.9, 2.9), (0, d * 2.0, 4.0)], "caliza", (1, d, 0.3))
        figura(m, 0, d * 3.0, 2.9, 2.4, "caliza", 0.3)
        figura(m, -1.6 * d, d * 1.9, 2.4, 2.8, "caliza")
        figura(m, 1.6 * d, d * 1.9, 2.4, 2.6, "caliza", 0.4)
        figura(m, d * 3.3, 0, 0.9, 2.2, "caliza")
    # grupo dorado
    m.torno((0, 0, 13.05), [(0.6, 0), (1.3, 0.45), (1.5, 0.9)], "dorado", 12)
    figura(m, -0.3, 0, 13.6, 3.0, "dorado", 0.8)
    for y in (-1.0, 0.0, 1.0):
        m.tubo([(0.6, y * 0.6, 13.4), (1.6, y, 13.9), (2.0, y * 1.1, 14.9), (2.45, y * 1.15, 14.7)], 0.3, "sur_dorado", 8, r2=0.12, tapas=True)
        for d in (-1, 1):
            m.viga((1.6, y, 13.9), (2.3, y + d * 0.2, 13.5), 0.11, "dorado")
    return m


def pulitzer(lod):
    """Fuente Pulitzer (1916): vasos escalonados de caliza y la Pomona de bronce arriba (la figura va aparte)."""
    m = B()
    n = 32 if lod == 0 else 16
    m.torno((0, 0, 0), [(10.6, -0.4), (10.6, 0.45), (10.9, 0.5), (10.9, 0.65), (10.1, 0.68), (10.1, 0.2)], "caliza", n)
    m.torno((0, 0, 0), [(10.1, 0.45), (0, 0.46)], "agua", n)
    m.torno((0, 0, 0), [(6.3, 0.2), (6.3, 0.95), (6.7, 1.05), (6.7, 1.2), (5.8, 1.22), (5.8, 0.9)], "caliza", n)
    m.torno((0, 0, 0), [(5.8, 1.05), (0, 1.06)], "agua", n)
    m.torno((0, 0, 0), [(2.2, 0.4), (1.5, 1.4), (0.9, 1.7), (0.7, 2.6), (1.0, 2.8), (3.4, 3.25), (3.6, 3.5), (3.2, 3.52), (0.9, 3.35)], "caliza", n)
    m.torno((0, 0, 0), [(3.2, 3.43), (0, 3.44)], "agua", n)
    m.torno((0, 0, 0), [(0.8, 3.3), (0.55, 4.0), (0.75, 4.2), (1.7, 4.55), (1.85, 4.75), (0.6, 4.7), (0.45, 5.3), (0.65, 5.45), (0.65, 5.7), (0, 5.72)], "caliza", n)
    for k in range(8):
        a = 2 * math.pi * k / 8
        m.torno((8.2 * math.cos(a), 8.2 * math.sin(a), 0.3), [(0.3, 0), (0.45, 0.5), (0.2, 0.75), (0, 0.9)], "caliza", 8)
    return m


def metro(lod):
    """Escalera de metro: hueco con peldaños que se hunden, barandilla de hierro verde, globos y rótulo. Se baja hacia -x."""
    m = B()
    m.ca([(-2.4, -0.9, 0.04), (2.0, -0.9, 0.04), (2.0, 0.9, 0.04), (-2.4, 0.9, 0.04)], "hueco", (0, 0, 1))
    for k in range(5):
        x = 2.0 - k * 0.32
        m.ca([(x - 0.3, -0.85, 0.05 - k * 0.001), (x, -0.85, 0.05), (x, 0.85, 0.05), (x - 0.3, 0.85, 0.05 - k * 0.001)],
            "hormigon" if k < 3 else "hierro", (0, 0, 1))
    lados = [((2.0, -1.0), (-2.5, -1.0)), ((-2.5, -1.0), (-2.5, 1.0)), ((-2.5, 1.0), (2.0, 1.0))]
    for a, b in lados:
        L = math.dist(a, b)
        n = int(L / (0.14 if lod == 0 else 0.7))
        for i in range(n + 1):
            p = (a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n)
            m.viga((*p, 0), (*p, 1.05), 0.025 if lod == 0 else 0.05, "pintura_verde")
        for z in (0.12, 1.05):
            m.viga((*a, z), (*b, z), 0.07, "pintura_verde")
    for y in (-1.0, 1.0):
        m.viga((2.05, y, -0.2), (2.05, y, 2.35), 0.09, "pintura_verde")
        m.torno((2.05, y, 2.35), [(0.05, 0), (0.19, 0.12), (0.21, 0.24), (0.16, 0.36), (0, 0.42)], "globo", 10)
    m.ca([(2.07, -0.95, 1.55), (2.07, 0.95, 1.55), (2.07, 0.95, 1.95), (2.07, -0.95, 1.95)], "c_metro", (1, 0, 0), [(0, 0), (1, 0), (1, 1), (0, 1)])
    m.ca([(2.03, -0.95, 1.55), (2.03, 0.95, 1.55), (2.03, 0.95, 1.95), (2.03, -0.95, 1.95)], "hierro", (-1, 0, 0))
    return m


def luces(lod, troncos):
    """Guirnaldas de bombillas enrolladas en los troncos y ramas bajas (Tavern on the Green)."""
    m = B()
    rnd = random.Random(11)
    paso = 1 if lod == 0 else (3 if lod == 1 else 9)
    for x, y, z in troncos:
        pts = []
        for i in range(70):
            a = i * 0.9
            pts.append((x + 0.34 * math.cos(a), y + 0.34 * math.sin(a), z + 0.3 + i * 0.05))
        for r in range(4):
            a = r * 1.6 + rnd.random()
            for i in range(12):
                d = 0.4 + i * 0.22
                pts.append((x + d * math.cos(a), y + d * math.sin(a), z + 3.4 + i * 0.14 + rnd.uniform(-0.1, 0.1)))
        for p in pts[::paso]:
            s = 0.028 if lod == 0 else 0.05
            m.torno(p, [(0, -s * 1.5), (s, 0), (0, s * 1.5)], "luz", 3, suave=False)
    return m
