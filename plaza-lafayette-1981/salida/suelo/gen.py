"""Mallas del suelo de 1981 (pieza «suelo»): python -X utf8 salida/suelo/gen.py

Fuera del cuadro central de 280 m, datos/suelo/poligonos.json (tools/suelo.py); dentro, los polígonos del suelo de la versión de Unreal
(solo lectura), sin solapes: cada punto es de un solo material. Todo apoya en tools/cota.py. Escribe en un temporal y cambia de golpe.
"""
import json
import shutil
import sys
import tempfile
from pathlib import Path

import numpy as np
import shapely
from PIL import Image, ImageDraw, ImageFilter
from shapely.geometry import box, shape
from shapely.ops import linemerge, unary_union

R = Path("D:/dev/plaza-lafayette-1981")
sys.path.insert(0, str(R / "blender"))
sys.path.insert(0, str(R / "tools"))
sys.path.insert(0, str(R / "salida" / "edificios"))
from cota import BORDILLO, llano  # noqa: E402
from geo import a_local  # noqa: E402
from kit import Pieza, _lin  # noqa: E402
import unreal  # noqa: E402

AQUI = Path(__file__).parent
PBR = Path("D:/dev/verrazano-1980_dl/pbr")
TMP = Path(tempfile.mkdtemp(prefix="suelo_"))
pz = Pieza("suelo")
pz.dir = TMP
(TMP / "tex").mkdir()


def srgb(lin):
    return np.where(lin <= .0031308, lin * 12.92, 1.055 * np.clip(lin, 0, 1) ** (1 / 2.4) - .055)


def ficha(ranura, color, lado, rugoso=None, normal=None, mapa_r=None):
    color.save(TMP / "tex" / f"{ranura}.png")
    media = [round(float(v), 4) for v in _lin(np.asarray(color, float) / 255).reshape(-1, 3).mean(0)]
    f = dict(tipo="opaco", color=f"tex/{ranura}.png", color_vertice=True, lado_m=lado, media=media, variacion=.2)
    for sufijo, im, clave in (("_n", normal, "normal"), ("_r", mapa_r, "rugosidad")):
        if im is not None:
            im.save(TMP / "tex" / f"{ranura}{sufijo}.png")
            f[clave] = f"tex/{ranura}{sufijo}.png"
    if rugoso is not None:
        f["rugosidad"] = rugoso
    return pz.material(ranura, **f)


def carga(origen, nombre):
    return Image.open(PBR / origen / f"{nombre}.jpg").convert("RGB").resize((1024, 1024), Image.LANCZOS)


def material(ranura, origen, lado, tono=(1, 1, 1)):
    a = np.clip(np.asarray(carga(origen, "color"), float) * tono, 0, 255).astype(np.uint8)
    return ficha(ranura, Image.fromarray(a), lado, normal=carga(origen, "normal"), mapa_r=carga(origen, "rugosidad"))


def cesped(ranura, lado, medio, contraste=.8):
    """Hierba de San Agustín: el dibujo de la textura con el color medio que se pide (lineal). Mate, sin reflejo del cielo a ras."""
    a = _lin(np.asarray(carga("Grass004", "color"), float) / 255)
    gris = a.mean(2, keepdims=True)
    k = 1 + (gris / gris.mean() - 1) * contraste
    return ficha(ranura, Image.fromarray((srgb(k * np.array(medio)) * 255).astype(np.uint8)), lado, rugoso=1.0)


def asfalto():
    """Asfalto de grano fino con grietas de 5 a 10 mm, casi todas selladas con brea (1024 px = 3 m)."""
    az = np.random.default_rng(5)
    N = 1024
    base = np.full((N, N), 104.0) + az.normal(0, 9, (N, N))
    baja = np.asarray(Image.fromarray(az.integers(0, 255, (24, 24)).astype(np.uint8)).resize((N, N), Image.BICUBIC), float)
    base += (baja - 127) * .06
    for _ in range(900):                                             # áridos claros
        x, y = az.integers(0, N - 3, 2)
        base[y:y + 2, x:x + 2] += az.uniform(14, 34)
    grietas = Image.new("L", (N, N), 0)
    d = ImageDraw.Draw(grietas)
    for _ in range(5):
        p = az.uniform(0, N, 2)
        g = az.uniform(0, 6.28)
        pts = [tuple(p)]
        for _ in range(int(az.integers(6, 16))):
            g += az.normal(0, .35)
            p = p + np.array((np.cos(g), np.sin(g))) * 28
            pts.append(tuple(p))
        d.line(pts, fill=int(az.integers(110, 210)), width=int(az.integers(2, 4)))
    base -= np.asarray(grietas.filter(ImageFilter.GaussianBlur(.7)), float) / 255 * 34
    a = np.clip(base[..., None] * np.array((1.0, .99, .96)), 0, 255).astype(np.uint8)
    return ficha("suelo_asfalto", Image.fromarray(a), 3.0, rugoso=.92)


def espiga():
    """Ladrillo rojo anaranjado en espiga (1024 px = 1,6 m; ladrillo de 20 x 10 cm)."""
    N, l = 1024, 64
    az = np.random.default_rng(3)
    base = np.array([[168, 82, 58], [150, 72, 52], [182, 96, 68], [138, 68, 56], [172, 104, 82]])
    celdas = N // l
    im = Image.new("RGB", (N, N), (126, 108, 96))
    d = ImageDraw.Draw(im)
    for i in range(celdas):
        for j in range(celdas):
            k = (i - j) % 4
            if k in (1, 3):
                continue
            w, h = (2, 1) if k == 0 else (1, 2)
            c = tuple(int(v) for v in base[az.integers(5)] * az.uniform(.9, 1.08))
            for ox in (-celdas, 0, celdas):
                for oy in (-celdas, 0, celdas):
                    d.rectangle(((i + ox) * l + 2, (j + oy) * l + 2, (i + ox + w) * l - 3, (j + oy + h) * l - 3), fill=c)
    a = np.clip(np.asarray(im, float) + az.normal(0, 8, (N, N, 1)), 0, 255).astype(np.uint8)
    return ficha("suelo_ladrillo", Image.fromarray(a), 1.6, rugoso=.85)


MAT = {
    "cesped": cesped("suelo_cesped", 2.0, (.105, .160, .034)),
    "tierra": material("suelo_tierra", "park_dirt", 2.5),
    "senda": material("suelo_senda", "Concrete034", 2.5, (1.04, 1.0, .93)),
    "hormigon": material("suelo_hormigon", "concrete_pavement_02", 3.0),
    "ladrillo": espiga(),
    "asfalto": asfalto(),
    "parterre": material("suelo_parterre", "park_dirt", 1.5, (.7, .65, .6)),
}
MAT["via"], MAT["edificio"] = MAT["asfalto"], MAT["hormigon"]
GRANITO = material("suelo_granito", "Granite005A", 1.5)
CARRIL = material("suelo_carril", "asphalt_02", 1.0, (2.2, 2.1, 2.0))
MATA = cesped("suelo_tapiz", 1.1, (.085, .135, .028), 1.0)

POL = {k: unary_union([shape(g) for g in v]) for k, v in json.load(open(R / "datos/suelo/poligonos.json")).items()}
PLANO = json.loads(Path("D:/dev/plaza-lafayette/datos/plano_plaza.json").read_text(encoding="utf-8"))
MONTICULOS = [(c["nombre"], c["x"], c["y"], c["radio"]) for c in PLANO["monticulos"]]
OSM = json.load(open(sys.argv[1] if len(sys.argv) > 1 else "D:/dev/plaza-lafayette-1981_dl/pilie/osm.json", encoding="utf-8"))["elements"]
VIAS = [shapely.LineString([a_local(q["lat"], q["lon"]) for q in e["geometry"]]).intersection(box(-420, -420, 420, 420))
        for e in OSM if e.get("tags", {}).get("railway") == "tram" and e.get("tags", {}).get("name") == "Saint Charles Streetcar"]

# ---------------------------------------------------------------- el cuadro central, de Unreal, sin solapes
DENTRO = box(-140, -140, 140, 140)
ESQUINAS = [(-40, 66), (66, 42.5), (41, -66), (-65.5, -41)]
# material de Unreal, del que manda al que queda debajo
CAPAS = ("losas", "paseo", "tierra", "cesped", "asfalto_claro", "granito_gris", "ladrillo_suelo", "hormigon")   # el hormigón es la losa de debajo
TRI = {}
for malla, mat, col, P, N, UV in unreal.lee(unreal.VIEJO / "estatico.glb"):
    if malla.startswith("suelo_") and not malla.startswith("suelo_calzada") and mat in CAPAS:
        cr = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])[:, 2]
        TRI[mat] = unary_union(shapely.polygons(P[cr > 1e-6][:, :, :2])).buffer(.03, join_style="mitre").buffer(-.03, join_style="mitre")

# la rampa blanca que cruza la acera en las esquinas es de hoy: ladrillo hasta el bordillo corrido
corners = unary_union([shapely.Point(p).buffer(9.0) for p in ESQUINAS])
if "paseo" in TRI:
    rampa = TRI["paseo"].intersection(corners)
    TRI["paseo"] = TRI["paseo"].difference(rampa)
    TRI["ladrillo_suelo"] = unary_union([TRI["ladrillo_suelo"], rampa])

trozo, visto = {}, shapely.Polygon()
for capa in CAPAS:
    if capa in TRI:
        trozo[capa] = TRI[capa].intersection(DENTRO).difference(visto)
        visto = unary_union([visto, TRI[capa]])
asfalto_dentro = DENTRO.difference(visto)

acera = trozo.get("ladrillo_suelo", shapely.Polygon())
# alcorque de tierra en cada tronco que cae en la acera
arboles = json.loads((R / "datos/arboles_1981.json").read_text(encoding="utf-8"))["arboles"]
pavimento = unary_union([acera, trozo.get("hormigon", shapely.Polygon())])
alcorques = unary_union([shapely.Point(a["x"], a["y"]).buffer(1.0) for a in arboles if pavimento.distance(shapely.Point(a["x"], a["y"])) < .4])
# bandas grises de ladrillo a sardinel que parten la acera en paños
G = np.radians(-13.6)
u, v = np.array((np.cos(G), np.sin(G))), np.array((-np.sin(G), np.cos(G)))
rayas = []
for k in np.arange(-200, 200, 3.2):
    rayas.append(shapely.LineString([u * k - v * 220, u * k + v * 220]).buffer(.11, cap_style="flat"))
for k in np.arange(-200, 200, 6.4):
    rayas.append(shapely.LineString([v * k - u * 220, v * k + u * 220]).buffer(.11, cap_style="flat"))
borde_interior = acera.buffer(-.25)
bandas = unary_union([unary_union(rayas).intersection(borde_interior), acera.difference(borde_interior)]).difference(alcorques)
lecho = unary_union([l.buffer(1.25, cap_style="flat") for l in VIAS]).intersection(asfalto_dentro.union(POL["asfalto"]).union(POL["via"]))

CENTRO = {"ladrillo": acera.difference(bandas).difference(alcorques), "banda": bandas.difference(alcorques),
          "hormigon": unary_union([trozo.get("hormigon", shapely.Polygon()), trozo.get("losas", shapely.Polygon())]).difference(alcorques),
          "granito": trozo.get("granito_gris", shapely.Polygon()).difference(alcorques), "asfalto_claro": trozo.get("asfalto_claro", shapely.Polygon()).difference(lecho),
          "senda": trozo.get("paseo", shapely.Polygon()), "tierra": unary_union([trozo.get("tierra", shapely.Polygon()), alcorques]),
          "cesped": trozo.get("cesped", shapely.Polygon()).difference(alcorques)}
# debajo de cada montículo no va nada más
redondeles = unary_union([shapely.Point(x, y).buffer(r - .12, 48) for _, x, y, r in MONTICULOS])
CENTRO = {k: g.difference(redondeles) for k, g in CENTRO.items()}
CENTRO["asfalto"] = asfalto_dentro.difference(lecho).difference(redondeles).difference(alcorques)

for k in list(POL):
    POL[k] = POL[k].difference(DENTRO)
POL["asfalto"] = POL["asfalto"].difference(lecho)
POL["via"] = POL["via"].difference(lecho)

# (ranura, color, ¿a cota de calzada?)
PINTA = {"ladrillo": (MAT["ladrillo"], None, False), "banda": (MAT["hormigon"], "#8a847c", False), "hormigon": (MAT["hormigon"], None, False),
         "granito": (GRANITO, None, False), "asfalto_claro": (MAT["asfalto"], None, True), "senda": (MAT["senda"], None, False),
         "tierra": (MAT["tierra"], None, False), "cesped": (MAT["cesped"], None, False), "asfalto": (MAT["asfalto"], None, True)}


def polis(g):
    return unary_union([p for p in shapely.get_parts(g) if p.geom_type in ("Polygon", "MultiPolygon") and p.area > 1e-3])


def triangulos(g, paso):
    """Triángulos (n,3,2) antihorarios de un polígono troceado con una rejilla de `paso` metros."""
    g = shapely.segmentize(g, paso)
    x0, y0, x1, y1 = g.bounds
    cajas = np.array([box(x, y, x + paso, y + paso) for x in np.arange(np.floor(x0 / paso) * paso, x1, paso)
                      for y in np.arange(np.floor(y0 / paso) * paso, y1, paso)])
    shapely.prepare(g)
    dentro = shapely.contains(g, cajas)
    res = []
    q = shapely.get_coordinates(cajas[dentro]).reshape(-1, 5, 2)
    if len(q):
        res += [q[:, [0, 1, 2]], q[:, [0, 2, 3]]]
    borde = cajas[~dentro & shapely.intersects(g, cajas)]
    trozos = shapely.get_parts(shapely.intersection(g, borde))
    trozos = shapely.get_parts(trozos)
    trozos = trozos[(shapely.get_type_id(trozos) == 3) & (shapely.area(trozos) > 1e-4)]
    if len(trozos):
        tri = shapely.get_parts(shapely.constrained_delaunay_triangles(trozos))
        res.append(shapely.get_coordinates(tri).reshape(-1, 4, 2)[:, :3])
    if not res:
        return np.zeros((0, 3, 2))
    t = np.concatenate(res)
    a, b = t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]
    giro = a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0] < 0
    t[giro] = t[giro][:, ::-1]
    return t


def pon(m, t, slot, calzada, sube=0.0, color=None):
    q = t.reshape(-1, 2)
    if len(q):
        z = llano(q[:, 0], q[:, 1]) - (BORDILLO if calzada else 0) + sube
        m.tri(np.column_stack((q, z)).reshape(-1, 3, 3), slot, color)


# manzanas de 140 m; cerca de la plaza la rejilla es de 2, 4 y 8 m; lejos, de 6, 12 y 24 m
LADO = 140
for cx in range(-420, 420, LADO):
    for cy in range(-420, 420, LADO):
        cuadro = box(cx, cy, cx + LADO, cy + LADO)
        cerca = abs(cx + LADO / 2) <= 140 and abs(cy + LADO / 2) <= 140
        pasos = (2, 4, 7) if cerca else (5, 10, 20)
        m = pz.malla(f"suelo_{(cx + 420) // LADO}_{(cy + 420) // LADO}", colision="compleja", sombra=False)
        lista = [(g, MAT[t], t in ("asfalto", "via"), 0.0, None) for t, g in POL.items()]
        lista += [(g, PINTA[t][0], PINTA[t][2], 0.0, PINTA[t][1]) for t, g in CENTRO.items()]
        lista.append((lecho, MAT["hormigon"], True, .002, "#c9c3b4"))             # los raíles van en su calzada de hormigón
        for g, slot, calzada, sube, color in lista:
            g = polis(g.intersection(cuadro))
            if g.is_empty:
                continue
            for nivel, paso in enumerate(pasos):
                with m.en(nivel):
                    pon(m, triangulos(g, paso), slot, calzada, sube, color)

# bordillo corrido: el canto de la calzada contra todo lo demás
calzada = unary_union([POL["asfalto"], POL["via"], CENTRO["asfalto"], CENTRO["asfalto_claro"], lecho]).buffer(.03, join_style="mitre").buffer(-.03, join_style="mitre")
borde = calzada.boundary.difference(box(-420, -420, 420, 420).exterior.buffer(.1))
m = pz.malla("suelo_bordillos", sombra=False)
for nivel, (tramo, tol) in enumerate(((2.0, .02), (6.0, .08), (15.0, .3))):
    with m.en(nivel):
        for linea in shapely.get_parts(linemerge(borde)):
            p = np.asarray(shapely.segmentize(linea.simplify(tol), tramo).coords)
            if len(p) < 2 or linea.length < 1.5:
                continue
            for a, b in zip(p[:-1], p[1:]):
                d = (b - a) / (np.linalg.norm(b - a) + 1e-9)
                n = np.array((-d[1], d[0]))
                if not calzada.contains(shapely.Point((a + b) / 2 + n * .08)):
                    n = -n                                    # n mira hacia la calzada
                za, zb = llano(a[0], a[1]), llano(b[0], b[1])
                cara = np.array([(*a, za - BORDILLO), (*b, zb - BORDILLO), (*b, zb + .012), (*a, za + .012)])
                tapa = np.array([(*a, za + .012), (*b, zb + .012), (*(b - n * .18), zb + .012), (*(a - n * .18), za + .012)])
                for q, hacia in ((cara, np.array((*n, 0))), (tapa, np.array((0, 0, 1)))):
                    t = q[[[0, 1, 2], [0, 2, 3]]]
                    if np.cross(t[0, 1] - t[0, 0], t[0, 2] - t[0, 0]) @ hacia < 0:
                        t = t[:, ::-1]
                    m.tri(t, GRANITO)

# carriles del tranvía de St. Charles (ancho de vía 1,588 m)
m = pz.malla("suelo_carriles", sombra=False)
for eje in VIAS:
    for parte_ in shapely.get_parts(eje):
        if parte_.length < 1:
            continue
        for lado in (-.794, .794):
            riel = shapely.segmentize(parte_.offset_curve(lado), 2.0).buffer(.035, cap_style="flat", join_style="mitre")
            for p in shapely.get_parts(riel):
                pon(m, triangulos(p, 50), CARRIL, True, .008)

# montículos: el propio terreno (el USGS ya lo trae), 2 cm bajo la base del pedestal en el centro y contenido por su bordillo, que asoma 30 cm
azar = np.random.default_rng(1968)
m = pz.malla("suelo_monticulos")
for nombre, cx, cy, Rm in MONTICULOS:
    an = np.linspace(0, 2 * np.pi, 97)
    radios = np.linspace(0, Rm - .2, 21)
    r0 = min(2.6, Rm * .55)

    def pt(r, a):
        x, y = cx + r * np.cos(a), cy + r * np.sin(a)
        t = np.clip((r - r0) / (Rm - .2 - r0), 0, 1)
        return (x, y, min(float(llano(x, y)), float(llano(cx, cy))) - .02 + .26 * t * t * (3 - 2 * t))
    for ra, rb in zip(radios[:-1], radios[1:]):
        for a0, a1 in zip(an[:-1], an[1:]):
            q = [pt(ra, a0), pt(rb, a0), pt(rb, a1), pt(ra, a1)]
            m.tri(np.array([[q[0], q[1], q[2]], [q[0], q[2], q[3]]]), MATA)
    continuo = "mcdonogh" in nombre.lower()
    nivel_ = float(np.median(llano(cx + Rm * np.cos(an), cy + Rm * np.sin(an)))) + .30
    a = 0.0
    while a < 2 * np.pi - .002:
        paso = min((.9 if continuo else azar.uniform(.42, .75)) / Rm, 2 * np.pi - a)
        junta = 0.0006 if continuo else .006
        alto, fuera, dentro = azar.uniform(.27, .33), Rm + (.06 if continuo else azar.uniform(.02, .1)), Rm - (.26 if continuo else azar.uniform(.22, .3))
        q = [(cx + r * np.cos(b), cy + r * np.sin(b)) for r, b in ((dentro, a + junta), (fuera, a + junta), (fuera, a + paso - junta), (dentro, a + paso - junta))]
        z = float(llano(cx + Rm * np.cos(a + paso / 2), cy + Rm * np.sin(a + paso / 2)))
        if continuo:                                                             # sillería de granito corrida y a nivel
            m.prisma(q, z - .2, nivel_, "c_granito_claro", "#a9a7a2")
        else:
            m.prisma(q, z - .2, z + alto, "c_arenisca", ["#a39c8c", "#948e80", "#ada696"][azar.integers(3)])
        a += paso

pz.guardar(oclusion=False)


def hierba_al_plano():
    """datos/suelo/tipos.npz al día en el cuadro central (lo leen tools/hierba.py y tools/cota.py)."""
    import cv2
    ruta = R / "datos/suelo/tipos.npz"
    orig = ruta.with_name("tipos_antes_del_traspaso.npz")
    d = dict(np.load(orig if orig.exists() else ruta))
    nombres = [str(v_) for v_ in d["nombres"]]
    x0, y1, res = float(d["x0"]), float(d["y1"]), float(d["res"])
    t = d["t"].copy()

    def pix(q):
        q = np.asarray(q, float)
        return np.round(np.stack([(q[..., 0] - x0) / res - .5, (y1 - q[..., 1]) / res - .5], -1) * 16).astype(np.int32)
    i0, i1, j0, j1 = int((y1 - 140) / res), int((y1 + 140) / res), int((-140 - x0) / res), int((140 - x0) / res)
    t[i0:i1, j0:j1] = nombres.index("asfalto")
    tipo = {"ladrillo": "ladrillo", "banda": "ladrillo", "hormigon": "hormigon", "granito": "hormigon", "senda": "senda", "tierra": "tierra", "cesped": "cesped"}
    for capa, g in CENTRO.items():
        if capa in tipo:
            n = nombres.index(tipo[capa] if tipo[capa] in nombres else "hormigon")
            for p in shapely.get_parts(shapely.constrained_delaunay_triangles(polis(g))):
                cv2.fillConvexPoly(t, pix(shapely.get_coordinates(p)[:3]), n, 8, 4)
    for _, x, y, r in MONTICULOS:                                    # en los montículos no crecen las briznas del césped llano
        cv2.circle(t, tuple(int(v_) for v_ in pix((x, y))), int((r + .2) / res * 16), nombres.index("tierra"), -1, 8, 4)
    t[d["t"] == nombres.index("via")] = nombres.index("via")
    d["t"] = t
    np.savez_compressed(ruta, **d)


hierba_al_plano()

# cambio de golpe
(TMP / "tex").rename(TMP / "tex_nuevo")
(AQUI / "tex").mkdir(exist_ok=True)
for f in (TMP / "tex_nuevo").iterdir():
    shutil.copy(f, AQUI / "tex" / f.name)
for f in TMP.iterdir():
    if f.is_file():
        shutil.move(str(f), AQUI / f.name)
shutil.rmtree(TMP, ignore_errors=True)
(AQUI / "ESTADO.txt").write_text("v7\n", encoding="utf-8")
print("suelo v7 escrito")
