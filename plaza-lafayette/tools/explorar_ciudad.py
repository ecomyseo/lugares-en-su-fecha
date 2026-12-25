"""Mira qué publican los servidores de mapas (capas, campos, resolución) sin bajar datos.

Uso: python -I explorar_ciudad.py <url_de_servicio_o_carpeta> [...]
"""
import json
import sys
import urllib.request


def pedir(url):
    sep = "&" if "?" in url else "?"
    pet = urllib.request.Request(url + sep + "f=json", headers={"User-Agent": "plaza-model/1.0"})
    try:
        cuerpo = urllib.request.urlopen(pet, timeout=40).read()
    except Exception as e:  # noqa: BLE001
        return {"fallo": str(e)[:120]}
    try:
        return json.loads(cuerpo)
    except ValueError:
        return {"fallo": "no es JSON: " + cuerpo[:80].decode("latin-1")}


for url in sys.argv[1:]:
    d = pedir(url)
    print("==", url)
    if "fallo" in d or "error" in d:
        print("  ", d.get("fallo") or d.get("error"))
        continue
    if d.get("folders") or d.get("services"):
        print("   carpetas", d.get("folders"))
        print("   servicios", [f"{s['name']}:{s['type']}" for s in d.get("services", [])])
    for clave in ("serviceDescription", "copyrightText", "pixelSizeX", "pixelSizeY", "bandCount", "capabilities",
                  "singleFusedMapCache", "maxImageWidth", "maxImageHeight"):
        if d.get(clave) not in (None, ""):
            print("  ", clave, "=", str(d[clave])[:160])
    if d.get("extent"):
        e = d["extent"]
        print("   extensión", [round(e[k]) for k in ("xmin", "ymin", "xmax", "ymax")], e.get("spatialReference"))
    if d.get("tileInfo"):
        lods = d["tileInfo"].get("lods", [])
        print("   teselas hasta nivel", lods[-1]["level"] if lods else None, "resolución", lods[-1]["resolution"] if lods else None)
    for capa in d.get("layers", []):
        campos = [f["name"] for f in (capa.get("fields") or [])]
        print("   capa", capa["id"], capa["name"], capa.get("geometryType", ""), campos[:16] if campos else "")
