"""Casas frente a Copp's Hill (Hull Street), hechas a medida (1981).

    python -X utf8 salida/copps/gen.py

Pruebas: diapositivas de la Boston Public Library de 1975 (5 Hull), foto de 1991 (44 Hull, 46) y fotos de 2008 (solo la forma de 36, 46, 48, 50 y 52). Ver NOTAS.md.
"""
import json
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, "D:/dev/boston-1981/blender")
sys.path.insert(0, "D:/dev/boston-1981/tools")
from kit import *          # noqa: E402,F401,F403
from cota import cota      # noqa: E402

R = Path("D:/dev/boston-1981")
ED = {e["id"]: e for e in json.loads((R / "datos/edificios.json").read_text(encoding="utf-8"))}
pz = Pieza("copps")
az = np.random.default_rng(1981)

LAD, PINT, HIERRO, PIEDRA = "c_ladrillo_rojo", "c_pintura", "c_hierro", "c_piedra"
MIAS = [367, 369, 370, 431, 432, 434, 435, 438, 453, 601]


def z_de(x, y):
    return float(cota(x, y))


# ============================================================ ventanas por instancias

VENTANAS = {}
ESTILOS = {"o": ("#2c302f", (1, 1)), "b": ("#e4e1d6", (1, 1)), "c": ("#dedccd", (3, 2)), "g": ("#8e877a", (1, 1))}


def ventana(f, h, estilo):
    var = int(az.integers(0, 4))
    k = (estilo, round(h.w, 2), round(h.h, 2), var)
    VENTANAS.setdefault(k, []).append([*f.p(h.a, h.b, -h.prof), math.degrees(math.atan2(f.u[1], f.u[0])), 1])


def fabrica_ventanas():
    cortinas = [("visillo", .85), ("lamas", .65), ("estor", .45), ("nada", 0)]
    for (estilo, w, h, var), inst in VENTANAS.items():
        m = pz.malla(f"ven_{estilo}_{int(w * 100)}x{int(h * 100)}_{var}", inst, colision="no", pantallas=(1.0, .12, .04))
        color, paneles = ESTILOS[estilo]
        m.ventana(Marco((0, 0, 0), (1, 0)), Hueco(0, 0, w, h, prof=0.0), "guillotina", color, paneles=paneles, marco=.06, hoja=.04, cortina=cortinas[var])


# ============================================================ piezas de fachada

def dintel(m, f, h, color, alto=.26, oreja=.13, sale=.03):
    with m.en(0, 1):
        m.caja(f, h.a - h.w / 2 - oreja, h.a + h.w / 2 + oreja, h.b + h.h, h.b + h.h + alto, 0, sale, PIEDRA, varia(color, .05, az))


def repisa(m, f, h, color):
    with m.en(0, 1):
        m.caja(f, h.a - h.w / 2 - .09, h.a + h.w / 2 + .09, h.b - .13, h.b, -.05, .08, PIEDRA, varia(color, .05, az))


def dintel_clave(m, f, h, color="#cfc6b4"):
    """Dintel de piedra abocinado con clave saliente (5 Hull, 1975)."""
    a0, a1, b = h.a - h.w / 2, h.a + h.w / 2, h.b + h.h
    m.cuad([f.p([a0 - .04, a1 + .04, a1 + .22, a0 - .22], [b, b, b + .30, b + .30], .028)], PIEDRA, color, marco=f)
    with m.en(0, 1):
        m.cuad([f.p([a0 - .22, a1 + .22, a1 + .22, a0 - .22], [b + .30, b + .30, b + .30, b + .30], [.028, .028, 0, 0])], PIEDRA, color, marco=f)
        m.caja(f, h.a - .10, h.a + .10, b - .02, b + .40, 0, .06, PIEDRA, color, bisel=.012)


def aro_arco(m, f, a, b, r, ancho, c, color, n=12):
    """Rosca de piedra de un arco de medio punto de radio r con centro (a, b)."""
    t = np.linspace(math.pi, 0, n + 1)
    for i in range(n):
        x = np.array([math.cos(t[i]), math.cos(t[i + 1])])
        y = np.array([math.sin(t[i]), math.sin(t[i + 1])])
        col = varia(color, .05, az)
        m.cuad([f.p([a + r * x[0], a + r * x[1], a + (r + ancho) * x[1], a + (r + ancho) * x[0]], [b + r * y[0], b + r * y[1], b + (r + ancho) * y[1], b + (r + ancho) * y[0]], c)], PIEDRA, col, marco=f)
        for rr in (r, r + ancho):
            q = f.p([a + rr * x[0], a + rr * x[1], a + rr * x[1], a + rr * x[0]], [b + rr * y[0], b + rr * y[1], b + rr * y[1], b + rr * y[0]], [c, c, -.02, -.02])
            m.cuad([q if rr > r else q[::-1]], PIEDRA, col, marco=f)


def cornisa_ladrillo(m, f, L, b, color):
    with m.en(0):
        m.dentellones(f, 0, L, b - .46, .11, .16, .07, LAD, color)
        m.dentellones(f, 0, L, b - .18, .22, .10, .14, LAD, color, hueco=.5)
    m.caja(f, 0, L, b - .30, b - .18, 0, .09, LAD, color)
    m.caja(f, 0, L, b - .08, b + .06, 0, .18, LAD, varia(color, .08, az))
    m.caja(f, 0, L, b + .06, b + .14, -.25, .22, PINT, "#3a3b39")


def tablas(m, f, a0, a1, b0, b1, color, huecos=(), paso=.13, c=0.0, slot="c_pintura"):
    n = max(1, int(round((b1 - b0) / paso)))
    d = (b1 - b0) / n
    for i in range(n):
        y0, y1 = b0 + i * d, b0 + (i + 1) * d
        cortes = sorted((h.a - h.w / 2 - .09, h.a + h.w / 2 + .09) for h in huecos if h.b - .08 < y1 and h.b + h.h + .08 > y0)
        x, col = a0, varia(color, .035, az)
        for c0, c1 in cortes + [(a1, a1)]:
            if c0 > x + .02:
                with m.en(0):
                    m.cuad([f.p([x, c0, c0, x], [y0, y0, y1, y1], [c + .022, c + .022, c + .003, c + .003])], slot, col, marco=f)
                    m.cuad([f.p([x, c0, c0, x], [y0, y0, y0, y0], [c, c, c + .022, c + .022])], slot, col, marco=f)
                with m.en(1, 2):
                    m.plano(f, x, c0, y0, y1, c + .01, slot, col)
            x = max(x, c1)


def chimenea(m, f, a, c, b0, alto, color):
    m.caja(f, a - .45, a + .45, b0, b0 + alto, c - .3, c + .3, LAD, color, sin=("abajo",))
    m.caja(f, a - .52, a + .52, b0 + alto, b0 + alto + .12, c - .37, c + .37, "c_hormigon", "#8d857a", sin=())
    for x in (a - .2, a + .2):
        m.torno(f.p(x, b0 + alto + .12, c), [(.11, 0), (.09, .34)], "c_terracota", "#8a5a44", n=7)


def bandera(m, f, a, b):
    p0, p1 = f.p(a, b, 0), f.p(a, b + .55, 1.05)
    m.barras([p0], [p1], .025, "c_acero", "#c9c9c4")
    with m.en(0, 1):
        for i in range(7):
            y = b + .55 - i * .085
            col = "#a3262d" if i % 2 == 0 else "#e8e4da"
            q = f.p([a, a, a, a], [y - .30, y - .385, y - .085, y], [.55, .57, 1.06, 1.04])
            m.cuad([q], "c_lona", col, marco=f)
            m.cuad([q[::-1]], "c_lona", col, marco=f)
        for s in (-.012, .012):
            q = f.p([a + s] * 4, [b + .23, b - .02, b + .30, b + .55], [.56, .58, .83, .81])
            m.cuad([q if s > 0 else q[::-1]], "c_lona", "#27345c", marco=f)


def jardinera(m, f, h):
    m.caja(f, h.a - h.w / 2, h.a + h.w / 2, h.b - .01, h.b + .17, .07, .27, PINT, "#27382b", sin=())
    with m.en(0):
        for _ in range(14):
            x, y = h.a + az.uniform(-.42, .42) * h.w, h.b + .17 + az.uniform(0, .09)
            m.caja(f, x - .05, x + .05, y - .02, y + .06, .10, .23, "c_lona", varia("#4f6b32", .2, az), sin=())


# ============================================================ lados sin foto, cubierta y remate (supuesto)

def vecino(q, propio):
    from matplotlib.path import Path as Camino
    return any(Camino(np.array(e["p"])).contains_point(q) for i, e in ED.items() if i != propio and abs(e["p"][0][0] - q[0]) < 60 and abs(e["p"][0][1] - q[1]) < 60)


def resto(m, ident, pol, fr, z0, alto, color, estilo="g"):
    """Los demás lados de la huella: ladrillo y, donde no hay vecino pegado, ventanas regulares."""
    for g, l in marcos_de(pol, z0):
        medio = g.p(l / 2, 0, 0)
        if float(g.n @ fr.n) > .9 and abs(float((medio - fr.o) @ fr.n)) < .6:
            continue
        libre = not vecino(g.p(l / 2, 0, .7)[:2], ident)
        hs = []
        if libre and l > 2.6:
            n = max(1, int(l // 2.6))
            suelo = z_de(*g.p(l / 2, 0, 1)[:2]) - z0
            hs = [Hueco(l * (i + .5) / n, b, .95, 1.6, prof=.11) for b in np.arange(max(suelo, 0) + 1.2, alto - 2.2, 3.1) for i in range(n)]
        m.muro(g, 0, l, -2.5, alto, hs, LAD, color, orla=.1)
        for h in hs:
            ventana(g, h, estilo)
            dintel(m, g, h, "#a9a498", .2, .08, .02)
            repisa(m, g, h, "#a9a498")
        if libre:
            m.caja(g, 0, l, alto - .05, alto + .1, -.22, .06, "c_hormigon", "#8d857a")


def azotea(m, pol, z, fr, chimeneas, color):
    p = np.asarray(pol, float)
    if geo.area(p) < 0:
        p = p[::-1]
    X = np.column_stack([p, np.full(len(p), z - .12)])[triangular(p)]
    if np.cross(X[0, 1] - X[0, 0], X[0, 2] - X[0, 0])[2] < 0:
        X = X[:, ::-1]
    m.tri(X, "c_cubierta", "#55514b")
    f0 = Marco(fr.o, fr.u)
    for a, c, alto in chimeneas:
        chimenea(m, f0, a, c, z - fr.o[2] - .2, alto, color)


def frente_de(a, b):
    """Marco de la fachada de a (izquierda, visto desde la calle) a b, con b = 0 en la acera más alta."""
    a, b = np.array(a, float), np.array(b, float)
    f = Marco.entre(a, b, 0)
    L = float(np.linalg.norm(b - a))
    za, zb = (z_de(*f.p(x, 0, .6)[:2]) for x in (.3, L - .3))
    z0 = max(za, zb)
    f = Marco.entre(a, b, z0)
    return f, L, lambda x: za + (zb - za) * x / L - z0, z0


# ============================================================ 36 Hull

def casa_36():
    m = pz.malla("hull_36")
    f, L, suelo, z0 = frente_de((-111.8, -198.8), (-123.45, -192.9))
    alto = ED[438]["z_suelo"] + ED[438]["alto"] - z0
    col = "#834a42"
    xs = [L * (i + .5) / 5 for i in range(5)]
    pisos = [4.45, 7.6, 10.75, 13.9]
    hs = [Hueco(x, b, 1.05, 1.95, prof=.12) for x in xs for b in pisos if b + 2.2 < alto]
    bajos = [Hueco(xs[0], 1.1, 1.05, 2.0, prof=.12), Hueco(xs[1], 1.1, 1.05, 2.0, prof=.12), Hueco(xs[3], 1.1, 2.6, 1.9, prof=.14)]
    puerta = Hueco(xs[2], suelo(xs[2]) + .18, 1.15, 2.95, prof=.25)
    sotano = [Hueco(x, suelo(x) + .12, .9, .55, prof=.15) for x in (xs[0], xs[1], xs[3])]
    m.muro(f, 0, L, -2.5, alto, hs + bajos + [puerta] + sotano, LAD, col)
    for h in hs + bajos:
        if h.w > 2:
            m.ventana(f, h, "fija", "#2c302f", cuerpos=(1, 1.4, 1), marco=.08)
            dintel(m, f, h, "#8f8b83", .36)
        else:
            ventana(f, h, "o")
            dintel(m, f, h, "#8f8b83")
        repisa(m, f, h, "#8f8b83")
    for h in sotano:
        ventana(f, h, "o")
        dintel(m, f, h, "#a39e93", .18, .08)
    m.puerta(f, puerta, 1, "#2b241f", montante=.55)
    dintel(m, f, puerta, "#8f8b83", .34, .18, .05)
    m.escalones(f, puerta.a - .7, puerta.a + .7, suelo(puerta.a), puerta.b, slot="c_granito")
    cornisa_ladrillo(m, f, L, alto, col)
    # escalera de incendios: en la foto, entre los dos vanos contiguos a la casa estrecha, dejando libre el último
    m.escalera_incendios(f, xs[2] - .75, xs[3] + .75, [p - .12 for p in pisos if p + 2 < alto], vuelo=.95)
    u = np.array(f.u[:2])
    s = -np.array(f.n[:2])
    b = np.array([-127.2, -191.0])
    q = np.array([-123.45, -192.9])
    pol = [(-111.8, -198.8), tuple(q), tuple(q + s * 10), (-131.3, -200.1), (-134.4, -206.8), (-131.3, -208.3), (-128.8, -203.1), (-127.5, -203.8), (-130.3, -208.7), (-127.2, -209.7), (-122.2, -211.9), (-120.3, -210.1), (-120.6, -208.4), (-117.6, -209.8)]
    resto(m, 438, pol, f, z0, alto, col)
    azotea(m, pol, z0 + alto, f, [(2.0, -6, 1.5), (9.5, -9, 1.3)], col)


# ============================================================ 44 Hull, la casa estrecha

def casa_44():
    m = pz.malla("hull_44")
    u = np.array([-15.4, 7.8]) / np.linalg.norm([15.4, -7.8])          # de izquierda a derecha vista desde la calle (hacia el oeste)
    a = np.array([-127.2, -191.0]) - u * 3.1
    f, L, suelo, z0 = frente_de(a, a + u * 3.1)
    col, blanco = "#d4e4da", "#ece9de"
    zoc, alero = .95, 8.05
    hs = [Hueco(L * .5, 1.45, .82, 1.62, prof=.09), Hueco(L * .5, 3.98, .82, 1.55, prof=.09), Hueco(L * .5, 5.98, .82, 1.45, prof=.09)]
    fondo = 6.0
    pl = [tuple(a), tuple(a + u * L), tuple(a + u * L - np.array(f.n[:2]) * fondo), tuple(a - np.array(f.n[:2]) * fondo)]
    m.muro(f, 0, L, -2.5, zoc, [], LAD, "#8a3d33")
    m.muro(f, 0, L, zoc, alero, hs, PINT, col)
    tablas(m, f, .1, L - .1, zoc + .18, alero - .55, col, hs)
    m.caja(f, 0, L, zoc, zoc + .18, 0, .05, PINT, "#b9c5c0")
    for x in (.05, L - .05):
        m.caja(f, x - .05, x + .05, zoc, alero, 0, .045, PINT, "#d5ddd8")
    for i, h in enumerate(hs):
        ventana(f, h, "c")
        m.recercado(f, h, .07, .04, slot=PINT, color=blanco, cerrado=True)
        if i < 2:
            m.cornisa(f, h.a - h.w / 2 - .13, h.a + h.w / 2 + .13, h.b + h.h + .16, CORNISA, .13, .14, PINT, blanco, vueltas=(.1, .1))
        for s in (-1, 1):                                             # contraventanas de lamas
            x0, x1 = sorted((h.a + s * (h.w / 2 + .09), h.a + s * (h.w / 2 + .50)))
            m.caja(f, x0, x1, h.b, h.b + h.h, .022, .055, PINT, "#d6d7c6")
            with m.en(0):
                for y in np.arange(h.b + .08, h.b + h.h - .07, .065):
                    if abs(y - h.b - h.h / 2) > .06:
                        m.caja(f, x0 + .05, x1 - .05, y, y + .03, .055, .072, PINT, "#c3c5b2")
    m.caja(f, -.02, L + .02, alero - .55, alero - .28, 0, .06, PINT, blanco)
    m.dentellones(f, 0, L, alero - .28, .07, .10, .12, PINT, blanco)
    m.mensulas(f, .12, L - .12, alero - .12, .85, .2, .3, PINT, blanco)
    m.cornisa(f, -.03, L + .03, alero - .18, CORNISA, .3, .22, PINT, blanco)
    cumb, fc = 12.4, -fondo / 2
    teja = "#33353a"
    m.cuad([f.p([0, L, L, 0], [alero, alero, cumb, cumb], [.25, .25, fc, fc])], "c_pizarra", teja, marco=f)
    m.cuad([f.p([L, 0, 0, L], [alero, alero, cumb, cumb], [-fondo - .1, -fondo - .1, fc, fc])], "c_pizarra", teja, marco=f)
    for g, l in marcos_de(pl, z0):
        if float(g.n @ f.n) > .9:
            continue
        trasero = float(g.n @ f.n) < -.9
        lado_libre = not trasero and float(g.n @ f.u) < 0               # el callejón queda al este (izquierda)
        hl = [Hueco(x, b, .55, 1.15, prof=.08) for b in (1.6, 4.0, 6.0) for x in (1.4, 3.0, 4.6)] if lado_libre else []
        m.muro(g, 0, l, -2.5, alero, hl, "c_madera_tabla", "#aab5b1")
        tablas(m, g, 0, l, zoc, alero, "#aab5b1", hl, .16)
        for h in hl:
            ventana(g, h, "c")
        if not trasero:
            m.tri(g.p([0, l, l / 2], [alero, alero, cumb], 0)[None], "c_madera_tabla", "#8f9a95", marco=g)
    # buhardilla: sale de media cubierta, con frontón blanco de borde ancho
    d = f.mueve(L / 2, .3, -.55)
    hv = Hueco(0, 8.85, .70, 1.18, prof=.07)
    m.muro(d, -.58, .58, 8.45, 10.2, [hv], PINT, blanco)
    ventana(d, hv, "c")
    m.tri(d.p([-.72, .72, 0], [10.2, 10.2, 10.95], .02)[None], PINT, blanco, marco=d)
    m.tri(d.p([-.36, .36, 0], [10.31, 10.31, 10.69], .10)[None], PINT, "#cfdad7", marco=d)
    m.caja(d, -.76, .76, 10.12, 10.24, -.05, .14, PINT, blanco)
    for s in (-1, 1):
        q = d.p([s * .58] * 4, [8.45, 8.45, 10.2, 10.2], [0, -.55, -2.1, 0])
        m.cuad([q if s > 0 else q[::-1]], PINT, "#b9c5c1", marco=d)
        t = d.p([s * .77, 0, 0, s * .77], [10.17, 10.97, 10.97, 10.17], [.1, .1, -2.45, -2.1])
        m.cuad([t if s > 0 else t[::-1]], "c_pizarra", teja, marco=d)
        m.barras(d.p([s * .76], [10.2], [.09]), d.p([0], [11.0], [.09]), .085, PINT, blanco)
    chimenea(m, f, L - .3, -fondo / 2, 11.4, 1.5, "#6f3a30")


# ============================================================ 46 Hull

def casa_46():
    m = pz.malla("hull_46")
    f, L, suelo, z0 = frente_de((-127.8, -190.6), (-134.4, -187.1))
    alto = ED[435]["z_suelo"] + ED[435]["alto"] - z0
    col, piedra = "#714641", "#d9d4c6"
    xs = [L * (i + .5) / 3 for i in range(3)]
    paso = (alto - 1.1 - .9) / 4
    hs = [Hueco(x, 1.1 + paso * j + (.1 if j else 0), 1.0, min(1.95, paso - .9), prof=.12) for x in xs for j in range(4) if not (j == 0 and x == xs[0])]
    puerta = Hueco(xs[0], suelo(xs[0]) + .12, 1.15, 2.58, prof=.3)
    sotano = [Hueco(x, suelo(x) + .1, .95, .6, prof=.15) for x in xs[1:]]
    m.muro(f, 0, L, -2.5, alto, hs + [puerta] + sotano, LAD, col)
    for h in hs:
        ventana(f, h, "b")
        dintel(m, f, h, piedra)
        repisa(m, f, h, piedra)
        if h.b > 3:
            jardinera(m, f, h)
    for h in sotano:
        ventana(f, h, "o")
        dintel(m, f, h, piedra, .24, .14)
    m.puerta(f, puerta, 1, "#2a2224", montante=.5, paneles=((.08, .45, 0), (.52, .94, 0)))
    dintel(m, f, puerta, piedra, .36, .2, .06)
    m.escalones(f, puerta.a - .7, puerta.a + .7, suelo(puerta.a), puerta.b, slot="c_granito")
    cornisa_ladrillo(m, f, L, alto, col)
    bandera(m, f, L * .33, 1.1 + paso * 2 - .25)
    pol = ED[435]["p"]
    resto(m, 435, pol, f, z0, alto, col)
    azotea(m, pol, z0 + alto, f, [(.7, -3.5, 1.6), (L - .8, -6.5, 1.4)], col)


# ============================================================ 48, 50 y 52 Hull (forma según fotos de 2008)

def mirador_recto(m, f, a, b, w, h, color):
    """Ventana saliente de planta trapezoidal."""
    a0, a1 = a - w / 2, a + w / 2
    caras, planta = m.mirador(f, a0, a1, .34, chaflan=.3)
    for g, l in caras:
        hu = Hueco(l / 2, b + .1, l - .16, h - .2, prof=.05)
        m.muro(g, 0, l, b - .25, b + h + .12, [hu], PINT, color, orla=0)
        m.ventana(g, hu, "guillotina", "#e4e1d6", marco=.04, hoja=.035)
    m.tapa(f, planta, b + h + .12, PINT, "#4a4b47")
    m.tapa(f, planta, b - .25, PINT, color, abajo=True)


def portal_arco(m, f, x, suelo, color, rosca):
    h = Hueco(x, suelo + .2, 1.1, 2.95, flecha=.55, prof=.3)
    return h, lambda: (m.puerta(f, h, 1, color, montante=0), aro_arco(m, f, x, h.b + h.h - .55, .55, .2, .04, rosca),
                       [m.caja(f, x + s * .55 - (.2 if s < 0 else 0), x + s * .55 + (.2 if s > 0 else 0), h.b, h.b + h.h - .55, 0, .04, PIEDRA, rosca) for s in (-1, 1)],
                       m.escalones(f, x - .65, x + .65, suelo, h.b, slot="c_granito"))


def casa_48():
    m = pz.malla("hull_48")
    f, L, suelo, z0 = frente_de((-134.4, -187.1), (-138.8, -184.9))
    alto = ED[434]["z_suelo"] + ED[434]["alto"] - z0
    col, piedra = "#94453a", "#ddd9cd"
    paso = (alto - 1.2 - .8) / 4
    xa, xb = L * .29, L * .74
    puerta, monta = portal_arco(m, f, xa, suelo(xa), "#3a241c", piedra)
    hs = [Hueco(xb, 1.2 + paso * j + .1, 1.0, min(1.9, paso - .95), prof=.12) for j in range(4)]
    hs += [Hueco(xa, 1.2 + paso * j + .1, 1.0, min(1.9, paso - .95), prof=.12) for j in (2, 3)]
    ancho = Hueco(xa, 1.2 + paso + .1, 1.5, min(1.9, paso - .95), prof=.1)
    m.muro(f, 0, L, -2.5, alto, hs + [puerta], LAD, col)
    monta()
    for h in hs:
        ventana(f, h, "b")
        dintel(m, f, h, piedra)
        repisa(m, f, h, piedra)
    mirador_recto(m, f, ancho.a, ancho.b, 1.6, ancho.h, "#e4e1d6")
    cornisa_ladrillo(m, f, L, alto, col)
    pol = ED[434]["p"]
    resto(m, 434, pol, f, z0, alto, col)
    azotea(m, pol, z0 + alto, f, [(.6, -4, 1.4)], col)


def casa_50():
    m = pz.malla("hull_50")
    f, L, suelo, z0 = frente_de((-138.8, -184.9), (-143.3, -182.6))
    alto = ED[432]["z_suelo"] + ED[432]["alto"] - z0
    col, marco = "#b7996f", "#e6e2d4"
    paso = (alto - .9 - .9) / 3
    xa, xb = L * .3, L * .75
    puerta, monta = portal_arco(m, f, xb, suelo(xb), "#33261e", "#b09266")
    bajo = Hueco(xa, 1.0, 1.0, 1.85, prof=.12)
    hs = [bajo] + [Hueco(xb, .9 + paso * j + .35, .9, min(1.75, paso - .85), prof=.12) for j in (1, 2)]
    m.muro(f, 0, L, -2.5, alto, hs + [puerta], "c_estuco", col)
    monta()
    for h in hs:
        ventana(f, h, "b")
        m.recercado(f, h, .08, .04, slot=PINT, color=marco, cerrado=True)
    for j in (1, 2):
        mirador_recto(m, f, xa, .9 + paso * j + .35, 1.65, min(1.75, paso - .85), marco)
    m.cornisa(f, 0, L, alto - .35, CORNISA, .32, .4, PINT, marco)
    pol = ED[432]["p"]
    resto(m, 432, pol, f, z0, alto, "#8a4a3c")
    azotea(m, pol, z0 + alto, f, [(L - .6, -5, 1.2)], "#8a4a3c")


def casa_52():
    m = pz.malla("hull_52")
    f, L, suelo, z0 = frente_de((-143.3, -182.6), (-150.4, -178.9))
    alto = ED[431]["z_suelo"] + ED[431]["alto"] - z0
    col, piedra = "#7a372e", "#cfcabd"
    xs = [L * (i + .5) / 4 for i in range(4)]
    paso = (alto - 1.0 - .8) / 4
    hs = [Hueco(x, 1.0 + paso * j + .25, .9, min(1.85, paso - .9), prof=.12) for x in xs for j in range(4) if not (j == 0 and x == xs[1])]
    puerta = Hueco(xs[1], suelo(xs[1]) + .15, 1.1, 2.8, prof=.28)
    m.muro(f, 0, L, -2.5, alto, hs + [puerta], LAD, col)
    for h in hs:
        ventana(f, h, "b")
        dintel(m, f, h, piedra)
        repisa(m, f, h, piedra)
    m.puerta(f, puerta, 1, "#2d2622", montante=.55)
    dintel(m, f, puerta, piedra, .34, .18, .05)
    m.escalones(f, puerta.a - .65, puerta.a + .65, suelo(puerta.a), puerta.b, slot="c_granito")
    cornisa_ladrillo(m, f, L, alto, col)
    pol = ED[431]["p"]
    resto(m, 431, pol, f, z0, alto, col)
    azotea(m, pol, z0 + alto, f, [(1.0, -4, 1.3), (L - 1.0, -6, 1.3)], col)


# ============================================================ 5 Hull (diapositivas de junio de 1975)

def casa_5():
    m = pz.malla("hull_5")
    f, L, suelo, z0 = frente_de((-29.2, -230.2), (-11.7, -239.2))       # b = 0 en la acera alta (izquierda)
    alto = ED[601]["z_suelo"] + ED[601]["alto"] - z0
    col, piedra = "#6f332d", "#b9ac96"
    xs = [3.9, 6.05, 8.2]
    arriba = [3.9, 6.05, 8.2, 10.5, 12.7, 14.6, 16.5, 18.3]
    pisos = [b for b in (4.3, 7.5, 10.7, 13.9) if b + 2.4 < alto]
    hs = [Hueco(x, b, .95, 1.95, prof=.13) for x in arriba for b in pisos] + [Hueco(1.7, b, .95, 1.95, prof=.13) for b in pisos]
    bajos = [Hueco(x, .95, 1.05, 2.05, prof=.13) for x in xs + [12.8, 17.6]]
    sot = [Hueco(x, suelo(x) + .1, .95, .55, prof=.16) for x in (xs[0], xs[2])]
    chicas = [Hueco(x, suelo(x) + .05, .8, 2.0, prof=.2) for x in (14.3, 15.9)]
    gran = Hueco(1.55, suelo(1.55) + .05, 1.9, 3.85, flecha=.95, prof=.45)
    puerta = Hueco(10.45, suelo(10.45) + .55, 1.15, 2.75, flecha=.575, prof=.6)
    m.muro(f, 0, L, -2.5, alto, hs + bajos + sot + chicas + [gran, puerta], LAD, col)
    for h in hs:
        ventana(f, h, "g")
        repisa(m, f, h, piedra)
    for h in bajos:
        ventana(f, h, "g")
        dintel_clave(m, f, h, piedra)
        repisa(m, f, h, piedra)
        lados = (1,) if h.a > 12 else ((-1, 1) if abs(h.a - xs[1]) < .1 else (1,) if h.a < xs[1] else ())
        for s in lados:                                                # contraventanas de lamas oscuras, abiertas
            x0, x1 = sorted((h.a + s * (h.w / 2 + .02), h.a + s * (h.w / 2 + .52)))
            m.caja(f, x0, x1, h.b, h.b + h.h, .02, .06, PINT, "#1f2225")
            with m.en(0):
                for y in np.arange(h.b + .1, h.b + h.h - .08, .07):
                    if abs(y - h.b - h.h * .48) > .08:
                        m.caja(f, x0 + .06, x1 - .06, y, y + .032, .06, .078, PINT, "#2a2e30")
    for h in sot:
        ventana(f, h, "o")
        dintel_clave(m, f, h, piedra)
    for h in chicas:
        m.puerta(f, h, 1, "#26292a")
        dintel_clave(m, f, h, piedra)
    # arco grande de la izquierda, con rosca de piedra
    m.puerta(f, gran, 2, "#2c322f")
    aro_arco(m, f, gran.a, gran.b + gran.h - .95, .95, .5, .05, "#ded8c8", 16)
    # portal con sillares almohadillados, ménsula y cornisa
    arr = puerta.b + puerta.h - .575
    m.puerta(f, puerta, 1, "#3a2b22")
    aro_arco(m, f, puerta.a, arr, .575, .22, .06, "#8f5a4a")
    for s in (-1, 1):
        for i, y in enumerate(np.arange(suelo(puerta.a) + .05, arr + .55, .40)):
            an = .62 if i % 2 == 0 else .46
            x0, x1 = sorted((puerta.a + s * .575, puerta.a + s * (.575 + an)))
            if y > arr - .2:
                x0, x1 = sorted((puerta.a + s * .82, puerta.a + s * 1.2))
            m.caja(f, x0, x1, y, y + .38, 0, .07, PIEDRA, varia(piedra, .05, az), bisel=.015)
    techo = arr + .85
    m.caja(f, puerta.a - 1.2, puerta.a + 1.2, techo, techo + .42, 0, .05, PIEDRA, piedra)
    m.cornisa(f, puerta.a - 1.22, puerta.a + 1.22, techo + .42, CORNISA, .28, .26, PIEDRA, piedra, vueltas=(.2, .2))
    m.caja(f, puerta.a - .13, puerta.a + .13, arr + .5, techo + .42, .05, .2, PIEDRA, "#c4bba8", bisel=.04)
    with m.en(0, 1):
        for x in (-.2, .2):
            m.torno(f.p(puerta.a + x, techo + .68, .14), [(.09, 0), (.14, .22)], "c_terracota", "#cdbb7e", n=9)
            for _ in range(10):
                p = az.uniform(-.13, .13, 2)
                m.caja(f, puerta.a + x + p[0] - .035, puerta.a + x + p[0] + .035, techo + .9 + abs(p[1]) * .6, techo + .97 + abs(p[1]) * .6, .1, .17, "c_lona",
                       "#4f6b32" if az.random() < .6 else "#c96a7a", sin=())
    m.escalones(f, puerta.a - .65, puerta.a + .65, suelo(puerta.a), puerta.b, slot="c_granito")
    m.caja(f, 0, L, alto - .25, alto + .12, -.25, .12, "c_hormigon", "#9a9284")
    pol = ED[601]["p"]
    resto(m, 601, pol, f, z0, alto, col)
    azotea(m, pol, z0 + alto, f, [(3.0, -4, 1.4), (15.0, -5, 1.4)], col)


def casa_53():
    m = pz.malla("hull_53")
    pol = np.array(ED[367]["p"])
    if geo.area(pol) < 0:
        pol = pol[::-1]
    lados = [(a, b) for a, b in zip(pol, np.roll(pol, -1, 0)) if (b - a)[1] / np.linalg.norm(b - a) > .9]    # los que miran al este
    a, b = max(lados, key=lambda q: np.linalg.norm(q[1] - q[0]))
    f, L, suelo, z0 = frente_de(a, b)
    alto = ED[367]["z_suelo"] + ED[367]["alto"] - z0
    col, piedra = "#7c4038", "#c9c3b5"
    n = max(3, int(L // 2.7))
    xs = [L * (i + .5) / n for i in range(n)]
    paso = (alto - 1.0 - 1.0) / 4
    hs = [Hueco(x, max(suelo(x), 0) + 1.0 + paso * j + .2, 1.05, min(1.9, paso - .95), prof=.12) for x in xs for j in range(4)]
    hs = [h for h in hs if h.b + h.h < alto - .7]
    m.muro(f, 0, L, -2.5, alto, hs, LAD, col)
    for h in hs:
        ventana(f, h, "o")
        dintel(m, f, h, piedra)
        repisa(m, f, h, piedra)
    cornisa_ladrillo(m, f, L, alto, col)
    m.caja(f, -.1, L + .1, alto + .1, alto + .45, -.2, .42, PINT, "#33302d")
    resto(m, 367, pol, f, z0, alto, col)
    azotea(m, pol, z0 + alto, f, [(2.0, -3, 1.4), (L - 2.0, -4, 1.4)], col)


# ============================================================ escuela de Charter Street (aérea de hacia 1976)

def escuela():
    m = pz.malla("escuela_charter")
    z0, techo = 13.0, ED[370]["z_suelo"] + ED[370]["alto"]
    alto = techo - z0
    col, piedra, claro = "#b7a488", "#cdc6b4", "#d8d2c2"
    otros = {i: e for i, e in ED.items() if i not in (369, 370, 453)}
    from matplotlib.path import Path as Camino
    cerca = [Camino(np.array(e["p"])) for e in otros.values() if abs(e["p"][0][0] + 40) < 80 and abs(e["p"][0][1] + 170) < 80]
    propias = {i: Camino(np.array(ED[i]["p"])) for i in (369, 370, 453)}

    def pano(f, a, ancho, suelo):
        """Paño con tres ventanas altas por planta, entre pilastras."""
        w = (ancho - .5) / 3
        hs = []
        for b, h in ((2.9, 2.75), (6.95, 2.75), (11.0, 2.75)):
            for i in (-1, 0, 1):
                hs.append(Hueco(a + i * w, b, w - .16, h, prof=.2))
        if suelo < .5:
            hs += [Hueco(a + i * w, .5, w - .16, 1.35, prof=.2) for i in (-1, 0, 1)]
        return hs

    def lado(f, l, suelo, libre, paso=4.7):
        hs, ejes = [], []
        if libre and l > 3.6:
            n = max(1, int(l // paso))
            ancho = min(3.6, l / n - .9)
            for i in range(n):
                ejes.append(l * (i + .5) / n)
                hs += pano(f, ejes[-1], ancho, suelo)
        with m.en(0, 1):
            m.muro(f, 0, l, -2.5, alto, hs, "c_ladrillo_crema", col)
        with m.en(2):
            m.plano(f, 0, l, -2.5, alto, 0, "c_ladrillo_crema", col)
        for h in hs:
            ventana(f, h, "b")
            repisa(m, f, h, piedra)
            dintel(m, f, h, piedra, .22, .07, .03)
        for x in ejes:
            with m.en(0, 1):
                for s in (-1, 1):
                    q = x + s * (min(3.6, l / len(ejes) - .9) / 2 + .12)
                    m.caja(f, q - .14, q + .14, 2.55, 14.35, 0, .09, PIEDRA, piedra)
        for b, grueso, vuelo in ((2.2, .32, .12), (10.15, .26, .1), (14.4, .35, .18)):
            m.caja(f, -vuelo, l + vuelo, b, b + grueso, -.05, vuelo, PIEDRA, piedra)
        m.cornisa(f, 0, l, alto - 1.25, CORNISA, .55, .6, PIEDRA, claro, vueltas=(.3, .3))
        m.caja(f, -.05, l + .05, alto - .65, alto + .25, -.3, .06, PIEDRA, claro)

    for ident in (370, 453, 369):
        pol = np.array(ED[ident]["p"], float)
        for f, l in marcos_de(pol, z0):
            q = f.p(l / 2, 0, .8)[:2]
            if any(v.contains_point(q) for i, v in propias.items() if i != ident):
                continue                                             # pared común entre los tres cuerpos
            libre = not any(k.contains_point(q) for k in cerca)
            lado(f, l, z_de(*f.p(l / 2, 0, 1)[:2]) - z0, libre)
        X = np.column_stack([pol, np.full(len(pol), techo - .1)])[triangular(pol)]
        if np.cross(X[0, 1] - X[0, 0], X[0, 2] - X[0, 0])[2] < 0:
            X = X[:, ::-1]
        m.tri(X, "c_estuco", "#e6e4dc")
    # cuerpo adelantado hacia la terraza, con frontón
    base = Marco.entre((-27.3, -147.5), (-51.7, -131.5), 0)           # mira al norte
    if base.n[1] < 0:
        base = Marco.entre((-51.7, -131.5), (-27.3, -147.5), 0)
    f = Marco.entre(tuple(base.p(7.5, 0, 1.2)[:2]), tuple(base.p(18.5, 0, 1.2)[:2]), z0)
    lado(f, 11.0, z_de(*f.p(5.5, 0, 1)[:2]) - z0, True, paso=5.4)
    for x, sentido in ((0.0, -1), (11.0, 1)):
        g = Marco.entre(tuple(f.p(x, 0, -1.3 if sentido > 0 else 0)[:2]), tuple(f.p(x, 0, 0 if sentido > 0 else -1.3)[:2]), z0)
        if float(g.n @ f.u) * sentido < 0:
            g = Marco.entre(tuple(g.p(1.3, 0, 0)[:2]), tuple(g.p(0, 0, 0)[:2]), z0)
        m.muro(g, 0, 1.3, -2.5, alto, [], "c_ladrillo_crema", col)
    m.fronton(f, .2, 10.8, alto + .2, 2.3, PIEDRA, claro, vuelo=.4, grueso=.3, timpano=("c_ladrillo_crema", col)) if False else m.fronton(f, .2, 10.8, alto + .2, 2.3, PIEDRA, claro)
    m.tapa(f, [(0, 0), (11.0, 0), (11.0, -1.4), (0, -1.4)][::-1], alto + .1, "c_estuco", "#e6e4dc")
    # casetón y chimenea de ladrillo
    r = Marco.entre((-52.0, -146.0), (-40.0, -154.0), techo)
    m.caja(r, 0, 9.0, -.1, 2.6, -4.5, 0, "c_estuco", "#c9c5b9", sin=("abajo",))
    m.caja(r, -.2, 9.2, 2.6, 2.85, -4.7, .2, "c_estuco", "#e9e7df", sin=())
    ch = Marco((-61.0, -151.0, techo), (1, -.6))
    m.caja(ch, -.85, .85, -.2, 6.5, -.85, .85, LAD, "#7a3c33", sin=("abajo",))
    m.caja(ch, -1.0, 1.0, 6.5, 6.85, -1.0, 1.0, "c_hormigon", "#8d857a", sin=())


escuela()
casa_53()
casa_44()
casa_36()
casa_46()
casa_48()
casa_50()
casa_52()
casa_5()
fabrica_ventanas()
pz.guardar(rayos=16, solo=(set(sys.argv[1:]) | {m.nombre for m in pz.mallas if m.nombre.startswith("ven_")}) if sys.argv[1:] else None)
(R / "datos/exclusiones").mkdir(exist_ok=True)
(R / "datos/exclusiones/copps.json").write_text(json.dumps(MIAS), encoding="utf-8")
