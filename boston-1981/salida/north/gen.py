"""Bocacalles de North Square modeladas casa por casa (1981): North Street (1389), esquina de North y Richmond (1384 y 1307) y acera norte de Fleet Street.

    python -X utf8 salida/north/gen.py

Fotos (D:/dev/fotos-epoca/boston-1981/1975/): north_street cv43vj16f, north_street_and_richmond 4x51q625c, fleet_street jq08c434n. Pruebas y supuestos en NOTAS.md.
"""
import json
import math
import os
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, "D:/dev/boston-1981/blender")
sys.path.insert(0, "D:/dev/boston-1981/tools")
from kit import *          # noqa: E402,F401,F403
from cota import cota      # noqa: E402

R = Path("D:/dev/boston-1981")
AQUI = R / "salida/north"
ED = {e["id"]: e for e in json.loads((R / "datos/edificios.json").read_text(encoding="utf-8"))}
pz = Pieza("north")
if os.environ.get("NORTH_DIR"):                                      # se monta aparte y se cambia de golpe
    pz.dir = Path(os.environ["NORTH_DIR"])
az = np.random.default_rng(704)

LAD, PIEDRA, PINT, HIERRO = "c_ladrillo_rojo", "c_piedra", "c_pintura", "c_hierro"
NEGRO, VERDE_OSC = "#1c1d1d", "#34463e"

# ============================================================ rótulos (un atlas propio)

ROTULOS = {  # nombre: (fondo, tinta, líneas [(texto, tamaño relativo, cursiva)])
    "casamia": ("#e9e6da", "#a8281f", [("CASA MIA", .40, False), ("Italian", .28, True), ("Restaurant", .28, True)]),
    "toldo": ("#2f6b5a", "#eeeadc", [("CASA MIA", .62, True)]),
    "eisen": ("#e4e2d6", "#1f5a3c", [("Eisenstadt", .66, True)]),
    "china": ("#ece7d8", "#b0302a", [("CHINA", .34, False), ("VITTORIA", .34, False), ("CHINESE FOOD", .20, False)]),
}
NOMBRES = list(ROTULOS)


def atlas():
    W, H = 512, 256
    im = Image.new("RGB", (W, H * len(NOMBRES)), "white")
    d = ImageDraw.Draw(im)
    for i, n in enumerate(NOMBRES):
        fondo, tinta, lineas = ROTULOS[n]
        d.rectangle([0, i * H, W, (i + 1) * H], fill=fondo)
        y = i * H + H * (1 - sum(l[1] for l in lineas)) / 2
        for texto, t, cursiva in lineas:
            px = int(t * H * .95)
            while True:
                f = ImageFont.truetype("C:/Windows/Fonts/" + ("georgiaz.ttf" if cursiva else "georgiab.ttf"), px)
                if d.textlength(texto, font=f) <= W * .94 or px < 10:
                    break
                px -= 4
            d.text((W / 2, y + t * H / 2), texto, fill=tinta, font=f, anchor="mm")
            y += t * H
    (AQUI / "tex").mkdir(parents=True, exist_ok=True)
    im.save(AQUI / "tex/north_rotulos.png")
    pz.material("north_rotulos", tipo="opaco", color="tex/north_rotulos.png", color_vertice=True, lado_m=1.0, media=[.6, .55, .48], rugosidad_v=.6)


def rotulo(m, f, nombre, a0, a1, b0, b1, c, marco=True):
    i, n = NOMBRES.index(nombre), len(NOMBRES)
    v0, v1 = i / n + .004, (i + 1) / n - .004
    uv = [[(0, v1), (1, v1), (1, v0), (0, v0)]]
    m.cuad([f.p([a0, a1, a1, a0], [b0, b0, b1, b1], c)], "north_rotulos", "#ffffff", marco=f, UV=uv)
    if marco:
        m.caja(f, a0 - .03, a1 + .03, b0 - .03, b1 + .03, c - .05, c - .006, PINT, "#4a4a44")


def rotulo_bandera(m, f, a, b, nombre, ancho, alto, sale=.25):
    """Rótulo perpendicular a la fachada, con texto a las dos caras."""
    for giro, x in ((90, a - .02), (-90, a + .02)):
        g = f.mueve(x, 0, sale + (ancho if giro == 90 else 0), giro)
        rotulo(m, g, nombre, 0, ancho, b, b + alto, .002, marco=False)
    m.caja(f, a - .015, a + .015, b - .02, b + alto + .02, sale, sale + ancho, HIERRO, "#3a3a36", sin=())
    m.barras(f.p(a, b + alto + .08, 0), f.p(a, b + alto + .08, sale + ancho), .03, HIERRO, NEGRO)


# ============================================================ piezas repetidas

VENTANAS = {}


def giro_de(f):
    return math.degrees(math.atan2(f.u[1], f.u[0]))


def ventana(f, h, tipo="v", c=-.11):
    var = int(az.integers(0, 2))
    k = (tipo, round(h.w * 10) / 10, round(h.h * 10) / 10, var)
    VENTANAS.setdefault(k, []).append([*f.p(h.a, h.b, c), giro_de(f), 1])


def fabrica_ventanas():
    cortinas = [("visillo", .8), ("estor", .45)]
    color = {"v": "#d9d6cb", "g": "#8d9089", "o": "#2c2b29", "n": "#3d5248"}
    for (tipo, w, h, var), inst in VENTANAS.items():
        m = pz.malla(f"ven_{tipo}_{int(w * 100)}x{int(h * 100)}_{var}", inst, colision="no", pantallas=(1.0, .12, .04))
        f = Marco((0, 0, 0), (1, 0))
        m.ventana(f, Hueco(0, 0, w, h, prof=0.0), "guillotina", color[tipo], marco=.07, hoja=.045, cortina=cortinas[var])


# ============================================================ útiles de obra

def z_de(x, y):
    return float(cota(x, y))


def fachada(p0, p1):
    """Marco entre dos puntos (de izquierda a derecha visto desde fuera), con b = 0 en la acera delante del centro."""
    f = Marco.entre(p0, p1, 0.0)
    largo = float(np.hypot(p1[0] - p0[0], p1[1] - p0[1]))
    q = f.p(largo / 2, 0, .8)
    return Marco.entre(p0, p1, z_de(q[0], q[1])), largo


def dentro(q, propio):
    x, y = q
    for i, e in ED.items():
        if i in propio:
            continue
        p = e["p"]
        if abs(p[0][0] - x) > 80 or abs(p[0][1] - y) > 80:
            continue
        d, j = False, len(p) - 1
        for k in range(len(p)):
            if (p[k][1] > y) != (p[j][1] > y) and x < (p[j][0] - p[k][0]) * (y - p[k][1]) / (p[j][1] - p[k][1]) + p[k][0]:
                d = not d
            j = k
        if d:
            return True
    return False


def resto(m, ids, frentes, z0, alto, color, plantas, pol, piso0=3.4):
    """Los lados de la huella que no salen en la foto: ladrillo con sus ventanas si dan a un hueco, paño ciego si hay medianera."""
    for g, l in marcos_de(pol, z0):
        medio = g.p(l / 2, 0, 0)[:2]
        if any(np.linalg.norm(medio - g.p(0, 0, 0)[:2]) < 0 for _ in [0]):
            continue
        if any(_sobre(medio, a, b) for a, b in frentes):
            continue
        hs = []
        fuera = g.p(l / 2, 0, .9)[:2]
        if l > 2.4 and not dentro(fuera, set(ids)):
            n = max(1, int(l // 2.8))
            paso = (alto - piso0 - .6) / max(1, plantas - 1)
            hs = [Hueco(l * (i + .5) / n, piso0 + paso * j + .7, .9, min(1.6, paso - 1.3), prof=.11) for j in range(plantas - 1) for i in range(n)]
        m.muro(g, 0, l, -1.6, alto, hs, LAD, color, orla=.1)
        for h in hs:
            ventana(g, h)
            m.alfeizar(g, h, PIEDRA, "#a8a093")
            m.dintel(g, h, .18, PIEDRA, "#a8a093", orejas=.08)
        m.moldura(g, 0, l, alto - .12, ALBARDILLA, .07, .12, "c_hormigon", "#8d857a")


def _sobre(q, a, b):
    a, b, q = np.asarray(a, float), np.asarray(b, float), np.asarray(q, float)
    d = b - a
    t = np.clip((q - a) @ d / (d @ d), 0, 1)
    return np.linalg.norm(a + t * d - q) < .25


def cubierta(m, pol, z, color="#4f4b46"):
    f = Marco((0, 0, z), (1, 0))
    m.tapa(f, [(x, -y) for x, y in pol], 0, "c_cubierta", color)


def chimenea(m, f, a, c, b0, alto=1.3, ancho=.8, color="#7d4232"):
    m.caja(f, a - ancho / 2, a + ancho / 2, b0, b0 + alto, c - .3, c + .3, LAD, color, sin=("abajo",))
    m.caja(f, a - ancho / 2 - .06, a + ancho / 2 + .06, b0 + alto, b0 + alto + .1, c - .36, c + .36, "c_hormigon", "#8d857a", sin=("abajo",))


def antena(m, f, a, c, b0, alto):
    with m.en(0, 1):
        m.barras(f.p(a, b0, c), f.p(a, b0 + alto, c), .04, HIERRO, "#55565a")
        for i, w in enumerate((.9, .7, .55)):
            y = b0 + alto - .15 - i * .35
            m.barras(f.p(a - w, y, c), f.p(a + w, y, c), .022, HIERRO, "#55565a")


def damero(m, f, a0, a1, b0, b1, claro="#c7a78a", oscuro="#43251f", t=.11):
    """Paño de ladrillos alternos en tablero de ajedrez."""
    m.plano(f, a0, a1, b0, b1, .004, LAD, "#7c3d2e")
    with m.en(0):
        nx, ny = int((a1 - a0) / t), int((b1 - b0) / t)
        for i in range(nx):
            for j in range(ny):
                m.plano(f, a0 + i * t, a0 + (i + 1) * t, b0 + j * t, b0 + (j + 1) * t, .009, LAD, claro if (i + j) % 2 else oscuro)


def escalera(m, f, a0, a1, b_platas, sube=1, vuelo=.95):
    """Balcones de hierro en cada planta y tramos en diagonal, todos hacia el mismo lado."""
    for i, b in enumerate(b_platas):
        m.escalera_incendios(f, a0, a1, [b], vuelo=vuelo, suelta=(i == 0))
        if i + 1 < len(b_platas):
            y1 = b_platas[i + 1]
            x0, x1 = a0 + (a1 - a0) * .48, a1 - .35
            if sube < 0:
                x0, x1 = x1, x0
            for w in (.45, .85):
                m.barras(f.p(x0, b, w), f.p(x1, y1, w), .06, HIERRO, NEGRO)
                m.barras(f.p(x0, b + .9, w), f.p(x1, y1 + .9, w), .025, HIERRO, NEGRO)
            with m.en(0):
                t = np.linspace(.04, .96, 13)
                m.barras(f.p(x0 + (x1 - x0) * t, b + (y1 - b) * t, .45), f.p(x0 + (x1 - x0) * t, b + (y1 - b) * t, .85), .07, HIERRO, NEGRO)


def huecos(centros, filas, w, prof=.15):
    return [Hueco(a, b, w, h, prof=prof) for b, h in filas for a in centros]


# ============================================================ 1. North Street, el fondo de la plaza hacia el sur (cv43vj16f)

def casa_1389():
    m = pz.malla("north_st_1389")
    E, O = (86.7, -589.4), (77.4, -592.2)
    f, l = fachada(E, O)
    col, piedra, verde = "#86422f", "#8b8477", "#4c5a50"
    k = l / 9.7
    bahias = [1.40 * k, 3.59 * k, 6.34 * k, 8.40 * k]
    altos = huecos(bahias, [(10.4, 1.6), (7.35, 1.68)], .92)
    dobles = huecos([2.5 * k, 7.42 * k], [(4.25, 1.75)], 2.35)
    bajo = [Hueco(1.55 * k, .25, 2.5, 2.75, prof=.22), Hueco(4.3 * k, .05, 1.15, 2.95, prof=.3), Hueco(7.0 * k, .55, 2.3, 2.45, prof=.22), Hueco(8.85 * k, .05, .95, 2.75, prof=.25)]
    m.muro(f, 0, l, -1.6, 12.9, altos + dobles + bajo, LAD, col, orla=.1)
    for h in altos:
        ventana(f, h, "g")
        m.alfeizar(f, h, PIEDRA, "#4f4a44")
    for h in dobles:
        for lado in (-1, 1):
            ventana(f, Hueco(h.a + lado * .59, h.b, 1.1, h.h), "g")
        m.caja(f, h.a - .04, h.a + .04, h.b, h.b + h.h, -.14, -.02, PINT, verde)
        m.alfeizar(f, h, PIEDRA, "#4f4a44")
        m.caja(f, h.a - 1.33, h.a + 1.33, h.b + h.h, h.b + h.h + .2, 0, .09, PINT, verde, bisel=.02)
        m.caja(f, h.a - 1.38, h.a + 1.38, h.b + h.h + .2, h.b + h.h + .26, 0, .13, PINT, verde)
    # tableros de ajedrez entre las ventanas altas, recuadros rehundidos en la tercera y rosetas en la segunda
    for a0, a1 in ((1.93, 2.53), (4.12, 5.29), (6.84, 7.39)):
        damero(m, f, a0 * k, a1 * k, 10.67, 11.66)
    for a0, a1 in ((1.98, 2.73), (4.17, 5.24), (6.94, 7.49)):
        a0, a1 = a0 * k, a1 * k
        for x0, x1, y0, y1 in ((a0, a1, 7.6, 7.69), (a0, a1, 8.95, 9.04), (a0, a0 + .09, 7.69, 8.95), (a1 - .09, a1, 7.69, 8.95)):
            m.caja(f, x0, x1, y0, y1, 0, .03, LAD, "#733327")
    for a, b in ((4.45, 4.3), (5.4, 4.3), (5.4, 5.4)):
        m.caja(f, a * k - .27, a * k + .27, b, b + .54, 0, .025, "c_arenisca", "#9a5a44", bisel=.01)
        with m.en(0):
            m.torno(f.p(a * k, b + .27, .03), [(.0, -.17), (.17, 0), (.0, .17)], "c_arenisca", "#b0705a", n=8)
    # impostas, pilastrillas bajo la cornisa y cornisa de dientes
    for b in (10.05, 6.95):
        m.caja(f, 0, l, b, b + .14, 0, .05, PIEDRA, "#5d4a42")
    for a in (.15, 2.5, 4.7, 7.1, 9.45):
        m.caja(f, a * k - .17, a * k + .17, 12.1, 12.6, 0, .08, LAD, col)
    m.dentellones(f, .1, l - .1, 12.48, .09, .12, .09, LAD, "#7d392c", c=0)
    m.cornisa(f, 0, l, 12.6, ALBARDILLA, .24, .34, PINT, "#59504a", vueltas=(.4, .4))
    # bajo granate: tienda, portal y puerta de vecinos
    granate = "#5c2229"
    m.caja(f, 0, l, 3.22, 3.62, 0, .14, PINT, granate, bisel=.02)
    m.muro(f, 0, l, -1.6, 3.22, bajo, PINT, granate, c=.012, jambas=False, orla=0)
    for a in (.12, 3.45, 5.3, 8.2, 9.55):
        m.caja(f, a * k - .13, a * k + .13, -.2, 3.22, 0, .09, PINT, granate, bisel=.015)
    for h, zoc in ((bajo[0], .6), (bajo[2], .5)):
        m.escaparate(f, h, color=granate, lunas=2, zocalo=zoc, slot_zocalo=PINT, color_zocalo=granate)
    for h in (bajo[1], bajo[3]):
        m.puerta(f, h, 1, "#3c1a1d", PINT, montante=.45, color_marco=granate, slot_marco=PINT)
    for h in (bajo[0],):
        with m.en(0, 1):
            x = np.arange(h.a - h.w / 2 + .08, h.a + h.w / 2, .14)
            m.barras(f.p(x, h.b, .02), f.p(x, h.b + h.h - .2, .02), .022, HIERRO, NEGRO)
    # escaleras de incendios sobre las dos calles centrales
    escalera(m, f, 2.9 * k, 7.15 * k, [4.15, 7.15, 10.2], 1, .85)
    m.bajante(f, .42, -.2, 12.6, color="#6b625a")
    # casetón negro de la azotea y antenas
    t = f.mueve(0, 0, -1.6)
    m.caja(t, 3.2 * k, 5.55 * k, 12.9, 14.55, -1.7, 0, PINT, "#35302d", sin=("abajo",))
    antena(m, f, 6.7 * k, -2.0, 12.9, 1.8)
    chimenea(m, f, 1.0, -3.0, 12.9)
    pol = ED[1389]["p"]
    resto(m, [1389], [(E, O)], f.o[2], 12.9, "#874234", 4, pol)
    cubierta(m, pol, f.o[2] + 12.75)


# ============================================================ 2. Esquina de North Street y Richmond Street (4x51q625c)

def esquina_1384():
    m = pz.malla("north_st_1384")
    col, piedra, verde = "#a34f3a", "#cdbfa6", "#3b4b40"
    A, B = (44.5, -602.5), (49.9, -596.0)                             # cara de la escalera de incendios
    C, D = (32.9, -592.8), (40.4, -602.4)                             # cara del mirador verde
    curva = [(40.4, -602.4), (42.0, -603.2), (43.3, -603.2), (44.5, -602.5)]
    z0 = z_de(44.0, -604.2)
    filas = [(4.7, 1.85), (7.9, 1.95), (11.05, 1.95), (14.05, 2.0)]
    H = 16.9

    def remate(g, l, vueltas=(0, 0)):
        m.caja(g, -.02, l + .02, 16.2, 16.45, 0, .06, PIEDRA, piedra, sin="atras")
        m.dentellones(g, 0, l, 16.55, .11, .2, .12, LAD, "#8e422f")
        m.cornisa(g, 0, l, 16.75, CORNISA, .48, .55, PINT, verde, vueltas=vueltas)

    # cara de la escalera
    g = Marco.entre(A, B, z0)
    l = float(np.hypot(B[0] - A[0], B[1] - A[1]))
    k = l / 8.45
    hs = []
    for b, h in filas:
        hs += [Hueco(1.35 * k, b - .5, 1.35, h + .45, prof=.2), Hueco(4.3 * k, b, .95, h - .1, prof=.18), Hueco(7.0 * k, b - .15, 1.45, h, prof=.18)]
    bajo = [Hueco(2.0, .3, 1.9, 2.5, prof=.22), Hueco(4.8, .05, 1.1, 2.8, prof=.3), Hueco(7.0, .7, 1.4, 2.0, prof=.22)]
    m.muro(g, 0, l, -1.6, H, hs + bajo, LAD, col, orla=.1)
    for i, h in enumerate(hs):
        if i % 3 == 2:
            for s in (-1, 1):
                ventana(g, Hueco(h.a + s * .36, h.b, .68, h.h), "o")
        else:
            ventana(g, h, "o")
        m.alfeizar(g, h, PIEDRA, piedra)
        m.dintel(g, h, .2, PIEDRA, "#a9998a", orejas=.05)
    for h in bajo:
        ventana(g, h, "o")
        m.dintel(g, h, .28, PIEDRA, piedra)
    remate(g, l, (0, .4))
    escalera(m, g, .25, l + .25, [3.95, 7.1, 10.25, 13.4], 1, .95)
    m.bajante(g, .12, 0, 16.2, color="#32312d")

    # esquina curva: una ventana por planta, con su dintel curvo de piedra
    for i in range(3):
        p, q = curva[i], curva[i + 1]
        s = Marco.entre(p, q, z0)
        w = float(np.hypot(q[0] - p[0], q[1] - p[1]))
        hs = [Hueco(w / 2, b, min(1.25, w - .2), h - .15, prof=.14) for b, h in filas] if i == 1 else []
        if i == 1:
            hs += [Hueco(w / 2, .8, 1.0, 2.0, prof=.2)]
        elif i == 0:
            hs = [Hueco(w / 2, b, .7, h - .15, prof=.14) for b, h in filas]
        m.muro(s, 0, w, -1.6, H, hs, LAD, col, orla=.04)
        for h in hs:
            ventana(s, h, "o")
            m.alfeizar(s, h, PIEDRA, piedra, orejas=.04)
            m.dintel(s, h, .3, PIEDRA, piedra, orejas=.04)
        damero(m, s, 0, w, 6.75, 7.75, "#b0634a", "#59291f")
        damero(m, s, 0, w, 13.2, 13.95, "#b0634a", "#59291f")
        m.caja(s, -.05, w + .05, 3.45, 3.95, 0, .16, PIEDRA, "#b5a890")
        remate(s, w)

    # cara del mirador verde
    e = Marco.entre(C, D, z0)
    le = float(np.hypot(D[0] - C[0], D[1] - C[1]))
    hs = huecos([1.6, 4.1, 6.6], [(b, h - .15) for b, h in filas], .9)
    bajo = [Hueco(2.2, .4, 2.2, 2.5, prof=.22), Hueco(5.6, .05, 1.1, 2.8, prof=.3)]
    m.muro(e, 0, le, -1.6, H, hs + bajo, LAD, "#984833", orla=.1)
    for h in hs:
        ventana(e, h, "o")
        m.alfeizar(e, h, PIEDRA, piedra)
        m.dintel(e, h, .28, PIEDRA, piedra)
    for h in bajo:
        ventana(e, h, "o")
    remate(e, le, (.4, 0))
    a0, a1, v = le - 3.1, le - .5, .75
    caras, planta = m.mirador(e, a0, a1, v, chaflan=.6)
    for n, (s, w) in enumerate(caras):
        hs = [Hueco(w / 2, b - .1, w - .2, h - .1, prof=.08) for b, h in filas]
        m.muro(s, 0, w, 3.9, 16.4, hs, PINT, verde, orla=.05)
        for h in hs:
            ventana(s, h, "n", c=-.05)
        for b in (3.9, 6.9, 10.0, 13.2, 16.2):
            m.caja(s, -.03, w + .03, b, b + .2, 0, .07, PINT, "#2c3a31")
        remate(s, w)
    for b, ab in ((3.9, True), (17.1, False)):
        m.tapa(e, planta, b, PINT, verde, abajo=ab)

    # mansarda de cobre sobre la esquina, con su buharda y la chimenea
    base = [(40.6, -601.6), (42.2, -602.6), (43.4, -602.6), (44.7, -601.7), (47.0, -598.9), (44.4, -596.8), (40.0, -600.6)]
    c = np.mean(base, axis=0)
    top = [tuple(c + (np.array(p) - c) * .55) for p in base]
    for i in range(len(base)):
        p, q, r, s = base[i], base[(i + 1) % len(base)], top[(i + 1) % len(base)], top[i]
        quad = [(p[0], p[1], z0 + 17.2), (q[0], q[1], z0 + 17.2), (r[0], r[1], z0 + 19.7), (s[0], s[1], z0 + 19.7)]
        m.cuad([quad], "c_cobre", "#8a7466")
        m.cuad([quad[::-1]], "c_cobre", "#8a7466")
    cubierta(m, top, z0 + 19.7, "#6a5a50")
    m.caja(g, 1.3, 2.9, 17.6, 18.9, -1.7, -.55, "c_cobre", "#8a7466", sin=("abajo",))
    ventana(g, Hueco(2.1, 17.75, 1.3, .95), "o", c=-.54)
    chimenea(m, g, .6, -1.8, 19.3, 1.5, .75, "#8d4434")

    pol = ED[1384]["p"]
    frentes = [(A, B), (C, D)] + list(zip(curva[:-1], curva[1:]))
    resto(m, [1384, 1307], frentes, z0, H, "#8e4332", 5, pol)
    cubierta(m, pol, z0 + 16.8)


def casa_1307():
    """La casa vecina de ventanas en arco (lado North St) y el bloque alto de Richmond St, los dos en la huella 1307."""
    m = pz.malla("richmond_st_1307")
    col = "#a85a42"
    pol = ED[1307]["p"]
    A, B = (49.9, -596.0), (54.0, -591.1)
    g, l = fachada(A, B)
    hs = []
    for b, h in ((3.9, 1.85), (6.9, 1.85), (9.75, 1.8)):
        hs += [Hueco(a, b, .9, h, flecha=.2, prof=.16) for a in (l * .27, l * .74)]
    bajo = [Hueco(l * .5, .5, 2.6, 2.0, prof=.2)]
    m.muro(g, 0, l, -1.6, 12.4, hs + bajo, LAD, col, orla=.1)
    for h in hs:
        m.ventana(g, h, "guillotina", "#e3dfd2")
        m.alfeizar(g, h, PIEDRA, "#5c4d46")
        for s in (-1, 0, 1):
            x = h.a + s * (h.w / 2 + .03)
            m.caja(g, x - .09, x + .09, h.b + h.h - (.2 if s else 0), h.b + h.h + (.08 if s else .22), 0, .035, PIEDRA, "#cbbfa8")
    for b in (6.3, 9.15):
        for a in (l * .27, l * .74):
            damero(m, g, a - .45, a + .45, b, b + .3, "#b86a50", "#5a2c20", .1)
    ventana(g, bajo[0])
    m.caja(g, 0, l, 3.0, 3.35, 0, .08, LAD, "#7e3a2d")
    m.cornisa(g, 0, l, 12.2, ALBARDILLA, .16, .25, "c_hormigon", "#b9b0a0")
    m.verja(g, .05, l - .05, 12.45, 1.1, c=-.15)

    # bloque alto de Richmond Street, con su toldo de restaurante
    C, D = (20.2, -576.5), (32.9, -592.8)
    e, le = fachada(C, D)
    n = 6
    alto = 20.2
    hs = huecos([le * (i + .5) / n for i in range(n)], [(4.3, 2.0), (7.55, 2.0), (10.8, 2.0), (14.05, 2.0), (17.2, 1.8)], 1.05)
    bajo = [Hueco(le * (i + .5) / 4, .15, 2.4, 2.8, prof=.25) for i in range(4)]
    m.muro(e, 0, le, -1.6, alto, hs + bajo, LAD, "#91462f", orla=.1)
    for h in hs:
        ventana(e, h, "o")
        m.alfeizar(e, h, PIEDRA, "#b8ab94")
        m.dintel(e, h, .28, PIEDRA, "#b8ab94")
    for h in bajo:
        m.escaparate(e, h, color="#3a2f2a", lunas=2)
    for i in range(1, n):
        for b in (6.6, 13.1):
            m.caja(e, le * i / n - .28, le * i / n + .28, b, b + .75, 0, .04, "c_arenisca", "#a98a6c", bisel=.012)
    m.caja(e, 0, le, 3.35, 3.7, 0, .14, PIEDRA, "#a99c86")
    m.cornisa(e, 0, le, alto - .45, CORNISA, .35, .45, PINT, "#4a443c")
    m.toldo(e, le - 4.0, le - .4, 3.2, 1.1, .7, color="#7a3b32")
    frentes = [(A, B), (C, D)]
    # el resto de la huella: la parte este es la casa baja y lo demás el bloque alto
    for h, l2 in marcos_de(pol, g.o[2]):
        medio = h.p(l2 / 2, 0, 0)[:2]
        if any(_sobre(medio, a, b) for a, b in frentes):
            continue
        baja = medio[0] > 46.5 and medio[1] > -592
        alt = 12.4 if baja else alto
        v = []
        if l2 > 2.4 and not dentro(h.p(l2 / 2, 0, .9)[:2], {1307, 1384}):
            v = [Hueco(l2 * (i + .5) / int(l2 // 2.4), b, .9, 1.6, prof=.11) for b in np.arange(4.0, alt - 2.2, 3.2) for i in range(int(l2 // 2.4))]
        m.muro(h, 0, l2, -1.6, alt, v, LAD, "#8a4231", orla=.1)
        for x in v:
            ventana(h, x)
            m.alfeizar(h, x, PIEDRA, "#a8a093")
        m.moldura(h, 0, l2, alt - .12, ALBARDILLA, .07, .12, "c_hormigon", "#8d857a")
    # azoteas: la baja sobre la casa este y la alta sobre el resto
    baja = [(49.9, -596.0), (54.0, -591.1), (46.9, -582.6), (46.3, -583.0), (42.6, -585.4)]
    alta = [(32.5, -572.0), (30.1, -568.7), (20.2, -576.5), (32.9, -592.8), (42.6, -585.4), (46.3, -583.0), (35.7, -569.3)]
    cubierta(m, baja, g.o[2] + 12.2)
    cubierta(m, alta, g.o[2] + alto - .2)
    for p, q in ((alta[4], alta[5]), (alta[3], alta[4])):             # medianeras del bloque alto que asoman sobre la casa baja
        s, w = fachada(q, p) if False else (Marco.entre(p, q, g.o[2]), float(np.hypot(q[0] - p[0], q[1] - p[1])))
        m.muro(s, 0, w, 12.2, alto, [], LAD, "#7f3d2e")
        s2 = Marco.entre(q, p, g.o[2])
        m.muro(s2, 0, w, 12.2, alto, [], LAD, "#7f3d2e")


# ============================================================ 3. Acera norte de Fleet Street (jq08c434n)

def balcones(m, f, a0, a1, b, vuelo=.8):
    """Balcón corrido de hierro labrado."""
    m.escalera_incendios(f, a0, a1, [b], vuelo=vuelo, suelta=False, baranda=1.0)
    with m.en(0):
        x = np.arange(a0 + .25, a1 - .1, .345)
        for s in (-1, 1):
            m.barras(f.p(x, b + .15, vuelo - .01), f.p(x + s * .17, b + .75, vuelo - .01), .012, HIERRO, NEGRO)


def portal_piedra(m, f, h, crema):
    """Portal en arco con recerco de piedra, enjutas labradas y clave (ms360t64v)."""
    m.puerta(f, h, 2, "#3b2a22", PINT, montante=.9, color_marco=crema, slot_marco=PIEDRA)
    m.recercado(f, h, .26, .14, slot=PIEDRA, color=crema)
    x0, x1, arriba = h.a - h.w / 2 - .45, h.a + h.w / 2 + .45, h.b + h.h + .3
    for x in (x0, x1 - .2):
        m.caja(f, x, x + .2, -.2, arriba, 0, .1, PIEDRA, crema, bisel=.012)
    m.caja(f, x0 - .05, x1 + .05, arriba, arriba + .14, 0, .18, PIEDRA, crema, bisel=.02)
    m.caja(f, h.a - .13, h.a + .13, h.b + h.h - .05, arriba, 0, .2, PIEDRA, crema, bisel=.02)
    with m.en(0):
        for s in (-1, 1):
            c = f.p(h.a + s * h.w * .42, h.b + h.h - .12, .06)
            m.torno(c, [(.0, -.2), (.2, -.05), (.14, .05), (.0, .2)], PIEDRA, crema, n=8)


def fleet_blanca(ident, p0, p1, letreros, portal=False):
    """Casa de los balcones: pilastras y recercos claros sobre ladrillo."""
    m = pz.malla(f"fleet_st_{ident}")
    f, l = fachada(p0, p1)
    crema, lad = "#cfc4ae", "#a5654b"
    n = max(2, round(l / 1.7))
    centros = [l * (i + .5) / n for i in range(n)]
    hs = huecos(centros, [(4.4, 2.2), (7.45, 2.15), (10.5, 2.1), (13.4, 1.75)], l / n - .55, .2)
    if portal:
        puerta = Hueco(l * .62, .15, 2.0, 3.05, flecha=1.0, prof=.45)
        tienda = Hueco(l * .18, .9, 1.1, 1.5, prof=.2)
    else:
        puerta = None
        tienda = Hueco(l / 2, .25, l - .7, 2.55, prof=.22)
    bajos = [h for h in (puerta, tienda) if h]
    m.muro(f, 0, l, -1.6, 15.9, hs + bajos, LAD, lad, orla=.1)
    for h in hs:
        ventana(f, h)
        m.recercado(f, h, .14, .06, slot=PIEDRA, color=crema, hasta_abajo=False)
        m.alfeizar(f, h, PIEDRA, crema)
    for i in range(n + 1):
        x = min(max(l * i / n, .14), l - .14)
        m.caja(f, x - .13, x + .13, 4.0, 15.3, 0, .09, PIEDRA, crema, bisel=.015)
    for b in (3.45, 6.95, 10.0, 13.0):
        m.caja(f, 0, l, b, b + .24, 0, .13, PIEDRA, crema, bisel=.02)
    m.cornisa(f, 0, l, 15.35, CORNISA, .42, .6, PINT, "#c9bfaa")
    if puerta:
        portal_piedra(m, f, puerta, crema)
        ventana(f, tienda)
        m.alfeizar(f, tienda, PIEDRA, crema)
    else:
        m.escaparate(f, tienda, color="#2f4a40", lunas=2, slot_zocalo=LAD, color_zocalo="#94503b")
    for b in (4.0, 7.3, 10.35):
        balcones(m, f, .15, l - .15, b)
    for b, lado in ((4.0, 1), (7.3, 1)):
        m.barras(f.p([l * .55, l * .55], b, [.3, .65]), f.p([l * .9, l * .9], b + 3.3 if b < 7 else b + 3.05, [.3, .65]), .06, HIERRO, NEGRO)
    letreros(m, f, l, tienda)
    pol = ED[ident]["p"]
    resto(m, [975, 978, 979, 981, 983], [(p0, p1)], f.o[2], 15.9, "#8b4635", 5, pol)
    cubierta(m, pol, f.o[2] + 15.75)


def casa_mia(m, f, l, t):
    m.toldo(f, .35, l - .5, 3.0, 1.05, .6, color="#2f6b5a")
    rotulo(m, f, "toldo", .6, l - .75, 2.17, 2.42, 1.08, marco=False)
    rotulo_bandera(m, f, .25, 3.55, "casamia", 1.35, .9)


def nada(m, f, l, t):
    pass


def fleet_ladrillo(ident, ids, p0, p1, alto, plantas, color, letreros=nada, balcon_alto=False):
    m = pz.malla(f"fleet_st_{ident}")
    f, l = fachada(p0, p1)
    n = max(2, round(l / 2.0))
    paso = (alto - 4.1) / (plantas - 1)
    filas = [(4.2 + paso * j, min(1.95, paso - 1.15)) for j in range(plantas - 1)]
    centros = [l * (i + .5) / n for i in range(n)]
    hs = huecos(centros, filas, .95)
    bajo = [Hueco((l - 1.5) / 2, .4, l - 2.4, 2.3, prof=.22), Hueco(l - .9, .1, 1.05, 2.85, prof=.3)]
    m.muro(f, 0, l, -1.6, alto, hs + bajo, LAD, color, orla=.1)
    for h in hs:
        ventana(f, h, "v")
        m.alfeizar(f, h, PIEDRA, "#b7ac97")
        m.dintel(f, h, .24, PIEDRA, "#b7ac97")
    m.escaparate(f, bajo[0], color="#33312d", lunas=2, slot_zocalo=LAD, color_zocalo="#7c3b2e")
    m.puerta(f, bajo[1], 1, "#3b2a20", montante=.45)
    m.caja(f, 0, l, 3.25, 3.55, 0, .09, PIEDRA, "#9d937f")
    m.dentellones(f, 0, l, alto - .55, .11, .18, .1, LAD, "#7a3a2c")
    m.cornisa(f, 0, l, alto - .38, ALBARDILLA, .26, .38, PINT, "#4d423a")
    if balcon_alto:
        for h in filas:
            balcones(m, f, l * .5, l - .1, h[0] - .25, .75)
    letreros(m, f, l, bajo[0])
    chimenea(m, f, .6, -2.5, alto, 1.4)
    pol = ED[ident]["p"]
    resto(m, ids, [(p0, p1)], f.o[2], alto, "#8b4635", plantas, pol)
    cubierta(m, pol, f.o[2] + alto - .15)


def china(m, f, l, t):
    rotulo_bandera(m, f, .25, 3.6, "china", 1.55, 1.15)
    rotulo_bandera(m, f, .25, 6.6, "eisen", 1.3, .55)


def anexo(ident, ids, alto):
    """Cuerpos bajos de patio que van con las casas de Fleet (huellas 979 y 983)."""
    m = pz.malla(f"fleet_st_{ident}")
    pol = ED[ident]["p"]
    z0 = min(z_de(*p) for p in pol)
    resto(m, ids, [], z0, alto, "#86442f", 2, pol, piso0=1.0)
    cubierta(m, pol, z0 + alto - .15)


# ============================================================ 4. Moon Street: el edificio largo de la acera sur, 1243 (fq97fg73f)

def casa_1243():
    m = pz.malla("moon_st_1243")
    K, N, S = (130.1, -522.1), (159.6, -498.2), (146.3, -549.8)      # esquina de la plaza, fondo de Moon St y fondo junto a la iglesia
    lad, piedra = "#80402f", "#8f8476"
    H = 12.6

    def alzado(p0, p1, bahias, filas, w, paneles, puerta=None):
        f, l = fachada(p0, p1)
        hs = []
        for b, h in filas:
            hs += [Hueco(l * (i + .5) / bahias, b, w, h, prof=.2) for i in range(bahias)]
        p = None
        if puerta:
            hs = [x for x in hs if not (abs(x.a - puerta) < 2.0 and x.b < 5)]
            p = Hueco(puerta, .2, 1.9, 4.1, flecha=.95, prof=.4)
        m.muro(f, 0, l, -1.6, H, hs + ([p] if p else []), LAD, lad, orla=.1)
        for x in hs:
            m.ventana(f, x, "guillotina", "#565149", paneles=paneles, marco=.06)
            m.alfeizar(f, x, PIEDRA, piedra)
            m.caja(f, x.a - x.w / 2 - .12, x.a + x.w / 2 + .12, x.b + x.h, x.b + x.h + .24, 0, .03, "c_arenisca", "#6a4a40")
        if p:
            m.puerta(f, p, 2, "#3a2a22", montante=.9)
            m.recercado(f, p, .28, .1, slot=PIEDRA, color=piedra)
            m.caja(f, p.a - 1.5, p.a + 1.5, p.b + p.h + .35, p.b + p.h + .6, 0, .14, PIEDRA, piedra, bisel=.02)
        m.caja(f, 0, l, 3.0, 3.22, 0, .06, "c_arenisca", "#5e433a")
        m.caja(f, 0, l, H - .75, H - .55, 0, .07, PIEDRA, piedra)
        m.moldura(f, 0, l, H - .14, ALBARDILLA, .14, .18, "c_hormigon", "#8d857a")
        return f, l

    alzado(N, K, 11, [(.7, 1.9), (4.2, 3.0), (8.4, 2.9)], 1.15, (2, 3), puerta=21.0)
    f, l = alzado(K, S, 9, [(.3, 2.0), (3.7, 3.0), (8.6, 2.9)], 1.7, (3, 3))
    m.caja(f, 2.9, 4.6, 2.45, 2.95, 0, .05, PIEDRA, "#6d625a", bisel=.01)
    pol = ED[1243]["p"]
    resto(m, [1243], [(N, K), (K, S)], f.o[2], H, "#7f3f2e", 3, pol, piso0=1.0)
    cubierta(m, pol, f.o[2] + H - .2)


# ============================================================ todo

atlas()
casa_1389()
esquina_1384()
casa_1307()
fleet_blanca(975, (118.0, -431.6), (123.5, -434.3), nada, portal=True)
fleet_blanca(978, (123.5, -434.3), (128.8, -436.9), casa_mia)
anexo(979, [978, 979, 981, 983], 5.9)
fleet_ladrillo(981, [975, 978, 979, 981, 983], (128.8, -436.9), (134.2, -439.6), 17.2, 5, "#9b4c37", china)
anexo(983, [978, 979, 981, 983], 5.7)
fleet_ladrillo(990, [990], (146.4, -444.8), (155.5, -449.0), 13.2, 4, "#a1543c")
fleet_ladrillo(995, [995], (156.0, -449.4), (172.5, -457.2), 17.0, 5, "#8f4634", balcon_alto=True)
casa_1243()
fabrica_ventanas()
SOLO = os.environ.get("NORTH_SOLO")
pz.guardar(rayos=14, dist=1.8, solo=SOLO.split(",") if SOLO else None)
((pz.dir / "exclusiones.json") if os.environ.get("NORTH_DIR") else (R / "datos/exclusiones/north.json")).write_text(json.dumps([1389, 1384, 1307, 975, 978, 979, 981, 983, 990, 995, 1243]), encoding="utf-8")
(pz.dir / "ESTADO.txt").write_text("v4\n", encoding="utf-8")
