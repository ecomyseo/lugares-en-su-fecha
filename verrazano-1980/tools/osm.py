"""OpenStreetMap del puente y las dos orillas -> osm.json: {nodos:{id:[lon,lat]}, vias:[{id,tags,nodos}], puntos:[{id,lon,lat,tags}]}.

Trocea el área porque la API oficial limita a 50.000 nodos por petición.
"""
import json
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor

import requests

S, W, N, E = 40.594, -74.072, 40.6215, -74.018
NX, NY = 6, 4
H = {"User-Agent": "map-research/1.0"}


def trozo(p):
    i, j = p
    w, s = W + (E - W) * i / NX, S + (N - S) * j / NY
    r = requests.get("https://api.openstreetmap.org/api/0.6/map", params={"bbox": f"{w},{s},{w + (E - W) / NX},{s + (N - S) / NY}"},
                     headers=H, timeout=55)
    return p, r.status_code, r.content


nodos, vias, puntos, malos = {}, {}, {}, []
with ThreadPoolExecutor(4) as ex:
    for p, c, b in ex.map(trozo, [(i, j) for i in range(NX) for j in range(NY)]):
        if c != 200:
            malos.append((p, c, b[:80]))
            continue
        raiz = ET.fromstring(b)
        for n in raiz.findall("node"):
            nodos[n.get("id")] = [float(n.get("lon")), float(n.get("lat"))]
            t = {x.get("k"): x.get("v") for x in n.findall("tag")}
            if t:
                puntos[n.get("id")] = {"id": n.get("id"), "lon": float(n.get("lon")), "lat": float(n.get("lat")), "tags": t}
        for v in raiz.findall("way"):
            vias[v.get("id")] = {"id": v.get("id"), "tags": {x.get("k"): x.get("v") for x in v.findall("tag")},
                                 "nodos": [r.get("ref") for r in v.findall("nd")]}
json.dump({"nodos": nodos, "vias": list(vias.values()), "puntos": list(puntos.values())},
          open("D:/dev/verrazano-1980_dl/osm.json", "w", encoding="utf-8"))
print("nodos", len(nodos), "vías", len(vias), "puntos", len(puntos), "trozos fallidos", malos)
for v in vias.values():
    n = v["tags"].get("name", "") + v["tags"].get("bridge:name", "")
    if "erraz" in n and "highway" in v["tags"] or v["tags"].get("man_made") == "bridge":
        print(v["id"], len(v["nodos"]), {k: x for k, x in v["tags"].items() if k in ("name", "highway", "layer", "lanes", "man_made", "oneway")})
