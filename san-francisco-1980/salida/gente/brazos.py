"""python -X utf8 brazos.py   ángulo de los hombros de todas las figuras (0 = brazo colgando): ninguna quieta de pie debe quedar de maniquí."""
import json
from pathlib import Path

M = json.loads((Path(__file__).parent / "mallas.json").read_text(encoding="utf-8"))
LIBRES = ("pie", "pie2", "espera", "mira", "escucha", "escucha2", "habla", "habla2")
mal = {k: v["hombros"] for k, v in M.items() if v["postura"] in LIBRES and max(v["hombros"]) > 22}
ancho = {k: round(v["caja"][4] - v["caja"][1], 2) for k, v in M.items() if v["postura"] in LIBRES and v["caja"][4] - v["caja"][1] > .85}
sin = [k for k, v in M.items() if "hombros" not in v]
print("de pie:", sum(v["postura"] in LIBRES for v in M.values()), "| brazo a más de 22 grados:", mal, "| más anchas de 85 cm:", ancho, "| sin medir:", sin)
