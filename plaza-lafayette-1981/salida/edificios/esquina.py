"""La esquina del Hébert con South Maestri Place, copiada de lo que hoy sigue igual (datos/investigacion/realidad_hebert.md).

Medidas sobre hebert.png con su cámara calibrada. No entran el roble, las farolas ni los arbustos (van en otras piezas), ni nada posterior a 1981.
"""
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from kit import Hueco, Marco, triangular

GRANITO, CALIZA = "#3c2723", "#cdc8ba"
PARED = ((-36.3, -67.8), (-43.8, -66.0))                   # paño de los huecos cuadrados, de izquierda a derecha visto desde la calle
CURVA = [(-40.66, -61.01), (-41.57, -61.13), (-42.09, -60.81), (-42.59, -60.44), (-43.3, -59.53), (-43.65, -59.05), (-43.95, -58.46), (-44.2, -58.02),
         (-44.44, -57.52), (-44.69, -57.07), (-44.83, -56.61)]
FRENTE = [(-44.83, -56.61), (-45.47, -56.6), (-46.15, -56.68), (-47.0, -56.65)]
CALLEJON = [(-47.0, -56.65), (-49.8, -73.4)]
DETRAS = [(-45.5, -73.0), (-43.8, -66.0), (-42.0, -66.44), (-41.03, -62.55)]


def suelo_cota(cota, p):
    return float(cota(p[0], p[1]))


def tira(m, a, b, ancho, z0a, z0b, alto, slot, color):
    """Bordillo de a a b, con el canto exterior en la línea y hacia dentro `ancho`; sigue el terreno."""
    a, b = np.array(a, float), np.array(b, float)
    u = (b - a) / np.linalg.norm(b - a)
    n = np.array((-u[1], u[0]))
    if np.dot(n, np.array((-45.6, -62.0)) - (a + b) / 2) < 0:
        n = -n
    q = [a, b, b + n * ancho, a + n * ancho]
    zs = [z0a, z0b, z0b, z0a]
    bajo = [(x[0], x[1], z - .15) for x, z in zip(q, zs)]
    alto_ = [(x[0], x[1], z + alto) for x, z in zip(q, zs)]
    caras = [alto_] + [[bajo[i], bajo[(i + 1) % 4], alto_[(i + 1) % 4], alto_[i]] for i in range(4)]
    centro = np.mean(bajo + alto_, 0)
    for c in caras:
        c = np.array(c)
        nr = np.cross(c[1] - c[0], c[2] - c[0])
        if np.dot(nr, c.mean(0) - centro) < 0:
            c = c[::-1]
        m.cuad(c[None], slot, color)


def arriba(m, pts, slot, color):
    T = np.array(pts, float)
    if np.cross(T[1] - T[0], T[2] - T[0])[2] < 0:
        T = T[::-1]
    m.tri(T[None], slot, color)


def mantillo(pz):
    """Corteza parda rojiza y mate (textura dibujada aquí): el estuco teñido salía gris azulado a la sombra."""
    r = "edificios_mantillo"
    d = pz.dir / "tex"
    d.mkdir(parents=True, exist_ok=True)
    azar = np.random.default_rng(11)
    im = Image.new("RGB", (512, 512), (132, 74, 50))
    dib = ImageDraw.Draw(im)
    tonos = [(160, 92, 60), (138, 76, 50), (178, 112, 74), (108, 60, 42), (188, 138, 92)]
    for _ in range(2600):
        x, y = azar.uniform(0, 512, 2)
        g, l = azar.uniform(0, 6.28), azar.uniform(7, 19)
        dx, dy = math.cos(g) * l, math.sin(g) * l
        dib.polygon([(x - dx, y - dy), (x - dy * .4, y + dx * .4), (x + dx, y + dy)], fill=tonos[azar.integers(5)])
    im.save(d / f"{r}.png")
    s = np.asarray(im, float) / 255
    media = [round(float(v), 4) for v in (((s + .055) / 1.055) ** 2.4).reshape(-1, 3).mean(0)]
    return pz.material(r, tipo="opaco", color=f"tex/{r}.png", color_vertice=True, lado_m=1.0, media=media, rugosidad=1.0)


def jardinera(m, cota, corteza):
    for tramo, ancho, alto, color, slot in ((CURVA, .25, .30, "#332420", "c_granito"), (FRENTE, .3, .36, "#332420", "c_granito"), (CALLEJON, .18, .30, "#9d9a92", "c_hormigon")):
        for a, b in zip(tramo[:-1], tramo[1:]):
            L = math.dist(a, b)
            n = max(1, round(L / 1.4))
            for i in range(n):
                p, q = np.add(a, np.subtract(b, a) * (i / n)), np.add(a, np.subtract(b, a) * ((i + .996) / n))
                tira(m, p, q, ancho, suelo_cota(cota, p), suelo_cota(cota, q), alto, slot, color)
    borde = CURVA + FRENTE[1:] + [CALLEJON[1]] + DETRAS
    q = np.array(borde)
    T = triangular(q)
    z = np.array([suelo_cota(cota, p) + .25 for p in q])
    azar = np.random.default_rng(1981)
    tonos = ["#8a5238", "#6e3f2b", "#9c6445", "#5e3422", "#a9795a"]   # color final de cada astilla (kit lo divide por la media de la textura)
    for t in np.asarray(T):
        P = np.column_stack([q[t], z[t]])
        arriba(m, P, corteza, None)
        area = abs((P[1, 0] - P[0, 0]) * (P[2, 1] - P[0, 1]) - (P[1, 1] - P[0, 1]) * (P[2, 0] - P[0, 0])) / 2
        with m.en(0):                                              # astillas de corteza y hojas secas
            for _ in range(int(area * 95)):
                r, s = sorted(azar.random(2))
                c = P[0] * r + P[1] * (s - r) + P[2] * (1 - s) + (0, 0, .012)
                g, l = azar.uniform(0, 6.28), azar.uniform(.035, .085)
                d = np.array((math.cos(g), math.sin(g), 0)) * l
                e = np.array((-d[1], d[0], 0)) * .45
                alza = np.array((0, 0, azar.uniform(0, .035)))
                color = "#a58a4c" if azar.random() < .05 else tonos[azar.integers(5)]
                arriba(m, [c - d, c + e, c + d + alza], corteza, color)
    with m.en(0):                                                  # matas de hierba junto a la esquina
        for x, y in ((-44.6, -57.4), (-45.4, -57.1), (-44.2, -58.2), (-46.2, -57.3)):
            zz = suelo_cota(cota, (x, y)) + .26
            for _ in range(70):
                p = np.array((x + azar.normal(0, .09), y + azar.normal(0, .09), zz))
                g = azar.uniform(0, 6.28)
                punta = p + (math.cos(g) * .06, math.sin(g) * .06, azar.uniform(.05, .13))
                lado = np.array((-math.sin(g), math.cos(g), 0)) * .008
                arriba(m, [p - lado, p + lado, punta], "c_estuco_viejo", "#56702c")


def muro(m, cota, z0):
    """Caliza con sus juntas y churretes, bloque de zócalo, peldaños, asta con la bandera caída y toma de agua."""
    f = Marco.entre(*PARED, z0)
    L = math.dist(*PARED)
    azar = np.random.default_rng(7)
    libre = lambda a0, a1: a1 < 3.45 or a0 > 4.65
    with m.en(0, 1):
        for a in (0.55, 2.0, 3.25, 4.85, 6.25, 7.45):
            m.caja(f, a - .007, a + .007, 2.0, 40.0, 0, .004, "c_negro", "#8f8a7e")
        for b in np.arange(4.9, 40, 2.9):
            for a0, a1 in ((0, 3.45), (4.65, L)):
                m.caja(f, a0, a1, b, b + .014, 0, .004, "c_negro", "#8f8a7e")
        for _ in range(90):                                        # churretes grises que bajan
            a = azar.uniform(.05, L - .15)
            if not libre(a, a + .1):
                continue
            b1 = azar.choice([2.0 + azar.uniform(.3, 1.6), azar.uniform(5, 14), 14.0])
            w, h = azar.uniform(.015, .07), azar.uniform(.3, 2.2)
            c = .002 + azar.random() * .0015
            m.plano(f, a, a + w, max(2.0, b1 - h), max(2.3, b1), c, "c_travertino", ["#b3aea1", "#bcb7aa", "#a9a598"][azar.integers(3)])
    m.plano(f, 0, L, 2.0, 2.45, .0045, "c_travertino", "#aaa598")     # mancha sobre el zócalo
    # bloque de granito que sale hacia la calle: 2 m de alto, con sus placas
    m.caja(f, .05, 5.83, -.5, 2.0, 0, 4.0, "c_granito", GRANITO, sin="abajo")
    for a in (1.6, 3.7):
        m.caja(f, a - .007, a + .007, -.3, 2.0, 4.0, 4.008, "c_negro", "#140c0a")
    # siete peldaños que se abren hacia el lado, desde la puerta
    for k in range(7):
        m.caja(f, -13.0 + .265 * k, 4.95 - .265 * k, -.5 if k == 0 else .17 * k, .17 * (k + 1), 0, 8.86 - .3 * k, "c_granito", "#4d3a35", sin="abajo")
        with m.en(0):
            m.caja(f, -13.0 + .265 * k, 4.95 - .265 * k, .17 * (k + 1) - .025, .17 * (k + 1) + .004, 8.86 - .3 * k, 8.86 - .3 * k + .03, "c_granito", "#6a5650")
    # asta blanca sobre el bloque y bandera caída, en pliegues
    q = f.p(4.81, 0, 3.75)
    m.torno((float(q[0]), float(q[1]), z0 + 2.0), [(.18, 0), (.18, .14), (.11, .26), (.065, 11.6), (.12, 11.65), (.12, 11.8), (.001, 11.83)], "c_pintura", "#e8e6e0", n=10)
    ondas = [(0, .00), (.09, .09), (.17, -.02), (.27, .08), (.36, -.03), (.44, .06), (.52, .0)]
    for i, ((a0, c0), (a1, c1)) in enumerate(zip(ondas[:-1], ondas[1:])):
        x0, x1 = 4.84 + a0 * .85, 4.84 + a1 * .85
        cae0, cae1 = a0 * 1.6, a1 * 1.6
        color = "#9c2330" if i % 2 == 0 else "#e3e0d8"
        if i < 2:
            color = "#232f5c" if i == 0 else "#9c2330"
        Q = [f.p(x0, 9.7 - cae0 * .4, 3.75 + c0), f.p(x1, 9.7 - cae1 * .4 - .1, 3.75 + c1), f.p(x1, 13.3 - cae1, 3.75 + c1), f.p(x0, 13.3 - cae0, 3.75 + c0)]
        m.cuad(np.array(Q)[None], "c_lona", color)
        m.cuad(np.array(Q[::-1])[None], "c_lona", color)
    # toma de agua de los bomberos (dos bocas)
    for da in (-.17, .17):
        for p0, p1, g in (((6.99 + da, .25, .05), (6.99 + da, .62, .05), .11), ((6.99 + da, .62, .05), (6.99 + da * 1.5, .66, .24), .13), ((6.99 + da * 1.5, .66, .24), (6.99 + da * 1.6, .66, .3), .17)):
            m.barras(f.p(*p0), f.p(*p1), g, "c_acero", "#a7a69e")
    # zócalo de la cara del callejón
    g = Marco.entre((-43.8, -66.0), (-45.5, -73.0), z0)
    m.caja(g, 0, math.dist((-43.8, -66.0), (-45.5, -73.0)), -.5, 2.0, 0, .12, "c_granito", GRANITO, sin="abajo")


def espiga(pz):
    """Textura de ladrillo rojo en espiga (dibujada aquí)."""
    r = "edificios_espiga"
    d = pz.dir / "tex"
    d.mkdir(parents=True, exist_ok=True)
    N, l = 1024, 64                                                # 1024 px = 1,6 m; ladrillo de 2 x 1 (0,2 x 0,1 m)
    azar = np.random.default_rng(3)
    base = np.array([[150, 74, 60], [132, 64, 54], [163, 86, 66], [120, 62, 56], [156, 96, 82]])
    celdas = N // l
    im = Image.new("RGB", (N, N), (112, 96, 88))
    dib = ImageDraw.Draw(im)
    tono = {}
    for i in range(celdas):
        for j in range(celdas):
            k = (i - j) % 4
            if k in (1, 3):
                continue
            w, h = (2, 1) if k == 0 else (1, 2)
            x, y = i, j
            c = tuple(int(v) for v in base[azar.integers(5)] * azar.uniform(.9, 1.08))
            for ox in (-celdas, 0, celdas):
                for oy in (-celdas, 0, celdas):
                    dib.rectangle(((x + ox) * l + 2, (y + oy) * l + 2, (x + ox + w) * l - 3, (y + oy + h) * l - 3), fill=c)
    ruido = azar.normal(0, 7, (N, N, 1))
    a = np.clip(np.asarray(im, float) + ruido, 0, 255).astype(np.uint8)
    Image.fromarray(a).save(d / f"{r}.png")
    s = a / 255
    media = [round(float(v), 4) for v in (np.where(s <= .04045, s / 12.92, ((s + .055) / 1.055) ** 2.4)).reshape(-1, 3).mean(0)]
    return pz.material(r, tipo="opaco", color=f"tex/{r}.png", color_vertice=True, lado_m=1.6, media=media, rugosidad=.85)


def dentro(p, pol):
    x, y = p
    res = False
    for (x0, y0), (x1, y1) in zip(pol, pol[1:] + pol[:1]):
        if (y0 > y) != (y1 > y) and x < x0 + (y - y0) / (y1 - y0) * (x1 - x0):
            res = not res
    return res


def acera(m, cota, ranura):
    """Acera de ladrillo en espiga con bandas grises a sardinel, del pie del edificio al bordillo; callejón de cemento con su rejilla."""
    import calles
    f = Marco.entre(*PARED, 0)
    p0, u, n = np.array(PARED[0]), f.u[:2], f.n[:2]
    plano_jardin = CURVA + FRENTE[1:] + [CALLEJON[1]] + DETRAS
    paso = .5
    for a in np.arange(-16.0, 16.0, paso):
        for c in np.arange(0.0, 16.0, paso):
            q = [p0 + u * (a + da) + n * (c + dc) for da, dc in ((0, 0), (paso, 0), (paso, paso), (0, paso))]
            med = np.mean(q, 0)
            if any(calles.tipo(*p) in (calles.ASFALTO, calles.VIA) for p in q) or dentro(med, plano_jardin):   # el borde lo remata el suelo
                continue
            callejon = -57.0 < med[0] < -46 and med[1] < -61 and not dentro(med, plano_jardin)
            P = [(x, y, float(cota(x, y)) + .022) for x, y in q]
            banda = (a % 3.0) < .25 or 8.0 <= c < 8.25
            slot, color = ("c_hormigon", "#a7a29a") if callejon else ((("c_hormigon", "#7f7a74")) if banda else (ranura, None))
            for t in ((0, 1, 2), (0, 2, 3)):
                arriba(m, [P[i] for i in t], slot, color)
    for i in range(24):                                            # rejilla del sumidero del callejón
        x = -50.2 + i * .2
        if x > -47.0:
            break
        z = float(cota(x, -57.0)) + .03
        arriba(m, [(x, -57.15, z), (x + .12, -57.15, z), (x + .12, -56.85, z)], "c_hierro", "#3a3a36")
        arriba(m, [(x, -57.15, z), (x + .12, -56.85, z), (x, -56.85, z)], "c_hierro", "#3a3a36")


def pon(pz, m, cota):
    z0 = float(cota(-42.25, -59.48))
    muro(m, cota, z0)
    jardinera(m, cota, mantillo(pz))
    acera(m, cota, espiga(pz))
