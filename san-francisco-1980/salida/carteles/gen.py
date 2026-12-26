"""python -X utf8 salida/carteles/gen.py : todos los rótulos de California Street.

Cada rótulo se dibuja desde cero (ninguna foto se usa como textura) y se monta con su cajón, sus soportes y sus tubos.
"""
import json
import math
import random
from functools import lru_cache

import numpy as np
from PIL import Image

from lib import *

AT = Atlas()
MALLAS = {}
PUESTOS = {}
DELEGADOS = {
    "RO-075": "ORIENTAL CURIOS (1966, dudoso): en las fotos de 1979 ahí está el museo de cera",
    "RO-076": "faldón CATHAY HOUSE de 1983: en 1979 no está y tapaba el museo de cera",
    "RO-077": "COCKTAILS (1966, dudoso): las fotos de 1979 de esa esquina no lo enseñan",
    "RO-085": "banderola vertical CATHAY HOUSE (ya no estaba en 1980): ocupaba el sitio de la del museo de cera",
    "RO-018": "TOW AWAY ZONE: mobiliario v5 pone su señal en s 234, que es la que encaja con la de la HAER de 1981 (z5-005)",
    "RO-019": "2 HOUR PARKING: a 3 m de la señal de mobiliario y sin foto que la enseñe (z5-005)",
    "RO-036": "cajas de periódicos de Powell: son de mobiliario (z5-005)",
    "RO-080": "cajas de periódicos de Grant: son de mobiliario, ahí hay un semáforo (z5-005)",
    "RO-002": "frente de columnas del Masonic: arquitectura, la hace la pieza masonic",
    "RO-017": "fachada del anexo de KSFO: arquitectura, la hace la pieza fairmont",
    "RO-022": "pabellón de la azotea del anexo: arquitectura, la hace la pieza fairmont",
    "RO-025": "muro gris de la esquina de Powell: arquitectura, la hace la pieza fairmont",
    "RO-056": "muro blanco del 875: arquitectura, la hace la pieza powell_stockton",
    "RO-068": "boca de garaje de 600 Stockton: arquitectura, la hace la pieza powell_stockton",
    "RO-030": "máquinas y buzón de la esquina de Powell: ya los pone mobiliario (periodico_*, buzon)",
    "RO-033": "placa CALIFORNIA junto al University Club: ya la pone mobiliario",
    "RO-044": "semáforo de peatones DON'T WALK: ya lo pone mobiliario (semáforos)",
    "RO-046": "NO LEFT TURN de la garita: ya la pone mobiliario (senal_no_izq_poste)",
    "RO-047": "emblema de la garita: va pintado en la garita de mobiliario",
    "RO-048": "CABLE CAR SIGNAL ONLY: va en la garita de mobiliario",
    "RO-051": "PARK HERE: ya lo pone mobiliario (senal_park_here)",
    "RO-089": "placa GRANT: ya la pone mobiliario (placa_grant)",
    "RO-090": "placa CALIFORNIA de Grant: ya la pone mobiliario",
    "RO-095": "semáforo de peatones de Grant: ya lo pone mobiliario (semáforos)",
    "SA-052": "TOP of the MARK: dudoso y sin foto anterior a 1982 que diga en qué lado iba; la de 1974 de la fachada de Mason no lo enseña. No se pone",
    "RO-102": "medallón del pedestal de Sun Yat-sen: va en la estatua, la hace la pieza plaza",
}

# ---------------------------------------------------------------- sitio
try:
    from cota import cota as _z
    _z(*geo.de_calle(300, 10))
except Exception:
    _z = geo.terreno()

U = np.array([*geo.eje_california()[1], 0.0])   # este de la calle
NV = np.array([*geo.eje_california()[2], 0.0])  # norte de la calle
DIR = {"E": U, "O": -U, "N": NV, "S": -NV}


def suelo(s, t):
    return float(_z(*geo.de_calle(s, t)))


def P(s, t, z):
    x, y = geo.de_calle(s, t)
    return np.array([float(x), float(y), z])


_ED = []
for _p, _g in geo.capa("edificios"):
    for _poli in geo.anillos(_g):
        _s, _t = geo.a_calle(_poli[0][:, 0], _poli[0][:, 1])
        if _s.max() > -60 and _s.min() < 740 and np.abs(_t).min() < 100:
            _ED.append(np.column_stack([_s, _t]))


def fach_t(s, lado, defecto, margen=4.0):
    """t de la fachada de la huella oficial más próxima a «defecto» en ese s."""
    best = defecto
    d = margen
    for p in _ED:
        for a, b in zip(p, np.roll(p, -1, 0)):
            if (a[0] - s) * (b[0] - s) <= 0 and abs(a[0] - b[0]) > 1e-6:
                t = a[1] + (b[1] - a[1]) * (s - a[0]) / (b[0] - a[0])
                if t * lado > 0 and abs(t - defecto) < d:
                    best, d = float(t), abs(t - defecto)
    return best


def fach_s(t, defecto, margen=8.0):
    best, d = defecto, margen
    for p in _ED:
        for a, b in zip(p, np.roll(p, -1, 0)):
            if (a[1] - t) * (b[1] - t) <= 0 and abs(a[1] - b[1]) > 1e-6:
                s = a[0] + (b[0] - a[0]) * (t - a[1]) / (b[1] - a[1])
                if abs(s - defecto) < d:
                    best, d = float(s), abs(s - defecto)
    return best


_TJ = np.load(geo.BASE / "tejados.npz")["z23"]


def techo(s, t, defecto):
    i, j = int((108 - t) * 10), int((s + 85) * 10)
    if 0 <= i < _TJ.shape[0] and 0 <= j < _TJ.shape[1]:
        return float(np.median(_TJ[max(0, i - 8):i + 8, max(0, j - 8):j + 8]))
    return defecto


def malla(zona, antes=False):
    return MALLAS.setdefault("carteles_" + zona + ("_antes" if antes else ""), Malla())


def puesto(i, zona, antes=False):
    if i in DELEGADOS:
        return Malla()
    PUESTOS[i] = "carteles_" + zona + ("_antes" if antes else "")
    return malla(zona, antes)


def panel(clave, w, h, fondo, dibujo, ppm=300, sem=None, fuerza=1.0, oxido=True, recorte=False, chorretones=True):
    lz = Lienzo(w, h, ppm, fondo)
    dibujo(lz, w, h)
    envejecer(lz, sem if sem is not None else sum(map(ord, clave)), fuerza, oxido, chorretones)
    return AT.poner(clave, lz, recorte)


def rotulo(m, marco, w, h, cara, dorso=None, grosor=0.12, canto="#35322e", det=2):
    placa(m, marco, rectang(-w / 2, -h / 2, w / 2, h / 2), grosor, cara, dorso or cara, canto=canto, det=det)


def liso(m, marco, contorno, grosor, color, det=2, z=0.0):
    placa(m, marco, contorno, grosor, canto=color, det=det, z=z, liso=color)


def calco(m, marco, w, h, clave, z=0.015, det=2):
    """Letras pintadas sobre muro: un plano recortado."""
    pts = [marco.p(-w / 2, -h / 2, z), marco.p(w / 2, -h / 2, z), marco.p(w / 2, h / 2, z), marco.p(-w / 2, h / 2, z)]
    m.quad(("tex", clave), pts, [(0, 1), (1, 1), (1, 0), (0, 0)], det=det)


def barra(m, a, b, r=.025, color="#3b3733", det=1, lados=4):
    tubo(m, [a, b], r, color, lados=lados, det=det)


def poste(m, s, t, z0, z1, r=.045, color="#6d6f6c", det=2):
    tubo(m, [P(s, t, z0), P(s, t, z1)], r, color, lados=6, det=det)


def senal(i, zona, s, t, h, w, alto, mira, dibujo, fondo="#e8e6dd", antes=False, con_poste=True, clave=None, ppm=360, forma=None):
    """Señal de calle en su poste; h = altura del centro sobre la acera."""
    m = puesto(i, zona, antes)
    z = suelo(s, t)
    n = DIR[mira]
    mk = Marco(P(s, t, z + h), n)
    k = panel(clave or i, w, alto, fondo, dibujo, ppm=ppm, fuerza=.55, chorretones=False)
    gris = panel("dorso_senal", .6, .6, "#9a9c98", lambda l, a, b: None, ppm=100, fuerza=.7)
    cont = forma or rectang(-w / 2, -alto / 2, w / 2, alto / 2)
    placa(m, mk, cont, .02, k, gris, canto="#8b8d88", det=2, z=.06 if con_poste else 0)
    if con_poste:
        tubo(m, [P(s, t, z - .02), mk.p(0, alto / 2 - .03)], .032, "#7a7d78", det=2)
    return m, mk


def cajon_letras(lineas, fnt, color, altos, borde=None, g=0.0):
    """Dibujo sencillo: líneas centradas [(texto, y relativa 0..1)], alto de mayúscula relativo."""
    def f(lz, w, h):
        for (tx, y), a in zip(lineas, altos):
            anc = None
            fn = fuente(fnt, 200)
            prop = fn.getlength(tx) / (fn.getbbox("H")[3] - fn.getbbox("H")[1])
            if prop * a * h > w * .9:
                anc = w * .9
            lz.texto(w / 2, y * h, tx, fnt, a * h, color, ancho=anc, borde=borde, g=g)
    return f


def cinta(m, marco, pts, ancho, z0, z1, color, det=2, mat="carteles_pintura"):
    """Trazo de letra corpórea: contorno a inglete de una línea, con canto."""
    p = np.asarray(pts, float)
    cerr = np.linalg.norm(p[0] - p[-1]) < 1e-6
    if cerr:
        p = p[:-1]
    n = len(p)
    izq, der = [], []
    for i in range(n):
        a = p[(i - 1) % n] if (cerr or i) else p[i]
        b = p[(i + 1) % n] if (cerr or i < n - 1) else p[i]
        d1 = vec(p[i] - a) if np.linalg.norm(p[i] - a) > 1e-9 else vec(b - p[i])
        d2 = vec(b - p[i]) if np.linalg.norm(b - p[i]) > 1e-9 else d1
        n1, n2 = np.array([-d1[1], d1[0]]), np.array([-d2[1], d2[0]])
        mit = vec(n1 + n2)
        L = ancho / 2 / max(.45, float(np.dot(mit, n1)))
        q = p[i].copy()
        if not cerr and i == 0:
            q = q - d2 * ancho * .25
        if not cerr and i == n - 1:
            q = q + d1 * ancho * .25
        izq.append(q + mit * L)
        der.append(q - mit * L)
    col = lineal(color)
    for i in range(n if cerr else n - 1):
        j = (i + 1) % n
        a, b, c, d = der[i], der[j], izq[j], izq[i]
        m.quad(mat, [marco.p(*a, z1), marco.p(*b, z1), marco.p(*c, z1), marco.p(*d, z1)], color=col, det=det)
        m.quad(mat, [marco.p(*d, z1), marco.p(*c, z1), marco.p(*c, z0), marco.p(*d, z0)], color=col, det=det)
        m.quad(mat, [marco.p(*a, z0), marco.p(*b, z0), marco.p(*b, z1), marco.p(*a, z1)], color=col, det=det)
    if not cerr:
        for i, inv in ((0, False), (n - 1, True)):
            q = [marco.p(*der[i], z0), marco.p(*der[i], z1), marco.p(*izq[i], z1), marco.p(*izq[i], z0)]
            m.quad(mat, q[::-1] if inv else q, color=col, det=det)


def neon(m, marco, pts, z, color="#d9d7cb", r=.012, det=0, soportes=True):
    q = [marco.p(x, y, z) for x, y in pts]
    tubo(m, q, r, color, mat="carteles_vidrio", lados=5, det=det)
    if soportes:
        for x, y in pts[::max(1, len(pts) // 4)]:
            barra(m, marco.p(x, y, z - .05), marco.p(x, y, z - r), .006, det=0)


def disco(m, marco, r, cara, dorso, canto, grosor=.14, det=2):
    placa(m, marco, circulo(0, 0, r, 40), grosor, cara, dorso, canto=canto, det=det)


# ================================================================ FAIRMONT: KSFO
def ksfo():
    m = puesto("RO-028", "fairmont")
    s, t = 266.2, 14.45
    tw = fach_t(265.0, 1, 15.5)
    z = suelo(s, 11.5)
    W, Hc, hueco, F_ = 1.30, .74, .17, .36
    # Tamaño medido contra las ventanas del anexo en la foto del usuario: se monta a 1/1,4 y se amplía desde el muro.
    esc = 1.4
    base = 79.0
    ancla = P(s, tw, base)
    ini = len(m.t)
    mk = Marco(P(s, t, 0), -U)
    blanco = panel("ksfo_caja", W, Hc, "#ecebe4", lambda l, w, h: None, ppm=240, fuerza=.55)
    azul = panel("ksfo_dial", W, .42, "#1e2472", lambda l, w, h: (
        l.rect(.02, .02, w - .02, h - .02, borde="#2b318a", g=.012),
        l.texto(w / 2, h / 2, "dial 560", "cond", .25, "#f2f1ea", ancho=1.12, borde="#f2f1ea", g=.004)), ppm=420, fuerza=.6)

    def arco(cx, cy, rx, ry, a0, a1, n=8):
        return [(cx + rx * math.cos(math.radians(a)), cy + ry * math.sin(math.radians(a))) for a in np.linspace(a0, a1, n)]
    S = arco(.012, .115, .148, .100, 25, 180, 8) + arco(-.040, .070, .096, .058, 180, 270, 5)[1:] + \
        arco(.040, -.066, .112, .078, 90, 0, 5) + arco(-.006, -.100, .158, .115, 0, -155, 9)[1:]
    letras = {
        "K": [[(-.15, -.235), (-.15, .235)], [(-.14, -.03), (.17, .235)], [(-.06, .045), (.17, -.235)]],
        "S": [S],
        "F": [[(-.13, -.235), (-.13, .235)], [(-.13, .225), (.17, .225)], [(-.13, .015), (.10, .015)]],
        "O": [arco(0, 0, .185, .215, 90, 450, 21)],
    }
    zc = base + F_ + hueco + 3.5 * Hc + 3 * hueco
    for i, ch in enumerate("KSFO"):
        c = zc - i * (Hc + hueco)
        caja_mk = Marco(P(s, t, c), -U)
        rotulo(m, caja_mk, W, Hc, blanco, grosor=F_, canto="#d8d6ce")
        for cara_mk in (caja_mk, Marco(P(s, t, c), U)):
            for k, tr in enumerate(letras[ch]):
                d = F_ / 2
                cinta(m, cara_mk, tr, .115, d, d + .075 + k * .002, "#17130e", det=1 if k else 2)
                neon(m, cara_mk, tr, d + .088 + k * .002, "#caa23c", r=.017, det=1, soportes=False)
    dm = Marco(P(s, t, base + .21), -U)
    rotulo(m, dm, W, .42, azul, grosor=F_ * .8, canto="#171b54")
    # mástil tubular blanco detrás de las cajas y brazos al muro del anexo
    x_m = -.34
    cima = zc + Hc / 2 + .25
    tubo(m, [mk.p(x_m, base - .45), mk.p(x_m, cima)], .075, "#d9d8d2", lados=8, det=2)
    muro = -(tw - t)
    for k in range(5):
        c = base + .42 + hueco / 2 + k * (Hc + hueco) if k < 4 else cima - .08
        barra(m, mk.p(x_m, c), mk.p(muro, c), .035, "#4a4844")
    barra(m, mk.p(x_m, cima - .08), mk.p(muro, cima + .9), .014, "#2e2c29")
    barra(m, mk.p(x_m, base - .4), mk.p(muro, base - .4), .03, "#4a4844")
    for c in (base, cima, cima + .9):
        caja(m, mk.p(muro + .02, c), mk.r * .025, mk.u * .14, mk.n * .12, "#4a4844", det=0)

    m.t[ini:] = [(mat, ancla + (q - ancla) * esc, n, uv, c, det) for mat, q, n, uv, c, det in m.t[ini:]]

    # RO-020 tablero de la campaña (hacia 1960)
    m = puesto("RO-020", "fairmont", True)
    k = panel("ksfo_tablero", 1.3, .9, "#edebe2", lambda l, w, h: (
        l.rect(.02, .02, w - .02, h - .02, borde="#222222", g=.02),
        cajon_letras([("FOLLOW THE", .22), ("RED • LINE", .51), ("AND KSFO", .80)], "cond", "#141414", [.17, .2, .17])(l, w, h)), ppm=300)
    t = tw - (tw - t) * esc
    bm = Marco(P(s, t, base - .7), -U)
    rotulo(m, bm, 1.3, .9, k, grosor=.14)
    for x in (-.5, .5):
        barra(m, bm.p(x, .45), bm.p(x, .72), .018)


# ================================================================ FAIRMONT: escudo F
def escudo_f():
    m = puesto("RO-026", "fairmont")
    s = 274.5
    tw = fach_t(s, 1, 14.2)
    z = suelo(s, 11.5)
    mk = Marco(P(s, tw, z + 5.6), -NV)
    piedra, claro, hondo = "#9b9a94", "#b0aea6", "#83827d"

    def sim(der):
        return der + [(-x, y) for x, y in reversed(der) if abs(x) > 1e-6]
    fuera = sim([(0, 1.55), (.35, 1.5), (.55, 1.62), (.95, 1.42), (.82, 1.1), (1.05, .8), (1.1, .25), (.88, -.1), (1.0, -.5),
                 (.78, -.95), (.45, -1.05), (.3, -1.5), (.08, -1.62), (0, -1.95)])
    liso(m, mk, fuera, .14, piedra, z=.07)
    liso(m, mk, circulo(0, .15, .74, 28, .98), .08, hondo, z=.17)
    cinta(m, mk, circulo(0, .15, .76, 28, 1.0) + [(.76, .15)], .12, .14, .30, claro)
    for tr, a in (([(-.12, .72), (-.14, .2), (-.2, -.3), (-.3, -.52), (-.46, -.46)], .13),
                  ([(-.42, .48), (-.3, .72), (-.02, .74), (.22, .66), (.42, .68), (.46, .82)], .11),
                  ([(-.4, .08), (-.16, .2), (.12, .16), (.28, .24)], .09), ([(-.02, -.5), (.18, -.5)], .08)):
        cinta(m, mk, tr, a, .21, .33 + random.Random(int(a * 100)).random() * .01, claro)
    for sg in (-1, 1):
        for cx, cy, r, a0, a1 in ((.86, 1.22, .2, -60, 220), (.9, .0, .17, 100, 370), (.72, -.82, .19, -80, 200), (.34, -1.3, .13, 90, 380)):
            pts = [(sg * (cx + r * (1 - .5 * k / 9) * math.cos(math.radians(a0 + (a1 - a0) * k / 9))),
                    cy + r * (1 - .5 * k / 9) * math.sin(math.radians(a0 + (a1 - a0) * k / 9))) for k in range(10)]
            cinta(m, mk, pts, .09, .14, .24, claro, det=1)
    # farol de remate
    for y, w_, h_ in ((1.68, .3, .12), (1.98, .2, .34), (2.4, .28, .1), (2.56, .12, .14)):
        liso(m, mk, rectang(-w_ / 2, y - h_ / 2, w_ / 2, y + h_ / 2), .26, piedra if y != 1.98 else "#54534d", z=.16)
    liso(m, mk, [(-.14, 2.62), (.14, 2.62), (0, 2.95)], .18, claro, z=.16)


# ================================================================ FAIRMONT: Tonga, Canlis', señales
def tonga():
    # HAER 1981 desde la cámara s 212,7: el rótulo cae hacia s 258 y vuela hasta el bordillo
    m = puesto("RO-023", "fairmont")
    PUESTOS["FM-163"] = "carteles_fairmont"
    s = 258.0
    tw = fach_t(s, 1, 15.5)
    w, h = 2.9, 1.85
    t = 11.55
    z = suelo(s, t)

    def d(l, w, h):
        c = "#e9e6da"
        # filete con las esquinas mordidas
        q, r = .07, .11
        l.linea([(q + r, q), (w - q - r, q), (w - q - r, q + r), (w - q, q + r), (w - q, h - q - r), (w - q - r, h - q - r),
                 (w - q - r, h - q), (q + r, h - q), (q + r, h - q - r), (q, h - q - r), (q, q + r), (q + r, q + r), (q + r, q)], c, .024)
        l.texto(w * .50, h * .30, "Fairmont", "pincel", h * .27, "#f2efe6", ancho=w * .74, borde="#f2efe6", g=.004)
        l.linea([(w * .66, h * .17), (w * .91, h * .155)], "#f2efe6", .02)
        # «tonga»: letras desiguales claras sobre su mancha recortada
        l.poli([(w * .20, h * .55), (w * .36, h * .50), (w * .55, h * .54), (w * .80, h * .50), (w * .84, h * .87),
                (w * .62, h * .91), (w * .45, h * .86), (w * .22, h * .90)], "#d8d0bc")
        x = w * .27
        for i, ch in enumerate("tonga"):
            l.texto(x + i * w * .118, h * (.71 + (.025 if i % 2 else -.02)), ch, "comic", h * .21, "#c8432f",
                    borde="#2a120c", g=.016, giro=(7, -5, 6, -7, 4)[i])
    k = panel("tonga", w, h, "#141414", d, ppm=330, fuerza=.8)
    mk = Marco(P(s, t, z + 3.4 + h / 2), -U)
    rotulo(m, mk, w, h, k, grosor=.3, canto="#201d19")
    # fila de cajitas de bombillas encima
    for x in np.linspace(-w / 2 + .14, w / 2 - .14, 10):
        caja(m, mk.p(x, h / 2 + .17), mk.r * .11, mk.u * .14, mk.n * .19, "#6d6a60")
        for n_ in (.2, -.2):
            caja(m, mk.p(x, h / 2 + .18, n_), mk.r * .075, mk.u * .1, mk.n * .012, "#e8e2c4", mat="carteles_vidrio", det=1)
    largo = -(tw - t)   # hacia el norte es la derecha negativa o positiva según la cara
    muro = P(s, tw, z + 3.4 + h / 2)
    lado = 1 if np.dot(muro - mk.o, mk.r) > 0 else -1
    for y in (h / 2 - .1, -h / 2 + .1):
        barra(m, mk.p(lado * w / 2, y), muro + ARRIBA * y, .04)
    barra(m, mk.p(-lado * (w / 2 - .25), h / 2 + .3), muro + ARRIBA * (h / 2 + 1.4), .016)


def canlis():
    """Marquesina de la HAER de 1981, medida sobre la foto (esquina de la acera en s 208,5, t 10,15; faldón a 4,4 m): letras corpóreas altas en los costados, faldón de flecos."""
    m = puesto("RO-014", "fairmont")
    s0, s1 = 208.5, 213.0
    sc = (s0 + s1) / 2
    tw = 14.9                                         # llega al fondo de la entrada acristalada
    tf = 10.15
    z = suelo(sc, 11.0)
    largo = tw - tf
    y0, y1 = 4.42, 5.42

    def lona(l, w, h):
        for x in np.arange(.3, w, .55):
            l.linea([(x, 0), (x + .02, h)], "#d6d4cb", .012)
    techo_tx = panel("canlis_lona", largo, 2.6, "#e8e6df", lona, ppm=90, oxido=False, fuerza=.8)
    lado_tx = panel("canlis_lado", largo, y1 - y0, "#e8e6df", lona, ppm=130, oxido=False, fuerza=.8)
    na, nb = 14, 8

    def alto(a):
        return y1 + .55 * math.sin(math.pi * a) ** .55

    def pto(i, j):
        a, v = i / na, j / nb
        comba = -.03 * math.sin(math.pi * ((v * 3) % 1)) * math.sin(math.pi * a)
        cae = 1 - max(0, (v * largo - (largo - 1.75)) / 1.75) ** 1.4          # faldón delantero: el caballete muere en el frente
        return P(s0 + (s1 - s0) * a, tw + (tf - tw) * v, z + y1 + (alto(a) - y1) * cae + comba)
    for i in range(na):
        for j in range(nb):
            q = [pto(i, j), pto(i, j + 1), pto(i + 1, j + 1), pto(i + 1, j)]
            uv = [(j / nb, i / na), ((j + 1) / nb, i / na), ((j + 1) / nb, (i + 1) / na), (j / nb, (i + 1) / na)]
            if np.cross(q[1] - q[0], q[3] - q[0])[2] < 0:
                q, uv = q[::-1], uv[::-1]
            m.quad(("tex", techo_tx), q, uv, det=2)
            m.quad("carteles_pintura", [p - np.array([0, 0, .012]) for p in q[::-1]], color=lineal("#b9b6aa"), det=1)

    def nombre(color, borde, g):
        def f(l, w, h):
            l.texto(w * .5, h * .5, "Canlis’", "pincel", h * .60, color, ancho=w * .95, borde=borde, g=g, giro=2)
        return f
    wl, hl = 2.6, 1.45
    cara = panel("canlis_letras", wl, hl, None, nombre("#f4f1e6", "#26241f", .04), ppm=260, recorte=True, oxido=False, fuerza=.45, chorretones=False)
    canto = panel("canlis_canto", wl, hl, None, nombre("#3a382f", "#3a382f", .04), ppm=150, recorte=True, oxido=False, fuerza=.3, chorretones=False)
    t_let = 13.2
    for s, n in ((s0, -U), (s1, U)):
        mk = Marco(P(s, (tw + tf) / 2, z), n)
        placa(m, mk, rectang(-largo / 2, y0, largo / 2, y1 + .02), .016, lado_tx, lado_tx, canto="#d8d5ca")
        # banda oscura con flecos blancos que cuelgan
        placa(m, mk, rectang(-largo / 2, y0 - .26, largo / 2, y0), .014, None, canto="#24231f", liso="#24231f")
        for k in range(8):
            x = -largo / 2 + largo * (k + .5) / 8
            for zz in (.012, -.012):
                q = [mk.p(x - .09, y0 - .02, zz), mk.p(x + .09, y0 - .02, zz), mk.p(x + .075, y0 - .31, zz * 2.5), mk.p(x - .075, y0 - .31, zz * 2.5)]
                m.quad("carteles_pintura", q if zz > 0 else q[::-1], color=lineal("#dedbd1"), det=1)
        cinta(m, mk, [(-largo / 2, y0), (largo / 2, y0)], .05, -.03, .03, "#2a2925", det=1)
        p = P(s, t_let, z)
        x = float(np.dot(p - mk.o, mk.r))
        for i, zz in enumerate((.03, .048, .066, .084)):
            calco(m, Marco(mk.p(x, 5.22), n), wl, hl, cara if i == 3 else canto, z=zz, det=2 if i in (0, 3) else 1)
    # frente de arco y armazón
    mk = Marco(P(sc, tf, z), -NV)
    an = (s1 - s0) / 2
    arco = [(-an, y1)] + [(-an + 2 * an * k / 14, y1) for k in range(1, 14)] + [(an, y1), (an, y0), (-an, y0)]
    liso(m, mk, arco, .02, "#dedbd1")
    cinta(m, mk, arco[:15], .05, .005, .035, "#2a2925")
    placa(m, mk, rectang(-an, y0 - .26, an, y0), .03, None, canto="#24231f", liso="#24231f")
    for s in (s0 + .08, s1 - .08):
        zz = suelo(s, tf + .05)
        tubo(m, [P(s, tf + .05, zz - .02), P(s, tf + .05, z + y1)], .035, "#a8925a", det=2)
        caja(m, P(s, tf + .05, zz + .02), U * .08, NV * .08, ARRIBA * .03, "#3a372f", det=0)
        barra(m, P(s, tf + .05, z + y1), P(s, tw, z + y1), .03, "#8d8a80")

    # disco con el nombre en el frente, junto a la esquina de abajo
    m = puesto("RO-016", "fairmont")
    k = panel("canlis_disco", 1.24, 1.32, "#15130f", lambda l, w, h: (
        l.elipse(w / 2, h / 2, w * .45, h * .45, borde="#d8d4c6", g=.03),
        l.texto(w / 2, h / 2, "Canlis’", "pincel", h * .2, "#e8e4d6", ancho=w * .7)), ppm=300)
    mk = Marco(P(s0 + 2.3, tf - .32, z + 4.98), -NV)
    placa(m, mk, circulo(0, 0, .62, 32, .66), .27, k, k, canto="#15130f")
    for y in (.3, -.3):
        barra(m, mk.p(0, y), P(s0 + 2.3, tf, z + 4.98 + y), .022)

    # asta con bola y cruceta, y los dos tirantes
    m = puesto("RO-013", "fairmont")
    a = P(s0 + .3, tw - .1, z + 5.5)
    b = P(s0 + .5, 12.85, z + 7.25)
    tubo(m, [a, b], .032, "#c9c9c4", det=2)
    d_ = vec(b - a)
    tubo(m, [b, b + d_ * .05, b + d_ * .11, b + d_ * .15], .06, "#d9d6c8", lados=8, det=2)
    c = b - d_ * .22
    lat = vec(np.cross(d_, ARRIBA))
    barra(m, c - lat * .16, c + lat * .16, .018, "#c9c9c4")
    caja(m, a, U * .09, NV * .03, ARRIBA * .12, "#8d8d88", det=0)
    for s in (s0 + .5, s1 - .9):
        tubo(m, [P(s, tw, z + 6.75), P(s + .35, tw - 2.4, z + 5.95)], .03, "#1c1b18", det=2)
        caja(m, P(s, tw, z + 6.75), U * .07, NV * .05, ARRIBA * .07, "#3a372f", det=0)


def texto_senal(lineas, fnt, color, altos, marco_=None):
    def f(l, w, h):
        if marco_:
            l.rect(.025, .025, w - .025, h - .025, borde=marco_, g=.016, r=.03)
        cajon_letras(lineas, fnt, color, altos)(l, w, h)
    return f


def senales_fairmont():
    senal("RO-012", "fairmont", 212, 9.9, 2.3, .6, .75, "O", texto_senal(
        [("PREVENT", .14), ("RUNAWAYS", .29), ("CURB WHEELS", .50), ("PARK IN GEAR", .68), ("SET BRAKE", .86)], "cond", "#2f4a35",
        [.10, .10, .10, .09, .09], "#2f4a35"))
    senal("RO-018", "fairmont", 226, 9.9, 2.4, .46, .42, "O", texto_senal(
        [("TOW AWAY", .28), ("ZONE", .52)], "cond", "#b3282d", [.19, .19], "#b3282d"))
    senal("RO-019", "fairmont", 231, 9.9, 2.2, .42, .72, "O", texto_senal(
        [("2 HOUR", .16), ("PARKING", .34), ("8 A.M. TO", .60), ("6 P.M.", .78)], "cond", "#1d2b22", [.12, .12, .1, .12], "#1d2b22"))


# ================================================================ Mark Hopkins / Stanford Court / Masonic
def bandera(m, base, punta, w, h, cara, sem=1, mira=None, viento=None):
    """Mástil de base a punta y paño que cuelga ondeando."""
    tubo(m, [base, punta], .035, "#d5d3cc", det=2)
    tubo(m, [punta, punta + vec(punta - base) * .12], .07, "#c9b46a", det=1)
    d = vec(np.array([punta[0] - base[0], punta[1] - base[1], 0]) if np.linalg.norm(punta[:2] - base[:2]) > .3 else U)
    lat = np.cross(ARRIBA, d if viento is None else viento)
    nx, ny = 10, 5

    def p(i, j):
        a, b = i / nx, j / ny
        top = punta - d * (a * w) if np.linalg.norm(punta[:2] - base[:2]) <= .3 else punta - d * (a * w * .75)
        onda = .11 * math.sin(a * 7 + sem) * a + .05 * math.sin(b * 5 + a * 9)
        if np.linalg.norm(punta[:2] - base[:2]) <= .3:
            top = punta + (U if viento is None else viento) * (a * w * .9)
        return top + lat * onda - ARRIBA * (b * h + a * a * .25 * h)
    for i in range(nx):
        for j in range(ny):
            q = [p(i, j + 1), p(i + 1, j + 1), p(i + 1, j), p(i, j)]
            uv = [(i / nx, (j + 1) / ny), ((i + 1) / nx, (j + 1) / ny), ((i + 1) / nx, j / ny), (i / nx, j / ny)]
            m.quad(("tex", cara), q, uv, det=2)
            m.quad(("tex", cara), q[::-1], uv[::-1], det=2)


def banderas():
    def eeuu(l, w, h):
        for i in range(13):
            l.rect(0, h * i / 13, w, h * (i + 1) / 13 + .004, "#a8232e" if i % 2 == 0 else "#e9e6dd")
        l.rect(0, 0, w * .4, h * 7 / 13, "#25315c")
        for fila in range(9):
            for c in range(6 if fila % 2 == 0 else 5):
                l.elipse(w * .4 * (c * 2 + 1 + fila % 2) / 12, h * 7 / 13 * (fila + .7) / 9.4, .012, color="#e9e6dd")

    def calif(l, w, h):
        l.rect(0, h * .84, w, h, "#b3242b")
        x, y = w * .09, h * .16
        l.poli([(x + h * .09 * math.cos(math.radians(a)) * (1 if i % 2 == 0 else .4), y - h * .09 * math.sin(math.radians(a)) * (1 if i % 2 == 0 else .4))
                for i, a in enumerate(range(90, 450, 36))], "#b3242b")
        oso = [(.24, .60), (.27, .47), (.36, .40), (.48, .38), (.58, .33), (.66, .36), (.72, .32), (.75, .38), (.82, .44), (.80, .50),
               (.73, .50), (.70, .60), (.73, .70), (.66, .70), (.63, .62), (.55, .60), (.52, .70), (.45, .70), (.46, .62), (.36, .62), (.33, .71), (.26, .70), (.29, .63)]
        l.poli([(x * w, y * h) for x, y in oso], "#7a5230")
        l.poli([(w * .18, h * .72), (w * .84, h * .72), (w * .86, h * .77), (w * .16, h * .77)], "#4f7a3c")
        l.texto(w * .5, h * .805 - .0, "CALIFORNIA REPUBLIC", "romanan", h * .07, "#2a2a28", ancho=w * .72)
    ku = panel("bandera_eeuu", 2.2, 1.35, "#e9e6dd", eeuu, ppm=150, oxido=False, chorretones=False, fuerza=.4)
    kc = panel("bandera_cal", 2.2, 1.45, "#ece9df", calif, ppm=150, oxido=False, chorretones=False, fuerza=.4)
    m = puesto("RO-008", "mark")
    for k, (s, tx) in enumerate(((172.0, ku),)):            # en 1974 había tres: esta, en California, y las dos de Mason (sfm005-01294)
        t = -12.5
        z = suelo(s, t)
        bandera(m, P(s, t, z - .03), P(s, t, z + 9.0), 2.2, 1.4, tx, k + 1)
    # St. Mary's Square: lo pide el usuario; el sitio (junto al memorial de los veteranos) y el alto son supuestos, van en datos/dudas/plaza.json
    m = puesto("PZ-140", "plaza")
    s, t = 634.0, -61.6
    z = 30.27
    tubo(m, [P(s, t, z - .3), P(s, t, z + .28)], .16, "#b4afa1", det=1)
    bandera(m, P(s, t, z), P(s, t, z + 9.6), 2.4, 1.5, ku, 2)
    m = puesto("RO-024", "mark")
    # Stanford Court: tres astas inclinadas sobre el arco (s 250,8), con punta de flecha dorada al pie: EE. UU. al este, California y la blanca del hotel
    def hotel(l, w, h):
        l.texto(w * .5, h * .40, "STANFORD", "romanan", h * .24, "#5d6b72", ancho=w * .8)
        l.texto(w * .5, h * .66, "COURT", "romanan", h * .16, "#5d6b72", ancho=w * .42)
    kh = panel("bandera_stanford", 2.2, 1.45, "#e8e8e4", hotel, ppm=150, oxido=False, chorretones=False, fuerza=.4)
    for k, (s, tx) in enumerate(((255.3, ku), (249.6, kc), (244.8, kh))):
        a, b = P(s, -11.65, 85.2), P(s - .4, -9.4, 89.1)            # el pie, a la altura del pasamanos del primer balcón
        tubo(m, [a - vec(b - a) * .28, a], .1, "#a98a45", det=1)
        bandera(m, a, b, 2.2, 1.4, tx, k)


def hopkins():
    """Marquesina, nombre, escudos y placas sobre el pórtico diagonal de la pieza mark_stanford (diapositivas de 1974)."""
    o = np.array([-110.56, -43.48, 87.35])          # centro del frente del pórtico, a la cota del patio
    n = vec(np.array([-.806, .591, 0.0]))
    f = Marco(o, n)
    m = puesto("RO-007", "mark")
    for cx, an, fl in ((-4.25, 4.3, .62), (0, 4.2, .95), (4.25, 4.3, .62)):
        arr = [(cx + an * (k / 16 - .5), 3.85 + fl * math.sin(math.pi * k / 16)) for k in range(17)]
        aba = [(cx + an * (k / 16 - .5), 3.35 + fl * .8 * math.sin(math.pi * k / 16)) for k in range(16, -1, -1)]
        for k in range(16):                                   # frente por tramos (la banda es curva)
            a, b = arr[k], arr[k + 1]
            d_, c_ = aba[16 - k], aba[15 - k]
            m.quad("carteles_pintura", [f.p(*d_, 2.3), f.p(*c_, 2.3), f.p(*b, 2.3), f.p(*a, 2.3)], color=lineal("#eeece6"), det=2)
            q = [f.p(*a, 2.3), f.p(*b, 2.3), f.p(*b, .28), f.p(*a, .28)]
            if np.cross(q[1] - q[0], q[3] - q[0])[2] < 0:
                q = q[::-1]
            m.quad("carteles_pintura", q, color=lineal("#e6e3da"), det=2)
            m.quad("carteles_pintura", [p - np.array([0, 0, .03]) for p in q[::-1]], color=lineal("#c4c0b4"), det=1)
        cinta(m, f, arr, .09, 2.27, 2.36, "#1a1a1a")
        cinta(m, f, aba[::-1], .07, 2.27, 2.34, "#1a1a1a", det=1)
        # ojos-A-05 (sfm005-01292, 1974): remate negro torneado en cada lóbulo; medallón con escudo en el central, rúbricas en los laterales
        base = 3.85 + fl
        for y0_, y1_, r_ in ((0, .07, .175), (.07, .14, .075), (.14, .27, .12), (.27, .33, .05), (.33, .41, .022)):
            tubo(m, [f.p(cx, base + y0_, 2.3), f.p(cx, base + y1_, 2.3)], r_, "#1a1a1a", lados=10, det=1)
        mm = Marco(f.p(cx, 3.72 + fl * .55, 2.31), n)
        if cx == 0:
            liso(m, mm, circulo(0, 0, .325, 20, .2), .03, "#1a1a1a", det=1)
            liso(m, mm, circulo(0, 0, .27, 20, .16), .045, "#d8d4c8", det=0)
            liso(m, mm, [(-.11, .09), (.11, .09), (.11, -.02), (0, -.13), (-.11, -.02)], .06, "#3a3a36", det=0)
        else:
            for sg in (-1, 1):
                pts = [mm.p(sg * (.05 + .5 * u), .11 * math.sin(u * 7.5) * (1 - .55 * u), .04) for u in np.linspace(0, 1, 18)]
                tubo(m, pts, .016, "#6a675e", lados=4, det=0)
            liso(m, mm, circulo(0, 0, .06, 8, .09), .045, "#6a675e", det=0)
    for x in (-6.35, -2.1, 2.1, 6.35):
        tubo(m, [f.p(x, -.02, 2.2), f.p(x, 3.45, 2.2)], .055, "#1a1a1a", det=2)
        barra(m, f.p(x, 3.4, 2.2), f.p(x, 3.4, .25), .035, "#1a1a1a")
    m = puesto("RO-009", "mark")
    def nombre(l, w, h):          # ojos-A-04: letra fina y espaciada, mayúsculas de 0,17 m, tres líneas a 0,38 m
        for k_, tx in enumerate(("HOTEL", "MARK", "HOPKINS")):
            l.texto(w / 2, h / 2 + (k_ - 1) * .38, tx, "romana", .17, "#3a3a38", esp=.055)
    k = panel("hopkins_nombre", 2.2, 1.45, None, nombre, ppm=220, recorte=True, fuerza=.3, oxido=False, chorretones=False)
    calco(m, Marco(f.p(0, 5.95, -.095), n), 2.2, 1.45, k, z=0)
    m = puesto("RO-010", "mark")

    def escudo(l, w, h):          # ojos-A-04: escudo heráldico labrado y oscuro, sin letras (sfm005-01292, 1974)
        gr, cl = "#3a3a36", "#8a877d"
        blason = [(w * .33, h * .33), (w * .67, h * .33), (w * .69, h * .6), (w * .5, h * .80), (w * .31, h * .6)]
        l.poli(blason, gr)
        l.poli([(w * .39, h * .39), (w * .61, h * .39), (w * .62, h * .58), (w * .5, h * .71), (w * .38, h * .58)], cl)
        l.poli([(w * .43, h * .43), (w * .57, h * .43), (w * .5, h * .66)], gr)
        l.poli([(w * .36, h * .31), (w * .33, h * .12), (w * .43, h * .21), (w * .5, h * .07), (w * .57, h * .21), (w * .67, h * .12), (w * .64, h * .31)], gr)
        for sg in (-1, 1):          # roleos a los lados
            for r_, y_, a0_ in ((.15, .50, 0), (.09, .66, 40), (.07, .33, -30)):
                cx_ = w / 2 + sg * w * (.27 if r_ > .1 else .23)
                l.d.arc([(cx_ - w * r_) * l.ppm, (h * y_ - w * r_) * l.ppm, (cx_ + w * r_) * l.ppm, (h * y_ + w * r_) * l.ppm],
                        (70 - a0_) if sg < 0 else (-110 + a0_), (340 - a0_) if sg < 0 else (160 + a0_), fill=gr, width=int(.055 * l.ppm))
        l.poli([(w * .12, h * .80), (w * .5, h * .88), (w * .88, h * .80), (w * .84, h * .90), (w * .5, h * .97), (w * .16, h * .90)], gr)
    k = panel("hopkins_escudo", 1.5, 1.3, None, escudo, ppm=180, recorte=True, fuerza=.4, oxido=False, chorretones=False)
    for x in (-3.95, 3.95):
        calco(m, Marco(f.p(x, 6.05, -.095), n), 1.5, 1.3, k, z=0)
    m = puesto("RO-011", "mark")
    k = panel("hopkins_placa", .5, .7, "#e6e3da", cajon_letras(
        [("HOTEL", .2), ("MARK", .36), ("HOPKINS", .52), ("— · —", .68), ("▪▪▪ ▪▪ ▪▪▪▪", .82)], "romanan", "#2e2e2c", [.09, .1, .1, .04, .045]), ppm=500, fuerza=.3, oxido=False)
    for x in (-1.97, 1.97):
        placa(m, Marco(f.p(x, 2.1, .27), n), rectang(-.25, -.35, .25, .35), .04, k, None, canto="#9d9a90")


def hotel_varios():
    # PARKING vertical y Stanford Court
    m = puesto("SA-056", "mark")

    def vert(txt, fnt, col):
        def f(l, w, h):
            for i, c in enumerate(txt):
                l.texto(w / 2, h * (i + .5) / len(txt), c, fnt, h / len(txt) * .66, col)
        return f
    k = panel("parking_v", .45, 2.2, "#e8e6dd", vert("PARKING", "cond", "#161616"), ppm=380, fuerza=.6)
    tw = fach_t(219, -1, -16.1, 7)
    rotulo(m, Marco(P(219, tw + .07, suelo(219, -10) + 2.3), NV), .45, 2.2, k, grosor=.08)
    m = puesto("SA-073", "mark")
    k = panel("stanford", 3.0, .42, None, lambda l, w, h: l.texto(w / 2, h / 2, "STANFORD COURT", "romanan", h * .6, "#3b352a", ancho=w * .95),
              ppm=260, recorte=True, oxido=False, fuerza=.3, chorretones=False)
    tw = fach_t(256, -1, -12.97)
    calco(m, Marco(P(256, tw, suelo(256, -11) + 3.2), NV), 3.0, .42, k, z=.09)


def masonic():
    senal("RO-004", "masonic", -16.0, -11.0, 2.8, .9, .32, "N", texto_senal([("ONE WAY", .5)], "cond", "#f4f4f0", [.55], "#f4f4f0"), "#111111")
    m, mk = senal("RO-004", "masonic", -16.0, -11.0, 2.35, .6, .6, "N", lambda l, w, h: (
        l.elipse(w / 2, h / 2, w * .46, color="#b3242b"), l.rect(w * .16, h * .42, w * .84, h * .58, "#f4f4f0"),
        l.texto(w / 2, h * .25, "DO NOT", "cond", h * .1, "#f4f4f0"), l.texto(w / 2, h * .76, "ENTER", "cond", h * .1, "#f4f4f0")),
        "#e8e6dd", clave="dne")
    m = puesto("RO-001", "masonic")
    tw = fach_t(-40, -1, -11.5, 7)

    def pk(l, w, h):
        v = "#1f6b45"
        l.poli([(w * .05, h * .5), (w * .2, h * .18), (w * .2, h * .38), (w * .30, h * .38), (w * .30, h * .62), (w * .2, h * .62), (w * .2, h * .82)], v)
        l.texto(w * .65, h * .5, "PARKING", "condn", h * .6, v, ancho=w * .6)
    k = panel("masonic_parking", 3.0, .7, "#eceae2", pk, ppm=240, fuerza=.6)
    rotulo(m, Marco(P(-44, tw + .08, 95.0), NV), 3.0, .7, k, grosor=.1)
    m = puesto("RO-003", "masonic")
    k = panel("masonic_inscripcion", 11.0, .42, None, lambda l, w, h: l.texto(
        w / 2, h / 2, "DEDICATED TO OUR MASONIC BRETHREN WHO DIED IN THE CAUSE OF FREEDOM", "romanan", h * .5, "#4d4c50", ancho=w * .98),
        ppm=180, recorte=True, oxido=False, fuerza=.2, chorretones=False)
    # la fachada del Masonic está retranqueada: su plano (pieza masonic) cae en t -18
    calco(m, Marco(P(-39.7, -17.94, 106.6), NV), 11.0, .42, k, z=.04)
    # garaje del 1045
    m = puesto("SA-031", "masonic")
    k = panel("garaje1045", 7.0, .5, None, lambda l, w, h: l.texto(w / 2, h / 2, "GARAGE", "futura", h * .7, "#35332f", esp=.35),
              ppm=200, recorte=True, oxido=False, fuerza=.3, chorretones=False)
    tw = fach_t(90, -1, -11.9)
    calco(m, Marco(P(90, tw, suelo(90, -10) + 3.3), NV), 7.0, .5, k, z=.05)
    # rótulo de azotea del Huntington, con su celosía
    m = puesto("RO-005", "masonic")
    s, t = 30.0, -15.5
    zt = 130.95                                   # cubierta real de la pieza masonic
    mk = Marco(P(s, t, zt), NV)
    ancho = 14.0
    for i, ch in enumerate("HUNTINGTON"):
        k = panel("hunt_" + ch, 1.2, 2.2, None, lambda l, w, h, ch=ch: l.texto(w / 2, h / 2, ch, "condn", h * .92, "#8e3326", ancho=None if ch == "I" else w * .88),
                  ppm=70, recorte=True, fuerza=.7, oxido=False, chorretones=False)
        x = -ancho / 2 + (i + .5) * ancho / 10
        calco(m, Marco(mk.p(x, 2.2), NV), 1.2, 2.2, k, z=.06)
        calco(m, Marco(mk.p(x, 2.2), -NV), 1.2, 2.2, k, z=-.04)
    for x in np.linspace(-ancho / 2, ancho / 2, 8):
        barra(m, mk.p(x, -.05), mk.p(x, 3.4), .05, "#2b2926", det=2)
        barra(m, mk.p(x, 3.0), mk.p(x, -.05, -1.6), .035, "#2b2926", det=1)
    for y in (.5, 1.05, 3.4):
        barra(m, mk.p(-ancho / 2, y), mk.p(ancho / 2, y), .045, "#2b2926", det=2 if y > 1 else 1)
    for i, x in enumerate(np.linspace(-ancho / 2, ancho / 2, 8)[:-1]):
        barra(m, mk.p(x, .5), mk.p(x + 2.0, 1.05), .025, "#2b2926", det=0)


def catedral():
    m = puesto("IG-CH022", "catedral")
    k = panel("grace", 3.6, .55, "#2a2826", lambda l, w, h: l.texto(w / 2, h / 2, "Grace Cathedral", "romanan", h * .5, "#eeeae0", ancho=w * .88), ppm=220, fuerza=.5)
    tw = 16.8
    rotulo(m, Marco(P(-29, tw, suelo(-29, 16.8) + 1.5), -NV), 3.6, .55, k, grosor=.08)
    for x in (-30.5, -27.5):
        zz = suelo(x, tw)
        caja(m, P(x, tw, zz + .6), U * .06, NV * .06, ARRIBA * .65, "#4a4844", det=1)
    m = puesto("IG-CH023", "catedral")

    def hor(l, w, h):
        l.rect(.04, .04, w - .04, h - .04, borde="#8d7a48", g=.025)
        cajon_letras([("GRACE CATHEDRAL", .09), ("CHURCH", .17)], "romanan", "#e9e5d8", [.045, .045])(l, w, h)
        r = random.Random(7)
        for i in range(11):
            y = h * (.28 + i * .06)
            l.rect(w * .12, y, w * (.12 + r.uniform(.3, .5)), y + .022, "#b9b5a8")
            l.rect(w * .72, y, w * .86, y + .022, "#b9b5a8")
    k = panel("grace_horarios", 1.0, 1.5, "#1d1c1a", hor, ppm=300, fuerza=.5)
    mk = Marco(P(-23, 16.6, suelo(-23, 14) + 1.45), -NV)
    rotulo(m, mk, 1.0, 1.5, k, grosor=.1, canto="#2c2a26")
    for x in (-.4, .4):
        tubo(m, [P(-23 + x, 16.6, suelo(-23 + x, 16.6) - .02), mk.p(x, -.7)], .035, "#2c2a26", det=2)
    m = puesto("IG-CH013", "catedral")
    s = fach_s(48.8, -42.0, 6)
    z = suelo(s + 1.5, 48.8)
    mk = Marco(P(s, 48.8, z + 4.8), U)
    escu = [(-.6, .8), (.6, .8), (.66, .1), (.4, -.45), (0, -.8), (-.4, -.45), (-.66, .1)]
    liso(m, mk, rectang(-.9, -1.0, .9, 1.0), .08, "#bfb6a2", z=.04)
    liso(m, mk, escu, .08, "#aba28e", z=.11)
    cinta(m, mk, escu + [escu[0]], .07, .12, .19, "#c9c0ac")
    liso(m, mk, rectang(-.07, -.55, .07, .6), .05, "#cdc4b0", z=.17)
    liso(m, mk, rectang(-.4, .18, .4, .32), .05, "#cdc4b0", z=.18)


# ================================================================ garaje del 875 y esquina de Powell
def garaje():
    s_g = 325.0
    tw = -11.7

    def zg(s):
        return suelo(s, -10.2)
    z0 = zg(327)

    def pm(s, t, h, mira="O"):
        return Marco(P(s, t, z0 + h), DIR[mira])

    # ---- A con alas (Flying A)
    m = puesto("RO-054", "garaje", True)
    R, sA, tA, hA = .80, 320.8, -10.3, 5.3

    def fa(l, w, h):
        l.elipse(w / 2, h / 2, R, color="#eeebe0")
        l.elipse(w / 2, h / 2, R - .07, color="#c23c1e")
        l.arco(w / 2, h / 2, R * .66, "FLYING", "futura", .19, "#f2efe6", centro=90)
        l.arco(w / 2, h / 2, R * .70, "SERVICE", "futura", .12, "#f2efe6", centro=270, abajo=True)
    k = panel("flyinga_disco", 2 * R, 2 * R, "#c23c1e", fa, ppm=400, fuerza=.9)
    mk = pm(sA, tA, hA)
    disco(m, mk, R, k, k, "#e6e2d6", grosor=.18)
    ala = [(.16, .15), (.55, .19), (1.20, .23), (1.12, .13), (1.00, .11), (1.02, .05), (.90, .03), (.93, -.04), (.78, -.05),
           (.80, -.12), (.60, -.12), (.45, -.17), (.20, -.13)]

    def plumas(l, w, h):
        for y, x1 in ((.10, .98), (.02, .88), (-.06, .74)):
            for sg in (-1, 1):
                l.linea([(w / 2 + sg * .3, h / 2 - y + .01), (w / 2 + sg * x1, h / 2 - y - .012)], "#8d8a80", .014)
    ka = panel("flyinga_alas", 2.5, .7, "#f1eee4", plumas, ppm=300, fuerza=.8)
    # A blanca de puntas de estrella, con su hueco triangular (en dos mitades)
    media = [(0, .60), (.14, .19), (.17, .05), (.46, -.50), (.23, -.40), (.11, -.24), (0, -.24), (0, -.08), (.085, -.08), (0, .17)]
    kA = panel("flyinga_A", 1.0, 1.2, "#f4f1e7", lambda l, w, h: None, ppm=200, fuerza=.7)
    for cara_mk in (mk, pm(sA, tA, hA, "E")):
        for sg in (1, -1):
            placa(m, cara_mk, [(sg * x, y) for x, y in ala], .05, ka, None, caja=(-1.25, -.35, 1.25, .35), canto="#cfccc0", z=.12)
            placa(m, cara_mk, [(sg * x, y) for x, y in media], .06, kA, None, caja=(-.5, -.6, .5, .6), canto="#cfccc0", z=.15 )
        neon(m, cara_mk, circulo(0, 0, R - .035, 30) + [(R - .035, 0)], .12, r=.014)
        for sg in (1, -1):
            neon(m, cara_mk, [(sg * x * .96, y * .9) for x, y in ala[:7]], .175, r=.010)
    for dh in (.45, -.45):
        barra(m, mk.p(-R * .8, dh), P(sA, tw, z0 + hA + dh), .035)
    barra(m, mk.p(0, R), P(sA, tw, z0 + hA + 1.9), .014)

    # ---- montante de la azotea: ROLLS GARAGE, flecha PARKING y MOHAWK
    sr = 327.0
    ta = -10.05      # centro de la flecha; la derecha de la cara oeste es el sur (hacia el garaje)
    ha = 8.2
    k_px = 1 / 229.0

    def pts_flecha(esp=False):
        q = [(95, 445), (725, 550), (745, 470), (840, 625), (675, 835), (690, 750), (65, 635)]
        out = [((x - 450) * k_px, (640 - y) * k_px) for x, y in q]
        return [(-x, y) for x, y in out] if esp else out
    cj = (-1.75, -.95, 1.75, .95)

    def flecha(esp):
        def d(l, w, h):
            f = pts_flecha(esp)
            q = [(x - cj[0], cj[3] - y) for x, y in f]
            l.poli(q, "#efe6cc")
            l.linea(q + q[:2], "#b5332a", .055)
            giro = 9.6 if esp else -9.6
            cx = -.06 if not esp else .06
            l.texto(w / 2 + cx, h / 2 + .0, "PARKING", "cond", .52, "#b5332a", ancho=2.72, giro=giro, borde="#b5332a", g=.006)
        return d
    fa_ = panel("flecha_o", 3.5, 1.9, "#efe6cc", flecha(False), ppm=300, sem=11)
    fb_ = panel("flecha_e", 3.5, 1.9, "#efe6cc", flecha(True), ppm=200, sem=12)
    m = puesto("RO-060", "garaje", True)
    mf = pm(sr, ta, ha)
    mfe = pm(sr, ta, ha, "E")
    placa(m, mf, pts_flecha(False), .2, fa_, None, caja=cj, canto="#8d2a22")
    for mk_, tex, esp in ((mfe, fb_, True),):
        c = np.asarray(pts_flecha(esp))
        if area2(c) < 0:
            c = c[::-1]
        for tr in triangular(c):
            m.tri(("tex", tex), [mk_.p(*c[i], .101) for i in tr], [((c[i][0] - cj[0]) / 3.5, (cj[3] - c[i][1]) / 1.9) for i in tr])
    # tubos y bombillas sobre las letras (apagados)
    for mk_, sg in ((mf, 1), (mfe, -1)):
        borde = [(x * .93, y * .9) for x, y in pts_flecha(sg < 0)]
        neon(m, mk_, borde + [borde[0]], .135, "#d8d0c0", r=.013)
        for i in range(18):
            x = -1.3 + 2.5 * i / 17
            y = sg * (-math.tan(math.radians(9.6))) * x
            for dy in (.33, -.33):
                tubo(m, [mk_.p(x, y + dy, .10), mk_.p(x, y + dy, .135)], .022, "#e8e2cc", mat="carteles_vidrio", det=0)

    m = puesto("RO-061", "garaje", True)

    def rolls(l, w, h):
        l.rect(.03, .03, w - .03, h - .03, borde="#2b2410", g=.02)
        l.texto(w / 2, h * .29, "ROLLS", "negra", h * .34, "#141414", ancho=w * .84)
        l.texto(w / 2, h * .72, "GARAGE", "negra", h * .34, "#141414", ancho=w * .90)
    k = panel("rolls", 2.2, 1.1, "#e9c81f", rolls, ppm=420, sem=5)
    ry = pm(sr, ta - .72, ha + 1.76)
    rotulo(m, ry, 2.2, 1.1, k, grosor=.16, canto="#8a7413")

    def rolls2(l, w, h):
        l.rect(.02, .02, w - .02, h - .02, borde="#e9e3d2", g=.012)
        l.texto(w * .5, h * .5, "ROLLS GARAGE", "futura", h * .55, "#f0eade", ancho=w * .93)
    k = panel("rolls_tira", 1.55, .34, "#a92d25", rolls2, ppm=420, sem=6)
    rotulo(m, pm(sr, ta - .96, ha + .98), 1.55, .34, k, grosor=.12, canto="#7a211c")

    m58 = puesto("RO-058", "garaje", True)
    r = .82
    mt, mh = ta - .80, ha - 2.68

    def indio(l, w, h):
        cx, cy = w / 2, h / 2
        l.elipse(cx, cy, r, color="#e9e6da")
        l.elipse(cx, cy, r * .91, color="#b3242b")
        l.elipse(cx, cy, r * .575, color="#ecE9de")
        k_ = r / 195.0

        def q(pts):
            return [(cx + (x - 635) * k_, cy + (y - 1255) * k_) for x, y in pts]
        # perfil mirando a la izquierda, cara roja
        l.poli(q([(597, 1188), (615, 1172), (650, 1165), (690, 1185), (700, 1225), (690, 1270), (665, 1300), (668, 1335), (690, 1362),
                  (650, 1372), (600, 1368), (608, 1340), (604, 1322), (584, 1318), (572, 1308), (576, 1296), (566, 1290), (574, 1282),
                  (568, 1274), (553, 1270), (555, 1260), (572, 1236), (570, 1222), (580, 1212), (582, 1198)]), "#a72a22")
        # pelo negro, trenza y pluma
        l.poli(q([(597, 1188), (615, 1168), (655, 1158), (692, 1172), (718, 1202), (722, 1240), (708, 1280), (690, 1300), (684, 1330),
                  (668, 1352), (645, 1348), (640, 1320), (650, 1290), (662, 1268), (648, 1252), (652, 1222), (634, 1204), (612, 1196)]), "#17130f")
        l.poli(q([(668, 1160), (680, 1126), (694, 1112), (702, 1140), (700, 1176)]), "#17130f")
        l.poli(q([(684, 1330), (712, 1345), (690, 1360), (662, 1356)]), "#17130f")
        l.linea(q([(578, 1232), (596, 1228)]), "#17130f", .022)
        l.linea(q([(576, 1291), (594, 1290)]), "#3a0f0c", .014)
        l.linea(q([(650, 1262), (660, 1285)]), "#a72a22", .03)
        l.linea(q([(606, 1350), (650, 1356)]), "#17130f", .03)
        l.arco(cx, cy, r * .745, "MOHAWK", "futuram", .17, "#f0ede2", centro=90)
        l.arco(cx, cy, r * .745, "GASOLINE", "futuram", .17, "#f0ede2", centro=270, abajo=True)
        for a in (180, 0):
            l.elipse(cx + r * .745 * math.cos(math.radians(a)), cy, .025, color="#f0ede2")
    k = panel("mohawk", 2 * r, 2 * r, "#b3242b", indio, ppm=420, sem=58)
    mm = pm(sr, mt, mh)
    disco(m58, mm, r, k, k, "#d9d5c8", grosor=.16)
    for cara_mk in (mm, pm(sr, mt, mh, "E")):
        neon(m58, cara_mk, circulo(0, 0, r - .03, 30) + [(r - .03, 0)], .11, r=.012)
    barra(m58, mm.p(r * .9, .3), P(sr, tw, z0 + mh + .3), .035)
    barra(m58, mm.p(r * .9, -.3), P(sr, tw, z0 + mh - .3), .035)
    # celosía de la azotea que sostiene la flecha y los letreros
    techo_g = z0 + 6.3
    tp = (-12.15, -12.95)
    for ds in (-.17, .17):
        for t in tp:
            tubo(m, [P(sr + ds, t, techo_g), P(sr + ds, t, z0 + ha + 2.35)], .04, "#4c4a45", lados=4, det=2)
        h = techo_g
        i = 0
        while h < z0 + ha + 1.9:
            barra(m, P(sr + ds, tp[i % 2], h), P(sr + ds, tp[1 - i % 2], h + .6), .018, "#4c4a45", det=0)
            barra(m, P(sr + ds, tp[0], h), P(sr + ds, tp[1], h), .02, "#4c4a45", det=1)
            h += .6
            i += 1
    for h in (ha - .2, ha + .6, ha + 1.0, ha + 1.5):
        barra(m, P(sr, ta - 1.2, z0 + h), P(sr, tp[0], z0 + h), .025, "#4c4a45")
    for t in tp:
        barra(m, P(sr, t, z0 + ha + 1.2), P(sr, -13.4, techo_g), .025, "#4c4a45")

    # ---- fachada del garaje en los sesenta (soporte de todo lo anterior)
    m = puesto("RO-059", "garaje", True)
    sa, sb = 316.5, 337.5

    def fachada(l, w, h):
        l.rect(0, 0, w, .26, "#c4612f")
        l.rect(0, .26, w, .34, "#8e8b84")
        for x in np.arange(1.0, w - 1, 3.6):
            l.rect(x, 1.05, x + 1.5, 1.35, "#c4612f")
        for i, x in enumerate((3.2, 7.4, 11.6, 15.8)):
            l.rect(x - .1, 2.1, x + 1.7, 4.2, "#d2d2d4")
            l.rect(x, 2.2, x + 1.6, 4.1, "#4a4b4a")
            for y in np.arange(2.26, 4.05, .14):
                l.linea([(x + .03, y), (x + 1.57, y)], "#9a9c98", .05)
        for x0, x1, y in ((w - 3.6, w - .3, 3.0), (1.2, 2.6, 4.9)):
            l.rect(x0, y, x1, h, "#232321")
    k = panel("garaje_fachada", sb - sa, 6.3, "#e8e8ea", fachada, ppm=75, oxido=False, fuerza=.4)
    zz = min(suelo(sa, -10.4), suelo(sb, -10.4))
    base_o, base_e = suelo(sa, -10.4), suelo(sb, -10.4)
    top = z0 + 6.3
    for (s0_, s1_) in zip(np.linspace(sa, sb, 9)[:-1], np.linspace(sa, sb, 9)[1:]):
        u0, u1 = (sb - s0_) / (sb - sa), (sb - s1_) / (sb - sa)   # cara norte: la derecha es el oeste
        b0, b1 = suelo(s0_, -11.55), suelo(s1_, -11.55)
        q = [P(s1_, -11.6, b1 - .02), P(s0_, -11.6, b0 - .02), P(s0_, -11.6, top), P(s1_, -11.6, top)]
        v = lambda zz_: max(0.0, min(1.0, (top - zz_) / 6.3))
        m.quad(("tex", k), q, [(u1, v(b1)), (u0, v(b0)), (u0, 0), (u1, 0)], det=2)
    caja(m, P((sa + sb) / 2, -11.6, top + .05), U * (sb - sa) / 2, NV * .1, ARRIBA * .08, "#c4612f", det=1)

    # ---- CREST GARAGE (años veinte), CHEVRON, ATLAS
    def vertical(txt, fnt, col, fondo_dib=None):
        def f(l, w, h):
            l.rect(.04, .04, w - .04, h - .04, borde=col, g=.025)
            for i, c in enumerate(txt):
                l.texto(w / 2, .2 + (h - .4) * (i + .5) / len(txt), c, fnt, (h - .4) / len(txt) * .68, col)
        return f
    m = puesto("RO-053", "garaje", True)
    k = panel("crest_v", .8, 3.9, "#27231f", vertical("GARAGE", "cond", "#e9dfc2"), ppm=240)
    sc = 317.3
    mc = pm(sc, -10.85, 6.0)
    rotulo(m, mc, .8, 3.9, k, grosor=.22)
    k2 = panel("crest_h", 1.3, .55, "#27231f", texto_senal([("CREST", .5)], "negra", "#e9dfc2", [.56], "#e9dfc2"), ppm=300)
    rotulo(m, pm(sc, -10.85, 8.25), 1.3, .55, k2, grosor=.24)
    liso(m, pm(sc, -10.85, 8.53), [(-.5, 0), (-.55, .35), (-.25, .12), (0, .45), (.25, .12), (.55, .35), (.5, 0)], .1, "#b59a3c")
    for h in (4.5, 7.4):
        barra(m, P(sc, -10.85, z0 + h), P(sc, tw, z0 + h), .03)
    for cara_mk in (mc, pm(sc, -10.85, 6.0, "E")):
        neon(m, cara_mk, [(-.34, -1.88), (-.34, 1.88), (.34, 1.88), (.34, -1.88), (-.34, -1.88)], .15)

    m = puesto("RO-057", "garaje", True)

    def chev(l, w, h):
        l.rect(.04, .04, w - .04, h - .04, borde="#e8e2ce", g=.025)
        cajon_letras([("CHEVRON", .2), ("GAS STATION", .38), ("CREST", .66), ("GARAGE", .85)], "futura", "#ece6d2", [.14, .09, .16, .16])(l, w, h)
    k = panel("chevron", 1.8, 1.8, "#2b2b2b", chev, ppm=260)
    mc = pm(334.2, -10.55, 5.6)
    rotulo(m, mc, 1.8, 1.8, k, grosor=.2)
    for dh in (.7, -.7):
        barra(m, mc.p(.9, dh), P(334.2, tw, z0 + 5.6 + dh), .03)

    m = puesto("RO-055", "garaje", True)
    k = panel("atlas", 4.5, .42, "#24303f", lambda l, w, h: l.texto(w / 2, h / 2, "ATLAS TIRES & BATTERIES", "condn", h * .62, "#ece8da", ancho=w * .92), ppm=240)
    rotulo(m, pm(328.0, -11.52, 4.55, "N"), 4.5, .42, k, grosor=.07)
    m = puesto("RO-052", "garaje", True)
    k = panel("crest_pk", 1.8, .4, "#22201d", lambda l, w, h: l.texto(w / 2, h / 2, "PARKING", "futura", h * .62, "#e9e4d4", ancho=w * .8), ppm=260)
    rotulo(m, pm(318.6, -11.52, 3.45, "N"), 1.8, .4, k, grosor=.07)


def powell_esquina():
    senal("RO-051", "powell", 312.5, -11.2, 3.3, 1.5, 1.65, "O", lambda l, w, h: (
        l.rect(0, 0, w, h * .36, "#1f2a37"), l.texto(w / 2, h * .18, "PARK HERE!", "cond", h * .19, "#f0ede4", ancho=w * .86),
        [l.rect(w * .12, h * y, w * (.12 + an), h * y + h * .035, "#55534d") for y, an in ((.46, .7), (.56, .55), (.66, .72), (.76, .4), (.86, .6))]))
    s = 281.6
    tw = fach_t(s, 1, 14.2)
    m = puesto("RO-032", "powell", True)

    def vert(l, w, h):
        l.rect(.03, .03, w - .03, h - .03, borde="#e2c9a0", g=.02)
        for i, c in enumerate("LIQUOR"):
            l.texto(w / 2, .15 + (h - .3) * (i + .5) / 6, c, "cond", (h - .3) / 6 * .7, "#efe3c4")
    k = panel("liquor", .6, 3.0, "#5d1c1a", vert, ppm=260)
    z = suelo(s, 11)
    mk = Marco(P(s, tw - .5, z + 4.6), -U)
    rotulo(m, mk, .6, 3.0, k, grosor=.18)
    for cara_mk in (mk, Marco(P(s, tw - .5, z + 4.6), U)):
        neon(m, cara_mk, [(-.25, -1.45), (-.25, 1.45), (.25, 1.45), (.25, -1.45), (-.25, -1.45)], .12)
    for dy in (1.2, -1.2):
        barra(m, mk.p(-.3, dy), P(s, tw, z + 4.6 + dy), .03)
    calle("RO-033", "powell", 285.0, 10.0, 3.2, "CALIFORNIA", "O")
    calle("RO-045", "powell", 300.2, -9.3, 3.5, "POWELL", "O", num="900")
    senal("RO-037", "powell", 291.6, -9.8, 2.6, .8, .95, "O", texto_senal(
        [("SLIPPERY", .18), ("WHEN WET", .36), ("KEEP OFF", .62), ("CAR TRACKS", .81)], "cond", "#141410", [.11, .11, .12, .11], "#141410"), "#d9b028")
    senal("RO-046", "powell", 300.2, -9.35, 2.35, .62, .75, "O", lambda l, w, h: (
        l.elipse(w / 2, h * .45, w * .42, borde="#b3242b", g=.065),
        l.linea([(w * .62, h * .62), (w * .62, h * .38), (w * .42, h * .38)], "#111111", .07),
        l.poli([(w * .44, h * .29), (w * .28, h * .38), (w * .44, h * .47)], "#111111"),
        l.linea([(w * .24, h * .24), (w * .76, h * .66)], "#b3242b", .065),
        l.texto(w / 2, h * .9, "NO LEFT TURN", "cond", h * .075, "#111111", ancho=w * .86)), con_poste=False)
    oct_ = [(.375 * math.cos(math.radians(22.5 + 45 * i)), .375 * math.sin(math.radians(22.5 + 45 * i))) for i in range(8)]
    senal("RO-050", "powell", 303.2, -9.4, 2.25, .693, .693, "O", lambda l, w, h: (
        l.poli([(w / 2 + x * .9, h / 2 - y * .9) for x, y in oct_], "#9b1c31"),
        l.texto(w / 2, h / 2, "STOP", "cond", h * .3, "#f0ede6", ancho=w * .7)), "#f0ede6", forma=oct_)
    senal("RO-050", "powell", 303.2, -9.4, 1.68, .6, .34, "O", texto_senal(
        [("CABLE CARS", .3), ("EXCEPTED", .72)], "cond", "#141414", [.28, .28], "#141414"), clave="excepted", con_poste=False)
    # carteles de la garita de señales (la garita la hace el mobiliario)
    for i, s_, t_, h_, w_, a_, fondo, dib in (
        ("RO-043", 296.0, -9.9, 2.9, .28, .55, "#d9a514", texto_senal([("SIGNALS", .15), ("GOVERN", .37), ("CABLE CARS", .62), ("ONLY", .84)], "cond", "#111111", [.13, .13, .12, .13], "#111111")),
        ("RO-047", 299.6, -9.85, 1.6, .5, .32, "#5a1a22", lambda l, w, h: (
            l.linea([(w * (.5 + .3 * math.cos(a) * (1 - a / 14)), h * (.5 + .36 * math.sin(a) * (1 - a / 14))) for a in np.linspace(.6, 7.6, 40)], "#c9c9b8", .03),
            l.linea([(w * .2, h * .84), (w * .42, h * .62)], "#c9c9b8", .03), l.linea([(w * .8, h * .84), (w * .58, h * .62)], "#c9c9b8", .03))),
        ("RO-048", 299.2, -10.55, 1.75, .8, .7, "#141414", lambda l, w, h: (
            cajon_letras([("CABLE CAR", .2), ("SIGNAL", .48), ("ONLY", .74)], "condn", "#e6dfc4", [.19, .19, .19])(l, w, h),
            l.linea([(w * .28, h * .9), (w * .72, h * .9)], "#e6dfc4", .02))),
        ("RO-049", 300.3, -10.55, 2.45, .8, .5, "#d8d4c4", lambda l, w, h: (
            l.elipse(w * .28, h * .45, .1, color="#3c3a34"), l.rect(w * .2, h * .55, w * .37, h * .85, "#3c3a34"),
            [l.rect(w * .48, h * y, w * .9, h * y + h * .06, "#6b685f") for y in (.2, .36, .52, .68)]))):
        if i == "RO-043":      # sobre el paño norte de la garita de mobiliario (centro 300.9, -10.4; apotema 1.0)
            senal(i, "powell", 300.9, -9.385, 2.62, w_, a_, "N", dib, fondo, con_poste=False)
        elif i == "RO-049":    # en la ventana del paño oeste
            senal(i, "powell", 299.93, -10.4, 1.84, .55, .4, "O", dib, fondo, con_poste=False)
        else:
            senal(i, "powell", s_, t_, h_, w_, a_, "N", dib, fondo, con_poste=False)
    for i, s_, t_, mira, h_, verde in (("RO-044", 296.6, -9.0, "O", 2.8, False), ("RO-095", 589.0, 11.5, "O", 2.8, True)):
        m = puesto(i, "powell" if s_ < 450 else "grant")
        z = suelo(s_, t_)
        mk = Marco(P(s_, t_, z + h_), DIR[mira])
        caja(m, mk.p(0, 0, -.02), mk.r * .25, mk.u * .26, mk.n * .11, "#1c261f" if verde else "#141414", det=2)

        def dw(l, w, h):
            cajon_letras([("DON'T", .3), ("WALK", .72)], "cond", "#c4562c" if verde else "#d9d7cf", [.3, .3])(l, w, h)
        k = panel("dontwalk" + i, .44, .46, "#17120e", dw, ppm=380, fuerza=.4, oxido=False)
        placa(m, mk, rectang(-.22, -.23, .22, .23), .0, k, None, z=.093)
        for y in (.24, -.01):
            tubo(m, [mk.p(x * .26, y + .02 - abs(x) * .03, .1 + .09 * (1 - x * x)) for x in np.linspace(-1, 1, 7)], .012, "#1a1a18", det=0)
        tubo(m, [P(s_, t_, z - .02), mk.p(0, -.26, -.06)], .06, "#3d4a40" if verde else "#55584f", det=2)


def calle(i, zona, s, t, h, nombre, mira, num=None, chino=None):
    """Placa de nombre de calle, de dos caras, en su poste."""
    m = puesto(i, zona)
    z = suelo(s, t)
    w, a = .92, .24 if not chino else .42

    def d(l, w, h):
        l.rect(.012, .012, w - .012, h - .012, borde="#141414", g=.012, r=.03)
        if chino:
            l.texto(w * .5, h * .3, nombre, "cond", h * .28, "#141414")
            l.texto(w * .5, h * .72, chino, "chinan", h * .34, "#141414", esp=.06)
        elif num:
            l.texto(w * .5, h * .26, num, "cond", h * .18, "#141414")
            l.texto(w * .5, h * .67, nombre, "cond", h * .4, "#141414", ancho=w * .84, esp=0)
        else:
            l.texto(w * .5, h * .5, nombre, "cond", h * .55, "#141414", ancho=w * .9)
    k = panel(i + "_calle", w, a, "#eeece4", d, ppm=420, fuerza=.45, chorretones=False)
    mk = Marco(P(s, t, z + h), DIR[mira])
    rotulo(m, mk, w, a, k, grosor=.025, canto="#2a2a28")
    tubo(m, [P(s, t, z - .02), mk.p(0, -a / 2)], .035, "#6d706b", det=2)


def newspaper(m, s, t, color, giro_n):
    z = suelo(s, t)
    mk = Marco(P(s, t, z), giro_n)
    claro = {"#c8321e": "#d9503a", "#24406e": "#35558a", "#e0b21c": "#ecc53c", "#d9d6cc": "#e6e3da", "#2c5a8a": "#3f6f9e"}.get(color, color)
    for x in (-.17, .17):
        for zz in (-.13, .13):
            tubo(m, [mk.p(x, -.02, zz), mk.p(x, .42, zz)], .022, "#2c2c2a", lados=4, det=1)
    caja(m, mk.p(0, .78, 0), mk.r * .24, mk.u * .37, mk.n * .2, color, det=2)
    caja(m, mk.p(0, 1.17, 0), mk.r * .25, mk.u * .035, mk.n * .21, claro, det=1)
    k = panel(f"prensa{int(abs(s * 7 + t)) % 5}", .36, .40, "#cfccc0", lambda l, w, h: (
        l.rect(w * .06, h * .06, w * .94, h * .2, "#1d1c1a"),
        [l.rect(w * .08, h * y, w * .5, h * y + h * .035, "#77736a") for y in np.arange(.28, .92, .08)],
        l.rect(w * .55, h * .3, w * .92, h * .6, "#8c887d")), ppm=260, oxido=False, fuerza=.5)
    placa(m, mk, rectang(-.18, .62, .18, 1.02), .0, k, None, z=.203)
    cinta(m, mk, [(-.2, .60), (.2, .60), (.2, 1.04), (-.2, 1.04), (-.2, .60)], .025, .2, .222, "#b9b6ac", det=0)
    caja(m, mk.p(.0, .53, .22), mk.r * .09, mk.u * .012, mk.n * .02, "#b9b6ac", det=0)


def prensa():
    m = puesto("RO-030", "powell")
    for k, c in enumerate(("#c8321e", "#c8321e", "#d9d6cc")):
        newspaper(m, 281.2 + k * .62, 10.8, c, -NV)
    # buzón azul
    s, t = 283.4, 10.8
    z = suelo(s, t)
    mk = Marco(P(s, t, z), -NV)
    perfil = [(-.29, .28), (.29, .28), (.29, 1.0)] + [(.29 * math.cos(a), 1.0 + .26 * math.sin(a)) for a in np.linspace(.25, math.pi - .25, 9)] + [(-.29, 1.0)]
    liso(m, mk, perfil, .52, "#24406e")
    for x in (-.24, .24):
        for zz in (-.2, .2):
            tubo(m, [mk.p(x, -.02, zz), mk.p(x, .3, zz)], .03, "#1c3052", lados=4, det=1)
    caja(m, mk.p(0, 1.0, .27), mk.r * .2, mk.u * .03, mk.n * .02, "#1c3052", det=0)
    m = puesto("RO-036", "powell")
    for k, c in enumerate(("#d9d6cc", "#2c5a8a", "#d9d6cc", "#c8321e")):
        newspaper(m, 286.6 + k * .62, -10.4, c, NV)
    m = puesto("RO-080", "grant")
    for k, c in enumerate(("#e0b21c", "#e0b21c", "#c8321e")):
        newspaper(m, 585.0 + k * .62, 11.0, c, -NV)


def calle_alta():
    """Powell-Stockton, Stockton y Grant."""
    m = puesto("RO-062", "powell")
    s = 360.9
    tw = fach_t(s, -1, -13.0)
    z = suelo(s, -11)

    def op(l, w, h):
        l.texto(w / 2, h * .2, "OPEN", "negra", h * .27, "#c0392b")
        cajon_letras([("SAN FRANCISCO", .46), ("RESIDENCE CLUB", .61), ("ROOMS · MEALS", .73)], "cond", "#161616", [.095, .095, .065])(l, w, h)
        l.texto(w / 2, h * .88, "Ph. 999-0000", "cond", h * .11, "#c0392b")
    k = panel("residence", 2.2, 1.4, "#e9e6da", op, ppm=250, oxido=False)
    mk = Marco(P(s, tw + .75, z + 8.6), NV, giro=math.radians(1.5))
    rotulo(m, mk, 2.2, 1.4, k, grosor=.015, canto="#c9c5b8")
    for x in (-1.05, 1.05):
        barra(m, mk.p(x, .68), P(s, tw, z + 9.9) + U * (-x), .008)
        barra(m, mk.p(x, -.68), P(s, tw, z + 7.8) + U * (-x), .008)
    # plataforma y barandilla de la escalera de incendios
    caja(m, P(s, tw + .36, z + 7.9), U * 1.4, NV * .36, ARRIBA * .025, "#2e2c29", det=2)
    for h in (8.9, 9.35):
        barra(m, P(s - 1.4, tw + .72, z + h), P(s + 1.4, tw + .72, z + h), .018, "#2e2c29")
    for ds in np.linspace(-1.4, 1.4, 9):
        barra(m, P(s + ds, tw + .72, z + 7.9), P(s + ds, tw + .72, z + 9.35), .012, "#2e2c29", det=0)

    m = puesto("RO-063", "powell")
    tw = fach_t(370, 1, 12.0)
    k = panel("ovalo", .8, 1.4, "#111111", lambda l, w, h: (
        l.elipse(w / 2, h * .46, w * .38, h * .3, color="#f2f2ee"),
        [l.rect(w * .26, h * y, w * .74, h * y + h * .022, "#4a4a46") for y in (.38, .45, .52)],
        l.poli([(w * .3, h * .83), (w * .5, h * .76), (w * .7, h * .83), (w * .5, h * .9)], "#f2f2ee")), ppm=300)
    rotulo(m, Marco(P(370, tw - .07, suelo(370, 11) + 2.5), -NV), .8, 1.4, k, grosor=.08)

    # Cogswell College, testero oeste de 600 Stockton
    m = puesto("RO-064", "grant")
    s = fach_s(-12.4, 456.0, 9)
    z = suelo(s - 2, -11.5)
    mk = Marco(P(s, -12.4, z), -U)

    def cog(l, w, h):
        col = "#3b3a38"
        for i, c in enumerate("COGSWELL"):
            l.texto(w / 2, .55 + i * 1.3, c, "romanan", .95, col)
        l.texto(w / 2, 11.35, "COLLEGE", "romanan", .26, col, ancho=w * .96)
        l.texto(w / 2, 11.9, "Est 1887", "romanan", .24, col, ancho=w * .8)
    k = panel("cogswell", 1.5, 12.3, None, cog, ppm=110, recorte=True, oxido=False, fuerza=.45, chorretones=False)
    calco(m, Marco(mk.p(0, 8.2), -U), 1.5, 12.3, k, z=.04)

    # Blue Shield
    m = puesto("RO-065", "grant", False)
    s = 517.0
    tw = fach_t(s, 1, 13.8)
    z = suelo(s, 11)

    def bs(l, w, h):
        l.poli([(w * .12, .25), (w * .5, .62), (w * .88, .25), (w * .88, .95), (w * .5, 1.45), (w * .12, .95)], "#22406e")
        for i, c in enumerate("BLUESHIELD"):
            y = 1.95 + i * .76 + (.25 if i >= 4 else 0)
            l.texto(w / 2, y, c, "futura", .55, "#20335a")
    k = panel("blueshield", .9, 10.0, "#e6e4da", bs, ppm=150)
    mk = Marco(P(s, tw - .7, z + 13.0), -U)
    rotulo(m, mk, .9, 10.0, k, grosor=.22, canto="#4b5a74")
    for dy in (4.6, 1.5, -1.5, -4.6):
        barra(m, mk.p(-.45, dy), P(s, tw, z + 13 + dy), .035)

    senal("RO-066", "grant", 530, 10.0, 2.8, .6, .9, "O", texto_senal(
        [("TOW AWAY", .15), ("ZONE", .31), ("NO STOPPING", .55), ("7 TO 9 A.M.", .74), ("4 TO 6 P.M.", .88)], "cond", "#8e1f22", [.11, .11, .09, .08, .08], "#8e1f22"))
    for i, s, h, a in (("RO-067", 531.0, 4.3, 1.0), ("RO-069", 544.0, 3.8, 1.0)):
        m = puesto(i, "grant")
        tw = fach_t(s, -1, -11.0, 9)
        z = suelo(s, -10)
        k = panel(i, a, a, "#e9e7e2", lambda l, w, h: (
            l.rect(.04, .04, w - .04, h - .04, borde="#8b8a86", g=.035),
            [l.rect(w * .2, h * y, w * (.2 + an), h * y + h * .05, "#a9a7a0") for y, an in ((.3, .6), (.46, .45), (.62, .55))]), ppm=200, fuerza=.8)
        mk = Marco(P(s, tw + .65, z + h), -U)
        rotulo(m, mk, a, a, k, grosor=.1, canto="#8b8a86")
        barra(m, mk.p(a / 2, .3), P(s, tw, z + h + .3), .022)
        barra(m, mk.p(a / 2, -.3), P(s, tw, z + h - .3), .022)

    # medianera del Sing Fat
    m = puesto("RO-070", "grant")
    s = fach_s(-19.0, 546.0, 8)
    z = suelo(s - 2, -11)

    def sf(l, w, h):
        # panel pintado con remate recortado; arriba casi borrado
        perfil = [(.12, .62), (.55, .62), (.8, .38), (1.45, .34), (w / 2, .1), (w - 1.45, .34), (w - .8, .38), (w - .55, .62), (w - .12, .62),
                  (w - .12, h - .12), (.12, h - .12), (.12, .62)]
        l.linea(perfil, "#8d8270", .07)
        l.linea([(x * .93 + w * .035, y * .93 + h * .045) for x, y in perfil], "#6f6556", .03)
        l.texto(w * .5, h * .24, "SING FAT CO.", "condn", h * .10, "#6a5348", ancho=w * .7)
        l.texto(w * .5, h * .37, "ORIENTAL BAZAAR", "condn", h * .07, "#61493f", ancho=w * .66)
        l.texto(w * .5, h * .54, "BRANCH", "romanan", h * .14, "#c9c0aa", ancho=w * .72)
        l.texto(w * .5, h * .72, "550", "romanan", h * .17, "#c9c0aa", ancho=w * .5)
        r = random.Random(550)
        x = w * .18
        while x < w * .8:
            an = r.uniform(.07, .2)
            l.linea([(x, h * .865), (x + an, h * .865 + r.uniform(-.03, .03))], "#958a76", .075)
            x += an + .09
    k = panel("singfat", 4.2, 4.2, "#4a342c", sf, ppm=130, oxido=False, fuerza=1.7)
    mk = Marco(P(s - .04, -17.6, min(z + 12.0, techo(s + 1.5, -19.5, z + 16) - 2.4)), -U)
    placa(m, mk, rectang(-2.1, -2.1, 2.1, 2.1), .0, k, None)

    # Yamato: dos banderolas naranjas iguales, con travesaño de torii (Tim Welsh, 1983)
    def ya(l, w, h):
        for k_ in range(5):
            a = math.radians(90 + 72 * k_)
            l.elipse(w * .5 + .065 * math.cos(a), h * .14 - .065 * math.sin(a), .045, color="#2a140c")
        l.elipse(w * .5, h * .14, .022, color="#e8641c")
        l.texto(w / 2, h * .40, "yamato", "negra", h * .21, "#141210", ancho=w * .80, borde="#141210", g=.01)
        cajon_letras([("JAPANESE", .60), ("RESTAURANT", .71)], "arial", "#141210", [.075, .075])(l, w, h)
        l.texto(w / 2, h * .86, "& Sushi Bar", "pincel", h * .115, "#141210", ancho=w * .66)
    k = panel("yamato", 1.4, 1.4, "#e8641c", ya, ppm=300)
    for i, s in (("RO-071", 548.0), ("NU-010", 563.0)):
        m = puesto(i, "grant")
        tw = fach_t(s, -1, -11.2)
        t = -10.55
        z = suelo(s, t)
        mk = Marco(P(s, t, z + 4.3), -U)
        trap = [(-.72, -.7), (.72, -.7), (.6, .7), (-.6, .7)]
        for cara_mk in (mk, Marco(P(s, t, z + 4.3), U)):
            placa(m, cara_mk, trap, .0, k, None, caja=(-.72, -.7, .72, .7), z=.062)
        liso(m, mk, trap, .11, "#b9491a")
        for y, an in ((.8, .76), (.97, .9)):
            caja(m, mk.p(0, y), mk.r * an, mk.u * .05, mk.n * .09, "#7a2a18", det=2)
        for x in (-.42, .42):
            caja(m, mk.p(x, .86), mk.r * .035, mk.u * .17, mk.n * .05, "#7a2a18", det=1)
        muro = P(s, tw, z + 4.3)
        lado = 1 if np.dot(muro - mk.o, mk.r) > 0 else -1
        barra(m, mk.p(lado * .7, .8), muro + ARRIBA * 1.0, .03)
        barra(m, mk.p(lado * .7, -.6), muro - ARRIBA * .6, .022)

    m = puesto("RO-073", "grant")
    tw = fach_t(558, -1, -9.2)
    z = suelo(558, -8.8)
    a = [P(556, tw, z + 3.35), P(560, tw, z + 3.35), P(560, tw + .9, z + 2.85), P(556, tw + .9, z + 2.85)]
    if np.cross(a[1] - a[0], a[3] - a[0])[2] < 0:
        a = a[::-1]
    m.quad("carteles_pintura", a, color=lineal("#eee6d2"))
    m.quad("carteles_pintura", [p - np.array([0, 0, .02]) for p in a[::-1]], color=lineal("#bdb6a2"), det=1)
    liso(m, Marco(P(558, tw + .9, z + 2.76), NV), rectang(-2, -.09, 2, .09), .02, "#e3dbc4")
    for s_ in (556, 560):
        barra(m, P(s_, tw, z + 2.6), P(s_, tw + .88, z + 2.85), .018)


def sinograma_gesto(l, cx, cy, a, color, sem):
    """Trazos de pincel que no dicen nada: para banderolas cuyo texto no se lee."""
    r = random.Random(sem)
    for _ in range(3):
        y = cy - a * .4 + r.random() * a * .8
        l.linea([(cx - a * r.uniform(.15, .42), y + .01), (cx + a * r.uniform(.15, .42), y - .01)], color, a * .085)
    for _ in range(2):
        x = cx + r.uniform(-.3, .3) * a
        l.linea([(x, cy - a * r.uniform(.15, .45)), (x + r.uniform(-.08, .08) * a, cy + a * r.uniform(.1, .45))], color, a * .085)
    l.linea([(cx - a * .1, cy + a * .05), (cx - a * .4, cy + a * .42)], color, a * .07)
    l.linea([(cx + a * .05, cy + a * .05), (cx + a * .42, cy + a * .4)], color, a * .09)


def bombillas(m, marco, w, h, z, paso=.2):
    pts = [(x, y) for x in np.arange(-w / 2 + .05, w / 2 - .04, paso) for y in (-h / 2 + .05, h / 2 - .05)]
    pts += [(x, y) for y in np.arange(-h / 2 + .25, h / 2 - .2, paso) for x in (-w / 2 + .05, w / 2 - .05)]
    for x, y in pts:
        tubo(m, [marco.p(x, y, z), marco.p(x, y, z + .045)], .03, "#ece0b4", mat="carteles_vidrio", lados=4, det=0)


def banderola(i, zona, s, t, zc, w, h, mira, clave, fondo, dibujo, muro, antes=False, ppm=220, canto="#3a3430", tubos=True):
    """Banderola de dos caras; «muro» es el punto de anclaje (s, t) en la fachada."""
    m = puesto(i, zona, antes)
    k = panel(clave, w, h, fondo, dibujo, ppm=ppm)
    n = DIR[mira]
    mk = Marco(P(s, t, zc), n)
    rotulo(m, mk, w, h, k, grosor=.2, canto=canto)
    ancla = P(muro[0], muro[1], zc)
    lado = 1 if np.dot(ancla - mk.o, mk.r) > 0 else -1
    for dy in (h * .42, -h * .42):
        barra(m, mk.p(lado * w / 2, dy), ancla + ARRIBA * dy, .03)
    barra(m, mk.p(-lado * w * .3, h / 2), ancla + ARRIBA * (h / 2 + .9), .012)
    if tubos:
        for cara in (mk, Marco(P(s, t, zc), -n)):
            neon(m, cara, [(-w / 2 + .06, -h / 2 + .06), (-w / 2 + .06, h / 2 - .06), (w / 2 - .06, h / 2 - .06), (w / 2 - .06, -h / 2 + .06), (-w / 2 + .06, -h / 2 + .06)], .13)
    return m, mk


def vertical_tx(palabras, fnt, color, margen=.25, hueco=.6):
    def f(l, w, h):
        letras = []
        for p in palabras:
            letras += list(p) + [None]
        letras.pop()
        u = (h - 2 * margen) / sum(1 if c else hueco for c in letras)
        y = margen
        for c in letras:
            if c:
                l.texto(w / 2, y + u / 2, c, fnt, min(u * .72, w * .8), color)
                y += u
            else:
                y += u * hueco
    return f


def grant():
    # toldo largo de Cathay House (1966-1972) y el faldón de 1983
    def toldo(i, zona, s0, s1, h0, h1, vuelo, clave, dibujo, antes=False, ppm=200, color="#a3252a"):
        m = puesto(i, zona, antes)
        tw_ = fach_t((s0 + s1) / 2, 1, 12.0)
        z = suelo((s0 + s1) / 2, tw_ - .8)
        w = s1 - s0
        k = panel(clave, w, .55, color, dibujo, ppm=ppm, oxido=False)
        q = [P(s0, tw_ - vuelo, z + h0 + .45), P(s1, tw_ - vuelo, z + h0 + .45), P(s1, tw_, z + h1 + .45), P(s0, tw_, z + h1 + .45)]
        m.quad("carteles_pintura", q, color=lineal(color))
        m.quad("carteles_pintura", [p - np.array([0, 0, .03]) for p in q[::-1]], color=lineal("#6e1c1f"), det=1)
        mk = Marco(P((s0 + s1) / 2, tw_ - vuelo, z + h0 + .18), -NV)
        cont = [(-w / 2, .27)]
        n = int(w / .35)
        cont += [(-w / 2, -.2)]
        for j in range(n):
            x = -w / 2 + w * j / n
            cont += [(x + w / n * .25, -.27), (x + w / n * .75, -.27), (x + w / n, -.2)]
        cont += [(w / 2, .27)]
        placa(m, mk, cont, .016, k, k, caja=(-w / 2, -.28, w / 2, .27), canto="#8a2024")
        for s_, nn in ((s0, -U), (s1, U)):
            tri = [P(s_, tw_, z + h1 + .45), P(s_, tw_ - vuelo, z + h0 + .45), P(s_, tw_, z + h0 + .45)]
            for t_ in (tri, tri[::-1]):
                m.tri("carteles_pintura", t_, color=lineal(color))
            barra(m, P(s_, tw_, z + h0 - .1), P(s_, tw_ - vuelo, z + h0 + .4), .018)
        return m

    def d74(l, w, h):
        # sello cuadrado con gesto de sinogramas (no se leen en la foto)
        l.rect(.1, .06, .55, .49, borde="#f2eee2", g=.025)
        for j, (x, y) in enumerate(((.22, .18), (.43, .18), (.22, .39), (.43, .39))):
            sinograma_gesto(l, x, y, .17, "#f2eee2", 30 + j)
        l.texto(w * .55, h * .36, "CATHAY HOUSE", "romanan", h * .46, "#f2eee2", ancho=w * .7)
        l.texto(w * .55, h * .78, "RESTAURANT · COCKTAILS", "arial", h * .2, "#f2eee2", ancho=w * .62)
    toldo("RO-074", "grant", 558.0, 569.5, 4.1, 5.45, 1.5, "toldo_cathay", d74)

    def d76(l, w, h):
        l.elipse(w / 2, h * .28, h * .2, borde="#efe6c8", g=.02)
        sinograma_gesto(l, w / 2, h * .28, h * .26, "#efe6c8", 76)
        l.texto(w / 2, h * .72, "CATHAY HOUSE", "romanan", h * .3, "#efe6c8", ancho=w * .9)
    m = toldo("RO-076", "grant", 570.0, 572.4, 2.65, 3.0, .5, "faldon_cathay", d76, ppm=300, color="#9e3428")

    m = puesto("RO-075", "grant")
    tw = fach_t(573, 1, 12.0)
    k = panel("curios", 4.0, .62, "#2f3d35", lambda l, w, h: (
        l.rect(.04, .04, w - .04, h - .04, borde="#b8993f", g=.016),
        l.texto(w / 2, h / 2, "ORIENTAL CURIOS.", "romanan", h * .46, "#d6b552", ancho=w * .9)), ppm=280, fuerza=.7)
    rotulo(m, Marco(P(573.8, tw - .08, suelo(573.8, 11) + 2.75), -NV), 4.0, .62, k, grosor=.07)
    m = puesto("RO-077", "grant")

    def cock(l, w, h):
        l.texto(w / 2, h / 2, "COCKTAILS", "cursiva", h * .48, "#b3242b", ancho=w * .9, borde="#b3242b", g=.008)
    k = panel("cocktails", 2.0, .6, "#eae7dc", cock, ppm=280)
    mk = Marco(P(574, tw - .1, suelo(574, 11) + 5.2), -NV)
    rotulo(m, mk, 2.0, .6, k, grosor=.14)
    neon(m, mk, [(-.9, -.22), (.9, -.22)], .1, "#e0b9b2")
    neon(m, mk, [(-.9, .23), (.9, .23)], .1, "#e0b9b2")

    z = suelo(576, 10.5)
    tw = fach_t(575, 1, 12.0)
    banderola("RO-085", "grant", 575.2, tw - .75, z + 8.0, 1.0, 7.5, "O", "cathay_v", "#e8dfc4",
              vertical_tx(["CATHAY", "HOUSE"], "condn", "#c0261c"), (575.2, tw), antes=True)

    def wax(l, w, h):
        l.rect(.05, .05, w - .05, h - .05, borde="#e8dfc4", g=.022)
        l.texto(w / 2, .36, "Chinatown", "comic", .2, "#f4efe4", ancho=w * .84)
        y = 1.02
        for i, c in enumerate("waxmuseum"):
            l.texto(w / 2 + (.02 if i % 2 else -.02), y, c, "comic", .46, "#f4efe4", ancho=.6 if c in "wm" else None, giro=(3, -4, 2)[i % 3])
            y += .59 + (.1 if i == 2 else 0)
    m = puesto("RO-078", "grant")
    k = panel("wax_v", .8, 6.5, "#c4201f", wax, ppm=220, fuerza=.8)
    mk = Marco(P(575.9, tw - .72, z + 7.75), -U)
    rotulo(m, mk, .8, 6.5, k, grosor=.5, canto="#a8915a")
    for cara in (mk, Marco(mk.o, U)):
        for y in np.arange(-3.18, 3.2, .26):
            for x in (-.4, .4):
                bombilla(m, cara, x, y, .26)
    muro = P(575.9, tw, z + 7.75)
    lado = 1 if np.dot(muro - mk.o, mk.r) > 0 else -1
    for dy in (2.8, 0, -2.8):
        barra(m, mk.p(lado * .4, dy), muro + ARRIBA * dy, .035)

    # banderolas que sobresalen de la fachada de Grant (plano este-oeste)
    se = fach_s(22.0, 577.0, 5)
    banderola("RO-084", "grant", se + .65, 22.0, suelo(se + 1, 22) + 8.0, .85, 6.0, "S", "singchong_v", "#e8e3d2",
              vertical_tx(["SING", "CHONG"], "condn", "#1c1a16"), (se, 22.0), antes=True)
    def china(l, w, h):
        for j in range(4):
            sinograma_gesto(l, w / 2, .55 + j * (h - .7) / 4, w * .8, "#f0ece0", 910 + j)
    so = fach_s(80.0, 586.0, 8)
    banderola("RO-091", "grant", so - .6, 80.0, suelo(so - 1, 80) + 5.0, .8, 4.0, "S", "china_v", "#b0201c", china, (so, 80.0))

    so = fach_s(70.0, 588.0, 8)
    banderola("RO-092", "grant", so - 1.35, 70.0, suelo(so - 1, 70) + 3.5, 2.5, 1.0, "S", "artgoods", "#e8e6dd",
              cajon_letras([("ART GOODS", .5)], "condn", "#20201e", [.55]), (so, 70.0), tubos=False, ppm=260)
    so = fach_s(57.0, 588.0, 8)
    banderola("RO-093", "grant", so - .95, 57.0, suelo(so - 1, 57) + 3.1, 1.6, .8, "S", "paulist", "#141414",
              cajon_letras([("PAULIST LIBRARY", .34), ("CATHOLIC INFORMATION", .7)], "condn", "#ece9e0", [.24, .16]), (so, 57.0), tubos=False, ppm=320)
    so = fach_s(26.0, 588.0, 6)

    def center(l, w, h):
        l.rect(.03, .03, w - .03, h - .03, borde="#c8a24a", g=.016)
        cajon_letras([("St. Mary's", .34), ("CENTER", .72)], "romanan", "#d9b45c", [.3, .24])(l, w, h)
    m, mk = banderola("RO-094", "grant", so - .75, 26.0, suelo(so - 1, 26) + 3.0, 1.2, .8, "S", "stmarys_center", "#6b3f22", center, (so, 26.0), tubos=False, ppm=360)
    for cara in (mk, Marco(mk.o, NV)):
        liso(m, cara, circulo(0, .58, .19, 20), .05, "#d9ab2a", z=.0)

    banderola("RO-079", "grant", se_(34.0) + 1.35, 34.0, suelo(se_(34.0) + 1, 34) + 3.3, 2.5, 1.2, "S", "imperial", "#1c1a20",
              cajon_letras([("IMPERIAL", .24), ("JEWELRY", .55), ("ART GOODS", .83)], "futura", "#e9d9d4", [.27, .22, .16]), (se_(34.0), 34.0), ppm=280)

    # marquesina del museo de cera, sobre la fachada de Grant: letras hechas de bombillas
    m = puesto("RO-081", "grant")
    se = fach_s(21.0, 577.0, 5)
    z = suelo(se + 1.5, 21)
    mk = Marco(P(se + .3, 21.6, z + 3.2), U)

    def cwm(l, w, h):
        l.rect(.03, .03, w - .03, h - .03, borde="#c9a23c", g=.05)
        l.texto(w / 2, h / 2, "ChinatOwn wax museum", "comic", h * .50, "#f0d79a", ancho=w * .92, borde="#6e1210", g=.05)
    k = panel("chinatown_wax", 12.8, 1.15, "#b01c22", cwm, ppm=130, fuerza=.7)
    rotulo(m, mk, 12.8, 1.15, k, grosor=.5, canto="#7a1418")
    for x in np.arange(-6.3, 6.35, .2):
        for y in (.54, -.54):
            bombilla(m, mk, x, y, .25, .034)
    for y in np.arange(-.34, .4, .2):
        for x in (-6.33, 6.33):
            bombilla(m, mk, x, y, .25, .034)
    letras_bombillas(m, mk, 12.8, 1.15, "ChinatOwn wax museum", "comic", 1.15 * .50, 12.8 * .92, .262, .085)
    # portadas del bajo perfiladas con bombillas y cartelas sobre la puerta
    cartel = panel("cera_lamina", .75, 1.0, "#d9d2bc", lambda l, w, h: (
        l.elipse(w / 2, h * .36, .17, .2, color="#a8782e"), l.elipse(w / 2, h * .2, .08, .08, color="#3a2a14"),
        [l.rect(w * .15, h * y, w * .85, h * y + .035, "#5a4a38") for y in (.68, .76, .84)]), ppm=200, fuerza=.9)
    for j, t_ in enumerate((17.0, 20.2, 23.4, 26.6)):
        mc = Marco(P(se + .04, t_, suelo(se + 1.5, t_) + 1.75), U)
        rotulo(m, mc, .75, 1.0, cartel, grosor=.05, canto="#4a3a22", det=1)
    for t_ in (18.6, 24.9):
        mc = Marco(P(se + .05, t_, suelo(se + 1.5, t_)), U)
        for x0, x1 in ((-1.05, -.15), (.15, 1.05)):
            pts = [(x0, y) for y in np.arange(.5, 2.5, .2)] + [(x, 2.5) for x in np.arange(x0, x1, .2)] + [(x1, y) for y in np.arange(.5, 2.55, .2)]
            for x, y in pts:
                bombilla(m, mc, x, y, .02, .028)

    # pilastra con la tira china, panel de la langosta, expositores, placas
    m = puesto("RO-082", "grant")
    se = fach_s(14.4, 577.0, 5)

    def tira(l, w, h):
        for j, c in enumerate("華際人文"):
            l.texto(w / 2, .35 + j * .6, c, "chinan", w * .68, "#e0ac44")
    k = panel("tira_china", .5, 2.6, "#c8231e", tira, ppm=400)
    rotulo(m, Marco(P(se + .05, 14.4, suelo(se + 1, 14.4) + 1.5), U), .5, 2.2, k, grosor=.05)
    m = puesto("RO-083", "grant")
    tw = fach_t(575.8, 1, 12.0)

    def lang(l, w, h):
        r = "#d9481f"
        cx = w / 2
        for j in range(5):
            l.elipse(cx, h * (.45 + j * .09), w * (.14 - j * .016), h * .06, color=r)
        l.elipse(cx, h * .36, w * .17, h * .13, color=r)
        l.poli([(cx - w * .18, h * .94), (cx, h * .84), (cx + w * .18, h * .94), (cx, h * .9)], r)
        for sg in (-1, 1):
            l.linea([(cx + sg * w * .14, h * .36), (cx + sg * w * .34, h * .3), (cx + sg * w * .28, h * .18)], r, .06)
            l.elipse(cx + sg * w * .28, h * .15, w * .11, h * .1, color=r)
            l.linea([(cx + sg * w * .28, h * .05), (cx + sg * w * .24, h * .15)], "#14223a", .035)
            l.linea([(cx + sg * w * .05, h * .24), (cx + sg * w * .2, h * .04)], r, .014)
            for j in range(4):
                l.linea([(cx + sg * w * .1, h * (.42 + j * .07)), (cx + sg * w * .3, h * (.48 + j * .09))], r, .025)
    k = panel("langosta", 1.1, 1.3, "#14223a", lang, ppm=300)
    tc = fach_t(573.0, 1, 13.7)
    lm = Marco(P(574.1, tc - .17, suelo(575.1, 11) + 2.72), -NV)
    rotulo(m, lm, 1.1, 1.15, k, grosor=.3, canto="#3a2a14")
    bombillas(m, lm, 1.1, 1.15, .16)
    le = Marco(P(fach_s(14.4, 577.0, 5) + .3, 14.5, suelo(576.5, 14.5) + 3.2), U)
    rotulo(m, le, 1.1, 1.15, k, grosor=.3, canto="#3a2a14")
    bombillas(m, le, 1.1, 1.15, .16)
    m = puesto("NU-004", "grant")

    def wm(l, w, h):
        l.texto(w / 2, h / 2, "wax museum", "comic", h * .56, "#f4efe4", ancho=w * .9, borde="#f4efe4", g=.01)
    k = panel("wax_h", 5.6, .95, "#a81c20", wm, ppm=170, fuerza=.7)
    mw = Marco(P(570.6, fach_t(569.0, 1, 13.4) - .2, suelo(571.6, 11) + 2.72), -NV)
    rotulo(m, mw, 5.6, .95, k, grosor=.34, canto="#6e1216")
    bombillas(m, mw, 5.6, .95, .18)
    m = puesto("RO-088", "grant")
    s, t = 576.3, 12.7                                # en la acera, junto a los expendedores; antes caían en la calzada de Grant
    z = suelo(s, t)
    for j, (ds, a, ancho) in enumerate(((0.0, 1.25, .5), (.0, .55, .7))):
        tt = t - j * .7
        pata = .28 if j else .0                          # el bajo es una caja de prensa sobre patas, con su ventanilla; el alto, un tablero
        caja(m, P(s, tt, z + (a + pata) / 2), U * ancho / 2, NV * .16, ARRIBA * (a - pata) / 2, "#d9d6cc")
        if pata:
            for sx in (-1, 1):
                caja(m, P(s + sx * (ancho / 2 - .05), tt, z + pata / 2), U * .02, NV * .12, ARRIBA * pata / 2, "#6d6a62", det=1)
        caja(m, P(s, tt, z + a * .68), U * ancho * .36, NV * .168, ARRIBA * a * .17, "#3b3d3c", det=1)
        caja(m, P(s, tt, z + a + .03), U * (ancho / 2 + .03), NV * .19, ARRIBA * .03, "#8d8a80", det=1)
    calle("RO-089", "grant", 578.4, 8.9, 3.9, "GRANT", "S", chino="都板街")
    calle("RO-090", "grant", 578.6, 8.6, 3.0, "CALIFORNIA", "O", num="600")
    m, mk = senal("RO-087", "grant", 577.4, 11.6, 2.5, .6, .8, "O", lambda l, w, h: (
        l.poli([(w / 2 + .2 * math.cos(math.radians(22.5 + 45 * i)), h * .62 + .2 * math.sin(math.radians(22.5 + 45 * i))) for i in range(8)], "#2b56a8"),
        cajon_letras([("NO", .12), ("LITTERING", .27)], "negra", "#141414", [.13, .12])(l, w, h),
        l.texto(w / 2, h * .62, "PLEASE", "negra", h * .07, "#f0ede6"), l.texto(w / 2, h * .9, "CITY ORDINANCE", "cond", h * .06, "#141414")))

    # emblema de la Sing Chong en los frentes altos
    m = puesto("RO-072", "grant")

    def dragones(l, w, h):
        c, oscuro, rojo = w / 2, "#2b221c", "#6e2a20"
        l.elipse(c, h / 2, w * .27, color=rojo, borde=oscuro, g=.09)
        for k in np.linspace(-.22, .22, 6):
            l.linea([(c + k * w, h * .5 - w * .2), (c + k * w, h * .5 + w * .2)], oscuro, .022)
            l.linea([(c - w * .2, h * .5 + k * w), (c + w * .2, h * .5 + k * w)], oscuro, .022)
        for sg in (-1, 1):
            pts = [(c + sg * w * (.37 + .035 * math.sin(a * 7)) * math.sin(a), h / 2 + h * (.37 + .035 * math.sin(a * 7)) * math.cos(a)) for a in np.linspace(.12, 2.6, 40)]
            for i in range(len(pts) - 1):
                l.linea(pts[i:i + 2], oscuro, .05 + .17 * math.sin(math.pi * (i + 4) / 46))
            for i in range(3, 37, 4):
                x, y = pts[i]
                l.linea([(x, y), (x + (x - c) * .22, y + (y - h / 2) * .22 - .05)], oscuro, .045)
            x, y = pts[-1]
            l.elipse(x, y, .17, .13, color=oscuro)
            l.linea([(x, y), (x - sg * .22, y + .08)], oscuro, .08)
            l.linea([(x, y - .05), (x + sg * .12, y - .24)], oscuro, .04)
    k = panel("dragones", 2.3, 2.2, None, dragones, ppm=130, recorte=True, oxido=False, fuerza=.6, chorretones=False)
    k2 = panel("trademark", 2.9, .55, None, lambda l, w, h: l.texto(w / 2, h / 2, "Trade Mark", "georgia", h * .66, "#2b221c", ancho=w * .95),
               ppm=130, recorte=True, oxido=False, fuerza=.4, chorretones=False)
    # recuadros que deja la pieza stockton_grant (singchong.py): cotas absolutas 45,8 (escudo) y 47,55 (letras)
    for s_ in (552.8, 573.2):
        mk = Marco(P(s_, fach_t(s_, 1, 13.6) - .06, 45.8), -NV)
        calco(m, mk, 1.95, 1.86, k, z=.02)
        if s_ > 560:
            calco(m, Marco(mk.p(0, 1.75), -NV), 2.9, .55, k2, z=.02)
    for t_ in (16.45, 29.5):
        mk = Marco(P(max(575.8, fach_s(t_, 576.0, 3)) + .06, t_, 45.8), U)
        calco(m, mk, 1.95, 1.86, k, z=.02)
        if t_ < 20:
            calco(m, Marco(mk.p(0, 1.75), U), 2.9, .55, k2, z=.02)

    # St. Mary's Old Cathedral
    m = puesto("RO-096", "grant")
    s, t = 592.0, 17.5
    tw = fach_t(s, 1, 21.1, 3)
    z = suelo(s, tw - .3)

    def tablon(l, w, h):
        l.rect(.05, .05, w - .05, h - .05, borde="#c29a40", g=.02)
        l.linea([(w / 2, h * .06), (w / 2, h * .2)], "#d9b45c", .035)
        l.linea([(w * .4, h * .1), (w * .6, h * .1)], "#d9b45c", .035)
        cajon_letras([("OLD ST. MARY'S CHURCH", .27), ("SUNDAY MASSES", .38), ("WEEKDAY MASSES", .62), ("CONFESSIONS", .82)],
                     "condn", "#ece9e0", [.04, .032, .032, .032])(l, w, h)
        for y in (.45, .51, .69, .75, .89):
            l.rect(w * .2, h * y, w * .8, h * y + .022, "#b5b1a4")
    k = panel("tablon_stm", 1.0, 1.6, "#17130f", tablon, ppm=300, fuerza=.5)
    rotulo(m, Marco(P(s, tw - .09, z + 1.7), -NV), 1.0, 1.6, k, grosor=.12, canto="#2a2118")
    tw = fach_t(601, 1, 17.8)
    z = suelo(601, tw - 3)
    for i, a, ancho, alto, lin, fondo, col in (
            ("RO-099", 14.0, 3.4, 1.1, [("SON OBSERVE THE TIME", .3), ("AND FLY FROM EVIL", .72)], "#121110", "#d9b45c"),
            ("RO-100", 6.2, 3.6, 1.0, [("HAIL, FULL OF GRACE,", .24), ("THE LORD IS WITH THEE", .53), ("(LUKE 1:28)", .82)], "#d8cfb8", "#3a332a")):
        m = puesto(i, "grant")
        k = panel(i, ancho, alto, fondo, cajon_letras(lin, "romanan", col, [.24, .24] if len(lin) == 2 else [.2, .2, .13]), ppm=200, oxido=False, fuerza=.5)
        # el reparto de la torre lo manda old_st_marys (placa_torre.json); las letras van 9 cm por delante de su plano
        pt = json.loads((RAIZ / "salida" / "old_st_marys" / "placa_torre.json").read_text(encoding="utf-8"))
        d_ = pt if i == "RO-099" else pt["lapida_hail"]
        n_ = vec(np.array(pt["normal"], float))
        rotulo(m, Marco(np.array(d_["centro"], float) + n_ * .09, n_), d_["ancho"] - .06, d_["alto"] - .04, k, grosor=.04, canto="#6d6454")


def se_(t):
    return fach_s(t, 577.0, 6)


def plaza():
    m = puesto("PZ-111", "plaza")
    s, t = 610.0, -11.4
    z = suelo(s, t)
    tubo(m, [P(s - .75, t, suelo(s - .75, t) - .02), P(s - .75, t, z + 3.1)], .06, "#45624A")
    tubo(m, [P(s - .75, t, z + 3.1), P(s - .75, t, z + 3.24)], .09, "#45624A", det=1)

    def d(l, w, h):
        l.rect(.03, .14, w - .03, h - .03, borde="#d9d6c8", g=.012)
        l.texto(w / 2, h * .48, "ST. MARY'S SQUARE", "romanan", h * .2, "#f0ede2", ancho=w * .88)
        l.texto(w / 2, h * .76, "San Francisco Recreation & Park Department", "romana", h * .1, "#e8e5da", ancho=w * .86)
    k = panel("stmarys_sq", 1.3, .72, "#2f4a35", d, ppm=420, fuerza=.6)
    mk = Marco(P(s + .02, t, z + 2.35), NV)
    ond = [(-.65, -.36), (.65, -.36), (.65, .24)] + [(.65 - 1.3 * j / 20, .24 + .12 * math.sin(math.pi * j / 20) + .03 * math.sin(math.pi * j / 4)) for j in range(1, 20)] + [(-.65, .24)]
    placa(m, mk, ond, .05, k, k, canto="#233a2a", caja=(-.65, -.36, .65, .40))
    brazo = P(s - .75, t, z + 2.9)
    tubo(m, [brazo, mk.p(-.55, .5), mk.p(.3, .5), mk.p(.55, .42)], .022, "#181816")
    for x in (-.4, .4):
        barra(m, mk.p(x, .5), mk.p(x, .3), .01, "#181816")
    tubo(m, [mk.p(-.65 - .1 + .28 * math.cos(a) * a / 6, .72 + .2 * math.sin(a) * a / 6) for a in np.linspace(.5, 6, 18)], .012, "#181816", det=0)

    m = puesto("PZ-110", "plaza")
    s = 640.0
    tw = fach_t(s, -1, -11.4, 4)

    def pk(l, w, h):
        l.texto(w / 2, h * .38, "PARKING", "negra", h * .44, "#3A1F1C", ancho=w * .84)
        l.texto(w / 2, h * .78, "ESCALATOR TO KEARNY STREET", "futuram", h * .14, "#3A1F1C", ancho=w * .86)
    k = panel("kearny_parking", 4.0, 1.0, "#EDEADF", pk, ppm=220, fuerza=.8)
    mk = Marco(P(s, tw + .08, suelo(s, -10) + 3.3), NV)
    rotulo(m, mk, 4.0, 1.0, k, grosor=.1)

    m = puesto("RO-101", "plaza")
    s, t = 611.0, -40.0
    k = panel("privado", 1.5, 1.0, "#6e2620", cajon_letras([("PRIVATE", .3), ("PARKING", .55), ("▪▪▪▪▪▪ ▪▪▪", .8)], "condn", "#e2d8c2", [.22, .22, .1]), ppm=200, fuerza=1.4, oxido=False)
    sw = fach_s(t, 606.0, 9)
    mk = Marco(P(sw + .05, t, suelo(sw + 1, t) + 9.0), U)
    placa(m, mk, rectang(-.75, -.5, .75, .5), .03, k, None, canto="#4a1a16")


def nuevos():
    """Los que no estaban en el inventario: fotos del usuario de agosto de 1979."""
    # esquina sureste de Grant
    so = fach_s(-12.0, 589.0, 9)
    tw = fach_t(so + 1.5, -1, -10.0, 4)
    z = suelo(so + .5, -9.5)
    m = puesto("NU-001", "plaza")

    def pk(l, w, h):
        l.rect(.03, .03, w - .03, h - .03, borde="#77736c", g=.02)
        v = "#2f7d4a"
        l.linea([(w * .90, h * .22), (w * .24, h * .60)], v, .11)
        l.poli([(w * .10, h * .69), (w * .28, h * .46), (w * .35, h * .69)], v)
        l.texto(w / 2, h * .34, "PARKING", "cond", h * .36, "#7a2620", ancho=w * .86, borde="#f1eee4", g=.012)
        l.texto(w / 2, h * .80, "ST. MARYS SQUARE GARAGE", "condn", h * .12, "#3a2a26", ancho=w * .9)
    k = panel("garaje_stm", 2.6, 1.75, "#ecE9df", pk, ppm=240, fuerza=.7)
    mk = Marco(P(so + .25, tw + 1.55, z + 7.2), -U)
    rotulo(m, mk, 2.6, 1.75, k, grosor=.34, canto="#d4d0c4")
    for dy in (.7, -.7):
        barra(m, mk.p(-1.3, dy), P(so + .25, tw, z + 7.2 + dy), .04)
    barra(m, mk.p(.8, .88), P(so + .25, tw, z + 9.4), .015)

    m = puesto("NU-002", "plaza")

    def cs(l, w, h):
        l.linea([(0, h - .06), (w, h - .06)], "#8a7a50", .03)
        l.texto(w / 2, h * .5, "CITY OF SHANGHAI", "romanan", h * .34, "#e9e6da", ancho=w * .86)
    k = panel("shanghai", 3.4, .6, "#241c1e", cs, ppm=240, oxido=False, fuerza=.6)
    y0 = z + 3.05
    q = [P(so + .3, tw + .75, y0 + .3), P(so + 3.7, tw + .75, y0 + .3), P(so + 3.7, tw, y0 + .95), P(so + .3, tw, y0 + .95)]
    if np.cross(q[1] - q[0], q[3] - q[0])[2] < 0:
        q = q[::-1]
    m.quad("carteles_pintura", q, color=lineal("#4a1f26"))
    m.quad("carteles_pintura", [p - np.array([0, 0, .02]) for p in q[::-1]], color=lineal("#2a1418"), det=1)
    placa(m, Marco(P(so + 2.0, tw + .75, y0), NV), rectang(-1.7, -.3, 1.7, .3), .015, k, None, canto="#241c1e")
    for s_ in (so + .35, so + 3.65):
        barra(m, P(s_, tw, y0 - .2), P(s_, tw + .72, y0 + .26), .018)

    m = puesto("NU-003", "plaza")

    def jj(l, w, h):
        l.rect(0, 0, w, h * .3, "#ece9e0")
        l.rect(0, h * .3, w, h * .72, "#e2bd2c")
        l.rect(0, h * .72, w, h, "#b7292a")
        l.texto(w / 2, h * .15, "FOR LEASE", "cond", h * .14, "#191919")
        l.texto(w / 2, h * .43, "JACK JAIR", "negra", h * .16, "#191919", ancho=w * .9)
        l.texto(w / 2, h * .62, "Realty", "cursiva", h * .13, "#191919")
        l.texto(w / 2, h * .86, "999-0000", "cond", h * .13, "#f4f1e8")
    k = panel("jackjair", .9, 1.0, "#ece9e0", jj, ppm=330, oxido=False, fuerza=.6)
    mk = Marco(P(so + 2.6, tw + .95, z + 5.5), NV)
    rotulo(m, mk, .9, 1.0, k, grosor=.02)
    for x in (-.42, .42):
        barra(m, mk.p(x, .5), P(so + 2.6 - x, tw, z + 6.2), .006)

    # banderas en astas inclinadas del Hartford, acera norte
    m = puesto("NU-005", "plaza")
    for k_, (s_, tx) in enumerate(((648.0, "bandera_eeuu"), (656.0, "bandera_cal"))):
        tw_ = fach_t(s_, 1, 13.0, 9)
        z_ = suelo(s_, 10)
        a = P(s_, tw_, z_ + 7.0)
        caja(m, a, U * .1, NV * .06, ARRIBA * .14, "#8d8d88", det=1)
        bandera(m, a, P(s_, tw_ - 2.4, z_ + 9.0), 2.0, 1.25, tx, k_ + 3)


def bombilla(m, marco, x, y, z, r=.03, color="#ffd27a", det=0):
    """Bombilla encendida: casquillo y ampolla en punta, con color por encima de 1."""
    c = lineal(color) * 2.4
    p = [marco.p(x - r, y, z), marco.p(x, y - r, z), marco.p(x + r, y, z), marco.p(x, y + r, z)]
    punta = marco.p(x, y, z + r * 1.3)
    for i in range(4):
        m.tri("carteles_vidrio", [p[i], p[(i + 1) % 4], punta], color=c, det=det)


def letras_bombillas(m, marco, w, h, texto, fnt, alto, ancho, z, paso):
    """Puntos de luz siguiendo el interior de las letras del panel."""
    ppm = 100
    lz = Lienzo(w, h, ppm)
    lz.texto(w / 2, h / 2, texto, fnt, alto, "#ffffff", ancho=ancho)
    a = np.asarray(lz.im)[..., 3] > 128
    # adelgazado sencillo: el centro del trazo
    for _ in range(2):
        a = a & np.roll(a, 1, 0) & np.roll(a, -1, 0) & np.roll(a, 1, 1) & np.roll(a, -1, 1)
    ys, xs = np.nonzero(a)
    puestos_ = []
    for i in np.random.default_rng(5).permutation(len(xs)):
        p = np.array([xs[i] / ppm, ys[i] / ppm])
        if all(abs(p[0] - q[0]) > paso or np.hypot(*(p - q)) > paso for q in puestos_):
            puestos_.append(p)
    for p in puestos_:
        bombilla(m, marco, p[0] - w / 2, h / 2 - p[1], z, .027)


def nuevos_v5():
    """Lo que faltaba tras repasar las fotos una a una (24/12/2026)."""
    # ---- patio de Mason del Mark Hopkins: banderas azul (monograma) y de California (sfm005-01294)
    def azul(l, w, h):
        l.elipse(w * .5, h * .42, h * .27, borde="#10253f", g=.05)
        l.texto(w * .5, h * .42, "MH", "romanan", h * .24, "#10253f")
        x = w * .16
        r = random.Random(3)
        while x < w * .84:
            an = r.uniform(.05, .12)
            l.linea([(x, h * .84), (x + an, h * .84)], "#d8e4ee", .05)
            x += an + .06
    ka = panel("bandera_mh", 2.2, 1.45, "#3f9ac4", azul, ppm=150, oxido=False, chorretones=False, fuerza=.4)
    kc, ku = "bandera_cal", "bandera_eeuu"
    for i, t, h_, tx, w_, a_ in (("SA-043", -28.0, 7.6, ka, 2.4, 1.5), ("SA-044", -33.0, 7.9, kc, 2.4, 1.5)):      # la de EE. UU. que asoma pequeña es la de California (RO-008)
        m = puesto(i, "mark")
        z = suelo(160.7, t)
        base, punta = P(160.7, t, z - .05), P(160.7, t, z + h_)
        bandera(m, base, punta, w_, a_, tx, int(-t), viento=NV)
        tubo(m, [punta, punta + ARRIBA * .07, punta + ARRIBA * .14], .08, "#d0a93c", lados=8, det=2)
        caja(m, P(160.7, t, z + .1), U * .14, NV * .14, ARRIBA * .12, "#b9b5a8", det=1)

    # ---- International Building, paño que mira a Kearny: el banco (Craig Sanders, 1979)
    m = puesto("NU-012", "plaza")
    s = 703.2

    def banco(l, w, h):
        br = "#2e2418"
        l.texto(w * .5, h * .2, "NG HING BANK LTD.", "romanan", h * .2, br, ancho=w * .93)
        l.texto(w * .68, h * .43, "SAN FRANCISCO AGENCY", "romanan", h * .1, br, ancho=w * .56)
        for j in range(5):
            sinograma_gesto(l, w * (.08 + j * .21), h * .76, h * .2, br, 700 + j)
    k = panel("banco", 3.0, .9, None, banco, ppm=260, recorte=True, oxido=False, fuerza=.5, chorretones=False)
    mk = Marco(P(s + .03, -17.0, suelo(s + 1, -17.0) + 2.5), U)
    for i, zz in enumerate((.012, .026)):
        calco(m, mk, 3.0, .9, k, z=zz, det=2 if i else 1)

    # ---- bandera PARKING volada sobre la acera sur (1983)
    m = puesto("NU-013", "plaza")
    s = 640.0
    tw = fach_t(s, -1, -10.9)
    z = suelo(s, -10.2)

    def pf(l, w, h):
        l.rect(.03, .03, w - .03, h - .03, borde="#2a2a28", g=.018)
        l.texto(w * .42, h * .5, "PARKING", "cond", h * .56, "#161616", ancho=w * .66)
        l.poli([(w * .80, h * .40), (w * .86, h * .40), (w * .86, h * .22), (w * .95, h * .5), (w * .86, h * .78), (w * .86, h * .60), (w * .80, h * .60)], "#161616")
    k = panel("parking_flecha", 1.8, .5, "#e9e7de", pf, ppm=300, fuerza=.8)
    mk = Marco(P(s, tw + .98, z + 4.0), -U)
    rotulo(m, mk, 1.8, .5, k, grosor=.09, canto="#8b8a86")
    muro = P(s, tw, z + 4.0)
    lado = 1 if np.dot(muro - mk.o, mk.r) > 0 else -1
    barra(m, mk.p(lado * .9, .18), muro + ARRIBA * .18, .025)
    barra(m, mk.p(-lado * .6, .25), muro + ARRIBA * .9, .01)

    # ---- Grant hacia el norte: FAR EAST / CUISINE / FOOD y «Far East Restaurant» (Craig Sanders, 1979)
    m = puesto("RO-086", "grant")
    se = fach_s(62.0, 577.0, 6)
    s = se + .75
    z = suelo(se + 1, 62)
    tw = (se, 62.0)

    def far(l, w, h):
        l.texto(w / 2, h / 2, "FAR EAST", "cond", h * .6, "#141414", ancho=w * .9)

    def cui(l, w, h):
        l.rect(.04, .04, w - .04, h - .04, borde="#b7231c", g=.02)
        vertical_tx(["CUISINE"], "cond", "#b7231c", margen=.18)(l, w, h)

    def food(l, w, h):
        cajon_letras([("CHINESE", .28), ("FOOD", .68)], "cond", "#b7231c", [.22, .38])(l, w, h)
    for clave, dib, an, al, zc in (("fareast_t", far, 1.25, .36, 7.95), ("fareast_v", cui, .62, 3.5, 5.95), ("fareast_f", food, 1.0, .65, 3.85)):
        k = panel(clave, an, al, "#ecebe2", dib, ppm=250)
        mk = Marco(P(s, 62.0, z + zc), -NV)
        for cara in (mk, Marco(mk.o, NV)):
            placa(m, cara, rectang(-an / 2, -al / 2, an / 2, al / 2), .0, k, None, z=.082)
        liso(m, mk, rectang(-an / 2 - .03, -al / 2 - .03, an / 2 + .03, al / 2 + .03), .15, "#2e5a44")
        if clave == "fareast_v":
            for cara in (mk, Marco(mk.o, NV)):
                neon(m, cara, [(-an / 2 + .05, -al / 2 + .05), (-an / 2 + .05, al / 2 - .05), (an / 2 - .05, al / 2 - .05), (an / 2 - .05, -al / 2 + .05)], .11, "#d9b4ac")
    for zc in (7.6, 4.3):
        barra(m, P(se, 62.0, z + zc), P(s - .3, 62.0, z + zc), .03)
    m = puesto("NU-014", "grant")

    def fer(l, w, h):
        l.texto(w * .5, h * .3, "Far East", "pincel", h * .34, "#141414", ancho=w * .7)
        l.texto(w * .5, h * .62, "RESTAURANT", "cond", h * .24, "#b7231c", ancho=w * .88)
        l.rect(0, h * .8, w, h, "#161616")
        for j in range(3):
            sinograma_gesto(l, w * (.3 + j * .2), h * .9, h * .15, "#ece9e0", 860 + j)
    k = panel("fareast_r", 1.7, 1.0, "#ecebe2", fer, ppm=240)
    se2 = fach_s(56.0, 577.0, 6)
    mk = Marco(P(se2 + 1.0, 56.0, suelo(se2 + 1, 56) + 3.7), -NV)
    for cara in (mk, Marco(mk.o, NV)):
        placa(m, cara, rectang(-.85, -.5, .85, .5), .0, k, None, z=.065)
    liso(m, mk, rectang(-.89, -.54, .89, .54), .12, "#3a3a36")
    for dy in (.35, -.35):
        barra(m, P(se2, 56.0, mk.o[2] + dy), mk.o - U * .85 + ARRIBA * dy, .025)

    # ---- «Jade …» con el sinograma 玉 en su cartela negra (Sing Chong, hacia 1980)
    m = puesto("NU-015", "grant")

    def jade(l, w, h):
        l.elipse(w / 2, h * .36, h * .25, borde="#c8a24a", g=.02)
        l.texto(w / 2, h * .36, "玉", "chinan", h * .28, "#d9b45c")
        l.texto(w * .34, h * .78, "Jade", "pincel", h * .17, "#e8eef2", ancho=w * .34)
        x, r = w * .56, random.Random(9)
        while x < w * .86:
            l.linea([(x, h * .8 + r.uniform(-.03, .03)), (x + .05, h * .74), (x + .09, h * .81)], "#b9c4cc", .022)
            x += .11
    k = panel("jade", 1.5, 1.7, "#16130f", jade, ppm=240, fuerza=.6)
    se3 = fach_s(40.0, 577.0, 6)
    rotulo(m, Marco(P(se3 + .12, 40.0, suelo(se3 + 1, 40) + 3.2), U), 1.5, 1.7, k, grosor=.12, canto="#2a2418")

    # ---- banderolas amarillas «SALE» en la acera este de Grant, pasada la iglesia (1979)
    m = puesto("NU-016", "grant")

    def sale(l, w, h):
        for y, an in ((.16, .7), (.3, .55)):
            l.linea([(w * (.5 - an / 2), h * y + .05), (w * (.5 + an / 2), h * y - .05)], "#8a1c14", .045)
        vertical_tx(["SALE"], "romanan", "#141210", margen=.2)(l, w, h - .0) if False else None
        for i, c in enumerate("SALE"):
            l.texto(w / 2, h * (.46 + i * .14), c, "romanan", h * .1, "#141210")
    k = panel("sale", .8, 2.6, "#edc21f", sale, ppm=200, fuerza=.8)
    for t in (78.0, 81.5, 85.0):
        so = fach_s(t, 587.0, 8)
        z = suelo(so - 1, t)
        mk = Marco(P(so - .55, t, z + 5.4), -NV)
        for cara in (mk, Marco(mk.o, NV)):
            placa(m, cara, rectang(-.4, -1.3, .4, 1.3), .0, k, None, z=.012)
        for y in (1.34, -1.34):
            barra(m, mk.p(-.45, y), P(so, t, z + 5.4 + y), .016)

    # ---- garita de Powell: el cartel de los años setenta (en 1981 ya no está)
    senal("NU-017", "powell", 299.93, -10.4, 2.98, .55, .4, "O", texto_senal(
        [("SIGNAL", .2), ("FOR", .38), ("CALIFORNIA ST.", .6), ("CABLE CAR", .82)], "cond", "#141414", [.17, .1, .13, .13]), antes=True, con_poste=False)


# ================================================================ salida
def exportar():
    usadas = {t[0][1] for m in MALLAS.values() for t in m.t if isinstance(t[0], tuple)}
    AT.imgs = {k: v for k, v in AT.imgs.items() if k in usadas}
    sitios, paginas = AT.empaquetar()
    (AQUI / "tex").mkdir(exist_ok=True)
    mats = {}
    for nombre, im, rec in paginas:
        tmp = AQUI / "tex" / (nombre + ".tmp.png")
        im.save(tmp)
        tmp.replace(AQUI / "tex" / (nombre + ".png"))
        mats[nombre] = {"tipo": "recortado" if rec else "opaco", "color": f"tex/{nombre}.png", "rugosidad": .55, "metal": 0.0}
        if rec:
            mats[nombre]["corte"] = .5
    g = (ruido(256, 256, 24, 3) - .5) * 22 + (ruido(256, 256, 3, 4) - .5) * 10 + 244
    Image.fromarray(np.clip(g, 0, 255).astype(np.uint8)).convert("RGB").save(AQUI / "tex" / "pintura.png")
    mats["carteles_pintura"] = {"tipo": "opaco", "color": "tex/pintura.png", "rugosidad": .5, "metal": 0.15}
    mats["carteles_vidrio"] = {"tipo": "opaco", "color": "tex/pintura.png", "rugosidad": .12, "metal": 0.0}

    for d in mats.values():
        d["color_vertice"] = True
    inst, res = {"mallas": {}, "instancias": {}}, {}
    for nombre, m in sorted(MALLAS.items()):
        if not m.t:
            continue
        todos = np.concatenate([t[1] for t in m.t])
        o = np.round((todos.min(0) + todos.max(0)) / 2, 2)
        for lod in range(3):
            prims = {}
            for mat, p, n, uv, c, det in m.t:
                if det < lod:
                    continue
                if isinstance(mat, tuple):
                    ran, u0, v0, u1, v1 = sitios[mat[1]]
                    uv = np.column_stack([u0 + np.clip(uv[:, 0], 0, 1) * (u1 - u0), v0 + np.clip(uv[:, 1], 0, 1) * (v1 - v0)])
                else:
                    ran = mat
                prims.setdefault(ran, []).append((p - o, n, uv, c))
            prims = {k: tuple(np.concatenate([x[i] for x in v]) for i in range(4)) for k, v in prims.items()}
            suf = "" if lod == 0 else f"_lod{lod}"
            glb(AQUI / f"{nombre}{suf}.glb", prims)
            res.setdefault(nombre, []).append(sum(len(v[0]) // 3 for v in prims.values()))
        inst["mallas"][nombre] = {"lods": 3, "colision": "ninguna", "sombra": True, "distancia_max": 0, "pantallas": [1.0, .25, .08]}
        inst["instancias"][nombre] = [[float(o[0]), float(o[1]), float(o[2]), 0, 1]]
    for f, d in (("materiales.json", mats), ("instancias.json", inst), ("puestos.json", {"puestos": PUESTOS, "delegados": DELEGADOS, "triangulos": res})):
        tmp = AQUI / (f + ".tmp")
        tmp.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
        tmp.replace(AQUI / f)
    tot = [sum(v[i] for v in res.values()) for i in range(3)]
    print("mallas", len(res), "triángulos", tot, "puestos", len(PUESTOS), "delegados", len(DELEGADOS))
    for k, v in res.items():
        print(" ", k, v)


TODOS = (ksfo, escudo_f, tonga, canlis, senales_fairmont, banderas, hopkins, hotel_varios, masonic, catedral, garaje,
         powell_esquina, prensa, calle_alta, grant, plaza, nuevos, nuevos_v5)

if __name__ == "__main__":
    for f in TODOS:
        f()
    exportar()
