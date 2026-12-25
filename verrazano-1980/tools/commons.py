"""Fotos libres de Wikimedia Commons: puente, parque, fuerte y barrio, con autor y licencia.

Uso: python commons.py listar | bajar <fichero_con_titulos>
Va de una en una y respeta el Retry-After: la API corta a quien pide seguido. Guarda la lista tras cada consulta.
"""
import json
import re
import sys
import time
from pathlib import Path

import requests

SAL = Path("D:/dev/verrazano-1980_dl/commons")
SAL.mkdir(parents=True, exist_ok=True)
LISTA = SAL / "lista.json"
API = "https://commons.wikimedia.org/w/api.php"
S = requests.Session()
S.headers["User-Agent"] = "bridge-model/1.0"
CATS = ["Verrazzano-Narrows Bridge", "Verrazzano-Narrows Bridge in the 1960s", "Construction of the Verrazzano-Narrows Bridge",
        "Views from the Verrazzano-Narrows Bridge", "Towers of the Verrazzano-Narrows Bridge", "John Paul Jones Park", "Fort Hamilton",
        "Fort Hamilton, Brooklyn", "Shore Road (Brooklyn)", "Shore Park and Parkway", "Bay Ridge, Brooklyn", "Belt Parkway"]
BUSCA = ["Verrazano Narrows Bridge 1973 Documerica", "Verrazano bridge 1974", "Verrazano bridge 1980", "Verrazano bridge 1964",
         "Fort Hamilton Brooklyn 1980", "Bay Ridge Brooklyn 1970s", "Brooklyn street 1974 Documerica", "Brooklyn 1980 cars street",
         "New York City bus 1980", "Rodman gun Brooklyn", "Dover Patrol Monument Brooklyn", "New York City street 1980"]


def pedir(params):
    for _ in range(8):
        r = S.get(API, params=params, timeout=60)
        if r.status_code == 200 and r.content[:1] == b"{":
            j = r.json()
            if "error" not in j:
                return j
            print("   aviso de la API:", j["error"].get("code"), flush=True)
        time.sleep(int(r.headers.get("Retry-After") or 5) + 2)
    return {}


def todo(params):
    out, cont = [], {}
    while True:
        j = pedir({"action": "query", "format": "json", "prop": "imageinfo", "iiprop": "url|extmetadata|size", "iiurlwidth": 1280, **params, **cont})
        out += list(j.get("query", {}).get("pages", {}).values())
        cont = j.get("continue")
        time.sleep(1.5)
        if not cont or len(out) > 400:
            return out


def limpia(p, origen):
    i = (p.get("imageinfo") or [{}])[0]
    m = i.get("extmetadata", {})
    v = lambda k: re.sub("<[^>]+>", "", str(m.get(k, {}).get("value", "")))[:200].strip()
    return {"titulo": p["title"], "origen": origen, "fecha": v("DateTimeOriginal"), "autor": v("Artist"), "licencia": v("LicenseShortName"),
            "ancho": i.get("width"), "alto": i.get("height"), "mini": i.get("thumburl"), "pagina": i.get("descriptionurl"),
            "desc": v("ImageDescription")}


if sys.argv[1] == "listar":
    todos = {t["titulo"]: t for t in json.loads(LISTA.read_text(encoding="utf-8"))} if LISTA.exists() else {}
    trabajos = [("busca:" + b, {"generator": "search", "gsrsearch": b, "gsrnamespace": 6, "gsrlimit": 40}) for b in BUSCA]
    trabajos += [("cat:" + c, {"generator": "categorymembers", "gcmtitle": "Category:" + c, "gcmtype": "file", "gcmlimit": 50}) for c in CATS]
    for o, q in trabajos:
        ps = todo(q)
        for p in ps:
            todos.setdefault(p["title"], limpia(p, o))
        LISTA.write_text(json.dumps(list(todos.values()), ensure_ascii=False, indent=0), encoding="utf-8")
        print(o, len(ps), flush=True)
    print("total", len(todos))
else:
    lista = {t["titulo"]: t for t in json.loads(LISTA.read_text(encoding="utf-8"))}
    for t in [x.strip() for x in Path(sys.argv[2]).read_text(encoding="utf-8").splitlines() if x.strip()]:
        n = SAL / re.sub(r"[^A-Za-z0-9._-]+", "_", t[5:])[:90]
        for _ in range(5):
            r = S.get(lista[t]["mini"], timeout=60)
            if r.status_code == 200:
                n.write_bytes(r.content)
                break
            time.sleep(int(r.headers.get("Retry-After") or 5) + 2)
        print(r.status_code, n.name, flush=True)
        time.sleep(1.5)
