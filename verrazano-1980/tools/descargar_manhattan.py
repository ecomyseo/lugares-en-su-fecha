"""Edificios altos de Manhattan y del centro de Brooklyn que ya existían en 1980 (huellas oficiales de Nueva York: contorno, altura y año).

    python tools/descargar_manhattan.py    -> D:/dev/verrazano-1980_dl/altos1980.json   [{"p": [[lon, lat], ...], "h": m, "base": m, "a": año}]
"""
import json
from pathlib import Path

import requests

DL = Path("D:/dev/verrazano-1980_dl")
S = requests.Session()
S.headers["User-Agent"] = "bridge-model/1.0"
PIE = 0.3048
out = []
for nombre, caja, minimo in (("Manhattan", (40.776, -74.020, 40.699, -73.930), 150), ("Brooklyn", (40.700, -73.996, 40.680, -73.970), 130)):
    n, o, s, e = caja
    donde = (f"within_box(the_geom,{n},{o},{s},{e}) AND construction_year <= '1980' AND height_roof > {minimo}")
    salto, k0 = 0, len(out)
    while True:
        r = S.get("https://data.cityofnewyork.us/resource/5zhs-2jue.geojson",
                  params={"$where": donde, "$limit": 5000, "$offset": salto, "$select": "the_geom,height_roof,construction_year,ground_elevation,name"}, timeout=120)
        if r.status_code != 200:
            raise SystemExit(f"{nombre}: {r.status_code} {r.text[:300]}")
        f = r.json()["features"]
        for x in f:
            g = x["geometry"]
            if not g:
                continue
            polis = g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]
            anillo = max((p[0] for p in polis), key=len)
            p = x["properties"]
            out.append({"p": [[round(a, 6), round(b, 6)] for a, b in anillo], "h": round(float(p["height_roof"]) * PIE, 1),
                        "base": round(float(p.get("ground_elevation") or 10) * PIE, 1), "a": int(p["construction_year"]), "n": p.get("name")})
        if len(f) < 5000:
            break
        salto += 5000
    print(nombre, len(out) - k0)
(DL / "altos1980.json").write_text(json.dumps(out), encoding="utf-8")
for b in sorted(out, key=lambda b: -b["h"])[:25]:
    print(b["h"], b["a"], b["n"], b["p"][0])
