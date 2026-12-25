"""LiDAR (USGS 2021) + OpenStreetMap -> datos/plaza.json en metros locales.

Origen: el monumento a Henry Clay. x = este, y = norte, z = altura sobre el terreno del origen.
Uso: python -I extraer.py <carpeta_descargas> <salida.json> <plano.png>
"""
import json
import sys
import xml.etree.ElementTree as ET

import laspy
import numpy as np
from PIL import Image, ImageDraw
from pyproj import Transformer
from scipy import ndimage

origen_dir, salida, plano = sys.argv[1:4]
MEDIO = 135.0   # media anchura del área (m)
CELDA = 0.5

raiz = ET.parse(f"{origen_dir}/osm.xml").getroot()
a_utm = Transformer.from_crs("EPSG:4326", "EPSG:6344", always_xy=True)

nodos = {}
etiquetas_nodo = {}
for n in raiz.findall("node"):
    nodos[n.get("id")] = a_utm.transform(float(n.get("lon")), float(n.get("lat")))
    t = {x.get("k"): x.get("v") for x in n.findall("tag")}
    if t:
        etiquetas_nodo[n.get("id")] = t
vias = {}
for w in raiz.findall("way"):
    vias[w.get("id")] = ({x.get("k"): x.get("v") for x in w.findall("tag")}, [r.get("ref") for r in w.findall("nd")])

clay = next(i for i, t in etiquetas_nodo.items() if t.get("name") == "Clay Monument") if any(
    t.get("name") == "Clay Monument" for t in etiquetas_nodo.values()) else None
if clay:
    ox, oy = nodos[clay]
else:
    _, refs = next(v for v in vias.values() if v[0].get("name") == "Clay Monument")
    ox, oy = np.mean([nodos[r] for r in refs], axis=0)


def local(ref):
    return (round(nodos[ref][0] - ox, 2), round(nodos[ref][1] - oy, 2))


parque, edificios, calles, monumentos, objetos, vallas = None, [], [], [], [], []
for t, refs in vias.values():
    refs = [r for r in refs if r in nodos]
    if len(refs) < 2:
        continue
    pts = [local(r) for r in refs]
    if t.get("name") == "Lafayette Square" and t.get("leisure") == "park":
        parque = pts
    elif "building" in t:
        edificios.append({"nombre": t.get("name", ""), "puntos": pts, "alto_osm": t.get("height"), "plantas": t.get("building:levels")})
    elif "highway" in t:
        calles.append({"tipo": t["highway"], "nombre": t.get("name", ""), "carriles": t.get("lanes"), "puntos": pts,
                       "superficie": t.get("surface")})
    elif t.get("railway") == "tram":
        calles.append({"tipo": "tranvia", "nombre": t.get("name", ""), "puntos": pts})
    elif t.get("historic") == "monument" or t.get("tourism") == "artwork":
        monumentos.append({"nombre": t.get("name", ""), "pos": [round(float(v), 2) for v in np.mean(pts, axis=0)], "puntos": pts})
    elif t.get("barrier") == "fence":
        vallas.append(pts)
# edificios compuestos (relaciones): se cierran los contornos exteriores
for rel in raiz.findall("relation"):
    t = {x.get("k"): x.get("v") for x in rel.findall("tag")}
    if "building" not in t:
        continue
    trozos = [list(vias[m.get("ref")][1]) for m in rel.findall("member")
              if m.get("ref") in vias and m.get("role") != "inner"]
    while trozos:
        anillo = trozos.pop(0)
        unido = True
        while anillo[0] != anillo[-1] and unido:
            unido = False
            for k, otro in enumerate(trozos):
                if otro[0] == anillo[-1] or otro[-1] == anillo[-1]:
                    anillo += (otro if otro[0] == anillo[-1] else otro[::-1])[1:]
                    trozos.pop(k)
                    unido = True
                    break
        pts = [local(r) for r in anillo if r in nodos]
        if len(pts) > 3:
            edificios.append({"nombre": t.get("name", ""), "puntos": pts, "alto_osm": t.get("height"),
                              "plantas": t.get("building:levels")})
for i, t in etiquetas_nodo.items():
    if t.get("historic") == "monument" or t.get("tourism") == "artwork":
        monumentos.append({"nombre": t.get("name", ""), "pos": list(local(i))})
    for k in ("amenity", "barrier", "highway"):
        if t.get(k) in ("waste_basket", "bench", "bollard", "street_lamp", "traffic_signals", "post_box", "bicycle_parking"):
            objetos.append({"tipo": t[k], "pos": list(local(i))})
assert parque, "no está el contorno de la plaza"

las = laspy.read(f"{origen_dir}/lidar2021.laz")
x = np.asarray(las.x) - ox
y = np.asarray(las.y) - oy
z = np.asarray(las.z)
cl = np.asarray(las.classification)
dentro = (np.abs(x) < MEDIO) & (np.abs(y) < MEDIO) & ~np.isin(cl, (7, 18))
x, y, z, cl = x[dentro], y[dentro], z[dentro], cl[dentro]
retornos = np.asarray(las.number_of_returns)[dentro]
n = int(2 * MEDIO / CELDA)
ix = np.clip(((x + MEDIO) / CELDA).astype(int), 0, n - 1)
iy = np.clip(((y + MEDIO) / CELDA).astype(int), 0, n - 1)

suelo = np.full((n, n), np.inf)
g = cl == 2
np.minimum.at(suelo, (iy[g], ix[g]), z[g])
falta = ~np.isfinite(suelo)
_, (fy, fx) = ndimage.distance_transform_edt(falta, return_indices=True)
suelo = ndimage.gaussian_filter(suelo[fy, fx], 3)
z0 = float(suelo[n // 2, n // 2])
alto = z - suelo[iy, ix]

cima = np.zeros((n, n))
v = (cl == 1) & (alto > 0.3) & (alto < 200)
np.maximum.at(cima, (iy[v], ix[v]), alto[v])


def mascara(puntos):
    im = Image.new("L", (n, n), 0)
    ImageDraw.Draw(im).polygon([((px + MEDIO) / CELDA, (py + MEDIO) / CELDA) for px, py in puntos], fill=1)
    return np.asarray(im).astype(bool)


en_edificio = np.zeros((n, n), bool)
for e in edificios:
    m = mascara(e["puntos"])
    en_edificio |= ndimage.binary_dilation(m, iterations=2)
    h = cima[m]
    h = h[h > 2.5]
    medido = float(np.percentile(h, 85)) if h.size > 40 else None
    osm = float(e["alto_osm"]) if e["alto_osm"] else None
    plantas = float(e["plantas"]) * 3.6 if e["plantas"] else None
    e["alto"] = round(medido or osm or plantas or 10.0, 1)

# árboles: cimas de la copa fuera de los edificios, en la plaza y sus aceras
cerca = ndimage.binary_dilation(mascara(parque), iterations=int(9 / CELDA))
zona = ~ndimage.binary_dilation(en_edificio, iterations=3)
limite = np.where(cerca, 30, 20)   # lejos de la plaza, nada de más de 20 m es un árbol
copa = np.where(zona & (cima > 3.5) & (cima < limite), cima, 0)
copa = ndimage.grey_opening(copa, size=3)   # fuera cables y aristas finas
suave = ndimage.gaussian_filter(ndimage.grey_closing(copa, size=3), 2.2)
maximos = (suave == ndimage.maximum_filter(suave, size=int(7.0 / CELDA))) & (suave > 3.5)
etq, cuantos = ndimage.label(maximos)
cimas = ndimage.center_of_mass(maximos, etq, range(1, cuantos + 1))
semillas = np.array(cimas)
celdas = np.argwhere(copa > 3.5)
from scipy.spatial import cKDTree
lejos, dueno = cKDTree(semillas).query(celdas)
dueno[lejos > 14 / CELDA] = -1
arboles = []
for k, (cy, cx) in enumerate(semillas):
    mias = celdas[dueno == k]
    if len(mias) < 30:
        continue
    alturas = copa[mias[:, 0], mias[:, 1]]
    centro = mias.mean(axis=0)
    px, py = (centro[1] + 0.5) * CELDA - MEDIO, (centro[0] + 0.5) * CELDA - MEDIO
    if any(np.hypot(px - m["pos"][0], py - m["pos"][1]) < 4.5 for m in monumentos):
        continue
    arboles.append({"x": round(float(px), 2), "y": round(float(py), 2),
                    "alto": round(float(np.percentile(alturas, 96)), 1),
                    "radio": round(float(np.sqrt(len(mias) * CELDA * CELDA / np.pi)), 1)})

for m in monumentos:
    d2 = (x - m["pos"][0]) ** 2 + (y - m["pos"][1]) ** 2
    h = alto[(d2 < 4) & (cl == 1)]
    m["alto"] = round(float(np.percentile(h, 99.5)), 1) if h.size > 10 else 6.0

paso = 4
datos = {
    "medio": MEDIO, "origen_utm": [float(ox), float(oy), z0],
    "suelo": {"paso": CELDA * paso, "z": np.round(suelo[::paso, ::paso] - z0, 2).tolist()},
    "parque": parque, "edificios": edificios, "calles": calles, "monumentos": monumentos,
    "objetos": objetos, "vallas": vallas, "arboles": arboles,
}
with open(salida, "w", encoding="utf-8") as f:
    json.dump(datos, f)

# plano de control: altura sobre el suelo + contornos + árboles
todo = np.zeros((n, n))
np.maximum.at(todo, (iy, ix), np.clip(alto, 0, 40))
esc = 2
im = Image.fromarray((np.flipud(todo) * 6.3).astype(np.uint8)).resize((n * esc, n * esc), Image.NEAREST).convert("RGB")
d = ImageDraw.Draw(im)


def pix(p):
    return ((p[0] + MEDIO) / CELDA * esc, (n - (p[1] + MEDIO) / CELDA) * esc)


for e in edificios:
    d.polygon([pix(p) for p in e["puntos"]], outline=(255, 200, 0))
for c in calles:
    d.line([pix(p) for p in c["puntos"]], fill=(80, 140, 255) if c["tipo"] != "footway" else (0, 200, 200))
d.line([pix(p) for p in parque], fill=(0, 255, 0), width=2)
for a in arboles:
    px, py = pix((a["x"], a["y"]))
    r = a["radio"] / CELDA * esc
    d.ellipse([px - r, py - r, px + r, py + r], outline=(255, 0, 255))
    d.ellipse([px - 3, py - 3, px + 3, py + 3], fill=(255, 0, 255))
for m in monumentos:
    px, py = pix(m["pos"])
    d.rectangle([px - 5, py - 5, px + 5, py + 5], fill=(255, 0, 0))
    d.text((px + 8, py - 6), f'{m["nombre"]} {m["alto"]}', fill=(255, 80, 80))
im.save(plano)
print("ARBOLES", len(arboles), "| EDIFICIOS", len(edificios), "| CALLES", len(calles), "| MONUMENTOS",
      [(m["nombre"], m["pos"], m["alto"]) for m in monumentos], "| OBJETOS", len(objetos))
print("ALTOS EDIF", sorted([(e["alto"], e["nombre"][:20]) for e in edificios], reverse=True)[:8])
