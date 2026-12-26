"""Hanover Street casa por casa (1981): lado impar entre Richmond y Prince, y las dos primeras casas al sur de Richmond.

    python -X utf8 salida/hanover/gen.py

Fotos (D:/dev/fotos-epoca/boston-1981/, apuntadas en datos/investigacion/fotos_hanover.json): Boston Public Library, junio de 1975 y ca. 1988-1993.
Pruebas y supuestos en NOTAS.md.
"""
import json
import math
import sys
from pathlib import Path

import numpy as np
from matplotlib.path import Path as Camino
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, "D:/dev/boston-1981/blender")
sys.path.insert(0, "D:/dev/boston-1981/tools")
from kit import *          # noqa: E402,F401,F403
from azotea_clara import interior
from cota import cota      # noqa: E402

R = Path("D:/dev/boston-1981")
AQUI = R / "salida/hanover"
ED = {e["id"]: e for e in json.loads((R / "datos/edificios.json").read_text(encoding="utf-8"))}
pz = Pieza("hanover")
az = np.random.default_rng(1981)

LAD, PIEDRA, PINT, HIERRO, PIZ = "hanover_ladrillo", "c_piedra", "c_pintura", "c_hierro", "c_pizarra"
NEGRO, BLANCO = "#1d1e1e", "#e4e0d4"

# ============================================================ rótulos (un solo atlas)

ATLAS_W, ATLAS_H = 2048, 4096
atlas = Image.new("RGB", (ATLAS_W, ATLAS_H), "#777777")
ROTULOS, _cur = {}, [0, 0, 0]


def fuente(nombre, t):
    return ImageFont.truetype(f"C:/Windows/Fonts/{nombre}", t)


def hueco_atlas(w, h):
    x, y, alto = _cur
    if x + w > ATLAS_W:
        x, y, alto = 0, y + alto + 4, 0
    assert y + h <= ATLAS_H, "no caben los rótulos en el atlas"
    _cur[:] = [x + w + 4, y, max(alto, h)]
    return x, y


def rotulo(nombre, w, h, fondo, lineas):
    """lineas: [(texto, fuente, color, alto_relativo, centro_y_relativo)]."""
    x, y = hueco_atlas(w, h)
    im = Image.new("RGB", (w, h), fondo)
    d = ImageDraw.Draw(im)
    for texto, fn, color, rel, cy in lineas:
        t = int(h * rel)
        while t > 8 and d.textlength(texto, font=fuente(fn, t)) > w * .94:
            t -= 2
        d.text((w / 2, h * cy), texto, font=fuente(fn, t), fill=color, anchor="mm")
    atlas.paste(im, (x, y))
    ROTULOS[nombre] = (x, y, w, h)
    return im, x, y


rotulo("varese", 640, 150, "#e9e6dc", [("VARESE SHOES", "georgiab.ttf", "#8e2231", .66, .5)])
rotulo("varese_toldo", 640, 60, "#27406e", [("VARESE  SHOES", "arialbd.ttf", "#e8e8e8", .72, .5)])
rotulo("galleria", 220, 300, "#ece9df", [("Galleria Umberto", "times.ttf", "#1d1d1d", .12, .14), ("ROSTICCERIA", "arialbd.ttf", "#1d1d1d", .13, .34)])
for nombre, w, h in (("shawmut_cuadro", 240, 260), ("shawmut_alto", 200, 380)):
    im, x, y = rotulo(nombre, w, h, "#eef0ee", [("Shawmut", "arialbd.ttf", "#15171c", .15 if h < 300 else .11, .74)])
    d = ImageDraw.Draw(atlas)
    r = w * .34
    cx, cy = x + w / 2, y + h * .34
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill="#1763ad")
    d.polygon([(cx - r * .22, cy + r * .55), (cx - r * .1, cy - r * .35), (cx, cy - r * .7), (cx + r * .1, cy - r * .35), (cx + r * .22, cy + r * .55)], fill="#eef0ee")
    d.rectangle([x, y + h * .86, x + w, y + h], fill="#2f79c0")
    d.text((x + w * .75, y + h * .93), "24", font=fuente("arialbd.ttf", int(h * .1)), fill="#ffffff", anchor="mm")
rotulo("sport", 720, 130, "#1f2c48", [("CAFFE DELLO SPORT", "arialbd.ttf", "#e6e3d8", .56, .5)])
rotulo("caffe", 260, 130, "#e8e6de", [("CAFFE", "arialbd.ttf", "#8a2a2a", .42, .34), ("DELLO SPORT", "arialbd.ttf", "#2b3a2e", .22, .74)])
rotulo("century", 620, 100, "#201c22", [("Century Bank", "georgiab.ttf", "#d9b25a", .62, .5)])
rotulo("dicarlo", 700, 130, "#23211e", [("DI CARLO FURNITURE", "georgiab.ttf", "#e2b63c", .52, .5)])
x, y = hueco_atlas(110, 560)
ROTULOS["dicarlo_v"] = (x, y, 110, 560)
_d = ImageDraw.Draw(atlas)
_d.rectangle([x, y, x + 110, y + 560], fill="#1d1c1a")
for i, ch in enumerate("DI CARLO"):
    _d.text((x + 55, y + 38 + i * 68), ch, font=fuente("georgiab.ttf", 68), fill="#e8bb35", anchor="mm")

rotulo("demarcos", 760, 190, "#efece2", [("", "arialbd.ttf", "#000000", .1, .5)])
_x, _y = ROTULOS["demarcos"][:2]
_d = ImageDraw.Draw(atlas)
_d.text((_x + 205, _y + 100), "DeMarco's", font=fuente("georgiaz.ttf", 76), fill="#27408c", anchor="mm")
_d.text((_x + 570, _y + 56), "ROAST", font=fuente("ariblk.ttf", 80), fill="#b3261e", anchor="mm")
_d.text((_x + 570, _y + 138), "BEEF", font=fuente("ariblk.ttf", 80), fill="#b3261e", anchor="mm")
rotulo("demarcos_faldon", 760, 70, "#c8622c", [("De Marco's Roast Beef", "georgiab.ttf", "#f1e6cf", .7, .5)])
rotulo("dairy", 200, 180, "#f0ede0", [("DAIRY", "ariblk.ttf", "#e3b11d", .34, .3), ("CONES", "ariblk.ttf", "#1d3c85", .3, .72)])
for _n, _lineas, _w in (("friendly", [("FRIENDLY", "ariblk.ttf", "#222222", .2, .72)], 300), ("barber", [("BARBER", "ariblk.ttf", "#222222", .2, .62), ("SHOP", "ariblk.ttf", "#222222", .2, .84)], 300),
                        ("persiana", [], 300)):
    _x, _y = hueco_atlas(_w, 300)
    ROTULOS[_n] = (_x, _y, _w, 300)
    _d = ImageDraw.Draw(atlas)
    _d.rectangle([_x, _y, _x + _w, _y + 299], fill="#d9d8cf")
    for _k in range(0, 300, 14):
        _d.line([_x, _y + _k, _x + _w - 1, _y + _k], fill="#a9a89f", width=3)
    for _t, _fn, _c, _rel, _cy in _lineas:
        _d.text((_x + _w / 2, _y + 300 * _cy), _t, font=fuente(_fn, int(300 * _rel * .85)), fill=_c, anchor="mm")
rotulo("squirt", 380, 360, "#f3efe2", [("ENJOY            ", "arialbd.ttf", "#1d1d1d", .1, .11), ("Squirt   ", "georgiaz.ttf", "#c32a20", .24, .52)])
_x, _y = ROTULOS["squirt"][:2]
_d = ImageDraw.Draw(atlas)
_d.ellipse([_x + 40, _y + 80, _x + 340, _y + 300], outline="#c32a20", width=6)
_d.rounded_rectangle([_x + 344, _y + 130, _x + 368, _y + 300], 12, fill="#3d7a3f")
_d.rectangle([_x + 351, _y + 100, _x + 361, _y + 132], fill="#3d7a3f")
rotulo("martinis", 380, 120, "#f3efe2", [("MARTINI'S", "ariblk.ttf", "#1b1b1b", .62, .5)])
rotulo("n327", 120, 70, "#4a4f4c", [("327", "georgiab.ttf", "#e3c36a", .8, .5)])
rotulo("mondellos", 760, 110, "#8fa39a", [("MONDELLO'S", "ariblk.ttf", "#ece3c4", .62, .5)])
rotulo("cocacola", 300, 130, "#b4201f", [("Coca-Cola", "georgiaz.ttf", "#f7f3ea", .6, .5)])
rotulo("cartel_a", 180, 110, "#e8d44a", [("Move up to More", "arialbd.ttf", "#1d1d1d", .2, .5)])
rotulo("cartel_b", 180, 110, "#b9382c", [("Winston", "georgiab.ttf", "#f4f1e8", .3, .5)])

(AQUI / "tex").mkdir(parents=True, exist_ok=True)
atlas.save(AQUI / "tex/hanover_rotulos.png")
pz.material("hanover_rotulos", tipo="opaco", color="tex/hanover_rotulos.png", color_vertice=True, lado_m=1.0, media=[1, 1, 1])


def teje_ladrillo():
    """Ladrillo de Hanover: hiladas de 7,2 cm, juntas claras y piezas oscuras salteadas (textura de 2,16 m)."""
    r = np.random.default_rng(81)
    n, fil, col = 1024, 30, 10
    im = np.zeros((n, n, 3)) + np.array([190, 170, 142.0])
    alt = np.zeros((n, n))
    for j in range(fil):
        y0, y1 = round(j * n / fil) + 2, round((j + 1) * n / fil) - 2
        for i in range(col):
            u = r.random()
            c = np.array([104, 62, 50.0]) if u < .11 else (np.array([192, 128, 90.0]) if u < .17 else np.array([166, 94, 64.0]))
            c = c * (1 + (r.random() - .5) * .2)
            x = (np.arange(round((i + .5 * (j % 2)) * n / col) + 2, round((i + 1 + .5 * (j % 2)) * n / col) - 2)) % n
            im[np.ix_(np.arange(y0, y1), x)] = c
            alt[np.ix_(np.arange(y0, y1), x)] = 1
    grano = r.normal(0, 7, (n, n))
    im = np.clip(im + grano[..., None], 0, 255)
    Image.fromarray(im.astype(np.uint8)).save(AQUI / "tex/hanover_ladrillo.png")
    h = alt * 2 + grano * .03
    gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / 2
    gy = (np.roll(h, 1, 0) - np.roll(h, -1, 0)) / 2
    nv = np.stack([-gx, -gy, np.ones_like(h)], -1)
    nv /= np.linalg.norm(nv, axis=-1, keepdims=True)
    Image.fromarray(((nv * .5 + .5) * 255).astype(np.uint8)).save(AQUI / "tex/hanover_ladrillo_n.png")
    Image.fromarray(np.clip(222 + grano * 2, 0, 255).astype(np.uint8)).save(AQUI / "tex/hanover_ladrillo_r.png")
    c = im / 255
    media = np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4).reshape(-1, 3).mean(0)
    pz.material("hanover_ladrillo", tipo="opaco", color="tex/hanover_ladrillo.png", normal="tex/hanover_ladrillo_n.png", rugosidad="tex/hanover_ladrillo_r.png", color_vertice=True, lado_m=2.16,
                media=[round(float(v), 4) for v in media])


teje_ladrillo()


def aire(m, F, a, b, c=0.0):
    """Aparato de aire de ventana."""
    with m.en(0, 1):
        m.caja(F, a - .33, a + .33, b, b + .4, c - .1, c + .24, "c_acero", "#b9b6ab")
    with m.en(0):
        for k in range(5):
            m.caja(F, a - .29, a + .29, b + .05 + k * .065, b + .08 + k * .065, c + .24, c + .25, "c_negro", "#55534d")


def genero(m, F, h):
    """Mercancía, cajas y carteles pequeños delante de la luna de un escaparate."""
    with m.en(0):
        a0, a1 = h.a - h.w / 2 + .08, h.a + h.w / 2 - .08
        z = -h.prof - .025
        tonos = ["#8e4a40", "#b3a467", "#4c657a", "#cbc6b6", "#5d7058", "#7a5c44", "#a7764c", "#3f3a36"]
        for fila, base in enumerate((h.b + .56, h.b + 1.02, h.b + 1.48)):
            m.caja(F, a0, a1, base - .03, base, z, z + .1, "c_madera", "#6b4c33")
            x = a0 + .03
            while x < a1 - .1:
                w, alto = az.uniform(.05, .2), az.uniform(.05, .26 - .05 * fila)
                if x + w > a1:
                    break
                if az.random() < .72:
                    m.caja(F, x, x + w, base, base + alto, z, z + az.uniform(.03, .1), PINT, str(az.choice(tonos)))
                x += w + az.uniform(.02, .1)


def cartel(m, f, nombre, a0, a1, b0, b1, c, grueso=.06, marco="#2a2a2a"):
    x, y, w, h = ROTULOS[nombre]
    if grueso:
        m.caja(f, a0 - .02, a1 + .02, b0 - .02, b1 + .02, c - grueso, c - .004, PINT, marco)
    uv = np.array([[x, y + h], [x + w, y + h], [x + w, y], [x, y]], float) / (ATLAS_W, ATLAS_H)
    m.plano(f, a0, a1, b0, b1, c, "hanover_rotulos", UV=[uv])


def bandera(m, f, nombre, a, b0, b1, ancho, c0=.15):
    """Rótulo perpendicular a la fachada, con texto por las dos caras."""
    for s, giro in ((-.04, 90), (.04, -90)):
        g = f.mueve(a + s, 0, c0 if giro > 0 else c0 + ancho, giro)
        cartel(m, g, nombre, 0, ancho, b0, b1, 0, grueso=0)
    m.caja(f, a - .035, a + .035, b0, b1, c0, c0 + ancho, PINT, "#2a2a2a")
    for b in (b0 + .1, b1 - .1):
        m.barras(f.p(a, b, 0), f.p(a, b, c0), .03, HIERRO, NEGRO)


# ============================================================ fábrica

def base_z(p0, p1):
    n = np.array([p1[1] - p0[1], p0[0] - p1[0]], float)
    n /= np.linalg.norm(n)
    q = [np.asarray(p0) + n * .6, (np.asarray(p0) + p1) / 2 + n * .6, np.asarray(p1) + n * .6]
    return float(min(cota(*v) for v in q))


def frente(p0, p1):
    F = Marco.entre(p0, p1, base_z(p0, p1))
    return F, float(np.hypot(*np.subtract(p1, p0)))


def dentro(q, propios):
    return any(Camino(np.array(e["p"])).contains_point(q) for i, e in ED.items() if i not in propios and abs(e["p"][0][0] - q[0]) < 60 and abs(e["p"][0][1] - q[1]) < 60)


def resto(m, ids, F, alto, color, plantas, piso0=4.2, slot=LAD):
    """Laterales y trasera (ventanas donde no hay vecino; supuesto) y azotea."""
    for ident in ids:
        pol = ED[ident]["p"]
        for g, l in marcos_de(pol, F.o[2]):
            if float(g.n @ F.n) > .8 and -.3 < float(F.local(g.p(l / 2, 0, 0))[2]) < 2.0:
                continue
            q = g.p(l / 2, 0, .5)[:2]
            libre = not dentro(q, ids)
            hs = []
            if libre and l > 3.0 and plantas and alto - piso0 - .8 > 1.2 * plantas:
                n = max(1, int(l // 2.7))
                paso = (alto - piso0 - .8) / plantas
                hs = [Hueco(l * (i + .5) / n, piso0 + paso * j + .5, .95, min(1.75, paso - 1.2), prof=.12) for j in range(plantas) for i in range(n)]
            m.muro(g, 0, l, -1.5, alto, hs, slot, color, orla=.1)
            if not hs:
                m.cuad([g.p([l, 0, 0, l], [-1.5, -1.5, alto, alto], -.02)], slot, color, marco=g)
            for h in hs:
                m.ventana(g, h, "guillotina", "#d8d4c6", marco=.05)
                m.alfeizar(g, h, PIEDRA, "#a99a88")
                m.dintel(g, h, .2, PIEDRA, "#a99a88")
            if libre:
                m.caja(g, 0, l, alto - .1, alto + .08, -.25, .06, "c_hormigon", "#857d72")
        p = np.asarray(pol, float)
        p = p[:-1] if np.allclose(p[0], p[-1]) else p
        T = triangular(p)
        X = np.column_stack([p, np.full(len(p), F.o[2] + alto - .25)])[T]
        if np.cross(X[0, 1] - X[0, 0], X[0, 2] - X[0, 0])[2] < 0:
            X = X[:, ::-1]
        tono = str(az.choice(["#b6b3aa", "#9c9a94", "#c4bfb2", "#77736c"]))
        # Charter, huella 760. Aérea BPL 6h440x90z, hacia 1976. Véase barrio/pruebas.json.
        if ident == 760:
            m.tri(interior(X), "c_estuco", "#dedbd2")
        else:
            m.tri(X, "c_cubierta", tono)
        cubierta_viva(m, p, F.o[2] + alto - .25)


def cubierta_viva(m, p, z):
    """Casetones, chimeneas, antenas y tendederos repartidos dentro de la azotea (aérea en color de 1975; el sitio de cada uno, supuesto)."""
    cam = Camino(p)
    lo, hi = p.min(0), p.max(0)
    u = p[1] - p[0]
    g = Marco((0, 0, 0), (u[0], u[1]))

    def sitio(r):
        for _ in range(60):
            q = az.uniform(lo, hi)
            if all(cam.contains_point(q + np.array(d) * r) for d in ((1, 0), (-1, 0), (0, 1), (0, -1), (0, 0))):
                return Marco((q[0], q[1], z), (u[0], u[1]))
        return None
    area = abs(float(np.sum(p[:, 0] * np.roll(p[:, 1], -1) - np.roll(p[:, 0], -1) * p[:, 1]))) / 2
    for _ in range(1 + int(area // 90)):
        k = sitio(1.2)
        if k is not None:
            w, d, h = az.uniform(.8, 1.9), az.uniform(.8, 2.2), az.uniform(.6, 2.2)
            m.caja(k, -w / 2, w / 2, 0, h, -d / 2, d / 2, PINT, str(az.choice(["#c9c5b8", "#8d8a82", "#a4786a"])))
            m.caja(k, -w / 2 - .06, w / 2 + .06, h, h + .07, -d / 2 - .06, d / 2 + .06, "c_cubierta", "#6d6a64", sin=())
    for _ in range(1 + int(area // 70)):
        k = sitio(.5)
        if k is not None:
            h = az.uniform(.8, 1.6)
            m.caja(k, -.3, .3, 0, h, -.25, .25, LAD, "#8a4e3a")
            m.caja(k, -.34, .34, h, h + .08, -.29, .29, "c_hormigon", "#8a847a", sin=())
    with m.en(0, 1):
        for _ in range(1 + int(area // 110)):
            k = sitio(.6)
            if k is not None:
                h = az.uniform(1.8, 2.8)
                m.barras(k.p(0, 0, 0), k.p(0, h, 0), .04, "c_acero", "#6c6e6c")
                for i, l in enumerate((.9, .72, .56, .48)):
                    m.barras(k.p(-l / 2, h - .06 - i * .17, 0), k.p(l / 2, h - .06 - i * .17, 0), .018, "c_acero", "#6c6e6c")
    if area > 80:
        k = sitio(2.0)
        if k is not None:
            with m.en(0, 1):
                for x in (-1.6, 1.6):
                    m.barras(k.p(x, 0, 0), k.p(x, 1.7, 0), .06, "c_madera", "#6b5a48")
                for c in (-.25, .25):
                    m.barras(k.p(-1.6, 1.65, c), k.p(1.6, 1.65, c), .012, "c_acero", "#d0cec6")
            with m.en(0):
                x = -1.45
                while x < 1.25:
                    w = az.uniform(.25, .7)
                    Q = k.p([x, x + w, x + w, x], [1.65 - az.uniform(.4, 1.0)] * 2 + [1.65] * 2, -.25)
                    m.cuad([Q, Q[::-1]], PINT, str(az.choice(["#e8e6de", "#9db3c8", "#c4766a", "#e8e6de"])))
                    x += w + az.uniform(.08, .2)


def chimeneas(m, F, donde, b, color):
    for a, c in donde:
        m.caja(F, a - .35, a + .35, b - .4, b + 1.5, c - .9, c, LAD, color)
        m.caja(F, a - .4, a + .4, b + 1.5, b + 1.62, c - .95, c + .05, "c_hormigon", "#6c655c", sin=())
        with m.en(0, 1):
            for dx in (-.17, .17):
                m.barras(F.p(a + dx, b + 1.6, c - .45), F.p(a + dx, b + 2.0, c - .45), .18, "c_piedra", "#5d4a44", 8)


def mansarda(m, F, a0, a1, b0, b1, fondo=1.3, color="#565c5a", hondo=4.0):
    """Faldón de pizarra delante, costados y remate."""
    m.cuad([F.p([a0, a1, a1, a0], [b0, b0, b1, b1], [0, 0, -fondo, -fondo])], PIZ, color, marco=F)
    for a, s in ((a0, -1), (a1, 1)):
        Q = F.p([a] * 4, [b0, b0, b1, b1], [0, -hondo, -hondo, -fondo])
        m.cuad([Q[::-1] if s < 0 else Q], PIZ, color, marco=F)
    m.cuad([F.p([a0, a1, a1, a0], [b1] * 4, [-fondo, -fondo, -hondo, -hondo])], "c_cubierta", "#4d4a46", marco=F)
    m.cuad([F.p([a1, a0, a0, a1], [b0, b0, b1, b1], -hondo)], LAD, "#80493a", marco=F)
    m.caja(F, a0, a1, b1 - .04, b1 + .1, -fondo - .12, -fondo + .1, PINT, "#6e7a70")


def lucarna(m, F, a, b, w, h, color="#6f8076", punta=False, cristal="#d6d6cc"):
    """Buhardilla que sale del faldón."""
    g = .14
    L, Rr = a - w / 2 - g, a + w / 2 + g
    hu = Hueco(a, b, w, h, prof=.08)
    m.muro(F, L, Rr, b - .12, b + h + .12, [hu], PINT, color, c=.0, orla=0)
    m.ventana(F, hu, "guillotina", cristal, marco=.05, c=0.0)
    for x, s in ((L, -1), (Rr, 1)):
        Q = F.p([x] * 4, [b - .12, b - .12, b + h + .12, b + h + .12], [0, -1.2, -1.2, 0])
        m.cuad([Q[::-1] if s < 0 else Q], PINT, color, marco=F)
    alto = (.75 if punta is True else punta) if punta else .34
    y = b + h + .12
    A, B, C = (L - .08, y), (Rr + .08, y), (a, y + alto)
    for p, q in ((A, C), (C, B)):
        m.cuad([F.p([p[0], q[0], q[0], p[0]], [p[1], q[1], q[1], p[1]], [.14, .14, -1.2, -1.2])], PIZ, "#41464a", marco=F)
    m.tri(F.p([A[0], B[0], C[0]], [y] * 2 + [y + alto], .02)[None], PINT, color, marco=F)
    m.caja(F, L - .1, Rr + .1, y - .03, y + .06, -.05, .16, PINT, color)
    m.caja(F, L - .04, Rr + .04, b - .2, b - .12, -.05, .12, PINT, color)


def ventanas(m, F, hs, marco="#e2ded2", paneles=(1, 1), alf="#bcb2a2", din="#bcb2a2", alto_din=.24, clave=0.0, orejas=.1):
    for h in hs:
        m.ventana(F, h, "guillotina", marco, paneles=paneles, marco=.06)
        if alf:
            m.alfeizar(F, h, PIEDRA, alf)
        if din:
            m.dintel(F, h, alto_din, PIEDRA, din, clave=clave, orejas=orejas)


def bajo_tienda(m, F, a0, a1, alto, color, puertas=(), lunas=2, toldo=None, color_toldo=None, zocalo="#4a4640", pilar=.3, con_genero=True):
    """Escaparate corrido entre a0 y a1; puertas = [(a, ancho)]."""
    cortes = sorted([(a - w / 2, a + w / 2) for a, w in puertas])
    x = a0 + pilar
    tramos = []
    for l, r in cortes + [(a1 - pilar, None)]:
        if l - x > .6:
            tramos.append((x, l))
        x = r + .12 if r else x
    hs = [Hueco((l + r) / 2, .08, r - l, alto - .55, prof=.16) for l, r in tramos]
    hp = [Hueco(a, .08, w, alto - .65, prof=.3) for a, w in puertas]
    m.muro(F, a0, a1, -1.5, alto, hs + hp, PINT, color, orla=.05)
    for h in hs:
        m.escaparate(F, h, color, lunas=max(1, round(h.w / 1.4)), color_zocalo=zocalo)
        if con_genero:
            genero(m, F, h)
    for h in hp:
        m.puerta(F, h, 1, "#3f2e24", montante=.5, color_marco=color, slot_marco=PINT)
        m.caja(F, h.a - h.w / 2, h.a + h.w / 2, -.3, .08, -.3, .05, "c_granito", "#8d8a85")
    m.cornisa(F, a0, a1, alto - .28, IMPOSTA, .14, .28, PINT, color)


def cornisa_ladrillo(m, F, a0, a1, b, color, dientes=True):
    """Cornisa de ladrillo a sardinel con dientes de sierra."""
    with m.en(0, 1):
        for i, v in enumerate((.04, .09, .15)):
            m.caja(F, a0, a1, b + .55 + i * .14, b + .69 + i * .14, -.1, v, LAD, varia(color, .05, az))
    with m.en(0):
        if dientes:
            for x in np.arange(a0 + .18, a1 - .12, .34):
                for k in range(4):
                    m.caja(F, x - .13 + k * .033, x + .13 - k * .033, b + .46 - k * .11, b + .57 - k * .11, 0, .06, LAD, varia(color, .08, az))
            m.caja(F, a0, a1, b, b + .09, 0, .05, LAD, color)
    with m.en(2):
        m.caja(F, a0, a1, b + .2, b + .97, -.1, .12, LAD, color)
    m.caja(F, a0, a1, b + .97, b + 1.07, -.3, .2, PINT, "#4a2f2a")


# ============================================================ 279-285: esquina con Richmond (BPL 3b596z809, 1975; fb49d2628, ca. 1990)

def casa_279():
    m = pz.malla("n279_285")
    F, L = frente((12.7, -547.0), (4.8, -557.1))
    col = "#93503a"
    cols = [L * t for t in (.11, .34, .62, .85)]
    pisos = [(4.75, 2.0), (8.0, 2.0), (11.15, 1.8)]
    hs = [Hueco(a, b, 1.0, h, flecha=.14 if i < 2 else 0.0, prof=.13) for i, (b, h) in enumerate(pisos) for a in cols]
    m.muro(F, 0, L, 4.2, 15.2, hs, LAD, col)
    for h in hs:
        m.ventana(F, h, "guillotina", "#d9d5c8", marco=.06)
        m.alfeizar(F, h, PIEDRA, "#c2b8a6")
        if h.flecha:
            with m.en(0, 1):
                q = h.arco(10)
                m.cuad(np.stack([F.p(q[:-1, 0], q[:-1, 1], .03), F.p(q[1:, 0], q[1:, 1], .03), F.p(q[1:, 0], q[1:, 1] + .24, .03), F.p(q[:-1, 0], q[:-1, 1] + .24, .03)], 1)[:, ::1], LAD, varia(col, .12, az), marco=F)
                m.caja(F, h.a - .11, h.a + .11, h.b + h.h - .02, h.b + h.h + .3, 0, .08, PIEDRA, "#cfc6b4")
        else:
            m.dintel(F, h, .2, LAD, "#8e4636")
    for b in (7.55, 10.7):
        m.caja(F, 0, L, b, b + .08, 0, .04, LAD, "#7f4032")
    # banda clara vertical entre las dos calles de ventanas del centro
    m.caja(F, L * .48 - .26, L * .48 + .26, 4.5, 11.9, 0, .05, PINT, "#b9b6ac")
    cornisa_ladrillo(m, F, 0, L, 13.9, col)
    for b in (4.6, 7.85, 11.0):
        m.escalera_incendios(F, cols[0] + .55, cols[2] + .55, [b], vuelo=.85, color="#232426", suelta=False)
    # bajo: Varese Shoes (puerta), portal de dos arcos y la tienda de la esquina (sin letras: solo se leen en 1975)
    m.muro(F, L * .36, L * .55, -1.5, 4.2, [Hueco(L * .41, .1, .75, 3.0, flecha=.37, prof=.25), Hueco(L * .50, .1, .75, 3.0, flecha=.37, prof=.25)], PINT, "#4b2e26")
    for a in (L * .41, L * .50):
        m.puerta(F, Hueco(a, .1, .75, 3.0, flecha=.37, prof=.25), 1, "#4b2e26")
    bajo_tienda(m, F, 0, L * .36, 4.2, "#d8d3c6", puertas=[(L * .23, .9)], zocalo="#6b6a66")
    bajo_tienda(m, F, L * .55, L, 4.2, "#2f3c34", puertas=[(L * .83, .9)], zocalo="#8b8a84")
    cartel(m, F, "varese", .25, L * .35, 3.15, 4.05, .12)
    m.toldo(F, .2, L * .35, 3.0, .8, .35, .3, color="#27406e")
    cartel(m, F, "varese_toldo", .4, L * .35 - .2, 2.37, 2.63, .815, grueso=0)
    cartel(m, F, "mondellos", L * .55, L - .05, 3.3, 3.95, .1)          # 1975: no hay otra foto posterior del rótulo
    cartel(m, F, "cocacola", L * .55, L * .55 + 1.6, 3.15, 4.02, .19)
    G, l2 = max(((g, l) for g, l in marcos_de(ED[1302]["p"], F.o[2]) if float(g.n @ F.u) > .8 and l > 3), key=lambda q: q[1])
    cartel(m, G, "mondellos", 1.7, min(l2 - .2, 6.0), 3.3, 3.95, .1)
    cartel(m, G, "cocacola", .15, 1.75, 3.15, 4.02, .19)
    for h in (Hueco(2.0, .1, 2.6, 2.9, prof=-.1), Hueco(5.0, .1, 2.4, 2.9, prof=-.1)):
        m.escaparate(G, h, "#2f3c34", lunas=2)
        genero(m, G, h)
    aire(m, F, cols[1], 8.0, -.05)
    m.bajante(F, .12, 0, 14.8, color="#6d5248")
    resto(m, [1302, 1304], F, 15.0, "#93503a", 3)
    chimeneas(m, F, [(L - 1.0, -.6), (2.0, -6)], 15.0, col)


# ============================================================ 287-295: el caserón gótico (Galleria Umberto, torre y portal)

def apunta(a, b0, w, h, n=7):
    """Contorno de un arco apuntado: (xs, ys) de la curva, de izquierda a derecha."""
    s = b0 + h - w * 1.15
    xs = np.linspace(-w / 2, w / 2, 2 * n + 1)
    r = w * 1.3
    ys = s + np.sqrt(np.maximum(r * r - (np.abs(xs) + r - w / 2) ** 2, 0)) * (w * 1.15 / math.sqrt(r * r - (r - w / 2) ** 2))
    return a + xs, ys


def ojiva(m, F, a, b0, w, h, muro, marco="#8d8a80", orla=.24, rombos=True):
    """Ventana ojival dentro de un hueco rectangular ya abierto: enjutas, rosca de ladrillo y carpintería."""
    hu = Hueco(a, b0, w, h, prof=.2)
    m.ventana(F, hu, "guillotina", marco, marco=.07, montante=w * 1.15, reparto=.5)
    x, y = apunta(a, b0, w, h)
    top = b0 + h
    m.cuad(np.stack([F.p(x[:-1], y[:-1], 0), F.p(x[1:], y[1:], 0), F.p(x[1:], top, 0), F.p(x[:-1], top, 0)], 1), LAD, muro, marco=F)
    with m.en(0, 1):
        m.cuad(np.stack([F.p(x[:-1], y[:-1], .07), F.p(x[1:], y[1:], .07), F.p(x[1:], y[1:] + orla, .12), F.p(x[:-1], y[:-1] + orla, .12)], 1), LAD, "#5e2a24", marco=F)
        m.cuad(np.stack([F.p(x[:-1], y[:-1], -.19), F.p(x[1:], y[1:], -.19), F.p(x[1:], y[1:], .07), F.p(x[:-1], y[:-1], .07)], 1), LAD, "#6c332a", marco=F)
    with m.en(0):
        m.alfeizar(F, hu, "c_piedra", "#5b4540", vuelo=.12, alto=.14)
        yc = b0 + h - w * 1.15
        m.caja(F, a - w / 2 - .02, a + w / 2 + .02, yc - .05, yc + .05, -.2, -.12, PINT, marco)


def rombo(m, F, a, b, t=.17):
    m.cuad([F.p([a - t, a, a + t, a], [b, b - t, b, b + t], .03)], PIEDRA, "#c4c0b2", marco=F)


def casa_287():
    m = pz.malla("n287_295")
    F, L = frente((30.0, -526.0), (13.1, -546.4))
    col = "#84432f"
    T0 = L - 3.6                                                     # la torre ocupa el extremo sur (derecha)
    # paño principal: ojivas, a escala de la foto de ca. 1990 (de norte a sur)
    cen = [T0 * t for t in (.04, .115, .185, .262, .345, .435, .535, .645, .765, .925)]
    hs = [Hueco(a, 5.9, .92 if i else .7, 4.3 if i != 2 else 3.7, prof=.2) for i, a in enumerate(cen) if i != 8]
    m.muro(F, 0, T0, 4.7, 11.1, hs, LAD, col)
    for i, h in enumerate(hs):
        if i == 2:
            m.ventana(F, h, "guillotina", "#8d8a80")
            m.dintel(F, h, .22, LAD, "#7c3a30")
        else:
            ojiva(m, F, h.a, h.b, h.w, h.h, col)
    for i in range(len(cen) - 1):
        rombo(m, F, (cen[i] + cen[i + 1]) / 2, 10.15)
    p = cen[8]                                                       # lápida ovalada
    m.caja(F, p - .42, p + .42, 7.7, 9.5, 0, .09, PIEDRA, "#9b8f72")
    m.caja(F, p - .52, p + .52, 9.5, 9.66, 0, .12, LAD, "#7c3a30")
    for b in (5.25, 10.95):                                          # frisos de ladrillo dentado
        m.caja(F, 0, T0, b + .28, b + .42, 0, .1, LAD, "#8a4034")
        with m.en(0):
            for x in np.arange(.1, T0 - .1, .3):
                m.caja(F, x, x + .16, b, b + .28, 0, .08, LAD, varia("#8a4034", .1, az))
    m.muro(F, 0, T0, 11.1, 11.75, [], LAD, col)
    m.cornisa(F, 0, T0, 11.55, CORNISA, .3, .35, PINT, "#5f7a6c")
    mansarda(m, F, 0, T0, 11.9, 15.8, 1.35, "#3b4148", 4.5)
    for i in range(10):
        a = T0 * (i + .5) / 10
        g = F.mueve(0, 0, -.04)
        lucarna(m, g, a, 12.2, .72 if i else 1.15, 2.85, color="#5c7274", punta=1.15, cristal="#7f9296")
        w = (.72 if i else 1.15) / 2
        m.caja(g, a - .035, a + .035, 12.2, 15.05, -.06, .03, PINT, "#5c7274")
        for s_ in (-1, 1):
            x = a + s_ * (w + .2)
            for k, (y, ancho_) in enumerate(((12.1, .2), (13.2, .1), (14.3, .14), (15.0, .22))):
                m.caja(g, x - ancho_ / 2, x + ancho_ / 2, y, y + .35, -.3, .1, PINT, "#64787a")
        m.barras(g.p(a, 16.3, .0), g.p(a, 16.75, .0), .06, PINT, "#5c7274")
    # bajo: arcada de piedra sobre pilares
    vanos = [Hueco(T0 * t, .1, T0 * .082, 3.75, flecha=.35, prof=.45) for t in (.12, .25, .38, .51, .64, .76)]
    puertecita = Hueco(.8, .1, .9, 2.6, flecha=.45, prof=.3)
    m.muro(F, 0, T0, -1.5, 4.7, vanos + [puertecita], LAD, col)
    m.puerta(F, puertecita, 1, "#2c2622")
    for h in vanos:
        m.escaparate(F, h, "#3a2e2a", lunas=2, color_zocalo="#4a3a34")
        with m.en(0, 1):
            for s in (-1, 1):
                x = h.a + s * (h.w / 2 + .14)
                m.caja(F, x - .15, x + .15, 0, 3.45, 0, .12, PIEDRA, "#8f968c", bisel=.02)
                m.caja(F, x - .2, x + .2, 3.45, 3.68, 0, .17, PIEDRA, "#8f968c")
    m.caja(F, T0 * .06, T0 * .82, 3.95, 4.55, 0, .14, PIEDRA, "#959c92")
    cartel(m, F, "galleria", T0 * .185 - .55, T0 * .185 + .55, 2.2, 3.7, .2)
    cartel(m, F, "shawmut_alto", T0 * .90 - .45, T0 * .90 + .45, 1.5, 3.3, .1)
    bandera(m, F, "shawmut_cuadro", T0 * .84, 3.7, 4.9, 1.1, .2)
    # torre
    G = F.mueve(0, 0, .25)
    w2 = (T0 + L) / 2
    portal = Hueco(w2, .05, 2.1, 4.3, flecha=1.05, prof=.9)
    v1 = Hueco(w2, 6.3, 1.15, 3.9, flecha=.4, prof=.22)
    v2 = Hueco(w2, 12.6, 1.0, 3.9, prof=.22)
    m.muro(G, T0, L, -1.5, 18.0, [portal, v1, v2], LAD, col)
    m.ventana(G, v1, "guillotina", "#8d8a80", paneles=(2, 2))
    m.alfeizar(G, v1, PIEDRA, "#5b4540", vuelo=.12, alto=.14)
    ojiva(m, G, v2.a, v2.b, v2.w, v2.h, col)
    for a, s in ((T0, -1), (L, 1)):                                  # costados de la torre
        Q = F.p([a] * 4, [11.0, 11.0, 18.0, 18.0], [.25, -3.0, -3.0, .25])
        m.cuad([Q[::-1] if s < 0 else Q], LAD, col, marco=F)
        Q = F.p([a] * 4, [-.5, -.5, 11.0, 11.0], [.25, 0, 0, .25])
        m.cuad([Q[::-1] if s < 0 else Q], LAD, col, marco=F)
    m.cuad([F.p([L, T0, T0, L], [11.0, 11.0, 18.0, 18.0], -3.0)], LAD, col, marco=F)
    # portada de piedra con frontón
    piedra = "#a3a79b"
    m.muro(G, w2 - 1.6, w2 + 1.6, 0, 4.9, [portal], PIEDRA, piedra, c=.14)
    m.puerta(G, Hueco(w2, .05, 1.3, 3.0, prof=.85), 2, "#33261f")
    m.plano(G, w2 - 1.05, w2 + 1.05, 3.05, 4.35, -.9, PIEDRA, "#8f938a")
    for s in (-1, 1):
        m.pilastra(G, w2 + s * 1.35 - .18, w2 + s * 1.35 + .18, 0, 4.9, .12, PIEDRA, piedra, c=.14)
    m.cornisa(G, w2 - 1.75, w2 + 1.75, 4.9, CORNISA, .35, .42, PIEDRA, "#b2ab98", vueltas=(1, 1), c=.14)
    m.fronton(G, w2 - 1.75, w2 + 1.75, 5.32, .65, PIEDRA, "#b2ab98", vuelo=.25, c=.14)
    for b in (11.0, 16.9):
        m.caja(G, T0, L, b + .3, b + .5, -.05, .14, LAD, "#8a4034")
        with m.en(0):
            for x in np.arange(T0 + .1, L - .1, .3):
                m.caja(G, x, x + .16, b, b + .3, 0, .1, LAD, "#8a4034")
    m.caja(G, w2 - .85, w2 + .85, 11.6, 11.85, 0, .55, HIERRO, "#232426")     # balconcillo
    m.verja(G, w2 - .85, w2 + .85, 11.85, .8, color="#232426", c=.5)
    m.caja(G, T0 - .15, L + .15, 17.95, 18.25, -3.4, .15, PINT, "#3b3032", sin=())
    mid = -1.5
    b0, b1 = 18.25, 23.0
    base = [(T0 - .1, .1), (L + .1, .1), (L + .1, -3.1), (T0 - .1, -3.1)]
    cima = [(w2 - .35, mid + .35), (w2 + .35, mid + .35), (w2 + .35, mid - .35), (w2 - .35, mid - .35)]
    for i in range(4):
        (a, c), (d, e), (u, v), (x, y) = base[i], base[(i + 1) % 4], cima[(i + 1) % 4], cima[i]
        m.cuad([F.p([a, d, u, x], [b0, b0, b1, b1], [c, e, v, y])], PIZ, "#484c50", marco=F)
    m.tapa(F, cima, b1, PIZ, "#3a3d40")
    with m.en(0, 1):
        for a, c in cima:
            m.barras(F.p(a, b1, c), F.p(a, b1 + .6, c), .05, HIERRO, NEGRO)
        m.barras(F.p(w2, b1, mid), F.p(w2, b1 + 1.9, mid), .06, HIERRO, NEGRO)
        m.barras(F.p(w2 - .5, b1 + 1.45, mid), F.p(w2 + .5, b1 + 1.45, mid), .04, "c_bronce", "#8a7440")
        m.torno(tuple(F.p(w2, b1 + .9, mid)), [(0, 0), (.18, .16), (0, .34)], "c_bronce", "#a8893f", n=8)
    m.bajante(F, T0 - .1, 0, 11.6, color="#5f6a66")
    resto(m, [1306], F, 11.9, "#80402e", 2, piso0=4.7)


# ============================================================ 307-309: Caffè dello Sport (fb49d2628, ca. 1990)

def casa_307():
    m = pz.malla("n307_309")
    F, L = frente((36.0, -518.6), (30.0, -526.0))
    col = "#88492f"
    cols = [L * t for t in (.14, .38, .62, .86)]
    hs = [Hueco(a, b, .95, h, prof=.13) for b, h in ((4.6, 2.2), (7.8, 2.1)) for a in cols]
    m.muro(F, 0, L, 3.9, 10.6, hs, LAD, col)
    ventanas(m, F, hs, alf="#c8c3b5", din="#d2ccbc", alto_din=.26)
    m.cornisa(F, 0, L, 10.3, CORNISA, .35, .45, PINT, "#4f6a55", dentellon=.12)
    mansarda(m, F, 0, L, 10.75, 13.7, 1.0, "#55665c")
    for a in cols:
        lucarna(m, F.mueve(0, 0, -.2), a, 11.15, .7, 1.7, color="#5f7a64")
    bajo_tienda(m, F, 0, L, 3.9, "#6e342c", puertas=[(L * .5, 1.0)], zocalo="#4d2a24")
    cartel(m, F, "sport", .5, L - .5, 2.85, 3.6, .14)
    bandera(m, F, "caffe", L - .15, 3.95, 4.65, 1.0, .15)
    m.bajante(F, L - .06, 0, 10.4, color="#8b938c")
    resto(m, [1212], F, 10.75, col, 2, piso0=3.9)
    chimeneas(m, F, [(.5, -4)], 13.4, col)


# ============================================================ 315-317: el edificio de vidrio (fb49d2628)

def casa_315():
    m = pz.malla("n315_317")
    F, L = frente((44.6, -507.8), (38.0, -516.0))
    alu, verde = "#aab1ae", "#54706d"
    pil = [L * i / 5 for i in range(6)]
    bajo, paso = 4.3, 2.6
    for j in range(6):
        b = bajo + paso * j
        for i in range(5):
            l, r = pil[i] + .04, pil[i + 1] - .04
            m.plano(F, l, r, b, b + .75, -.04, "c_azulejo", verde)
            m.ventana(F, Hueco((l + r) / 2, b + .75, r - l, paso - .8, prof=.07), "fija", alu, slot="c_acero", marco=.04)
        m.caja(F, 0, L, b - .04, b + .04, -.08, .02, "c_acero", alu)
    top = bajo + paso * 6
    m.caja(F, 0, L, top - .05, top + .18, -.3, .06, "c_acero", alu)
    for x in pil:
        m.caja(F, x - .04, x + .04, bajo, top, -.08, .08, "c_acero", alu)
    m.muro(F, 0, L, -1.5, bajo, [Hueco(L * t, .1, 1.3, 2.9, prof=.5) for t in (.2, .5, .8)], PINT, "#dcd9cf")
    for t in (.2, .5, .8):
        m.puerta(F, Hueco(L * t, .1, 1.3, 2.9, prof=.5), 2, "#54585a", color_marco="#aab1ae", slot_marco="c_acero", paneles=((.08, .95, 1),))
    m.cornisa(F, 0, L, 3.4, IMPOSTA, .2, .3, PINT, "#e4e1d8")
    m.fronton(F, L * .22, L * .78, 3.7, .75, PINT, "#e4e1d8", vuelo=.2)
    for x in (.6, 2.4, 4.2):                                         # mástiles inclinados sobre la entrada
        m.barras(F.p(x * L / 5, 4.4, .05), F.p(x * L / 5, 6.3, 2.0), .06, "c_acero", "#c8ccca")
    resto(m, [1215], F, top, "#8f5243", 5, piso0=4.3)


# ============================================================ 319-323 y 325-329: ladrillo con mansarda (fb49d2628)

def casa_319():
    m = pz.malla("n319_323")
    F, L = frente((51.7, -499.1), (44.6, -507.8))
    col = "#86462e"
    cols = [L * (i + .5) / 5 for i in range(5)]
    hs = [Hueco(a, b, .95, h, prof=.13) for b, h in ((4.6, 2.2), (7.7, 2.1), (10.7, 1.9)) for a in cols]
    m.muro(F, 0, L, 3.9, 13.4, hs, LAD, col)
    ventanas(m, F, hs, marco="#d8d3c4", alf="#b7aa98", din="#b7aa98", alto_din=.2)
    m.cornisa(F, 0, L, 13.0, CORNISA, .45, .6, PINT, "#4b3a34", mensula=.55)
    mansarda(m, F, 0, L, 13.6, 17.2, 1.2, "#4f5552")
    for a in cols:
        lucarna(m, F.mueve(0, 0, -.22), a, 14.15, .75, 1.7, color="#4f6455", punta=True)
    bajo_tienda(m, F, 0, L, 3.9, "#d5d0c2", puertas=[(L * .5, 1.0)])
    resto(m, [1216], F, 13.6, col, 3, piso0=3.9)
    chimeneas(m, F, [(.6, -4.2), (L - .6, -4.2)], 17.0, col)


def casa_325():
    """1975 (BPL cf95qz95v): barbería a la izquierda del portal azul (327) y la tienda de Martini's a la derecha; dinteles de arenisca con ménsulas."""
    m = pz.malla("n325_329")
    F, L = frente((59.2, -489.1), (52.4, -497.9))
    col = "#93543a"
    cols = [L * t for t in (.12, .31, .50, .69, .88)]
    hs = [Hueco(a, b, 1.0, h, flecha=.12, prof=.14) for b, h in ((4.55, 2.25), (7.7, 2.15), (10.7, 1.9)) for a in cols]
    m.muro(F, 0, L, 4.05, 13.3, hs, LAD, col)
    for h in hs:
        m.ventana(F, h, "guillotina", "#55624f", marco=.08, cortina=("lamas", float(az.uniform(.2, .95))))
        m.recercado(F, h, .18, .07, ARQUITRABE, PIEDRA, "#96704f", hasta_abajo=False)
        m.alfeizar(F, h, PIEDRA, "#8d6749", vuelo=.12, alto=.14)
        with m.en(0):
            m.mensulas(F, h.a - h.w / 2, h.a + h.w / 2, h.b - .14, h.w, .1, .2, PIEDRA, "#8d6749")
        m.cornisa(F, h.a - .72, h.a + .72, h.b + h.h + .14, IMPOSTA, .16, .16, PIEDRA, "#96704f", vueltas=(1, 1))
    m.cornisa(F, 0, L, 12.85, CORNISA, .5, .65, PINT, "#574038", mensula=.5)
    mansarda(m, F, 0, L, 13.5, 16.6, 1.15, "#4d5251")
    for a in cols:
        lucarna(m, F.mueve(0, 0, -.22), a, 13.95, .68, 1.55, color="#45574a", punta=True)
    for b in (7.45, 10.45):
        m.escalera_incendios(F, cols[3] - .7, cols[4] + .7, [b], vuelo=.85, color="#232426", suelta=False)
    # bajo de izquierda (norte) a derecha: barbería crema, portal azul con frontón, tienda azul
    crema, azul = "#e3dcc4", "#7f97ab"
    bajo_tienda(m, F, 0, L * .45, 4.05, crema, puertas=[(L * .40, .8)], zocalo="#d8d0b6", con_genero=False)
    with m.en(0, 1):
        for t in (.02, .13, .24, .345):
            m.pilastra(F, L * t - .09, L * t + .09, 0, 3.45, .08, PINT, crema)
    bajo_tienda(m, F, L * .45, L, 4.05, azul, puertas=[(L * .57, 1.3), (L * .93, .85)], zocalo="#a9b4bb", pilar=.2)
    a = L * .57
    for s in (-1, 1):
        m.columna(F, a + s * .85, 0, 3.15, .11, "corintio", PINT, azul, c=.14)
    m.cornisa(F, a - 1.1, a + 1.1, 3.2, CORNISA, .28, .3, PINT, azul, vueltas=(1, 1))
    m.fronton(F, a - 1.1, a + 1.1, 3.5, .5, PINT, azul, vuelo=.2)
    # 1975 (BPL cf95qz95v): letras en las persianas de la barbería, poste, banderola Squirt / Martini's y el 327
    z = -.16 + .02
    for t, nombre in ((.075, "friendly"), (.185, "barber"), (.292, "persiana")):
        cartel(m, F, nombre, L * t - .43, L * t + .43, 1.85, 3.05, -.115, grueso=0)
    pa = .28
    with m.en(0, 1):
        for k in range(10):
            m.torno(tuple(F.p(pa, 1.95 + k * .07, .2)), [(.085, 0), (.085, .07)], PINT, ["#b22a22", "#e8e6de", "#27488f", "#e8e6de"][k % 4], n=10)
        for y in (1.86, 2.65):
            m.torno(tuple(F.p(pa, y, .2)), [(0, 0), (.11, .02), (.11, .08), (0, .1)], "c_acero", "#c9c8c2", n=10)
        m.barras(F.p(pa, 2.3, 0), F.p(pa, 2.3, .2), .04, "c_acero", "#8a8a86")
    cartel(m, F, "squirt", L * .72 - .65, L * .72 + .65, 4.3, 5.5, .42)     # en la foto se lee de frente: placa paralela, separada del muro
    cartel(m, F, "martinis", L * .72 - .65, L * .72 + .65, 3.86, 4.27, .42)
    for b in (4.0, 5.3):
        m.barras(F.p(L * .72 + .5, b, 0), F.p(L * .72 + .5, b, .36), .04, HIERRO, NEGRO)
    cartel(m, F, "n327", L * .57 - .2, L * .57 + .2, 2.2, 2.45, -.27, grueso=0)
    for k, a in enumerate((L * .70, L * .76, L * .84)):
        cartel(m, F, ("cartel_a", "cartel_b", "cartel_a")[k], a - .2, a + .2, .68, .93, -.13, grueso=0)
    aire(m, F, L * .93, 2.95, -.15)
    resto(m, [1218], F, 13.5, col, 3, piso0=4.05)
    chimeneas(m, F, [(.6, -4.2), (L - .5, -4.2)], 16.4, col)


def casa_331():
    """1975 (BPL cf95qz95v): esquina con Prince, ventana triple verde sobre la tienda del toldo."""
    m = pz.malla("n331")
    F, L = frente((61.8, -485.7), (59.2, -489.1))
    col = "#9a5a40"
    triple = Hueco(L * .5, 4.45, L - 1.0, 2.3, prof=.12)
    hs = [Hueco(L * t, b, .9, h, prof=.13) for b, h in ((7.7, 2.0), (10.7, 1.85)) for t in (.28, .72)]
    m.muro(F, 0, L, 3.9, 14.2, [triple] + hs, LAD, col)
    m.ventana(F, triple, "fija", "#4f6350", cuerpos=(1, 1.3, 1), marco=.09)
    m.dintel(F, triple, .28, PINT, "#4f6350")
    ventanas(m, F, hs, marco="#4f6350", alf="#a58c74", din="#a58c74")
    cornisa_ladrillo(m, F, 0, L, 13.1, col, dientes=False)
    bajo_tienda(m, F, 0, L, 3.9, "#c8712f", puertas=[(L * .28, .9)], pilar=.15, zocalo="#8a5a34")
    m.toldo(F, .15, L - .15, 3.2, .9, .55, .06, color="#c0582a")
    cartel(m, F, "demarcos_faldon", .15, L - .15, 2.33, 2.62, .905, grueso=0)
    with m.en(0, 1):                                                 # borde ondulado
        n = 14
        w = (L - .3) / n
        for i in range(n):
            x = .15 + i * w + w / 2
            t = np.linspace(0, math.pi, 7)
            a, b = x - np.cos(t) * w / 2, 2.33 - np.sin(t) * .09
            for j in range(6):
                P = F.p([x, a[j], a[j + 1]], [2.33, b[j], b[j + 1]], .9)
                m.tri([P, P[::-1]], "c_lona", "#c0582a", marco=F)
    cartel(m, F, "demarcos", .1, L - .1, 3.45, 4.4, .14)
    bandera(m, F, "dairy", L - .12, 2.55, 3.15, .62, .2)
    with m.en(0, 1):                                                 # el cucurucho
        c = F.p(L - .12, 3.18, .5)
        m.torno(tuple(c), [(0, 0), (.13, .34)], PINT, "#c99a52", n=10)
        m.torno(tuple(F.p(L - .12, 3.52, .5)), [(.14, 0), (.12, .1), (.08, .2), (0, .3)], PINT, "#f2ead6", n=10)
    resto(m, [1217], F, 14.2, col, 3, piso0=3.9)


# ============================================================ 267-275: esquina sur con Richmond, Century Bank (8w331099m, ca. 1990)

def casa_267():
    m = pz.malla("n267_275")
    F, L = frente((-3.2, -568.3), (-11.7, -580.3))
    col = "#85594a"
    for marco_, largo, n in ((F, L, 6),):
        cols = [largo * (i + .5) / n for i in range(n)]
        hs = [Hueco(a, b, 1.0, h, flecha=.16, prof=.14) for b, h in ((5.0, 2.2), (8.15, 2.15), (11.2, 1.85)) for a in cols]
        m.muro(marco_, 0, largo, 4.3, 14.2, hs, LAD, col)
        for h in hs:
            m.ventana(marco_, h, "guillotina", "#4a4f4c", marco=.07)
            m.recercado(marco_, h, .17, .06, LISO, PIEDRA, "#bdb6a6", hasta_abajo=False)
            m.alfeizar(marco_, h, PIEDRA, "#bdb6a6", vuelo=.1, alto=.14)
        for b in (7.55, 10.65):
            m.caja(marco_, 0, largo, b, b + .14, 0, .05, PIEDRA, "#b3ac9c")
        m.cornisa(marco_, 0, largo, 13.75, CORNISA, .55, .75, PINT, "#d5d0c2", mensula=.45)
    # bajo de banco: columnas de hierro negras, lunas y entablamento de piedra
    vanos = [Hueco(L * (i + .5) / 6, .1, L / 6 - .28, 3.55, prof=.2) for i in range(6)]
    m.muro(F, 0, L, -1.5, 4.3, vanos, PINT, "#222025")
    for h in vanos:
        m.escaparate(F, h, "#222025", lunas=1, zocalo=.85, slot_zocalo=LAD, color_zocalo="#8d4a3c", montante=.75, cortina=("nada", 0))
        with m.en(0, 1):                                              # persianas verticales color ámbar (foto de ca. 1990)
            for x in np.arange(h.a - h.w / 2 + .1, h.a + h.w / 2 - .08, .12):
                m.plano(F, x, x + .085, 1.0, 2.82, -h.prof - .02, PINT, "#c08a3c")
    for i in range(7):
        x = min(max(L * i / 6, .14), L - .14)
        m.columna(F, x, 0, 3.75, .10, "toscano", PINT, "#1e1d22", c=.1)
    m.cornisa(F, 0, L, 3.75, IMPOSTA, .24, .55, PIEDRA, "#bdb8aa")
    cartel(m, F, "century", L * .66, L * .99, 2.98, 3.42, .1)
    bandera(m, F, "century", L * .58, 3.1, 3.45, 1.4, .25)
    resto(m, [1300], F, 14.5, col, 3, piso0=4.3)
    chimeneas(m, F, [(1.0, -5)], 14.4, col)


# ============================================================ 261-263: Di Carlo Furniture (q524rb095, 1975; 8w331099m)

def casa_263():
    m = pz.malla("n261_263")
    F, L = frente((-11.7, -580.3), (-17.5, -588.4))
    col = "#d9d2c0"
    cols = [L * t for t in (.2, .5, .8)]
    hs = [Hueco(a, b, 2.0, h, flecha=f, prof=.16) for b, h, f in ((4.55, 1.95, 0.0), (8.1, 2.45, .5)) for a in cols]
    m.muro(F, 0, L, 3.9, 12.4, hs, "c_ladrillo_crema", col)
    for h in hs:
        m.ventana(F, h, "guillotina", "#4c3a36", cuerpos=(1, 1), marco=.08)
        m.alfeizar(F, h, PIEDRA, "#d6cfbd")
        if h.flecha:
            m.recercado(F, h, .2, .06, LISO, PIEDRA, "#d6cfbd", hasta_abajo=False)
        else:
            m.dintel(F, h, .25, PIEDRA, "#d6cfbd")
    m.cornisa(F, 0, L, 11.55, CORNISA, .2, .35, PIEDRA, "#d6cfbd")
    with m.en(0, 1):
        m.caja(F, L * .5 - .5, L * .5 + .5, 11.9, 12.75, -.2, .08, PIEDRA, "#d6cfbd")
    bajo_tienda(m, F, 0, L, 3.9, "#3a342c", puertas=[(L * .82, .85)], zocalo="#57504a", pilar=.18)
    cartel(m, F, "dicarlo", .25, L - .25, 3.05, 3.9, .16)
    aire(m, F, L * .2 - .45, 4.6, -.1)
    m.toldo(F, .2, L * .7, 3.0, .85, .45, .26, color="#7c5a44")
    bandera(m, F, "dicarlo_v", L * .30, 4.2, 9.2, .98, .18)
    resto(m, [1383, 1379], F, 12.2, "#93503f", 2, piso0=3.9)


exec((AQUI / "mas.py").read_text(encoding="utf-8"))

for hacer in (casa_279, casa_287, casa_307, casa_315, casa_319, casa_325, casa_331, casa_267, casa_263) + NUEVAS:
    hacer()
import os
import shutil


def tapa_reves(m, pasadas=4):
    """Rayos desde fuera (la prueba de kit): la cara que se ve por el dorso se hace a dos caras, para que no salga como agujero."""
    for pasada in range(pasadas):
        trozos = [t for t in m.trozos if t[0] & 1]
        V = np.concatenate([t[2] for t in trozos])
        de = np.concatenate([np.full(len(t[2]), i) for i, t in enumerate(trozos)])
        k = np.concatenate([np.arange(len(t[2])) for t in trozos])
        ar = Arbol(V)
        lo, hi = V.min((0, 1)), V.max((0, 1))
        r = np.random.default_rng(1 + pasada % 2)
        D = r.normal(size=(12000 if pasada % 2 else 6000, 3))
        D[:, 2] = -np.abs(D[:, 2]) * .35
        D /= np.linalg.norm(D, axis=1, keepdims=True)
        A = lo + r.random((len(D), 3)) * (hi - lo)
        _, cara = ar.lanza(A - D * (np.linalg.norm(hi - lo) + 1), D, 1e4)
        mal = np.unique((-cara[(cara < -1) & (-cara - 2 < len(V))] - 2).astype(int))
        if not len(mal):
            return
        for i in np.unique(de[mal]):
            niv, slot, P, N, UV, C = trozos[i]
            j = k[mal][de[mal] == i]
            m.trozos.append((niv, slot, P[j][:, ::-1] - N[j][:, ::-1] * .004, -N[j][:, ::-1], UV[j][:, ::-1], C[j][:, ::-1]))


for m_ in pz.mallas:
    tapa_reves(m_)
pz.dir = AQUI / "_tmp"
solo = sys.argv[sys.argv.index("--solo") + 1].split(",") if "--solo" in sys.argv else None
if solo:
    pz.dir.mkdir(exist_ok=True)
    shutil.copy(AQUI / "instancias.json", pz.dir / "instancias.json")
pz.guardar(oclusion="--rapido" not in sys.argv, rayos=24, solo=solo)
for x in sorted(pz.dir.iterdir()):
    os.replace(x, AQUI / x.name)
pz.dir.rmdir()

HECHAS = [1302, 1304, 1306, 1212, 1215, 1216, 1218, 1217, 1300, 1383, 1379]
(R / "datos/exclusiones/hanover.json").write_text(json.dumps(HECHAS + HECHAS_V3), encoding="utf-8")
