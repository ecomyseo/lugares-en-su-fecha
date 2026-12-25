"""Lo reconocible del fondo: fuertes, peaje, Manhattan y puentes, islas, puertos, faros, Coney Island y barcos."""
import json
from pathlib import Path

import numpy as np

import base as B
from base import (MALLAS, PEAJE, area2, caja, casa, cilindro, copa, en_tierra, h1, lin, ll, muro, orejas, prisma, quad, rect, simplifica, tri,
                  uvt)

rng = B.rng
geo = B.geo
OSM = json.loads((B.geo.DL / "osm.json").read_text(encoding="utf-8"))
_ids = list(OSM["nodos"])
_ll = np.array([OSM["nodos"][i] for i in _ids])
POS = dict(zip(_ids, np.column_stack(B.geo.a_local(_ll[:, 0], _ll[:, 1]))))
VIAS = []
for v in OSM["vias"]:
    q = [POS[i] for i in v["nodos"] if i in POS]
    if len(q) > 1:
        VIAS.append((v.get("tags", {}), np.array(q)))
ANG = 0.0                                                    # rumbo de la cuadrícula; lo fija gen.py


# Battery Weed y Fort Tompkins: sus huellas del catastro no se levantan como casas
FUERTES = [ll(40.60530, -74.05485), ll(40.60475, -74.05640)]


def wadsworth():
    n = 0
    for t, q in VIAS:
        nom = t.get("name", "")
        if not (nom.startswith("Battery ") and "highway" not in t and len(q) > 3) and not (t.get("historic") == "fort" and len(q) > 3):
            continue
        c = q.mean(0)
        if not (-3000 < c[0] < -1200 and -1800 < c[1] < 600):
            continue
        p = simplifica(q, 2.0)
        z = max(h1(*c), 1.0)
        weed = nom == "Battery Weed"
        alto = 15.0 if weed else 6.0
        col = (0.66, 0.60, 0.52) if weed else (0.52, 0.50, 0.44)
        prisma("wadsworth", p, z - 1.5, z + alto, 6, col, 3, (0.8, 0.82, 0.7), tramo=12.0 if not weed else alto)
        if weed:                                            # parapeto y terraplén con hierba arriba
            for i in range(len(p)):
                muro("wadsworth", p[i], p[(i + 1) % len(p)], z + alto, z + alto + 1.2, 6, (0.75, 0.70, 0.62))
        n += 1
    return n


def peaje():
    d = np.array([0.93, 0.36])
    d /= np.linalg.norm(d)
    nn = np.array([-d[1], d[0]])
    ang = np.arctan2(d[1], d[0])
    z = h1(*PEAJE)
    for k in range(-7, 8):
        c = PEAJE + nn * k * 5.6
        caja("wadsworth", c, ang, 6, 1.6, z, z + 3.0, lin(170, 172, 165))
        caja("wadsworth", c, ang, 6.2, 1.8, z + 1.3, z + 2.3, lin(40, 46, 52))
    caja("wadsworth", PEAJE, ang, 9, 86, z + 5.2, z + 6.6, lin(78, 108, 96), coltej=lin(150, 150, 145))
    caja("wadsworth", PEAJE + nn * 58 + d * 10, ang, 24, 14, z, z + 8, (1, 1, 1), 1, 0)


def poli_ll(lista):
    p = np.array([ll(a, b) for a, b in lista])
    return p if area2(p) > 0 else p[::-1]


def en_poli(x, y, q):
    a, b = q, np.roll(q, -1, axis=0)
    c = (a[:, 1] > y) != (b[:, 1] > y)
    xs = a[c, 0] + (y - a[c, 1]) / (b[c, 1] - a[c, 1]) * (b[c, 0] - a[c, 0])
    return bool((xs > x).sum() % 2)


def relleno(p, n, alturas, lados=(18, 45), rumbo=0.3, m="horizonte", cuidado=(), cola=2.2):
    lo, hi = p.min(0), p.max(0)
    puestos = 0
    while puestos < n:
        c = rng.uniform(lo, hi)
        if not en_poli(*c, p) or any(np.hypot(*(c - q)) < 70 for q in cuidado):
            continue
        a, b = alturas
        alto = a + (b - a) * rng.random() ** cola
        r = rng.random()
        if alto > 90:
            band = int(rng.choice([3, 4, 1], p=[0.45, 0.4, 0.15]))
        else:
            band = 0 if r < 0.4 else (1 if r < 0.7 else 3)
        k = rng.uniform(0.7, 1.2)
        if not en_tierra(*c):
            puestos += 1
            continue
        caja(m, c, rumbo + (np.pi / 2 if rng.random() < 0.5 else 0), rng.uniform(*lados) * 1.3, rng.uniform(*lados), 0.5, alto, (k, k, k * 1.02),
             band, int(rng.choice([0, 1, 3])), (1, 1, 1), tramo=48.0)
        puestos += 1


def torre_escalonada(c, rumbo, tramos, band, col, m="horizonte"):
    """tramos: [(ancho, fondo, z de coronación)]"""
    z = 0.5
    for a, f, top in tramos:
        caja(m, c, rumbo, a, f, z, top, col, band, 3, (1, 1, 1), tramo=36.0)
        z = top


def altos1980(iconos):
    """Rascacielos reales anteriores a 1981: contorno, altura y año oficiales (tools/descargar_manhattan.py)."""
    import cv2
    datos = json.loads(Path("D:/dev/verrazano-1980_dl/altos1980.json").read_text(encoding="utf-8"))
    n = 0
    for b in datos:
        # dos torres nuevas que conservan en el catastro el año del edificio anterior
        if b["h"] > 420 or (b["a"] in (1922, 1924) and b["h"] > 220):
            continue
        x, y = geo.a_local(np.array([q[0] for q in b["p"]]), np.array([q[1] for q in b["p"]]))
        q = np.column_stack([x, y]).astype(float)
        c = (q.min(0) + q.max(0)) / 2
        if b["h"] > 200 and any(np.hypot(*(c - i)) < 60 for i in iconos):
            continue
        p = simplifica(q, 9.0)
        if len(p) > 6 or len(p) < 3:
            p = cv2.boxPoints(cv2.minAreaRect(q.astype(np.float32))).astype(float)
            p = p if area2(p) > 0 else p[::-1]
        z1 = min(b["base"], 40) + b["h"]
        k = rng.uniform(0.72, 1.2)
        if b["a"] < 1946:                                    # piedra y ladrillo claro, con retranqueos
            band, col = (3 if b["h"] > 70 or rng.random() < 0.6 else 1), (k * 1.05, k, k * 0.92)
        elif b["h"] < 105 and rng.random() < 0.6:            # viviendas de ladrillo de posguerra
            band, col = (1 if rng.random() < 0.6 else 0), (k, k, k)
        else:                                                # muro cortina
            band, col = 4, (k * rng.choice([0.6, 1.0, 1.35]),) * 3
        if b["a"] < 1946 and b["h"] > 80:
            m = p.mean(0)
            corte = z1 * rng.uniform(0.50, 0.68)
            prisma("horizonte", p, 0.5, corte, band, col, 3, (1, 1, 1), 48.0)
            prisma("horizonte", m + (p - m) * rng.uniform(0.52, 0.70), corte, z1, band, col, 3, (1, 1, 1), 48.0)
        else:
            prisma("horizonte", p, 0.5, z1, band, col, int(rng.choice([0, 3])), (1, 1, 1), 48.0)
        n += 1
    return n


def manhattan():
    iconos = []

    def torre(lat, lon, tramos, band, col=(1, 1, 1), rumbo=0.3):
        c = ll(lat, lon)
        iconos.append(c)
        torre_escalonada(c, rumbo, tramos, band, col)
        return c

    verde, gris, negro = lin(92, 140, 120), lin(150, 150, 152), lin(30, 30, 34)
    n = torre(40.7121, -74.0135, [(63.4, 63.4, 417)], 5, (1.1, 1.1, 1.12), 0.30)
    torre(40.7110, -74.0132, [(63.4, 63.4, 415)], 5, (1.1, 1.1, 1.12), 0.30)
    for z0, z1, r in ((417, 430, 6.0), (430, 470, 2.6), (470, 526, 1.3)):
        cilindro("horizonte", n, r, r * 0.8, z0, z1, gris, 6)
    for dx in (-18, 16):
        cilindro("horizonte", n + dx, 0.9, 0.9, 417, 432, gris, 4)
    torre(40.7120, -74.0118, [(52, 90, 35)], 4)
    c = torre(40.7484, -73.9857, [(130, 57, 25), (90, 45, 80), (70, 42, 270), (52, 34, 320), (32, 24, 373)], 3, (1.1, 1.08, 1.02), 0.50)
    cilindro("horizonte", c, 9, 5, 373, 381, gris)
    cilindro("horizonte", c, 2.5, 0.8, 381, 443, gris, 6)
    c = torre(40.7516, -73.9755, [(60, 60, 90), (38, 38, 240), (28, 28, 258)], 3, (1.15, 1.15, 1.15), 0.50)
    for z0, z1, r0, r1 in ((258, 274, 17, 12), (274, 288, 12, 6), (288, 319, 4, 0.2)):
        cilindro("horizonte", c, r0, r1, z0, z1, lin(196, 200, 205))
    c = torre(40.7124, -74.0083, [(70, 55, 90), (32, 30, 196)], 3, (1.25, 1.2, 1.1))
    cilindro("horizonte", c, 17, 3, 196, 232, verde, 4)
    cilindro("horizonte", c, 1.5, 0.1, 232, 241, verde, 4)
    c = torre(40.7069, -74.0097, [(60, 45, 120), (34, 30, 240)], 3, (1.0, 0.95, 0.88))
    cilindro("horizonte", c, 21, 1.5, 240, 278, verde, 4)
    cilindro("horizonte", c, 0.8, 0.2, 278, 283, verde, 4)
    c = torre(40.7064, -74.0078, [(50, 45, 130), (30, 28, 230), (18, 18, 262)], 3, (1.05, 0.9, 0.78))
    cilindro("horizonte", c, 8, 0.3, 262, 290, gris, 6)
    # Midtown
    c = torre(40.7585, -73.9702, [(48, 48, 248)], 5, (1.25, 1.27, 1.3), 0.50)     # Citicorp, cubierta inclinada
    q = rect(c, 0.50, 48, 48)
    quad("horizonte", "ciudad", [(*q[0], 248), (*q[1], 248), (*q[2], 279), (*q[3], 279)], [uvt(4, 0, 0)] * 4, lin(205, 208, 212))
    print("edificios altos reales", altos1980(iconos))

    isla = poli_ll([(40.7003, -74.0155), (40.7055, -74.0180), (40.7180, -74.0140), (40.7420, -74.0090), (40.7720, -73.9940), (40.7900, -73.9800),
                    (40.7750, -73.9430), (40.7430, -73.9710), (40.7105, -73.9770), (40.7085, -73.9990), (40.7020, -74.0090)])
    relleno(isla, 260, (10, 42), (20, 60), 0.45, cuidado=iconos, cola=1.3)      # lo que no llega a 46 m


def coney_island():
    """Lo que asoma de Coney Island en 1980: las torres de Trump Village, Warbasse y Luna Park, el Parachute Jump y la Wonder Wheel."""
    for lat, lon, h in ((40.5795, -73.9735, 66), (40.5805, -73.9722, 66), (40.5790, -73.9712, 66), (40.5815, -73.9740, 66), (40.5820, -73.9725, 66),
                        (40.5808, -73.9705, 66), (40.5785, -73.9748, 66), (40.5800, -73.9680, 68), (40.5812, -73.9672, 68), (40.5822, -73.9690, 68),
                        (40.5830, -73.9678, 68), (40.5838, -73.9695, 68), (40.5770, -73.9795, 57), (40.5778, -73.9785, 57), (40.5765, -73.9770, 57),
                        (40.5772, -73.9760, 57), (40.5760, -73.9785, 57), (40.5765, -73.9960, 48), (40.5772, -73.9990, 48), (40.5758, -73.9925, 48)):
        c = ll(lat, lon)
        k = rng.uniform(0.85, 1.05)
        caja("coney", c, ANG + (np.pi / 2 if rng.random() < 0.5 else 0), 74, 19, 2, 4 + h, (k, k * 0.94, k * 0.88), 1, 3, (1, 1, 1), tramo=12.0)
    c = ll(40.5731, -73.9844)
    cilindro("coney", c, 5.5, 2.6, 3, 74, lin(168, 92, 70), 6)
    for a in np.arange(12) * np.pi / 6:                      # sombrero de brazos del Parachute Jump
        e = c + np.array([np.cos(a), np.sin(a)]) * 14
        quad("coney", "ciudad", [(*c, 80), (*e, 76), (*e, 74.6), (*c, 73)], [uvt(4, 0, 0)] * 4, lin(176, 98, 76))
        quad("coney", "ciudad", [(*c, 80), (*e, 76), (*e, 74.6), (*c, 73)][::-1], [uvt(4, 0, 0)] * 4, lin(176, 98, 76))
    c, u = ll(40.5741, -73.9791), np.array([np.cos(ANG), np.sin(ANG)])
    for i in range(24):
        a, b = i * np.pi / 12, (i + 1) * np.pi / 12
        p = lambda r, t: (*(c + u * r * np.cos(t)), 27 + r * np.sin(t))
        for q in ([p(20, a), p(20, b), p(22, b), p(22, a)], [p(0.4, a), p(21, a + 0.02), p(21, a - 0.02)]):
            q = q if len(q) == 4 else q + [q[2]]
            quad("coney", "ciudad", q, [uvt(4, 0, 0)] * 4, lin(214, 214, 208))
            quad("coney", "ciudad", q[::-1], [uvt(4, 0, 0)] * 4, lin(214, 214, 208))




# ------------------------------------------------------------------ barcos
def casco(c, rumbo, eslora, manga, z1, col, z0=-0.5):
    d = np.array([np.cos(rumbo), np.sin(rumbo)])
    n = np.array([-d[1], d[0]])
    pts = [(-0.5, -0.38), (-0.44, -0.5), (0.3, -0.5), (0.43, -0.3), (0.5, 0), (0.43, 0.3), (0.3, 0.5), (-0.44, 0.5), (-0.5, 0.38)]
    p = np.array([c + d * a * eslora + n * b * manga for a, b in pts])
    zm = z0 + (z1 - z0) * 0.35
    for i in range(len(p)):
        a, b = p[i], p[(i + 1) % len(p)]
        for za, zb, cc in ((z0, zm, lin(110, 42, 34)), (zm, z1, col)):
            quad("barcos", "ciudad", [(*a, za), (*b, za), (*b, zb), (*a, zb)], [uvt(4, 0, 1), uvt(4, 1, 1), uvt(4, 1, 0), uvt(4, 0, 0)], cc)
    for tr in orejas(p):
        tri("barcos", "ciudad", [(*p[i], z1) for i in tr], [uvt(3, (i % 3) / 3, (i % 2) / 2) for i in tr], lin(120, 80, 66))
    return d, n


def superestructura(c, rumbo, largo, ancho, z, pisos, col):
    for k in range(pisos):
        caja("barcos", c, rumbo, largo - k * 1.2, ancho - k * 1.2, z + k * 2.9, z + k * 2.9 + 2.9, col)
        caja("barcos", c, rumbo, largo - k * 1.2 + 0.2, ancho - k * 1.2 + 0.2, z + k * 2.9 + 1.2, z + k * 2.9 + 2.1, lin(40, 46, 56))


def petrolero(c, rumbo):
    d, n = casco(c, rumbo, 228, 34, 9, lin(34, 34, 38))
    for s in (-1, 1):                                       # obra muerta herrumbrosa
        a, b = c - d * 100 + n * s * 17.15, c + d * 66 + n * s * 17.15
        q = [(*a, 2.5), (*b, 2.5), (*b, 6.8), (*a, 6.8)] if s < 0 else [(*b, 2.5), (*a, 2.5), (*a, 6.8), (*b, 6.8)]
        quad("barcos", "ciudad", q, [uvt(3, 0, 1), uvt(3, 1, 1), uvt(3, 1, 0), uvt(3, 0, 0)], lin(176, 92, 52))
    superestructura(c + d * 18, rumbo, 16, 30, 9, 4, lin(226, 224, 214))
    pop = c - d * 92
    superestructura(pop, rumbo, 24, 28, 9, 5, lin(225, 222, 212))
    cilindro("barcos", pop - d * 15, 4.5, 3.8, 9, 30, lin(48, 88, 150))
    cilindro("barcos", pop - d * 15, 4.3, 4.2, 24, 25.6, lin(232, 232, 226))
    cilindro("barcos", pop - d * 15, 3.9, 3.9, 27, 30.5, lin(20, 20, 22))
    for k in range(-2, 8):
        cilindro("barcos", c + d * k * 14, 0.5, 0.5, 9, 13, lin(170, 170, 165), 4)
    for s in (-3, 0, 3):
        caja("barcos", c + d * 12 + n * s, rumbo, 160, 0.9, 10.2, 11, lin(150, 80, 60))
    cilindro("barcos", c + d * 100, 0.5, 0.3, 9, 24, lin(210, 205, 195), 4)


def portacontenedores(c, rumbo):
    d, n = casco(c, rumbo, 200, 30, 10, lin(30, 52, 80))
    cols = [lin(150, 60, 42), lin(40, 78, 120), lin(190, 188, 178), lin(60, 100, 70), lin(170, 120, 40), lin(110, 112, 115)]
    for i in range(-4, 7):
        for j in range(-2, 3):
            alto = int(rng.integers(1, 4))
            for k in range(alto):
                caja("barcos", c + d * i * 12.8 + n * j * 5.1, rumbo, 12.2, 4.8, 10 + k * 2.6, 12.5 + k * 2.6, cols[int(rng.integers(6))])
    pop = c - d * 76
    superestructura(pop, rumbo, 16, 26, 10, 6, lin(228, 226, 216))
    cilindro("barcos", pop - d * 11, 3.5, 3, 10, 33, lin(30, 52, 80))
    cilindro("barcos", c + d * 92, 0.5, 0.3, 10, 24, lin(210, 205, 195), 4)


def remolcador(c, rumbo):
    d, n = casco(c, rumbo, 70, 16, 4.5, lin(70, 40, 34))
    caja("barcos", c, rumbo, 56, 13, 4.5, 6, lin(128, 76, 52))
    t = c - d * 52
    casco(t, rumbo, 30, 9, 2.6, lin(28, 30, 34))
    superestructura(t + d * 3, rumbo, 10, 6, 2.6, 2, lin(160, 52, 38))
    cilindro("barcos", t - d * 4, 1.1, 0.9, 2.6, 11, lin(24, 24, 26))
    cilindro("barcos", t + d * 3, 0.25, 0.15, 8, 17, lin(210, 205, 195), 4)


def transbordador(c, rumbo):
    naranja = lin(232, 108, 22)
    d, n = casco(c, rumbo, 90, 21, 4, naranja)
    for z, l in ((4, 84), (7.4, 78)):
        caja("barcos", c, rumbo, l, 19, z, z + 3.4, naranja, coltej=lin(150, 90, 50))
        caja("barcos", c, rumbo, l + 0.3, 19.3, z + 1.3, z + 2.5, lin(30, 34, 42))
    for s in (-1, 1):
        caja("barcos", c + d * s * 30, rumbo, 9, 7, 10.8, 13.8, naranja, coltej=lin(120, 70, 40))
    cilindro("barcos", c, 3, 2.6, 10.8, 19, naranja)
    cilindro("barcos", c, 2.7, 2.7, 17.5, 19.3, lin(20, 20, 22))


def barcos():
    lista = [(petrolero, 40.6190, -74.0485, 1.80), (petrolero, 40.6470, -74.0560, 1.95), (portacontenedores, 40.6310, -74.0535, 1.85),
             (remolcador, 40.6125, -74.0480, 1.75), (remolcador, 40.6580, -74.0360, -1.3), (transbordador, 40.6500, -74.0520, 1.20),
             (petrolero, 40.6560, -74.0510, 2.1), (portacontenedores, 40.6000, -74.0470, -1.25),
             (petrolero, 40.5750, -74.0300, 2.4), (petrolero, 40.5640, -74.0520, 2.5), (petrolero, 40.5840, -74.0420, 2.3), (portacontenedores, 40.6700, -74.0480, 1.1),
             (remolcador, 40.6900, -74.0300, 0.4), (transbordador, 40.6800, -74.0280, 1.0)]
    for f, lat, lon, rumbo in lista:
        c = ll(lat, lon)
        if en_tierra(*c):
            print("barco en tierra, no se pone:", f.__name__, c.round())
            continue
        f(c, rumbo)




# ------------------------------------------------------------------ islas, puertos, faros y puentes
def puente_colgante(t1, t2, alto, col, tablero=41.0):
    """Puente lejano: dos torres de piedra o acero, tablero y cables."""
    a, b = ll(*t1), ll(*t2)
    u = (b - a) / np.linalg.norm(b - a)
    ang = float(np.arctan2(u[1], u[0]))
    n = np.array([-u[1], u[0]])
    for c in (a, b):
        for s in (-1, 1):
            caja("horizonte", c + n * s * 11, ang, 12, 8, 0.5, alto, col)
        for z in (tablero - 4, alto - 8):
            caja("horizonte", c, ang, 10, 30, z, z + 7, col)
    ini, fin = a - u * 280, b + u * 280
    caja("horizonte", (ini + fin) / 2, ang, float(np.linalg.norm(fin - ini)), 26, tablero, tablero + 5, lin(92, 92, 90))
    for p, q, za, zb, flecha in ((ini, a, tablero, alto, 4), (a, b, alto, alto, alto - tablero - 6), (b, fin, alto, tablero, 4)):
        t = np.linspace(0, 1, 13)
        z = za + (zb - za) * t - flecha * 4 * t * (1 - t)
        for s in (-12, 12):
            for i in range(12):
                c0, c1 = p + (q - p) * t[i] + n * s, p + (q - p) * t[i + 1] + n * s
                v = [(*c0, z[i] - 0.7), (*c1, z[i + 1] - 0.7), (*c1, z[i + 1] + 0.7), (*c0, z[i] + 0.7)]
                quad("horizonte", "ciudad", v, B.LISO4, lin(70, 72, 74))
                quad("horizonte", "ciudad", v[::-1], B.LISO4, lin(70, 72, 74))


def faro(m, c, base, alto, r, cuerpo, col_bajo=None, col=None):
    cilindro(m, c, base, base, -1, 2.5, lin(120, 112, 100), 12)
    zm = 2.5 + alto * 0.45
    cilindro(m, c, r, r * 0.88, 2.5, zm, col_bajo or col, 10)
    cilindro(m, c, r * 0.88, r * 0.7, zm, 2.5 + alto, col, 10)
    cilindro(m, c, r * 0.9, r * 0.9, 2.5 + alto, 3.1 + alto, lin(40, 42, 44), 10)
    cilindro(m, c, r * 0.45, r * 0.45, 3.1 + alto, 5.6 + alto, lin(180, 190, 190), 8)
    cilindro(m, c, r * 0.55, 0.1, 5.6 + alto, 7.2 + alto, lin(40, 42, 44), 8)


def nave(lat, lon, ang, largo, ancho, alto, col, tejado=3, coltej=(1, 1, 1), banda_=2, m="horizonte"):
    c = ll(lat, lon)
    if not en_tierra(*c):
        return
    z = h1(*c)
    caja(m, c, ang, largo, ancho, z - 0.5, z + alto, col, banda_, tejado, coltej)


def islas_y_puertos():
    ladrillo = (1.0, 0.95, 0.92)
    # isla del Gobernador: Castle Williams, cuarteles de ladrillo y arbolado
    cg = ll(40.6929, -74.0186)
    cilindro("horizonte", cg, 33, 33, 1.5, 16, lin(150, 98, 82), 18)
    cilindro("horizonte", cg, 34, 34, 16, 17.2, lin(176, 130, 108), 18)
    for i in range(34):
        lat, lon = rng.uniform(40.6850, 40.6915), rng.uniform(-74.0240, -74.0140)
        nave(lat, lon, 0.9 if rng.random() < 0.6 else -0.67, rng.uniform(35, 90), 14, rng.uniform(9, 14), ladrillo, 1, banda_=0)
    # isla Ellis (abandonada en 1980): edificio principal de ladrillo con cuatro torres de cúpula verde
    c = ll(40.6994, -74.0396)
    ang = 0.65
    u = np.array([np.cos(ang), np.sin(ang)])
    n = np.array([-u[1], u[0]])
    caja("horizonte", c, ang, 115, 40, 2, 19, (1.0, 0.9, 0.86), 0, 1)
    for a in (-30, 30):
        for b in (-18, 18):
            q = c + u * a + n * b
            caja("horizonte", q, ang, 11, 11, 2, 31, (1.05, 0.92, 0.86), 0, 1)
            cilindro("horizonte", q, 6, 1.0, 31, 40, lin(104, 148, 128), 8)
    for a, b, largo in ((-10, -75, 130), (60, -70, 80), (-85, -55, 60)):
        caja("horizonte", c + u * a + n * b, ang, largo, 16, 2, 13, (0.95, 0.88, 0.84), 0, 2)
    # Jersey City: chimeneas, naves ferroviarias abandonadas y la terminal del Central de Nueva Jersey con su torre
    nave(40.7075, -74.0345, 0.1, 70, 40, 15, (1.0, 0.9, 0.86), 1, banda_=0)
    t = ll(40.7076, -74.0348)
    caja("horizonte", t, 0.1, 11, 11, 2, 32, (1.0, 0.9, 0.86), 0, 1)
    cilindro("horizonte", t, 7, 0.4, 32, 44, lin(90, 120, 110), 4)
    for lat, lon, h in ((40.7153, -74.0345, 56), (40.7110, -74.0550, 90), (40.6560, -74.1010, 70), (40.6660, -74.0860, 50)):
        c = ll(lat, lon)
        cilindro("horizonte", c, 3.4, 2.4, 2, h, lin(140, 100, 84), 8)
        cilindro("horizonte", c, 2.6, 2.6, h - 7, h - 3, lin(190, 186, 176), 8)
    for lat, lon in ((40.6520, -74.0830), (40.6535, -74.0850), (40.6550, -74.0815)):   # depósitos de Bayonne
        for i in range(4):
            for j in range(3):
                c = ll(lat, lon) + np.array([i * 48.0, j * 46.0])
                if en_tierra(*c):
                    cilindro("horizonte", c, 19, 19, 2, rng.uniform(11, 16), lin(206, 204, 196), 14)
    # terminal militar de Bayonne: naves largas en la península
    for k in range(6):
        for j in (-1, 1):
            c = ll(40.6655, -74.0750) + np.array([np.cos(-0.55), np.sin(-0.55)]) * (k * 170 - 400) + np.array([np.sin(0.55), np.cos(0.55)]) * j * 70
            if en_tierra(*c):
                caja("horizonte", c, -0.55, 140, 55, 2, 13, (1.05, 1.0, 0.95), 2, 3, lin(120, 120, 118))
    for k in range(7):                                       # grúas de contenedores de Port Jersey
        c = ll(40.6600 + k * 0.0022, -74.0725 + k * 0.0012)
        col = lin(185, 90, 40) if k % 3 else lin(190, 190, 185)
        if not en_tierra(*c):
            continue
        for dx, dy in ((-10, -9), (10, -9), (-10, 9), (10, 9)):
            caja("horizonte", c + (dx, dy), 0.5, 2.5, 2.5, 2, 42, col)
        caja("horizonte", c, 0.5, 26, 22, 40, 45, col)
        caja("horizonte", c + (22, 0), 0.0, 70, 3.5, 45, 49, col)
        caja("horizonte", c, 0.0, 8, 8, 45, 60, col)
    # Brooklyn: naves de Bush Terminal, elevador de grano de Red Hook y torres del centro
    for k in range(10):
        nave(40.6520 + k * 0.0011, -74.0100 - k * 0.0007, 0.95, 190, 42, 29, (1.2, 1.15, 1.05), coltej=(0.9, 0.9, 0.9), banda_=1)
    nave(40.6690, -74.0035, 0.8, 130, 22, 36, lin(196, 190, 176), banda_=3)
    for lat, lon, h in ((40.6935, -73.9890, 110), (40.6925, -73.9915, 95), (40.6886, -73.9785, 156), (40.6942, -73.9905, 80), (40.6915, -73.9880, 72)):
        nave(lat, lon, 0.5, 45, 32, h, (0.95, 0.9, 0.85), banda_=3)
    puente_colgante((40.70695, -73.99745), (40.70470, -73.99475), 84, lin(146, 130, 112))       # Brooklyn
    puente_colgante((40.70865, -73.99165), (40.70545, -73.98925), 102, lin(120, 132, 144), 45)  # Manhattan
    # Staten Island: St. George (terminal de 1951 y Borough Hall con su torre del reloj)
    for k, lat in enumerate((40.6432, 40.6443)):
        nave(lat, -74.0732, -0.5, 120, 34, 13, (1.0, 1.0, 0.98), coltej=lin(92, 128, 110))
    nave(40.6420, -74.0768, -0.55, 80, 30, 22, (1.1, 0.96, 0.88), 2, banda_=0)
    t = ll(40.6423, -74.0764)
    z = h1(*t)
    caja("horizonte", t, -0.55, 12, 12, z, z + 40, (1.1, 0.95, 0.86), 0, 1)
    caja("horizonte", t, -0.55, 9, 9, z + 40, z + 47, (1.2, 1.15, 1.05), 3, 1)
    cilindro("horizonte", t, 6, 0.3, z + 47, z + 60, lin(96, 130, 112), 4)
    nave(40.6412, -74.0757, -0.55, 60, 34, 18, (1.2, 1.15, 1.05), banda_=3)    # juzgado del condado
    # faros: Robbins Reef (blanco arriba, pardo abajo), Norton Point en Sea Gate (torre metálica) y West Bank
    faro("horizonte", ll(40.65745, -74.06535), 9, 14, 4.2, None, lin(108, 66, 50), lin(228, 224, 212))
    faro("coney", ll(40.57655, -74.01195), 3, 22, 1.8, None, col=lin(226, 224, 214))
    faro("horizonte", ll(40.53805, -74.04290), 10, 17, 4.6, None, lin(120, 70, 52), lin(214, 208, 196))


def fort_tompkins():
    """Fort Tompkins, sobre la loma: cinco lados de granito con parapeto, encima de Battery Weed."""
    c = ll(40.60475, -74.05640)
    z = h1(*c)
    a = np.arange(5) * 2 * np.pi / 5 + 0.25
    p = c + np.column_stack([np.cos(a), np.sin(a)]) * 62
    prisma("wadsworth", p, z - 4, z + 9, 6, (0.58, 0.54, 0.47), 3, (0.55, 0.62, 0.42))
    for k in range(5):
        copa(*(c + rng.uniform(-30, 30, 2)), z + 8, 9)


def lomas_del_sur():
    """Atlantic Highlands y Sandy Hook, fuera del relieve descargado: solo la silueta que asoma en la bruma (cotas reales: 60-80 m)."""
    loma = [(40.4115, -74.0450, 8), (40.4050, -74.0300, 62), (40.3975, -74.0120, 80), (40.3960, -73.9960, 68), (40.3955, -73.9840, 45),
            (40.3950, -73.9770, 6)]
    for (a0, o0, h0), (a1, o1, h1_) in zip(loma[:-1], loma[1:]):
        p, q = ll(a0, o0), ll(a1, o1)
        quad("horizonte", "ciudad", [(*p, 0), (*q, 0), (*q, h1_), (*p, h0)], B.LISO4, lin(92, 86, 72))
    lengua = [(40.4050, -73.9840), (40.4350, -73.9900), (40.4600, -74.0000), (40.4760, -74.0120)]
    for a, b in zip(lengua[:-1], lengua[1:]):
        p, q = ll(*a), ll(*b)
        quad("horizonte", "ciudad", [(*p, 0), (*q, 0), (*q, 14), (*p, 14)], B.LISO4, lin(104, 90, 66))
    faro("horizonte", ll(40.46170, -74.00200), 6, 24, 3.6, None, col=lin(228, 224, 214))       # faro de Sandy Hook (1764)


def islas_del_sur():
    """Hoffman y Swinburne: islotes con matorral alto; en Swinburne quedaba la chimenea del crematorio."""
    for lat, lon, n, r in ((40.5785, -74.0537, 45, 90), (40.5622, -74.0468, 14, 40)):
        c = ll(lat, lon)
        for _ in range(n):
            q = c + rng.uniform(-r, r, 2) * (0.6, 1.0)
            if en_tierra(*q):
                copa(q[0], q[1], h1(*q), rng.uniform(9, 15))
    c = ll(40.5622, -74.0468)
    cilindro("horizonte", c, 2.6, 2.0, 1, 38, lin(128, 92, 76), 8)


def todos():
    lomas_del_sur()
    islas_del_sur()
    wadsworth()
    fort_tompkins()
    peaje()
    manhattan()
    islas_y_puertos()
    coney_island()
    barcos()
