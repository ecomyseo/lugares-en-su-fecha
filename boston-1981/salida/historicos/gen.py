"""Edificios señalados, estatua, cementerio y plazas del North End en 1981.

    python -X utf8 salida/historicos/gen.py

Huellas: datos/edificios.json y OSM (solo sirven para situar). Formas y colores: fotos de datos/investigacion/fotos_clio.json. Lo supuesto, en NOTAS.md.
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
pz = Pieza("historicos")
az = np.random.default_rng(1981)

LADRILLO, PIEDRA, GRANITO, BLANCO = "c_ladrillo_rojo", "c_piedra", "c_granito", "#e8e4da"


def cuadro(o, u, L, W):
    """Planta rectangular: esquina o, eje u (largo L), ancho W hacia la izquierda de u. Antihoraria."""
    o, u = np.asarray(o, float), np.asarray(u, float)
    u = u / np.linalg.norm(u)
    v = np.array([-u[1], u[0]])
    return [o, o + u * L, o + u * L + v * W, o + v * W]


def suelo(pol):
    p = np.asarray(pol, float)
    return float(np.min(cota(p[:, 0], p[:, 1])))


# ============================================================ piezas comunes

def tablas(m, f, b0, b1, limite, huecos=(), color="#55554e", c=0.0, paso=.12):
    """Forro de tabla solapada. limite(b) -> (a0, a1). huecos: (a0, a1, b0, b1)."""
    n = max(1, int(round((b1 - b0) / paso)))
    h = (b1 - b0) / n
    for i in range(n):
        y0, y1 = b0 + i * h, b0 + (i + 1) * h
        x0, x1 = limite(y1)
        if x1 - x0 < .05:
            continue
        cortes = sorted((a, b) for a, b, c0, c1 in huecos if c0 < y1 - .01 and c1 > y0 + .01)
        tramos, x = [], x0
        for a, b in cortes:
            if a > x:
                tramos.append((x, min(a, x1)))
            x = max(x, b)
        if x < x1:
            tramos.append((x, x1))
        col = varia(color, .07, az)
        for a, b in tramos:
            with m.en(0):
                m.cuad([f.p([a, b, b, a], [y0, y0, y1, y1], np.array([c + .022, c + .022, c + .002, c + .002]))], "c_madera_tabla", col, marco=f)
                m.cuad([f.p([a, b, b, a], [y0, y0, y0, y0], np.array([c, c, c + .022, c + .022]))], "c_madera_tabla", col, marco=f)
            with m.en(1, 2):
                m.plano(f, a, b, y0, y1, c + .01, "c_madera_tabla", col)


def faldon(m, p0, p1, p2, p3, color="#6e675c", slot="c_madera_tabla", paso=.17, vuelo=.025):
    """Faldón de tejas en hiladas: p0-p1 el alero (de izquierda a derecha visto desde fuera), p3-p2 la cumbrera."""
    p0, p1, p2, p3 = (np.asarray(p, float) for p in (p0, p1, p2, p3))
    n = max(1, int(np.linalg.norm(p3 - p0) / paso))
    nr = np.cross(p1 - p0, p3 - p0)
    nr /= np.linalg.norm(nr)
    for i in range(n):
        a, b = i / n, (i + 1) / n
        q0, q1 = p0 + (p3 - p0) * a, p1 + (p2 - p1) * a
        q3, q2 = p0 + (p3 - p0) * b, p1 + (p2 - p1) * b
        col = varia(color, .10, az)
        with m.en(0, 1):
            frente = q0 + nr * vuelo, q1 + nr * vuelo, q2 + nr * .003, q3 + nr * .003
            if m.nombre in ("old_north", "sacred_heart") and slot == "c_hormigon":
                # Las cuatro esquinas de cada hilada caían en juntas con sombra. Muestrear también el centro.
                panos_faldon(m, frente, slot, col, (0, .24, .76, 1))
            else:
                m.cuad([frente], slot, col)
            m.cuad([[q0, q1, q1 + nr * vuelo, q0 + nr * vuelo]], slot, col)
    with m.en(2):
        if m.nombre in ("old_north", "sacred_heart") and slot == "c_hormigon":
            # La superficie lejana coincide con la cara superior de las tejas, por encima de las juntas.
            panos_faldon(m, np.array([p0, p1, p2, p3]) + nr * vuelo, slot, color, np.linspace(0, 1, 7))
        else:
            m.cuad([[p0, p1, p2, p3]], slot, color)


def panos_faldon(m, extremos, slot, color, divisiones):
    a, b, c, d = extremos
    n = max(2, int(np.ceil(np.linalg.norm(b - a) / 3)))
    u = np.linspace(0, 1, n + 1)[None, :, None]
    v = np.asarray(divisiones)[:, None, None]
    p = ((1 - u) * a + u * b) * (1 - v) + ((1 - u) * d + u * c) * v
    caras = np.stack((p[:-1, :-1], p[:-1, 1:], p[1:, 1:], p[1:, :-1]), axis=2)
    m.cuad(caras.reshape(-1, 4, 3), slot, color)


def dos_aguas(m, pol, z_alero, z_cumbre, color="#6e675c", slot="c_madera_tabla", vuelo=.25, hastial=None, color_h=None, tablado=False):
    """Cubierta a dos aguas sobre un rectángulo de cuadro(): cumbrera paralela al lado largo u."""
    o, a, b, d = (np.asarray(p, float) for p in pol)
    u = (a - o) / np.linalg.norm(a - o)
    v = (d - o) / np.linalg.norm(d - o)
    W = np.linalg.norm(d - o)
    cae = (z_cumbre - z_alero) / (W / 2) * vuelo
    P = lambda q, z: np.array([q[0], q[1], z])
    o_, a_ = o - u * vuelo - v * vuelo, a + u * vuelo - v * vuelo
    b_, d_ = b + u * vuelo + v * vuelo, d - u * vuelo + v * vuelo
    k0, k1 = (o + d) / 2 - u * vuelo, (a + b) / 2 + u * vuelo
    faldon(m, P(o_, z_alero - cae), P(a_, z_alero - cae), P(k1, z_cumbre), P(k0, z_cumbre), color, slot)
    faldon(m, P(b_, z_alero - cae), P(d_, z_alero - cae), P(k0, z_cumbre), P(k1, z_cumbre), color, slot)
    m.barras(P(k0, z_cumbre + .03), P(k1, z_cumbre + .03), .12, slot, color)
    if hastial:
        for p, q in ((a, b), (d, o)):
            f = Marco.entre(p, q, z_alero)
            alto = z_cumbre - z_alero
            tri = np.array([f.p(0, 0), f.p(W, 0), f.p(W / 2, alto)])
            m.tri(tri[None], hastial, color_h)
            if tablado:
                tablas(m, f, 0, alto - .1, lambda y: (W / 2 * y / alto, W - W / 2 * y / alto), color=color_h)
            for s in (-1, 1):                                        # tapajuntas del hastial
                m.barras(f.p(W / 2 + s * (W / 2 + .1), -.05, .05), f.p(W / 2, alto + .05, .05), .10, "c_pintura", color_h)


def chimenea(m, x, y, z0, z1, ax, ay, color="#8a4a38"):
    f = Marco((x - ax / 2, y, z0), (1, 0))
    m.caja(f, 0, ax, 0, z1 - z0, -ay / 2, ay / 2, LADRILLO, color, sin=("abajo",))
    m.caja(f, -.07, ax + .07, z1 - z0 - .25, z1 - z0 - .08, -ay / 2 - .07, ay / 2 + .07, LADRILLO, color, sin=("abajo",))
    m.caja(f, .1, ax - .1, z1 - z0, z1 - z0 + .02, -ay / 2 + .1, ay / 2 - .1, "c_negro", sin=("abajo",))


def rombos(m, f, h, color="#35332e", hojas=2, paso=.17):
    """Ventana de plomo con vidrios en rombo (siglo XVII)."""
    a0, a1, b0, b1 = h.a - h.w / 2, h.a + h.w / 2, h.b, h.b + h.h
    z = -.06
    m.cristal(f, a0, a1, b0, b1, z, (a0, a1, b0, b1), cortina=("nada", 0))
    an = (a1 - a0) / hojas
    for i in range(hojas):
        x0, x1 = a0 + an * i, a0 + an * (i + 1)
        m.aro(f, x0, x1, b0, b1, .05, z + .05, z, "c_pintura", color)
        with m.en(0):
            w, hh = x1 - x0, b1 - b0
            P0, P1 = [], []
            for s in (1, -1):
                k = -hh
                while k < w + hh:
                    # recta x = k + s*y*.62 recortada a la hoja
                    ys = np.linspace(0, hh, 60)
                    xs = k + s * ys * .62
                    d = (xs >= 0) & (xs <= w)
                    if d.sum() > 1:
                        j = np.nonzero(d)[0]
                        P0.append(f.p(x0 + xs[j[0]], b0 + ys[j[0]], z + .012))
                        P1.append(f.p(x0 + xs[j[-1]], b0 + ys[j[-1]], z + .012))
                    k += paso
            m.barras(np.array(P0), np.array(P1), .012, "c_hierro", "#3b3c3a")
    m.caja(f, a0 - .08, a1 + .08, b1, b1 + .08, 0, .08, "c_pintura", "#46463f")
    m.caja(f, a0 - .08, a1 + .08, b0 - .08, b0, 0, .09, "c_pintura", "#46463f")


def contras(m, f, a0, a1, b0, b1, c=.035, color="#4a4a43"):
    m.caja(f, a0, a1, b0, b1, c, c + .035, "c_pintura", color)
    with m.en(0):
        for k in range(1, 4):
            x = a0 + (a1 - a0) * k / 4
            m.caja(f, x - .006, x + .006, b0, b1, c + .035, c + .038, "c_negro")
        for y in (b0 + .15, b1 - .2):
            m.caja(f, a0 + .02, a1 - .02, y, y + .05, c + .035, c + .05, "c_hierro", "#222222")


def bloque(m, pol, z0, alto, plantas, color="#864f41", slot=LADRILLO, alto_baja=None, vano=(1.0, 1.75), paso=2.3, arco=0.0, tienda=(), cornisa="#d9d2c2",
           lados_ciegos=(), dinteles="#cfc6b4", marco_v="#e6dfd0", peto=.5, tejado=True, puerta_en=None, color_ciego=None, omitir=()):
    """Casa de ladrillo de azotea sobre una huella: ventanas en todos los lados que dan para ello."""
    L = marcos_de(pol, z0)
    ab = alto_baja or alto / plantas * 1.12
    hp = (alto - ab) / max(plantas - 1, 1)
    for i, (f, l) in enumerate(L):
        if i in omitir:
            continue
        huecos = []
        n = int(l // paso) if i not in lados_ciegos else 0
        for k in range(n):
            a = (k + .5) * l / n
            for p in range(plantas - 1):
                huecos.append(Hueco(a, ab + p * hp + .75, vano[0], min(vano[1], hp - 1.0), flecha=vano[0] / 2 * arco))
            huecos.append(Hueco(a, .95, vano[0] * 1.15, ab - 1.55))
        m.muro(f, 0, l, -1.2, alto, huecos, slot, color_ciego if color_ciego and i in lados_ciegos else color)
        for h in huecos:
            m.ventana(f, h, "guillotina", marco_v, paneles=(2, 2) if h.w < 1.3 else (3, 2))
            m.alfeizar(f, h, PIEDRA, dinteles)
            if not h.flecha:
                m.dintel(f, h, .2, PIEDRA, dinteles)
            else:
                m.recercado(f, h, .18, .05, slot=LADRILLO, color="#754337", hasta_abajo=False)
        if n:
            m.moldura(f, 0, l, ab - .25, IMPOSTA, .10, .22, PIEDRA, dinteles)
            m.cornisa(f, 0, l, alto - .45, CORNISA, .35, .45, "c_pintura", cornisa)
    if peto:
        m.peto(pol, z0 + alto, peto, LADRILLO, color)
    if tejado:
        p = np.asarray(pol, float)[:, :2]
        m.tri(np.column_stack([p, np.full(len(p), z0 + alto)])[triangular(p)], "c_cubierta", "#4b4844")


def mira_a(pol, hacia):
    """Índice del lado de marcos_de cuyo normal apunta más hacia la dirección dada."""
    L = marcos_de(pol, 0)
    return max(range(len(L)), key=lambda i: float(L[i][0].n[:2] @ np.asarray(hacia, float)) * min(L[i][1], 6))


def farol(m, x, y, z):
    m.torno((x, y, z), [(.16, 0), (.10, .15), (.055, .5), (.045, 2.55), (.09, 2.62), (.03, 2.7)], "c_hierro", "#161817", n=10)
    m.torno((x, y, z + 2.7), [(.10, 0), (.22, .48), (.0, .5)], "c_escaparate", n=4, suave=0)
    m.torno((x, y, z + 3.18), [(.27, 0), (.16, .12), (.05, .2), (.07, .27), (0, .33)], "c_hierro", "#161817", n=4, suave=0)
    f = Marco((x, y, z + 2.7), (1, 0))
    for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        m.barras([x + dx * .10, y + dz * .10, z + 2.7], [x + dx * .22, y + dz * .22, z + 3.18], .02, "c_hierro", "#161817")


LETRAS = {"G": "111100101101111", "I": "111010010010111", "F": "111100110100100", "T": "111010010010010", "S": "111100111001111",
          "H": "101101111101101", "O": "111101101101111", "P": "111101111100100",
          "A": "010101111101101", "C": "111100100100111", "D": "110101101101110", "E": "111100110100111", "L": "100100100100111",
          "N": "110101101101101", "R": "110101110101101"}


def rotulo(m, f, a, b, texto, p, color):
    """Rótulo con letras de 3 x 5 cuadros de lado p."""
    for i, c in enumerate(texto):
        for k, v in enumerate(LETRAS.get(c, "")):
            if v == "1":
                x, y = a + i * 4 * p + (k % 3) * p, b + (4 - k // 3) * p
                m.caja(f, x, x + p, y, y + p, 0, .012, "c_pintura", color)


# ============================================================ casa de Paul Revere

def revere():
    m = pz.malla("revere")
    P0, P1 = np.array([77.9, -549.85]), np.array([81.27, -540.25])
    f = Marco.entre(P0, P1, 0)
    u, n = f.u[:2], f.n[:2]
    z = float(cota(*(P0 + P1) / 2)) + .05
    at = lambda a, c: P0 + u * a + n * c                            # a hacia el norte, c hacia la plaza
    L, D, jet = 10.15, 6.3, .38
    gris, grano = "#625a50", "#544d44"
    B1, ALERO, CUMBRE = 2.7, 5.05, 8.35

    # --- fachada a la plaza (este): baja retranqueada y alta volada
    baja = Marco.entre(at(0, -jet), at(L, -jet), z)
    alta = Marco.entre(at(0, 0), at(L, 0), z)
    vb = [Hueco(a, 1.25, 1.1, 1.08) for a in (1.95, 4.35, 6.75)]
    pu = Hueco(8.62, .12, 1.0, 2.15)
    va = [Hueco(1.78, 3.72, 1.12, 1.02), Hueco(4.3, 3.72, 1.12, 1.02), Hueco(6.75, 3.72, 1.12, 1.02), Hueco(8.65, 3.82, .52, .95)]
    m.muro(baja, 0, L, .32, B1, vb + [pu], "c_madera_tabla", grano)
    tablas(m, baja, .32, B1, lambda b: (0, L), [(h.a - h.w / 2 - .02, h.a + h.w / 2 + .02, h.b - .02, h.b + h.h + .02) for h in vb + [pu]], gris)
    m.muro(baja, 0, L, -.8, .32, (), "c_granito", "#6d665c", c=.04)
    m.caja(baja, -.02, L + .02, -.6, .3, .0, .06, "c_granito", "#6a6258", sin=("abajo",))
    with m.en(0):
        for b0, alto_h in ((-.12, .15), (.04, .13), (.18, .12)):      # zócalo de piedra en hiladas
            a = .05
            while a < L - .1:
                w = min(az.uniform(.28, .62), L - .05 - a)
                m.cajas(baja, [(a, a + w - .015, b0, b0 + alto_h - .012, .04, .085 + az.uniform(0, .015))], "c_granito", varia("#6d665d", .1, az), bisel=.015)
                a += w
    for h in vb:                                                    # rombos abajo, contraventanas de tablas cerradas
        rombos(m, baja, h)
        contras(m, baja, h.a - h.w / 2 - .02, h.a - .006, h.b, h.b + h.h, c=.085)
        contras(m, baja, h.a + .006, h.a + h.w / 2 + .02, h.b, h.b + h.h, c=.085)
    m.puerta(baja, pu, 1, "#565249", "c_madera", paneles=(), tirador="c_hierro", color_marco="#3f3e38", slot_marco="c_pintura")
    with m.en(0):
        m.cajas(baja, [(8.22 + i * .16, 8.245 + i * .16, .35 + j * .24, .375 + j * .24, -.14, -.122) for i in range(6) for j in range(8)], "c_hierro", "#151515")
        for i in range(5):
            for j in range(13):
                m.cajas(baja, [(8.2 + i * .2, 8.215 + i * .2, .25 + j * .15, .265 + j * .15, -.165, -.15)], "c_hierro", "#1b1b1b")
    m.escalones(baja, 8.05, 9.2, -.1, .14, .3, "c_granito", "#8a8378")
    # reja de la derecha y número
    m.verja(baja, 9.2, L - .05, .1, 2.2, .09, .014, color="#1c1c1c", c=.05, puntas=False, travesanos=(.05, .5, .97))
    m.caja(baja, 8.45, 8.8, 2.34, 2.5, .02, .04, "c_negro")
    m.caja(baja, 9.25, 9.9, 1.25, 1.45, .07, .09, "c_pintura", "#9c241c")     # cartel rojo ENTRANCE
    # vuelo del piso alto
    m.caja(alta, 0, L, B1, B1 + .2, -jet, .03, "c_madera", "#3f3d36", sin=())
    for a in (.1, 3.1, 5.4, 7.7, L - .1):
        m.caja(alta, a - .11, a + .11, B1 - .2, B1, -jet, -.04, "c_madera", "#3f3d36", sin=())
    for a in (.05, L - .05):                                        # gotas torneadas en las esquinas
        p = alta.p(a, B1 - .42, -.04)
        m.torno(tuple(p), [(0, 0), (.09, .06), (.06, .14), (.12, .26), (.05, .42)], "c_madera", "#3f3d36", n=10)
    m.muro(alta, 0, L, B1 + .2, ALERO, va, "c_madera_tabla", grano)
    tablas(m, alta, B1 + .2, ALERO, lambda b: (0, L), [(h.a - h.w / 2 - .08, h.a + h.w / 2 + .08, h.b - .09, h.b + h.h + .09) for h in va], gris)
    for h in va:
        rombos(m, alta, h, hojas=1 if h.w < .7 else 2)
        an_ = .42 if h.w > .7 else .34
        contras(m, alta, h.a - h.w / 2 - an_ - .05, h.a - h.w / 2 - .05, h.b, h.b + h.h)
        contras(m, alta, h.a + h.w / 2 + .05, h.a + h.w / 2 + .05 + an_, h.b, h.b + h.h)

    # --- hastial sur (al jardín) y norte (medianera con el bloque alto)
    for a_, c_, vent in ((0.0, 0.0, [(1.5, 3.7), (3.0, 6.0)]), (L, -D, [])):
        p, q = (at(0, -D), at(0, 0)) if a_ == 0 else (at(L, 0), at(L, -D))
        vuela = .15 if a_ == 0 else 0.0
        g = Marco.entre(p, q, z)
        W = D
        hs = [Hueco(a, b, .62, .85) for a, b in vent]
        m.muro(g, 0, W, -.8, ALERO, hs, "c_madera_tabla", grano)
        tablas(m, g, .3, ALERO, lambda b: (0, W), [(h.a - .33, h.a + .33, h.b - .02, h.b + .87) for h in hs], gris)
        for h in hs:
            contras(m, g, h.a - .31, h.a + .31, h.b, h.b + h.h, c=-.02)
        if vuela:
            m.caja(g, 0, W, ALERO - .05, ALERO + .1, 0, vuela + .02, "c_madera", "#3f3d36", sin=())
            for x in (.02, W - .02):
                m.torno(tuple(g.p(x, ALERO - .45, vuela - .03)), [(0, 0), (.1, .07), (.06, .16), (.13, .28), (.07, .45)], "c_madera", "#4a463c", n=8)
            tri_ = np.array([g.p(0, ALERO + .1, vuela), g.p(W, ALERO + .1, vuela), g.p(W / 2, CUMBRE, vuela)])
            m.tri(tri_[None], "c_madera_tabla", grano)
            tablas(m, g, ALERO + .1, CUMBRE - .1, lambda b: (W / 2 * (b - ALERO) / (CUMBRE - ALERO), W - W / 2 * (b - ALERO) / (CUMBRE - ALERO)), color=gris, c=vuela)
    pol = cuadro(at(0, 0), u, L, D)                                   # planta para la cubierta: largo = frente
    dos_aguas(m, pol, z + ALERO, z + CUMBRE, "#857a6c", hastial="c_madera_tabla", color_h=gris, tablado=True, vuelo=.22)
    m.cornisa(alta, 0, L, ALERO - .2, CORNISA, .16, .2, "c_pintura", "#3f3d36")
    for a in (.14, L - .2):
        m.bajante(alta, a, B1 + .25, ALERO - .15, color="#3a3934", d=.09)
    m.bajante(baja, .45, 0, B1, color="#3a3934", d=.09)

    # --- pared trasera (oeste) del cuerpo principal
    tr = Marco.entre(at(L, -D), at(0, -D), z)
    vt = [Hueco(L - 2.4, 1.15, 1.2, 1.05), Hueco(L - 2.4, 3.7, 1.2, 1.05)]
    m.muro(tr, 0, L, -.8, ALERO, vt, "c_madera_tabla", grano)
    tablas(m, tr, .3, ALERO, lambda b: (0, L), [(h.a - .63, h.a + .63, h.b - .03, h.b + 1.08) for h in vt], gris)
    for h in vt:
        rombos(m, tr, h)
        contras(m, tr, h.a - 1.08, h.a - .66, h.b, h.b + h.h)
        contras(m, tr, h.a + .66, h.a + 1.08, h.b, h.b + h.h)

    # --- cuerpo trasero (en L), al oeste de la mitad norte
    LE, LN, a0 = 4.8, L - 5.15, 5.15
    cs = Marco.entre(at(a0, -D - LE), at(a0, -D), z)                 # cara sur del ala: puerta y ventanas
    vs = [Hueco(1.05, 1.15, .75, 1.05), Hueco(1.1, 3.35, .9, 1.15), Hueco(3.45, 3.35, .9, 1.15)]
    pe = Hueco(3.0, .35, .95, 2.0)
    m.muro(cs, 0, LE, -.8, 4.95, vs + [pe], "c_madera_tabla", grano)
    tablas(m, cs, .3, 4.95, lambda b: (0, LE), [(h.a - h.w / 2 - .03, h.a + h.w / 2 + .03, h.b - .03, h.b + h.h + .03) for h in vs + [pe]], gris)
    for h in vs:
        m.ventana(f=cs, h=h, tipo="guillotina", color="#45443e", paneles=(3, 3))
        contras(m, cs, h.a - h.w / 2 - .38, h.a - h.w / 2 - .03, h.b, h.b + h.h)
        contras(m, cs, h.a + h.w / 2 + .03, h.a + h.w / 2 + .38, h.b, h.b + h.h)
    m.puerta(cs, pe, 1, "#4a483f", "c_madera", paneles=(), tirador="c_hierro")
    m.escalones(cs, 2.4, 3.6, -.1, .37, .28, LADRILLO, "#834e3f")
    for a in (2.45, 3.55):
        m.barras([cs.p(a, .95, .1), cs.p(a, .1, .75)], [cs.p(a, 1.25, .1), cs.p(a, .95, .75)], .03, "c_hierro", "#1b1b1b")
    m.caja(cs, 0, LE, 2.62, 2.8, 0, .3, "c_madera", "#3f3d36", sin=())
    co = Marco.entre(at(L, -D - LE), at(a0, -D - LE), z)             # hastial oeste del ala
    vo = [Hueco(1.1, 3.4, .8, 1.1), Hueco(3.6, 3.4, .8, 1.1), Hueco(3.6, 1.2, .8, 1.1)]
    m.muro(co, 0, LN, -.8, 4.95, vo, "c_madera_tabla", grano)
    tablas(m, co, .3, 4.95, lambda b: (0, LN), [(h.a - .43, h.a + .43, h.b - .03, h.b + 1.13) for h in vo], gris)
    for h in vo:
        m.ventana(f=co, h=h, tipo="guillotina", color="#45443e", paneles=(3, 3))
        contras(m, co, h.a - .75, h.a - .42, h.b, h.b + 1.1)
        contras(m, co, h.a + .42, h.a + .75, h.b, h.b + 1.1)
    cn = Marco.entre(at(L, -D), at(L, -D - LE), z)
    m.muro(cn, 0, LE, -.8, 4.95, (), "c_madera_tabla", grano)
    pola = cuadro(at(a0, -D - LE), -n * -1, LE + .9, LN)            # cumbrera este-oeste
    dos_aguas(m, pola, z + 4.95, z + 7.4, "#80766a", vuelo=.2)
    g = Marco.entre(at(L, -D - LE), at(a0, -D - LE), z + 4.95)
    m.tri(np.array([g.p(0, 0), g.p(LN, 0), g.p(LN / 2, 2.45)])[None], "c_madera_tabla", grano)
    tablas(m, g, 0, 2.35, lambda b: (LN / 2 * b / 2.45, LN - LN / 2 * b / 2.45), color=gris)

    # --- chimenea de ladrillo (detrás, al norte)
    cx, cy = at(8.7, -D + .4)
    chimenea(m, cx, cy, z + 4, z + 10.3, 1.5, .9, "#854536")

    # --- letrero colgado, bandera y faroles
    s = alta.p(.35, 3.0, 0)
    m.barras([s, s + alta.n * .75 + [0, 0, 0]], [s + alta.n * .75, s + alta.n * .75 - [0, 0, .12]], .035, "c_hierro", "#111111")
    m.caja(Marco((s + alta.n * .42 - [0, 0, .75])[:], alta.n), -.3, .3, 0, .62, -.025, .025, "c_pintura", "#141414", sin=())
    m.caja(Marco((s + alta.n * .42 - [0, 0, .75])[:], alta.n), -.22, .22, .35, .39, -.028, .028, "c_dorado", None, sin=())
    a = alta.p(3.1, 3.55, .05)
    b = a + alta.n * 1.5 + [0, 0, .55]
    m.barras(a, b, .05, "c_pintura", BLANCO, lados=8)
    ban = Marco(b - [0, 0, .02], alta.n * -1)                        # bandera de 13 franjas colgando del asta
    for i in range(13):
        m.caja(ban, .04 + i * .065, .04 + (i + 1) * .065, -1.55, 0, -.004, .004, "c_lona", "#a12a2a" if i % 2 == 0 else "#e9e6dd", sin=())
    m.caja(ban, .04, .50, -.62, 0, -.007, .007, "c_lona", "#22305c", sin=())
    farol(m, *at(-.4, 1.0), z)

    # --- tapia del jardín a la calle, con portón, y patio de ladrillo
    for a0_, a1_ in ((-13.6, -8.4), (-7.0, -.05)):
        t = Marco.entre(at(a0_, -.15), at(a1_, -.15), z)
        l = a1_ - a0_
        m.caja(t, 0, l, -.8, 3.0, -.32, 0, LADRILLO, "#8b5545", sin=("abajo",))
        m.caja(t, -.02, l + .02, 3.0, 3.12, -.38, .06, PIEDRA, "#8d877c", sin=())
        for x in (0, l - .45):
            m.caja(t, x, x + .45, 0, 3.4, -.40, .08, LADRILLO, "#834e3f", sin=("abajo",))
            m.caja(t, x - .05, x + .5, 3.4, 3.52, -.45, .13, PIEDRA, "#8d877c", sin=())
    r = Marco.entre(at(-8.4, -.3), at(-7.0, -.3), z)
    m.verja(r, 0, 1.4, .05, 2.2, .11, .02, color="#171717")
    patio = [at(-13.6, -.5), at(-.1, -.5), at(-.1, -D), at(a0, -D), at(a0, -D - LE - 1.2), at(-13.6, -D - LE - 1.2)][::-1]
    pp = np.array(patio)
    if geo.area(pp) < 0:
        pp = pp[::-1]
    m.tri(np.column_stack([pp, np.full(len(pp), z + .04)])[triangular(pp)], LADRILLO, "#865a4a")
    def mancha(a_, c_, ra, rc, alto_, color, lados=26):
        t_ = np.linspace(0, 2 * math.pi, lados + 1)[:-1]
        r_ = 1 + az.uniform(-.22, .12, lados)
        q = np.array([at(a_ + math.cos(x) * ra * k, c_ + math.sin(x) * rc * k) for x, k in zip(t_, r_)])
        if geo.area(q) < 0:
            q = q[::-1]
        o_ = q.mean(0)
        for p_, s_ in zip(q, np.roll(q, -1, 0)):
            m.tri(np.array([[*o_, z + alto_], [*p_, z + alto_], [*s_, z + alto_]])[None], "c_estuco_viejo", color)
    for a_, c_, la_, an_ in ((-12.6, -4.6, 4.6, 3.4), (-12.6, -11.0, 4.6, 5.2), (-6.8, -11.0, 3.6, 3.0), (-3.0, -12.4, 6.0, 1.4)):
        ca_, cc_ = a_ + la_ / 2, c_ + an_ / 2
        mancha(ca_, cc_, la_ * .56, an_ * .56, .06, "#6b7a3a")
        for _ in range(int(la_ * an_ * .5)):
            mancha(ca_ + az.uniform(-.38, .38) * la_, cc_ + az.uniform(-.38, .38) * an_, az.uniform(.18, .55), az.uniform(.14, .45), .064 + az.uniform(0, .003),
                   varia("#94855a" if az.random() < .55 else "#57692f", .1, az), 13)
        with m.en(0, 1):                                             # vallita blanca de alambre en arcos
            for p_, q_ in (((a_, c_), (a_ + la_, c_)), ((a_ + la_, c_), (a_ + la_, c_ + an_)), ((a_ + la_, c_ + an_), (a_, c_ + an_)), ((a_, c_ + an_), (a_, c_))):
                p3, q3 = np.array([*at(*p_), z + .06]), np.array([*at(*q_), z + .06])
                nn = max(1, int(np.linalg.norm(q3 - p3) / .25))
                for k in range(nn):
                    s0_, s1_ = p3 + (q3 - p3) * k / nn, p3 + (q3 - p3) * (k + 1) / nn
                    sm = (s0_ + s1_) / 2 + [0, 0, .34]
                    m.barras([s0_, s0_ + [0, 0, .24], sm], [s0_ + [0, 0, .24], sm, s1_ + [0, 0, .24]], .018, "c_pintura", "#e8e6de")
    with m.en(0, 1):                                                 # espiga de las sendas
        for a_, c_, la_, an_ in ((-8.0, -11.0, 1.2, 9.8), (-12.6, -5.8, 11.0, 1.2)):
            for i in range(int(la_ / .2)):
                for j in range(int(an_ / .2)):
                    g = Marco.entre(at(a_ + i * .2, c_ + j * .2), at(a_ + i * .2 + .2, c_ + j * .2), z)
                    giro = 45 if (i + j) % 2 else -45
                    h_ = g.mueve(.1, 0, -.1, giro)
                    m.caja(h_, -.11, .11, .05, .062, -.05, .05, LADRILLO, varia("#8c5544", .14, az), sin=("abajo",))
    ca = Marco.entre(at(a0 - 1.25, -D - LE - .15), at(a0 - .05, -D - LE - .15), z)        # caseta gris junto al ala
    m.caja(ca, 0, 1.2, 0, 2.25, -1.3, 0, "c_pintura", "#737b80", sin=("abajo",))
    m.caja(ca, -.06, 1.26, 2.25, 2.34, -1.36, .08, "c_pintura", "#5d646a", sin=())
    m.caja(ca, .25, .95, .05, 1.95, 0, .02, "c_pintura", "#666e73")
    for a_, c_, l_, alto_ in ((-9.0, -5.6, 3.4, .55), (-5.4, -6.4, 2.2, .40), (-3.0, -7.2, 2.4, .25)):     # murete escalonado
        g = Marco.entre(at(a_, c_), at(a_ + l_, c_), z)
        m.caja(g, 0, l_, 0, alto_, -.28, 0, LADRILLO, "#865343", sin=("abajo",))
        m.caja(g, -.02, l_ + .02, alto_, alto_ + .08, -.32, .03, LADRILLO, "#74473a", sin=())
    ra = Marco.entre(at(1.2, -D - 2.2), at(a0 - .1, -D - 2.2), z)                        # rampa con barandilla
    lr = a0 - 1.3
    m.cuad([ra.p([0, lr, lr, 0], [.05, .34, .34, .05], [0, 0, -1.1, -1.1])], LADRILLO, "#835344")
    for c_ in (0, -1.1):
        m.barras([ra.p(0, 1.0, c_)], [ra.p(lr, 1.29, c_)], .045, "c_hierro", "#161616")
        m.barras([ra.p(x, .05 + .29 * x / lr, c_) for x in np.linspace(0, lr, 5)], [ra.p(x, 1.0 + .29 * x / lr, c_) for x in np.linspace(0, lr, 5)], .03, "c_hierro", "#161616")
    for a_, c_, l_ in ((-9.8, -9.3, 2.4), (-6.6, -8.2, 2.0), (-4.0, -8.9, 1.6)):                          # vallitas blancas de celosía
        g = Marco.entre(at(a_, c_), at(a_ + l_, c_), z)
        with m.en(0, 1):
            for x in np.arange(0, l_ - .3, .16):
                m.barras([g.p(x, .03), g.p(x + .3, .03)], [g.p(x + .3, .36), g.p(x, .36)], .022, "c_pintura", "#e4e2da")
    for _ in range(1500):                                                               # arbusto grande y redondo contra la tapia
        d_ = az.normal(size=3)
        d_ /= np.linalg.norm(d_)
        p = np.array([*at(-4.6, -1.9), z + .72]) + d_ * [1.85, 1.6, .74] * az.uniform(.55, 1) * (1 + .22 * math.sin(7 * d_[0]) * math.sin(6 * d_[2] + 1))
        e1 = np.cross(d_, [0, 0, 1.0]) + 1e-3
        e1 /= np.linalg.norm(e1)
        e2 = np.cross(d_, e1)
        m.tri(np.array([[p - e1 * .13, p + e2 * .09, p + e1 * .13], [p + e1 * .13, p - e2 * .09, p - e1 * .13]]), "c_pintura", varia("#55752f", .22, az))
    for a_, alto_ in ((5.6, 11.4), (7.2, 9.6)):
        chimenea(m, *at(a_, -D - LE - .35), z, z + alto_, .75, .6, "#8a4836")
    le = Marco.entre(at(1.9, -D - LE - 1.1), at(3.9, -D - LE - 1.1), z)                   # cartel GIFT SHOP
    m.caja(le, 0, 2.0, 2.5, 3.0, -.05, 0, "c_pintura", "#e9e5da", sin=())
    for c_ in (.05, 1.9):
        m.caja(le, c_, c_ + .06, 0, 2.5, -.05, 0, "c_hierro", "#161616")
    rotulo(m, le, .13, 2.62, "GIFT SHOP", .046, "#1c1c1c")
    bx, by = at(-3.0, -5.4)                                          # fuente de bomba de hierro y barril
    m.torno((bx, by, z), [(.3, 0), (.3, .08), (.15, .12), (.14, 1.35), (.2, 1.4), (.2, 1.55), (0, 1.6)], "c_hierro", "#1d1e1d", n=12)
    m.barras([bx, by, z + 1.2], [bx + .55, by + .1, z + .75], .05, "c_hierro", "#1d1e1d")
    m.caja(Marco((bx + .15, by, z), (1, 0)), 0, .9, .05, .5, -.3, .3, "c_hierro", "#262725", sin=())
    bx, by = at(-.6, -3.4)
    m.torno((bx, by, z), [(.27, 0), (.34, .42), (.27, .84), (0, .84)], "c_madera", "#6b4a30", n=14)
    # escalera de hierro al fondo, junto al bloque
    base = Marco.entre(at(2.0, -D - LE - 1.5), at(4.9, -D - LE - 1.5), z)
    for i in range(16):
        m.caja(base, i * .18, i * .18 + .26, .18 * i + .14, .18 * i + .18, -.9, 0, "c_hierro", "#161616", sin=())
    for c in (0, -.9):
        m.barras([base.p(0, 1.1, c)], [base.p(2.9, 4.0, c)], .04, "c_hierro", "#161616")
        m.barras([base.p(x, x + .15, c) for x in np.arange(0, 2.9, .36)], [base.p(x, x + 1.1, c) for x in np.arange(0, 2.9, .36)], .018, "c_hierro", "#161616")


# ============================================================ vecinos de North Square

def bloque_alto():
    """15-17 North Square: mirador corrido de madera gris oscura de cuatro plantas sobre dos escaparates, con el chaflán a la derecha."""
    m = pz.malla("north_sq_15")
    pol = np.array(ED[1317]["p"])
    z = suelo(pol)
    ciegos = tuple(i for i, (g, _) in enumerate(marcos_de(pol, z)) if max(float(g.n[:2] @ (-.33, -.94)), float(g.n[:2] @ (-.94, .33))) > .6)
    fr = mira_a(pol, (.94, -.33))
    bloque(m, pol, z, 16.45, 5, "#7c4c41", paso=2.6, tienda=(), peto=.0, cornisa="#3c3f40", lados_ciegos=ciegos, color_ciego="#5a433a", omitir=(fr,))
    jj = mira_a(pol, (-.33, -.94))
    g, gl = marcos_de(pol, z)[jj]
    vn = Hueco(gl * .8, 10.0, .8, 1.3)
    m.caja(g, vn.a - .4, vn.a + .4, vn.b, vn.b + vn.h, .0, .02, "c_negro")
    m.ventana(g, Hueco(vn.a, vn.b, vn.w, vn.h, prof=-.03), "guillotina", "#4b3a30")
    if gl > 3.4:
        m.escalera_incendios(g, gl / 2 - 1.6, gl / 2 + 1.6, [3.9 + 2.9 * k for k in range(5)])
    f, l = marcos_de(pol, z)[fr]
    gris, osc = "#4c4640", "#433d38"
    B0, P, N = 3.7, 3.15, 4
    tope = B0 + P * N
    arriba = []
    esc = [Hueco(l * .24, .5, l * .34, 2.6), Hueco(l * .76, .5, l * .34, 2.6)]
    ent = Hueco(l * .5, .1, l * .14, 2.9, prof=.9)
    m.muro(f, 0, l, -1.5, 16.45, arriba + esc + [ent], LADRILLO, "#7c4c41")
    for h in arriba:
        m.ventana(f, h, "guillotina", "#d6d0c2", paneles=(2, 2))
        m.dintel(f, h, .2, PIEDRA, "#b9ae9a")
    for h in esc:
        m.escaparate(f, h, "#33383a", lunas=2)
    m.puerta(f, ent, 2, "#2f3436")
    m.cornisa(f, 0, l, 16.45, CORNISA, .35, .45, "c_pintura", "#3c3f40")
    vuelo, ch = .62, .75
    caras = [Marco.entre(f.p(.1, 0, 0)[:2], f.p(.1, 0, vuelo)[:2], z), Marco.entre(f.p(.1, 0, vuelo)[:2], f.p(l - .1 - ch, 0, vuelo)[:2], z),
             Marco.entre(f.p(l - .1 - ch, 0, vuelo)[:2], f.p(l - .1, 0, 0)[:2], z)]
    for g in caras:
        gw = float(np.linalg.norm(g.p(0, 0)[:2] - g.p(1, 0)[:2]))
        gw = vuelo if g is caras[0] else (l - .2 - ch if g is caras[1] else math.hypot(ch, vuelo))
        n = 3 if g is caras[1] else (1 if g is caras[2] else 0)
        hs = [Hueco(gw * (k + .5) / n, B0 + P * p + 1.05, min(1.5, gw / n - .45), 1.75, prof=.14) for k in range(n) for p in range(N)]
        m.muro(g, 0, gw, B0, tope, hs, "c_pintura", gris)
        for h in hs:
            m.ventana(g, h, "guillotina", "#cfccc0", paneles=(3, 2), paneles_abajo=(1, 1))
            for x in (h.a - h.w / 2 - .15, h.a + h.w / 2 + .15):
                for dx in (-.075, .075):
                    m.caja(g, x + dx - .05, x + dx + .05, h.b - .05, h.b + h.h + .12, 0, .11, "c_pintura", gris, bisel=.02)
        for p in range(N):
            y = B0 + P * p
            for yy in (y, y + .82):
                m.caja(g, 0, gw, yy, yy + .09, 0, .07, "c_pintura", osc, sin=())
            paso = .52
            for i in range(max(1, int(gw / paso))):
                x = (i + .5) * gw / max(1, int(gw / paso))
                with m.en(0, 1):
                    if p == 2:                                          # rectángulos con orejas
                        for a_, b_, c_, d_ in ((-.21, .21, .2, .28), (-.21, .21, .66, .74), (-.21, -.13, .2, .74), (.13, .21, .2, .74)):
                            m.caja(g, x + a_, x + b_, y + c_, y + d_, 0, .09, "c_pintura", gris)
                        for dx in (-.19, .19):
                            for dy in (.25, .66):
                                m.caja(g, x + dx - .06, x + dx + .06, y + dy - .06, y + dy + .06, .0, .11, "c_pintura", gris)
                    else:                                               # rombos y triángulos
                        P_ = [(x - .2, y + .46), (x, y + .13), (x + .2, y + .46), (x, y + .79)]
                        for p0_, p1_ in zip(P_, P_[1:] + P_[:1]):
                            m.barras(g.p(*p0_, .05), g.p(*p1_, .05), .075, "c_pintura", gris)
                        for dx in (-.25, .25):
                            for dy, s in ((.11, 1), (.81, -1)):
                                m.tri(np.array([g.p(x + dx - .09, y + dy, .025), g.p(x + dx + .09, y + dy, .025), g.p(x + dx, y + dy + .18 * s, .025)])[None][:, ::s], "c_pintura", gris)
        m.cornisa(g, 0, gw, tope - .05, CORNISA, .3, .5, "c_pintura", gris, dentellon=.12)
        m.moldura(g, 0, gw, B0 - .22, IMPOSTA, .1, .22, "c_pintura", osc)
    for g, ab in ((caras[1], False),):
        gw = l - .2 - ch
        m.tapa(f, [(.1, 0), (.1, vuelo), (l - .1 - ch, vuelo), (l - .1, 0)], tope + .45, "c_cubierta", "#3c3f40")
        m.tapa(f, [(.1, 0), (.1, vuelo), (l - .1 - ch, vuelo), (l - .1, 0)], B0 - .22, "c_pintura", osc, abajo=True)


def pierce():
    """Casa Pierce-Hichborn (29 North Square), hacia 1711: ladrillo, tres plantas, cuatro calles al jardín."""
    m = pz.malla("pierce_hichborn")
    pol = np.array(ED[1313]["p"])
    z = suelo(pol)
    # planta real: rectángulo largo entre la calle y el fondo
    a, b = np.array([71.9, -562.6]), np.array([61.4, -547.3])
    u = (b - a) / np.linalg.norm(b - a)
    L, W = float(np.linalg.norm(b - a)), 6.2
    pol = cuadro(a, u, L, W)
    alto = 8.6
    for i, (f, l) in enumerate(marcos_de(pol, z)):
        n = 4 if l > 8 else 2
        if i == 1:                                                   # medianera del fondo
            n = 0
        hs = [Hueco((k + .5) * l / max(n, 1), b_, .95, h_, flecha=.12) for k in range(n) for b_, h_ in ((1.05, 1.55), (3.85, 1.55), (6.6, 1.3))]
        if i == 0 and n:                                             # puerta en el lado del jardín
            hs = [h for h in hs if not (h.b < 2 and abs(h.a - l * .625) < .1)]
            pu = Hueco(l * .625, .15, 1.05, 2.75, flecha=.15)
            hs.append(pu)
        else:
            pu = None
        m.muro(f, 0, l, -1.0, alto, hs, LADRILLO, "#875141")
        for h in hs:
            if h is pu:
                m.puerta(f, h, 1, "#2e2224", montante=.5, color_marco="#7e4648", slot_marco="c_pintura")
            else:
                m.ventana(f, h, "guillotina", "#7e4648", paneles=(4, 3))
                m.alfeizar(f, h, "c_pintura", "#7e4648")
                m.recercado(f, h, .2, .04, slot=LADRILLO, color="#743f32", hasta_abajo=False)
        for b_ in (3.15, 5.95):
            m.caja(f, 0, l, b_, b_ + .2, 0, .06, LADRILLO, "#743f32")
        m.cornisa(f, 0, l, alto - .25, CORNISA, .25, .3, "c_pintura", "#8a8272")
    dos_aguas(m, pol, z + alto, z + alto + 2.3, "#62594f", hastial=LADRILLO, color_h="#875141", vuelo=.2)
    for t in (.3, L - .5):
        p = np.array(pol[0]) + u * t + np.array([-u[1], u[0]]) * W / 2
        chimenea(m, p[0], p[1], z + alto, z + alto + 3.6, .7, 1.3)


def mariners():
    """Mariners' House (11 North Square): cinco ventanas de seis sobre seis por planta, bajo de granito, buhardillas, linterna octogonal, ancla y bandera."""
    m = pz.malla("mariners_house")
    pol = np.array(ED[1224]["p"])
    z = suelo(pol)
    fr = mira_a(pol, (.95, -.3))
    ALTO = 14.2
    bloque(m, pol, z, ALTO, 4, "#824b3e", paso=2.4, peto=.0, cornisa="#3a3531", omitir=(fr,))
    f, l = marcos_de(pol, z)[fr]
    verde, pardo, gran = "#2e4136", "#7d6654", "#a39a89"
    plantas = ((4.55, 2.5), (7.95, 2.15), (11.05, 1.8))
    hs = [Hueco(l * (k + .5) / 5, b, min(1.15, l / 5 - .6), h) for k in range(5) for b, h in plantas]
    xp = l * 2 / 5
    door = Hueco(xp, .5, 1.7, 2.9, prof=.55)
    vent = [Hueco((a_ + b_) / 2, .65, b_ - a_, 2.75) for a_, b_ in ((.5, xp - 1.6), (xp + 1.6, l - .5))]
    m.muro(f, 0, l, 3.8, ALTO, hs, LADRILLO, "#824b3e")
    m.muro(f, 0, l, -1.2, 3.8, vent + [door], GRANITO, gran)
    m.caja(f, 0, l, 3.45, 3.9, 0, .1, GRANITO, "#b8ae9c")
    m.caja(f, 0, l, -.6, .45, 0, .08, GRANITO, "#7a7266")
    for h in hs:
        m.ventana(f, h, "guillotina", verde, paneles=(3, 2))
        m.alfeizar(f, h, "c_pintura", verde)
        m.dintel(f, h, .24, "c_arenisca", pardo)
    for h in vent:
        m.escaparate(f, h, "#6e3826", slot="c_madera", lunas=3, zocalo=.45, slot_zocalo="c_madera", color_zocalo="#6e3826")
        for k in range(3):
            x = h.a - h.w / 2 + h.w * k / 3
            with m.en(0):
                for j in range(1, 3):
                    m.caja(f, x + h.w / 9 * j - .012, x + h.w / 9 * j + .012, h.b + .5, h.b + h.h, -h.prof - .02, -h.prof, "c_madera", "#6e3826")
                for yy in np.arange(h.b + .9, h.b + h.h - .1, .42):
                    m.caja(f, x, x + h.w / 3, yy, yy + .024, -h.prof - .02, -h.prof, "c_madera", "#6e3826")
    m.puerta(f, door, 2, "#5a3020", montante=.55)
    m.escalones(f, xp - 1.2, xp + 1.2, -.2, .5, .32, GRANITO, gran)
    # bajante, asta con bandera y ancla blanca
    xb = l * 2 / 5
    m.barras([f.p(xb + .25, 4.2, .1), f.p(xb, ALTO - .2, .1)], [f.p(xb, 3.8, .1), f.p(xb, 4.2, .1)], .1, "c_pintura", "#b9b6ae", lados=6)
    m.barras([f.p(xp + 1.5, 5.0, .05)], [f.p(xp + 1.5, 6.3, 1.5)], .08, "c_pintura", "#e4e0d4", lados=6)   # brazo del ancla
    an = lambda a, b: f.p(xp + 1.5 + a, b + 2.1, 1.5)
    blanco = "#ece9de"
    m.barras([an(0, 3.55), an(-.3, 4.15)], [an(0, 4.45), an(.3, 4.15)], .09, "c_pintura", blanco, lados=6)
    t_ = np.linspace(-2.1, 2.1, 10)
    arc = np.array([an(math.sin(a_) * .45, 3.95 - math.cos(a_) * .42) for a_ in t_])
    m.barras(arc[:-1], arc[1:], .09, "c_pintura", blanco, lados=6)
    m.cornisa(f, 0, l, ALTO - .2, CORNISA, .25, .22, "c_pintura", "#3a3531")
    # cubierta inclinada con cinco buhardillas de frontón en triángulo
    m.cuad([f.p([0, l, l, 0], [ALTO, ALTO, ALTO + 2.0, ALTO + 2.0], [0.05, 0.05, -2.6, -2.6])], "c_pizarra", "#4e5052")
    for s, x in ((0, 0.0), (1, l)):
        tri = np.array([f.p(x, ALTO, .05), f.p(x, ALTO, -2.6), f.p(x, ALTO + 2.0, -2.6)])
        m.tri(tri[None] if s else tri[None][:, ::-1], LADRILLO, "#824b3e")
    for k in range(5):
        x = l * (k + .5) / 5
        g = f.mueve(x, ALTO + .3, -.55)
        v_ = Hueco(0, .15, .6, .85, prof=.06)
        m.muro(g, -.5, .5, 0, 1.15, [v_], "c_pintura", "#453d36", orla=0)
        m.ventana(g, v_, "guillotina", verde, paneles=(2, 2))
        for s in (-.5, .5):
            m.cuad([g.p([s] * 4, [0, 1.15, 1.15, 0], [0, 0, -1.6, -1.0])], "c_pintura", "#453d36")
        m.fronton(g, -.6, .6, 1.15, .45, "c_pintura", "#453d36", vuelo=.12, grueso=.08)
        m.cuad([g.p([-.62, 0, 0, -.62], [1.15, 1.62, 1.62, 1.15], [.1, .1, -1.8, -1.8]), g.p([0, .62, .62, 0], [1.62, 1.15, 1.15, 1.62], [.1, .1, -1.8, -1.8])], "c_pizarra", "#46484a")
    cen = f.p(l * .66, ALTO + 2.0, -5.0)
    pol8 = [np.array([cen[0] + 1.9 * math.cos(k * math.pi / 4 + math.pi / 8), cen[1] + 1.9 * math.sin(k * math.pi / 4 + math.pi / 8)]) for k in range(8)]
    for g, gl in marcos_de(pol8, cen[2] - .6):
        h = Hueco(gl / 2, .7, gl * .6, .9, flecha=gl * .15)
        m.muro(g, 0, gl, 0, 1.9, [h], "c_pintura", "#4a3f35", orla=0)
        m.ventana(g, h, "guillotina", "#5a4c40", paneles=(2, 2))
        m.cornisa(g, -.06, gl + .06, 1.75, CORNISA, .18, .25, "c_pintura", "#3d342c")
    m.torno((cen[0], cen[1], cen[2] + 1.4), [(2.1, 0), (1.2, .45), (.3, .65), (.1, .75), (.08, 1.3), (0, 1.4)], "c_pizarra", "#3d3c3a", n=8, suave=20)


def rombo(m, f, a, b, w, h, c, color):
    m.cuad([f.p([a, a + w / 2, a, a - w / 2], [b - h / 2, b, b + h / 2, b], c)], "c_pintura", color)


def oculo(m, f, a, b, r, c):
    t_ = np.linspace(0, 2 * math.pi, 25)
    for rr, g_, col in ((r, .16, "#d9d4c6"), (r * 1.4, .1, "#8d4636"), (r * 1.62, .09, "#c9c2b0")):
        aro = np.array([f.p(a + math.cos(x) * rr, b + math.sin(x) * rr, c + .06) for x in t_])
        m.barras(aro[:-1], aro[1:], g_, "c_pintura", col)
    disco = np.array([f.p(a + math.cos(x) * r, b + math.sin(x) * r, c + .02) for x in t_])
    o = f.p(a, b, c + .02)
    m.tri(np.stack([np.tile(o, (24, 1)), disco[:-1], disco[1:]], 1), "c_negro")
    for dx, dy in ((1, 0), (0, 1), (-1, 0), (0, -1)):
        lob = np.array([f.p(a + dx * r * .48 + math.cos(x) * r * .34, b + dy * r * .48 + math.sin(x) * r * .34, c + .07) for x in t_])
        m.barras(lob[:-1], lob[1:], .05, "c_pintura", "#d9d4c6")


def vidriera(m, f, h, c, marco="#d8d3c4"):
    """Ventana de medio punto de vidrio emplomado en rombos y color apagado, con recerco blanco ancho por todo el contorno."""
    z_ = c - h.prof
    a0, a1, b0 = h.a - h.w / 2, h.a + h.w / 2, h.b
    arr = b0 + h.h - h.flecha
    q = h.arco(14)
    m.cristal(f, 0, 0, 0, 0, z_, (a0, a1, b0, b0 + h.h), cortina=("nada", 0), contorno=np.vstack([[a0, b0], [a1, b0], q[::-1]]))
    with m.en(0, 1):
        for y in np.arange(b0 + .3, b0 + h.h - .12, .32):
            medio = h.w / 2 if y <= arr else math.sqrt(max(0, (h.w / 2) ** 2 - (y - arr) ** 2))
            m.caja(f, h.a - medio, h.a + medio, y, y + .022, z_ + .004, z_ + .016, "c_hierro", "#5d625c")
    for x in (a0 + h.w / 3, a1 - h.w / 3):
        m.caja(f, x - .02, x + .02, b0, arr, z_ - .01, z_ + .02, "c_pintura", marco)
    m.caja(f, a0, a1, arr - .03, arr + .03, z_ - .01, z_ + .02, "c_pintura", marco)
    m.recercado(f, h, .3, .11, slot="c_pintura", color=marco, c=c, hasta_abajo=True)
    m.alfeizar(f, h, "c_pintura", marco, c=c, orejas=.32)


def arcada(m, f, a, b, r, alto, c, color, grueso):
    q = Hueco(a, b, 2 * r, alto, flecha=alto).arco(22)
    P = np.array([f.p(x, y, c) for x, y in q])
    m.barras(P[:-1], P[1:], grueso, "c_piedra", color, lados=6)


def sacred_heart():
    """Sagrado Corazón (12 North Square): tres cuerpos con frontones curvos, óculos y medios puntos blancos (datos/investigacion/fachadas_north_square_hoy.md)."""
    m = pz.malla("sacred_heart")
    z = float(cota(117.6, -533.0))
    a, b = np.array([125.3, -527.5]), np.array([111.2, -536.6])
    front = Marco.entre(a, b, z)
    l = float(np.linalg.norm(b - a))
    fondo = 30.0
    esq = [a, a - front.n[:2] * fondo, b - front.n[:2] * fondo, b]
    rojo, blanco, piedra = "#67392f", "#d8d3c4", "#aaa496"
    alero, cumbre, atico = 19.5 - z, 22.8 - z, 24.8 - z
    for f, largo in marcos_de(esq, z):
        d = float(f.n[:2] @ front.n[:2])
        if abs(d) < .5:
            hs = [Hueco(largo * (k + .5) / 6, b_, 1.1, h_, flecha=.55) for k in range(6) for b_, h_ in ((1.0, 2.0), (4.6, 3.4))]
            m.muro(f, 0, largo, -3.5, alero, hs, LADRILLO, rojo)
            for h in hs:
                m.ventana(f, h, "guillotina", blanco, paneles=(3, 3))
                m.alfeizar(f, h, PIEDRA, piedra)
            m.cornisa(f, 0, largo, alero - .4, CORNISA, .3, .4, "c_piedra", piedra)
        elif d < 0:
            m.muro(f, 0, largo, -3.5, alero, (), LADRILLO, rojo)
    cuerpos = ((0, l * .28, 0.0), (l * .28, l * .72, .3), (l * .72, l, 0.0))
    for k, (a0, a1, c) in enumerate(cuerpos):
        w, mid = a1 - a0, (a0 + a1) / 2
        puertas = [Hueco(mid + dx, .35, 1.6, 2.45, flecha=.12, prof=.25) for dx in ((-w * .31, 0, w * .31) if k == 1 else ())]
        xs = (mid - w * .23, mid + w * .23) if k == 1 else (mid,)
        vs = [Hueco(x, 4.5, 1.75 if k == 1 else 1.95, 3.55 if k == 1 else 3.6, flecha=.875 if k == 1 else .97, prof=.22) for x in xs]
        altas = [Hueco(x, 9.35, 1.0, 1.85, flecha=.5, prof=.2) for x in xs] if k == 1 else []
        m.muro(front, a0, a1, -3.5, 4.1, puertas, GRANITO, "#85827c", c=c)
        m.muro(front, a0, a1, 4.1, 11.6 if k == 1 else 8.9, vs + altas, LADRILLO, rojo, c=c)
        m.caja(front, a0, a1, 3.75, 4.15, c, c + .16, GRANITO, "#97948e", sin=())
        if c:
            for x in (a0, a1):
                m.caja(front, x - .02, x + .02, -.5, 11.6, 0, c, LADRILLO, rojo, sin=())
        for h in puertas:
            m.puerta(front, h, 2, "#a67c4e", c=c)
            t_ = np.linspace(0, math.pi, 17)                         # tímpano tallado blanco sobre cada puerta
            arco_ = np.array([front.p(h.a + math.cos(x) * .82, 2.86 + math.sin(x) * .82, c + .2) for x in t_])
            o_ = front.p(h.a, 2.86, c + .2)
            m.tri(np.stack([np.tile(o_, (16, 1)), arco_[:-1], arco_[1:]], 1), "c_pintura", "#d5d0c0")
            m.barras(arco_[:-1], arco_[1:], .09, "c_pintura", "#e4dfd0")
            for x in t_[2:-2:2]:
                m.barras(o_, front.p(h.a + math.cos(x) * .6, 2.86 + math.sin(x) * .6, c + .23), .035, "c_pintura", "#aaa595")
        for h in vs + altas:
            vidriera(m, front, h, c)
        for h in vs:                                                 # arco entero de ladrillo sobre cada ventana
            r_ = h.w / 2 + .38
            arcada(m, front, h.a, h.b + h.h - h.flecha, r_, r_, c + .05, "#512f28", .24)
        m.caja(front, a0, a1, -.6, .75, c, c + .12, GRANITO, "#77746f", sin=("abajo",))
        for x in ([a0 + .25, a1 - .25, mid - w * .16, mid + w * .16] if k == 1 else [a0 + .25, a1 - .25]):
            m.caja(front, x - .22, x + .22, .75, 3.75, c, c + .14, GRANITO, "#8f8c86", sin=("abajo",))
        if k == 0:
            m.caja(front, a0 + .8, a1 - .8, 1.1, 3.2, c + .0, c + .025, GRANITO, "#706d68")
        m.cornisa(front, a0, a1, 8.35, CORNISA, .42, .55, "c_piedra", piedra, c=c, dentellon=.13)
        if k == 1:
            m.cornisa(front, a0, a1, 11.25, CORNISA, .42, .55, "c_piedra", piedra, c=c, dentellon=.13, vueltas=(.4, .4))
            m.fronton(front, a0 + .1, a1 - .1, 11.8, 3.0, "c_piedra", piedra, vuelo=.32, grueso=.24, c=c, curvo=True, timpano=rojo)
            oculo(m, front, mid, 12.75, .36, c + .1)
            for r_, al_ in ((2.95, 2.35), (2.3, 1.85)):
                arcada(m, front, mid, 11.85, r_, al_, c + .12, piedra, .17)
            for i_ in range(7):
                an_ = math.radians(30 + i_ * 20)
                m.barras(front.p(mid, 14.75, c + .2), front.p(mid + math.cos(an_) * .42, 14.75 + math.sin(an_) * .5, c + .2), .09, "c_piedra", piedra)
            for x in (a0 + .25, a1 - .25):
                m.torno(tuple(front.p(x, 11.8, c)), [(.22, 0), (.12, .25), (.2, .5), (0, .75)], "c_piedra", piedra, n=10)
            top = front.p(mid, 14.8, c)
            m.barras(top, top + [0, 0, 1.7], .09, "c_hierro", "#161616")
            m.barras(top + [0, 0, 1.2] - front.u * .42, top + [0, 0, 1.2] + front.u * .42, .09, "c_hierro", "#161616")
            cr = front.p(mid, 5.3, c + .25)
            m.caja(front, mid - .35, mid + .35, 5.1, 5.3, c, c + .4, "c_piedra", piedra)
            blanca, manto = "#e6e2d6", "#cbc6b8"
            m.torno(tuple(cr), [(.34, 0), (.27, .5), (.19, 1.05), (.24, 1.35), (.1, 1.5), (.08, 1.6)], "c_pintura", blanca, n=14)
            cab = cr + np.array([0, 0, 1.76])
            elipsoide(m, cab, np.eye(3), np.array([.14, .14, .18]), "c_pintura", blanca, 14)
            elipsoide(m, cab - front.n * .06 + np.array([0, 0, .03]), np.eye(3), np.array([.17, .17, .2]), "c_pintura", manto, 12)   # melena
            for s_ in (-1, 1):                                          # ojos, barba, brazos abiertos y caída del manto
                elipsoide(m, cab + front.u * .05 * s_ + front.n * .135 + np.array([0, 0, .03]), np.eye(3), np.array([.022, .022, .016]), "c_negro", "#222222", 8)
                hom = cr + front.u * .2 * s_ + np.array([0, 0, 1.38])
                codo = cr + front.u * .46 * s_ + front.n * .08 + np.array([0, 0, 1.02])
                mano = cr + front.u * .66 * s_ + front.n * .26 + np.array([0, 0, .92])
                miembro(m, [hom, codo, mano], [.11, .085, .05], "c_pintura", blanca, 8)
                elipsoide(m, mano, np.eye(3), np.array([.06, .06, .05]), "c_pintura", blanca, 8)
                miembro(m, [hom - front.n * .06, cr + front.u * .36 * s_ - front.n * .02 + np.array([0, 0, .7]), cr + front.u * .34 * s_ + np.array([0, 0, .08])], [.09, .13, .07], "c_pintura", manto, 8)
            elipsoide(m, cab + front.n * .11 + np.array([0, 0, -.11]), np.eye(3), np.array([.07, .05, .08]), "c_pintura", manto, 8)
            m.barras(cab + front.n * .14 + np.array([0, 0, .03]), cab + front.n * .165 + np.array([0, 0, -.035]), .02, "c_pintura", blanca)
        else:
            m.fronton(front, a0 + .15, a1 - .15, 8.95, 1.7, "c_piedra", piedra, vuelo=.3, grueso=.2, c=c, curvo=True, timpano=rojo)
            oculo(m, front, mid, 9.6, .22, c + .1)
            arcada(m, front, mid, 9.0, w / 2 - .55, 1.3, c + .12, piedra, .13)
            m.torno(tuple(front.p(mid, 10.7, c)), [(.1, 0), (.3, .28), (.12, .34), (0, .5)], "c_piedra", piedra, n=8)
        if k == 0:
            m.torno(tuple(front.p(a0 + .3, 8.95, c + .1)), [(.2, 0), (.24, .5), (.17, 1.0), (.08, 1.2), (.14, 1.4), (0, 1.55)], "c_piedra", "#a8a294", n=10)
    m.escalones(front, l * .3, l * .7, -.3, .35, .32, GRANITO, "#8f8a80")
    pl = cuadro(esq[1], front.n[:2], fondo - 1.4, l)
    dos_aguas(m, pl, z + alero, z + cumbre, "#dcdbd6", "c_hormigon", .2, hastial=LADRILLO, color_h=rojo)
    # volumen alto blanco: de 1 a 6 m tras la fachada y unos 9 m de ancho (láser; aérea ca. 1976)
    q = [front.p(x, 0, c)[:2] for x, c in ((l * .24, -6.5), (l * .76, -6.5), (l * .76, -1.0), (l * .24, -1.0))]
    if geo.area(np.array(q)) < 0:
        q = q[::-1]
    for f, largo in marcos_de(q, z):
        m.muro(f, 0, largo, alero - .5, atico - .9, (), "c_hormigon", "#d2d0c9")
    cima = np.array([*np.mean(q, 0), z + atico])
    for k in range(4):
        m.tri(np.array([[[*q[k], z + atico - .9], [*q[(k + 1) % 4], z + atico - .9], cima]]), "c_hormigon", "#dcdbd6")


def plaza_north_square():
    """Isleta de la plaza según la foto rb6965303: arriate con bordillo blanco, caja de alarma, jardinera blanca, campana, barriles y cadena gruesa."""
    m = pz.malla("north_square")
    cad = [(91.0, -515.8), (97.94, -518.67), (104.5, -521.2), (108.5, -526.0), (114.0, -524.8), (107.0, -513.0), (99.5, -506.8), (92.5, -510.0)]
    pts = [np.array([x, y, float(cota(x, y))]) for x, y in cad]
    for i, p in enumerate(pts):
        d_ = pts[(i + 1) % len(pts)] - p
        d_ /= np.linalg.norm(d_)
        g_ = Marco((p[0], p[1], p[2]), d_[:2])
        m.caja(g_, -.36, .36, 0, .2, -.2, .2, "c_hierro", "#222322", sin=("abajo",))
        for s_ in (-.16, .16):
            m.torno(tuple(g_.p(s_, .2)), [(.075, 0), (.075, .46), (.095, .5), (0, .55)], "c_hierro", "#1a1b1b", n=8)
        q = pts[(i + 1) % len(pts)]
        t = np.linspace(0, 1, 15)
        cur = p + (q - p) * t[:, None] + np.array([0, 0, 1.0]) * (.66 - .3 * 4 * t * (1 - t))[:, None]
        with m.en(0, 1):
            largos = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(cur, axis=0), axis=1))])
            ne = int(largos[-1] / .15)
            P_ = np.column_stack([np.interp(np.linspace(0, largos[-1], ne + 1), largos, cur[:, j_]) for j_ in range(3)])
            with m.en(0):
                for k_ in range(ne):
                    a_, b_ = P_[k_], P_[k_ + 1]
                    du = (b_ - a_) / np.linalg.norm(b_ - a_)
                    lado = np.cross(du, [0, 0, 1.0])
                    lado /= np.linalg.norm(lado)
                    ot = lado if k_ % 2 else np.cross(lado, du)
                    cm_ = (a_ + b_) / 2
                    an_ = np.linspace(0, 2 * math.pi, 9)
                    E = cm_ + np.cos(an_)[:, None] * du * .115 + np.sin(an_)[:, None] * ot * .07
                    m.barras(E[:-1], E[1:], .042, "c_hierro", "#1a1b1b")
            with m.en(1):
                m.barras(cur[:-1], cur[1:], .12, "c_hierro", "#1a1b1b", lados=6)
    # el adoquinado es el de la pieza «suelo»; aquí solo la franja de losas y la tapa redonda
    def en_suelo(x, y, alto=0.0):
        return np.array([x, y, float(cota(x, y)) + alto])

    a_, b_ = np.array([93.0, -517.0]), np.array([96.3, -522.6])
    d_ = (b_ - a_) / np.linalg.norm(b_ - a_)
    n_ = np.array([-d_[1], d_[0]]) * .36
    n_losas = 6
    for k in range(n_losas):
        p0 = a_ + (b_ - a_) * k / n_losas
        p1 = a_ + (b_ - a_) * (k + .985) / n_losas
        q = [p0 - n_, p1 - n_, p1 + n_, p0 + n_]
        m.cuad([np.array([en_suelo(*v, .045) for v in q])], "c_granito", varia("#a7a298", .06, az))
    t_ = np.linspace(0, 2 * math.pi, 25)
    tapa = np.array([en_suelo(93.4 + .55 * math.cos(x), -518.4 + .55 * math.sin(x), .075) for x in t_])
    o = en_suelo(93.4, -518.4, .075)
    m.tri(np.stack([np.tile(o, (24, 1)), tapa[:-1], tapa[1:]], 1), "c_hierro", "#3b3a37")
    for k in range(-4, 5):
        y = -518.4 + k * .1
        w = math.sqrt(max(.01, .48 ** 2 - (k * .1) ** 2))
        m.barras(en_suelo(93.4 - w, y, .08), en_suelo(93.4 + w, y, .08), .02, "c_hierro", "#1e1d1c")
    # arriate alargado con bordillo blanco bajo y pintura descascarillada
    ov = np.array([(91.3, -516.0), (93.4, -516.15), (95.35, -516.6), (96.9, -517.0), (97.4, -515.5), (97.2, -512.5), (95.5, -511.0), (92.5, -511.2), (91.2, -513.0)])
    if geo.area(ov) < 0:
        ov = ov[::-1]
    zp = float(cota(*ov.mean(0)))
    for f_, l_ in marcos_de(ov, zp - .1):
        x_ = 0.0
        while x_ < l_ - .02:
            w_ = min(.6, l_ - x_)
            m.caja(f_, x_, x_ + w_, 0, .36, -.22, .0, "c_pintura", varia("#e4e1d4", .07, az), sin=("abajo",))
            x_ += w_
    m.tri(np.column_stack([ov, np.full(len(ov), zp + .18)])[triangular(ov)], "c_estuco_viejo", "#4a3f30")
    for _ in range(170):
        x, y = az.uniform(91.6, 97.0), az.uniform(-516.2, -511.4)
        matas(m, (x, y, zp + .3), az.uniform(.14, .38), 40)
    postes = [(92.03, -515.47), (93.72, -515.85), (95.3, -516.3), (96.9, -516.4), (97.0, -514.1), (91.84, -512.9)]
    for x, y in postes:
        m.torno(tuple(en_suelo(x, y, .18)), [(.035, 0), (.03, .8), (.055, .84), (0, .9)], "c_pintura", "#d8d4c6", n=8)
    with m.en(0, 1):
        for p0, p1 in zip(postes[:5], postes[1:5]):
            for alto in (.9, .62):
                t_ = np.linspace(0, 1, 9)
                P_ = en_suelo(*p0, alto) + (en_suelo(*p1, alto) - en_suelo(*p0, alto)) * t_[:, None]
                P_[:, 2] -= .12 * 4 * t_ * (1 - t_)
                m.barras(P_[:-1], P_[1:], .022, "c_hierro", "#b9b7ae")
    # arbolito de varios pies y trepadora en su pie derecho
    base_ = en_suelo(94.85, -512.37, .18)
    for dx, dy in ((-.5, .1), (.45, -.15), (.1, .4), (-.15, -.35)):
        alto_ = base_ + [dx, dy, az.uniform(1.9, 2.5)]
        m.barras(base_, alto_, .06, "c_madera", "#4f473d")
        for _ in range(4):
            matas(m, alto_ + az.normal(size=3) * [.55, .55, .3], .55, 110)
    tr = en_suelo(96.63, -512.34, .18)
    m.barras(tr, tr + [0, 0, 4.6], .08, "c_madera", "#5a4a3a")
    for h_ in np.arange(.5, 4.8, .28):
        matas(m, tr + [az.uniform(-.2, .2), az.uniform(-.2, .2), h_], .34, 75)
    # caja de alarma de bomberos sobre su poste, de frente a la calle
    b = en_suelo(96.18, -510.92, .18)
    g = Marco(tuple(b), (1, 0))
    m.torno(tuple(b), [(.09, 0), (.07, .95)], "c_hierro", "#1c1d1d", n=8)
    m.caja(g, -.34, .34, .95, 1.95, -.17, .17, "c_hierro", "#7a2b22", bisel=.07, sin=())
    m.caja(g, -.24, .24, 1.08, 1.8, .17, .19, "c_hierro", "#8d362b", sin=())
    elipsoide(m, g.p(0, 1.55, .2), np.eye(3), np.array([.07, .02, .05]), "c_pintura", "#d9d2c0", 8)
    m.caja(g, -.19, .19, 1.14, 1.24, .19, .195, "c_pintura", "#d9d2c0", sin=())
    # jardinera cuadrada de ladrillo pintado de blanco con su arbolito
    i_, d_ = np.array([97.79, -514.54]), np.array([99.0, -515.95])
    u_ = (d_ - i_) / np.linalg.norm(d_ - i_)
    g = Marco((i_[0], i_[1], float(cota(*i_))), u_)
    m.caja(g, 0, 1.8, 0, .9, -1.25, 0, "c_ladrillo_pintado", "#e8e5da", sin=("abajo",))
    cm = g.p(.9, .9, -.62)
    for _ in range(10):
        matas(m, cm + az.normal(size=3) * [.5, .4, .06], .24, 45)
    m.barras(cm, cm + [0, 0, 1.3], .05, "c_madera", "#4f473d")
    for _ in range(8):
        matas(m, cm + [0, 0, 1.6] + az.normal(size=3) * [.45, .45, .35], .4, 75)
    # marco de madera clara con la campana, el cartel colgado y tres macetas encima
    i_, d_ = np.array([100.94, -514.66]), np.array([102.97, -514.91])
    u_ = (d_ - i_) / np.linalg.norm(d_ - i_)
    g = Marco((i_[0], i_[1], float(cota(*i_))), u_)
    ancho = float(np.linalg.norm(d_ - i_))
    for x_ in (0, ancho - .14):
        m.caja(g, x_, x_ + .14, 0, 2.85, -.07, .07, "c_madera", "#b59a74", sin=("abajo",))
    m.caja(g, -.22, ancho + .22, 2.85, 3.0, -.09, .09, "c_madera", "#b59a74", sin=())
    mid = ancho / 2
    m.torno(tuple(g.p(mid, 1.82)), [(.48, 0), (.46, .1), (.32, .25), (.25, .6), (.2, .78), (0, .86)], "c_bronce", "#5d6a55", n=20)
    m.barras(g.p(mid, 2.66), g.p(mid, 2.86), .08, "c_hierro", "#222222")
    m.caja(g, mid - .6, mid + .6, .28, 1.78, -.02, .03, "c_pintura", "#e3dcc4", sin=())
    rotulo(m, g.mueve(0, 0, .03), mid - .48, 1.55, "NORTH", .024, "#2a2622")
    for j in range(17):
        m.caja(g, mid - .48, mid + .48 - (j % 3) * .09, 1.38 - j * .06, 1.396 - j * .06, .03, .034, "c_negro")
    for x_ in (.1, mid, ancho - .1):
        m.torno(tuple(g.p(x_, 3.0)), [(.09, 0), (.13, .2), (0, .2)], "c_pintura", "#e8e5da", n=10)
        matas(m, g.p(x_, 3.3), .16, 30)
    # macetones claros y barriles de madera con sus plantas y arbolitos
    for x, y, forma, arbol in ((99.29, -518.13, "barril", False), (101.42, -517.18, "cono", False), (102.33, -518.31, "barril", True), (104.82, -518.93, "barril", False)):
        b = en_suelo(x, y)
        if forma == "barril":
            m.torno(tuple(b), [(.33, 0), (.4, .35), (.36, .68), (0, .66)], "c_madera", "#8a6b4c", n=14)
            for h_ in (.12, .56):
                t_ = np.linspace(0, 2 * math.pi, 17)
                aro = np.array([b + [.385 * math.cos(q), .385 * math.sin(q), h_] for q in t_])
                m.barras(aro[:-1], aro[1:], .03, "c_hierro", "#2b2a28")
        else:
            m.torno(tuple(b), [(.28, 0), (.56, .55), (.52, .58), (0, .52)], "c_hormigon", "#e2dfd3", n=16)
        matas(m, b + [0, 0, .8], .32, 70)
        for k in range(14):
            q = az.uniform(0, 6.28)
            m.barras(b + [0, 0, .65], b + [.35 * math.cos(q), .35 * math.sin(q), az.uniform(1.0, 1.4)], .014, "c_pintura", "#6f8250")
        if arbol:
            m.barras(b + [0, 0, .65], b + [0, 0, 2.3], .05, "c_madera", "#4f473d")
            for _ in range(9):
                pun = b + [az.uniform(-.55, .55), az.uniform(-.55, .55), az.uniform(1.9, 3.4)]
                m.barras(b + [0, 0, az.uniform(1.4, 2.2)], pun, .022, "c_madera", "#4f473d")
                matas(m, pun, .28, 35)
    for x, y in ((106.5, -519.5), (99.5, -508.5), (91.5, -547.0)):
        farol(m, x, y, float(cota(x, y)))
    z_ = float(cota(106.0, -531.0))                                     # farola de dos báculos (pk02jx00g)
    m.torno((106.0, -531.0, z_), [(.17, 0), (.11, 7.6), (0, 7.7)], "c_acero", "#6d726f", n=10)
    for s_ in (-1, 1):
        pt = [np.array([106.0 + s_ * dx * .8, -531.0 + s_ * dx * .6, z_ + h_]) for dx, h_ in ((0, 7.4), (.5, 8.0), (1.2, 8.2), (1.9, 8.15))]
        m.barras(pt[:-1], pt[1:], .08, "c_acero", "#6d726f", lados=6)
        m.torno((pt[-1][0], pt[-1][1], pt[-1][2] - .16), [(0, 0), (.22, .04), (.3, .14), (0, .2)], "c_acero", "#8a8f8c", n=10)


def matas(m, c, r, n):
    """Mata de hojas sueltas alrededor de un centro."""
    for _ in range(n):
        d = az.normal(size=3)
        d /= np.linalg.norm(d)
        p = np.asarray(c, float) + d * r * az.uniform(.4, 1.0)
        e1 = np.cross(d, [0, 0, 1.0]) + 1e-3
        e1 /= np.linalg.norm(e1)
        e2 = np.cross(d, e1)
        col = varia("#62823a", .25, az)
        m.tri(np.array([[p - e1 * .08, p + e2 * .05, p + e1 * .08], [p + e1 * .08, p - e2 * .05, p - e1 * .08]]), "c_pintura", col)


def arbolillo(m, x, y, z, alto):
    m.torno((x, y, z), [(.08, 0), (.05, alto * .55)], "c_madera", "#4f473d", n=7)
    top = np.array([x, y, z + alto * .75])
    for _ in range(7):
        d = az.normal(size=3)
        d /= np.linalg.norm(d)
        m.barras([x, y, z + alto * .45], top + d * .7, .03, "c_madera", "#4f473d")
        matas(m, top + d * .65, .5, 90)


def rachel_revere():
    """Rachel Revere Square según la foto 9g556b90r (BPL, sin fecha exacta): pérgola de vigas, bancos de listones, murete de ladrillo con reja y pavimento claro."""
    m = pz.malla("rachel_revere_square")
    pol = np.array([[81.0, -558.0], [93.0, -551.0], [101.0, -572.0], [84.0, -590.0], [70.0, -583.0]])
    if geo.area(pol) < 0:
        pol = pol[::-1]
    from matplotlib.path import Path as Camino
    cam = Camino(pol)
    for x in np.arange(70, 101, 1.1):
        for y in np.arange(-590, -551, 1.1):
            if cam.contains_point((x + .55, y + .55)):
                q = np.array([[x, y], [x + 1.1, y], [x + 1.1, y + 1.1], [x, y + 1.1]])
                m.cuad([np.column_stack([q, cota(q[:, 0], q[:, 1]) + .07])], "c_hormigon", varia("#c3bdb0", .05, az))
    centro = pol.mean(0)
    for p, q in zip(pol[1:4], pol[2:5]):                             # murete y reja en los lados de fuera
        f = Marco.entre(p, q, 0)
        if float(f.n[:2] @ ((p + q) / 2 - centro)) > 0:
            f = Marco.entre(q, p, 0)                                 # mira hacia dentro de la plaza
        l = float(np.linalg.norm(q - p))
        for a in np.arange(0, l - .1, 2.0):
            w = min(2.0, l - a)
            z = float(cota(*f.p(a + w / 2, 0)[:2]))
            g = f.mueve(0, z, 0)
            m.caja(g, a, a + w, -.3, .85, -.35, 0, LADRILLO, "#834f40", sin=("abajo",))
            m.verja(g, a, a + w, .85, .95, .13, .022, color="#161716", c=-.17)
    u = np.array([.45, -.89])
    v = np.array([-u[1], u[0]])
    o = np.array([83.0, -566.0])
    z = float(cota(*(o + u * 5))) + .07
    g = Marco((o[0], o[1], z), u)
    madera = "#6d5136"
    for a in (0, 4.0, 8.0):
        for c in (0, -3.4):
            m.caja(g, a - .12, a + .12, -.2, 2.75, c - .12, c + .12, "c_madera", madera, sin=("abajo",))
            m.caja(g, a - .14, a + .14, 0, .35, c - .14, c + .14, "c_hierro", "#1d1d1d", sin=("abajo",))
    for c in (.16, -.16, -3.24, -3.56):
        m.caja(g, -.9, 8.9, 2.75, 3.03, c - .04, c + .04, "c_madera", "#7c5d3e", sin=())
    for a in np.arange(-.7, 8.8, .55):
        m.caja(g, a, a + .09, 3.03, 3.2, -4.0, .5, "c_madera", "#7c5d3e", sin=())
    for a in (.7, 3.0, 5.1):
        for c, s in ((-1.0, -1), (-2.4, 1)):
            for k in range(5):
                m.caja(g, a, a + 1.6, .42 + .012 * k * k * .3, .45 + .012 * k * k * .3, c + s * (k * .1) - .04, c + s * (k * .1) + .04, "c_madera", "#53402d", sin=())
            for k in range(4):
                m.caja(g, a, a + 1.6, .58 + k * .11, .65 + k * .11, c + s * .48, c + s * .52, "c_madera", "#53402d", sin=())
            for x in (a + .15, a + 1.4):
                m.caja(g, x, x + .08, 0, .43, c - .04 + s * .2, c + .04 + s * .2, "c_hierro", "#222222", sin=("abajo",))


# ============================================================ Old North Church

U = np.array([.857, -.515])
V = np.array([.515, .857])
TW = lambda t, w: U * t + V * w


def old_north():
    m = pz.malla("old_north")
    wc = -211.25
    z = suelo([TW(125, wc - 8), TW(159, wc + 8), TW(159, wc - 8), TW(125, wc + 8)])
    rojo, blanco = "#8c4a3a", "#ece8dc"

    def arcos(f, l, n, filas, alto_muro, puerta=False):
        hs = [Hueco(l * (k + .5) / n, b, w, h, flecha=w / 2, prof=.28) for k in range(n) for b, w, h in filas]
        m.muro(f, 0, l, -1.2, alto_muro, hs, LADRILLO, rojo)
        for h in hs:
            m.ventana(f, h, "guillotina", blanco, paneles=(4, 4))
            m.alfeizar(f, h, PIEDRA, "#b8ad98")
            m.recercado(f, h, .24, .05, slot=LADRILLO, color="#6d3c31", hasta_abajo=False)

    # nave
    nave = cuadro(TW(131.5, wc - 8.0), U, 23.0, 16.0)
    for i, (f, l) in enumerate(marcos_de(nave, z)):
        costado = l > 20
        if costado:
            arcos(f, l, 5, ((1.3, 1.35, 2.5), (5.6, 1.35, 3.2)), 10.6)
            m.caja(f, 0, l, 4.55, 4.8, 0, .07, LADRILLO, "#6d3c31")
        elif float(f.n[:2] @ U) > 0:
            arcos(f, l, 3, ((1.3, 1.35, 2.5), (5.6, 1.35, 3.2)), 10.6)
        else:
            arcos(f, l, 2, ((1.3, 1.2, 2.4),), 10.6)
        m.cornisa(f, 0, l, 10.2, CORNISA, .4, .5, "c_pintura", blanco, dentellon=.12 if costado else 0)
    dos_aguas(m, nave, z + 10.6, z + 15.6, "#dcdbd6", "c_hormigon", .35, hastial=LADRILLO, color_h=rojo)
    abside = cuadro(TW(154.5, wc - 3.6), U, 3.8, 7.2)
    for f, l in marcos_de(abside, z):
        if float(f.n[:2] @ U) > -.5:
            arcos(f, l, 2 if l > 5 else 1, ((2.0, 1.2, 4.2),), 8.6)
            m.cornisa(f, 0, l, 8.2, CORNISA, .3, .4, "c_pintura", blanco)
    dos_aguas(m, abside, z + 8.6, z + 10.8, "#dcdbd6", "c_hormigon", .25, hastial=LADRILLO, color_h=rojo)

    # torre de ladrillo
    T = 6.8
    torre = cuadro(TW(124.7, wc - T / 2), U, T, T)
    ALTO = 26.0
    c = TW(124.7 + T / 2, wc)
    for f, l in marcos_de(torre, z):
        frente = float(f.n[:2] @ U) < -.5
        hs = [Hueco(l / 2, b, w, h, flecha=w / 2, prof=.3) for b, w, h in (((6.4, 1.4, 2.7), (11.8, 1.3, 2.4), (21.4, 1.5, 3.0)))]
        pu = Hueco(l / 2, .35, 2.0, 3.9, flecha=1.0, prof=.35) if frente else Hueco(l / 2, 1.6, 1.2, 2.4, flecha=.6)
        m.muro(f, 0, l, -1.2, ALTO, hs + [pu], LADRILLO, rojo)
        for h in hs:
            m.ventana(f, h, "guillotina", blanco, paneles=(3, 4))
            m.recercado(f, h, .26, .06, slot=LADRILLO, color="#6d3c31", hasta_abajo=False)
            m.alfeizar(f, h, PIEDRA, "#b8ad98")
        if frente:
            m.puerta(f, pu, 2, "#3c2a1d")
            m.recercado(f, pu, .3, .12, slot="c_pintura", color=blanco)
            m.fronton(f, l / 2 - 1.5, l / 2 + 1.5, 4.55, .8, "c_pintura", blanco)
            m.escalones(f, l / 2 - 1.6, l / 2 + 1.6, -.1, .37, .34, GRANITO, "#8f8a80")
            m.caja(f, l / 2 - 1.0, l / 2 + 1.0, 4.95, 5.7, .01, .06, "c_piedra", "#8f8b83")   # lápida de los faroles
        else:
            m.ventana(f, pu, "guillotina", blanco, paneles=(3, 3))
        for b in (5.6, 10.8, 15.6, 20.4):
            m.caja(f, -.06, l + .06, b, b + .28, 0, .09, LADRILLO, "#6d3c31")
        # reloj
        o = f.p(l / 2, 18.0, .08)
        t = np.linspace(0, 2 * math.pi, 29)
        aro = o + np.cos(t)[:, None] * f.u * 1.15 + np.sin(t)[:, None] * f.k * 1.15
        m.tri(np.stack([np.tile(o, (28, 1)), aro[:-1], aro[1:]], 1), "c_pintura", "#e9e4d4")
        m.barras(aro[:-1], aro[1:], .13, "c_pintura", "#2b2b28")
        for k in range(12):
            d = f.u * math.cos(k * math.pi / 6) + f.k * math.sin(k * math.pi / 6)
            m.barras(o + d * .85 + f.n * .02, o + d * 1.02 + f.n * .02, .07, "c_negro")
        m.barras([o + f.n * .04, o + f.n * .05], [o + f.u * .55 + f.k * .34 + f.n * .04, o - f.u * .1 + f.k * .92 + f.n * .05], .07, "c_dorado")
        m.cornisa(f, 0, l, ALTO - .55, CORNISA, .55, .65, "c_pintura", blanco, vueltas=(.55, .55), dentellon=.14)
    m.tri(np.column_stack([np.array(torre), np.full(4, z + ALTO)])[[[0, 1, 2], [0, 2, 3]]], "c_cubierta", "#55524c")

    # aguja de 1955 (madera blanca): dos cuerpos ochavados con arcos, chapitel, bola y veleta
    cx, cy = float(c[0]), float(c[1])
    ang = math.atan2(U[1], U[0])

    def octo(r, z0, alto, hueco):
        pol = [np.array([cx + r * math.cos(ang + math.pi / 8 + k * math.pi / 4), cy + r * math.sin(ang + math.pi / 8 + k * math.pi / 4)]) for k in range(8)]
        for f, l in marcos_de(pol, z0):
            hs = [Hueco(l / 2, hueco[0], l * .52, hueco[1], flecha=l * .26, prof=.25)]
            m.muro(f, 0, l, 0, alto, hs, "c_pintura", blanco, fondo="c_negro", orla=0)
            m.recercado(f, hs[0], .09, .05, slot="c_pintura", color=blanco, hasta_abajo=False)
            m.pilastra(f, -.11, .11, 0, alto - .4, .09, "c_pintura", blanco, .25, .3)
            m.cornisa(f, -.12, l + .12, alto - .42, CORNISA, .34, .42, "c_pintura", blanco)
            with m.en(0, 1):
                m.balaustrada(f, 0, l, alto, .7, .24, "c_pintura", blanco, c=.1, grueso=.14, radio=.045)
            p = f.p(0, alto + .7, .1)
            m.torno(tuple(p), [(.09, 0), (.13, .2), (.05, .35), (.12, .55), (.03, .75), (0, .95)], "c_pintura", blanco, n=8)
        m.tri(np.column_stack([np.array(pol), np.full(8, z0 + alto)])[triangular(np.array(pol))], "c_cubierta", "#77756e")

    base = cuadro(TW(124.7 + .7, wc - T / 2 + .7), U, T - 1.4, T - 1.4)
    for f, l in marcos_de(base, z + ALTO):
        m.muro(f, 0, l, 0, 1.6, (), "c_pintura", blanco)
        m.cornisa(f, 0, l, 1.35, CORNISA, .25, .3, "c_pintura", blanco, vueltas=(.25, .25))
    octo(2.55, z + 27.6, 5.4, (.9, 3.5))
    octo(1.85, z + 33.0, 4.3, (.7, 2.6))
    m.torno((cx, cy, z + 37.3), [(1.45, 0), (1.5, .3), (1.15, .5), (1.1, 1.6), (1.35, 1.75), (1.2, 1.95), (.95, 2.3), (.22, 15.4), (.32, 15.55), (.12, 15.8), (.1, 16.5)], "c_pintura", blanco, n=8, suave=0)
    m.torno((cx, cy, z + 53.8), [(0, 0), (.3, .12), (.42, .4), (.3, .68), (0, .8)], "c_dorado", n=14)
    m.barras([cx, cy, z + 54.5], [cx, cy, z + 56.6], .06, "c_hierro", "#222222")
    vf = Marco((cx, cy, z + 56.1), U)
    m.caja(vf, -.95, .25, -.05, .05, -.02, .02, "c_dorado", None, sin=())
    m.cuad([vf.p([.25, 1.05, .8, .25], [-.05, -.3, .3, .1], 0)], "c_dorado")
    m.cuad([vf.p([.25, .8, 1.05, .25], [.1, .3, -.3, -.05], 0)], "c_dorado")


# ============================================================ St. Stephen's (Bulfinch, 1804; restaurada en 1965)

def st_stephens():
    m = pz.malla("st_stephens")
    p = np.array(ED[900]["p"])
    z = suelo(p)
    a, b = np.array([143.6, -349.4]), np.array([137.6, -368.8])      # fachada a Hanover (oeste)
    front = Marco.entre(a, b, z)
    l = float(np.linalg.norm(b - a))
    dentro = -front.n[:2]
    fondo = 34.0
    rojo, blanco = "#93503c", "#e6e1d3"
    pl = [a, a + dentro * fondo, b + dentro * fondo, b]
    if geo.area(np.array(pl)) < 0:
        pl = pl[::-1]
    for f, largo in marcos_de(pl, z):
        d = float(f.n[:2] @ front.n[:2])
        if d > .5:
            continue
        n = 6 if abs(d) < .5 else 3
        hs = [Hueco(largo * (k + .5) / n, b_, 1.4, h_, flecha=.7) for k in range(n) for b_, h_ in ((1.2, 2.4), (6.0, 4.0))]
        m.muro(f, 0, largo, -1, 12.0, hs, LADRILLO, rojo)
        for h in hs:
            m.ventana(f, h, "guillotina", blanco, paneles=(4, 4))
            m.recercado(f, h, .2, .05, slot=LADRILLO, color="#734134", hasta_abajo=False)
            m.alfeizar(f, h, PIEDRA, "#bfb5a0")
        m.cornisa(f, 0, largo, 11.6, CORNISA, .4, .5, "c_pintura", blanco)
    # fachada: cinco calles con pilastras, arcos y frontón
    xs = [l * (k + .5) / 5 for k in range(5)]
    pts = [Hueco(x, .6, 1.6 if i == 2 else 1.4, 3.4 if i == 2 else 3.0, flecha=.8 if i == 2 else .7, prof=.3) for i, x in enumerate(xs) if i in (1, 2, 3)]
    nich = [Hueco(x, 1.2, 1.2, 2.3, flecha=.6, prof=.2) for i, x in enumerate(xs) if i in (0, 4)]
    vs = [Hueco(x, 6.1, 1.5, 3.9, flecha=.75, prof=.3) for x in xs]
    m.muro(front, 0, l, -1, 12.6, pts + nich + vs, LADRILLO, rojo)
    for h in pts:
        m.puerta(front, h, 2, "#35261a")
        m.recercado(front, h, .26, .08, slot="c_pintura", color=blanco)
    for h in nich:
        m.plano(front, h.a - h.w / 2, h.a + h.w / 2, h.b, h.b + h.h, -h.prof, LADRILLO, "#824b3d")
        m.recercado(front, h, .18, .05, slot="c_pintura", color=blanco, hasta_abajo=False)
    for h in vs:
        m.ventana(front, h, "guillotina", blanco, paneles=(4, 5))
        m.recercado(front, h, .24, .06, slot="c_pintura", color=blanco, hasta_abajo=False)
        m.alfeizar(front, h, "c_pintura", blanco)
    for k in range(6):
        x = l * k / 5
        x = min(max(x, .35), l - .35)
        m.pilastra(front, x - .3, x + .3, .6, 5.0, .14, "c_pintura", blanco)
        m.pilastra(front, x - .26, x + .26, 5.7, 11.3, .12, "c_pintura", blanco)
    m.cornisa(front, 0, l, 5.0, CORNISA, .35, .6, "c_pintura", blanco, vueltas=(.3, .3))
    m.cornisa(front, 0, l, 11.3, CORNISA, .5, .75, "c_pintura", blanco, vueltas=(.5, .5), dentellon=.14)
    m.fronton(front, l * .18, l * .82, 12.1, 2.4, "c_pintura", blanco, vuelo=.35, timpano=rojo)
    m.escalones(front, l * .12, l * .88, -.2, .6, .34, GRANITO, "#8f8a80")
    u = dentro
    cum = cuadro(b + dentro * .3, dentro, fondo - .3, l)
    if float(np.array([-u[1], u[0]]) @ (b - a)) < 0:
        cum = cuadro(b + dentro * .3, dentro, fondo - .3, l)
    dos_aguas(m, cum, z + 12.0, z + 15.6, "#b9b7b0", "c_hormigon", .3, hastial=LADRILLO, color_h=rojo)
    # torre: basamento cuadrado, templete ochavado, cúpula y linterna
    c = (a + b) / 2 + dentro * 3.4
    base = cuadro(c - u * 2.6 - np.array([-u[1], u[0]]) * 2.6, u, 5.2, 5.2)
    for f, largo in marcos_de(base, z + 12.0):
        h = Hueco(largo / 2, 3.2, 1.1, 1.8, flecha=.55)
        m.muro(f, 0, largo, 0, 6.0, [h], "c_pintura", blanco, fondo="c_negro")
        m.recercado(f, h, .15, .05, slot="c_pintura", color=blanco, hasta_abajo=False)
        m.cornisa(f, 0, largo, 5.6, CORNISA, .35, .45, "c_pintura", blanco, vueltas=(.35, .35))
    cx, cy = float(c[0]), float(c[1])
    pol = [np.array([cx + 2.1 * math.cos(k * math.pi / 4 + math.atan2(u[1], u[0]) + math.pi / 8), cy + 2.1 * math.sin(k * math.pi / 4 + math.atan2(u[1], u[0]) + math.pi / 8)]) for k in range(8)]
    for f, largo in marcos_de(pol, z + 18.0):
        h = Hueco(largo / 2, .5, largo * .55, 2.4, flecha=largo * .27)
        m.muro(f, 0, largo, 0, 3.6, [h], "c_pintura", blanco, fondo="c_negro", orla=0)
        m.pilastra(f, -.1, .1, 0, 3.2, .1, "c_pintura", blanco)
        m.cornisa(f, -.1, largo + .1, 3.2, CORNISA, .3, .4, "c_pintura", blanco)
    m.torno((cx, cy, z + 21.6), [(2.15, 0), (2.1, .5), (1.75, 1.5), (1.0, 2.2), (.55, 2.4), (.55, 3.6), (.75, 3.75), (.5, 4.1), (.1, 4.5), (.08, 5.6)], "c_pintura", "#e6e1d3", n=8, suave=20)
    m.torno((cx, cy, z + 27.1), [(0, 0), (.22, .22), (0, .45)], "c_dorado", n=10)


# ============================================================ St. Leonard's, Clough, Goodwin, Hull 44

def st_leonards():
    """San Leonardo (Prince con Hanover): nave de ladrillo con cubierta de pizarra, cúpula verde pálido nervada, torre con chapitel, portada a Prince Street y puerta lateral con marquesina al jardín."""
    m = pz.malla("st_leonards")
    a, b = np.array([10.0, -436.1]), np.array([39.8, -398.5])
    u = (b - a) / np.linalg.norm(b - a)
    nn = np.array([u[1], -u[0]])                                    # hacia el jardín (sureste)
    largo = float(np.linalg.norm(b - a)) - 1.5
    W = 17.0
    pl = [a + nn * W, a + u * largo + nn * W, a + u * largo, a]
    z = suelo(pl)
    ladrillo, piedra, pizarra = "#8f5a47", "#cbbfa6", "#5c6064"
    for f, l in marcos_de(pl, z):
        testero = l < 20
        portada = testero and float(f.n[:2] @ u) < -.5
        n = 3 if testero else 7
        hs = [Hueco(l * (k + .5) / n, b_, 1.35, h_, flecha=.67, prof=.3) for k in range(n) for b_, h_ in ((1.1, 2.4), (5.0, 4.4))]
        if portada:
            hs = [h for h in hs if h.b > 3] + [Hueco(l * (k + .5) / 3, .35, 2.0 if k == 1 else 1.5, 3.6 if k == 1 else 3.0, flecha=1.0 if k == 1 else .75, prof=.4) for k in range(3)]
        m.muro(f, 0, l, -1.2, 11.0, hs, LADRILLO, ladrillo)
        for h in hs:
            if portada and h.b < 1:
                m.puerta(f, h, 2, "#46301f")
                m.escalones(f, h.a - h.w / 2 - .2, h.a + h.w / 2 + .2, -.1, .35, .32, GRANITO, "#8f8a80")
            else:
                m.ventana(f, h, "guillotina", "#d9d2c0", paneles=(3, 5))
                m.alfeizar(f, h, PIEDRA, piedra)
            m.recercado(f, h, .26, .09, slot=PIEDRA, color=piedra, hasta_abajo=False)
        for k in range(n + 1):
            x = min(max(l * k / n, .28), l - .28)
            m.pilastra(f, x - .26, x + .26, 0, 10.2, .16, LADRILLO, ladrillo)
        m.moldura(f, 0, l, 4.45, IMPOSTA, .18, .35, PIEDRA, piedra)
        m.cornisa(f, 0, l, 10.3, CORNISA, .45, .7, PIEDRA, piedra, mensula=.7)
    dos_aguas(m, pl, z + 11.0, z + 17.7, "#8c8f8e", "c_hormigon", .35, hastial=LADRILLO, color_h=ladrillo)
    # hastial a Prince Street: rosetón y cruz (supuesto: no hay foto de época de esa fachada)
    g = Marco.entre(pl[3], pl[0], z)
    t_ = np.linspace(0, 2 * math.pi, 33)
    aro = np.array([g.p(W / 2 + math.cos(x) * 1.6, 13.2 + math.sin(x) * 1.6, .1) for x in t_])
    o_ = g.p(W / 2, 13.2, .06)
    m.tri(np.stack([np.tile(o_, (32, 1)), aro[:-1], aro[1:]], 1), "c_negro")
    m.barras(aro[:-1], aro[1:], .24, PIEDRA, piedra)
    for x in t_[:-1:4]:
        m.barras(o_, g.p(W / 2 + math.cos(x) * 1.55, 13.2 + math.sin(x) * 1.55, .1), .07, PIEDRA, piedra)
    m.caja(g, W / 2 - .09, W / 2 + .09, 17.6, 19.3, -.09, .09, PIEDRA, piedra, sin=())
    m.caja(g, W / 2 - .55, W / 2 + .55, 18.5, 18.68, -.09, .09, PIEDRA, piedra, sin=())
    # ventanas redondas altas y puerta lateral con marquesina morada (foto ca. 1988)
    se = Marco.entre(pl[0], pl[1], z)
    for s_ in (largo * .72, largo * .86):
        aro = np.array([se.p(s_ + math.cos(x) * .75, 9.4 + math.sin(x) * .75, .3) for x in t_])
        m.tri(np.stack([np.tile(se.p(s_, 9.4, .25), (32, 1)), aro[:-1], aro[1:]], 1), "c_negro")
        m.barras(aro[:-1], aro[1:], .16, PIEDRA, piedra)
    sm, morado = 7.6, "#6e2a55"
    m.caja(se, sm - .9, sm + .9, 0, 2.7, .02, .2, "c_madera", "#4a3020", sin=("abajo",))
    ang = np.linspace(0, math.pi, 11)
    for q0, q1 in zip(ang, ang[1:]):
        m.cuad([se.p([sm - math.cos(q0) * 1.5, sm - math.cos(q1) * 1.5, sm - math.cos(q1) * 1.5, sm - math.cos(q0) * 1.5],
                     [2.75 + math.sin(q0) * .9, 2.75 + math.sin(q1) * .9, 2.75 + math.sin(q1) * .9, 2.75 + math.sin(q0) * .9], [2.3, 2.3, 0, 0])], "c_pintura", morado)
    m.caja(se, sm - 1.5, sm + 1.5, 2.35, 2.75, 2.26, 2.32, "c_pintura", morado, sin=())
    rotulo(m, se.mueve(0, 0, 2.33), sm - 1.15, 2.45, "SAINT LEONARD", .045, "#e8e2d8")
    for x in (sm - 1.45, sm + 1.45):
        m.barras(se.p(x, 0, 2.25), se.p(x, 2.75, 2.25), .06, "c_hierro", "#1b1b1b")
    # torre y cuerpo anejo de la esquina suroeste (planta de MassGIS; la torre asoma en las fotos de 1975 y ca. 1988)
    for o_, L_, alto in ((a + nn * W, 4.4, 14.0), (a + nn * W + u * 4.4, 5.6, 11.5)):
        t4 = [o_ + nn * 4.3, o_ + u * L_ + nn * 4.3, o_ + u * L_, o_]
        for f, l in marcos_de(t4, z):
            hs = [Hueco(l / 2, b_, 1.0, 2.0, flecha=.5, prof=.25) for b_ in ((1.2, 5.0, alto - 3.2) if alto > 12 else (1.2, 5.0))]
            m.muro(f, 0, l, -1.2, alto, hs, LADRILLO, ladrillo)
            for h in hs:
                m.ventana(f, h, "guillotina", "#d9d2c0", paneles=(2, 4))
                m.recercado(f, h, .18, .07, slot=PIEDRA, color=piedra, hasta_abajo=False)
            m.cornisa(f, 0, l, alto - .45, CORNISA, .3, .4, PIEDRA, piedra)
        if alto > 12:
            cen = np.mean(t4, 0)
            esq = [np.array([q[0], q[1], z + alto]) for q in t4]
            punta = np.array([cen[0], cen[1], z + alto + 5.6])
            for i in range(4):
                m.tri(np.array([[esq[i], esq[(i + 1) % 4], punta]]), "c_pizarra", pizarra)
            m.barras(punta, punta + [0, 0, 1.4], .1, "c_hierro", "#b9aa80")
            m.barras(punta + [-.35 * u[0], -.35 * u[1], .95], punta + [.35 * u[0], .35 * u[1], .95], .08, "c_hierro", "#b9aa80")
        else:
            m.cuad([np.array([[q[0], q[1], z + alto - .2] for q in t4])], "c_hormigon", "#8d8a84")
    # cúpula: tambor, casquete nervado verde pálido y cruz (foto 1975 rr177j13x, aérea ca. 1976; del láser: centro, radio 4,8 m y cima a 30,2)
    cx, cy, verde = 33.07, -422.4, "#dde2d3"
    m.torno((cx, cy, 21.6), [(5.15, 0), (5.15, 3.2), (5.4, 3.35), (5.4, 3.6), (4.85, 3.65)], PIEDRA, "#c9bfa8", n=16, suave=20)
    # Cuatro paños por nervio para que su sombra no se extienda a toda la cúpula.
    perfil = [(4.8 * math.cos(q), 25.25 + 4.95 * math.sin(q)) for q in np.linspace(0, math.pi / 2 * .93, 10)]
    m.torno((cx, cy, 25.25), [(r_, h_ - 25.25) for r_, h_ in perfil] + [(0, 5.0)], "c_pintura", verde, n=64, suave=20)
    for k in range(16):
        q = 2 * math.pi * k / 16
        P_ = np.array([[cx + (r_ + .03) * math.cos(q), cy + (r_ + .03) * math.sin(q), h_] for r_, h_ in perfil])
        m.barras(P_[:-1], P_[1:], .09, "c_pintura", "#c3ccb8")
    m.torno((cx, cy, 30.1), [(.55, 0), (.45, .35), (.55, .45), (.12, .75), (.18, 1.0), (0, 1.15)], "c_pintura", verde, n=10)
    m.barras([cx, cy, 31.1], [cx, cy, 32.6], .11, "c_pintura", "#d9d6c8")
    m.barras([cx - .45 * nn[0], cy - .45 * nn[1], 32.1], [cx + .45 * nn[0], cy + .45 * nn[1], 32.1], .09, "c_pintura", "#d9d6c8")


def peace_garden():
    """Jardín de la paz de San Leonardo, esquina de Hanover con Prince (fotos ca. 1980 sq87mm69s y ca. 1988 v6933231j)."""
    m = pz.malla("peace_garden")
    pol = np.array([(38.0, -460.0), (50.5, -469.0), (67.0, -447.0), (51.0, -435.0), (41.0, -447.0), (45.0, -451.0)])
    if geo.area(pol) < 0:
        pol = pol[::-1]

    def en(x, y, alto=0.0):
        return np.array([x, y, float(cota(x, y)) + alto])

    for t in triangular(pol):
        m.tri(np.array([[en(*pol[i], .09) for i in t]]), "c_estuco_viejo", "#8d877b")
    esq, sur, este = np.array([50.5, -469.0]), np.array([38.0, -460.0]), np.array([67.0, -447.0])
    hierro = "#1d1f1e"

    def reja(p0, p1):
        L = float(np.linalg.norm(p1 - p0))
        d = (p1 - p0) / L
        for i, x in enumerate(np.arange(0, L, .16)):
            q = p0 + d * x
            with m.en(0, 1):
                m.barras(en(*q, .2), en(*q, 1.85 if i % 8 else 2.0), .022 if i % 8 else .06, "c_hierro", hierro)
            if i % 4 == 2 and x + .32 < L:
                q1 = p0 + d * (x + .32)
                with m.en(0):
                    for alto in (.45, .75):
                        m.barras(en(*q, alto), en(*q1, alto), .02, "c_hierro", hierro)
        for k in range(int(math.ceil(L / 2))):
            a_, b_ = p0 + d * min(L, 2 * k), p0 + d * min(L, 2 * k + 2)
            for alto in (.3, 1.65):
                m.barras(en(*a_, alto), en(*b_, alto), .04, "c_hierro", hierro)
            m.barras(en(*a_, .1), en(*b_, .1), .24, "c_granito", "#8e897f")

    dh = (este - esq) / np.linalg.norm(este - esq)
    nh = np.array([dh[1], -dh[0]])                                  # hacia Hanover
    p1, p2 = esq + dh * 11.0, esq + dh * 14.0                       # puerta con el arco rotulado
    reja(sur, esq)
    reja(esq, p1)
    reja(p2, este)

    def cara_hanover(q0, q1):
        g = Marco.entre(q0, q1, float(cota(*q0)))
        return g if float(g.n[:2] @ nh) > 0 else Marco.entre(q1, q0, float(cota(*q0)))

    for q in (p1, p2):
        g = Marco(tuple(en(*q)), dh)
        m.caja(g, -.3, .3, 0, 2.3, -.3, .3, LADRILLO, "#8f5a47", sin=("abajo",))
        m.caja(g, -.36, .36, 2.3, 2.45, -.36, .36, PIEDRA, "#c9c0ac", sin=())
        m.barras(en(*q, 2.4), en(*q, 3.0), .07, "c_hierro", hierro)
    g = cara_hanover(p1, p2)
    ang = np.linspace(0, math.pi, 17)
    arco_ = np.array([g.p(1.5 - 1.5 * math.cos(q), 3.0 + 1.05 * math.sin(q), .05) for q in ang])
    o_ = g.p(1.5, 3.0, .05)
    m.tri(np.stack([np.tile(o_, (16, 1)), arco_[1:], arco_[:-1]], 1), "c_pintura", "#ece8dc")
    m.tri(np.stack([np.tile(o_, (16, 1)), arco_[:-1], arco_[1:]], 1), "c_pintura", "#ece8dc")
    m.barras(arco_[:-1], arco_[1:], .09, "c_hierro", hierro)
    m.barras(g.p(0, 3.0, .05), g.p(3, 3.0, .05), .07, "c_hierro", hierro)
    rotulo(m, g.mueve(0, 0, .07), .65, 3.5, "ST LEONARD", .045, "#7a1f28")
    rotulo(m, g.mueve(0, 0, .07), .5, 3.1, "PEACE GARDEN", .044, "#7a1f28")
    # cartel negro de la iglesia junto a la reja
    g = cara_hanover(esq + dh * 6.0 - nh * .35, esq + dh * 7.9 - nh * .35)
    m.caja(g, 0, 1.9, 1.5, 3.3, -.04, .04, "c_pintura", "#1c1e1d", sin=())
    for txt, y in (("ST LEONARD", 2.95), ("CATHOLIC", 2.6), ("CHURCH", 2.25)):
        rotulo(m, g.mueve(0, 0, .045), .95 - len(txt) * .08, y, txt, .04, "#ded9cc")
    for x in (.1, 1.8):
        m.barras(g.p(x, 0, 0), g.p(x, 1.5, 0), .07, "c_hierro", hierro)
    # arriates de ladrillo con seto redondo y flores, imágenes blancas y arbolitos
    for x, y in ((47.0, -462.0), (52.0, -456.0), (57.0, -450.0), (51.0, -445.0), (58.0, -445.0), (45.0, -457.0)):
        g = Marco(tuple(en(x - 1.0, y)), (1, 0))
        m.caja(g, 0, 2.0, 0, .55, -.6, .6, LADRILLO, "#8f5a47", sin=("abajo",))
        matas(m, en(x - .45, y, .95), .45, 130)
        matas(m, en(x + .5, y, .75), .35, 80)
        for _ in range(30):
            q = en(x + az.uniform(-.9, .9), y + az.uniform(-.5, .5), .62)
            m.tri(np.array([[q + [-.05, 0, 0], q + [.05, 0, 0], q + [0, .05, .05]]]), "c_pintura", "#e8e4e0")
    for x, y in ((55.0, -453.0), (49.0, -450.0), (60.0, -448.0)):
        m.caja(Marco(tuple(en(x, y)), (1, 0)), -.3, .3, 0, 1.0, -.3, .3, GRANITO, "#b5b0a6", sin=("abajo",))
        m.torno(tuple(en(x, y, 1.0)), [(.26, 0), (.18, .55), (.14, .95), (.19, 1.15), (.07, 1.28)], "c_pintura", "#e6e2d6", n=10)
        elipsoide(m, en(x, y, 2.42), np.eye(3), np.array([.12, .12, .15]), "c_pintura", "#e6e2d6", 10)
    for x, y in ((43.5, -459.5), (50.0, -464.5), (56.0, -459.0), (62.0, -450.5), (54.0, -440.0)):
        base_ = en(x, y, .09)
        for _ in range(4):
            top = base_ + [az.uniform(-.7, .7), az.uniform(-.7, .7), az.uniform(2.3, 3.3)]
            m.barras(base_, top, .07, "c_madera", "#4f473d")
            matas(m, top, .75, 150)


def clough():
    m = pz.malla("clough_house")
    pol = np.array(ED[751]["p"])
    bloque(m, pol, suelo(pol), 9.0, 3, "#855040", paso=2.2, vano=(.9, 1.5), peto=0, cornisa="#7d766a", dinteles="#855040", marco_v="#d8d2c2", tejado=False)
    a, b = np.array([21.2, -289.9]), np.array([26.5, -278.5])
    pl = cuadro(np.array([26.2, -293.6]), (.6, .8), 12.1, 8.6)
    dos_aguas(m, pl, suelo(pol) + 9.0, suelo(pol) + 11.2, "#55504a", "c_pizarra", .15, hastial=LADRILLO, color_h="#855040")


def goodwin():
    m = pz.malla("goodwin_house")
    pol = np.array(ED[335]["p"])
    bloque(m, pol, suelo(pol), 8.8, 3, "#874e3f", paso=1.9, vano=(.9, 1.6), peto=.4, cornisa="#d5cdbc")


# ============================================================ Paul Revere Mall (el Prado)

MALL = np.array([[36, -293], [57, -287], [61, -282], [69, -274], [80, -284], [90, -300], [97, -312], [99, -315], [118, -329], [129, -334], [125, -347], [121, -364], [112, -359], [96, -343], [82, -327], [69, -329], [41, -306], [45, -300]], float)
EJE_O, EJE_E = np.array([47.0, -290.0]), np.array([123.0, -350.0])


def arbol(m, x, y, alto=9.0, color="#4b6a2e"):
    z = float(cota(x, y))
    m.torno((x, y, z), [(.26, 0), (.17, .5), (.14, 3.0), (.09, alto * .62)], "c_madera", "#5a5146", n=9)
    top = np.array([x, y, z + alto * .72])
    for _ in range(9):
        d = az.normal(size=3)
        d /= np.linalg.norm(d)
        m.barras([x, y, z + az.uniform(2.6, 4.2)], top + d * [1.8, 1.8, 1.5], .06, "c_madera", "#4f473d")
    with m.en(0, 1):
        for _ in range(1100):
            d = az.normal(size=3)
            d /= np.linalg.norm(d)
            p = top + d * [2.6, 2.6, alto * .27] * az.uniform(.35, 1.0)
            e1, e2 = az.normal(size=3), az.normal(size=3)
            e1 /= np.linalg.norm(e1)
            e2 -= e1 * (e1 @ e2)
            e2 /= np.linalg.norm(e2)
            c = varia(color, .28, az)
            m.tri(np.array([[p - e1 * .2, p + e2 * .11, p + e1 * .2], [p + e1 * .2, p - e2 * .11, p - e1 * .2]]), "c_lona", c)
    with m.en(2):
        m.torno(tuple(top - [0, 0, 2.2]), [(0, 0), (2.2, 1.0), (2.4, 2.6), (1.4, 4.0), (0, 4.4)], "c_lona", color, n=8)


def elipsoide(m, c, ejes, semi, slot, color, n=16):
    """ejes: matriz 3x3 con los tres ejes en filas; semi: semiejes."""
    t = np.linspace(0, math.pi, n // 2 + 1)
    p = np.linspace(0, 2 * math.pi, n + 1)[:-1]
    loc = np.stack([np.outer(np.sin(t), np.cos(p)), np.outer(np.sin(t), np.sin(p)), np.outer(np.cos(t), np.ones_like(p))], -1) * semi
    V = (c + loc @ ejes).reshape(-1, 3)
    F = []
    for i in range(len(t) - 1):
        for j in range(n):
            a, b, cc, d = i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j
            F += [(a, d, cc), (a, cc, b)]
    m.malla_suelta(V, F, slot, color, suave=80)


def miembro(m, puntos, radios, slot, color, n=10):
    """Tubo de radio variable por una línea quebrada (patas, cuello, brazos)."""
    P = np.asarray(puntos, float)
    for i in range(len(P) - 1):
        d = P[i + 1] - P[i]
        d /= np.linalg.norm(d)
        x = np.cross(d, [0, 0, 1.0] if abs(d[2]) < .9 else [1.0, 0, 0])
        x /= np.linalg.norm(x)
        y = np.cross(d, x)
        a = np.linspace(0, 2 * math.pi, n + 1)[:-1]
        o = np.cos(a)[:, None] * x + np.sin(a)[:, None] * y
        V = np.vstack([P[i] + o * radios[i], P[i + 1] + o * radios[i + 1]])
        F = [t for j in range(n) for t in ((j, (j + 1) % n, n + (j + 1) % n), (j, n + (j + 1) % n, n + j))]
        m.malla_suelta(V, F, slot, color, suave=70)
    for i in range(len(P)):
        elipsoide(m, P[i], np.eye(3), np.array([radios[i]] * 3), slot, color, 10)


def estatua():
    """Paul Revere a caballo, de Cyrus Dallin (colocada en 1940): bronce sobre pedestal de granito."""
    m = pz.malla("estatua_revere")
    x, y = 111.0, -338.0
    z = float(cota(x, y))
    u = (EJE_E - EJE_O) / np.linalg.norm(EJE_E - EJE_O)              # el caballo mira hacia Hanover Street
    f = np.array([u[0], u[1], 0.0])
    l = np.array([-u[1], u[0], 0.0])
    k = np.array([0, 0, 1.0])
    o = np.array([x, y, z])
    g = Marco((x, y, z), u)
    gr = "#8f8880"
    for a, c, b0, b1 in ((2.9, 1.95, 0, .25), (2.55, 1.6, .25, .5)):
        m.caja(g, -a, a, b0, b1, -c, c, "c_granito", gr, sin=("abajo",))
    ov = lambda ra, rc: [o + f * ra * math.copysign(abs(math.cos(t)) ** .6, math.cos(t)) + l * rc * math.copysign(abs(math.sin(t)) ** .6, math.sin(t)) for t in np.linspace(0, 2 * math.pi, 33)[:-1]]

    def anillo(r0, h0, r1, h1):
        A, B = np.array(ov(*r0)) + k * h0, np.array(ov(*r1)) + k * h1
        m.cuad(np.stack([A, np.roll(A, -1, 0), np.roll(B, -1, 0), B], 1), "c_granito", gr)
    perfil = [((2.2, 1.25), .5), ((2.2, 1.25), .8), ((1.95, 1.05), .95), ((1.85, .98), 3.5), ((2.1, 1.2), 3.65), ((2.1, 1.2), 3.85), ((1.8, .95), 4.0)]
    for (r0, h0), (r1, h1) in zip(perfil, perfil[1:]):
        anillo(r0, h0, r1, h1)
    top = np.array(ov(1.8, .95)) + k * 4.0
    m.tri(np.stack([np.tile(o + k * 4.02, (32, 1)), top, np.roll(top, -1, 0)], 1), "c_granito", gr)
    br = "#3f5348"
    B = lambda a, b, c=0.0: o + f * a + k * (b + 4.02) + l * c
    E = np.array([f, l, k])
    cab = math.radians(14)
    Ec = np.array([f * math.cos(cab) + k * math.sin(cab), l, -f * math.sin(cab) + k * math.cos(cab)])
    elipsoide(m, B(0, 1.75), Ec, np.array([1.15, .48, .62]), "c_bronce", br, 24)
    elipsoide(m, B(-.72, 1.62), Ec, np.array([.66, .53, .66]), "c_bronce", br, 20)
    elipsoide(m, B(.7, 1.98), Ec, np.array([.6, .46, .68]), "c_bronce", br, 20)
    miembro(m, [B(.85, 2.2), B(1.22, 2.85), B(1.35, 3.25)], [.38, .24, .17], "c_bronce", br)          # cuello
    miembro(m, [B(1.33, 3.3), B(1.66, 3.05), B(1.84, 2.82)], [.2, .14, .09], "c_bronce", br)         # cabeza
    for s in (-1, 1):
        miembro(m, [B(1.3, 3.42, .09 * s), B(1.27, 3.66, .12 * s)], [.055, .012], "c_bronce", br, 7)
        miembro(m, [B(-.85, 1.45, .3 * s), B(-.62 - .1 * (s > 0), .82, .33 * s), B(-1.0, .42, .3 * s), B(-.9, .08, .3 * s)], [.27, .13, .085, .12], "c_bronce", br)
    miembro(m, [B(.82, 1.7, -.26), B(.98, .95, -.28), B(.9, .42, -.27), B(.96, .08, -.27)], [.21, .11, .08, .115], "c_bronce", br)   # mano apoyada
    miembro(m, [B(.85, 1.75, .26), B(1.5, 1.5, .28), B(1.6, .95, .28), B(1.4, .72, .28)], [.21, .11, .08, .11], "c_bronce", br)      # mano alzada
    miembro(m, [B(-1.25, 1.95), B(-1.65, 1.75), B(-1.8, 1.15), B(-1.75, .6)], [.1, .19, .17, .05], "c_bronce", br)                   # cola
    for i in range(9):                                               # crin
        t = i / 8
        miembro(m, [B(.85 + .45 * t, 2.55 + .78 * t, 0), B(.55 + .45 * t, 2.55 + .7 * t, -.2)], [.09, .02], "c_bronce", br, 6)
    # jinete
    miembro(m, [B(-.1, 2.35), B(-.02, 2.95), B(.05, 3.3)], [.3, .27, .2], "c_bronce", br, 14)
    elipsoide(m, B(.1, 3.68), E, np.array([.17, .15, .2]), "c_bronce", br, 16)
    m.torno(tuple(B(.1, 3.8)), [(.3, 0), (.29, .03), (.17, .06), (.14, .17), (0, .2)], "c_bronce", br, n=3, suave=0)   # tricornio
    for s in (-1, 1):
        miembro(m, [B(-.1, 2.35, .2 * s), B(.4, 2.15, .52 * s), B(.28, 1.45, .58 * s), B(.55, 1.35, .6 * s)], [.19, .13, .09, .08], "c_bronce", br)
        miembro(m, [B(.45, 1.62, .5 * s), B(.28, 1.3, .58 * s)], [.02, .03], "c_bronce", br, 6)
    miembro(m, [B(.0, 3.15, .25), B(.25, 2.8, .45), B(.55, 2.85, .3)], [.13, .09, .065], "c_bronce", br)             # brazo de las riendas
    miembro(m, [B(.0, 3.15, -.25), B(-.05, 2.8, -.65), B(.2, 2.65, -.95)], [.13, .09, .065], "c_bronce", br)         # brazo extendido
    miembro(m, [B(.55, 2.85, .3), B(1.7, 2.9, .12)], [.015, .015], "c_bronce", br, 6)
    miembro(m, [B(-.2, 2.9), B(-.55, 2.45), B(-.75, 2.25)], [.18, .22, .1], "c_bronce", br)                          # faldón de la casaca


def mall():
    m = pz.malla("paul_revere_mall")
    from matplotlib.path import Path as Camino
    cam = Camino(MALL)
    paso = 1.0
    Q, C = [], []
    for x in np.arange(36, 130, paso):
        for y in np.arange(-365, -273, paso):
            if cam.contains_point((x + .5, y + .5)):
                q = np.array([[x, y], [x + paso, y], [x + paso, y + paso], [x, y + paso]])
                Q.append(np.column_stack([q, cota(q[:, 0], q[:, 1]) + .05]))
    for q in Q:
        m.cuad([q], LADRILLO, varia("#875d4e", .08, az))
    u = (EJE_E - EJE_O) / np.linalg.norm(EJE_E - EJE_O)
    v = np.array([-u[1], u[0]])
    largo = float(np.linalg.norm(EJE_E - EJE_O))
    # muros laterales de ladrillo con las placas de bronce
    lados = ([(69, -274), (80, -284), (90, -300), (99, -315), (118, -329), (129, -334)], [(41, -306), (69, -329), (82, -327), (96, -343), (112, -359), (121, -364)])
    nplaca = 0
    for k, lado in enumerate(lados):
        pts = [np.array(p, float) for p in lado]
        if k == 1:
            pts = pts[::-1]
        for p, q in zip(pts, pts[1:]):
            p2, q2 = (q, p)
            f = Marco.entre(p, q, 0)
            c = (p + q) / 2
            if float(f.n[:2] @ (np.array([80.0, -316.0]) - c)) < 0:
                f = Marco.entre(q, p, 0)
            l = float(np.linalg.norm(q - p))
            zz = float(cota(*c))
            f = f.mueve(0, zz, 0)
            m.caja(f, 0, l, -1.0, 2.5, -.4, 0, LADRILLO, "#875142", sin=("abajo",))
            m.caja(f, -.05, l + .05, 2.5, 2.68, -.48, .08, GRANITO, "#9a948a", sin=())
            x = 2.0
            while x + 1.2 < l and nplaca < 13:
                m.caja(f, x, x + 1.15, .85, 1.95, 0, .05, "c_bronce", "#3f4a3a", bisel=.02)
                with m.en(0):
                    for j in range(8):
                        m.caja(f, x + .14, x + 1.01 - (j % 3) * .06, 1.72 - j * .1, 1.755 - j * .1, .05, .056, "c_bronce", "#8a7a4a")
                nplaca += 1
                x += 5.5
    # fuente: pilón redondo de granito con surtidor
    x, y = 67.0, -302.0
    z = float(cota(x, y))
    m.torno((x, y, z), [(2.3, 0), (2.4, .1), (2.3, .5), (2.45, .62), (2.2, .66), (2.05, .5), (1.9, .25), (0, .25)], GRANITO, "#98928a", n=32)
    m.torno((x, y, z + .45), [(1.98, 0), (0, .01)], "c_escaparate", n=32)
    m.torno((x, y, z + .25), [(.45, 0), (.25, .2), (.18, .9), (.65, 1.1), (.7, 1.2), (.15, 1.22), (.1, 1.6), (0, 1.75)], GRANITO, "#98928a", n=16)
    # bancos, jardineras y dos hileras de tilos
    for t in np.arange(14, largo - 14, 9.0):
        for s in (-1, 1):
            p = EJE_O + u * t + v * 3.9 * s
            zz = float(cota(*p))
            f = Marco((p[0], p[1], zz), u)
            for b, c0, c1 in ((.42, -.22, .22),):
                m.caja(f, -1.0, 1.0, b, b + .07, c0, c1, "c_madera", "#4d5a45", sin=())
            m.caja(f, -1.0, 1.0, .55, .95, -.26 * s - .03, -.26 * s + .03, "c_madera", "#4d5a45", sin=())
            for a in (-.9, .9):
                m.caja(f, a - .05, a + .05, 0, .55, -.22, .22, "c_hierro", "#1c1c1c", sin=())
    # bandas de granito: cuatro a lo largo y una de través cada 7,5 m, con hilada de ladrillo oscuro a cada lado
    def banda(p0, p1, ancho, col, slot, alto):
        L = float(np.linalg.norm(p1 - p0))
        d = (p1 - p0) / L
        w = np.array([-d[1], d[0]]) * ancho / 2
        n = max(1, int(L / .9))
        for i in range(n):
            a_, b_ = p0 + d * L * i / n, p0 + d * L * (i + .99) / n
            if not cam.contains_point((a_ + b_) / 2):
                continue
            q = np.array([a_ - w, b_ - w, b_ + w, a_ + w])
            m.cuad([np.column_stack([q, cota(q[:, 0], q[:, 1]) + alto])], slot, varia(col, .05, az))

    lineas = [(EJE_O + v * s - u * 6, EJE_E + v * s + u * 4) for s in (-7.2, -2.4, 2.4, 7.2)]
    lineas += [(EJE_O + u * t - v * 16, EJE_O + u * t + v * 16) for t in np.arange(3.0, largo, 7.5)]
    for p0, p1 in lineas:
        banda(p0, p1, 1.0, "#5e4238", LADRILLO, .058)
        banda(p0, p1, .62, "#b3ada2", GRANITO, .064)
    for t in np.arange(10.0, largo - 8, 15.0):
        for s in (-4.8, 4.8):
            p = EJE_O + u * t + v * s
            if not cam.contains_point(p):
                continue
            z_ = float(cota(*p))
            m.torno((p[0], p[1], z_), [(.52, 0), (.82, 1.0), (.84, 1.08), (.74, 1.08), (0, .98)], "c_hormigon", "#cfc9ba", n=20)
            matas(m, (p[0], p[1], z_ + 1.15), .5, 90)


# ============================================================ Copp's Hill

COPPS = np.array([[-60, -127], [-70, -146], [-68, -147], [-74, -160], [-59, -171], [-41, -179], [-61, -214], [-124, -181], [-150, -168], [-150, -160], [-141, -74], [-117, -88], [-93, -103], [-71, -119]], float)


def lapida(nombre, forma):
    m = pz.malla(nombre, instancias=[], distancia_max=160)
    a = {"a": [(-.27, 0), (.27, 0), (.27, .5), (.17, .54)], "b": [(-.22, 0), (.22, 0), (.22, .62)], "c": [(-.3, 0), (.3, 0), (.3, .42)]}[forma]
    if forma == "a":
        t = np.linspace(0, math.pi, 9)
        pts = a[:3] + [(.17 * math.cos(x), .54 + .2 * math.sin(x)) for x in t] + [(-.27, .5)]
        pts.insert(3, (.17, .52))
    elif forma == "b":
        t = np.linspace(0, math.pi, 9)[1:-1]
        pts = a + [(.22 * math.cos(x), .62 + .14 * math.sin(x)) for x in t] + [(-.22, .62)]
    else:
        pts = a + [(.12, .5), (0, .66), (-.12, .5), (-.3, .42)]
    q = np.array(pts, float)
    f = Marco((0, 0, -.12), (1, 0))
    T = triangular(q)
    col = "#5d615d"
    m.tri(f.p(q[:, 0], q[:, 1] + .08, .045)[T], "c_pizarra", col)
    m.tri(f.p(q[:, 0], q[:, 1] + .08, -.045)[T][:, ::-1], "c_pizarra", col)
    r = np.roll(q, -1, 0)
    m.cuad(np.stack([f.p(q[:, 0], q[:, 1] + .08, -.045), f.p(r[:, 0], r[:, 1] + .08, -.045), f.p(r[:, 0], r[:, 1] + .08, .045), f.p(q[:, 0], q[:, 1] + .08, .045)], 1), "c_pizarra", col)
    with m.en(0):
        for j in range(5):
            w = .15 - (j % 2) * .04
            m.plano(f, -w, w, .42 - j * .07, .435 - j * .07, .047, "c_pizarra", "#3b3e3b")
    return m


def copps():
    from matplotlib.path import Path as Camino
    cam = Camino(COPPS)
    tipos = [lapida(f"lapida_{k}", k) for k in "abc"]
    g = math.atan2(-33, 63)
    d1 = np.array([math.cos(g), math.sin(g)])
    d2 = np.array([-d1[1], d1[0]])
    o = COPPS.mean(0)
    for i in range(-60, 61):
        for j in range(-60, 61):
            p = o + d1 * i * 1.15 + d2 * j * 2.5 + az.uniform(-.25, .25, 2)
            if not cam.contains_point(p) or not all(cam.contains_point(p + q) for q in ((2.5, 0), (-2.5, 0), (0, 2.5), (0, -2.5))):
                continue
            if i % 17 in (0, 1) or j % 8 == 0 or az.random() < .22:       # sendas y huecos
                continue
            t = tipos[az.integers(3)]
            pz.inst[t.nombre].append([round(float(p[0]), 3), round(float(p[1]), 3), round(float(cota(*p)), 3), round(math.degrees(g + math.pi / 2 + az.uniform(-.09, .09)), 2), round(float(az.uniform(.8, 1.2)), 3)])
    m = pz.malla("copps_hill")
    for p, q in zip(COPPS, np.roll(COPPS, -1, 0)):                   # muro de piedra y verja
        l = float(np.linalg.norm(q - p))
        n = max(1, int(l / 6))
        for k in range(n):
            a, b = p + (q - p) * k / n, p + (q - p) * (k + 1) / n
            f = Marco.entre(a, b, 0)
            c = (a + b) / 2
            if cam.contains_point(c + f.n[:2] * .5):
                f = Marco.entre(b, a, 0)
            za, zb = float(cota(*(c + f.n[:2] * 1.2))), float(cota(*(c - f.n[:2] * 1.2)))
            base, alto = min(za, zb), max(za, zb) + .9
            s = l / n
            f = f.mueve(0, base, 0)
            m.caja(f, 0, s, -.8, alto - base, -.45, 0, "c_granito", "#7d766b", sin=("abajo",))
            m.caja(f, -.02, s + .02, alto - base, alto - base + .14, -.52, .07, GRANITO, "#98928a", sin=())
            m.verja(f, 0, s, alto - base + .14, 1.25, .14, .022, color="#171918", c=-.22, postes=0)
    # caseta de herramientas (HABS MA-13-BOST-20A): planta cuadrada de sillería con cornisa de ménsulas y paneles
    cx, cy = -100.0, -140.0
    z = float(cota(cx, cy))
    base = cuadro((cx - 1.6, cy - 1.6), d1, 3.2, 3.2)
    for i, (f, l) in enumerate(marcos_de(base, z)):
        h = Hueco(l / 2, .25, .95, 2.3, prof=.14)
        m.muro(f, 0, l, -.5, 3.5, [h], "c_arenisca", "#a59a88")
        m.puerta(f, h, 1, "#55504a", "c_madera") if i == 0 else m.plano(f, h.a - h.w / 2, h.a + h.w / 2, h.b, h.b + h.h, -h.prof, "c_arenisca", "#978c7a")
        m.recercado(f, h, .14, .05, slot="c_arenisca", color="#b3a894")
        for x in (.45, l - .45):
            for b0, b1 in ((.45, 1.3), (1.5, 2.9)):
                m.caja(f, x - .28, x + .28, b0, b1, 0, .045, "c_arenisca", "#b0a592", bisel=.025)
        m.cornisa(f, 0, l, 3.2, CORNISA, .4, .45, "c_arenisca", "#aba08e", vueltas=(.4, .4), mensula=.45)
    m.torno((cx, cy, z + 3.65), [(2.25, 0), (0, .8)], "c_pizarra", "#55575a", n=4, suave=0, marco=Marco((cx, cy, z), (math.cos(g + math.pi / 4), math.sin(g + math.pi / 4))))


def terraza():
    """Copp's Hill Terrace. NPS, ficha de 1990, pp. 2, 3, 17, 19, 21 y 23. Trazado OSM, ortofoto de 2013 y relieve láser."""
    m = pz.malla("copps_terrace")
    # Origen en el descansillo donde se separan los dos accesos. U hacia el oeste, V hacia Charter.
    origen = np.array([-41.9, -92.2])
    ejes = np.array([[-3., 2.], [-2., -3.]]) / math.sqrt(13)
    def xy(a, b):
        return origen + np.array([a, b]) @ ejes
    def punto(a, b, z):
        return np.array([*xy(a, b), z])
    def eje(a, b):
        p, q = xy(*a), xy(*b)
        return Marco((*p, 0), q - p), float(np.linalg.norm(q - p))
    def suelo(u, v):
        return float(cota(*xy(u, v)))
    rng = np.random.default_rng(1988)
    f = Marco((*origen, 0), ejes[0])
    granito, roca, cemento, hierro = "c_granito", "c_piedra", "c_hormigon", "c_hierro"
    gris, tapa, piedra = "#aaa497", "#c5bfb0", "#726c63"
    def caja(u, U, v, V, z, Z, mat=granito, color=gris):
        m.caja(f, u, U, z, Z, -V, -v, mat, color, sin="abajo")
    def tramo(a, b, h0, h1, ancho, espesor, mat, tinte, fondo=None):
        # Prisma con coronación continua. La cara inferior queda dentro del soporte.
        g, L = eje(a, b)
        p, q = -ancho / 2, ancho / 2
        z0, z1 = (h0 - espesor, h1 - espesor) if fondo is None else (fondo, fondo)
        A, B, C, D = g.p(0,h0,p), g.p(0,h0,q), g.p(L,h1,q), g.p(L,h1,p)
        E, F, G, H = g.p(0,z0,p), g.p(0,z0,q), g.p(L,z1,q), g.p(L,z1,p)
        m.cuad(np.array([[A,B,C,D],[F,G,C,B],[H,E,A,D],[E,F,B,A],[G,H,D,C]]), mat, tinte)
    def muro(a, b, h0, h1, base, ancho=.47, hiladas=False):
        a,b = np.array(a),np.array(b)
        g,L = eje(a,b)
        medio = ancho / 2
        tramo(a,b,h0-.145,h1-.145,ancho-.06,0,roca,piedra,base)
        if hiladas:
            with m.en(0,1):
                for i in range(math.ceil((min(h0,h1) - .16 - base) / .41)):
                    z = base + .41 * i
                    limite = min(z + .4, min(h0,h1)-.155)
                    if limite < z+.04:continue
                    juntas = np.r_[0,np.arange(.56 if i%2 else 1.12,L-.12,1.12),L]
                    for x, y in zip(juntas,juntas[1:]):
                        m.caja(g,x+.006,y-.006,z,limite,-medio-.004,medio+.004,granito,varia("#827c70",.12,rng),sin="abajo")
        tramo(a,b,h0,h1,ancho+.08,.16,granito,tapa)
    def barrote(a,b,h,k):
        g,L = eje(a,b)
        n = max(1,math.ceil(L/1.76))
        dist = np.linspace(0,L,n+1)
        z = np.linspace(h,k,n+1)
        m.barras(g.p(dist,z),g.p(dist,z+.99),.054,hierro,"#282925")
        for r in (.19,.9):
            m.barras([g.p(0,h+r)],[g.p(L,k+r)],.044,hierro,"#20241e")
        with m.en(0,1):
            t = np.linspace(0,1,n*11+1)[1:-1]
            z = h+(k-h)*t
            m.barras(g.p(L*t,z+.18),g.p(L*t,z+.98),.019,hierro,"#282925")
    def escalera(a,b,h,k,n,ancho=3.12,descansos=(),costados=(-1,1)):
        a,b = np.array(a,float),np.array(b,float)
        g,L = eje(a,b)
        d = (b-a) / L
        lado = np.array([d[1],-d[0]])
        dh = (k-h)/n
        huella = (L-sum(q for _,q in descansos))/n
        assert .28 < huella < .62 and .08 < abs(dh) < .20
        x=0.
        bordes=[(x,h)]
        piezas=[]
        for i in range(n):
            t = h + i*dh
            z = max(t,t+dh)
            y = x+huella
            piezas.append((x,y,z-1.6,z,-ancho/2,ancho/2))
            if i+1 in dict(descansos):
                bordes.append((y,t+dh))
                x = y
                y += dict(descansos)[i+1]
                piezas.append((x,y,t+dh-1.6,t+dh,-ancho/2,ancho/2))
                bordes.append((y,t+dh))
            x=y
        assert abs(L-x)<.00001
        m.cajas(g,piezas,granito,"#b1aa9f",sin="abajo")
        bordes.append((L,k))
        for lado_ in costados:
            p=a+lado_*lado*(ancho/2+.19)
            for (s,z),(t,w) in zip(bordes,bordes[1:]):
                muro(p+s*d,p+t*d,z+.76,w+.76,min(z,w)-1.9,.42)
    # Dos tramos de ocho escalones visibles en la foto de 1988, con un rellano intermedio.
    caja(-1.56,1.56,-1.56,1.56,7.65,9.42)
    escalera((0,1.56),(0,8.65),9.42,12.02,16,descansos=((8,1.04),))
    # Al este se baja hasta la acera, con cambio de dirección en dos descansillos.
    escalera((0,-1.56),(0,-5.54),9.42,7.96,9)
    caja(-1.56,1.56,-8.66,-5.54,5.75,7.96)
    escalera((-1.56,-7.10),(-3.99,-7.10),7.96,7.58,4)
    caja(-7.11,-3.99,-8.66,-5.54,5.75,7.58)
    muro((1.75,-5.54),(1.75,-8.85),8.72,8.72,5.65)
    muro((-1.56,-8.85),(1.75,-8.85),8.72,8.72,5.65)
    muro((-7.30,-5.35),(-3.99,-5.35),8.34,8.34,6)
    muro((-7.30,-8.66),(-7.30,-5.35),8.34,8.34,6)
    escalera((-5.55,-8.66),(-5.55,-17.83),7.58,4.91,17,descansos=((8,1.05),))
    tramo((-5.55,-17.83),(-5.55,-19.45),4.91,4.81,3.12,.55,granito,gris)
    # Al oeste se llega al paseo inferior. El segundo acceso da a la misma acera.
    escalera((1.56,0),(9.40,0),9.42,7.23,16,descansos=((8,1.08),))
    tramo((9.40,0),(34.60,0),7.23,6.90,3.12,1.3,cemento,"#aaa397")
    muro((9.4,-1.73),(34.6,-1.73),7.31,6.98,4.6,.38)
    barrote((9.4,-1.73),(34.6,-1.73),7.31,6.98)
    escalera((34.60,0),(38.44,0),6.90,6.15,7)
    caja(38.44,41.56,-1.56,1.56,4.1,6.15)
    muro((38.44,1.75),(41.75,1.75),6.91,6.91,4.4)
    muro((41.75,1.75),(41.75,-1.56),6.91,6.91,4.4)
    escalera((40,-1.56),(40,-5.80),6.15,4.33,11)
    tramo((40,-5.80),(40,-7.08),4.33,4.24,3.12,.55,granito,gris)
    # Muro bajo paralelo a Commercial. Se interrumpe en las dos entradas.
    for a,b in [((-3.75,-17.72),(38.2,-5.74)),((-8,-18.96),(-7.35,-18.76)),((41.82,-4.75),(50.5,-2.36))]:
        muro(a,b,suelo(*a)+.84,suelo(*b)+.84,3.53,.5,True)
    # Muro de contención curvo. Las nubes de puntos muestran el salto entre las cotas 6,5 y 11,7 m.
    us=np.array([1.76,5.,9.,13.,17.,21.,25.,29.,33.,37.,41.,42.55])
    vs=np.array([8.65,8.56,8.30,7.47,6.43,5.98,6.,6.58,7.46,8.42,8.61,8.53])
    for u,U,v,V in zip(us,us[1:],vs,vs[1:]):
        muro((u,v),(U,V),12.79,12.79,6.28,.74,True)
        tramo((u,v+.25),(U,V+.25),11.94,11.94,.76,5.7,roca,piedra)
    # Terraza superior pavimentada. Las losas salvan el terreno suavizado junto al muro.
    # La retícula se ajusta al relieve real, incluidas las esquinas de las losas de Charter.
    xs=np.unique(np.r_[np.arange(-5.,42.5,.55),-1.56,1.56,us])
    ys=np.r_[np.linspace(0,1,11),np.linspace(1.05,2.,20),np.linspace(2.04,3.,25)]
    X,Y=np.meshgrid(xs,ys)
    limite_y=np.interp(X,us,vs)
    Y=np.where(Y<=1,limite_y+(12.-limite_y)*Y,np.where(Y<=2,12.+(Y-1)*9.,21.+(Y-2)*7.))
    p=origen+np.stack([X,Y],axis=-1)@ejes
    extra=.19*np.clip((Y-19.8)/2.2,0,1)*np.clip((28.4-Y)/1.2,0,1)
    Z=np.maximum(12.02,cota(*p.transpose(2,0,1))+.15+extra)
    # El acceso trasero tiene su propia escalera, alineada con la de la terraza inferior.
    Z=np.where((abs(X)<1.70)&(Y>21.3),np.minimum(Z,12.35+(Y-21.3)*.25),Z)
    p=np.dstack([p,Z])
    q=np.stack([p[:-1,:-1],p[:-1,1:],p[1:,1:],p[1:,:-1]],2)
    m.cuad(q.reshape(-1,4,3),cemento,"#a8a296")
    escalera((0,21.5),(0,25.72),12.40,13.50,8)
    tramo((0,25.72),(0,29.9),13.50,13.50,3.12,1.,cemento,gris)
    for lado in (-1.75,1.75):
        muro((lado,25.72),(lado,28.28),14.26,14.26,11.50)
    muro((-5.22,8.65),(-5.22,27.8),12.83,13.97,8.65,.57,True)
    muro((-5.22,8.65),(-1.76,8.65),12.82,12.82,8.65,.57,True)
    muro((42.55,8.53),(42.55,28),12.80,13.27,6.34,.66,True)
    muro((2.35,28.16),(42.5,28.16),13.56,13.60,10.06,.7,True)
    # Pabellón de 1913 junto a Charter. La planta se estima con los retornos de cubierta
    # del láser y la foto de la página 17. El número de vanos es aproximado.
    caja(12,27.6,23.7,28,11.52,12.30,cemento,"#999284")
    caja(12,27.6,27.6,28,12.58,15.92,cemento,"#8d8272")
    for u in (12,27.2):
        caja(u,u+.4,23.7,27.6,12.58,15.92,cemento,"#8d8272")
    for i in range(7):
        u=12.2+2.53*i
        caja(u-.2,u+.2,23.70,24.14,12.58,14.56,cemento,"#a09680")
        caja(u-.24,u+.24,23.67,24.17,12.24,12.98,granito,piedra)
        if i==6:continue
        def arco(ang):
            x=u+1.265-1.065*math.cos(ang)
            h=14.56+1.065*math.sin(ang)
            return punto(x,23.70,h),punto(x,24.14,h),punto(x,23.70,15.92),punto(x,24.14,15.92)
        for j in range(12):
            a,b,c,d=arco(math.pi*j/12)
            e,f2,g,h=arco(math.pi*(j+1)/12)
            m.cuad([[a,e,g,c],[b,d,h,f2],[a,b,f2,e]],cemento,"#a09680")
        caja(u-.2,u+.2,23.7,24.14,14.56,15.92,cemento,"#a09680")
    caja(27.18,27.58,23.7,24.14,14.56,15.92,cemento,"#a09680")
    caja(11.76,27.83,23.42,28.18,15.88,16.09,granito,gris)
    a,b,c,d=[punto(x,y,16.09) for x,y in [(11.76,23.42),(27.83,23.42),(27.83,28.18),(11.76,28.18)]]
    e,p=punto(14.2,25.8,16.95),punto(25.43,25.8,16.95)
    m.cuad([[a,b,p,e],[c,d,e,p]],"c_hierro","#555049")
    m.tri([[b,c,p],[d,a,e]],"c_hierro","#555049")
    # Bancos de listones con pies de hormigón. Se dejan libres los ejes de marcha.
    def banco(u,v,z,s):
        for t in (-.81,.81):
            caja(u+t-.075,u+t+.075,v-.29,v+.29,z-.23,z+.42,cemento,"#918c83")
            caja(u+t-.043,u+t+.043,v+s*.24-.043,v+s*.24+.043,z+.36,z+.86,hierro,"#3a3b35")
        for t in (-.19,0,.19):
            caja(u-1.04,u+1.04,v+t-.081,v+t+.081,z+.42,z+.485,"c_madera","#75553b")
        for b in (.58,.76):
            caja(u-1.04,u+1.04,v+s*.20-.028,v+s*.20+.028,z+b,z+b+.139,"c_madera","#654930")
    for x in (11,15,20,25,30,33):
        banco(x,1.34,7.23-(x-9.4)*.33/25.2,1)
    for x in (5,13,21,28,34,41):
        banco(x,11.62,12.02,-1)
    for u,v,h in [(-7.94,-16.3,0),(1.05,-10.9,0),(36.55,-5.73,0),(43.32,-3.78,0),(17,1.37,7.13),(27.5,1.37,6.99),(2.67,9.66,12.02),(13.2,10.,12.02),(28.,10.,12.02),(40.,10.4,12.02)]:
        globo(m,*xy(u,v),h or suelo(u,v))


def globo(m, x, y, z):
    m.torno((x, y, z), [(.14, 0), (.08, .25), (.05, 3.0), (.09, 3.06)], "c_hierro", "#1a1c1b", n=8)
    m.torno((x, y, z + 3.06), [(.05, 0), (.22, .1), (.27, .27), (.22, .44), (0, .54)], "c_pintura", "#f2efe4", n=14)


# ============================================================ recorrido de la Libertad (trazado SUPUESTO: el actual)

def senda():
    rutas = [[(100, -640), (84, -585), (79.3, -550.4), (82.7, -540.8), (85.5, -531), (88, -522), (89, -510), (93, -502), (104, -488), (100, -441), (130, -376), (135, -358), (121, -348), (100, -329), (75, -305), (52, -289), (40, -279), (22, -268), (8, -256), (-6, -244), (-28, -235), (-60, -221), (-100, -200), (-135, -183), (-150, -170), (-185, -90), (-230, -20)]]
    m = pz.malla("freedom_trail", sombra=False)
    for r in rutas:
        P = []
        for a, b in zip(r, r[1:]):
            n = max(1, int(math.dist(a, b) / .8))
            P += [np.array(a, float) + (np.array(b) - a) * k / n for k in range(n)]
        P = np.array(P + [np.array(r[-1], float)])
        d = np.gradient(P, axis=0)
        d /= np.linalg.norm(d, axis=1, keepdims=True)
        v = np.column_stack([-d[:, 1], d[:, 0]]) * .11
        A, B = P + v, P - v
        A = np.column_stack([A, cota(A[:, 0], A[:, 1]) + .065])
        B = np.column_stack([B, cota(B[:, 0], B[:, 1]) + .065])
        m.cuad(np.stack([B[:-1], B[1:], A[1:], A[:-1]], 1), "c_pintura", "#a8382a")


for fn in (revere, bloque_alto, pierce, mariners, sacred_heart, plaza_north_square, old_north, st_stephens, st_leonards, peace_garden, clough, goodwin, mall, estatua, copps, terraza, rachel_revere, senda):
    fn()
    print("hecho", fn.__name__, flush=True)
# se escribe en un temporal y se cambia de golpe, para que el montaje nunca vea la pieza a medias
final, pz.dir = pz.dir, pz.dir / "_tmp"
pz.guardar()
for f in sorted(pz.dir.rglob("*"), key=lambda q: q.name == "instancias.json"):
    if f.is_file():
        destino = final / f.relative_to(pz.dir)
        destino.parent.mkdir(parents=True, exist_ok=True)
        f.replace(destino)
(final / "ESTADO.txt").write_text("v4\n", encoding="utf-8")
