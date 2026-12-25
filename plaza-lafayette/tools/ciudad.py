"""Datos oficiales de la zona, pasados a metros del mapa (x este, y norte, origen en el monumento a Clay).

Ayuntamiento de Nueva Orleans (maps.nola.gov): inventario de árboles, farolas, semáforos, borde de calzada,
edificios y parques. USGS (dominio público): ortofoto NAIP de 4 bandas (rojo, verde, azul, infrarrojo).

Uso: python -I ciudad.py <plaza.json> <carpeta_descargas> <salida.json>
"""
import json
import os
import sys
import urllib.parse
import urllib.request
from collections import Counter

NOLA = "https://maps.nola.gov/server/rest/services/"
CAPAS = {
    "arboles": ("Basemap/TreeSpecies/MapServer/1", "BOTANICAL,COMMON"),
    "farolas": ("Infrastructure/Streetligths/MapServer/0", "*"),
    "farolas_b": ("Infrastructure/Infrastructure_Layers/MapServer/3", "*"),
    "farolas_c": ("Infrastructure/Infrastructure_Layers/MapServer/1", "*"),
    "semaforos": ("Infrastructure/Infrastructure_Layers/MapServer/2", "*"),
    "calzada": ("Basemap/Basemap/MapServer/2", "OBJECTID"),
    "edificios": ("Basemap/Basemap/MapServer/4", "OBJECTID,BUILDINGID"),
    "parques": ("Basemap/Basemap/MapServer/13", "NAME,TYPE"),
    "ejes": ("Basemap/Basemap/MapServer/5", "FULLNAME"),
}
NAIP = "https://imagery.nationalmap.gov/arcgis/rest/services/USGSNAIPImagery/ImageServer/exportImage"
MEDIO = 200.0       # metros a cada lado del origen
AGENTE = {"User-Agent": "plaza-model/1.0"}


def bajar(url, params, destino):
    if not os.path.exists(destino):
        pet = urllib.request.Request(url + "?" + urllib.parse.urlencode(params), headers=AGENTE)
        datos = urllib.request.urlopen(pet, timeout=120).read()
        with open(destino, "wb") as fh:
            fh.write(datos)
    return destino


def main():
    plaza, descargas, salida = sys.argv[1:4]
    ox, oy = json.load(open(plaza, encoding="utf-8"))["origen_utm"][:2]
    os.makedirs(descargas, exist_ok=True)
    caja = f"{ox - MEDIO},{oy - MEDIO},{ox + MEDIO},{oy + MEDIO}"
    res = {}
    for nombre, (ruta, campos) in CAPAS.items():
        # 26915 = NAD83 / UTM 15N: el servidor solo cambia de proyección, sin cambio de datum
        q = {"geometry": caja, "geometryType": "esriGeometryEnvelope", "inSR": 26915, "outSR": 26915,
             "spatialRel": "esriSpatialRelIntersects", "outFields": campos, "returnGeometry": "true", "f": "json"}
        try:
            d = json.load(open(bajar(NOLA + ruta + "/query", q, f"{descargas}/{nombre}.json"), encoding="utf-8"))
        except Exception as e:  # noqa: BLE001
            print(nombre, "FALLO", str(e)[:100])
            continue
        if "error" in d:
            print(nombre, "ERROR", d["error"])
            os.remove(f"{descargas}/{nombre}.json")
            continue
        lista = []
        for f in d.get("features", []):
            g, a = f.get("geometry") or {}, f.get("attributes") or {}
            a = {k: v for k, v in a.items() if v not in (None, "", " ") and not k.lower().startswith(("shape", "globalid"))}
            if "x" in g:
                lista.append({"x": round(g["x"] - ox, 2), "y": round(g["y"] - oy, 2), **a})
            else:
                for tira in g.get("rings") or g.get("paths") or []:
                    lista.append({"puntos": [[round(px - ox, 2), round(py - oy, 2)] for px, py in tira], **a})
        res[nombre] = lista
        print(nombre, len(lista), "(límite alcanzado)" if d.get("exceededTransferLimit") else "")
    json.dump(res, open(salida, "w", encoding="utf-8"), ensure_ascii=False)
    print("especies", Counter(a.get("COMMON") for a in res.get("arboles", [])).most_common())
    for clave in ("farolas", "farolas_b", "farolas_c"):
        if res.get(clave):
            print(clave, "campos", sorted(res[clave][0].keys()))

    # ortofoto: 0,15 m por píxel (el vuelo es de 0,3 m), norte arriba, las cuatro bandas
    lado = int(2 * MEDIO / 0.15)
    q = {"bbox": caja, "bboxSR": 26915, "imageSR": 26915, "size": f"{lado},{lado}", "format": "tiff", "pixelType": "U8",
         "interpolation": "RSP_BilinearInterpolation", "bandIds": "0,1,2,3", "f": "image"}
    try:
        ruta = bajar(NAIP, q, f"{descargas}/naip.tif")
        print("ortofoto", ruta, os.path.getsize(ruta), "bytes")
    except Exception as e:  # noqa: BLE001
        print("ortofoto FALLO", str(e)[:120])


main()
