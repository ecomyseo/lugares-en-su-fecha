"""Árboles del North End en julio de 1981, uno a uno: sitio, especie, tamaño y su propia forma.

    python -X utf8 salida/arboles/gen.py        (antes, si cambian los modelos: hojas_julio.py y modelos.py)

No vuelve a hacer falta salida/mobiliario/gen.py; si se pasa, pisa instancias.json.
Fuentes, por orden: foto en color de 1983 (parque Colón), inventario municipal de hoy (especie y sitio de los que ya existían), troncos de la aérea de
c. 1976, copas del láser de hoy que se ven verdes en la aérea de 1982, manchas verdes de esa aérea y fotos a pie.
"""
import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, "D:/dev/boston-1981/tools")
from cota import cota      # noqa: E402

R = Path("D:/dev/boston-1981")
SAL, REF, TRA = R / "salida/arboles", R / "referencia/arboles", R / "salida/arboles/_trabajo"
az = np.random.default_rng(1981)


def lee(f):
    return json.load(open(f, encoding="utf-8"))


FORMAS = {
    "tilo de hoja pequeña": ["tilo_a", "tilo_b", "tilo_c", "tilo_d", "tilo_e"], "tilo plateado": ["plata_a", "plata_b", "plata_c"],
    "fresno blanco": ["fresno_a", "fresno_b", "fresno_c"], "tilo americano": ["americano_a", "americano_b"], "castaño de Indias": ["castano_a"],
    "arce real": ["arce_a", "arce_b", "arce_c"], "ailanto": ["ailanto_a", "ailanto_b", "ailanto_c"], "sauce llorón": ["sauce_a"],
    "gleditsia": ["gleditsia_a", "gleditsia_b", "gleditsia_c"], "plátano de sombra": ["platano_a", "platano_b", "platano_c"],
    "cerezo o ciruelo": ["cerezo_a", "cerezo_b"], "pino": ["pino_a", "pino_b"], "mata": ["mata"], "seto": ["seto"],
}
# mientras modelos.py no haya acabado, se usa lo que ya esté hecho
FORMAS = {k: [f for f in v if (TRA / f"{f}.json").exists()] or ["arce_b"] for k, v in FORMAS.items()}
arboles = []


def cerca(x, y, r):
    return any((a["x"] - x) ** 2 + (a["y"] - y) ** 2 < r * r for a in arboles)


def pon(x, y, especie, alto, sitio, sitio_de, especie_de, prueba):
    arboles.append(dict(x=round(float(x), 2), y=round(float(y), 2), especie=especie, alto=round(float(alto), 1), sitio=sitio,
                        sitio_de=sitio_de, especie_de=especie_de, prueba=prueba))


REC = lee(REF / "recintos.json")


def dentro(x, y, p):
    si = False
    for (x1, y1), (x2, y2) in zip(p, p[1:] + p[:1]):
        if (y1 > y) != (y2 > y) and x < x1 + (y - y1) / (y2 - y1) * (x2 - x1):
            si = not si
    return si


def sitio_de_punto(x, y):
    for n, p in REC.items():
        if dentro(x, y, p):
            return n.replace("Christopher Columbus Waterfront Park", "parque Colón").replace("Christopher Columbus Plaza", "parque Colón")
    return "calles y patios"


NOMBRE = {"Linden, Littleleaf": "tilo de hoja pequeña", "Linden,Littleleaf 'Greenspire'": "tilo de hoja pequeña", "Linden, Silver": "tilo plateado",
          "Ash, White": "fresno blanco", "Basswood, American": "tilo americano", "Horsechestnut": "castaño de Indias", "Maple, Norway": "arce real",
          "Cherry/Plum": "cerezo o ciruelo", "Pine, Red": "pino", "Honeylocust, Thornless": "gleditsia", "Honeylocust": "gleditsia",
          "Planetree, London": "plátano de sombra", "Oak, Northern Red": "arce real", "Pagoda Tree, Japanese": "gleditsia"}
INV = lee(REF / "inventario_hoy.json")
for o in INV:
    o["dbh"] = float(o.get("dbh") or 0)
    o["park"] = o.get("park") or "None"

# 1. Parque Colón: la foto en color de 1983
for a in lee(REF / "columbus83.json"):
    pon(a["x"], a["y"], {"tilo": "tilo de hoja pequeña", "arce": "arce real", "cerezo": "cerezo o ciruelo"}.get(a["especie"], a["especie"]),
        a["alto"] * .93, "parque Colón", "foto de 1983 desde la torre de la Aduana (BPL 0g354r09p), error de unos 8 m",
        "por el aspecto en la foto de 1983 (supuesta)", "1983 BPL 0g354r09p")

# 2. Paul Revere Mall: los tilos del inventario (las hileras de las fotos de 1975-1980)
for o in INV:
    if o["park"] == "Paul Revere Mall":
        nuevo = o["dbh"] <= 8
        pon(o["x"], o["y"], "tilo de hoja pequeña", az.uniform(8.5, 9.5) if nuevo else 9.2 + .12 * min(o["dbh"], 26) + az.uniform(-.6, .6),
            "Paul Revere Mall", "inventario municipal de hoy; hileras en fotos de 1975-1980 (BPL gx41wb259)" + ("; hueco repuesto hoy (supuesto)" if nuevo else ""),
            "inventario municipal de hoy y porte en la foto de c. 1975", "BPL gx41wb259")

# 3 y 4. Copp's Hill: troncos medidos en la aérea de c. 1976 (revisión cuadro a cuadro) afinados con lo que hoy sigue vivo
DIF = lee(R / "datos/revision/diferencias/arboles.json")
LASER = lee(REF / "copas_laser.json")


def vivo(x, y, r, parques):
    """El árbol de hoy a menos de r metros: el del inventario (con especie) o, si no, la copa del láser."""
    c = [o for o in INV if o["park"] in parques and o["dbh"] >= 12 and o["spp_com"] in NOMBRE and math.hypot(o["x"] - x, o["y"] - y) < r]
    if c:
        o = min(c, key=lambda o: math.hypot(o["x"] - x, o["y"] - y))
        return o["x"], o["y"], NOMBRE[o["spp_com"]], "inventario municipal de hoy", o
    c = [o for o in LASER if o["alto"] > 6 and math.hypot(o["x"] - x, o["y"] - y) < r]
    if c:
        o = min(c, key=lambda o: math.hypot(o["x"] - x, o["y"] - y))
        return o["x"], o["y"], None, "copa del láser de hoy", o
    return None


def copa_hoy(x, y):
    c = [o for o in LASER if math.hypot(o["x"] - x, o["y"] - y) < 4]
    return max(c, key=lambda o: o["alto"]) if c else None


def pon_copps(x, y, sitio, parque, r, prueba):
    v = vivo(x, y, r, (parque,))
    e, de = None, None
    if v:
        x, y, e = v[0], v[1], v[2]
        prueba += f"; sigue vivo: sitio afinado con {v[3]}"
        de = "inventario municipal de hoy" if e else None
    if not e:
        vec = min((o for o in INV if o["park"] == parque and o["spp_com"] in NOMBRE), key=lambda o: math.hypot(o["x"] - x, o["y"] - y))
        e, de = NOMBRE[vec["spp_com"]], "la del árbol del inventario más cercano (supuesta)"
    h = copa_hoy(x, y)
    alto = float(np.clip(h["alto"] * .9, 8, 18)) if h and v else az.uniform(8, 11) if "Terrace" in sitio else az.uniform(11, 15)
    pon(x, y, e, alto, sitio, prueba, de, "BPL 6h440x90z (c. 1976)")
    if h and v:
        arboles[-1]["copa_hoy"] = h["d"]


# terraza: los cinco en fila, corridos 4 m hacia el borde alto
for x, y in [(a_["x"], a_["y"]) for a_ in DIF["arboles"][:5]]:
    g = np.array([float(cota(x + 3, y) - cota(x - 3, y)), float(cota(x, y + 3) - cota(x, y - 3))])
    g = g / max(np.linalg.norm(g), 1e-6)
    pon_copps(x + 4 * g[0], y + 4 * g[1], "Copp's Hill Terrace", "Copps Hill Terrace", 2.5, "tronco de la fila en la aérea de c. 1976")
for t in DIF["troncos_medidos_en_copps_hill"]:
    pon_copps(t["x"], t["y"], "Copp's Hill Burying Ground", "Copps Hill Burying Ground", 5.0, "tronco medido en la aérea de c. 1976 (error de 3 a 5 m)")
# lo grande que sigue hoy y no estaba entre los troncos medidos
for o in INV:
    if o["park"] in ("Copps Hill Burying Ground", "Copps Hill Terrace") and o["dbh"] >= 16 and o["spp_com"] in NOMBRE and not cerca(o["x"], o["y"], 4.5):
        e = NOMBRE[o["spp_com"]]
        h = copa_hoy(o["x"], o["y"])
        alto = 5.8 if e == "cerezo o ciruelo" else float(np.clip(h["alto"] * .9 if h else 8 + .2 * o["dbh"], 7, 18))
        pon(o["x"], o["y"], e, alto, "Copp's Hill Terrace" if "Terrace" in o["park"] else "Copp's Hill Burying Ground",
            f"inventario municipal de hoy (tronco de {o['dbh']:.0f} pulgadas: ya estaba en 1981)", "inventario municipal de hoy", "inventario y láser de hoy")
        if h:
            arboles[-1]["copa_hoy"] = h["d"]

# calles: troncos de hoy bastante gruesos para haber estado en 1981
for o in INV:
    if o["park"] == "None" and o["dbh"] >= 18 and o["spp_com"] in NOMBRE and -200 < o["x"] < 320 and o["y"] > -700 and not cerca(o["x"], o["y"], 3):
        pon(o["x"], o["y"], NOMBRE[o["spp_com"]], 6.5, "calles y patios",
            "inventario municipal de hoy (supuesto que ya estaba)", "inventario municipal de hoy", "inventario de hoy")


def especie_cercana(x, y, sitio):
    vec = [o for o in INV if o["spp_com"] in NOMBRE and math.hypot(o["x"] - x, o["y"] - y) < 6]
    if vec:
        o = min(vec, key=lambda o: math.hypot(o["x"] - x, o["y"] - y))
        return NOMBRE[o["spp_com"]], "la del árbol del inventario de hoy en ese sitio (supuesta para 1981)"
    if "Copp" in sitio:
        return ("fresno blanco", "tilo americano", "arce real")[az.integers(3)], "supuesta (especies del recinto)"
    return ("ailanto", "arce real", "ailanto", "plátano de sombra")[az.integers(4)], "supuesta (patio o solar)"


# 5 y 6. Verde en la aérea de 1982: copas del láser confirmadas y manchas situadas
V = lee(REF / "verde82.json")
for c in V["vistas"]:
    s = sitio_de_punto(c["x"], c["y"])
    if s in ("parque Colón", "Paul Revere Mall") or s.startswith("Langone") or c["y"] > -60 or cerca(c["x"], c["y"], max(4.0, .45 * c["d"])):
        continue
    e, de = especie_cercana(c["x"], c["y"], s)
    pon(c["x"], c["y"], e, min(max(c["alto"] * .85, 5), 16), s, "copa del láser de hoy que se ve verde en la aérea de 1982", de, "1982 BPL df65vb83r")
for c in V["sueltas"]:
    s = sitio_de_punto(c["x"], c["y"])
    if s in ("parque Colón", "Paul Revere Mall") or s.startswith("Langone") or c["y"] > -60 or cerca(c["x"], c["y"], 5):
        continue
    if math.dist(c["px"], (1545, 762)) < 70:          # el llorón que se ve entero en la foto
        e, de = "sauce llorón", "porte colgante en la aérea de 1982"
    else:
        e, de = especie_cercana(c["x"], c["y"], s)
    for k in range(int(np.clip(c["d"] / 7, 1, 3))):
        a, sep = k * 2.4, 3.5 if k else 0
        pon(c["x"] + sep * math.cos(a), c["y"] + sep * math.sin(a), e, az.uniform(6, 10), s,
            "mancha verde de la aérea de 1982 llevada al suelo (error de unos 8 m)", de, "1982 BPL df65vb83r")

# 7. Parque DeFilippo: troncos grandes del inventario de hoy
for o in INV:
    if o["park"] == "Defilippo Playground" and o["dbh"] >= 16 and o["spp_com"] in NOMBRE and not cerca(o["x"], o["y"], 3):
        pon(o["x"], o["y"], NOMBRE[o["spp_com"]], 7 + .15 * o["dbh"], "parque DeFilippo", "inventario municipal de hoy (supuesto que ya estaba)",
            "inventario municipal de hoy", "sin foto de época")

# 8. Fotos a pie: (x, y, especie, alto, sitio, sitio con prueba, especie, foto)
FOTO = [
    (99.3, -522.6, "arce real", 3.4, "North Square", "foto a pie", "supuesta", "BPL rb6965303 (1974-1985)"),
    (101.5, -515.5, "fresno blanco", 2.8, "North Square", "foto a pie, en la jardinera blanca", "supuesta", "BPL rb6965303 (1974-1985)"),
    (55.0, -537.0, "arce real", 7.5, "patio de Paul Revere", "copa tras la casa; punto supuesto", "supuesta", "BPL 4q77ft38d (1979)"),
    (87.0, -549.0, "plátano de sombra", 6.0, "Rachel Revere Square", "árbol tras la reja; punto supuesto", "supuesta", "BPL 9g556b90r"),
    (34.0, -262.0, "tilo de hoja pequeña", 6.5, "jardín de Old North", "supuesto", "supuesta", "sin foto"),
    (36.5, -269.0, "arce real", 5.5, "jardín de Old North", "supuesto", "supuesta", "sin foto"),
    (30.0, -272.0, "cerezo o ciruelo", 4.5, "jardín de Old North", "supuesto", "supuesta", "sin foto"),
    (49.0, -449.0, "sauce llorón", 8.0, "jardín de St. Leonard", "foto a pie y aérea de 1982", "porte colgante en la aérea de 1982", "BPL df65vb83r"),
    (44.0, -444.0, "cerezo o ciruelo", 3.6, "jardín de St. Leonard", "foto a pie de c. 1980", "supuesta", "BPL sq87mm69s"),
    (47.5, -457.0, "cerezo o ciruelo", 3.2, "jardín de St. Leonard", "foto a pie de c. 1980", "supuesta", "BPL sq87mm69s"),
]
for x, y, e, h, s, sd, ed, pr in FOTO:
    pon(x, y, e, h, s, sd, ed, pr)
for x, y in ((45.5, -446), (46.5, -450), (43, -452), (50, -444), (42, -440), (49, -461)):
    pon(x, y, "mata", az.uniform(1.0, 1.7), "jardín de St. Leonard", "arbustos tras la verja en la foto de c. 1980", "supuesta", "BPL sq87mm69s")

# 9. Solar tras la alambrada de North Hudson con Hull: monte de ailantos (fotos de 1975)
for x, y in ((-172, -152), (-168, -144), (-164, -136), (-161, -128), (-158, -120), (-167, -157), (-162, -148), (-159, -139), (-156, -131),
             (-163, -162), (-158, -153), (-155, -110)):
    pon(x + az.uniform(-1, 1), y + az.uniform(-1, 1), "ailanto", az.uniform(5.5, 9.5), "solar de North Hudson Street",
        "arboleda densa tras la alambrada en las fotos de 1975; cada pie, supuesto", "hoja compuesta en la foto de 1975", "BPL z316wr21w y 8w32xs42k")
    pon(x + 2.6, y - 1.5, "mata", az.uniform(1.4, 2.4), "solar de North Hudson Street", "maleza en las fotos de 1975", "supuesta", "BPL z316wr21w")

# 10. Borde oeste del campo: línea de maleza en las aéreas de 1978 y 1985
a, b = np.array([-55.8, -34.0]), np.array([-40.5, 12.0])
for t in np.linspace(0, 1, 16):
    x, y = a + (b - a) * t + az.uniform(-.7, .7, 2)
    pon(x, y, "mata", az.uniform(1.2, 2.6), "borde oeste del campo", "línea oscura en las aéreas verticales de 1978 y 1985", "supuesta", "1978 y 1985")

# ------------------------------------------------------------------ ningún tronco en calzada ni dentro de un edificio
from shapely.geometry import Point, Polygon          # noqa: E402
from shapely.ops import nearest_points, unary_union  # noqa: E402
from shapely.strtree import STRtree                  # noqa: E402

MARGEN = .4
vedado = []
capas = lee(R / "datos/suelo/capas.json")
enlosado = []
for capa in ("calzada", "adoquin"):
    nuevos = [Polygon(q[0], q[1:]).buffer(0) for q in capas[capa]]
    vedado += nuevos
    enlosado += nuevos if capa == "adoquin" else []
vedado += [Polygon(e["p"]).buffer(0) for e in lee(R / "datos/edificios.json") if len(e["p"]) > 2 and e.get("existia_1981", True) is not False]
arbol_vedado = STRtree(vedado)


def junto(x, y, r):
    return [vedado[i] for i in arbol_vedado.query(Point(x, y).buffer(r))]


def libre(a):
    q = Point(a["x"], a["y"])
    return all(g.distance(q) >= MARGEN for g in junto(a["x"], a["y"], 1.0) if not (a["sitio"] == "North Square" and g in enlosado))


movidos, quitados, quedan = [], [], []
for a in arboles:
    if not libre(a):          # (North Square: las jardineras van sobre el adoquinado; ahí solo se miran los edificios)
        q = Point(a["x"], a["y"])
        cerca_ = junto(a["x"], a["y"], 8.0)
        sano = q.buffer(6.0).difference(unary_union(cerca_).buffer(MARGEN + .08))
        if sano.is_empty:
            quitados.append(a)
            continue
        n = nearest_points(q, sano)[1]
        movidos.append(round(q.distance(n), 2))
        a["sitio_de"] += f"; corrido {q.distance(n):.1f} m para sacarlo de la calzada o del edificio"
        a["x"], a["y"] = round(n.x, 2), round(n.y, 2)
    quedan.append(a)
arboles = quedan
malos = [a for a in arboles if not libre(a)]
if malos:
    sys.exit(f"ALTO: {len(malos)} troncos a menos de {MARGEN} m de calzada o edificio, p. ej. {[(a['x'], a['y']) for a in malos[:5]]}; no se escribe nada")
for a in arboles:
    d = a["sitio_de"]
    a["fuente"] = ("inventario" if d.startswith("inventario") else
                   "aérea" if any(k in d for k in ("aérea", "tronco", "copa del láser", "mancha", "línea oscura")) and a["sitio"] != "parque Colón" else "foto")
print("comprobación de troncos: correcta;", len(movidos), "corridos (máx.", max(movidos, default=0), "m),", len(quitados), "quitados:",
      [(a["especie"], a["sitio"]) for a in quitados])
PENDIENTES = []

# ------------------------------------------------------------------ modelos, lejos e instancias
meta = {n: lee(TRA / f"{n}.json") for fs in FORMAS.values() for n in fs}
atlas = [np.zeros((2048, 2048, 4), np.uint8), np.zeros((2048, 2048, 4), np.uint8)]
for n, m in meta.items():
    if m["lejos"]:
        for i in range(3):
            cel = m["celda"] + i
            im = np.array(Image.open(TRA / f"{n}_{i}.png").convert("RGBA").resize((256, 256), Image.LANCZOS))
            cx, cy = cel % 8, (cel % 64) // 8
            atlas[cel // 64][cy * 256:cy * 256 + 256, cx * 256:cx * 256 + 256] = im
Image.fromarray(atlas[0], "RGBA").save(SAL / "tex/lejos.tmp.png")
PENDIENTES.append((SAL / "tex/lejos.tmp.png", SAL / "tex/lejos.png"))
Image.fromarray(atlas[1], "RGBA").save(SAL / "tex/lejos2.tmp.png")
PENDIENTES.append((SAL / "tex/lejos2.tmp.png", SAL / "tex/lejos2.png"))

inst = {n: [] for n in meta}
usados = []
for ar in arboles:
    # la forma de talla parecida, evitando repetir la de los vecinos
    vecinos = [m for x, y, m in usados if (x - ar["x"]) ** 2 + (y - ar["y"]) ** 2 < 144]
    n = min(FORMAS[ar["especie"]], key=lambda f: abs(math.log(ar["alto"] / meta[f]["alto"])) * .6 + vecinos.count(f)
            + (abs(math.log(ar["copa_hoy"] / (2 * meta[f]["radio"] * ar["alto"] / meta[f]["alto"]))) if "copa_hoy" in ar else 0) + az.uniform(0, .5))
    usados.append((ar["x"], ar["y"], n))
    ar["modelo"] = n
    ar["diametro"] = round(2 * meta[n]["radio"] * ar["alto"] / meta[n]["alto"], 1)
    inst[n].append([ar["x"], ar["y"], round(float(cota(ar["x"], ar["y"])), 3), round(float(az.uniform(0, 6.283)), 4), round(ar["alto"] / meta[n]["alto"], 3)])

mallas = {n: dict(lods=3 if meta[n]["lejos"] else 2, colision="ninguna", sombra=True, distancia_max=0 if meta[n]["lejos"] else 90,
                  pantallas=[1.0, .6, .18] if meta[n]["lejos"] else [1.0, .4]) for n, v in inst.items() if v}
mats = {"arb_corteza": {"tipo": "opaco", "color": "tex/corteza.png", "normal": "tex/corteza_n.png", "rugosidad": "tex/corteza_r.png", "metal": 0.0}}
for n, c, nm in (("arb_hoja", "hojas", "hojas_n"), ("arb_hoja2", "hojas2", "hojas2_n"), ("arb_lejos", "lejos", None), ("arb_lejos2", "lejos2", None)):
    mats[n] = {"tipo": "hoja", "color": f"tex/{c}.png", "rugosidad": .72 if nm else .9, "metal": 0.0, "variacion": .3}
    if nm:
        mats[n]["normal"] = f"tex/{nm}.png"


def escribe(f, o, **k):
    t = f.with_suffix(".tmp")
    t.write_text(json.dumps(o, ensure_ascii=False, **k), encoding="utf-8")
    PENDIENTES.append((t, f))


escribe(SAL / "instancias.json", dict(mallas=mallas, instancias={n: v for n, v in inst.items() if v}))
escribe(SAL / "materiales.json", mats, indent=1)
escribe(R / "datos/arboles.json", arboles, indent=1)

# ------------------------------------------------------------------ cuentas, dudas y notas
grandes = [a for a in arboles if a["especie"] not in ("mata", "seto")]
sitios, esp = {}, {}
for a in grandes:
    s = sitios.setdefault(a["sitio"], [0, 0, 0])
    s[0] += 1
    s[1] += "supuest" not in a["sitio_de"]
    s[2] += "supuest" not in a["especie_de"]
    esp[a["especie"]] = esp.get(a["especie"], 0) + 1
escribe(R / "datos/dudas/arboles.json", [
    "Ninguna especie está probada con un documento de 1981: donde dice «inventario municipal de hoy» se supone que el árbol grande de hoy es el mismo.",
    "Parque Colón: sitios sacados de la foto de 1983 (error de unos 8 m) y especie por el aspecto.",
    "Copas confirmadas en la aérea de 1982 en patios: sitio probado, especie supuesta.",
    "Solar de North Hudson y borde oeste del campo: consta el monte o la maleza, no cada pie.",
    "Jardín de Old North y St. Leonard: supuestos o a ojo desde una foto.",
    "Sin árboles por falta de prueba: la mayoría de las calles, Langone Park (queda tapado por Copp's Hill en la aérea de 1982) y los alrededores del campo salvo su borde oeste.",
    "Los sitios sacados del láser o de manchas de la aérea de 1982 son centros de copa, no troncos medidos.",
    "Macetas y trepadoras de fachada: no puestas.",
    "La aérea de 1982 solo deja ver los patios a medias (ángulo bajo): faltan los que quedan detrás de las casas.",
], indent=1)
tabla = "".join(f"| {k} | {n} | {p} | {q} |\n" for k, (n, p, q) in sorted(sitios.items(), key=lambda t: -t[1][0]))
por_fuente = {}
for a in grandes:
    por_fuente[a["fuente"]] = por_fuente.get(a["fuente"], 0) + 1
lista = ", ".join(f"{k} {n}" for k, n in sorted(esp.items(), key=lambda t: -t[1]))
PENDIENTES.append((SAL / "NOTAS.tmp", SAL / "NOTAS.md"))
(SAL / "NOTAS.tmp").write_text(
    "# Árboles de julio de 1981\n\n`python -X utf8 salida/arboles/gen.py`. Modelos: `hojas_julio.py` (hoja verde) y `modelos.py` (Blender, "
    f"{len(mallas)} formas en uso). **No volver a pasar `salida/mobiliario/gen.py`**: pisa `instancias.json`.\n\n"
    f"{len(grandes)} árboles y {len(arboles) - len(grandes)} matas.\n\n| Sitio | Árboles | Sitio con prueba | Especie sin «supuesta» |\n|---|---|---|---|\n{tabla}\n"
    f"Especies: {lista}.\n\nFuentes: {por_fuente}. Comprobación automática: ningún tronco a menos de 0,4 m de calzada, adoquín o edificio "
    f"({len(movidos)} corridos, {len(quitados)} quitados).\n\n"
    "Comprobación en `referencia/arboles/`: `planta.jpg` (copas sobre la ortofoto de 2013, solo para situar), `colon83_lado.jpg` y `aerea82_lado.jpg` "
    "(foto a la izquierda, copas proyectadas con la misma cámara a la derecha). Detalle árbol a árbol en `datos/arboles.json`.\n", encoding="utf-8")
print(len(grandes), "árboles,", len(arboles) - len(grandes), "matas", sitios, esp)

# ------------------------------------------------------------------ planta y comparaciones
Image.MAX_IMAGE_PIXELS = None
COLOR = {"tilo de hoja pequeña": (120, 230, 60), "tilo plateado": (200, 235, 200), "fresno blanco": (40, 170, 60), "tilo americano": (90, 200, 120),
         "castaño de Indias": (255, 160, 0), "arce real": (230, 80, 60), "ailanto": (255, 230, 0), "sauce llorón": (0, 230, 230),
         "gleditsia": (190, 220, 0), "plátano de sombra": (160, 130, 255), "cerezo o ciruelo": (255, 110, 200), "pino": (0, 110, 90),
         "mata": (150, 150, 60), "seto": (90, 90, 40)}
x0, y0, x1, y1, e = -330, -920, 340, 40, 2.6
orto = Image.open(R / "datos/base/orto_2013.jpg").crop(((x0 + 800) * 4, (950 - y1) * 4, (x1 + 800) * 4, (950 - y0) * 4)).convert("RGB")
orto = orto.resize((int((x1 - x0) * e), int((y1 - y0) * e)))
capa = orto.copy()
p = ImageDraw.Draw(capa)
for a in arboles:
    u, v, r = (a["x"] - x0) * e, (y1 - a["y"]) * e, max(a["diametro"] * e / 2, 2)
    p.ellipse((u - r, v - r, u + r, v + r), fill=COLOR[a["especie"]])
planta = Image.blend(orto, capa, .65)
p = ImageDraw.Draw(planta)
for gx in range(-300, 340, 50):
    p.line(((gx - x0) * e, 0, (gx - x0) * e, planta.height), fill=(110, 110, 110))
for gy in range(-900, 40, 50):
    p.line((0, (y1 - gy) * e, planta.width, (y1 - gy) * e), fill=(110, 110, 110))
p.rectangle((0, 0, 200, 16 * len(esp) + 30), fill=(0, 0, 0))
p.text((6, 4), "Arboles de 1981 (rejilla de 50 m)", fill=(255, 255, 255))
for i, (k, n) in enumerate(sorted(esp.items(), key=lambda t: -t[1])):
    p.ellipse((6, 24 + 16 * i, 16, 34 + 16 * i), fill=COLOR[k])
    p.text((22, 23 + 16 * i), f"{k} {n}", fill=(255, 255, 255))
planta.save(REF / "planta.jpg", quality=88)


def camara(c, cu, cv):
    C, (yaw, pit, rol, f) = np.array(c[:3]), c[3:]
    d = np.array([np.cos(pit) * np.sin(yaw), np.cos(pit) * np.cos(yaw), -np.sin(pit)])
    r = np.cross(d, [0, 0, 1.0])
    r /= np.linalg.norm(r)
    u = np.cross(r, d)
    r, u = r * np.cos(rol) + u * np.sin(rol), u * np.cos(rol) - r * np.sin(rol)

    def pix(x, y, h):
        q = np.array([x, y, float(cota(x, y)) + h]) - C
        return (float(cu + f * (q @ r) / (q @ d)), float(cv - f * (q @ u) / (q @ d)))
    return pix


def lado(foto, tam, pix, filtro, salida, corte):
    im = Image.open(foto).convert("RGB").resize(tam)
    d_ = im.copy()
    p = ImageDraw.Draw(d_)
    for a in filter(filtro, arboles):
        base, alta = pix(a["x"], a["y"], 0), pix(a["x"], a["y"], a["alto"])
        q = pix(a["x"], a["y"], a["alto"] - a["diametro"] * .45)
        r = abs(alta[1] - base[1]) * .5 * a["diametro"] / max(a["alto"], 1)
        p.line((*base, *q), fill=(255, 255, 255))
        p.ellipse((q[0] - r, q[1] - r, q[0] + r, q[1] + r), outline=COLOR[a["especie"]], width=2)
    im, d_ = im.crop(corte), d_.crop(corte)
    S = Image.new("RGB", (im.width * 2 + 12, im.height), "white")
    S.paste(im, (0, 0))
    S.paste(d_, (im.width + 12, 0))
    S.thumbnail((2400, 1600))
    S.save(REF / salida, quality=88)


lado("D:/dev/fotos-epoca/boston-1981/1982/1982_north_end_old_north_church_boston_df65vb83r.jpg", (2400, 1640), camara(lee(REF / "camara82.json"), 1200, 820),
     lambda a: a["y"] > -600, "aerea82_lado.jpg", (0, 280, 2400, 1100))
lado("D:/dev/fotos-epoca/boston-1981/1983/1983_north_end_waterfront_coast_guard_cutter_from_customs_house_b_0g354r09p.jpg", (1089, 1600),
     camara(lee(REF / "camara83.json"), 544, 800), lambda a: a["sitio"] == "parque Colón", "colon83_lado.jpg", (0, 600, 1089, 1600))

for t, f in PENDIENTES:
    t.replace(f)
(SAL / "ESTADO.txt").write_text("v4\n")
print("v4", len(grandes), "árboles;", por_fuente, esp)
