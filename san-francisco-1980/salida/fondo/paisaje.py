"""Suelo de fuera de la banda (con su textura pintada desde los ejes de calle), coches lejanos, puente de la bahía, bahía, Yerba Buena y colinas."""
import json
import zlib

import numpy as np
from PIL import Image, ImageDraw
from shapely.geometry import LineString, Polygon

from lib import AQUI, BLANCO, Malla, P, geo, lin

TERR = geo.terreno()
TERRL = geo.terreno("terreno_lejos")
BANDA = (-140., -104., 800., 108.)                 # s0, t0, s1, t1: lo de dentro es de «suelo»
CERCA = (-620., -520., 1300., 520.)
LEJOS = (-3000., -3000., 5000., 3000.)             # x0, y0, x1, y1
CABLE = ("POWELL", "MASON", "CALIFORNIA", "HYDE", "WASHINGTON", "JACKSON")


def z_suelo(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float)
    dentro = (x > -618) & (x < 618) & (y > -328) & (y < 328)
    return np.where(dentro, TERR(x, y), TERRL(x, y))


def calles():
    out = []
    vistas = set()
    for capa in ("ejes", "ejes_lejos"):
        for p, g in geo.capa(capa):
            k = p.get("cnn") or p.get("objectid")
            if k in vistas:
                continue
            vistas.add(k)
            nombre = " ".join(str(p.get(c) or "") for c in ("street", "streetname", "st_name")).upper()
            for l in geo.lineas(g):
                out.append((nombre, l))
    return out


def textura_suelo(ejes, nombre, tam, caja, a_uv):
    w, h = tam
    x0, y0, x1, y1 = caja
    ex, ey = w / (x1 - x0), h / (y1 - y0)
    im = Image.new("RGB", tam, (138, 132, 122))
    d = ImageDraw.Draw(im)
    r = np.random.default_rng(7)

    def pts(l):
        u, v = a_uv(l[:, 0], l[:, 1])
        return [(float((a - x0) * ex), float((y1 - b) * ey)) for a, b in zip(u, v)]

    for _ in range(w * h // 700):                      # patios y azoteas: manchas
        x, y = r.integers(w), r.integers(h)
        c = [(120, 116, 110), (156, 150, 138), (104, 110, 90), (132, 118, 104)][int(r.integers(4))]
        d.rectangle([x, y, x + int(r.integers(2, 12)), y + int(r.integers(2, 12))], fill=c)
    for p, g in geo.capa("parques"):
        for a in geo.anillos(g):
            d.polygon(pts(a[0]), fill=(78, 92, 54))
    for _, l in ejes:
        d.line(pts(l), fill=(176, 172, 164), width=max(1, int(round(19 * ex))), joint="curve")
    for _, l in ejes:
        d.line(pts(l), fill=(72, 72, 74), width=max(1, int(round(12 * ex))), joint="curve")
    if ex > .6:
        for n, l in ejes:
            q = pts(l)
            d.line(q, fill=(150, 128, 60), width=1)
            if any(c in n for c in CABLE):
                for off in (-2.2, 2.2):
                    ls = LineString(l)
                    if ls.length > 3:
                        o = ls.offset_curve(off)
                        if o.geom_type == "LineString" and len(o.coords) > 1:
                            d.line(pts(np.array(o.coords)), fill=(40, 40, 42), width=1)
    a = np.asarray(im, np.float32)
    n = Image.fromarray((r.random((h // 4, w // 4)) * 255).astype(np.uint8)).resize(tam, Image.BICUBIC)
    a += ((np.asarray(n, np.float32) / 255 - .5) * 26)[..., None]
    Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).save(AQUI / "tex" / f"{nombre}.png")


def lineas_rejilla(a, b, densa0, densa1, fino, grueso, extra):
    out = [a]
    while out[-1] < b - .01:
        x = out[-1]
        x2 = min(b, x + (fino if densa0 <= x < densa1 else grueso))
        for e in extra:
            if x < e - .01 and e - .01 <= x2:
                x2 = e
        out.append(x2)
    return np.array(out)


def rejilla_cerca():
    s0, t0, s1, t1 = CERCA
    S = lineas_rejilla(s0, s1, -260, 920, 8, 24, (BANDA[0], BANDA[2]))
    T = lineas_rejilla(t0, t1, -220, 230, 8, 24, (BANDA[1], BANDA[3]))
    X, Y = geo.de_calle(*np.meshgrid(S, T))
    return S, T, z_suelo(X, Y)


def z_malla(x, y, rej):
    """Altura de la malla de suelo (los dos triángulos de cada celda, como se pintan)."""
    S, T, Z = rej
    s, t = geo.a_calle(x, y)
    i = int(np.clip(np.searchsorted(S, s) - 1, 0, len(S) - 2))
    j = int(np.clip(np.searchsorted(T, t) - 1, 0, len(T) - 2))
    u, v = (s - S[i]) / (S[i + 1] - S[i]), (t - T[j]) / (T[j + 1] - T[j])
    a, b, c, d = Z[j, i], Z[j, i + 1], Z[j + 1, i + 1], Z[j + 1, i]
    return float((a + (b - a) * u + (c - b) * v if u >= v else a + (c - d) * u + (d - a) * v) - .02)


def suelo_cerca():
    M = Malla()
    s0, t0, s1, t1 = CERCA
    S = lineas_rejilla(s0, s1, -260, 920, 8, 24, (BANDA[0], BANDA[2]))
    T = lineas_rejilla(t0, t1, -220, 230, 8, 24, (BANDA[1], BANDA[3]))
    X, Y = geo.de_calle(*np.meshgrid(S, T))
    Z = z_suelo(X, Y)
    U, V = (S - s0) / (s1 - s0), (t1 - T) / (t1 - t0)
    for j in range(len(T) - 1):
        for i in range(len(S) - 1):
            if BANDA[0] - .1 <= S[i] < BANDA[2] - .1 and BANDA[1] - .1 <= T[j] < BANDA[3] - .1:
                continue
            q = [(j, i), (j, i + 1), (j + 1, i + 1), (j + 1, i)]
            if max(Z[a, b] for a, b in q) < .9:
                continue
            M.quad("fondo_suelo", *[np.array([X[a, b], Y[a, b], Z[a, b] - .02]) for a, b in q], uv=[(U[b], V[a]) for a, b in q])
    for j in range(len(T) - 1):                                  # faldón en el borde de la banda: sin rendijas
        for s in (BANDA[0], BANDA[2]):
            if BANDA[1] <= T[j] < BANDA[3]:
                i = int(np.argmin(abs(S - s)))
                a, b = np.array([X[j, i], Y[j, i], Z[j, i]]), np.array([X[j + 1, i], Y[j + 1, i], Z[j + 1, i]])
                if s == BANDA[2]:
                    a, b = b, a
                M.quad("fondo_suelo", a - [0, 0, 1.5], b - [0, 0, 1.5], b, a, uv=[(0, 0)] * 4, col=BLANCO * .5)
    for i in range(len(S) - 1):                                  # y en los bordes norte y sur
        for t in (BANDA[1], BANDA[3]):
            if BANDA[0] <= S[i] < BANDA[2]:
                j = int(np.argmin(abs(T - t)))
                a, b = np.array([X[j, i], Y[j, i], Z[j, i]]), np.array([X[j, i + 1], Y[j, i + 1], Z[j, i + 1]])
                if t == BANDA[1]:
                    a, b = b, a
                M.quad("fondo_suelo", a - [0, 0, 2.5], b - [0, 0, 2.5], b, a, uv=[(0, 0)] * 4, col=BLANCO * .5)
    return M


def suelo_lejos():
    M = Malla()
    x0, y0, x1, y1 = LEJOS
    xs, ys = np.arange(x0, x1 + 1, 64.), np.arange(y0, y1 + 1, 62.5)
    X, Y = np.meshgrid(xs, ys)
    Z = TERRL(X.ravel(), Y.ravel()).reshape(X.shape)
    S, T = geo.a_calle(X, Y)
    for j in range(len(ys) - 1):
        for i in range(len(xs) - 1):
            q = [(j, i), (j, i + 1), (j + 1, i + 1), (j + 1, i)]
            if max(Z[a, b] for a, b in q) < 1.2:
                continue
            if all(CERCA[0] + 30 < S[a, b] < CERCA[2] - 30 and CERCA[1] + 30 < T[a, b] < CERCA[3] - 30 for a, b in q):
                continue
            M.quad("fondo_suelo_lejos", *[np.array([X[a, b], Y[a, b], max(Z[a, b], -1) - 2.0]) for a, b in q],
                   uv=[((X[a, b] - x0) / (x1 - x0), (y1 - Y[a, b]) / (y1 - y0)) for a, b in q])
    return M


def coche(M, c, d, z, pend, alabeo, col, tipo):
    """Coche lejano (36 triángulos): caja, habitáculo con cristales y dos ejes de ruedas."""
    n = np.array([-d[1], d[0]])

    def p(u, v, h):
        return np.array([*(c + d * u + n * v), z + u * pend + v * alabeo + h])

    def tronco(u0, u1, a0, h0, w0, w1, h1, a1, lados, tapa):
        ab = [p(u0, -a0, h0), p(u1, -a0, h0), p(u1, a0, h0), p(u0, a0, h0)]
        ar = [p(w0, -a1, h1), p(w1, -a1, h1), p(w1, a1, h1), p(w0, a1, h1)]
        for i in range(4):
            j = (i + 1) % 4
            M.quad("fondo_muro", ab[i], ab[j], ar[j], ar[i], col=lados)
        M.quad("fondo_muro", *ar, col=tapa)

    largo = [2.45, 2.25, 2.05][tipo]
    negro, cris = lin(30, 30, 32), lin(52, 62, 72)
    tronco(-largo, largo, .90, .38, -largo, largo * .97, .92, .86, col, col * 1.05)
    atras = -largo * .55 if tipo != 2 else -largo * .96
    tronco(atras, largo * .42, .84, .92, atras * (.8 if tipo != 2 else .98), largo * .12, 1.42, .72, cris, col)
    for u in (-largo * .62, largo * .62):
        tronco(u - .34, u + .34, .84, 0.0, u - .34, u + .34, .40, .84, negro, negro)


def coches(ejes):
    M = {}
    rej = rejilla_cerca()
    r = np.random.default_rng(1980)
    colores = [lin(*c) for c in ((188, 190, 188), (36, 40, 46), (110, 30, 26), (40, 66, 104), (204, 188, 150), (94, 72, 52), (222, 220, 212), (52, 86, 70), (160, 120, 40))]
    for nombre, l in ejes:
        ls = LineString(l)
        if ls.length < 20:
            continue
        for lado in (-4.9, 4.9):
            u = 9.0
            while u < ls.length - 9:
                a, b = np.array(ls.interpolate(u - 2).coords[0]), np.array(ls.interpolate(u + 2).coords[0])
                d = (b - a) / max(np.linalg.norm(b - a), .1)
                c = (a + b) / 2 + np.array([-d[1], d[0]]) * lado
                s, t = geo.a_calle(*c)
                u += 6.6
                if not ((-260 < s < 1000 and -190 < t < 190) or ("CALIFORNIA" in nombre and 800 < s < 1280 and abs(t) < 12)) or (-140 < s < 800 and -104 < t < 108) or r.random() > .72:
                    continue
                if "STOCKTON TUNL" in nombre:
                    continue
                if lado > 0:
                    d = -d
                tipo = int(r.integers(3))
                lg = [2.45, 2.25, 2.05][tipo] * .62
                n = np.array([-d[1], d[0]])
                q = np.array([(u_, v_) for u_ in (-lg, lg) for v_ in (-.84, .84)])
                z = np.array([z_malla(*(c + d * u_ + n * v_), rej) for u_, v_ in q])
                z0, pend, alabeo = np.linalg.lstsq(np.column_stack([np.ones(4), q]), z, rcond=None)[0]
                clave = f"fondo_coches_{int(s // 450)}_{int(t > 0)}"
                coche(M.setdefault(clave, Malla()), c, d, z0, pend, alabeo, colores[int(r.integers(len(colores)))], tipo)
    return M


def puente():
    """Tramo oeste (1936), gris aluminio. Pilas en su sitio (OpenStreetMap); alturas publicadas, cotas del tablero aproximadas."""
    M = Malla()
    gris, somb, horm = lin(168, 172, 172), lin(122, 128, 130), lin(176, 168, 152)
    W = {k: np.array(v, float) for k, v in (("W1", (1647, -615)), ("W2", (2060, -125)), ("W3", (2511, 415)), ("W4", (2755, 705)),
                                           ("W5", (2998, 995)), ("W6", (3450, 1534)), ("W7", (3692, 1822)), ("YB", (3900, 2190)), ("R", (1400, -900)))}
    ZT = {"R": 22, "W1": 36, "W2": 51, "W3": 62, "W4": 66, "W5": 64, "W6": 55, "W7": 50, "YB": 46}        # tablero superior
    alto = {"W2": 144, "W3": 158, "W5": 158, "W6": 144}
    orden = ["R", "W1", "W2", "W3", "W4", "W5", "W6", "W7", "YB"]
    eje = (W["YB"] - W["W1"]) / np.linalg.norm(W["YB"] - W["W1"])
    lat = np.array([-eje[1], eje[0]]) * 10.5
    for a, b in zip(orden, orden[1:]):
        A, B = W[a], W[b]
        L = np.linalg.norm(B - A)
        n = max(1, int(L / 14))
        for i in range(n):
            p0, p1 = A + (B - A) * i / n, A + (B - A) * (i + 1) / n
            z0, z1 = ZT[a] + (ZT[b] - ZT[a]) * i / n, ZT[a] + (ZT[b] - ZT[a]) * (i + 1) / n
            for s in (-1, 1):
                q0, q1 = p0 + lat * s, p1 + lat * s
                M.palo("fondo_muro", P(q0, z0), P(q1, z1), 1.6, gris)
                M.palo("fondo_muro", P(q0, z0 - 9), P(q1, z1 - 9), 1.3, somb)
                M.palo("fondo_muro", P(q0, z0 - 9), P(q0, z0), .7, gris)
                M.palo("fondo_muro", P(q0, z0 - 9) if i % 2 else P(q0, z0), P(q1, z1) if i % 2 else P(q1, z1 - 9), .6, gris)
            for dz in (-.5, -7.8):
                M.quad("fondo_muro", P(p0 - lat, z0 + dz), P(p1 - lat, z1 + dz), P(p1 + lat, z1 + dz), P(p0 + lat, z0 + dz), col=somb)
                M.quad("fondo_muro", P(p0 + lat, z0 + dz - .4), P(p1 + lat, z1 + dz - .4), P(p1 - lat, z1 + dz - .4), P(p0 - lat, z0 + dz - .4), col=somb * .6)
    for k, h in alto.items():
        c = W[k]
        for s in (-1, 1):
            p = c + lat * s * 1.12
            M.caja("fondo_muro", p, eje, 9.0, 4.6, 0, ZT[k] - 8, gris)
            M.caja("fondo_muro", p, eje, 6.4, 3.8, ZT[k] - 8, h, gris)
        M.caja("fondo_muro", c, eje, 20, 34, -3, 9, horm)
        a, b = c - lat * 1.12, c + lat * 1.12
        tramos = [(10, 26), (26, ZT[k] - 10)] + [(ZT[k] + 4 + i * (h - ZT[k] - 8) / 4, ZT[k] + 4 + (i + 1) * (h - ZT[k] - 8) / 4) for i in range(4)]
        for z0, z1 in tramos:
            M.palo("fondo_muro", P(a, z0), P(b, z1), 1.7, gris)
            M.palo("fondo_muro", P(b, z0), P(a, z1), 1.7, gris)
            M.palo("fondo_muro", P(a, z1), P(b, z1), 2.2, gris)
        M.caja("fondo_muro", c, eje, 6, 27, h - 4, h + 2, gris)
    for k, h in (("W4", 92), ("W1", 46)):                       # anclajes de hormigón
        M.caja("fondo_muro", W[k], eje, 42 if k == "W4" else 34, 30, -3, ZT[k] - 9, horm)
        if k == "W4":
            M.caja("fondo_muro", W[k], eje, 26, 26, ZT[k] - 9, h, horm)
    # cables principales y péndolas
    vanos = [("W1", "W2", ZT["W1"] + 3, 144, 6), ("W2", "W3", 144, 158, None), ("W3", "W4", 158, 92, 6), ("W4", "W5", 92, 158, 6), ("W5", "W6", 158, 144, None), ("W6", "W7", 144, ZT["W7"] + 3, 6)]
    for a, b, za, zb, flecha in vanos:
        A, B = W[a], W[b]
        n = 30 if flecha is None else 16
        ant = None
        for i in range(n + 1):
            f = i / n
            zt = ZT[a] + (ZT[b] - ZT[a]) * f
            if flecha is None:
                bajo = zt + 5
                z = za + (zb - za) * f - 4 * f * (1 - f) * ((za + zb) / 2 - bajo)
            else:
                z = za + (zb - za) * f - 4 * f * (1 - f) * flecha * 2.5
            act = (A + (B - A) * f, z)
            for s in (-1, 1):
                if ant:
                    M.palo("fondo_muro", P(ant[0] + lat * s * 1.12, ant[1]), P(act[0] + lat * s * 1.12, act[1]), 1.0, gris)
                if 0 < i < n and z - zt > 2:
                    M.palo("fondo_muro", P(act[0] + lat * s * 1.05, zt), P(act[0] + lat * s * 1.12, z), .25, somb)
            ant = act
    return M


def bahia():
    M = Malla()
    x0, y0, x1, y1 = -9000, -12000, 26000, 17000
    M.quad("fondo_agua", np.array([x0, y0, .7]), np.array([x1, y0, .7]), np.array([x1, y1, .7]), np.array([x0, y1, .7]),
           uv=[(x0 / 90, -y0 / 90), (x1 / 90, -y0 / 90), (x1 / 90, -y1 / 90), (x0 / 90, -y1 / 90)])
    return M


def relieve(M, X, Y, Z, fuera):
    r = np.random.default_rng(3)
    ruido = r.random(Z.shape)
    col = np.zeros((*Z.shape, 3))
    urb, oro, arb, roca = lin(170, 162, 148), lin(172, 146, 96), lin(66, 76, 48), lin(140, 124, 100)
    for j in range(Z.shape[0]):
        for i in range(Z.shape[1]):
            z, q = Z[j, i], ruido[j, i]
            if z < 70:
                col[j, i] = urb * (.75 + .5 * q) if q < .82 else arb
            else:
                col[j, i] = arb * (.8 + .5 * q) if q < .45 else oro * (.8 + .35 * q) if q < .9 else roca
    for j in range(Z.shape[0] - 1):
        for i in range(Z.shape[1] - 1):
            q = [(j + 1, i), (j + 1, i + 1), (j, i + 1), (j, i)]        # fila 0 = norte
            if max(Z[a, b] for a, b in q) < 1.5 or fuera(X[j, i], Y[j, i]):
                continue
            M.quad("fondo_muro", *[np.array([X[a, b], Y[a, b], Z[a, b] if Z[a, b] > 1.5 else -1.0]) for a, b in q],
                   uv=[(X[a, b] / 60, Y[a, b] / 60) for a, b in q], cols=[col[a, b] for a, b in q])


def colinas():
    M = Malla()
    with np.load(AQUI / "este.npz") as f:
        a, x0, y1, paso = f["a"], float(f["x0"]), float(f["y1"]), float(f["paso"])
    k = 5
    a = a[::k, ::k]
    X, Y = np.meshgrid(x0 + (np.arange(a.shape[1]) * k + .5) * paso, y1 - (np.arange(a.shape[0]) * k + .5) * paso)
    relieve(M, X, Y, a, lambda x, y: x < 5000 and -3000 < y < 3000)
    # Yerba Buena, con árboles (terreno de cerca de la bahía)
    xs, ys = np.arange(3300, 4700, 50.), np.arange(2900, 1600, -50.)
    X, Y = np.meshgrid(xs, ys)
    Z = TERRL(X.ravel(), Y.ravel()).reshape(X.shape)
    r = np.random.default_rng(5)
    for j in range(len(ys) - 1):
        for i in range(len(xs) - 1):
            q = [(j + 1, i), (j + 1, i + 1), (j, i + 1), (j, i)]
            if max(Z[a_, b] for a_, b in q) < 2:
                continue
            c = lin(62, 74, 46) * r.uniform(.7, 1.4) if r.random() < .8 else lin(168, 140, 96)
            M.quad("fondo_muro", *[np.array([X[a_, b], Y[a_, b], Z[a_, b] + .2]) for a_, b in q], uv=[(X[a_, b] / 30, Y[a_, b] / 30) for a_, b in q], col=c)
    return M


def construye():
    ejes = calles()
    s0, t0, s1, t1 = CERCA
    textura_suelo(ejes, "suelo_cerca", (2048, 1024), CERCA, lambda x, y: geo.a_calle(x, y))
    textura_suelo(ejes, "suelo_lejos", (2048, 1536), LEJOS, lambda x, y: (x, y))
    yield "fondo_suelo", suelo_cerca()
    yield "fondo_suelo_lejos", suelo_lejos()
    for n, m in coches(ejes).items():
        yield n, m
    yield "fondo_puente", puente()
    yield "fondo_bahia", bahia()
    yield "fondo_colinas", colinas()
