"""Lo que se ve desde el campo al otro lado del agua: muelles de Charlestown, dique seco 1, edificios del Navy Yard y de la ladera, grúas, USS Cassin Young y el monumento de Bunker Hill.

    python -X utf8 salida/astillero/gen.py

Huellas: OpenStreetMap de hoy (solo para situar), guardadas en datos/huellas.json; se quitan los edificios posteriores a 1981 que se conocen.
"""
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, "D:/dev/boston-1981/blender")
sys.path.insert(0, "D:/dev/boston-1981/tools")
from kit import *                      # noqa: E402,F403
from cota import cota, agua            # noqa: E402

AQUI = Path(__file__).parent
osm = json.loads((AQUI / "datos" / "huellas.json").read_text(encoding="utf-8"))["elements"]
pz = Pieza("astillero")
NIVEL = agua("puerto")
POSTERIOR = ("Flagship", "Nautica", "Residence Inn", "Courageous", "Marina", "Restaurant", "Spaulding", "Marriott", "Parking", "Anchorage", "Harborview")


def xy(e):
    p = np.array([geo.a_local(q["lat"], q["lon"]) for q in e["geometry"]], float)
    return p[:-1] if len(p) > 2 and np.allclose(p[0], p[-1]) else p


def area(p):
    return float(np.sum(p[:, 0] * np.roll(p[:, 1], -1) - np.roll(p[:, 0], -1) * p[:, 1])) / 2


geo.area = area                                                        # kit.triangular lo pide y tools/geo.py de Boston no lo trae


def tapa(m, p, z, slot, color):
    if area(p) < 0:
        p = p[::-1]
    t = np.array(triangular(p))
    if len(t):
        V = np.column_stack([p, np.full(len(p), z)])
        m.malla_suelta(V, t, slot, color, suave=0)


# ------------------------------------------------------------------ muelles 1 a 6 y 8 (tablazón a la cota del terreno, pilotes y defensas)
MUELLES = {605950516, 605950517, 605950518, 605950519, 605950520, 605851345, 605946523}
m = pz.malla("astillero_muelles")
for e in json.loads((AQUI / "datos" / "muelles.json").read_text(encoding="utf-8"))["elements"]:
    if e["id"] not in MUELLES:
        continue
    p = xy(e)
    if area(p) < 0:
        p = p[::-1]
    tapa(m, p, 2.86, "c_hormigon", "#8f8b82")
    for a, b in zip(p, np.roll(p, -1, 0)):
        l = float(np.hypot(*(b - a)))
        if l < 1:
            continue
        f = Marco.entre(a, b, 0.0)
        m.caja(f, 0, l, 2.0, 2.9, -.5, .15, "c_granito", "#8d877c", sin="")
        for s in np.arange(.8, l, 2.6):
            q = a + (b - a) * s / l
            m.barras([(q[0], q[1], -3.0)], [(q[0], q[1], 2.1)], .42, "c_madera_tabla", "#3b332a", lados=6)
        m.caja(f, 0, l, .7, 1.0, -.05, .3, "c_madera_tabla", "#40362b", sin="")

# ------------------------------------------------------------------ dique seco 1 (1833): coronación y gradas de granito, barco-puerta
dique = next(xy(e) for e in osm if e["id"] == 226524669)
if area(dique) < 0:
    dique = dique[::-1]
m = pz.malla("astillero_dique")
for a, b in zip(dique, np.roll(dique, -1, 0)):
    l = float(np.hypot(*(b - a)))
    if l < .5:
        continue
    f = Marco.entre(a, b, 0.0)
    for k in range(4):
        m.caja(f, 0, l, -1.0, 2.95 - k * .75, -.9 * (k + 1), -.9 * k, "c_granito", "#9b958a", sin="")
    for s in np.arange(.5, l, 2.0):
        q = a + (b - a) * s / l
        m.barras([(q[0], q[1], 2.95)], [(q[0], q[1], 4.0)], .07, "c_hierro", "#222222")
    m.barras([(a[0], a[1], 4.0)], [(b[0], b[1], 4.0)], .06, "c_hierro", "#222222")


# ------------------------------------------------------------------ edificios
def semilla(e):
    return np.random.default_rng(e["id"] % 2 ** 32)


casas = {}
hechos = 0
# dentro de la caja del mapa manda datos/edificios.json (Mercator: huella, suelo, altura y año); fuera de ella, la ladera de OpenStreetMap
base = [e for e in json.loads((RAIZ / "datos" / "edificios.json").read_text(encoding="utf-8")) if e.get("pieza") == "astillero"]
oficiales = [dict(id=e["id"], xy=np.array(e["p"], float), alto=e.get("alto"), suelo=e.get("z_suelo"), tags={"building": "yes", "name": e.get("nombre") or ""}, geometry=True)
             for e in base if e.get("existia_1981") is not False]
for e in oficiales + [o for o in osm if "geometry" in o]:
    t = e.get("tags", {})
    if "building" not in t or "geometry" not in e or e["id"] in (226524669, 212124093):
        continue
    nombre = t.get("name", "")
    p = e["xy"] if "xy" in e else xy(e)
    if "xy" not in e and len(p) and -620 < p[:, 0].mean() < 620 and p[:, 1].mean() < 800:
        continue
    if len(p) < 3 or any(k in nombre for k in POSTERIOR) or t.get("building") in ("ship", "roof", "hotel", "parking", "garage"):
        continue
    c = p.mean(0)
    if c[1] < 330 or cota(*c) < .5:                                    # al sur del canal es el North End; en el agua, pisos de muelle posteriores
        continue
    if area(p) < 0:
        p = p[::-1]
    if c[0] < -230 and c[1] < 500 and "Hoosac" not in nombre:           # City Square: en 1981, rampas de autopista; lo que hay hoy es posterior
        continue
    r = np.random.default_rng(int(abs(c[0] * 131 + c[1] * 7919)))
    navy = c[0] > -330 and c[1] < 1000
    try:
        niveles = float(t.get("building:levels", 0))
    except ValueError:
        niveles = 0
    alto = niveles * (4.0 if navy else 3.1) if niveles else (11.0 if navy else 8.5 + r.integers(0, 2) * 2.0)
    alto = min(alto, 24.0)
    z = float(np.min(cota(p[:, 0], p[:, 1]))) - .2
    if e.get("alto"):
        alto = float(e["alto"])
    if e.get("suelo") is not None:
        z = float(e["suelo"]) - .2
    zona = "navy" if navy else f"ladera_{int(c[0] < -400)}"
    if zona not in casas:
        casas[zona] = pz.malla(f"astillero_{zona}", colision="ninguna")
    m = casas[zona]
    slot = ["c_ladrillo_rojo", "c_ladrillo_klinker", "c_ladrillo_pardo"][int(r.integers(0, 3))]
    color = varia("#8e4a38" if navy or r.random() < .7 else "#b9aa92", .12, r)
    if "Hoosac" in nombre:
        alto, color = 22.0, "#8a3f2e"
    for a, b in zip(p, np.roll(p, -1, 0)):
        l = float(np.hypot(*(b - a)))
        if l < .6:
            continue
        f = Marco.entre(a, b, z)
        m.plano(f, 0, l, 0, alto, 0.0, slot, color)
        with m.en(0):
            m.caja(f, -.1, l + .1, alto - .45, alto + .15, 0, .25, "c_piedra", "#b7ae9c")
        n = int(l // 3.2)
        if n:
            paso = l / n
            for piso in np.arange(1.2, alto - 2.2, 4.0 if navy else 3.1):
                for i in range(n):
                    a0 = (i + .5) * paso - .6
                    m.plano(f, a0, a0 + 1.2, piso, piso + 1.9, .04, "c_negro", "#1d242b")
                    with m.en(0):
                        m.plano(f, a0 - .1, a0 + 1.3, piso + 1.9, piso + 2.15, .06, "c_piedra", "#c2b8a4")
                        m.plano(f, a0 - .1, a0 + 1.3, piso - .18, piso, .06, "c_piedra", "#c2b8a4")
                        m.plano(f, a0, a0 + 1.2, piso + .93, piso + 1.0, .07, "c_pintura", "#d8d2c2")
    tapa(m, p, z + alto, "c_cubierta", "#4c4a47")
    hechos += 1

# ------------------------------------------------------------------ monumento de Bunker Hill: obelisco de granito de 67 m
m = pz.malla("astillero_bunker_hill", colision="ninguna")
p = next(xy(e) for e in osm if e["id"] == 212124093)
c = p.mean(0)
z = float(cota(*c))
giro = math.atan2(*(p[1] - p[0])[::-1])


def cuadro(lado, h):
    a = giro + np.arange(4) * math.pi / 2 + math.pi / 4
    return np.column_stack([c[0] + np.cos(a) * lado / 1.414, c[1] + np.sin(a) * lado / 1.414, np.full(4, z + h)])


for (l0, h0), (l1, h1) in (((12.0, 0), (12.0, 1.5)), ((9.45, 1.5), (4.7, 62.0)), ((4.7, 62.0), (.05, 67.0))):
    A, B = cuadro(l0, h0), cuadro(l1, h1)
    for i in range(4):
        j = (i + 1) % 4
        m.cuad([[A[i], A[j], B[j], B[i]]], "c_granito_claro", "#b9b4a8")
    m.cuad([B], "c_granito_claro", "#b9b4a8")

# ------------------------------------------------------------------ grúas de pórtico del astillero
m = pz.malla("astillero_gruas", colision="ninguna")
for x, y, rumbo in ((-35.0, 434.0, 2.4), (-33.0, 588.0, .9)):
    z = float(cota(x, y))
    z = z if z > 0 else 2.9
    col = "#3f4346"
    for dx in (-4, 4):
        for dy in (-4, 4):
            m.barras([(x + dx, y + dy, z)], [(x + dx * .55, y + dy * .55, z + 9)], .7, "c_hierro", col)
    m.barras([(x, y, z + 9)], [(x, y, z + 12)], 5.0, "c_hierro", col, lados=10)
    d = np.array((math.cos(rumbo), math.sin(rumbo), 0.0))
    base = np.array((x, y, z + 12.0))
    f = Marco((x, y, z + 12), d[:2])
    m.caja(f, -5.5, 2.0, 0, 4.0, -2.2, 2.2, "c_pintura", "#6c7378", sin="")
    punta = base + d * 24 + (0, 0, 24)
    lat = np.array((-d[1], d[0], 0.0))
    for s in (-1, 1):
        m.barras([base + d * 2 + lat * s * 1.2], [punta + lat * s * .3], .35, "c_hierro", col)
    for i in range(12):
        a, b = i / 12, (i + 1) / 12
        P0 = base + d * 2 + lat * (1.2 - .9 * a) + (punta - base - d * 2) * a
        P1 = base + d * 2 - lat * (1.2 - .9 * b) + (punta - base - d * 2) * b
        m.barras([P0], [P1], .14, "c_hierro", col)
    m.barras([base + (0, 0, 9), base + (0, 0, 4)], [punta, base + (0, 0, 9)], .1, "c_hierro", "#222222")
    m.barras([punta], [punta - (0, 0, 14)], .08, "c_hierro", "#181818")

# ------------------------------------------------------------------ USS Cassin Young (DD-793), destructor clase Fletcher: 114,8 x 12,1 m
pts = next(xy(e) for e in json.loads((AQUI / "datos" / "muelles.json").read_text(encoding="utf-8"))["elements"] if e["id"] == 173838926)
dist = np.hypot(*(pts[:, None] - pts[None]).T)
i, j = np.unravel_index(np.argmax(dist), dist.shape)
a, b = sorted((pts[i], pts[j]), key=lambda q: q[0])                    # proa al noroeste, hacia tierra (supuesto)
centro, u = (a + b) / 2, (a - b) / np.linalg.norm(a - b)
M = Marco((centro[0], centro[1], NIVEL), u)                            # a = eslora (proa +), c = costado
m = pz.malla("astillero_cassin_young", colision="ninguna")
GRIS, OSC = "#8b949b", "#4a5056"
X = [-57, -54, -45, -30, -10, 10, 30, 42, 50, 55, 57.4]
B = [4.2, 4.8, 5.6, 6.0, 6.05, 6.0, 5.4, 4.1, 2.4, 1.0, .1]
Z = [3.0, 3.0, 3.0, 3.1, 3.3, 3.6, 4.4, 5.2, 5.9, 6.4, 6.7]
for k in range(len(X) - 1):
    for s in (1, -1):
        for (z0a, z0b, f0, z1a, z1b, f1, col) in ((-.4, -.4, .9, .35, .35, .93, "#1b1c1e"), (.35, .35, .93, Z[k], Z[k + 1], 1.0, GRIS)):
            q = [M.p(X[k], z0a, s * B[k] * f0), M.p(X[k + 1], z0b, s * B[k + 1] * f0), M.p(X[k + 1], z1b, s * B[k + 1] * f1), M.p(X[k], z1a, s * B[k] * f1)]
            m.cuad([q if s > 0 else q[::-1]], "c_pintura", col)
    m.cuad([[M.p(X[k], Z[k], B[k]), M.p(X[k + 1], Z[k + 1], B[k + 1]), M.p(X[k + 1], Z[k + 1], -B[k + 1]), M.p(X[k], Z[k], -B[k])]], "c_pintura", OSC)
m.cuad([[M.p(-57, -.4, -3.8), M.p(-57, -.4, 3.8), M.p(-57, 3.0, 4.2), M.p(-57, 3.0, -4.2)]], "c_pintura", GRIS)
for x0, x1, z0, z1, w in ((-33, 22, 3.2, 5.8, 3.8), (12, 26, 5.8, 8.4, 3.4), (16, 23, 8.4, 11.0, 2.8), (-28, -20, 5.8, 8.0, 3.0)):
    m.caja(M, x0, x1, z0, z1, -w, w, "c_pintura", GRIS, sin="")
    for x in np.arange(x0 + .8, x1 - .5, 1.6):
        m.plano(M, x, x + .5, z1 - 1.2, z1 - .7, w + .03, "c_negro", "#14181c")
for x in (6.0, -10.0):                                                 # chimeneas
    m.barras([M.p(x, 5.8, 0)], [M.p(x - 1.0, 13.0, 0)], 3.4, "c_pintura", GRIS, lados=12)
    m.barras([M.p(x - .93, 12.5, 0)], [M.p(x - 1.05, 13.4, 0)], 3.5, "c_pintura", "#1a1a1a", lados=12)
for x, z, s in ((42, 5.3, 1), (32, 6.6, 1), (-24, 8.0, -1), (-35, 5.0, -1), (-47, 3.1, -1)):      # cinco montajes de 127 mm
    if x in (32, -35):
        m.barras([M.p(x, 3.0, 0)], [M.p(x, z, 0)], 4.0, "c_pintura", GRIS, lados=12)
    m.caja(M, x - 2.0, x + 2.0, z, z + 2.6, -1.9, 1.9, "c_pintura", GRIS, sin="", bisel=.5)
    m.barras([M.p(x + s * 2, z + 1.5, 0)], [M.p(x + s * 6.2, z + 1.7, 0)], .32, "c_hierro", OSC, lados=8)
for x, h in ((17.5, 27.0), (-14.0, 18.0)):                              # palos
    for s in (-1.4, 1.4):
        m.barras([M.p(x - 2.0, 5.8, s)], [M.p(x, h * .72, 0)], .25, "c_pintura", OSC)
    m.barras([M.p(x, 8, 0)], [M.p(x, h, 0)], .3, "c_pintura", OSC)
    m.barras([M.p(x, h * .82, -3.2)], [M.p(x, h * .82, 3.2)], .16, "c_pintura", OSC)
    m.barras([M.p(x, h, 0), M.p(x, h, 0)], [M.p(57.0, 7.0, 0) if x > 0 else M.p(-56, 3.5, 0), M.p(x - 15, 8, 0)], .05, "c_hierro", "#222222", lados=3)
m.caja(M, 16.4, 18.0, 23.0, 24.6, -1.8, 1.8, "c_hierro", OSC, sin="")
# número de costado 793 en las dos amuras
SEG = {"7": "abc", "9": "abcdfg", "3": "abcdg"}
TRAZO = dict(a=(0, 1.0, 2.1, 2.5), b=(.85, 1.0 + .35, 1.25, 2.5), c=(.85, 1.35, 0, 1.25), d=(0, 1.0, 0, .4), e=(0, .35, 0, 1.25), f=(0, .35, 1.25, 2.5), g=(0, 1.0, 1.05, 1.45))
for s in (1, -1):
    y = s * 4.62
    f = Marco(M.p(43.0 if s > 0 else 47.4, 0, y), (-u if s > 0 else u))
    for n, d in enumerate("793"):
        for k in SEG[d]:
            x0, x1, z0, z1 = TRAZO[k]
            x1 = min(x1, 1.2) if k != "b" else 1.2
            m.plano(f, n * 1.5 + x0, n * 1.5 + x1, 1.5 + z0, 1.5 + z1, .12, "c_pintura", "#f0f0ea")

# suelo de la ladera fuera de la caja del mapa (allí no llega el terreno de Mercator), para que las casas no queden en el aire
m = pz.malla("astillero_suelo_ladera", colision="ninguna", sombra=False)
PASO = 20.0
for x in np.arange(-900.0, 620.0, PASO):
    for y in np.arange(340.0, 1100.0, PASO):
        if x >= -620 and y < 800:
            continue
        q = [(x, y), (x + PASO, y), (x + PASO, y + PASO), (x, y + PASO)]
        z = [float(cota(*v)) for v in q]
        if max(z) < .5:
            continue
        m.cuad([[(v[0], v[1], max(h, -.5) - .25) for v, h in zip(q, z)]], "c_hormigon", "#77756c")

# explanada al norte y este del Constitution: coches aparcados y árboles junto al muelle 1 (vertical de 1978: asfalto con coches; los sitios son supuestos)
from matplotlib.path import Path as Contorno

plantas = [Contorno(e["xy"]) for e in oficiales]
dique_c = Contorno(dique)


def libre(x, y):
    return cota(x, y) > 1.5 and not dique_c.contains_point((x, y), radius=3) and not any(c.contains_point((x, y), radius=3) for c in plantas)


r = np.random.default_rng(1981)
m = pz.malla("astillero_coches", colision="ninguna")
n = 0
for x in np.arange(-190.0, -40.0, 3.0):
    for y in (466.0, 472.0, 486.0, 492.0):
        if r.random() < .4 or not libre(x, y):
            continue
        z = float(cota(x, y))
        f = Marco((x, y, z), (0.0, 1.0))
        col = ["#7a2a22", "#2d3f5c", "#c9c4b4", "#3c4a39", "#8a6a3a", "#d5d3cc", "#22242a"][int(r.integers(7))]
        m.caja(f, -2.4, 2.4, .35, .95, -.9, .9, "c_pintura", col, sin="", bisel=.12)
        m.caja(f, -1.1, 1.1, .95, 1.45, -.82, .82, "c_pintura", col, sin="", bisel=.15)
        m.caja(f, -1.0, 1.0, 1.0, 1.36, -.84, .84, "c_negro", "#1c252c", sin="")
        for a in (-1.6, 1.6):
            for c in (-.85, .85):
                m.barras([f.p(a, .33, c - .1)], [f.p(a, .33, c + .1)], .66, "c_negro", "#101010", lados=8)
        n += 1
m = pz.malla("astillero_arboles", colision="ninguna")
for x, y in [(float(x), 458.0 + (x % 3)) for x in np.arange(-180.0, -50.0, 11.0)]:
    if not libre(x, y):
        continue
    z = float(cota(x, y))
    m.barras([(x, y, z)], [(x, y, z + 2.6)], .3, "c_madera", "#4a3a2a", lados=6)
    for _ in range(260):
        d = r.normal(size=3)
        d /= np.linalg.norm(d)
        c = np.array((x, y, z + 4.4)) + d * (2.1, 2.1, 1.8) * r.random() ** .3
        a, b = r.normal(size=(2, 3)) * .28
        m.tri([[c, c + a, c + b], [c, c + b, c + a]], "c_pintura", ["#3f5a26", "#4d6b2c", "#35501f"][int(r.integers(3))])
print("coches:", n)

print("edificios:", hechos)
pz.guardar(oclusion=False, suelo=False)
