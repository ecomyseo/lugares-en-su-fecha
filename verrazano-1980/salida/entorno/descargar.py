"""Baja los datos públicos del Brooklyn vecino (rectángulo x -1300..2800, y -2800..2800 de tools/geo.py)
a D:/dev/verrazano-1980_dl/entorno. Uso: python descargar.py [capa ...]"""
import json
import sys
import time
from pathlib import Path

import requests

sys.path.insert(0, "D:/dev/verrazano-1980/tools")
import geo  # noqa: E402

SAL = geo.DL / "entorno"
SAL.mkdir(exist_ok=True)
X0, Y0, X1, Y1 = -1300.0, -2800.0, 2800.0, 2800.0
_lon, _lat = geo.a_grados([X0, X1], [Y0, Y1])
O, E, SUR, N = float(_lon[0]), float(_lon[1]), float(_lat[0]), float(_lat[1])
S = requests.Session()
S.headers["User-Agent"] = "map-research/1.0"


def socrata(nombre, ident, geom):
    filas = []
    while True:
        r = S.get(f"https://data.cityofnewyork.us/resource/{ident}.geojson", timeout=300, params={
            "$where": f"intersects({geom},'POLYGON(({O} {SUR},{E} {SUR},{E} {N},{O} {N},{O} {SUR}))')",
            "$limit": 20000, "$offset": len(filas), "$order": ":id"})
        r.raise_for_status()
        f = r.json()["features"]
        filas += f
        if len(f) < 20000:
            break
    (SAL / f"{nombre}.geojson").write_text(json.dumps({"type": "FeatureCollection", "features": filas}), encoding="utf-8")
    print(nombre, len(filas), flush=True)


def arboles1995():
    r = S.get("https://data.cityofnewyork.us/resource/kyad-zm4j.json", timeout=300, params={
        "$where": f"latitude between {SUR} and {N} and longitude between {O} and {E}", "$limit": 50000})
    r.raise_for_status()
    (SAL / "arboles1995.json").write_text(r.text, encoding="utf-8")
    print("arboles1995", len(r.json()))


def osm():
    """Por trozos: el servidor público rechaza la consulta entera cuando va cargado."""
    claves = ("highway", "leisure", "landuse", "natural", "man_made", "railway", "amenity", "golf")
    vias, n = {}, 3
    for i in range(n * n):
        s, w = SUR + (N - SUR) * (i // n) / n, O + (E - O) * (i % n) / n
        b = f"{s},{w},{s + (N - SUR) / n},{w + (E - O) / n}"
        q = "[out:json][timeout:90];(" + "".join(f'way["{k}"]({b});' for k in claves) + ");out tags geom;"
        for intento in range(20):
            url = ("https://overpass-api.de/api/interpreter", "https://overpass.kumi.systems/api/interpreter",
                   "https://maps.mail.ru/osm/tools/overpass/api/interpreter")[intento % 3]
            try:
                d = S.post(url, data={"data": q}, timeout=150).json()
                if "remark" not in d:
                    break
            except (requests.RequestException, ValueError):
                pass
            time.sleep(15)
        else:
            raise RuntimeError(f"Overpass no responde para el trozo {i}")
        vias.update({e["id"]: e for e in d["elements"]})
        print("osm trozo", i, len(d["elements"]), flush=True)
    (SAL / "osm.json").write_text(json.dumps({"elements": list(vias.values())}), encoding="utf-8")
    print("osm", len(vias))


def terreno():
    """3DEP en UTM 18N, 2 m por píxel."""
    r = S.get("https://elevation.nationalmap.gov/arcgis/rest/services/3DEPElevation/ImageServer/exportImage", timeout=400, params={
        "bbox": f"{geo.OX + X0},{geo.OY + Y0},{geo.OX + X1},{geo.OY + Y1}", "bboxSR": 26918, "imageSR": 26918,
        "size": f"{int((X1 - X0) / 2)},{int((Y1 - Y0) / 2)}", "format": "tiff", "pixelType": "F32",
        "interpolation": "RSP_BilinearInterpolation", "f": "image"})
    r.raise_for_status()
    (SAL / "terreno.tif").write_bytes(r.content)
    print("terreno", r.headers.get("content-type"), len(r.content))


CAPAS = {k: (lambda k=k, v=v: socrata(k, *v)) for k, v in {
    "edificios": ("5zhs-2jue", "the_geom"), "calzada": ("i36f-5ih7", "the_geom"), "parques": ("y6ja-fw4f", "the_geom"),
    "medianas": ("ees7-4ufv", "the_geom"), "aparcamientos": ("7cgt-uhhz", "the_geom"), "muelles": ("6hbv-tek4", "the_geom"),
    "ejes": ("inkn-q76z", "the_geom"), "orilla": ("59xk-wagz", "the_geom")}.items()}
CAPAS.update(arboles1995=arboles1995, osm=osm, terreno=terreno)

for capa in sys.argv[1:] or CAPAS:
    try:
        CAPAS[capa]()
    except Exception as fallo:  # una capa caída no debe parar las demás; se ve en la salida
        print(capa, "ERROR", type(fallo).__name__, str(fallo)[:300], flush=True)
