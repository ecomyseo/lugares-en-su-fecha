"""Comprueba que las capas encajan entre sí: edificios, bordillos, puente de OSM y árboles de 1995 sobre la foto de 1996."""
import json

import numpy as np
from PIL import ImageDraw

import sys
sys.path.insert(0, "D:/dev/verrazano-1980/tools")
import geo

f = geo.Foto("foto1996")
L, PX = 720.0, 2400
im = f.recorte(-L, -L, L, L, PX).convert("RGB")
d = ImageDraw.Draw(im)
e = PX / (2 * L)
P = lambda a: [((x + L) * e, (L - y) * e) for x, y in a]
n = 0
for p, g in geo.capa("edificios"):
    nuevo = int(float(p.get("construction_year") or 0)) > 1980
    for poli in geo.anillos(g):
        d.line(P(poli[0]), fill=(255, 40, 40) if nuevo else (60, 255, 255), width=2)
        n += 1
for p, g in geo.capa("bordillos"):
    for l in geo.lineas(g):
        d.line(P(l), fill=(255, 255, 0), width=1)
o = json.loads((geo.DL / "osm.json").read_text(encoding="utf-8"))
for v in o["vias"]:
    if v["tags"].get("man_made") == "bridge":
        q = np.array([o["nodos"][k] for k in v["nodos"] if k in o["nodos"]])
        x, y = geo.a_local(q[:, 0], q[:, 1])
        d.line(P(np.column_stack([x, y])), fill=(255, 0, 255), width=3)
for t in json.loads((geo.DL / "arboles1995.json").read_text(encoding="utf-8")):
    if t.get("x") and float(t["x"]) > 0:
        x, y = geo.de_pies(float(t["x"]), float(t["y"]))
        a, b = P([(float(x), float(y))])[0]
        d.ellipse([a - 4, b - 4, a + 4, b + 4], outline=(60, 255, 60), width=2)
d.rectangle([(L - geo.MEDIO) * e, (L - geo.MEDIO) * e, (L + geo.MEDIO) * e, (L + geo.MEDIO) * e], outline=(255, 255, 255), width=3)
im.save(geo.RAIZ / "renders/encaje.jpg", quality=88)
t = geo.Terreno()
print("edificios dibujados", n, "| suelo en el parque", t(0, 0), "| agua", t(-600, 0), "| máx", t.a.max(), "mín", t.a.min())
for nombre, la, lo in (("cota de esquina 4 Av y 101", 40.61225, -74.0349),):
    x, y = geo.a_local(lo, la)
    print(nombre, x, y, t(x, y))
