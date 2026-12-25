"""Perfil de Manhattan hasta 6 km: torres reales anteriores a 1982, los hitos con su silueta, las tres obras con grúa,
el relleno de manzanas y el norte (calles 85-110 del parque con el Reservoir)."""
import json
from pathlib import Path

import numpy as np

from base import (AQUI, ARRIBA, AZOTEA, BLANCO, COBRE, HORMIGON, LISO, LOD, METAL, PIEDRA, Muro, area2, cono, encoge, faldon, geo, limpia, ngono,
                  plano, poste, quad, rect, tri, uv_de, v_pz, xy)
from fachadas import P_

LEJOS = geo.Terreno("terreno_lejos", 6000.0)


def suelo(x, y):
    return float(LEJOS(x, y)[0])


def prisma(p, z0, z1, fila, tapa=True, desfase=0.0):
    """Caja con fachada pintada (textura lejos: 48 m x 27 m por fila)."""
    s = desfase
    for i in range(len(p)):
        a, b = p[i], p[(i + 1) % len(p)]
        L = float(np.linalg.norm(b - a))
        if L < 0.3:
            continue
        z = z0
        while z < z1 - 0.05:
            d = min(27.0, z1 - z)
            va, vb = (fila * 256 + 255) / 2048, (fila * 256 + 255 - d / 27 * 254) / 2048
            quad("ed_lejos", [(*a, z), (*b, z), (*b, z + d), (*a, z + d)], [(s / 48, va), ((s + L) / 48, va), ((s + L) / 48, vb), (s / 48, vb)])
            z += d
        s += L
    if tapa:
        plano(p, z1, AZOTEA, P_(AZOTEA, (92, 88, 82)))


def q(lat, lon):
    x, y = geo.a_local(lon, lat)
    return float(x), float(y)


def caja(c, du, dv, z0, z1, fila, **kw):
    u, v = uv_de(c)
    prisma(rect(u - du / 2, u + du / 2, v - dv / 2, v + dv / 2), z0, z1, fila, **kw)


def chrysler():
    c = q(40.75162, -73.97550)
    z = suelo(*c)
    caja(c, 46, 46, z, z + 90, 2)
    caja(c, 33, 33, z + 90, z + 205, 4)
    caja(c, 27, 27, z + 205, z + 238, 2)
    acero = P_(METAL, (186, 190, 194))
    r = 16.0
    h = z + 238
    for k in range(7):                                  # arcos escalonados del remate, con sus ventanas triangulares
        g = ngono(c, r, 4, np.pi / 4 - 0.5044)
        g1 = ngono(c, r * 0.8, 4, np.pi / 4 - 0.5044)
        faldon(g, g1, h, h + 6.5, METAL, acero)
        for i in range(4):
            a, b = g[i], g[(i + 1) % 4]
            m = Muro(a, b)
            for j in (-2, -1, 0, 1, 2):
                x = m.L / 2 + j * m.L * 0.14
                hh = 4.6 - abs(j) * 0.9
                tri("ed_piezas", [m.P(x - m.L * 0.055, h + 0.8, 0.15), m.P(x + m.L * 0.055, h + 0.8, 0.15), m.P(x, h + 0.8 + hh, -0.5)],
                    [(0, v_pz(METAL, 0)), (0.05, v_pz(METAL, 0)), (0.02, v_pz(METAL, 1))], P_(METAL, (50, 56, 62)))
        h += 6.0
        r *= 0.8
    cono(c, r * 1.3, h, h + 37, 8, METAL, acero)


def empire():
    c = q(40.74844, -73.98566)
    z = suelo(*c)
    for du, dv, h0, h1 in ((57, 128, 0, 24), (50, 100, 24, 85), (44, 75, 85, 110), (38, 58, 110, 270), (32, 46, 270, 300), (25, 34, 300, 320)):
        caja(c, du, dv, z + h0, z + h1, 2)
    caja(c, 17, 20, z + 320, z + 340, 4)
    cono(c, 8, z + 340, z + 373, 12, METAL, P_(METAL, (170, 168, 160)), r1=4)
    cono(c, 4.5, z + 373, z + 381, 12, METAL, P_(METAL, (150, 150, 150)), r1=1.2)
    poste(c, z + 381, z + 443, 1.0, P_(METAL, (120, 116, 112)))


def wtc():
    for lat, lon, antena in ((40.71274, -74.01338, True), (40.71160, -74.01310, False)):
        c = q(lat, lon)
        z = suelo(*c)
        caja(c, 63, 63, z, z + 405, 4)
        caja(c, 63, 63, z + 405, z + 415, 5)
        if antena:
            poste(c, z + 415, z + 515, 1.6, P_(METAL, (170, 60, 50)))


def citicorp():
    """Bandas de aluminio y remate inclinado a 45 grados que cae hacia el sur."""
    c = q(40.75840, -73.97032)
    z = suelo(*c)
    u, v = uv_de(c)
    p = rect(u - 24, u + 24, v - 24, v + 24)
    prisma(p, z, z + 248, 6, tapa=False)
    alu = P_(METAL, (200, 204, 208))
    a, b, cc, d = (*xy(u - 24, v - 24), z + 248), (*xy(u - 24, v + 24), z + 248), (*xy(u + 24, v + 24), z + 279), (*xy(u + 24, v - 24), z + 279)
    quad("ed_piezas", [a, b, cc, d], [(0, v_pz(METAL, 0)), (3, v_pz(METAL, 0)), (3, v_pz(METAL, 1)), (0, v_pz(METAL, 1))], alu, ARRIBA)
    for s in (-24, 24):
        pts = [(*xy(u - 24, v + s), z + 248), (*xy(u + 24, v + s), z + 248), (*xy(u + 24, v + s), z + 279)]
        if s > 0:
            pts = pts[::-1]
        tri("ed_piezas", pts, [(0, v_pz(METAL, 0)), (3, v_pz(METAL, 0)), (3, v_pz(METAL, 1))], alu)
    m = Muro(xy(u + 24, v + 24), xy(u + 24, v - 24))
    m.pz(METAL, 0, m.L, z + 248, z + 279, alu)


def panam():
    c = q(40.75336, -73.97657)
    z = suelo(*c)
    u, v = uv_de(c)
    caja(c, 60, 110, z, z + 40, 2)
    pts = [(u - 8, v - 46), (u - 18, v - 26), (u - 18, v + 26), (u - 8, v + 46), (u + 8, v + 46), (u + 18, v + 26), (u + 18, v - 26), (u + 8, v - 46)]
    p = np.array([xy(a, b) for a, b in pts])
    if area2(p) < 0:
        p = p[::-1]
    prisma(p, z + 40, z + 246, 3)


def rockefeller():
    c = q(40.75900, -73.97940)
    z = suelo(*c)
    for dv, du, h in ((100, 30, 190), (82, 30, 225), (66, 30, 250), (48, 28, 259)):
        caja(c, du, dv, z, z + h, 2)


def grua(c, z, brazo, rumbo):
    am = P_(METAL, (190, 140, 40))
    poste(c, z - 4, z + 16, 0.9, am)
    d = np.array([np.cos(rumbo), np.sin(rumbo), 0])
    a = np.array((c[0], c[1], z + 16.0))
    b = a + d * brazo + (0, 0, brazo * 0.55)
    n = np.array([-d[1], d[0], 0]) * 0.45
    for dz in (0.0, 1.1):
        quad("ed_piezas", [a + n + (0, 0, dz), b + n * 0.4, b - n * 0.4, a - n + (0, 0, dz)], [(0, v_pz(METAL, 0))] * 4, am, ARRIBA)
    m = a - d * 8
    quad("ed_piezas", [a + n, a - n, m - n, m + n], [(0, v_pz(METAL, 0))] * 4, am, ARRIBA)
    poste((m[0], m[1]), z + 13, z + 16, 1.6, P_(HORMIGON, (90, 90, 90)), k=HORMIGON)
    quad("ed_piezas", [b - (0.06, 0, 0), b + (0.06, 0, 0), b + (0.06, 0, -brazo * 0.45), b - (0.06, 0, brazo * 0.45)], [(0, v_pz(METAL, 0))] * 4,
         P_(METAL, (40, 40, 40)))


def esqueleto(c, du, dv, z0, plantas, fh, acero, forradas, fila):
    """Estructura en obra: forjados y pilares; las plantas bajas ya con fachada."""
    u, v = uv_de(c)
    caja(c, du, dv, z0, z0 + forradas * fh, fila, tapa=False)
    col = P_(METAL, (128, 62, 40)) if acero else P_(HORMIGON, (168, 160, 148))
    for k in range(forradas, plantas):
        z = z0 + k * fh
        p = rect(u - du / 2, u + du / 2, v - dv / 2, v + dv / 2)
        for i in range(4):
            m = Muro(p[i], p[(i + 1) % 4])
            m.pz(METAL if acero else HORMIGON, 0, m.L, z, z + (0.55 if acero else 0.4), col, d=0.02)
        if not acero:
            plano(p, z + 0.4, HORMIGON, col)
        for i in range(5):
            for j in range(3):
                if 0 < i < 4 and j == 1 and LOD[0]:
                    continue
                x = xy(u - du / 2 + 0.5 + (du - 1) * i / 4, v - dv / 2 + 0.5 + (dv - 1) * j / 2)
                poste(x, z + 0.4, z + fh + 0.1, 0.28 if acero else 0.4, col, k=METAL if acero else HORMIGON)
    top = z0 + plantas * fh
    grua(c, top, 32, 0.7)
    grua(tuple(xy(u + du * 0.3, v - dv * 0.3)), top - 4, 24, 3.9)


def obras():
    c = q(40.76245, -73.97390)                                   # Trump Tower: hormigón hacia la planta 36
    esqueleto(c, 40, 36, suelo(*c), 36, 3.6, False, 14, 5)
    c = q(40.76150, -73.97325)                                   # AT&T: estructura de acero, granito rosa por abajo
    esqueleto(c, 30, 60, suelo(*c), 37, 5.0, True, 22, 2)
    c = q(40.76095, -73.97262)                                   # IBM
    esqueleto(c, 42, 45, suelo(*c), 34, 4.2, True, 16, 5)


HITOS = [(40.75162, -73.97550, 60), (40.74844, -73.98566, 90), (40.71274, -74.01338, 100), (40.71160, -74.01310, 100), (40.75840, -73.97032, 55),
         (40.75336, -73.97657, 70), (40.75900, -73.97940, 60), (40.76245, -73.97390, 45), (40.76150, -73.97325, 45), (40.76095, -73.97262, 45)]


def en_parque(u, v, margen=0.0):
    return -1100 - margen < u < 3060 + margen and abs(v) < 480 + margen


def torres(cubierto):
    """Edificios altos oficiales. `cubierto(x, y)` es True si ya los pone el catastro cercano."""
    datos = json.loads((AQUI / "altos1981.json").read_text(encoding="utf-8"))
    hitos = [np.array(q(a, b)) for a, b, _ in HITOS]
    radios = [r for _, _, r in HITOS]
    n = 0
    hechos = []
    for i, e in enumerate(datos):
        ll = np.array(e["p"])
        x, y = geo.a_local(ll[:, 0], ll[:, 1])
        p = np.column_stack([x, y])
        c = p.mean(0)
        if np.abs(c).max() > 5990 or cubierto(*c) or any(np.linalg.norm(c - h) < r for h, r in zip(hitos, radios)):
            continue
        p = limpia(p, 2.5)
        if len(p) < 3:
            continue
        z = suelo(*c)
        h = e["h"]
        fila = (1, 2, 0, 7)[i % 4] if e["a"] < 1946 else (3, 5, 4, 6, 1)[i % 5]
        sector = sector_de(c)
        yield sector, p, z, h, fila, i
        hechos.append(c)
        n += 1


def sector_de(c):
    u, v = uv_de(c)
    a = "s" if u < -1000 else "n" if u > 1000 else "m"
    b = "o" if v < -500 else "e" if v > 500 else "c"
    d = "cerca" if np.hypot(*c) < 2400 else "lejos"
    return f"{a}{b}_{d}"


def manzanas(cubierto, llenos):
    """Tejido de relleno: manzanas de 80 m x 274 m con casas de 5 a 12 plantas (más altas en el Midtown)."""
    rng = np.random.default_rng(1981)
    for iu in range(-60, 62):
        u = -1075 + iu * 80.5
        for iv in range(-22, 16):
            v = 465 + 15 + iv * 155 if iv >= 0 else -465 - 15 + (iv + 1) * 155
            if en_parque(u + 40, v + 70):
                continue
            c = xy(u + 40, v + 70)
            d = float(np.hypot(*c))
            if d > 5900 or cubierto(*c) or suelo(*c) < 1.5:
                continue
            midtown = -3200 < u < -1200 and -700 < v < 900
            trozos = 4 if d < 2600 else 2
            for k in range(trozos):
                for lado in ((0, 1) if d < 3200 else (0,)):
                    a = v + 140 * k / trozos + 1
                    b = v + 140 * (k + 1) / trozos - 1
                    ua = u + 9 + (33 if lado else 0)
                    ub = ua + (31 if d < 3200 else 64)
                    cc = xy((ua + ub) / 2, (a + b) / 2)
                    if any(np.linalg.norm(cc - o) < 40 for o in llenos.get((int(cc[0] // 100), int(cc[1] // 100)), ())):
                        continue
                    h = float(rng.uniform(14, 34))
                    if midtown and rng.random() < 0.45:
                        h = float(rng.uniform(45, 110))
                    elif rng.random() < 0.08:
                        h = float(rng.uniform(45, 70))
                    z = suelo(*cc)
                    fila = int(rng.choice([0, 7, 1, 2, 3], p=[0.38, 0.17, 0.2, 0.17, 0.08]))
                    yield sector_de(cc), rect(ua, ub, a, b), z, h, fila, int(rng.integers(1 << 30))


def norte():
    """De la calle 85 a la 110 dentro del parque: Reservoir con su valla y arbolado de otoño en planos cruzados."""
    osm = json.loads((geo.DL / "osm.json").read_text(encoding="utf-8"))
    ids = list(osm["nodos"])
    ll = np.array([osm["nodos"][i] for i in ids])
    pos = dict(zip(ids, np.column_stack(geo.a_local(ll[:, 0], ll[:, 1]))))
    agua = None
    for v in osm["vias"]:
        if "Reservoir" in v.get("tags", {}).get("name", "") and v["tags"].get("natural") == "water":
            agua = np.array([pos[i] for i in v["nodos"] if i in pos])
    if agua is None:                                             # el Reservoir como relación: contorno aproximado sobre el mapa
        pts = ((40.7820, -73.9638), (40.7830, -73.9668), (40.7848, -73.9680), (40.7870, -73.9668), (40.7892, -73.9632), (40.7890, -73.9595),
               (40.7872, -73.9580), (40.7850, -73.9588), (40.7828, -73.9610))
        agua = np.array([q(a, b) for a, b in pts])
    agua = limpia(agua, 3.0)
    cota = float(np.median(LEJOS(agua[:, 0], agua[:, 1])))
    plano(agua, cota + 0.3, 0, BLANCO, slot="ed_agua")
    if LOD[0] < 2:
        hierro = P_(METAL, (46, 48, 46))
        borde = encoge(agua, -6.0)
        for i in range(len(borde)):
            m = Muro(borde[i], borde[(i + 1) % len(borde)])
            m.pz(METAL, 0, m.L, cota + 1.9, cota + 2.0, hierro)
            for x in np.arange(0, m.L, 6.0):
                m.pz(METAL, x, x + 0.12, cota + 0.2, cota + 2.0, hierro)
    rng = np.random.default_rng(85)
    from matplotlib.path import Path as Camino
    fuera = Camino(encoge(agua, -9.0))
    paso = 13.0
    pts = []
    for u in np.arange(1085, 3040, paso):
        for v in np.arange(-458, 458, paso):
            a, b = u + rng.uniform(-5, 5), v + rng.uniform(-5, 5)
            pts.append((a, b))
    P = np.array([xy(a, b) for a, b in pts])
    dentro = fuera.contains_points(P)
    zz = LEJOS(P[:, 0], P[:, 1])
    for p, d, z in zip(P, dentro, zz):
        if d or rng.random() < 0.12:
            continue
        ancho, alto, k = rng.uniform(9, 17), rng.uniform(9, 19), int(rng.integers(4))
        ang = rng.uniform(0, np.pi)
        u0, u1 = k / 4 + 0.002, k / 4 + 0.248
        tinte = tuple(rng.uniform(0.7, 1.0, 3))
        for a in ((ang, ang + np.pi / 2) if LOD[0] < 2 else (ang,)):
            d_ = np.array([np.cos(a), np.sin(a)]) * ancho / 2
            pts_ = [(*(p - d_), z - 0.5), (*(p + d_), z - 0.5), (*(p + d_), z + alto), (*(p - d_), z + alto)]
            uvs = [(u0, 0.998), (u1, 0.998), (u1, 0.002), (u0, 0.002)]
            quad("ed_arbol", pts_, uvs, tinte)
            quad("ed_arbol", pts_[::-1], uvs[::-1], tinte)


def rejilla_suelo(x0, x1, y0, y1, paso, hueco):
    """Suelo basto de ciudad y de parque fuera de la zona (por debajo del terreno fino)."""
    xs, ys = np.arange(x0, x1 + 1, paso), np.arange(y0, y1 + 1, paso)
    X, Y = np.meshgrid(xs, ys)
    Z = LEJOS(X.ravel(), Y.ravel()).reshape(X.shape) - 1.2
    Z = np.where(Z < -0.9, -1.6, Z)
    U, V = uv_de(np.dstack([X, Y]))
    for i in range(len(ys) - 1):
        for j in range(len(xs) - 1):
            u, v = U[i:i + 2, j:j + 2].mean(), V[i:i + 2, j:j + 2].mean()
            if hueco(u, v):
                continue
            p = [(X[i, j], Y[i, j], Z[i, j]), (X[i, j + 1], Y[i, j + 1], Z[i, j + 1]), (X[i + 1, j + 1], Y[i + 1, j + 1], Z[i + 1, j + 1]),
                 (X[i + 1, j], Y[i + 1, j], Z[i + 1, j])]
            verde = abs(v) < 470 and -1100 < u < 3050
            quad("ed_suelo", [np.array(a) for a in p], [(a[0] / 24, a[1] / 24) for a in p], (0.55, 0.62, 0.28) if verde else (0.75, 0.73, 0.72))
