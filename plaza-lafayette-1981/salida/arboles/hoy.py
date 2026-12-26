"""Árboles que se copian de como están hoy, medidos en las capturas del usuario (referencia/ del proyecto viejo): pie, tronco, ramas y copa.

Los trazos son píxeles de cada captura; fotocalco los lleva al plano vertical que mira a la cámara y pasa por el pie.
"""
import json
from pathlib import Path

import numpy as np

import fotocalco as fc


def traza(foto, pie, puntos, atras=0.0):
    """[(u, v, radio en m)] -> [[x, y, z, r]]; `atras` es la profundidad del último punto (se reparte desde el primero)."""
    n = max(1, len(puntos) - 1)
    return [[*fc.plano(foto, u, v, pie, atras * i / n), r] for i, (u, v, r) in enumerate(puntos)]


def nube(foto, pie, poligono, hondo, n, semilla, bajo, corre=lambda u: 0.0):
    """Puntos de copa dentro del contorno visto en la captura, con fondo elíptico de ±hondo metros."""
    rng = np.random.default_rng(semilla)
    p = np.array(poligono, float)
    out = []
    u0, u1 = p[:, 0].min(), p[:, 0].max()
    while len(out) < n:
        u, v = rng.uniform(u0, u1), rng.uniform(p[:, 1].min(), p[:, 1].max())
        dentro = False
        for a, b in zip(p, np.roll(p, -1, 0)):
            if (a[1] > v) != (b[1] > v) and u < a[0] + (v - a[1]) / (b[1] - a[1]) * (b[0] - a[0]):
                dentro = not dentro
        if not dentro:
            continue
        k = max(.15, 1 - ((u - (u0 + u1) / 2) / ((u1 - u0) / 2)) ** 2) ** .5
        q = fc.plano(foto, u, v, pie, corre(u) + rng.uniform(-1, 1) * hondo * k)
        if q[2] >= bajo:
            out.append(q)
    return np.array(out)


def fuera(P):
    """Quita los puntos de copa que caen dentro de un edificio (bajo su cubierta)."""
    E = json.loads((Path(__file__).resolve().parents[2] / "datos/edificios.json").read_text(encoding="utf-8"))
    dentro = np.zeros(len(P), bool)
    for b in E:
        p = np.array(b["p"], float)
        if np.abs(p - P[:, :2].mean(0)).max(1).min() > 80:
            continue
        en = np.zeros(len(P), bool)
        for a, c in zip(p, np.roll(p, -1, 0)):
            cruza = (a[1] > P[:, 1]) != (c[1] > P[:, 1])
            with np.errstate(divide="ignore", invalid="ignore"):
                en ^= cruza & (P[:, 0] < a[0] + (P[:, 1] - a[1]) / (c[1] - a[1]) * (c[0] - a[0]))
        dentro |= en & (P[:, 2] < b["z_suelo"] + b["alto"] + .3)
    return P[~dentro]


def hebert():
    pie = (-44.9, -63.5)
    t = lambda pts, atras=0.0: traza("hebert", pie, pts, atras)            # noqa: E731
    calco = {"foto": "hebert", "n": "J", "especie": "roble",
             "tronco": t([(1022, 872, .28), (1024, 800, .245), (1034, 735, .235), (1050, 680, .23), (1068, 630, .25)]),
             "ramas": [t([(1068, 630, .17), (1135, 562, .15), (1215, 505, .13), (1310, 462, .11), (1420, 428, .09), (1540, 396, .07), (1690, 368, .05), (1800, 330, .025)], -5.5),
                       t([(1060, 628, .18), (1036, 530, .16), (995, 455, .13), (935, 425, .11), (865, 395, .09), (780, 405, .065), (700, 450, .045), (640, 480, .02)], -2.5),
                       t([(1070, 628, .17), (1095, 525, .15), (1150, 430, .125), (1200, 335, .10), (1215, 230, .075), (1265, 125, .05), (1300, 55, .025)], -1.0),
                       t([(1150, 430, .09), (1060, 335, .07), (955, 265, .05), (850, 195, .035), (770, 150, .02)], -1.5),
                       t([(1215, 505, .09), (1290, 385, .075), (1405, 285, .055), (1510, 200, .04), (1660, 135, .03), (1810, 95, .018)], -6.0),
                       t([(780, 405, .04), (770, 440, .025), (720, 465, .015)], -1.0)]}
    copa = nube("hebert", pie, [(610, 440), (690, 300), (660, 180), (760, 60), (920, 10), (1180, 0), (1500, 0), (1780, 30), (2030, 60), (2000, 200), (1900, 330), (1750, 480),
                                (1620, 430), (1450, 370), (1300, 420), (1190, 470), (1050, 430), (900, 480), (760, 560), (640, 520)], 4.5, 2200, 105, 4.2,
                lambda u: -4.0 * min(1.0, max(0.0, (u - 1100) / 900)))   # la copa de la derecha viene hacia la calle
    copa = fuera(copa)
    return dict(tronco=list(pie), calco=calco, P=copa, bajo=4.2, rala=.4)


def magnolia():
    pie = (-58.2, -34.9)
    t = lambda pts, atras=0.0: traza("so_norte", pie, pts, atras)          # noqa: E731
    calco = {"foto": "so_norte", "n": "K", "especie": "magnolia",
             "tronco": t([(1352, 940, .27), (1350, 870, .20), (1346, 790, .19), (1350, 700, .175), (1352, 660, .17), (1345, 560, .13), (1340, 440, .10), (1330, 300, .05)]),
             "ramas": [t([(1350, 680, .10), (1280, 610, .08), (1190, 580, .06), (1090, 570, .04), (1000, 585, .02)], 1.5),
                       t([(1348, 640, .10), (1420, 580, .08), (1490, 540, .05), (1530, 500, .02)], -1.5),
                       t([(1345, 560, .08), (1260, 470, .065), (1160, 420, .045), (1060, 380, .02)], -2.0),
                       t([(1342, 500, .08), (1420, 420, .06), (1470, 340, .04), (1510, 300, .02)], 2.0),
                       t([(1340, 430, .065), (1270, 340, .05), (1200, 270, .03), (1150, 250, .015)], 1.0)]}
    copa = nube("so_norte", pie, [(975, 560), (1010, 470), (960, 420), (1060, 350), (1110, 290), (1190, 290), (1230, 215), (1310, 235), (1380, 200), (1440, 260), (1520, 280), (1500, 360),
                                  (1560, 430), (1500, 500), (1540, 580), (1470, 620), (1480, 690), (1390, 700), (1350, 620), (1270, 650), (1190, 600), (1080, 640), (1040, 580)], 4.0, 2600, 104, 2.2)
    return dict(tronco=list(pie), calco=calco, P=copa, bajo=2.3, rala=.55)


def roble_maestri_oeste():
    pie = (-17.8, -45.1)
    t = lambda pts, atras=0.0: traza("robles", pie, pts, atras)            # noqa: E731
    return dict(tronco=list(pie), calco={"foto": "robles", "n": "O", "especie": "roble",
                "tronco": t([(395, 1045, .55), (392, 940, .45), (405, 800, .43), (428, 680, .44), (445, 605, .48)]),
                "ramas": [t([(440, 615, .27), (330, 560, .24), (200, 535, .19), (80, 500, .13), (-60, 470, .07)], -3.0),
                          t([(442, 605, .32), (385, 480, .27), (280, 370, .21), (160, 270, .15), (50, 180, .08)], 3.0),
                          t([(452, 600, .30), (540, 520, .26), (690, 480, .20), (830, 485, .15), (910, 440, .11), (1040, 380, .06)], -2.5),
                          t([(455, 590, .30), (480, 430, .25), (525, 270, .18), (505, 100, .11), (530, -60, .05)], 1.0),
                          t([(458, 595, .24), (560, 420, .19), (700, 270, .13), (860, 160, .07)], 3.5)]})


def roble_maestri_este():
    pie = (.3, -42.1)
    t = lambda pts, atras=0.0: traza("robles", pie, pts, atras)            # noqa: E731
    return dict(tronco=list(pie), calco={"foto": "robles", "n": "E", "especie": "roble",
                "tronco": t([(1572, 995, .55), (1566, 890, .44), (1546, 780, .42), (1532, 705, .46)]),
                "ramas": [t([(1530, 705, .30), (1480, 565, .26), (1385, 430, .20), (1340, 300, .14), (1200, 200, .07)], 2.0),
                          t([(1536, 700, .30), (1620, 565, .26), (1780, 440, .20), (1950, 385, .14), (2120, 370, .07)], -2.5),
                          t([(1525, 690, .30), (1522, 510, .24), (1562, 310, .17), (1650, 130, .11), (1700, 0, .05)], -1.0),
                          t([(1540, 610, .22), (1700, 360, .17), (1900, 210, .10), (2050, 150, .05)], 3.0),
                          t([(1530, 700, .24), (1420, 620, .19), (1290, 590, .13), (1150, 520, .06)], -3.0)]})
