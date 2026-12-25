"""Puente colgante del Verrazano: torres, cables, celosía de rigidez, tableros y anclajes, medidos en las fotos HAER de 1991 y en foto1996.
Lo llama gen.py (construir). Ejes: u a lo largo (hacia Brooklyn, 0 en la torre), t de través (norte), z sobre el agua."""
import math

import numpy as np

from eje import N, UM, D, P, suelo, zl, zu

# ---------------------------------------------------------------- hoja de recortes «celosia» (tools/puente_foto.py): filas en píxeles de 2048
PASO_X = 3.79                                         # metros por vuelta a lo largo de la barra
FILAS = {"alma": (6, 642), "perfo": (654, 1074), "larguero": (1086, 1722), "chapa": (1734, 2042)}
Z = np.array([0.0, 0.0, 1.0])
DU, DT = np.array([D[0], D[1], 0.0]), np.array([N[0], N[1], 0.0])
CABLES = (14.33, 17.07)                               # planos de los cables, a cada lado
R_CABLE = 0.456
T_CEL = 15.7                                          # plano de la celosía
U_CEL = 353.8                                         # fin de la celosía, contra el anclaje
U_TOR = 6.4                                           # y su comienzo, contra la pilastra de la torre
COL3 = (0.0, 0.5)                                     # columna de tres carriles en la textura del firme


def v_de(fila):
    a, b = FILAS[fila]
    return 1 - b / 2048, 1 - a / 2048


def hacia(O, G, mat, pts, uvs, n, **k):
    """Cara vuelta hacia n."""
    pts = [np.asarray(p, float) for p in pts]
    m = np.cross(pts[1] - pts[0], pts[2] - pts[0])
    if m @ n < 0:
        pts, uvs = pts[::-1], uvs[::-1]
    O.cara(G, mat, pts, uvs=uvs, **k)


def barra(O, G, p, q, lat, ancho, alto, filas, s0=0.0, mat="celosia", **k):
    """Barra de sección rectangular de p a q; lat: través. filas = recorte de las caras (+lat, -lat, arriba, abajo); None = no se ve."""
    p, q = np.asarray(p, float), np.asarray(q, float)
    d = q - p
    L = float(np.linalg.norm(d))
    if L < 1e-3:
        return
    d = d / L
    lat = np.asarray(lat, float) - d * (np.asarray(lat, float) @ d)
    lat = lat / np.linalg.norm(lat)
    arr = np.cross(d, lat)
    if arr[2] < 0 or (abs(arr[2]) < 1e-6 and arr @ DU < 0):
        arr = -arr
    x0, x1 = s0 / PASO_X, (s0 + L) / PASO_X
    a, h = lat * ancho / 2, arr * alto / 2
    for fila, n, e in ((filas[0], a, h), (filas[1], -a, h), (filas[2], h, a), (filas[3], -h, a)):
        if fila is None:
            continue
        v0, v1 = v_de(fila)
        hacia(O, G, mat, [p + n - e, q + n - e, q + n + e, p + n + e], [(x0, v0), (x1, v0), (x1, v1), (x0, v1)], n, **k)


def paneles():
    """Tramos de celosía [(u0, u1, corto)] de los tres vanos; en cada extremo de tramo hay un montante."""
    lat = [U_TOR] + [15.6 + 15.05 * i for i in range(23)] + [U_CEL]
    cen = [-U_TOR] + list(np.linspace(-15.4, 2 * UM + 15.4, 85)) + [2 * UM + U_TOR]
    out = []
    for us in (lat, cen, [2 * UM - u for u in lat]):
        for i, (a, b) in enumerate(zip(us[:-1], us[1:])):
            out.append((min(a, b), max(a, b), i in (0, len(us) - 2)))
    return sorted(out)


PANELES = paneles()
NUDOS = sorted({round(u, 3) for a, b, _ in PANELES for u in (a, b)})
COLGADOS = [u for u in NUDOS if min(abs(u), abs(u - 2 * UM)) > 7 and 2 * UM - U_CEL + 1 < u < U_CEL - 1]


# ---------------------------------------------------------------- cables
def z_cable(u):
    """Eje del cable: parábola de 117,35 m de flecha en el vano central y, en los laterales, recta con 9,5 m de vientre hasta el anclaje."""
    u = np.asarray(u, float)
    u = np.where(u < UM, 2 * UM - u, u)
    f = np.clip(u / 356.6, 0, 1)
    lateral = 204.3 + (51.8 - 204.3) * f - 4 * 9.5 * f * (1 - f)
    return np.where(u > 0, lateral, 86.95 + 117.35 * ((u - UM) / -UM) ** 2)


def cables(O, lod):
    G = "cab"
    lados = {0: 12, 1: 6, 2: 4}[lod]
    paso = {0: 1, 1: 2, 2: 5}[lod]
    fines = [2 * UM - 356.6, 2 * UM, 0.0, 356.6]
    for a, b in zip(fines[:-1], fines[1:]):
        us = [a] + [u for u in COLGADOS if a + 3 < u < b - 3] + [b]
        us = us[:1] + us[1:-1][::paso] + us[-1:]
        for lado in (-1, 1):
            for t in CABLES:
                pts = [P(u, lado * t, float(z_cable(u))) for u in us]
                for p, q in zip(pts[:-1], pts[1:]):                       # tramo a tramo: cada uno a su celda
                    O.tubo(G, "cable", [p, q], R_CABLE if lod < 2 else 0.6, lados)
                    if lod == 0:                                           # cables de mano para los que lo inspeccionan
                        for e in (-0.43, 0.43):
                            O.tubo(G, "pendola", [p + DT * e + Z * 1.55, q + DT * e + Z * 1.55], 0.028, 3)
            if lod < 2:                                                    # collar de luces del cable de fuera
                for u in np.arange(a + 6, b - 3, 18.0 if lod == 0 else 36.0):
                    c, r = P(u, lado * CABLES[1], float(z_cable(u)) + 0.74), 0.2 if lod == 0 else 0.34
                    v = [c + np.array(d, float) * r for d in ((1, 0, 0), (0, 1, 0), (-1, 0, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))]
                    for j in range(4):
                        O.cara(G, "luz", [v[j], v[(j + 1) % 4], v[4]])
                        O.cara(G, "luz", [v[(j + 1) % 4], v[j], v[5]])
    # abrazaderas con sus canales y cuatro péndolas por cable, que entran en la cabeza del montante
    for u in COLGADOS:
        zc, zd = float(z_cable(u)), float(zu(u)) + 0.05
        for lado in (-1, 1):
            for t in CABLES:
                if lod == 0:
                    p, q = (P(u + e, lado * t, float(z_cable(u + e))) for e in (-0.62, 0.62))
                    O.tubo(G, "cable", [p, q], 0.545, 10)
                    for e in (-0.62, 0.62):
                        c = P(u + e, lado * t, float(z_cable(u + e)))
                        for j in range(10):
                            w0, w1 = 2 * math.pi * j / 10, 2 * math.pi * (j + 1) / 10
                            r = [c + 0.545 * (math.cos(w) * DT + math.sin(w) * Z) for w in (w0, w1)]
                            hacia(O, G, "cable", [c, r[0], r[1]], [(0, 0), (0.1, 0), (0.1, 0.1)], DU * e)
                    if zc - zd > 1.2:
                        zv = zc - 1.9
                        for e in (-0.14, 0.14):
                            for s in (-1, 1):
                                if zv - zd > 0.8:
                                    O.tubo(G, "pendola", [P(u + e, lado * t + s * 0.135, zd), P(u + e, lado * t + s * 0.135, zv), P(u + e, lado * t + s * 0.50, zc)], 0.028, 3)
                                else:
                                    O.tubo(G, "pendola", [P(u + e, lado * t + s * 0.40, zd), P(u + e, lado * t + s * 0.50, zc)], 0.028, 3)
                        if zv - zd > 0.8:
                            O.caja(G, "acero", P(u, lado * t, zv), DU * 0.21, DT * 0.20, (0, 0, 0.06))
                        O.tubo(G, "pendola", [P(u, lado * t, zc + 0.5), P(u, lado * t, zc + 1.55)], 0.03, 3)      # pie del cable de mano
                elif zc - zd > 1.2:
                    for e in (-0.14, 0.14):
                        O.tubo(G, "pendola", [P(u, lado * t + e, zd), P(u, lado * t + e, zc)], 0.04, 3)


# ---------------------------------------------------------------- celosía y tableros
def cartela(O, G, u, z0, z1, s, ancho0, ancho1):
    """Chapa de nudo remachada en las dos caras de la celosía: trapecio de ancho0 (abajo) a ancho1 (arriba)."""
    for e in (-1, 1):
        t = s * T_CEL + e * 0.415
        q = [P(u - ancho0 / 2, t, z0), P(u + ancho0 / 2, t, z0), P(u + ancho1 / 2, t, z1), P(u - ancho1 / 2, t, z1)]
        uv = [((x - 0.5) * w / 2.6 + 0.5, y) for x, w, y in ((0, ancho0, 0), (1, ancho0, 0), (1, ancho1, (z1 - z0) / 2.0), (0, ancho1, (z1 - z0) / 2.0))]
        hacia(O, G, "cartela", q, uv, DT * e)


def montante(O, G, u, s, lod):
    """Montante de cajón calado y, encima del cordón, la cuña que recoge las péndolas de los dos cables."""
    t, a, b = s * T_CEL, float(zl(u)) - 0.6, float(zu(u)) - 1.6
    barra(O, G, P(u, t, a), P(u, t, b), DT, 0.52, 0.62, ("perfo", "perfo", "chapa", "chapa"))
    zb, zt = float(zu(u)) - 1.75, float(zu(u)) + 0.1                       # no asoma sobre el pretil: en 1964 no se ve desde la calzada
    f = 0.33
    perfil = [(s * 15.30, zb), (s * 16.10, zb), (s * 17.55, zt - 0.45), (s * 17.55, zt), (s * 13.90, zt), (s * 13.90, zt - 0.45)]
    v0, v1 = v_de("perfo")
    for e in (-1, 1):
        uv = [((z - zb) / PASO_X, v0 + (v1 - v0) * (abs(y) - 13.9) / 3.65) for y, z in perfil]
        q = [P(u + e * f, y, z) for y, z in perfil]
        for tri in ((0, 1, 2), (0, 2, 5), (5, 2, 3), (5, 3, 4)):
            hacia(O, G, "celosia", [q[i] for i in tri], [uv[i] for i in tri], DU * e)
    c0, c1 = v_de("chapa")
    cen = P(u, s * 15.7, (zb + zt) / 2)
    for i in range(6) if lod == 0 else (1, 5):
        (y0, z0), (y1, z1) = perfil[i], perfil[(i + 1) % 6]
        q = [P(u - f, y0, z0), P(u + f, y0, z0), P(u + f, y1, z1), P(u - f, y1, z1)]
        L = math.hypot(y1 - y0, z1 - z0) / PASO_X
        hacia(O, G, "celosia", q, [(0, c0), (0, c1), (L, c1), (L, c0)], sum(q) / 4 - cen)


def barandilla(O, G, u0, u1, t, z_de, alturas, pies, sep, mat="baranda", r=0.03, lados=3):
    """Tubos paralelos con pies: pasamanos del pretil y barandas de los cordones."""
    for h in alturas:
        O.tubo(G, mat, [P(u0, t, float(z_de(u0)) + h), P(u1, t, float(z_de(u1)) + h)], r, lados)
    n = max(1, int(round((u1 - u0) / sep)))
    for i in range(n):
        u = u0 + (u1 - u0) * (i + 0.5) / n
        O.tubo(G, "baranda", [P(u, t, float(z_de(u)) + pies), P(u, t, float(z_de(u)) + alturas[-1])], 0.03, 3)


def viga_piso(O, G, u, z_de, lod):
    """Viga transversal de alma llena con el ala inferior calada, de cordón a cordón."""
    z = float(z_de(u))
    for e in (-1, 1):
        v0, v1 = v_de("larguero")
        q = [P(u + e * 0.03, -15.3, z - 1.95), P(u + e * 0.03, 15.3, z - 1.95), P(u + e * 0.03, 15.3, z - 0.35), P(u + e * 0.03, -15.3, z - 0.35)]
        hacia(O, G, "celosia", q, [(0, v0), (30.6 / PASO_X, v0), (30.6 / PASO_X, v1), (0, v1)], DU * e)
    v0, v1 = v_de("perfo")
    for dz, n in ((0.0, -Z), (0.05, Z)):
        q = [P(u - 0.38, -15.3, z - 1.97 + dz), P(u - 0.38, 15.3, z - 1.97 + dz), P(u + 0.38, 15.3, z - 1.97 + dz), P(u + 0.38, -15.3, z - 1.97 + dz)]
        hacia(O, G, "celosia", q, [(0, v0), (30.6 / PASO_X, v0), (30.6 / PASO_X, v1), (0, v1)], n)
        if lod:
            break


def pasarela(O, G, u0, u1, t):
    """Pasarela de inspección colgada bajo el vano de Brooklyn, con el carril del carro (HAER NY-303-17)."""
    z = lambda u: float(zl(u)) - 2.75
    p, q = P(u0, t, z(u0)), P(u1, t, z(u1))
    barra(O, G, p, q, DT, 0.72, 0.09, ("chapa", "chapa", "chapa", "chapa"))
    barra(O, G, p + DT * 0.62 + Z * 0.05, q + DT * 0.62 + Z * 0.05, DT, 0.14, 0.26, ("chapa", "chapa", None, "chapa"))
    for e in (-0.36, 0.36):
        for h in (0.55, 1.05):
            O.tubo(G, "baranda", [p + DT * e + Z * h, q + DT * e + Z * h], 0.025, 3)
    n = max(1, int(round((u1 - u0) / 1.26)))
    for i in range(n):
        u = u0 + (u1 - u0) * (i + 0.5) / n
        c = P(u, t, z(u) - 0.09)
        barra(O, G, c - DT * 0.62, c + DT * 0.72, DU, 0.09, 0.09, ("chapa", "chapa", None, "chapa"))
        for e in (-0.36, 0.36):
            if i % 2 == 0:
                O.tubo(G, "baranda", [P(u, t + e, z(u)), P(u, t + e, z(u) + 1.05)], 0.025, 3)
        if i % 3 == 1:                                                      # tirantes en uve hasta los largueros
            for e in (-1, 1):
                O.tubo(G, "baranda", [P(u, t + e * 0.36, z(u)), P(u, t + e * 0.75, float(zl(u)) - 1.4)], 0.035, 3)


def farola64(O, G, u, s, lod):
    """Farola del tablero (foto del 21-nov-1964): fuste a 13,2 m del eje y 9,15 m sobre la calzada, brazo doble de 2,3 m y luminaria con globo prismático."""
    z = float(zu(u))
    baculo(O, G, P(u, s * 13.2, z - 0.4), P(u, s * 13.2, z + 9.15), -DT * s, DU, lod)


def baculo(O, G, pie, codo, h, l, lod):
    """Fuste de pie a codo, brazo de 2,3 m hacia h y luminaria; l es la horizontal perpendicular a h."""
    if lod == 2:
        O.cinta(G, "acero", pie, codo, 0.2)
        return
    lados = 7 if lod == 0 else 4
    O.tubo(G, "acero", [pie, pie + Z * 4.8], 0.100, lados)
    O.tubo(G, "acero", [pie + Z * 4.8, codo + Z * 0.14], 0.078, lados)
    alto = [codo + h * a + Z * b for a, b in ((0, 0), (0.45, 0.23), (1.05, 0.54), (1.50, 0.76), (1.98, 0.85))]
    O.tubo(G, "acero", alto if lod == 0 else [alto[0], alto[3], alto[4]], 0.036, 5 if lod == 0 else 3)
    if lod == 0:
        O.tubo(G, "acero", [codo + h * a + Z * b for a, b in ((0, -0.68), (0.27, -0.42), (0.68, -0.05), (1.05, 0.40), (1.50, 0.74))], 0.026, 5)
    c = codo + h * 2.32 + Z * 0.86
    perfil = [(-0.36, 0.055, 0.045), (-0.20, 0.105, 0.075), (0.05, 0.155, 0.095), (0.24, 0.135, 0.080), (0.36, 0.050, 0.030)]      # avance, semiancho y altura
    if lod:
        O.caja(G, "acero", c, h * 0.34, l * 0.13, Z * 0.08)
        return
    for (a0, w0, h0), (a1, w1, h1) in zip(perfil[:-1], perfil[1:]):
        for lado in (-1, 1):
            q = [c + h * a0 + l * lado * w0, c + h * a1 + l * lado * w1, c + h * a1 + Z * h1, c + h * a0 + Z * h0]
            hacia(O, G, "acero", q, [(0, 0), (.1, 0), (.1, .05), (0, .05)], l * lado + Z, suave=True)
        q = [c + h * a0 - l * w0, c + h * a1 - l * w1, c + h * a1 + l * w1, c + h * a0 + l * w0]
        hacia(O, G, "acero", q, [(0, 0), (.1, 0), (.1, .05), (0, .05)], -Z)
    g = c + h * 0.06 - Z * 0.01                                              # globo de vidrio prismático
    aro = [[g + (h * math.cos(w) * 0.19 + l * math.sin(w) * 0.135) * e - Z * p for w in np.arange(8) * math.pi / 4] for e, p in ((1.0, 0.0), (0.86, 0.10), (0.45, 0.165))]
    for r0, r1 in zip(aro[:-1], aro[1:]):
        for j in range(8):
            q = [r0[j], r0[(j + 1) % 8], r1[(j + 1) % 8], r1[j]]
            hacia(O, G, "luz_farola", q, [(0, 0), (1, 0), (1, 1), (0, 1)], sum(q) / 4 - g + Z * 0.05, suave=True)
    hacia(O, G, "luz_farola", aro[-1], [(0, 0)] * 8, -Z)


def tablero(O, lod, farola):
    G = "tab"
    largueros = (1.3, 5.1, 9.1, 12.4)
    for u in NUDOS:                                                          # en cada nudo: montantes con sus cartelas y las dos vigas de piso
        for s in (-1, 1):
            if lod < 2:
                montante(O, G, u, s, lod)
                cartela(O, G, u, float(zu(u)) - 2.45, float(zu(u)) - 0.48, s, 1.9, 2.7)
                if lod == 0:
                    cartela(O, G, u, float(zl(u)) - 1.72, float(zl(u)) - 0.1, s, 1.5, 1.0)
                continue
            v0, v1 = v_de("perfo")
            q = [P(u - 0.3, s * T_CEL, float(zl(u)) - 0.6), P(u + 0.3, s * T_CEL, float(zl(u)) - 0.6), P(u + 0.3, s * T_CEL, float(zu(u)) + 0.9), P(u - 0.3, s * T_CEL, float(zu(u)) + 0.9)]
            for n in (DT, -DT):
                hacia(O, G, "celosia", q, [(0, v0), (0, v1), (2, v1), (2, v0)], n)
        if lod < 2:
            viga_piso(O, G, u, zu, lod)
            viga_piso(O, G, u, zl, lod)
    for i, (u0, u1, corto) in enumerate(PANELES):
        um, brooklyn = (u0 + u1) / 2, u0 > 0
        for s in (-1, 1):
            t = s * T_CEL
            for nivel, z_de in enumerate((zu, zl)):
                za, zb = float(z_de(u0)) - 1.1, float(z_de(u1)) - 1.1
                if lod < 2:
                    barra(O, G, P(u0, t, za), P(u1, t, zb), DT, 0.76, 1.2, ("alma", "alma", "chapa", "perfo"), s0=u0)
                else:
                    v0, v1 = v_de("alma")
                    q = [P(u0, t, za - 0.6), P(u1, t, zb - 0.6), P(u1, t, zb + 0.6), P(u0, t, za + 0.6)]
                    for n in (DT, -DT):
                        hacia(O, G, "celosia", q, [(0, v0), (4, v0), (4, v1), (0, v1)], n)
            # diagonales: del nudo alto de cada montante a la chapa de media bahía del cordón bajo
            bajo = float(zl(um)) - 0.95
            pares = [(u0, um), (u1, um)] if not corto else [(u0, u1)]
            for a, b in pares:
                p, q = P(a, t, float(zu(a)) - 1.1), P(b, t, bajo if not corto else float(zl(b)) - 1.1)
                if lod < 2:
                    d = (q - p) / np.linalg.norm(q - p)
                    p, q = p + d * 0.9, q - d * (0.8 if not corto else 0.3)
                    barra(O, G, p, q, DT, 0.46, 0.50, ("perfo", "perfo", "chapa", "chapa"))
                else:
                    v0, v1 = v_de("chapa")
                    for n in (DT, -DT):
                        hacia(O, G, "celosia", [p - Z * 0.36, q - Z * 0.36, q + Z * 0.36, p + Z * 0.36], [(0, v0), (2, v0), (2, v1), (0, v1)], n)
            if lod < 2 and not corto:
                cartela(O, G, um, float(zl(um)) - 1.72, float(zl(um)) + 0.35, s, 2.9, 1.7)
            if lod == 0:
                barandilla(O, G, u0, u1, s * (T_CEL + 0.3), lambda u: zl(u) - 0.5, (0.5, 1.0), 0.0, 3.0)
                barandilla(O, G, u0, u1, s * (T_CEL - 0.3), lambda u: zu(u) - 0.5, (0.5, 1.0), 0.0, 3.8)
        for z_de in (zu, zl):
            z0, z1 = float(z_de(u0)), float(z_de(u1))
            for l in (-1, 1):                                                # calzadas: el borde amarillo, junto a la mediana
                q = [P(u0, l * 0.3, z0), P(u0, l * 11.6, z0), P(u1, l * 11.6, z1), P(u1, l * 0.3, z1)]
                hacia(O, G, "firme", q, [(COL3[0], u0 / 15), (COL3[1], u0 / 15), (COL3[1], u1 / 15), (COL3[0], u1 / 15)], Z)
            # pretil con el pasamanos de tubo y mediana
            for s in (-1, 1):
                a, b = P(u0, s * 11.85, z0), P(u1, s * 11.85, z1)
                if lod < 2:
                    O.viga(G, "hormigon", a + Z * 0.27, b + Z * 0.27, 0.42, 1.16)
                    O.viga(G, "hormigon", a - DT * s * 0.44 + Z * 0.05, b - DT * s * 0.44 + Z * 0.05, 0.46, 0.34)
                    if lod == 0:
                        for w in (0.25, 0.75) if not corto else ():         # imbornales
                            c = P(u0 + (u1 - u0) * w, s * 11.177, z0 + (z1 - z0) * w + 0.11)
                            hacia(O, G, "hueco", [c - DU * 0.32 - Z * 0.06, c + DU * 0.32 - Z * 0.06, c + DU * 0.32 + Z * 0.06, c - DU * 0.32 + Z * 0.06], [(0, 0), (.1, 0), (.1, .1), (0, .1)], -DT * s)
                        barandilla(O, G, u0, u1, s * 11.85, z_de, (1.24,), 0.85, 2.5 if z_de is zu else 5.0, "acero", 0.06, 6)
                else:
                    q = [a - Z * 0.35, b - Z * 0.35, b + Z * 0.95, a + Z * 0.95]
                    for n in (DT, -DT):
                        hacia(O, G, "hormigon", q, [(0, 0), (3, 0), (3, 0.3), (0, 0.3)], n)
            if lod < 2:
                O.viga(G, "hormigon", P(u0, 0, z0 + 0.4), P(u1, 0, z1 + 0.4), 0.6, 0.82)
            else:
                hacia(O, G, "hormigon", [P(u0, -0.3, z0 + .02), P(u1, -0.3, z1 + .02), P(u1, 0.3, z1 + .02), P(u0, 0.3, z0 + .02)], [(0, 0), (3, 0), (3, .1), (0, .1)], Z)
            # vientre: chapa oxidada, hueco central, largueros con rigidizadores, costillas y viga de piso
            for a, b, mat in ((-12.1, -1.3, "fondo"), (-1.3, 1.3, "hueco"), (1.3, 12.1, "fondo")):
                q = [P(u0, a, z0 - 0.33), P(u1, a, z1 - 0.33), P(u1, b, z1 - 0.33), P(u0, b, z0 - 0.33)]
                hacia(O, G, mat, q, [(u0 / 4, a / 4), (u1 / 4, a / 4), (u1 / 4, b / 4), (u0 / 4, b / 4)], -Z)
            for s in (-1, 1):
                for t in largueros if (lod == 0 or z_de is zl) and lod < 2 else (12.4,):
                    barra(O, G, P(u0, s * t, z0 - 0.93), P(u1, s * t, z1 - 0.93), DT, 0.05 if lod == 0 else 0.3, 1.16, ("larguero", "larguero", None, None), s0=u0)
                    if lod == 0:                                             # ala inferior
                        barra(O, G, P(u0, s * t, z0 - 1.50), P(u1, s * t, z1 - 1.50), DT, 0.34, 0.04, (None, None, "chapa", "chapa"), s0=u0)
            if lod == 0:
                n = 12 if not corto else 6
                for j in range(1, n):
                    u = u0 + (u1 - u0) * j / n
                    z = float(z_de(u)) - 0.44
                    barra(O, G, P(u, -12.1, z), P(u, 12.1, z), DU, 0.16, 0.24, ("chapa", "chapa", None, "chapa"))
        # arriostramiento del plano inferior: del centro de cada viga a los cordones de la siguiente, con medias diagonales y codales
        if lod < 2 and not corto:
            za, zb = float(zl(u0)) - 1.82, float(zl(u1)) - 1.82
            zm = (za + zb) / 2
            for s in (-1, 1):
                fil = ("chapa", "chapa", None, "chapa")
                barra(O, G, P(u0, s * 0.4, za), P(u1, s * 15.3, zb), DU, 0.30, 0.26, fil)
                if lod == 0:
                    barra(O, G, P(u0, s * 8.4, za), P(um, s * 7.85, zm), DT, 0.22, 0.2, fil)
                    barra(O, G, P(um, s * 15.3, zm + 0.25), P(um, s * 12.4, zm + 0.35), DU, 0.24, 0.3, fil)
                    barra(O, G, P(um, s * 7.85, zm), P(u0, s * 15.3, za), DU, 0.22, 0.2, fil)
        if lod == 0 and brooklyn:
            for t in (-9.0, 9.0):
                pasarela(O, G, u0, u1, t)
    # el tablero pasa entre las patas de la torre y entra en el anclaje
    for a, b in ((-U_TOR, U_TOR), (2 * UM - U_TOR, 2 * UM + U_TOR), (U_CEL, 372.0), (2 * UM - 372.0, 2 * UM - U_CEL)):
        for z_de in (zu, zl):
            z0, z1 = float(z_de(a)), float(z_de(b))
            for l in (-1, 1):
                q = [P(a, l * 0.3, z0), P(a, l * 11.6, z0), P(b, l * 11.6, z1), P(b, l * 0.3, z1)]
                hacia(O, G, "firme", q, [(COL3[0], a / 15), (COL3[1], a / 15), (COL3[1], b / 15), (COL3[0], b / 15)], Z)
                if lod < 2:
                    O.viga(G, "hormigon", P(a, l * 11.85, z0 + 0.27), P(b, l * 11.85, z1 + 0.27), 0.42, 1.16)
                    barra(O, G, P(a, l * 8.0, z0 - 1.0), P(b, l * 8.0, z1 - 1.0), DT, 0.4, 1.3, ("larguero", "larguero", None, "chapa"))
            O.viga(G, "hormigon", P(a, 0, z0 + 0.4), P(b, 0, z1 + 0.4), 0.6, 0.82)
            hacia(O, G, "fondo", [P(a, -12.1, z0 - 0.33), P(b, -12.1, z1 - 0.33), P(b, 12.1, z1 - 0.33), P(a, 12.1, z0 - 0.33)],
                  [(a / 4, -3), (b / 4, -3), (b / 4, 3), (a / 4, 3)], -Z)
    pie = [u for u in COLGADOS if abs(u - UM) < 640]                         # vano central: nudos pares desde la torre, como en 1964
    for vano in (pie, [u for u in COLGADOS if u > 0], [u for u in COLGADOS if u < 2 * UM][::-1]):
        for u in vano[::-1][::2 if lod < 2 else 4]:
            for s in (-1, 1):
                farola64(O, G, u, s, lod)


# ---------------------------------------------------------------- torres (en coordenadas propias: x = u, y = t)
Z_TOP = 211.2


def pata(z):
    """Semifondo, cara interior y cara exterior de la pata a la cota z (despejadas de la foto del 21-nov-1964; bajo el tablero, de la de Hayes)."""
    return 4.8, float(np.interp(z, [10, 65, Z_TOP], [12.9, 13.55, 13.75])), float(np.interp(z, [10, 65, Z_TOP], [24.6, 23.55, 22.6]))


VUELO = 1.35                                          # lo que sobresale la pilastra


def pilastra(z):
    return float(np.interp(z, [10, 65, Z_TOP], [17.9, 18.05, 18.3]))


def seccion(z, lado):
    """Planta de la pata: la mitad de dentro adelantada en pilastra, por donde pasan los cables, y el testero con su acanaladura (se ve en la foto de 1969)."""
    (h, a, b), p = pata(z), pilastra(z)
    q = [(-h - VUELO, a), (h + VUELO, a), (h + VUELO, p), (h, p), (h, b), (2.1, b), (2.1, b - 1.0), (-2.1, b - 1.0), (-2.1, b), (-h, b), (-h, p), (-h - VUELO, p)]
    return q if lado > 0 else [(x, -y) for x, y in q][::-1]


def torre(O, lod):
    G, k = "torre", {"local": True}
    AX, AZ = 8.56, 12.45                                                    # metros por vuelta de la chapa (ocho celdas; una junta de montaje, medida en 1964)
    Z_JUNTA = 3.65                                                          # las juntas caen a 3,65 + 12,45 n

    def cinta(q0, z0, q1, z1, mat):
        n = len(q0)
        for i in range(n):
            j = (i + 1) % n
            a0, b0, a1, b1 = (np.array([*p, z]) for p, z in ((q0[i], z0), (q0[j], z0), (q1[i], z1), (q1[j], z1)))
            e = 1 if abs(q0[j][1] - q0[i][1]) > abs(q0[j][0] - q0[i][0]) else 0      # la coordenada que corre a lo ancho de la cara
            uv = [(p[e] / AX, (p[2] - Z_JUNTA) / AZ) for p in (a0, b0, b1, a1)]
            O.cara(G, mat, [a0, b0, b1, a1], uvs=uv, **k)

    def tapa(q, z, mat, arriba=True):
        c = np.array([sum(p[0] for p in q) / len(q), sum(p[1] for p in q) / len(q), z])
        for i in range(len(q)):
            a, b = np.array([*q[i], z]), np.array([*q[(i + 1) % len(q)], z])
            hacia(O, G, mat, [c, a, b], [(p[0] / AX, p[1] / AZ) for p in (c, a, b)], Z if arriba else -Z, **k)

    for lado in (-1, 1):
        for z0, z1, mat in ((10.6, 38.0, "torre_b"), (38.0, 65.0, "torre_b"), (65.0, 138.0, "torre"), (138.0, Z_TOP, "torre")):
            cinta(seccion(z0, lado), z0, seccion(z1, lado), z1, mat)
        h, a, b = pata(Z_TOP)
        p = pilastra(Z_TOP)
        for x0, x1, y1 in ((-h, h, b), (h, h + VUELO, p), (-h - VUELO, -h, p)):
            tapa([(x0, lado * a), (x1, lado * a), (x1, lado * y1), (x0, lado * y1)], Z_TOP, "torre")
        # casetas grises por donde los dos cables entran en la torre
        for s in (-1, 1):
            h = pata(200)[0]
            O.caja(G, "acero", (s * (h + 1.15), lado * 15.9, 202.2), (1.15, 0, 0), (0, 3.6, 0), (0, 0, 3.8), **k)
            if lod == 0:
                for t in CABLES:
                    O.tubo(G, "acero", [(s * (h + 1.8), lado * t, 203.6), (s * (h + 3.6), lado * t, 202.4)], 0.78, 10, **k)
        # zócalo, pedestal achaflanado y puerta
        O.caja(G, "hormigon_t", (0, lado * 18.7, 10.3), (5.1, 0, 0), (0, 7.1, 0), (0, 0, 0.35), sin=(5,), **k)
        cha = [(-9.0, 7.5), (9.0, 7.5), (11.5, 10.0), (11.5, 26.6), (9.0, 29.1), (-9.0, 29.1), (-11.5, 26.6), (-11.5, 10.0)]
        cha = cha if lado > 0 else [(x, -y) for x, y in cha][::-1]
        cen = np.array([0.0, lado * 18.3])
        for (z0, f0), (z1, f1) in (((2.6, 1.0), (9.3, 0.985)), ((9.3, 0.985), (9.9, 0.94))):
            for i in range(8):
                p, q = np.array(cha[i]) - cen, np.array(cha[(i + 1) % 8]) - cen
                L = float(np.linalg.norm(q - p)) / 4.8
                O.cara(G, "hormigon_t", [(*(cen + p * f0), z0), (*(cen + q * f0), z0), (*(cen + q * f1), z1), (*(cen + p * f1), z1)],
                       uvs=[(0, z0 / 4.8), (L, z0 / 4.8), (L, z1 / 4.8), (0, z1 / 4.8)], **k)
        q = [cen + (np.array(p) - cen) * 0.94 for p in cha]
        for i in range(8):
            a, b = np.array([*q[i], 9.9]), np.array([*q[(i + 1) % 8], 9.9])
            c = np.array([*cen, 9.9])
            hacia(O, G, "hormigon_t", [c, a, b], [(p[0] / 4.8, p[1] / 4.8) for p in (c, a, b)], Z, **k)
        if lod < 2:
            for s in (-1, 1):
                O.caja(G, "torre_b", (s * (pata(12)[0] + VUELO + 0.02), lado * 15.5, 11.75), (0.07, 0, 0), (0, 0.6, 0), (0, 0, 1.15), **k)
        O.caja(G, "baliza", (0, lado * 19.6, Z_TOP + 1.9), (0.35, 0, 0), (0, 0.35, 0), (0, 0, 0.55), **k)
        if lod < 2:
            O.viga(G, "acero", (0, lado * 19.6, Z_TOP), (0, lado * 19.6, Z_TOP + 1.4), 0.18, 0.18, **k)
            for z in (90.0, 150.0):
                O.caja(G, "baliza", (0, lado * (pata(z)[2] - 0.8), z), (0.14, 0, 0), (0, 0.14, 0), (0, 0, 0.22), **k)
    # dintel con arco de medio punto rebajado y nervios
    n = {0: 28, 1: 14, 2: 8}[lod]
    R, IMP, ALTO, H = 13.76, 162.8, 12.0, 4.72
    ang = [math.pi * i / n for i in range(n + 1)]
    arco = [(-R * math.cos(w), IMP + ALTO * math.sin(w)) for w in ang]
    for (y0, a0), (y1, a1) in zip(arco[:-1], arco[1:]):
        for s in (-1, 1):
            q = [np.array([s * H, y, z]) for y, z in ((y0, a0), (y1, a1), (y1, Z_TOP), (y0, Z_TOP))]
            hacia(O, G, "torre", q, [(p[1] / AX, (p[2] - Z_JUNTA) / AZ) for p in q], np.array([s, 0, 0.0]), **k)
            if lod < 2:                                                      # ribete oscuro del arco, en relieve
                e0, e1 = (np.array([y / R, (z - IMP) / ALTO]) for y, z in ((y0, a0), (y1, a1)))
                f = [np.array([s * (H + 0.16), y0, a0]), np.array([s * (H + 0.16), y1, a1]),
                     np.array([s * (H + 0.16), y1 + e1[0] * 0.55, a1 + e1[1] * 0.55]), np.array([s * (H + 0.16), y0 + e0[0] * 0.55, a0 + e0[1] * 0.55])]
                hacia(O, G, "torre_b", f, [(p[1] / AX, p[2] / AZ) for p in f], np.array([s, 0, 0.0]), **k)
                g = [f[3], f[2], f[2] - [s * 0.16, 0, 0], f[3] - [s * 0.16, 0, 0]]
                hacia(O, G, "torre_b", g, [(0, 0), (0.1, 0), (0.1, 0.02), (0, 0.02)], np.array([0, e0[0], e0[1] + 0.01]), **k)
        q = [np.array(p) for p in ((-H - .16, y0, a0), (-H - .16, y1, a1), (H + .16, y1, a1), (H + .16, y0, a0))]
        hacia(O, G, "torre_b", q, [(p[0] / AX, p[1] / AZ) for p in q], np.array([0, -(y0 + y1) / 2 / R, -1.0 + abs((y0 + y1) / 2 / R)]), **k)
    q = [np.array(p) for p in ((-H, -R, Z_TOP), (H, -R, Z_TOP), (H, R, Z_TOP), (-H, R, Z_TOP))]
    hacia(O, G, "torre", q, [(p[0] / AX, p[1] / AZ) for p in q], Z, **k)
    if lod < 2:
        for y in (-8.5, -2.82, 2.82, 8.5):                                   # cuatro nervios
            z0 = IMP + ALTO * math.sqrt(max(0, 1 - (y / R) ** 2)) + 0.5
            for s in (-1, 1):
                # alma y ala, como en la foto de 1964: medio metro de vuelo, que es lo que les da su sombra
                O.caja(G, "torre", (s * (H + 0.25), y, (z0 + Z_TOP) / 2), (0.25, 0, 0), (0, 0.05, 0), (0, 0, (Z_TOP - z0) / 2), **k)
                O.caja(G, "torre", (s * (H + 0.53), y, (z0 + Z_TOP) / 2), (0.03, 0, 0), (0, 0.24, 0), (0, 0, (Z_TOP - z0) / 2), **k)
        O.caja(G, "torre", (0, 0, Z_TOP + 0.6), (2.9, 0, 0), (0, 10.0, 0), (0, 0, 0.6), sin=(5,), **k)
        for h in (0.55, 1.1) if lod == 0 else (1.1,):                        # barandilla de la azotea
            q = [(-4.6, -22.4), (4.6, -22.4), (4.6, 22.4), (-4.6, 22.4)]
            for i in range(4):
                O.tubo(G, "baranda", [(*q[i], Z_TOP + h), (*q[(i + 1) % 4], Z_TOP + h)], 0.03, 3, **k)
        if lod == 0:
            for y in np.arange(-22.4, 22.5, 3.2):
                for s in (-1, 1):
                    O.tubo(G, "baranda", [(s * 4.6, y, Z_TOP), (s * 4.6, y, Z_TOP + 1.1)], 0.03, 3, **k)
    # travesaño bajo el tablero, con sus alas y la cara chorreada de óxido
    ti = pata(48)[1] + 0.15
    for s in (-1, 1):
        q = [np.array(p) for p in ((s * 3.5, -ti, 43.4), (s * 3.5, ti, 43.4), (s * 3.5, ti, 54.0), (s * 3.5, -ti, 54.0))]
        hacia(O, G, "torre_b", q, [(p[1] / AX, p[2] / AZ + 0.02) for p in q], np.array([s, 0, 0.0]), **k)
    for z0, z1, w in ((43.0, 43.45, 3.95), (53.9, 54.3, 3.95)):
        O.caja(G, "torre_b", (0, 0, (z0 + z1) / 2), (w, 0, 0), (0, ti, 0), (0, 0, (z1 - z0) / 2), **k)
    if lod < 2:
        for y in np.arange(-10.7, 10.8, 4.28):
            for s in (-1, 1):
                O.caja(G, "torre_b", (s * 3.6, y, 48.7), (0.10, 0, 0), (0, 0.12, 0), (0, 0, 5.2), **k)
    # losa común de los dos pedestales
    los = [(-10.0, -30.5), (10.0, -30.5), (12.8, -27.5), (12.8, 27.5), (10.0, 30.5), (-10.0, 30.5), (-12.8, 27.5), (-12.8, -27.5)]
    for i in range(8):
        p, q = los[i], los[(i + 1) % 8]
        L = math.dist(p, q) / 4.8
        O.cara(G, "hormigon_t", [(*p, -4.0), (*q, -4.0), (*q, 2.7), (*p, 2.7)], uvs=[(0, -0.83), (L, -0.83), (L, 0.56), (0, 0.56)], **k)
    tapa(los, 2.7, "hormigon_t")
    # talud del anillo de escollera: va debajo de las piedras de blender/rocas.py, que solas dejaban ver el agua entre ellas
    n = {0: 96, 1: 48, 2: 24}[lod]
    perfil = [(1.30, -2.6), (1.22, -0.75), (1.05, 1.30), (0.95, 1.62), (0.86, 1.15), (0.78, -1.2)]

    def talud(f, z, j):
        w = 2 * math.pi * (j % n) / n
        c, s = math.cos(w), math.sin(w)
        b = f * (1 + 0.018 * math.sin(5 * w + f * 9) + 0.012 * math.sin(11 * w + f * 23))
        return np.array([24.0 * math.copysign(abs(c) ** 0.45, c) * b, 39.0 * math.copysign(abs(s) ** 0.45, s) * b,
                         z + 0.16 * math.sin(7 * w + f * 31) + 0.10 * math.sin(17 * w + f * 13)])

    largo = 0.0
    for (f0, z0), (f1, z1) in zip(perfil[:-1], perfil[1:]):
        ancho, giro = math.hypot((f1 - f0) * 31, z1 - z0) / 7, 0.0
        for j in range(n):
            q = [talud(f0, z0, j), talud(f0, z0, j + 1), talud(f1, z1, j + 1), talud(f1, z1, j)]
            m = sum(q) / 4
            r, paso = np.array([m[0], m[1], 0.0]) / math.hypot(m[0], m[1]), math.dist(q[0], q[1]) / 7
            hacia(O, G, "escollera", q, [(giro, largo), (giro + paso, largo), (giro + paso, largo + ancho), (giro, largo + ancho)],
                  r * (z1 - z0) + Z * (f0 - f1) * 31, suave=True, **k)
            giro += paso
        largo += ancho
    if lod < 2:                                                              # pasarela de servicio entre la losa y el anillo de escollera
        O.viga(G, "acero", (-1.7, -30.3, 2.95), (-1.7, -41.0, 2.95), 1.2, 0.16, **k)
        for e in (-0.58, 0.58):
            for h in (0.55, 1.05):
                O.tubo(G, "baranda", [(-1.7 + e, -30.3, 3.0 + h), (-1.7 + e, -41.0, 3.0 + h)], 0.03, 3, **k)


# ---------------------------------------------------------------- anclajes
def anclaje(O, espejo, lod):
    """Dos aletas triangulares macizas de 12 m de grueso y, entre ellas y rehundido, el cuerpo de las cámaras bajo el tablero inferior."""
    G = "ancl_si" if espejo else "ancl_bk"
    M = (lambda u: 2 * UM - u) if espejo else (lambda u: u)
    V = lambda u, t, z: P(M(u), t, z)
    frente = DU * (-1 if not espejo else 1)
    k = {"local": True}
    base = min(suelo(*V(u, t, 0)[:2]) for u in (345, 390, 440) for t in (-22, 0, 22)) - 1.5
    A, B, C = (340.0, 3.0), (358.0, 55.5), (445.0, 14.0)                     # pie, cima y arranque trasero de la aleta
    pend = (B[0] - A[0]) / (B[1] - A[1])
    fr = lambda z: A[0] + (z - A[1]) * pend
    canto = math.hypot(1, pend)                                              # metros de talud por metro de altura

    def pared(pts, n, uv):
        hacia(O, G, "anclaje", pts, uv, n, **k)

    for s in (-1, 1):
        t0, t1 = 12.8, 25.0
        perfil = [(fr(base), base), B, C, (C[0], base)]
        for t, n in ((s * t0, -DT * s), (s * t1, DT * s)):                   # caras laterales: las tongadas van a escuadra con el talud
            q = [V(u, t, z) for u, z in perfil]
            uv = [((u - 340) / 10, (z + 0.34 * (u - 340)) / 10) for u, z in perfil]
            for tri in ((0, 1, 2), (0, 2, 3)):
                pared([q[i] for i in tri], n, [uv[i] for i in tri])
        pared([V(fr(base), s * t0, base), V(fr(base), s * t1, base), V(*B[:1], s * t1, B[1]), V(*B[:1], s * t0, B[1])], frente,
              [(0, base * canto / 10), (1.22, base * canto / 10), (1.22, B[1] * canto / 10), (0, B[1] * canto / 10)])
        L = math.hypot(C[0] - B[0], C[1] - B[1]) / 10
        pared([V(B[0], s * t0, B[1]), V(B[0], s * t1, B[1]), V(C[0], s * t1, C[1]), V(C[0], s * t0, C[1])], Z, [(0, L), (1.22, L), (1.22, 0), (0, 0)])
        pared([V(C[0], s * t0, base), V(C[0], s * t1, base), V(C[0], s * t1, C[1]), V(C[0], s * t0, C[1])], -frente, [(0, 0), (1.22, 0), (1.22, 1.4), (0, 1.4)])
        if lod == 0:                                                         # boquilla de cada cable en la cima del talud
            for t in CABLES:
                p, q = V(355.2, s * t, 52.6), V(358.4, s * t, 50.7)
                O.tubo(G, "acero", [p, q], 0.85, 12, **k)
    # cuerpo rehundido 3,8 m; su techo sigue al tablero inferior
    techo = lambda u: float(zl(M(u))) - 2.9
    fb = lambda z: fr(z) + 3.8
    zt0 = techo(fb(38.0))
    us = [fb(zt0), 380.0, 410.0, 445.0]
    n = 6
    for i in range(n):                                                       # paños separados por juntas verticales
        a, b = -12.8 + 25.6 * i / n, -12.8 + 25.6 * (i + 1) / n
        pared([V(fb(base), a, base), V(fb(base), b, base), V(fb(zt0), b, zt0), V(fb(zt0), a, zt0)], frente,
              [(a / 10 + i * 0.37, base * canto / 10 + 0.4), (b / 10 + i * 0.37, base * canto / 10 + 0.4), (b / 10 + i * 0.37, zt0 * canto / 10 + 0.4), (a / 10 + i * 0.37, zt0 * canto / 10 + 0.4)])
        if i and lod < 2:
            e = frente * 0.02
            hacia(O, G, "hueco", [V(fb(base), a - 0.035, base) + e, V(fb(base), a + 0.035, base) + e, V(fb(zt0), a + 0.035, zt0) + e, V(fb(zt0), a - 0.035, zt0) + e],
                  [(0, 0), (1, 0), (1, 1), (0, 1)], frente, **k)
    for a, b in zip(us[:-1], us[1:]):
        pared([V(a, -12.8, techo(a)), V(b, -12.8, techo(b)), V(b, 12.8, techo(b)), V(a, 12.8, techo(a))], Z, [(a / 10, 0), (b / 10, 0), (b / 10, 2.56), (a / 10, 2.56)])
    pared([V(445.0, -12.8, base), V(445.0, 12.8, base), V(445.0, 12.8, techo(445)), V(445.0, -12.8, techo(445))], -frente, [(0, 0), (2.56, 0), (2.56, 3), (0, 3)])
    for s in (-1, 1):                                                        # lo que asoma del cuerpo por detrás de las aletas
        for a, b in zip(us[:-1], us[1:]):
            za, zb = (B[1] + (C[1] - B[1]) * (u - B[0]) / (C[0] - B[0]) for u in (a, b))
            if techo(a) > za or techo(b) > zb:
                pared([V(a, s * 12.79, min(za, techo(a)) - 0.5), V(b, s * 12.79, min(zb, techo(b)) - 0.5), V(b, s * 12.79, techo(b)), V(a, s * 12.79, techo(a))], DT * s,
                      [(a / 10, za / 10), (b / 10, zb / 10), (b / 10, techo(b) / 10), (a / 10, techo(a) / 10)])
    if lod < 2:
        g = suelo(*V(fb(6.0), 0, 0)[:2])
        for t, z, w, h, mat in ((-3.0, g + 1.05, 0.62, 1.1, "torre_b"), (5.2, 34.2, 2.6, 1.25, "hueco")):      # puerta y rejilla de ventilación
            e = frente * 0.03
            hacia(O, G, mat, [V(fb(z - h), t - w, z - h) + e, V(fb(z - h), t + w, z - h) + e, V(fb(z + h), t + w, z + h) + e, V(fb(z + h), t - w, z + h) + e],
                  [(0, 0), (0.2, 0), (0.2, 0.2), (0, 0.2)], frente, **k)
        for j in range(5):
            t = 2.6 + 5.2 * j / 4
            O.viga(G, "acero", V(fb(33.0), t, 33.0) + frente * 0.08, V(fb(35.4), t, 35.4) + frente * 0.08, 0.10, 0.12, **k)
    # soportes de acero entre los dos tableros, detrás de la cima
    for u in (378.0, 393.0, 408.0, 424.0, 449.0):
        for s in (-1, 1):
            z0, z1 = float(zl(M(u))) - 0.4, float(zu(M(u))) - 0.9
            c = V(u, s * 12.55, 0)
            O.caja(G, "acero", (c[0], c[1], (z0 + z1) / 2), DU * 0.24, DT * 0.24, (0, 0, (z1 - z0) / 2), sin=(4, 5), **k)
        if lod < 2:
            O.viga(G, "acero", V(u, -12.8, float(zu(M(u))) - 1.35), V(u, 12.8, float(zu(M(u))) - 1.35), 0.4, 1.0, **k)
    if not espejo and lod < 2:                                               # recinto bajo al pie de la aleta sur (HAER NY-303-17)
        q = [(327.0, -20.0), (345.0, -20.0), (345.0, -33.0), (327.0, -33.0)]
        for i in range(4):
            (u0, a), (u1, b) = q[i], q[(i + 1) % 4]
            z = max(suelo(*P(u0, a, 0)[:2]), suelo(*P(u1, b, 0)[:2]))
            O.viga(G, "anclaje", P(u0, a, z + 0.7), P(u1, b, z + 0.7), 0.3, 3.4, tapas=True, **k)
