"""Los tranvías de cable: California (dos cabeceras, series 49 a 60) y Powell (una sola, con plataforma trasera). Z = 0 en la cabeza del raíl."""
import math

import numpy as np

from malla import Malla

PIN, MAD, HIE, LAT, LET, CRI = ("vehiculos_pintura", "vehiculos_madera", "vehiculos_hierro", "vehiculos_laton", "vehiculos_letras", "vehiculos_cristal")
GRANATE, CREMA, CANELA, NEGRO, TECHO, BARNIZ, ACERO = "#741d2c", "#c2ad77", "#a8884e", "#121010", "#6a2230", "#9a6433", "#8f9295"
BLANCO, ROJO, GRIS = "#e8e4d8", "#b8322a", "#b9b1a3"


def letrero(m, C, nombre, q):
    """q: esquinas abajo-izq, abajo-der, arriba-der, arriba-izq vistas desde fuera."""
    u0, v0, u1, v1 = C[nombre]
    m.quad(LET, q, "#ffffff", uv=[[u0, v1], [u1, v1], [u1, v0], [u0, v0]])


def lado_q(s, x0, x1, y, z0, z1):
    """Panel vertical en el costado s (+1 izquierda, -1 derecha), leído desde fuera."""
    a, b = (x0, x1) if s < 0 else (x1, x0)
    return [(a, s * y, z0), (b, s * y, z0), (b, s * y, z1), (a, s * y, z1)]


def planta(x0, x1, ancho, radio, n=6):
    """Rectángulo de extremos redondeados, antihorario."""
    p = []
    for cx, cy, a0 in ((x1 - radio, -ancho + radio, -90), (x1 - radio, ancho - radio, 0), (x0 + radio, ancho - radio, 90), (x0 + radio, -ancho + radio, 180)):
        for i in range(n + 1):
            a = math.radians(a0 + 90 * i / n)
            p.append((cx + radio * math.cos(a), cy + radio * math.sin(a)))
    return p


def anillo(p, z):
    return [(x, y, z) for x, y in p]


def techo(m, x0, x1, ancho, z0, z1, radio, col, debajo=BARNIZ):
    capas = [(0.0, z0), (-0.0, z0 + 0.05), (0.05, z0 + 0.10), (0.20, z0 + (z1 - z0) * 0.8), (0.48, z1)]
    anillos = [anillo(planta(x0 + e * 0.6, x1 - e * 0.6, ancho - e, max(radio - e * 0.4, 0.1)), z) for e, z in capas]
    m.loft(PIN, anillos, col)
    m.abanico(PIN, anillos[-1], col)
    m.abanico(MAD, anillos[0], debajo, arriba=False)


def rueda(m, x, y, s, r=0.29):
    m.cil(HIE, (x, y - s * 0.035, r), (x, y + s * 0.04, r), r, "#3c3330", 20)
    m.cil(HIE, (x, y - s * 0.06, r), (x, y - s * 0.035, r), r + 0.028, "#6b6a69", 20)
    m.cil(HIE, (x, y + s * 0.04, r), (x, y + s * 0.075, r), r * 0.62, "#171514", 14)
    m.cil(HIE, (x, y + s * 0.075, r), (x, y + s * 0.11, r), 0.06, "#4a4440", 8)


def bogie(m, x):
    for dx in (-0.62, 0.62):
        for s in (-1, 1):
            rueda(m, x + dx, s * 0.533, s)
        m.cil(HIE, (x + dx, -0.53, 0.29), (x + dx, 0.53, 0.29), 0.038, NEGRO, 8)
    for s in (-1, 1):
        m.caja(HIE, x - 0.95, x + 0.95, s * 0.62, s * 0.70, 0.34, 0.43, NEGRO, 0.012)
        m.caja(HIE, x - 0.30, x + 0.30, s * 0.63, s * 0.69, 0.17, 0.35, NEGRO, 0.02)
        for dx in (-0.62, 0.62):
            m.caja(HIE, x + dx - 0.09, x + dx + 0.09, s * 0.63, s * 0.72, 0.22, 0.38, "#1c1a18", 0.02)
            for k in range(4):
                m.cil(HIE, (x + dx * 0.55, s * 0.66, 0.21 + k * 0.035), (x + dx * 0.55, s * 0.66, 0.23 + k * 0.035), 0.055, "#2a2624", 8)
    m.caja(HIE, x - 0.12, x + 0.12, -0.7, 0.7, 0.36, 0.45, NEGRO, 0.01)


def mensula(m, x, y, z, s):
    """Cartela de hierro en voluta bajo el techo, a los dos lados de cada barra."""
    for d in (-1, 1):
        pts = [(x, y, z - 0.26)] + [(x + d * 0.22 * (1 - math.cos(a)), y, z - 0.26 + 0.26 * math.sin(a)) for a in np.linspace(0.3, 1.57, 5)]
        m.tubo(HIE, pts, 0.008, NEGRO, 4)
        m.tubo(HIE, [(x + d * (0.07 + 0.035 * math.cos(a)), y, z - 0.08 + 0.035 * math.sin(a)) for a in np.linspace(0, 5.2, 8)], 0.006, NEGRO, 4)


def barra(m, x, s, y=1.05, z0=0.70, z1=2.46, col=BLANCO):
    m.cil(PIN, (x, s * y, z0), (x, s * y, z1), 0.022, col, 8)
    m.cil(LAT, (x, s * y, z0 + 0.45), (x, s * y, z0 + 1.0), 0.0235, "#b08a45", 8, tapas=False)
    m.cil(HIE, (x, s * y, z0), (x, s * y, z0 + 0.06), 0.035, NEGRO, 8)
    mensula(m, x, s * y, z1, s)


def banco(m, x0, x1, s, y_res=0.04, y_fr=0.50, z=1.13):
    """Banco corrido de listones mirando hacia fuera (lado s)."""
    for k in range(5):
        a = y_res + 0.06 + k * 0.082
        m.caja(MAD, x0, x1, s * a, s * (a + 0.066), z - 0.025 + k * 0.004, z + k * 0.004, BARNIZ, 0.008)
    for k in range(4):
        h = z + 0.12 + k * 0.11
        m.caja(MAD, x0, x1, s * (y_res + 0.002 * k), s * (y_res + 0.028 + 0.002 * k), h, h + 0.082, BARNIZ, 0.008)
    for x in (x0 + 0.03, (x0 + x1) / 2, x1 - 0.03):
        m.caja(HIE, x - 0.018, x + 0.018, s * (y_res + 0.02), s * (y_fr - 0.04), 0.70, z - 0.02, NEGRO)
        m.caja(HIE, x - 0.018, x + 0.018, s * y_res, s * (y_res + 0.025), z, z + 0.56, NEGRO)
    for x in (x0, x1):
        m.tubo(LAT, [(x, s * 0.08, z + 0.2), (x, s * 0.3, z + 0.3), (x, s * y_fr, z + 0.22), (x, s * y_fr, z)], 0.014, "#b08a45")


def estribo(m, x0, x1, s, col=CANELA):
    m.caja(MAD, x0, x1, s * 1.02, s * 1.22, 0.325, 0.365, "#8a6a48", 0.008)
    m.caja(HIE, x0, x1, s * 1.205, s * 1.228, 0.30, 0.372, "#77787a", 0.006)
    n = max(2, int((x1 - x0) / 0.8) + 1)
    for x in np.linspace(x0 + 0.05, x1 - 0.05, n):
        m.tubo(HIE, [(x, s * 0.92, 0.62), (x, s * 1.0, 0.33), (x, s * 1.2, 0.315)], 0.016, NEGRO)


def ventana(m, x0, x1, s, y, z0, z1, marco=CREMA, hoja=CANELA, arco=0.07):
    """Ventana de costado con arco rebajado."""
    xc, a = (x0 + x1) / 2, (x1 - x0) / 2
    m.caja(PIN, x0 - 0.045, x0 + 0.008, s * (y - 0.05), s * (y + 0.012), z0, z1, marco, 0.008)
    m.caja(PIN, x1 - 0.008, x1 + 0.045, s * (y - 0.05), s * (y + 0.012), z0, z1, marco, 0.008)
    n = 8
    ar = [(xc + a * t, z1 - 0.05 - arco * t * t) for t in np.linspace(-1, 1, n + 1)]
    for (xa, za), (xb, zb) in zip(ar[:-1], ar[1:]):
        q = [(xa, s * y, za), (xb, s * y, zb), (xb, s * y, z1 + 0.01), (xa, s * y, z1 + 0.01)]
        m.quad(PIN, q if s < 0 else q[::-1], marco)
        m.cil(PIN, (xa, s * (y - 0.008), za), (xb, s * (y - 0.008), zb), 0.016, hoja, 4, tapas=False)
    m.caja(PIN, x0, x1, s * (y - 0.035), s * (y - 0.01), z0, z0 + 0.05, hoja, 0.006)
    for x in (x0 + 0.022, x1 - 0.022):
        m.caja(PIN, x - 0.018, x + 0.018, s * (y - 0.035), s * (y - 0.01), z0 + 0.04, z1 - 0.11, hoja, 0.005)
    q = [(x0, s * (y - 0.028), z0), (x1, s * (y - 0.028), z0), (x1, s * (y - 0.028), z1 - 0.06), (x0, s * (y - 0.028), z1 - 0.06)]
    m.quad(CRI, q if s < 0 else q[::-1], "#aab4b4")


def mampara(m, x, d, ancho, col_bajo, puerta=True):
    """Pared extrema de la cabina cerrada (plano x), mirando hacia d."""
    m.caja(PIN, x - 0.03, x + 0.03, -ancho, -0.36, 0.70, 1.44, col_bajo, 0.01)
    m.caja(PIN, x - 0.03, x + 0.03, 0.36, ancho, 0.70, 1.44, col_bajo, 0.01)
    m.caja(PIN, x - 0.035, x + 0.035, -ancho, ancho, 2.30, 2.50, col_bajo, 0.008)
    for y in (-ancho + 0.03, -0.66, -0.37, 0.37, 0.66, ancho - 0.03):
        m.caja(PIN, x - 0.038, x + 0.038, y - 0.028, y + 0.028, 1.42, 2.32, CREMA, 0.008)
    for s in (-1, 1):
        m.caja(PIN, x - 0.04, x + 0.04, s * 0.38, s * (ancho - 0.02), 1.42, 1.50, CREMA, 0.008)
        q = [(x, s * 0.39, 1.50), (x, s * (ancho - 0.05), 1.50), (x, s * (ancho - 0.05), 2.30), (x, s * 0.39, 2.30)]
        m.quad(CRI, q, "#aab4b4")
    if puerta:                                              # corredera, medio abierta
        m.caja(MAD, x - 0.02 + d * 0.01, x + 0.02 + d * 0.01, -0.05, 0.34, 0.70, 1.40, BARNIZ, 0.008)
        for y in (-0.02, 0.31):
            m.caja(MAD, x - 0.02, x + 0.02, y - 0.03, y + 0.03, 1.40, 2.28, BARNIZ, 0.006)
        m.caja(MAD, x - 0.02, x + 0.02, -0.05, 0.34, 2.22, 2.30, BARNIZ, 0.006)
        m.caja(LAT, x + d * 0.02, x + d * 0.045, 0.0, 0.025, 1.15, 1.35, "#b08a45", 0.006)


def farol(m, x, y, z, col="#8a1512"):
    m.cil(HIE, (x, y, z - 0.03), (x, y, z), 0.05, NEGRO, 10)
    m.cil(PIN, (x, y, z), (x, y, z + 0.07), 0.04, col, 10, r1=0.03)
    m.cil(HIE, (x, y, z + 0.07), (x, y, z + 0.09), 0.045, NEGRO, 10, r1=0.01)


def campana(m, x, y, z):
    pts = [(0.12, 0.0), (0.10, 0.02), (0.085, 0.06), (0.075, 0.10), (0.05, 0.13), (0.02, 0.145)]
    for (r0, z0), (r1, z1) in zip(pts[:-1], pts[1:]):
        m.cil(LAT, (x, y, z + z0), (x, y, z + z1), r0, "#9a7a3c", 14, r1=r1, tapas=False)
    m.cil(LAT, (x, y, z + 0.14), (x, y, z + 0.16), 0.022, "#9a7a3c", 8)


def palancas(m, x, d):
    """Mordaza y freno del maquinista, en el centro de la plataforma extrema."""
    for dx, y, alto, col in ((0.0, -0.10, 1.25, NEGRO), (0.0, 0.12, 1.08, NEGRO), (-0.28, 0.0, 1.0, "#6e1b16")):
        a = (x + dx * d, y, 0.70)
        b = (x + (dx - 0.16) * d, y, 0.70 + alto)
        m.cil(HIE, a, b, 0.022, col, 8)
        m.cil(LAT, b, (b[0] - 0.03 * d, y, b[2] + 0.16), 0.028, "#b08a45", 8)
        m.caja(HIE, x + dx * d - 0.09, x + dx * d + 0.09, y - 0.05, y + 0.05, 0.70, 0.74, "#2a2624", 0.01)
    m.cil(HIE, (x + 0.3 * d, 0.45, 0.70), (x + 0.3 * d, 0.45, 1.55), 0.018, NEGRO, 8)
    aro = [(x + 0.3 * d + 0.13 * math.cos(a), 0.45 + 0.13 * math.sin(a), 1.56) for a in np.linspace(0, 2 * math.pi, 15)]
    m.tubo(LAT, aro, 0.014, "#8a6c36")


def curva(y, xf, comba=0.12, ancho=1.06):
    return xf - comba * (y / ancho) ** 2


def testero(m, C, d, xf, decal, ancho=1.06, z0=0.55, z1=1.42, col=GRANATE):
    """Frontis curvo en el extremo d (+1 delante, -1 detrás)."""
    ys = np.linspace(-ancho, ancho, 13)
    u0, v0, u1, v1 = C[decal]
    for ya, yb in zip(ys[:-1], ys[1:]):
        xa, xb = d * curva(ya, xf), d * curva(yb, xf)
        ua, ub = (ya + ancho) / (2 * ancho), (yb + ancho) / (2 * ancho)
        if d < 0:
            ua, ub = 1 - ua, 1 - ub
        q = [(xa, ya, z0), (xb, yb, z0), (xb, yb, z1), (xa, ya, z1)]
        uv = [[u0 + (u1 - u0) * ua, v1], [u0 + (u1 - u0) * ub, v1], [u0 + (u1 - u0) * ub, v0], [u0 + (u1 - u0) * ua, v0]]
        if d < 0:
            q, uv = [q[1], q[0], q[3], q[2]], [uv[1], uv[0], uv[3], uv[2]]
        m.quad(LET, q, "#ffffff", uv=uv)
        dentro = [(xa - d * 0.05, ya, z0), (xa - d * 0.05, ya, z1), (xb - d * 0.05, yb, z1), (xb - d * 0.05, yb, z0)]
        m.quad(MAD, dentro if d > 0 else dentro[::-1], BARNIZ)
        for z, c, h in ((z1, CREMA, 0.055), (z0 - 0.05, NEGRO, 0.05)):
            m.cil(PIN, (xa - d * 0.025, ya, z + h / 2), (xb - d * 0.025, yb, z + h / 2), h / 2 + 0.012, c, 8, tapas=False)
    for s in (-1, 1):
        x = d * curva(s * ancho, xf)
        m.caja(PIN, x - 0.055, x + 0.015, s * ancho - 0.03, s * ancho + 0.03, z0 - 0.05, z1 + 0.05, col, 0.01)


def acristalado(m, d, xf, ancho=1.04, z0=1.47, z1=2.33, marco=CREMA, hoja=CANELA):
    """Las tres ventanas del extremo."""
    ys = [-ancho, -ancho / 3, ancho / 3, ancho]
    for y in ys:
        x = d * curva(y, xf - 0.04)
        m.caja(PIN, x - 0.035, x + 0.035, y - 0.032, y + 0.032, z0 - 0.02, 2.50, marco, 0.008)
    for ya, yb in zip(ys[:-1], ys[1:]):
        xa, xb = d * curva(ya, xf - 0.04), d * curva(yb, xf - 0.04)
        for z, c, r in ((z0 + 0.03, hoja, 0.028), (z1, hoja, 0.022), (2.41, marco, 0.075)):
            m.cil(PIN, (xa, ya, z), (xb, yb, z), r, c, 6, tapas=False)
        q = [(xa, ya, z0 + 0.04), (xb, yb, z0 + 0.04), (xb, yb, z1), (xa, ya, z1)]
        m.quad(CRI, q if d > 0 else [q[1], q[0], q[3], q[2]], "#aab4b4")


def faro_y_bajo(m, d, xf, faro=True):
    if faro:
        m.cil(HIE, (d * (xf - 0.02), 0, 0.80), (d * (xf + 0.05), 0, 0.80), 0.115, NEGRO, 20)
        m.cil(LAT, (d * (xf + 0.05), 0, 0.80), (d * (xf + 0.07), 0, 0.80), 0.085, "#c8c4b8", 18)
        m.cil(PIN, (d * (xf + 0.07), 0, 0.80), (d * (xf + 0.076), 0, 0.80), 0.075, "#e8e4cf", 18)
    m.caja(HIE, d * (xf - 0.28), d * (xf + 0.06), -0.95, 0.95, 0.40, 0.52, NEGRO, 0.02)
    # salvavidas: chapa gris bajo el parachoques
    perfil = [(-0.86, 0.34), (0.86, 0.34), (0.86, 0.20), (0.96, 0.14), (0.93, 0.06), (-0.93, 0.06), (-0.96, 0.14), (-0.86, 0.20)]
    caras = [[(d * (xf + 0.12 + dx + (0.34 - z) * 0.4), y, z) for y, z in perfil] for dx in (0.0, 0.035)]
    m.convexo(PIN, [caras[0], caras[1]] + [[caras[0][k], caras[0][(k + 1) % 8], caras[1][(k + 1) % 8], caras[1][k]] for k in range(8)], GRIS)
    for y in (-0.9, -0.3, 0.3, 0.9):
        m.tubo(HIE, [(d * (xf - 0.1), y, 0.45), (d * (xf + 0.17), y, 0.08)], 0.016, NEGRO)
    m.cil(HIE, (d * (xf + 0.05), 0, 0.47), (d * (xf + 0.26), 0, 0.47), 0.045, NEGRO, 8)


def linternon(m, x0, x1, col, techo_col=TECHO):
    p = planta(x0, x1, 0.70, 0.55, 8)
    m.loft(PIN, [anillo(p, 2.62), anillo(p, 2.66)], col)
    for s in (-1, 1):
        n = int((x1 - x0 - 1.2) / 0.46)
        xs = np.linspace(x0 + 0.6, x1 - 0.6, n + 1)
        for x in xs:
            m.caja(PIN, x - 0.035, x + 0.035, s * 0.66, s * 0.71, 2.64, 2.88, col, 0.008)
        for a, b in zip(xs[:-1], xs[1:]):
            q = [(a, s * 0.675, 2.67), (b, s * 0.675, 2.67), (b, s * 0.675, 2.85), (a, s * 0.675, 2.85)]
            m.quad(PIN, q if s < 0 else q[::-1], "#2a2622")
            m.caja(PIN, a + 0.05, b - 0.05, s * 0.68, s * 0.69, 2.70, 2.715, CANELA)
    for cx, a0, x_ in ((x1 - 0.55, -90, 1), (x0 + 0.55, 90, -1)):
        arco = [(cx + 0.55 * math.cos(math.radians(a0 + i * 22.5)), 0.70 * 0 + (-0.15 + 0.55 * math.sin(math.radians(a0 + i * 22.5))) if False else 0.55 * math.sin(math.radians(a0 + i * 22.5))) for i in range(9)]
        arco = [(x, y + (0.15 if y > 0 else -0.15 if y < 0 else 0)) for x, y in arco]
        for (xa, ya), (xb, yb) in zip(arco[:-1], arco[1:]):
            m.quad(PIN, [(xa, ya, 2.66), (xb, yb, 2.66), (xb, yb, 2.87), (xa, ya, 2.87)], col)
            m.cil(PIN, (xa, ya, 2.66), (xa, ya, 2.87), 0.02, CANELA, 5)
    techo(m, x0 - 0.16, x1 + 0.16, 0.86, 2.86, 3.04, 0.7, techo_col, debajo="#c9b896")
    m.loft(PIN, [anillo(planta(x0 - 0.02, x1 + 0.02, 0.73, 0.58, 8), z) for z in (2.84, 2.875)], CANELA)


def pasamanos(m, x0, x1):
    for y in (-0.55, 0.55):
        m.cil(LAT, (x0, y, 2.30), (x1, y, 2.30), 0.016, "#b08a45", 8)
        for x in np.arange(x0 + 0.2, x1, 0.7):
            m.cil(HIE, (x, y, 2.30), (x, y, 2.52), 0.008, NEGRO, 4)
    for x in np.arange(x0 + 0.5, x1, 1.3):                   # farolillos del techo
        m.cil(LAT, (x, 0, 2.52), (x, 0, 2.46), 0.09, "#b08a45", 12)
        m.cil(PIN, (x, 0, 2.46), (x, 0, 2.38), 0.07, "#efe6c4", 12, r1=0.04)


def california(C, numero=60, anuncio="dewars", techo_cartel=None):
    m = Malla()
    XC, XF = 1.66, 4.34                                     # fin de la cabina cerrada y del frontis
    # bastidor y suelo
    for x in np.arange(-4.2, 4.19, 0.14):
        m.caja(MAD, x, x + 0.132, -1.06, 1.06, 0.665, 0.70, "#6e5138", lado_uv=1.0)
    for s in (-1, 1):
        m.caja(PIN, -4.22, 4.22, s * 0.99, s * 1.075, 0.555, 0.67, GRANATE, 0.012)
        m.caja(PIN, -4.22, 4.22, s * 1.045, s * 1.09, 0.665, 0.70, CREMA, 0.008)
        m.caja(PIN, -XC - 0.05, XC + 0.05, s * 0.98, s * 1.082, 0.45, 0.72, CREMA, 0.015)
        letrero(m, C, "muni", lado_q(s, -1.55, 1.55, 1.0835, 0.512, 0.652))
        m.caja(HIE, -1.45, 1.45, s * 0.93, s * 0.96, 0.43, 0.46, NEGRO)
        for x in np.arange(-1.4, 1.41, 0.16):              # rejilla entre bogies
            m.tubo(HIE, [(x, s * 0.945, 0.45), (x + 0.16, s * 0.945, 0.2)], 0.006, NEGRO, 4)
            m.tubo(HIE, [(x, s * 0.945, 0.2), (x + 0.16, s * 0.945, 0.45)], 0.006, NEGRO, 4)
        m.caja(HIE, -1.45, 1.45, s * 0.93, s * 0.96, 0.18, 0.21, NEGRO)
    m.caja(HIE, -4.1, 4.1, -0.5, 0.5, 0.45, 0.66, "#141210", 0.02)
    m.caja(HIE, -0.5, 0.5, -0.07, 0.07, 0.02, 0.45, "#201d1b", 0.02)        # pata de la mordaza
    bogie(m, -2.55)
    bogie(m, 2.55)
    # cabina cerrada
    for s in (-1, 1):
        m.caja(PIN, -XC, XC, s * 0.99, s * 1.055, 0.70, 1.36, GRANATE, 0.012)
        m.caja(PIN, -XC, XC, s * 1.0, s * 1.085, 1.36, 1.45, CREMA, 0.018)
        for x0, x1 in ((-XC + 0.05, -1.40), (1.40, XC - 0.05)):
            for a, b, z in ((x0, x1, 0.78), (x0, x1, 1.28)):
                m.caja(PIN, a, b, s * 1.055, s * 1.062, z, z + 0.015, ORO_)
            for x in (x0, x1 - 0.015):
                m.caja(PIN, x, x + 0.015, s * 1.055, s * 1.062, 0.78, 1.295, ORO_)
        m.caja(PIN, -1.36, 1.36, s * 1.05, s * 1.07, 0.73, 1.34, CREMA, 0.006)
        if anuncio:
            letrero(m, C, anuncio, lado_q(s, -1.32, 1.32, 1.072, 0.76, 1.31))
        xs = np.linspace(-XC + 0.06, XC - 0.06, 5)
        for a, b in zip(xs[:-1], xs[1:]):
            ventana(m, a + 0.05, b - 0.05, s, 1.045, 1.45, 2.32)
        m.caja(PIN, -XC, XC, s * 0.99, s * 1.05, 2.30, 2.40, CREMA, 0.01)
        banco(m, -XC + 0.12, XC - 0.12, -s, y_res=-0.96, y_fr=-0.5)
    for x, d in ((-XC, -1), (XC, 1)):
        mampara(m, x, d, 1.03, GRANATE)
    pasamanos(m, -XC + 0.2, XC - 0.2)
    # plataformas abiertas, iguales en los dos extremos
    for d in (-1, 1):
        xa, xb = sorted((d * (XC + 0.12), d * 3.12))
        for s in (-1, 1):
            banco(m, xa, xb, s)
            for x in (XC + 0.08, 2.42, 3.20, 3.98):
                barra(m, d * x, s)
            estribo(m, min(d * (XC + 0.02), d * 4.12), max(d * (XC + 0.02), d * 4.12), s)
            m.cil(LAT, (d * 3.20, s * 1.05, 1.75), (d * 3.98, s * 1.05, 1.75), 0.014, "#b08a45", 8)
            m.cil(PIN, (d * 4.16, s * 1.03, 1.45), (d * 4.16, s * 1.03, 2.46), 0.028, CREMA, 8)
            m.cil(PIN, (d * 4.36, s * 1.09, 0.55), (d * 4.36, s * 1.09, 1.75), 0.022, BLANCO, 8)
            m.tubo(HIE, [(d * 4.36, s * 1.09, 1.72), (d * 4.22, s * 1.04, 1.72)], 0.012, NEGRO)
        testero(m, C, d, XF - 0.06, f"frontis_{numero}")
        acristalado(m, d, XF - 0.06)
        faro_y_bajo(m, d, XF - 0.06)
        palancas(m, d * 3.62, d)
        pasamanos(m, min(d * 1.9, d * 3.9), max(d * 1.9, d * 3.9))
        for s in (-1, 1):                                   # las dos bolas rojas de las esquinas de la marquesina
            m.cil(PIN, (d * 4.30, s * 0.98, 2.62), (d * 4.30, s * 0.98, 2.69), 0.035, ROJO, 10, r1=0.055)
            m.cil(PIN, (d * 4.30, s * 0.98, 2.69), (d * 4.30, s * 0.98, 2.74), 0.055, ROJO, 10, r1=0.015)
    # cubierta, letrero alto y linternón
    techo(m, -4.62, 4.62, 1.19, 2.50, 2.70, 0.95, TECHO)
    for s in (-1, 1):
        m.caja(PIN, -3.75, 3.75, s * 1.075, s * 1.185, 2.375, 2.51, GRANATE, 0.012)
        letrero(m, C, f"alto_{numero}", lado_q(s, -3.72, 3.72, 1.187, 2.385, 2.50))
    linternon(m, -3.7, 3.7, "#b09458", "#b39a63")
    campana(m, 3.2, 0, 3.03)
    m.cil(HIE, (-3.2, 0, 3.03), (-3.2, 0, 3.09), 0.09, "#444444", 12, r1=0.05)
    if techo_cartel:
        for x in (-1.2, 1.2):
            m.cil(HIE, (x, 0, 3.0), (x, 0, 3.14), 0.015, NEGRO, 6)
        m.caja(PIN, -1.45, 1.45, -0.02, 0.02, 3.1, 3.52, "#1f4a32", 0.008)
        for s in (-1, 1):
            letrero(m, C, techo_cartel, lado_q(s, -1.42, 1.42, 0.022, 3.11, 3.50))
    return m


ORO_ = "#a8853c"


def powell(C, numero=11, ruta="ruta_mason", tab="tab_mason", anuncio="dewars"):
    VERDE, OCRE, PARDO = "#2f5a33", "#c99a2e", "#4a3a2c"
    m = Malla()
    XF = 4.02
    for x in np.arange(-3.95, 3.94, 0.14):
        m.caja(MAD, x, x + 0.132, -1.06, 1.06, 0.665, 0.70, "#6e5138")
    for s in (-1, 1):
        m.caja(PIN, -3.98, 3.98, s * 0.99, s * 1.075, 0.555, 0.68, CREMA, 0.012)
        m.caja(PIN, -3.0, 0.25, s * 0.98, s * 1.082, 0.45, 0.72, VERDE, 0.015)
        m.caja(PIN, -3.0, 0.25, s * 0.99, s * 1.055, 0.70, 1.36, VERDE, 0.012)
        m.caja(PIN, -3.0, 0.25, s * 1.0, s * 1.085, 1.36, 1.45, OCRE, 0.018)
        m.caja(PIN, -2.9, 0.15, s * 1.05, s * 1.065, 0.74, 1.33, OCRE, 0.006)
        if anuncio:
            letrero(m, C, anuncio, lado_q(s, -2.62, -0.13, 1.067, 0.77, 1.30))
        else:
            letrero(m, C, ruta, lado_q(s, -2.62, -0.13, 1.067, 0.96, 1.11))
        xs = np.linspace(-2.96, 0.21, 6)
        for a, b in zip(xs[:-1], xs[1:]):
            ventana(m, a + 0.05, b - 0.05, s, 1.045, 1.45, 2.32, marco=OCRE, hoja=VERDE)
        banco(m, -2.85, 0.1, -s, y_res=-0.96, y_fr=-0.5)
        banco(m, 0.42, 2.45, s)
        for x in (0.33, 1.05, 1.77, 2.49, 3.2, -3.08, -3.55):
            barra(m, x, s, col="#d8d2c0")
        estribo(m, 0.28, 3.85, s)
        estribo(m, -3.9, -3.05, s)
        m.cil(PIN, (3.86, s * 1.02, 1.42), (3.86, s * 1.02, 2.46), 0.028, VERDE, 8)
        m.cil(PIN, (-3.9, s * 1.02, 0.70), (-3.9, s * 1.02, 2.46), 0.028, VERDE, 8)
        m.caja(PIN, -4.0, 4.0, s * 1.075, s * 1.17, 2.375, 2.51, VERDE, 0.012)
        letrero(m, C, ruta, lado_q(s, -2.1, 2.1, 1.172, 2.385, 2.50))
    mampara(m, -3.0, -1, 1.03, VERDE)
    mampara(m, 0.25, 1, 1.03, VERDE)
    pasamanos(m, -2.8, 0.05)
    pasamanos(m, 0.45, 3.8)
    bogie(m, -2.3)
    bogie(m, 2.3)
    m.caja(HIE, -3.9, 3.9, -0.5, 0.5, 0.45, 0.66, "#141210", 0.02)
    m.caja(HIE, -0.5, 0.5, -0.07, 0.07, 0.02, 0.45, "#201d1b", 0.02)
    # frente abierto con frontis y tres ventanas
    testero(m, C, 1, XF, f"dash_{numero}", col=VERDE)
    acristalado(m, 1, XF, marco=OCRE, hoja=VERDE)
    faro_y_bajo(m, 1, XF)
    palancas(m, 3.3, 1)
    # tablilla amarilla y blanca en el frontis
    u0, v0, u1, v1 = C[tab]
    y0, y1 = -0.98, -0.60
    x0, x1 = curva(y0, XF) + 0.03, curva(y1, XF) + 0.03
    m.quad(LET, [(x0, y0, 0.69), (x1, y1, 0.69), (x1, y1, 1.45), (x0, y0, 1.45)], "#ffffff", uv=[[u0, v1], [u1, v1], [u1, v0], [u0, v0]])
    # plataforma trasera
    for s in (-1, 1):
        m.tubo(LAT, [(-3.95, s * 0.35, 0.70), (-3.95, s * 0.35, 1.65), (-3.95, s * 0.95, 1.65)], 0.02, "#b08a45", 8)
    m.caja(PIN, -4.0, -3.94, -0.95, 0.95, 0.55, 1.20, VERDE, 0.012)
    faro_y_bajo(m, -1, 3.98, faro=False)
    farol(m, 4.12, -0.5, 2.62)
    techo(m, -4.22, 4.25, 1.18, 2.50, 2.70, 0.85, PARDO)
    linternon(m, -3.3, 3.3, "#8a5f38", PARDO)
    campana(m, 2.8, 0, 3.03)
    return m
