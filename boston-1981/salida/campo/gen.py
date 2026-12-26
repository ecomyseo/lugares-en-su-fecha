"""El campo de 1981: Puopolo, Langone, bochas, piscina Mirabella, borde del agua. python -X utf8 salida/campo/gen.py

Puopolo se ajusta a las referencias del usuario. Las dimensiones son estimadas en el plano local.
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from shapely.geometry import LineString, Point, Polygon, box

sys.path.insert(0, "D:/dev/boston-1981/blender")
sys.path.insert(0, "D:/dev/boston-1981/tools")
from kit import *  # noqa: E402,F403
from cota import cota  # noqa: E402
import geo  # noqa: E402

if not hasattr(geo, "area"):                                          # kit.triangular la pide
    geo.area = lambda p: .5 * float(np.sum(p[:, 0] * np.roll(p[:, 1], -1) - np.roll(p[:, 0], -1) * p[:, 1]))

AQUI = Path(__file__).resolve().parent
PBR = Path("D:/dev/verrazano-1980_dl/pbr")
(AQUI / "tex").mkdir(exist_ok=True)
if not hasattr(geo, "terreno"):
    geo.terreno = lambda: cota                                       # kit la pide para la oclusión del suelo
pz = Pieza("campo")


def lineal(im):
    a = np.asarray(im.convert("RGB").resize((64, 64)), float) / 255
    return [round(float(v), 4) for v in np.where(a <= .04045, a / 12.92, ((a + .055) / 1.055) ** 2.4).mean((0, 1))]


def material(nombre, origen, lado):
    d = dict(tipo="opaco", color=f"tex/{nombre}.png", normal=f"tex/{nombre}_n.png", rugosidad=f"tex/{nombre}_r.png", color_vertice=True, lado_m=lado, variacion=.35)
    for fich, suf in (("color", ""), ("normal", "_n"), ("rugosidad", "_r")):
        im = Image.open(PBR / origen / f"{fich}.jpg").resize((1024, 1024))
        im.save(AQUI / "tex" / f"{nombre}{suf}.png")
        if not suf:
            d["media"] = lineal(im)
    d["rugosidad"] = .96                                              # mate: rasante no debe brillar
    return pz.material(nombre, **d)


material("campo_cesped", "Grass004", 2.5)
material("campo_tierra", "Concrete034", 3.0)
material("campo_asfalto", "Asphalt031", 3.0)


def z(x, y):
    return float(cota(x, y))


def suelo(m, poli, slot, color, alza, paso=2.5):
    """Lámina pegada al terreno: se corta en cuadros y cada vértice toma su cota."""
    P = Polygon(poli).buffer(0)
    x0, y0, x1, y1 = P.bounds
    T = []
    for x in np.arange(x0, x1, paso):
        for y in np.arange(y0, y1, paso):
            c = P.intersection(box(x, y, x + paso, y + paso))
            for g in getattr(c, "geoms", [c]):
                if g.geom_type != "Polygon" or g.area < .01:
                    continue
                q = np.array(g.exterior.coords)[:-1]
                for t in triangular(q):
                    v = q[t]
                    a1, a2 = v[1] - v[0], v[2] - v[0]
                    if a1[0] * a2[1] - a1[1] * a2[0] < 0:
                        v = v[::-1]
                    if min(z(a, b) for a, b in v) > 1.0:                      # en el agua cota() da el fondo: fuera
                        T.append([[a, b, z(a, b) + alza] for a, b in v])
    m.tri(T, slot, color)


def linea(m, puntos, ancho, color, alza):
    suelo(m, LineString(puntos).buffer(ancho / 2, cap_style="flat", join_style="mitre").exterior.coords if not _cerrada(puntos) else LineString(puntos).buffer(ancho / 2).exterior.coords, "c_pintura", color, alza, 2.0)


def _cerrada(p):
    return np.allclose(p[0], p[-1])


def seguido(puntos, paso):
    """Puntos cada `paso` metros a lo largo de una línea."""
    L = LineString(puntos)
    n = max(1, round(L.length / paso))
    return np.array([L.interpolate(i / n, normalized=True).coords[0] for i in range(n + 1)])


def valla(m, puntos, alto, malla=.22, color="#7d8285"):
    """Valla de tela metálica: postes, tubo de arriba y alambres en rombo."""
    P = seguido(puntos, 3.0)
    B = np.array([[x, y, z(x, y)] for x, y in P])
    A = B + [0, 0, alto]
    with m.en(0, 1):
        m.barras(B, A, .08, "c_hierro", color, lados=5)
        m.barras(A[:-1], A[1:], .05, "c_acero", color, lados=4)
    with m.en(0):
        for i in range(len(B) - 1):
            d = B[i + 1] - B[i]
            largo = np.linalg.norm(d[:2])
            u = d / largo
            P0, P1 = [], []
            for s in (1, -1):
                for k in np.arange(-alto, largo, malla * 1.4):
                    a0, a1 = max(k, 0), min(k + alto, largo)
                    if a1 - a0 < .05:
                        continue
                    h0, h1 = a0 - k, a1 - k
                    if s < 0:
                        h0, h1 = alto - h0, alto - h1
                    P0.append(B[i] + u * a0 + [0, 0, h0])
                    P1.append(B[i] + u * a1 + [0, 0, h1])
            m.barras(P0, P1, .006, "c_acero", color, lados=3)
    with m.en(1, 2):
        for h in (alto * .33, alto * .66):
            m.barras(B[:-1] + [0, 0, h], B[1:] + [0, 0, h], .02, "c_acero", color)


def foco(m, x, y, alto, hacia):
    """Poste claro y fino con bastidor de 4,4 x 1 m y dos filas de seis focos (aérea de ca. 1976)."""
    b = z(x, y)
    m.torno((x, y, b), [(.2, 0), (.17, 1), (.1, alto), (0, alto)], "c_acero", "#cfd1cc", n=10)
    g = Marco.entre((x - hacia[1] * 2.2, y + hacia[0] * 2.2), (x + hacia[1] * 2.2, y - hacia[0] * 2.2), b + alto - 1.05)
    if np.dot(g.n[:2], hacia) < 0:
        g = Marco.entre(g.p(4.4, 0, 0)[:2], g.p(0, 0, 0)[:2], b + alto - 1.05)
    m.cajas(g, [(0, 4.4, h, h + .07, -.04, .04) for h in (0, .52, 1.04)], "c_acero", "#b4b7b4", sin="")
    m.cajas(g, [(a, a + .06, 0, 1.11, -.03, .03) for a in (0, 1.45, 2.89, 4.34)], "c_acero", "#b4b7b4", sin="")
    m.cajas(g, [(a, a + .42, h + .09, h + .48, -.08, .24) for a in np.arange(.14, 4.0, .73) for h in (0, .52)], "c_acero", "#d8dad8", sin="")


def grada(m, p0, p1, filas=5):
    """Grada de aluminio; p0 → p1 de izquierda a derecha vista desde el público que mira hacia fuera (c sale hacia el campo)."""
    b = z(*((np.array(p0) + p1) / 2))
    f = Marco.entre(p0, p1, b)
    L = float(np.linalg.norm(np.array(p1) - p0))
    for i in range(filas):
        c = (filas - i) * .7
        h = .42 + i * .3
        m.caja(f, 0, L, h, h + .05, c, c + .28, "c_acero", "#aeb2b4", sin="")
        with m.en(0, 1):
            m.caja(f, 0, L, h - .28, h - .24, c + .35, c + .62, "c_acero", "#8f9294", sin="")
    for a in np.arange(.1, L, 2.4):
        m.barras([f.p(a, 0, c) for c in (.75, filas * .7 + .2)], [f.p(a, .4 + (filas - 1) * .3, .75), f.p(a, .4, filas * .7 + .2)], .06, "c_acero", "#77797a")
        m.barras([f.p(a, .4 + (filas - 1) * .3, .75)], [f.p(a, 1.5 + (filas - 1) * .3, .72)], .04, "c_acero", "#77797a")
    m.barras([f.p(0, 1.45 + (filas - 1) * .3, .72)], [f.p(L, 1.45 + (filas - 1) * .3, .72)], .05, "c_acero", "#8f9294")


def banco(m, x, y, giro):
    b = z(x, y)
    u = np.array([np.cos(np.radians(giro)), np.sin(np.radians(giro))])
    f = Marco.entre((x - u[0], y - u[1]), (x + u[0], y + u[1]), b)
    m.cajas(f, [(0, 2, .42, .46, c, c + .1, ) for c in (-.22, -.1, .02, .14)], "c_madera", "#3f5a42", sin="")
    m.cajas(f, [(0, 2, h, h + .09, -.3, -.26) for h in (.56, .68, .8)], "c_madera", "#3f5a42", sin="")
    for a in (.15, 1.85):
        m.cajas(f, [(a - .04, a + .04, 0, .42, -.25, .2), (a - .03, a + .03, .42, .92, -.32, -.27)], "c_hierro", "#2a2c2b", sin="")


def rombo(m, casa, hacia, base, color_t="#9a7250"):
    """Diamante de béisbol: tierra, césped de dentro, líneas, bases, montículo y malla de protección."""
    casa = np.array(casa, float)
    u = np.array(hacia, float) - casa
    u /= np.linalg.norm(u)
    v = np.array([-u[1], u[0]])
    d = base * 2 ** -.5
    b1, b3, b2 = casa + (u - v) * d, casa + (u + v) * d, casa + u * 2 * d
    mont = casa + u * base * .66
    t = np.radians(np.linspace(-68, 68, 24))
    arco = [mont + (u * np.cos(a) + v * np.sin(a)) * base * 1.02 for a in t]
    suelo(m, [casa - v * 2 - u * 2, casa + v * 2 - u * 2, *arco[::-1]][::1], "campo_tierra", color_t, .045)
    k = .14
    dentro = [casa + (mont - casa) * k + (p - casa) * (1 - k) for p in (casa, b1, b2, b3)]
    suelo(m, dentro, "campo_cesped", "#55732f", .06)
    circ = lambda c, r: [c + r * np.array([np.cos(a), np.sin(a)]) for a in np.linspace(0, 2 * np.pi, 20)[:-1]]
    suelo(m, circ(mont, base * .1), "campo_tierra", color_t, .07)
    suelo(m, circ(casa, base * .15), "campo_tierra", color_t, .065)
    for p in (casa + (u - v) * d * 2.3, casa + (u + v) * d * 2.3):
        linea(m, [casa, p], .09, "#e8e6df", .08)
    for p in (b1, b2, b3, casa):
        m.caja(Marco((p[0] - .19, p[1], z(*p) + .07), (1, 0, 0)), 0, .38, 0, .07, -.19, .19, "c_lona", "#efece2", sin="abajo")
    # malla de protección detrás del bateador, en tres paños
    r = base * .34
    P = [casa + (-u * np.cos(a) + v * np.sin(a)) * r for a in np.radians((-75, -28, 28, 75))]
    valla(m, P, 6.0, .3)


# ------------------------------------------------------------ hierba y tierra en una sola malla de 0,5 m, mezcladas por vértice
_g = np.asarray(Image.open(PBR / "Grass004" / "color.jpg").convert("L").resize((1024, 1024)), float)
_d = np.asarray(Image.open(PBR / "Concrete034" / "color.jpg").convert("L").resize((1024, 1024)), float)
_t = np.clip(.80 + (_g - _g.mean()) / _g.std() * .11 + (_d - _d.mean()) / _d.std() * .05, 0, 1)
Image.fromarray((_t * 255).astype(np.uint8)).convert("RGB").save(AQUI / "tex/campo_mezcla.png")
MEDIA = float(np.mean(np.where(_t <= .04045, _t / 12.92, ((_t + .055) / 1.055) ** 2.4)))
pz.material("campo_mezcla", tipo="opaco", color="tex/campo_mezcla.png", normal="tex/campo_cesped_n.png", rugosidad=.97, color_vertice=True, lado_m=2.0, media=[MEDIA] * 3)


def ruido(x, y, celda, semilla):
    r = np.random.default_rng(semilla).random((256, 256))
    u, v = x / celda, y / celda
    i, j = np.floor(u).astype(int), np.floor(v).astype(int)
    a, b = u - i, v - j
    a, b = a * a * (3 - 2 * a), b * b * (3 - 2 * b)
    g = lambda di, dj: r[(i + di) % 256, (j + dj) % 256]
    return (g(0, 0) * (1 - a) + g(1, 0) * a) * (1 - b) + (g(0, 1) * (1 - a) + g(1, 1) * a) * b


def _tierra_tex():
    """Tierra batida de 4 x 4 m: grano, pisadas de zapatilla y pasadas de rastrillo, con su normal."""
    n, r = 1024, np.random.default_rng(1981)

    def liso(celdas):
        g = (r.random((celdas, celdas)) * 255).astype(np.uint8)
        g = np.tile(g, (3, 3))
        im = Image.fromarray(g).resize((3 * n, 3 * n), Image.BICUBIC)
        return np.asarray(im.crop((n, n, 2 * n, 2 * n)), float) / 255 - .5

    alto = liso(16) * .5 + liso(96) * .35 + liso(512) * .3
    Y, X = np.mgrid[0:n, 0:n]
    rastrillo = np.clip(liso(5) * 4, 0, 1)
    alto += np.sin((Y + 26 * liso(7)) * 2 * np.pi * 64 / n) * .16 * rastrillo
    huellas = Image.new("L", (n, n), 0)
    d = ImageDraw.Draw(huellas)
    for _ in range(34):                                               # rastros de pasos, de 24 x 10 cm
        p, a = r.random(2) * n, r.random() * 6.283
        for k in range(int(r.integers(3, 8))):
            u = np.array([np.cos(a), np.sin(a)])
            q = (p + u * 150 * k + np.array([-u[1], u[0]]) * (22 if k % 2 else -22)) % n
            for largo, ancho, desp in ((20, 13, 16), (13, 11, -22)):  # suela y tacón
                c = q + u * desp
                e = [c + u * largo * np.cos(s) + np.array([-u[1], u[0]]) * ancho * np.sin(s) for s in np.linspace(0, 6.283, 14)]
                for dx in (-n, 0, n):
                    for dy in (-n, 0, n):
                        d.polygon([(float(x) + dx, float(y) + dy) for x, y in e], fill=int(150 + r.integers(100)))
    h = np.asarray(huellas, float) / 255
    alto -= h * .55
    col = np.clip(.80 + alto * .16 - h * .07, 0, 1)
    Image.fromarray((col * 255).astype(np.uint8)).convert("RGB").save(AQUI / "tex/campo_polvo.png")
    nx, ny = (np.roll(alto, -1, 1) - np.roll(alto, 1, 1)) * -3.2, (np.roll(alto, -1, 0) - np.roll(alto, 1, 0)) * 3.2
    N = np.dstack([nx, ny, np.ones_like(nx)])
    N /= np.linalg.norm(N, axis=2, keepdims=True)
    Image.fromarray(((N * .5 + .5) * 255).astype(np.uint8)).save(AQUI / "tex/campo_polvo_n.png")
    return float(np.mean(np.where(col <= .04045, col / 12.92, ((col + .055) / 1.055) ** 2.4)))


MEDIA_P = _tierra_tex()
pz.material("campo_polvo", tipo="opaco", color="tex/campo_polvo.png", normal="tex/campo_polvo_n.png", rugosidad=.97, color_vertice=True, lado_m=4.0, media=[MEDIA_P] * 3)


def hierba_y_tierra(m, poli, calvas, pisadas=(), alza=.04, paso=.5, semilla=7, perfil=None):
    """Hierba segada y tierra con el corte limpio de borde comido. calvas: (cx, cy, rx, ry, giro, color). pisadas: (x, y, radio) de tierra removida."""
    import shapely
    from shapely import contains_xy
    P = Polygon(poli)

    def en(X, Y):
        """W (tierra si > .5), color de la hierba y color de la tierra en esos puntos."""
        n1, n2, n3 = ruido(X, Y, 7.0, semilla), ruido(X, Y, 2.1, semilla + 1), ruido(X, Y, .9, semilla + 2)
        n4 = ruido(X, Y, .35, semilla + 3)
        if perfil is not None:
            return perfil(X, Y, n1, n2, n3, n4)
        W, D = np.zeros(X.shape), np.zeros((*X.shape, 3))
        D[:] = hexa("#968460")
        for cx, cy, rx, ry, giro, color in calvas:
            g = np.radians(giro)
            a = ((X - cx) * np.cos(g) + (Y - cy) * np.sin(g)) / rx
            b = (-(X - cx) * np.sin(g) + (Y - cy) * np.cos(g)) / ry
            d = np.hypot(a, b) + ((n1 - .5) * .45 + (n2 - .5) * .3) + ((n3 - .5) * 1.6 + (n4 - .5) * 1.1) / min(rx, ry)
            w = np.clip(.5 + (1.0 - d) * 2.5, 0, 1)
            D[(w > .5) & (w > W)] = hexa(color)
            W = np.maximum(W, w)
        hierba = hexa("#55603a") * (.9 + .22 * n2 + .12 * (n4 - .5))[..., None] + (hexa("#77764c") - hexa("#55603a")) * np.clip((n1 - .45) * 3, 0, 1)[..., None]
        seco = np.maximum(np.clip((W - .12) * 1.6, 0, .6), np.clip((n2 * n3 - .5) * 2.2, 0, .55))     # hierba rala y reseca junto a las calvas
        hierba = hierba * (1 - seco[..., None]) + hexa("#8a7c58") * seco[..., None]
        for cx, cy, rx, ry in ((-17, -43, 14, 7), (-26, -37, 8, 6)):     # hierba más oscura junto a la grada (aérea de ca. 1976)
            k = np.clip(1.6 - np.hypot((X - cx) / rx, (Y - cy) / ry) + (n1 - .5) * .7 + (n2 - .5) * .4, 0, 1)
            hierba *= (1 - .22 * k)[..., None]
        tierra = D * (.9 + .14 * n3 + .08 * n1)[..., None]
        for px, py, rr in pisadas:                                     # círculos pisados (plato, lanzador, bases): más oscuros y de borde claro
            k = np.clip((rr + (n3 - .5) * .7 + (n4 - .5) * .35 - np.hypot(X - px, Y - py)) * 4 + .5, 0, 1)
            tierra *= (1 - .24 * k)[..., None]
            W = np.maximum(W, k)
        return W, hierba, tierra

    x0, y0, x1, y1 = P.bounds
    X, Y = np.meshgrid(np.arange(x0, x1 + paso, paso), np.arange(y0, y1 + paso, paso))
    W, _, _ = en(X, Y)
    s = (W > .5).astype(int)
    mezcla = (s[:-1, :-1] + s[:-1, 1:] + s[1:, :-1] + s[1:, 1:]) % 4 != 0
    mez = en(X[:-1, :-1] + paso / 2, Y[:-1, :-1] + paso / 2)[0] > .5
    mezcla |= mez != (s[:-1, :-1] > 0)
    cx, cy = X[:-1, :-1] + paso / 2, Y[:-1, :-1] + paso / 2
    shapely.prepare(P)
    esquinas = contains_xy(P, X, Y)
    dentro4 = esquinas[:-1, :-1] & esquinas[:-1, 1:] & esquinas[1:, :-1] & esquinas[1:, 1:]
    toca = shapely.intersects(P, shapely.box(X[:-1, :-1], Y[:-1, :-1], X[:-1, :-1] + paso, Y[:-1, :-1] + paso))
    tris = []                                                          # triángulos (n, 3, 2) en planta
    for mitad, sel in ((paso, dentro4 & ~mezcla), (paso / 2, dentro4 & mezcla)):
        ox, oy = X[:-1, :-1][sel], Y[:-1, :-1][sel]
        for i in range(int(round(paso / mitad))):
            for j in range(int(round(paso / mitad))):
                a = np.stack([ox + i * mitad, oy + j * mitad], 1)
                q = [a, a + [mitad, 0], a + [mitad, mitad], a + [0, mitad]]
                tris += [np.stack([q[0], q[1], q[2]], 1), np.stack([q[0], q[2], q[3]], 1)]
    borde_ = []
    for iy_, ix_ in zip(*np.nonzero(toca & ~dentro4)):                 # las casillas del borde, recortadas al polígono: canto recto
        c = P.intersection(box(X[iy_, ix_], Y[iy_, ix_], X[iy_, ix_] + paso, Y[iy_, ix_] + paso))
        for g in getattr(c, "geoms", [c]):
            if g.geom_type != "Polygon" or g.area < 1e-4:
                continue
            for tr in shapely.constrained_delaunay_triangles(g).geoms:
                v = np.array(tr.exterior.coords)[:3]
                d1, d2 = v[1] - v[0], v[2] - v[0]
                borde_.append(v if d1[0] * d2[1] - d1[1] * d2[0] > 0 else v[::-1])
    T = np.concatenate([*tris, np.array(borde_)])
    if perfil is not None:
        # Cada triángulo que cruza la franja se parte en un triángulo y un cuadrilátero.
        # Los dos lados comparten los puntos de corte, incluso en las curvas.
        h = en(T[..., 0], T[..., 1])[0] - .5
        bits = h > 0
        mixtos = np.any(bits, axis=1) & ~np.all(bits, axis=1)
        grupos = [T[~mixtos]]
        for k in range(3):
            j, l = (k + 1) % 3, (k + 2) % 3
            sel = mixtos & (bits[:, j] == bits[:, l])
            a, b, c = T[sel, k], T[sel, j], T[sel, l]
            def corte(extremo, ind):
                f = h[sel, k] / (h[sel, k] - h[sel, ind])
                return a + np.clip(f, .0001, .9999)[:, None] * (extremo - a)
            u1, u2 = corte(b, j), corte(c, l)
            grupos.extend(np.stack(tr, axis=1) for tr in ((a, u1, u2), (u1, b, c), (u1, c, u2)))
        T = np.concatenate(grupos)
    Z = np.asarray(cota(T[..., 0], T[..., 1]), float)
    T, Z = T[Z.min(1) > 1.0], Z[Z.min(1) > 1.0]
    c = T.mean(1)
    es_tierra = en(c[:, 0], c[:, 1])[0] > .5
    V = np.dstack([T[..., 0], T[..., 1], Z + alza])
    _, hi, ti = en(T[..., 0], T[..., 1])
    for sel, col, slot, lado, media in ((~es_tierra, hi, "campo_mezcla", 2.0, MEDIA), (es_tierra, ti, "campo_polvo", 4.0, MEDIA_P)):
        m.tri(V[sel], slot, UV=V[sel][..., :2] / lado, C=np.clip(col[sel] / media, 0, 1))


def penachos(m, lineas, semilla=3):
    """Hierba sin segar, tupida, al pie de vallas, muros y postes (solo de cerca)."""
    r = np.random.default_rng(semilla)
    B, C = [], []
    for linea_ in lineas:
        L = LineString(linea_)
        for s in np.arange(0, L.length, .11):
            q = np.array(L.interpolate(s).coords[0]) + r.normal(0, .07, 2)
            zz = z(*q) + .04
            if zz < 1.1:
                continue
            alto_, tono = r.uniform(.08, .2), r.uniform(.85, 1.2)
            for _ in range(7):
                a = r.random() * 6.283
                u = np.array([np.cos(a), np.sin(a), 0]) * .012
                p = np.array([q[0], q[1], zz]) + [r.uniform(-.07, .07), r.uniform(-.07, .07), 0]
                punta = p + [r.uniform(-.06, .06), r.uniform(-.06, .06), alto_ * r.uniform(.6, 1.2)]
                B.append([p - u, p + u, punta])
                C.append([np.clip(hexa("#7c8748") * tono / MEDIA, 0, 1)] * 3)
    B, C = np.array(B), np.array(C)
    for niveles_, cada in (((0,), 1), ((1,), 9), ((2,), 40)):          # de lejos, menos briznas y más anchas
        b_ = B[::cada].copy()
        medio = b_[:, :2].mean(1, keepdims=True)
        b_[:, :2] = medio + (b_[:, :2] - medio) * cada ** .5
        with m.en(*niveles_):
            for orden in ((0, 1, 2), (1, 0, 2)):
                m.tri(b_[:, orden], "campo_mezcla", N=np.tile([0.0, 0, 1], (len(b_), 3, 1)), UV=np.zeros((len(b_), 3, 2)) + .5, C=C[::cada])


# ------------------------------------------------------------ Puopolo y Langone. Trazado de referencia de las imágenes aportadas.
TIERRA, SECA, HIERBA, VERJA = "#a17f5b", "#968460", "#6c7040", "#2e3432"


m = pz.malla("puopolo")
PUO = [(-39, 21), (59, -12), (40, -68), (31, -75), (-56, -45)]
# Dos zonas de juego en Puopolo. Langone queda al otro lado de las bochas.
# Los ejes de primera y tercera siguen el giro de las bandas rectas junto a Commercial Street.
casa = np.array([31.5, -59.0])
u = np.array([-.42261826, .90630779])
v = np.array([-u[1], u[0]])
PRIMERA, TERCERA = (u - v) / np.sqrt(2), (u + v) / np.sqrt(2)
LADO = 25.8
LANZADOR = 16.0
bases = [casa, casa + PRIMERA * LADO, casa + (PRIMERA + TERCERA) * LADO, casa + TERCERA * LADO]
mont = casa + u * LANZADOR


def contorno_suave(puntos):
    p = np.array(puntos, float)
    for _ in range(3):
        q = np.roll(p, -1, axis=0)
        p = np.stack([.75 * p + .25 * q, .25 * p + .75 * q], axis=1).reshape(-1, 2)
    return Polygon(p)


# La zona pequeña es de tierra clara casi entera, con fondo redondeado y boca oblicua.
menor = contorno_suave([(-51.5, -34.8), (-49.2, -28), (-46.4, -18.2), (-42, -13.1), (-35, -11.9),
                         (-29.2, -13.2), (-24.1, -17), (-22.1, -22.5), (-22.5, -28), (-25.1, -34.5),
                         (-28, -38.3), (-33, -40.3), (-39.6, -38.9), (-45, -37.5), (-48.2, -39.4)])
menor = menor.intersection(Polygon(PUO).buffer(-1.35))


def trazado_puopolo(X, Y, n1, n2, n3, n4):
    import shapely
    a = (X - casa[0]) * PRIMERA[0] + (Y - casa[1]) * PRIMERA[1]
    b = (X - casa[0]) * TERCERA[0] + (Y - casa[1]) * TERCERA[1]
    # Arco exterior entre las dos bandas. El rectángulo redondeado recorta el césped interior.
    arco = 32.7 - np.hypot(a - 5.2, b - 5.0)
    exterior = np.minimum.reduce([arco, a + 1.05, b + .92, 37.6 - a, 37.7 - b])
    da, db = np.abs(a - 11.6) - 8.95, np.abs(b - 11.6) - 8.95
    interior = np.hypot(np.maximum(da, 0), np.maximum(db, 0)) + np.minimum(np.maximum(da, db), 0) - 1.85
    banda = np.minimum(exterior, interior)
    pie = 2.45 - np.hypot(a, b)
    circulo = 2.52 - np.hypot(X - mont[0], Y - mont[1])
    desgaste = 1.0 - np.hypot((a - b) * 1.08, (a + b - 19.7) * .28)
    grande = np.maximum.reduce([banda, pie, circulo, desgaste])
    # Triangulación concentrada en los bordes. El césped entre ambos diamantes queda continuo.
    pequeno = np.full(X.shape, -50., dtype=float)
    cerca = (X < -20) & (X > -54) & (Y > -43) & (Y < -9)
    pequeno[cerca] = np.where(shapely.contains_xy(menor, X[cerca], Y[cerca]), 1., -1.) * shapely.distance(
        shapely.points(X[cerca], Y[cerca]), menor.boundary)
    ondas = .23 * (n1 - .5) + .21 * (n2 - .5) + .12 * (n3 - .5) + .1 * (n4 - .5)
    borde = np.maximum(grande, pequeno) + ondas
    W = np.clip(borde + .5, 0, 1)
    n1 = np.broadcast_to(n1, X.shape)
    tono = .92 + .16 * np.asarray(n1) + .12 * (n2 - .5) + .07 * (n3 - .5) + .06 * (n4 - .5)
    hierba = hexa("#2c401e") * tono[..., None]
    uso = np.clip(.52 * n1 + .3 * n2 + .18 * n3, 0, 1) ** 2
    uso += .42 * np.clip(1.0 + borde / 1.55, 0, 1)
    uso += .17 * np.exp(-((X + 6) / 17) ** 2 - ((Y + 25) / 11) ** 2)
    hierba += (hexa("#53532e") - hexa("#2c401e")) * np.clip(uso, 0, .86)[..., None]
    tierra = hexa("#bc9051") * (.91 + .12 * np.asarray(n1) + .09 * n3 + .04 * (n4 - .5))[..., None]
    tierra *= np.where(pequeno > grande, 1.06, 1.)[..., None]
    tierra *= (1 - .1 * np.clip(1.2 - borde, 0, 1))[..., None]
    for punto in [*bases, mont]:
        t = np.hypot(X - punto[0], Y - punto[1])
        tierra *= (1 - .17 * np.clip(1.3 - t / 1.6, 0, 1))[..., None]
    return W, hierba, tierra


hierba_y_tierra(m, PUO, [], perfil=trazado_puopolo)


def cojin(m, p, color="#e9e6da"):
    """Base de 38 cm, blanca y gastada."""
    f = Marco((p[0], p[1], z(*p) + .045), (*PRIMERA, 0))
    m.caja(f, -.19, .19, 0, .075, -.19, .19, "c_lona", color, sin="abajo", bisel=.02)


for p in bases[1:]:
    cojin(m, p)
valla(m, [(-56, -45), (-39, 21), (59, -12)], 4.2, .22, VERJA)        # oeste y norte, oscura
valla(m, [(59, -12), (45, -53)], 2.4, .25, VERJA)

# recinto pequeño de la esquina sureste (uso sin saber)
m = pz.malla("recinto")
c, e1 = np.array([48.0, -64.5]), np.array([.40, .917])
e2 = np.array([e1[1], -e1[0]])
t = np.linspace(0, 2 * np.pi, 33)
ov = np.array([c + e1 * 12 * np.sign(np.sin(a)) * abs(np.sin(a)) ** .6 + e2 * 5.8 * np.sign(np.cos(a)) * abs(np.cos(a)) ** .6 for a in t])
ov[-1] = ov[0]
suelo(m, ov[:-1], "c_hormigon", "#d2cdc0", .05)
valla(m, ov, 1.5, .3, VERJA)

# ------------------------------------------------------------ focos, banquillos y grada: sitio de las ortofotos de 1990-2008 (datos/revision/parcelas/campo_puopolo.json)
# aérea oblicua de 1976 (BPL 6h440x90z) con la cámara calculada (error 2,5 a 7 m): tres postes al borde de Commercial St y una grada corrida.
# La posición a lo largo del borde sale de la foto; hacia dentro, se apoyan en el borde del campo. Las del norte y Langone, fuera de cuadro: supuestas.
# borde sur = muro bajo tras la grada, medido en la aérea de ca. 1976 (cámara ajustada, error 2 a 4 m); la acera de salida/suelo empieza justo detrás
_E0, _E1 = np.array([-53.2, -45.7]), np.array([28.5, -74.0])
_e = (_E1 - _E0) / np.linalg.norm(_E1 - _E0)
_in = np.array([-_e[1], _e[0]])                                        # hacia el campo (nordeste)


def borde(x, dentro):
    """Punto del borde sur en la abscisa x, metido `dentro` metros en el campo."""
    return np.array([x, _E0[1] + (x - _E0[0]) * _e[1] / _e[0]]) + _in * dentro


m = pz.malla("focos")
for x in (13.0, -34.7, -55.6):                                        # los tres de la foto, todos iguales: 16 m (+-2,5)
    q_ = borde(x, .7)
    d = np.array([-10.0, -27.0]) - q_
    foco(m, *q_, 16, d / np.linalg.norm(d))
for x, y in ((-11.7, 9.9), (32.4, -6.1), (-85.7, 10.8)):              # fuera de la foto: supuestos, con la misma forma
    d = np.array([-10.0, -27.0] if x > -60 else [-112.0, -3.0]) - (x, y)
    foco(m, x, y, 16, d / np.linalg.norm(d))

# grada de tablones claros en siete tramos, con pasillos (cortes medidos en la foto)
m = pz.malla("grada_1976")
CORTES = [29.7, 26.5, 14.7, 7.5, -2.9, -15.3, -27.2, -41.2, -53.5]
for x_e, x_o in zip(CORTES[1:-1], CORTES[2:]):
    p0, p1 = borde(x_e, 1.5), borde(x_o, 1.5)
    u_ = (p1 - p0) / np.linalg.norm(p1 - p0)
    a_, b_ = p0 + u_ * .45, p1 - u_ * .45
    f = Marco.entre(a_, b_, z(*((a_ + b_) / 2)))
    if np.dot(f.n[:2], _in) < 0:
        a_, b_ = b_, a_
        f = Marco.entre(a_, b_, z(*((a_ + b_) / 2)))
    L = float(np.linalg.norm(b_ - a_))
    for i in range(4):
        c_, h = (3 - i) * .68 - .2, .38 + i * .3
        m.caja(f, 0, L, h, h + .06, c_, c_ + .3, "c_madera", "#cdbf9f", sin="")
        with m.en(0, 1):
            m.caja(f, 0, L, h - .27, h - .22, c_ + .36, c_ + .64, "c_madera", "#b6a888", sin="")
    for k in np.linspace(.15, L - .15, max(2, int(L / 2.2) + 1)):
        m.barras([f.p(k, 0, c_) for c_ in (2.0, -.05)], [f.p(k, .35, 2.0), f.p(k, 1.28, -.05)], .07, "c_hierro", "#3c4240")
        m.barras([f.p(k, .35, 2.1)], [f.p(k, 1.28, -.1)], .05, "c_hierro", "#3c4240")
# muro bajo oscuro por detrás y, al este, el remate que dobla hacia el campo (el gancho de la foto).
# Entradas desde Commercial Street: los dos huecos de las puntas del muro (sitio supuesto: en la foto no se distinguen puertas).
gancho = [borde(28.5, 0), borde(31.2, .5), np.array([32.6, -72.4]), np.array([32.4, -71.0]), np.array([31.4, -70.2])]
P = seguido([borde(-50, 0), borde(28.5, 0)], 3.0)
for a_, b_ in [*zip(P, P[1:]), *zip(gancho, gancho[1:])]:
    m.caja(Marco.entre(a_, b_, z(*a_)), 0, float(np.linalg.norm(b_ - a_)), 0, .42, -.15, .15, "c_pintura", "#5b5c55", sin="abajo")
for q_ in (borde(-50, 0), np.array([-55.6, -45.2])):
    m.torno((*q_, z(*q_)), [(.12, 0), (.1, 1.3), (.14, 1.36), (0, 1.45)], "c_hierro", "#2f3533", n=10)

for p0, p1 in (((-13, 12.5), (-8, 11)), ((31.5, -4), (36.5, -5.5))):                 # gradillas blancas junto a la verja norte (2008)
    grada(m, p0, p1, 2)

m = pz.malla("banquillos")
for (ax, ay), (bx, by) in (((46.5, -39), (43.5, -48.5)),):
    p0, p1 = np.array([ax, ay]), np.array([bx, by])
    u_ = (p1 - p0) / np.linalg.norm(p1 - p0)
    n_ = np.array([-u_[1], u_[0]])
    if np.dot(n_, np.array([-4, -24]) - p0) < 0:
        n_ = -n_
    valla(m, [p0 + n_ * 1.4, p1 + n_ * 1.4], 1.9, .3, VERJA)
    q = (p0 + p1) / 2
    g_ = float(np.degrees(np.arctan2(u_[1], u_[0])))
    for k in (-2.3, 0, 2.3):
        banco(m, *(q + u_ * k), g_)

# ------------------------------------------------------------ el cuadro de juego: montículo, goma, cal del día y rodadas (supuesto: aparejo de un partido de julio)
m = pz.malla("cuadro")
cal = "#ddd0ab"


def raya(a, b, ancho=.1, color=cal, alza=.056):
    a, b = np.asarray(a, float), np.asarray(b, float)
    n_ = np.array([-(b - a)[1], (b - a)[0]]) / np.linalg.norm(b - a) * ancho / 2
    P = seguido([a, b], 1.0)
    T = []
    for q, w in zip(P, P[1:]):
        c = [[*(q - n_), z(*q) + alza], [*(w - n_), z(*w) + alza], [*(w + n_), z(*w) + alza], [*(q + n_), z(*q) + alza]]
        T += [[c[0], c[1], c[2]], [c[0], c[2], c[3]]]
    m.tri(T, "c_lona", color)


for d in ((u + v), (u - v)):                                          # líneas de falta hasta los postes
    d = d / np.linalg.norm(d)
    # La valla occidental queda a más de 80 m. El poste debe llegar a la valla.
    borde_falta = Polygon(PUO).boundary.intersection(LineString([casa, casa + d * 150]))
    largo = Point(*casa).distance(borde_falta)
    assert 52 < largo < 90
    raya(casa + d * 2.3, casa + d * LADO, .075)
    fin = casa + d * largo
    m.barras([[*fin, z(*fin)]], [[*fin, z(*fin) + 4.5]], .1, "c_pintura", "#d8b21f", lados=8)
for lado_ in (-1, 1):                                                 # cajones de bateo, 1,2 x 1,8 m
    E = [casa + v * lado_ * a + u * b for a, b in ((.37, -.9), (1.59, -.9), (1.59, .9), (.37, .9))]
    for i in range(4):
        raya(E[i], E[(i + 1) % 4], .08)
for a, b in (((-.55, -.9), (-.55, -2.6)), ((.55, -.9), (.55, -2.6)), ((-.55, -2.6), (.55, -2.6))):
    raya(casa + v * a[0] + u * a[1], casa + v * b[0] + u * b[1], .08)
pl = [casa + v * a + u * b for a, b in ((-.216, .22), (.216, .22), (.216, 0), (0, -.216), (-.216, 0))]      # plato de goma
m.tri([[[*pl[i], z(*casa) + .075] for i in t] for t in ((0, 3, 4), (0, 2, 3), (0, 1, 2))], "c_lona", "#f4f1e8")
m.torno((*mont, z(*mont) + .02), [(2.7, 0), (1.9, .12), (.8, .24), (0, .26)], "campo_polvo", "#b68750", n=28)
m.caja(Marco((mont[0], mont[1], z(*mont) + .275), (v[0], v[1], 0)), -.31, .31, 0, .05, -.08, .08, "c_lona", "#eeeade", sin="abajo")
r = np.random.default_rng(81)
huellas = []
for c_, rad, n_ in ((casa, 2.4, 140), (mont, 2.2, 70), *((p_, 1.8, 60) for p_ in bases[1:])):
    for _ in range(n_):
        q = c_ + r.normal(0, rad / 2, 2)
        if np.linalg.norm(q - c_) > rad:
            continue
        a = r.random() * 6.283
        e, f_ = np.array([np.cos(a), np.sin(a)]) * .11, np.array([-np.sin(a), np.cos(a)]) * .045
        zz = z(*q) + .05 + (.27 * max(0, 1 - np.linalg.norm(q - mont) / 2.7))
        c4 = [[*(q + e * i + f_ * j), zz] for i, j in ((-1, 0), (0, -1), (1, 0), (0, 1))]
        huellas += [[c4[0], c4[1], c4[2]], [c4[0], c4[2], c4[3]]]
with m.en(0):
    m.tri(huellas, "campo_tierra", "#a07c52")
    for radio in np.arange(33.0, 38.8, .55):                            # surcos del rastrillo, en arcos irregulares
        t0 = r.uniform(-.75, -.1)
        t = np.linspace(t0, t0 + r.uniform(.25, .8), 24)
        P = [casa + (u * np.cos(a) + v * np.sin(a)) * (radio + .12 * np.sin(a * 17 + radio)) for a in t]
        for a, b in zip(P, P[1:]):
            if trazado_puopolo(np.array([a[0]]), np.array([a[1]]), .5, .5, .5, .5)[0][0] > .8:
                raya(a, b, .045, "#977248", .048)
# malla de protección: tres paños con visera
P = [casa + (-u * np.cos(a) + v * np.sin(a)) * 7.5 for a in np.radians((-72, -25, 25, 72))]
valla(m, P, 5.5, .16, VERJA)
for a, b in zip(P, P[1:]):
    d0, d1 = (casa - a) / np.linalg.norm(casa - a) * 1.6, (casa - b) / np.linalg.norm(casa - b) * 1.6
    A, B = np.array([*a, z(*a) + 5.5]), np.array([*b, z(*b) + 5.5])
    C, D = A + [*d0, .9], B + [*d1, .9]
    m.barras([A, B, C], [C, D, D], .07, "c_hierro", VERJA)
    for k in np.linspace(.1, .9, 9):
        m.barras([A + (B - A) * k, A + (C - A) * k], [C + (D - C) * k, B + (D - B) * k], .012, "c_hierro", VERJA, lados=3)

# ------------------------------------------------------------ Langone (liga infantil, sobre hierba)
m = pz.malla("langone")
LAN = [(-166, -3), (-137, 34), (-110, 38), (-81, 41), (-89, -8), (-100, -28), (-131, -20), (-152, -10)]
hierba_y_tierra(m, LAN, [(-108, -10, 10, 10, 0, TIERRA)] + [(*q, 0, SECA) for q in ((-130, 8, 6, 4), (-118, 22, 4, 3), (-96, 12, 3, 5))],
                [(-101, -17, 1.8), (-114.5, -16, 1.1), (-114, -3, 1.1), (-101, -4, 1.1), (-108, -10, 1.2)], semilla=23)
for p in ((-101, -17), (-114.5, -16), (-114, -3), (-101, -4)):
    f = Marco((p[0], p[1], z(*p) + .045), (1, 0, 0))
    m.caja(f, -.19, .19, 0, .075, -.19, .19, "c_lona", "#e9e6da", sin="abajo", bisel=.02)
valla(m, [(-99, -22), (-96, -15), (-97, -10)], 4.0, .3, VERJA)
valla(m, LAN[5:] + LAN[:5], 2.0, .25, VERJA)                        # abierta entre (-89,-8) y (-100,-28): entrada supuesta

# ------------------------------------------------------------ bochas: cuatro bandas claras y tres oscuras
m = pz.malla("bochas")
eje, lado = np.array([.33, .944]), np.array([.944, -.33])
c0 = np.array([-74.5, -15.0])                                          # ortofotos de 1990-2008


def rect(cl, ancho, largo=24.0):
    return [c0 + lado * (cl + s * ancho / 2) + eje * (k * largo / 2) for s, k in ((-1, -1), (1, -1), (1, 1), (-1, 1))]


suelo(m, rect(0, 20, 26), "c_hormigon", "#a9a398", .035)
for i in range(7):
    clara = i % 2 == 0
    cl = -9 + [1.75, 4.5, 6.75, 9.0, 11.25, 13.5, 16.25][i]
    E = rect(cl, 3.3 if clara else 1.3)
    suelo(m, E, "campo_tierra" if clara else "c_hormigon", "#cdbb97" if clara else "#55524a", .06)
    if clara:
        for k in range(4):
            P = seguido([E[k], E[(k + 1) % 4]], 3)
            for a, b in zip(P, P[1:]):
                m.caja(Marco.entre(a, b, z(*a)), 0, float(np.linalg.norm(b - a)), 0, .26, -.06, .06, "c_madera", "#6e5a43", sin="abajo")
for k in (-8, 0, 8):
    for s in (-11.3, 11.3):
        q = c0 + lado * s + eje * k
        banco(m, q[0], q[1], 71 if s < 0 else 251)

# ------------------------------------------------------------ plataforma junto al agua: pistas y piscina
m = pz.malla("piscina")
pz.material("campo_agua", tipo="opaco", color="tex/campo_agua.png", color_vertice=True, lado_m=4.0, media=[1, 1, 1], rugosidad="tex/campo_agua_r.png")
Image.new("RGB", (8, 8), (255, 255, 255)).save(AQUI / "tex/campo_agua.png")
Image.new("L", (8, 8), 20).save(AQUI / "tex/campo_agua_r.png")
for g_ in [Polygon([(-37, 36), (5, 29), (91, 8), (78, -14), (60, -10), (-38, 22)]).difference(Polygon([(11, 27.6), (79, 9), (75, -11.2), (10.5, 6.4)]))]:  # puede salir de una pieza o de varias
    for g_ in getattr(g_, "geoms", [g_]):
        suelo(m, list(g_.exterior.coords), "c_hormigon", "#bdb8ac", .09)
VASOS = (((18.5, 24.5), (33.2, 20), (29.8, 6), (14.7, 9.8)), ((39, 18.8), (76.2, 8.5), (72.8, -6.2), (35.5, 4)))
LOSA = [(11, 27.6), (79, 9), (75, -11.2), (10.5, 6.4)]
COTA_LOSA = 3.42                                                       # 15 cm sobre el punto más alto del suelo de debajo


def plano(m, poli, slot, color, alto):
    """Lámina plana; triangulación restringida, que respeta los huecos de los vasos."""
    import shapely
    g = Polygon(poli) if not hasattr(poli, "geom_type") else poli
    T = []
    x0, y0, x1, y1 = g.bounds
    for x in np.arange(x0, x1, 1.5):                                   # en casillas: si no, la sombra de los bordillos se extiende por toda la losa
        for y in np.arange(y0, y1, 1.5):
            c = g.intersection(box(x, y, x + 1.5, y + 1.5))
            for q in getattr(c, "geoms", [c]):
                if q.geom_type != "Polygon" or q.area < 1e-3:
                    continue
                for tr in shapely.constrained_delaunay_triangles(q).geoms:
                    v = np.array(tr.exterior.coords)[:3]
                    d1, d2 = v[1] - v[0], v[2] - v[0]
                    if d1[0] * d2[1] - d1[1] * d2[0] < 0:
                        v = v[::-1]
                    T.append([[i, j, alto] for i, j in v])
    m.tri(T, slot, color)


hueco = Polygon(LOSA)
for E in VASOS:
    hueco = hueco.difference(Polygon(E))
plano(m, hueco, "c_hormigon", "#bdb8ac", COTA_LOSA)
for i in range(4):                                                    # canto de la losa hasta el terreno
    Q = seguido([LOSA[i], LOSA[(i + 1) % 4]], 3)
    for a, b in zip(Q, Q[1:]):
        base = min(z(*a), z(*b)) - .2
        m.caja(Marco.entre(a, b, base), 0, float(np.linalg.norm(b - a)), 0, COTA_LOSA - base, -.12, .12, "c_hormigon", "#aaa59a", sin="abajo")
for E in VASOS:
    plano(m, E, "campo_agua", "#235a78", COTA_LOSA - .1)
    for i in range(4):
        Q = seguido([E[i], E[(i + 1) % 4]], 3)
        for a, b in zip(Q, Q[1:]):
            m.caja(Marco.entre(a, b, COTA_LOSA - .2), 0, float(np.linalg.norm(b - a)), 0, .27, -.18, .18, "c_granito_claro", "#d5d0c4", sin="abajo")
valla(m, [(-37, 35), (5, 28), (79, 9), (75, -12), (60, -10), (-38, 21), (-37, 35)], 2.6, .22, VERJA)
for a, b in (((-6, 29), (-8, 13)), ((11, 27), (7.5, 7))):              # verjas perpendiculares al agua
    valla(m, [a, b], 2.6, .22, VERJA)
CAN = [(-29.5, 36), (-4, 29), (-8, 15), (-33.5, 22)]
suelo(m, CAN, "campo_asfalto", "#6a6b68", .11)
for a, b in ((CAN[0], CAN[3]), (CAN[1], CAN[2])):
    c = (np.array(a) + b) / 2
    hacia = np.array([-23, 24]) - c
    hacia /= np.linalg.norm(hacia)
    p = c - hacia * .6
    m.barras([[*p, z(*p)]], [[*p, z(*p) + 3.2]], .14, "c_hierro", "#3a3d3c", lados=6)
    q = c + hacia * .2
    n = np.array([-hacia[1], hacia[0]])
    m.caja(Marco.entre(q - n * .9, q + n * .9, z(*c) + 2.9), 0, 1.8, 0, 1.05, -.04, .02, "c_pintura", "#d8d6ce", sin="")

# ------------------------------------------------------------ borde del agua: muro de granito, paseo y barandilla
m = pz.malla("orilla")
COSTA = [(-221, 13), (-202, 19), (-182, 28), (-137, 37), (-110, 41), (-74, 45), (-60, 40), (-42, 35), (-37, 49), (-26, 47), (-27, 39), (5, 30), (30, 24), (68, 14), (91, 8)]
for a, c in zip(COSTA, COSTA[1:]):
    a, c = np.array(a, float), np.array(c, float)
    L = float(np.linalg.norm(c - a))
    u = (c - a) / L
    dentro = np.array([u[1], -u[0]])                                 # recorrida de oeste a este, la tierra queda a la derecha
    P = seguido([a + dentro * .35, c + dentro * .35], 2.0)
    B = np.array([[x, y, z(*(np.array([x, y]) + dentro * 1.5))] for x, y in P])
    if B[:, 2].min() < 1.0:
        continue
    m.barras(B, B + [0, 0, 1.0], .06, "c_hierro", "#33403a")
    for h in (.55, 1.0):
        m.barras(B[:-1] + [0, 0, h], B[1:] + [0, 0, h], .045, "c_hierro", "#33403a", lados=6)

# ------------------------------------------------------------ franja entre el muro y la acera: pavimentada (en la aérea, tras la banda oscura vienen los coches)
import json as _json
from shapely.ops import unary_union
_capas = _json.loads((AQUI.parents[1] / "datos/suelo/capas.json").read_text(encoding="utf-8"))
_pav = unary_union([Polygon(q_[0], q_[1:]).buffer(0) for k_ in ("acera", "calzada") for q_ in _capas[k_]])
_franja = Polygon([(-56, -45), (-56, -52), (31, -82), (31, -75)]).difference(_pav.buffer(-.15))     # monta 15 cm en la acera: sin rendija
m = pz.mallas[0]                                                       # «puopolo», que cuenta como piso
for g_ in getattr(_franja, "geoms", [_franja]):
    if g_.geom_type == "Polygon" and g_.area > .3:
        suelo(m, list(g_.exterior.coords), "c_hormigon", "#b3ada2", .025, 1.0)

# ------------------------------------------------------------ hierba alta solo al pie de muros, vallas y postes
m = pz.malla("matas", colision="ninguna", sombra=False)
penachos(m, [[(-56, -44.8), (-39, 21), (59, -12.2)], [(59, -12), (45, -53)], [tuple(borde(-50, .22)), tuple(borde(28.5, .22))], LAN[5:] + LAN[:5],
             [tuple(c0 + lado * a_ * 10.2 + eje * k_ * 13.2) for a_, k_ in ((-1, -1), (1, -1), (1, 1), (-1, 1), (-1, -1))]])
for p_ in (borde(13, .7), borde(-34.7, .7), borde(-55.6, .7), (-11.7, 9.9), (32.4, -6.1), (-85.7, 10.8)):
    penachos(m, [[(p_[0] + .3 * np.cos(a_), p_[1] + .3 * np.sin(a_)) for a_ in np.linspace(0, 6.283, 12)]], 11)

# se escribe aparte y se cambia de golpe
pz.dir = AQUI / "_tmp"
import shutil as _sh
_sh.rmtree(pz.dir, ignore_errors=True)
pz.guardar()
import os as _os
for f_ in pz.dir.iterdir():
    _os.replace(f_, AQUI / f_.name)
pz.dir.rmdir()
(AQUI / "ESTADO.txt").write_text("v15\n", encoding="utf-8")
