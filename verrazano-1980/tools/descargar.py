"""Baja los datos públicos del entorno del puente Verrazano (lado de Brooklyn) a D:/dev/verrazano-1980_dl.

Centro del encargo: 40.61096 N, 74.03397 O. Zona jugable: 2 km2 (cuadrado de 1.414 m); se baja con margen.
Uso: python -I descargar.py [capa ...]
"""
import json
import math
import sys
from concurrent.futures import ThreadPoolExecutor
from io import BytesIO
from pathlib import Path

import requests
from PIL import Image

LAT, LON = 40.61096, -74.03397
MARGEN = 1100.0
SAL = Path("D:/dev/verrazano-1980_dl")
S = requests.Session()
S.headers["User-Agent"] = "Mozilla/5.0 (map research)"
dlat = MARGEN / 111050.0
dlon = MARGEN / (111320.0 * math.cos(math.radians(LAT)))
N, SUR, O, E = LAT + dlat, LAT - dlat, LON - dlon, LON + dlon

SOCRATA = {"edificios": ("5zhs-2jue", "the_geom"), "calzada": ("i36f-5ih7", "the_geom"), "bordillos": ("5xvt-8cbk", "the_geom"),
           "aceras": ("52n9-sdep", "the_geom"), "borde_pavimento": ("vs44-rznx", "the_geom"), "aparcamientos": ("7cgt-uhhz", "the_geom"),
           "parques": ("y6ja-fw4f", "the_geom"), "agua": ("pjs3-c3z5", "the_geom"), "muelles": ("6hbv-tek4", "the_geom"),
           "muros": ("s2pi-ccum", "the_geom"), "estructuras_via": ("r9cu-9r7b", "the_geom"), "medianas": ("ees7-4ufv", "the_geom"),
           "varios": ("92m5-3pwp", "the_geom"), "orilla": ("59xk-wagz", "the_geom"), "cotas": ("9uxf-ng6q", "the_geom"),
           "ejes": ("inkn-q76z", "the_geom"), "hidrantes": ("5bgh-vtsn", "the_geom"), "arboles_parques": ("hn5i-inap", "geometry"),
           "senderos": ("vjbm-hsyr", "shape")}


def socrata(nombre, ident, geom):
    filas, salto = [], 0
    while True:
        r = S.get(f"https://data.cityofnewyork.us/resource/{ident}.geojson",
                  params={"$where": f"intersects({geom},'POLYGON(({O} {SUR},{E} {SUR},{E} {N},{O} {N},{O} {SUR}))')",
                          "$limit": 20000, "$offset": salto}, timeout=300)          # within_box dejaba fuera lo que cruza el borde: Shore Road, Belt Parkway
        if r.status_code != 200:
            print(nombre, ident, "ERROR", r.status_code, r.text[:300])
            return
        f = r.json()["features"]
        filas += f
        if len(f) < 20000:
            break
        salto += 20000
    (SAL / f"{nombre}.geojson").write_text(json.dumps({"type": "FeatureCollection", "features": filas}), encoding="utf-8")
    print(nombre, len(filas), list(filas[0]["properties"])[:16] if filas else "")


def tabla(nombre, ident, donde):
    r = S.get(f"https://data.cityofnewyork.us/resource/{ident}.json", params={"$where": donde, "$limit": 50000}, timeout=300)
    if r.status_code != 200:
        print(nombre, "ERROR", r.status_code, r.text[:300])
        return
    d = r.json()
    (SAL / f"{nombre}.json").write_text(json.dumps(d), encoding="utf-8")
    print(nombre, len(d), list(d[0])[:40] if d else "")


def teselas(nombre, plantilla, z, margen):
    """Mosaico de teselas web con su encuadre exacto en Web Mercator."""
    R = 6378137.0
    k = 1 / math.cos(math.radians(LAT))
    cx, cy = math.radians(LON) * R, math.asinh(math.tan(math.radians(LAT))) * R
    n, media = 2 ** z, math.pi * R
    paso = 2 * media / n
    x0, x1 = int((cx - margen * k + media) / paso), int((cx + margen * k + media) / paso)
    y0, y1 = int((media - cy - margen * k) / paso), int((media - cy + margen * k) / paso)
    lienzo = Image.new("RGB", ((x1 - x0 + 1) * 256, (y1 - y0 + 1) * 256))
    fallos = 0

    def una(p):
        x, y = p
        for _ in range(3):
            try:
                r = S.get(plantilla.format(z=z, x=x, y=y), timeout=60)
                if r.status_code == 200 and "html" not in r.headers.get("content-type", ""):
                    return x, y, Image.open(BytesIO(r.content)).convert("RGB")
            except (requests.RequestException, OSError):
                pass
        return x, y, None

    with ThreadPoolExecutor(6) as ex:
        for x, y, im in ex.map(una, [(x, y) for x in range(x0, x1 + 1) for y in range(y0, y1 + 1)]):
            if im is None:
                fallos += 1
            else:
                lienzo.paste(im, ((x - x0) * 256, (y - y0) * 256))
    lienzo.save(SAL / f"{nombre}.png")
    (SAL / f"{nombre}.json").write_text(json.dumps({"mx0": x0 * paso - media, "my1": media - y0 * paso, "mpp": paso / 256,
                                                    "ancho": lienzo.width, "alto": lienzo.height}))
    print(nombre, lienzo.size, "teselas sin foto:", fallos, "m/píxel real:", round(paso / 256 / k, 3))


def osm():
    s, w, n, e = 40.592, -74.075, 40.6215, -74.0165
    q = f"[out:json][timeout:180];(way({s},{w},{n},{e});relation({s},{w},{n},{e})[\"type\"=\"multipolygon\"];node({s},{w},{n},{e})[~\".\"~\".\"];);out body geom;"
    r = S.post("https://overpass-api.de/api/interpreter", data={"data": q}, timeout=300)
    if r.status_code != 200:
        print("osm ERROR", r.status_code, r.text[:200])
        return
    (SAL / "osm.json").write_bytes(r.content)
    print("osm", len(r.json()["elements"]))


def terreno(nombre, margen, px, lat=LAT, lon=LON):
    """Modelo del terreno 3DEP en UTM 18N."""
    from pyproj import Transformer
    x, y = Transformer.from_crs("EPSG:4326", "EPSG:26918", always_xy=True).transform(lon, lat)
    r = S.get("https://elevation.nationalmap.gov/arcgis/rest/services/3DEPElevation/ImageServer/exportImage",
              params={"bbox": f"{x - margen},{y - margen},{x + margen},{y + margen}", "bboxSR": 26918, "imageSR": 26918,
                      "size": f"{px},{px}", "format": "tiff", "pixelType": "F32", "interpolation": "RSP_BilinearInterpolation",
                      "f": "image"}, timeout=300)
    (SAL / f"{nombre}.tif").write_bytes(r.content)
    print(nombre, r.status_code, r.headers.get("content-type"), len(r.content))


CAPAS = {k: (lambda k=k, v=v: socrata(k, *v)) for k, v in SOCRATA.items()}
CAPAS["pluto"] = lambda: tabla("pluto", "64uk-42ks", f"latitude between {SUR} and {N} and longitude between {O} and {E}")
CAPAS["arboles1995"] = lambda: tabla("arboles1995", "kyad-zm4j", f"latitude between {SUR} and {N} and longitude between {O} and {E}")
CAPAS["arboles2015"] = lambda: tabla("arboles2015", "uvpi-gqnh", f"latitude between {SUR} and {N} and longitude between {O} and {E}")
CAPAS["osm"] = osm
CAPAS["terreno"] = lambda: terreno("terreno", 1000.0, 2000)
CAPAS["terreno_lejos"] = lambda: terreno("terreno_lejos", 6000.0, 1500)
ARC = "https://tiles.arcgis.com/tiles/yG5s3afENB5iO9fj/arcgis/rest/services/{}/MapServer/tile/{{z}}/{{y}}/{{x}}"
CAPAS["foto1951"] = lambda: teselas("foto1951", ARC.format("NYC_Orthos_1951"), 19, 1000)
CAPAS["foto1996"] = lambda: teselas("foto1996", ARC.format("Ortho_1996_Mosaic"), 19, 1000)
CAPAS["foto2001"] = lambda: teselas("foto2001", ARC.format("NYC_Orthos_2001_2"), 19, 1000)
CAPAS["foto2006"] = lambda: teselas("foto2006", ARC.format("NYC_Orthos_2006"), 19, 1000)

SAL.mkdir(exist_ok=True)
for capa in sys.argv[1:] or CAPAS:
    try:
        CAPAS[capa]()
    except Exception as fallo:  # una capa caída no debe parar las demás; se ve en la salida
        print(capa, "ERROR", type(fallo).__name__, str(fallo)[:200])
