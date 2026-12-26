"""python -X utf8 salida/plantas/gen.py : tapiz de hoja pequeña de los tres montículos, hojarasca, matas de hierba de la tierra y dos arbustos sueltos.

Los sitios de la hojarasca y de las matas son los de Unreal (D:/dev/plaza-lafayette/datos/unreal/instancias.json); las hojas se modelan de nuevo,
con su contorno, su pliegue y sus nervios. El tapiz sale de la foto de 1968: cubierta baja y tupida, sin setos recortados. Pruebas en NOTAS.md.
"""
import json
import math
import struct
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

AQUI = Path(__file__).parent
R = AQUI.parents[1]
sys.path.insert(0, str(R / "blender"))
sys.path.insert(0, str(R / "tools"))
from cota import cota  # noqa: E402
from kit import Pieza  # noqa: E402

(AQUI / "tex").mkdir(exist_ok=True)
azar = np.random.default_rng(1968)


# ---------------------------------------------------------------- texturas de hoja: claras y neutras, el color va por vértice
def textura(nombre, secas):
    r = np.random.default_rng(7 if secas else 3)
    n = 256
    base = r.normal(214, 16 if secas else 9, (n // 8, n // 8))
    im = Image.fromarray(np.clip(base, 0, 255).astype(np.uint8)).resize((n, n), Image.BICUBIC)
    a = np.asarray(im, float) + r.normal(0, 5, (n, n))
    if secas:                                                        # manchas pardas
        for _ in range(90):
            x, y, q = r.integers(0, n), r.integers(0, n), r.integers(3, 11)
            yy, xx = np.ogrid[:n, :n]
            a -= 45 * np.exp(-((xx - x) ** 2 + (yy - y) ** 2) / (2 * (q / 2) ** 2))
    alto = Image.new("L", (n, n), 0)
    d = ImageDraw.Draw(alto)
    d.line((n / 2, 0, n / 2, n), fill=255, width=7)
    for k in range(7):
        y = n * (.12 + .11 * k)
        for s in (-1, 1):
            d.line((n / 2, y, n / 2 + s * n * .48, y + n * .15), fill=150, width=3)
    h = np.asarray(alto.filter(ImageFilter.GaussianBlur(1.6)), float) / 255
    a = np.clip(a + (-38 if secas else 28) * h, 0, 255)
    Image.fromarray(a.astype(np.uint8)).convert("RGB").save(AQUI / f"tex/{nombre}.png")
    gy, gx = np.gradient(h * 3.0)
    N = np.dstack([-gx, gy, np.ones_like(gx)])
    N /= np.linalg.norm(N, axis=2, keepdims=True)
    Image.fromarray(((N * .5 + .5) * 255).astype(np.uint8)).save(AQUI / f"tex/{nombre}_n.png")
    lin = ((a / 255 + .055) / 1.055) ** 2.4
    return [round(float(lin.mean()), 4)] * 3


pz = Pieza("plantas")
for nombre, secas, rug in (("plantas_hoja", False, .55), ("plantas_seca", True, .8)):
    media = textura(nombre, secas)
    pz.material(nombre, tipo="opaco", color=f"tex/{nombre}.png", normal=f"tex/{nombre}_n.png", rugosidad=rug, metal=0.0, lado_m=1.0,
                color_vertice=True, media=media)

# ---------------------------------------------------------------- hojas
FORMA_UV = np.array([(.5, 0), (1, .42), (.5, 1), (0, .42), (.5, .48)])


def hoja(p, rumbo, cabeceo, alabeo, largo, ancho, pliegue, curva):
    """Vértices de una hoja: rabillo, borde derecho, punta, borde izquierdo y centro del nervio (hundido: pliegue; punta caída o levantada: curva)."""
    cr, sr, cc, sc, ca, sa = math.cos(rumbo), math.sin(rumbo), math.cos(cabeceo), math.sin(cabeceo), math.cos(alabeo), math.sin(alabeo)
    u = np.array((cr * cc, sr * cc, sc))
    v = np.array((-sr, cr, 0.0))
    w = np.cross(u, v)
    v, w = v * ca + w * sa, w * ca - v * sa
    return np.array([p, p + u * largo * .42 + v * ancho / 2, p + u * largo + w * largo * curva, p + u * largo * .42 - v * ancho / 2,
                     p + u * largo * .48 - w * ancho * pliegue])


CARAS = [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)]


def pon(m, hojas, slot, color, caras=CARAS):
    if not hojas:
        return
    V = np.concatenate(hojas)
    F = np.concatenate([np.array(caras) + 5 * i for i in range(len(hojas))])
    U = np.tile(FORMA_UV, (len(hojas), 1))
    # la cara mira arriba
    n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    F = np.where((n[:, 2] < 0)[:, None], F[:, ::-1], F)
    m.malla_suelta(V, F, slot, color, suave=60, UV=U)


# ---------------------------------------------------------------- cota de los montículos, leída del GLB del suelo
def triangulos_glb(f, ranura):
    b = f.read_bytes()
    n = struct.unpack("<I", b[12:16])[0]
    j, binario = json.loads(b[20:20 + n]), b[28 + n:]
    TIPOS = {5121: np.uint8, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}

    def lee(i, ancho):
        a = j["accessors"][i]
        v = j["bufferViews"][a["bufferView"]]
        t = TIPOS[a["componentType"]]
        ini = v.get("byteOffset", 0) + a.get("byteOffset", 0)
        paso = v.get("byteStride") or t().itemsize * ancho
        crudo = np.frombuffer(binario, np.uint8, (a["count"] - 1) * paso + t().itemsize * ancho, ini)
        idx = np.arange(a["count"])[:, None] * paso + np.arange(t().itemsize * ancho)
        return crudo[idx].view(t).reshape(a["count"], ancho)
    out = []
    for malla in j["meshes"]:
        for p in malla["primitives"]:
            if j["materials"][p["material"]]["name"] != ranura:
                continue
            P = lee(p["attributes"]["POSITION"], 3).astype(float)
            I = lee(p["indices"], 1).ravel().astype(int)
            out.append(np.stack([P[:, 0], -P[:, 2], P[:, 1]], 1)[I].reshape(-1, 3, 3))
    return np.concatenate(out)


TAPIZ = triangulos_glb(R / "salida/suelo/suelo_monticulos.glb", "suelo_tapiz")
A, B, C = TAPIZ[:, 0], TAPIZ[:, 1], TAPIZ[:, 2]
DEN = (B[:, 1] - C[:, 1]) * (A[:, 0] - C[:, 0]) + (C[:, 0] - B[:, 0]) * (A[:, 1] - C[:, 1])
OK = np.abs(DEN) > 1e-9
A, B, C, DEN = A[OK], B[OK], C[OK], DEN[OK]


def z_tapiz(x, y):
    l1 = ((B[:, 1] - C[:, 1]) * (x - C[:, 0]) + (C[:, 0] - B[:, 0]) * (y - C[:, 1])) / DEN
    l2 = ((C[:, 1] - A[:, 1]) * (x - C[:, 0]) + (A[:, 0] - C[:, 0]) * (y - C[:, 1])) / DEN
    l3 = 1 - l1 - l2
    s = np.flatnonzero((l1 > -1e-4) & (l2 > -1e-4) & (l3 > -1e-4))
    if not len(s):
        return None
    z = l1[s] * A[s, 2] + l2[s] * B[s, 2] + l3[s] * C[s, 2]
    return float(z.max())


# huella de cada pedestal a ras de suelo: las matas no lo atraviesan
MON = json.loads(Path("D:/dev/plaza-lafayette/datos/plano_plaza.json").read_text(encoding="utf-8"))["monticulos"]
PED = []
inst_mon = json.loads((R / "salida/monumentos/instancias.json").read_text(encoding="utf-8"))["instancias"]
for c in MON:
    cx, cy = c["x"], c["y"]
    zc = z_tapiz(cx + 2.0, cy)
    zc = float(cota(cx, cy)) if zc is None else zc
    caja = None
    for nombre in inst_mon:
        b = (R / f"salida/monumentos/{nombre}.glb").read_bytes()
        n = struct.unpack("<I", b[12:16])[0]
        j = json.loads(b[20:20 + n])
        lo, hi = np.full(3, 1e9), np.full(3, -1e9)
        for malla in j["meshes"]:
            for p in malla["primitives"]:
                a = j["accessors"][p["attributes"]["POSITION"]]
                q = np.array([a["min"], a["max"]], float)
                g = np.array([[q[0, 0], -q[1, 2], q[0, 1]], [q[1, 0], -q[0, 2], q[1, 1]]])
                if g[0, 2] < zc + .5:                                # solo lo que llega al suelo
                    lo, hi = np.minimum(lo, g[0]), np.maximum(hi, g[1])
        for i in inst_mon[nombre]:
            if not any(i[:2]):
                m_ = (lo[:2] + hi[:2]) / 2
            else:
                lo, hi = lo + np.array((*i[:2], 0)), hi + np.array((*i[:2], 0))
                m_ = (lo[:2] + hi[:2]) / 2
            if math.hypot(m_[0] - cx, m_[1] - cy) < 3:
                caja = (lo[0], lo[1], hi[0], hi[1])
    if caja is None or max(caja[2] - caja[0], caja[3] - caja[1]) > 6:
        caja = (cx - 1.6, cy - 1.6, cx + 1.6, cy + 1.6)
    PED.append(caja)
print("pedestales", np.round(PED, 2).tolist(), flush=True)

# ---------------------------------------------------------------- tapiz
sitios = [[], [], []]
for c, p in zip(MON, PED):
    cx, cy, radio = c["x"], c["y"], c["radio"]
    paso = .29
    for gx in np.arange(-radio, radio + paso, paso):
        for gy in np.arange(-radio, radio + paso, paso):
            x, y = cx + gx + azar.uniform(-.09, .09), cy + gy + azar.uniform(-.09, .09)
            if math.hypot(x - cx, y - cy) > radio - .42 or (p[0] - .12 < x < p[2] + .12 and p[1] - .12 < y < p[3] + .12):
                continue
            z = z_tapiz(x, y)
            if z is None:
                continue
            sitios[int(azar.integers(3))].append((x, y, z - .012, azar.uniform(0, 360), azar.uniform(.85, 1.2)))

VERDES = ("#41602c", "#53742f", "#34502a")
for k in range(3):
    m = pz.malla(f"tapiz_{k}", instancias=sitios[k], colision="ninguna", sombra=False)
    for nivel, (cuantas, mas) in enumerate(((56, 1.0), (22, 1.6), (9, 2.5))):
        r = np.random.default_rng(100 + k)
        with m.en(nivel):
            grupos = [[], [], []]
            for i in range(cuantas):
                a, d = r.uniform(0, 2 * math.pi), .22 * math.sqrt(r.random())
                alto = .025 + .085 * r.random() * (1 - (d / .26) ** 2)
                p = np.array((d * math.cos(a), d * math.sin(a), alto))
                largo = r.uniform(.05, .075) * mas
                grupos[i % 3].append(hoja(p, a + r.uniform(-1.3, 1.3), r.uniform(-.3, .55), r.uniform(-.5, .5), largo, largo * .66, .16, r.uniform(-.14, .08)))
            for g, color in enumerate(VERDES):
                pon(m, grupos[g], "plantas_hoja", color)

# ---------------------------------------------------------------- hojarasca y matas de hierba, en los sitios de Unreal
UN = json.loads(Path("D:/dev/plaza-lafayette/datos/unreal/instancias.json").read_text(encoding="utf-8"))["instancias"]
T = np.load(R / "datos/suelo/tipos.npz")
NOMBRES = [str(v) for v in T["nombres"]]


def tipo(x, y):
    return NOMBRES[T["t"][int((float(T["y1"]) - y) / float(T["res"])), int((x - float(T["x0"])) / float(T["res"]))]]


def en_monticulo(x, y, mas=.15):
    return any(math.hypot(x - c["x"], y - c["y"]) < c["radio"] + mas for c in MON)


SECAS = (("#8c6433", "#6f4a27", "#a37c42"), ("#7a5630", "#94703c", "#5e4526"), ("#b08f52", "#9c7436", "#c0a266"))
for k in range(3):
    sitio = [(x, y, float(cota(x, y)) + z + .004, math.degrees(g), e) for x, y, z, g, e, *_ in UN[f"hojarasca{k}"]
             if not en_monticulo(x, y) and tipo(x, y) not in ("edificio", "asfalto", "via")]
    m = pz.malla(f"hojarasca_{k}", instancias=sitio, colision="ninguna", sombra=False, distancia_max=45)
    for nivel, (cuantas, mas) in enumerate(((18, 1.0), (10, 1.34), (6, 1.73))):
        r = np.random.default_rng(200 + k)
        with m.en(nivel):
            grupos = [[], [], []]
            for i in range(cuantas):
                a, d = r.uniform(0, 2 * math.pi), .55 * math.sqrt(r.random())
                p = np.array((d * math.cos(a), d * math.sin(a), .006 + r.random() * .012))
                largo = r.uniform(.06, .12) * mas
                grupos[i % 3].append(hoja(p, r.uniform(0, 2 * math.pi), r.uniform(-.06, .1), r.uniform(-.25, .25), largo, largo * r.uniform(.4, .6),
                                          r.uniform(-.14, .2), r.uniform(-.02, .2)))
            for g, color in enumerate(SECAS[k]):
                pon(m, grupos[g], "plantas_seca", color)

for k in range(3):
    sitio = [(x, y, float(cota(x, y)) + z - .004, math.degrees(g), e) for x, y, z, g, e, *_ in UN[f"hierba{k}"]
             if not en_monticulo(x, y) and tipo(x, y) == "tierra"]
    m = pz.malla(f"brizna_{k}", instancias=sitio or [(0, 0, -50, 0, 1)], colision="ninguna", sombra=False, distancia_max=30)
    for nivel, (cuantas, mas) in enumerate(((22, 1.0), (12, 1.8), (7, 3.0))):
        r = np.random.default_rng(300 + k)
        with m.en(nivel):
            hojas = []
            for i in range(cuantas):
                a, d = r.uniform(0, 2 * math.pi), .11 * math.sqrt(r.random())
                p = np.array((d * math.cos(a), d * math.sin(a), 0.0))
                largo = r.uniform(.05, .11)
                hojas.append(hoja(p, a + r.uniform(-.8, .8), r.uniform(.55, 1.3), r.uniform(-.4, .4), largo, .007 * mas, .3, r.uniform(-.25, 0)))
            pon(m, hojas, "plantas_hoja", "#5d7030")

# ---------------------------------------------------------------- arbustos sueltos de la izquierda de la foto de 1968 (sitio aproximado)
matas = [(x, y, float(cota(x, y)), g, e) for x, y, g, e in ((49.0, -8.6, 0, 1.0), (48.1, -9.0, 130, .8), (49.9, -8.0, 250, .7))
         if tipo(x, y) in ("cesped", "tierra", "parterre") and not en_monticulo(x, y, .5)]
if matas:
    m = pz.malla("arbusto", instancias=matas, colision="caja")
    for nivel, (cuantas, mas) in enumerate(((1100, 1.0), (380, 1.7), (130, 2.9))):
        r = np.random.default_rng(400)
        with m.en(nivel):
            grupos = [[], [], []]
            for i in range(cuantas):
                v = r.normal(size=3)
                v /= np.linalg.norm(v)
                v[2] = abs(v[2])
                q = r.uniform(.55, 1.0)
                p = v * q * np.array((.75, .75, .95)) * (1 + .18 * math.sin(7 * v[0]) * math.sin(5 * v[1])) + (0, 0, .08)
                largo = r.uniform(.07, .1) * mas
                grupos[i % 3].append(hoja(p, math.atan2(v[1], v[0]) + r.uniform(-1, 1), r.uniform(-.5, .8), r.uniform(-.8, .8), largo, largo * .55, .18, -.05))
            for g, color in enumerate(("#33512a", "#456530", "#284222")):
                pon(m, grupos[g], "plantas_hoja", color)
            for a in np.linspace(0, 2 * math.pi, 7)[:-1]:
                m.barras((0, 0, 0), (.3 * math.cos(a), .3 * math.sin(a), .6), .03, "plantas_seca", "#4a3a28")

# ---------------------------------------------------------------- aspidistras: macizos densos de 80 cm a 1 m (sitios de Unreal; maestri_este.png y robles.png)
def hoja_cinta(m, slot, color, base, rumbo, largo_peciolo, largo, ancho, alza, caida, tramos):
    """Hoja ancha lanceolada con peciolo, que sube y se arquea; en V por el nervio."""
    d = np.array((math.cos(rumbo), math.sin(rumbo), 0.0))
    v = np.array((-d[1], d[0], 0.0))
    z = np.array((0, 0, 1.0))
    u0 = d * math.cos(alza) + z * math.sin(alza)
    p0 = np.asarray(base, float)
    p = p0 + u0 * largo_peciolo
    V, U, ang, ult = [], [], alza, p
    for i in range(tramos + 1):
        t = i / tramos
        if i:
            ang = alza - caida * (t ** 1.4)
            ult = ult + (d * math.cos(ang) + z * math.sin(ang)) * largo / tramos
        w = ancho / 2 * max(.04, math.sin(math.pi * min(.97, .06 + t * .9)) ** .8)
        pl = z * w * .35
        V += [ult - v * w + pl, ult, ult + v * w + pl]
        U += [(0, t), (.5, t), (1, t)]
    F_ = []
    for i in range(tramos):
        a = 3 * i
        for k in (0, 1):
            F_ += [(a + k, a + k + 1, a + k + 4), (a + k, a + k + 4, a + k + 3)]
    V, F_ = np.array(V), np.array(F_)
    n = np.cross(V[F_[:, 1]] - V[F_[:, 0]], V[F_[:, 2]] - V[F_[:, 0]])
    F_ = np.where((n[:, 2] < 0)[:, None], F_[:, ::-1], F_)
    m.malla_suelta(V, F_, slot, color, suave=60, UV=np.array(U))
    w = .006
    T = np.array([p0 - v * w, p0 + v * w, p + v * w * .6, p - v * w * .6])
    m.malla_suelta(T, [(0, 1, 2), (0, 2, 3)], slot, color, suave=0, UV=np.array([(.5, 0), (.5, 0), (.5, .1), (.5, .1)]))


for k in range(3):
    sitio = [(x, y, float(cota(x, y)) - .02, math.degrees(g), e * 1.12) for x, y, z, g, e, *_ in UN[f"aspidistra{k}"]
             if not en_monticulo(x, y) and tipo(x, y) not in ("edificio", "asfalto", "via", "senda", "ladrillo", "hormigon")]
    m = pz.malla(f"aspidistra_{k}", instancias=sitio, colision="ninguna", sombra=True)
    for nivel, (cuantas, mas, tramos) in enumerate(((34, 1.0, 5), (17, 1.55, 3), (8, 2.3, 2))):
        r = np.random.default_rng(500 + k)
        with m.en(nivel):
            for i in range(cuantas):
                a = i * 2.399963 + r.uniform(-.4, .4)
                d = .27 * math.sqrt(r.random())
                base = (d * math.cos(a), d * math.sin(a), 0)
                joven = 1 - d / .27
                hoja_cinta(m, "plantas_hoja", ("#2b4a1f", "#365a26", "#22401b", "#436424")[i % 4], base, a + r.uniform(-.5, .5),
                           r.uniform(.16, .34), r.uniform(.4, .56), r.uniform(.1, .14) * mas, .75 + .55 * joven + r.uniform(-.1, .15),
                           r.uniform(.9, 1.8), tramos)


# ---------------------------------------------------------------- matas de hoja pequeña: seto bajo y boj
def mata(nombre, sitios, radio, alto, cuantas, largo_h, verdes, semilla):
    m = pz.malla(nombre, instancias=sitios, colision="caja")
    for nivel, (n_, mas) in enumerate(((cuantas, 1.0), (cuantas // 3, 1.75), (cuantas // 9, 2.9))):
        r = np.random.default_rng(semilla)
        with m.en(nivel):
            grupos = [[], [], []]
            for i in range(n_):
                v = r.normal(size=3)
                v /= np.linalg.norm(v)
                q = r.uniform(.6, 1.0)
                p = v * q * np.array((radio, radio, alto / 2)) * (1 + .12 * math.sin(7 * v[0]) * math.sin(5 * v[1])) + (0, 0, alto * .52)
                largo = largo_h * r.uniform(.85, 1.15) * mas
                grupos[i % 3].append(hoja(p, math.atan2(v[1], v[0]) + r.uniform(-1, 1), r.uniform(-.3, 1.0), r.uniform(-.8, .8), largo, largo * .62, .15, -.05))
            for g, color in enumerate(verdes):
                pon(m, grupos[g], "plantas_hoja", color)


# seto bajo detrás de las aspidistras de South Maestri: por dentro del borde que mira al parque
PLANO = json.loads(Path("D:/dev/plaza-lafayette/datos/plano_plaza.json").read_text(encoding="utf-8"))
seto = []
for ext, _ in PLANO["parterres"]:
    P = np.array(ext, float)
    if P[:, 1].mean() > -35:
        continue
    giro = 1 if sum(P[i, 0] * P[(i + 1) % len(P), 1] - P[(i + 1) % len(P), 0] * P[i, 1] for i in range(len(P))) > 0 else -1
    resto = 0.0
    for i in range(len(P)):
        a, b = P[i], P[(i + 1) % len(P)]
        largo = float(np.linalg.norm(b - a))
        u = (b - a) / max(largo, 1e-6)
        fuera = np.array((u[1], -u[0])) * giro
        if fuera[1] > .5:
            while resto < largo:
                q = a + u * resto - fuera * .12
                if tipo(*q) in ("parterre", "tierra", "cesped") and not en_monticulo(*q, .4):
                    seto.append((q[0], q[1], float(cota(*q)) - .03, azar.uniform(0, 360), azar.uniform(.9, 1.1)))
                resto += .38
            resto -= largo
if seto:
    mata("seto", seto, .27, .55, 360, .052, ("#2f4d23", "#3b5c2a", "#284420"), 600)

# ---------------------------------------------------------------- jardinera del Hébert (hebert.png): boj, dos arbustos de varas y hierba
# Cotas del mantillo triangulado en ed_osm328669307, con el pie de cada planta dentro de la tierra.
# dos matas de boj recortadas, densas y opacas: un cuerpo cerrado y una piel tupida de hoja menuda (hebert.png)
boj = [(-44.2, -64.25, -1.8265, 0.0, 0.92), (-44.85, -63.9, -1.8479, 140.0, 1.0)]
m = pz.malla("boj", instancias=boj, colision="caja")
RX, RZ = .42, .40
for nivel, (n_, mas, lados) in enumerate(((2600, 1.0, 18), (800, 1.75, 12), (260, 2.9, 8))):
    r = np.random.default_rng(700)
    with m.en(nivel):
        V = [(RX * .9 * math.sin(t) * math.cos(f_), RX * .9 * math.sin(t) * math.sin(f_), RZ + .02 - RZ * .93 * math.cos(t))
             for t in np.linspace(0, math.pi, lados // 2 + 1) for f_ in np.linspace(0, 2 * math.pi, lados + 1)[:-1]]
        F_ = []
        for i in range(lados // 2):
            for j in range(lados):
                a_, b_ = i * lados + j, i * lados + (j + 1) % lados
                F_ += [(a_, b_, b_ + lados), (a_, b_ + lados, a_ + lados)]
        m.malla_suelta(V, F_, "plantas_hoja", "#1d3018", suave=70, UV=np.tile((.3, .5), (len(V), 1)))
        grupos = [[], [], []]
        for i in range(n_):
            v = r.normal(size=3)
            v /= np.linalg.norm(v)
            p = v * r.uniform(.9, 1.02) * np.array((RX, RX, RZ)) + (0, 0, RZ + .02)
            largo = .036 * r.uniform(.85, 1.15) * mas
            grupos[i % 3].append(hoja(p - v * largo * .3, math.atan2(v[1], v[0]) + r.uniform(-1.4, 1.4), r.uniform(-.6, .9), r.uniform(-.8, .8), largo, largo * .66, .15, -.05))
        for g, color in enumerate(("#2c4a20", "#385a27", "#22391a")):
            pon(m, grupos[g], "plantas_hoja", color)


# dos arbustos pelados: cañas finas que se abren desde el pie y se ramifican
def rama(m, r, p, v, largo, grueso, orden, ordenes, gordo):
    for k in range(2):
        v = v + r.normal(0, .14, 3)
        v /= np.linalg.norm(v)
        q = p + v * largo / 2
        m.barras(p, q, max(grueso * (1 - .22 * k), .0035) * gordo, "plantas_seca", "#5d5146", lados=5 if orden == 0 and gordo == 1 else 3)
        if orden < ordenes:
            w = v + r.normal(0, .65, 3)
            w[2] = abs(w[2]) * .8 + .25
            rama(m, r, q, w / np.linalg.norm(w), largo * r.uniform(.45, .65), grueso * .55, orden + 1, ordenes, gordo)
        p = q


varas = [(-46.1, -60.8, -1.9246, 20.0, 1.05), (-46.3, -57.9, -1.9951, 200.0, 0.9)]
m = pz.malla("varas", instancias=varas, colision="caja")
for nivel, (canas, ordenes, gordo) in enumerate(((9, 2, 1.0), (8, 1, 1.6), (6, 1, 2.6))):
    r = np.random.default_rng(800)
    with m.en(nivel):
        for i in range(canas):
            a = i * 2.399963 + r.uniform(-.3, .3)
            abre = r.uniform(.12, .55)
            v = np.array((math.cos(a) * abre, math.sin(a) * abre, 1.0))
            rama(m, r, np.array((.04 * math.cos(a), .04 * math.sin(a), 0.0)), v / np.linalg.norm(v), r.uniform(.7, 1.05), .016, 0, ordenes, gordo)

pz.guardar(oclusion=False)
(AQUI / "ESTADO.txt").write_text("v4\n", encoding="utf-8")
print("tapiz", [len(s) for s in sitios], "arbustos", len(matas))
