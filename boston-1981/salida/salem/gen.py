"""Salem Street, casa por casa: los tramos que se ven en fotos de c. 1974-1985.

    python -X utf8 salida/salem/gen.py

Las posiciones a lo largo de la calle (s, en metros desde Cross Street hacia Charter) se sacan de las fotos; ver NOTAS.md.
"""
import json
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, "D:/dev/boston-1981/blender")
sys.path.insert(0, "D:/dev/boston-1981/tools")
sys.path.insert(0, str(Path(__file__).parent))
from kit import *          # noqa: E402,F401,F403
from cota import cota      # noqa: E402
import rotulos             # noqa: E402

AQUI = Path(__file__).parent
RZ = Path("D:/dev/boston-1981")
ED = {e["id"]: e for e in json.loads((RZ / "datos/edificios.json").read_text(encoding="utf-8"))}
CALLES = json.loads((RZ / "datos/suelo/calles.json").read_text(encoding="utf-8"))
P = np.array(sorted({tuple(p) for c in CALLES if c["nombre"] == "Salem Street" for p in c["eje"]}, key=lambda p: p[1]))
L_EJE = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]

rotulos.atlas(AQUI / "tex" / "rotulos.png")
pz = Pieza("salem")
pz.material("salem_rotulos", tipo="opaco", color="tex/rotulos.png", color_vertice=True, lado_m=1.0, media=[1.0, 1.0, 1.0])
az = np.random.default_rng(1981)

PINT, HIERRO, LONA, PIEDRA = "c_pintura", "c_hierro", "c_lona", "c_piedra"


def proy(q):
    """(distancia al eje, s) de un punto."""
    best = (1e9, 0.0)
    for i in range(len(P) - 1):
        a, d = P[i], P[i + 1] - P[i]
        l = float(np.hypot(*d))
        t = max(0.0, min(1.0, float(np.dot(q - a, d)) / l ** 2))
        dist = float(np.hypot(*(q - a - t * d)))
        if dist < best[0]:
            best = (dist, float(L_EJE[i] + t * l))
    return best


def poligono(i):
    p = np.asarray(ED[i]["p"], float)
    if np.allclose(p[0], p[-1]):
        p = p[:-1]
    x, y = p[:, 0], p[:, 1]
    if np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1)) < 0:
        p = p[::-1]
    return p


def dentro(q, p):
    x, y = q
    r = False
    for a, b in zip(p, np.roll(p, -1, 0)):
        if (a[1] > y) != (b[1] > y) and x < a[0] + (y - a[1]) * (b[0] - a[0]) / (b[1] - a[1]):
            r = not r
    return r


POLIS = {i: poligono(i) for i, e in ED.items() if e.get("existia_1981") is not False and len(e["p"]) > 2}
CAJAS = {i: (p.min(0), p.max(0)) for i, p in POLIS.items()}


def vecino(q, yo):
    """Altura sobre el mar del edificio que ocupa el punto q; None si está libre."""
    for i, p in POLIS.items():
        lo, hi = CAJAS[i]
        if i != yo and (q >= lo).all() and (q <= hi).all() and dentro(q, p):
            return ED[i]["z_suelo"] + ED[i]["alto"]
    return None


def lados(i):
    """[(p0, p1, largo, tipo)]: «frente» (da a Salem), «libre» (da a otra calle o patio) o «medianera»."""
    p = POLIS.get(i, poligono(i))
    out = []
    for a, b in zip(p, np.roll(p, -1, 0)):
        L = float(np.hypot(*(b - a)))
        if L < .05:
            continue
        u = (b - a) / L
        n = np.array([u[1], -u[0]])
        m = (a + b) / 2
        d0 = proy(m)[0]
        if L > 1.2 and d0 < 8.5 and proy(m + n)[0] < d0 - .8 and vecino(m + n * .8, i) is None:
            t = "frente"
        elif vecino(m + n * .8, i) is None:
            t = "libre"
        else:
            t = "medianera"
        out.append((a, b, L, t))
    return out


def cartel(m, f, a0, a1, b0, b1, clave, c):
    k, n = rotulos.FILAS.index(clave), len(rotulos.FILAS)
    uv = np.array([[[0, (k + 1) / n], [1, (k + 1) / n], [1, k / n], [0, k / n]]], float)
    m.plano(f, a0, a1, b0, b1, c, "salem_rotulos", None, UV=uv)


def bandera(m, f, a, b, ancho, alto, clave, sal=.25, caja="#2a2c2b"):
    """Rótulo en bandera, perpendicular a la fachada, legible por las dos caras, con sus dos brazos."""
    m.caja(f, a - .06, a + .06, b - .04, b + alto + .04, sal - .04, sal + ancho + .04, PINT, caja, sin="")
    cartel(m, f.mueve(a - .065, 0, 0, 90), sal, sal + ancho, b, b + alto, clave, 0)
    cartel(m, f.mueve(a + .065, 0, sal + ancho, -90), 0, ancho, b, b + alto, clave, 0)
    for bb in (b + .12, b + alto - .1):
        m.barras(f.p(a, bb, 0), f.p(a, bb, sal), .035, HIERRO, "#222423")


def flecos(m, f, a0, a1, b, c, color, clave=None):
    """Faldón festoneado de un toldo, con su letrero."""
    n = max(2, int((a1 - a0) / .22))
    e = np.linspace(a0, a1, n + 1)
    for x0, x1 in zip(e[:-1], e[1:]):
        m.cuad([f.p([x0, (x0 + x1) / 2, x1, x0], [b - .02, b - .09, b - .02, b - .02], c)], LONA, color, marco=f)
    if clave:
        asp = rotulos.R[clave][2]
        w = min(a1 - a0 - .2, .22 * asp)
        cartel(m, f, (a0 + a1 - w) / 2, (a0 + a1 + w) / 2, b + .01, b + .23, clave, c + .012)


def toldo(m, f, a0, a1, b, color, clave=None, vuelo=1.0, caida=.6, rayas=None):
    m.toldo(f, a0, a1, b, vuelo, caida, faldon=.24, slot=LONA, color=color)
    if rayas:
        x = a0 + .2
        while x < a1 - .2:
            m.cuad([f.p([x, x + .2, x + .2, x], [b - caida + .008, b - caida + .008, b + .008, b + .008], [vuelo, vuelo, .02, .02])], LONA, rayas, marco=f)
            x += .45
    flecos(m, f, a0, a1, b - caida - .22, vuelo, color)
    if clave:
        asp = rotulos.R[clave][2]
        w = min(a1 - a0 - .2, .2 * asp)
        cartel(m, f, (a0 + a1 - w) / 2, (a0 + a1 + w) / 2, b - caida - .21, b - caida - .01, clave, vuelo + .012)


def capota(m, f, a0, a1, b, color="#8d918c"):
    """Cajón de toldo metálico recogido con dos apliques de cuello de ganso (fotos: sobre el 54 y vecinos)."""
    m.cuad([f.p([a0, a1, a1, a0], [b - .05, b - .05, b + .3, b + .3], [.55, .55, .12, .12])], PINT, color, marco=f)
    m.caja(f, a0, a1, b - .22, b - .05, 0, .55, PINT, color)
    with m.en(0):
        for x in (a0 + (a1 - a0) * .28, a0 + (a1 - a0) * .75):
            q = [f.p(x, b + .28, .15), f.p(x, b + .5, .45), f.p(x, b + .42, .75), f.p(x, b + .22, .82)]
            for u, v in zip(q[:-1], q[1:]):
                m.barras(u, v, .025, HIERRO, "#c9c9c2")
            m.caja(f, x - .08, x + .08, b + .08, b + .23, .74, .9, PINT, "#d8d6cc", sin="")


def genero(m, f, a0, a1, b, c, colores, n):
    with m.en(0):
        for _ in range(n):
            x, w, h = az.uniform(a0, a1 - .2), az.uniform(.08, .2), az.uniform(.08, .3)
            m.caja(f, x, x + w, b, b + h, c, c + az.uniform(.08, .2), PINT, str(az.choice(colores)))


def tienda(m, f, a0, a1, marco="#2e3b33", zocalo="#4a3a33", carteles=(), puerta="der", alto=3.0, ladrillo=None):
    """Escaparate dentro del hueco del bajo: fondo oscuro, lunas, montantes, puerta, zócalo, género y carteles."""
    z = -.28
    m.plano(f, a0, a1, 0, alto, z - .12, PINT, "#14181a")
    pw = min(1.0, (a1 - a0) * .3)
    pa0 = a1 - pw - .08 if puerta == "der" else a0 + .08
    v0, v1 = (a0, pa0 - .08) if puerta == "der" else (pa0 + pw + .08, a1)
    if ladrillo:
        m.caja(f, v0, v1, -.3, .65, z - .05, -.02, "c_ladrillo_rojo", ladrillo)
    else:
        m.caja(f, v0, v1, -.3, .62, z - .05, z + .12, PINT, zocalo)
    n = max(1, round((v1 - v0) / 1.0))
    for x in np.linspace(v0, v1 - .06, n + 1):
        m.caja(f, x, x + .06, .62, alto, z, z + .09, PINT, marco)
    for y in (.62, alto - .65, alto - .09):
        m.caja(f, v0, v1, y, y + .08, z, z + .08, PINT, marco)
    m.cristal(f, v0 + .06, v1 - .06, .7, alto - .1, z + .02, (v0, v1, .7, alto - .1), slot="c_ventana")
    for x0, x1, y0, y1 in ((pa0, pa0 + .09, 0, alto), (pa0 + pw - .09, pa0 + pw, 0, alto), (pa0, pa0 + pw, 0, .5), (pa0, pa0 + pw, 2.2, 2.34), (pa0, pa0 + pw, alto - .09, alto)):
        m.caja(f, x0, x1, y0, y1, z - .08, z + .02, PINT, marco)
    m.cristal(f, pa0 + .09, pa0 + pw - .09, .5, 2.2, z - .05, (pa0, pa0 + pw, .5, 2.2), slot="c_ventana")
    m.caja(f, pa0 + pw - .2, pa0 + pw - .15, 1.0, 1.25, z + .02, z + .09, HIERRO, "#c8b98a", sin="")
    genero(m, f, v0 + .1, v1 - .05, .7, z + .05, ["#b9462f", "#d9c27a", "#e6e0cc", "#4f6b3c", "#8a5a33"], int((v1 - v0) * 5))
    x = v0 + .18
    for k in carteles:
        w = .48 if rotulos.R[k][2] < 1 else .5
        h = w / rotulos.R[k][2]
        if x + w < v1:
            cartel(m, f, x, x + w, 1.55, 1.55 + h, k, z + .14)
        x += w + .25


def puesto(m, f, a0, a1, c=.75, precios=True):
    """Puesto de fruta en la acera: tablero con patas, cajas, género y cartelillos."""
    for y in (.45, .82):
        m.caja(f, a0, a1, y, y + .07, c - .35, c + .35, "c_madera", "#4c3a2c", sin="")
    for x in (a0 + .06, a1 - .12):
        for cc in (c - .3, c + .24):
            m.caja(f, x, x + .06, 0, .82, cc, cc + .06, "c_madera", "#3d2e23", sin="")
    with m.en(0):
        x = a0 + .05
        while x < a1 - .45:
            m.caja(f, x, x + .42, .89, 1.04, c - .3, c + .28, "c_madera", "#a58660", sin="")
            col = str(az.choice(["#b8342a", "#d98a26", "#5d7b32", "#d9c04a", "#5a2f4a"]))
            for _ in range(22):
                fx, fc = az.uniform(x + .02, x + .34), az.uniform(c - .28, c + .2)
                m.caja(f, fx, fx + .07, 1.02, 1.09 + az.uniform(0, .04), fc, fc + .07, PINT, col, bisel=.02)
            if precios:
                cartel(m, f, x + .08, x + .3, .66, .88, "p89" if az.random() < .8 else "p129", c + .36)
            x += .46


def muro_ladrillo(m, f, L, b0, b1, H, slot, color):
    with m.en(0):
        m.muro(f, 0, L, b0, b1, H, slot, color, orla=0)
    with m.en(1):
        m.muro(f, 0, L, b0, b1, (), slot, color, orla=0)
        for h in H:
            m.plano(f, h.a - h.w / 2, h.a + h.w / 2, h.b, h.b + h.h, .02, PINT, "#262b30")
    with m.en(2):
        m.plano(f, 0, L, b0, b1, 0, slot, color)


def fachada(m, f, L, s, frente):
    """Pisos altos y, si no es el frente, también el bajo."""
    bajo, alto = s["bajo"], s["alto"]
    np_ = s["pisos"]
    hp = (alto - s.get("remate", .8) - bajo) / np_
    ejes = max(1, round(L / s.get("paso", 1.75)))
    p = L / ejes
    H = []
    for k in range(np_):
        arco = s.get("arco_ultimo") and k == np_ - 1
        for j in range(ejes):
            w = min(s.get("ancho", .92), p - .4)
            if w > .4:
                H.append(Hueco(p * (j + .5), bajo + hp * k + .72, w, min(1.85, hp - 1.0) + (.15 if arco else 0), flecha=w / 2 if arco else .2 if s.get("arco_todos") else 0.0, prof=.18))
    Hb = []
    if not frente:
        Hb = [Hueco(p * (j + .5), .9, min(.9, p - .4), 1.7, prof=.18) for j in range(ejes) if min(.9, p - .4) > .4 and j % 2 == 0]
        muro_ladrillo(m, f, L, -1.5, alto, Hb + H, s["slot"], s["color"])
    else:
        muro_ladrillo(m, f, L, bajo, alto, H, s["slot"], s["color"])
    with m.en(0, 1):
        for h in H + Hb:
            m.ventana(f, h, "guillotina", color=s.get("carp", "#ded8c8"), paneles=(1, 1))
            with m.en(0, 1):
                m.alfeizar(f, h, PIEDRA, s.get("piedra", "#cfc8b6"))
            if h.flecha > .1:
                m.recercado(f, h, .17, .09, slot=PIEDRA, color=s.get("piedra", "#cfc8b6"), hasta_abajo=False)
                with m.en(0):
                    m.caja(f, h.a - .09, h.a + .09, h.b + h.h - .05, h.b + h.h + .28, 0, .14, PIEDRA, s.get("piedra", "#cfc8b6"))
                    for x in (h.a - h.w / 2 - .14, h.a + h.w / 2 - .02):
                        m.caja(f, x, x + .16, h.b + h.h - h.flecha - .2, h.b + h.h - h.flecha, 0, .11, PIEDRA, s.get("piedra", "#cfc8b6"))
            else:
                m.dintel(f, h, .24, PIEDRA, s.get("piedra", "#cfc8b6"), .05, .1, clave=s.get("clave", 0.0))
            if s.get("aires", .06) > az.random():
                with m.en(0, 1):
                    m.caja(f, h.a - .3, h.a + .3, h.b, h.b + .36, -.1, .28, PINT, "#b9bab4", sin="")
    with m.en(2):
        for h in H + Hb:
            m.plano(f, h.a - h.w / 2, h.a + h.w / 2, h.b, h.b + h.h, .02, PINT, "#2b3035")
    for b in s.get("impostas", ()):
        m.caja(f, 0, L, b, b + .16, 0, .09, PIEDRA, s.get("piedra", "#cfc8b6"))
    m.cornisa(f, 0, L, alto - .75, CORNISA, s.get("vuelo", .5), .8, PINT, s.get("cornisa", "#4a3a34"), vueltas=(1, 1) if frente else (0, 0),
              mensula=.55 if frente and s.get("mensulas") else 0.0, dentellon=.11 if frente and s.get("mensulas") else 0.0)
    if frente:
        with m.en(0):
            m.barras(f.p(L - .12, 0, .07), f.p(L - .12, alto - .8, .07), .09, HIERRO, "#3b3a37")
    return hp


def escalera(m, f, a0, a1, bajo, hp, np_, volutas=True):
    cotas = [bajo + hp * k + .66 for k in range(np_)]
    m.escalera_incendios(f, a0, a1, cotas, vuelo=.95)
    if volutas:
        with m.en(0):
            for b in cotas:
                for x in (a0 + .12, (a0 + a1) / 2, a1 - .12):
                    t = np.linspace(0, 1, 9)
                    pts = f.p(np.full(9, x), b - .08 - .6 * (1 - t) ** 2, .02 + .85 * t)
                    for u, v in zip(pts[:-1], pts[1:]):
                        m.barras(u, v, .03, HIERRO, "#1d1f1e")


# ============================================================ estilos por casa (lo que no se ve en foto, supuesto)

def st(color, pisos, bajo=3.5, slot="c_ladrillo_rojo", **k):
    return dict(color=color, pisos=pisos, bajo=bajo, slot=slot, **k)


CASAS = {
    # oeste, 52-58 (foto BRA nz80fp675)
    1350: st("#7c3b30", 3), 1351: st("#7c3b30", 4), 1353: st("#86443a", 3), 1355: st("#8e4434", 4),
    1352: st("#8a4233", 2, 3.6, remate=.7, cornisa="#3f3530", impostas=(3.45,)),
    1354: st("#ddd8ca", 2, 3.6, "c_ladrillo_pintado", remate=.7, cornisa="#e3ded0"),
    # este, 53-73
    1356: st("#874a3c", 3), 1357: st("#7f4334", 3), 1358: st("#874a3c", 1, 3.3), 1409: st("#8e4434", 3),
    1361: st("#9d5540", 4), 1362: st("#7c3b30", 4), 1359: st("#874a3c", 3, clave=.3), 1360: st("#cfc7b4", 3, slot="c_ladrillo_pintado"), 1363: st("#93705a", 5, slot="c_ladrillo_pardo"),
    # oeste, 144-152 (diapositivas de Salem St, 11-06-1975)
    857: st("#7a392e", 4, arco_ultimo=False, mensulas=True), 858: st("#86443a", 4, impostas=(3.4,)), 856: st("#7c3b30", 3), 727: st("#6d3529", 3, slot="c_ladrillo_klinker"), 722: st("#8e4434", 4),
    # este, 157-169 (diapositivas de Salem St, 11-06-1975)
    862: st("#6f342b", 4, piedra="#c9bfae"),
    866: st("#b39a78", 5, 3.8, "c_ladrillo_crema", arco_todos=True, mensulas=True, vuelo=.85, cornisa="#5b463a", piedra="#e2dac8", carp="#e8e2d0", ancho=.85, paso=1.6),
    734: st("#8a3f32", 3, 3.7, arco_ultimo=True, mensulas=True, vuelo=.7, cornisa="#332a27", piedra="#d5ccb8"),
    736: st("#8a3f32", 3, 3.7, arco_ultimo=True, mensulas=True, vuelo=.7, cornisa="#332a27", piedra="#d5ccb8"),
    737: st("#954a35", 3, 4.2, paso=2.1, ancho=1.05, remate=3.6, cornisa="#8f8a80", piedra="#b9a58e", impostas=(1.1, 4.1), arco_ultimo=True),
}

# bajos: lado -> [(s0, s1, dict de la tienda, toldo | None)]
MARCO_V, MARCO_M = "#2e3b33", "#3a2b24"
TIENDAS = {
    "O": [
        (29.2, 33.0, dict(marco=MARCO_M, carteles=("oils",)), ("capota",)),
        (33.2, 38.0, dict(marco=MARCO_M, carteles=("oils", "coldcuts"), puerta="izq", ladrillo="#5e3a30"), ("capota",)),
        (38.3, 44.0, dict(marco=MARCO_M, carteles=("cheese", "coldcuts"), ladrillo="#5e3a30"), ("capota", "groceries")),
        (46.9, 52.1, dict(marco="#d5d0c2", carteles=(), ladrillo="#7c3b30"), ("lona", "#2c4a38", "drmarket")),
        (52.3, 58.0, dict(marco="#cfcab9", zocalo="#8b8578"), ("lona", "#7a2a24", None)),
        (58.3, 66.3, dict(marco=MARCO_M, zocalo="#3a3430", carteles=("cheese",)), ("lona", "#2f3f36", None)),
        (66.6, 72.6, dict(marco=MARCO_V), ("lona", "#1c2b22", "n68")),
        (72.9, 78.0, dict(marco="#d5d0c2", zocalo="#b9b3a3"), ("rayas", "#e2ddcd", None)),
        (308.3, 312.8, dict(marco=MARCO_M), None), (313.2, 318.8, dict(marco=MARCO_V), ("lona", "#2c4a38", None)),
        (319.2, 322.8, dict(marco="#5a1f1c"), None), (323.2, 327.8, dict(marco=MARCO_M), ("rayas", "#d9d3c2", None)), (328.2, 333.8, dict(marco=MARCO_V), ("lona", "#5a2320", None)),
    ],
    "E": [
        (28.4, 37.0, dict(marco=MARCO_V), ("lona", "#35503f", None)),
        (37.3, 43.8, dict(marco=MARCO_M, carteles=("oils",)), ("capota",)),
        (44.2, 50.0, dict(marco=MARCO_M), ("lona", "#5a2320", None)),
        (50.3, 56.8, dict(marco="#2b2b2b"), ("rayas", "#e8e2d2", None)),
        (57.2, 62.8, dict(marco=MARCO_V), ("lona", "#35503f", None)),
        (63.2, 67.8, dict(marco="#d5d0c2", zocalo="#7b766c"), None),
        (68.2, 80.0, dict(marco=MARCO_M), ("lona", "#7a2a24", None)),
        (80.3, 88.0, dict(marco="#2b2b2b"), None), (88.3, 93.0, dict(marco=MARCO_V), None), (93.3, 98.0, dict(marco="#3a3430", puerta="izq"), None),
        (318.2, 320.9, dict(marco="#2b2220", zocalo="#2b2220"), None),
        (332.6, 336.6, dict(marco="#241d1b", zocalo="#241d1b"), None), (337.0, 340.8, dict(marco="#241d1b", zocalo="#241d1b"), ("lona", "#2b2422", None)),
        (341.4, 346.0, dict(marco="#241d1b", zocalo="#241d1b", puerta="izq"), None), (346.4, 350.0, dict(marco="#241d1b", zocalo="#241d1b"), ("lona", "#3a2a26", None)),
        (350.4, 353.6, dict(marco="#241d1b", zocalo="#241d1b"), None),
    ],
}

GRUPO = {**{i: "salem_o_052" for i in (1350, 1351, 1353, 1355, 1352, 1354, 1273)}, **{i: "salem_e_053" for i in (1356, 1357, 1358, 1409, 1361, 1362, 1359, 1360, 1363)},
         **{i: "salem_o_146" for i in (857, 858, 856, 727, 722)}, **{i: "salem_e_159" for i in (862, 866, 734, 736, 865)}, 737: "salem_nbennet_039"}
MALLAS = {}


def malla(n):
    if n not in MALLAS:
        MALLAS[n] = pz.malla(n)
    return MALLAS[n]


def marco_frente(a, b):
    mid = (a + b) / 2
    u = (b - a) / np.hypot(*(b - a))
    n = np.array([u[1], -u[0]])
    q = mid + n * 1.2
    z = float(cota(q[0], q[1]))
    s0, s1 = proy(a)[1], proy(b)[1]
    k = min(range(len(P) - 1), key=lambda i: np.hypot(*(mid - (P[i] + (P[i + 1] - P[i]) * np.clip(np.dot(mid - P[i], P[i + 1] - P[i]) / np.dot(P[i + 1] - P[i], P[i + 1] - P[i]), 0, 1)))))
    d, v = P[k + 1] - P[k], mid - P[k]                              # el lado, respecto al tramo más cercano: la calle quiebra
    lado = "O" if d[0] * v[1] - d[1] * v[0] > 0 else "E"
    return Marco.entre(a, b, z), s0, s1, lado


def a_de_s(s, L, s0, s1):
    return (s - s0) / (s1 - s0) * L


HECHOS = []
FRENTES = []                                                        # (id, marco, largo, s0, s1, lado)


def casa(i):
    s = dict(CASAS[i])
    m = malla(GRUPO[i])
    z0 = ED[i]["z_suelo"]
    alto = ED[i]["alto"] if i not in (1352, 1354) else 10.9
    s["alto"] = max(alto, s["bajo"] + 2.9 * s["pisos"] * .9)
    azm = s["alto"]
    for a, b, L, tipo in lados(i):
        if tipo == "medianera":
            m.muro(Marco.entre(a, b, z0), 0, L, -1.5, azm - .35, (), s["slot"], s["color"])
            continue
        if tipo == "libre":
            f = Marco.entre(a, b, z0)
            if L > 2.2:
                fachada(m, f, L, {**s, "mensulas": False, "vuelo": .25, "arco_ultimo": s.get("arco_ultimo") and i == 737, "paso": 2.4, "impostas": ()}, False)
            else:
                m.muro(f, 0, L, -1.5, azm, (), s["slot"], s["color"])
            continue
        if any(np.hypot(*((a + b) / 2 - q)) < .6 for q in HECHOS):
            continue
        HECHOS.append((a + b) / 2)
        f, s0, s1, lado = marco_frente(a, b)
        FRENTES.append((i, f, L, s0, s1, lado))
        hp = fachada(m, f, L, s, True)
        bajo = s["bajo"]
        # bajo: pilastras de ladrillo entre los huecos de las tiendas
        trozos = []
        for t0, t1, kw, tol in TIENDAS[lado]:
            x0, x1 = sorted((a_de_s(t0, L, s0, s1), a_de_s(t1, L, s0, s1)))
            x0, x1 = max(.18, x0), min(L - .18, x1)
            if x1 - x0 > 1.5:
                trozos.append((x0, x1, kw, tol))
        trozos.sort(key=lambda t: t[0])
        with m.en(0, 1):
            if not trozos:
                n = max(1, round(L / 2.2))
                H = [Hueco(L * (j + .5) / n, 1.0, min(1.0, L / n - .4), bajo - 1.6, prof=.2) for j in range(n)]
                muro_ladrillo(m, f, L, -1.5, bajo, H, s["slot"], s["color"])
                for h in H:
                    m.ventana(f, h, "guillotina", color="#ded8c8")
                    m.dintel(f, h, .24, PIEDRA, s.get("piedra", "#cfc8b6"), .05, .1)
            else:
                x = 0.0
                for x0, x1, kw, tol in trozos + [(L, L, None, None)]:
                    if x0 - x > .02:
                        m.caja(f, x, x0, -1.5, bajo, -.45, 0, s["slot"], s["color"], sin="atras")
                    x = max(x, x1)
                for x0, x1, kw, tol in trozos:
                    alto_t = min(3.0, bajo - .45)
                    m.caja(f, x0, x1, alto_t, bajo, -.45, -.04, PINT, kw.get("marco", "#2e3b33"))
                    m.caja(f, x0, x1, -1.5, -.02, -.45, -.02, "c_granito", "#8f8c85")
                    tienda(m, f, x0, x1, alto=alto_t, **kw)
                    if tol:
                        if tol[0] == "capota":
                            capota(m, f, x0 + .05, x1 - .05, alto_t - .15)
                            if len(tol) > 1:
                                toldo(m, f, x0, x1, bajo + .55, "#2c4a38", tol[1], vuelo=.75, caida=.35)
                        else:
                            toldo(m, f, x0 + .02, x1 - .02, alto_t + .2, tol[1], tol[2], vuelo=1.05, caida=.62, rayas="#8e2f28" if tol[0] == "rayas" else None)
        with m.en(2):
            m.plano(f, 0, L, -1.5, bajo, 0, s["slot"], s["color"])
            for x0, x1, kw, tol in trozos:
                m.plano(f, x0, x1, 0, min(3.0, bajo - .45), .02, PINT, "#1e2326")
        m.caja(f, 0, L, bajo - .04, bajo + .14, 0, .14, PIEDRA, s.get("piedra", "#cfc8b6"))
        # escaleras de incendios
        n = s["pisos"]
        if i in (734, 736) and L > 6:
            w = min(3.4, L * .36)
            escalera(m, f, L * .08, L * .08 + w, bajo, hp, n)
            escalera(m, f, L * .92 - w, L * .92, bajo, hp, n)
        elif i in (858, 856, 857) and L > 3.6:
            escalera(m, f, L * .2, L * .8, bajo, hp, n)
        elif i in (1361, 1362, 1363, 1355) and L > 4:
            escalera(m, f, L * .15, min(L * .15 + 3.2, L - .3), bajo, hp, n, False)
    # azotea
    p = POLIS.get(i, poligono(i))
    g = Marco((0, 0, z0), (1, 0))
    m.tapa(g, np.column_stack([p[:, 0], -p[:, 1]]), azm - .35, PINT, "#4b4a48")
    with m.en(0, 1):
        c = p.mean(0)
        for k in range(2):
            q = c + az.uniform(-1.2, 1.2, 2)
            if dentro(q, p):
                m.prisma([q + (-.35, -.25), q + (.35, -.25), q + (.35, .25), q + (-.35, .25)], z0 + azm - .35, z0 + azm + .9, "c_ladrillo_rojo", "#7a3d31")


for i in CASAS:
    casa(i)


def frente_en(lado, s):
    for i, f, L, s0, s1, l in FRENTES:
        if l == lado and min(s0, s1) - .3 <= s <= max(s0, s1) + .3:
            return malla(GRUPO[i]), f, L, a_de_s(s, L, s0, s1), i
    return None


# ============================================================ las tiendas bajas del 64-68 (la huella actual es posterior: foto nz80fp675)

m = malla("salem_o_052")
for a, b, L, tipo in lados(1273):
    u = (b - a) / L
    mid = (a + b) / 2
    if not (L > 1.2 and proy(mid + np.array([u[1], -u[0]]))[0] < proy(mid)[0] - .8):
        m.muro(Marco.entre(a, b, ED[1273]["z_suelo"]), 0, L, -1.5, 4.7, (), "c_ladrillo_pintado", "#d8d3c4")
        continue
    f, s0, s1, lado = marco_frente(a, b)
    FRENTES.append((1273, f, L, s0, s1, lado))
    trozos = []
    for t0, t1, kw, tol in TIENDAS["O"]:
        x0, x1 = sorted((a_de_s(t0, L, s0, s1), a_de_s(t1, L, s0, s1)))
        x0, x1 = max(.15, x0), min(L - .15, x1)
        if x1 - x0 > 1.5:
            trozos.append((x0, x1, kw, tol))
    x = 0.0
    for x0, x1, kw, tol in sorted(trozos, key=lambda t: t[0]) + [(L, L, None, None)]:
        if x0 - x > .02:
            m.caja(f, x, x0, -1.5, 3.4, -.45, 0, "c_ladrillo_pintado", "#d8d3c4")
        x = max(x, x1)
    for x0, x1, kw, tol in trozos:
      with m.en(0, 1):
        m.caja(f, x0, x1, -1.5, -.02, -.45, -.02, "c_granito", "#8f8c85")
        tienda(m, f, x0, x1, alto=2.9, **kw)
        toldo(m, f, x0, x1, 3.2, tol[1], tol[2], vuelo=1.15, caida=.68, rayas="#8e2f28" if tol[0] == "rayas" else None)
    m.muro(f, 0, L, 2.9, 4.7, (), "c_ladrillo_pintado", "#ddd8c9")
    m.cornisa(f, 0, L, 4.25, CORNISA, .35, .5, PINT, "#e6e1d3", vueltas=(1, 1))
p = poligono(1273)
m.tapa(Marco((0, 0, ED[1273]["z_suelo"]), (1, 0)), np.column_stack([p[:, 0], -p[:, 1]]), 4.5, PINT, "#4b4a48")


# ============================================================ rótulos en bandera, puestos y cosas de la acera

def rot(lado, s, clave, b, ancho, sal=.25):
    r = frente_en(lado, s)
    if r:
        mm, f, L, a, i = r
        bandera(mm, f, min(max(a, .15), L - .15), b, ancho, ancho / rotulos.R[clave][2], clave, sal)
    else:
        print("sin frente para", clave, lado, s)


rot("O", 47.8, "dr", 3.55, 1.45)
rot("O", 62.0, "meyers", 3.6, 1.8)
rot("O", 72.0, "supreme", 3.55, 1.5)
rot("O", 72.0, "chicken", 4.7, 1.6)
rot("O", 76.5, "italrest", 4.1, 1.05)
rot("O", 76.5, "michelob", 3.0, .95)
rot("E", 52.0, "pizza", 3.6, 1.25)
rot("E", 61.0, "wholesale", 3.55, 1.15)
rot("E", 63.5, "n67", 4.65, .7)
rot("E", 69.0, "delbene", 3.0, 1.5)
rot("E", 79.0, "zenith", 6.2, 1.9)
rot("E", 79.0, "netv", 5.9, 1.9)
rot("O", 321.3, "shoeshine", 2.7, .42)                               # bandera vertical: la tela se pinta apaisada (supuesto)

r = frente_en("O", 52.3)
if r:
    mm, f, L, a, i = r
    cartel(mm, f, a - .45, a + .15, 2.5, 2.8, "n58", .03)
for lado, s0, s1 in (("O", 35.6, 38.4), ("O", 39.2, 41.4)):
    r = frente_en(lado, (s0 + s1) / 2)
    if r:
        mm, f, L, a, i = r
        w = (s1 - s0) / 2
        puesto(mm, f, a - w, a + w, .7)
        if s0 < 37:
            puesto(mm, f, a - w, a + w * .4, .35, False)
for lado, s, col in (("E", 36.0, "#b59a72"), ("E", 43.5, "#9c8560"), ("E", 62.0, "#b59a72"), ("O", 61.0, "#e8e8e2")):
    r = frente_en(lado, s)
    if r:
        mm, f, L, a, i = r
        for k in range(3):
            mm.caja(f, a + k * .1 - .3, a + k * .1 + .3, k * .34, k * .34 + .32, .08, .62, "c_madera", col, sin="")


# ============================================================ remates de las casas altas

# 866 (159): balconcillo de piedra sobre ménsulas y portal de arco de piedra tallada (diapositivas de 1975)
for i, f, L, s0, s1, lado in FRENTES:
    m = malla(GRUPO[i])
    if i == 866 and L > 3:
        hp = (max(ED[i]["alto"], 16) - .8 - 3.8) / 5
        b = 3.8 + hp * 2 + .5
        for x in (L * .18, L * .82):
            m.caja(f, x - .5, x + .5, b, b + .2, 0, .42, PIEDRA, "#e2dac8", sin="")
            for xx in (x - .42, x + .28):
                m.caja(f, xx, xx + .14, b - .42, b, 0, .3, PIEDRA, "#d6cdb9")
        h = Hueco(min(L - 1.0, max(1.0, L * .25)), 0, 1.35, 3.25, flecha=.67, prof=.35)
        m.recercado(f.mueve(0, 0, .06), h, .42, .16, slot=PIEDRA, color="#e2dac8", hasta_abajo=True)
    if i == 737:
        # mansarda de pizarra con buhardillas (Salem con North Bennet)
        alto = ED[i]["alto"]
        b0 = alto - .9
        m.cuad([f.p([0, L, L, 0], [b0, b0, alto + 1.6, alto + 1.6], [0, 0, -1.2, -1.2])], PINT, "#4a4d55", marco=f)
        n = max(1, int(L / 3.2))
        for k in range(n):
            x = L * (k + .5) / n
            m.caja(f, x - .6, x + .6, b0 + .1, b0 + 1.7, -1.0, .02, "c_ladrillo_rojo", "#954a35", sin="")
            h = Hueco(x, b0 + .35, .7, 1.1, flecha=.3, prof=.0)
            m.plano(f, x - .35, x + .35, b0 + .35, b0 + 1.45, .03, PINT, "#22282e")
            m.recercado(f.mueve(0, 0, .03), h, .12, .07, slot=PIEDRA, color="#cfc6b2", hasta_abajo=False)
            m.fronton(f, x - .75, x + .75, b0 + 1.7, .55, slot=PINT, color="#3c3a39", vuelo=.14, c=.02)


# 865 (161): en 1975 el solar estaba vacío y cerrado con una valla
m = malla("salem_e_159")
for a, b, L, tipo in lados(865):
    u = (b - a) / L
    mid = (a + b) / 2
    d0 = proy(mid)[0]
    if L > 1.2 and d0 < 8.5 and proy(mid + np.array([u[1], -u[0]]))[0] < d0 - .8:
        f = marco_frente(a, b)[0]
        m.verja(f, 0, L, 0, 2.2, paso=.16, color="#3a3f42", postes=1.8, puntas=False)



pz.dir = AQUI / "_nuevo"
pz.guardar()
for x in sorted(pz.dir.iterdir(), key=lambda x: x.suffix == ".json"):
    x.replace(AQUI / x.name)
pz.dir.rmdir()
