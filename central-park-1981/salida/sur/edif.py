"""Edificios: Dairy, ajedrez, carrusel, Tavern, caseta de Mineral Springs, Heckscher, Arsenal y zoo de 1934."""
import math
import random

import numpy as np

from base import B


def dairy(lod):
    m = B()
    # casa de piedra (mitad norte): nave este-oeste y cuerpo saliente
    x0, x1, y0, y1, ze, zc = -9.8, 10.3, -0.3, 8.0, 3.9, 8.4
    goticas = lambda L: m.fila(L, 1.0, 2.7, 1.1, 3.2, True)
    m.pared((x0, y0), (x1, y0), -0.6, ze, "gneis", [(s, 1.6, 0.05, 3.1, True, "p") for s in (4.0, 10.0, 16.0)], lod, piedra="arenisca", marco="pintura_roja")
    m.pared((x1, y1), (x0, y1), -0.6, ze, "gneis", [h for h in goticas(20.1) if not 5.5 < h[0] < 17.0], lod, piedra="arenisca", marco="pintura_crema")
    for p, q in (((x1, y0), (x1, y1)), ((x0, y1), (x0, y0))):
        m.pared(p, q, -0.6, ze, "gneis", [(2.3, 0.9, 1.1, 3.1, True, "v"), (6.0, 0.9, 1.1, 3.1, True, "v")], lod, piedra="arenisca", marco="pintura_crema")
    m.dos_aguas(x0, y0, x1, y1, ze, zc, "x", "pizarra_bandas", "gneis", 0.5, lod)
    # cuerpo norte con hastial y rosetón
    m.pared((4.1, 11.2), (-6.5, 11.2), -0.6, ze, "gneis", [(s, 1.05, 1.0, 3.3, True, "v") for s in (3.6, 5.3, 7.0)], lod, piedra="arenisca", marco="pintura_crema")
    m.pared((-6.5, 11.2), (-6.5, 8.0), -0.6, ze, "gneis", [], lod)
    m.pared((4.1, 8.0), (4.1, 11.2), -0.6, ze, "gneis", [], lod)
    m.dos_aguas(-6.5, 4.0, 4.1, 11.2, ze, 8.6, "y", "pizarra_bandas", "gneis", 0.45, lod)
    for x, y in ((-1.2, 11.24),):
        m.torno_y = None
        ang = [2 * math.pi * k / 16 for k in range(16)]
        m.ca([(x + 0.55 * math.cos(a), y, 5.6 + 0.55 * math.sin(a)) for a in ang], "vidrio", (0, 1, 0))
        for a, b in zip(ang, ang[1:] + ang[:1]):
            m.viga((x + 0.65 * math.cos(a), y, 5.6 + 0.65 * math.sin(a)), (x + 0.65 * math.cos(b), y, 5.6 + 0.65 * math.sin(b)), 0.18, "arenisca")
        for a in ang[::4]:
            m.viga((x, y + 0.02, 5.6), (x + 0.55 * math.cos(a), y + 0.02, 5.6 + 0.55 * math.sin(a)), 0.05, "pintura_crema")
    # chimeneas
    for cx in (-7.0, 7.8):
        m.box(cx - 0.45, 5.4, 6.0, cx + 0.45, 6.3, 9.3, "gneis")
        m.box(cx - 0.55, 5.3, 9.3, cx + 0.55, 6.4, 9.5, "arenisca")
    # loggia de madera policromada (mitad sur)
    m.box(-9.9, -9.0, -0.8, 9.9, -0.3, 0.18, "gneis")
    m.box(-3.1, -11.0, -0.8, 3.1, -9.0, 0.18, "gneis")
    perim = [(-9.6, -0.3), (-9.6, -8.7), (-3.0, -8.7), (-3.0, -10.7), (3.0, -10.7), (3.0, -8.7), (9.6, -8.7), (9.6, -0.3)]
    for i in range(len(perim) - 1):
        a, b = np.array(perim[i], float), np.array(perim[i + 1], float)
        L = np.linalg.norm(b - a)
        n = max(1, round(L / 2.2)) if not (a[1] == -10.7 and b[1] == -10.7) else 2
        for k in range(n + 1):
            p = a + (b - a) * k / n
            m.box(p[0] - 0.11, p[1] - 0.11, 0.18, p[0] + 0.11, p[1] + 0.11, 2.85, "pintura_crema", arriba=False)
            if lod == 0:
                m.box(p[0] - 0.15, p[1] - 0.15, 0.18, p[0] + 0.15, p[1] + 0.15, 0.55, "pintura_verde")
                m.box(p[0] - 0.16, p[1] - 0.16, 2.2, p[0] + 0.16, p[1] + 0.16, 2.34, "pintura_roja")
        for k in range(n):
            p, q = a + (b - a) * k / n, a + (b - a) * (k + 1) / n
            m.viga((*p, 2.95), (*q, 2.95), 0.18, "pintura_verde", 0.24)
            if lod == 2:
                continue
            # arco apuntado calado: dos jabalcones curvos, borde rojo sobre crema
            for s, e in ((p, q), (q, p)):
                pts = [(s + (e - s) * u, 2.0 + 0.85 * math.sin(u * math.pi)) for u in (0.04, 0.12, 0.24, 0.38, 0.5)]
                for (c0, z0), (c1, z1) in zip(pts, pts[1:]):
                    m.viga((*c0, z0), (*c1, z1), 0.07, "pintura_crema", 0.13)
                    if lod == 0:
                        m.viga((*c0, z0 - 0.1), (*c1, z1 - 0.1), 0.05, "pintura_roja", 0.06)
            if lod == 0:
                m.viga((*p, 1.0), (*q, 1.0), 0.09, "pintura_verde")
                m.viga((*p, 0.35), (*q, 0.35), 0.07, "pintura_verde")
                nb = max(2, int(np.linalg.norm(q - p) / 0.32))
                for j in range(nb):
                    u0, u1 = p + (q - p) * j / nb, p + (q - p) * (j + 1) / nb
                    m.viga((*u0, 0.35), (*u1, 1.0), 0.04, "pintura_crema")
                    m.viga((*u1, 0.35), (*u0, 1.0), 0.04, "pintura_crema")
    m.dos_aguas(-9.8, -8.9, 9.8, -0.3, 3.1, 6.3, "x", "pizarra_bandas", "pintura_crema", 0.55, lod)
    m.dos_aguas(-3.1, -10.9, 3.1, -4.0, 3.1, 6.6, "y", "pizarra_bandas", None, 0.5, lod)
    if lod < 2:
        # hastial calado de la loggia
        for z in (3.3, 4.2, 5.1):
            w = 3.1 * (6.6 - z) / 3.5
            m.viga((-w, -10.95, z), (w, -10.95, z), 0.1, "pintura_roja")
        for x in (-2, -1, 0, 1, 2):
            m.viga((x, -10.95, 3.1), (x * 0.45, -10.95, 6.6 - 3.5 * abs(x * 0.45) / 3.1), 0.08, "pintura_crema")
    m.ca([(-1.1, -10.98, 2.95), (1.1, -10.98, 2.95), (1.1, -10.98, 3.5), (-1.1, -10.98, 3.5)], "c_dairy", (0, -1, 0),
        [(0, 0), (1, 0), (1, 1), (0, 1)])
    return m


def ajedrez(lod):
    m = B()
    oct_ = [(6.15 * math.cos(math.radians(a)), 6.15 * math.sin(math.radians(a))) for a in range(-52 + 0, 308, 45)]
    for i in range(8):
        a, b = oct_[i], oct_[(i + 1) % 8]
        L = math.dist(a, b)
        hs = [(L / 2, 1.3, 0.05, 2.7, False, "p")] if i % 4 == 0 else [(L / 2, 2.6, 0.95, 2.75, False, "v")]
        m.pared(a, b, -0.5, 3.4, "ladrillo", hs, lod, marco="pintura_verde", piedra="granito")
    m.poli([(x * 1.02, y * 1.02) for x, y in oct_], 3.4, 3.65, "granito")
    m.piramide([(x * 1.0, y * 1.0) for x, y in oct_], 3.75, 5.9, "pizarra", 0.8)
    m.torno((0, 0, 5.7), [(0.5, 0), (0.5, 0.5), (0.7, 0.55), (0.1, 1.1), (0, 1.2)], "cobre", 8)
    return m


def mesa_ajedrez(lod):
    m = B()
    m.torno((0, 0, 0), [(0.28, -0.1), (0.2, 0.1), (0.13, 0.65)], "hormigon", 8)
    m.box(-0.45, -0.45, 0.65, 0.45, 0.45, 0.74, "hormigon", abajo=True)
    if lod == 0:
        for i in range(8):
            for j in range(8):
                x, y = -0.28 + i * 0.07, -0.28 + j * 0.07
                m.ca([(x, y, 0.742), (x + 0.07, y, 0.742), (x + 0.07, y + 0.07, 0.742), (x, y + 0.07, 0.742)],
                    "hierro" if (i + j) % 2 else "pintura_crema", (0, 0, 1))
    for sx in (-0.85, 0.85):
        m.torno((sx, 0, 0), [(0.16, -0.1), (0.11, 0.1), (0.11, 0.38), (0.2, 0.4), (0.2, 0.47), (0, 0.47)], "hormigon", 8)
    return m


def carrusel(lod):
    m = B()
    o = [(4.9, -10.9), (10.9, -4.8), (10.9, 4.8), (4.9, 10.9), (-4.9, 10.9), (-10.9, 4.8), (-10.9, -4.8), (-4.9, -10.9)]
    for i in range(8):
        a, b = o[i], o[(i + 1) % 8]
        L = math.dist(a, b)
        t = ((b[0] - a[0]) / L, (b[1] - a[1]) / L)
        # arcos abiertos con reja: ladrillo con bandas de piedra
        hs = [(L * f, L * 0.36, 0.02, 3.5, True, "a") for f in (0.27, 0.73)]
        m.pared(a, b, -0.5, 4.3, "ladrillo", hs, lod, fondo=0.45, piedra="caliza")
        m.pared((b[0] - t[1] * 0.45, b[1] + t[0] * 0.45), (a[0] - t[1] * 0.45, a[1] + t[0] * 0.45), 0, 4.3, "ladrillo",
                [(L * f, L * 0.36, 0.02, 3.5, True, "a") for f in (0.27, 0.73)], lod, fondo=0.01, piedra="caliza")
        if lod == 0:
            for s, w, zb, zt, *_ in hs:
                for k in range(int(w / 0.22) + 1):
                    x = a[0] + t[0] * (s - w / 2 + k * 0.22), a[1] + t[1] * (s - w / 2 + k * 0.22)
                    if i % 2:       # la mitad de los vanos con la reja corrida
                        m.viga((*x, 0), (*x, 2.3), 0.025, "hierro")
                if i % 2:
                    for z in (0.15, 2.25):
                        m.viga((a[0] + t[0] * (s - w / 2), a[1] + t[1] * (s - w / 2), z),
                               (a[0] + t[0] * (s + w / 2), a[1] + t[1] * (s + w / 2), z), 0.05, "hierro")
        for z, h in ((2.55, 0.14), (4.3, 0.3)):
            if lod == 0 or z > 4:
                if z > 4:
                    m.viga((*a, z + 0.1), (*b, z + 0.1), 0.6, "caliza", h)
    m.piramide(o, 4.55, 7.6, "pizarra", 0.7)
    m.torno((0, 0, 7.3), [(2.2, 0), (2.2, 0.9), (2.6, 1.0), (0.9, 1.7), (0.15, 2.0), (0.06, 2.9), (0, 3.0)], "cobre", 8, math.pi / 8)
    m.ca([(x * 0.97, y * 0.97, 0.03) for x, y in o], "solera", (0, 0, 1))
    return m


def tiovivo(lod):
    """Plataforma, mástiles, cielo y coronación (los caballos van aparte)."""
    m = B()
    n = 24 if lod == 0 else 12
    m.torno((0, 0, 0), [(8.0, 0.0), (8.0, 0.28), (0, 0.3)], "madera", n)
    m.torno((0, 0, 0), [(2.6, 0.3), (2.6, 3.4)], "espejo", 16)
    for k in range(16):
        a = 2 * math.pi * k / 16
        m.viga((2.63 * math.cos(a), 2.63 * math.sin(a), 0.3), (2.63 * math.cos(a), 2.63 * math.sin(a), 3.4), 0.12, "dorado")
    for i in range(n):
        a, b = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
        for r, z0, z1, mat in ((8.1, 3.35, 3.85, "pintura_roja" if i % 2 else "pintura_crema"),):
            p, q = (r * math.cos(a), r * math.sin(a)), (r * math.cos(b), r * math.sin(b))
            m.ca([(*p, z0), (*q, z0), (*q, z1), (*p, z1)], mat, (p[0], p[1], 0))
            m.ca([(*p, z1), (*q, z1), (0, 0, 4.9)], "rayas", (p[0], p[1], 5))
            m.ca([(*p, z0), (*q, z0), (0, 0, 3.7)], "pintura_crema", (0, 0, -1))
            if lod == 0:
                c = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
                m.torno((*c, 3.78), [(0, 0), (0.09, 0.09), (0, 0.18)], "luz", 4)
                m.viga((*p, 3.36), (*q, 3.36), 0.08, "dorado")
    for k in range(20):
        a = 2 * math.pi * k / 20
        for r in (4.3, 5.8, 7.2):
            if lod == 0 or r > 7:
                x, y = r * math.cos(a + r), r * math.sin(a + r)
                m.viga((x, y, 0.28), (x, y, 3.45), 0.05, "dorado")
    return m


def casa(m, x0, y0, x1, y1, h, zc, eje, muro, tejado, lod, vent=(1.2, 2.6, 0.9, 2.5), arco=False, plantas=1, marco="pintura_blanca", piedra="caliza"):
    """Cuerpo rectangular con ventanas por los cuatro lados y tejado a dos aguas."""
    w, sep, zb, zt = vent
    c = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    for i in range(4):
        a, b = c[i], c[(i + 1) % 4]
        L = math.dist(a, b)
        hs = []
        for p in range(plantas):
            hs += m.fila(L, w, sep, zb + p * h / plantas, zt + p * h / plantas, arco)
        m.pared(a, b, -0.6, h, muro, hs, lod, marco=marco, piedra=piedra)
    if eje:
        m.dos_aguas(x0, y0, x1, y1, h, zc, eje, tejado, muro, 0.45, lod, canto=marco)
    else:
        m.piramide(c, h, zc, tejado, 0.6, canto=marco)


def tavern(lod):
    """Redil victoriano de ladrillo (1870) en U, alrededor del patio."""
    m = B()
    # cuerpos según la huella de OSM (marco girado -16,3°)
    casa(m, -29.0, -12.0, -15.0, 16.0, 4.2, 8.4, "y", "ladrillo", "pizarra", lod, (1.0, 2.4, 1.0, 3.0), True, marco="pintura_verde")
    casa(m, -15.0, -12.5, -2.3, -2.0, 3.8, 7.0, "x", "ladrillo", "pizarra", lod, (1.1, 2.3, 0.9, 2.7), marco="pintura_verde")
    casa(m, -1.0, -25.0, 17.0, -17.5, 4.0, 7.6, "x", "ladrillo", "pizarra", lod, (1.0, 2.2, 1.0, 2.9), True, marco="pintura_verde")
    casa(m, 2.0, 19.0, 24.7, 26.6, 4.0, 7.6, "x", "ladrillo", "pizarra", lod, (1.0, 2.2, 1.0, 2.9), True, marco="pintura_verde")
    casa(m, -13.0, -20.0, -4.0, -12.0, 4.6, 8.2, "y", "ladrillo", "pizarra", lod, (1.0, 2.3, 1.1, 3.1), True, marco="pintura_verde")
    for x, y in ((-22, -8), (-22, 10), (8, -21), (14, 23), (-9, -16)):
        m.box(x - 0.5, y - 0.4, 6.0, x + 0.5, y + 0.4, 9.4, "ladrillo")
        m.box(x - 0.6, y - 0.5, 9.4, x + 0.6, y + 0.5, 9.6, "caliza")
    # toldo de entrada
    for i in range(8):
        y0 = -4.0 + i
        m.ca([(-31.5, y0, 2.5), (-29.0, y0, 3.3), (-29.0, y0 + 1, 3.3), (-31.5, y0 + 1, 2.5)], "rayas_v", (-0.3, 0, 1))
    for y in (-4.0, 4.0):
        m.viga((-31.4, y, -0.3), (-31.4, y, 2.5), 0.07, "dorado")
    return m


def crystal(lod):
    """Crystal Room (LeRoy, 1976): pabellón acristalado de montantes blancos, cubierta de vidrio a varias aguas y arañas."""
    m = B()
    n = 12
    pts = [(9.0 * math.cos(2 * math.pi * k / n), 7.5 * math.sin(2 * math.pi * k / n)) for k in range(n)]
    for k in range(n):
        a, b = np.array(pts[k]), np.array(pts[(k + 1) % n])
        L = np.linalg.norm(b - a)
        m.pared(a, b, -0.3, 0.55, "ladrillo", [], lod)
        m.ca([(*a, 0.55), (*b, 0.55), (*b, 3.9), (*a, 3.9)], "cristal", (a[0] + b[0], a[1] + b[1], 0))
        nm = max(2, int(L / 0.9))
        for j in range(nm + 1):
            p = a + (b - a) * j / nm
            if lod < 2 or j == 0:
                m.viga((*p, 0.55), (*p, 3.9), 0.14 if j in (0, nm) else 0.06, "pintura_blanca")
        for z in (0.6, 3.0, 3.9):
            m.viga((*a, z), (*b, z), 0.1, "pintura_blanca", 0.16)
        c = (0, 0, 6.6)
        m.ca([(*(a * 1.04), 3.95), (*(b * 1.04), 3.95), c], "cristal", (a[0] + b[0], a[1] + b[1], 8))
        m.viga((*(a * 1.04), 3.98), c, 0.09, "pintura_blanca")
        if lod == 0:
            for f in (0.33, 0.66):
                p, q = a * 1.04 * (1 - f), b * 1.04 * (1 - f)
                m.viga((*p, 3.95 + 2.65 * f), (*q, 3.95 + 2.65 * f), 0.05, "pintura_blanca")
    m.torno((0, 0, 6.5), [(0.7, 0), (0.7, 0.6), (0.9, 0.65), (0.1, 1.3), (0.05, 2.0), (0, 2.05)], "cobre", 8)
    m.ca([(x, y, 0.05) for x, y in pts], "solera", (0, 0, 1))
    if lod < 2:
        for x, y in ((0, 0), (4, 2), (-4, 2), (4, -2), (-4, -2)):
            m.viga((x, y, 3.4), (x, y, 5.0), 0.04, "dorado")
            for k in range(8):
                a = 2 * math.pi * k / 8
                m.viga((x, y, 3.4), (x + 0.6 * math.cos(a), y + 0.6 * math.sin(a), 3.55), 0.035, "dorado")
                m.torno((x + 0.6 * math.cos(a), y + 0.6 * math.sin(a), 3.55), [(0, 0), (0.07, 0.1), (0, 0.22)], "luz", 4)
        random.seed(3)
        for _ in range(16):
            x, y = random.uniform(-6.5, 6.5), random.uniform(-5, 5)
            m.torno((x, y, 0), [(0.3, 0), (0.05, 0.1), (0.05, 0.74), (0.62, 0.75), (0.62, 0.77), (0, 0.77)], "pintura_blanca", 8)
    return m


def mineral(lod):
    """Caseta de concesión de Mineral Springs (años sesenta): baja, de ladrillo, cubierta plana con vuelo."""
    m = B()
    casa_ = [(-15.0, -5.5), (15.0, -5.5), (15.0, 5.5), (-15.0, 5.5)]
    for i in range(4):
        a, b = casa_[i], casa_[(i + 1) % 4]
        L = math.dist(a, b)
        hs = m.fila(L, 2.2, 3.3, 1.05, 2.6) if i != 2 else [(L / 2, 1.2, 0.05, 2.4, False, "p")]
        m.pared(a, b, -0.5, 3.1, "ladrillo", hs, lod, marco="pintura_verde", piedra="granito")
    m.box(-16.8, -7.6, 3.1, 16.8, 6.4, 3.45, "hormigon", abajo=True)
    m.box(-15.0, -5.5, 3.45, 15.0, 5.5, 3.55, "solera")
    for x in (-16, -8, 0, 8, 16):
        m.viga((x, -7.2, -0.3), (x, -7.2, 3.1), 0.1, "pintura_verde")
    return m


def heckscher_casa(lod):
    """Edificio de aseos de Heckscher (1934): piedra y ladrillo, cubierta de cuatro aguas."""
    m = B()
    casa(m, -8.4, -8.6, 8.4, 8.6, 4.2, 7.4, None, "gneis", "pizarra", lod, (1.0, 2.6, 1.2, 3.0), True, marco="pintura_verde", piedra="arenisca")
    for y in (-8.65, 8.65):
        m.ca([(-1.2, y, -0.3), (1.2, y, -0.3), (1.2, y, 2.4), (-1.2, y, 2.4)], "pintura_verde", (0, y, 0))
    return m


def aseos(lod):
    m = B()
    casa(m, -5.0, -3.5, 5.0, 3.5, 3.0, 4.6, "x", "ladrillo", "pizarra", lod, (0.8, 2.4, 1.6, 2.4), marco="pintura_verde", piedra="granito")
    return m


def arsenal(lod, L=58.0, A=17.0):
    """The Arsenal (1847-51): ladrillo oscuro, cinco plantas, torres semioctogonales y coronación almenada. Eje largo en y."""
    m = B()
    H = 15.0
    x0, x1, y0, y1 = -A / 2, A / 2, -L / 2, L / 2
    c = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    for i in range(4):
        a, b = c[i], c[(i + 1) % 4]
        d = math.dist(a, b)
        hs = []
        for zb, zt, arco in ((0.8, 2.6, False), (3.8, 6.2, True), (7.4, 9.6, False), (10.8, 12.9, False)):
            hs += m.fila(d, 1.15, 3.3, zb, zt, arco, margen=4.2 if d > 30 else 3.4)
        if i in (1, 3):
            hs = [h for h in hs if not (abs(h[0] - d / 2) < 1.8 and h[2] < 6)] + [(d / 2, 2.6, 0.1, 4.8, True, "p")]
        m.pared(a, b, -0.8, H, "ladrillo_arsenal", hs, lod, marco="pintura_blanca", piedra="arenisca", fino=lod == 0 and i in (1, 3))
        t = ((b[0] - a[0]) / d, (b[1] - a[1]) / d)
        P = lambda s, z, o=0.0: (a[0] + t[0] * s + t[1] * o, a[1] + t[1] * s - t[0] * o, z)
        m.viga(P(0, H - 0.3, 0.12), P(d, H - 0.3, 0.12), 0.3, "arenisca", 0.3)
        m.viga(P(0, 3.2, 0.06), P(d, 3.2, 0.06), 0.16, "arenisca", 0.2)
        k = 0.4
        while k < d - 0.9:
            m.viga(P(k, H + 0.3, -0.2), P(k + 0.85, H + 0.3, -0.2), 0.45, "ladrillo_arsenal", 0.6)
            if lod == 0:
                m.viga(P(k - 0.03, H + 0.65, -0.2), P(k + 0.88, H + 0.65, -0.2), 0.55, "arenisca", 0.1)
            k += 1.6
    m.ca([(x, y, H - 0.1) for x, y in c], "solera", (0, 0, 1))
    for cx, cy in [(x, y) for x in (x0, x1) for y in (y0 + 1.6, y1 - 1.6)] + [(x, y) for x in (x0 - 0.0, x1) for y in (-4.6, 4.6)]:
        grande = abs(cy) > 10
        r, h = (2.9, 19.0) if grande else (1.7, 17.2)
        oc = [(cx + r * math.cos(math.pi / 8 + k * math.pi / 4), cy + r * math.sin(math.pi / 8 + k * math.pi / 4)) for k in range(8)]
        for i in range(8):
            a, b = oc[i], oc[(i + 1) % 8]
            d = math.dist(a, b)
            hs = [(d / 2, 0.6, zb, zb + 1.7, True, "v") for zb in (4.0, 7.6, 11.0, 15.6)[: 4 if grande else 3] if zb + 1.7 < h - 0.8]
            m.pared(a, b, -0.8, h, "ladrillo_arsenal", hs, lod, fondo=0.18, piedra="arenisca", fino=False)
            if lod < 2:
                m.viga((*a, h - 0.4), (*b, h - 0.4), 0.45, "arenisca", 0.3)
                mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
                m.box(mid[0] - 0.3, mid[1] - 0.3, h, mid[0] + 0.3, mid[1] + 0.3, h + 0.7, "ladrillo_arsenal")
        m.ca([(x, y, h) for x, y in oc], "solera", (0, 0, 1))
    for sx in (x0, x1):
        s = -1 if sx < 0 else 1
        for k in range(8):
            m.box(min(sx, sx + s * (3.2 - 0.4 * k)), -2.4, -0.8 + 0.0, max(sx, sx + s * (3.2 - 0.4 * k)), 2.4, -0.05 + 0.02 * k, "granito")
    m.viga((0, 0, H), (0, 0, H + 7), 0.1, "pintura_blanca")
    return m


def pabellon(lod, L=38.0, A=9.0, ventanas_norte=True):
    """Pabellón de animales de Embury (1934): ladrillo, zócalo de granito, friso de caliza y cubierta de poca pendiente."""
    m = B()
    H = 5.4
    x0, x1, y0, y1 = -L / 2, L / 2, -A / 2, A / 2
    c = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    for i in range(4):
        a, b = c[i], c[(i + 1) % 4]
        d = math.dist(a, b)
        hs = m.fila(d, 1.8, 3.6, 0.9, 3.7, True, margen=1.4)
        if i % 2 == 0 and hs:
            k = len(hs) // 2
            hs[k] = (hs[k][0], 2.2, 0.05, 3.8, True, "p")
        m.pared(a, b, -0.6, H, "ladrillo_zoo", hs, lod, marco="pintura_verde", piedra="caliza")
        t = ((b[0] - a[0]) / d, (b[1] - a[1]) / d)
        P = lambda s, z, o=0.0: (a[0] + t[0] * s + t[1] * o, a[1] + t[1] * s - t[0] * o, z)
        n = (t[1], -t[0], 0)
        u = d / 6.4
        m.ca([P(0, 4.25, 0.03), P(d, 4.25, 0.03), P(d, 5.05, 0.03), P(0, 5.05, 0.03)], "friso", n, [(0, 0), (u, 0), (u, 1), (0, 1)])
        m.viga(P(-0.1, 0.25, 0.06), P(d + 0.1, 0.25, 0.06), 0.12, "granito", 0.6)
        if lod < 2:
            for z, o, h in ((4.18, 0.08, 0.12), (5.14, 0.1, 0.16), (H + 0.05, 0.18, 0.2)):
                m.viga(P(-o, z, o), P(d + o, z, o), 0.14, "caliza", h)
    m.piramide(c, H + 0.15, H + 2.0, "pizarra", 0.35, canto="pintura_verde") if L < 14 else m.dos_aguas(
        x0, y0, x1, y1, H + 0.15, H + 2.1, "x", "pizarra", "ladrillo_zoo", 0.3, lod, canto="pintura_verde")
    for x in (x0 + 0.5, x1 - 0.5):
        for y in (y0 + 0.5, y1 - 0.5):
            m.box(x - 0.6, y - 0.6, H, x + 0.6, y + 0.6, H + 1.1, "caliza")
            m.torno((x, y, H + 1.1), [(0.35, 0), (0.45, 0.35), (0.2, 0.6), (0, 0.75)], "caliza", 8)
    return m


def cafeteria(lod):
    """Cafetería del lado oeste: cuerpo de ladrillo, terraza alta sobre muro y sombrillas de rayas (van aparte). Mira a +x."""
    m = B()
    m.pared((-9, -20), (-2, -20), -0.6, 6.0, "ladrillo_zoo", [], lod)
    m.pared((-2, 20), (-9, 20), -0.6, 6.0, "ladrillo_zoo", [], lod)
    m.pared((-9, 20), (-9, -20), -0.6, 6.0, "ladrillo_zoo", m.fila(40, 1.4, 3.4, 1.0, 3.4, True), lod)
    m.pared((-2, -20), (-2, 20), 2.6, 6.0, "ladrillo_zoo", m.fila(40, 1.8, 3.2, 2.65, 5.1, True, "v"), lod)
    m.ca([(-9, -20, 6.0), (-2, -20, 6.0), (-2, 20, 6.0), (-9, 20, 6.0)], "solera", (0, 0, 1))
    k = -19.7
    while k < 19:
        m.box(-2.45, k, 6.0, -2.0, k + 0.8, 6.55, "caliza")
        k += 1.5
    m.ca([(-1.9, -5, 5.25), (-1.9, 5, 5.25), (-1.9, 5, 5.95), (-1.9, -5, 5.95)], "c_cafe", (1, 0, 0), [(0, 0), (1, 0), (1, 1), (0, 1)])
    # terraza
    m.ca([(-2, -20, 2.6), (8, -20, 2.6), (8, 20, 2.6), (-2, 20, 2.6)], "solera", (0, 0, 1))
    m.pared((8, -20), (8, 20), -0.6, 2.6, "gneis", [], lod)
    m.pared((-2, -20), (8, -20), -0.6, 2.6, "gneis", [], lod)
    m.pared((8, 20), (-2, 20), -0.6, 2.6, "gneis", [], lod)
    for y0 in (-20.0, 20.0):
        m.viga((-2, y0, 3.55), (8, y0, 3.55), 0.07, "hierro")
    m.viga((8, -20, 2.66), (8, 20, 2.66), 0.45, "caliza", 0.16)
    m.viga((8, -20, 3.55), (8, 20, 3.55), 0.07, "hierro")
    if lod < 2:
        y = -20.0
        while y <= 20:
            m.viga((8, y, 2.7), (8, y, 3.55), 0.03, "hierro")
            y += 0.28 if lod == 0 else 1.6
    return m


def sombrilla(lod, tela="rayas"):
    m = B()
    n = 10
    m.viga((0, 0, 0), (0, 0, 2.55), 0.05, "pintura_blanca")
    for k in range(n):
        a, b = 2 * math.pi * k / n, 2 * math.pi * (k + 1) / n
        p, q = (1.5 * math.cos(a), 1.5 * math.sin(a), 2.15), (1.5 * math.cos(b), 1.5 * math.sin(b), 2.15)
        mat = tela if k % 2 else "pintura_blanca"
        m.ca([p, q, (0, 0, 2.6)], mat, (0, 0, 1))
        m.ca([p, q, (0, 0, 2.55)], mat, (0, 0, -1))
        m.ca([p, q, (q[0], q[1], 1.95), (p[0], p[1], 1.95)], mat, (p[0] + q[0], p[1] + q[1], 0))
    m.torno((0, 0, 0), [(0.25, 0), (0.05, 0.05), (0.05, 0.72), (0.5, 0.73), (0.5, 0.75), (0, 0.75)], "pintura_blanca", 10)
    for k in range(3 if lod == 0 else 0):
        a = 2 * math.pi * k / 3 + 0.4
        x, y = 0.85 * math.cos(a), 0.85 * math.sin(a)
        m.box(x - 0.2, y - 0.2, 0.43, x + 0.2, y + 0.2, 0.47, "hierro", abajo=True)
        for dx in (-0.18, 0.18):
            for dy in (-0.18, 0.18):
                m.viga((x + dx, y + dy, 0), (x + dx, y + dy, 0.45), 0.025, "hierro")
        ux, uy = math.cos(a), math.sin(a)
        m.viga((x + 0.2 * ux - 0.18 * uy, y + 0.2 * uy + 0.18 * ux, 0.85), (x + 0.2 * ux + 0.18 * uy, y + 0.2 * uy - 0.18 * ux, 0.85), 0.04, "hierro", 0.12)
    return m


def jaula(lod, L=12.0, A=6.0):
    """Jaula exterior de barrotes negros con bóveda, sobre zócalo de granito."""
    m = B()
    m.box(-L / 2, -A / 2, -0.4, L / 2, A / 2, 0.7, "granito")
    m.ca([(-L / 2 + 0.2, -A / 2 + 0.2, 0.71), (L / 2 - 0.2, -A / 2 + 0.2, 0.71), (L / 2 - 0.2, A / 2 - 0.2, 0.71), (-L / 2 + 0.2, A / 2 - 0.2, 0.71)], "solera", (0, 0, 1))
    r, ze = A / 2 - 0.15, 3.2
    paso = 0.16 if lod == 0 else (0.5 if lod == 1 else 2.0)
    g = 0.03 if lod == 0 else 0.06
    arco = [(-r * math.cos(t), ze + r * 0.7 * math.sin(t)) for t in np.linspace(0, math.pi, 9)]
    x = -L / 2 + 0.15
    while x <= L / 2 - 0.1:
        for y in (-r, r):
            m.viga((x, y, 0.7), (x, y, ze), g, "hierro")
        x += paso
    y = -r
    while y <= r:
        for x in (-L / 2 + 0.15, L / 2 - 0.15):
            zt = ze + r * 0.7 * math.sqrt(max(0, 1 - (y / r) ** 2))
            m.viga((x, y, 0.7), (x, y, zt), g, "hierro")
        y += paso
    for x in np.linspace(-L / 2 + 0.15, L / 2 - 0.15, int(L / (0.75 if lod == 0 else 3)) + 1):
        for (y0, z0), (y1, z1) in zip(arco, arco[1:]):
            m.viga((x, y0, z0), (x, y1, z1), 0.04, "hierro")
    for y, z in [(-r, 1.0), (-r, ze), (r, 1.0), (r, ze)] + arco[2:-2:2]:
        m.viga((-L / 2 + 0.15, y, z), (L / 2 - 0.15, y, z), 0.07, "hierro")
    if lod == 0:
        m.box(-2.0, -0.8, 0.7, 0.4, 0.8, 1.3, "gneis")
        m.box(1.0, -1.4, 0.7, 2.6, -0.2, 1.9, "gneis")
    return m


def verja(lod, L=4.0):
    """Tramo de verja alta del zoo con remate curvo."""
    m = B()
    paso = 0.16 if lod == 0 else (0.5 if lod == 1 else 2.0)
    x = 0.0
    while x < L - 0.01:
        m.viga((x, 0, -0.2), (x, 0, 2.6), 0.028 if lod == 0 else 0.06, "hierro")
        if lod == 0:
            pts = [(x, 0, 2.6), (x, -0.06, 2.8), (x, -0.18, 2.86), (x, -0.27, 2.74)]
            for a, b in zip(pts, pts[1:]):
                m.viga(a, b, 0.022, "hierro")
        x += paso
    for z in (0.25, 2.35):
        m.viga((0, 0, z), (L, 0, z), 0.06, "hierro")
    m.viga((0, 0, -0.2), (0, 0, 3.1), 0.1, "hierro")
    return m


def foca(lod):
    """Estanque de los leones marinos: pretil de granito achaflanado, barandilla, agua y roca central (foto de 1964)."""
    m = B()
    o = [(-6, -7), (6, -7), (9.5, -3.5), (9.5, 3.5), (6, 7), (-6, 7), (-9.5, 3.5), (-9.5, -3.5)]
    fuera = [(x * 1.09, y * 1.12) for x, y in o]
    for i in range(8):
        j = (i + 1) % 8
        a, b, c, d = o[i], o[j], fuera[j], fuera[i]
        m.ca([(*d, -0.2), (*c, -0.2), (*c, 0.55), (*d, 0.55)], "granito", (c[1] - d[1], d[0] - c[0], 0))
        m.ca([(*a, -0.2), (*b, -0.2), (*b, 0.55), (*a, 0.55)], "gneis", (a[1] - b[1], b[0] - a[0], 0))
        m.ca([(*a, 0.55), (*b, 0.55), (*c, 0.55), (*d, 0.55)], "granito", (0, 0, 1))
        md, mc = ((d[0] * 0.98, d[1] * 0.98), (c[0] * 0.98, c[1] * 0.98))
        L = math.dist(md, mc)
        m.viga((*md, 1.25), (*mc, 1.25), 0.07, "hierro")
        for k in range(int(L / (0.25 if lod == 0 else 1.5)) + 1):
            f = k / (int(L / (0.25 if lod == 0 else 1.5)) + 1)
            p = (md[0] + (mc[0] - md[0]) * f, md[1] + (mc[1] - md[1]) * f)
            m.viga((*p, 0.55), (*p, 1.25), 0.025 if k else 0.07, "hierro")
    m.ca([(*p, 0.12) for p in o], "agua", (0, 0, 1))
    m.box(-2.6, -1.8, -0.2, 2.6, 1.8, 0.95, "granito")
    m.box(-1.2, -1.0, 0.95, 1.2, 1.0, 1.75, "granito")
    m.torno((0, 0, 1.75), [(0.7, 0), (0.6, 0.35), (0, 0.45)], "granito", 10)
    for x, y, h in ((4.8, 1.5, 0.45), (-4.6, -2, 0.6), (-4, 3, 0.35)):
        m.torno((x, y, -0.1), [(1.5, 0), (1.1, h), (0, h + 0.15)], "gneis", 7)
    return m


def reloj_delacorte(lod):
    """Pasaje de tres arcos de ladrillo con el reloj musical Delacorte (1965) arriba. Eje largo en x."""
    m = B()
    hs = [(4.0, 3.0, 0.0, 3.6, True, "a"), (10.5, 4.6, 0.0, 4.5, True, "a"), (17.0, 3.0, 0.0, 3.6, True, "a")]
    m.pared((-10.5, -1.0), (10.5, -1.0), -0.4, 5.2, "ladrillo_zoo", hs, lod, fondo=1.0, piedra="caliza")
    m.pared((10.5, 1.0), (-10.5, 1.0), -0.4, 5.2, "ladrillo_zoo", hs, lod, fondo=1.0, piedra="caliza")
    for x in (-10.5, 10.5):
        m.ca([(x, -1, -0.4), (x, 1, -0.4), (x, 1, 5.2), (x, -1, 5.2)], "ladrillo_zoo", (x, 0, 0))
    m.box(-10.8, -1.25, 5.2, 10.8, 1.25, 5.5, "caliza", abajo=True)
    m.box(-2.6, -0.8, 5.5, 2.6, 0.8, 6.6, "ladrillo_zoo")
    m.box(-2.8, -1.0, 6.6, 2.8, 1.0, 6.8, "caliza", abajo=True)
    for y in (-0.82, 0.82):
        ang = [2 * math.pi * k / 20 for k in range(20)]
        m.ca([(0.45 * math.cos(a), y, 6.05 + 0.45 * math.sin(a)) for a in ang], "reloj", (0, y, 0),
            [(0.5 + 0.5 * math.cos(a) * (-1 if y > 0 else 1), 0.5 + 0.5 * math.sin(a)) for a in ang])
    for x in (-0.9, 0.9):
        for y in (-0.55, 0.55):
            m.viga((x, y, 6.8), (x, y, 8.4), 0.12, "bronce_verde")
    m.piramide([(-1.2, -0.85), (1.2, -0.85), (1.2, 0.85), (-1.2, 0.85)], 8.4, 9.5, "cobre", 0.2)
    m.torno((0, 0, 7.3), [(0.5, 0), (0.42, 0.15), (0.3, 0.55), (0.1, 0.7), (0, 0.72)], "bronce", 10)
    # monos del reloj y animales que giran (figuras de bronce simplificadas)
    for x, z, s in [(-0.65, 6.8, 1.0), (0.65, 6.8, 1.0)] + [(x, 5.5, 1.25) for x in (-9.2, -7, -4.8, 4.8, 7, 9.2)]:
        m.torno((x, 0, z), [(0.18 * s, 0), (0.24 * s, 0.3 * s), (0.1 * s, 0.65 * s), (0.17 * s, 0.82 * s), (0, 0.98 * s)], "bronce", 8)
        m.viga((x, 0, z + 0.55 * s), (x + (0.45 if x < 0 else -0.45) * s, 0, z + 0.75 * s), 0.07, "bronce")
    return m


def ninos(lod):
    """Children's Zoo (1961): la ballena de la entrada, el arca de Noé, torreta redonda y corralitos de colores."""
    m = B()
    # ballena: cuerpo de revolución tumbado con la boca abierta
    perfil = [(-6.0, 0.2, 2.4), (-4.5, 0.9, 1.6), (-2.5, 2.0, 1.4), (0, 2.5, 1.7), (2.5, 2.4, 1.8), (4.2, 1.9, 1.7), (5.0, 1.45, 1.6)]
    n = 14
    for (x0, r0, z0), (x1, r1, z1) in zip(perfil, perfil[1:]):
        for k in range(n):
            a, b = 2 * math.pi * k / n, 2 * math.pi * (k + 1) / n
            q = [(x, r * math.cos(t), max(0.0, z + r * 0.85 * math.sin(t))) for x, r, z, t in
                 ((x0, r0, z0, a), (x0, r0, z0, b), (x1, r1, z1, b), (x1, r1, z1, a))]
            m.ca(q, "pintura_azul" if math.sin((a + b) / 2) > -0.25 else "pintura_blanca", (0, math.cos((a + b) / 2), math.sin((a + b) / 2)))
    m.ca([(5.0, 1.45 * math.cos(2 * math.pi * k / n), max(0, 1.6 + 1.23 * math.sin(2 * math.pi * k / n))) for k in range(n)], "hueco", (1, 0, 0))
    for k in range(9):
        y = -1.0 + k * 0.25
        m.viga((5.02, y, 2.75 - y * y * 0.35), (5.02, y, 2.35 - y * y * 0.35), 0.14, "pintura_blanca")
    for s in (-1, 1):
        m.torno((3.4, s * 1.9, 2.55), [(0.3, 0), (0.2, 0.16), (0, 0.22)], "pintura_blanca", 8)
        m.torno((3.45, s * 2.03, 2.6), [(0.13, 0), (0, 0.14)], "hierro", 6)
        m.ca([(-6.0, 0, 2.5), (-7.6, s * 1.9, 3.5), (-6.6, s * 0.2, 2.6)], "pintura_azul", (0, 0, 1))
        m.ca([(-6.0, 0, 2.4), (-7.6, s * 1.9, 3.4), (-6.6, s * 0.2, 2.5)], "pintura_azul", (0, 0, -1))
    # arca
    ax, ay = -4.0, 11.0
    casco = [(-5, 0), (-3.6, -2.2), (3.6, -2.2), (5.6, 0), (3.6, 2.2), (-3.6, 2.2)]
    for i in range(6):
        a, b = casco[i], casco[(i + 1) % 6]
        m.ca([(ax + a[0] * 0.82, ay + a[1] * 0.7, 0), (ax + b[0] * 0.82, ay + b[1] * 0.7, 0), (ax + b[0], ay + b[1], 1.7), (ax + a[0], ay + a[1], 1.7)],
            "pintura_roja", (b[1] - a[1], a[0] - b[0], -0.2))
    m.ca([(ax + x, ay + y, 1.7) for x, y in casco], "madera", (0, 0, 1))
    m.box(ax - 2.4, ay - 1.3, 1.7, ax + 2.4, ay + 1.3, 3.5, "pintura_amarilla")
    for x in (-1.5, 0, 1.5):
        m.ca([(ax + x - 0.4, ay - 1.31, 2.4), (ax + x + 0.4, ay - 1.31, 2.4), (ax + x + 0.4, ay - 1.31, 3.1), (ax + x - 0.4, ay - 1.31, 3.1)], "hueco", (0, -1, 0))
    m.dos_aguas(ax - 2.4, ay - 1.3, ax + 2.4, ay + 1.3, 3.5, 4.6, "x", "pintura_verde", "pintura_amarilla", 0.35, lod)
    # torreta
    m.torno((7, 9, -0.2), [(1.9, 0), (1.9, 4.2), (2.15, 4.25), (2.15, 4.7)], "ladrillo", 14)
    m.torno((7, 9, 4.5), [(2.4, 0), (0.1, 2.2), (0.05, 3.0), (0, 3.05)], "pintura_roja", 14)
    # portada con letrero
    for x in (-3.3, 3.3):
        m.viga((8.5 + 0.0, x, -0.2), (8.5, x, 3.6), 0.3, "pintura_amarilla")
    m.ca([(8.6, -3.3, 3.0), (8.6, 3.3, 3.0), (8.6, 3.3, 3.9), (8.6, -3.3, 3.9)], "c_ninos", (1, 0, 0), [(0, 0), (1, 0), (1, 1), (0, 1)])
    m.ca([(8.58, -3.3, 3.0), (8.58, 3.3, 3.0), (8.58, 3.3, 3.9), (8.58, -3.3, 3.9)], "pintura_roja", (-1, 0, 0))
    # corralitos
    for cx, cy, col in ((-9, -8, "pintura_roja"), (1, -9, "pintura_verde"), (9, -3, "pintura_azul")):
        for k in range(16):
            a, b = 2 * math.pi * k / 16, 2 * math.pi * (k + 1) / 16
            p, q = (cx + 2.8 * math.cos(a), cy + 2.8 * math.sin(a)), (cx + 2.8 * math.cos(b), cy + 2.8 * math.sin(b))
            m.viga((*p, -0.2), (*p, 0.9), 0.08, col)
            for z in (0.45, 0.82):
                m.viga((*p, z), (*q, z), 0.06, "pintura_blanca")
        casa(m, cx - 0.9, cy - 0.7, cx + 0.9, cy + 0.7, 1.3, 2.0, "x", "pintura_blanca" if col != "pintura_azul" else "pintura_amarilla", col, max(lod, 1),
             (0.4, 1.0, 0.4, 0.9), marco=col)
    return m
