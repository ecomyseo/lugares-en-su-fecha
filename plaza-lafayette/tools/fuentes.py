"""Consulta las fuentes abiertas de Lafayette Square: OpenStreetMap, LiDAR del USGS y fotos libres."""
import collections
import json
import sys
import urllib.parse
import urllib.request

BBOX = (29.9470, -90.0722, 29.9497, -90.0686)  # sur, oeste, norte, este: plaza y calles que entran y salen
UA = {"User-Agent": "modelado-3d/1.0"}


def pedir(url, datos=None):
    req = urllib.request.Request(url, data=datos, headers=UA)
    with urllib.request.urlopen(req, timeout=90) as r:
        return json.load(r)


def osm(destino):
    s, o, n, e = BBOX
    consulta = f"[out:json][timeout:60];(nwr({s},{o},{n},{e}););out geom;"
    d = pedir("https://overpass-api.de/api/interpreter", urllib.parse.urlencode({"data": consulta}).encode())
    with open(destino, "w", encoding="utf-8") as f:
        json.dump(d, f)
    c = collections.Counter()
    for el in d["elements"]:
        t = el.get("tags", {})
        for k in ("natural", "building", "highway", "historic", "amenity", "leisure", "man_made"):
            if k in t:
                c[f"{k}={t[k]}"] += 1
    print("OSM:", dict(c.most_common(25)))


def lidar(destino):
    s, o, n, e = BBOX
    q = urllib.parse.urlencode({"datasets": "Lidar Point Cloud (LPC)", "bbox": f"{o},{s},{e},{n}", "max": 30})
    d = pedir("https://tnmaccess.nationalmap.gov/api/v1/products?" + q)
    with open(destino, "w", encoding="utf-8") as f:
        json.dump(d, f)
    for it in d.get("items", []):
        print("LIDAR:", it.get("title"), "|", it.get("publicationDate"), "|",
              round((it.get("sizeInBytes") or 0) / 1e6), "MB |", it.get("downloadURL"))


def fotos(destino):
    s, o, n, e = BBOX
    q = urllib.parse.urlencode({"lat": (s + n) / 2, "lng": (o + e) / 2, "radius": 220, "itemsPerPage": 500})
    d = pedir("https://api.openstreetcam.org/2.0/photo/?" + q)
    with open(destino, "w", encoding="utf-8") as f:
        json.dump(d, f)
    datos = d.get("result", {}).get("data", [])
    print("FOTOS KartaView:", len(datos), "| años:",
          dict(collections.Counter(str(x.get("shotDate", ""))[:4] for x in datos)))


if __name__ == "__main__":
    salida = sys.argv[1]
    for nombre, fn in (("osm.json", osm), ("lidar.json", lidar), ("kartaview.json", fotos)):
        try:
            fn(f"{salida}/{nombre}")
        except Exception as ex:
            print("FALLO", nombre, type(ex).__name__, ex)
