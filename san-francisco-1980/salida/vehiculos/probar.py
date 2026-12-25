"""Genera los tranvías sueltos y sus vistas de comprobación en renders/.  python -X utf8 probar.py"""
import json
import subprocess
from pathlib import Path

import texturas
import tranvia

AQUI = Path(__file__).resolve().parent
REN = AQUI.parents[1] / "renders"
REN.mkdir(exist_ok=True)
C = texturas.atlas()
if not (AQUI / "materiales.json").exists():
    import gen
    gen.materiales()
a = tranvia.california(C, 60, "dewars")
a.guardar(AQUI / "_trabajo" / "p_cal.glb")
b = tranvia.powell(C, 11, "ruta_mason", "tab_mason", "dewars")
b.guardar(AQUI / "_trabajo" / "p_pow.glb")
print("tris", a.n_tris(), b.n_tris())
T = {"mallas": [[str(AQUI / "_trabajo" / "p_cal.glb"), [0, 0, 0], 0], [str(AQUI / "_trabajo" / "p_pow.glb"), [0, -40, 0], 0]], "suelo": -0.005, "muestras": 28,
     "vistas": [[str(REN / "veh_cal_34.png"), [8.0, -6.0, 1.65], [0.6, 0, 1.45], 55], [str(REN / "veh_cal_lado.png"), [0.0, -9.5, 1.65], [0, 0, 1.6], 58],
                [str(REN / "veh_cal_cerca.png"), [4.2, -2.6, 1.65], [2.4, 0, 1.3], 62], [str(REN / "veh_pow_34.png"), [8.0, -46.0, 1.65], [0.4, -40, 1.45], 55]]}
(AQUI / "_trabajo" / "probar.json").write_text(json.dumps(T), encoding="utf-8")
r = subprocess.run(["D:/dev/blender/blender-4.2.3-windows-x64/blender.exe", "-b", "-t", "3", "-P", str(AQUI / "render.py"), "--", str(AQUI / "_trabajo" / "probar.json")],
                   capture_output=True, text=True, stdin=subprocess.DEVNULL, creationflags=subprocess.BELOW_NORMAL_PRIORITY_CLASS)
print("\n".join(l for l in (r.stdout + r.stderr).splitlines() if any(k in l for k in ("RENDER", "Error", "Trace", "line "))))
