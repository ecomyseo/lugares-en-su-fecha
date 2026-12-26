"""Frentes de North Square modelados casa por casa (1981).

    python -X utf8 salida/plaza_norte/gen.py

Medidas: cámaras ajustadas a las fotos A (1975) y B (ca. 1990) sobre el plano del frente este; lado norte, a escala de la foto C (ca. 1975).
Fotos en D:/dev/fotos-epoca/boston-1981/. Pruebas y supuestos en NOTAS.md.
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
pz = Pieza("plaza_norte")
az = np.random.default_rng(1981)

LAD, PIEDRA, PINT, HIERRO = "c_ladrillo_rojo", "c_piedra", "c_pintura", "c_hierro"
BLANCO, GRIS_MARCO, NEGRO = "#e6e2d6", "#77746d", "#1b1c1c"


def z_de(x, y):
    return float(cota(x, y))


# ============================================================ piezas repetidas (ventanas y aires)

VENTANAS = {}


def giro_de(f):
    return math.degrees(math.atan2(f.u[1], f.u[0]))


def ventana(f, a, b, w, h, tipo="v", var=None, c=-.11):
    """Apunta una instancia de ventana completa en el hueco (a, b, w, h)."""
    var = int(az.integers(0, 5)) if var is None else var
    k = (tipo, round(w, 2), round(h, 2), var)
    VENTANAS.setdefault(k, []).append([*f.p(a, b, c), giro_de(f), 1])


def fabrica_ventanas():
    cortinas = [("visillo", .85), ("lamas", .65), ("estor", .45), ("cortinas", .35), ("nada", 0)]
    for (tipo, w, h, var), inst in VENTANAS.items():
        m = pz.malla(f"ven_{tipo}_{int(w * 100)}x{int(h * 100)}_{var}", inst, colision="no", pantallas=(1.0, .12, .04))
        f = Marco((0, 0, 0), (1, 0))
        hu = Hueco(0, 0, w, h, prof=0.0)
        if tipo == "v":                                              # guillotina dos sobre dos con cerco gris (foto A)
            with m.en(0, 1):
                m.aro(f, -w / 2, w / 2, 0, h, .045, .03, -.06, PINT, GRIS_MARCO)
            m.ventana(f, Hueco(0, .045, w - .09, h - .09, prof=0.0), "guillotina", BLANCO, paneles=(2, 1), marco=.03, hoja=.035, cortina=cortinas[var])
        elif tipo == "b":                                            # marco blanco ancho (n.º 12 y 16)
            m.ventana(f, hu, "guillotina", "#ece9df", marco=.07, hoja=.045, cortina=cortinas[var])
        elif tipo == "o":                                            # carpintería oscura con cuarterones (foto C)
            m.ventana(f, hu, "guillotina", "#2e2c29", paneles=(2, 2), marco=.075, hoja=.045, cortina=cortinas[var])
        elif tipo == "c":                                            # guillotina clara de los miradores y la casa 21A
            m.ventana(f, hu, "guillotina", "#d8d4c8", paneles=(2, 1) if var % 2 else (1, 1), marco=.06, cortina=cortinas[var])


AIRES = {"aire_rejilla": [], "aire_liso": []}


def aire(f, a, b, clase="aire_liso"):
    AIRES[clase].append([*f.p(a, b, 0), giro_de(f), 1])


def fabrica_aires():
    f = Marco((0, 0, 0), (1, 0))
    for nombre, inst in AIRES.items():
        if not inst:
            continue
        m = pz.malla(nombre, inst, colision="no", pantallas=(1.0, .1, .03))
        hondo, alto = (.46, .40) if nombre == "aire_rejilla" else (.30, .36)
        m.caja(f, -.43, .43, 0, alto, -.12, hondo, "c_acero", "#b9b6ab", bisel=.02)
        with m.en(0, 1):
            m.caja(f, -.39, .39, .04, alto - .04, hondo, hondo + .006, "c_negro", "#2a2a28")
        with m.en(0):
            if nombre == "aire_rejilla":                             # barrotes verticales por delante
                for x in np.linspace(-.39, .39, 9):
                    m.caja(f, x - .014, x + .014, .02, alto - .02, hondo, hondo + .025, "c_acero", "#c6c3b8")
            else:
                for y in np.arange(.07, alto - .06, .035):
                    m.caja(f, -.38, .10, y, y + .016, hondo, hondo + .014, "c_acero", "#a9a69c")
                m.caja(f, .13, .38, .05, alto - .05, hondo, hondo + .012, "c_acero", "#c2bfb4")
            for x in (-.32, .32):                                    # soportes
                m.barras(f.p([x, x], [-.02, -.30], [hondo - .05, -.0]), f.p([x, x], [-.02, -.02], [-.0, -.0]), .022, HIERRO, "#3a3a38")


# ============================================================ fábrica de ladrillo

def parches(m, f, a0, a1, b0, b1, base, n, huecos=()):
    """Reparaciones y piezas de otro tono: paños de unos pocos ladrillos, apenas pegados al muro."""
    with m.en(0):
        for _ in range(n):
            w, h = az.choice([.11, .22, .33, .45]), .066 * int(az.integers(1, 3))
            a, b = az.uniform(a0 + .05, a1 - w - .05), b0 + .066 * int(az.integers(0, int((b1 - b0) / .066) - 2))
            if any(a + w > x.a - x.w / 2 - .1 and a < x.a + x.w / 2 + .1 and b + h > x.b - .1 and b < x.b + x.h + .25 for x in huecos):
                continue
            m.plano(f, a, a + w, b, b + h, .003, LAD, varia(base, .17, az))


def chorreras(m, f, huecos, base):
    """Ladrillo más oscuro bajo los alféizares."""
    with m.en(0, 1):
        for h in huecos:
            for s in (-1, 1):
                x = h.a + s * (h.w / 2 + .02)
                largo = az.uniform(.25, .9)
                m.cuad([f.p([x - .045, x + .045, x + .075, x - .075], [h.b - .12 - largo, h.b - .12 - largo, h.b - .09, h.b - .09], .004)], LAD, varia("#80493a", .06, az), marco=f)


def sardinel(m, f, a, b, w, alto, color, sale=.012, paso=.075):
    """Dintel o alféizar de ladrillos puestos de canto, uno a uno."""
    with m.en(0):
        n = max(1, int(round(w / paso)))
        p = w / n
        for i in range(n):
            x = a - w / 2 + i * p
            m.caja(f, x + .006, x + p - .006, b, b + alto, 0, sale, LAD, varia(color, .11, az))
    with m.en(1, 2):
        m.caja(f, a - w / 2, a + w / 2, b, b + alto, 0, sale, LAD, color)


def huecos_de(centros, filas, w):
    return [Hueco(a, b, w, h, prof=.11) for b, h in filas for a in centros]


def alfeizar_lad(m, f, h, color):
    sardinel(m, f, h.a, h.b - .11, h.w + .14, .11, color, .05, .11)


def volutas_medianera(m, f, a, b0, color, ancho=.36):
    """Machón de la medianera que sube por encima de la cornisa y acaba en curva de ladrillo."""
    for i, (s, y) in enumerate([(.02, 0), (.05, .14), (.09, .28), (.13, .42)]):
        m.caja(f, a - ancho / 2, a + ancho / 2, b0 + y, b0 + y + .14, -.2, s, LAD, varia(color, .07, az))
    for k in range(6):
        t = k / 5 * math.pi / 2
        m.caja(f, a - ancho / 2 - .02, a + ancho / 2 + .02, b0 + .54 + .2 * math.sin(t), b0 + .60 + .2 * math.sin(t), -.45, .15 * math.cos(t), LAD, varia(color, .08, az))
    m.caja(f, a - ancho / 2 - .03, a + ancho / 2 + .03, b0 + .80, b0 + .86, -.5, .03, HIERRO, "#4c5650")


def baranda_azotea(m, f, a0, a1, b, c=-.55, alto=1.05):
    with m.en(0, 1):
        x = np.linspace(a0, a1, max(1, round((a1 - a0) / 1.3)) + 1)
        m.barras(f.p(x, b - .4, c), f.p(x, b + alto, c), .04, "c_acero", "#8f918d")
        for y in (alto, alto * .55):
            m.barras(f.p(a0, b + y, c), f.p(a1, b + y, c), .035, "c_acero", "#8f918d")


def antena(m, f, a, c, b0, alto):
    with m.en(0, 1):
        m.barras(f.p(a, b0, c), f.p(a, b0 + alto, c), .04, "c_acero", "#6c6e6c")
    with m.en(0):
        for i, l in enumerate((.9, .75, .65, .55, .5)):
            y = b0 + alto - .08 - i * .17
            m.barras(f.p(a - l / 2, y, c), f.p(a + l / 2, y, c), .018, "c_acero", "#6c6e6c")


def chimenea(m, f, a, c, b0, alto, ancho, fondo, color, canones):
    m.caja(f, a - ancho / 2, a + ancho / 2, b0, b0 + alto, c - fondo, c, LAD, color, sin=("abajo",))
    m.caja(f, a - ancho / 2 - .05, a + ancho / 2 + .05, b0 + alto, b0 + alto + .09, c - fondo - .05, c + .05, "c_hormigon", "#6c655c", sin=())
    for i in range(canones):
        x = a - ancho / 2 + (i + .5) * ancho / canones
        p = f.p(x, b0 + alto + .09, c - fondo / 2)
        m.torno(tuple(p), [(.10, 0), (.085, .5 + .12 * (i % 2)), (.11, .52 + .12 * (i % 2)), (0, .54 + .12 * (i % 2))], "c_terracota", "#5d4a44", n=8, marco=f)


def cubierta(m, pol, z, color="#57534d"):
    p = np.asarray(pol, float)
    T = triangular(p)
    X = np.column_stack([p, np.full(len(p), z)])[T]
    if np.cross(X[0, 1] - X[0, 0], X[0, 2] - X[0, 0])[2] < 0:
        X = X[:, ::-1]
    m.tri(X, "c_cubierta", color)


def dentro(q, propio):
    from matplotlib.path import Path as Camino
    return any(Camino(np.array(e["p"])).contains_point(q) for i, e in ED.items() if i != propio and abs(e["p"][0][0] - q[0]) < 60 and abs(e["p"][0][1] - q[1]) < 60)


def resto(m, ident, frente_n, z0, alto, color, plantas, ciega=None, tipo="v", piso0=1.0, saltar=()):
    """Los demás lados de la huella: muro de ladrillo y, donde no hay vecino, ventanas por el tipo de casa (supuesto)."""
    pol = ED[ident]["p"]
    for k, (g, l) in enumerate(marcos_de(pol, z0)):
        if frente_n is not None and float(g.n @ frente_n) > .8 and k not in saltar:
            continue
        q = g.p(l / 2, 0, .5)[:2]
        libre = not dentro(q, ident)
        es_ciega = ciega is not None and float(g.n[:2] @ ciega) > .6
        hs = []
        if libre and not es_ciega and l > 3.0 and k not in saltar:
            n = max(1, int(l // 2.6))
            paso = (alto - piso0 - 1.0) / plantas
            hs = [Hueco(l * (i + .5) / n, piso0 + paso * j + .35, .95, min(1.6, paso - 1.3), prof=.11) for j in range(plantas) for i in range(n)]
        m.muro(g, 0, l, -1.5, alto, hs, LAD, color, orla=.1)
        for h in hs:
            ventana(g, h.a, h.b, h.w, h.h, tipo)
            alfeizar_lad(m, g, h, color)
            sardinel(m, g, h.a, h.b + h.h, h.w + .14, .22, color)
        if libre:
            m.moldura(g, 0, l, alto - .12, ALBARDILLA, .07, .12, "c_hormigon", "#8d857a")


# ============================================================ frente este: n.º 12, 14 y 16

E0, E1 = np.array([111.24, -536.65]), np.array([92.73, -551.29])
ZE = 7.15                                        # cota de la b = 0 de las fotos: la puerta del 14 queda con su umbral en la acera
F = Marco.entre(E0, E1, ZE)


def suelo_b(s):
    p = F.p(s, 0, 0)
    return z_de(p[0], p[1]) - ZE


def casa_14():
    m = pz.malla("north_sq_14")
    a0, a1 = 8.89, 16.35
    col = "#834838"
    puerta = Hueco(10.3, -.45, 1.9, 3.08, prof=.16)
    centros = [10.33, 12.58, 14.5]
    vent = huecos_de(centros[1:], [(1.0, 1.6)], .95) + huecos_de(centros, [(3.78, 1.52), (6.47, 1.47), (9.0, 1.41)], .95)
    H = vent + [puerta]
    m.muro(F, a0, a1, -1.4, 11.05, H, LAD, col, orla=.1)
    for h in vent:
        ventana(F, h.a, h.b, h.w, h.h, "v")
        alfeizar_lad(m, F, h, col)
        sardinel(m, F, h.a, h.b + h.h, h.w + .2, .23, "#8c4b39")
    parches(m, F, a0, a1, -.2, 10.3, col, 420, H)
    chorreras(m, F, vent, col)
    # zócalo sucio y franja clara de abajo
    m.plano(F, a0, 9.35, -1.4, .05, .006, LAD, "#6f4438")
    m.caja(F, 11.25, a1, -1.4, .30, 0, .025, "c_granito", "#99938a", bisel=.01)
    for x in (12.58, 14.5):
        rejas(m, F.mueve(0, 0, .03), Hueco(x, -.28, .85, .46, prof=.03))
    # arco de descarga tapiado sobre la puerta: ladrillo de otro tono en triángulo rebajado
    with m.en(0, 1):
        for j in range(12):
            b = 2.90 + j * .062
            medio = 1.22 * (1 - j / 13)
            x = 10.25 - medio
            while x < 10.25 + medio - .05:
                w = min(.21, 10.25 + medio - x)
                m.caja(F, x + .005, x + w - .005, b + .005, b + .057, 0, .006 + (.006 if j in (0, 11) else 0), LAD, varia("#8a4c3b" if (j % 5) else "#985843", .1, az))
                x += w
    sardinel(m, F, 10.3, 2.64, 2.14, .25, "#874637", .02)

    # --- puerta doble crema con montante de tres cristales y rombos negros (foto A, 1975)
    crema, crema2 = "#f2dca4", "#e3c98c"
    z = -.16
    f = F
    m.caja(f, 9.35, 9.46, -.45, 2.63, z - .06, z + .075, PINT, crema2)
    m.caja(f, 11.14, 11.25, -.45, 2.63, z - .06, z + .075, PINT, crema2)
    m.caja(f, 9.46, 11.14, 2.49, 2.63, z - .06, z + .075, PINT, crema2)
    m.caja(f, 9.46, 11.14, 1.56, 1.70, z - .06, z + .065, PINT, crema)
    # montante: tres hojas; la del centro, abatida hacia fuera
    ancho = (11.14 - 9.46) / 3
    for i in range(3):
        x0, x1 = 9.46 + ancho * i, 9.46 + ancho * (i + 1)
        m.caja(f, x0, x0 + .045, 1.70, 2.49, z - .04, z + .02, PINT, crema)
        m.caja(f, x1 - .045, x1, 1.70, 2.49, z - .04, z + .02, PINT, crema)
        if i != 1:
            m.cristal(f, x0 + .05, x1 - .05, 1.73, 2.46, z - .02, (x0, x1, 1.7, 2.49), cortina=("nada", 0))
            m.caja(f, x0 + .045, x1 - .045, 1.70, 1.75, z - .04, z + .02, PINT, crema)
            m.caja(f, x0 + .045, x1 - .045, 2.44, 2.49, z - .04, z + .02, PINT, crema)
        else:
            m.plano(f, x0 + .045, x1 - .045, 1.70, 2.49, z - .12, "c_negro")
            P = lambda x, t, d=0.0: f.p(x, 1.73 + .70 * t, z + .20 * t + d)       # inclinada: arriba sale
            for u0, u1, t0, t1 in ((x0 + .06, x1 - .06, 0, .07), (x0 + .06, x1 - .06, .93, 1), (x0 + .06, x0 + .11, .07, .93), (x1 - .11, x1 - .06, .07, .93)):
                m.cuad([P([u0, u1, u1, u0], np.array([t0, t0, t1, t1]))], PINT, crema, marco=f)
            m.cuad([P([x0 + .11, x1 - .11, x1 - .11, x0 + .11], np.array([.07, .07, .93, .93]), -.004)], "c_ventana")
    # hojas
    for x0, x1 in ((9.46, 10.296), (10.304, 11.14)):
        m.caja(f, x0, x1, -.40, 1.56, z - .05, z, PINT, crema)
    with m.en(0):
        m.caja(f, 10.28, 10.32, -.40, 1.56, z, z + .012, PINT, crema2)
    for x in (9.84, 10.67):                                          # un rombo negro en cada hoja, con su junquillo
        for r, d, col_, slot in ((.21, .008, crema2, PINT), (.17, .012, "#141414", "c_negro")):
            m.cuad([f.p([x, x + r, x, x - r], [.92 - r, .92, .92 + r, .92], z + d)], slot, col_, marco=f)
    with m.en(0):
        # número 14 pintado en la hoja derecha, junto a la junta
        n14 = [(0, 0, 1, 7), ]
        px = 10.335
        m.cajas(f, [(px, px + .018, .86, 1.00, z, z + .003)], "c_negro")
        x4 = px + .028
        m.cajas(f, [(x4 + .045, x4 + .061, .86, 1.00, z, z + .003), (x4, x4 + .072, .90, .917, z, z + .003)], "c_negro")
        m.barras(f.p(x4 + .006, .912, z + .002), f.p(x4 + .048, .998, z + .002), .015, "c_negro")
        m.torno(tuple(f.p(10.24, .42, z + .02)), [(0, 0), (.035, .015), (.035, .05), (0, .065)], "c_bronce", n=10, marco=f)
        m.caja(f, 10.34, 10.41, .50, .53, z, z + .012, "c_bronce")
        m.caja(f, 11.17, 11.23, 1.0, 1.16, z + .075, z + .095, "c_bronce", "#8c7a52")           # timbres
    m.caja(f, 9.30, 11.30, -.62, suelo_b(10.3) + .10, -.16, .28, "c_granito", "#8d877d")          # umbral y peldaño

    # --- remate: ménsulas y dientes de sierra, canalón y medianera
    for j, sale in enumerate((.03, .06)):
        m.caja(F, a0, a1, 10.47 + j * .2, 10.53 + j * .2, 0, sale + .02, LAD, "#97543f")
        with m.en(0, 1):
            for x in np.arange(a0 + .15 + j * .1, a1 - .2, .2):
                g = F.mueve(x, 10.53 + j * .2, 0, 45)
                m.caja(g, -.02, .085, 0, .14, -.06, .06 + sale * .5, LAD, varia("#a85c45", .1, az))
    m.caja(F, a0, a1, 10.87, 11.05, 0, .09, LAD, "#8f4f3d")
    with m.en(0):
        m.mensulas(F, a0 + .1, a1 - .1, 10.47, .42, .07, .2, LAD, "#9a5640", ancho=.09)
    m.barras(F.p(a0, 11.12, .15), F.p(a1, 11.14, .15), .14, "c_acero", "#8d8a80", lados=8)
    m.caja(F, a0, a1, 11.05, 11.12, -.25, .11, "c_hierro", "#55524c")
    volutas_medianera(m, F, a0 + .18, 10.55, "#9c5541")
    # bajante clara de arriba abajo en la medianera con el 16
    m.bajante(F, 16.27, suelo_b(16.3), 11.05, "c_acero", "#d3cec0", d=.12)
    with m.en(0, 1):
        m.barras(F.p([16.27, 16.27], [11.05, 11.05], [.12, .12]), F.p([16.27, 16.27], [11.18, 11.05], [.16, .12]), .16, "c_acero", "#c9c4b6")

    for h in vent:
        if abs(h.a - 12.58) < .1 and h.b > 3:
            aire(F, h.a - .08, h.b + .07, "aire_rejilla" if h.b > 8 else "aire_liso")
    with m.en(0):                                                    # cables que cuelgan
        for pts in ([(12.9, 11.1, .14), (12.75, 10.0, .03), (12.95, 9.1, .03), (12.93, 8.2, .02), (13.0, 7.9, .02)], [(11.0, 11.1, .14), (12.2, 10.1, .02), (12.6, 9.45, .25)]):
            q = np.array([F.p(*p) for p in pts])
            m.barras(q[:-1], q[1:], .016, "c_negro")

    resto(m, 1321, F.n, ZE, 11.05, "#94533f", 4)
    cubierta(m, ED[1321]["p"], ZE + 10.85)
    baranda_azotea(m, F, a0 + .2, a1 - .1, 11.25)
    chimenea(m, F, 15.05, -1.3, 10.85, 2.35, 1.9, .8, "#4a4e48", 6)
    chimenea(m, F, 9.6, -4.5, 10.85, 1.5, .7, .6, "#8d5342", 2)
    antena(m, F, 14.9, -2.0, 10.85, 3.4)
    with m.en(0, 1):
        m.barras(F.p(14.3, 11.1, -.55), F.p(13.4, 12.7, -2.5), .09, "c_acero", "#8e8c84")
        for x, c in ((10.4, -2.2), (15.4, -3.8)):
            m.torno(tuple(F.p(x, 10.85, c)), [(.09, 0), (.09, .8), (.15, .82), (.15, .95), (0, 1.0)], "c_acero", "#77736b", n=8, marco=F)
    m.caja(F, 11.0, 12.6, 10.85, 12.1, -6.2, -4.8, PINT, "#4d4a44", sin=("abajo",))


def casa_16():
    m = pz.malla("north_sq_16")
    a0, a1 = 16.35, 23.6
    col = "#935640"
    centros = [18.17, 20.24, 22.29]
    vent = huecos_de(centros, [(3.70, 1.50), (6.35, 1.45), (8.85, 1.40)], .95)
    m.muro(F, a0, a1, 3.30, 10.95, vent, LAD, col, orla=.1)
    for h in vent:
        ventana(F, h.a, h.b, h.w, h.h, "v", c=-.11)
        alfeizar_lad(m, F, h, col)
        sardinel(m, F, h.a, h.b + h.h, h.w + .1, .11, "#985541", .008)
    parches(m, F, a0, a1, 3.5, 10.5, col, 110, vent)
    aire(F, 20.16, 8.92, "aire_rejilla")

    # bajo de piedra artificial clara
    ventanal = Hueco(18.95, .92, 3.77, 1.35, prof=.12)
    puerta = Hueco(17.55, -.75, 1.06, 1.47, prof=.2)
    portal = Hueco(22.3, .05, 1.0, 2.42, prof=.35)
    H = [ventanal, puerta, portal]
    m.muro(F, a0, a1, -1.5, 3.30, H, "c_estuco", "#bdb7a6", orla=.1)
    with m.en(0):                                                    # aplacado de piezas pequeñas de varios tonos
        for j, y in enumerate(np.arange(-1.0, 2.62, .095)):
            x = a0 + .02 - (j % 3) * .09
            while x < a1 - .04:
                w = az.uniform(.18, .34)
                l, r = max(x, a0 + .02), min(x + w, a1 - .03)
                x += w
                tr = [(l, r)]
                for h in H:
                    if h.b - .02 < y + .085 and h.b + h.h + .02 > y:
                        e0, e1 = h.a - h.w / 2 - .06, h.a + h.w / 2 + .06
                        tr = [t for p, q in tr for t in ((p, min(q, e0)), (max(p, e1), q)) if t[1] - t[0] > .03]
                for p, q in tr:
                    m.caja(F, p + .004, q - .004, y, y + .087, 0, az.uniform(.006, .018), "c_estuco", varia("#c3bdac", .09, az))
    # franja blanca lisa (cajón del toldo)
    m.caja(F, a0 + .03, a1 - .04, 2.66, 3.36, 0, .16, PINT, "#e8e5da", bisel=.02)
    m.caja(F, a0 + .03, a1 - .04, 3.36, 3.40, 0, .19, PINT, "#cfccc2")
    # ventanal: hoja, paño fijo central y hoja, con contraventanas oscuras
    z = -.12
    b0, b1 = .92, 2.27
    for x0, x1 in ((17.065, 18.02), (19.95, 20.835)):
        m.ventana(F, Hueco((x0 + x1) / 2, b0, x1 - x0, b1 - b0, prof=.12), "guillotina", "#e9e6dc", marco=.08, cortina=("visillo", .9))
    for x0, x1 in ((18.02, 18.13), (19.84, 19.95)):
        m.caja(F, x0, x1, b0, b1, z - .08, z + .03, PINT, "#e9e6dc")
    for y0, y1 in ((b0, b0 + .09), (b1 - .09, b1)):
        m.caja(F, 18.13, 19.84, y0, y1, z - .08, z + .02, PINT, "#e9e6dc")
    m.cristal(F, 18.13, 19.84, b0 + .09, b1 - .09, z - .04, (18.13, 19.84, b0, b1), "c_escaparate", ("visillo", 1.0))
    m.caja(F, 17.0, 20.9, b0 - .1, b0, z, .07, "c_hormigon", "#b5ad9d")
    for x0 in (16.56, 20.88):
        m.caja(F, x0, x0 + .48, b0 - .02, b1 + .02, .01, .05, PINT, "#25282a")
        with m.en(0):
            for y in np.arange(b0 + .08, b1 - .07, .075):
                m.caja(F, x0 + .06, x0 + .42, y, y + .035, .05, .068, PINT, "#303436")
    # puerta baja oscura con cerco blanco y peldaño
    m.puerta(F, puerta, 1, "#22262e", PINT, paneles=((.08, .44, 0), (.52, .92, 0)), marco=.09, color_marco="#e2dfd5")
    m.recercado(F, puerta, .09, .03, LISO, PINT, "#e2dfd5")
    m.puerta(F, portal, 1, "#2a2522", "c_madera", paneles=((.08, .40, 0), (.46, .66, 0), (.72, .92, 1)), montante=.45, color_marco="#4a4038", slot_marco=PINT)
    m.caja(F, 17.0, 18.1, -1.2, suelo_b(17.5) + .06, -.3, .3, "c_granito", "#88827a")
    m.escalones(F, 21.75, 22.85, suelo_b(22.3) - .05, .05, .28, "c_granito", "#8a857c", c0=-.3)
    with m.en(0, 1):
        for x in (21.78, 22.82):
            m.barras(F.p([x, x, x], [suelo_b(x), .05, .05], [.78, .05, .05]), F.p([x, x, x], [suelo_b(x) + .9, .95, .95], [.78, .05, .05]), .035, HIERRO, NEGRO)
            m.barras(F.p(x, suelo_b(x) + .9, .78), F.p(x, .95, .05), .045, HIERRO, NEGRO)
    m.bajante(F, 23.45, suelo_b(23.4), 10.45, "c_acero", "#d9d5c8", d=.11)

    # cornisa de ladrillo en hiladas, coronación oscura y voluta de la esquina
    for j, (b, s) in enumerate(((10.42, .03), (10.55, .02), (10.66, .055), (10.76, .09), (10.86, .12))):
        m.caja(F, a0, a1, b, b + (.07 if j < 2 else .10), 0, s, LAD, "#a9624a" if j % 2 else "#b56c52")
    with m.en(0):
        m.dentellones(F, a0 + .05, a1 - .05, 10.60, .10, .06, .045, LAD, "#a05c46")
    m.caja(F, a0, a1, 10.96, 11.06, -.3, .17, HIERRO, "#4a3f39")
    volutas_medianera(m, F, a1 - .2, 10.55, "#ad664c", .4)
    volutas_medianera(m, F, a0 + .15, 10.45, "#a9634b", .26)
    with m.en(0, 1):                                                 # tubo blanco curvo de la esquina
        q = F.p([23.2, 23.3, 23.48, 23.55, 23.57], [10.92, 10.80, 10.74, 10.62, 10.45], .17)
        m.barras(q[:-1], q[1:], .11, "c_acero", "#d9d5c8", lados=6)

    resto(m, 1319, F.n, ZE, 10.95, "#a2604a", 4, ciega=np.array([-.62, -.78]))
    cubierta(m, ED[1319]["p"], ZE + 10.75)
    baranda_azotea(m, F, a0 + .15, 22.5, 11.2, alto=1.15)
    antena(m, F, 18.9, -1.6, 10.75, 5.2)
    m.caja(F, 21.2, 23.4, 10.75, 12.6, -2.0, -.9, PINT, "#5f5e5a", sin=("abajo",))
    for k in range(6):                                               # tapa gris redondeada de la caseta
        t0, t1 = k / 6 * math.pi, (k + 1) / 6 * math.pi
        a0_, a1_ = 22.3 - 1.1 * math.cos(t0), 22.3 - 1.1 * math.cos(t1)
        b0_, b1_ = 12.6 + .5 * math.sin(t0), 12.6 + .5 * math.sin(t1)
        m.cuad([[F.p(a0_, b0_, -.9), F.p(a1_, b1_, -.9), F.p(a1_, b1_, -2.0), F.p(a0_, b0_, -2.0)][::-1]], "c_acero", "#85847e", marco=F)
        m.tri([[F.p(22.3, 12.6, -.9), F.p(a1_, b1_, -.9), F.p(a0_, b0_, -.9)][::-1]], PINT, "#5f5e5a", marco=F)
    chimenea(m, F, 22.9, -5.0, 10.75, 1.7, .8, .6, "#8d5342", 3)
    with m.en(0, 1):
        m.barras(F.p(17.3, 10.75, -1.4), F.p(17.3, 14.0, -1.4), .13, "c_acero", "#4d4a46")


def casa_12():
    m = pz.malla("north_sq_12")
    a0, a1 = 0.0, 8.89
    col = "#85403a"
    portal = Hueco(1.68, -.45, 1.22, 2.45, prof=.45)
    baja = huecos_de([3.52, 5.37, 7.22], [(.60, 1.36)], .94)
    altas = huecos_de([1.66, 3.52, 5.37, 7.22], [(3.50, 1.42), (6.08, 1.40), (8.68, 1.38)], .94)
    H = baja + altas + [portal]
    m.muro(F, a0, a1, -1.4, 10.95, H, LAD, col, orla=.1)
    for h in baja + altas:
        ventana(F, h.a, h.b, h.w, h.h, "b", var=int(az.choice([0, 1, 3])), c=-.09)
        alfeizar_lad(m, F, h, "#76383a")
    for h in altas:
        sardinel(m, F, h.a, h.b + h.h, h.w + .1, .11, "#80403a", .006)
    parches(m, F, a0, a1, 2.9, 10.2, col, 70, H)
    with m.en(0, 1):                                                 # hiladas sueltas de ladrillo casi negro (foto B)
        for b in (.10, .50, .92, 1.34, 1.78, 2.22):
            x = .06
            while x < a1 - .1:
                w = .10 if az.random() < .5 else .21
                if not (.84 < x + w / 2 < 2.55) and not any(abs(x + w / 2 - h.a) < h.w / 2 + .08 and h.b - .1 < b < h.b + h.h for h in baja):
                    m.plano(F, x, min(x + w, a1), b, b + .066, .005, LAD, varia("#3a2a30", .15, az))
                x += w + .012
    m.plano(F, a0, .85, -1.4, .02, .008, "c_hormigon", "#b9b2a2")
    m.caja(F, 2.55, a1, -1.4, suelo_b(5) + .22, 0, .035, "c_piedra", "#bdb6a4")                  # zócalo claro liso
    m.caja(F, 2.6, a1, 2.55, 2.68, 0, .05, "c_piedra", "#c9bda2")                                # imposta
    for x in (3.52, 5.37, 7.22):                                     # paneles de azulejo verdoso con disco claro
        m.plano(F, x - .48, x + .48, 2.00, 2.52, .006, "c_azulejo", "#8f8f78")
        with m.en(0):
            for u in np.linspace(x - .48, x + .48, 9):
                m.caja(F, u - .008, u + .008, 2.00, 2.52, 0, .012, "c_azulejo", "#3f5248")
            for v in np.linspace(2.00, 2.52, 6):
                m.caja(F, x - .48, x + .48, v - .008, v + .008, 0, .012, "c_azulejo", "#3f5248")
        t = np.linspace(0, 2 * math.pi, 17)[:-1]
        D = F.p(x + .135 * np.cos(t), 2.26 + .135 * np.sin(t), .02)
        m.tri(D[triangular(np.column_stack([np.cos(t), np.sin(t)]))], "c_piedra", "#d8cbab", marco=F)

    # --- portada de piedra clara en pico escalonado, con cruz en relieve y número
    st, st2 = "#c8bb9c", "#b7a98b"
    for x0, x1 in ((.85, 1.07), (2.29, 2.56)):
        m.caja(F, x0, x1, -.45, 2.02, -.1, .12, PIEDRA, st, bisel=.015)
        with m.en(0):
            for x in np.arange(x0 + .045, x1 - .03, .055):
                m.caja(F, x, x + .022, -.2, 1.95, .12, .135, PIEDRA, st2)
    m.caja(F, .85, 2.56, 2.00, 2.16, -.1, .17, PIEDRA, st, bisel=.015)
    contorno = np.array([(.85, 2.16), (2.56, 2.16), (2.56, 2.74), (2.34, 2.84), (1.70, 3.38), (1.06, 2.84), (.85, 2.74)])
    for p, q in zip(contorno, np.roll(contorno, -1, 0)):              # en abanico desde el centro
        m.tri([[F.p(1.705, 2.72, .12), F.p(p[0], p[1], .12), F.p(q[0], q[1], .12)]], PIEDRA, st, marco=F)
    for p, q in zip(contorno, np.roll(contorno, -1, 0)):
        m.cuad([[F.p(*p, 0), F.p(*q, 0), F.p(*q, .12), F.p(*p, .12)]], PIEDRA, st2, marco=F)
    for p, q in zip(contorno[2:], contorno[3:]):
        m.barras(F.p(p[0], p[1], .13), F.p(q[0], q[1], .13), .07, PIEDRA, "#d2c6a8")
    m.caja(F, 1.62, 1.78, 2.46, 3.26, .12, .18, PIEDRA, "#d6caac", bisel=.012)
    m.caja(F, 1.44, 1.96, 2.90, 3.05, .12, .179, PIEDRA, "#d6caac", bisel=.012)
    with m.en(0):
        for x in (1.22, 2.18):                                       # dos medias lunas en bajo relieve
            t = np.linspace(0, math.pi, 11)
            q = np.column_stack([x + .17 * np.cos(t), 2.18 + .24 * np.sin(t)])
            V = F.p(q[:, 0], q[:, 1], .135)
            m.tri(V[triangular(q)], PIEDRA, "#cfc3a5", marco=F)
            m.barras(V[:-1], V[1:], .03, PIEDRA, "#d6caac")
        m.caja(F, 1.60, 1.80, 2.22, 2.40, .12, .14, PIEDRA, "#e0d6bd")
        m.cajas(F, [(1.645, 1.663, 2.25, 2.37, .14, .143), (1.69, 1.755, 2.352, 2.37, .14, .143), (1.737, 1.755, 2.31, 2.37, .14, .143), (1.69, 1.755, 2.30, 2.318, .14, .143), (1.69, 1.708, 2.25, 2.31, .14, .143), (1.69, 1.755, 2.25, 2.268, .14, .143)], "c_negro")
    # derrame, puerta de madera de tableros con cruz de vidrio, peldaños y timbre
    for x0, x1 in ((1.07, 1.13), (2.23, 2.29)):
        m.caja(F, x0, x1, -.45, 2.0, -.45, 0, PIEDRA, st2)
    pu = Hueco(1.68, -.33, 1.10, 2.30, prof=.45)
    m.puerta(F, pu, 1, "#8a4a26", "c_madera", paneles=((.04, .16, 0), (.19, .31, 0), (.34, .46, 0), (.86, .97, 0)), marco=.06)
    for x0, x1, y0, y1 in ((1.63, 1.73, .85, 1.55), (1.53, 1.83, 1.12, 1.30)):
        m.caja(F, x0, x1, y0, y1, -.47, -.455, "c_ventana", "#9aa9a6")
    with m.en(0):
        m.caja(F, 2.35, 2.47, 1.00, 1.34, .12, .14, "c_bronce", "#4a3f2a")
    m.escalones(F, 1.07, 2.29, suelo_b(1.7) - .05, -.33, .28, "c_granito", "#8d877d", c0=-.4)
    # cornisa clara moldurada, imposta bajo ella y pretil
    m.caja(F, a0, a1, 10.20, 10.34, 0, .07, PIEDRA, "#cdbfa0")
    m.cornisa(F, a0, a1, 10.55, CORNISA, .26, .40, PINT, "#d3c6a8")
    m.muro(F, a0, a1, 10.95, 11.30, (), LAD, "#7d3b36")
    m.moldura(F, a0, a1, 11.30, ALBARDILLA, .1, .12, "c_hormigon", "#b3a993")
    m.bajante(F, .06, suelo_b(0), 11.0, "c_acero", "#55524c", d=.09)

    resto(m, 1323, F.n, ZE, 11.1, "#7f3d37", 4, tipo="b")
    cubierta(m, ED[1323]["p"], ZE + 10.9)
    chimenea(m, F, 6.4, -3.0, 10.9, 1.5, .8, .6, "#7f4238", 3)
    baranda_azotea(m, F, 5.0, 8.7, 11.3)


# ============================================================ lado norte: BEER (3), la casa del mirador (21A) y 2-4 Moon St

def marco_de_frente(p0, p1):
    xm = (np.asarray(p0) + np.asarray(p1)) / 2
    f = Marco.entre(p0, p1, 0)
    q = xm + f.n[:2] * 1.0
    return Marco.entre(p0, p1, z_de(q[0], q[1]))


def letras(m, f, a, b, texto, alto, color, c):
    """Rótulo con letras de 5 x 7 cuadros."""
    L = {"B": "11110100011000111110100011000111110", "E": "11111100001000011110100001000011111", "R": "11110100011000111110101001001010001",
         "C": "01110100011000010000100001000101110", "I": "11111001000010000100001000010011111", "S": "01111100001000001110000010000111110",
         "T": "11111001000010000100001000010000100", "Y": "10001100010101000100001000010000100", "'": "00100001000000000000000000000000000"}
    p = alto / 7
    with m.en(0, 1):
        for i, ch in enumerate(texto):
            for k, v in enumerate(L[ch]):
                if v == "1":
                    x, y = a + i * 6 * p + (k % 5) * p, b + (6 - k // 5) * p
                    m.caja(f, x, x + p, y, y + p, c, c + .008, PINT, color)


def fan(m, f, a, b, r, z, color="#d9d4c6"):
    """Ventana en abanico (medio punto) con sus radios."""
    t = np.linspace(math.pi, 0, 13)
    m.cristal(m and f, 0, 0, 0, 0, z, (a - r, a + r, b, b + r), cortina=("nada", 0), contorno=np.column_stack([a + r * np.cos(t[::-1]), b + r * np.sin(t[::-1])]))
    q = f.p(a + r * np.cos(t), b + r * np.sin(t), z + .03)
    m.barras(q[:-1], q[1:], .08, PINT, color)
    m.barras(f.p(a - r, b, z + .03), f.p(a + r, b, z + .03), .08, PINT, color)
    with m.en(0):
        for k in t[1:-1:2]:
            m.barras(f.p(a, b, z + .02), f.p(a + r * math.cos(k), b + r * math.sin(k), z + .02), .025, PINT, color)
        q = f.p(a + .4 * r * np.cos(t), b + .4 * r * np.sin(t), z + .02)
        m.barras(q[:-1], q[1:], .025, PINT, color)


def dintel_piedra(m, f, h, color="#a39d90"):
    m.caja(f, h.a - h.w / 2 - .14, h.a + h.w / 2 + .14, h.b + h.h, h.b + h.h + .25, 0, .06, PIEDRA, color, bisel=.012)
    m.caja(f, h.a - h.w / 2 - .1, h.a + h.w / 2 + .1, h.b - .14, h.b, 0, .08, PIEDRA, color, bisel=.012)


def rejas(m, f, h):
    z = -h.prof + .06
    m.plano(f, h.a - h.w / 2, h.a + h.w / 2, h.b, h.b + h.h, -h.prof, "c_negro")
    with m.en(0, 1):
        x = np.arange(h.a - h.w / 2 + .08, h.a + h.w / 2 - .03, .12)
        m.barras(f.p(x, h.b, z), f.p(x, h.b + h.h, z), .022, HIERRO, NEGRO)


def cornisa_ladrillo(m, f, l, alto, color):
    for j, s in enumerate((.04, .08, .13)):
        m.caja(f, 0, l, alto - .42 + j * .13, alto - .29 + j * .13, 0, s, LAD, varia(color, .08, az))
    with m.en(0):
        m.dentellones(f, .05, l - .05, alto - .52, .11, .09, .07, LAD, color)
    m.moldura(f, 0, l, alto - .03, ALBARDILLA, .18, .14, "c_hormigon", "#6e6860")


def cable(m, f, pts, g=.02):
    q = np.array([f.p(*p) for p in pts])
    with m.en(0):
        m.barras(q[:-1], q[1:], g, "c_negro")


LAD_N = "#4c3430"                                  # ladrillo oscuro liso (foto C, en blanco y negro: tono supuesto)


def casa_beer():
    m = pz.malla("north_sq_3")
    f = marco_de_frente((100.23, -507.6), (105.31, -511.9))
    l = 6.65
    triple = Hueco(2.35, 5.0, 2.9, 1.80, prof=.14)
    sola = Hueco(5.5, 5.22, 1.0, 2.02, prof=.14)
    arriba = [Hueco(a, 8.25, 1.0, 1.55, prof=.12) for a in (1.5, 3.5, 5.5)]
    puerta = Hueco(.68, -.1, .86, 2.6, flecha=.43, prof=.4)
    abanico = [Hueco(2.1, 1.55, 1.0, .60, flecha=.5, prof=.14), Hueco(3.6, 1.55, 1.0, .60, flecha=.5, prof=.14)]
    escap = Hueco(5.45, .55, 1.75, 2.45, prof=.18)
    H = [triple, sola, puerta, escap] + arriba + abanico
    m.muro(f, 0, l, -1.2, 10.9, H, LAD, LAD_N, orla=.1)
    for h in (triple, sola):
        sardinel(m, f, h.a, h.b + h.h, h.w + .16, .24, "#563a33")
        alfeizar_lad(m, f, h, LAD_N)
    # ventana ancha de tres hojas con montantes de cuarterones, carpintería oscura
    z = -.14
    for x0, x1, nx in ((.90, 1.66, 2), (1.66, 3.05, 4), (3.05, 3.80, 2)):
        m.ventana(f, Hueco((x0 + x1) / 2, 5.0, x1 - x0, 1.34, prof=.14), "fija", "#2b2925", marco=.06, cortina=("lamas", .9))
        m.ventana(f, Hueco((x0 + x1) / 2, 6.34, x1 - x0, .46, prof=.14), "fija", "#2b2925", paneles=(nx, 1), marco=.06, cortina=("nada", 0))
    ventana(f, sola.a, sola.b, sola.w, sola.h, "o", var=1, c=-.14)
    for h in arriba:
        ventana(f, h.a, h.b, h.w, h.h, "o", c=-.12)
        dintel_piedra(m, f, h)
        m.cornisa(f, h.a - .68, h.a + .68, h.b + h.h + .25, CORNISA, .2, .18, PINT, "#4b4640")
        for x in (h.a - .84, h.a + .53):
            m.caja(f, x, x + .31, h.b, h.b + h.h, .01, .05, PINT, "#24282a")
            with m.en(0):
                for y in np.arange(h.b + .08, h.b + h.h - .06, .075):
                    m.caja(f, x + .04, x + .27, y, y + .035, .05, .066, PINT, "#303436")
    m.recercado(f, Hueco(2.35, 5.0, 2.9, 1.80), .11, .05, ARQUITRABE, PINT, "#3a3631")
    m.cornisa(f, .75, 3.95, 7.05, CORNISA, .2, .22, PINT, "#4b4640")
    # puerta en arco
    m.puerta(f, puerta, 1, "#3b2f26", "c_madera", paneles=((.08, .44, 0), (.52, .94, 1)))
    with m.en(0, 1):
        q = puerta.arco(18)
        P = f.p(q[:, 0], q[:, 1], .02)
        m.barras(P[:-1], P[1:], .2, LAD, "#7a4a3e")
    for h in abanico:
        fan(m, f, h.a, h.b, .5, -.1)
    m.escaparate(f, escap, "#211f1c", PINT, lunas=2, zocalo=.45, slot_zocalo=PINT, color_zocalo="#2a2724", cortina=("visillo", .35))
    # tejadillo sobre columnas, con su frontal (el texto, tapado por el árbol: sin rótulo)
    m.caja(f, -.05, 3.35, 3.05, 3.20, 0, 1.0, PINT, "#4b4640", sin=("atras",))
    m.cuad([f.p([-.08, 3.38, 3.38, -.08], [3.20, 3.20, 3.68, 3.68], [1.08, 1.08, .02, .02])], "c_pizarra", "#5a5650", marco=f)
    for a in (-.08, 3.38):
        X = f.p([a] * 3, [3.20, 3.20, 3.68], [.02, 1.08, .02])
        m.tri([X, X[::-1]], PINT, "#4b4640", marco=f)
    m.caja(f, -.08, 3.38, 3.16, 3.24, 1.0, 1.10, PINT, "#8b867b")
    for a in (.05, 3.22):
        m.torno(tuple(f.p(a, -.1, .93)), [(.09, 0), (.07, .2), (.055, 3.0), (.09, 3.1), (.09, 3.16)], PINT, "#2b2a27", n=10, marco=f)
    # rótulo BEER, en la esquina
    m.caja(f, .02, 1.08, 3.78, 4.36, 0, .09, PINT, "#1c1b19")
    letras(m, f, .11, 3.92, "BEER", .29, "#e6e2d4", .09)
    m.caja(f, 1.10, 1.50, 3.78, 4.30, 0, .08, PINT, "#d2cdbd")
    parches(m, f, 0, l, 4.4, 9.8, LAD_N, 60, H)
    cornisa_ladrillo(m, f, l, 10.9, LAD_N)
    resto(m, 1232, f.n, f.o[2], 10.9, "#4e3631", 3, tipo="o")
    cubierta(m, ED[1232]["p"], f.o[2] + 10.65)
    chimenea(m, f, 4.8, -2.4, 10.65, 1.4, .8, .6, LAD_N, 2)
    antena(m, f, 2.0, -2.0, 10.65, 2.6)


def casa_21a():
    m = pz.malla("north_sq_21a")
    f = marco_de_frente((105.05, -512.22), (110.29, -516.85))
    l = 6.99
    puerta = Hueco(1.6, .45, 1.12, 3.4, prof=.6)
    tienda = Hueco(3.95, .75, .9, 3.1, prof=.22)
    escap = Hueco(5.68, 1.42, 2.3, 2.35, prof=.18)
    sotano = [Hueco(3.95, .08, .9, .5, prof=.2), Hueco(6.1, .15, 1.1, .8, prof=.2)]
    alt = [Hueco(a, b, w, h, prof=.14) for a, w in ((3.75, 1.02), (6.3, 1.1)) for b, h in ((5.65, 2.0), (8.75, 1.75), (11.55, 1.55))]
    H = [puerta, tienda, escap, sotano[1]] + alt
    m.muro(f, 0, l, -1.2, 14.0, H, LAD, LAD_N, orla=.1)
    for h in alt:
        ventana(f, h.a, h.b, h.w, h.h, "c", c=-.14)
        dintel_piedra(m, f, h)
    # mirador poligonal de madera con tableros
    caras, planta = m.mirador(f, .05, 2.55, .62, .5)
    for g, w in caras:
        hs = [Hueco(w / 2, b, max(.3, w - .24), h, prof=.07) for b, h in ((5.55, 1.85), (8.65, 1.75), (11.55, 1.55))]
        m.muro(g, 0, w, 4.4, 13.55, hs, PINT, "#77706a", orla=.05)
        for h in hs:
            ventana(g, h.a, h.b, h.w, h.h, "c", var=1 if w > 1 else 0, c=-.07)
        for b0, b1 in ((4.55, 5.35), (7.65, 8.45), (10.65, 11.35), (13.2, 13.45)):
            if b1 - b0 > .3:
                m.cajas(g, [(.09, w - .09, b0, b0 + .05, 0, .025), (.09, w - .09, b1 - .05, b1, 0, .025), (.09, .14, b0, b1, 0, .025), (w - .14, w - .09, b0, b1, 0, .025)], PINT, "#8a827a")
        for b in (4.4, 5.43, 7.5, 8.53, 10.5, 11.43, 13.55):
            m.moldura(g, 0, w, b, IMPOSTA, .09, .13, PINT, "#6a645f")
        m.cornisa(g, 0, w, 13.55, CORNISA, .2, .3, PINT, "#625c57")
    m.tapa(f, planta, 4.4, PINT, "#57524e", abajo=True)
    m.tapa(f, planta, 13.86, "c_cubierta")
    # puerta con dintel de piedra y escalinata
    m.puerta(f, puerta, 1, "#2a201c", "c_madera", paneles=((.07, .36, 0), (.42, .60, 0), (.66, .93, 0)), montante=.42, color_marco="#2e2a26", slot_marco=PINT)
    m.caja(f, .9, 2.3, 3.85, 4.15, 0, .07, PIEDRA, "#9a9488", bisel=.015)
    m.escalones(f, 1.04, 2.16, -.1, .45, .28, "c_granito", "#8a857c", c0=-.55)
    # tienda: puerta, escaparate y faja de rótulo lisa
    m.puerta(f, tienda, 1, "#35302a", "c_madera", paneles=((.08, .3, 0), (.36, .92, 1)), montante=.45)
    m.escaparate(f, escap, "#25221e", PINT, lunas=1, zocalo=0, montante=0, marco=.09, cortina=("nada", 0))
    with m.en(0):
        for x in (4.95, 6.35):
            m.barras(f.p(x, 1.5, -.16), f.p(x, 3.7, -.16), .03, "c_acero", "#c9c5b8")
        for y in (1.95, 2.55, 3.1):
            m.caja(f, 5.9, 6.75, y, y + .05, -.5, -.22, "c_madera", "#4c3a2a")
            for x in np.arange(5.95, 6.7, .2):
                m.caja(f, x, x + .12, y + .05, y + .05 + az.uniform(.12, .3), -.4, -.28, PINT, varia("#8a7a66", .3, az))
    m.caja(f, 2.85, 6.95, 4.12, 4.78, 0, .08, PINT, "#45403a")
    m.cornisa(f, 2.85, 6.95, 4.78, CORNISA, .16, .2, PINT, "#575049")
    for h in sotano:
        rejas(m, f, h)
    m.caja(f, 6.72, 6.95, 2.2, 2.75, 0, .16, "c_acero", "#aaa79d")                                # caja de contadores
    cable(m, f, [(6.85, 8.6, .03), (6.83, 4.9, .1), (6.8, 3.0, .12), (6.6, 2.55, .12), (6.84, 2.7, .1)], .03)
    cable(m, f, [(2.7, 5.1, .03), (6.9, 5.0, .05)], .025)
    parches(m, f, 2.8, l, 5.0, 12.9, LAD_N, 45, H)
    cornisa_ladrillo(m, f, l, 13.6, LAD_N)
    m.cornisa(f, 2.7, l, 13.6, CORNISA, .45, .45, PINT, "#3a302a", mensula=.6)
    resto(m, 1234, f.n, f.o[2], 14.0, "#4e3631", 4)
    cubierta(m, ED[1234]["p"], f.o[2] + 13.75)
    chimenea(m, f, 5.0, -2.5, 13.75, 1.4, .9, .6, LAD_N, 3)


def casa_moon():
    """2-4 Moon Street: fuera de la foto C; por el tipo de sus vecinas (supuesto)."""
    m = pz.malla("moon_2")
    f = marco_de_frente((110.7, -516.36), (115.94, -520.8))
    l = 6.87
    alt = [Hueco(a, b, 1.0, h, prof=.13) for a in (1.25, 3.45, 5.65) for b, h in ((5.3, 1.9), (8.4, 1.8), (11.3, 1.65))]
    bajos = [Hueco(3.45, 1.4, 2.4, 2.2, prof=.18), Hueco(5.9, .5, 1.0, 3.0, prof=.25), Hueco(1.05, .5, 1.0, 3.0, prof=.25)]
    for h in alt:
        if abs(h.b - 8.4) < .1:
            h.flecha = .2
    m.muro(f, 0, l, -1.2, 15.0, alt + bajos, LAD, "#523a33", orla=.1)
    for h in alt:
        ventana(f, h.a, h.b, h.w, h.h - h.flecha, "c", c=-.13)
        if h.flecha:
            m.plano(f, h.a - h.w / 2, h.a + h.w / 2, h.b + h.h - h.flecha, h.b + h.h, -.13, PINT, "#35312d")
            with m.en(0, 1):
                q = h.arco(14)
                P = f.p(q[:, 0], q[:, 1] + .09, .02)
                m.barras(P[:-1], P[1:], .18, PIEDRA, "#6d645a")
            alfeizar_lad(m, f, h, "#523a33")
        else:
            dintel_piedra(m, f, h)
    m.escaparate(f, bajos[0], "#2b2b26", PINT, lunas=2, zocalo=.4, slot_zocalo=PINT, color_zocalo="#35342e", cortina=("visillo", .5))
    for h in bajos[1:]:
        m.puerta(f, h, 1, "#332a22", "c_madera", montante=.45)
        m.escalones(f, h.a - .6, h.a + .6, -.1, .5, .28, "c_granito", "#8a857c", c0=-.2)
    m.caja(f, .2, l - .2, 3.8, 4.4, 0, .07, PINT, "#4a4840")
    cornisa_ladrillo(m, f, l, 15.0, "#523a33")
    m.escalera_incendios(f, 2.3, 5.9, [5.1, 8.2, 11.1])
    resto(m, 1235, f.n, f.o[2], 15.0, "#513832", 4)
    cubierta(m, ED[1235]["p"], f.o[2] + 14.75)


# ============================================================ lado oeste-noroeste: la casa de los miradores curvos de cobre (5-7)

COBRE, COBRE2, RELIEVE, OCRE = "#384a43", "#45594f", "#5a7265", "#87704a"
LAD_VIVO = "#b3583f"


class Curva:
    """Planta curva de un mirador: punto(t, b, sale) con t de 0 a 1 de izquierda a derecha."""

    def __init__(self, f, a0, a1, c0, sale):
        w = a1 - a0
        self.f, self.am, self.c0, self.sale = f, (a0 + a1) / 2, c0, sale
        self.r = ((w / 2) ** 2 + sale ** 2) / (2 * sale)
        self.t0 = math.asin(min(1, w / 2 / self.r))
        self.largo = 2 * self.t0 * self.r

    def ac(self, t, fuera=0.0):
        th = (np.asarray(t, float) * 2 - 1) * self.t0
        r = self.r + fuera
        return self.am + r * np.sin(th), r * np.cos(th) - (self.r - self.sale) + self.c0

    def p(self, t, b, fuera=0.0):
        a, c = self.ac(t, fuera)
        return self.f.p(a, b, c)

    def camino(self, n=18, fuera=0.0):
        return [tuple(float(v) for v in self.ac(t, fuera)) for t in np.linspace(0, 1, n)]

    def tramo(self, t0, t1):
        P, Q = self.p(t0, 0), self.p(t1, 0)
        return Marco(P, Q - P), float(np.linalg.norm(Q - P))

    def tubo(self, m, ts, bs, grueso, color, fuera=.025):
        P = self.p(np.asarray(ts), np.asarray(bs), fuera + .02)
        g = np.broadcast_to(np.asarray(grueso, float), (len(P),)) * 1.35
        m.barras(P[:-1], P[1:], (g[1:] + g[:-1]) / 2, PINT, color, lados=6)

    def hoja(self, m, t, b, ang, largo, color=None):
        """Hoja carnosa en relieve: rombo con el nervio levantado."""
        u = 1.0 / self.largo
        c, s_ = math.cos(ang), math.sin(ang)
        q = [(0, 0), (largo * .5, largo * .28), (largo, 0), (largo * .5, -largo * .28)]
        V = [self.p(t + (x * c - y * s_) * u, b + x * s_ + y * c, .02) for x, y in q]
        nervio = self.p(t + largo * .5 * c * u, b + largo * .5 * s_, .02 + largo * .45)
        for i in range(4):
            m.tri([[V[i], V[(i + 1) % 4], nervio]], PINT, color or RELIEVE, marco=self.f)

    def bola(self, m, t, b, radio, fuera=.04, n=8):
        c = self.p(t, b - radio, fuera)
        m.torno(tuple(c), [(0, 0), (radio * .7, radio * .3), (radio, radio), (radio * .7, radio * 1.7), (0, radio * 2)], PINT, RELIEVE, n=n, marco=self.f)


def guirnaldas(m, cv, b0, alto):
    """Tres guirnaldas colgantes con nudos y cintas."""
    u = 1.0 / cv.largo
    nudos = [.07, .36, .64, .93]
    for t0, t1 in zip(nudos[:-1], nudos[1:]):
        k = np.linspace(0, 1, 13)
        ts = t0 + (t1 - t0) * k
        bs = b0 + alto * .78 - alto * .46 * np.sin(np.pi * k)
        cv.tubo(m, ts, bs, .05 + .09 * np.sin(np.pi * k), RELIEVE)
        for i in range(1, 12):                                       # hojas y frutos
            for d in (-.055, .055):
                cv.hoja(m, ts[i], bs[i], math.copysign(math.pi / 2, d) - .7, .11 + .07 * math.sin(math.pi * k[i]))
                cv.hoja(m, ts[i], bs[i], math.copysign(math.pi / 2, d) + .5, .08 + .05 * math.sin(math.pi * k[i]))
    for t in nudos:
        cv.bola(m, t, b0 + alto * .80, .075)
        for d in (-1, 1):                                            # cintas que caen
            k = np.linspace(0, 1, 7)
            cv.tubo(m, t + d * (.03 + .05 * k + .03 * np.sin(k * 6)) * u, b0 + alto * (.78 - .66 * k), .035 - .022 * k, RELIEVE)


def roleos(m, cv, b0, alto):
    """Roleos vegetales a los dos lados de un escudo."""
    u = 1.0 / cv.largo
    yc = b0 + alto * .5
    for d in (-1, 1):
        for x, y, r, giro, sig in ((.45, .02, .27, 0.0, 1), (.98, -.03, .24, math.pi, -1), (1.40, .03, .16, 0.0, 1)):
            if x * u > .47:
                continue
            k = np.linspace(0, 1, 26)
            th = giro + sig * k * 3.6 * math.pi / 1.3
            rr = r * (1 - .82 * k)
            cv.tubo(m, .5 + d * (x + rr * np.cos(th)) * u, yc + y + rr * np.sin(th), .07 - .045 * k, RELIEVE)
            for i in range(2, 16, 3):                                # hojas que salen del tallo
                a_ = th[i] - .5 * sig
                ang = a_ if d > 0 else math.pi - a_
                cv.hoja(m, .5 + d * (x + rr[i] * math.cos(th[i])) * u, yc + y + rr[i] * math.sin(th[i]), ang, .17)
                cv.hoja(m, .5 + d * (x + rr[i] * math.cos(th[i])) * u, yc + y + rr[i] * math.sin(th[i]), ang + .9 * d, .11)
        k = np.linspace(0, 1, 9)
        cv.tubo(m, .5 + d * (.16 + .34 * k) * u, yc - .17 + .08 * np.sin(k * math.pi), .05, RELIEVE)
    ang = np.linspace(0, 2 * math.pi, 17)
    ex, ey = .15 * np.sin(ang), .23 * np.cos(ang) * np.where(np.cos(ang) < 0, 1.1, .9)
    V = cv.p(.5 + ex * u, yc + ey, .06)
    centro = cv.p(.5, yc, .11)
    for i in range(16):
        m.tri([[V[i], centro, V[i + 1]]], PINT, COBRE2, marco=cv.f)
    cv.tubo(m, .5 + ex * 1.12 * u, yc + ey * 1.12, .045, RELIEVE, .06)
    cv.bola(m, .5, yc + .33, .05, .07)


def mirador_curvo(m, f, a0, a1, c0):
    cv = Curva(f, a0, a1, c0, .95)
    pisos = [(5.45, 2.05), (8.75, 2.05), (12.05, 2.0), (15.35, 1.85)]
    q = [0, .085, .305, .39, .61, .695, .915, 1]                   # machón, ventana, machón, ventana, machón, ventana, machón
    for k, (t0, t1) in enumerate(zip(q[:-1], q[1:])):
        g, gw = cv.tramo(t0, t1)
        hay = k % 2 == 1
        hs = [Hueco(gw / 2, b, gw - .04, h, prof=.09) for b, h in pisos] if hay else []
        m.muro(g, 0, gw, 4.55, 18.35, hs, PINT, COBRE, orla=0)
        for h in hs:
            z = -.09
            with m.en(0, 1):
                m.ventana(g, h, "guillotina", "#d9d5c6", paneles=(3, 2), paneles_abajo=(1, 1), marco=.045, hoja=.035)
            with m.en(2):
                m.plano(g, h.a - h.w / 2, h.a + h.w / 2, h.b, h.b + h.h, z, "c_negro", "#20242a")
    for b, h in pisos:                                               # molduras corridas que siguen la curva
        for y, v, al in ((b - .20, .10, .18), (b + h, .09, .14)):
            m.moldura(f, 0, 1, y, IMPOSTA, v, al, PINT, COBRE2, camino=cv.camino())
    # primer piso: pilastras con capitel en los machones
    for t in (.04, .345, .655, .96):
        g, gw = cv.tramo(t - .035, t + .035)
        m.pilastra(g, 0, gw, 5.25, 7.55, .06, PINT, COBRE2, basa=.2, capitel=.22)
    # frisos, de arriba abajo: guirnaldas, roleos, guirnaldas, roleos
    with m.en(0):
        for i, (b, h) in enumerate(pisos):
            alto_f = (pisos[i + 1][0] - .2 if i < 3 else 18.33) - (b + h + .14)
            (roleos if i % 2 == 0 else guirnaldas)(m, cv, b + h + .14, alto_f)
    with m.en(1):
        for i, (b, h) in enumerate(pisos):
            cv.tubo(m, np.linspace(.08, .92, 9), b + h + .55 + .15 * np.sin(np.linspace(0, 3 * math.pi, 9)), .12, RELIEVE)
    # faldón curvo ocre con paneles verdes y un aro en el centro, y la panza de remate
    perfil = [(3.72, .45), (3.90, .70), (4.12, .88), (4.40, .99), (4.95, 1.0), (5.20, 1.04)]
    for (b0, f0), (b1, f1) in zip(perfil[:-1], perfil[1:]):
        for t0, t1 in zip(np.linspace(0, 1, 15)[:-1], np.linspace(0, 1, 15)[1:]):
            P = []
            for t, b, fz in ((t0, b0, f0), (t1, b0, f0), (t1, b1, f1), (t0, b1, f1)):
                a, c = cv.ac(t)
                P.append(f.p(a, b, c0 + (c - c0) * fz + .001))
            m.cuad([P], PINT, OCRE, marco=f)
    m.tapa(f, [(a, c0 + (c - c0) * .45) for a, c in cv.camino(12)], 3.72, PINT, COBRE, abajo=True)
    for y, v in ((5.17, .12), (4.36, .08), (3.72, .06)):
        fz = 1.04 if y > 5 else (.99 if y > 4 else .45)
        m.moldura(f, 0, 1, y, IMPOSTA, v, .14, PINT, COBRE2, camino=[(a, c0 + (c - c0) * fz) for a, c in cv.camino()])
    with m.en(0, 1):
        for t0, t1 in ((.05, .27), (.73, .95)):                      # paneles verdes: cuerpo liso con su cerco
            ts = np.linspace(t0, t1, 6)
            for y0, y1, fuera in ((4.52, 5.04, .03), (4.61, 4.95, .06)):
                for u0, u1 in zip(ts[:-1], ts[1:]):
                    m.cuad([[cv.p(u0, y0, fuera), cv.p(u1, y0, fuera), cv.p(u1, y1, fuera), cv.p(u0, y1, fuera)]], PINT, COBRE2 if fuera < .05 else COBRE, marco=f)
        for t, r in ((.5, .30), (.355, .14), (.645, .14)):           # medallones redondos abombados
            ang = np.linspace(0, 2 * math.pi, 21)
            borde = cv.p(t + r * np.sin(ang) / cv.largo, 4.78 + r * np.cos(ang), .035)
            medio = cv.p(t + .62 * r * np.sin(ang) / cv.largo, 4.78 + .62 * r * np.cos(ang), .10)
            centro = cv.p(t, 4.78, .14)
            for i in range(20):
                m.cuad([[borde[i], borde[i + 1], medio[i + 1], medio[i]][::-1]], PINT, COBRE2, marco=f)
                m.tri([[medio[i + 1], medio[i], centro]], PINT, RELIEVE, marco=f)
    # manchas pardas y churretes del cobre
    with m.en(0, 1):
        for _ in range(150):
            t, b = az.uniform(.02, .98), az.uniform(4.6, 18.2)
            largo = az.uniform(.15, .8)
            if any(b0 - .15 < b < b0 + h + .1 or b0 - .15 < b - largo < b0 + h + .1 for b0, h in pisos) and (.07 < t < .32 or .38 < t < .62 or .68 < t < .93):
                continue
            w = az.uniform(.008, .03) / cv.largo * 2
            m.cuad([[cv.p(t - w * .4, b - largo, .006), cv.p(t + w * .4, b - largo, .006), cv.p(t + w, b, .006), cv.p(t - w, b, .006)]], PINT, varia(["#4a3f30", "#2b3732", "#667a6c"][int(az.integers(0, 3))], .08, az), marco=f)
    m.tapa(f, cv.camino(), 18.35, "c_cubierta")
    return cv


def casa_curvas():
    m = pz.malla("north_sq_5")
    P0, P1 = np.array([87.3, -521.7]), np.array([91.85, -508.65])
    f = marco_de_frente(P0, P1)
    l = float(np.linalg.norm(P1 - P0))
    c0 = -.35                                                        # el paño, como en la huella
    bahias = [(.45, 3.70), (6.00, 9.10), (9.75, 12.75)]             # los tres salientes de la huella
    pisos = [(5.45, 2.05), (8.75, 2.05), (12.05, 2.0), (15.35, 1.85)]
    g = f.mueve(0, 0, c0)
    medio = [Hueco(4.85, b, 1.05, h, prof=.14) for b, h in pisos]
    tiendas = [(.45, 2.55), (2.85, 4.0), (4.25, 5.5), (5.75, 6.35), (7.2, 9.4), (9.6, 11.9), (12.15, 13.4)]
    bajos = [Hueco((x0 + x1) / 2, .02, x1 - x0, 3.35, prof=.5) for x0, x1 in tiendas]
    m.muro(g, 0, l, -1.2, 18.6, medio + bajos, LAD, LAD_VIVO, orla=.1)
    for h in bajos:                                                  # trastienda: la casa no se ve hueca ni se cuela la luz
        m.plano(g, h.a - h.w / 2 - .08, h.a + h.w / 2 + .08, -.2, 3.45, -.5, PINT, "#2a2520")
    for h in medio:
        ventana(g, h.a, h.b, h.w, h.h, "c", c=-.14)
        for y in (h.b - .14, h.b + h.h):                             # dintel y salmeres de piedra parda
            m.caja(g, h.a - h.w / 2 - .12, h.a + h.w / 2 + .12, y, y + (.14 if y < h.b else .24), 0, .06, PIEDRA, "#8c6e55", bisel=.012)
        with m.en(0, 1):
            for x in (h.a - h.w / 2 - .2, h.a + h.w / 2 + .03):
                m.caja(g, x, x + .17, h.b + h.h - .06, h.b + h.h + .24, 0, .075, PIEDRA, "#9a7a5e", bisel=.01)
    curvas = [mirador_curvo(m, f, a0, a1, c0) for a0, a1 in bahias]
    # cornisa del tejado siguiendo la curva de los tres miradores
    camino = [(0.0, c0)]
    for cv in curvas:
        camino += cv.camino(14)
    camino.append((l, c0))
    m.moldura(f, 0, l, 18.33, CORNISA, .42, .62, PINT, COBRE2, camino=camino)
    with m.en(0):
        for cv in curvas:
            for t in np.linspace(.03, .97, 22):
                cv.tubo(m, [t, t], [18.42, 18.55], .06, RELIEVE, .14)
    m.muro(g, 0, l, 18.6, 19.0, (), LAD, LAD_VIVO)
    m.moldura(g, 0, l, 19.0, ALBARDILLA, .1, .12, "c_hormigon", "#7d766c")
    # escalera de incendios: cuatro rellanos de mirador a mirador y tramos en el mismo sentido
    e0, e1, cc, vuelo = 2.35, 7.35, .68, .72
    rellanos = [b - .12 for b, h in pisos]
    for i, b in enumerate(rellanos):
        m.escalera_incendios(f, e0, e1, [b], vuelo=vuelo, c=cc, baranda=1.0, suelta=False)
        with m.en(0):
            for x in np.arange(e0 + .05, e1 - .2, .34):              # rombos de la barandilla
                q = f.p([x + .17, x + .34, x + .17, x, x + .17], [b + .30, b + .52, b + .74, b + .52, b + .30], cc + vuelo - .005)
                m.barras(q[:-1], q[1:], .014, HIERRO, NEGRO)
        if i < 3:
            y1 = rellanos[i + 1]
            for z in (cc + .2, cc + .62):
                m.barras(f.p(3.3, b, z), f.p(6.2, y1, z), .06, HIERRO, NEGRO)
                m.barras(f.p(3.3, b + .9, z), f.p(6.2, y1 + .9, z), .025, HIERRO, NEGRO)
            with m.en(0):
                t = np.linspace(.04, .97, 14)
                m.barras(f.p(3.3 + 2.9 * t, b + (y1 - b) * t, cc + .2), f.p(3.3 + 2.9 * t, b + (y1 - b) * t, cc + .62), .05, HIERRO, NEGRO)
    with m.en(0, 1):
        for x in (3.0, 3.4):
            m.barras(f.p(x, rellanos[0] + .9, cc + .35), f.p(x, rellanos[0] - 1.5, cc + .35), .035, HIERRO, NEGRO)
        for y in np.arange(rellanos[0] - 1.4, rellanos[0], .3):
            m.barras(f.p(3.0, y, cc + .35), f.p(3.4, y, cc + .35), .02, HIERRO, NEGRO)
    # bajo (foto C): pilares, montante de cristales pequeños, visillos a media altura y rótulos
    osc = "#2d2a27"
    for h in bajos:
        x0, x1 = h.a - h.w / 2, h.a + h.w / 2
        if abs(x0 - 4.25) < .01:                                     # portal de madera entre el primer y el segundo mirador
            m.puerta(g, Hueco(h.a, .02, h.w, 2.9, prof=.3), 2, "#6a3f24", "c_madera", paneles=((.07, .36, 0), (.42, .93, 1)), montante=.55, color_marco="#5a3620")
        elif h.w < 1.3:
            m.puerta(g, Hueco(h.a, .02, h.w, 2.9, prof=.3), 1, "#2b251f", "c_madera", paneles=((.08, .34, 0), (.42, .93, 1)), montante=.55)
        else:
            z = -.18
            m.caja(g, x0, x1, .02, .55, z - .1, z + .02, PINT, osc)
            m.cristal(g, x0 + .04, x1 - .04, .60, 2.50, z - .03, (x0, x1, .6, 2.5), "c_escaparate", ("nada", 0))
            m.cajas(g, [(x0, x0 + .06, .55, 2.55, z - .06, z), (x1 - .06, x1, .55, 2.55, z - .06, z), (x0, x1, .55, .61, z - .06, z + .03), (h.a - .025, h.a + .025, .6, 2.5, z - .05, z - .01)], PINT, "#4a4540")
            with m.en(0):
                for x in np.arange(x0 + .1, x1 - .1, .17):
                    m.caja(g, x, x + .13, 2.15 + .06 * math.sin(x * 9), 2.48, z - .05, z - .035, PINT, "#cfc9ba")
                for x in np.arange(x0 + .2, x1 - .3, .34):
                    m.caja(g, x, x + .2, .62, .62 + az.uniform(.15, .45), z - .4, z - .12, PINT, varia("#8a7d6c", .3, az))
        with m.en(0, 1):                                             # montante de cristalitos
            for x in np.arange(x0 + .03, x1 - .2, .2):
                m.cristal(g, x, x + .17, 2.94 if h.w < 1.3 else 2.58, 3.33, -.1, (x0, x1, 2.55, 3.35), "c_ventana", ("nada", 0))
                m.cajas(g, [(x - .02, x + .005, 2.55, 3.35, -.12, -.06)], PINT, osc)
            m.cajas(g, [(x0, x1, 2.50, 2.58, -.14, -.03), (x0, x1, 3.31, 3.38, -.14, -.03)], PINT, osc)
    m.caja(g, 0, l, 3.36, 3.70, 0, .12, PINT, "#35312d")
    for x0, x1 in ((0, .45), (2.55, 2.85), (4.0, 4.25), (5.5, 5.75), (6.35, 7.2), (9.4, 9.6), (11.9, 12.15), (13.4, l)):
        m.caja(g, x0 + .02, x1 - .02, -.3, 3.36, 0, .14, "c_granito", "#8d8a84", bisel=.012)
        m.caja(g, x0, x1, 3.08, 3.36, 0, .19, "c_granito", "#9a968f", bisel=.012)
    m.caja(g, 0, l, -1.2, .14, -.05, .17, "c_granito", "#85827c", bisel=.012)
    m.moldura(g, 0, l, 3.70, IMPOSTA, .2, .14, PINT, OCRE)
    # rótulo que se lee en la foto C, bajo el tercer mirador
    m.caja(g, 9.90, 11.60, 2.66, 3.20, -.16, -.06, PINT, "#1f1d1b")
    letras(m, g, 10.02, 2.82, "CRISTY'S", .22, "#d8d2c0", -.06)
    resto_curvas(m, f)
    cubierta(m, ED[1227]["p"], f.o[2] + 18.4)


def resto_curvas(m, frente):
    """Fachada a la calle lateral: ventanas en arco con salmeres claros (notas de hoy); lo demás, ciego."""
    z0 = frente.o[2]
    for g, l in marcos_de(ED[1227]["p"], z0):
        if float(g.n @ frente.n) > .5 or dentro(g.p(l / 2, 0, .5)[:2], 1227) or l < 1.5:
            continue
        lateral = float(g.n[1]) > .3 and float(g.n[0]) > 0
        n = max(1, int(l // 2.3)) if lateral else 0
        hs = [Hueco(l * (i + .5) / n, b, .9, h + .1, flecha=.22, prof=.12) for b, h in [(1.2, 2.0)] + [(5.45, 2.0), (8.75, 2.0), (12.05, 1.95), (15.35, 1.8)] for i in range(n)]
        m.muro(g, 0, l, -1.5, 19.0, hs, LAD, LAD_VIVO, orla=.1)
        for h in hs:
            ventana(g, h.a, h.b, h.w, h.h - h.flecha, "c", c=-.12)
            m.plano(g, h.a - .45, h.a + .45, h.b + h.h - h.flecha, h.b + h.h, -.12, PINT, "#3c3833")
            with m.en(0, 1):
                q = h.arco(14)
                P = g.p(q[:, 0], q[:, 1] + .09, .015)
                m.barras(P[:-1], P[1:], .17, LAD, "#8a4232")
                for x in (h.a - h.w / 2 - .09, h.a + h.w / 2 + .09):
                    m.caja(g, x - .09, x + .09, h.b + h.h - .3, h.b + h.h - .05, 0, .05, PIEDRA, "#c9c0ac")
            alfeizar_lad(m, g, h, LAD_VIVO)
        m.cornisa(g, 0, l, 18.33, CORNISA, .42, .62, PINT, COBRE2)
        m.moldura(g, 0, l, 19.0, ALBARDILLA, .1, .12, "c_hormigon", "#7d766c")
        m.caja(g, 0, l, -1.2, .14, -.05, .1, "c_granito", "#85827c")
        if lateral:
            esquina = frente.p(13.8, 0, -.35)
            x_ = 0.0 if np.linalg.norm(g.p(0, 0, 0) - esquina) < np.linalg.norm(g.p(l, 0, 0) - esquina) else l
            with m.en(0, 1):
                for i, y in enumerate(np.arange(3.9, 18.0, .9)):
                    w_ = .42 if i % 2 else .28
                    x0 = x_ if x_ == 0 else x_ - w_
                    m.caja(g, x0, x0 + w_, y, y + .28, 0, .045, PIEDRA, "#c9c0ac", bisel=.012)


# ============================================================ detrás: Garden Court y las casas de North Street

def casa_detras(nombre, ident, alto, color, plantas, ciega=None, paramento=None):
    m = pz.malla(nombre)
    pol = ED[ident]["p"]
    p = np.asarray(pol, float)
    z = float(np.median(cota(p[:, 0], p[:, 1])))
    resto(m, ident, None, z, alto, color, plantas, ciega=ciega)
    for g, l in marcos_de(pol, z):
        if l < 1.0 or dentro(g.p(l / 2, 0, .5)[:2], ident):
            continue
        if paramento and ciega is not None and float(g.n[:2] @ ciega) > .6:
            # la medianera clara con pilastras y lamas que asoma sobre el 14 y el 16 (foto A)
            m.plano(g, 0, l, 6.0, alto, .02, "c_estuco_viejo", paramento)
            for x in np.arange(.3, l - .2, 1.7):
                m.caja(g, x, x + .22, 6.0, alto + .3, 0, .09, "c_estuco_viejo", "#b49a84")
            m.caja(g, 0, l, alto - 1.6, alto - 1.35, 0, .12, "c_estuco_viejo", "#b08270")
            with m.en(0, 1):
                for x in np.arange(1.0, l - 1.2, 3.4):
                    for y in np.arange(alto - 3.0, alto - 2.0, .14):
                        m.caja(g, x, x + .9, y, y + .06, .02, .08, PINT, "#4a4540")
        else:
            cornisa_ladrillo(m, g, l, alto, color)
    cubierta(m, pol, z + alto - .25)
    c = p.mean(0)
    chimenea(m, Marco((c[0], c[1], z), (1, 0)), 0, 0, alto - .3, 1.5, .9, .6, color, 3)


# ============================================================ montaje

casa_14()
casa_16()
casa_12()
casa_beer()
casa_21a()
casa_moon()
casa_curvas()
casa_detras("garden_court_2", 1231, 14.6, "#7d4538", 4)
hacia_plaza = np.array([-.62, .78])
casa_detras("north_st_212", 1320, 16.6, "#8a4b3a", 4, ciega=hacia_plaza, paramento="#c2a48c")
casa_detras("north_st_216", 1325, 14.8, "#7e4336", 4)
casa_detras("north_st_220", 1322, 16.1, "#874838", 4, ciega=hacia_plaza, paramento="#bfa089")
casa_detras("north_st_220b", 1324, 17.0, "#844537", 4, ciega=hacia_plaza, paramento="#c6a890")
fabrica_ventanas()
fabrica_aires()
pz.guardar(rayos=24)
