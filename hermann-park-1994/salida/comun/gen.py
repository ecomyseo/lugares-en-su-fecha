"""Materiales compartidos por todas las piezas (ranuras c_*): texturas a escala real y materiales.json.

    python -X utf8 salida/comun/gen.py [nombre ...]        sin nombres, todos

Cada ficha lleva, además de lo que lee el motor, `lado_m` (metros que mide la textura; las UV son metros / lado_m) y `media` (color lineal medio): `kit.color` divide
por ella para que el color pedido salga tal cual. Lo que se ve de cerca se dibuja a 2 mm por píxel; el color de cada edificio va en el color de vértice.
Fotos CC0 de Poly Haven y ambientCG (D:/dev/verrazano-1980_dl/pbr); lo demás, dibujado aquí.
"""
import json
import math
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import cv2
import numpy as np

AQUI = Path(__file__).parent
TEX = AQUI / "tex"
PBR = Path("D:/dev/verrazano-1980_dl/pbr")


def lin(c):
    c = np.asarray(c, np.float32)
    return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)


def srgb(c):
    c = np.clip(np.asarray(c, np.float32), 0, 1)
    return np.where(c <= .0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - .055)


def hexa(h):
    return lin([int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)])


def ruido(n, semilla, desde, hasta, forma=(1.0, 1.0)):
    """Ruido que casa por los cuatro lados: ondas entre `desde` y `hasta` ciclos por lado, media 0 y desviación 1. forma: (1, .1) da vetas horizontales; (.1, 1), verticales."""
    r = np.random.default_rng(semilla)
    f = np.fft.rfft2(r.standard_normal((n, n)).astype(np.float32))
    ky = np.fft.fftfreq(n, 1 / n)[:, None] * forma[1]
    kx = np.fft.rfftfreq(n, 1 / n)[None] * forma[0]
    k = np.hypot(kx, ky)
    f *= np.where((k >= desde) & (k <= hasta), 1 / np.maximum(k, 1), 0)
    a = np.fft.irfft2(f, s=(n, n)).astype(np.float32)
    return (a - a.mean()) / (a.std() + 1e-9)


def normal(alto, mm_px):
    """Altura en milímetros -> normal OpenGL (verde hacia arriba)."""
    dx = (np.roll(alto, -1, 1) - np.roll(alto, 1, 1)) / (2 * mm_px)
    dy = (np.roll(alto, -1, 0) - np.roll(alto, 1, 0)) / (2 * mm_px)
    n = np.stack([-dx, dy, np.ones_like(dx)], -1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    return n


def guardar(nombre, color, alto=None, rug=None, lado_m=2.0, nor=None, extra=None):
    """color lineal (N,N,3), altura en mm o normal hecha, rugosidad 0..1"""
    n = color.shape[0]
    cv2.imwrite(str(TEX / f"{nombre}.png"), (srgb(color)[..., ::-1] * 255 + .5).astype(np.uint8))
    f = {"tipo": "opaco", "color": f"tex/{nombre}.png", "color_vertice": True, "lado_m": round(lado_m, 4), "media": [round(float(v), 4) for v in color.reshape(-1, 3).mean(0)], "variacion": .35}
    if nor is None and alto is not None:
        nor = normal(alto, lado_m * 1000 / n)
    if nor is not None:
        cv2.imwrite(str(TEX / f"{nombre}_n.png"), ((nor[..., ::-1] * .5 + .5) * 255 + .5).astype(np.uint8))
        f["normal"] = f"tex/{nombre}_n.png"
    if isinstance(rug, np.ndarray):
        cv2.imwrite(str(TEX / f"{nombre}_r.png"), (np.clip(rug, 0, 1) * 255 + .5).astype(np.uint8))
        f["rugosidad"] = f"tex/{nombre}_r.png"
    elif rug is not None:
        f["rugosidad"] = rug
    f.update(extra or {})
    return nombre, f


def foto(i, n=None):
    """Una textura CC0: color lineal, normal en OpenGL, rugosidad."""
    d = PBR / i
    c = cv2.imread(str(d / "color.jpg"))[..., ::-1]
    m = cv2.imread(str(d / "normal.jpg"))[..., ::-1]
    r = cv2.imread(str(d / "rugosidad.jpg"), 0)
    if n and c.shape[0] != n:
        c, m, r = (cv2.resize(a, (n, n), interpolation=cv2.INTER_AREA) for a in (c, m, r))
    m = m.astype(np.float32) / 127.5 - 1
    m[..., 1] *= -1                                                   # venían en DirectX
    m /= np.linalg.norm(m, axis=-1, keepdims=True) + 1e-9
    return lin(c.astype(np.float32) / 255), m, r.astype(np.float32) / 255


def neutra(c, media, croma=.25, contraste=1.0):
    """Deja la foto casi gris y con la media pedida, para teñirla luego por vértice."""
    l = c @ np.array([.2126, .7152, .0722], np.float32)
    g = l / l.mean()
    g = np.maximum(1 + (g - 1) * contraste, .02)
    t = c / np.maximum(c.mean((0, 1)), 1e-4) / np.maximum(l / l.mean(), 1e-3)[..., None]
    return np.clip(media * g[..., None] * (1 + croma * (np.clip(t, .6, 1.6) - 1)), 0, 1)


# ------------------------------------------------------------------ ladrillo a escala: hilada de 68 mm, soga de 204

def ladrillo(nombre, semilla, aparejo, paleta, junta, tono=.10, quemado=0.0, relieve=1.0, junta_mm=10, n=2048, variacion=.3, canto=1.0):
    """paleta: [(hex, peso)]. aparejo: soga | flamenco | comun (una hilada a tizón cada seis)."""
    hil = 60
    L = hil * .068
    y, x = np.mgrid[0:n, 0:n].astype(np.float32) * (L / n) + L / n / 2
    borde = ruido(n, semilla + 1, 30, 220) * .0011                       # cantos vivos pero no de regla
    y2, x2 = y + ruido(n, semilla + 2, 30, 220) * .0009, x + borde
    fila = np.floor(y2 / .068).astype(np.int32) % hil
    v = np.mod(y2, .068)
    if aparejo == "flamenco":
        per = L / 13
        s = per * 2 / 3
        u0 = np.mod(x2 - np.where(fila % 2 == 0, 0, per / 2), L)
        k = np.floor(u0 / per).astype(np.int32)
        u = u0 - k * per
        tizon = u >= s
        ancho = np.where(tizon, per / 3, s)
        u = np.where(tizon, u - s, u)
        ide = k * 2 + tizon
    else:
        a = L / 20
        corto = (fila % 6 == 3) if aparejo == "comun" else np.zeros_like(fila, bool)
        an = np.where(corto, a / 2, a)
        u0 = np.mod(x2 - np.where(corto, a / 4, np.where(fila % 2 == 0, 0, a / 2)), L)
        ide = np.floor(u0 / an).astype(np.int32)
        u = u0 - ide * an
        ancho = an
    j = junta_mm / 1000
    d = np.minimum(np.minimum(u - j / 2, ancho - j / 2 - u), np.minimum(v - j / 2, .068 - j / 2 - v)) * 1000      # mm hasta el canto; negativo en la junta
    r = np.random.default_rng(semilla)
    tabla = r.random((hil, 64, 6)).astype(np.float32)
    h = tabla[fila, ide % 64]
    pesos = np.cumsum([p for _, p in paleta]) / sum(p for _, p in paleta)
    cual = np.searchsorted(pesos, h[..., 0]).clip(0, len(paleta) - 1)
    c = np.stack([hexa(q) for q, _ in paleta])[cual]
    c = c * (1 + tono * 2 * (h[..., 1:2] - .5))
    fino, medio, grueso = ruido(n, semilla + 3, 120, 700), ruido(n, semilla + 4, 14, 90), ruido(n, semilla + 5, 1, 7)
    arrastre = ruido(n, semilla + 6, 20, 260, (1.0, .16))
    c = c * np.clip(1 + .05 * fino + .06 * medio + .05 * arrastre, .5, 1.6)[..., None]
    if quemado:                                                          # cara tostada por el horno en un extremo o en el centro
        z = np.clip((u / ancho - h[..., 2]) * (2.2 * h[..., 3] + .6) * np.where(h[..., 4] > .5, 1, -1) + .35 * medio * .5, 0, 1)
        c = c * (1 - quemado * z * (h[..., 5] > .35))[..., None]
    picado = np.clip((ruido(n, semilla + 7, 60, 330) - 2.1) * 1.3, 0, 1)
    c = c * (1 - .42 * picado)[..., None]
    dentro = np.clip(d / 1.4 + .5, 0, 1)
    arena = ruido(n, semilla + 8, 160, 900)
    jc = hexa(junta) * np.clip(1 + .10 * arena + .10 * grueso + .07 * medio, .4, 1.7)[..., None]
    c = jc * (1 - dentro)[..., None] + c * dentro[..., None]
    alto = np.clip((d + 1.0) / (3.0 * canto), 0, 1) ** .7 * 4.2 * relieve + dentro * (.16 * fino + .30 * medio * relieve + .22 * arrastre - 1.6 * picado) + (1 - dentro) * (.25 * arena)
    alto += (h[..., 1] - .5) * .9 * dentro
    rug = .86 + .05 * fino - .05 * dentro * h[..., 2]
    return guardar(nombre, np.clip(c, 0, 1), alto, rug.astype(np.float32), L, extra={"variacion": variacion})


def m_ladrillos():
    return [
        ladrillo("c_ladrillo_rojo", 11, "comun", [("#8c4a38", 5), ("#99543f", 4), ("#7e4133", 3), ("#a35f48", 2), ("#6b382e", 1)], "#a59a8b", quemado=.12),
        ladrillo("c_ladrillo_klinker", 23, "flamenco", [("#6d3a30", 5), ("#5a2f2b", 4), ("#7f4637", 3), ("#43292a", 3), ("#8d5140", 2), ("#33262a", 1)], "#8b8173", tono=.16, quemado=.45, relieve=1.35, canto=1.3),
        ladrillo("c_ladrillo_pardo", 37, "flamenco", [("#7a5a47", 5), ("#6d4f40", 4), ("#866450", 3), ("#5d4438", 2), ("#94705a", 1)], "#958b7c", quemado=.20),
        ladrillo("c_ladrillo_crema", 41, "soga", [("#b9a184", 5), ("#ad9477", 4), ("#c4ae92", 3), ("#a2896e", 2), ("#cbb89f", 1)], "#a39c90", quemado=.10),
        ladrillo("c_ladrillo_pintado", 53, "comun", [("#c6c2ba", 1)], "#bfbbb3", tono=.03, relieve=.8, variacion=.45),
    ]


# ------------------------------------------------------------------ piedras, estucos y hormigones

def m_piedra():
    n = 2048
    g = ruido(n, 101, 200, 900) * .035 + ruido(n, 102, 20, 120) * .035 + ruido(n, 103, 2, 14) * .045
    poro = np.clip((ruido(n, 104, 90, 420) - 1.9) * 1.1, 0, 1)
    c = np.repeat((.62 * (1 + g) * (1 - .22 * poro))[..., None], 3, 2) * (1 + .005 * ruido(n, 105, 2, 10)[..., None] * np.array([1, 0, -1.4], np.float32))
    alto = ruido(n, 101, 200, 900) * .10 + ruido(n, 102, 20, 120) * .12 - poro * .9
    return [guardar("c_piedra", np.clip(c, 0, 1), alto, np.clip(.78 + .05 * ruido(n, 106, 30, 300), 0, 1), 3.0)]


def m_arenisca():
    """Arenisca de grano fino con su lecho en horizontal y la cara algo comida: la de la mansión Flood."""
    n = 2048
    lecho = ruido(n, 111, 12, 170, (1.0, .10))
    grano = ruido(n, 112, 260, 1000)
    com = ruido(n, 113, 8, 60)
    c = .40 * (1 + .055 * lecho + .055 * grano + .05 * ruido(n, 114, 2, 12))
    des = np.clip((com + .45 * lecho - 2.0) * 1.2, 0, 1)
    c = c * (1 + .14 * des)
    rgb = np.repeat(c[..., None], 3, 2) * (1 + (.035 * lecho[..., None]) * np.array([1.0, .1, -.9], np.float32))
    alto = lecho * .22 + grano * .10 - des * 1.4 + ruido(n, 115, 40, 200) * .10
    return [guardar("c_arenisca", np.clip(rgb, 0, 1), alto, np.clip(.88 + .03 * grano, 0, 1), 3.0)]


def m_sillar():
    """Sillería lisa de 90 x 45 cm con junta fina, a matajunta."""
    n = 2048
    L = 3.6
    y, x = np.mgrid[0:n, 0:n].astype(np.float32) * (L / n)
    fila = np.floor(y / .45).astype(int) % 8
    u0 = np.mod(x - np.where(fila % 2 == 0, 0, .45), L)
    k = np.floor(u0 / .9).astype(int)
    d = np.minimum(np.minimum(np.mod(u0, .9), .9 - np.mod(u0, .9)), np.minimum(np.mod(y, .45), .45 - np.mod(y, .45))) * 1000
    t = np.random.default_rng(5).random((8, 4)).astype(np.float32)[fila, k % 4]
    j = np.clip((d - 2.6) / 1.6, 0, 1)
    c = .60 * (1 + .09 * (t - .5) + .03 * ruido(n, 121, 200, 900) + .035 * ruido(n, 122, 10, 90) + .03 * ruido(n, 123, 1, 8)) * (.52 + .48 * j)
    alto = j * 3.0 + ruido(n, 121, 200, 900) * .10 + ruido(n, 122, 10, 90) * .14
    return [guardar("c_sillar", np.repeat(np.clip(c, 0, 1)[..., None], 3, 2), alto, .8 + .04 * ruido(n, 124, 60, 400), L)]


def de_foto(nombre, i, media, lado_m, croma=.2, contraste=1.0, n=1024, rug=None, extra=None):
    c, m, r = foto(i, n)
    f = guardar(nombre, neutra(c, media, croma, contraste), None, r if rug is None else np.clip(r * rug / max(r.mean(), .01), 0, 1), lado_m, nor=m, extra=extra)
    return f


def m_fotos():
    return [
        de_foto("c_estuco", "white_stucco", .74, 1.6, .1, 1.2),
        de_foto("c_estuco_viejo", "PaintedPlaster017", .66, 2.4, .2, 1.3),
        de_foto("c_hormigon", "Concrete034", .52, 2.4, .1, 1.2, n=2048),
        de_foto("c_hormigon_tablas", "concrete_layers_02", .50, 3.0, .15, 1.0, n=2048),
        de_foto("c_granito", "Granite005A", .46, .9, .25, 1.0, extra={"rugosidad": .75}),
        de_foto("c_granito_claro", "Granite002A", .60, 1.1, .2, .8, extra={"rugosidad": .75}),
        de_foto("c_marmol", "Marble012", .70, 2.6, .15, .55, rug=.35),
        de_foto("c_travertino", "Travertine009", .62, 2.2, .35, .9, rug=.5),
        de_foto("c_cubierta", "gravel_floor_02", .30, 1.6, .15, .9),
        de_foto("c_cubierta_clara", "bitumen", .44, 3.0, .15, .8),
        de_foto("c_madera_tabla", "WoodSiding008", .34, 2.0, .2, 1.0),
    ]


def m_prefabricado():
    """Panel prefabricado blanco con árido de cuarzo a la vista (Hartford)."""
    n = 1024
    a = ruido(n, 131, 120, 360)
    b = ruido(n, 132, 200, 512)
    c = .74 * (1 + .055 * np.tanh(a) + .035 * b + .03 * ruido(n, 133, 2, 16)) * (1 - .30 * np.clip(b - 1.7, 0, 1))
    alto = .55 * np.tanh(a) + .30 * b
    return [guardar("c_prefabricado", np.repeat(np.clip(c, 0, 1)[..., None], 3, 2), alto, .82 + .05 * b, .9)]


def m_terracota():
    """Terracota arquitectónica esmaltada, moteada como el granito."""
    n = 1024
    m = ruido(n, 141, 90, 300)
    c = .64 * (1 + .03 * ruido(n, 142, 3, 20)) * (1 - .22 * np.clip(m - 1.0, 0, 1) + .10 * np.clip(-m - 1.2, 0, 1))
    alto = .05 * ruido(n, 143, 6, 60) + .03 * m
    return [guardar("c_terracota", np.repeat(np.clip(c, 0, 1)[..., None], 3, 2), alto, np.clip(.42 + .10 * ruido(n, 144, 6, 80), .2, 1), 1.0)]


# ------------------------------------------------------------------ pinturas, maderas y metales

def m_pintura():
    n = 1024
    br = ruido(n, 151, 30, 420, (.06, 1.0))
    gota = ruido(n, 152, 3, 22)
    suc = np.clip(ruido(n, 153, 2, 30, (.22, 1.0)) - .6, 0, 2)
    c = .66 * (1 + .012 * br + .02 * gota) * (1 - .10 * suc)
    a = guardar("c_pintura", np.repeat(np.clip(c, 0, 1)[..., None], 3, 2), .07 * br + .12 * ruido(n, 154, 40, 240), np.clip(.50 + .10 * gota * .5 + .07 * suc, .25, 1), 1.2, extra={"variacion": .2})
    # pintura vieja: cuarteada, con la madera o el óxido asomando
    p = ruido(n, 155, 12, 160) + .6 * ruido(n, 156, 60, 420)
    falta = np.clip((p - 2.0) * 3, 0, 1)
    c2 = .60 * (1 + .02 * br + .05 * gota) * (1 - .16 * suc)
    c2 = np.repeat(c2[..., None], 3, 2) * (1 - falta[..., None]) + np.array([.24, .165, .115], np.float32) * (1 + .1 * br[..., None]) * falta[..., None]
    b = guardar("c_pintura_vieja", np.clip(c2, 0, 1), .10 * br - falta * .5 + .12 * ruido(n, 154, 40, 240), np.clip(.62 + .22 * falta + .06 * gota, .25, 1), 1.2)
    return [a, b]


def m_madera():
    n = 1024
    veta = ruido(n, 161, 8, 220, (.045, 1.0))
    poro = ruido(n, 162, 160, 512, (.10, 1.0))
    onda = np.sin(ruido(n, 163, 1, 6, (.25, 1.0)) * 5 + veta * .8)
    c = .34 * (1 + .10 * veta + .09 * onda + .05 * poro)[..., None] * (1 + .05 * veta[..., None] * np.array([.6, 0, -.8], np.float32)) * np.array([1.22, .96, .70], np.float32)
    return [guardar("c_madera", np.clip(c, 0, 1), .05 * veta + .05 * poro, np.clip(.36 + .05 * veta, .2, 1), 1.2, extra={"variacion": .15})]


def m_metales():
    n = 1024
    g, f, m = ruido(n, 171, 4, 40), ruido(n, 172, 120, 512), ruido(n, 173, 30, 200)
    out = []
    ox = np.clip((m + .7 * g - 1.9) * 1.6, 0, 1)
    c = .055 * (1 + .12 * g + .08 * f)
    c = np.repeat(c[..., None], 3, 2) * (1 - ox[..., None]) + np.array([.15, .062, .028], np.float32) * (1 + .25 * f[..., None]) * ox[..., None]
    out.append(guardar("c_hierro", np.clip(c, 0, 1), .10 * f + .20 * m * .5 + ox * .3, np.clip(.55 + .3 * ox + .05 * f, 0, 1), .8, extra={"variacion": .1}))
    v = np.clip(.5 + .33 * g + .22 * m, 0, 1)                             # bronce viejo: pardo con velo verdoso en los fondos
    c = np.array([.105, .075, .043], np.float32) * (1 - v[..., None]) + np.array([.115, .150, .115], np.float32) * v[..., None]
    out.append(guardar("c_bronce", np.clip(c * (1 + .10 * f[..., None]), 0, 1), .08 * f + .10 * m, np.clip(.46 + .22 * v, 0, 1), .8, extra={"metal": .35, "variacion": .15}))
    chor = ruido(n, 174, 6, 120, (.08, 1.0))
    c = np.array([.235, .400, .330], np.float32) * (1 + .10 * g + .10 * chor + .06 * f)[..., None]
    os_ = np.clip(chor - 1.1, 0, 1)[..., None]
    c = c * (1 - .6 * os_) + np.array([.09, .075, .055], np.float32) * .6 * os_
    out.append(guardar("c_cobre", np.clip(c, 0, 1), .10 * f, np.clip(.72 + .06 * g, 0, 1), 1.4, extra={"variacion": .35}))
    ray = ruido(n, 175, 60, 512, (.03, 1.0))
    c = np.repeat((.50 * (1 + .05 * ray + .05 * g))[..., None], 3, 2)
    out.append(guardar("c_acero", np.clip(c, 0, 1), .03 * ray, np.clip(.36 + .07 * ray + .06 * g, .1, 1), .8, extra={"metal": .85, "variacion": .1}))
    c = np.array([.83, .57, .20], np.float32) * (1 + .05 * g + .04 * f)[..., None]
    out.append(guardar("c_dorado", np.clip(c, 0, 1), .10 * m, np.clip(.34 + .10 * np.clip(g, 0, 2), .1, 1), .8, extra={"metal": .9, "variacion": .1}))
    return out


# ------------------------------------------------------------------ tejas, azulejo, lona

def m_tejas():
    n = 1024
    out = []
    # teja curva mexicana: cobijas de 20 cm, solape de 32
    L = 2.4
    y, x = np.mgrid[0:n, 0:n].astype(np.float32) * (L / n)
    fu, fv = np.mod(x, .2) / .2, np.mod(y, .32) / .32
    k, f = np.floor(x / .2).astype(int) % 12, np.floor(y / .32 + 1e-4).astype(int) % 8
    t = np.random.default_rng(9).random((8, 12, 2)).astype(np.float32)[np.minimum(f, 7), k]
    cur = np.sin(np.clip(fu, 0, 1) * math.pi)
    alto = cur * 70 + (1 - fv) * -14 + fv * 0
    tono = .62 + .38 * cur ** .6
    sombra = np.clip(fv / .09, 0, 1) * .45 + .55
    c = np.stack([hexa("#a5583d"), hexa("#8f4a36"), hexa("#b8724f"), hexa("#7b4334")])[(t[..., 0] * 3.99).astype(int)] * (1 + .25 * (t[..., 1:] - .5)) * (tono * sombra)[..., None]
    c *= (1 + .07 * ruido(n, 181, 30, 300))[..., None]
    out.append(guardar("c_teja", np.clip(c, 0, 1), alto * .5, np.clip(.85 + .04 * ruido(n, 182, 20, 200), 0, 1), L))
    # teja china vidriada: canales y cobijas de 14 cm (verde o amarilla, según el tinte)
    L = 1.68
    y, x = np.mgrid[0:n, 0:n].astype(np.float32) * (L / n)
    fu, fv = np.mod(x, .14) / .14, np.mod(y, .21) / .21
    cob = np.clip(1 - np.abs(fu - .5) / .26, 0, 1)
    alto = np.sqrt(np.clip(1 - (1 - cob) ** 2, 0, 1)) * 38 - (1 - fv) * 6
    c = .42 * (.55 + .45 * np.clip(cob * 1.6, 0, 1)) * (.6 + .4 * np.clip(fv / .1, 0, 1)) * (1 + .10 * ruido(n, 183, 4, 40) + .05 * ruido(n, 184, 60, 400))
    out.append(guardar("c_teja_vidriada", np.repeat(np.clip(c, 0, 1)[..., None], 3, 2), alto * .5, np.clip(.24 + .10 * ruido(n, 185, 6, 60), .08, 1), L))
    # pizarra o tablilla de asfalto
    L = 1.8
    y, x = np.mgrid[0:n, 0:n].astype(np.float32) * (L / n)
    f = np.floor(y / .15 + 1e-4).astype(int) % 12
    u0 = np.mod(x - np.where(f % 2 == 0, 0, .15), L)
    k = np.floor(u0 / .3).astype(int) % 6
    t = np.random.default_rng(4).random((12, 6)).astype(np.float32)[f, k]
    fv = np.mod(y, .15) / .15
    j = np.clip(np.minimum(np.mod(u0, .3), .3 - np.mod(u0, .3)) / .004, 0, 1)
    c = .20 * (1 + .30 * (t - .5) + .06 * ruido(n, 186, 60, 500) + .06 * ruido(n, 187, 3, 30)) * (.45 + .55 * j) * (.55 + .45 * np.clip(fv / .08, 0, 1))
    out.append(guardar("c_pizarra", np.repeat(np.clip(c, 0, 1)[..., None], 3, 2), fv * 6 + j * 2, .80 + .05 * ruido(n, 188, 30, 200), L))
    return out


def m_azulejo():
    n = 1024
    L = 1.2
    y, x = np.mgrid[0:n, 0:n].astype(np.float32) * (L / n)
    d = np.minimum(np.minimum(np.mod(x, .1), .1 - np.mod(x, .1)), np.minimum(np.mod(y, .1), .1 - np.mod(y, .1))) * 1000
    t = np.random.default_rng(3).random((12, 12)).astype(np.float32)[(y / .1).astype(int) % 12, (x / .1).astype(int) % 12]
    j = np.clip((d - 1.2) / 1.0, 0, 1)
    c = .66 * (1 + .08 * (t - .5)) * (.45 + .55 * j) * (1 + .02 * ruido(n, 191, 4, 60))
    return [guardar("c_azulejo", np.repeat(np.clip(c, 0, 1)[..., None], 3, 2), np.clip(d / 4, 0, 1) * 1.2 + .05 * ruido(n, 192, 4, 40), np.clip(.75 - .55 * j, 0, 1), L)]


def m_lona():
    n = 1024
    y, x = np.mgrid[0:n, 0:n].astype(np.float32)
    tr = np.sin(x * math.pi / 2) * np.sin(y * math.pi / 2)
    c = .60 * (1 + .05 * tr + .05 * ruido(n, 195, 2, 14) + .05 * np.clip(ruido(n, 196, 4, 80, (.15, 1.0)), -1, 2))
    return [guardar("c_lona", np.repeat(np.clip(c, 0, 1)[..., None], 3, 2), .10 * tr + .5 * ruido(n, 197, 2, 9), .9, .5)]


GRUPOS = [m_ladrillos, m_piedra, m_arenisca, m_sillar, m_fotos, m_prefabricado, m_terracota, m_pintura, m_madera, m_metales, m_tejas, m_azulejo, m_lona]

# Vidrio de ventana: lo pinta el motor (tipo «cristalera»). UV de 0 a 1 en cada hoja. Color de vértice: rojo, azar del cuarto; verde, qué hay detrás; azul, lo bajada que está la cortina.
FIJOS = {
    "c_ventana": {"tipo": "cristalera", "color": [.02, .024, .026], "rugosidad": .06, "color_vertice": True, "lado_m": 1, "media": [1, 1, 1]},
    "c_escaparate": {"tipo": "cristalera", "color": [.03, .032, .034], "rugosidad": .04, "color_vertice": True, "lado_m": 1, "media": [1, 1, 1], "tienda": True},
    "c_negro": {"tipo": "opaco", "color": [.006, .006, .006], "rugosidad": .95, "lado_m": 1, "media": [1, 1, 1]},
}


def tarea(k):
    return GRUPOS[k]()


def main():
    TEX.mkdir(exist_ok=True)
    f = AQUI / "materiales.json"
    m = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
    pide = sys.argv[1:]
    cuales = [k for k, g in enumerate(GRUPOS) if not pide or g.__name__[2:] in pide]
    with ProcessPoolExecutor(3) as ex:
        for r in ex.map(tarea, cuales):
            m.update(dict(r))
            print(" ".join(k for k, _ in r), flush=True)
    m.update(FIJOS)
    f.write_text(json.dumps(m, ensure_ascii=False, indent=1), encoding="utf-8")
    (AQUI / "instancias.json").write_text('{"mallas": {}, "instancias": {}}', encoding="utf-8")
    print(len(m), "materiales;", round(sum(p.stat().st_size for p in TEX.glob("*.png")) / 1e6), "MB en PNG")


if __name__ == "__main__":
    main()
