"""Hoja de comprobación: cada modelo con las ruedas delanteras giradas 20 grados.  python -X utf8 hoja.py"""
import json
import subprocess
from pathlib import Path

import gen
import texturas

AQUI = Path(__file__).resolve().parent
REN = AQUI.parents[1] / "renders"
C = texturas.atlas()
mallas = []
for i, nombre in enumerate(gen.MEZCLA):
    co = gen.Coche(nombre)
    ru = co.niv[0][4]
    print(i, nombre, "ruedas", len(ru), {k: (len(ix), c.round(2).tolist()) for k, (ix, c) in ru.items()})
    f = AQUI / "_trabajo" / f"h_{nombre}.glb"
    co.malla(0, gen.TONOS[i], i % 10, C, 20.0).guardar(f)
    mallas.append([str(f), [(i % 4) * 7.0, -(i // 4) * 5.0, 0], 0])
T = {"mallas": mallas, "suelo": -0.002, "muestras": 24, "vistas": [[str(REN / "veh_hoja.png"), [27, -30, 12], [10, -7, 0], 50], [str(REN / "veh_hoja_b.png"), [28, 12, 9], [10, -8, 0], 52]]}
(AQUI / "_trabajo" / "hoja.json").write_text(json.dumps(T), encoding="utf-8")
r = subprocess.run(["D:/dev/blender/blender-4.2.3-windows-x64/blender.exe", "-b", "-t", "3", "-P", str(AQUI / "render.py"), "--", str(AQUI / "_trabajo" / "hoja.json")],
                   capture_output=True, text=True, stdin=subprocess.DEVNULL, creationflags=subprocess.BELOW_NORMAL_PRIORITY_CLASS)
print("\n".join(l for l in (r.stdout + r.stderr).splitlines() if any(k in l for k in ("RENDER", "Error", "Trace", "line "))))
