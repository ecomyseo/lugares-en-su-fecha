"""La ciudad de 1981 más allá de la CAJA (hasta ±1500 m): python -X utf8 salida/fondo/gen.py

Huellas y alturas de OpenStreetMap (solo para situar). Años: «List of tallest buildings in New Orleans» (en.wikipedia.org).
Solo lo que asoma por encima de las manzanas (18 m o más); las posteriores a octubre de 1981 no se ponen.
"""
import json
import sys
from pathlib import Path

import numpy as np
from shapely.geometry import Polygon, box

sys.path.insert(0, "D:/dev/plaza-lafayette-1981/blender")
sys.path.insert(0, "D:/dev/plaza-lafayette-1981/tools")
from cota import llano
from geo import CAJA, a_local
from kit import Pieza

AQUI = Path(__file__).parent
FUERA = {328669265: "Energy Centre, 1984", 328669262: "Entergy Tower, 1983", 328669394: "JW Marriott, 1984",
         493521750: "1515 Poydras, 1984", 4597546: "1515 Poydras (segunda huella), 1984", 4597506: "1555 Poydras, 1984",
         4598949: "1615 Poydras, 1984 (supuesto por la posición)", 328669264: "Harrah's, 2006", 485365858: "Harrah's, 2006",
         4599702: "torre de la ribera sin fecha (supuesto posterior)", 329136508: "centro de investigación del cáncer (supuesto posterior)",
         4605319: "edificio médico (supuesto posterior)", 4605489: "edificio de oftalmología (supuesto posterior)"}
ALTOS = {328802960: 162, 367725711: 137, 328669415: 134, 464619427: 134}      # pies de la lista, donde OSM se queda corto

osm = json.load(open("D:/dev/plaza-lafayette-1981_dl/pilie/osm.json", encoding="utf-8"))["elements"]
pz = Pieza("fondo")
MUROS = [("c_hormigon", "#c9c2b4"), ("c_ladrillo_pardo", None), ("c_ladrillo_crema", None), ("c_prefabricado", "#d6d0c2"),
         ("c_ladrillo_rojo", None), ("c_estuco", "#cdbfa6")]
mallas = {}
puestos, fuera = [], []
for e in osm:
    t = e.get("tags", {})
    if "building" not in t:
        continue
    g = e.get("geometry") or [q for m in e.get("members", []) if m.get("role") == "outer" for q in m.get("geometry", [])]
    p = np.array([a_local(q["lat"], q["lon"]) for q in g])
    if len(p) < 4:
        continue
    c = p.mean(0)
    if (CAJA[0] <= c[0] <= CAJA[2] and CAJA[1] <= c[1] <= CAJA[3]) or np.abs(c).max() > 1500:
        continue
    try:
        alto = ALTOS.get(e["id"]) or float(t.get("height") or float(t.get("building:levels", 0)) * 3.5)
    except ValueError:
        continue
    if alto < 18:
        continue
    ano = t.get("start_date", "")[:4]
    if e["id"] in FUERA or (ano.isdigit() and int(ano) > 1981):
        fuera.append((e["id"], FUERA.get(e["id"], f"start_date {ano}"), t.get("name", "")))
        continue
    poli = Polygon(p).simplify(1.0)
    if poli.geom_type != "Polygon" or poli.area < 60:
        continue
    q = np.asarray(poli.exterior.coords)[:-1]
    if not poli.exterior.is_ccw:
        q = q[::-1]
    z = float(llano(c[0], c[1]))
    clave = (int(c[0] > 0), int(c[1] > 0))
    m = mallas.get(clave) or mallas.setdefault(clave, pz.malla(f"fondo_{clave[0]}{clave[1]}", colision="ninguna", sombra=False))
    slot, color = MUROS[e["id"] % len(MUROS)]
    for a, b in zip(q, np.roll(q, -1, axis=0)):
        largo = np.linalg.norm(b - a)
        if largo < .5:
            continue
        n = np.array((b - a)[::-1] * (1, -1)) / largo             # hacia fuera en un polígono antihorario
        m.cuad([[(*a, z - .5), (*b, z - .5), (*b, z + alto), (*a, z + alto)]], slot, color)
        u = (b - a) / largo
        for planta in np.arange(4.2, alto - 2.4, 3.6):
            with m.en(0, 1):
                i, f = a + u * .6 + n * .06, b - u * .6 + n * .06
                if largo > 2:
                    m.cuad([[(*i, z + planta), (*f, z + planta), (*f, z + planta + 1.9), (*i, z + planta + 1.9)]],
                           "c_ventana", "#3d4a55")
        with m.en(0):
            for s in np.arange(3.0, largo - 1, 3.0):                # montantes que separan las ventanas
                i, f = a + u * (s - .25) + n * .1, a + u * (s + .25) + n * .1
                m.cuad([[(*i, z + 4), (*f, z + 4), (*f, z + alto - .8), (*i, z + alto - .8)]], slot, color)
        with m.en(0, 1):
            i, f = a + n * .35, b + n * .35
            m.cuad([[(*i, z + alto - .7), (*f, z + alto - .7), (*f, z + alto), (*i, z + alto)]], slot, "#b7b0a2")
    from kit import triangular
    tri = np.array(triangular(q))
    techo = np.column_stack((q, np.full(len(q), z + alto)))[tri]
    if np.cross(techo[:, 1] - techo[:, 0], techo[:, 2] - techo[:, 0])[:, 2].sum() < 0:
        techo = techo[:, ::-1]
    m.tri(techo, "c_cubierta")
    puestos.append({"id": e["id"], "nombre": t.get("name", ""), "x": round(float(c[0])), "y": round(float(c[1])), "alto": round(alto, 1)})

# el terreno de alrededor, en losas de 40 m
m = pz.malla("fondo_suelo", colision="ninguna", sombra=False)
for x in range(-1520, 1520, 40):
    for y in range(-1520, 1520, 40):
        if -420 <= x < 420 and -420 <= y < 420:
            continue
        if x < 420 and x + 40 > -420 and y < 420 and y + 40 > -420:
            continue
        v = np.array([(x, y), (x + 40, y), (x + 40, y + 40), (x, y + 40)], float)
        m.cuad([[(*p, float(llano(*p)) - .15) for p in v]], "c_hormigon", "#8d8a84")
pz.guardar(oclusion=False)
json.dump({"puestos": puestos, "fuera": fuera}, open(AQUI / "edificios_fondo.json", "w", encoding="utf-8"),
          ensure_ascii=False, indent=0)
(AQUI / "ESTADO.txt").write_text("v1\n", encoding="utf-8")
print("puestos", len(puestos), "fuera por posteriores", len(fuera))
