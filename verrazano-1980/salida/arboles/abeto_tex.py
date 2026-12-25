"""python abeto_tex.py : ramo de conífera de aguja corta -> tex/abeto.png y tex/abeto_n.png (dos ramos de 1024x2048, tallo hacia arriba).

El pie del ramo (abajo) va junto al tronco y más oscuro: es la sombra que se hacen unas ramas a otras.
"""
import math
import random
from pathlib import Path

import cv2
import numpy as np

AQUI = Path(__file__).parent
W, H = 1024, 2048
rng = random.Random(1980)


def punto(p):
    return int(round(p[0] * 16)), int(round(p[1] * 16))


def ramo(semilla):
    rng.seed(semilla)
    col = np.zeros((H, W, 3), np.uint8)
    alfa = np.zeros((H, W), np.uint8)
    alto = np.zeros((H, W), np.uint8)
    verdes = [(50, 64, 38), (58, 73, 42), (67, 83, 47), (45, 57, 37), (75, 92, 53)]          # RGB, tomados de fotos de picea a la sombra y al sol

    def trazo(a, b, c, g, z):
        for im, v in ((col, c), (alfa, 255), (alto, z)):
            cv2.line(im, punto(a), punto(b), v, g, cv2.LINE_AA, 4)

    def agujas(a, b, largo, z):
        """Ramilla de a hasta b vestida de agujas por los dos lados, más claras hacia la punta."""
        d = np.array(b) - np.array(a)
        L = float(np.hypot(*d))
        if L < 8:
            return
        ang = math.atan2(d[1], d[0])
        trazo(a, b, (26, 38, 24), max(3, int(largo * .55)), z)                                 # fondo: que de lejos no se deshaga en rayas
        n = int(L / 3.1)
        for i in range(n):
            t = i / n
            p = np.array(a) + d * t
            for lado in (-1, 1):
                g = ang + lado * math.radians(rng.uniform(34, 62))
                l = largo * rng.uniform(.75, 1.15) * (1 - .35 * t)
                c = np.array(rng.choice(verdes), float) * rng.uniform(.8, 1.12) * (.85 + .45 * t)
                trazo(p, p + l * np.array((math.cos(g), math.sin(g))), tuple(int(min(255, v)) for v in c), 3 if rng.random() < .6 else 2, min(255, z + rng.randint(5, 40)))
        g = ang + math.radians(rng.uniform(-8, 8))
        trazo(b, np.array(b) + largo * .8 * np.array((math.cos(g), math.sin(g))), (88, 122, 70), 3, min(255, z + 40))

    eje = [np.array((W / 2 + 26 * math.sin(t * 2.4 + semilla), H * (1 - t) - 4 + 60 * t)) for t in np.linspace(0, 1, 40)]
    for a, b in zip(eje, eje[1:]):
        trazo(a, b, (74, 58, 42), 13, 40)
    ramas = []
    for i, t in enumerate(np.linspace(.03, .965, 46)):
        lado = 1 if i % 2 else -1
        o = eje[int(t * 39)]
        ancho = W * .47 * min(1, .5 + t * 2.2) * (1 - t) ** .62 + 26
        g = -math.pi / 2 + lado * math.radians(rng.uniform(48, 64) - 16 * t)
        ramas.append((o, g, ancho * rng.uniform(.82, 1.06), lado, t))
    rng.shuffle(ramas)
    for o, g, l, lado, t in ramas:
        fin = o + l * np.array((math.cos(g), math.sin(g)))
        z = rng.randint(60, 150)
        for k in range(1, int(l / 62) + 1):                                                    # ramillas de segundo orden
            q = o + (fin - o) * (k / (l / 62 + 1))
            for s in (-1, 1):
                gg = g + s * math.radians(rng.uniform(36, 52))
                ll = min(150, l * .42) * (1 - .5 * k * 62 / l) * rng.uniform(.8, 1.15)
                agujas(q, q + ll * np.array((math.cos(gg), math.sin(gg))), 21, max(0, z - 25))
        agujas(o, fin, 24, z)
    for a, b in zip(eje[2::3], eje[5::3]):
        agujas(a, b, 24, 170)
    v = np.linspace(1.36, .66, H)[:, None, None]                                               # punta clara, pie en sombra
    borde = np.abs(np.linspace(-1, 1, W))[None, :, None]
    col = np.clip(col * v * (.78 + .3 * borde), 0, 255).astype(np.uint8)
    # el color sigue por fuera de la aguja: si no, al reducir la textura sale un halo negro
    m = alfa < 128
    _, et = cv2.distanceTransformWithLabels(m.astype(np.uint8), cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
    tabla = np.zeros((et.max() + 1, 3), np.uint8)
    tabla[et[~m]] = col[~m]
    col = tabla[et]
    alfa[:, :6] = alfa[:, -6:] = 0
    alfa[:6] = 0
    return col, alfa, alto


partes = [ramo(3), ramo(8)]
col = np.hstack([p[0] for p in partes])
alfa = np.hstack([p[1] for p in partes])
alto = cv2.GaussianBlur(np.hstack([p[2] for p in partes]).astype(np.float32), (0, 0), 1.6)
gy, gx = np.gradient(alto)
n = np.dstack([-gx * .045, gy * .045, np.ones_like(gx)])                                       # OpenGL: verde hacia arriba
n /= np.linalg.norm(n, axis=2, keepdims=True)
(AQUI / "tex").mkdir(exist_ok=True)
cv2.imwrite(str(AQUI / "tex/abeto.png"), np.dstack([col[..., ::-1], alfa]))
cv2.imwrite(str(AQUI / "tex/abeto_n.png"), ((n[..., ::-1] * .5 + .5) * 255).round().astype(np.uint8))
print("cubierto", round(float((alfa > 100).mean()), 3), "color medio", col[alfa > 128].mean(0).round())
