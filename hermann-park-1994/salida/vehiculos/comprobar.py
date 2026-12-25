"""Choques de vehículos, mobiliario y gente: python -X utf8 salida/vehiculos/comprobar.py   (lee lo escrito en disco).

Contra el censo de árboles actual, el agua, las demás piezas y edificios, la vía (1,6 m por lado) y entre sí. Sale con error si hay alguno."""
import json
import math
import sys
from pathlib import Path

sys.dont_write_bytecode = True
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import obstaculos as ob  # noqa: E402
from cota import cota  # noqa: E402


def main():
    capas = ob.construir()
    todos = []
    for pieza in ("vehiculos", "mobiliario", "gente"):
        H = json.loads((ob.RAIZ / "salida" / pieza / "huellas.json").read_text(encoding="utf-8"))
        inst = json.loads((ob.RAIZ / "salida" / pieza / "instancias.json").read_text(encoding="utf-8"))["instancias"]
        n = sum(len(v) for v in inst.values())
        assert n == len(H), f"{pieza}: {n} instancias y {len(H)} huellas: repetir su gen.py"
        for malla, L in inst.items():
            for i in L:
                assert (ob.RAIZ / "salida" / pieza / f"{malla}.glb").exists(), f"falta {malla}.glb"
        todos += [(pieza, p, np.array(p["poli"])) for p in H]

    # distancia exacta al tren (además de la rejilla)
    via = []
    for t in ob.leer("datos/trafico.json")["trenes"]:
        via += [p[:2] for p in t["puntos"]]
    via = np.array(via)
    arboles = np.array([(i[0], i[1], max(.2, .3 * i[4])) for m, L in ob.leer("salida/arboles/instancias.json")["instancias"].items() if not m.startswith(("mata", "seto")) for i in L])
    malos = []
    for k, (pieza, p, q) in enumerate(todos):
        zona = p.get("zona", "")
        cuales = ["duro", "agua", "tronco", "via"]
        if pieza != "vehiculos" and p.get("tipo") != "poste" and zona not in ("banco",):
            cuales.append("calzada")
        if zona == "banco":
            cuales = ["agua", "via"]                      # se sientan sobre un banco ya comprobado
        if zona == "estacion":
            cuales = ["anden", "agua", "tronco", "via"]
        r = ob.choca(capas, q, cuales)
        if r:
            malos.append((pieza, p.get("malla") or p.get("tipo"), p["x"], p["y"], r))
        c = q.mean(0)
        radio = np.linalg.norm(q - c, axis=1).max()
        d = np.hypot(*(via - c).T).min()
        if d < 6:
            seg = np.vstack([q + (np.roll(q, -1, 0) - q) * t for t in (0, .25, .5, .75)])
            if np.hypot(*(via[None] - seg[:, None]).transpose(2, 0, 1)).min() < 1.55:
                malos.append((pieza, p.get("malla") or p.get("tipo"), p["x"], p["y"], "vía a menos de 1,6 m"))
        cerca = arboles[np.hypot(*(arboles[:, :2] - c).T) < radio + 1.5]
        for x, y, r_t in cerca:
            if ob.se_pisan(q, ob.disco(x, y, r_t * .7)):
                malos.append((pieza, p.get("malla") or p.get("tipo"), p["x"], p["y"], "tronco"))
                break
    # entre sí (quien va sentado comparte sitio con su banco; el perro, con su dueño)
    C = np.array([q.mean(0) for _, _, q in todos])
    R = np.array([np.linalg.norm(q - q.mean(0), axis=1).max() for _, _, q in todos])
    for i in range(len(todos)):
        cerca = np.where(np.hypot(*(C[i + 1:] - C[i]).T) < R[i] + R[i + 1:])[0] + i + 1
        for j in cerca:
            a, b = todos[i], todos[j]
            z = (a[1].get("zona"), b[1].get("zona"))
            if "banco" in z and "mobiliario" in (a[0], b[0]):
                continue
            if z == ("perro", "perro") and abs(a[1]["x"] - b[1]["x"]) < .01:
                continue
            if ob.se_pisan(a[2], b[2]):
                malos.append((a[0] + "/" + b[0], a[1].get("malla") or a[1].get("tipo"), a[1]["x"], a[1]["y"], "se pisan"))
    # apoyo en el suelo
    flotan = [(p["malla"], p["x"], p["y"], p["z"]) for pz, p, _ in todos if pz == "gente" and p["zona"] not in ("estacion", "banco") and abs(p["z"] - cota(p["x"], p["y"])) > .05]
    print(f"{len(todos)} objetos comprobados contra {len(arboles)} árboles: {len(malos)} choques, {len(flotan)} fuera del suelo")
    for m in malos[:60]:
        print("  ", m)
    return 1 if malos or flotan else 0


if __name__ == "__main__":
    sys.exit(main())
