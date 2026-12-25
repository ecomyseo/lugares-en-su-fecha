"""Baja los datos abiertos de San Francisco (data.sfgov.org), el relieve del USGS y OpenStreetMap.

    python -X utf8 tools/descargar.py            (lo que ya está bajado no se repite; --otra-vez lo repite)

Deja los originales en D:/dev/san-francisco-1980_dl/oficial y copias recortadas en datos/base/<capa>.geojson.
"""
import concurrent.futures as cf
import json
import sys
import time

import requests

import geo

S = requests.Session()
S.headers["User-Agent"] = "map-research/1.0"
OFI = geo.DL / "oficial"
OFI.mkdir(parents=True, exist_ok=True)
geo.BASE.mkdir(parents=True, exist_ok=True)
CERCA = (37.7888, -122.4165, 37.7950, -122.4022)          # zona del juego con margen (lat, lon mínimos; lat, lon máximos)
LEJOS = (37.7770, -122.4260, 37.8120, -122.3850)          # telón de fondo: centro financiero, colinas y muelles
CAPAS = {                                                 # nombre: (conjunto, zona)
    "edificios": ("ynuv-fyni", CERCA), "edificios_lejos": ("ynuv-fyni", LEJOS), "parcelas": ("acdm-wktn", CERCA), "arboles_calle": ("tkzw-k3nq", CERCA),
    "bordillos": ("emxt-b6yg", CERCA), "curvas": ("6d73-6c4f", CERCA), "ejes": ("3psu-pn9h", CERCA), "ejes_lejos": ("3psu-pn9h", LEJOS), "cruces": ("ybh5-27n2", CERCA),
    "senales": ("m48z-6ji4", CERCA), "estructuras": ("x5tj-txci", CERCA), "arte": ("r7bn-7v9c", CERCA), "monumentos": ("rzic-39gi", CERCA),
    "parques": ("gtr9-ntp6", CERCA), "instalaciones": ("ib5c-xgwu", CERCA), "aceras_ancho": ("4g86-grxu", CERCA), "via_publica": ("h8n7-e4ns", CERCA),
    "parquimetros": ("8vzz-qzz9", CERCA), "tranvia": ("9exe-acju", CERCA), "usos": ("c5ge-t6pj", CERCA), "rampas": ("ch9w-7kih", CERCA),
}
OTRA = "--otra-vez" in sys.argv


def pide(url, **k):
    for i in range(4):
        try:
            r = S.get(url, timeout=120, **k)
            if r.status_code == 200:
                return r
            error = f"HTTP {r.status_code}: {r.text[:160]}"
        except requests.RequestException as e:
            error = str(e)[:160]
        time.sleep(2 + 3 * i)
    raise RuntimeError(f"{url[:90]}: {error}")


def columna(conjunto):
    d = pide(f"https://data.sfgov.org/api/views/{conjunto}.json").json()
    g = [c for c in d["columns"] if c.get("dataTypeName") in ("multipolygon", "polygon", "point", "multipoint", "line", "multiline", "location")
         and not c["fieldName"].startswith(":@")]
    g.sort(key=lambda c: (c["dataTypeName"] == "location", c["fieldName"] not in ("shape", "the_geom", "geometry", "point", "location")))
    return (g[0]["fieldName"], g[0]["dataTypeName"]) if g else (None, None)


def baja(nombre):
    conjunto, (la0, lo0, la1, lo1) = CAPAS[nombre]
    destino = geo.BASE / f"{nombre}.geojson"
    if destino.exists() and not OTRA:
        return nombre, len(json.loads(destino.read_text(encoding="utf-8"))["features"]), "ya estaba"
    col, tipo = columna(conjunto)
    if not col:
        return nombre, 0, "sin geometría"
    fs, paso = [], 20000
    while True:
        donde = f"within_box({col}, {la1}, {lo0}, {la0}, {lo1})" if tipo in ("point", "location", "multipoint") else \
            f"intersects({col}, 'POLYGON(({lo0} {la0}, {lo1} {la0}, {lo1} {la1}, {lo0} {la1}, {lo0} {la0}))')"
        r = pide(f"https://data.sfgov.org/resource/{conjunto}.geojson", params={"$where": donde, "$limit": paso, "$offset": len(fs), "$order": ":id"}).json()
        fs += r["features"]
        if len(r["features"]) < paso:
            break
    destino.write_text(json.dumps({"type": "FeatureCollection", "features": fs}, ensure_ascii=False), encoding="utf-8")
    return nombre, len(fs), f"{col} ({tipo})"


def catastro():
    """Valoración municipal: año de construcción, plantas y uso, por parcela (el último año que trae cada una y el más antiguo)."""
    destino = geo.BASE / "catastro.json"
    if destino.exists() and not OTRA:
        return "catastro", len(json.loads(destino.read_text(encoding="utf-8"))), "ya estaba"
    manzanas = sorted({p.get("block_num") for p, _ in geo.capa("parcelas") if p.get("block_num")})
    filas = []
    campos = ("closed_roll_year,property_location,parcel_number,block,lot,use_definition,property_class_code_definition,year_property_built,"
              "number_of_stories,number_of_units,number_of_rooms,property_area,basement_area,lot_area,lot_depth,lot_frontage,construction_type")
    for i in range(0, len(manzanas), 12):
        lista = ",".join(f"'{m}'" for m in manzanas[i:i + 12])
        for ano in ("2007", "2015", "2023"):
            filas += pide("https://data.sfgov.org/resource/wv5m-vpq2.json", params={
                "$select": campos, "$where": f"block in({lista}) and closed_roll_year='{ano}'", "$limit": 50000}).json()
    destino.write_text(json.dumps(filas, ensure_ascii=False), encoding="utf-8")
    return "catastro", len(filas), f"{len(manzanas)} manzanas"


def relieve(nombre, x0, y0, x1, y1, paso):
    """Modelo del suelo (sin edificios) del USGS, 3DEP, remuestreado en metros locales."""
    import cv2
    import numpy as np
    destino = geo.BASE / f"{nombre}.npz"
    if destino.exists() and not OTRA:
        return nombre, 0, "ya estaba"
    w, h = int(round((x1 - x0) / paso)), int(round((y1 - y0) / paso))
    r = pide("https://elevation.nationalmap.gov/arcgis/rest/services/3DEPElevation/ImageServer/exportImage", params={
        "bbox": f"{geo.OX + x0},{geo.OY + y0},{geo.OX + x1},{geo.OY + y1}", "bboxSR": 26910, "imageSR": 26910, "size": f"{w},{h}", "format": "tiff",
        "pixelType": "F32", "interpolation": "RSP_BilinearInterpolation", "f": "image"})
    (OFI / f"{nombre}.tif").write_bytes(r.content)
    a = cv2.imdecode(np.frombuffer(r.content, np.uint8), cv2.IMREAD_UNCHANGED).astype(np.float32)
    assert a.shape == (h, w), a.shape
    np.savez_compressed(destino, a=a, x0=x0, y1=y1, paso=paso)
    return nombre, a.size, f"{a.min():.1f} a {a.max():.1f} m"


def osm():
    destino = OFI / "osm.json"
    if destino.exists() and not OTRA:
        return "osm", destino.stat().st_size, "ya estaba"
    la0, lo0, la1, lo1 = CERCA
    q = f"[out:json][timeout:90];(nwr({la0},{lo0},{la1},{lo1}););out geom;"
    for url in ("https://overpass-api.de/api/interpreter", "https://overpass.kumi.systems/api/interpreter"):
        try:
            r = S.post(url, data={"data": q}, timeout=150)
            if r.status_code == 200 and r.content[:1] == b"{":
                destino.write_bytes(r.content)
                return "osm", len(r.json()["elements"]), url
        except requests.RequestException:
            pass
    return "osm", 0, "FALLO"


def main():
    with cf.ThreadPoolExecutor(8) as ex:
        tareas = [ex.submit(baja, n) for n in CAPAS] + [ex.submit(osm), ex.submit(relieve, "terreno", -620, -330, 620, 330, .5),
                                                        ex.submit(relieve, "terreno_lejos", -3000, -3000, 5000, 3000, 5.0)]
        for t in cf.as_completed(tareas):
            try:
                print(*t.result(), sep=" | ", flush=True)
            except Exception as e:
                print("FALLO", type(e).__name__, str(e)[:300], flush=True)
    try:
        print(*catastro(), sep=" | ")
    except Exception as e:
        print("FALLO catastro", str(e)[:300])


if __name__ == "__main__":
    main()
