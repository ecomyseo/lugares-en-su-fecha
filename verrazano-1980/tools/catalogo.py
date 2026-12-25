"""Localiza en el portal de datos abiertos de Nueva York las capas que hacen falta y prueba los servicios de ortofoto.

Uso: python -I catalogo.py
"""
import requests

S = requests.Session()
S.headers["User-Agent"] = "Mozilla/5.0 (map research)"
BUSCAR = ["building footprints", "roadbed planimetric", "sidewalk planimetric", "curb planimetric", "pavement edge",
          "parking lot planimetric", "open space parks planimetric", "hydrography planimetric", "retaining wall",
          "transportation structure planimetric", "median planimetric", "street tree census 1995", "street tree census 2005",
          "forestry tree points", "PLUTO", "elevation points", "contours", "shoreline", "monuments parks",
          "street centerline", "hydrants", "miscellaneous structure", "boardwalk", "walking path parks"]
for q in BUSCAR:
    r = S.get("https://api.us.socrata.com/api/catalog/v1",
              params={"domains": "data.cityofnewyork.us", "q": q, "limit": 5}, timeout=60)
    print("==", q)
    for x in r.json().get("results", []):
        d = x["resource"]
        print("  ", d["id"], d["type"], d["name"][:70], "|", (d.get("data_updated_at") or "")[:10])

print("== ortofotos")
Z, X, Y = 17, 38580, 49320
import math
lat, lon = 40.61096, -74.03397
n = 2 ** Z
X = int((lon + 180) / 360 * n)
Y = int((1 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2 * n)
for anio in ("1924", "1951", "1996", "2001-2", "2004", "2006"):
    for plantilla in ("https://maps.nyc.gov/xyz/1.0.0/photo/{a}/{z}/{x}/{y}.png8",
                      "https://tiles.arcgis.com/tiles/yG5s3afENB5iO9fj/arcgis/rest/services/NYC_Orthos_-_{a}/MapServer/tile/{z}/{y}/{x}",
                      "https://tiles.arcgis.com/tiles/yG5s3afENB5iO9fj/arcgis/rest/services/NYC_Orthos_{a}/MapServer/tile/{z}/{y}/{x}"):
        u = plantilla.format(a=anio, z=Z, x=X, y=Y)
        try:
            r = S.get(u, timeout=30)
            print(anio, r.status_code, r.headers.get("content-type"), len(r.content), u)
        except requests.RequestException as e:
            print(anio, "sin respuesta", type(e).__name__, u)
r = S.get("https://tiles.arcgis.com/tiles/yG5s3afENB5iO9fj/arcgis/rest/services?f=json", timeout=60)
print(r.status_code, [s["name"] for s in r.json().get("services", []) if "rtho" in s["name"]][:40])
