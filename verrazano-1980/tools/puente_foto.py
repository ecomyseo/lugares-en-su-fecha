"""Texturas fotográficas del puente: conservan el despiece dibujado (chapas, remaches, juntas, carriles) y toman de foto el material.

    python tools/puente_foto.py [acero|hormigon|firme|escollera|rotulos|detalles|materiales ...]
Escalas (las de salida/puente): acero 8 m, hormigón 4,8 m, firme 15 m a lo largo, escollera 8 m por vuelta; en el puente colgante,
torre 8,56 x 11 m, celosía 3,79 m a lo largo (hoja de recortes: FILAS en obra80.py), cartela 2,6 x 2 m, fondo 4 m, anclaje 10 m.
"""
import json
import math
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.spatial import cKDTree

import suelo_foto as sf

PIEZA = Path("D:/dev/verrazano-1980/salida/puente")
TEX = PIEZA / "tex"
N = 2048
LUZ = np.array([0.2126, 0.7152, 0.0722], np.float32)


def grano(ident, lado, sigma, fuerza=1.0):
    """Detalle de la foto sin su tono: foto / foto desenfocada, repetido hasta N."""
    y = sf.a_lineal(sf.abrir(ident, "color")) @ LUZ
    y = cv2.resize(y, (lado, lado), interpolation=cv2.INTER_AREA)
    m = lado
    t = np.tile(y, (3, 3))
    b = cv2.GaussianBlur(t, (0, 0), sigma)[m:2 * m, m:2 * m]
    g = np.clip(y / np.maximum(b, 1e-4), 0.2, 3.0) ** fuerza
    return np.tile(g, (N // lado, N // lado)).astype(np.float32)


def guardar(nombre, lineal):
    cv2.imwrite(str(TEX / f"{nombre}.png"), sf.a_srgb(lineal)[..., ::-1])


def normal(nombre, h, fuerza):
    gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * fuerza
    gy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * fuerza
    v = np.dstack([-gx, gy, np.ones_like(h)])
    v /= np.linalg.norm(v, axis=2)[..., None]
    cv2.imwrite(str(TEX / f"{nombre}_n.png"), ((v * 0.5 + 0.5) * 255 + 0.5).astype(np.uint8)[..., ::-1])


def rugosidad(nombre, r):
    cv2.imwrite(str(TEX / f"{nombre}_r.png"), (np.clip(r, 0, 1) * 255).astype(np.uint8))


def chorros(semilla, desde, largo, cuantos, ancho=(3, 14)):
    """Máscara de regueros que nacen en las filas dadas y bajan perdiéndose."""
    rng = np.random.default_rng(semilla)
    m = np.zeros((N, N), np.float32)
    for y0 in desde:
        for _ in range(cuantos):
            x, w, l = rng.integers(0, N), rng.uniform(*ancho), int(rng.uniform(0.2, 1.0) * largo)
            yy = np.arange(l)
            deriva = np.cumsum(rng.normal(0, 0.12, l))
            perfil = np.exp(-((np.arange(-24, 25)[None, :] - deriva[:, None]) / (w * (1 - 0.5 * yy / l))[:, None]) ** 2)
            perfil *= ((1 - yy / l) ** 1.3)[:, None] * rng.uniform(0.25, 1.0)
            f = (y0 + yy) % N
            c = (x + np.arange(-24, 25)) % N
            m[np.ix_(f, c)] = np.maximum(m[np.ix_(f, c)], perfil)
    return m


def acero():
    # la misma pintura de las torres; en la foto de Hayes (1964) las vigas de los accesos salen casi tan claras como los pilares; 2048 px = 8 m
    base = sf.a_lineal((150, 159, 162))
    g = grano("green_metal_rust", 1024, 50, 0.9) ** 0.30 * grano("concrete_layers_02", 2048, 200, 1.0) ** 0.30
    manchas = 1 + sf.ruido(1.9, N, 3) * 0.05 + sf.ruido(1.1, N, 4) * 0.035
    x = base[None, None] * (g * manchas)[..., None]
    juntas_y, juntas_x = (0, 1024), (0, 682, 1364)
    h = np.zeros((N, N), np.float32)
    for y, k in zip(juntas_y, (1.0, 0.35)):                     # a pleno sol la torre real se ve lisa: juntas finas, sin rayado de tablas
        h[y:y + 68] += k
        x[y + 68:y + 74] *= 1 - 0.22 * k
    for c in juntas_x:
        h[:, c:c + 40] += 0.7
        x[:, c + 40:c + 45] *= 0.80
    h = cv2.GaussianBlur(h, (0, 0), 1.0)
    # sin escalones de luz a lo alto ni a lo ancho de la vuelta: repetida cada 8 m, la torre salía a franjas
    for eje in (1, 0):
        m = cv2.GaussianBlur(np.tile(x.mean(axis=(eje, 2)), 3).reshape(-1, 1).astype(np.float32), (1, 0 or 181), 60)[N:2 * N, 0]
        m = np.clip(m / m.mean(), 0.5, 2)
        x = x / (m[:, None, None] if eje == 1 else m[None, :, None])
    # suciedad que baja de cada junta y óxido en puntos y regueros
    sucio = np.maximum(chorros(5, [y + 68 for y in juntas_y], 900, 70, (5, 22)), chorros(50, [y + 72 for y in juntas_y], 420, 120, (2, 7)) * 0.8)
    x *= 1 - sucio[..., None] * np.array([0.09, 0.10, 0.11], np.float32)
    ox = np.clip(sf.ruido(0.8, N, 6) * 0.75 + sf.ruido(1.2, N, 7) * 0.5 - 2.05, 0, 1)
    ox = np.maximum(ox, chorros(8, [66, 1090], 520, 14, (2, 5)) * 0.75)
    oxido = sf.a_lineal(cv2.resize(sf.abrir("road_damaged", "color"), (N, N))) * 1.5
    x = x * (1 - ox[..., None]) + oxido * ox[..., None]
    # remaches: casquetes de 24 mm de radio
    r = 6.5
    yy, xx = np.mgrid[-9:10, -9:10].astype(np.float32)
    dd = np.hypot(xx, yy)
    casco = np.sqrt(np.clip(1 - (dd / r) ** 2, 0, 1)) * 3.4
    falda = (np.hypot(xx - 1.5, yy - 5) < r) & (dd >= r)
    rng = np.random.default_rng(9)

    def remache(cx, cy):
        f, c = (cy + np.arange(-9, 10)) % N, (cx + np.arange(-9, 10)) % N
        ij = np.ix_(f, c)
        h[ij] = h[ij] + casco
        t = x[ij]
        t[dd < r] *= 1.05
        t[falda] *= 0.66
        if rng.random() < 0.035:
            k = (np.clip(1.2 - dd / (r + 2), 0, 0.75) * (0.55 + 0.45 * rng.random(dd.shape)))[..., None].astype(np.float32)
            t[:] = t * (1 - k) + oxido[ij] * k
        x[ij] = t

    for y in (18, 50, 1042, 1074):
        for c in range(16, N, 40):
            remache(c, y)
    for c in (11, 30, 693, 712, 1375, 1394):
        for y in range(96, N, 44):
            remache(c, y)
    guardar("acero", x)
    normal("acero", h, 0.55)
    rugosidad("acero", 0.50 + sucio * 0.25 + ox * 0.35 + (1 - g) * 0.25)
    return "acero"


def hormigon():
    # anclaje: encofrado en tongadas de 1,2 m; 2048 px = 4,8 m
    base = sf.a_lineal((176, 170, 156))
    g = grano("concrete_layers_02", 1024, 130, 1.0) ** 0.8 * grano("asphalt_04", 1024, 30, 1.0) ** 0.5
    poros = np.clip(1 - grano("concrete_wall_008", 1024, 14, 1.0), 0, 1)
    x = base[None, None] * (g * (1 + sf.ruido(2.0, N, 13) * 0.07) * (1 - poros * 0.5))[..., None]
    h = (g - 1) * 2.0 - poros * 2.0
    rng = np.random.default_rng(14)
    for i in range(4):
        x[i * 512:(i + 1) * 512] *= rng.uniform(0.93, 1.06)
        x[i * 512:i * 512 + 7] *= 0.66
        h[i * 512:i * 512 + 7] -= 1.6
        for j in range(2):
            c = (j * 1024 + (512 if i % 2 else 0)) % N
            x[i * 512:(i + 1) * 512, c:c + 5] *= 0.74
            h[i * 512:(i + 1) * 512, c:c + 5] -= 1.0
            for tx, ty in ((128, 120), (896, 120), (128, 392), (896, 392)):
                cy, cx = i * 512 + ty, (c + tx) % N
                yy, xx = np.mgrid[-13:14, -13:14]
                m = np.hypot(xx, yy) < 11
                f, k = cy + np.arange(-13, 14), (cx + np.arange(-13, 14)) % N
                ij = np.ix_(f, k)
                t, hh = x[ij], h[ij]
                t[m] *= 0.55
                hh[m] -= 1.5
                x[ij], h[ij] = t, hh
    agua = chorros(15, [7, 519, 1031, 1543], 760, 46, (6, 24))
    cal = chorros(16, [7, 1031], 600, 6, (3, 9))
    x *= 1 - agua[..., None] * np.array([0.42, 0.44, 0.48], np.float32)
    x = x * (1 - cal[..., None] * 0.6) + np.array([0.62, 0.60, 0.55], np.float32) * cal[..., None] * 0.6
    guardar("hormigon", x)
    normal("hormigon", cv2.GaussianBlur(h.astype(np.float32), (0, 0), 0.8), 0.5)
    rugosidad("hormigon", 0.88 - agua * 0.1)
    return "hormigon"


def firme():
    """Mismo reparto que el dibujado: 3 carriles (0-1024), 2 (1024-1664), 1 (1664-2048); V = 15 m."""
    x = np.zeros((N, N, 3), np.float32) + sf.a_lineal((124, 120, 113))
    # el grano se ve a otra escala en cada sentido; el detalle fino lo pone el material de cerca
    g = grano("asphalt_04", 1024, 60, 1.0) ** 0.9
    x *= (g * (1 + sf.ruido(1.7, N, 23) * 0.06 + sf.ruido(0.6, N, 24) * 0.05))[..., None]
    rng = np.random.default_rng(25)
    for x0, ancho, metros, n in ((0, 1024, 11.3, 3), (1024, 640, 9.6, 2), (1664, 384, 7.0, 1)):
        ppm = ancho / metros
        arcen = (metros - n * 3.45) / 2
        c = np.arange(ancho)
        onda = cv2.GaussianBlur(rng.normal(size=(N, 1)).astype(np.float32), (1, 0), 0, sigmaY=90, borderType=cv2.BORDER_REFLECT)[:, 0]
        onda = onda / onda.std()
        for k in range(n):
            eje = (arcen + 3.45 * (k + 0.5)) * ppm
            for dx, f, s in ((-0.85, 0.13, 0.30), (0.85, 0.13, 0.30), (0.0, 0.26, 0.20)):
                p = np.exp(-((c - eje - dx * ppm) / (s * ppm)) ** 2) * f
                x[:, x0:x0 + ancho] *= 1 - (p[None] * (1 + onda[:, None] * 0.35))[..., None]

        def raya(pos, color, tramo=1.0):
            a = x0 + int(round((pos - 0.06) * ppm))
            b = max(a + 2, x0 + int(round((pos + 0.06) * ppm)))
            f = int(N * tramo)
            q = x[:f, a:b]
            gasto = np.clip(sf.ruido(0.8, N, 100 + a)[:f, a:b] * 0.28 + 0.24 + (1 - g[:f, a:b]) * 1.0, 0, 0.95)[..., None]
            x[:f, a:b] = np.array(color, np.float32) * (1 - gasto) + q * gasto

        for k in range(1, n):
            raya(arcen + 3.45 * k, (0.55, 0.54, 0.49), 0.3)
        raya(max(0.25, arcen - 0.1), (0.48, 0.28, 0.04))
        raya(min(metros - 0.25, metros - arcen + 0.1), (0.55, 0.54, 0.49))
    # parches y juntas selladas
    for _ in range(9):
        f, c, a, l = rng.integers(60, N - 420), rng.integers(0, N - 90), rng.integers(30, 80), rng.integers(90, 380)
        x[f:f + l, c:c + a] *= rng.uniform(0.60, 0.80)
    for f in (690, 1372):
        x[f:f + 5] *= 0.42
    x[0:9] *= 0.30                                     # junta de dilatación
    x[9:15] *= 1.2
    guardar("firme", x)
    return "firme"


def escollera():
    """Bloques de granito: reparto de Voronoi, y cada bloque con su trozo de foto de roca."""
    foto = sf.a_lineal(sf.abrir("Rocks011", "color"))
    foto = foto / (foto @ LUZ).mean()
    nf = cv2.GaussianBlur(foto @ LUZ, (0, 0), 2)
    rng = np.random.default_rng(31)
    k = 13
    jj, ii = np.meshgrid(np.arange(k), np.arange(k))
    p = np.stack([(ii + rng.uniform(0.08, 0.92, ii.shape)), (jj + rng.uniform(0.08, 0.92, ii.shape))], -1).reshape(-1, 2) * N / k
    todos = np.vstack([p + [dy * N, dx * N] for dy in (-1, 0, 1) for dx in (-1, 0, 1)])
    ident = np.tile(np.arange(len(p)), 9)
    Y, X = np.mgrid[0:N, 0:N].astype(np.float32)
    q = np.stack([Y + sf.ruido(1.5, N, 32) * 9, X + sf.ruido(1.5, N, 33) * 9], -1).reshape(-1, 2)
    _, i = cKDTree(todos).query(q, 2, workers=4)
    a, b = todos[i[:, 0]], todos[i[:, 1]]
    d = (((a + b) / 2 - q) * (b - a)).sum(1) / np.maximum(np.linalg.norm(b - a, axis=1), 1e-6)
    d = d.reshape(N, N).astype(np.float32)
    n = ident[i[:, 0]].reshape(N, N)
    del i, a, b, q
    des = rng.integers(0, N, (len(p), 2))
    giro = rng.random(len(p)) < 0.5
    f, c = (Y.astype(int) + des[n, 0]) % N, (X.astype(int) + des[n, 1]) % N
    f, c = np.where(giro[n], c, f), np.where(giro[n], f, c)
    col = foto[f, c] * sf.a_lineal((134, 127, 114))
    tono = rng.uniform(0.62, 1.30, len(p)).astype(np.float32)[n]
    calor = rng.uniform(-0.07, 0.07, len(p)).astype(np.float32)[n]
    col = col * tono[..., None] * (1 + calor[..., None] * np.array([1, 0, -1], np.float32))
    hueco = np.clip(1 - d / 13.0, 0, 1)
    col *= (1 - hueco * 0.90)[..., None]
    # cara inclinada de cada bloque: la normal cambia de un bloque a otro
    dirx, diry = rng.uniform(-0.5, 0.5, len(p)).astype(np.float32), rng.uniform(-0.5, 0.5, len(p)).astype(np.float32)
    h = np.sqrt(np.clip(d / 60, 0, 1)) * 26 + nf[f, c] * 5
    gx = np.roll(h, -1, 1) - np.roll(h, 1, 1)
    gy = np.roll(h, -1, 0) - np.roll(h, 1, 0)
    v = np.dstack([-gx * 0.5 + dirx[n], gy * 0.5 + diry[n], np.ones_like(h)])
    v /= np.linalg.norm(v, axis=2)[..., None]
    guardar("escollera", col)
    cv2.imwrite(str(TEX / "escollera_n.png"), ((v * 0.5 + 0.5) * 255).astype(np.uint8)[..., ::-1])
    return "escollera"


def rotulos():
    im = Image.new("RGB", (1024, 1024), (10, 92, 68))
    dr = ImageDraw.Draw(im)

    def letra(t):
        return ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", t)

    def flecha(cx, cy, grados, largo=62):
        a = np.radians(grados)
        u, v = np.array([np.cos(a), -np.sin(a)]), np.array([np.sin(a), np.cos(a)])
        c = np.array([cx, cy])
        punta, cola = c + u * largo / 2, c - u * largo / 2
        cuello = punta - u * 30
        pts = [cola + v * 6, cuello + v * 6, cuello + v * 21, punta, cuello - v * 21, cuello - v * 6, cola - v * 6]
        dr.polygon([tuple(p) for p in pts], fill=(236, 238, 230))

    filas = [("278", "Verrazano-Narrows Br", "Staten Island  New Jersey", []), ("278", "Staten Island", "New Jersey", [270] * 3),
             ("278", "Gowanus Expwy", "Manhattan", [270] * 2), (None, "Belt Pkwy", "92 St  Fort Hamilton", [45])]
    for i, (escudo, a, b, flechas) in enumerate(filas):
        y = i * 256
        dr.rounded_rectangle((8, y + 8, 1016, y + 248), 22, outline=(232, 235, 228), width=8)
        x0 = 40
        if escudo:
            dr.polygon([(40, y + 50), (100, y + 36), (160, y + 50), (156, y + 118), (100, y + 160), (44, y + 118)], fill=(30, 60, 140),
                       outline=(240, 240, 240))
            dr.rectangle((44, y + 52, 156, y + 76), fill=(180, 30, 40))
            dr.text((100, y + 108), escudo, font=letra(46), fill=(245, 245, 245), anchor="mm")
            x0 = 190
        dr.text(((x0 + 1000) / 2, y + 82), a, font=letra(70 if len(a) < 16 else 60), fill=(238, 240, 234), anchor="mm")
        ancho = letra(56).getlength(b) + 78 * len(flechas)
        ini = (x0 + 1000) / 2 - ancho / 2
        dr.text((ini, y + 180), b, font=letra(56), fill=(238, 240, 234), anchor="lm")
        for k, g in enumerate(flechas):
            flecha(ini + letra(56).getlength(b) + 52 + 78 * k, y + 180, g)
    x = sf.a_lineal(np.asarray(im))
    m = cv2.resize(grano("green_metal_rust", 1024, 60, 1.0) ** 0.5 * (1 + sf.ruido(1.8, N, 41) * 0.05), (1024, 1024), interpolation=cv2.INTER_AREA)
    guardar("rotulos", x * 0.86 * m[..., None])
    return "rotulos"


def remachar(x, h, puntos, r, oxido, semilla, alto=3.0, picado=0.05):
    """Cabezas de roblón en los puntos dados (px): relieve, brillo arriba, sombra debajo y alguna picada de óxido."""
    alto_t, ancho_t = h.shape
    k = int(math.ceil(r)) + 3
    yy, xx = np.mgrid[-k:k + 1, -k:k + 1].astype(np.float32)
    dd = np.hypot(xx, yy)
    casco = np.sqrt(np.clip(1 - (dd / r) ** 2, 0, 1)) * alto
    falda = (np.hypot(xx - r * 0.2, yy - r * 0.75) < r) & (dd >= r)
    rng = np.random.default_rng(semilla)
    for cx, cy in puntos:
        ij = np.ix_((int(cy) + np.arange(-k, k + 1)) % alto_t, (int(cx) + np.arange(-k, k + 1)) % ancho_t)
        h[ij] += casco
        t = x[ij]
        t[dd < r] *= 1.06
        t[falda] *= 0.60
        if rng.random() < picado:
            m = (np.clip(1.3 - dd / (r + 2), 0, 0.8) * (0.55 + 0.45 * rng.random(dd.shape)))[..., None].astype(np.float32)
            t[:] = t * (1 - m) + oxido[ij] * m
        x[ij] = t


def oxido_foto():
    return sf.a_lineal(cv2.resize(sf.abrir("road_damaged", "color"), (N, N))) * 1.5


PINTURA = (143, 152, 155)                      # gris medio y frío de Triborough: al sol, más oscuro que el cielo (foto de 1964); tono, de las de 1969, 1971 y 1973


def torre():
    """Chapa celular de las torres: costuras remachadas cada 1,07 m, junta de montaje cada 11 m; limpia arriba y chorreada bajo el tablero."""
    oxido = oxido_foto()
    g = grano("green_metal_rust", 1024, 50, 0.9) ** 0.12 * grano("concrete_layers_02", 2048, 200, 1.0) ** 0.10      # poca mancha: de lejos no debe parecer hormigón
    manchas = 1 + sf.ruido(1.9, N, 61) * 0.028 + sf.ruido(1.1, N, 62) * 0.018
    limpia = sf.a_lineal(PINTURA)[None, None] * (g * manchas)[..., None]
    h = np.zeros((N, N), np.float32)
    puntos = []
    for i in range(8):                                                     # costuras verticales
        c = i * 256
        h[:, (c + np.arange(-19, 20)) % N] += 0.9
        limpia[:, (c + np.arange(-19, 20)) % N] *= 0.93
        limpia[:, (c + np.arange(19, 25)) % N] *= 0.66
        puntos += [(c + s * 10, y) for s in (-1, 1) for y in range(8, N, 16)]
        limpia[:, (np.arange(c, c + 256)) % N] *= np.random.default_rng(63 + i).uniform(0.97, 1.03)
    h[:64] += 1.2                                                          # cubrejunta horizontal
    limpia[64:69] *= 0.62
    puntos += [(x, y) for y in (8, 24, 40, 56) for x in range(8, N, 16)]
    h = cv2.GaussianBlur(h, (0, 0), 1.0)
    for nombre, chorro, tono in (("torre", 0.14, 0.0), ("torre_b", 0.40, 0.6)):
        x, hh = limpia.copy(), h.copy()
        polvo = np.maximum(chorros(65, [66], 1900, 90, (6, 26)), chorros(66, [66, 700, 1400], 700, 90, (2, 8)) * 0.8)
        x *= 1 - polvo[..., None] * np.array([0.30, 0.31, 0.33], np.float32) * (0.45 + 0.75 * tono)
        ox = np.maximum(chorros(67, [64], 1700, int(26 + 70 * tono), (2, 9)), chorros(68, [300, 900, 1500], 620, int(5 + 36 * tono), (1.5, 6)) * 0.85) * chorro
        ox = np.maximum(ox, np.clip(sf.ruido(0.8, N, 69) * 0.7 + sf.ruido(1.3, N, 70) * 0.5 - (2.2 - 0.55 * tono), 0, 1))
        x = x * (1 - ox[..., None]) + oxido * ox[..., None]
        if tono:
            x *= np.array([0.96, 0.945, 0.92], np.float32)         # en las fotos de 1969 y 1971 la pata es del mismo gris bajo el tablero
        remachar(x, hh, puntos, 4.6, oxido, 71, 2.4, 0.03 + 0.12 * tono)
        guardar(nombre, x)
        normal(nombre, hh, 0.5)
        rugosidad(nombre, 0.52 + polvo * 0.2 + ox * 0.35 + (1 - g) * 0.25)
    return "torre"


def ovalo(x, h, cx, cy, a, b):
    """Agujero de registro alargado: borde en relieve, negro dentro y luz en el canto de abajo."""
    y0, x0 = int(cy - b - 14), int(cx - a - 14)
    yy, xx = np.mgrid[y0:int(cy + b + 15), x0:int(cx + a + 15)].astype(np.float32)
    dx = np.maximum(np.abs(xx - cx) - (a - b), 0)
    d = np.hypot(dx, yy - cy) - b                                          # distancia al borde: negativa dentro
    ij = np.ix_(np.arange(y0, y0 + yy.shape[0]) % N, np.arange(x0, x0 + xx.shape[1]) % N)
    m = np.clip(0.5 - d, 0, 1)[..., None]
    fondo = 0.010 + 0.035 * np.clip((yy - cy) / b, 0, 1)[..., None] ** 2   # se ve algo del canto inferior
    x[ij] = x[ij] * (1 - m) + fondo * m
    anillo = np.exp(-((d - 5) / 3.0) ** 2)
    x[ij] *= 1 + 0.10 * anillo[..., None] * np.sign(cy - yy)[..., None]
    h[ij] += 1.4 * np.exp(-((d - 4) / 4.0) ** 2) - 5.0 * np.clip(-d / 6, 0, 1)


def celosia():
    """Hoja de recortes de la celosía (3,79 m por vuelta, 540 px/m): alma de cordón, chapa calada, alma de larguero con rigidizadores y chapa estrecha."""
    oxido = oxido_foto()
    g = grano("green_metal_rust", 1024, 50, 0.9) ** 0.34 * grano("concrete_layers_02", 2048, 200, 1.0) ** 0.30
    x = sf.a_lineal((150, 161, 160))[None, None] * (g * (1 + sf.ruido(1.7, N, 81) * 0.06))[..., None]
    h = np.zeros((N, N), np.float32)
    puntos = []

    def angular(y, alto, abajo):                                           # ala de angular remachada junto a un borde
        h[y:y + alto] += 1.6
        linea = y + alto if not abajo else y - 5
        x[linea:linea + 5] *= 0.55 if not abajo else 0.85
        puntos.extend((c, y + alto // 2) for c in range(20, N, 41))

    # alma de cordón (1,18 m): angulares arriba y abajo y cubrejunta a media vuelta
    angular(6, 74, False)
    angular(568, 74, True)
    h[84:564, 1010:1290] += 1.3
    x[84:564, 1290:1296] *= 0.7
    puntos += [(c, y) for c in (1034, 1074, 1114, 1186, 1226, 1266) for y in range(104, 560, 40)]
    # chapa calada (0,78 m): óvalos cada 0,95 m
    angular(654, 60, False)
    angular(1014, 60, True)
    for k in range(4):
        ovalo(x, h, 256 + 512 * k, 864, 150, 84)
    # alma de larguero (1,18 m): rigidizadores cada 1,26 m con su sombra
    angular(1086, 62, False)
    angular(1660, 62, True)
    for k in range(3):
        c = int((k + 0.5) * N / 3)
        h[1148:1660, c - 24:c + 24] += 2.2
        x[1148:1660, c - 6:c + 6] *= 1.18
        x[1148:1660, c + 24:c + 52] *= np.linspace(0.42, 0.95, 28)[None, :, None]
        puntos += [(c + s * 15, y) for s in (-1, 1) for y in range(1170, 1650, 42)]
    x[1148:1660] *= np.linspace(0.62, 1.0, 512)[:, None, None]             # la losa le da sombra por arriba
    # chapa estrecha (0,57 m): dos filas de roblones en cada borde
    puntos += [(c + (20 if k % 2 else 0), y) for k, y in enumerate((1756, 1790, 1984, 2018)) for c in range(20, N, 41)]
    for y in (0, 648, 1080, 1728):
        x[y:y + 6] *= 0.5
    sucio = np.maximum(chorros(82, [80, 720, 1150, 1760], 420, 90, (4, 18)), chorros(83, [80, 720, 1150], 480, 60, (2, 6)))
    x *= 1 - sucio[..., None] * np.array([0.26, 0.29, 0.33], np.float32)
    ox = np.maximum(chorros(84, [78, 715, 1140, 1760], 430, 34, (2, 8)) * 0.75, np.clip(sf.ruido(0.8, N, 85) * 0.8 + sf.ruido(1.3, N, 86) * 0.5 - 1.75, 0, 1))
    x = x * (1 - ox[..., None]) + oxido * ox[..., None]
    h = cv2.GaussianBlur(h, (0, 0), 1.1)
    remachar(x, h, puntos, 8.5, oxido, 87, 3.6, 0.10)
    guardar("celosia", x)
    normal("celosia", h, 0.55)
    rugosidad("celosia", 0.55 + sucio * 0.2 + ox * 0.32 + (1 - g) * 0.2)
    return "celosia"


def cartela():
    """Chapa de nudo de 2,6 x 2 m, cuajada de roblones en filas a escuadra con cada barra (HAER NY-303, vista del nudo)."""
    oxido = oxido_foto()
    g = grano("green_metal_rust", 1024, 50, 0.9) ** 0.34 * grano("concrete_layers_02", 2048, 200, 1.0) ** 0.30
    x = sf.a_lineal((156, 167, 166))[None, None] * (g * (1 + sf.ruido(1.7, N, 91) * 0.05))[..., None]
    h = np.zeros((N, N), np.float32)
    puntos = []
    for c in range(60, N - 40, 76):                                        # cordón: retícula al tresbolillo en el tercio inferior
        puntos += [(c + (38 if k % 2 else 0), N - 70 - 74 * k) for k in range(9)]
    for lado in (-1, 1):                                                   # diagonales: haces inclinados
        for i in range(12):
            for j in range(-3, 4):
                d = np.array([lado * 0.62, -0.785])
                p = np.array([N / 2 + lado * 200, N - 760]) + d * i * 80 + np.array([-d[1], d[0]]) * j * 78
                if 30 < p[0] < N - 30 and 40 < p[1] < N - 740:
                    puntos.append(tuple(p))
    sucio = chorros(92, [300, 900, 1400], 900, 60, (6, 30))
    x *= 1 - sucio[..., None] * np.array([0.28, 0.31, 0.35], np.float32)
    ox = np.maximum(chorros(93, [500, 1300], 700, 26, (3, 12)) * 0.75, np.clip(sf.ruido(0.8, N, 94) * 0.8 + sf.ruido(1.3, N, 95) * 0.5 - 1.85, 0, 1))
    x = x * (1 - ox[..., None]) + oxido * ox[..., None]
    remachar(x, h, puntos, 14.5, oxido, 96, 6.0, 0.10)
    x, h = cv2.resize(x, (1024, 1024), interpolation=cv2.INTER_AREA), cv2.resize(h, (1024, 1024), interpolation=cv2.INTER_AREA)
    guardar("cartela", x)
    normal("cartela", h, 0.6)
    return "cartela"


def fondo():
    """Vientre del tablero: chapa acanalada comida por el óxido, con manchas de sal y restos de pintura (foto del tablero desde el paseo)."""
    oxido = oxido_foto()
    o = oxido @ LUZ
    o = np.clip(o / cv2.GaussianBlur(np.tile(o, (3, 3)), (0, 0), 90)[N:2 * N, N:2 * N], 0.3, 2.2)
    m = 0.5 + 0.28 * sf.ruido(1.8, N, 101) + 0.2 * sf.ruido(1.1, N, 102)
    a, b = sf.a_lineal((104, 66, 48)), sf.a_lineal((122, 104, 90))
    x = (a[None, None] * (1 - np.clip(m, 0, 1))[..., None] + b[None, None] * np.clip(m, 0, 1)[..., None]) * (o ** 0.7)[..., None]
    fila = np.arange(N) * 2 * np.pi / 64                                   # 32 canales de 12,5 cm, a lo largo del puente
    canal = np.sin(fila)
    x *= (0.80 + 0.26 * np.clip(canal, -0.6, 1))[:, None, None]
    h = np.repeat((np.tanh(canal * 2.2) * 5.0)[:, None], N, 1).astype(np.float32) + (o.astype(np.float32) - 1) * 1.2
    sal = np.clip(sf.ruido(1.2, N, 103) * 0.6 + sf.ruido(0.7, N, 104) * 0.5 - 1.45, 0, 0.7)
    x = x * (1 - sal[..., None]) + np.array([0.42, 0.40, 0.36], np.float32) * sal[..., None]
    guardar("fondo", x)
    normal("fondo", h, 0.35)
    return "fondo"


def anclaje():
    """Hormigón liso de los anclajes: una junta de tongada cada 10 m con sus regueros y tablas finas de encofrado (HAER NY-303-17)."""
    base = sf.a_lineal((198, 193, 181))                                     # en la foto de Hayes (1964), más claro que los pilares en sombra
    g = grano("concrete_layers_02", 2048, 180, 1.0) ** 0.62 * grano("asphalt_04", 1024, 30, 1.0) ** 0.22
    poros = np.clip(1 - grano("concrete_wall_008", 1024, 14, 1.0), 0, 1)
    x = base[None, None] * (g * (1 + sf.ruido(2.1, N, 111) * 0.06 + sf.ruido(1.2, N, 112) * 0.03) * (1 - poros * 0.25))[..., None]
    h = (g - 1) * 1.3 - poros * 1.0
    rng = np.random.default_rng(113)
    y = 0
    while y < N:                                                           # tablas de 20-30 cm, apenas marcadas
        a = int(rng.uniform(40, 62))
        x[y:y + a] *= rng.uniform(0.975, 1.022)
        x[y:y + 1] *= 0.93
        h[y:y + 1] -= 0.35
        y += a
    x[:7] *= 0.42
    h[:7] -= 3.0
    agua = np.maximum(chorros(114, [6], 1950, 90, (8, 40)), chorros(115, [6, 500, 1100], 1100, 70, (3, 14)) * 0.8)
    cal = chorros(116, [6], 1300, 9, (3, 10))
    x *= 1 - agua[..., None] * np.array([0.25, 0.265, 0.295], np.float32)
    x = x * (1 - cal[..., None] * 0.55) + np.array([0.66, 0.64, 0.58], np.float32) * cal[..., None] * 0.55
    guardar("anclaje", x)
    normal("anclaje", cv2.GaussianBlur(h.astype(np.float32), (0, 0), 0.8), 0.45)
    rugosidad("anclaje", 0.86 - agua * 0.08)
    return "anclaje"


def pilar():
    """Hormigón liso y claro de los pilares y pretiles de los accesos (foto de Hayes, 1964) con dieciséis años de agua encima: ni tablas ni
    agujeros de encofrado, solo una junta fina por vuelta; 2048 px = 6 m."""
    base = sf.a_lineal((190, 185, 172))
    g = grano("concrete_layers_02", 2048, 180, 1.0) ** 0.45 * grano("asphalt_04", 1024, 30, 1.0) ** 0.16
    poros = np.clip(1 - grano("concrete_wall_008", 1024, 14, 1.0), 0, 1)
    x = base[None, None] * (g * (1 + sf.ruido(2.1, N, 141) * 0.045 + sf.ruido(1.2, N, 142) * 0.03) * (1 - poros * 0.18))[..., None]
    h = (g - 1) * 1.0 - poros * 0.8
    x[:4] *= 0.74
    h[:4] -= 1.4
    agua = np.maximum(chorros(143, [4], 1700, 42, (8, 34)) * 0.8, chorros(144, [4, 900], 900, 40, (3, 12)) * 0.6)
    x *= 1 - agua[..., None] * np.array([0.20, 0.215, 0.245], np.float32)
    guardar("pilar", x)
    normal("pilar", cv2.GaussianBlur(h.astype(np.float32), (0, 0), 0.8), 0.4)
    rugosidad("pilar", 0.86 - agua * 0.08)
    return "pilar"


def detalles():
    """Grano de cerca en coordenadas del mundo: 0,5 = no cambia nada."""
    for nombre, ident, sigma, f in (("det_acero", "green_metal_rust", 90, 0.55), ("det_hormigon", "concrete_layers_02", 120, 0.9),
                                    ("det_firme", "Asphalt031", 60, 0.8)):
        x = sf.a_lineal(sf.abrir(ident, "color")) @ LUZ
        b = cv2.GaussianBlur(np.tile(x, (3, 3)), (0, 0), sigma)[N:2 * N, N:2 * N]
        g = np.clip(x / b, 0.1, 2.0) ** f
        g = np.clip(g / g.mean() * 0.5, 0, 1)
        cv2.imwrite(str(TEX / f"{nombre}.png"), (g * 255).astype(np.uint8))
        nm = sf.abrir(ident, "normal").copy()
        nm[..., 1] = 255 - nm[..., 1]
        cv2.imwrite(str(TEX / f"{nombre}_n.png"), nm[..., ::-1])
    return "detalles"


def materiales():
    f = PIEZA / "materiales.json"
    m = json.loads(f.read_text(encoding="utf-8"))
    m["acero"].update(color="tex/acero.png", normal="tex/acero_n.png", rugosidad="tex/acero_r.png", metal=0.0, variacion=0.45,
                      detalle="tex/det_acero.png", detalle_normal="tex/det_acero_n.png", detalle_m=1.8)
    m["hormigon"].update(rugosidad="tex/hormigon_r.png", variacion=0.5, detalle="tex/det_hormigon.png", detalle_normal="tex/det_hormigon_n.png",
                         detalle_m=2.2)
    m["firme"].update(rugosidad=0.88, variacion=0.5, detalle="tex/det_firme.png", detalle_normal="tex/det_firme_n.png", detalle_m=1.6)
    m["escollera"].update(rugosidad=0.88, variacion=0.6, tinte=[0.55, 0.54, 0.50])      # solo asoma en los huecos entre las piedras
    for k in ("cable", "pendola"):
        m[k].update(metal=0.0, variacion=0.3)
    m["rotulo"].update(rugosidad=0.45)
    det_a = dict(detalle="tex/det_acero.png", detalle_normal="tex/det_acero_n.png", detalle_m=1.8)
    det_h = dict(detalle="tex/det_hormigon.png", detalle_normal="tex/det_hormigon_n.png", detalle_m=2.2)
    for k, var in (("torre", 0.40), ("torre_b", 0.55), ("celosia", 0.45), ("cartela", 0.45), ("fondo", 0.6)):
        m[k] = dict(tipo="opaco", color=f"tex/{k}.png", normal=f"tex/{k}_n.png", rugosidad=f"tex/{k}_r.png" if (TEX / f"{k}_r.png").exists() else 0.8,
                    metal=0.0, variacion=var, **det_a)
    m["anclaje"] = dict(tipo="opaco", color="tex/anclaje.png", normal="tex/anclaje_n.png", rugosidad="tex/anclaje_r.png", metal=0.0, variacion=0.5, **det_h)
    m["pilar"] = {**m["anclaje"], "color": "tex/pilar.png", "normal": "tex/pilar_n.png", "rugosidad": "tex/pilar_r.png", "variacion": 0.35}
    m["hormigon_t"] = {**m["hormigon"], "tinte": [0.88, 0.82, 0.74], "variacion": 0.7}      # pedestales de las torres: en la aérea de 1971, del mismo beis que el tablero
    m["luz_farola"] = dict(tipo="opaco", color=[0.44, 0.485, 0.475], rugosidad=0.12, metal=0.0)       # globo prismático de las farolas del tablero
    m["baranda"] = dict(tipo="hilo", color=[0.20, 0.225, 0.23], rugosidad=0.5, metal=0.0, radio=3.0, variacion=0.3)
    m["pendola"].update(radio=2.8)
    f.write_text(json.dumps(m, indent=1, ensure_ascii=False), encoding="utf-8")
    return "materiales"


if __name__ == "__main__":
    todo = dict(acero=acero, hormigon=hormigon, firme=firme, escollera=escollera, rotulos=rotulos, torre=torre, celosia=celosia, cartela=cartela, fondo=fondo,
                anclaje=anclaje, pilar=pilar, detalles=detalles, materiales=materiales)
    for k in sys.argv[1:] or todo:
        print(todo[k](), flush=True)
