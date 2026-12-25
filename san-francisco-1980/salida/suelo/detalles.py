"""El pavimento a un metro: paños de acera, grietas selladas, juntas, basura de cuneta, chicles, manchas, hierbas y el mapa de desgaste.

Lo llama build.py, que pone las funciones de emisión (`superficie`, `emite`) y las geometrías comunes. El dibujo de cada mancha no está
copiado de ninguna foto: se reparte como se ve en Porter (1979), Pirmann y Welsh (1983): datos/dudas/suelo.json.
"""
from PIL import Image, ImageDraw
from scipy.ndimage import distance_transform_edt, gaussian_filter

from comun_suelo import *  # noqa: F403
import cota  # noqa: E402

R = np.random.default_rng(6980)
CRUCES = (0, 146.5, 293.3, 440.6, 581.5, 717)

# ---------------------------------------------------------------- mapa de desgaste (campo «desgaste» del material «suelo»)
# caja en (s, t) y tamaño: R aceite, grasa y humedad; G rodera pulida; B polvo de cuneta
DES = {"s0": -140.0, "s1": 800.0, "t0": -11.0, "t1": 11.0, "w": 4096, "h": 512}


def marco():
    o, u, _, _ = geo.eje_california()
    return [float(o[0]), float(o[1]), float(u[0]), float(u[1]), DES["s0"], DES["s1"], DES["t0"], DES["t1"]]


def desgaste(man, ruta):
    w, h = DES["w"], DES["h"]
    ds, dt = (DES["s1"] - DES["s0"]) / w, (DES["t1"] - DES["t0"]) / h
    S = DES["s0"] + (np.arange(w) + .5) * ds
    T = DES["t0"] + (np.arange(h) + .5) * dt
    SS, TT = np.meshgrid(S.astype(np.float32), T.astype(np.float32))
    aT = np.abs(TT)

    def ruido(ms, mt, semilla):
        a = gaussian_filter(np.random.default_rng(semilla).standard_normal((h, w)).astype(np.float32), (mt / dt, ms / ds), mode="wrap")
        return a / a.std()

    def banda(c, sig):
        return np.exp(-((aT - c) / sig) ** 2)

    cruce = np.zeros((h, w), np.float32)
    parada = np.zeros((h, w), np.float32)
    for c in CRUCES:
        d = np.abs(SS - c)
        cruce = np.maximum(cruce, np.clip((9.0 - d) / 2.0, 0, 1))
        parada = np.maximum(parada, np.exp(-((d - 14) / 6.0) ** 2))
    n1, n2, n3 = ruido(2.5, .12, 1), ruido(.25, .08, 2), ruido(9, .6, 3)

    aceite = banda(4.45, .24) * np.clip(.34 + .16 * n1 + .13 * n2, 0, 1) * (1 - cruce * .6) * (1 + parada * 1.1)
    # grasa a lo largo de la ranura del cable y manchas grandes entre carriles
    ranura = np.exp(-((aT - 1.55) / .11) ** 2) * np.clip(.45 + .2 * n1 + .15 * n2, 0, 1)
    carriles = ((aT > 1.0) & (aT < 2.1)).astype(np.float32) * np.clip(ruido(1.3, .22, 4) - 1.15, 0, 1) * .65
    aceite = np.maximum.reduce([aceite, ranura, carriles])
    # charcos de aceite donde se aparca y frente a las paradas
    im = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(im)

    def charco(s, t, ls, lt, v):
        x, y = (s - DES["s0"]) / ds, (t - DES["t0"]) / dt
        d.ellipse([x - ls / ds, y - lt / dt, x + ls / ds, y + lt / dt], fill=int(v * 255))

    for lado in (-1, 1):
        s = DES["s0"] + 3
        while s < DES["s1"] - 3:
            s += R.uniform(4.6, 6.6)
            if min(abs(s - c) for c in CRUCES) < 9:
                continue
            t = lado * R.uniform(7.1, 8.0)
            for _ in range(int(R.integers(2, 9))):
                charco(s + R.normal(0, .35), t + R.normal(0, .14), R.uniform(.05, .34), R.uniform(.04, .2), R.uniform(.45, 1.0))
    for _ in range(2600):                                   # goteos sueltos en el centro de cada carril
        lado = R.choice([-1, 1])
        charco(R.uniform(-140, 800), lado * R.normal(4.45, .2), R.uniform(.03, .12), R.uniform(.03, .08), R.uniform(.5, .95))
    ch = gaussian_filter(np.asarray(im, np.float32) / 255, (.8, .6))
    aceite = np.clip(np.maximum(aceite, ch * np.clip(.85 + .2 * n2, 0, 1)), 0, 1)

    rodera = (banda(3.55, .30) + banda(5.35, .30) + banda(.0, .22) * .35) * (1 - cruce * .55)
    for c in CRUCES:                                        # las de la calle que cruza
        for x in (-4.4, -2.6, 2.6, 4.4):
            rodera = np.maximum(rodera, np.exp(-((SS - c - x) / .3) ** 2) * .7)
    rodera = np.clip(rodera * (.8 + .18 * n3 + .08 * n1), 0, 1)

    # polvo y arena en el arroyo: según la distancia al bordillo
    mask = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(mask)
    for q in shapely.get_parts(man.intersection(box(DES["s0"], DES["t0"] - 2, DES["s1"], DES["t1"] + 2))):
        if q.geom_type != "Polygon":
            continue
        a = np.array(q.exterior.coords)
        d.polygon([((x - DES["s0"]) / ds, (y - DES["t0"]) / dt) for x, y in a], fill=255)
    dist = distance_transform_edt(np.asarray(mask) == 0, sampling=(dt, ds)).astype(np.float32)
    polvo = np.clip(1 - dist / (.42 + .14 * n3 + .08 * n1), 0, 1) * np.clip(.75 + .25 * n2, 0, 1)

    a = np.dstack([aceite, rodera, np.clip(polvo, 0, 1)])
    Image.fromarray((a * 255 + .5).astype(np.uint8)).save(ruta)


# ---------------------------------------------------------------- acera: cada paño de 1,2 m con su tono
def panos(superf_tri, g, fn, emite):
    """Malla del nivel 0 de la acera cortada en los paños de la textura (múltiplos de 1,2 m)."""
    paso = 1.2
    tris, cols = [], []
    for q in shapely.get_parts(g):
        if q.geom_type != "Polygon" or q.area < .01:
            continue
        x0, y0, x1, y1 = q.bounds
        I, J = np.meshgrid(np.arange(np.floor(x0 / paso), np.ceil(x1 / paso)), np.arange(np.floor(y0 / paso), np.ceil(y1 / paso)))
        I, J = I.ravel(), J.ravel()
        cajas = shapely.box(I * paso, J * paso, (I + 1) * paso, (J + 1) * paso)
        shapely.prepare(q)
        toca = shapely.intersects(q, cajas)
        for i, j, caja, entera in zip(I[toca], J[toca], cajas[toca], shapely.contains(q, cajas[toca])):
            azar = np.random.default_rng([int(i) + 5000, int(j) + 5000])
            tono = np.full(3, 1 + azar.normal(0, .055))
            r = azar.random()
            if r < .035:
                tono *= (.76, .755, .75)                     # paño rehecho con cemento más oscuro
            elif r < .07:
                tono *= 1.15                                 # o más nuevo y claro
            elif r < .12:
                tono *= (1.04, .97, .89)                     # sucio, tirando a pardo
            a, b = i * paso, j * paso
            if entera:
                nuevos = [((a, b), (a + paso, b), (a + paso, b + paso)), ((a, b), (a + paso, b + paso), (a, b + paso))]
            else:
                nuevos = [tuple(t.exterior.coords[:3]) for r_ in shapely.get_parts(shapely.intersection(q, caja))
                          if r_.geom_type == "Polygon" and r_.area > 1e-4 for t in shapely.get_parts(shapely.constrained_delaunay_triangles(r_))]
            tris += nuevos
            cols += [tono] * len(nuevos)
    T = np.array(tris, float).reshape(-1, 3, 2)
    x, y = geo.de_calle(T[..., 0], T[..., 1])
    z = fn(x.ravel(), y.ravel()).reshape(x.shape)
    P = np.dstack([T, z])
    UV = np.stack([T[..., 0], -T[..., 1]], -1) / 4.8
    emite(0, "suelo_acera", P, UV, np.repeat(np.array(cols)[:, None, :], 3, 1))


# ---------------------------------------------------------------- grietas selladas, bordes de parche y juntas de la entrevía
def cordon(p0, rumbo, largo, ancho, tramo=.35, quiebro=.45):
    p = [np.array(p0, float)]
    for _ in range(max(int(largo / tramo), 2)):
        rumbo += R.normal(0, quiebro)
        p.append(p[-1] + tramo * np.array([np.cos(rumbo), np.sin(rumbo)]))
    return LineString(p).buffer(ancho / 2, cap_style=2, join_style=2)


def grietas(superficie, libre, acera, alcorques, parches):
    n = 0
    zonas = (libre, acera)
    shapely.prepare(libre)
    shapely.prepare(acera)
    for _ in range(520):                                    # cordón de alquitrán sobre las grietas de la calzada
        s, t = R.uniform(-135, 795), R.uniform(-9.2, 9.2)
        if R.random() < .15:
            s, t = R.choice(CRUCES) + R.uniform(-6, 6), R.uniform(-60, 60)
        if not zonas[0].contains(Point(s, t)):
            continue
        rumbo = R.choice([0, np.pi / 2]) + R.normal(0, .25)
        q = cordon((s, t), rumbo, R.uniform(.8, 4.5), R.uniform(.012, .035), quiebro=.3).intersection(libre)
        superficie(0, "suelo_junta", q, cota.cota_calzada, 1.0, np.full(3, float(R.uniform(.55, 1.0))), dz=.0045)
        n += 1
    for q in parches:                                       # el borde de alquitrán de cada zanja
        b = q.boundary.buffer(.022, cap_style=2, join_style=2).intersection(libre)
        superficie(0, "suelo_junta", b, cota.cota_calzada, 1.0, np.full(3, .8), dz=.0055)
    puntos = []
    for c in shapely.get_parts(alcorques):                  # losas levantadas por las raíces
        x0, y0, x1, y1 = c.bounds
        for _ in range(4):
            a = R.uniform(0, 2 * np.pi)
            puntos.append(((x0 + x1) / 2 + .62 * np.cos(a), (y0 + y1) / 2 + .62 * np.sin(a), a, R.uniform(.7, 1.8)))
    for _ in range(900):
        puntos.append((R.uniform(-135, 795), R.choice([-1, 1]) * R.uniform(8.6, 12.6), R.uniform(0, 6.3), R.uniform(.4, 1.6)))
    for s, t, a, largo in puntos:
        if not acera.contains(Point(s, t)):
            continue
        q = cordon((s, t), a, largo, R.uniform(.005, .011), tramo=.18, quiebro=.55).intersection(acera)
        superficie(0, "suelo_junta", q, cota.cota_acera, 1.0, np.full(3, float(R.uniform(1.2, 2.2))), dz=.0035)
    return n


def juntas_entrevia(superficie, entrevia):
    """Entre carriles el pavimento va en losas: junta transversal cada metro y medio."""
    cortes = unary_union([box(s - .007, -2.2, s + .007, 2.2) for s in np.arange(-138.6, 799, 1.52)])
    superficie(0, "suelo_junta", entrevia.intersection(cortes), cota.cota_calzada, 1.0, np.full(3, 1.4), dz=.0025)


# ---------------------------------------------------------------- calcas recortadas: atlas 4 x 4 y reparto
CELDA = {"hoja": (0, 1, 2, 3), "colilla": (4,), "papel": (5, 6), "vaso": (7,), "chicle": (8,), "mancha": (9, 10), "hierba": (11, 12),
         "sello": (13,), "grava": (14,), "carton": (15,)}


def atlas(ruta):
    L, c = 1024, 256
    im = Image.new("RGBA", (L, L), (110, 90, 60, 0))
    g = np.random.default_rng(77)

    def celda(i):
        x = Image.new("RGBA", (c, c), (110, 90, 60, 0))
        return x, ImageDraw.Draw(x), (i % 4 * c, i // 4 * c)

    for i, col in enumerate(((132, 92, 42), (158, 118, 52), (96, 66, 34), (138, 122, 58))):      # hojas secas de plátano
        x, d, o = celda(i)
        pts = []
        for k in range(20):
            a = k / 20 * 2 * np.pi
            r = (112 if k % 4 == 0 else 72 if k % 2 == 0 else 52) * g.uniform(.8, 1.05)
            pts.append((128 + r * np.cos(a), 128 + r * np.sin(a) * .9))
        d.polygon(pts, fill=col + (255,))
        oscuro = tuple(int(v * .62) for v in col) + (255,)
        for k in range(0, 20, 4):
            d.line([(128, 128), pts[k]], fill=oscuro, width=4)
        d.line([(128, 128), (40 + 20 * i, 250)], fill=oscuro, width=8)
        im.paste(x, o)
    x, d, o = celda(4)                                       # colilla: filtro ocre y papel
    d.rounded_rectangle([20, 104, 236, 152], 20, fill=(222, 216, 202, 255))
    d.rounded_rectangle([20, 104, 104, 152], 14, fill=(186, 128, 58, 255))
    d.ellipse([214, 108, 238, 148], fill=(70, 66, 62, 255))
    im.paste(x, o)
    for i, col in ((5, (214, 210, 198)), (6, (176, 170, 152))):                                  # papel arrugado y trozo de periódico
        x, d, o = celda(i)
        d.polygon([(30, 60), (190, 24), (232, 150), (170, 226), (52, 200)], fill=col + (255,))
        for _ in range(9):
            a, b = g.uniform(40, 210, 2), g.uniform(40, 210, 2)
            d.line([tuple(a), tuple(b)], fill=tuple(v - 34 for v in col) + (255,), width=3)
        if i == 6:
            for y in range(70, 190, 13):
                d.line([(62, y), (188, y - 14)], fill=(84, 82, 76, 255), width=4)
        im.paste(x, o)
    x, d, o = celda(7)                                       # vaso de papel aplastado, tumbado
    d.polygon([(46, 74), (212, 98), (212, 158), (46, 184)], fill=(224, 221, 212, 255))
    d.ellipse([24, 74, 70, 184], fill=(120, 112, 100, 255), outline=(232, 230, 222, 255), width=7)
    d.polygon([(96, 82), (140, 88), (140, 170), (96, 176)], fill=(150, 46, 40, 255))
    im.paste(x, o)
    x, d, o = celda(8)                                       # chicles aplastados y ennegrecidos
    for _ in range(7):
        a, b = g.uniform(45, 210, 2)
        r = g.uniform(10, 24)
        v = int(g.uniform(34, 70))
        d.ellipse([a - r, b - r * .85, a + r, b + r * .85], fill=(v, v - 3, v - 6, 255))
    im.paste(x, o)
    yy, xx = np.mgrid[0:c, 0:c]
    for i, col in ((9, (58, 56, 52)), (10, (42, 40, 36))):                                       # manchas: borde deshecho, alfa punteado
        borde = gaussian_filter(g.standard_normal((c, c)), 14)
        borde /= borde.std()
        dens = np.clip((1 - np.hypot(xx - 128, yy - 128) / 110 + borde * .22) * 2.2, 0, 1)
        al = (dens * (.44 + .16 * (g.random((c, c)) - .5) * 2) > .33) | ((dens > .55) & (g.random((c, c)) < .42 if i == 9 else dens > .7))
        a = np.zeros((c, c, 4), np.uint8)
        a[..., :3] = col
        a[..., 3] = al * 255
        im.paste(Image.fromarray(a, "RGBA"), (i % 4 * c, i // 4 * c))
    for i, col in ((11, (86, 102, 44)), (12, (128, 112, 58))):                                   # mata de hierba vista desde arriba
        x, d, o = celda(i)
        for _ in range(150):
            a, r = g.uniform(0, 2 * np.pi), g.uniform(30, 118)
            v = g.uniform(.6, 1.2)
            d.line([(128, 128), (128 + r * np.cos(a), 128 + r * np.sin(a))], fill=tuple(int(k * v) for k in col) + (255,), width=5)
        im.paste(x, o)
    x, d, o = celda(13)                                      # sello hundido del contratista (sin nombre legible: no hay foto)
    for caja in ([20, 66, 236, 190], [30, 76, 226, 180]):
        d.rounded_rectangle(caja, 26, outline=(66, 62, 56, 255), width=5)
    for y, a, b in ((100, 56, 200), (126, 72, 184), (152, 96, 160)):
        for x0 in range(a, b, 19):
            d.rectangle([x0, y, x0 + 12, y + 13], outline=(66, 62, 56, 255), width=3)
    im.paste(x, o)
    for i, col, n, r in ((14, (138, 126, 104), 260, 4), ):                                       # gravilla y tierra
        x, d, o = celda(i)
        for _ in range(n):
            a, b = g.normal(128, 46, 2)
            v = g.uniform(.6, 1.25)
            s = g.uniform(1.5, r + 1)
            d.ellipse([a - s, b - s, a + s, b + s], fill=tuple(int(k * v) for k in col) + (255,))
        im.paste(x, o)
    x, d, o = celda(15)                                      # cajetilla o cartón pisado
    d.polygon([(52, 66), (206, 52), (214, 188), (60, 202)], fill=(188, 178, 160, 255))
    d.polygon([(52, 66), (206, 52), (208, 98), (55, 112)], fill=(160, 40, 38, 255))
    im.paste(x, o)
    im.save(ruta)


def calcas(emite, man, calzada, acera, alcorques, hidrantes, hondos, gruesos):
    lote = {"calzada": [], "acera": []}          # (s, t, celda, largo_s, largo_t, giro, tono)

    def pon(donde, s, t, clase, tam, tono=None, ancho=None):
        lote[donde].append((s, t, int(R.choice(CELDA[clase])), tam, ancho or tam, R.uniform(0, 2 * np.pi), tono or R.uniform(.78, 1.08)))

    # el arroyo: hojas, colillas, papeles pegados al bordillo
    for q in shapely.get_parts(man.intersection(BANDA)):
        if q.geom_type != "Polygon":
            continue
        q = shapely.geometry.polygon.orient(q, 1.0)
        l = LineString(q.exterior.coords)
        d = 0.0
        while d < l.length:
            d += R.exponential(.42)
            p, p2 = l.interpolate(d), l.interpolate(d + .2)
            v = np.array([p2.x - p.x, p2.y - p.y])
            v /= max(np.hypot(*v), 1e-9)
            fuera = np.array([v[1], -v[0]])
            if abs(p.y) > 45 or not -135 < p.x < 795:
                continue
            monton = R.integers(3, 9) if R.random() < .05 else 1
            for _ in range(int(monton)):
                a = np.array([p.x, p.y]) + fuera * (.05 + R.exponential(.11)) + v * R.normal(0, .18)
                r = R.random()
                clase, tam = (("hoja", R.uniform(.09, .19)) if r < .46 else ("colilla", R.uniform(.05, .065)) if r < .72 else
                              ("grava", R.uniform(.2, .5)) if r < .92 else ("papel", R.uniform(.07, .2)) if r < .97 else
                              ("vaso", .13) if r < .985 else ("carton", .11))
                pon("calzada", *a, clase, tam)
    for _ in range(420):                                    # poco en medio de la calzada
        r = R.random()
        clase, tam = ("colilla", .055) if r < .4 else ("hoja", .12) if r < .7 else ("papel", .12) if r < .8 else ("mancha", R.uniform(.25, .7))
        pon("calzada", R.uniform(-135, 795), R.uniform(-8.8, 8.8), clase, tam)
    # aceras: chicles sobre todo, colillas junto al bordillo, alguna hoja, goteos
    for n, clase, t0, t1, a, b in ((5200, "chicle", 8.6, 12.6, .10, .2), (1500, "colilla", 8.6, 9.6, .05, .065), (600, "hoja", 8.7, 12.8, .09, .17),
                                   (420, "mancha", 8.7, 12.8, .2, .9), (140, "papel", 8.7, 12.8, .06, .14)):
        for _ in range(n):
            pon("acera", R.uniform(-135, 795), R.choice([-1, 1]) * R.uniform(t0, t1), clase, R.uniform(a, b))
    for s, t in hidrantes:                                  # agua y óxido bajo las bocas de incendio
        for k in range(4):
            pon("acera" if k < 3 else "calzada", s + R.normal(0, .25), t + R.normal(0, .2), "mancha", R.uniform(.5, 1.1), .9)
    for c in shapely.get_parts(alcorques):                  # hierbas y hojas en los alcorques
        x0, y0, x1, y1 = c.bounds
        fairmont = hondos.intersects(c)
        grueso = gruesos.intersects(c)
        for _ in range(3 if fairmont else 26 if grueso else int(R.integers(7, 15))):
            pon("acera", R.uniform(x0 + .08, x1 - .08), R.uniform(y0 + .08, y1 - .08), "hierba", R.uniform(.1, .34))
        if fairmont:                                        # la mata y sus hojas las pone «vegetacion»
            continue
        for _ in range(10):
            pon("acera", (x0 + x1) / 2 + R.normal(0, .5), (y0 + y1) / 2 + R.normal(0, .5), "hoja", R.uniform(.08, .16))
        for _ in range(5):
            pon("acera", R.uniform(x0, x1), R.uniform(y0, y1), "grava", R.uniform(.25, .5), .7)
    s = -130.0
    while s < 790:                                          # sellos en algún paño
        s += R.uniform(35, 80)
        lado = R.choice([-1, 1])
        lote["acera"].append((s, lado * 9.9, CELDA["sello"][0], .55, .55, np.pi / 2 - lado * np.pi / 2, 1.3))

    zonas = {"calzada": (calzada, cota.cota_calzada), "acera": (unary_union([acera, alcorques]), cota.cota_acera)}
    total = 0
    for donde, datos in lote.items():
        g, fn = zonas[donde]
        shapely.prepare(g)
        a = np.array(datos, float)
        a = a[shapely.contains_xy(g, a[:, 0], a[:, 1])]
        s, t, celda, ls, lt, giro, tono = a.T
        co, si = np.cos(giro), np.sin(giro)
        esq = np.array([(-.5, -.5), (.5, -.5), (.5, .5), (-.5, .5)])
        ex = esq[None, :, 0] * ls[:, None]
        ey = esq[None, :, 1] * lt[:, None]
        P = np.stack([s[:, None] + ex * co[:, None] - ey * si[:, None], t[:, None] + ex * si[:, None] + ey * co[:, None]], -1)
        x, y = geo.de_calle(P[..., 0], P[..., 1])
        z = fn(x.ravel(), y.ravel()).reshape(x.shape) + .0065 + R.uniform(0, .0012, (len(a), 1))
        P = np.dstack([P, z])
        P[shapely.contains_xy(hondos, s, t), :, 2] -= .04
        k = celda.astype(int)
        uv = np.stack([(k % 4)[:, None] + esq[None, :, 0] * .98 + .5, (k // 4)[:, None] - esq[None, :, 1] * .98 + .5], -1) / 4
        C = np.broadcast_to(tono[:, None, None], P.shape)
        for i in ((0, 1, 2), (0, 2, 3)):
            emite(0, "suelo_calca", P[:, i], uv[:, i], C[:, i])
        total += len(a)
    return total
