"""python -X utf8 salida/monumentos/gen.py : Henry Clay (centro), John McDonogh (lado de St. Charles) y Benjamin Franklin (lado de Camp), (solo pedestales, figuras, placas y guirnaldas; el montículo, los bordillos y los setos los pone salida/suelo).

Las figuras de bronce se esculpen antes con esc.py (Blender) y se leen de figuras/*.npz; aquí se ponen los pedestales, los adornos,
los bordillos y los setos. Cada monumento se modela mirando al este (+x) alrededor del origen y se coloca con su giro. Fuentes y supuestos: NOTAS.md.
"""
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

AQUI = Path(__file__).parent
sys.path.insert(0, str(AQUI.parents[1] / "blender"))
sys.path.insert(0, str(AQUI.parents[1] / "tools"))
from kit import Pieza, _lin  # noqa: E402

try:
    from cota import cota
except ImportError:
    cota = lambda x, y: 0.0  # noqa: E731
    print("AVISO: falta tools/cota.py, apoyados en cota 0")

TEX = AQUI / "tex"
TEX.mkdir(exist_ok=True)
rng = np.random.default_rng(1981)


def placa(nombre, lineas, w, h, fondo, tinta, grano):
    """Lámina con la inscripción. lineas: (texto, alto relativo)."""
    img = np.full((h, w, 3), fondo, float) + rng.normal(0, grano, (h, w, 1))
    im = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(im)
    total = sum(a for _, a in lineas) * 1.45
    paso = min(1.0, .9 / total)
    y = h * (1 - total * paso) / 2
    for t, a in lineas:
        tam = int(a * h * paso)
        fu = ImageFont.truetype("C:/Windows/Fonts/times.ttf", tam)
        while d.textlength(t, font=fu) > w * .9:
            tam -= 1
            fu = ImageFont.truetype("C:/Windows/Fonts/times.ttf", tam)
        d.text((w / 2, y), t, font=fu, fill=tinta, anchor="ma")
        y += a * h * paso * 1.45
    im.save(TEX / f"{nombre}.png")


placa("clay", [(t, .1) for t in ("THIS STATUE OF HENRY CLAY WAS", "ERECTED A.D 1856 ON CANAL STREET", "AT THE INTERSECTION OF ROYAL AND", "ST CHARLES STREETS AND WAS REMOVED", "TO LAFAYETTE SQUARE A.D 1900.")],
      1024, 600, (138, 134, 128), (228, 226, 218), 16)
placa("franklin", [("BENJAMIN FRANKLIN", .085), ("1706\u20131790", .07), ("\u2014\u2014", .03), ("\u201cSAVE WHILE YOU ARE YOUNG", .046), ("TO SPEND WHILE YOU ARE OLD", .046), ("ONE PENNY SAVED IS BETTER", .046), ("THAN TWO PENNIES EARNED\u201d", .046),
                   ("POOR RICHARD\u2019S SAYINGS", .028), ("DEDICATED TO THE PEOPLE", .032), ("OF", .03), ("NEW ORLEANS", .04), ("BY", .03), ("HENRY WADSWORTH GUSTINE", .042), ("OF CHICAGO, ILLINOIS", .032), ("A.D. 1926", .03)],
      680, 812, (56, 46, 36), (168, 148, 112), 6)
placa("mcdonogh", [("TO", .11), ("JOHN M\u1d9cDONOGH", .26), ("FROM THE", .12), ("PVBLIC SCHOOL CHILDREN", .14), ("OF NEW ORLEANS", .14), ("1892\u20131898", .12)], 1024, 470, (206, 203, 194), (35, 33, 30), 9)

# fondo del bronce patinado: el color lo pone cada vértice
Image.fromarray(np.clip(205 + rng.normal(0, 7, (256, 256, 1)).repeat(3, 2), 0, 255).astype(np.uint8)).save(TEX / "patina.png")
MEDIA = float(_lin(205 / 255))
# granito de grano fino: 1 m de lado en 1024 píxeles, motas de 2 a 5 mm
base_ = 218 + rng.normal(0, 5, (512, 512))
motas = rng.random((512, 512))
base_[motas < .10] -= 46
base_[motas > .93] += 24
Image.fromarray(np.clip(base_, 0, 255).astype(np.uint8)).resize((1024, 1024), Image.BILINEAR).convert("RGB").save(TEX / "granito.png")
MEDIA_G = float(_lin(212 / 255))

pz = Pieza("monumentos")
for n in ("clay", "franklin", "mcdonogh"):
    pz.material(f"monumentos_{n}", tipo="opaco", color=f"tex/{n}.png", rugosidad=.55, metal=0.0, lado_m=1.0)
pz.material("monumentos_granito", tipo="opaco", color="tex/granito.png", color_vertice=True, rugosidad=.75, metal=0.0, lado_m=1.0, media=[MEDIA_G] * 3)
pz.material("monumentos_patina", tipo="opaco", color="tex/patina.png", color_vertice=True, rugosidad=.52, metal=0.12, lado_m=1.0, media=[MEDIA] * 3)

GRANITO, GRIS, MARMOL = "#bcb8ae", "#8f8c85", "#d9d6cc"
PATINA_HOJA = "#56604f"


def figura(m, nombre):
    """Las figuras de figuras/<nombre>.npz, cada nivel en el suyo."""
    f = np.load(AQUI / "figuras" / f"{nombre}.npz")
    for k in f.files:
        if not k.startswith("V"):
            continue
        lod, ranura = int(k[1]), k[3:]
        V, F, N, C = (f[f"{x}{lod}|{ranura}"] for x in "VFNC")
        T = np.clip(C / MEDIA, 0, 1)
        with m.en(lod):
            m.tri(V[F], ranura, N=N[F], C=T[F])


def bloque(m, z0, z1, x, y, slot="monumentos_granito", color=GRANITO, x1=None, y1=None):
    """Sillar centrado de semiejes x, y (x1, y1: los de arriba, si se estrecha)."""
    x1, y1 = x if x1 is None else x1, y if y1 is None else y1
    V = [(sx * a, sy * b, z) for z, a, b in ((z0, x, y), (z1, x1, y1)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    F = [(0, 1, 5), (0, 5, 4), (1, 2, 6), (1, 6, 5), (2, 3, 7), (2, 7, 6), (3, 0, 4), (3, 4, 7), (4, 5, 6), (4, 6, 7)]
    m.malla_suelta(V, F, slot, color, suave=0)


def moldura(m, perfil, slot="monumentos_granito", color=GRANITO):
    """Perfil (semiancho, z) barrido en planta cuadrada: basas y cornisas."""
    with m.en(0, 1):
        for (a, z0), (b, z1) in zip(perfil, perfil[1:]):
            bloque(m, z0, z1, a, a, slot, color, b, b)
    with m.en(2):
        (a, z0), (b, z1) = perfil[0], perfil[-1]
        w = max(p[0] for p in perfil)
        bloque(m, z0, z1, w, w, slot, color)


def lamina(m, x, ancho, z0, z1, slot, x1=None):
    """Placa en la cara delantera (+x); x1: el x de arriba si la cara está inclinada."""
    x1 = (x if x1 is None else x1) + .010                                       # un dedo fuera de la piedra: a milímetros, el redondeo del lote (4 mm)
    x += .010                                                                   # la hace parpadear contra ella y no se lee
    V = [(x, -ancho / 2, z0), (x, ancho / 2, z0), (x1, ancho / 2, z1), (x1, -ancho / 2, z1)]
    UV = [(0, 1), (1, 1), (1, 0), (0, 0)]                                       # -y queda a la izquierda de quien mira desde +x
    m.malla_suelta(V, [(0, 1, 2), (0, 2, 3)], slot, None, suave=0, UV=UV)


def caras(semi):
    """Las cuatro caras de un dado cuadrado: punto(a, z, c) con a a lo largo y c hacia fuera."""
    for e in range(4):
        q = e * math.pi / 2
        n, t = np.array((math.cos(q), math.sin(q), 0)), np.array((-math.sin(q), math.cos(q), 0))
        yield lambda a, z, c=0.0, n=n, t=t: n * (semi + c) + t * a + np.array((0, 0, z))


def relieve(m, P, contorno, fondo, color):
    """Figura plana (a, z) levantada 'fondo' sobre la cara, con el canto en bisel."""
    q = np.array(contorno, float)
    c = q.mean(0)
    B = [P(a, z, 0) for a, z in q]
    A_ = [P(*(c + (p - c) * .72), fondo) for p in q]
    cima = P(c[0], c[1], fondo * 1.25)
    n = len(q)
    T = []
    for i in range(n):
        j = (i + 1) % n
        T += [(B[i], B[j], A_[j]), (B[i], A_[j], A_[i]), (A_[i], A_[j], cima)]
    T = np.array(T)
    nor = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
    fuera = P(0, 0, 1) - P(0, 0, 0)
    T[nor @ fuera < 0] = T[nor @ fuera < 0][:, ::-1]
    m.tri(T, "monumentos_granito", color)


def palmetas(m, semi, z0, alto, hueco=0.0, color="#b4b0a6"):
    """Friso de palmetas con volutas; hueco: medio ancho libre en el centro (para el escudo)."""
    paso = alto * 1.2
    for P in caras(semi):
        tramos = [(-semi, -hueco), (hueco, semi)] if hueco else [(-semi, semi)]
        for a0, a1 in tramos:
            k = max(1, round((a1 - a0) / paso))
            w = (a1 - a0) / k
            for i in range(k):
                c = a0 + w * (i + .5)
                raiz = np.array((c, z0 + alto * .24))
                for g_ in (-1.35, -.9, -.45, 0, .45, .9, 1.35):                     # pétalos de punta redonda
                    d, t = np.array((math.sin(g_), math.cos(g_))), np.array((math.cos(g_), -math.sin(g_)))
                    L = alto * (.70 - .13 * abs(g_))
                    an = alto * .065
                    forma = [raiz + t * an * .25, raiz - t * an * .25, raiz + d * L * .65 - t * an, raiz + d * L * .9 - t * an * .8, raiz + d * L, raiz + d * L * .9 + t * an * .8, raiz + d * L * .65 + t * an]
                    relieve(m, P, forma, alto * .06, color)
                relieve(m, P, [raiz + (math.cos(a) * alto * .085, math.sin(a) * alto * .085) for a in np.linspace(0, 6.28, 9)[:-1]], alto * .10, color)
                for s in (-1, 1):                                                  # volutas
                    cen = np.array((c + s * w * .27, z0 + alto * .2))
                    pts = [(cen[0] + s * math.cos(3.14 - t_ * .52) * alto * .17 * (1 - t_ / 15), cen[1] + math.sin(t_ * .52) * alto * .16 * (1 - t_ / 15)) for t_ in range(14)]
                    for p0, p1 in zip(pts, pts[1:]):
                        m.barras(P(*p0, .006), P(*p1, .006), alto * .035, "monumentos_granito", color)
                    m.barras(P(c, z0 + alto * .1, .006), P(*pts[0], .006), alto * .032, "monumentos_granito", color)
                borde = c + w / 2
                if i < k - 1:                                                      # capullo entre palmetas
                    relieve(m, P, [(borde, z0 + alto * .3), (borde + alto * .07, z0 + alto * .6), (borde, z0 + alto * .86), (borde - alto * .07, z0 + alto * .6)], alto * .055, color)
                    for s in (-1, 1):
                        relieve(m, P, [(borde, z0 + alto * .26), (borde + s * alto * .16, z0 + alto * .55), (borde + s * alto * .17, z0 + alto * .72), (borde + s * alto * .09, z0 + alto * .52)], alto * .045, color)


# ---------------------------------------------------------------- Henry Clay (Joel T. Hart)
def clay():
    z0 = cota(-.11, .34)
    m = pz.malla("clay", instancias=[(-.11, .34, z0, 180, 1)])
    bloque(m, -.9, .75, 2.05, 2.05, "monumentos_granito", GRIS)
    bloque(m, .75, 2.05, 1.8, 1.8, "monumentos_granito", GRIS, 1.55, 1.55)                # dados de piedra rústica
    lamina(m, 1.815, 1.85, .85, 1.95, "monumentos_clay", 1.60)
    moldura(m, [(1.6, 2.05), (1.6, 2.22), (1.55, 2.27), (1.5, 2.35)])
    bloque(m, 2.35, 3.25, 1.32, 1.32, "monumentos_granito", GRANITO, 1.24, 1.24)
    moldura(m, [(1.31, 3.25), (1.31, 3.36), (1.24, 3.42)])
    bloque(m, 3.42, 4.12, 1.03, 1.03, "monumentos_granito", "#a5a19a")
    moldura(m, [(.99, 4.12), (.92, 4.19), (.85, 4.22), (.75, 4.28)])
    bloque(m, 4.28, 5.62, .72, .72, "monumentos_granito", GRANITO, .68, .68)        # dado con los recuadros
    with m.en(0, 1):
        for P in caras(.70):
            for h0, h1, a0, a1 in ((4.42, 4.48, -.48, .48), (5.42, 5.48, -.48, .48), (4.48, 5.42, -.52, -.46), (4.48, 5.42, .46, .52)):
                m.cuad([[P(a0, h0, .025), P(a1, h0, .025), P(a1, h1, .025), P(a0, h1, .025)]], "monumentos_granito", "#a9a59d")
    moldura(m, [(.70, 5.62), (.77, 5.65), (.77, 5.70), (.73, 5.72)])
    bloque(m, 5.72, 5.98, .73, .73, "monumentos_granito", "#cfcbc0")                # faja de palmetas
    with m.en(0):
        palmetas(m, .73, 5.74, .23)
    moldura(m, [(.74, 5.96), (.82, 6.02), (.93, 6.08), (.93, 6.18), (.90, 6.26), (.88, 6.28)])
    bloque(m, 6.28, 6.42, .80, .80)
    figura(m, "clay")


# ---------------------------------------------------------------- Benjamin Franklin (1926, regalo de H. W. Gustine)
def franklin():
    z0 = cota(43.16, -9.86)
    m = pz.malla("franklin", instancias=[(43.16, -9.86, z0, 0, 1)])
    bloque(m, -.8, .36, .90, .90)                                                # sillar ancho de la foto de 1968
    moldura(m, [(.71, .36), (.71, .42), (.66, .55), (.58, .62), (.57, .66)])
    with m.en(0):                                                                # hojas de acanto del talón
        for P in caras(.66):
            for i in range(9):
                a = -.56 + .14 * i
                for g_ in (-.05, 0, .05):
                    m.barras(P(a, .43, .03), P(a + g_, .57 - abs(g_) * .6, -.02), .013, "monumentos_granito", "#a09c93")
    bloque(m, .66, 1.93, .545, .545, x1=.525, y1=.525)
    lamina(m, .5455, .74, .76, 1.62, "monumentos_franklin", .532)
    with m.en(0):                                                                # marco de la placa
        for a0, a1, b0, b1 in ((-.385, .385, .745, .76), (-.385, .385, 1.62, 1.635), (-.385, -.37, .76, 1.62), (.37, .385, .76, 1.62)):
            x0_, x1_ = .5525 - (b0 - .76) * .0157, .5525 - (b1 - .76) * .0157
            m.cuad([[(x0_, a0, b0), (x0_, a1, b0), (x1_, a1, b1), (x1_, a0, b1)]], "c_bronce", "#2c251c")
    moldura(m, [(.53, 1.66), (.555, 1.68), (.555, 1.70), (.525, 1.70)])
    with m.en(0):
        palmetas(m, .522, 1.71, .2, hueco=.14)
    for lod in (0, 1):                                                           # escudo de barras en el friso
        with m.en(lod):
            for P in caras(.525):
                per = [(-.13, 1.93), (-.13, 1.64), (0, 1.55), (.13, 1.64), (.13, 1.93)]
                V = [P(a, z, .035) for a, z in per] + [P(a, z, -.01) for a, z in per]
                T = [(0, 1, 2), (0, 2, 3), (0, 3, 4)] + [t for i in range(5) for t in ((i, i + 5, (i + 1) % 5 + 5), (i, (i + 1) % 5 + 5, (i + 1) % 5))]
                m.malla_suelta(V, T, "monumentos_granito", GRANITO, suave=0)
                if lod == 0:
                    for i in range(5):
                        a = -.092 + .046 * i
                        m.barras(P(a, 1.64, .04), P(a, 1.85, .04), .009, "monumentos_granito", "#8f8b83")
                    m.barras(P(-.125, 1.855, .04), P(.125, 1.855, .04), .008, "monumentos_granito", "#8f8b83")
    moldura(m, [(.53, 1.93), (.60, 1.98), (.67, 2.02), (.67, 2.12), (.62, 2.16)])
    bloque(m, 2.16, 2.28, .50, .50)
    bloque(m, 2.28, 2.40, .43, .43)
    bloque(m, 2.40, 2.50, .40, .46, "c_bronce", "#3a3a30")
    figura(m, "franklin")


# ---------------------------------------------------------------- John McDonogh (1898)
def hoja(m, c, d, largo, ancho, arriba, color=PATINA_HOJA):
    c, d, a = np.array(c, float), np.array(d, float), np.array(arriba, float)
    d /= np.linalg.norm(d)
    l = np.cross(a, d)
    l /= np.linalg.norm(l) + 1e-9
    V = [c, c + d * largo * .45 + l * ancho, c + d * largo, c + d * largo * .45 - l * ancho, c + d * largo * .45 + a * ancho * .5]
    T = [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4), (0, 3, 2), (0, 2, 1)]
    m.tri(np.array(V)[np.array(T)], "monumentos_patina", color)


def ramo(m, c, fuera, n, r, azar, con_hojas=True):
    """Ramillete de guirnalda: flores de pétalos y hojas."""
    c, f = np.array(c, float), np.array(fuera, float)
    f /= np.linalg.norm(f)
    for i in range(n):
        p = c + azar.normal(0, r * 1.1, 3)
        u = np.cross(f, (0, 0, 1.0))
        u /= np.linalg.norm(u) + 1e-9
        v = np.cross(f, u)
        V = [p + f * r * .7] + [p + (u * math.cos(a) + v * math.sin(a)) * r * (1.0 if k % 2 == 0 else .62) for k, a in enumerate(np.linspace(0, 2 * math.pi, 11)[:-1])]
        V += [p - f * r * .2]
        T = [(0, 1 + k, 1 + (k + 1) % 10) for k in range(10)] + [(11, 1 + (k + 1) % 10, 1 + k) for k in range(10)]
        tono = int(azar.uniform(78, 150))
        m.tri(np.array(V)[np.array(T)], "monumentos_patina", f"#{tono - 10:02x}{tono:02x}{tono - 14:02x}")
        for k_ in range(3 if r < .06 else 0):                                     # corazón de la flor
            a_ = 2 * math.pi * k_ / 3
            m.barras(p + f * r * .7, p + f * r * .95 + (u * math.cos(a_) + v * math.sin(a_)) * r * .3, r * .16, "monumentos_patina", "#46503f")
        if con_hojas:
            for _ in range(1):
                d = azar.normal(0, 1, 3)
                d -= f * (d @ f)
                hoja(m, p - f * .01, d + f * .3, r * azar.uniform(2.2, 3.2), r * .7, f)


def voluta(m, x0, x1, y, z0, z1):
    """Cartela con los cantos enrollados."""
    n = 10
    zs = np.linspace(z0, z1, n)
    borde = [y + .03 * math.sin(math.pi * (z - z0) / (z1 - z0) * 2.0) + (.035 if z > z1 - .09 or z < z0 + .09 else 0) for z in zs]
    V = [(x, s * borde[i], zs[i]) for x in (x0, x1) for s in (-1, 1) for i in range(n)]
    ix = lambda cara, s, i: cara * 2 * n + s * n + i
    T = []
    for i in range(n - 1):
        T += [(ix(1, 0, i), ix(1, 1, i), ix(1, 1, i + 1)), (ix(1, 0, i), ix(1, 1, i + 1), ix(1, 0, i + 1))]
        T += [(ix(0, 0, i), ix(1, 0, i), ix(1, 0, i + 1)), (ix(0, 0, i), ix(1, 0, i + 1), ix(0, 0, i + 1))]
        T += [(ix(1, 1, i), ix(0, 1, i), ix(0, 1, i + 1)), (ix(1, 1, i), ix(0, 1, i + 1), ix(1, 1, i + 1))]
    T += [(ix(1, 0, n - 1), ix(1, 1, n - 1), ix(0, 1, n - 1)), (ix(1, 0, n - 1), ix(0, 1, n - 1), ix(0, 0, n - 1))]
    m.malla_suelta(V, T, "c_marmol", MARMOL, suave=30)


def mcdonogh():
    z0 = cota(-42.88, 10.61)
    m = pz.malla("mcdonogh", instancias=[(-42.88, 10.61, z0, 180, 1)])
    azar = np.random.default_rng(1898)
    for lod, n in ((0, 40), (1, 20), (2, 8)):
        with m.en(lod):
            m.torno((0, 0, 0), [(1.20, -.9), (1.20, .30), (1.16, .38), (.01, .38)], "c_marmol", MARMOL, n=n, suave=30)
            m.torno((0, 0, 0), [(.79, .33), (.79, .38), (.74, .43), (.72, .45), (.72, .80), (.74, .83), (.78, .86), (.78, .92), (.74, .95), (.01, .95)], "c_marmol", MARMOL, n=n, suave=30)
            m.torno((0, 0, 0), [(.44, .95), (.37, 1.2), (.325, 2.30), (.37, 2.32), (.37, 2.38), (.33, 2.40), (.345, 2.55), (.39, 2.72), (.45, 2.80), (.47, 2.86), (.43, 2.90), (.46, 2.93), (.46, 2.96), (.01, 2.97)], "c_marmol", MARMOL, n=n * 4 // 5, suave=35)
    with m.en(0):
        for i in range(22):                                                      # hojas talladas y ovas del capitel
            a = 2 * math.pi * i / 22
            d = np.array((math.cos(a), math.sin(a), 0))
            for g_ in (-.05, 0, .05):
                e = np.array((math.cos(a + g_), math.sin(a + g_), 0))
                m.barras(d * .345 + (0, 0, 2.43), e * .40 + (0, 0, 2.72 - abs(g_) * 1.4), .012, "c_marmol", "#cbc7bc")
            t_ = np.array((-d[1], d[0], 0))
            ovo = lambda rad, aa, zz: d * rad + t_ * aa + (0, 0, zz)
            m.barras(ovo(.462, 0, 2.80), ovo(.478, 0, 2.858), .030, "c_marmol", "#d4d0c5", lados=8)
            for s_ in (-1, 1):
                m.barras(ovo(.458, s_ * .045, 2.866), ovo(.455, s_ * .02, 2.795), .009, "c_marmol", "#9d998f")
            lengua = [ovo(.36, -.04, 2.47), ovo(.36, .04, 2.47), ovo(.435, .03, 2.70), ovo(.455, 0, 2.755), ovo(.435, -.03, 2.70), ovo(.42, 0, 2.62)]
            m.tri(np.array(lengua)[np.array([(0, 1, 5), (1, 2, 5), (2, 3, 5), (3, 4, 5), (4, 0, 5)])], "c_marmol", "#c4c0b5")
        for i in range(8):                                                       # rollos del collarino
            a = 2 * math.pi * (i + .5) / 8
            d, t = np.array((math.cos(a), math.sin(a), 0)), np.array((-math.sin(a), math.cos(a), 0))
            m.barras(d * .39 - t * .06 + (0, 0, 2.35), d * .39 + t * .06 + (0, 0, 2.35), .04, "c_marmol", MARMOL, lados=8)
    voluta(m, .25, .66, .46, .95, 1.385)
    lamina(m, .6615, .86, .975, 1.365, "monumentos_mcdonogh")
    with m.en(0, 1):                                                              # volutas de la cartela
        for s in (-1, 1):
            for zc, rr, giro in ((1.315, .068, 1), (1.035, .058, -1)):
                pts = [np.array((.655, s * (.47 + rr * (1 - t / 13) * math.cos(t * .62)), zc + giro * rr * (1 - t / 13) * math.sin(t * .62))) for t in range(13)]
                for a_, b_ in zip(pts, pts[1:]):
                    m.barras(a_, b_, .017, "c_marmol", MARMOL, lados=6)
                m.barras((.25, s * .47, zc), (.66, s * .47, zc), rr * .8, "c_marmol", MARMOL, lados=10)
    # guirnaldas de bronce: la grande que cuelga a la izquierda de la cartela, las palmas tras los pies y la corona bajo el busto
    for lod, n, paso in ((0, 3, 1), (1, 1, 2)):
        with m.en(lod):
            az = np.random.default_rng(7)
            for i in range(0, 17, paso):
                t = i / 16
                a = -.55 - 1.25 * t
                r = .50 + .26 * math.sin(math.pi * min(1, t * 1.3))
                c = (r * math.cos(a), r * math.sin(a), 1.40 - .45 * math.sin(t * math.pi * .75))
                ramo(m, c, (math.cos(a), math.sin(a), .35), n, .045 if lod == 0 else .085, az)
            for i in range(0, 16, paso):
                a = -1.6 + 3.2 * i / 15
                c = (.40 * math.cos(a), .40 * math.sin(a), 2.985 + .02 * math.sin(i * 2.1))
                ramo(m, c, (math.cos(a), math.sin(a), .5), 1 if lod else 2, .038 if lod == 0 else .07, az)
            for s in (-1, 1):                                                      # frondas pegadas al fuste (c21)
                for i in range(0, 12, paso):
                    t = i / 11
                    a = s * (.12 + 1.0 * t)
                    c = np.array((.375 * math.cos(a), .375 * math.sin(a), 1.50 + .05 * math.sin(math.pi * t) - .06 * t))
                    for g_ in (-1, 1):
                        hoja(m, c, (-.1 * math.sin(a), s * math.cos(a), g_ * .7), .11 if lod == 0 else .16, .022, (math.cos(a), math.sin(a), 0), "#3c4636")
            # la guirnalda gruesa: sube desde la izquierda de la base por detrás de los pies del niño
            camino = np.array([(.30, -.78, .98), (.46, -.70, 1.03), (.55, -.60, 1.13), (.55, -.53, 1.27), (.46, -.46, 1.40), (.37, -.34, 1.47), (.36, -.18, 1.50), (.37, -.02, 1.50)])
            n_ = 34 if lod == 0 else 15
            s_ = np.linspace(0, len(camino) - 1, n_)
            pts = np.stack([np.interp(s_, np.arange(len(camino)), camino[:, j]) for j in range(3)], 1)
            for i, (a_, b_) in enumerate(zip(pts, pts[1:])):
                m.barras(a_, b_, .075 - .025 * i / n_, "monumentos_patina", "#2c3428", lados=8 if lod == 0 else 4)
                fuera = np.array((a_[0], a_[1], 0))
                fuera /= np.linalg.norm(fuera)
                for _ in range(6 if lod == 0 else 4):
                    d = az.normal(0, 1, 3)
                    o = az.normal(0, 1, 3)
                    o /= np.linalg.norm(o)
                    hoja(m, a_ + o * .055, d + o, .085 if lod == 0 else .12, .032, fuera + o * .5, "#343d2e" if az.random() < .7 else "#56604c")
    with m.en(0, 1):                                                             # medallón redondo sobre la cartela
        V = [np.array((.40, 0, 1.55)) + .065 * np.array((math.cos(e) * math.cos(a) * .6, math.cos(e) * math.sin(a), math.sin(e))) for e in np.linspace(-1.5, 1.5, 7) for a in np.linspace(0, 2 * math.pi, 13)[:-1]]
        T = [t for i in range(6) for j in range(12) for t in ((i * 12 + j, i * 12 + (j + 1) % 12, (i + 1) * 12 + (j + 1) % 12), (i * 12 + j, (i + 1) * 12 + (j + 1) % 12, (i + 1) * 12 + j))]
        m.malla_suelta(V, T, "c_bronce", PATINA_HOJA, suave=60)
    figura(m, "mcdonogh")


clay()
franklin()
mcdonogh()
pz.guardar()
(AQUI / "ESTADO.txt").write_text("v2\n", encoding="utf-8")
