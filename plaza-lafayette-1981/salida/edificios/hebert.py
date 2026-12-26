"""Hébert Federal Building (1939), la cara de South Maestri Place, con huecos hundidos, zócalo, relieves, portales y escalinatas.

Reparto de huecos, el de la versión de Unreal. El árbol lo pone la pieza de árboles; el arriate de tierra es supuesto.
"""
import math

import numpy as np
from kit import Hueco, Marco
from relieve import figura

CALIZA, GRANITO_H, VERDE_H, BRONCE = "#cdc8ba", "#3c2723", "#2f5a4c", "#22241f"
# (p0, p1, qué es) de izquierda a derecha vistos desde la calle (la izquierda es el este)
HEBERT = (((31.0, -83.7), (23.5, -81.9), "portal"), ((24.1, -79.4), (13.5, -76.9), "liso"), ((13.8, -75.7), (-23.6, -66.7), "centro"),
          ((-23.9, -68.1), (-35.7, -65.2), "portal"), ((-36.3, -67.8), (-43.8, -66.0), "cuadros"))


def hebert(m, z, alto, cota):
    for (_, p0, _q), (p1, _, _r) in zip(HEBERT[:-1], HEBERT[1:]):       # los retranqueos entre paños: sin ellos se veía el interior
        if math.dist(p0, p1) > .15:
            f = Marco.entre(p0, p1, z)
            m.muro(f, 0, math.dist(p0, p1), 2.0, alto, [], "c_travertino", CALIZA)
            m.muro(f, 0, math.dist(p0, p1), -1.3, 2.0, [], "c_granito", GRANITO_H, c=.02)
    for p0, p1, que in HEBERT:
        f = Marco.entre(p0, p1, z)
        L = math.dist(p0, p1)
        a_de = lambda x: (p0[0] - x) / ((p0[0] - p1[0]) / L)          # distancia a lo largo de la fachada del punto de abscisa x
        huecos, altas, portal = [], [], None
        arriba = 9.0
        if que == "portal":
            portal = Hueco(L / 2, 1.2, min(5.6, L - 1.4), 9.1, prof=.6)
            arriba = 12.5
        if que != "cuadros":
            paso = 2.4 if que == "portal" else 3.1
            y = arriba
            while y + 1.7 < alto - 1.5:
                n = int((L - .6) / paso)
                huecos += [Hueco((L - n * paso) / 2 + paso * (i + .5), y, 1.05, 1.75, prof=.28) for i in range(n)]
                y += 4.0
        else:                                                          # dos columnas: cinco filas abajo, cuatro arriba (medido en hebert.png)
            for y, filas, p_ in [(2.5, 5, .617), (8.43, 4, .59)] + [(b, 4, .59) for b in (13.9, 19.4, 24.9, 30.4)]:
                huecos += [Hueco(a, y + k * p_, .32, .32, prof=.35) for k in range(filas) for a in (3.75, 4.35)]
        if que == "centro":
            altas = [Hueco(a_de(x), 2.6, 1.2, 4.1, prof=.4) for x in (8.0, 4.8, 2.0, -1.5, -4.5, -7.4, -10.5, -19.5) if .8 < a_de(x) < L - .8]
        if que == "liso":
            altas = [Hueco(L * t, 2.6, 1.2, 4.1, prof=.4) for t in (.3, .7)]
        todos = huecos + altas + ([portal] if portal else [])
        zoc = 2.0 if que in ("portal", "cuadros") else 2.4
        m.muro(f, 0, L, zoc, alto, todos, "c_travertino", CALIZA)
        m.muro(f, 0, L, -1.3, zoc, [h for h in todos if h.b < zoc], "c_granito", GRANITO_H, c=.14)          # zócalo de granito oscuro en placas
        for i in range(int(L / 1.6) + 1):
            x = i * 1.6
            if not portal or abs(x - L / 2) > portal.w / 2 + .1:
                m.caja(f, x - .008, x + .008, 0, zoc, .14, .146, "c_negro", "#140c0a")
        if not portal:
            m.caja(f, 0, L, zoc - .06, zoc + .1, 0, .2, "c_granito", GRANITO_H, sin="")
        for h in huecos:
            grande = h.w > .6
            m.ventana(f, h, "guillotina" if grande else "fija", color="#2c302e")
            if grande:
                m.alfeizar(f, h, "c_travertino", CALIZA)
        for h in altas:
            m.ventana(f, h, "fija", color=VERDE_H, paneles=(2, 3), marco=.07)
            m.recercado(f, h, .1, .06, slot="c_pintura", color=VERDE_H, hasta_abajo=False)
            m.caja(f, h.a - h.w / 2, h.a + h.w / 2, 4.0, 4.14, -.4, -.2, "c_pintura", VERDE_H)
        with m.en(0):                                                                     # juntas del aplacado
            y = 9.0 if que != "cuadros" else 5.0
            while y < alto - 1:
                if not any(h.b - .1 < y < h.b + h.h + .1 for h in todos):
                    m.caja(f, 0, L, y, y + .014, 0, .004, "c_negro", "#8b877c")
                y += 2.0 if que == "cuadros" else 4.0
        if que in ("centro", "liso"):
            m.cornisa(f, 0, L, 7.6, vuelo=.3, alto=.35, slot="c_travertino", color=CALIZA)
        m.caja(f, 0, L, alto - .7, alto, -.3, .3, "c_travertino", CALIZA, sin="")
        if que == "centro":
            for x in (-15.0, 11.5):                                                       # los dos altorrelieves
                a = a_de(x)
                if not .8 < a < L - .8:
                    continue
                m.caja(f, a - 1.3, a + 1.3, 3.4, 3.7, 0, .35, "c_travertino", CALIZA, bisel=.04)
                m.caja(f, a - 1.1, a + 1.1, 3.7, 7.1, 0, .08, "c_travertino", "#c0baac")
                figura(m, f, a - .4, 3.7, 2.4, .2, brazo=1)
                figura(m, f, a + .45, 3.7, 2.9, .2, brazo=-1)
        if portal:
            h = portal
            g = f.mueve(c=-h.prof)                                                        # vidriera de bronce con sus puertas
            a0, a1 = h.a - h.w / 2, h.a + h.w / 2
            m.plano(g, a0, a1, 1.2, 10.3, 0, "c_ventana")
            n = max(3, round(h.w / 1.05))
            for i in range(n + 1):
                x = a0 + h.w * i / n
                m.caja(g, x - .055, x + .055, 1.2, 10.3, 0, .16, "c_hierro", BRONCE)
            for y in (1.2, 3.6, 4.4, 5.9, 7.4, 8.9, 10.2):
                m.caja(g, a0, a1, y, y + .11, 0, .18, "c_hierro", BRONCE)
            for i in range(n):
                x = a0 + h.w * (i + .5) / n
                m.caja(g, x + .12, x + .18, 2.1, 2.7, .12, .2, "c_bronce", "#7a6436")
            for x in (a0 - .55, a1 + .55):
                m.caja(f, x - .5, x + .5, 1.2, 10.7, 0, .12, "c_travertino", CALIZA, bisel=.05)
            m.cornisa(f, a0 - 1.1, a1 + 1.1, 10.7, vuelo=.4, alto=.5, slot="c_travertino", color=CALIZA)
            if que == "portal" and p0[0] < 0:
                continue                                                                  # la de la esquina va aparte, medida
            pie = f.p(h.a, 0, 3.0)                                                        # escalinata que baja por tres lados
            baja = float(cota(pie[0], pie[1])) - z
            n = max(3, round((1.2 - baja) / .17))
            t = (1.2 - baja) / n
            for k in range(n):
                v = .32 * (n - 1 - k)
                m.caja(f, a0 - .9 - v, a1 + .9 + v, baja - .3 if k == 0 else baja + t * k, baja + t * (k + 1), 0, .8 + v, "c_granito", "#4a3632", sin="")


