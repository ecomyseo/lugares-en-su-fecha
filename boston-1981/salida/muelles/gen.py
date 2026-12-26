"""Edificios y muelles de la pieza «muelles», como en 1981. python -X utf8 salida/muelles/gen.py

Huellas y alturas: datos/edificios.json. Fachadas genéricas según época (supuestas); con foto: central eléctrica de Lincoln Wharf y su
carbonera (1975 y 1986), cobertizo de Bay State Lobster en Battery Wharf (1987), base de la Guardia Costera y barco de bomberos (1975).
"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from shapely.geometry import LineString, Point, Polygon
from shapely.strtree import STRtree

sys.path.insert(0, "D:/dev/boston-1981/blender")
sys.path.insert(0, "D:/dev/boston-1981/tools")
from kit import *  # noqa: E402,F403
from cota import cota  # noqa: E402
import geo  # noqa: E402

if not hasattr(geo, "area"):
    geo.area = lambda p: .5 * float(np.sum(p[:, 0] * np.roll(p[:, 1], -1) - np.roll(p[:, 0], -1) * p[:, 1]))
if not hasattr(geo, "terreno"):
    geo.terreno = lambda: cota

AQUI = Path(__file__).resolve().parent
RAIZ_ = AQUI.parents[1]
(AQUI / "tex").mkdir(exist_ok=True)
pz = Pieza("muelles")
E = json.loads((RAIZ_ / "datos/edificios.json").read_text(encoding="utf-8"))
E = E if isinstance(E, list) else E["edificios"]


def exclusiones():
    """Ids que otra pieza hace a medida: todas las listas de datos/exclusiones/*.json (como en salida/barrio)."""
    fuera = set()

    def saca(x):
        if isinstance(x, dict):
            x = [x["id"]] if "id" in x else list(x.values())
        if isinstance(x, list):
            for y in x:
                saca(y)
        elif isinstance(x, int) or (isinstance(x, str) and x.isdigit()):
            fuera.add(int(x))
    for f in sorted((RAIZ_ / "datos" / "exclusiones").glob("*.json")):
        saca(json.loads(f.read_text(encoding="utf-8")))
    return fuera


FUERA = exclusiones() | {657, 306, 328, 329, 330}
NO_ESTABAN = {295, 297, 298, 299, 300, 301, 302, 303, 306, 328, 329, 330, 331}  # el bloque curvo: no sale en la aérea de c. 1976
E = [e for e in E if e.get("pieza") == "muelles" and e.get("existia_1981") is not False and e["id"] not in FUERA]
mallas = {}


def malla(nombre):
    if nombre not in mallas:
        mallas[nombre] = pz.malla(nombre)
    return mallas[nombre]


def antihorario(p):
    q = np.asarray(p, float)
    if np.allclose(q[0], q[-1]):
        q = q[:-1]
    return q if geo.area(q) > 0 else q[::-1]


def techo(m, p, z, color="#4c4a47"):
    m.tri([[[*p[i], z] for i in t] for t in triangular(p)], "c_cubierta", color)


TODAS = [Polygon(e["p"]).buffer(0) for e in json.loads((RAIZ_ / "datos/edificios.json").read_text(encoding="utf-8")) if e.get("existia_1981") is not False and e["id"] not in NO_ESTABAN]
ARBOL = STRtree(TODAS)


def pegada(f, L, b, alto, propio):
    """La fachada da contra otra casa igual de alta o más: no se ve."""
    q = Point(*f.p(L / 2, 1.0, .6)[:2])
    return any(TODAS[i].contains(q) and not TODAS[i].contains(propio) and ALTOS[i] >= b + alto - 1.5 for i in ARBOL.query(q))


ALTOS = [e["z_suelo"] + e["alto"] for e in json.loads((RAIZ_ / "datos/edificios.json").read_text(encoding="utf-8")) if e.get("existia_1981") is not False and e["id"] not in NO_ESTABAN]


def ventana_ligera(m, f, h, color):
    """Guillotina de lejos cercano: aro, travesaño y luna; a los niveles lejanos, solo la luna."""
    a0, a1, b0, b1, z = h.a - h.w / 2, h.a + h.w / 2, h.b, h.b + h.h, -h.prof
    caja, cort = (a0, a1, b0, b1), m.cortina()
    with m.en(0):                       # carpintería en un solo paño detrás de la luna, y el travesaño
        m.cuad([f.p([a0, a1, a1, a0], [b0, b0, b1, b1], z - .05)], "c_pintura", color, marco=f)
        m.cristal(f, a0 + .07, a1 - .07, b0 + .07, b1 - .07, z - .035, caja, "c_ventana", cort)
        ym = (b0 + b1) / 2
        m.cuad([f.p([a0 + .07, a1 - .07, a1 - .07, a0 + .07], [ym - .035, ym - .035, ym + .035, ym + .035], z - .02)], "c_pintura", color, marco=f)
    with m.en(1, 2):
        m.cristal(f, a0, a1, b0, b1, -.06, caja, "c_ventana", cort)


def edificio(m, p, b, alto, plantas, slot, color, azar, tienda=False, arcos=False):
    p = antihorario(p)
    paso = alto / plantas
    for f, L in marcos_de(p, b):
        huecos = []
        oculta = pegada(f, L, b, alto, Polygon(p).representative_point())
        if L > 2.6 and not oculta:
            n = max(1, int((L - .8) / 2.6))
            for k in range(plantas):
                for i in range(n):
                    a = (L - n * 2.6) / 2 + i * 2.6 + .75
                    if k == 0 and tienda and i % 4 == 1:
                        huecos.append(Hueco(a, .05, 1.1, min(2.6, paso - .4)))
                    else:
                        huecos.append(Hueco(a, k * paso + .95, 1.1, min(1.85 if not arcos else 2.3, paso - 1.25)))
        m.muro(f, 0, L, -1.2, alto, huecos, slot, color, orla=0)
        for h in huecos:
            if h.b < .5:
                m.puerta(f, h, 1, "#3d342b")
            else:
                ventana_ligera(m, f, h, "#d9d3c4" if azar.random() < .6 else "#33413a")
                with m.en(0):
                    x0, x1 = h.a - h.w / 2 - .08, h.a + h.w / 2 + .08
                    m.cuad([f.p([x0, x1, x1, x0], [h.b - .12, h.b - .12, h.b, h.b], .05)], "c_piedra", "#c3bcae", marco=f)
                    m.cuad([f.p([x0, x1, x1, x0], [h.b, h.b, h.b, h.b], [.05, .05, -.1, -.1])], "c_piedra", "#c3bcae", marco=f)
                    m.cuad([f.p([x0, x1, x1, x0], [h.b + h.h, h.b + h.h, h.b + h.h + .2, h.b + h.h + .2], .05)], "c_piedra", "#bdb6a8", marco=f)
        if L > 1 and not oculta:
            m.caja(f, -.1, L + .1, alto - .05, alto + .32, -.25, .16, "c_piedra", "#b9b1a2", sin="")
            with m.en(0):
                m.caja(f, 0, L, paso - .1, paso + .08, 0, .06, "c_piedra", "#aaa396")
    techo(m, p, b + alto + .05)


def base(p):
    return min(float(cota(x, y)) for x, y in p) if p is not None else 0.0


for e in E:
    p = antihorario(e["p"])
    azar = np.random.default_rng(int(e["id"]))
    c = Polygon(p).centroid
    m = malla(f"manzana_{int((c.y + 900) // 180)}_{int((c.x + 700) // 250)}")
    b = max(base(p), 1.6)
    ano = e.get("ano") or 1900
    alto = float(e["alto"])
    plantas = max(1, round(alto / 3.4))                              # la altura es del láser: manda sobre las plantas de tasación
    if e["id"] == 287:                                               # pista de hielo Steriti: nave sin apenas huecos
        for f, L in marcos_de(p, b):
            puertas = [Hueco(L / 2 - 1.5, .05, 3.0, 2.6)] if L > 30 else []
            m.muro(f, 0, L, -1, 8.5, puertas, "c_ladrillo_rojo", "#9a5a45")
            for h in puertas:
                m.puerta(f, h, 2, "#24405a")
            m.caja(f, -.1, L + .1, 8.5, 9.0, -.2, .12, "c_hormigon", "#c4c0b6", sin="")
            with m.en(0, 1):
                for a in np.arange(3, L - 2, 6):
                    m.caja(f, a, a + .45, -1, 8.5, 0, .14, "c_ladrillo_rojo", "#8b4f3d")
        techo(m, p, b + 8.7, "#8d8b86")
        continue
    if alto < 3:
        alto = 3.6
    if ano < 1870:
        edificio(m, p, b, max(alto, plantas * 3.3), max(plantas, 1), "c_granito", "#a39a8c", azar, tienda=alto > 6)
    elif ano >= 1945:
        edificio(m, p, b, alto, plantas, "c_hormigon", "#b4ada0", azar)
    else:
        color = ["#9c5540", "#8a4b3a", "#a5654a", "#96604c"][int(azar.integers(4))]
        edificio(m, p, b, alto, plantas, "c_ladrillo_rojo", color, azar, tienda=plantas >= 3)

# ------------------------------------------------------------ carbonera sobre pilotes (fotos de 1975 y 1986): delante de la parte norte del hastial; medidas a ojo
m = pz.malla("carbonera")
f = Marco.entre((378, -268), (378, -232), 2.6)
L, F = 36.0, 13.0
for a in np.arange(0, L + .1, 3.8):
    for c_ in (0, -F / 2, -F):
        m.caja(f, a - .22, a + .22, -6.5, 5.5, c_ - .22, c_ + .22, "c_madera", "#4a3b31", sin="abajo")
    with m.en(0, 1):
        for c_ in (.1, -F - .1):
            if a + 3.8 <= L:
                m.barras([f.p(a, .2, c_), f.p(a + 3.8, .2, c_)], [f.p(a + 3.8, 5.2, c_), f.p(a, 5.2, c_)], .18, "c_madera", "#43352c")
for g, l in ((f, L), (f.mueve(L, 0, 0, -90), F), (f.mueve(L, 0, -F, 180), L), (f.mueve(0, 0, -F, 90), F)):
    pass
q = [f.p(a, 0, c_)[:2] for a, c_ in ((0, 0), (L, 0), (L, -F), (0, -F))]
q = antihorario(q)
for g, l in marcos_de(q, 8.1):
    m.muro(g, 0, l, 0, 13.5, [], "c_madera_tabla", "#6d4c3c")
    for h in (0, 3.4, 6.8, 10.2, 13.4):
        m.caja(g, -.15, l + .15, h, h + .28, 0, .22, "c_madera", "#4a3b31", sin="")
    with m.en(0, 1):
        for a in np.arange(.2, l, 1.9):
            m.caja(g, a, a + .18, 0, 13.5, 0, .14, "c_madera", "#51402f")
techo(m, q, 21.65)

# ------------------------------------------------------------ Battery Wharf: cobertizo de Bay State Lobster (foto de 1987)
pz.material("muelles_rotulo", tipo="opaco", color="tex/muelles_rotulo.png", color_vertice=True, lado_m=1.0, media=[1, 1, 1])
im = Image.new("RGB", (1024, 128), (216, 214, 204))
d = ImageDraw.Draw(im)
fu = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", 92)
t = "BAY STATE LOBSTER CO"
d.text(((1024 - d.textlength(t, font=fu)) / 2, 10), t, font=fu, fill=(44, 46, 52))
im.save(AQUI / "tex/muelles_rotulo.png")
m = pz.malla("bay_state")
a0, a1 = np.array([318.0, -150.0]), np.array([388.0, -96.0])
u = (a1 - a0) / np.linalg.norm(a1 - a0)
n = np.array([-u[1], u[0]])
q = antihorario([a0, a1, a1 + n * 12, a0 + n * 12])
edificio(m, q, 2.65, 7.4, 2, "c_pintura_vieja", "#d8d6cc", np.random.default_rng(3))
for g, l in marcos_de(q, 2.65):
    if l > 40:
        m.plano(g, l / 2 - 14, l / 2 + 14, 3.45, 6.95 - .0, .09, "muelles_rotulo", UV=[[[0, 1], [1, 1], [1, 0], [0, 0]]])

# ------------------------------------------------------------ pilotes y tarimas de los muelles de hoy (situación), sin pantalanes
m = pz.malla("pilotes")
osm = json.loads((RAIZ_ / "datos/base/osm_hoy.json").read_text(encoding="utf-8"))["elements"]
for x in osm:
    t = x.get("tags", {})
    if t.get("man_made") != "pier" or t.get("floating") == "yes" or "geometry" not in x:
        continue
    q = np.array([geo.a_local(v["lat"], v["lon"]) for v in x["geometry"]], float)
    if not (-260 < q[:, 0].mean() < 520 and -820 < q[:, 1].mean() < 140) or not np.allclose(q[0], q[-1]) or Polygon(q).area < 150:
        continue
    L = LineString(q)
    P = np.array([L.interpolate(s).coords[0] for s in np.arange(0, L.length, 2.6)])
    A = np.array([[a, b_, -4.0] for a, b_ in P])
    B = np.array([[a, b_, 2.45] for a, b_ in P])
    with m.en(0, 1):
        m.barras(A, B, .34, "c_madera", "#43382e", lados=6)
    with m.en(2):
        m.barras(A[::3], B[::3], .5, "c_madera", "#43382e")
    for v, w in zip(q, q[1:]):
        if np.linalg.norm(w - v) > .5:
            g = Marco.entre(v, w, 2.25)
            m.caja(g, 0, float(np.linalg.norm(w - v)), 0, .4, -.25, .25, "c_madera", "#55463a", sin="")


# ------------------------------------------------------------ barcos: guardacostas y el de bomberos (fotos de 1975)
def barco(m, centro, rumbo, eslora, manga, casco, super_, franja=True, mastil=True):
    u = np.array([np.cos(np.radians(rumbo)), np.sin(np.radians(rumbo)), 0])
    v = np.array([-u[1], u[0], 0])
    c = np.array([*centro, -.09])
    S = np.linspace(-.5, .5, 17)
    ancho = np.interp(S, [-.5, -.42, -.2, .15, .35, .45, .5], [.34, .45, .5, .5, .34, .15, .01]) * manga
    borda = np.interp(S, [-.5, -.1, .2, .5], [2.2, 2.3, 2.8, 4.0]) * eslora / 45
    anillo = [np.array([c + u * s * eslora + v * w * k + [0, 0, h] for k, h in ((1, b), (.96, .5), (.6, -.8), (-.6, -.8), (-.96, .5), (-1, b))]) for s, w, b in zip(S, ancho, borda)]
    for A, B in zip(anillo, anillo[1:]):
        for i in range(5):
            m.cuad([[A[i], B[i], B[i + 1], A[i + 1]]], "c_pintura", casco)
        m.cuad([[A[5], B[5], B[0], A[0]]], "c_pintura", "#6f7472")
    m.cuad([[anillo[0][i] for i in (1, 4, 5, 0)]], "c_pintura", casco)
    g = Marco.entre((c - u * eslora * .18 + v * -manga * .32)[:2], (c + u * eslora * .2 + v * -manga * .32)[:2], 2.2 * eslora / 45 - .09)
    largo, fondo = eslora * .38, manga * .64
    for a0, a1, b0, b1, r in ((0, largo, 0, 2.6, 0), (largo * .35, largo * .85, 2.6, 4.9, .5)):
        m.caja(g, a0, a1, b0, b1, -fondo + r, -r, "c_pintura", super_, sin="abajo")
        for a in np.arange(a0 + .5, a1 - .9, 1.5):
            for c_, s in ((-r, .03), (-fondo + r, -.03)):
                m.caja(g, a, a + .7, b0 + 1.2, b0 + 1.9, min(c_, c_ + s), max(c_, c_ + s), "c_negro", "#1b2126", sin="")
    m.torno(tuple((c - u * eslora * .04 + [0, 0, 2.2 * eslora / 45 + 4.8])), [(1.1, 0), (.95, 3), (0, 3)], "c_pintura", casco if casco != "#e6e6e2" else "#c9452a", n=14)
    if mastil:
        q = c + u * eslora * .06 + [0, 0, 2.2 * eslora / 45 + 4.9]
        m.barras([q], [q + [0, 0, eslora * .24]], .3, "c_pintura", "#d8d8d4", lados=8)
        for h in (.1, .17):
            m.barras([q + [0, 0, eslora * h] - v * 2.2], [q + [0, 0, eslora * h] + v * 2.2], .12, "c_pintura", "#d8d8d4")
    if franja:
        for lado in (1, -1):
            for i, j in ((11, 12), (12, 13)):
                A, B = anillo[i], anillo[j]
                col = "#c9452a" if i == 11 else "#1f3d6e"
                k = 0 if lado > 0 else 5
                Q = [A[k] + v * lado * .03 - [0, 0, 1.6], B[k] + v * lado * .03 - [0, 0, 1.6], B[k] + v * lado * .03, A[k] + v * lado * .03]
                m.cuad([Q if lado < 0 else Q[::-1]], "c_pintura", col)


m = pz.malla("guardacostas")
barco(m, (232, 22), 56, 64, 11, "#e6e6e2", "#dddeda")
barco(m, (255, 8), 56, 29, 7, "#e6e6e2", "#dddeda")
barco(m, (283, -18), 56, 33, 8, "#22262a", "#dddeda", franja=False)
m = pz.malla("bombero")
barco(m, (338, -55), 38, 23, 6.5, "#a82c20", "#b9372a", franja=False)

# se escribe aparte y se cambia al final: el montaje no ve la pieza a medias
pz.dir = AQUI / "_tmp"
pz.guardar(rayos=8)
for viejo in AQUI.glob("*.glb"):
    if not (pz.dir / viejo.name).exists():
        viejo.unlink()
for nuevo in pz.dir.iterdir():
    if nuevo.is_file():
        nuevo.replace(AQUI / nuevo.name)
pz.dir.rmdir()
(AQUI / "ESTADO.txt").write_text("v4\n", encoding="utf-8")
