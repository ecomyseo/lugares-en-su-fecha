"""Texturas del suelo (césped, tierra con hojarasca, paseo), repetibles y sin usar fotos de nadie.

Uso: python -I texturas_suelo.py <carpeta_salida>
El césped cubre 8 m por baldosa, la tierra 6 m y el paseo 4 m: así no se ve la repetición.
"""
import math
import random
import sys

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage
from scipy.spatial import cKDTree

SALIDA = sys.argv[1]
N = 2048
rng = np.random.default_rng(11)
azar = random.Random(11)


def ruido(escala):
    r = ndimage.gaussian_filter(rng.standard_normal((N, N)), escala, mode="wrap")
    return (r / r.std()).astype(np.float32)


def fondo(base, grande, fino):
    a = np.array(base, np.float32)[None, None, :] * (1 + fino[..., None])
    return Image.fromarray(np.clip(a + grande, 0, 255).astype(np.uint8))


def trazos(im, cuantos, dibuja, densidad=None):
    """Dibuja piezas sueltas repitiendo las que tocan el borde, para que la baldosa case."""
    d = ImageDraw.Draw(im)
    for _ in range(cuantos):
        x, y = azar.uniform(0, N), azar.uniform(0, N)
        if densidad is not None and azar.random() >= densidad[int(y), int(x)]:
            continue
        pieza = dibuja(x, y)
        for dx in (-N, 0, N):
            for dy in (-N, 0, N):
                if (dx == 0 or x < 40 or x > N - 40) and (dy == 0 or y < 40 or y > N - 40):
                    pieza(d, dx, dy)


def hoja(colores, largo, ancho):
    def dibuja(x, y):
        a = azar.uniform(0, math.tau)
        ll = azar.uniform(*largo)
        c = azar.choice(colores)
        k = azar.uniform(0.8, 1.15)
        color = tuple(min(255, int(v * k)) for v in c)
        pts = [(x + math.cos(a) * p * ll - math.sin(a) * q * ll * ancho, y + math.sin(a) * p * ll + math.cos(a) * q * ll * ancho)
               for p, q in ((0, 0), (0.3, 1), (0.7, 0.9), (1, 0), (0.7, -0.9), (0.3, -1))]
        return lambda d, dx, dy: d.polygon([(u + dx, v + dy) for u, v in pts], fill=color)
    return dibuja


def brizna(colores, largo):
    def dibuja(x, y):
        a = azar.uniform(0, math.tau)
        ll = azar.uniform(*largo)
        c = azar.choice(colores)
        fin = (x + math.cos(a) * ll, y + math.sin(a) * ll)
        return lambda d, dx, dy: d.line([(x + dx, y + dy), (fin[0] + dx, fin[1] + dy)], fill=c, width=2)
    return dibuja


# césped: zonas más verdes y más secas, con briznas encima
parches = np.clip(ruido(90) * 0.7 + ruido(30) * 0.4, -1.5, 1.5)
base = np.array((72, 92, 34), np.float32)[None, None, :] + parches[..., None] * np.array((15, 9, 4), np.float32)
cesped = Image.fromarray(np.clip(base * (1 + (ruido(1.2) * 0.14)[..., None]), 0, 255).astype(np.uint8))
trazos(cesped, 70000, brizna([(48, 70, 24), (80, 104, 36), (104, 122, 46), (132, 130, 66), (62, 86, 30)], (6, 16)))
calvas = ndimage.gaussian_filter(np.clip((ruido(26) - 1.6) * 1.6, 0, 1), 4, mode="wrap")
a = np.array(cesped, np.float32)
a = a * (1 - calvas[..., None] * 0.4) + np.array((112, 100, 62), np.float32) * calvas[..., None] * 0.4
Image.fromarray(a.astype(np.uint8)).save(f"{SALIDA}/cesped.png")

# tierra apelmazada con hojas secas y palitos
tierra_grande, tierra_media = ruido(70), ruido(16)
tierra = fondo((78, 64, 50), (tierra_grande * 5 + tierra_media * 5)[..., None], ruido(1.0) * 0.14 + ruido(4) * 0.09)
trazos(tierra, 5200, hoja([(132, 100, 62), (96, 70, 46), (156, 128, 82), (118, 108, 64), (78, 62, 46)], (9, 24), 0.28))
trazos(tierra, 900, brizna([(72, 58, 44), (150, 132, 100)], (14, 40)))
trazos(tierra, 2600, brizna([(92, 108, 52), (118, 128, 66)], (5, 11)))
# Las hojas grandes y los tallos claros siguen visibles al alejar la cámara.
estado_azar = azar.getstate()
densidad_hojas = np.clip(0.28 + tierra_media * 0.22 + tierra_grande * 0.17, 0.03, 0.88)
trazos(tierra, 5400, hoja([(174, 151, 110), (149, 123, 86), (130, 113, 81), (101, 100, 66)], (14, 33), 0.23), densidad_hojas)
trazos(tierra, 2250, brizna([(127, 114, 85), (161, 142, 106), (94, 83, 66)], (17, 36)), densidad_hojas)
azar.setstate(estado_azar)
tierra.save(f"{SALIDA}/tierra.png")

# paseo de hormigón claro, con grano y manchas suaves
paseo = fondo((163, 152, 132),(ruido(120) * 6 + ruido(25) * 4 + ruido(5) * 3)[..., None], ruido(0.8) * 0.07)
trazos(paseo, 9000, hoja([(140, 132, 118), (204, 198, 186), (120, 112, 100)], (2, 6), 0.6))
paseo.save(f"{SALIDA}/paseo.png")


# muro de mampostería: piedras irregulares con junta de mortero (baldosa de 2 m)
def mamposteria():
    puntos = np.array([(azar.uniform(0, N), azar.uniform(0, N)) for _ in range(170)])
    repetidos = np.concatenate([puntos + (dx, dy) for dx in (-N, 0, N) for dy in (-N, 0, N)])
    yy, xx = np.mgrid[0:N, 0:N]
    deforma = ruido(18) * 14, ruido(18) * 14
    dist, idx = cKDTree(repetidos).query(np.column_stack(((xx + deforma[0]).ravel(), (yy + deforma[1]).ravel())), k=2)
    junta = ((dist[:, 1] - dist[:, 0]) < 14).reshape(N, N)
    tonos = rng.uniform(0.7, 1.25, 170)
    calido = rng.uniform(-10, 12, 170)
    cual = (idx[:, 0] % 170).reshape(N, N)
    color = np.array((126, 122, 114), np.float32) * tonos[cual][..., None] + calido[cual][..., None] * np.array((1, 0.4, -0.4))
    color *= (1 + ruido(2) * 0.12)[..., None]
    color[junta] = (168, 160, 146)
    Image.fromarray(np.clip(color, 0, 255).astype(np.uint8)).save(f"{SALIDA}/piedra.png")


mamposteria()

# losas claras de 40 cm del anillo de los círculos (baldosa de 3,2 m)
yy, xx = np.mgrid[0:N, 0:N]
lado = N // 8
fila = yy // lado
x2 = (xx + (fila % 2) * lado // 2) % N
ident = fila * 8 + x2 // lado
tono = rng.uniform(0.9, 1.07, 64)[ident]
losas = np.array((186, 178, 166), np.float32) * tono[..., None] * (1 + (ruido(0.8) * 0.07 + ruido(9) * 0.03)[..., None])
losas[(yy % lado < 5) | (x2 % lado < 5)] = (128, 120, 108)
Image.fromarray(np.clip(losas, 0, 255).astype(np.uint8)).save(f"{SALIDA}/losas.png")

# calzada envejecida y clara (St. Charles)
fondo((112, 108, 102), (ruido(100) * 7 + ruido(20) * 4)[..., None], ruido(0.7) * 0.13).save(f"{SALIDA}/asfalto_claro.png")
print("TEXTURAS DE SUELO OK")
