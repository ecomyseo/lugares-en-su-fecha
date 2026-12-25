"""Atlas de la pieza edificios.   python -X utf8 salida/edificios/tex.py
muro   4 franjas de 512 px (3,6 m de alto, 14,4 m de ancho): ladrillo, sillería, revoco/terracota, almohadillado. Grises: se tiñen con el color de vértice.
piezas 8 franjas de 256 px: piedra lisa, cobre, pizarra, azotea, duelas, metal, lona, hormigón.
ventanas 8 filas de 256 px (ventanas, muros cortina, puertas y escaparates) con rugosidad (vidrio liso, carpintería mate).
lejos  8 filas de fachada pintada para el fondo (16 huecos x 8 plantas = 24 m x 27 m).
rotulos 16 filas de 128 px con los nombres.
"""
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage

AQUI = Path(__file__).resolve().parent
TEX = AQUI / "tex"
TEX.mkdir(exist_ok=True)
PBR = Path("D:/dev/verrazano-1980_dl/pbr")
rng = np.random.default_rng(1981)


def ruido(h, w, celda):
    a = rng.random((max(2, h // celda), max(2, w // celda)))
    z = ndimage.zoom(a, (h / a.shape[0], w / a.shape[1]), order=3, mode="grid-wrap", grid_mode=True)
    return np.clip(z[:h, :w], 0, 1)


def foto(ident, clave="diff"):
    d = PBR / ident
    fs = [f for f in d.iterdir() if f.suffix.lower() in (".jpg", ".png")]
    pref = {"diff": ("diff", "color"), "nor": ("nor_dx", "normaldx", "nor", "normal"), "rough": ("rough",)}[clave]
    for k in pref:
        for f in fs:
            if k in f.name.lower():
                return Image.open(f).convert("RGB")
    raise FileNotFoundError(f"{ident} {clave}")


def mosaico(im, lado_px, w, h):
    im = np.asarray(im.resize((lado_px, lado_px), Image.LANCZOS), np.float32)
    ry, rx = h // lado_px + 1, w // lado_px + 1
    return np.tile(im, (ry, rx, 1))[:h, :w]


def gris(a, media=0.62, contraste=1.0):
    g = a @ np.array([0.3, 0.6, 0.1]) / 255
    g = (g - g.mean()) * contraste + media
    return np.clip(g, 0, 1)


def normal_de(altura, fuerza):
    """Normal OpenGL desde un mapa de alturas (píxeles)."""
    dx = (np.roll(altura, -1, 1) - np.roll(altura, 1, 1)) * 0.5 * fuerza
    dy = (np.roll(altura, -1, 0) - np.roll(altura, 1, 0)) * 0.5 * fuerza
    n = np.dstack([-dx, dy, np.ones_like(altura)])
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    return n * 0.5 + 0.5


def guardar(nombre, a):
    a = np.clip(a * 255 + 0.5, 0, 255).astype(np.uint8)
    Image.fromarray(a).save(TEX / nombre)


def suciedad(h, w, fuerza=0.16):
    m = ruido(h, w, 160) * 0.6 + ruido(h, w, 40) * 0.4
    chorro = ndimage.zoom(rng.random((max(2, h // 200), w // 9)), (h / max(2, h // 200), w / (w // 9)), order=1)[:h, :w]
    return 1 - fuerza * np.clip((m - 0.35) * 1.8, 0, 1) - fuerza * 0.55 * np.clip((chorro - 0.55) * 2.5, 0, 1)


# ------------------------------------------------------------------ muro
def muro():
    W, H = 2048, 512
    ppm = 2048 / 14.4
    col, alt = [], []
    # 0 ladrillo: hiladas de 75 mm (a esta escala 10,7 px), piezas de 215 mm; variación por pieza
    h_h, l_b = 512 / 48, 2048 / 64
    yy, xx = np.mgrid[0:H, 0:W]
    fila = (yy / h_h).astype(int)
    xd = (xx + (fila % 2) * l_b / 2) % W
    pieza = (xd / l_b).astype(int)
    tono = rng.random((48, 64))[fila % 48, pieza % 64]
    junta = (((yy % h_h) < 1.6) | ((xd % l_b) < 1.6)).astype(float)
    a = 0.80 + 0.20 * (tono - 0.5) - 0.10 * (tono > 0.9) + 0.10 * (ruido(H, W, 3) - 0.5) + 0.08 * (ruido(H, W, 90) - 0.5)
    a = a * (1 - junta) + 0.90 * junta
    col.append(a * suciedad(H, W, 0.11))
    alt.append(ndimage.gaussian_filter((1 - junta) * 2 + tono * 0.6, 0.7))
    # 1 sillería: hiladas de 0,45 m, sillares de 1,2 m
    hs, ls = 512 / 8, 2048 / 12
    fila = (yy / hs).astype(int)
    xd = (xx + (fila % 2) * ls * 0.45) % W
    tono = rng.random((8, 12))[fila % 8, (xd / ls).astype(int) % 12]
    junta = (((yy % hs) < 2.2) | ((xd % ls) < 2.2)).astype(float)
    base = gris(mosaico(foto("concrete_wall_008"), 512, W, H), 0.84, 0.9)
    a = base + 0.09 * (tono - 0.5) + 0.05 * (ruido(H, W, 60) - 0.5)
    a = a * (1 - junta * 0.28)
    col.append(a * suciedad(H, W, 0.11))
    alt.append(ndimage.gaussian_filter((1 - junta) * 3, 1.0) + base * 1.5)
    # 2 revoco / terracota lisa
    base = gris(mosaico(foto("concrete_wall_004"), 512, W, H), 0.82, 0.6)
    col.append(base * suciedad(H, W, 0.14))
    alt.append(base * 2.0)
    # 3 almohadillado: hiladas de 0,6 m con junta honda
    hs, ls = 512 / 6, 2048 / 8
    fila = (yy / hs).astype(int)
    xd = (xx + (fila % 2) * ls / 2) % W
    tono = rng.random((6, 8))[fila % 6, (xd / ls).astype(int) % 8]
    prof = np.clip(np.minimum(yy % hs, hs - yy % hs) / 7, 0, 1) * np.clip(np.minimum(xd % ls, ls - xd % ls) / 4 + 0.35, 0, 1)
    base = gris(mosaico(foto("concrete_wall_008"), 400, W, H), 0.82, 1.0)
    a = (base + 0.08 * (tono - 0.5)) * (0.55 + 0.45 * prof)
    col.append(a * suciedad(H, W, 0.14))
    alt.append(prof * 7 + base)
    c = np.vstack(col)
    guardar("muro.png", np.dstack([c * 1.01, c, c * 0.975]))
    guardar("muro_n.png", np.vstack([normal_de(x, 0.8) for x in alt]))


# ------------------------------------------------------------------ piezas
def piezas():
    W, H = 2048, 256
    yy, xx = np.mgrid[0:H, 0:W]
    bandas, alts, rug = [], [], []

    def tono(g, rgb):
        return np.dstack([g * rgb[0], g * rgb[1], g * rgb[2]])

    # 0 piedra lisa (molduras)
    g = gris(mosaico(foto("concrete_wall_008"), 512, W, H), 0.86, 0.7) * suciedad(H, W, 0.2)
    bandas.append(tono(g, (1, 0.99, 0.96))); alts.append(g * 2); rug.append(0.85)
    # 1 cobre con verdín y juntas alzadas cada 0,6 m (128 px = 1 m)
    s = np.clip(1 - np.abs((xx % 77) - 3) / 3, 0, 1)
    m = ruido(H, W, 40) * 0.6 + ruido(H, W, 7) * 0.4
    g = np.dstack([0.33 + 0.10 * m, 0.53 + 0.10 * m, 0.46 + 0.07 * m])
    g *= (1 - 0.3 * np.clip((ruido(H, W, 90) - 0.55) * 3, 0, 1))[..., None] * suciedad(H, W, 0.25)[..., None]
    bandas.append(g + s[..., None] * 0.07); alts.append(s * 5 + m); rug.append(0.62)
    # 2 pizarra
    fila = yy // 32
    xd = (xx + (fila % 2) * 12) % W
    t = rng.random((8, 86))[fila % 8, (xd // 24) % 86]
    j = ((yy % 32 < 3) | (xd % 24 < 2))
    g = (0.30 + 0.16 * t) * np.where(j, 0.55, 1) * suciedad(H, W, 0.2)
    bandas.append(tono(g, (0.96, 0.98, 1.05))); alts.append((yy % 32) / 6 + t); rug.append(0.6)
    # 3 azotea de alquitrán
    g = gris(mosaico(foto("bitumen"), 512, W, H), 0.27, 1.0) * suciedad(H, W, 0.3)
    bandas.append(tono(g, (1, 1, 1.02))); alts.append(g * 3); rug.append(0.92)
    # 4 duelas de depósito
    t = rng.random(80)[(xx // 26) % 80]
    j = xx % 26 < 3
    aro = (yy % 64 < 7)
    g = (0.42 + 0.2 * t + 0.1 * (ruido(H, W, 4) - 0.5)) * np.where(j, 0.55, 1) * suciedad(H, W, 0.35)
    c = tono(g, (1.0, 0.82, 0.62))
    c[aro] = (0.14, 0.13, 0.12)
    bandas.append(c); alts.append((~j) * 3.0 + aro * 4); rug.append(0.85)
    # 5 metal pintado
    g = 0.85 + 0.08 * (ruido(H, W, 30) - 0.5) - 0.12 * np.clip((ruido(H, W, 12) - 0.7) * 4, 0, 1)
    bandas.append(tono(g, (1, 1, 1))); alts.append(g); rug.append(0.5)
    # 6 lona de toldo
    g = (0.85 + 0.06 * (ruido(H, W, 3) - 0.5)) * suciedad(H, W, 0.18)
    g = g * (1 - 0.1 * np.abs(np.sin(xx / 40.0)) ** 6)
    bandas.append(tono(g, (1, 1, 1))); alts.append(np.abs(np.sin(xx / 40.0)) * 6); rug.append(0.9)
    # 7 hormigón encofrado (obra)
    g = gris(mosaico(foto("concrete_layers_02"), 512, W, H), 0.55, 0.6) * suciedad(H, W, 0.25)
    bandas.append(tono(g, (1.0, 0.98, 0.94))); alts.append(g * 2); rug.append(0.9)
    guardar("piezas.png", np.vstack(bandas))
    guardar("piezas_n.png", np.vstack([normal_de(np.asarray(x, float), 0.7) for x in alts]))
    guardar("piezas_r.png", np.vstack([np.full((H, W, 3), r) for r in rug]))


# ------------------------------------------------------------------ ventanas
def cristal(w, h):
    """Vidrio visto de día: interior oscuro, persianas y cortinas a veces."""
    g = np.zeros((h, w, 3))
    cielo = np.linspace(1, 0, h)[:, None]
    g[:] = (0.055, 0.065, 0.075)
    g += cielo[..., None] * np.array((0.07, 0.085, 0.10))
    r = rng.random()
    if r < 0.45:   # persiana o estor a media altura
        k = int(h * rng.uniform(0.15, 0.65))
        tono = np.array([(0.72, 0.68, 0.57), (0.80, 0.79, 0.74), (0.55, 0.50, 0.38), (0.45, 0.47, 0.40)][rng.integers(4)])
        g[:k] = tono * 0.62
        if rng.random() < 0.5:
            g[:k:7] *= 0.7
    if rng.random() < 0.3:    # cortinas a los lados
        a = int(w * rng.uniform(0.12, 0.34))
        tono = np.array([(0.62, 0.56, 0.45), (0.5, 0.22, 0.16), (0.75, 0.73, 0.68)][rng.integers(3)]) * 0.6
        for x0, x1 in ((0, a), (w - a, w)):
            g[:, x0:x1] = tono * (0.8 + 0.3 * np.abs(np.sin(np.arange(x1 - x0) / 5.0)))[None, :, None]
    g *= (0.9 + 0.2 * ruido(h, w, 30))[..., None]
    return g


def marco(c, r, x0, y0, x1, y1, col, rug=0.7):
    c[y0:y1, x0:x1] = col
    r[y0:y1, x0:x1] = rug


def guillotina(w, h, tipo, col):
    c, r = cristal(w, h), np.full((h, w), 0.07)
    f = max(6, w // 16)
    marco(c, r, 0, 0, w, f, col); marco(c, r, 0, h - f * 2, w, h, col)
    marco(c, r, 0, 0, f, h, col); marco(c, r, w - f, 0, w, h, col)
    if tipo == 0:                                             # guillotina 1/1
        marco(c, r, 0, h // 2 - f // 2, w, h // 2 + f // 2, col)
        c[h // 2 + f // 2:h // 2 + f // 2 + 4, f:w - f] *= 0.35
    elif tipo == 1:                                           # dos hojas juntas
        marco(c, r, w // 2 - f, 0, w // 2 + f, h, col)
        marco(c, r, 0, h // 2 - f // 3, w, h // 2 + f // 3, col)
    elif tipo == 2:                                           # seis y seis
        marco(c, r, 0, h // 2 - f // 2, w, h // 2 + f // 2, col)
        for k in (1, 2):
            marco(c, r, k * w // 3 - 3, 0, k * w // 3 + 3, h, col)
        for k in (1, 3):
            marco(c, r, 0, k * h // 4 - 3, w, k * h // 4 + 3, col)
    else:                                                     # corredera de posguerra
        marco(c, r, w // 3, 0, w // 3 + f, h, col)
        marco(c, r, 0, int(h * 0.66), w, int(h * 0.66) + f, col)
    c[f:f + 6, f:w - f] *= 0.4
    return c, r


def arco(c, r, col):
    """Recorta en medio punto: fuera del arco queda piedra mate."""
    h, w = c.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w]
    ry = h * 0.36
    fuera = (yy < ry) & (((xx - w / 2) / (w / 2)) ** 2 + ((yy - ry) / ry) ** 2 > 1)
    borde = (yy < ry) & (((xx - w / 2) / (w / 2 - 12)) ** 2 + ((yy - ry) / (ry - 12)) ** 2 > 1) & ~fuera
    c[borde] = col; r[borde] = 0.7
    c[fuera] = (0.58, 0.55, 0.49); r[fuera] = 0.85


MARCOS = [(0.78, 0.76, 0.70), (0.10, 0.10, 0.10), (0.30, 0.14, 0.10), (0.18, 0.25, 0.20), (0.62, 0.60, 0.55), (0.42, 0.42, 0.43)]


def ventanas():
    C = np.zeros((2048, 2048, 3))
    R = np.full((2048, 2048), 0.7)

    def pon(fila, i, c, r, ancho=256):
        C[fila * 256:(fila + 1) * 256, i * ancho:(i + 1) * ancho] = c
        R[fila * 256:(fila + 1) * 256, i * ancho:(i + 1) * ancho] = r

    for i in range(8):
        pon(0, i, *guillotina(256, 256, 0, MARCOS[[0, 0, 1, 2, 0, 3, 4, 5][i]]))
        pon(1, i, *guillotina(256, 256, 1 if i < 4 else 3, MARCOS[[0, 1, 4, 3, 5, 5, 0, 1][i]]))
        c, r = guillotina(256, 256, 2 if i % 2 else 0, MARCOS[[0, 1, 2, 0, 3, 0, 1, 4][i]])
        arco(c, r, MARCOS[i % 3])
        pon(2, i, c, r)
    # fila 3: puertas (0-1) y escaparates (2-3), de 512
    for i in range(4):
        c, r = cristal(512, 256), np.full((256, 512), 0.08)
        col = [(0.10, 0.08, 0.05), (0.45, 0.33, 0.12), (0.12, 0.12, 0.12), (0.55, 0.55, 0.55)][i]
        for x in ([0, 120, 252, 384, 500] if i < 2 else [0, 250, 500]):
            marco(c, r, x, 0, x + 12, 256, col, 0.4)
        marco(c, r, 0, 0, 512, 16, col, 0.4); marco(c, r, 0, 232, 512, 256, col, 0.5); marco(c, r, 0, 56, 512, 66, col, 0.4)
        if i >= 2:
            for k in range(30):
                x, y = rng.integers(20, 470), rng.integers(150, 215)
                c[y:y + rng.integers(10, 30), x:x + rng.integers(8, 40)] = rng.random(3) * 0.35 + 0.08
        pon(3, i, c, r, 512)
    # fila 4: muro cortina oscuro de Gulf+Western (ventana de 1,5 m: una planta por fila, 8 módulos de 256)
    for i in range(8):
        c, r = cristal(256, 256) * 0.35, np.full((256, 256), 0.05)
        c += np.array((0.015, 0.017, 0.022))
        marco(c, r, 0, 0, 10, 256, (0.09, 0.09, 0.10), 0.35); marco(c, r, 0, 190, 256, 256, (0.055, 0.058, 0.065), 0.25)
        marco(c, r, 0, 186, 256, 192, (0.12, 0.12, 0.13), 0.35)
        pon(4, i, c, r)
    # fila 5: Solow / oscuro continuo
    for i in range(8):
        c, r = np.zeros((256, 256, 3)) + (0.018, 0.022, 0.028), np.full((256, 256), 0.04)
        c *= (0.8 + 0.4 * ruido(256, 256, 60))[..., None]
        marco(c, r, 0, 0, 4, 256, (0.05, 0.05, 0.055), 0.3); marco(c, r, 0, 180, 256, 184, (0.05, 0.05, 0.055), 0.3)
        pon(5, i, c, r)
    # fila 6: aluminio y vidrio claro (Citicorp, oficinas): antepecho metálico
    for i in range(8):
        c, r = cristal(256, 256) * 0.7, np.full((256, 256), 0.08)
        marco(c, r, 0, 130, 256, 256, (0.66, 0.68, 0.70), 0.3); marco(c, r, 0, 0, 6, 130, (0.5, 0.52, 0.55), 0.3)
        pon(6, i, c, r)
    # fila 7: Solow en fachada: casi negro azulado
    C[1792:] = C[1280:1536]; R[1792:] = R[1280:1536]
    guardar("ventanas.png", C)
    guardar("ventanas_r.png", np.dstack([R] * 3))


# ------------------------------------------------------------------ fondo
def lejos():
    """8 estilos; cada fila 256 px = 8 plantas, 2048 px = 3 repeticiones no: 32 huecos de 64 px (48 m)."""
    C = np.zeros((2048, 2048, 3))
    R = np.full((2048, 2048), 0.85)
    # (color muro, ancho hueco, alto hueco, tipo)  tipo 0 punteado, 1 bandas horizontales, 2 líneas verticales, 3 cortina
    est = [((0.55, 0.40, 0.30), 0.42, 0.55, 0), ((0.72, 0.64, 0.50), 0.45, 0.55, 0), ((0.66, 0.63, 0.57), 0.42, 0.6, 0),
           ((0.78, 0.76, 0.71), 0.7, 0.5, 1), ((0.80, 0.78, 0.74), 0.55, 0.9, 2), ((0.10, 0.11, 0.13), 0.9, 0.7, 3),
           ((0.45, 0.47, 0.50), 0.92, 0.55, 1), ((0.36, 0.22, 0.17), 0.42, 0.55, 0)]
    yy, xx = np.mgrid[0:256, 0:2048]
    for k, (col, fw, fh, tipo) in enumerate(est):
        px, py = xx % 64, yy % 32
        c = np.zeros((256, 2048, 3)) + col
        c *= (0.93 + 0.14 * ruido(256, 2048, 24))[..., None] * suciedad(256, 2048, 0.15)[..., None]
        if tipo == 1:
            v = (py > 32 * (1 - fh) * 0.6) & (py < 32 * (1 - fh) * 0.6 + 32 * fh)
            montante = px < 3
        elif tipo == 2:
            v = (np.abs(px % 32 - 16) < 16 * fw)
            montante = py < 3
        else:
            v = (np.abs(px - 32) < 32 * fw) & (np.abs(py - 16) < 16 * fh)
            montante = (np.abs(py - 16) < 1.2) & (tipo == 0)
        t = rng.random((8, 64))[yy // 32, (xx // 32) % 64]
        vid = np.array((0.09, 0.11, 0.135)) + (t[..., None] > 0.72) * np.array((0.30, 0.27, 0.19)) + (t[..., None] < 0.12) * 0.12
        if tipo == 3:
            vid = vid * 0.55
        c[v] = vid[v]
        c[v & montante] = np.array(col) * 0.7 + 0.1
        if tipo == 0:
            c[(py > 16 + 16 * fh) & (py < 16 + 16 * fh + 3) & (np.abs(px - 32) < 32 * fw + 3)] *= 1.25
            c[(py > 16 + 16 * fh + 3) & (py < 16 + 16 * fh + 6) & (np.abs(px - 32) < 32 * fw + 3)] *= 0.7
        C[k * 256:(k + 1) * 256] = c
        R[k * 256:(k + 1) * 256] = np.where(v & ~montante, 0.12, 0.85)
    guardar("lejos.png", C)
    guardar("lejos_r.png", np.dstack([R] * 3))


ROTULOS = ["THE PLAZA", "PARK LANE HOTEL", "ST. MORITZ", "HAMPSHIRE HOUSE", "ESSEX HOUSE", "NEW YORK ATHLETIC CLUB", "THE PIERRE",
           "THE SHERRY-NETHERLAND", "GULF+WESTERN", "NEW YORK COLISEUM", "MAYFLOWER HOTEL", "THE DAKOTA", "THE SAN REMO", "THE BERESFORD",
           "THE MAJESTIC", "THE CENTURY"]


def rotulos():
    im = Image.new("RGB", (2048, 2048), (0, 0, 0))
    d = ImageDraw.Draw(im)
    for i, t in enumerate(ROTULOS):
        oscuro = [(26, 46, 34), (34, 30, 56), (70, 22, 22), (26, 46, 34)][i % 4]
        fondo, tinta = (oscuro, (232, 222, 190))
        if t in ("GULF+WESTERN", "NEW YORK COLISEUM"):
            fondo, tinta = (205, 200, 188), (30, 30, 30)
        d.rectangle([0, i * 128, 2047, i * 128 + 127], fill=fondo)
        f = ImageFont.truetype("C:/Windows/Fonts/" + ("arialbd.ttf" if t in ("GULF+WESTERN", "ESSEX HOUSE") else "timesbd.ttf"), 92)
        while d.textlength(t, font=f) > 1960:
            f = f.font_variant(size=f.size - 4)
        d.text((1024, i * 128 + 64), t, font=f, fill=tinta, anchor="mm")
    # fila extra para el letrero de azotea de Essex House: letras rojas sobre transparente negro
    im.save(TEX / "rotulos.png")


def letrero():
    """Letrero rojo de azotea de Essex House (recortado) y copas de otoño para el fondo norte."""
    im = Image.new("RGBA", (1024, 1024), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    f = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", 520)
    for i, t in enumerate(("ESSEX", "HOUSE")):
        g = Image.new("RGBA", (int(f.getlength(t)) + 20, 640), (0, 0, 0, 0))
        ImageDraw.Draw(g).text((10, 320), t, font=f, fill=(168, 34, 26, 255), anchor="lm")
        g = g.crop(g.getbbox()).resize((1008, 470), Image.LANCZOS)
        im.alpha_composite(g, (8, i * 512 + 20))
        d.rectangle([0, i * 512 + 494, 1023, i * 512 + 508], fill=(60, 52, 48, 255))
    im.save(TEX / "letrero.png")
    # 4 copas de árbol
    W = 512
    hoja = np.zeros((W, W * 4, 4))
    yy, xx = np.mgrid[0:W, 0:W]
    for k, col in enumerate(((0.30, 0.33, 0.14), (0.55, 0.38, 0.11), (0.45, 0.22, 0.09), (0.40, 0.36, 0.13))):
        m = np.zeros((W, W), bool)
        luz = np.zeros((W, W))
        for _ in range(300):
            a, r = rng.uniform(0, 2 * np.pi), np.sqrt(rng.random())
            cx, cy = 256 + np.cos(a) * r * 200, 220 + np.sin(a) * r * 175
            rr = rng.uniform(18, 44)
            q = (xx - cx) ** 2 + (yy - cy) ** 2 < rr * rr
            m |= q
            luz[q] = 0.55 + 0.6 * (1 - cy / W) + rng.uniform(-0.2, 0.2)
        m &= ruido(W, W, 6) > 0.3
        c = np.array(col) * (luz[..., None] + 0.25 * (ruido(W, W, 5)[..., None] - 0.5))
        tronco = (np.abs(xx - 256) < 14) & (yy > 330)
        c[tronco & ~m] = (0.13, 0.10, 0.08)
        hoja[:, k * W:(k + 1) * W, :3] = c
        hoja[:, k * W:(k + 1) * W, 3] = (m | tronco)
    hoja[..., :3] = np.where(hoja[..., 3:] > 0, hoja[..., :3], (0.3, 0.24, 0.1))
    guardar("arboles.png", hoja)
    g = gris(mosaico(foto("asphalt_04"), 512, 1024, 1024), 0.45, 0.8)
    guardar("suelo.png", np.dstack([g, g * 0.97, g * 0.93]))


if __name__ == "__main__":
    muro(); piezas(); ventanas(); lejos(); rotulos(); letrero()
    print("texturas listas")
