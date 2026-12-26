"""Carrocerías de 1965-1981 por secciones. Ejes: x adelante, y izquierda, z arriba; origen en el suelo, centro del coche.
Modelos genéricos con las proporciones de cada clase, sin marcas."""
import math

import numpy as np

PINTA, VIDRIO, LUNA, PLACAS = "vehiculos_pintura", "vehiculos_cristal", "vehiculos_luna", "vehiculos_placas"
CHAPA, RANURA_CHAPA = "#d4d4d4", "vehiculos_chapa"          # «color» CHAPA = chapa pintada; 0,66 lineal, como espera el sombreador

# largo, ancho, ejes (x trasero, x delantero), radio de rueda, bajos, cubierta delantera: [(x, z)], habitáculo: (base del parabrisas, techo delante, techo detrás, base de la luneta, z techo)
M = {
    "berlina90": dict(L=4.88, W=1.80, ejes=(-1.36, 1.38), r=.32, zb=.24, perfil=[(-2.44, .70), (-2.36, .94), (-1.55, 1.00), (.95, .93), (1.9, .80), (2.36, .68), (2.44, .55)], cab=(1.00, .22, -.80, -1.55, 1.40)),
    "sedan70": dict(L=5.50, W=2.00, ejes=(-1.50, 1.55), r=.34, zb=.28, perfil=[(-2.75, .62), (-2.72, .95), (-1.45, .97), (1.00, .95), (2.62, .86), (2.73, .78), (2.75, .55)], cab=(1.00, .35, -.70, -1.40, 1.40)),
    "ranchera": dict(L=5.45, W=1.98, ejes=(-1.55, 1.55), r=.34, zb=.28, perfil=[(-2.72, .70), (-2.70, 1.02), (1.00, .97), (2.62, .87), (2.72, .55)], cab=(1.02, .40, -2.45, -2.68, 1.48)),
    "escarabajo": dict(L=4.08, W=1.55, ejes=(-1.20, 1.20), r=.31, zb=.24, perfil=[(-2.04, .55), (-1.85, .80), (-1.20, .93), (.75, .93), (1.55, .83), (2.04, .50)], cab=(.80, .25, -.40, -1.35, 1.50)),
    "compacta": dict(L=4.66, W=1.71, ejes=(-1.30, 1.36), r=.31, zb=.23, perfil=[(-2.33, .72), (-2.26, .95), (-1.55, .98), (.98, .90), (1.85, .79), (2.27, .68), (2.33, .52)], cab=(1.02, .28, -.72, -1.50, 1.39)),
    "cuadrada": dict(L=5.38, W=1.92, ejes=(-1.45, 1.45), r=.34, zb=.28, perfil=[(-2.69, .60), (-2.66, .98), (-1.60, 1.00), (1.05, .99), (2.55, .92), (2.66, .86), (2.69, .55)], cab=(1.02, .50, -.78, -1.30, 1.44)),
    "utilitario": dict(L=4.18, W=1.68, ejes=(-1.22, 1.28), r=.30, zb=.23, perfil=[(-2.09, .65), (-2.03, .98), (-1.3, .98), (.92, .89), (1.7, .77), (2.05, .65), (2.09, .50)], cab=(.95, .25, -1.25, -1.98, 1.38)),
    "monovolumen": dict(L=4.60, W=1.83, ejes=(-1.42, 1.44), r=.33, zb=.28, perfil=[(-2.30, .75), (-2.26, 1.05), (1.40, 1.02), (2.05, .86), (2.28, .70), (2.30, .50)], cab=(1.45, .72, -2.05, -2.27, 1.74)),
    "todoterreno": dict(L=4.55, W=1.79, ejes=(-1.27, 1.35), r=.37, zb=.38, perfil=[(-2.27, .80), (-2.24, 1.15), (.85, 1.12), (2.12, 1.03), (2.24, .90), (2.27, .58)], cab=(.90, .50, -2.05, -2.22, 1.76)),
    "camioneta": dict(L=5.35, W=2.00, ejes=(-1.60, 1.72), r=.38, zb=.42, perfil=[(-2.68, .72), (-2.66, .88), (-.45, .88), (-.44, 1.19), (1.20, 1.17), (2.52, 1.08), (2.66, .95), (2.68, .62)], cab=(1.22, .80, -.30, -.42, 1.86)),
}


def z_en(perfil, x):
    a = np.array(perfil)
    return float(np.interp(x, a[:, 0], a[:, 1]))


def estaciones(d, nivel):
    xs = [p[0] for p in d["perfil"]]
    for xw in d["ejes"]:
        R = d["r"] + .065
        ang = np.linspace(0, math.pi, (9, 5, 3)[nivel])
        xs += list(xw + R * np.cos(ang)) + [xw + R + .01, xw - R - .01]
    xs = sorted(xs)
    out = [xs[0]]
    for x in xs[1:]:
        if x - out[-1] > .006:
            out.append(x)
    return out


def anillo(d, x, nivel):
    w = d["W"] / 2
    L = d["L"] / 2
    w *= 1 - .10 * max(0, (abs(x) - (L - .55)) / .55) ** 2          # morro y cola se estrechan
    zb = d["zb"]
    for xw in d["ejes"]:
        R = d["r"] + .065
        if abs(x - xw) < R:
            zb = max(zb, d["r"] + math.sqrt(R * R - (x - xw) ** 2))
    zt = z_en(d["perfil"], x)
    zm = max(zb + .05, min(zt - .16, .66 if d["zb"] < .35 else .80))
    zs = max(zm + .02, zt - .07)
    return [(x, -w * .93, zb), (x, -w, zm), (x, -w * .985, zs), (x, -w * .90, zt), (x, 0, zt + .025), (x, w * .90, zt), (x, w * .985, zs), (x, w, zm), (x, w * .93, zb)]


def rueda(m, x, y, z, r, nivel, lado):
    n = (16, 9, 5)[nivel]
    t = np.linspace(0, 2 * math.pi, n, endpoint=False) + math.pi / n
    def aro(rr, yy):
        return np.c_[x + rr * np.cos(t), np.full(n, yy), z + rr * np.sin(t)]
    a, b, c = aro(r, y - lado * .11), aro(r, y + lado * .08), aro(r * .80, y + lado * .115)
    def banda(p, q, col):
        for i in range(n):
            j = (i + 1) % n
            Q = [p[i], p[j], q[j], q[i]] if lado < 0 else [p[j], p[i], q[i], q[j]]
            m.cuad([Q], PINTA, col)
    def disco(p, col, centro):
        for i in range(n):
            j = (i + 1) % n
            T = [centro, p[i], p[j]] if lado < 0 else [centro, p[j], p[i]]
            m.tri([T], PINTA, col)
    banda(a, b, "#161616")
    if nivel == 0:
        banda(b, c, "#1b1b1b")
        h = aro(r * .58, y + lado * .10)
        banda(c, h, "#202020")
        disco(h, "#9da2a6", (x, y + lado * .125, z))
    else:
        disco(b, "#4a4c4e", (x, y + lado * .09, z))


def hacia_fuera(m, Q, slot, color, centro):
    """Un cuadrilátero orientado para que mire fuera de `centro`."""
    Q = np.asarray(Q, float)
    n = np.cross(Q[1] - Q[0], Q[2] - Q[0]) + np.cross(Q[2] - Q[0], Q[3] - Q[0])
    if np.dot(n, Q.mean(0) - centro) < 0:
        Q = Q[::-1]
    m.cuad([Q], RANURA_CHAPA if color == CHAPA else slot, color)


def caja(m, x0, x1, y0, y1, z0, z1, color, slot=PINTA):
    c = np.array([(x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2])
    v = lambda i, j, k: (x1 if i else x0, y1 if j else y0, z1 if k else z0)
    for Q in ([v(0, 0, 0), v(0, 1, 0), v(0, 1, 1), v(0, 0, 1)], [v(1, 0, 0), v(1, 1, 0), v(1, 1, 1), v(1, 0, 1)], [v(0, 0, 0), v(1, 0, 0), v(1, 0, 1), v(0, 0, 1)],
              [v(0, 1, 0), v(1, 1, 0), v(1, 1, 1), v(0, 1, 1)], [v(0, 0, 1), v(1, 0, 1), v(1, 1, 1), v(0, 1, 1)], [v(0, 0, 0), v(1, 0, 0), v(1, 1, 0), v(0, 1, 0)]):
        hacia_fuera(m, Q, slot, color, c)


def coche(m, modelo, color, taxi=False, placa=0):
    d = M[modelo]
    for nivel in (0, 1, 2):
        with m.en(nivel):
            _nivel(m, d, modelo, color, nivel, taxi, placa)


def _nivel(m, d, modelo, color, nivel, taxi, placa):
    L, W, r = d["L"] / 2, d["W"] / 2, d["r"]
    xs = estaciones(d, nivel) if nivel < 2 else sorted({p[0] for p in d["perfil"]} | {x + s for x in d["ejes"] for s in (-r - .08, 0, r + .08)})
    A = [np.array(anillo(d, x, nivel)) for x in xs]
    if nivel == 2:
        A = [a[[0, 1, 3, 5, 7, 8]] for a in A]
    for a, b in zip(A[:-1], A[1:]):
        c = np.array([(a[0, 0] + b[0, 0]) / 2, 0, (a[:, 2].mean() + b[:, 2].mean()) / 2])
        for i in range(len(a)):
            j = (i + 1) % len(a)
            bajo = j == 0
            hacia_fuera(m, [a[i], a[j], b[j], b[i]], PINTA, "#141414" if bajo else color, c)
    for a, s in ((A[0], -1), (A[-1], 1)):
        c = a.mean(0)
        for i in range(len(a)):
            T = [c, a[i], a[(i + 1) % len(a)]]
            if np.cross(T[1] - T[0], T[2] - T[0])[0] * s < 0:
                T = [T[0], T[2], T[1]]
            m.tri([T], RANURA_CHAPA if color == CHAPA else PINTA, color)

    # habitáculo
    xa, xb, xc, xd, zr = d["cab"]
    za, zd = z_en(d["perfil"], xa), z_en(d["perfil"], xd)
    wb, wt = W * .90, W * .76
    B = {(s, k): np.array(v) for s in (-1, 1) for k, v in (("a", (xa, s * wb, za)), ("b", (xb, s * wt, zr)), ("c", (xc, s * wt, zr)), ("d", (xd, s * wb, zd)))}
    centro = np.array([(xb + xc) / 2, 0, (za + zr) / 2])
    V = VIDRIO if nivel == 0 else LUNA
    hacia_fuera(m, [B[-1, "a"], B[1, "a"], B[1, "b"], B[-1, "b"]], V, None, centro)
    hacia_fuera(m, [B[-1, "c"], B[1, "c"], B[1, "d"], B[-1, "d"]], V, None, centro)
    hacia_fuera(m, [B[-1, "b"], B[1, "b"], B[1, "c"], B[-1, "c"]], PINTA, "#e8e8e4" if taxi else color, centro)
    for s in (-1, 1):
        hacia_fuera(m, [B[s, "a"], B[s, "b"], B[s, "c"], B[s, "d"]], V, None, centro)
    if nivel < 2:
        g = .035
        for s in (-1, 1):
            fuera = np.array([0, s * .006, 0])
            for p, q in (("a", "b"), ("c", "d"), ("b", "c")):
                P, Q = B[s, p] + fuera, B[s, q] + fuera
                e = (Q - P) / np.linalg.norm(Q - P)
                n = np.cross(e, [0, s, 0])
                n /= np.linalg.norm(n)
                grueso = g if p != "c" or modelo in ("utilitario", "camioneta") else .11
                if np.dot(n, (P + Q) / 2 - centro) > 0:
                    n = -n
                hacia_fuera(m, [P, Q, Q + n * grueso, P + n * grueso], PINTA, color, centro)
            postes = [(xb + xc) / 2 + .05] if modelo != "camioneta" else []
            if modelo in ("monovolumen", "todoterreno", "ranchera"):
                postes = [xb - .65, xb - 1.6]
            for x in postes:
                z0 = z_en(d["perfil"], x)
                hacia_fuera(m, [(x - .05, s * (wb + .007), z0), (x + .05, s * (wb + .007), z0), (x + .04, s * (wt + .009), zr - .02), (x - .04, s * (wt + .009), zr - .02)], PINTA, "#181818", centro)
    if modelo == "camioneta":          # caja de carga abierta
        for s in (-1, 1):
            caja(m, -2.66, -.46, s * (W - .02), s * (W - .13), .86, 1.17, color)
        caja(m, -2.68, -2.60, -W + .13, W - .13, .86, 1.15, color)

    for x in d["ejes"]:
        for s in (-1, 1):
            rueda(m, x, s * (W - .125), r, r, nivel, s)
    if nivel == 2:
        return
    # parachoques, faros y pilotos
    parach = "#b9bcbe" if modelo in ("cuadrada", "camioneta", "sedan70", "ranchera", "escarabajo") else "#222426" if modelo in ("utilitario", "todoterreno") else color
    zp = d["zb"] + .12
    for x, s in ((L, 1), (-L, -1)):
        caja(m, x - s * .12, x + s * .06, -W * .90, W * .90, zp, zp + .20, parach)
    zf = z_en(d["perfil"], L - .07) - .17
    zt = z_en(d["perfil"], -L + .07) - .24
    for s in (-1, 1):
        caja(m, L - .03, L + .012, s * W * .48, s * W * .78, zf, zf + .11, "#d9dcd4")
        caja(m, -L - .012, -L + .03, s * W * .52, s * W * .86, zt, zt + .17, "#7a0d0d")
        xm = xa - .12
        caja(m, xm - .09, xm + .03, s * (W * .92), s * (W + .13), za + .02, za + .15, "#1c1c1e" if modelo in ("cuadrada", "camioneta") else color)
    caja(m, L - .03, L + .008, -W * .44, W * .44, zf - .005, zf + .10, "#1a1a1c")
    for s, x in ((1, L + .066), (-1, -L - .066)):
        u0, v0, u1, v1 = 0, .5 if placa % 2 == 0 else 0, .5, 1.0 if placa % 2 == 0 else .5
        q = [(x, -.152 * s, zp + .025), (x, .152 * s, zp + .025), (x, .152 * s, zp + .175), (x, -.152 * s, zp + .175)]
        m.cuad([q], PLACAS, None, UV=[[[u0, 1 - v0], [u1, 1 - v0], [u1, 1 - v1], [u0, 1 - v1]]])
    if nivel == 0:
        for s in (-1, 1):
            y = s * (W + .004)
            for x in (xa - .10, (xb + xc) / 2 + .05, xd + .42):
                if modelo == "camioneta" and x < -.4:
                    continue
                z1 = z_en(d["perfil"], x) - .06
                hacia_fuera(m, [(x, y, d["zb"] + .12), (x + .012, y, d["zb"] + .12), (x + .012, y * .99, z1), (x, y * .99, z1)], PINTA, "#161616", np.array([x, 0, .7]))
            for x in ((xa + xb) / 2 - .55, xd + .62):
                if modelo == "camioneta" and x < -.4:
                    continue
                caja(m, x, x + .14, s * W * .985, s * (W + .02), .80 if d["zb"] < .35 else .95, .84 if d["zb"] < .35 else .99, "#2a2a2c")
            caja(m, d["ejes"][0] + r + .09, d["ejes"][1] - r - .09, s * (W - .02), s * (W + .014), .52 if d["zb"] < .35 else .66, .58 if d["zb"] < .35 else .72, "#242426")
    if taxi:
        caja(m, -.30, -.08, -.38, .38, zr, zr + .17, "#f0c020")
        for s, x in ((1, -.075), (-1, -.305)):
            q = [(x, -.36 * s, zr + .02), (x, .36 * s, zr + .02), (x, .36 * s, zr + .16), (x, -.36 * s, zr + .16)]
            m.cuad([q], PLACAS, None, UV=[[[.5, .25], [1, .25], [1, 0], [.5, 0]]])
        for s in (-1, 1):
            y = s * (W + .012)
            q = [(.5 * s, y, .66), (-.5 * s, y, .66), (-.5 * s, y, .84), (.5 * s, y, .84)]
            m.cuad([q], PLACAS, None, UV=[[[.5, .25], [1, .25], [1, 0], [.5, 0]]])
