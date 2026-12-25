"""Texturas fotográficas CC0 (dominio público) de Poly Haven y ambientCG.

Uso: python pbr.py listar            -> candidatos por tema
     python pbr.py bajar <ids...>    -> color, normal (DirectX), rugosidad y oclusión a 2K en D:/dev/verrazano-1980_dl/pbr/<id>/
"""
import io
import json
import sys
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import requests

SAL = Path("D:/dev/verrazano-1980_dl/pbr")
SAL.mkdir(parents=True, exist_ok=True)
S = requests.Session()
S.headers["User-Agent"] = "bridge-model/1.0"
TEMAS = {"asfalto": "asphalt", "hormigon": "concrete", "ladrillo": "brick", "cesped": "grass", "hojas": "leaves", "corteza": "bark",
         "roca": "rock", "tejado": "roof", "madera": "planks", "estuco": "plaster", "acera": "pavement", "metal": "metal", "tierra": "ground",
         "oxido": "rust", "pintura": "paint", "grava": "gravel"}


def listar():
    ph = S.get("https://api.polyhaven.com/assets", params={"t": "textures"}, timeout=60).json()
    for t, w in TEMAS.items():
        n = [k for k, v in ph.items() if w in " ".join(v.get("tags", []) + v.get("categories", []) + [k])]
        print(f"PH {t}:", " ".join(sorted(n)[:60]))
    for t in ("Asphalt", "Concrete", "Bricks", "Grass", "LeafSet", "Leaf", "Bark", "RoofingTiles", "Planks", "PaintedMetal", "Pavement", "Ground",
              "Road", "RoadLines", "Rock", "Facade", "PavingStones", "Gravel", "WoodSiding", "Plaster", "Foliage", "ScatteredLeaves"):
        r = S.get("https://ambientcg.com/api/v2/full_json", params={"q": t, "limit": 60, "sort": "Popular", "type": "Material,Atlas,Decal"}, timeout=60)
        if r.status_code == 200:
            print(f"AC {t}:", " ".join(a["assetId"] for a in r.json().get("foundAssets", []))[:700])
        else:
            print("AC", t, r.status_code)


def poly(i):
    f = S.get(f"https://api.polyhaven.com/files/{i}", timeout=60).json()
    d = SAL / i
    d.mkdir(exist_ok=True)
    peso = 0
    for mapa, nombre in (("Diffuse", "color"), ("nor_dx", "normal"), ("Rough", "rugosidad"), ("AO", "oclusion"), ("Displacement", "altura")):
        u = f.get(mapa, {}).get("2k", {}).get("jpg", {}).get("url")
        if u:
            b = S.get(u, timeout=120).content
            (d / f"{nombre}.jpg").write_bytes(b)
            peso += len(b)
    return f"{i} (Poly Haven) {peso / 1e6:.1f} MB {[p.stem for p in d.iterdir()]}"


def ambient(i):
    r = S.get("https://ambientcg.com/get", params={"file": f"{i}_2K-JPG.zip"}, timeout=180)
    if r.status_code != 200 or r.content[:2] != b"PK":
        return f"{i} ERROR {r.status_code}"
    d = SAL / i
    d.mkdir(exist_ok=True)
    claves = {"Color": "color", "NormalDX": "normal", "Roughness": "rugosidad", "AmbientOcclusion": "oclusion", "Displacement": "altura",
              "Opacity": "opacidad"}
    with zipfile.ZipFile(io.BytesIO(r.content)) as z:
        for n in z.namelist():
            for k, v in claves.items():
                if n.endswith(f"_{k}.jpg") or n.endswith(f"_{k}.png"):
                    (d / f"{v}{Path(n).suffix}").write_bytes(z.read(n))
    return f"{i} (ambientCG) {len(r.content) / 1e6:.1f} MB {[p.stem for p in d.iterdir()]}"


if sys.argv[1] == "listar":
    listar()
else:
    def una(i):
        try:
            return ambient(i) if i[0].isupper() else poly(i)
        except Exception as e:  # una textura caída no para las demás; se ve en la salida
            return f"{i} ERROR {type(e).__name__} {str(e)[:120]}"

    with ThreadPoolExecutor(4) as ex:
        for linea in ex.map(una, sys.argv[2:]):
            print(linea, flush=True)
    (SAL / "LICENCIA.txt").write_text("Texturas CC0 1.0 (dominio público): carpetas en minúscula, polyhaven.com; con mayúscula, ambientcg.com\n",
                                      encoding="utf-8")
