"""Texturas del suelo -> salida/suelo/tex. Fotos CC0 de D:/dev/verrazano-1980_dl/pbr (normales pasadas a OpenGL) y dibujo propio
(baldosa hexagonal de asfalto, pintura vial). python -X utf8 tools/suelo_tex.py"""
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage
from scipy.spatial import cKDTree

PBR = Path("D:/dev/verrazano-1980_dl/pbr")
TEX = Path("D:/dev/central-park-1981/salida/suelo/tex")
TEX.mkdir(parents=True, exist_ok=True)
rng = np.random.default_rng(1981)
N = 2048


def leer(i, mapa, n=N, modo="RGB"):
    f = next((PBR / i).glob(mapa + ".*"))
    return np.asarray(Image.open(f).convert(modo).resize((n, n), Image.LANCZOS), np.float32)


def guardar(nombre, a):
    Image.fromarray(np.clip(a + 0.5, 0, 255).astype(np.uint8)).save(TEX / f"{nombre}.png", compress_level=4)


def ruido(beta, n=N):
    fx, fy = np.fft.fftfreq(n)[None, :], np.fft.fftfreq(n)[:, None]
    f = np.hypot(fx, fy)
    f[0, 0] = 1
    a = np.fft.ifft2(np.fft.fft2(rng.standard_normal((n, n))) * f ** -beta).real
    return ((a - a.mean()) / a.std()).astype(np.float32)


def normal_de(h, fuerza):
    """Normal OpenGL (verde hacia arriba de la imagen) desde un relieve."""
    dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * fuerza
    dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * fuerza
    v = np.dstack([-dx, dy, np.ones_like(h)])
    v /= np.linalg.norm(v, axis=2)[..., None]
    return (v * 0.5 + 0.5) * 255


def ajusta(c, gan=(1, 1, 1), sat=1.0, contraste=1.0, media=None):
    """Ajuste en sRGB; `media` fija la luminancia media final."""
    lum = c @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    c = lum[..., None] + (c - lum[..., None]) * sat
    m = c.mean((0, 1))
    c = (m + (c - m) * contraste) * np.array(gan, np.float32)
    if media:
        c *= media / float((c @ np.array([0.2126, 0.7152, 0.0722], np.float32)).mean())
    return c


def foto(nombre, ident, n=N, rug=True, **k):
    guardar(nombre, ajusta(leer(ident, "color", n), **k))
    a = leer(ident, "normal", n)
    a[..., 1] = 255 - a[..., 1]
    guardar(nombre + "_n", a)
    if rug:
        guardar(nombre + "_r", leer(ident, "rugosidad", n, "L"))


# capas A/B de los materiales «suelo»
foto("cesped_a", "leafy_grass", gan=(0.93, 1.0, 0.78), sat=1.05, media=92)         # césped ralo de octubre
foto("cesped_b", "park_dirt", gan=(1.02, 0.98, 0.92), sat=0.75, media=98)
foto("pradera_a", "Grass004", gan=(0.95, 0.96, 0.82), sat=0.82, media=88)          # Sheep Meadow resembrada en 1980
foto("pradera_b", "leafy_grass", gan=(0.93, 1.0, 0.8), media=95)
foto("tierra_a", "park_dirt", sat=0.7, gan=(1.04, 0.98, 0.9), media=108)
foto("tierra_b", "dirt", sat=0.85, media=92)
foto("bosque_a", "forrest_ground_01", sat=0.6, gan=(1.0, 0.95, 0.82), media=84)
foto("bosque_b", "forest_leaves_02", sat=0.65, gan=(1.02, 0.96, 0.85), contraste=0.8, media=82)
foto("asfalto_a", "asphalt_04", sat=0.2, contraste=1.2, media=76)
foto("asfalto_b", "worn_asphalt", sat=0.15, media=70)
foto("senda_a", "asphalt_04", sat=0.25, media=112)
foto("senda_b", "asphalt_02", sat=0.2, media=100)
foto("roca_a", "Rock030", sat=0.6, contraste=1.2, media=92)                      # esquisto gris con mica
foto("roca_b", "Rock051", sat=0.6, gan=(0.98, 1.0, 0.95), media=90)               # con liquen
foto("hormigon_a", "concrete_floor_worn_001", sat=0.5, media=128)
foto("hormigon_b", "asphalt_04", sat=0.3, media=122)
foto("herradura_a", "dirt", sat=0.7, gan=(1.05, 0.97, 0.88), media=100)
foto("herradura_b", "gravel_floor_02", sat=0.4, gan=(1.0, 0.95, 0.86), media=104)
foto("arena_a", "gravel_floor_02", sat=0.6, gan=(1.06, 1.0, 0.86), media=140)
# materiales opacos con su dibujo (sin muestreo aleatorio)
foto("adoquin", "cobblestone_floor_08", sat=0.35, gan=(0.98, 0.98, 1.0), media=92)
foto("losa", "large_sandstone_blocks_01", sat=0.55, gan=(0.98, 0.94, 0.9), media=104)
foto("sillar", "Rock030", sat=0.55, media=150, rug=False)


# granito de bordillos y coronaciones: grano de tres minerales sobre relieve suave
def granito():
    base = np.full((1024, 1024), 156.0, np.float32)
    for frac, val in ((0.22, 82), (0.2, 178), (0.04, 46)):
        r = ndimage.gaussian_filter(rng.standard_normal((1024, 1024)), 0.9, mode="wrap")
        base = np.where(r > np.quantile(r, 1 - frac), val, base)
    sucio = ruido(1.7, 1024)
    c = (base + 9 * sucio)[..., None] * np.array([1.0, 0.985, 0.96], np.float32)
    c *= 1 - 0.28 * np.clip(ruido(2.2, 1024) - 0.8, 0, 1)[..., None]
    guardar("granito", c)
    guardar("granito_n", normal_de(ndimage.gaussian_filter(base, 1.0, mode="wrap") / 255 + 0.25 * ruido(2.0, 1024), 1.6))


# baldosa hexagonal de asfalto: 8 pulgadas (0,203 m) entre caras; 12 columnas x 14 filas = 2,437 x 2,462 m
def hexagonal():
    an, al = 12 * 0.2031, 14 * 0.2031 * np.sqrt(3) / 2
    paso_x, paso_y = an / 12, al / 14
    cen, ids = [], []
    for f in range(-1, 15):
        for c in range(-1, 13):
            cen.append(((c + 0.5 * (f % 2)) * paso_x, f * paso_y))
            ids.append((f % 14) * 12 + (c % 12))
    cen, ids = np.array(cen), np.array(ids)
    y, x = np.mgrid[0:N, 0:N].astype(np.float32)
    p = np.stack([(x + 0.5) / N * an, (y + 0.5) / N * al], -1)
    p[..., 0] += 0.0016 * ruido(2.2)
    p[..., 1] += 0.0016 * ruido(2.2)
    d, i = cKDTree(cen).query(p.reshape(-1, 2), 2)
    a, b = cen[i[:, 0]], cen[i[:, 1]]
    q = p.reshape(-1, 2)
    borde = (((q - b) ** 2).sum(1) - ((q - a) ** 2).sum(1)) / (2 * np.linalg.norm(a - b, axis=1))   # distancia a la junta
    borde = borde.reshape(N, N).astype(np.float32)
    k = ids[i[:, 0]].reshape(N, N)
    n_h = 168
    tono = 1 + 0.045 * rng.standard_normal(n_h) + np.where(rng.random(n_h) < 0.04, -0.1, 0) + np.where(rng.random(n_h) < 0.03, 0.09, 0)
    tinte = np.ones((n_h, 3)) + 0.01 * rng.standard_normal((n_h, 1)) * np.array([1, 0, -1])
    base = ajusta(leer("asphalt_04", "color"), sat=0.2, contraste=0.9, gan=(1.03, 1.0, 0.95), media=112)
    c = base * (tono[k][..., None] * tinte[k]).astype(np.float32)
    junta = np.clip((0.0042 + 0.0022 * ruido(1.6) - borde) / 0.0014, 0, 1)
    sucia = np.clip(1 - borde / 0.03, 0, 1) * 0.22
    c *= (1 - sucia)[..., None]
    c = c * (1 - junta[..., None]) + np.array([46, 41, 34], np.float32) * junta[..., None]
    c *= 1 + (0.07 * ruido(2.0) + 0.04 * ruido(1.0))[..., None]
    # chicles pisados, manchas y grietas que cruzan varias piezas
    h = np.clip(borde / 0.010, 0, 1)
    h = h * h * (3 - 2 * h)
    for _ in range(420):
        cx, cy, r = rng.integers(0, N), rng.integers(0, N), rng.uniform(5, 13)
        yy, xx = np.ogrid[-16:17, -16:17]
        m = np.clip(r - np.hypot(xx, yy), 0, 1)[..., None]
        iy, ix = (cy + yy[:, 0]) % N, (cx + xx[0]) % N
        col = np.array([[52, 50, 48], [150, 145, 138], [40, 37, 34]][rng.integers(3)], np.float32)
        c[np.ix_(iy, ix)] = c[np.ix_(iy, ix)] * (1 - 0.8 * m) + col * 0.8 * m
    raja = np.clip(1 - np.abs(ruido(2.4)) / 0.018, 0, 1) * (ruido(2.6) > 1.6)
    c *= (1 - 0.6 * raja)[..., None]
    hundida = (rng.standard_normal(n_h) * 0.18)[k].astype(np.float32)
    guardar("hex", c)
    h2 = h * 1.0 + hundida * h - raja * 0.4 + 0.05 * ruido(1.2)
    guardar("hex_n", normal_de(h2, 3.2))
    guardar("hex_r", np.clip(218 + 14 * ruido(1.8) + 20 * junta, 0, 255))


def pintura():
    c = 196 + 14 * ruido(1.4, 512) + 8 * ruido(0.5, 512)
    gasto = np.clip((ruido(1.5, 512) + 0.6 * ruido(0.4, 512) - 0.95) / 0.5, 0, 1)
    c = c * (1 - gasto) + 92 * gasto
    guardar("pintura", c[..., None] * np.array([1.0, 0.99, 0.94], np.float32))
    guardar("pintura_am", c[..., None] * np.array([0.98, 0.76, 0.22], np.float32))


granito()
hexagonal()
pintura()
print("texturas", len(list(TEX.glob("*.png"))))
