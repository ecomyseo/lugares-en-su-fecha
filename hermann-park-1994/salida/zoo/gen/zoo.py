"""Construye la pieza salida/zoo: el Houston Zoological Gardens a finales de 1994.

    python -X utf8 salida/zoo/gen/zoo.py [--sin-oclusion]

Huellas: aérea de 23/01/1995 e inventario. Alturas: superficie_2001 menos terreno (gen/alt.py). Lo supuesto, en NOTAS.md.
"""
import json
import math
import os
import sys
from pathlib import Path

sys.path.insert(0, "D:/dev/hermann-park-1994/blender")
from kit import *  # noqa: E402,F403
from kit import comunes  # noqa: E402

Z = RAIZ / "salida" / "zoo"
cota = geo.terreno()
AZ = np.random.default_rng(1994)
INV = {d["id"]: d for d in json.loads((RAIZ / "datos" / "inventario.json").read_text(encoding="utf-8"))["elementos"]}
CAMINOS = json.loads((Z / "caminos.json").read_text(encoding="utf-8"))
ROT = json.loads((Z / "gen" / "rotulos.json").read_text())
HUELLAS = {}

pz = Pieza("zoo")
pz.dir = Path(os.environ.get("ZOO_SAL") or pz.dir)
pz.material("zoo_rotulo", tipo="opaco", color="tex/rotulos.png", color_vertice=True, lado_m=1.0, media=[1, 1, 1], rugosidad=0.6)


def suelo(x, y):
    return float(cota(x, y))


def base(pts):
    return min(suelo(*p) for p in pts)


def camino(nombre):
    return next(c["poligono"] for c in CAMINOS if c["nombre"] == nombre)


def apunta(ident, pts, alto, nota):
    HUELLAS[ident] = {"poligono_local": [[round(float(a), 1), round(float(b), 1)] for a, b in pts], "cota_base": round(base(pts) - .15, 2), "alto_m": alto, "nota": nota}


def rect(cx, cy, ancho, fondo, giro=0.0):
    g = math.radians(giro)
    u, v = np.array([math.cos(g), math.sin(g)]), np.array([-math.sin(g), math.cos(g)])
    c = np.array([cx, cy])
    return [(c + u * a * ancho / 2 + v * b * fondo / 2).tolist() for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]


def circ(cx, cy, r, n=40):
    return [(cx + r * math.cos(t), cy + r * math.sin(t)) for t in np.linspace(0, 2 * math.pi, n, endpoint=False)]


def ccw(p):
    p = np.asarray(p, float)[:, :2]
    return p if geo.area(p) > 0 else p[::-1]


# ------------------------------------------------------------ elementos

def cartel(m, f, a, b, ancho, clave, c=0.05):
    """Rótulo de la textura, centrado en a, con la base en b."""
    x, y, w, h = ROT[clave]
    alto = ancho * h / w
    W = H = 1024
    uv = [[x / W, (y + h) / H], [(x + w) / W, (y + h) / H], [(x + w) / W, y / H], [x / W, y / H]]
    m.caja(f, a - ancho / 2 - .06, a + ancho / 2 + .06, b - .06, b + alto + .06, c - .08, c - .005, "c_madera", "#3a2a1c")
    m.cuad([f.p([a - ancho / 2, a + ancho / 2, a + ancho / 2, a - ancho / 2], [b, b, b + alto, b + alto], c)], "zoo_rotulo", UV=[uv], marco=f)


def cartel_suelto(m, x, y, mira, ancho, clave, altura=1.6):
    """Rótulo sobre dos postes. mira: grados hacia donde da la cara (0 este, 90 norte)."""
    g = math.radians(mira)
    n = np.array([math.cos(g), math.sin(g)])
    u = np.array([-n[1], n[0]])
    z = suelo(x, y)
    f = Marco((x, y, z), u)
    for a in (-ancho / 2 + .1, ancho / 2 - .1):
        m.caja(f, a - .05, a + .05, 0, altura, -.14, -.04, "c_madera", "#4a3824", sin="abajo")
    cartel(m, f, 0, altura, ancho, clave, 0)


def azotea(m, p, z, slot, color):
    """Cubierta plana con un anillo junto al peto: así la oclusión de las esquinas no oscurece toda la losa."""
    d = np.roll(p, -1, 0) - p
    d = d / np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-6)
    n = np.c_[-d[:, 1], d[:, 0]]
    n0 = np.roll(n, 1, 0)
    v = (n + n0) / np.maximum(1 + (n * n0).sum(1), .3)[:, None]
    lado = np.linalg.norm(np.roll(p, -1, 0) - p, axis=1)
    mete = min(1.8, .3 * float(max(lado.min(), 1.0)), .4 * geo.area(p) / lado.sum())
    q = p + v * mete
    A, B = np.column_stack([p, np.full(len(p), z)]), np.column_stack([q, np.full(len(q), z)])
    for i in range(len(p)):
        j = (i + 1) % len(p)
        m.cuad([[A[i], A[j], B[j], B[i]]], slot, color)
    m.tri(B[triangular(q)], slot, color)


def edificio(m, pts, alto, muro, color, techo="plano", cub="c_cubierta_clara", color_cub="#d8d9d4", ventanas=0.0, alero=0.3, puertas=(), peto=0.35, subida=2.0, z=None):
    """Volumen con muros (y ventanas cada `ventanas` m), y cubierta plana con peto, a cuatro aguas o a dos aguas."""
    p = ccw(pts)
    z = base(p) - .15 if z is None else z
    lados = marcos_de(p, z)
    largo_max = max(range(len(lados)), key=lambda i: lados[i][1])
    for i, (f, l) in enumerate(lados):
        H = []
        P = None
        if (i == largo_max) if puertas == "larga" else (i in puertas):
            P = Hueco(l / 2, .16, min(2.2, l * .4), 2.5, prof=.22)
            H.append(P)
        V = []
        if ventanas and l > 3:
            n = max(1, int((l - 1) / ventanas))
            V = [h for h in rejilla(l, n, [1.15], 1.3, 1.25, prof=.14) if P is None or abs(h.a - P.a) > (h.w + P.w) / 2 + .3]
        m.muro(f, 0, l, 0, alto, H + V, muro, color)
        for h in V:
            m.ventana(f, h, "corredera", color="#5b554c", cortina=("nada", 0))
            m.alfeizar(f, h, "c_hormigon", "#bdb7a8")
        if P:
            m.puerta(f, P, hojas=2, color="#35302a", slot="c_pintura", tirador="c_hierro")
        m.caja(f, 0, l, 0, .35, 0, .03, "c_hormigon", "#9b958a", sin="atras")
    top = z + alto
    if techo == "plano":
        azotea(m, p, top - .02, cub, color_cub)
        for f, l in marcos_de(p, z):
            m.caja(f, -.05, l + .05, alto - .25, alto + peto, -.18, .08, "c_pintura", "#8f9296", sin="")
    else:
        c = p.mean(0)
        q = c + (p - c) * (1 + alero / np.maximum(np.linalg.norm(p - c, axis=1, keepdims=True), 1))
        if techo == "aguas" and len(p) == 4:
            i = largo_max
            a, b, cc, d = (q[(i + k) % 4] for k in range(4))
            r0, r1 = (d + a) / 2, (b + cc) / 2
            P3 = lambda v, h: [v[0], v[1], h]
            m.cuad([[P3(a, top), P3(b, top), P3(r1, top + subida), P3(r0, top + subida)], [P3(cc, top), P3(d, top), P3(r0, top + subida), P3(r1, top + subida)]], cub, color_cub)
            m.tri([[P3(b, top), P3(cc, top), P3(r1, top + subida)], [P3(d, top), P3(a, top), P3(r0, top + subida)]], muro, color)
        else:
            cima = [c[0], c[1], top + subida]
            m.tri([[[*a, top], [*b, top], cima] for a, b in zip(q, np.roll(q, -1, 0))], cub, color_cub)
        for f, l in marcos_de(q, top):
            m.caja(f, 0, l, -.16, .02, -.08, .02, "c_pintura", "#77726a", sin="")
    return z


def valla(m, linea, alto=2.4, paso=2.6, barrotes=.16, color="#4b4f4c", cerrada=False, travesanos=(.1, .55, .98)):
    """Valla metálica: postes, travesaños y varillas (las varillas solo de cerca)."""
    q = [np.asarray(p, float) for p in linea]
    if cerrada:
        q.append(q[0])
    P0, P1, V0, V1, T0, T1 = [], [], [], [], [], []
    for a, b in zip(q, q[1:]):
        L = np.linalg.norm(b - a)
        if L < .05:
            continue
        n = max(1, round(L / paso))
        pts = [a + (b - a) * k / n for k in range(n + 1)]
        zs = [suelo(*p) for p in pts]
        for p, z in zip(pts, zs):
            P0.append([*p, z])
            P1.append([*p, z + alto + .06])
        for (p, z), (r, w) in zip(zip(pts, zs), zip(pts[1:], zs[1:])):
            for t in travesanos:
                T0.append([*p, z + alto * t])
                T1.append([*r, w + alto * t])
            if barrotes:
                k = max(1, int(np.linalg.norm(r - p) / barrotes))
                for j in range(1, k):
                    s = p + (r - p) * j / k
                    zz = z + (w - z) * j / k
                    V0.append([*s, zz + alto * travesanos[0]])
                    V1.append([*s, zz + alto * travesanos[-1]])
    with m.en(0, 1):
        m.barras(P0, P1, .09, "c_hierro", color)
        m.barras(T0, T1, .045, "c_hierro", color)
    with m.en(2):
        m.barras(P0[::3], P1[::3], .12, "c_hierro", color)
    if V0:
        with m.en(0):
            m.barras(V0, V1, .016, "c_hierro", color, lados=3)


def jaula(m, pts, alto, paso=.55, color="#3d423e"):
    """Jaula de malla: paredes de alambres cruzados, techo en rejilla y tubos de estructura."""
    p = ccw(pts)
    z = base(p)
    for f, l in marcos_de(p, z):
        nv, nh = max(1, int(l / paso)), max(1, int(alto / paso))
        x, y = np.linspace(0, l, nv + 1), np.linspace(.4, alto, nh + 1)
        with m.en(0):
            m.barras(f.p(x, 0, 0), f.p(x, alto, 0), .014, "c_hierro", color, lados=3)
            m.barras(f.p(0 * y, y, 0), f.p(0 * y + l, y, 0), .014, "c_hierro", color, lados=3)
        with m.en(1):
            m.barras(f.p(x[::3], 0, 0), f.p(x[::3], alto, 0), .025, "c_hierro", color, lados=3)
            m.barras(f.p(0 * y[::3], y[::3], 0), f.p(0 * y[::3] + l, y[::3], 0), .025, "c_hierro", color, lados=3)
        n = max(1, round(l / 5))
        x = np.linspace(0, l, n + 1)
        m.barras(f.p(x, 0, 0), f.p(x, alto + .15, 0), .16, "c_hierro", "#56604f", lados=6)
        m.barras(f.p(0, alto, 0), f.p(l, alto, 0), .12, "c_hierro", "#56604f", lados=6)
        m.caja(f, 0, l, 0, .4, -.2, .1, "c_hormigon", "#8f877a", sin="")
    c = p.mean(0)
    cima = [c[0], c[1], z + alto * 1.3]
    for a, b in zip(p, np.roll(p, -1, 0)):
        A, B = np.array([*a, z + alto]), np.array([*b, z + alto])
        m.barras([A], [cima], .1, "c_hierro", "#56604f", lados=5)
        n = max(2, int(np.linalg.norm(B - A) / 1.1))
        t = np.linspace(0, 1, n + 1)[:, None]
        with m.en(0):
            m.barras(A + (B - A) * t, np.tile(cima, (n + 1, 1)), .012, "c_hierro", color, lados=3)
            for s in np.linspace(.2, .8, 4):
                m.barras([A + (np.array(cima) - A) * s], [B + (np.array(cima) - B) * s], .012, "c_hierro", color, lados=3)


def roca_base(semilla):
    """Peñasco unidad (radio 1) de hormigón proyectado: un icosaedro subdividido y deformado."""
    t = (1 + 5 ** .5) / 2
    V = [(-1, t, 0), (1, t, 0), (-1, -t, 0), (1, -t, 0), (0, -1, t), (0, 1, t), (0, -1, -t), (0, 1, -t), (t, 0, -1), (t, 0, 1), (-t, 0, -1), (-t, 0, 1)]
    F = [(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8), (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)]
    V = [np.array(v, float) / np.linalg.norm(v) for v in V]
    for _ in range(2):
        medio, G = {}, []
        for a, b, c in F:
            def mid(i, j):
                k = (min(i, j), max(i, j))
                if k not in medio:
                    v = V[i] + V[j]
                    medio[k] = len(V)
                    V.append(v / np.linalg.norm(v))
                return medio[k]
            ab, bc, ca = mid(a, b), mid(b, c), mid(c, a)
            G += [(a, ab, ca), (b, bc, ab), (c, ca, bc), (ab, bc, ca)]
        F = G
    r = np.random.default_rng(semilla)
    V = np.array(V)
    d = r.normal(size=(14, 3))
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    k = 1 + ((np.maximum(V @ d.T, 0) ** 6) * r.uniform(-.35, .35, 14)).sum(1) + r.uniform(-.07, .07, len(V))
    V = V * k[:, None]
    V[:, 2] = np.maximum(V[:, 2], -.25)
    return V, np.array(F)


ROCAS = [[], [], []]


def roquedo(linea, alto=2.2, ancho=1.8, paso=1.7):
    """Fila de peñascos a lo largo de una línea."""
    q = [np.asarray(p, float) for p in linea]
    for a, b in zip(q, q[1:]):
        L = np.linalg.norm(b - a)
        for k in range(max(1, int(L / paso))):
            p = a + (b - a) * (k + AZ.random() * .5) / max(1, int(L / paso)) + AZ.normal(0, .25, 2)
            ROCAS[AZ.integers(3)].append((p[0], p[1], suelo(*p) + .1, AZ.uniform(0, 360), ancho * AZ.uniform(.6, 1.15) * (alto / 2.2)))


def aro_piedra(m, pts, alto=.45, grueso=.4, color="#b9b2a2", z=None):
    p = ccw(pts)
    z = base(p) if z is None else z
    for f, l in marcos_de(p, z):
        m.caja(f, -.05, l + .05, -.2, alto, -grueso / 2, grueso / 2, "c_piedra", color, sin="abajo")


# ============================================================ entrada
m = pz.malla("zoo_entrada")
ec = np.array([47.0, -620.0])
u = np.array([15.0, -14.0])
u /= np.linalg.norm(u)                                            # a lo largo de la fachada de entrada (NO -> SE)
n = np.array([-u[1], u[0]])                                       # hacia fuera (nordeste)
z = suelo(*ec)
f = Marco((*(ec - u * 11), z), u)
if np.dot(f.n[:2], n) < 0:
    f = Marco((*(ec + u * 11), z), -u)
# sin prueba de un pórtico ni de taquillas monumentales: dos casetas sobrias y los torniquetes
for k, a0 in enumerate((5.0, 14.6)):
    g = f.mueve(a0, 0, 0)
    pts = [g.p(0, 0, -2.2)[:2], g.p(2.4, 0, -2.2)[:2], g.p(2.4, 0, .2)[:2], g.p(0, 0, .2)[:2]]
    edificio(m, pts, 2.7, "c_ladrillo_pardo", "#9a6a4e", cub="c_cubierta_clara", color_cub="#d8d9d4", peto=.2, z=z - .1)
    m.ventana(g, Hueco(1.2, 1.0, 1.1, 1.1, prof=.05), "fija", color="#e8e2d0", c=.24, cortina=("nada", 0))
    cartel(m, g, 1.2, 2.2, 1.7, "taquillas", .3)
    apunta(f"entrada_caseta_{k}", pts, 2.9, "Caseta de cobro supuesta")
for a in np.arange(8.2, 14.0, 1.4):                                # torniquetes
    m.caja(f, a - .09, a + .09, 0, 1.0, -.75, -.25, "c_pintura", "#9a9d9e", sin="abajo")
    c0 = f.p(a, .95, -.5)
    for g_ in (90, 210, 330):
        d = f.u * math.cos(math.radians(g_)) + f.k * math.sin(math.radians(g_)) * .6 + f.n * .25
        m.barras([c0], [c0 + d * .5], .04, "c_pintura", "#b8bbbd", lados=6)
cartel_suelto(m, *(ec - u * 8.5 + n * 2.2), math.degrees(math.atan2(n[1], n[0])), 4.0, "zoo", 1.5)
for a, b in ((ec - u * 11, ec - u * 6), (ec + u * 6, ec + u * 11)):
    valla(m, [a, b], alto=2.3)
cartel_suelto(m, *(ec + u * 8.5 + n * 2.2), math.degrees(math.atan2(n[1], n[0])), 2.2, "precios", .8)

# parterre ovalado entre el acuario y el estanque (aérea de 1982 en Cite; se ve en la de 1995)
aro_piedra(m, camino("parterre ovalado de la explanada"), .3, .35, "#bdb6a6")

# quiosco redondo (comida y aseos): muro de ladrillo y cubierta cónica clara
cx, cy = -45.1, -632.3
zk = base(circ(cx, cy, 8))
edificio(m, circ(cx, cy, 8.0, 20), 3.3, "c_ladrillo_pardo", "#a97a5e", puertas=(2, 7, 12, 17), peto=0, z=zk - .1)
m.torno((cx, cy, zk), [(11.6, 3.1), (11.6, 3.55)], "c_pintura", "#b9bcb6", n=40, suave=0)
m.torno((cx, cy, zk), [(11.6, 3.55), (5.0, 5.9), (.3, 7.9), (0, 7.9)], "c_cubierta_clara", "#dfe2e0", n=40)
m.torno((cx, cy, zk), [(11.55, 3.1), (8.0, 3.2)][::-1], "c_pintura", "#8a867c", n=40)
for t in np.linspace(0, 2 * math.pi, 16, endpoint=False):
    p = (cx + 10.9 * math.cos(t), cy + 10.9 * math.sin(t))
    m.barras([[*p, suelo(*p)]], [[*p, zk + 3.2]], .14, "c_pintura", "#6f6a60", lados=8)
apunta("quiosco_redondo_entrada", circ(cx, cy, 11.6, 20), 7.9, "Casa con la aérea")

# acuario Kipp: ladrillo, alero de chapa vertical, cono bajo y linterna
cx, cy = 9.0, -585.0
za = base(circ(cx, cy, 16)) - .1
n_ = 48
pared = ccw(circ(cx, cy, 16.0, n_))
for i, (f_, l) in enumerate(marcos_de(pared, za)):
    puerta = abs(math.degrees(math.atan2(-f_.n[1], f_.n[0])) - 90) < 4      # mira al sur
    H = [Hueco(l / 2, .15, min(1.9, l - .2), 2.6, prof=.3)] if puerta else []
    m.muro(f_, 0, l, 0, 4.2, H, "c_ladrillo_pardo", "#a9765c")
    if H:
        m.puerta(f_, H[0], hojas=2, color="#2c3134", slot="c_pintura", tirador="c_hierro")
for f_, l in marcos_de(ccw(circ(cx, cy, 17.6, 96)), za):           # alero de lamas
    m.caja(f_, .03, l - .03, 3.7, 5.3, -.12, .06, "c_pintura", "#7d8795", sin="")
    with m.en(0):
        m.caja(f_, l / 2 - .03, l / 2 + .03, 3.7, 5.3, .06, .14, "c_pintura", "#6c7583", sin="atras")
m.torno((cx, cy, za), [(16.0, 3.75), (17.55, 3.75)][::-1], "c_pintura", "#6a6f78", n=96)
m.torno((cx, cy, za), [(17.55, 5.25), (5.6, 7.4), (5.4, 7.5)], "c_cubierta_clara", "#e4e6e4", n=64)
m.torno((cx, cy, za), [(5.4, 7.45), (5.4, 8.3), (5.7, 8.35), (.2, 9.6), (0, 9.6)], "c_cubierta_clara", "#d5d8d6", n=40, suave=30)
# pórtico sur con el rótulo
f_ = Marco((cx - 5, cy - 18.1, za), (1, 0))
m.caja(f_, 0, 10, 2.9, 4.7, -.6, 0, "c_ladrillo_pardo", "#a9765c", sin="")
for a in (.3, 9.7):
    m.caja(f_, a - .3, a + .3, 0, 2.9, -.6, 0, "c_ladrillo_pardo", "#a9765c", sin="abajo")
m.caja(f_, -.1, 10.1, 4.7, 4.95, -2.2, .1, "c_hormigon", "#b9b4a8", sin="")
cartel(m, f_, 5, 3.2, 7.6, "kipp", .08)
apunta("acuario_kipp", circ(cx, cy, 17.6, 24), 9.6, "Centro movido 1,6 m al este respecto al inventario; diámetro 35 m según la aérea")

# leones marinos: vaso azul con brocal, rocas y barandilla
pil = rect(10, -690, 16, 16)                                # vaso de la aérea de 1983
zp = base(pil)
aro_piedra(m, pil, .55, .6, "#c6bfae", zp)
T = triangular(ccw(pil))
m.tri(np.column_stack([ccw(pil), np.full(len(pil), zp + .05)])[T], "c_pintura", "#3f6fa0")
with m.en(0, 1):
    for f_, l in marcos_de(ccw(pil), zp):
        m.plano(f_, 0, l, .05, .55, -.31, "c_pintura", "#3f6fd0") if False else None
fuera = [(-1, -679), (21, -679), (21, -701), (-1, -701)]
valla(m, fuera[1:] + fuera[:2], alto=1.05, paso=2.0, barrotes=.14, color="#3f4a42", travesanos=(.12, .98))
roquedo([(2, -697), (7, -699), (12, -696)], 1.6, 1.3)
apunta("leones_marinos", pil, .55, "Vaso calcado del de la ortofoto de 1983; la marina de 1989 no existía")

# ============================================================ centro: estanque, casas
m = pz.malla("zoo_casas")
est = camino("estanque central")
aro_piedra(m, est, .4, .5, "#bdb6a6")

# aves tropicales: nave norte, cuerpo central con lucernario y nave sur
a1 = rect(-37.8, -741.5, 17, 15)
edificio(m, a1, 4.6, "c_ladrillo_pardo", "#a08264", puertas=(1,), cub="c_cubierta_clara", color_cub="#e2e2d8")
a2 = rect(-37.3, -764, 16, 27)
za2 = edificio(m, a2, 4.0, "c_ladrillo_pardo", "#a08264", techo="aguas", cub="c_pintura", color_cub="#66807c", subida=3.6, alero=.2)
for k in np.arange(-776, -751, 2.4):                                # perfiles del lucernario
    m.barras([[-45.4, k, za2 + 4.05], [-29.2, k, za2 + 4.05]], [[-37.3, k, za2 + 7.65], [-37.3, k, za2 + 7.65]], .09, "c_pintura", "#d5d8d2")
a3 = rect(-36, -785, 13, 14)
edificio(m, a3, 4.2, "c_ladrillo_pardo", "#a08264", cub="c_cubierta_clara", color_cub="#dcddd4", ventanas=3.5)
f_ = Marco((-29.25, -748, base(a1)), (0, 1))
cartel(m, f_, 4.5, 2.9, 5.0, "aves", .1)
apunta("casa_aves_tropicales", rect(-37.5, -763, 17, 58), 7.6, "Tres cuerpos según la cubierta de la aérea")

# reptiles (planta en L)
rep = INV["casa_reptiles"]["poligono_local"]
rep = [p[:2] for p in rep]
zr = edificio(m, rep, 4.4, "c_ladrillo_pardo", "#a87a5e", puertas=(), cub="c_cubierta_clara", color_cub="#c4c6c0")
f_ = Marco((46, -748, zr), (0, -1))
H = Hueco(16, .16, 2.4, 2.6, prof=.1)
m.puerta(f_, H, hojas=2, color="#2e3a30", slot="c_pintura", tirador="c_hierro", c=.2)
from PIL import Image as _I, ImageDraw as _D, ImageFont as _F
_g = _F.truetype("C:/Windows/Fonts/arialbd.ttf", 40)
_c = _I.new("1", (220, 56))
_D.Draw(_c).text((2, 2), "Reptiles", font=_g, fill=1)
_c = np.array(_c.crop(_c.getbbox()))
PX = .68 / _c.shape[0]                                              # letras de 68 cm de alto y 5 cm de relieve
ancho_ = _c.shape[1] * PX
for fila in range(_c.shape[0]):
    x = 0
    while x < _c.shape[1]:
        if _c[fila, x]:
            x1 = x
            while x1 < _c.shape[1] and _c[fila, x1]:
                x1 += 1
            b1 = 3.75 - fila * PX
            m.caja(f_, 16 - ancho_ / 2 + x * PX, 16 - ancho_ / 2 + x1 * PX, b1 - PX, b1, 0, .05, "c_pintura", "#efe9da", sin="atras")
            x = x1
        else:
            x += 1
# llagas horizontales muy marcadas y dos yucas de copa redonda ante el rótulo (película de 1981, 0:82-0:88)
with m.en(0):
    for f2, l in marcos_de(ccw(rep), zr):
        for h in np.arange(.3, 4.3, .3):
            m.plano(f2, 0, l, h, h + .05, .012, "c_hormigon", "#5a463a")
for a in (12.4, 19.6):
    o = f_.p(a, 0, 1.3)
    m.barras([o], [o + [0, 0, 2.15]], .26, "c_madera", "#6a5a44", lados=9)
    cima = o + [0, 0, 2.25]
    V_ = AZ.normal(size=(420, 3))
    V_ /= np.linalg.norm(V_, axis=1, keepdims=True)
    m.barras(cima + V_ * .12, cima + V_ * AZ.uniform(.7, .85, (420, 1)), .055, "c_pintura", "#4f6436", lados=3)
    m.barras(cima + V_[:90] * .12, cima + V_[:90] * [.6, .6, .5], .08, "c_pintura", "#6d7f48", lados=3)
for cx_, cy_ in ((55, -756), (60, -764), (54, -772), (63, -786)):
    m.prisma(rect(cx_, cy_, 3.2, 2.4), zr + 4.4, zr + 5.1, "c_pintura", "#c8cbc6")
apunta("casa_reptiles", rep, 4.8, "Como el inventario")

# mamíferos pequeños: cubierta oscura con lucernarios
mam = [(44, -653), (62, -654), (74, -668), (74, -700), (47, -701), (42, -678)]
zm = edificio(m, mam, 4.4, "c_ladrillo_pardo", "#9d7a5c", puertas=(3,), cub="c_cubierta_clara", color_cub="#4c5054")
for cx_, cy_, w, h_ in ((58, -657, 4, 4), (66, -663, 3, 5), (68, -667, 3, 3), (55, -680, 3, 4), (68, -681, 3, 4), (68, -690, 3.5, 4), (57, -696, 3, 3), (62, -696, 3, 3)):
    m.prisma(rect(cx_, cy_, w, h_), zm + 4.4, zm + 5.2, "c_pintura", "#9aa0a0", color_tapa="#cfd6d8")
for f_, l in marcos_de(ccw(mam), zm):
    if f_.n[0] < -.8 and l > 15:
        cartel(m, f_, l / 2, 2.9, 5.5, "mamiferos", .12)
apunta("mundo_pequenos_mamiferos", mam, 5.2, "La cubierta de la aérea es un rectángulo de unos 40 x 49 m, algo al este de la huella del inventario")

# naves del lado oeste del estanque: pajareras cubiertas y aviario en V
for ident, pts, alto, col in (("pajarera_oeste", rect(-80, -735, 37, 9), 3.6, "#eef0ee"), ("pajarera_oeste_b", rect(-77, -744.5, 40, 3.2), 2.8, "#f0f2f0"),
                              ("aves_norte_a", rect(-37, -669, 6, 25, 38), 3.4, "#e0e2de"), ("aves_norte_b", rect(-65.5, -672, 5.5, 29, -6), 3.6, "#e6e8e2")):
    edificio(m, pts, alto, "c_estuco", "#b3a890", color_cub=col, puertas="larga")
    apunta(ident, pts, alto, "Cubierta blanca de la aérea")

# ============================================================ concesión central y puestos de comida
m = pz.malla("zoo_concesion")
cx, cy = -74.9, -883.9
zc = base(circ(cx, cy, 20))
m.torno((cx, cy, zc), [(22.0, 3.55), (9.0, 3.85)][::-1] if False else [(22.0, 3.6), (9.0, 3.95)], "c_cubierta_clara", "#e8e8e2", n=56, suave=0)
m.torno((cx, cy, zc), [(22.0, 3.1), (22.0, 3.6)], "c_pintura", "#9c4a3a", n=56, suave=0)
m.torno((cx, cy, zc), [(9.0, 3.95), (9.0, 3.3)], "c_pintura", "#9c4a3a", n=40, suave=0)
m.torno((cx, cy, zc), [(9.0, 3.3), (22.0, 3.1)], "c_pintura", "#cfc8b8", n=56, suave=0)
for r, k in ((21.3, 28), (9.7, 12)):
    for t in np.linspace(0, 2 * math.pi, k, endpoint=False):
        p = (cx + r * math.cos(t), cy + r * math.sin(t))
        m.barras([[*p, suelo(*p)]], [[*p, zc + 3.35]], .18, "c_pintura", "#e4ddca", lados=8)
for g0 in (10, 100, 190, 280):                                      # cuatro cuerpos de servicio en arco
    ts = np.radians(np.linspace(g0, g0 + 55, 6))
    arco = [(cx + 18 * math.cos(t), cy + 18 * math.sin(t)) for t in ts] + [(cx + 12 * math.cos(t), cy + 12 * math.sin(t)) for t in ts[::-1]]
    edificio(m, arco, 3.2, "c_ladrillo_pardo", "#a97a5e", peto=0, puertas=(2,), ventanas=2.4, z=zc - .1)
apunta("concesion_central", circ(cx, cy, 22, 24), 3.9, "Anillo de 44 m con patio de 18 m")

cx, cy = 94.3, -933.8
zq = base(circ(cx, cy, 7))
edificio(m, circ(cx, cy, 6.0, 16), 3.2, "c_estuco", "#c3b394", peto=0, puertas=(0, 4, 8, 12), ventanas=1.7, z=zq - .1)
m.torno((cx, cy, zq), [(9.4, 3.0), (9.4, 3.4), (.2, 6.4), (0, 6.4)], "c_cubierta_clara", "#e2e3dc", n=36, suave=0)
m.torno((cx, cy, zq), [(6.0, 3.1), (9.4, 3.0)], "c_pintura", "#8a867c", n=36)
apunta("quiosco_comida_este", circ(cx, cy, 9.4, 16), 6.4, "Casa con la aérea")

edificio(m, rect(-91.2, -1121, 6, 4.5, 30), 3.0, "c_estuco", "#c3b394", techo="cuatro", cub="c_cubierta_clara", color_cub="#7c4a38", puertas=(0,), ventanas=2.2, alero=.8, subida=1.3)

# ============================================================ felinos, osos, establos
m = pz.malla("zoo_fieras")
fel = rect(10.5, -946.5, 57, 11)                              # construcción rayada de la aérea de 1983: x -18..39, y -928..-952
edificio(m, fel, 4.0, "c_estuco", "#b9ab8c", cub="c_cubierta_clara", color_cub="#e8e8e0", puertas=(0,))
apunta("felinos_casa", fel, 4.4, "Cubierta blanca alargada de la aérea")
for k in range(6):
    jaula(m, rect(-12.9 + k * 6.7, -934.5, 6.4, 12), 3.6, paso=.5)
for ident, pts, alto in (("granero_sur", rect(-51, -1093.5, 15, 13, 8), 3.8),):
    edificio(m, pts, alto, "c_estuco", "#aa9c80", cub="c_cubierta_clara", color_cub="#e6e6dc", puertas="larga")
    apunta(ident, pts, alto, "Cubierta blanca de la aérea; uso supuesto")


def foso(linea, alto=2.4):
    """Muro de fondo de roca artificial y peñascos."""
    roquedo(linea, alto, 1.9, 1.5)
    roquedo([(x + 1.2, y + .6) for x, y in linea], alto * .6, 1.6, 2.6)


def anillo(nombre, alto=1.1):
    valla(m, camino(nombre), alto=alto, paso=2.0, barrotes=.15, color="#3f4a42", cerrada=True, travesanos=(.12, .98))


anillo("foso de los osos")
foso([(-22, -980), (0, -977), (20, -977), (38, -986)], 2.6)
anillo("pradera de los rinocerontes")
# elefantes antes de 1994: patio de arena y casetas de la ortofoto de 17/02/1983 (instalación de 1952, ampliada)
m = pz.malla("zoo_elefantes")
patio = [(80, -718), (128, -716), (135, -760), (138, -835), (116, -832), (106, -800), (80, -794)]
# qué lado del patio es cada cosa no está probado: foso hacia el paseo (oeste), troncos en los demás
for p0, p1 in zip(patio[:5], patio[1:5]):                             # norte, este y sur: empalizada
    p0, p1 = np.array(p0, float), np.array(p1, float)
    L = np.linalg.norm(p1 - p0)
    for t in np.arange(0, L, .46):
        p = p0 + (p1 - p0) * t / L
        h = AZ.uniform(4.6, 5.4)
        m.barras([[*p, suelo(*p) - .1]], [[*p, suelo(*p) + h]], .4, "c_madera", "#4c3d2e", lados=6)
for p0, p1 in zip(patio[4:], patio[5:] + patio[:1]):                  # oeste: foso, bordillo y murete
    p0, p1 = np.array(p0, float), np.array(p1, float)
    d = (p1 - p0) / np.linalg.norm(p1 - p0)
    nn = np.array([d[1], -d[0]])
    if nn[0] > 0:
        nn = -nn                                                      # hacia el público
    z0 = max(suelo(*p0), suelo(*p1))
    m.prisma([p0, p1, p1 + nn * 1.8, p0 + nn * 1.8], z0 - .1, z0 + .04, "c_hormigon", "#2e2b27")
    for o0, o1, h, col in ((0.0, .25, .22, "#cfcabd"), (1.8, 2.15, .85, "#b9b5a9")):
        m.prisma([p0 + nn * o0, p1 + nn * o0, p1 + nn * o1, p0 + nn * o1], z0 - .1, z0 + h, "c_hormigon", col)
for k, (pts, alto) in enumerate(((rect(95, -770, 13, 11), 5.0), (rect(110, -771, 5, 18), 3.4))):
    edificio(m, pts, alto, "c_hormigon", "#b0a089", cub="c_cubierta_clara", color_cub="#d4d6d0", puertas="larga")
    apunta(f"establo_elefantes_1983_{k}", pts, alto + .4, "Caseta de la ortofoto de 1983; alzado supuesto")
roquedo([(112, -806), (120, -812), (128, -812)], 1.6, 1.4)
cartel_suelto(m, 77, -760, 180, 2.6, "elefantes", 1.2)

# casa en cruz al final del estanque (ortofoto de 17/02/1983); casa de primates (jaulas curvas y muros crema en un vídeo de 1991)
m = pz.malla("zoo_casa_cruz")
for k, (pts, alto) in enumerate(((rect(-15.5, -833, 38, 13), 4.2), (rect(34.5, -833, 35, 13), 4.2), (rect(10, -830, 25, 34), 5.0))):
    edificio(m, pts, alto, "c_estuco", "#d9ceb0", cub="c_cubierta_clara", color_cub="#d8d9d4", ventanas=3.5, puertas=(0,))
    apunta(f"casa_cruz_{k}", pts, alto + .4, "Planta de la ortofoto de 1983; alzado y uso supuestos")
for cx_, g0 in ((-34.5, 90), (52, -90)):                               # jaulas curvas en los dos extremos
    arco = [(cx_ + 6.5 * math.cos(math.radians(g)), -833 + 6.5 * math.sin(math.radians(g))) for g in np.linspace(g0, g0 + 180, 13)]
    valla(m, arco, alto=3.8, paso=1.7, barrotes=.14, color="#4b4f4c", travesanos=(.04, .55, .99))
    zz = suelo(cx_, -833)
    m.torno((cx_, -833, zz), [(6.7, 3.8), (6.7, 4.1), (.2, 4.6), (0, 4.6)], "c_cubierta_clara", "#d8d9d4", n=24, suave=0)
edificio(m, circ(10, -812, 8, 20), 3.6, "c_estuco", "#d9ceb0", cub="c_cubierta_clara", color_cub="#e2e2dc", z=base(circ(10, -812, 8)) - .1)

# ============================================================ flamencos (pajarera de 1926): hormigón imitación madera
m = pz.malla("zoo_flamencos")
anillo("flamencos")
zz = suelo(-80, -769)
m.torno((-80, -769, zz), [(2.6, 0), (2.1, .6), (1.8, 2.2), (2.0, 3.1), (1.5, 3.0), (1.3, 2.3)], "c_hormigon", "#8b8275", n=18, suave=25)
for t in range(9):                                                  # raíces y ramas de «faux bois»
    a = t * 2 * math.pi / 9
    d = np.array([math.cos(a), math.sin(a), 0])
    o = np.array([-80, -769, zz])
    m.barras([o + d * 1.9 + [0, 0, .9], o + d * 2.9 + [0, 0, .25]], [o + d * 2.9 + [0, 0, .25], o + d * 3.9], [.55, .35], "c_hormigon", "#857c6f", lados=7)
    if t % 2 == 0:
        m.barras([o + d * 1.7 + [0, 0, 2.4]], [o + d * 3.0 + [0, 0, 3.6]], .28, "c_hormigon", "#8b8275", lados=6)
roquedo([(-95, -764), (-90, -761), (-84, -763)], 1.4, 1.2)
poza = circ(-72, -772, 6, 18)
aro_piedra(m, poza, .25, .7, "#8f877a")
m.tri(np.column_stack([ccw(poza), np.full(len(poza), suelo(-72, -772) + .12)])[triangular(ccw(poza))], "c_pintura", "#3d5a50")

# ============================================================ zoo infantil antiguo (1968)
m = pz.malla("zoo_infantil")
gr = rect(-34, -1131, 14, 9, 25)
edificio(m, gr, 3.4, "c_madera", "#9c4035", techo="aguas", cub="c_cubierta_clara", color_cub="#6a6258", subida=2.6, alero=.6, puertas="larga", ventanas=3.0)
apunta("infantil_granero", gr, 6.0, "Supuesto: zona de contacto con animales de granja")
for cx_, cy_, g_ in ((-84, -1134, 40), (-18, -1138, -30), (-63, -1150, 5)):
    edificio(m, rect(cx_, cy_, 5, 4, g_), 2.4, "c_pintura", "#d8c890", techo="cuatro", cub="c_cubierta_clara", color_cub="#8c4a38", puertas=(0,), alero=.6, subida=1.4)
for nombre in ("corral del zoo infantil (este)", "corral del zoo infantil (oeste)", "corral del zoo infantil (centro)"):
    valla(m, camino(nombre), alto=1.0, paso=1.8, barrotes=0, color="#d8d2c0", cerrada=True, travesanos=(.5, .97))
pf = circ(-45, -1137, 5.5, 20)                                      # piscina de las focas comunes
aro_piedra(m, pf, .6, .5, "#b9b2a2")
m.tri(np.column_stack([ccw(pf), np.full(len(pf), suelo(-45, -1137) + .3)])[triangular(ccw(pf))], "c_pintura", "#3a6a90")
roquedo([(-46, -1135), (-43, -1136)], 1.2, 1.1)
cartel_suelto(m, -23, -1110, 60, 2.6, "infantil", 1.6)

# corrales: malla de simple torsión con las puntas retorcidas arriba y tubo oscuro horizontal (película de 1981)
def texturas_torsion():
    """Malla de simple torsión: rombo de 5 cm y alambre galvanizado de 3,5 mm; el alfa es la máscara."""
    N, paso, radio = 512, 64, 1.6
    y, x = np.mgrid[0:N, 0:N] + .5
    s1 = (((x + y) + paso / 2) % paso - paso / 2) / math.sqrt(2)
    s2 = (((x - y) + paso / 2) % paso - paso / 2) / math.sqrt(2)
    uno = np.abs(s1) <= np.abs(s2)
    s = np.where(uno, s1, s2)
    h = np.clip(s / (radio + .5), -1, 1)
    nz = np.sqrt(1 - h * h)
    nx, ny = h / math.sqrt(2), np.where(uno, -h, h) / math.sqrt(2)

    def guardar(nombre, alfa, nx, ny, nz):
        tono = (.72 + .28 * nz)[..., None] * np.array([158, 164, 163.0])
        _I.fromarray(np.dstack([tono, alfa * 255]).clip(0, 255).astype(np.uint8), "RGBA").save(Z / "tex" / f"{nombre}.png")
        _I.fromarray(((np.dstack([nx, ny, nz]) + 1) * 127.5).clip(0, 255).astype(np.uint8), "RGB").save(Z / "tex" / f"{nombre}_n.png")

    guardar("torsion", np.clip(radio + .5 - np.abs(s), 0, 1), nx, ny, nz)
    # puntas: cada dos alambres se retuercen juntos y asoman 7 cm por encima
    y, x = np.mgrid[0:64, 0:N] + .5
    dx = (x % paso) - paso / 2
    onda = 2.6 * np.sin(y * math.pi / 11)
    d = np.where(np.abs(dx - onda) <= np.abs(dx + onda), dx - onda, dx + onda)
    alfa = np.clip(radio + .5 - np.abs(d), 0, 1) * (y > 6 + 5 * ((x // paso) % 2))
    h = np.clip(d / (radio + .5), -1, 1)
    guardar("torsion_puntas", alfa, h, h * 0, np.sqrt(1 - h * h))


texturas_torsion()
T_MALLA = 512 * .0707106781 / 64                                     # metros que mide la baldosa
for ranura, tex in (("zoo_torsion", "torsion"), ("zoo_torsion_puntas", "torsion_puntas")):
    pz.material(ranura, tipo="recortado", color=f"tex/{tex}.png", normal=f"tex/{tex}_n.png", color_vertice=True, lado_m=T_MALLA, media=[.34, .37, .36], rugosidad=0.45, metal=0.6)


def torsion(m, linea, alto=1.9, cerrada=True):
    pts = np.array(list(linea) + ([linea[0]] if cerrada else []), float)[:, :2]
    s0 = 0.0
    for a, b in zip(pts[:-1], pts[1:]):
        L = float(np.linalg.norm(b - a))
        if L < .05:
            continue
        d = (b - a) / L
        k = max(1, int(round(L / 3.0)))
        P = [a + d * (L * t / k) for t in range(k + 1)]
        zs = [suelo(*p) for p in P]
        with m.en(0, 1):
            m.barras([[*p, z] for p, z in zip(P, zs)], [[*p, z + alto] for p, z in zip(P, zs)], .06, "c_hierro", "#4a4d4c", lados=6)
        with m.en(2):
            m.barras([[*P[0], zs[0]]], [[*P[0], zs[0] + alto]], .06, "c_hierro", "#4a4d4c", lados=3)
        for i in range(k):
            p, q, za, zb = P[i], P[i + 1], zs[i], zs[i + 1]
            u0, u1 = s0 / T_MALLA, (s0 + L / k) / T_MALLA
            v1 = (alto - .03) / T_MALLA
            m.cuad([[[*p, za + .03], [*q, zb + .03], [*q, zb + alto], [*p, za + alto]]], "zoo_torsion", "#ffffff", UV=[[[u0, 0], [u1, 0], [u1, v1], [u0, v1]]])
            with m.en(0):
                m.cuad([[[*p, za + alto], [*q, zb + alto], [*q, zb + alto + .07], [*p, za + alto + .07]]], "zoo_torsion_puntas", "#ffffff", UV=[[[u0, 0], [u1, 0], [u1, 1], [u0, 1]]])
            with m.en(0, 1):
                m.barras([[*p, za + alto * .8]], [[*q, zb + alto * .8]], .07, "c_hierro", "#33302c", lados=6)
            with m.en(2):
                m.barras([[*p, za + alto * .8]], [[*q, zb + alto * .8]], .07, "c_hierro", "#33302c", lados=3)
            s0 += L / k


def cobertizo(m, cx, cy, ancho, fondo, giro):
    """Abierto por delante, cubierta casi plana de canto claro, puntales en diagonal y panel de tablas claras."""
    c_, s_ = math.cos(math.radians(giro)), math.sin(math.radians(giro))
    f = Marco((cx - c_ * ancho / 2, cy - s_ * ancho / 2, suelo(cx, cy)), (c_, s_))
    m.caja(f, 0, ancho, 0, 2.6, -fondo / 2 - .12, -fondo / 2, "c_madera", "#a89273", sin="")
    for a in (0, ancho - .12):
        m.caja(f, a, a + .12, 0, 2.4, -fondo / 2, 0, "c_madera", "#a89273", sin="")
    m.caja(f, -.4, ancho + .4, 2.55, 2.75, -fondo / 2 - .3, fondo / 2 + .5, "c_pintura", "#cfccc0", sin="")
    for a in np.linspace(.15, ancho - .15, 3):
        m.barras([f.p(a, 0, fondo / 2)], [f.p(a, 2.55, fondo / 2)], .14, "c_madera", "#8a755a", lados=6)
        m.barras([f.p(a, 1.7, fondo / 2)], [f.p(min(a + .8, ancho), 2.55, fondo / 2)], .1, "c_madera", "#8a755a", lados=6)
    for k in range(8):
        m.caja(f, .3 + k * .2, .47 + k * .2, 0, 2.0, fondo / 2 - .1, fondo / 2 - .04, "c_madera", "#c4b08c", sin="")


m = pz.malla("zoo_corrales")
for c in CAMINOS:
    if c["nombre"].startswith(("corral de", "corral oeste", "corral suroeste", "corral este", "prado del")):
        torsion(m, c["poligono"])
for cx_, cy_, w, h_, g_ in ((-152, -727, 12, 6, -38), (-199, -779, 14, 4, -28), (83, -962, 9, 6, 40), (52, -1022, 8, 5, 55), (-133, -932, 8, 12, 5)):
    cobertizo(m, cx_, cy_, w, h_, g_)

# ============================================================ valla perimetral, por cuartos
lin = [np.array(p[:2], float) for p in INV["zoo_perimetro"]["linea_local"]]
denso = []
for a, b in zip(lin, lin[1:]):
    k = max(1, int(np.linalg.norm(b - a) / 2.6))
    denso += [a + (b - a) * j / k for j in range(k)]
libre = lambda p: np.linalg.norm(p - ec) > 13 and np.linalg.norm(p - (9, -585)) > 24
tramos, t = [], []
for p in denso + [denso[0]]:
    if libre(p):
        t.append(p)
    elif t:
        tramos.append(t)
        t = []
if t:
    tramos.append(t)
trozos = [tr[i:i + 101] for tr in tramos for i in range(0, len(tr) - 1, 100)]
for k, tr in enumerate(trozos):
    torsion(pz.malla(f"zoo_valla{k}"), tr, alto=2.3, cerrada=False)
m = pz.malla("zoo_valla_entrada")
ac = np.array([9.0, -585.0])
for tr in tramos:                                                  # los cabos de la valla se cierran contra el acuario
    for p in (tr[0], tr[-1]):
        d = np.linalg.norm(p - ac)
        if d < 30:
            valla(m, [p, ac + (p - ac) * 16.1 / d], alto=2.3)
for a, b in ((ec - u * 13, ec - u * 11), (ec + u * 11, ec + u * 13)):
    valla(m, [a, b], alto=2.3)

# ============================================================ lo que se ve en la aérea de 17/02/1983 (uso sin identificar)
def sobre_suelo(m, pts, alza, slot, color, paso=3.5):
    """Losa que sigue el terreno."""
    pend = [np.array([pts[i] for i in t], float) for t in triangular(ccw(pts))]
    while pend:
        t = pend.pop()
        lados = np.linalg.norm(t - np.roll(t, -1, 0), axis=1)
        i = int(np.argmax(lados))
        if lados[i] > paso:
            a, b, c = t[i], t[(i + 1) % 3], t[(i + 2) % 3]
            med = (a + b) / 2
            pend += [np.array([a, med, c]), np.array([med, b, c])]
            continue
        m.tri(np.array([[(*q, suelo(*q) + alza) for q in t]]), slot, color)


m = pz.malla("zoo_hallazgos_1983")
# Z6-08: anillo de unos 27 m (interior 13 m) con sus dos bordillos
dentro_, fuera_ = circ(10, -912, 6.5, 36), circ(10, -912, 13.5, 36)
for i in range(36):
    j = (i + 1) % 36
    sobre_suelo(m, [dentro_[i], fuera_[i], fuera_[j], dentro_[j]], .16, "c_hormigon", "#c3beb0")
aro_piedra(m, fuera_, .5, .45, "#a9a395")
aro_piedra(m, dentro_, .5, .45, "#a9a395")
# Z6-09: líneas de valla de las praderas, casilla clara y mancha redonda
for a, b in (((8, -1063), (46, -1081)), ((10, -1093), (31, -1098))):
    valla(m, [a, b], alto=1.3, barrotes=0, color="#8d8a80")
edificio(m, rect(35, -1102, 6, 8, -20), 2.6, "c_estuco", "#d9ceb0", cub="c_cubierta_clara", color_cub="#e6e6dc", peto=.1)
aro_piedra(m, circ(8, -1066, 2.2, 16), .5, .35, "#6d6a60")
# Z6-12: superficies muy claras
for pts in ([(77, -719), (104, -719), (104, -760), (77, -760)], [(84, -766), (103, -766), (103, -791), (84, -791)],
            [(103, -786), (109, -786), (111, -800), (105, -800)]):
    sobre_suelo(m, pts, .2, "c_hormigon", "#d9d5c8")
# Z6-13: cubierta blanca anterior al Brown Center
edificio(m, [(104, -716), (132, -716), (133, -734), (104, -734)], 3.5, "c_estuco", "#d9ceb0", cub="c_cubierta_clara", color_cub="#eeeee8", peto=.15)
# Z6-05: dos filas de vehículos o remolques blancos en la franja pavimentada (uso sin probar)
for k in range(9):
    for vx, giro_ in ((-185.5, 4), (-165.5, -3)):
        vy = -894 - k * 8.1
        m.prisma(rect(vx, vy, 5.6 - (k % 3) * .7, 2.3, giro_), suelo(vx, vy) + .35, suelo(vx, vy) + 2.2 + (k % 2) * .3, "c_pintura", "#d8d8d2", color_tapa="#ececE6".lower())
# Z6-14: parterre redondo de la plaza de entrada
aro_piedra(m, circ(-50, -835, 5.5, 28), .4, .4, "#bdb6a6")
sobre_suelo(m, circ(-50, -835, 5.3, 20), .25, "c_pintura", "#4c6034")
for gx, gy, rr in ((-50, -835, 1.6), (-52.6, -833.4, .9), (-48, -837.6, 1.0), (-47.6, -833.2, .8), (-52.2, -837.4, .8)):
    m.torno((gx, gy, suelo(gx, gy)), [(rr, .1), (rr * .85, rr * .6), (rr * .4, rr * .95), (0, rr)], "c_pintura", "#3f532c", n=10, suave=40)

# ============================================================ rocas, bancos y papeleras
for k in range(3):
    if not ROCAS[k]:
        continue
    mr = pz.malla(f"zoo_roca{k}", instancias=ROCAS[k], sombra=True)
    V, F = roca_base(10 + k)
    for niv, (Vn, Fn) in (((0, 1), (V, F)), ((2,), roca_base(10 + k))):
        with mr.en(*niv):
            mr.malla_suelta(Vn if niv != (2,) else Vn, Fn if niv != (2,) else Fn[::4], "c_piedra", ["#8d8272", "#968a76", "#827a6c"][k], suave=25)

bancos, papeleras = [], []


def dentro(p, poli):
    x, y = p
    c = False
    for (x1, y1), (x2, y2) in zip(poli, np.roll(poli, -1, 0)):
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            c = not c
    return c


SOLIDOS = [np.array(h["poligono_local"]) for h in HUELLAS.values()]
for c in CAMINOS:
    if c["tipo"] != "senda" or "servicio" in c["nombre"] or "pasarela" in c["nombre"]:
        continue
    q = np.array(c["poligono"])
    mitad = len(q) // 2
    borde = q[:mitad]
    eje = (q[:mitad] + q[mitad:][::-1]) / 2
    recorrido = 8.0
    for i in range(len(borde) - 1):
        a, b, e = borde[i], borde[i + 1], eje[i]
        L = np.linalg.norm(b - a)
        d = (b - a) / max(L, 1e-6)
        fuera = a - e
        fuera /= max(np.linalg.norm(fuera), 1e-6)
        while recorrido < L:
            p = a + d * recorrido + fuera * .45
            giro = math.degrees(math.atan2(d[1], d[0]))
            if not any(dentro(p, s) for s in SOLIDOS) and not dentro(p, np.array([(75, -712), (132, -710), (143, -838), (112, -836), (101, -804), (75, -798)])):
                bancos.append((p[0], p[1], suelo(*p), giro + (0 if d[0] * fuera[1] - d[1] * fuera[0] > 0 else 180), 1))
                r = p + d * 1.6
                papeleras.append((r[0], r[1], suelo(*r), 0, 1))
            recorrido += 34.0
        recorrido -= L

mb = pz.malla("zoo_banco", instancias=bancos, distancia_max=90)
g = Marco((0, 0, 0), (1, 0, 0))                                     # el respaldo queda hacia +y (lado de fuera)
with mb.en(0, 1):
    for c0 in (-.22, -.09, .04, .17):
        mb.caja(g, -.9, .9, .42, .455, c0 - .05, c0 + .06, "c_madera", "#7d6244", sin="")
    for b0 in (.56, .70, .84):
        mb.caja(g, -.9, .9, b0, b0 + .1, -.32, -.29, "c_madera", "#7d6244", sin="")
    for a in (-.82, .82):
        mb.caja(g, a - .03, a + .03, 0, .42, -.26, -.2, "c_hierro", "#2f332f", sin="abajo")
        mb.caja(g, a - .03, a + .03, 0, .42, .15, .21, "c_hierro", "#2f332f", sin="abajo")
        mb.caja(g, a - .03, a + .03, .36, .96, -.33, -.28, "c_hierro", "#2f332f", sin="")
with mb.en(2):
    mb.caja(g, -.9, .9, .3, .46, -.25, .22, "c_madera", "#7d6244", sin="")
    mb.caja(g, -.9, .9, .55, .95, -.32, -.29, "c_madera", "#7d6244", sin="")
mp = pz.malla("zoo_papelera", instancias=papeleras, distancia_max=70)
mp.torno((0, 0, 0), [(.24, 0), (.3, .9), (.32, .92), (.32, .98), (.18, 1.1), (.12, 1.1), (.12, 1.02)], "c_pintura", "#3f5a44", n=12)

# ============================================================ animales (modelos de objaverse, ver CREDITOS.md)
media = np.array(comunes()["c_pintura"]["media"])


def animal(nombre, medida, eje, sitios, tinte=None, alza=0.0):
    """medida: metros que ha de tener el eje ('z' alto, 'l' largo en planta). sitios: (x, y, giro, escala)."""
    f = Z / "gen" / "animales" / f"{nombre}.npz"
    if not f.exists():
        print("sin modelo:", nombre)
        return
    d = np.load(f)
    V, F, C = d["V"].copy(), d["F"], d["C"].copy()
    V[:, :2] -= (V[:, :2].max(0) + V[:, :2].min(0)) / 2
    V[:, 2] -= V[:, 2].min()
    if nombre == "oso":                                             # el modelo trae una aguja suelta
        lado = np.linalg.norm(V[F] - V[F][:, [1, 2, 0]], axis=2).max(1)
        sirve = lado < .22 * (V.max(0) - V.min(0)).max()
        F, C = F[sirve], C[sirve]
        V = V - [0, 0, V[F, 2].min()]
        ext0 = V[F].reshape(-1, 3)
        V = np.clip(V, ext0.min(0), ext0.max(0))
    ext = V.max(0) - V.min(0)
    V *= medida / (ext[2] if eje == "z" else ext[:2].max())
    if tinte:
        lum = C.mean(2, keepdims=True)
        C = hexa(tinte)[None, None] * np.clip(lum / max(lum.mean(), 1e-3), .4, 1.7)
        if nombre in ("camello", "bisonte"):                          # pelaje a corros, y el bisonte más oscuro por delante
            c3 = V[F].mean(1)
            mancha = 1 + .16 * np.sin(c3[:, 0] * 9) * np.sin(c3[:, 1] * 11 + 1) * np.sin(c3[:, 2] * 8 + 2) + .08 * np.sin(c3[:, 2] * 23 + c3[:, 0] * 17)
            C = C * mancha[:, None, None]
    ins = [(x, y, suelo(x, y) + alza, g_, s) for x, y, g_, s in sitios]
    ma = pz.malla(f"zoo_{nombre}", instancias=ins, distancia_max=130, colision="no")
    P = V[F]
    nf = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
    _, idx = np.unique(np.round(V * 2000).astype(np.int64), axis=0, return_inverse=True)
    idx = idx.ravel()
    Nv = np.zeros((idx.max() + 1, 3))
    np.add.at(Nv, idx[F].ravel(), np.repeat(nf, 3, 0))
    Nv /= np.maximum(np.linalg.norm(Nv, axis=1, keepdims=True), 1e-12)
    ma.tri(P, "c_pintura", N=Nv[idx[F]], C=np.clip(C / media, 0, 1))
    if nombre in ("leon", "tigre", "pato"):          # caras del revés en el modelo: se dibujan por los dos lados
        ma.tri(P[:, ::-1] - nf[:, None] / np.maximum(np.linalg.norm(nf, axis=1), 1e-12)[:, None, None] * .004, "c_pintura", N=-Nv[idx[F]][:, ::-1], C=np.clip(C[:, ::-1] / media, 0, 1))


animal("elefante", 2.7, "z", [(90, -731, 100, 1), (93, -747, 250, .93), (87, -722, 20, .72)], tinte="#77716a")
def cebra(sitios, alto=1.75):
    """La cebra lleva sus UV y su textura, con tres niveles de detalle (gen/cebra_blender.py)."""
    d = np.load(Z / "gen" / "animales" / "cebra.npz")
    ma = pz.malla("zoo_cebra", instancias=[(x, y, suelo(x, y), g_, s) for x, y, g_, s in sitios], distancia_max=130, colision="no")
    V0 = d["V0"]
    centro = np.array([*((V0[:, :2].max(0) + V0[:, :2].min(0)) / 2), V0[:, 2].min()])
    k = alto / (V0[:, 2].max() - V0[:, 2].min())
    for lod in range(3):
        V, F, UV = (d[f"V{lod}"] - centro) * k, d[f"F{lod}"], d[f"UV{lod}"]
        P = V[F]
        nf = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
        _, idx = np.unique(np.round(V * 2000).astype(np.int64), axis=0, return_inverse=True)
        idx = idx.ravel()
        Nv = np.zeros((idx.max() + 1, 3))
        np.add.at(Nv, idx[F].ravel(), np.repeat(nf, 3, 0))
        Nv /= np.maximum(np.linalg.norm(Nv, axis=1, keepdims=True), 1e-12)
        with ma.en(lod):
            ma.tri(P, "zoo_cebra", "#ffffff", N=Nv[idx[F]], UV=UV)


pz.material("zoo_cebra", tipo="opaco", color="tex/cebra.png", color_vertice=True, lado_m=1.0, media=[.3, .29, .27], rugosidad=0.85)
cebra([(-189, -785, 30, 1), (-195, -789, 160, .93)])
animal("bisonte", 1.8, "z", [(-201, -809, 70, 1)], tinte="#4a3424")
animal("flamenco", 1.15, "z", [(x, y, AZ.uniform(0, 360), AZ.uniform(.85, 1.05)) for x, y in zip(AZ.normal(-70, 2.6, 14), AZ.normal(-772, 2.0, 14))])
animal("leon_marino", 2.1, "l", [(5, -695, 40, 1), (11, -688, 200, .8)], alza=.1)
animal("tortuga", 1.2, "l", [(-66, -1122, 30, 1), (-70, -1125, 160, .85), (-63, -1126, 280, .7)])
animal("camello", 2.2, "z", [(-154, -728, 40, 1), (-146, -734, 200, .9)], tinte="#9c8566")
animal("antilope", 1.35, "z", [(88, -965, 20, 1), (80, -987, 140, .9), (61, -1026, 260, 1), (49, -1040, 70, .85), (33, -1061, 190, 1), (78, -960, 300, .8)], tinte="#9a6e42")
animal("rinoceronte", 3.4, "l", [(4, -1019, 200, 1)], tinte="#6e6a64")
animal("oso", 1.9, "l", [(4, -985, 180, 1), (30, -986, 350, .9)], tinte="#33261c")
animal("caiman", 1.7, "l", [(-78, -832, 70, 1), (-92, -822, 200, .85)])
animal("pato", .5, "l", [(x, y, AZ.uniform(0, 360), 1) for x, y in zip(AZ.normal(-86, 8, 9), AZ.normal(-830, 10, 9))])

# ============================================================ salida
(pz.dir / "huellas.json").write_text(json.dumps(HUELLAS, ensure_ascii=False, indent=1), encoding="utf-8")
print("bancos", len(bancos), "rocas", sum(map(len, ROCAS)))
solo = [a for a in sys.argv[1:] if not a.startswith("--")] or None             # zoo.py [mallas]: rehace solo esas
pz.guardar(oclusion="--sin-oclusion" not in sys.argv, rayos=16, dist=1.8, solo=solo)
# las losas pegadas al suelo van sin oclusión: el terreno del lidar con que se calcula las tapa y salen negras
if not solo or "zoo_hallazgos_1983" in solo:
    pz.guardar(oclusion=False, solo=["zoo_hallazgos_1983"])
