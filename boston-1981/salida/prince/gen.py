"""Prince Street (cruce con Salem y alrededores), Cooper y North Margin: casas a medida, 1981.

    python -X utf8 salida/prince/gen.py

Fotos en D:/dev/fotos-epoca/boston-1981/. Pruebas y supuestos en NOTAS.md.
"""
import json
import math
import sys
from pathlib import Path

import numpy as np
from matplotlib.path import Path as Camino
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, "D:/dev/boston-1981/blender")
sys.path.insert(0, "D:/dev/boston-1981/tools")
from kit import *          # noqa: E402,F401,F403
from cota import cota      # noqa: E402

R = Path("D:/dev/boston-1981")
D = R / "salida" / "prince"
ED = {e["id"]: e for e in json.loads((R / "datos/edificios.json").read_text(encoding="utf-8"))}
CAMINOS = {i: Camino(np.array(e["p"])) for i, e in ED.items()}
pz = Pieza("prince")
pz.dir = D / "_nuevo"
az = np.random.default_rng(1981)

LAD, PIEDRA, PINT, HIERRO = "c_ladrillo_rojo", "c_piedra", "c_pintura", "c_hierro"
BLANCO, CREMA, NEGRO, GRANITO = "#e6e2d6", "#cfc8b6", "#1b1c1c", "#a29c92"


# ============================================================ rótulos (atlas de textura)

ROTULOS = {}   # nombre: (fila, ancho útil en u)


def atlas():
    F = "C:/Windows/Fonts/"
    lista = [
        ("jerry", "Jerry's  GROCERY STORE", "arialbd.ttf", "#ecebe4", "#151515"),
        ("roma", "ROMA\nPHARMACY\n℞  Est. 1936", "times.ttf", "#eeece4", "#1a1a1a"),
        ("recetas", "PRESCRIPTIONS", "arialbd.ttf", "#23342c", "#e8e6da"),
        ("bova", "A. BOVA\n& SONS\nModern\nBAKERY\n24 HOUR SERVICE", "arialbd.ttf", "#eeebe0", "#1a1a1a"),
        ("cincotti", "CINCOTTI\nFUNERAL\nCHAPEL\nNO PARKING", "arialbd.ttf", "#e9e4d4", "#232323"),
    ]
    alto = 256
    im = Image.new("RGB", (1024, alto * len(lista)), "#808080")
    for i, (nombre, texto, fuente, fondo, tinta) in enumerate(lista):
        ancho = {"jerry": 1024, "recetas": 1024, "roma": 340, "bova": 200, "cincotti": 200}[nombre]
        real = int(alto * {"jerry": 7.5, "recetas": 10.0, "roma": .9, "bova": .48, "cincotti": .76}[nombre])
        lienzo = Image.new("RGB", (real, alto), fondo)
        d = ImageDraw.Draw(lienzo)
        t = 220
        while t > 8:
            f = ImageFont.truetype(F + fuente, t)
            caja = d.multiline_textbbox((0, 0), texto, font=f, spacing=t // 10, align="center")
            if caja[2] - caja[0] <= real * .92 and caja[3] - caja[1] <= alto * .86:
                break
            t -= 2
        d.multiline_text((real / 2, alto / 2), texto, font=f, fill=tinta, anchor="mm", spacing=t // 10, align="center")
        im.paste(lienzo.resize((ancho, alto)), (0, i * alto))
        ROTULOS[nombre] = (i, len(lista), ancho / 1024)
    (D / "tex").mkdir(parents=True, exist_ok=True)
    im.save(D / "tex" / "rotulos.png")
    pz.material("prince_rotulos", tipo="opaco", color="tex/rotulos.png", color_vertice=True, lado_m=1.0, media=[1.0, 1.0, 1.0])


def rotulo(m, f, a0, a1, b0, b1, nombre, c):
    i, n, u = ROTULOS[nombre]
    v0, v1 = 1 - (i + 1) / n, 1 - i / n
    UV = np.array([[[0, 1 - v0], [u, 1 - v0], [u, 1 - v1], [0, 1 - v1]]], float)
    UV = np.array([[[0, (i + 1) / n], [u, (i + 1) / n], [u, i / n], [0, i / n]]], float)
    m.plano(f, a0, a1, b0, b1, c, "prince_rotulos", None, UV=UV)


def bandera(m, f, a, b, ancho, alto, nombre):
    """Rótulo colgado, perpendicular a la fachada, legible por las dos caras."""
    with m.en(0, 1):
        g = f.mueve(a, b, .25, 90)
        h = f.mueve(a, b, .25 + ancho, -90)
        for marco in (g, h):
            rotulo(m, marco, 0, ancho, 0, alto, nombre, .035)
        m.caja(g, -.03, ancho + .03, -.03, alto + .03, -.03, .03, PINT, "#2a2a28", sin=())
        for y in (.05, alto - .05):
            m.barras(f.p(a, b + y, 0), f.p(a, b + y, .28), .035, HIERRO, NEGRO)


# ============================================================ ventanas repetidas

VENTANAS = {}


def ventana(f, a, b, w, h, tipo="c", c=-.11):
    var = int(az.integers(0, 5))
    k = (tipo, round(w, 2), round(h, 2), var)
    VENTANAS.setdefault(k, []).append([*f.p(a, b, c), math.degrees(math.atan2(f.u[1], f.u[0])), 1])


def fabrica_ventanas():
    cortinas = [("visillo", .85), ("lamas", .65), ("estor", .45), ("cortinas", .35), ("nada", 0)]
    colores = {"c": ("#e4e0d4", (1, 1)), "d": ("#d9d5c8", (2, 1)), "o": ("#33302b", (1, 1)), "g": ("#6c7266", (1, 1)), "r": ("#6e3b38", (2, 2)), "s": ("#dedacc", (3, 2))}
    for (tipo, w, h, var), inst in VENTANAS.items():
        m = pz.malla(f"prince_ven_{tipo}_{int(w * 100)}x{int(h * 100)}_{var}", inst, colision="no", pantallas=(1.0, .12, .04))
        color, paneles = colores[tipo]
        m.ventana(Marco((0, 0, 0), (1, 0)), Hueco(0, 0, w, h, prof=0.0), "guillotina", color, paneles=paneles, marco=.065, hoja=.045, cortina=cortinas[var])


# ============================================================ piezas de fachada

def centros(l, paso, margen=.35):
    if l < 1.45:
        return []
    n = max(1, int((l - 2 * margen) / paso + .35))
    return [margen + (l - 2 * margen) * (i + .5) / n for i in range(n)]


def vano(m, g, h, col, tipo, remate, sillar=CREMA):
    ventana(g, h.a, h.b, h.w, h.h, tipo)
    a0, a1, t = h.a - h.w / 2, h.a + h.w / 2, h.b + h.h
    if remate == "piedra":                                    # dintel y alféizar de piedra clara
        m.caja(g, a0 - .12, a1 + .12, t, t + .24, 0, .05, PIEDRA, sillar, bisel=.01)
        m.caja(g, a0 - .09, a1 + .09, h.b - .12, h.b, 0, .08, PIEDRA, sillar, bisel=.01)
    elif remate == "clave":                                   # dintel con orejas y clave que sube
        m.caja(g, a0 - .14, a1 + .14, t, t + .22, 0, .055, PIEDRA, sillar, bisel=.01)
        m.caja(g, h.a - .09, h.a + .09, t, t + .34, 0, .085, PIEDRA, sillar, bisel=.01)
        m.caja(g, a0 - .09, a1 + .09, h.b - .12, h.b, 0, .08, PIEDRA, sillar, bisel=.01)
    else:                                                     # sardinel de ladrillo
        with m.en(0):
            n = max(1, int((h.w + .2) / .08))
            p = (h.w + .2) / n
            for i in range(n):
                m.caja(g, a0 - .1 + i * p + .005, a0 - .1 + (i + 1) * p - .005, t, t + .22, 0, .014, LAD, varia(col, .12, az))
        with m.en(1, 2):
            m.caja(g, a0 - .1, a1 + .1, t, t + .22, 0, .012, LAD, col)
        m.caja(g, a0 - .08, a1 + .08, h.b - .1, h.b, 0, .07, PIEDRA, "#8f887c", bisel=.008)


def manchas_muro(m, g, l, b0, b1, col, huecos, n):
    with m.en(0):
        for _ in range(int(n)):
            w, alto = float(az.choice([.11, .22, .33, .45])), .066 * int(az.integers(1, 3))
            if l < w + .2:
                return
            a, b = float(az.uniform(.05, l - w - .05)), b0 + .066 * int(az.integers(0, int((b1 - b0) / .066) - 3))
            if any(a + w > x.a - x.w / 2 - .18 and a < x.a + x.w / 2 + .18 and b + alto > x.b - .15 and b < x.b + x.h + .4 for x in huecos):
                continue
            m.plano(g, a, a + w, b, b + alto, .003, LAD, varia(col, .16, az))


def cornisa(m, g, l, alto, clase, color):
    if clase == "ladrillo":
        for j, s in enumerate((.04, .08, .13)):
            m.caja(g, 0, l, alto - .45 + j * .13, alto - .32 + j * .13, 0, s, LAD, varia(color or "#8a4a3a", .07, az))
        with m.en(0):
            m.dentellones(g, .03, l - .03, alto - .55, .11, .09, .07, LAD, color)
        m.moldura(g, 0, l, alto - .06, ALBARDILLA, .18, .14, "c_hormigon", "#6e6860")
    else:                                                     # cornisa volada de madera o chapa, con ménsulas
        m.cornisa(g, 0, l, alto - .62, CORNISA, .48, .62, PINT, color)
        with m.en(0):
            m.mensulas(g, .1, l - .1, alto - .46, .62, .26, .30, PINT, color)
            m.dentellones(g, .03, l - .03, alto - .72, .08, .09, .06, PINT, color)


def mirador(m, g, a0, a1, b0, b1, pisos, vuelo, chaflan, color, tipo="c", h_ven=1.6, coronas=False, repisa=True):
    """Mirador de madera o chapa de a0 a a1 entre b0 y b1; pisos = cotas de los alféizares."""
    pl = [(a0, 0.0), (a0 + chaflan, vuelo), (a1 - chaflan, vuelo), (a1, 0.0)]
    P = [g.p(a, 0, c) for a, c in pl]
    caras = [(Marco(p, q - p), float(np.linalg.norm(q - p))) for p, q in zip(P[:-1], P[1:])]
    for k, (f, l) in enumerate(caras):
        dos = k == 1 and l > 1.9
        cs = [l * .27, l * .73] if dos else [l / 2]
        w = min(l * .42 if dos else l - .2, 1.0)
        hs = [Hueco(x, b, w, h_ven, prof=.09) for b in pisos for x in cs] if w > .3 else []
        m.muro(f, 0, l, b0, b1, hs, PINT, color, orla=.04)
        for h in hs:
            ventana(f, h.a, h.b, h.w, h.h, tipo, -.09)
        for b in pisos:
            for y, vu in ((b - .13, .09), (b + h_ven + .06, .11)):
                m.moldura(f, 0, l, y, IMPOSTA, vu, .12, PINT, color)
            with m.en(0):
                n = max(1, int(l / .8))
                for i in range(n):                            # paneles del antepecho
                    x0, x1 = .1 + (l - .2) * i / n + .03, .1 + (l - .2) * (i + 1) / n - .03
                    if x1 - x0 > .15 and b - .75 > b0:
                        m.aro(f, x0, x1, b - .72, b - .24, .045, .03, 0, PINT, varia(color, .08, az))
            if coronas and k == 1 and b > pisos[0]:
                with m.en(0, 1):
                    for x in (l * .2, l * .5, l * .8):
                        t = np.linspace(0, 2 * math.pi, 15)
                        q = f.p(x + .17 * np.cos(t), b - .48 + .17 * np.sin(t), .04)
                        m.barras(q[:-1], q[1:], .06, PINT, varia(color, .12, az))
        m.cornisa(f, 0, l, b1 - .34, CORNISA, .26, .36, PINT, color)
    for b, sale in ((b0, False), (b1, True)):
        T = [g.p(a, b, c + (.04 if sale and c else 0)) for a, c in pl]
        X = np.array([[T[0], T[1], T[2]], [T[0], T[2], T[3]]])
        arriba = np.cross(X[0, 1] - X[0, 0], X[0, 2] - X[0, 0])[2] > 0
        if arriba != sale:
            X = X[:, ::-1]
        m.tri(X, PINT, color)
    if repisa:
        with m.en(0, 1):
            for x in (a0 + .25, a1 - .25):
                for j in range(4):
                    m.caja(g, x - .06, x + .06, b0 - .12 * (j + 1), b0 - .12 * j, 0, vuelo * (.8 - .18 * j), PINT, color)


def baranda(m, g, a0, a1, b, vuelo=.45, color=NEGRO):
    with m.en(0, 1):
        m.caja(g, a0, a1, b - .05, b, 0, vuelo, HIERRO, color, sin=())
        x = np.arange(a0 + .02, a1, .12)
        m.barras(g.p(x, b, vuelo), g.p(x, b + .85, vuelo), .014, HIERRO, color)
        p = g.p([a0, a0, a1, a1], b + .85, [0, vuelo, vuelo, 0])
        m.barras(p[:-1], p[1:], .03, HIERRO, color)


def tienda(m, g, l, p, huecos):
    """Bajo comercial en todo el lado: entrada y lunas. p = dict(color, puerta, alto)."""
    color, alto = p["color"], p.get("alto", 2.75)
    if l < 1.6:
        return
    ap = .9 if l < 3 else 1.0
    if p.get("puerta", True) and l >= 2.6:
        xp = l - .35 - ap / 2 if p.get("derecha") else .35 + ap / 2
        hp = Hueco(xp, .12, ap, alto - .12, prof=.34)
        huecos.append(("puerta", hp, color))
        a0, a1 = (.25, l - .55 - ap) if p.get("derecha") else (.55 + ap, l - .25)
    else:
        a0, a1 = .2, l - .2
    n = max(1, int((a1 - a0) / 2.4 + .5))
    for i in range(n):
        x0, x1 = a0 + (a1 - a0) * i / n + .08, a0 + (a1 - a0) * (i + 1) / n - .08
        huecos.append(("luna", Hueco((x0 + x1) / 2, .55, x1 - x0, alto - .55, prof=.18), color))


def medianera(i, k, g, l):
    q = g.p(l / 2, 0, .6)[:2]
    return any(c.contains_point(q) for j, c in CAMINOS.items() if j != i and abs(ED[j]["p"][0][0] - q[0]) < 70 and abs(ED[j]["p"][0][1] - q[1]) < 70)


def azotea(m, pol, z, color_lad, chim=2):
    p = np.asarray(pol, float)
    T = triangular(p)
    X = np.column_stack([p, np.full(len(p), z)])[T]
    if np.cross(X[0, 1] - X[0, 0], X[0, 2] - X[0, 0])[2] < 0:
        X = X[:, ::-1]
    m.tri(X, "c_cubierta", "#57534d")
    c = p.mean(0)
    for i in range(chim):
        v = p[int(az.integers(len(p)))]
        q = c + (v - c) * float(az.uniform(.35, .7))
        if not Camino(p).contains_point(q):
            continue
        f = Marco((q[0], q[1], z), (1, 0))
        alto = float(az.uniform(1.0, 1.7))
        m.caja(f, -.4, .4, 0, alto, -.3, .3, LAD, varia(color_lad, .1, az))
        m.caja(f, -.46, .46, alto, alto + .08, -.36, .36, "c_hormigon", "#6c655c", sin=())
        with m.en(0):
            for x in (-.18, .18):
                m.torno(tuple(f.p(x, alto + .08, 0)), [(.09, 0), (.08, .4), (.1, .44), (0, .46)], "c_terracota", "#6a4f46", n=8, marco=f)
        with m.en(0, 1):                                      # antena de televisión
            if i == 0:
                m.barras(f.p(0, alto, 0), f.p(0, alto + 2.2, 0), .04, "c_acero", "#6c6e6c")
                for j, w in enumerate((.9, .72, .6, .5)):
                    m.barras(f.p(-w / 2, alto + 2.1 - .17 * j, 0), f.p(w / 2, alto + 2.1 - .17 * j, 0), .02, "c_acero", "#6c6e6c")


def casa(ident, s):
    """Una casa: lados de calle según s['calle'] = {índice de lado: opciones}; el resto, ladrillo liso con ventanas donde no hay vecino."""
    m = pz.malla(f"prince_{ident}")
    pol = ED[ident]["p"]
    col, alto = s["color"], s.get("alto", ED[ident]["alto"])
    mids = []
    for k, (g, l) in enumerate(marcos_de(pol, 0)):
        if k in s["calle"]:
            q = g.p(l / 2, 0, 1.0)
            mids.append(float(cota(q[0], q[1])))
    z = float(np.median(mids))
    remate = s.get("remate", "piedra")
    for k, (g, l) in enumerate(marcos_de(pol, z)):
        if l < .15:
            continue
        o = s["calle"].get(k)
        ciega = medianera(ident, k, g, l)
        if o is None:
            hs = []
            if not ciega and l > 2.6:
                hs = [Hueco(x, b + .2, .9, 1.55, prof=.11) for b in s["pisos"] for x in centros(l, 2.8)]
            if not ciega and l > 2.6:
                hs += [Hueco(x, 1.0, .9, 1.55, prof=.11) for x in centros(l, 2.8)]
            m.muro(g, 0, l, -2.0, alto, hs, LAD, varia(col, .04, az), orla=.1)
            for h in hs:
                vano(m, g, h, col, "c", "ladrillo")
            m.moldura(g, 0, l, alto - .1, ALBARDILLA, .07, .12, "c_hormigon", "#8d857a")
            continue

        w, hv = s.get("ven", (1.0, 1.75))
        cs = [c * l for c in o["ejes"]] if "ejes" in o else centros(l, s.get("paso", 2.3))
        miradores = o.get("miradores", [])
        libre = lambda x: not any(mr[0] - .2 < x < mr[1] + .2 for mr in miradores)
        vent = [Hueco(x, b, w, hv, prof=.12) for b in s["pisos"] for x in cs if libre(x)]
        bajo = []
        b_bajo = s.get("bajo_alto", 3.5)
        if "tienda" in o:
            tienda(m, g, l, o["tienda"], bajo)
        else:
            for x in o.get("ventanas_bajo", cs if o.get("portal") is None else [c for c in cs if abs(c - o["portal"] * l) > 1.1]):
                bajo.append(("vent", Hueco(x, s.get("b_bajo", 1.0), w, min(hv, b_bajo - 1.3), prof=.12), None))
            if o.get("portal") is not None and l > 1.6:
                r = o.get("arco", 0)
                bajo.append(("portal", Hueco(o["portal"] * l, .2, 1.25, 2.9, flecha=r, prof=.35), None))
        hs = vent + [h for _, h, _ in bajo]
        if s.get("bajo") and "tienda" not in o:               # bajo de otro material
            slot, cb = s["bajo"]
        elif "tienda" in o:
            slot, cb = PINT, o["tienda"]["color"]
        else:
            slot, cb = LAD, col
        piel = o.get("piel")
        m.muro(g, 0, l, -2.0, b_bajo, [h for _, h, _ in bajo], slot, cb, orla=.08)
        m.muro(g, 0, l, b_bajo, alto, vent, *((PINT, piel) if piel else (LAD, col)), orla=.1)
        for h in vent:
            vano(m, g, h, col, s.get("tipo", "c"), remate, s.get("sillar", CREMA))
        for clase, h, color in bajo:
            if clase == "luna":
                m.escaparate(g, h, color, PINT, lunas=2 if h.w > 1.6 else 1, zocalo=.12, slot_zocalo=PINT, color_zocalo=color)
                m.caja(g, h.a - h.w / 2 - .05, h.a + h.w / 2 + .05, .05, .55, 0, .04, PINT, color)
            elif clase == "puerta":
                m.puerta(g, h, hojas=1, color=color, slot=PINT, paneles=((.08, .34, 0), (.42, .94, 1)), montante=.4)
                m.escalones(g, h.a - h.w / 2, h.a + h.w / 2, -.25, .12, .22, "c_granito", GRANITO, c0=-h.prof)
            elif clase == "portal":
                m.puerta(g, h, hojas=2, color=s.get("puerta", "#4a2f24"), slot="c_madera", montante=.45 if h.flecha < .01 else 0)
                m.escalones(g, h.a - .8, h.a + .8, -.25, .2, .28, "c_granito", GRANITO)
                if h.flecha < .01:
                    m.caja(g, h.a - .85, h.a + .85, h.b + h.h, h.b + h.h + .28, 0, .1, PIEDRA, s.get("sillar", CREMA), bisel=.015)
                else:
                    r = h.w / 2 + .12
                    t = np.linspace(0, math.pi, 11)
                    q = g.p(h.a + r * np.cos(t), h.b + h.h - h.flecha + r * np.sin(t), .03)
                    m.barras(q[:-1], q[1:], .2, PIEDRA, s.get("sillar", CREMA))
            else:
                vano(m, g, h, col, s.get("tipo", "c"), remate if not s.get("bajo") else "piedra", s.get("sillar", CREMA))
        if s.get("hiladas"):                                   # zócalo almohadillado: llagas horizontales salientes
            y = .25
            while y < b_bajo - .15:
                cortes = sorted([(h.a - h.w / 2 - .1, h.a + h.w / 2 + .1) for _, h, _ in bajo if h.b - .2 < y + .12 and h.b + h.h + .3 > y])
                x = 0.0
                for c0, c1 in cortes + [(l, l)]:
                    if c0 - x > .15:
                        m.caja(g, x, c0, y, y + .2, 0, .045, s["hiladas"][0], s["hiladas"][1], bisel=.015)
                    x = max(x, c1)
                y += .29
        if not piel:
            manchas_muro(m, g, l, .1 if "tienda" not in o else b_bajo, alto - .7, col, hs, l * (alto - 3) * .9)
        for x0, x1, vuelo, chaf, color, b0, b1, corona in miradores:
            mirador(m, g, x0, x1, b0, b1, [b for b in s["pisos"] if b0 < b < b1 - 1.6], vuelo, chaf, color, s.get("tipo_mirador", "c"), min(hv, 1.7), corona)
            if s.get("cornisa_mirador"):
                m.cornisa(g, x0 - .15, x1 + .15, alto - .6, CORNISA, vuelo + .2, .6, PINT, color, vueltas=(1, 1))
        with m.en(0, 1):
            m.moldura(g, 0, l, b_bajo - .1, IMPOSTA, s.get("imposta", .1), .22, *s.get("cordon", (PIEDRA, "#b0a898")))
        cornisa(m, g, l, alto, s.get("cornisa", "ladrillo"), s.get("color_cornisa"))
        for x0, x1, pisos in o.get("escaleras", []):
            m.escalera_incendios(g, x0, x1, pisos, vuelo=.8, color="#1d1f1e")
        for extra in o.get("extra", []):
            extra(m, g, l)
        if l > 4:
            m.bajante(g, .18 if k % 2 else l - .18, .05, alto - .6, color="#4c4a46", d=.09)
    azotea(m, pol, z + alto - .3, col, s.get("chimeneas", 3))
    # suciedad al pie
    p = np.asarray(pol)
    m.manchas(((p[:, 0].min() - 1, p[:, 1].min() - 1, z - 1), (p[:, 0].max() + 1, p[:, 1].max() + 1, z + .9)), .25, "#4a4238", hacia_abajo=False)
    return z


# ============================================================ extras con rótulo

def jerry(m, g, l):
    rotulo(m, g, .35, min(l - .35, 5.4), 2.83, 3.55, "jerry", .08)
    m.caja(g, .3, min(l - .3, 5.45), 2.78, 3.6, 0, .07, PINT, "#3c3c38")
    m.caja(g, l * .78 - .4, l * .78 + .4, 2.35, 2.8, -.1, .3, "c_acero", "#8b8a84", bisel=.02)


def farmacia(m, g, l):
    a0, a1 = .5, min(l - .3, 5.6)
    m.toldo(g, a0, a1, 3.25, 1.15, .75, .3, color="#22322b")
    rotulo(m, g, a0 + .5, a1 - .5, 2.21, 2.48, "recetas", 1.165)
    bandera(m, g, min(l - .25, 6.4), 4.1, .95, 1.05, "roma")


def bova(m, g, l):
    bandera(m, g, l * .5, 3.75, .75, 1.55, "bova")


def cincotti(m, g, l):
    m.toldo(g, l * .5 - 1.3, l * .5 + 1.3, 3.2, 1.0, .5, .2, color="#4a2a24")
    with m.en(0, 1):
        for x in (l * .12, l * .5, l * .88):                   # carteles de «no aparcar» en la acera
            f = g.mueve(x, -.05, 1.7, 90)
            m.barras(f.p(0, 0, 0), f.p(0, .85, 0), .05, "c_acero", "#77736a")
            h = g.mueve(x - .03, -.05, 1.45, 0)
            rotulo(m, h, 0, .42, .75, 1.3, "cincotti", .27)
            m.caja(h, -.015, .435, .735, 1.315, .23, .265, PINT, "#8a857a", sin=())


# ============================================================ las casas

atlas()

# --- N.º 76-72: la panadería Bova, esquina de Salem con fachada curva (fotos de Albertson, ago. 1972)
bova_bajo = {"color": "#b9b3a5", "alto": 2.85, "puerta": True}
casa(954, dict(color="#80453a", pisos=[4.15, 7.0, 9.85], ven=(1.0, 1.65), paso=2.5, remate="piedra", cornisa="ladrillo", color_cornisa="#7a4236", cordon=(PINT, "#c6c0b2"), imposta=.22,
              calle={14: {"tienda": bova_bajo, "extra": [bova]}, 13: {"tienda": dict(bova_bajo, puerta=False)}, 12: {"tienda": dict(bova_bajo, puerta=False)},
                     0: {"tienda": bova_bajo}, 1: {"tienda": dict(bova_bajo, derecha=True), "escaleras": [(3.0, 7.0, [3.95, 6.8, 9.65])]}}))

# --- N.º 71 (esquina): Roma Pharmacy
casa(859, dict(color="#82483a", pisos=[4.1, 6.9, 9.7], ven=(.95, 1.7), paso=2.2, remate="piedra", cornisa="ladrillo", color_cornisa="#76402f",
              calle={0: {"tienda": {"color": "#57524a", "alto": 2.7, "puerta": False}, "escaleras": [(6.0, 10.6, [3.9, 6.7, 9.5])]},
                     1: {"tienda": {"color": "#57524a", "alto": 2.7}, "extra": [farmacia], "escaleras": [(.6, 4.6, [3.95, 6.75, 9.55])]}}))

# --- N.º 67A-69: Jerry's Grocery Store
casa(864, dict(color="#7b4235", pisos=[4.1, 6.95, 9.8], ven=(.95, 1.7), paso=2.2, remate="piedra", cornisa="ladrillo", color_cornisa="#72402f",
              calle={1: {"tienda": {"color": "#4a4b45", "alto": 2.75}, "extra": [jerry], "escaleras": [(1.2, 6.2, [3.9, 6.75, 9.6])]}}))

# --- 142 Salem: la esquina redondeada con bajo de hiladas y portal en arco
casa(854, dict(color="#7d4636", pisos=[5.1, 8.3, 11.5, 14.7], ven=(1.05, 2.0), paso=2.6, remate="piedra", cornisa="volada", color_cornisa="#8d8577", bajo=(LAD, "#74412f"), bajo_alto=4.5,
              hiladas=(LAD, "#85503c"), cordon=(PIEDRA, "#aca392"), imposta=.25, b_bajo=1.3,
              calle={0: {}, 2: {"portal": .5, "arco": .62}, 3: {}}))

# --- 139-141 Salem, esquina: miradores oscuros (lado izquierdo de la foto i001)
casa(959, dict(color="#733d31", pisos=[4.2, 7.3, 10.4, 13.5], ven=(.95, 1.75), paso=2.3, remate="piedra", cornisa="volada", color_cornisa="#3f2c26",
              calle={13: {"tienda": {"color": "#3d342e", "alto": 2.8}, "miradores": [(1.5, 5.4, .75, .7, "#4a302a", 3.8, 16.6, False)]},
                     1: {"tienda": {"color": "#3d342e", "alto": 2.8, "puerta": False}}, 3: {"tienda": {"color": "#3d342e", "alto": 2.8}}, 5: {}, 7: {}, 9: {}, 2: {}}))

# --- N.º 56 y 46-52: miradores oscuros y balcones blancos (foto i001, a la izquierda)
def balcones_blancos(m, g, l):
    with m.en(0, 1):
        for b in (6.9, 9.8):
            m.caja(g, .5, 3.3, b - .12, b, 0, .8, "c_estuco", "#d8d5cc", sin=())
            m.caja(g, .5, 3.3, b, b + .75, .76, .8, "c_estuco", "#d8d5cc", sin=())


mir = (.15, 2.6, .6, .55, "#46302b", 3.5, 13.9, False)
casa(961, dict(color="#6f3b30", alto=14.6, pisos=[4.2, 7.2, 10.2], ven=(.95, 1.75), paso=2.3, remate="piedra", cornisa="volada", color_cornisa="#3f2c26",
              calle={1: {"miradores": [mir]}, 3: {"miradores": [mir]}, 9: {"miradores": [mir]}}))
casa(962, dict(color="#7c4434", pisos=[4.1, 7.0, 9.9], ven=(.95, 1.75), paso=2.3, remate="piedra", cornisa="ladrillo", color_cornisa="#6e3b2d",
              calle={7: {"portal": .55, "extra": [balcones_blancos]}}))

# --- N.º 61: la escuela Eliot (cantería, hiladas y cornisa de piedra; foto i001, a la derecha)
def verja_escuela(m, g, l):
    m.verja(g, 0, l, -.1, 1.9, .14, .022, HIERRO, NEGRO, c=.6, postes=2.2)


escuela = dict(color="#8d6a4c", alto=17.4, pisos=[5.6, 9.6, 13.6], ven=(1.15, 2.6), paso=2.1, tipo="s", remate="piedra", sillar="#b4ab98", cornisa="volada", color_cornisa="#a39a87",
               bajo=(LAD, "#806044"), bajo_alto=4.7, hiladas=(PIEDRA, "#948a78"), cordon=(PIEDRA, "#a59d8c"), imposta=.42, b_bajo=1.6, chimeneas=4)
casa(868, dict(escuela, calle={7: {"extra": [verja_escuela]}, 8: {}, 9: {"portal": .5, "arco": .62}, 11: {}, 13: {}}))

# --- 3-5 Cooper: Cincotti Funeral Chapel (foto «Cooper Street from Salem Street», 11-06-1975)
casa(1083, dict(color="#9a7a58", pisos=[4.2, 7.3, 10.4], ven=(.95, 1.75), paso=2.3, remate="ladrillo", cornisa="volada", color_cornisa="#3b2a24", bajo=("c_sillar", "#948677"), bajo_alto=3.6,
              sillar="#9d9284", puerta="#4b2b26", tipo="d",
              calle={4: {"piel": "#3d2723"}, 5: {"piel": "#3d2723"}, 6: {"piel": "#3d2723"}, 7: {"portal": .5, "arco": .55, "extra": [cincotti]},
                     8: {"piel": "#3d2723"}, 9: {"piel": "#3d2723"}, 10: {"piel": "#3d2723"}}))


# --- North Margin: la casa roja de los dos miradores de madera (foto de 15-02-1975)
def sotano(m, g, l):
    color = "#4d2023"
    for x, w in ((l * .2, 1.7), (l * .40, .95), (l * .58, .95), (l * .74, .95)):
        m.caja(g, x - w / 2, x + w / 2, -.1, 1.55, 0, .025, "c_madera", color)
        with m.en(0):
            m.aro(g, x - w / 2 + .1, x + w / 2 - .1, .2, 1.4, .07, .05, .025, "c_madera", "#5d2a2c")
    m.moldura(g, 0, l, 1.62, IMPOSTA, .13, .16, PINT, "#6e2f30")


def roja():
    ident = 684
    marcos = marcos_de(ED[ident]["p"], 0)
    calle = max((k for k, (g, l) in enumerate(marcos) if l > 4), key=lambda k: -.64 * marcos[k][0].n[0] - .77 * marcos[k][0].n[1])
    l = marcos[calle][1]
    rojo = "#83393c"
    fachada = {"ejes": [], "ventanas_bajo": [], "miradores": [(l * .06, l * .42, .55, .18, rojo, 3.8, 10.75, True), (l * .58, l * .94, .55, .18, rojo, 3.8, 10.75, True)],
               "escaleras": [(l * .66, l * .995, [4.65, 7.6])]}

    def bajo_y_centro(m, g, ll):
        for x, w in ((l * .18, .62), (l * .30, .62), (l * .50, .9), (l * .68, .9)):
            m.caja(g, x - w / 2 - .06, x + w / 2 + .06, 1.95, 3.85, 0, .012, PINT, "#5d2a2c")
            ventana(g, x, 2.0, w, 1.8, "r", .11)
            m.caja(g, x - w / 2 - .14, x + w / 2 + .14, 1.82, 1.95, 0, .09, PIEDRA, "#b7ac98", bisel=.01)
        for b in (5.55, 8.3):
            ventana(g, l * .5, b, .48, .85, "r", .02)
            m.caja(g, l * .5 - .34, l * .5 + .34, b - .1, b, 0, .07, PIEDRA, "#b7ac98")
        h = Hueco(l * .87, .25, .95, 2.95, prof=-.14)
        m.puerta(g, h, hojas=1, color="#4a1c20", slot="c_madera", montante=.6)
        m.caja(g, h.a - .7, h.a + .7, 3.25, 3.45, 0, .09, PIEDRA, "#c2b8a4", bisel=.012)
        baranda(m, g, l * .09, l * .40, 7.65, .65)
        sotano(m, g, ll)

    fachada["extra"] = [bajo_y_centro]
    casa(ident, dict(color="#8a6646", pisos=[4.65, 7.6], ven=(.8, 1.7), remate="piedra", cornisa="ladrillo", color_cornisa="#5d3a30", cornisa_mirador=True, tipo_mirador="r", bajo_alto=3.65, alto=11.6,
                     cordon=(PINT, "#6e2f30"), calle={calle: fachada}, chimeneas=2))


roja()
fabrica_ventanas()
pz.guardar(rayos=6, dist=1.4)
hechos = {f.name for f in pz.dir.iterdir() if f.is_file()}
for f in D.glob("prince_*.glb"):
    if f.name not in hechos:
        f.unlink()
for f in pz.dir.iterdir():
    if f.is_file():
        f.replace(D / f.name)
import shutil
shutil.rmtree(pz.dir)
(D / "ESTADO.txt").write_text("v1\n", encoding="utf-8")
