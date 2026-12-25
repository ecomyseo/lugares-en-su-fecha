"""Cotas, colores y piezas que se repiten en la mansión Flood."""
import math
import sys

import numpy as np

sys.path.insert(0, "D:/dev/san-francisco-1980/blender")
sys.path.insert(0, "D:/dev/san-francisco-1980/tools")
import cota  # noqa: E402
from kit import *  # noqa: E402,F403

# ---------------- colores
ARE = "#8e6a5a"          # arenisca parda de Connecticut, algo apagada
ARE2 = "#876455"         # molduras con la lluvia
ARE3 = "#765749"
ARE4 = "#a48074"          # balaustradas: más claras y rosadas en 1974         # zócalo sucio
CARP = "#ebe7da"         # carpintería pintada de blanco (diapositivas de 1971 y 1974)
BRONCE = "#567262"
CUB = "#8c847a"
GLOBO = "#ece9dc"
S = "c_arenisca"

# ---------------- planta (s, t)
S0, S1, T0, T1 = 83.5, 117.9, 31.45, 72.25
CENTRO = (S0 + S1) / 2                      # 100,7
SC0, SC1, TC = 96.8, 104.8, 30.8            # cuerpo central sobre el pórtico
PS0, PS1, PT = 92.5, 109.1, 25.2            # pórtico
REC, RT0, RT1 = .35, 41.0, 55.6             # retranqueo del cuerpo medio de los costados

# ---------------- cotas
ZB = 87.0                                   # arranque de los muros
ZP = 92.1                                   # piso principal
P1 = (92.5, 3.5, 1.45)                      # base, alto, ancho
P2 = (98.85, 3.3, 1.35)
P3 = (104.35, 1.35, 1.2)
ZIMP = 97.6                                 # imposta, hasta 98,6
ZCOR = 105.95                               # cornisa principal, hasta 107,0
ZBAL = 107.0                                # balaustrada, hasta 108,45


def cortes(H, o=.35, extra_a=(), extra_b=()):
    """Cortes del muro alrededor de cada hueco: los vértices que quedan bajo el recerco salen negros al hornear la oclusión
    y, sin estos, la mancha se estira por todo el paño (sobre todo en los niveles lejanos)."""
    a = [x for h in H for x in (h.a - h.w / 2 - o, h.a + h.w / 2 + o)] + list(extra_a)
    b = [y for h in H for y in (h.b - o, h.b + h.h + o)] + list(extra_b)
    return {"cortes_a": a, "cortes_b": b}


def muro_cortado(m, f, a0, a1, b0, b1, H, slot, color, c=0.0, orla=0, extra_b=(), o=.35):
    """m.muro con cortes junto a los huecos en los niveles 0 y 1; en el 2, sin subdividir.
    En los niveles 1 y 2 el paño va 3,5 cm delante: la oclusión se hornea con la sillería del nivel 0 puesta y,
    en el mismo plano, el muro que queda debajo salía negro al quitarla."""
    k = cortes(H, o, extra_b=extra_b)
    with m.en(0):
        m.muro(f, a0, a1, b0, b1, H, slot, color, c=c, orla=orla, **k)
    with m.en(1):
        # los cortes, por fuera de pilastras y ménsulas (a .62 del hueco)
        m.muro(f, a0, a1, b0, b1, H, slot, color, c=c + .035, orla=0, **cortes(H, .62, extra_b=extra_b))
    with m.en(2):
        m.muro(f, a0, a1, b0, b1, H, slot, color, c=c + .035, orla=0)


def xy(s, t):
    x, y = geo.de_calle(s, t)
    return float(x), float(y)


def pt(s, t, z):
    return np.array([*xy(s, t), z])


def marco(s, t, mira):
    return Marco.calle(s, t, 0.0, mira)


def entre(a, b):
    """Marco entre dos puntos (s, t), de izquierda a derecha visto desde fuera: (marco, largo)."""
    p, q = xy(*a), xy(*b)
    return Marco.entre(p, q, 0.0), math.hypot(q[0] - p[0], q[1] - p[1])


def camino(m, puntos, z, perfil, vuelo, alto, slot=S, color=ARE, cerrado=False):
    """Moldura por puntos (s, t) recorridos de izquierda a derecha vistos desde fuera (antihorario visto desde arriba)."""
    Q = np.array([pt(s, t, z) for s, t in puntos])
    with m.en(0, 1):
        m.barrido(Q, (0, 0, 1), escala(perfil, vuelo, alto), slot, color, cerrado=cerrado)
    with m.en(2):
        m.barrido(Q, (0, 0, 1), escala([(0, 0), (1, .5), (1, 1), (0, 1)], vuelo, alto), slot, color, cerrado=cerrado)


BALAUSTRE = [(.55, 0), (.45, .12), (1, .34), (.4, .75), (.65, 1)]
MARCO_P = [(1, 0), (1, 1), (.55, 1), (.55, .55), (0, .55)]       # recercado sencillo


def balaustres(m, f, a0, a1, b, alto, c=0.0, paso=.33, radio=.095, color=ARE):
    """Balaustres torneados de piedra entre a0 y a1; alto = el del balaustre."""
    n = max(1, round((a1 - a0) / paso))
    for i in range(n):
        ce = f.p(a0 + (i + .5) * (a1 - a0) / n, b, c)
        with m.en(0):
            m.torno(ce, [(r * radio, y * alto) for r, y in BALAUSTRE], S, varia(color, .06, m.azar), 4, marco=f, suave=50)
        with m.en(1):
            x = a0 + (i + .5) * (a1 - a0) / n
            m.plano(f, x - radio * .75, x + radio * .75, b, b + alto, c, S, color)


def pedestal(m, f, a, b, alto, ancho, c=0.0, fondo=.34, color=ARE):
    """Machón de balaustrada: fuste con recuadro, basa y sombrerete."""
    m.caja(f, a - ancho / 2, a + ancho / 2, b, b + alto - .1, c - fondo / 2, c + fondo / 2, S, color, sin=("abajo",))
    with m.en(0, 1):
        m.caja(f, a - ancho / 2 - .05, a + ancho / 2 + .05, b + alto - .1, b + alto, c - fondo / 2 - .05, c + fondo / 2 + .05, S, color, sin=(), bisel=.015)
    with m.en(0):
        g = .06
        L = [(a - ancho / 2 + g, a + ancho / 2 - g, b + .22 + .0, b + .27), (a - ancho / 2 + g, a + ancho / 2 - g, b + alto - .25, b + alto - .2),
             (a - ancho / 2 + g, a - ancho / 2 + g + .045, b + .27, b + alto - .25), (a + ancho / 2 - g - .045, a + ancho / 2 - g, b + .27, b + alto - .25)]
        m.cajas(f, [(*q, c + fondo / 2, c + fondo / 2 + .02) for q in L], S, color)


def tramo_balaustrada(m, f, a0, a1, b, alto, c=0.0, macizos=(), ancho_macizo=.5, color=ARE4):
    """Zócalo, pasamanos, machones en `macizos` (posiciones a) y balaustres en el resto."""
    z0, z1 = alto * .22, alto * .17
    m.caja(f, a0, a1, b, b + z0, c - .18, c + .18, S, color, sin=("abajo",))
    m.caja(f, a0, a1, b + alto - z1, b + alto - .02, c - .19, c + .19, S, color, sin=(), bisel=.02)
    mz = sorted(macizos)
    for x in mz:
        pedestal(m, f, min(max(x, a0 + ancho_macizo / 2), a1 - ancho_macizo / 2), b, alto + .06, ancho_macizo, c, .4, color)
    cortes = [a0] + [v for x in mz for v in (x - ancho_macizo / 2, x + ancho_macizo / 2)] + [a1]
    for p, q in zip(cortes[::2], cortes[1::2]):
        if q - p > .3:
            balaustres(m, f, p, q, b + z0, alto - z0 - z1, c, color=color)
    with m.en(2):
        m.plano(f, a0, a1, b + z0, b + alto - z1, c, S, "#6a4d43")


def almohadillado(m, f, a0, a1, b0, b1, huecos=(), hilada=.52, largo=1.4, saliente=.016, color=ARE, c=0.0):
    """Sillería lisa con su junta."""
    if a1 - a0 < .2:
        return
    n = max(1, round((b1 - b0) / hilada))
    L, C = [], []
    for i in range(n):
        y0, y1 = b0 + (b1 - b0) * i / n, b0 + (b1 - b0) * (i + 1) / n
        tramos = [(a0, a1)]
        for h in huecos:
            if h.b < y1 - 1e-4 and h.b + h.h > y0 + 1e-4:
                corte = (h.a - h.w / 2, h.a + h.w / 2)
                tramos = [z for x0, x1 in tramos for z in ((x0, min(x1, corte[0])), (max(x0, corte[1]), x1)) if z[1] - z[0] > .06]
        for x0, x1 in tramos:
            k = max(1, round((x1 - x0) / largo))
            e = x0 + (x1 - x0) / k * np.arange(k + 1)
            if i % 2 and k > 1:
                e = np.concatenate([[x0], x0 + (x1 - x0) / k * (np.arange(k) + .5), [x1]])
            for p, q in zip(e[:-1], e[1:]):
                L.append((p + .007, q - .007, y0 + .007, y1 - .007, c, c + saliente))
                C.append(varia(color, .075, m.azar))
    with m.en(0):
        m.cajas(f, L, S, color, sin=("atras", "lados", "arriba"), colores=C)


def franja(a0, a1):
    """«Hueco» de arriba abajo para que la sillería no pise las esquinas."""
    return Hueco((a0 + a1) / 2, 0, a1 - a0, 200)


def esquina(m, f, a, b0, b1, largos=(.8, .52), lado=1, c=0.0, saliente=.045, alto=.44, color=ARE2):
    """Sillares de esquina alternos; en la hilada corta, un sillar liso rellena la mella."""
    n = max(1, round((b1 - b0) / alto))
    tope = max(largos)
    for i in range(n):
        y0, y1 = b0 + (b1 - b0) * i / n, b0 + (b1 - b0) * (i + 1) / n
        l = largos[i % 2]
        with m.en(0, 1):
            m.caja(f, *sorted((a, a + lado * l)), y0 + .006, y1 - .006, c, c + saliente, S, varia(color, .05, m.azar), bisel=.012)
        if l < tope:
            with m.en(0, 1):
                m.caja(f, *sorted((a + lado * (l + .008), a + lado * tope)), y0 + .007, y1 - .007, c, c + .018, S, varia(ARE, .06, m.azar))
