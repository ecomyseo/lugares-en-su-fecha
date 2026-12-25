"""python salida/vehiculos/flota.py : piezas.json, materiales.json y CREDITOS.md de la flota (después de real.py; los autobuses son de gen.py)."""
import json
from pathlib import Path

from real_modelos import MODELOS

AQUI = Path(__file__).resolve().parent
DL = Path("D:/dev/verrazano-1980_dl/objaverse/glb")
LICENCIA = {"by": "CC BY 4.0", "by-nc": "CC BY-NC 4.0", "by-sa": "CC BY-SA 4.0", "by-nc-sa": "CC BY-NC-SA 4.0", "cc0": "CC0"}
# triángulos por nivel: de cerca, a 20 m, a 50 m y a más de 140 m
META = (21000, 5600, 1500, 360)
PANTALLAS = [1.0, 0.30, 0.11, 0.04]

viejas = json.loads((AQUI / "piezas.json").read_text(encoding="utf-8"))
piezas = {n: viejas[n] for n in ("autobus_gmc", "autobus_grumman")}
mats = json.loads((AQUI / "materiales.json").read_text(encoding="utf-8"))
mats = {k: v for k, v in mats.items() if k in ("carroceria", "veh_cromo", "veh_detalle", "veh_vidrio", "veh_esmalte_bus")}
mats["veh_cristal"] = {"tipo": "cristal"}
creditos = ["# Modelos de otros autores", "", "Los vehículos (menos los autobuses) parten de modelos publicados en Sketchfab con licencia Creative Commons y se han adaptado "
            "(escala, niveles de detalle, pintura, matrículas y texturas). El juego no es comercial.", "", "| En el juego | Modelo original | Autor | Licencia |", "|---|---|---|---|"]
for n, c in MODELOS.items():
    m = json.loads((AQUI / "real" / f"{n}_medidas.json").read_text(encoding="utf-8"))
    t0, t1 = m["tris"]
    piezas[n] = {"tris": m["tris"], "largo": m["largo"], "ancho": round(min(m["ancho"], 2.25), 2), "alto": round(min(m["alto"], 2.9), 2), "lods": 4, "pantallas": PANTALLAS,
                 "partes": [round(min(1, META[0] / t0), 4)] + [round(min(1, x / t1), 4) for x in META[1:]]}
    mats["veh_" + n.split("_", 1)[1]] = {"tipo": "coche", "color": f"tex/{n}.png", "normal": f"tex/{n}_n.png", "rugosidad": f"tex/{n}_r.png", "atlas": True, "tono": c["tono"]}
    f = json.loads(next(DL.glob(c["uid"] + "*.json")).read_text(encoding="utf-8"))
    creditos.append(f"| {n} | [{f['n']}](https://sketchfab.com/3d-models/{f['u']}) | {f['a']} | {LICENCIA[f['l']]} |")
(AQUI / "piezas.json").write_text(json.dumps(piezas, indent=1), encoding="utf-8")
(AQUI / "materiales.json").write_text(json.dumps(mats, indent=1), encoding="utf-8")
(AQUI / "CREDITOS.md").write_text("\n".join(creditos) + "\n", encoding="utf-8")
print(len(piezas), "modelos,", len(mats), "materiales")
