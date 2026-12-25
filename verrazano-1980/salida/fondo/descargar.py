"""Datos del fondo lejano -> D:/dev/verrazano-1980_dl/fondo/.   python salida/fondo/descargar.py

Edificios de NYC Open Data (huella, altura y año), costa y calles de OpenStreetMap (Overpass) y relieve USGS 3DEP a ±16 km."""
import json
import sys
import time
from pathlib import Path

import requests

sys.path.insert(0, "D:/dev/verrazano-1980/tools")
import geo  # noqa: E402

SAL = geo.DL / "fondo"
SAL.mkdir(exist_ok=True)
S = requests.Session()
S.headers["User-Agent"] = "bridge-model/1.0"


def edificios(nombre, s, o, n, e):
    f = SAL / f"{nombre}.json"
    if f.exists():
        return
    out, salto = [], 0
    while True:
        r = S.get("https://data.cityofnewyork.us/resource/5zhs-2jue.geojson",
                  params={"$where": f"intersects(the_geom,'POLYGON(({o} {s},{e} {s},{e} {n},{o} {n},{o} {s}))')",
                          "$select": "the_geom,height_roof,construction_year", "$order": ":id", "$limit": 30000, "$offset": salto}, timeout=300)
        if r.status_code != 200:
            raise SystemExit(f"{nombre}: {r.status_code} {r.text[:300]}")
        x = r.json()["features"]
        for q in x:
            g, p = q["geometry"], q["properties"]
            if not g:
                continue
            polis = g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]
            anillo = max((a[0] for a in polis), key=len)
            out.append([[[round(a, 6), round(b, 6)] for a, b in anillo], float(p.get("height_roof") or 0), int(float(p.get("construction_year") or 0))])
        print(nombre, len(out), flush=True)
        if len(x) < 30000:
            break
        salto += 30000
    f.write_text(json.dumps(out), encoding="utf-8")


def overpass(nombre, cuerpo):
    f = SAL / f"{nombre}.json"
    if f.exists():
        return
    q = f"[out:json][timeout:240];({cuerpo});out body geom;"
    for i in range(6):
        url = ("https://overpass-api.de/api/interpreter", "https://overpass.kumi.systems/api/interpreter")[i % 2]
        try:
            r = S.post(url, data={"data": q}, timeout=300)
            if r.status_code == 200:
                el = r.json()["elements"]
                f.write_text(json.dumps(el), encoding="utf-8")
                print(nombre, len(el), flush=True)
                return
            print(nombre, "respuesta", r.status_code, flush=True)
        except (requests.RequestException, ValueError) as err:
            print(nombre, type(err).__name__, flush=True)
        time.sleep(20 + 15 * i)
    print(nombre, "SIN BAJAR")


def terreno(nombre, margen, px):
    f = SAL / f"{nombre}.tif"
    if f.exists():
        return
    r = S.get("https://elevation.nationalmap.gov/arcgis/rest/services/3DEPElevation/ImageServer/exportImage",
              params={"bbox": f"{geo.OX - margen},{geo.OY - margen},{geo.OX + margen},{geo.OY + margen}", "bboxSR": 26918, "imageSR": 26918,
                      "size": f"{px},{px}", "format": "tiff", "pixelType": "F32", "interpolation": "RSP_BilinearInterpolation", "f": "image"}, timeout=300)
    print(nombre, r.status_code, r.headers.get("content-type"), len(r.content))
    f.write_bytes(r.content)


terreno("terreno_horizonte", 20000, 2500)

overpass("costa", 'way["natural"="coastline"](40.38,-74.30,40.80,-73.74);')
VIAS = '["highway"~"^(motorway|motorway_link|trunk|trunk_link|primary|primary_link|secondary|tertiary|residential|unclassified)$"]'
overpass("calles_si", f"way{VIAS}(40.560,-74.130,40.650,-74.050);")
overpass("calles_nj", f"way{VIAS}(40.640,-74.130,40.720,-74.030);")
overpass("calles_bk", f"way{VIAS}(40.570,-74.045,40.700,-73.950);")
SUELOS = ('way["natural"~"^(wood|beach|wetland|sand|scrub)$"]({b});way["landuse"~"^(forest|cemetery|grass|industrial|military|railway)$"]({b});'
          'way["leisure"~"^(park|golf_course|marina)$"]({b});way["man_made"~"^(pier|breakwater|groyne)$"]({b});'
          'relation["leisure"="park"]({b});relation["natural"="wood"]({b});')
overpass("suelos_si", SUELOS.format(b="40.560,-74.130,40.650,-74.050"))
overpass("suelos_bahia", SUELOS.format(b="40.640,-74.130,40.720,-73.995"))
overpass("suelos_bk", SUELOS.format(b="40.570,-74.045,40.700,-73.950"))
overpass("libertad", 'nwr(40.6875,-74.0480,40.6925,-74.0420);')

edificios("edificios_si", 40.560, -74.110, 40.648, -74.050)
edificios("edificios_bk", 40.568, -74.045, 40.700, -73.955)
