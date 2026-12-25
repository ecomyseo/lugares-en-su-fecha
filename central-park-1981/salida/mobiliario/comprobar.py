"""python -X utf8 comprobar.py : lee instancias.json y los GLB y mira, con los vértices de la base de cada malla,
que nada quede flotando ni enterrado (tools/suelo.py), ni en calzada, agua, edificio, muro o escalera, ni en medio de un paso."""
import collections
import json
import math
import struct
import sys
from pathlib import Path

import numpy as np

AQUI = Path(__file__).parent
sys.path.insert(0, str(AQUI.parent.parent / "tools"))
import suelo    # noqa: E402

T = {n: i for i, n in enumerate(suelo.NOMBRES)}
VETADO = [T[n] for n in ("agua", "calzada", "edificio", "muro", "escalera", "bordillo")]
ANDAR = [T[n] for n in ("senda", "acera_hex", "losa", "hormigon")]
PLANAS = ("s_", "lata", "pintada")


def vertices(ruta):
    d = ruta.read_bytes()
    n = struct.unpack("<I", d[12:16])[0]
    j = json.loads(d[20:20 + n])
    datos = d[28 + n:]
    out = []
    for nodo in j["nodes"]:
        if "mesh" not in nodo:
            continue
        t = np.array(nodo.get("translation", (0, 0, 0)))
        for pr in j["meshes"][nodo["mesh"]]["primitives"]:
            a = j["accessors"][pr["attributes"]["POSITION"]]
            v = j["bufferViews"][a["bufferView"]]
            paso = v.get("byteStride", 12)
            ini = v.get("byteOffset", 0) + a.get("byteOffset", 0)
            crudo = np.frombuffer(datos[ini:ini + paso * a["count"]].ljust(paso * a["count"], b"\0"), np.uint8).reshape(a["count"], paso)
            p = np.frombuffer(crudo[:, :12].tobytes(), np.float32).reshape(-1, 3) + t
            out.append(np.column_stack([p[:, 0], -p[:, 2], p[:, 1]]))          # glTF (y arriba) -> z arriba
    return np.vstack(out)


def main():
    D = json.loads((AQUI / "instancias.json").read_text(encoding="utf-8"))
    mats = json.loads((AQUI / "materiales.json").read_text(encoding="utf-8"))
    fallos = collections.defaultdict(list)
    corre = {g["nombre"]: g["postura"] == "corre" for g in json.loads((AQUI / "gente.json").read_text(encoding="utf-8"))}
    for m, lista in D["instancias"].items():
        for i in range(D["mallas"][m]["lods"]):
            f = AQUI / (f"{m}_lod{i}.glb" if i else f"{m}.glb")
            d = f.read_bytes()
            j = json.loads(d[20:20 + struct.unpack("<I", d[12:16])[0]])
            for mt in j.get("materials", []):
                assert mt["name"] in mats, (f.name, mt["name"])
        if m.startswith("pintada"):
            continue
        V = vertices(AQUI / f"{m}.glb")
        base = V[V[:, 2] < V[:, 2].min() + 0.06]
        base = np.unique(base.round(2), axis=0)
        if len(base) > 40:
            base = base[np.random.default_rng(1).choice(len(base), 40, replace=False)]
        I = np.array(lista, float)
        g = np.radians(I[:, 3])[:, None]
        s = I[:, 4][:, None]
        x = I[:, 0:1] + s * (base[:, 0] * np.cos(g) - base[:, 1] * np.sin(g))
        y = I[:, 1:2] + s * (base[:, 0] * np.sin(g) + base[:, 1] * np.cos(g))
        z = I[:, 2:3] + s * base[:, 2]
        suelo_z = suelo.altura(x.ravel(), y.ravel()).reshape(x.shape)
        hueco = z - suelo_z
        tipo = suelo.tipo(x.ravel(), y.ravel()).reshape(x.shape)
        vet = [v for v in VETADO if not ((m in ("coche_caballos", "caballo") or corre.get(m)) and v == T["calzada"])]
        plana = m.startswith(PLANAS)
        for k in range(len(I)):
            q = (round(I[k, 0], 1), round(I[k, 1], 1))
            cochero = m.startswith("gente") and any(math.dist(I[k, :2], c[:2]) < 1.0 for c in D["instancias"].get("coche_caballos", []))
            if not cochero and hueco[k].max() > (0.09 if not plana else 0.12):
                fallos[m, "flota"].append((q, round(float(hueco[k].max()), 2)))
            if hueco[k].min() < (-0.4 if m.startswith(("valla", "barandilla")) else -0.2):
                fallos[m, "enterrado"].append((q, round(float(hueco[k].min()), 2)))
            if not plana and not cochero and np.isin(tipo[k], vet).any():
                fallos[m, "suelo vetado"].append((q, [suelo.NOMBRES[t] for t in np.unique(tipo[k][np.isin(tipo[k], vet)])]))
        if plana or m.startswith(("gente", "caballo", "coche", "valla", "aro", "barandilla")):
            continue
        a = np.linspace(0, 2 * math.pi, 8, endpoint=False)
        ax = (I[:, 0:1] + 1.5 * np.cos(a)).ravel()
        ay = (I[:, 1:2] + 1.5 * np.sin(a)).ravel()
        centro = np.isin(suelo.tipo(I[:, 0], I[:, 1]), ANDAR)
        rodeado = np.isin(suelo.tipo(ax, ay), ANDAR).reshape(len(I), 8).all(axis=1) & centro
        for k in np.flatnonzero(rodeado):
            fallos[m, "en medio del paso"].append((round(I[k, 0], 1), round(I[k, 1], 1)))
    total = sum(len(v) for v in D["instancias"].values())
    print("instancias", total)
    for (m, que), v in sorted(fallos.items(), key=lambda kv: -len(kv[1])):
        print(f"{que:18s} {m:20s} {len(v):5d} de {len(D['instancias'][m])}  p.ej. {v[:2]}")
    if not fallos:
        print("sin fallos")


main()
