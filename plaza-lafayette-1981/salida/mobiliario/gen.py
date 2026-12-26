"""python -X utf8 salida/mobiliario/gen.py : bancos, papeleras, farolas, fuentes de beber, bocas de riego, parquímetros, semáforos, señales, buzón y cabina.

Los tipos son los corrientes en 1981 y los sitios, deducidos de las sendas y bordillos de hoy: todo supuesto (NOTAS.md).
Cada pieza se modela mirando a +x alrededor del origen y se repite con instancias.
"""
import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

AQUI = Path(__file__).parent
R = AQUI.parents[1]
sys.path.insert(0, str(R / "blender"))
sys.path.insert(0, str(R / "tools"))
import calles  # noqa: E402
import geo  # noqa: E402
from matplotlib.path import Path as MplPath  # noqa: E402
from cota import cota  # noqa: E402
from kit import Pieza, triangular  # noqa: E402

(AQUI / "tex").mkdir(exist_ok=True)
letra = "C:/Windows/Fonts/arialbd.ttf"
im = Image.new("RGB", (1024, 512), (20, 92, 52))
d = ImageDraw.Draw(im)
for i, t in enumerate(("ST. CHARLES AVE.", "CAMP ST.", "N. MAESTRI PL.", "S. MAESTRI PL.")):
    d.rectangle((6, i * 128 + 6, 1017, i * 128 + 121), outline=(235, 235, 228), width=5)
    d.text((512, i * 128 + 64), t, font=ImageFont.truetype(letra, 84), fill=(240, 240, 232), anchor="mm")
im.save(AQUI / "tex/placas.png")

pz = Pieza("mobiliario")
pz.material("mobiliario_placas", tipo="opaco", color="tex/placas.png", rugosidad=.4, metal=0.0, lado_m=1.0)
HIERRO, VERDE, MADERA = "#1e211d", "#24402c", "#4c5e3a"
rng = np.random.default_rng(1981)


def puesto(x, y, giro):
    return (x, y, float(cota(x, y)), float(giro) % 360, 1)


def caja(m, x0, x1, y0, y1, z0, z1, slot, color):
    m.prisma([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], z0, z1, slot, color)


# ---------------------------------------------------------------- dónde va cada cosa
plano = json.loads(Path("D:/dev/plaza-lafayette/datos/plano_plaza.json").read_text(encoding="utf-8"))
CIRC = [(c["x"], c["y"], c["radio_paseo"]) for c in plano["circulos"]]
arboles = json.loads((R / "datos/arboles_1981.json").read_text(encoding="utf-8"))["arboles"]
bancos, papeleras, farolas = [], [], []


def libre(p, r=1.4):
    return all(math.hypot(p[0] - a["x"], p[1] - a["y"]) > r for a in arboles) and all(math.hypot(p[0] - b[0], p[1] - b[1]) > 3.0 for b in bancos)


for i, s in enumerate(s for s in plano["sendas"] if s["medida"]):
    P = np.array(s["puntos"], float)
    largo = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(P, axis=0).T))])
    for k, t in enumerate(np.arange(5.0, largo[-1] - 3, 9.0)):
        p = np.array([np.interp(t, largo, P[:, j]) for j in (0, 1)])
        q = np.array([np.interp(t + .5, largo, P[:, j]) for j in (0, 1)])
        u = (q - p) / np.linalg.norm(q - p)
        n = np.array((-u[1], u[0])) * (1 if (k + i) % 2 else -1)
        c = p + n * (s["ancho"] / 2 + .55)
        if any(math.hypot(c[0] - x, c[1] - y) < r + 1 for x, y, r in CIRC) or not libre(c):
            continue
        bancos.append(puesto(c[0], c[1], calles.rumbo(-n)))
        if k % 3 == 0:
            z = c + u * 1.5
            papeleras.append(puesto(z[0], z[1], 0))
        if k % 3 == 1:
            z = c - u * 1.8
            farolas.append(puesto(z[0], z[1], calles.rumbo(-n)))
for x, y, r in CIRC:                                                             # bancos alrededor de cada círculo
    for a in (50, 130, 230, 310):
        c = np.array((x + (r + .5) * math.cos(math.radians(a)), y + (r + .5) * math.sin(math.radians(a))))
        if libre(c):
            bancos.append(puesto(c[0], c[1], a + 180))

# ---------------------------------------------------------------- sitios traspasados de Unreal (x, y, giro en radianes)
UN = json.loads((R / "datos/traspaso/mobiliario_unreal.json").read_text(encoding="utf-8"))


def traidos(k, gira=0.0, hueco=0.0):
    res = []
    for x, y, _, g, _ in UN.get(k, []):
        if hueco and any(math.hypot(x - a["x"], y - a["y"]) < hueco for a in arboles):
            continue
        res.append(puesto(x, y, math.degrees(g) + gira))
    return res


# el traspaso de Unreal trae los bancos todos en (0, 0): se usan los sitios deducidos de las sendas y los círculos del plano, fuera de calzadas y montículos
_TB = np.load(R / "datos/suelo/tipos.npz")
_no = {i for i, v in enumerate(_TB["nombres"]) if str(v) in ("asfalto", "via", "edificio")}
bancos = [b for b in bancos if _TB["t"][int((float(_TB["y1"]) - b[1]) / float(_TB["res"])), int((b[0] - float(_TB["x0"])) / float(_TB["res"]))] not in _no
          and all(math.hypot(b[0] - m_["x"], b[1] - m_["y"]) > m_["radio"] + .7 for m_ in plano["monticulos"])]

# los de la foto de 1968, a los dos lados de la senda que lleva a Franklin (metros desde la cámara: fondo, derecha; y hacia dónde miran)
ADELANTE, DERECHA = np.array((-.530, -.848)), np.array((-.848, .530))
de_foto = []
for fondo, lado_, mira in ((3.9, 2.1, -1), (6.0, 1.75, -1), (4.2, -2.45, 1)):
    q = np.array((48.64, .36)) + ADELANTE * fondo + DERECHA * lado_
    de_foto.append(puesto(q[0], q[1], calles.rumbo(DERECHA * mira)))
PARTERRES = [MplPath(np.array(p[0])) for p in plano["parterres"]]
bancos = [b for b in bancos if all(math.hypot(b[0] - f[0], b[1] - f[1]) > 3.2 for f in de_foto) and not any(p.contains_point(b[:2]) for p in PARTERRES)]
bancos += de_foto

# ---------------------------------------------------------------- banco de la foto de 1968: costados de hormigón con voluta y tablas de canto redondo
perfil = [(.30, -.03), (.30, .07), (.24, .13), (.20, .22), (.20, .32), (.23, .40), (.27, .45), (.25, .49), (.18, .50), (-.19, .49), (-.23, .52), (-.27, .62), (-.33, .86),
          (-.34, .91), (-.36, .955), (-.40, .975), (-.45, .965), (-.48, .93), (-.475, .88), (-.45, .85), (-.41, .72), (-.36, .52), (-.33, .40), (-.33, .24),
          (-.36, .14), (-.43, .07), (-.43, -.03), (-.21, -.03), (-.18, .03), (-.11, .075), (-.02, .085), (.07, .065), (.12, .02), (.14, -.03)]


def extruye(m, pol, y0, y1, slot, color, bisel=.008):
    """Perfil (x, z) extruido a lo ancho, con chaflán en las dos caras."""
    P = np.array(pol, float)
    if geo.area(P) < 0:
        P = P[::-1]
    n = len(P)
    e = np.roll(P, -1, 0) - P
    e /= np.linalg.norm(e, axis=1, keepdims=True) + 1e-12
    dentro = np.c_[-e[:, 1], e[:, 0]]
    vert = dentro + np.roll(dentro, 1, 0)
    vert /= np.maximum(np.linalg.norm(vert, axis=1, keepdims=True), 1e-6)
    Q = P + vert * bisel
    capas = [(Q, y0), (P, y0 + bisel), (P, y1 - bisel), (Q, y1)] if bisel else [(P, y0), (P, y1)]
    V = np.array([(x, y, z) for R_, y in capas for x, z in R_])
    F = []
    for k in range(len(capas) - 1):
        for i in range(n):
            j = (i + 1) % n
            a, b, c, d = k * n + i, k * n + j, (k + 1) * n + j, (k + 1) * n + i
            F += [(a, c, b), (a, d, c)]
    for a, b, c in triangular(P):
        F.append((a, b, c))
        t = (len(capas) - 1) * n
        F.append((t + a, t + c, t + b))
    F = np.array(F)
    if np.einsum("ij,ij->i", V[F[:, 0]], np.cross(V[F[:, 1]], V[F[:, 2]])).sum() < 0:          # que las caras miren hacia fuera
        F = F[:, ::-1]
    m.malla_suelta(V, F, slot, color, suave=35)


def tabla(m, cx, cz, ancho, grueso, giro, largo, color, detalle):
    """Listón: sección de cantos redondeados, girada `giro` grados."""
    a, b, r = ancho / 2, grueso / 2, .012 if detalle else 0
    sec = [(-a + r, -b), (a - r, -b), (a, -b + r), (a, b - r), (a - r, b), (-a + r, b), (-a, b - r), (-a, -b + r)] if r else [(-a, -b), (a, -b), (a, b), (-a, b)]
    c, sn = math.cos(math.radians(giro)), math.sin(math.radians(giro))
    extruye(m, [(cx + x * c - z * sn, cz + x * sn + z * c) for x, z in sec], -largo, largo, "c_madera", color, 0)


m = pz.malla("banco", instancias=bancos, colision="caja")
for nivel in range(3):
    with m.en(nivel):
        for y in (-.90, .78):
            simple = perfil if nivel < 2 else perfil[::2]
            extruye(m, simple, y, y + .12, "c_hormigon", "#c3beb1", .012 if nivel == 0 else 0)
            if nivel < 2:                                            # el ojo de la voluta, en relieve por las dos caras
                for cara in (y - .008, y + .12):
                    extruye(m, [(-.415 + .032 * math.cos(t), .915 + .032 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 13 if nivel == 0 else 7)[:-1]],
                            cara, cara + .008, "c_hormigon", "#b5b0a3", 0)
        for k, (x, color) in enumerate(((-.13, "#3b3126"), (.01, "#43372a"), (.15, "#382f25"))):
            tabla(m, x, .515, .115, .042, 0, .94, color, nivel == 0)
        for cx, cz, color in ((-.262, .645, "#40342a"), (-.305, .785, "#382e24"), (-.345, .91, "#42362a")):
            tabla(m, cx, cz, .036, .105, 15, .94, color, nivel == 0)
        if nivel == 0:
            for y in (-.84, .84):                                    # tornillos
                for x, z in ((-.13, .536), (.01, .536), (.15, .536)):
                    m.torno((x, y, z), [(.012, 0), (.009, .006), (.001, .008)], "c_hierro", "#4a3f33", n=6)
                for cx, cz in ((-.262, .645), (-.305, .785), (-.345, .91)):
                    m.barras((cx + .015, y, cz - .004), (cx + .027, y, cz - .007), .022, "c_hierro", "#4a3f33")

# ---------------------------------------------------------------- farolas: el inventario de hoy (52), en su sitio y de su tipo
VERDE_F, NEGRO = "#2c4e3c", "#181b19"
pz.material("mobiliario_globo", tipo="opaco", color=[.74, .77, .72], rugosidad=.14, metal=0.0, lado_m=1.0, media=[.74, .77, .72], color_vertice=True)


def revuelto(m, x, y, perfil_, slot, color, lados, estrias=0, hondo=0.0, suave=50):
    """Torno con estrías o nervios: el radio ondula alrededor del eje."""
    a = np.linspace(0, 2 * math.pi, lados + 1)[:-1]
    f_ = 1 + (hondo * np.cos(estrias * a) if estrias else 0 * a)
    V = np.array([(x + r * k * math.cos(t), y + r * k * math.sin(t), z) for r, z in perfil_ for t, k in zip(a, f_)])
    F = []
    for i in range(len(perfil_) - 1):
        for j in range(lados):
            p, q = i * lados + j, i * lados + (j + 1) % lados
            F += [(p, q, q + lados), (p, q + lados, p + lados)]
    m.malla_suelta(V, F, slot, color, suave=suave)


def poste(m, nivel, alto, color):
    n = (20, 12, 8)[nivel]
    base = [(.25, -.05), (.25, .09), (.205, .13), (.215, .2), (.17, .26), (.155, .55), (.19, .60), (.185, .66), (.13, .70), (.105, .94), (.135, .99), (.082, 1.08)]
    revuelto(m, 0, 0, base if nivel < 2 else base[::2] + base[-1:], "c_hierro", color, n, suave=30)
    revuelto(m, 0, 0, [(.082, 1.08), (.055, alto)], "c_hierro", color, (64, 32, 8)[nivel], 16 if nivel < 2 else 0, .09 if nivel == 0 else .06, suave=25)
    revuelto(m, 0, 0, [(.055, alto), (.092, alto + .05), (.06, alto + .10)], "c_hierro", color, n)


def bellota(m, nivel, x, z, k=1.0):
    """Globo de cristal en forma de bellota con nervios, collarín negro y remate en punta; z: asiento."""
    n = (48, 24, 10)[nivel]
    q = lambda P: [(r * k, z + h * k) for r, h in P]
    revuelto(m, x, 0, q([(.085, -.16), (.14, -.09), (.15, -.02), (.125, .02)]), "c_hierro", NEGRO, (20, 12, 8)[nivel], suave=30)
    revuelto(m, x, 0, q([(.125, .02), (.19, .10), (.222, .23), (.216, .39), (.172, .53), (.092, .62), (.075, .645)]), "mobiliario_globo", None, n,
             24 if nivel == 0 else 0, .035)
    revuelto(m, x, 0, q([(.105, .63), (.112, .66), (.06, .70), (.028, .73), (.046, .775), (.02, .81), (.001, .86)]), "c_hierro", NEGRO, (16, 10, 6)[nivel], suave=30)


def farola_un_globo(m):
    for v in range(3):
        with m.en(v):
            poste(m, v, 4.14, VERDE_F)
            bellota(m, v, 0, 4.34)


def farola_doble(m):
    for v in range(3):
        with m.en(v):
            poste(m, v, 4.0, VERDE_F)
            revuelto(m, 0, 0, [(.06, 4.1), (.05, 4.55), (.09, 4.62), (.04, 4.68), (.06, 4.76), (.001, 4.9)], "c_hierro", VERDE_F, (16, 10, 6)[v])
            for s_ in (-1, 1):
                pasos = (10, 6, 3)[v]
                P = [(s_ * .46 * t, 0, 3.98 + .34 * t ** 2 - .10 * math.sin(math.pi * t)) for t in np.linspace(0, 1, pasos)]
                for a, b in zip(P[:-1], P[1:]):
                    m.barras(a, b, .055, "c_hierro", VERDE_F, lados=6 if v == 0 else 4)
                if v < 2:                                            # voluta de hierro bajo el brazo
                    R_ = [(s_ * (.17 + .11 * math.cos(t) * (1 - t / 9)), 0, 3.86 + .11 * math.sin(t) * (1 - t / 9)) for t in np.linspace(0, 6.5, (16, 9)[v])]
                    for a, b in zip(R_[:-1], R_[1:]):
                        m.barras(a, b, .022, "c_hierro", VERDE_F)
                bellota(m, v, s_ * .46, 4.46, .82)


def farola_parque(m):
    for v in range(3):
        with m.en(v):
            n = (16, 10, 8)[v]
            revuelto(m, 0, 0, [(.2, -.05), (.2, .12), (.13, .22), (.11, .55), (.075, .7)], "c_hierro", NEGRO, n, suave=30)
            revuelto(m, 0, 0, [(.072, .7), (.048, 3.25)], "c_hierro", NEGRO, (48, 24, 8)[v], 12 if v < 2 else 0, .09, suave=25)
            revuelto(m, 0, 0, [(.048, 3.25), (.08, 3.32), (.06, 3.4)], "c_hierro", NEGRO, n)
            m.torno((0, 0, 0), [(.11, 3.4), (.2, 3.82)], "mobiliario_globo", None, n=4, suave=0)
            m.torno((0, 0, 0), [(.27, 3.82), (.25, 3.86), (.08, 4.02), (.03, 4.04), (.04, 4.12), (.001, 4.16)], "c_hierro", NEGRO, n=4, suave=0)
            for k in range(4):
                a = k * math.pi / 2
                m.barras((.11 * math.cos(a), .11 * math.sin(a), 3.4), (.2 * math.cos(a), .2 * math.sin(a), 3.82), .024, "c_hierro", NEGRO)


def farola_redonda(m):
    for v in range(3):
        with m.en(v):
            n = (16, 10, 8)[v]
            revuelto(m, 0, 0, [(.19, -.05), (.19, .25), (.11, .34), (.085, 4.14)], "c_hierro", NEGRO, n, suave=30)
            bellota(m, v, 0, 4.34)


def poste_tranvia(m):
    for v in range(3):
        with m.en(v):
            n = (14, 10, 8)[v]
            revuelto(m, 0, 0, [(.17, -.05), (.17, .5), (.12, .62), (.095, 6.9), (.12, 6.95), (.1, 7.05), (.001, 7.2)], "c_hierro", VERDE_F, n, suave=30)


BORDES = [(p, n_) for l in ("norte", "este", "sur", "oeste") for p, n_ in (calles.bordillo(l, v) for v in np.arange(0, calles.lado(l)[3], 3.0)) if p is not None]
INV = [(f["x"], f["y"], f["tipo"]) for f in plano["farolas"] if f["id"] != "F27"]

# el inventario da puntos al canto de la acera y algunos caen en la calzada de 1981: se llevan a la acera más próxima
_T = np.load(R / "datos/suelo/tipos.npz")
_malo = np.isin(_T["t"], [i for i, n_ in enumerate(_T["nombres"]) if str(n_) in ("asfalto", "via", "edificio")])


def a_la_acera(x, y, margen=.35):
    res, x0, y1 = float(_T["res"]), float(_T["x0"]), float(_T["y1"])

    def libre_(px, py):
        return not any(_malo[int((y1 - py - dy) / res), int((px + dx - x0) / res)] for dx in (-margen, 0, margen) for dy in (-margen, 0, margen))
    for d in np.arange(0, 6.0, .2):
        for t in np.linspace(0, 2 * math.pi, max(1, int(d * 20)), endpoint=False):
            if libre_(x + d * math.cos(t), y + d * math.sin(t)):
                return x + d * math.cos(t), y + d * math.sin(t)
    raise ValueError(f"farola sin acera cerca: {x}, {y}")


INV = [(*a_la_acera(x, y), t) for x, y, t in INV]
# Hébert. Espiga sobre la acera y mantillo triangulado del arriate. Ver realidad_hebert.md.
HEBERT = {(-39.855, -57.58): (float(cota(-39.855, -57.58)) + .022, 1.212),
          (-46.53, -57.21): (-1.9856, 1.0)}
INV += [(x, y, "un globo (CBD)") for x, y in HEBERT]
MODELOS = {"un globo (CBD)": ("farola", farola_un_globo), "doble globo en brazos (CBD)": ("farola_doble", farola_doble),
           "farol negro de parque": ("farola_parque", farola_parque), "poste redondo de Lafayette St": ("farola_redonda", farola_redonda),
           "poste de tranvía": ("poste_tranvia", poste_tranvia)}
for t_, (nombre, hace) in MODELOS.items():
    sitios = []
    for x, y, t in INV:
        if t != t_:
            continue
        p, n_ = min(BORDES, key=lambda b: math.hypot(b[0][0] - x, b[0][1] - y))
        if (x, y) in HEBERT:
            z, escala = HEBERT[x, y]
            sitios.append((x, y, z, (calles.rumbo(n_) + 90) % 360, escala))
            continue
        sitios.append(puesto(x, y, calles.rumbo(n_) + 90))                              # los brazos, a lo largo de la calle
    if sitios:
        hace(pz.malla(nombre, instancias=sitios, colision="caja"))
bancos = bancos

# ---------------------------------------------------------------- fuente de beber de obra
m = pz.malla("fuente_beber", instancias=[puesto(11.5, 6.0, 250), puesto(-33.0, 4.5, 80)], colision="caja")
m.torno((0, 0, 0), [(.22, -.05), (.18, .1), (.13, .7), (.26, .86), (.28, .94), (.24, .95), (.18, .9), (.001, .88)], "c_hormigon", "#a9a39a", n=14, suave=30)
m.barras((-.12, 0, .9), (-.05, 0, 1.02), .035, "c_acero", "#c9c9c4")

# ---------------------------------------------------------------- calzada: parquímetros, bocas de riego, buzón y cabina
metros, bocas = [], []
for l in ("norte", "este", "sur", "oeste"):
    largo = calles.lado(l)[3]
    for s in np.arange(17.0, largo - 14, 6.8):
        p, n = calles.bordillo(l, s)
        if p is not None and l != "oeste":                                       # en St. Charles pasa el tranvía
            q = p - n * .45
            metros.append(puesto(q[0], q[1], calles.rumbo(n)))
    p, n = calles.bordillo(l, 9.0)
    q = p - n * .6
    bocas.append(puesto(q[0], q[1], calles.rumbo(n)))
m = pz.malla("parquimetro", instancias=metros, colision="caja")
m.torno((0, 0, 0), [(.035, -.05), (.035, 1.05), (.06, 1.07)], "c_acero", "#7d7f7c", n=8)
caja(m, -.08, .08, -.11, .11, 1.07, 1.28, "c_acero", "#8d8f8c")
m.torno((0, 0, 0), [(.11, 1.28), (.1, 1.36), (.05, 1.4), (.001, 1.41)], "c_acero", "#8d8f8c", n=12)
for x in (-.083, .083):
    caja(m, x - .004, x + .004, -.075, .075, 1.17, 1.26, "c_pintura", "#e4e0d2")
bocas.append(puesto(-56.24, -44.36, 130))
m = pz.malla("boca_riego", instancias=bocas, colision="caja")
m.torno((0, 0, 0), [(.19, -.05), (.19, .08), (.13, .1), (.13, .52), (.18, .54), (.18, .6), (.14, .62), (.11, .72), (.05, .78), (.05, .84), (.001, .84)], "c_pintura", "#2f5a45", n=14, suave=30)
for s in (-1, 1):
    m.barras((0, s * .1, .38), (0, s * .21, .38), .11, "c_pintura", "#2f5a45")
m.barras((.1, 0, .36), (.2, 0, .36), .16, "c_pintura", "#c6c9c6")

m.torno((0, 0, 0), [(.135, .6), (.11, .72), (.05, .785), (.05, .845), (.001, .85)], "c_acero", "#c6c9c6", n=14, suave=30)

p, n = calles.bordillo("este", 70.0)
q = p - n * .9
m = pz.malla("buzon", instancias=[puesto(q[0], q[1], calles.rumbo(-n))], colision="caja")        # buzón azul del servicio de correos de EE. UU.
AZUL = "#1c3f7d"
for y in (-.22, .22):
    for x in (-.2, .2):
        m.barras((x, y, 0), (x, y, .3), .06, "c_pintura", AZUL)
caja(m, -.27, .27, -.28, .28, .3, .98, "c_pintura", AZUL)
for i in range(6):
    a0, a1 = math.pi * i / 6, math.pi * (i + 1) / 6
    caja(m, -.27 * math.cos(math.pi * i / 12) , .27 * math.cos(math.pi * i / 12), -.28, .28, .98 + .045 * i, .98 + .045 * (i + 1), "c_pintura", AZUL)
caja(m, .27, .29, -.2, .2, .92, 1.04, "c_pintura", "#132c58")
caja(m, .272, .278, -.18, .18, .55, .72, "c_pintura", "#e8e6dc")

p, n = calles.bordillo("norte", 70.0)
q = p - n * 1.3
m = pz.malla("cabina", instancias=[puesto(q[0], q[1], calles.rumbo(-n))], colision="caja")
for y in (-.45, .45):
    for x in (-.45, .45):
        m.barras((x, y, 0), (x, y, 2.3), .07, "c_acero", "#b4b7b4")
caja(m, -.48, .48, -.48, .48, 2.3, 2.42, "c_acero", "#b4b7b4")
caja(m, -.49, .49, -.49, .49, 2.12, 2.3, "c_pintura", "#2a5f9e")
caja(m, -.46, -.43, -.45, .45, .3, 2.12, "c_ventana", "#3a4448")
for y in (-.45, .45):
    caja(m, -.45, .45, y - .012, y + .012, .9, 2.12, "c_ventana", "#3a4448")
caja(m, -.42, -.24, -.2, .2, 1.15, 1.75, "c_hierro", HIERRO)
m.barras((-.23, -.14, 1.35), (-.23, -.14, 1.66), .06, "c_negro", "#111111")

# ---------------------------------------------------------------- semáforos y placas de calle en las cuatro esquinas
sem, placas = [], {}
centro = np.mean(calles.ESQUINAS, axis=0)
for i, e in enumerate(calles.ESQUINAS):
    v = (e - centro) / np.linalg.norm(e - centro)
    q = e - v * 1.6
    sem.append(puesto(q[0], q[1], calles.rumbo(v)))
m = pz.malla("semaforo", instancias=sem, colision="caja")
m.torno((0, 0, 0), [(.16, -.05), (.16, .35), (.09, .45), (.07, 3.1)], "c_hierro", VERDE, n=10)
for ang in (-45, 45):                                                            # una cabeza mirando a cada calle
    ux, uy = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    vx, vy = -uy, ux
    c = np.array((ux, uy)) * .2
    m.prisma([(c[0] + ux * a + vx * b, c[1] + uy * a + vy * b) for a, b in ((-.13, -.17), (.13, -.17), (.13, .17), (-.13, .17))], 2.75, 3.75, "c_pintura", "#c49a22")
    for z, col in ((3.55, "#7a1812"), (3.25, "#8a6a10"), (2.95, "#1f7a3c")):
        a = c + np.array((ux, uy)) * .135
        b = c + np.array((ux, uy)) * .165
        m.barras((a[0], a[1], z), (b[0], b[1], z), .2, "c_pintura", col)
# placas: (lado este/oeste, lado norte/sur) de cada esquina NO, NE, SE, SO
for i, e in enumerate(calles.ESQUINAS):
    v = (e - centro) / np.linalg.norm(e - centro)
    q = e - v * 2.6
    cual = ((0, 2), (1, 2), (1, 3), (0, 3))[i]
    m = pz.malla(f"placa_{i}", instancias=[puesto(q[0], q[1], 0)], colision="ninguna")
    m.torno((0, 0, 0), [(.04, -.05), (.04, 2.9), (.001, 2.92)], "c_acero", "#77797a", n=8)
    for k, (j, lado_) in enumerate(zip(cual, ("oeste" if cual[0] == 0 else "este", "norte" if cual[1] == 2 else "sur"))):
        u = calles.lado(lado_)[1]
        n_ = np.array((-u[1], u[0]))
        z0 = 2.62 + .2 * k
        for s in (-1, 1):
            a, b = -u * .46 * s + n_ * .012 * -s, u * .46 * s + n_ * .012 * -s
            V = [(a[0], a[1], z0), (b[0], b[1], z0), (b[0], b[1], z0 + .18), (a[0], a[1], z0 + .18)]
            m.malla_suelta(V, [(0, 1, 2), (0, 2, 3)], "mobiliario_placas", None, suave=0, UV=[(0, (j + 1) / 4), (1, (j + 1) / 4), (1, j / 4), (0, j / 4)])

pz.guardar(oclusion=True, suelo=False)
(AQUI / "ESTADO.txt").write_text("v5\n", encoding="utf-8")
print("bancos", len(bancos), "farolas", len(INV), "parquimetros", len(metros))
