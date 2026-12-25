"""OpenStreetMap de Central Park sur y sus dos frentes -> osm.json: {nodos:{id:[lon,lat]}, vias:[{id,tags,nodos}], puntos:[{id,lon,lat,tags}]}.

Trocea el área porque la API oficial limita a 50.000 nodos por petición.
"""
import json
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor

import requests

S, W, N, E = 40.759, -73.988, 40.7905, -73.955
NX, NY = 6, 6
H = {"User-Agent": "map-research/1.0"}


def trozo(p):
    i, j = p
    w, s = W + (E - W) * i / NX, S + (N - S) * j / NY
    r = requests.get("https://api.openstreetmap.org/api/0.6/map", params={"bbox": f"{w},{s},{w + (E - W) / NX},{s + (N - S) / NY}"},
                     headers=H, timeout=55)
    return p, r.status_code, r.content


nodos, vias, puntos, malos = {}, {}, {}, []
with ThreadPoolExecutor(3) as ex:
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
          open("D:/dev/central-park-1981_dl/osm.json", "w", encoding="utf-8"))
print("nodos", len(nodos), "vías", len(vias), "puntos", len(puntos), "trozos fallidos", malos)
