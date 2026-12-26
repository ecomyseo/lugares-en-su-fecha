"""Edificios de Lafayette Square en 1981. Se genera con  python -X utf8 salida/edificios/gen.py

Huellas y alturas de datos/edificios.json (Pilié); mientras no esté, de la versión vieja (solo lectura), y se avisa al imprimir.
Gallier Hall y los frentes con nombre van a mano; el resto, por su altura y sus plantas (supuesto: ver NOTAS.md).
"""
import json
import math
import sys
import zlib
from pathlib import Path

import numpy as np
import shapely
from PIL import Image

sys.path.insert(0, "D:/dev/plaza-lafayette-1981/blender")
sys.path.insert(0, "D:/dev/plaza-lafayette-1981/tools")
sys.path.insert(0, str(Path(__file__).parent))
import unreal  # noqa: E402
import relieve  # noqa: E402
import hebert  # noqa: E402
import frentes  # noqa: E402
import esquina  # noqa: E402
from kit import Hueco, Marco, Pieza, geo, marcos_de, triangular  # noqa: E402

try:
    from cota import cota
except Exception:                                                    # sin terreno todavía: todo a cota 0
    def cota(x, y):
        return 0.0

RAIZ = Path("D:/dev/plaza-lafayette-1981")

# ------------------------------------------------------------ datos


def edificios():
    f = RAIZ / "datos" / "edificios.json"
    if f.exists():
        d = json.loads(f.read_text(encoding="utf-8"))
        return [e for e in d if e.get("existia_1981", True) is not False or e["id"] == "osm328669474"], f.name
    d = json.loads(Path("D:/dev/plaza-lafayette/datos/plaza.json").read_text(encoding="utf-8"))["edificios"]
    return [{"id": i, "p": e["puntos"], "alto": float(e.get("alto") or 12), "plantas": e.get("plantas"), "nombre": e.get("nombre") or ""}
            for i, e in enumerate(d)], "plaza.json del proyecto viejo"


def limpia(p):
    p = [tuple(map(float, q[:2])) for q in p]
    if len(p) > 2 and math.dist(p[0], p[-1]) < .05:
        p = p[:-1]
    return p


def suelo_de(e, p):
    if e.get("z_suelo") is not None:
        return float(e["z_suelo"])
    return float(min(cota(x, y) for x, y in p))


def da_a_la_plaza(f, largo):
    m = f.p(largo / 2, 0, 0)
    return largo > 5 and float(f.n[:2] @ -m[:2]) > 0 and math.hypot(m[0], m[1]) < 120


def metida(p, d):
    """El contorno (antihorario) metido d metros hacia dentro, a inglete con tope."""
    p = np.asarray(p, float)
    a = p - np.roll(p, 1, 0)
    b = np.roll(p, -1, 0) - p
    na = np.column_stack([-a[:, 1], a[:, 0]]) / np.maximum(np.linalg.norm(a, axis=1), 1e-6)[:, None]
    nb = np.column_stack([-b[:, 1], b[:, 0]]) / np.maximum(np.linalg.norm(b, axis=1), 1e-6)[:, None]
    k = np.maximum(1 + (na * nb).sum(1), .5)
    return p + (na + nb) * (d / k)[:, None]


def trocea(tri, lado=4.0):
    pila, hechos = list(tri), []
    while pila:
        v = pila.pop()
        largos = [math.dist(v[i], v[(i + 1) % 3]) for i in range(3)]
        i = int(np.argmax(largos))
        if largos[i] <= lado:
            hechos.append(v)
            continue
        a, b, c = v[i], v[(i + 1) % 3], v[(i + 2) % 3]
        med = (a + b) / 2
        pila += [np.array([a, med, c]), np.array([med, b, c])]
    return np.array(hechos)


def azotea(m, p, z, slot="c_cubierta", color="#77746e"):
    """Cubierta plana troceada y apartada del pretil: sin vértices metidos en él no salen abanicos de sombra."""
    p = np.asarray(p, float)
    if geo.area(p) < 0:
        p = p[::-1]
    fuera, dentro = metida(p, .42), metida(p, 1.3)
    if not .2 * geo.area(p) < geo.area(dentro) < geo.area(p):
        fuera = dentro = p
    tris = [dentro[list(v)] for v in triangular(dentro)]
    if fuera is not dentro:
        for i in range(len(p)):
            j = (i + 1) % len(p)
            n = max(1, int(math.dist(fuera[i], fuera[j]) // 3))
            for k in range(n):
                q = [fuera[i] + (fuera[j] - fuera[i]) * (k / n), fuera[i] + (fuera[j] - fuera[i]) * ((k + 1) / n),
                     dentro[i] + (dentro[j] - dentro[i]) * ((k + 1) / n), dentro[i] + (dentro[j] - dentro[i]) * (k / n)]
                tris += [np.array([q[0], q[1], q[2]]), np.array([q[0], q[2], q[3]])]
    T = trocea(tris)
    u, v = T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]
    giro = u[:, 0] * v[:, 1] - u[:, 1] * v[:, 0]
    T = np.where((giro < 0)[:, None, None], T[:, ::-1], T)
    m.tri(np.dstack([T, np.full(T.shape[:2], z + .06)]), slot, color)


# ------------------------------------------------------------ Gallier Hall

def gallier(pz, e):
    """Pórtico y alzados medidos en la foto frontal (55,8 px = 1 m) y comprobados en las dos fotos del NPS de 1973."""
    m = pz.malla("gallier_hall")
    a, b = (-71.8, 15.9), (-67.3, 36.1)                              # línea del frente del pórtico
    z = float(cota(-69.5, 26.0)) - .12
    f = Marco.entre(a, b, z)
    L = math.dist(a, b)
    marmol, granito, estuco = "#e9e5da", "#8f9092", "#ded9cc"
    zb, zc, ze, fondo = 5.1, 15.95, 18.75, -7.6
    centro = L / 2
    ejes = [centro + (x - 938) / 55.8 for x in (418, 625, 838, 1042, 1255, 1458)]

    # cuerpo: huella sin el saliente del pórtico
    p = limpia(e["p"])
    cuerpo = [q for q in p if not (math.dist(q, a) < 1.5 or math.dist(q, b) < 1.5)]
    zz = z
    for g, largo in marcos_de(cuerpo, zz):
        frente = float(g.n[:2] @ f.n[:2]) > .95 and largo > 12
        n = max(1, int(largo // 3.6))
        huecos = []
        if not frente:
            paso = largo / n
            for i in range(n):
                eje = paso * (i + .5)
                if largo > 3:
                    huecos += [Hueco(eje, 1.2, 1.25, 1.9), Hueco(eje, 6.0, 1.45, 4.3), Hueco(eje, 12.0, 1.35, 3.1)]
        else:
            for eje in (2.2, largo - 2.2):
                huecos += [Hueco(eje, 6.2, 1.25, 3.6), Hueco(eje, 11.5, 1.2, 3.0)]
            huecos.append(Hueco(largo / 2, zb, 2.5, 6.6, prof=.45))
        bajo = [h for h in huecos if h.b < 4]
        alto = [h for h in huecos if h.b >= 4]
        slot_alto, color_alto = ("c_marmol", marmol) if frente else ("c_estuco", estuco)
        m.muro(g, 0, largo, -.6, zb, bajo, "c_granito", granito)
        m.muro(g, 0, largo, zb, ze, alto, slot_alto, color_alto)
        for h in huecos:
            if frente and h.w > 2:
                m.puerta(g, h, hojas=2, color="#d8d3c4", slot="c_pintura", paneles=((.06, .30, 0), (.36, .62, 0), (.68, .94, 0)))
                m.recercado(g, h, .34, .12, slot="c_marmol", color=marmol)
                m.dintel(g, h, .5, "c_marmol", marmol, vuelo=.35, orejas=.45)
            else:
                m.ventana(g, h, "guillotina", color="#e8e4d8", paneles=(3, 3))
                m.recercado(g, h, .18, .06, slot="c_marmol" if h.b > 4 else "c_granito", color=marmol if h.b > 4 else granito)
                if h.b > 4:
                    m.dintel(g, h, .26, "c_marmol", marmol, vuelo=.14)
        for eje in [largo / n * i for i in range(n + 1)] if not frente and largo > 6 else []:
            m.pilastra(g, max(0, eje - .42), min(largo, eje + .42), zb, zc, .09, "c_estuco", estuco)
        m.caja(g, 0, largo, zb - .35, zb, 0, .16, "c_granito", granito)
        m.caja(g, 0, largo, zc, zc + .9, 0, .10, "c_marmol", marmol)
        m.cornisa(g, 0, largo, ze - .9, vuelo=.65, alto=.85, slot="c_marmol", color=marmol, dentellon=.16)
        m.caja(g, 0, largo, ze, ze + 1.05, -.45, .02, "c_estuco", estuco, sin="")
        if not frente:                                               # estelas sobre el pretil de los lados largos
            for i in range(int(largo // 9) + 1):
                s = min(largo - .5, .5 + i * 9.0)
                m.caja(g, s - .42, s + .42, ze + 1.05, ze + 2.0, -.4, -.05, "c_marmol", marmol, sin="", bisel=.1)
    azotea(m, cuerpo, z + ze)

    # pórtico hexástilo, díptero sin las dos columnas centrales de la fila de dentro
    for k, s in enumerate(ejes):
        m.caja(f, s - 1.02, s + 1.02, -.3, zb - .28, -1.95, .1, "c_granito", granito, sin="", bisel=.03)
        m.caja(f, s - 1.15, s + 1.15, zb - .28, zb, -2.08, .22, "c_granito", granito, sin="", bisel=.03)
        m.columna(f, s, zb, zc - zb, .78, "jonico", "c_marmol", marmol, c=-.9, estrias=24)
        if k not in (2, 3):
            m.columna(f, s, zb, zc - zb, .70, "jonico", "c_marmol", marmol, c=-4.3, estrias=20)
            m.caja(f, s - .95, s + .95, -.3, zb, -5.2, -3.4, "c_granito", granito, sin="")
    x0, x1 = ejes[0] - .95, ejes[-1] + .95
    m.caja(f, x0, x1, zb - .35, zb - .02, fondo, -1.9, "c_granito", granito, sin="")
    m.caja(f, x0, x1, zc, zc + 1.45, fondo, -.02, "c_marmol", marmol, sin="", bisel=.02)
    m.caja(f, x0 - .02, x1 + .02, zc + .62, zc + .70, -.05, .06, "c_marmol", marmol)
    m.caja(f, x0, x1, zc + 1.45, ze, fondo, -.05, "c_marmol", marmol, sin="")
    lados = (f.mueve(x0, 0, fondo, 90), f.mueve(x1, 0, 0, -90))
    m.cornisa(f, x0, x1, ze - .62, vuelo=.55, alto=.62, slot="c_marmol", color=marmol, vueltas=(.55, .55), dentellon=.16)
    for g in lados:
        m.cornisa(g, 0, -fondo, ze - .62, vuelo=.55, alto=.62, slot="c_marmol", color=marmol, dentellon=.16)
    for k in range(int((x1 - x0) / 1.9)):                            # casetones del techo
        s = x0 + .35 + k * 1.9
        for c in (-3.6, -6.9):
            m.caja(f, s, s + 1.3, zc - .06, zc, c, c + 2.0, "c_marmol", "#d9d4c6", sin="")

    # frontón, tímpano con Justicia, Libertad y Comercio (Launitz), acróteras
    am, az = (x0 + x1) / 2, ze
    alto_f = 22.45 - ze
    m.fronton(f, x0 - .5, x1 + .5, az + .25, alto_f - .25, "c_marmol", marmol, vuelo=.55, grueso=.5, c=-.25)
    m.caja(f, x0 - .55, x1 + .55, ze, ze + .25, -.6, .35, "c_marmol", marmol, sin="", bisel=.03)

    m.tri(f.p(np.array([x0, x1, am]), np.array([ze + .25, ze + .25, ze + alto_f - .1]), -.05)[None], "c_marmol", "#d9d5c8", marco=f)

    def figura(s, b, alto, rad):
        base = f.p(s, b, -.02)
        m.torno(base, [(rad, 0), (rad * .8, alto * .3), (rad * .45, alto * .55), (rad * .62, alto * .72), (rad * .22, alto * .82)], "c_marmol", "#ddd8ca", 10)
        m.torno(f.p(s, b + alto * .82, -.02), [(.05, 0), (.14, .08), (.13, .22), (0, .3)], "c_marmol", "#ddd8ca", 10)
        for lado in (-1, 1):
            m.barras([f.p(s, b + alto * .68, -.02)], [f.p(s + lado * alto * .34, b + alto * .5, .02)], .12, "c_marmol", "#ddd8ca", 6)

    figura(am, ze + .3, 1.95, .42)
    figura(am - 1.5, ze + .3, 1.25, .46)
    figura(am + 1.5, ze + .3, 1.25, .46)
    for d, h in ((-2.9, .75), (2.9, .6), (-3.8, .4), (3.8, .4)):
        m.torno(f.p(am + d, ze + .3, -.02), [(.36, 0), (.30, h * .5), (.14, h)], "c_marmol", "#ddd8ca", 8)
    for s, b, r in ((am, az + alto_f + .1, .75), (x0 - .35, ze + .35, .42), (x1 + .35, ze + .35, .42)):
        for k in range(-3, 4):                                       # palmeta
            m.barras([f.p(s, b, .2)], [f.p(s + math.sin(k * .42) * r, b + math.cos(k * .42) * r, .2)], .09, "c_marmol", marmol, 4)
        m.caja(f, s - r * .7, s + r * .7, b - .14, b + .14, 0, .3, "c_marmol", marmol, sin="")
    for x in np.linspace(x0, x1, 40):                                # antemio del alero inclinado
        t = 1 - abs(x - am) / (am - x0 + .5)
        y = az + .25 + t * (alto_f - .25) + .06
        m.caja(f, x - .07, x + .07, y, y + .24, .22, .3, "c_marmol", marmol, sin="")

    # escalinata, cuerpos laterales, faroles, verjas y peldaños entre pedestales
    m.escalones(f, ejes[0] - 1.5, ejes[-1] + 1.5, -.1, 1.55, .36, "c_granito", granito, c0=.1)
    for k in range(5):
        s0, s1 = ejes[k] + 1.02, ejes[k + 1] - 1.02
        m.escalones(f, s0, s1, 1.55, zb - .35, .12, "c_granito", granito, c0=-3.4, lados=False)
        if k in (1, 2, 3):
            m.verja(f, s0, s1, 1.55, 2.6, .14, .025, color="#161718", c=-.45)
    for s in (ejes[0] - 2.75, ejes[-1] + 2.75):
        m.caja(f, s - 1.4, s + 1.4, -.3, 3.3, -.4, 3.0, "c_granito", granito, sin="", bisel=.05)
        m.caja(f, s - 1.55, s + 1.55, 3.3, 3.75, -.5, 3.15, "c_granito", granito, sin="", bisel=.05)
        c = f.p(s, 3.75, 1.3)
        m.torno(c, [(.32, 0), (.24, .3), (.11, .6), (.075, 3.7), (.14, 3.9)], "c_hierro", "#1a1c1b", 10)
        m.torno(c + (0, 0, 3.9), [(.14, 0), (.33, .55)], "c_ventana", None, 4)
        m.torno(c + (0, 0, 4.45), [(.42, 0), (.08, .35), (0, .6)], "c_hierro", "#1a1c1b", 4)
    for s in (ejes[1] + 1.85, ejes[3] + 1.85):                       # estandartes entre columnas (foto NPS 1973)
        m.caja(f, s - .55, s + .55, zc - 2.6, zc - .25, -.95, -.9, "c_lona", "#8c2f2a", sin="")
    return m


# ------------------------------------------------------------ frentes con nombre y genérico

def estilo(e):
    n = (e.get("nombre") or "").lower()
    if e["id"] == "osm328669474":   # casa de ladrillo con balcones pegada a la casa roja, como en so_norte.png (en 1981, supuesto)
        return dict(slot="c_ladrillo_rojo", color="#94503c", piedra="#e8e0cc", paso=3.2, plantas=5, base="c_ladrillo_rojo", cb="#8a4a38", vuelo=.6, balcon=True, tienda=False)
    if "one shell" in n:          # travertino blanco y ventanas pequeñas en retícula (1972)
        return dict(slot="c_marmol", color="#e9e7e0", piedra="#e4e1d8", paso=2.9, plantas=51, base="c_marmol", cb="#dcd9d0", vuelo=.2, marco="#222528", hondo=.45)
    if "soule" in n:
        return dict(slot="c_ladrillo_rojo", color="#8c3b30", piedra="#e3d9bd", arco=True, paso=3.4, plantas=4, base="c_granito", cb="#8b8782", vuelo=.8)
    if "apelaciones" in n or "appeals" in n or "wisdom" in n:
        return dict(slot="c_sillar", color="#c9c6ba", piedra="#d8d5c9", arco=True, paso=5.0, plantas=3, base="c_granito_claro", cb="#b9b6ac", vuelo=1.3, columnas=True)
    if "hebert" in n:
        return dict(slot="c_piedra", color="#d2cbb8", piedra="#c4bda9", paso=3.1, plantas=9, base="c_granito", cb="#4b3a38", vuelo=.3, pilastras=True, marco="#2f5248")
    if "hale boggs" in n:
        return dict(slot="c_prefabricado", color="#c8c0ae", piedra="#d2cab8", paso=1.9, plantas=None, base="c_granito", cb="#6c5a4c", vuelo=.25, pilastras=True, marco="#3a332c", hondo=.55)
    if "lafayette hotel" in n:
        return dict(slot="c_ladrillo_crema", color="#c58f74", piedra="#e2d6bc", paso=3.4, plantas=5, base="c_estuco", cb="#e2d6bc", vuelo=.6, balcon=True, tienda=True)
    azar = np.random.default_rng(zlib.crc32(str(e["id"]).encode()))
    if e["alto"] > 45:
        return dict(slot="c_prefabricado", color=["#b9b4aa", "#a89d8c", "#c4c1ba"][azar.integers(3)], piedra="#cfcabe", paso=2.6, plantas=None,
                    base="c_granito", cb="#55504c", vuelo=.3, pilastras=True, marco="#2c2f33")
    slot, color = [("c_ladrillo_rojo", "#96503f"), ("c_ladrillo_pardo", "#8a6450"), ("c_estuco_viejo", "#cbbd9f"), ("c_ladrillo_pintado", "#c9c2b2"),
                   ("c_ladrillo_crema", "#bfa382")][azar.integers(5)]
    return dict(slot=slot, color=color, piedra="#d6ccb4", paso=3.0, plantas=None, base="c_estuco", cb="#b7ad99", vuelo=.55, tienda=e["alto"] > 6)


def casa(m, e):
    p = limpia(e["p"])
    if len(p) < 3:
        return
    s = estilo(e)
    z, alto = suelo_de(e, p), float(e.get("alto") or 10)
    n_pl = int(float(s["plantas"] or e.get("plantas") or max(1, round(alto / 3.7))))
    n_pl = max(1, min(n_pl, max(1, int(alto / 2.7))))
    hb = min(4.8, alto / n_pl * 1.2) if n_pl > 1 else alto - 1
    hp = (alto - 1.0 - hb) / max(1, n_pl - 1)
    marco = s.get("marco", "#e4ddcf")
    lejos = math.hypot(*np.mean(p, 0)) > 200
    for g, largo in marcos_de(p, z):
        cerca = math.hypot(*g.p(largo / 2, 0, 0)[:2]) < 130
        plaza = da_a_la_plaza(g, largo)
        n = int(largo // s["paso"])
        huecos = []
        if n:
            paso = largo / n
            w = paso * (.72 if s.get("pilastras") else .42)
            for i in range(n):
                eje = paso * (i + .5)
                if s.get("tienda") and plaza:
                    huecos.append(Hueco(eje, .35, paso * .8, hb - 1.1, prof=.25))
                else:
                    huecos.append(Hueco(eje, 1.0, w, hb - 1.9, flecha=w / 2 if s.get("arco") and w < hb - 1.9 else 0, prof=.3))
                for k in range(n_pl - 1):
                    hw = min(hp * .66, 3.6)
                    huecos.append(Hueco(eje, hb + hp * k + hp * .18, w, hw, flecha=w / 2 if s.get("arco") and k == 0 and w < hw else 0, prof=s.get("hondo", .18)))
        m.muro(g, 0, largo, -.6, hb, [h for h in huecos if h.b < hb - .5], s["base"], s["cb"])
        m.muro(g, 0, largo, hb, alto, [h for h in huecos if h.b >= hb - .5], s["slot"], s["color"])
        for h in huecos:
            if s.get("tienda") and plaza and h.b < 1:
                m.escaparate(g, h, lunas=2)
                continue
            fina = cerca and h.b < 16
            if lejos:                                                # de lejos, cristal y alféizar, sin carpintería
                with m.en(0, 1, 2):
                    m.plano(g, h.a - h.w / 2, h.a + h.w / 2, h.b, h.b + h.h, -h.prof, "c_ventana")
                continue
            m.ventana(g, h, "guillotina" if fina else "fija", color=marco, paneles=(2, 2) if fina else (1, 1))
            if fina:
                m.alfeizar(g, h, "c_piedra", s["piedra"])
                if s.get("arco") or plaza:
                    m.recercado(g, h, .14, .05, slot="c_piedra", color=s["piedra"], hasta_abajo=False)
        if s.get("pilastras") and n:
            for i in range(n + 1):
                x = largo / n * i
                m.caja(g, max(0, x - .18), min(largo, x + .18), hb, alto - .9, 0, .22, s["slot"], s["piedra"])
        if lejos:
            m.caja(g, 0, largo, alto - .6, alto, 0, .3, "c_piedra", s["piedra"])
            m.caja(g, 0, largo, alto, alto + .7, -.35, .02, s["slot"], s["color"], sin="")
            continue
        m.cornisa(g, 0, largo, hb - .25, vuelo=.22, alto=.34, slot="c_piedra", color=s["piedra"])
        m.cornisa(g, 0, largo, alto - .9, vuelo=s["vuelo"], alto=.85, slot="c_piedra", color=s["piedra"], dentellon=.14 if plaza else 0)
        m.caja(g, 0, largo, alto, alto + .7, -.35, .02, s["slot"], s["color"], sin="")
        if s.get("columnas") and plaza and largo > 20:               # columnata del cuerpo central
            k = 7
            for i in range(k):
                x = largo * .25 + largo * .5 * i / (k - 1)
                m.columna(g, x, hb + .5, alto - hb - 3.2, .55, "jonico", "c_piedra", s["piedra"], c=.55, estrias=16)
            m.caja(g, largo * .23, largo * .77, hb, hb + .5, 0, 1.3, "c_piedra", s["piedra"], bisel=.04)
            m.caja(g, largo * .23, largo * .77, alto - 2.7, alto - 1.6, 0, 1.25, "c_piedra", s["piedra"], sin="", bisel=.04)
        if s.get("balcon") and plaza:
            m.caja(g, 0, largo, hb - .02, hb + .14, 0, 1.1, "c_piedra", s["piedra"])
            m.verja(g, 0, largo, hb + .14, 1.05, .13, .018, color="#17191a", c=1.05, puntas=False)
    azotea(m, p, z + alto - .02)


# ------------------------------------------------------------ traspaso de la versión de Unreal

# Posteriores a 1981 que Unreal tenía: fuera. En su solar va un bloque bajo (supuesto).
DESPUES = {"osm328669529": None,            # Poydras Center, 1983
           "osm328669474": 17.0}            # torre posmoderna de ladrillo rosa con tambor: estilo de mediados de los ochenta (supuesto)

# material de Unreal: (ranura común, color o None para tomar el de Unreal)
PIEDRAS = {"marmol": ("c_marmol", "#d9d7d0"), "cornisa": ("c_piedra", None), "granito_gris": ("c_granito_claro", "#a8a8a6"), "piedra_corte": ("c_sillar", None),
           "caliza": ("c_sillar", None), "ladrillo_pardo": ("c_ladrillo_pardo", None), "ladrillo_rojo": ("c_ladrillo_rojo", None), "ladrillo_salmon": ("c_ladrillo_crema", None),
           "estuco": ("c_estuco_viejo", None), "estuco_rojo": ("c_estuco", None), "fachada": ("c_prefabricado", None), "crema": ("c_pintura", None),
           "blanco_piedra": ("c_piedra", None), "caliza_relieve": ("c_piedra", None), "granito_rojo": ("c_granito", None), "granito_oscuro": ("c_granito", None),
           "vidrio": ("c_ventana", None), "vidrio_azul": ("c_ventana", None), "marco_blanco": ("c_pintura", None), "marco_oscuro": ("c_hierro", None),
           "hierro": ("c_hierro", None), "verde_marco": ("c_pintura", None), "postigo": ("c_pintura", None), "toldo": ("c_lona", None),
           "cartel_azul": ("c_pintura", None), "globo": ("c_pintura", "#e8ead8"), "cubierta": ("c_cubierta", None)}


def ranura_foto(pz, mat):
    r = "edificios_" + mat
    if r not in pz.propios:
        d = pz.dir / "tex"
        d.mkdir(parents=True, exist_ok=True)
        im = unreal.limpia_fachada(mat, Image.open(unreal.TEXTURAS / f"{mat}.png").convert("RGB"))
        im.save(d / f"{r}.png")
        pz.material(r, tipo="opaco", color=f"tex/{r}.png", color_vertice=True, lado_m=1, media=unreal.media_lineal(im), rugosidad=.75)
    return r


def traspaso(pz, lista):
    """Devuelve los ids de los edificios cuya geometría viene de Unreal."""
    todos = json.loads((RAIZ / "datos" / "edificios.json").read_text(encoding="utf-8"))
    polis = [shapely.Polygon(limpia(e["p"])).buffer(0) for e in todos]
    arbol = shapely.STRtree(polis)
    hechos, por_edificio = {}, {}
    for malla, mat, col, P, N, UV in unreal.lee(unreal.VIEJO / "estatico.glb"):
        if not malla.startswith("edificios_"):
            continue
        et = unreal.piezas(P)
        cr = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
        area = np.linalg.norm(cr, axis=1)
        dentro = P.mean(1)[:, :2] - .6 * (cr / np.maximum(area, 1e-9)[:, None])[:, :2]      # un punto de dentro de su edificio
        quien = arbol.nearest(shapely.points(dentro))
        voto = np.zeros((et.max() + 1, len(polis)), np.float32)
        np.add.at(voto, (et, quien), area + 1e-6)
        dueno = voto.argmax(1)[et]
        lo, hi = unreal.cajas_de(P, et)
        tam = (hi - lo).max(1)[et]
        for d in np.unique(dueno):
            s = dueno == d
            por_edificio.setdefault(int(d), []).append((mat, col, P[s], N[s], None if UV is None else UV[s], tam[s]))
    for d, trozos in por_edificio.items():
        e = todos[d]
        if e["id"] in DESPUES or e.get("existia_1981", True) is False:
            continue
        p = limpia(e["p"])
        if sum(len(t[2]) for t in trozos) < 40:
            continue
        cx, cy = np.mean(p, 0)
        # asiento: la cota de la acera delante de la fachada que mira a la plaza
        hacia = -np.array([cx, cy]) / max(math.hypot(cx, cy), 1)
        orilla = sorted(p, key=lambda q: -float(np.dot(q, hacia)))[:3]
        z = float(np.median([cota(q[0] + hacia[0] * 3, q[1] + hacia[1] * 3) for q in orilla]))
        es_gallier = "gallier" in (e.get("nombre") or "").lower()
        if es_gallier:
            z = float(cota(-64.0, 26.0))
        hechos[e["id"]] = z
        m = pz.malla("gallier_hall" if es_gallier else "ed_" + str(e["id"]))
        for mat, col, P, N, UV, tam in trozos:
            # las fotos pegadas de Soulé y de Gallier se cambian por relieve (relieve.py)
            if mat.startswith(("fachada_gallier", "fachada_soule")):
                continue
            c = P.mean(1)[:, :2]
            quita = np.zeros(len(P), bool)
            for p0, p1 in relieve.SOULE_CARAS:
                u = np.subtract(p1, p0) / math.dist(p0, p1)
                t, d_ = (c - p0) @ u, (c - p0) @ np.array((u[1], -u[0]))
                quita |= (t > -.8) & (t < math.dist(p0, p1) + .8) & (d_ > -.7) & (d_ < 1.8) & (P[:, :, 2].max(1) < 22)
            if "gallier" in (e.get("nombre") or "").lower() and mat not in ("cubierta", "hierro", "globo", "granito_gris"):
                for p0, p1 in relieve.GALLIER_COSTADOS:
                    u = np.subtract(p1, p0) / math.dist(p0, p1)
                    t, d_ = (c - p0) @ u, (c - p0) @ np.array((u[1], -u[0]))
                    quita |= (t > .2) & (t < math.dist(p0, p1) - .2) & (d_ > -.45) & (d_ < .9)
            if "Hebert" in (e.get("nombre") or "") and mat != "cubierta":
                for p0, p1, _ in hebert.HEBERT:
                    u = np.subtract(p1, p0) / math.dist(p0, p1)
                    t, d_ = (c - p0) @ u, (c - p0) @ np.array((u[1], -u[0]))
                    quita |= (t > -.4) & (t < math.dist(p0, p1) + .4) & (d_ > -.8) & (d_ < 4.5)
            if "Hebert" in (e.get("nombre") or "") and mat == "hierro":     # la barandilla moderna de la rampa y el arriate: fuera
                quita |= (c[:, 0] < -41) & (c[:, 1] < -57) & (P[:, :, 2].max(1) < 2.2)
            ident = e["id"]
            if mat != "cubierta":
                if ident == "osm328669390":
                    quita |= True
                for i_, segs in (("osm328669305", frentes.TRIBUNAL), ("osm10655366", frentes.HALE), ("osm328669447", frentes.ROJO), ("osm328669331", frentes.HOTEL)):
                    if ident == i_:
                        quita |= frentes.quita_tiras(c, segs)
                if ident == "osm328669331":      # la esquina vieja sobresalía 1,2 m de la nueva: marcos, balcón y toldo de Unreal quedaban en el aire
                    quita |= (c[:, 0] > -52.0) & (c[:, 1] > -60.0)
            if mat.startswith("fachada_"):
                quita |= True
            if quita.any():
                P, N, tam = P[~quita], N[~quita], tam[~quita]
                UV = None if UV is None else UV[~quita]
            if not len(P):
                continue
            Q = P + [0, 0, z]
            if mat.startswith("fachada_"):
                slot, color, uv = ranura_foto(pz, mat), None, UV
            else:
                slot, color = PIEDRAS[mat]
                if ident == "osm328669447" and mat == "estuco_rojo":        # el costado de la casa roja es ladrillo pintado
                    slot, color = "c_ladrillo_rojo", "#8c2a2c"
                uv = None
                if color is None:
                    color = unreal.lin_a_hex(col) if col is not None else unreal.media_tex("hormigon_fachada" if mat == "fachada" else mat)
            for niveles, s in (((0,), np.ones(len(Q), bool)), ((1,), tam > .45), ((2,), tam > 1.8)):
                if s.any():
                    with m.en(*niveles):
                        m.tri(Q[s], slot, color, N[s], None if uv is None else uv[s])
            # faldón bajo los muros: el terreno tiene relieve y en Unreal era plano
            for a, b in ((0, 1), (1, 2), (2, 0)):
                s = (P[:, a, 2] < .03) & (P[:, b, 2] < .03) & (np.abs(N[:, :, 2]).max(1) < .3) & (np.linalg.norm(P[:, a] - P[:, b], axis=1) > .5)
                if s.any():
                    A, B = Q[s, a], Q[s, b]
                    abajo = np.array([0, 0, 1.1])
                    m.cuad(np.stack([B, A, A - abajo, B - abajo], 1), "c_granito", "#77746e")
        if es_gallier:
            relieve.gallier_frente(m, z)
            relieve.gallier_costados(m, z)
            relieve.gallier_chimeneas(m, z)
        if e["id"] == "osm1175152242":
            relieve.soule(m, float(cota(-68.0, -6.0)))
        if e["id"] == "osm328669307":
            hebert.hebert(m, z, float(e["alto"]), cota)
            esquina.pon(pz, m, cota)
        if e["id"] == "osm328669305":
            frentes.tribunal(m, z, cota)
        if e["id"] == "osm10655366":
            frentes.hale(m, z)
        if e["id"] == "osm328669447":
            frentes.rojo(m, z)
        if e["id"] == "osm328669331":
            frentes.hotel(m, z, cota)
        if e["id"] == "osm328669390":
            frentes.panam(m, p, z)
        print("  Unreal ->", m.nombre, e.get("nombre"), "z", round(z, 2), flush=True)
    return hechos


def main():
    pz = Pieza("edificios")
    lista, de = edificios()
    hechos = traspaso(pz, lista)
    resto = {}
    for e in lista:
        nombre = (e.get("nombre") or "")
        if e["id"] in hechos:
            continue
        if e["id"] in DESPUES:
            if DESPUES[e["id"]] is None:
                continue
            e = dict(e, alto=DESPUES[e["id"]], plantas=5)
        if "gallier" in nombre.lower():
            gallier(pz, e)
            continue
        p = limpia(e["p"])
        cx, cy = np.mean(p, 0)
        if math.hypot(cx, cy) < 150:
            clave = "ed_" + str(e["id"])
        else:
            clave = "manzana_%d_%d" % (int((cx + 420) // 140), int((cy + 420) // 140))
        if clave not in resto:
            resto[clave] = pz.malla(clave)
        casa(resto[clave], e)
    print("con altura del láser:", sum("láser" in str(e.get("alto_de")) for e in lista))
    pz.guardar(rayos=12, solo=sys.argv[1:] or None)
    (pz.dir / "ESTADO.txt").write_text("v4\n", encoding="utf-8")
    print("edificios:", len(lista), "de", de)


if __name__ == "__main__":
    main()
