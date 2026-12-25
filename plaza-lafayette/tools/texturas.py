"""Genera las texturas propias de la plaza (repetibles, sin usar fotos de nadie).

Uso: python -I texturas.py <carpeta_salida>
"""
import math
import random
import sys

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

SALIDA = sys.argv[1]
N = 1024
rng = np.random.default_rng(5)


def ruido(escala):
    r = ndimage.gaussian_filter(rng.standard_normal((N, N)), escala, mode="wrap")
    return r / r.std()


def guardar(nombre, color, variacion):
    a = np.array(color, float)[None, None, :] if np.ndim(color) == 1 else color
    a = a * (1 + variacion[..., None])
    Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).save(f"{SALIDA}/{nombre}.png")


def tonos(ids, base, amplitud):
    """Un tono distinto para cada pieza (ladrillo, losa)."""
    tabla = rng.standard_normal((4096, 3)) * 0.35 + rng.standard_normal((4096, 1))
    return np.array(base, float) + tabla[ids % 4096] * amplitud


yy, xx = np.mgrid[0:N, 0:N]
fino = ruido(1.0) * 0.06 + ruido(6) * 0.04

# acera de ladrillo en espiga: 2 m por lado, ladrillos de 20x10 cm
u = 20
cx, cy = (xx * u) // N, (yy * u) // N
fx, fy = (xx * u / N) % 1, (yy * u / N) % 1
d = (cx - cy) % 4
horizontal = d < 2
idx = np.where(horizontal, cx - d, cx) % u
idy = np.where(horizontal, cy, cy - (3 - d)) % u
j = 0.07
junta = np.where(horizontal,
                 (fy < j) | (fy > 1 - j) | ((d == 0) & (fx < j)) | ((d == 1) & (fx > 1 - j)),
                 (fx < j) | (fx > 1 - j) | ((d == 3) & (fy < j)) | ((d == 2) & (fy > 1 - j)))
color = tonos(idx * 37 + idy * 101 + horizontal * 7, (152, 82, 68), 13)
color[junta] = (128, 112, 100)
guardar("ladrillo_suelo", color, fino)

# ladrillo de fachada: 2 m por lado, hiladas de 7,5 cm
def fachada(nombre, base):
    filas, cols = 26, 9
    f = (yy * filas) // N
    x2 = (xx + (f % 2) * (N // cols // 2)) % N
    c = (x2 * cols) // N
    jun = ((yy * filas / N) % 1 < 0.12) | ((x2 * cols / N) % 1 < 0.035)
    col = tonos(f * 53 + c * 11, base, 9)
    col[jun] = (176, 164, 150)
    guardar(nombre, col, fino)


fachada("ladrillo_rojo", (138, 52, 45))
fachada("ladrillo_salmon", (176, 118, 90))
fachada("ladrillo_pardo", (128, 92, 72))

# sillares de caliza: 4 m por lado
def sillares(nombre, base, cols, filas, junta_color, veta):
    f = (yy * filas) // N
    x2 = (xx + (f % 2) * (N // cols // 2)) % N
    c = (x2 * cols) // N
    jun = ((yy * filas / N) % 1 < 0.014) | ((x2 * cols / N) % 1 < 0.008)
    col = tonos(f * 29 + c * 17, base, 4)
    col[jun] = junta_color
    guardar(nombre, col, fino * 0.5 + ruido(18) * veta)


sillares("caliza", (196, 188, 172), 3, 5, (150, 143, 130), 0.02)
sillares("marmol", (222, 219, 210), 3, 6, (178, 174, 166), 0.025)
sillares("granito_rojo", (74, 44, 40), 3, 3, (38, 25, 24), 0.05)
sillares("granito_gris", (158, 156, 152), 2, 4, (112, 110, 106), 0.035)
sillares("estuco", (205, 190, 160), 1, 1, (205, 190, 160), 0.035)
sillares("hormigon_fachada", (178, 174, 166), 3, 3, (130, 126, 120), 0.03)

# suelos
guardar("asfalto", (66, 66, 70), ruido(0.6) * 0.14 + ruido(25) * 0.05)
guardar("tierra", (122, 104, 82), ruido(0.8) * 0.16 + ruido(14) * 0.11)
g = np.array((100, 114, 62), float)[None, None, :] + ruido(40)[..., None] * np.array((10, 6, 3))
guardar("cesped", g, ruido(0.7) * 0.2 + ruido(5) * 0.08)
sillares("hormigon", (172, 166, 154), 2, 2, (128, 122, 112), 0.03)

# corteza: surcos verticales
largo = ndimage.gaussian_filter(rng.standard_normal((N, N)), (22, 3.5), mode="wrap")
largo /= largo.std()
surco = np.clip(1 - np.abs(largo) * 3.0, 0, 1)
corteza = np.array((118, 106, 92), float)[None, None, :] - surco[..., None] * np.array((64, 58, 50))
guardar("corteza", corteza, ruido(2) * 0.16 + ruido(30) * 0.12)


def hojas(nombre, verdes, largo_px, ancho, cuantas, semilla):
    """Ramillete de hojas con transparencia, para las copas en Unreal."""
    r = random.Random(semilla)
    S = 1024
    im = Image.new("RGBA", (S, S), verdes[1] + (0,))
    d = ImageDraw.Draw(im)
    puntas = []
    for i in range(11):
        a = i / 11 * math.tau + r.uniform(-.2, .2)
        l = r.uniform(0.25, 0.44) * S
        fin = (S / 2 + math.cos(a) * l, S / 2 + math.sin(a) * l)
        d.line([(S / 2, S / 2), fin], fill=(52, 42, 30, 255), width=7)
        puntas.append((a, l))
    for _ in range(cuantas):
        a, l = r.choice(puntas)
        t = r.uniform(0.15, 1.05)
        ox = S / 2 + math.cos(a) * l * t + r.gauss(0, 26)
        oy = S / 2 + math.sin(a) * l * t + r.gauss(0, 26)
        b = a + r.uniform(-1.4, 1.4)
        ll = largo_px * r.uniform(0.75, 1.25)
        forma = [(0, 0), (0.25, 0.8), (0.6, 0.85), (1, 0), (0.6, -0.85), (0.25, -0.8)]
        pts = [(ox + math.cos(b) * p * ll - math.sin(b) * q * ll * ancho,
                oy + math.sin(b) * p * ll + math.cos(b) * q * ll * ancho) for p, q in forma]
        base = r.choice(verdes)
        k = r.uniform(0.8, 1.2)
        d.polygon(pts, fill=tuple(min(255, int(c * k)) for c in base) + (255,))
        d.line([pts[0], pts[3]], fill=tuple(min(255, int(c * k * 1.35)) for c in base) + (255,), width=2)
    im.save(f"{SALIDA}/{nombre}.png")


# corteza de plátano de sombra: placas claras, verdosas y pardas que se desconchan
def placas(escala_x, escala_y):
    r = ndimage.gaussian_filter(rng.standard_normal((N, N)), (escala_y, escala_x), mode="wrap")
    return r / r.std()


platano = np.zeros((N, N, 3)) + (128, 118, 102)
for tono, escala, umbral in (((88, 74, 60), (16, 30), 0.55), ((168, 162, 142), (14, 26), 0.75), ((112, 116, 92), (10, 20), 0.8),
                             ((188, 182, 165), (6, 11), 1.3)):
    platano[placas(*escala) > umbral] = tono
guardar("corteza_platano", platano, ruido(1.2) * 0.1 + ruido(20) * 0.07)


hojas("hojas_platano", [(72, 104, 30), (98, 130, 40), (122, 150, 48), (146, 168, 62)], 70, 0.62, 430, 4)
hojas("hojas_copa", [(30, 56, 24), (44, 74, 30), (58, 92, 36), (76, 108, 46)], 74, 0.34, 520, 5)
hojas("hojas_roble", [(44, 66, 30), (60, 86, 38), (80, 106, 48), (104, 126, 66)], 54, 0.25, 760, 1)
hojas("hojas_magnolia", [(34, 70, 28), (48, 92, 36), (128, 96, 52)], 130, 0.3, 190, 2)
print("TEXTURAS OK")
