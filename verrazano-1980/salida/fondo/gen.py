"""Fondo (1980): todo lo que se ve más allá de Brooklyn vecino. Python del sistema, sin Blender:
    python -X utf8 salida/fondo/descargar.py      (solo baja lo que falte)
    python -X utf8 salida/fondo/texturas.py       (atlas de fachadas y copas)
    python -X utf8 salida/fondo/gen.py            (mallas, suelos, instancias.json y materiales.json)
    blender -b -t 3 -P salida/fondo/estatua.py    (fondo_estatua.glb; solo si cambia)
Se mira con render.py. No toca nada dentro del rectángulo de Suelo y Entorno."""
import json

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

import base as B
import hitos as H
from base import (AQUI, MALLAS, PBR, PEAJE, PUENTE, RECT, TEX, area2, caja, casa, copa, datos, en_tierra, lin, ll, prisma, quad, sdf, simplifica,
                  suelo, tri, xy)

rng = B.rng

# zonas de suelo pintado: nombre -> (x0, y0, x1, y1, lado de la textura). La primera que contiene el punto manda.
ZONAS = {
    "suelo_si1": (-4400.0, -3400.0, -1200.0, 1800.0, 2048),
    "suelo_si2": (-9000.0, -9000.0, -1200.0, 3600.0, 2048),
    "suelo_bk": (-1200.0, -7000.0, 6800.0, 6000.0, 2048),
    "suelo_bahia": (-7600.0, 3600.0, 1800.0, 13000.0, 2048),
}


def zona_de(x, y):
    for n, (x0, y0, x1, y1, _) in ZONAS.items():
        if x0 <= x <= x1 and y0 <= y <= y1:
            return n
    return None


def ajeno(x, y):
    """Lo que modelan Suelo, Entorno y Puente."""
    return RECT[0] < x < RECT[2] and RECT[1] < y < RECT[3]


def en_puente(p, margen=30.0):
    v = np.asarray(p) - B.T1
    return -2150 < v @ B.D < -1250 and abs(v @ B.NL) < margen


# ------------------------------------------------------------------ celdas
CENTROS = {}


def celda(x, y, lod=0):
    """Malla de la celda que contiene (x, y): 1200 m en Staten Island, 3000 m u 8000 m lo demás."""
    d = np.hypot(x - PUENTE[0], y - PUENTE[1])
    t = 1200 if (x < -1200 and d < 5500) else (3000 if d < 11000 else 8000)
    i, j = int(np.floor(x / t)), int(np.floor(y / t))
    n = f"c{t // 100}_{i}_{j}".replace("-", "m")
    CENTROS[n] = ((i + 0.5) * t, (j + 0.5) * t)
    return f"{n}@{lod}"


# ------------------------------------------------------------------ terreno
def recorte(p, s, z):
    """Recorta una casilla por la orilla (s = distancia con signo, positiva en tierra). Devuelve el polígono y sus aristas de costa."""
    out, marca = [], []
    for i in range(4):
        j = (i + 1) % 4
        if s[i] > 0:
            out.append((p[i][0], p[i][1], z[i]))
            marca.append(False)
        if (s[i] > 0) != (s[j] > 0):
            t = s[i] / (s[i] - s[j])
            q = p[i] + (p[j] - p[i]) * t
            out.append((q[0], q[1], 1.6))
            marca.append(s[i] > 0)                           # True: aquí se sale de tierra, empieza la orilla
    return out, [(out[a], out[(a + 1) % len(out)]) for a in range(len(out)) if marca[a]]


def terreno():
    tris = [0, 0, 0]
    T = 1024.0
    for tx in np.arange(-19456, 19456, T):
        for ty in np.arange(-19456, 19456, T):
            cx, cy = tx + T / 2, ty + T / 2
            s = sdf(*[g.ravel() for g in np.meshgrid(np.linspace(tx, tx + T, 65), np.linspace(ty, ty + T, 65))])
            if s.max() <= 0:
                continue
            d = np.hypot(cx - PUENTE[0], cy - PUENTE[1])
            costa = s.min() <= 0
            isla = costa and (s > 0).mean() < 0.14                           # Ellis, Liberty, Hoffman: que no se pierdan
            paso = 48 if d < 3600 else (64 if d < 7500 else (128 if d < 13000 else 256))
            if isla and d < 13000:
                paso = 16
            elif costa:
                paso = {48: 32, 64: 51.2, 128: 73.14, 256: 128}[paso]
            for lod, p_ in enumerate((paso, paso * 2, paso * 4)):
                m = int(round(T / min(p_, 256)))
                xs, ys = np.linspace(tx, tx + T, m + 1), np.linspace(ty, ty + T, m + 1)
                X, Y = np.meshgrid(xs, ys)
                S = sdf(X.ravel(), Y.ravel()).reshape(X.shape)
                Z = suelo(X.ravel(), Y.ravel()).reshape(X.shape)
                for j in range(m):
                    for i in range(m):
                        k = [(j, i), (j, i + 1), (j + 1, i + 1), (j + 1, i)]
                        if max(S[q] for q in k) <= 0:
                            continue
                        x, y = (xs[i] + xs[i + 1]) / 2, (ys[j] + ys[j + 1]) / 2
                        if ajeno(x, y):
                            continue
                        out, orillas = recorte([np.array([X[q], Y[q]]) for q in k], [S[q] for q in k], [Z[q] for q in k])
                        if len(out) < 3:
                            continue
                        zona = zona_de(x, y)
                        if zona:
                            x0, y0, x1, y1, _ = ZONAS[zona]
                            uv = [((q[0] - x0) / (x1 - x0), (y1 - q[1]) / (y1 - y0)) for q in out]
                        else:
                            uv = [(q[0] / 900.0, q[1] / 900.0) for q in out]
                        m_ = celda(x, y, lod)
                        for a in range(1, len(out) - 1):
                            tri(m_, zona or "lejos", (out[0], out[a], out[a + 1]), (uv[0], uv[a], uv[a + 1]))
                            tris[lod] += 1
                        if lod < 2:                          # canto de la orilla: escollera o talud
                            for q0, q1 in orillas:
                                quad(m_, "ciudad", [(q1[0], q1[1], -1), (q0[0], q0[1], -1), q0, q1],
                                     [B.uvt(3, 0, 1), B.uvt(3, 1, 1), B.uvt(3, 1, 0.6), B.uvt(3, 0, 0.6)], (0.55, 0.5, 0.44))
                                tris[lod] += 2
    print("terreno triángulos", tris)


# ------------------------------------------------------------------ datos de calles y suelos
ANCHO = {"motorway": 20, "motorway_link": 9, "trunk": 16, "trunk_link": 8, "primary": 15, "primary_link": 8, "secondary": 13, "tertiary": 11,
         "residential": 9, "unclassified": 8}


def calles():
    vistas, out = set(), []
    for n in ("calles_si", "calles_nj", "calles_bk"):
        for e in datos(n):
            if e["id"] in vistas or "geometry" not in e:
                continue
            vistas.add(e["id"])
            t = e.get("tags", {})
            k = t.get("highway")
            if k in ANCHO and t.get("tunnel", "no") == "no":
                out.append((ANCHO[k], xy(e["geometry"]), k))
    return out


def clase(t):
    if t.get("natural") == "wood" or t.get("landuse") == "forest":
        return "monte"
    if t.get("natural") in ("beach", "sand"):
        return "arena"
    if t.get("natural") in ("wetland", "scrub"):
        return "marisma"
    if t.get("landuse") in ("industrial", "military"):
        return "industria"
    if t.get("landuse") == "railway":
        return "vias"
    if t.get("leisure") in ("park", "golf_course") or t.get("landuse") in ("grass", "cemetery"):
        return "parque"
    return None


def suelos():
    """{clase: [polígonos]} y muelles [líneas]."""
    vistos, por, muelles = set(), {}, []
    for n in ("suelos_si", "suelos_bahia", "suelos_bk"):
        for e in datos(n):
            if (e["type"], e["id"]) in vistos:
                continue
            vistos.add((e["type"], e["id"]))
            t = e.get("tags", {})
            if t.get("man_made") in ("pier", "breakwater", "groyne") and "geometry" in e:
                muelles.append((t, xy(e["geometry"])))
                continue
            k = clase(t)
            if not k:
                continue
            anillos = [e["geometry"]] if "geometry" in e else [m["geometry"] for m in e.get("members", []) if m.get("role") == "outer" and "geometry" in m]
            for g in anillos:
                if len(g) > 3:
                    por.setdefault(k, []).append(xy(g))
    return por, muelles


# ------------------------------------------------------------------ pintura del suelo
def muestra(ident, W, H_, mpx, mpy, metros, tono, k=0.8):
    im = np.asarray(Image.open(PBR / ident / "color.jpg").convert("RGB").resize(
        (max(2, int(metros / mpx)), max(2, int(metros / mpy))), Image.LANCZOS), np.float32)
    a = np.tile(im, (H_ // im.shape[0] + 1, W // im.shape[1] + 1, 1))[:H_, :W]
    return (a - a.reshape(-1, 3).mean(0)) * k + np.array(tono, np.float32)


def ruido(W, H_, celda_):
    r = Image.fromarray((rng.random((H_ // celda_ + 2, W // celda_ + 2)) * 255).astype(np.uint8)).resize((W, H_), Image.BICUBIC)
    return np.asarray(r, np.float32) / 255


def motas(W, H_, n, colores, radio):
    """Copas y tejados pequeños vistos desde arriba: puntos de color sobre una capa transparente."""
    im = Image.new("RGBA", (W, H_), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    x, y = rng.uniform(0, W, n), rng.uniform(0, H_, n)
    r = rng.uniform(radio[0], radio[1], n)
    c = rng.integers(len(colores), size=n)
    for i in range(n):
        d.ellipse([x[i] - r[i], y[i] - r[i], x[i] + r[i], y[i] + r[i]], fill=(*colores[c[i]], 255))
    a = np.asarray(im, np.float32)
    return a[..., :3], a[..., 3:] / 255


def pintar(nombre, vias, por, muelles):
    x0, y0, x1, y1, W = ZONAS[nombre]
    H_ = W
    mx, my = (x1 - x0) / W, (y1 - y0) / H_
    px = lambda q: [((x - x0) / mx, (y1 - y) / my) for x, y in q]
    cerca = lambda q: q[:, 0].max() > x0 and q[:, 0].min() < x1 and q[:, 1].max() > y0 and q[:, 1].min() < y1

    def mascara(dibuja):
        im = Image.new("L", (W, H_), 0)
        dibuja(ImageDraw.Draw(im))
        return np.asarray(im, np.float32)[..., None] / 255

    def poner(a, capa, m):
        return a * (1 - m) + capa * m

    def manchas(cls):
        return mascara(lambda d: [d.polygon(px(q), fill=255) for q in por.get(cls, []) if cerca(q)])

    a = muestra("leafy_grass", W, H_, mx, my, 60, (102, 100, 68))
    a = poner(a, muestra("concrete_pavement", W, H_, mx, my, 45, (126, 118, 106)), np.clip(ruido(W, H_, 6) * 3 - 1.3, 0, 1)[..., None])
    n = int((x1 - x0) * (y1 - y0) / 420)
    capa, m = motas(W, H_, min(n, 120000), [(132, 84, 40), (110, 92, 42), (150, 66, 34), (164, 116, 40), (82, 84, 44), (148, 144, 138), (96, 66, 58),
                                             (170, 156, 138)], (max(0.7, 3.5 / mx), max(1.2, 7 / mx)))
    a = poner(a, capa, m * 0.85)
    monte = muestra("forest_leaves_02", W, H_, mx, my, 120, (100, 76, 44), 1.4) * (0.6 + 0.8 * ruido(W, H_, 5)[..., None])
    capa, m = motas(W, H_, 90000, [(140, 78, 34), (112, 92, 40), (128, 52, 30), (172, 122, 36), (70, 76, 38)], (max(0.8, 4 / mx), max(1.5, 9 / mx)))
    monte = poner(monte, capa, m * 0.8)
    X, Y = np.meshgrid(x0 + (np.arange(W) + 0.5) * mx, y1 - (np.arange(H_) + 0.5) * my)
    Z = suelo(X.ravel(), Y.ravel()).reshape(X.shape)
    pend = np.hypot(*np.gradient(Z, my, mx))
    a = poner(a, monte, np.clip((pend - 0.07) * 12, 0, 1)[..., None])
    a = poner(a, muestra("sparse_grass", W, H_, mx, my, 50, (110, 112, 66)) * (0.85 + 0.3 * ruido(W, H_, 14)[..., None]), manchas("parque"))
    a = poner(a, muestra("concrete_layers_02", W, H_, mx, my, 70, (124, 116, 104)) * (0.8 + 0.4 * ruido(W, H_, 4)[..., None]), manchas("industria"))
    a = poner(a, muestra("concrete_layers_02", W, H_, mx, my, 40, (108, 92, 76)), manchas("vias"))
    a = poner(a, muestra("sparse_grass", W, H_, mx, my, 60, (136, 118, 70)), manchas("marisma"))
    a = poner(a, monte, manchas("monte"))
    a = poner(a, muestra("concrete_layers_02", W, H_, mx, my, 30, (188, 170, 136), 0.4), manchas("arena"))

    if nombre.startswith("suelo_si"):                        # Fort Wadsworth: laderas de hierba segada
        q = np.array([ll(*p) for p in ((40.6075, -74.0600), (40.6085, -74.0550), (40.6050, -74.0525), (40.6010, -74.0545), (40.6015, -74.0605))])
        hierba = muestra("Grass004", W, H_, mx, my, 25, (112, 118, 58), 0.5) * (0.8 + 0.4 * ruido(W, H_, 11)[..., None])
        a = poner(a, hierba, mascara(lambda d: d.polygon(px(q), fill=255)) * 0.85)

    def trazos(extra, cuales=None):
        def f(d):
            for w, q, k in vias:
                if (cuales is None or k in cuales) and cerca(q):
                    d.line(px(q), fill=255, width=max(1, int(round((w + extra) / mx))), joint="curve")
        return mascara(f)

    fino = min(1.0, 3.2 / mx)                                # las calles más estrechas que un píxel se suavizan
    a = poner(a, muestra("concrete_pavement_02", W, H_, mx, my, 24, (158, 152, 142)), trazos(7) * fino)
    a = poner(a, muestra("asphalt_04", W, H_, mx, my, 30, (84, 82, 80)), trazos(0) * max(fino, 0.55))
    grandes = ("motorway", "trunk", "primary")
    a = poner(a, np.array((146, 142, 132), np.float32), trazos(4, grandes))
    a = poner(a, muestra("concrete_layers_02", W, H_, mx, my, 40, (108, 106, 100)), trazos(-3, grandes))
    a = poner(a, np.array((150, 140, 122), np.float32),
              mascara(lambda d: [d.line(px(q), fill=255, width=max(1, int(round(14 / mx)))) for _, q in muelles if cerca(q)]))
    orilla = sdf(X.ravel(), Y.ravel()).reshape(X.shape)
    roca = muestra("concrete_layers_02", W, H_, mx, my, 18, (112, 104, 92), 1.3) * (0.7 + 0.6 * ruido(W, H_, 3)[..., None])
    a = poner(a, roca, np.clip((11 - orilla) / 6, 0, 1)[..., None] * (1 - manchas("arena")))
    a *= (0.9 + 0.2 * ruido(W, H_, 40))[..., None]
    Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).save(TEX / f"{nombre}.png")


# ------------------------------------------------------------------ ocupación y casas
class Ocupado:
    """Rejilla de 5 m: 1 calle, 2 edificio."""

    def __init__(self):
        self.p, self.n = 5.0, 3600
        self.im = Image.new("L", (self.n, self.n), 0)
        self.d = ImageDraw.Draw(self.im)

    def px(self, q):
        return [((x + 9000) / self.p, (y + 9000) / self.p) for x, y in q]

    def __call__(self, x, y):
        i, j = int((x + 9000) / self.p), int((y + 9000) / self.p)
        return self.im.getpixel((i, j)) if 0 <= i < self.n and 0 <= j < self.n else 0


OC = Ocupado()


def eje_mayor(q):
    e = np.diff(q, axis=0)
    i = int(np.argmax(np.hypot(e[:, 0], e[:, 1])))
    ang = float(np.arctan2(e[i, 1], e[i, 0]))
    R = np.array([[np.cos(ang), np.sin(ang)], [-np.sin(ang), np.cos(ang)]])
    r = q @ R.T
    lo, hi = r.min(0), r.max(0)
    return (lo + hi) / 2 @ R, ang, hi - lo


def fachada(x):
    """Banda del atlas, tinte y tejado: en Staten Island manda la madera; en Brooklyn, el ladrillo."""
    r = rng.random()
    band = (2 if r < 0.62 else (0 if r < 0.85 else 1)) if x < -1200 else (0 if r < 0.55 else (1 if r < 0.85 else 2))
    k = rng.uniform(0.75, 1.25)
    return band, (k, k * rng.uniform(0.94, 1.04), k * rng.uniform(0.9, 1.06)), int(rng.choice([0, 1, 2, 3], p=[0.4, 0.34, 0.18, 0.08]))


def edificios():
    """Huellas oficiales (NYC). Cerca de Staten Island, una a una; lo demás, agrupado por manzanas con su densidad."""
    for nombre, junto in (("edificios_si", 2900.0), ("edificios_bk", 0.0)):
        sueltos, grupos = [], {}
        for anillo, alto, anio in datos(nombre):
            if anio > 1980:
                continue
            q = np.array(anillo)
            x, y = B.geo.a_local(q[:, 0], q[:, 1])
            q = np.column_stack([x, y])
            c = q[:-1].mean(0)
            if ajeno(*c) or en_puente(c, 45) or np.hypot(*(c - PEAJE)) < 90 or any(np.hypot(*(c - f)) < 90 for f in H.FUERTES) or np.hypot(*(c - (-985.4, 8680.5))) < 250:
                # (el monumento de la Libertad tiene su propia malla: su huella del catastro la taparía)
                continue
            a = abs(area2(q)) / 2
            if a < 55 or not en_tierra(*c):
                continue
            alto = min(max(alto * B.geo.PIE, 4.0) if alto else 7.5, 70.0)
            d = np.hypot(*(c - PUENTE))
            OC.d.polygon(OC.px(q), fill=2)
            if d < junto or a > (1400 if junto else 3000) or alto > (24 if junto else 30):
                sueltos.append((c, q, a, alto, d))
            else:
                g = (40.0 if d < 5000 else (62.0 if d < 8000 else 100.0)) * (1.2 if junto else 2.0)
                grupos.setdefault((g, int(c[0] // g), int(c[1] // g)), []).append((c, q, a, alto))
        for c, q, a, alto, d in sueltos:
            z = B.h1(*c)
            m, ang, lados = eje_mayor(q)
            band, col, tej = fachada(c[0])
            if a < 260 and alto < 12 and d < 4200:
                largo, ancho = lados
                if ancho > largo:
                    largo, ancho, ang = ancho, largo, ang + np.pi / 2
                casa(celda(*c), m, ang, max(largo, 8), max(ancho, 6.5), z - 0.6, max(alto - 2.2, 4.5), band, col, tej, subida=2.4)
                if rng.random() < 0.3:
                    caja(celda(*c, 1), m, ang, max(largo, 8) * 1.4, max(ancho, 6.5) * 1.3, z - 0.6, z + alto, col, band, tej)
            else:
                p = simplifica(q, 3.5)
                if len(p) > 10 or len(p) < 3:
                    p = B.rect(m, ang, *lados)
                prisma(celda(*c), p, z - 1, z + alto, band, col, 0 if tej == 2 else tej)
                if a > 500 or alto > 16:
                    caja(celda(*c, 1), m, ang, lados[0] * 0.85, lados[1] * 0.85, z - 1, z + alto, col, band, 0)
                if a > 2500 or alto > 30:
                    caja(celda(*c, 2), m, ang, lados[0] * 0.85, lados[1] * 0.85, z - 1, z + alto, col, band, 0)
        for (g, i, j), lista in grupos.items():
            c = np.mean([e[0] for e in lista], 0)
            area = sum(e[2] for e in lista)
            mayor = max(lista, key=lambda e: e[2])
            _, ang, _ = eje_mayor(mayor[1])
            alto = float(np.median([e[3] for e in lista])) + rng.uniform(-0.8, 1.5)
            z = B.h1(*c)
            band, col, tej = fachada(c[0])
            gris = sum(col) / 3
            col = tuple(0.65 * v + 0.35 * gris for v in col)
            largo = min(g * 0.92, max(12.0, area / 16))
            ancho = min(g * 0.6, max(9.0, area / largo / 1.5))
            casa(celda(*c), c, ang, largo, ancho, z - 1, max(alto - 1.5, 4), band, col, tej, subida=2.0)
            if len(lista) > 5 and g < 50 and junto:                    # manzana llena: segunda fila
                n = np.array([-np.sin(ang), np.cos(ang)])
                b2, c2, t2 = fachada(c[0])
                casa(celda(*c), c + n * (ancho + 9), ang, largo * 0.9, ancho * 0.9, z - 1, max(alto - 2, 4), b2, c2, t2, subida=2.0)
            if (i + j) % 3 == 0:
                caja(celda(*c, 1), c, ang, largo * 1.2, ancho * 1.8, z - 1, z + alto, col, band, tej)
            if i % 3 == 0 and j % 3 == 0:
                caja(celda(*c, 2), c, ang, largo * 1.8, ancho * 2.4, z - 1, z + alto, col, band, tej)
        print(nombre, "sueltos", len(sueltos), "manzanas", len(grupos))


def casas_de_calle(vias):
    """Sin catastro (Nueva Jersey): casas a los lados de las calles trazadas."""
    n = 0
    for w, q, k in vias:
        if k in ("motorway", "motorway_link", "trunk"):
            continue
        for a, b in zip(q[:-1], q[1:]):
            largo = np.hypot(*(b - a))
            if largo < 20 or a[0] > -2500 or a[1] < 3600:
                continue
            u = (b - a) / largo
            nn = np.array([-u[1], u[0]])
            for s in np.arange(15, largo - 10, 55.0):
                for lado in (-1, 1):
                    c = a + u * s + nn * lado * 17
                    d = np.hypot(*(c - PUENTE))
                    if d > 12500 or OC(*c) == 2 or not en_tierra(*c) or rng.random() < (0.3 if d < 9000 else 0.65):
                        continue
                    band, col, tej = fachada(c[0])
                    z = B.h1(*c)
                    ang = float(np.arctan2(u[1], u[0]))
                    OC.d.polygon(OC.px(B.rect(c, ang, 40, 12)), fill=2)
                    alto = rng.uniform(6, 10) if rng.random() > 0.05 else rng.uniform(16, 30)
                    casa(celda(*c), c, ang, rng.uniform(30, 46), 11, z - 0.6, alto, band, col, tej, subida=1.8)
                    if rng.random() < 0.15:
                        caja(celda(*c, 1), c, ang, 90, 30, z - 0.6, z + alto, col, band, tej)
                    n += 1
    print("casas de Nueva Jersey", n)


# ------------------------------------------------------------------ árboles y muelles
def arboles(vias, por):
    """Masas de arbolado: monte, parques, laderas y patios. Más densas y finas cuanto más cerca del puente."""
    paso = 15.0
    x0, y0, W, H_ = -9000, -9000, int(15800 / paso), int(19000 / paso)
    px = lambda q: [((x - x0) / paso, (y - y0) / paso) for x, y in q]
    im = Image.new("L", (W, H_), 0)
    d = ImageDraw.Draw(im)
    for cls, v in (("parque", 2), ("monte", 3), ("arena", 1), ("industria", 1), ("vias", 1)):
        for q in por.get(cls, []):
            d.polygon(px(q), fill=v)
    for w, q, _ in vias:
        d.line(px(q), fill=1, width=1)
    tipo = np.asarray(im)
    X, Y = np.meshgrid(x0 + (np.arange(W) + 0.5) * paso, y0 + (np.arange(H_) + 0.5) * paso)
    X, Y = X + rng.uniform(-6, 6, X.shape), Y + rng.uniform(-6, 6, Y.shape)
    dist = np.hypot(X - PUENTE[0], Y - PUENTE[1])
    Z = suelo(X.ravel(), Y.ravel()).reshape(X.shape)
    pend = np.hypot(*np.gradient(Z, paso))
    S = sdf(X.ravel(), Y.ravel()).reshape(X.shape)
    grumo = ndimage.gaussian_filter(rng.random(X.shape), 3)
    grumo = (grumo - grumo.mean()) / grumo.std()
    peso = np.where(tipo == 3, 1.0, np.where((tipo == 2) & (grumo > 0), 0.55, 0.0))
    peso = np.maximum(peso, np.where((tipo != 1) & (pend > 0.09), 0.8, 0.0))
    peso = np.maximum(peso, np.where((tipo == 0) & (grumo > 0.6), 0.22, 0.0))
    peso = np.maximum(peso, np.where((tipo == 0) & (X < -1200), 0.06, 0.0))
    peso *= np.clip((3200 / np.maximum(dist, 1)) ** 1.6, 0, 1)
    peso[(S < 6) | (dist > 9000)] = 0
    wads = ll(40.6045, -74.0570)
    peso[np.hypot(X - wads[0], Y - wads[1]) < 260] *= 0.45                    # hierba alrededor de los fuertes
    sel = np.flatnonzero(rng.random(X.size) < peso.ravel())
    if len(sel) > 9500:
        p = peso.ravel()[sel]
        sel = rng.choice(sel, 9500, replace=False, p=p / p.sum())
    n = 0
    for i in sel:
        x, y, z, dd = X.ravel()[i], Y.ravel()[i], Z.ravel()[i], dist.ravel()[i]
        if ajeno(x, y) or OC(x, y) == 2 or en_puente((x, y), 34) or np.hypot(x - PEAJE[0], y - PEAJE[1]) < 120:
            continue
        monte = tipo.ravel()[i] == 3 or pend.ravel()[i] > 0.09
        e = (rng.uniform(13, 21) if monte else rng.uniform(9, 13)) * (1.0 if dd < 3500 else 1.45)
        copa(x, y, z, e)
        n += 1
    print("árboles", n)


def muelles_y_malecon(muelles):
    for t, q in muelles:
        m = q.mean(0)
        if len(q) < 2 or np.hypot(*(m - PUENTE)) > 11000 or ajeno(*m):
            continue
        ancho = 11.0 if t.get("man_made") == "pier" else 6.0
        if len(q) > 3 and np.allclose(q[0], q[-1]):
            p = simplifica(q, 3.0)
            if len(p) >= 3:
                prisma(celda(*m), p, -1.0, 2.0, 3, (0.7, 0.62, 0.52), 3, (0.85, 0.8, 0.7))
            continue
        for a, b in zip(q[:-1], q[1:]):
            largo = np.hypot(*(b - a))
            if largo > 3:
                c = (a + b) / 2
                caja(celda(*c), c, float(np.arctan2(*(b - a)[::-1])), largo, ancho, -1.0, 1.9, lin(118, 100, 82))


def paseo_south_beach():
    """El paseo de tablas de South Beach, junto a Father Capodanno Boulevard."""
    q = [ll(*p) for p in ((40.5946, -74.0600), (40.5900, -74.0655), (40.5852, -74.0712), (40.5800, -74.0775), (40.5745, -74.0840),
                          (40.5700, -74.0890))]
    for a, b in zip(q[:-1], q[1:]):
        for t in np.linspace(0, 1, 12, endpoint=False):
            c = a + (b - a) * (t + 1 / 24)
            caja(celda(*c), c, float(np.arctan2(*(b - a)[::-1])), np.hypot(*(b - a)) / 12 + 0.5, 12, 0.4, 3.0, lin(132, 106, 80))


# ------------------------------------------------------------------ salida
def main():
    vias = calles()
    por, muelles = suelos()
    print("vías", len(vias), {k: len(v) for k, v in por.items()}, "muelles", len(muelles))
    for w, q, _ in vias:
        OC.d.line(OC.px(q), fill=1, width=max(1, int(round(w / 5))))
    terreno()
    edificios()
    casas_de_calle(vias)
    arboles(vias, por)
    muelles_y_malecon(muelles)
    paseo_south_beach()
    H.todos()
    B.mallas_arbol()
    for n in ZONAS:
        pintar(n, vias, por, muelles)
    a = muestra("concrete_pavement", 1024, 1024, 0.9, 0.9, 90, (118, 110, 98))
    capa, m = motas(1024, 1024, 26000, [(124, 82, 42), (104, 90, 44), (140, 64, 36), (146, 142, 136), (100, 70, 62), (80, 80, 46)], (1.5, 6))
    Image.fromarray(np.clip(a * (1 - m * 0.85) + capa * m * 0.85, 0, 255).astype(np.uint8)).save(TEX / "lejos.png")
    escribir()


def escribir():
    for f in AQUI.glob("fondo_*.glb"):
        if not f.name.startswith("fondo_estatua"):
            f.unlink()
    inst = {"mallas": {}, "instancias": {}}
    grupos = {}
    for clave in MALLAS:
        n, _, lod = clave.partition("@")
        grupos.setdefault(n, {})[int(lod or 0)] = MALLAS[clave]
    total = [0, 0, 0]
    for n, lods in sorted(grupos.items()):
        if 0 not in lods:
            continue
        c = CENTROS.get(n, (0.0, 0.0))
        m = f"fondo_{n}"
        k = 0
        for lod in (0, 1, 2):
            if lod not in lods:
                break
            veces = len(B.ARBOLES[int(n[6:])]) if n.startswith("arbol_") else 1
            total[lod] += veces * B.glb(AQUI / (f"{m}.glb" if lod == 0 else f"{m}_lod{lod}.glb"), lods[lod], c,
                                      curva=not n.startswith("arbol_"))
            k += 1
        for lod in range(k, 3):                              # los hitos no tienen niveles: valen para todos
            total[lod] += sum(len(v[0]) // 3 for v in lods[k - 1].values())
        info = {"lods": k, "colision": "ninguna", "sombra": False, "distancia_max": 0}
        if k > 1:
            info["pantallas"] = [1.0, 0.3, 0.1][:k]
        inst["mallas"][m] = info
        inst["instancias"][m] = [[round(float(c[0]), 2), round(float(c[1]), 2), 0, 0, 1]]
        if n.startswith("arbol_"):
            info["pantallas"] = [1.0, 0.012, 0.004]
            inst["instancias"][m] = B.ARBOLES[int(n[6:])]
    if (AQUI / "estatua.json").exists():
        e = json.loads((AQUI / "estatua.json").read_text(encoding="utf-8"))
        inst["mallas"]["fondo_estatua"] = {"lods": e["lods"], "colision": "ninguna", "sombra": False, "distancia_max": 0, "pantallas": [1.0, 0.012, 0.004]}
        inst["instancias"]["fondo_estatua"] = [e["instancia"]]
    (AQUI / "instancias.json").write_text(json.dumps(inst, indent=1), encoding="utf-8")
    mat = {n: {"tipo": "opaco", "color": f"tex/{n}.png", "rugosidad": 0.93, "variacion": 0.18} for n in ZONAS}
    mat["lejos"] = {"tipo": "opaco", "color": "tex/lejos.png", "rugosidad": 0.93, "variacion": 0.2}
    mat["ciudad"] = {"tipo": "opaco", "color": "tex/ciudad.png", "rugosidad": 0.8, "color_vertice": True}
    mat["copa"] = {"tipo": "opaco", "color": "tex/copa.png", "rugosidad": 0.95, "color_vertice": True}
    mat["estatua"] = {"tipo": "opaco", "color": "tex/estatua.png", "rugosidad": 0.75}
    (AQUI / "materiales.json").write_text(json.dumps(mat, indent=1), encoding="utf-8")
    print("mallas", len(inst["mallas"]), "triángulos LOD0/1/2", total)


if __name__ == "__main__":
    main()
