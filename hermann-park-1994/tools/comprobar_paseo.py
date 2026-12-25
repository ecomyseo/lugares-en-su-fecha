"""El terreno no asoma por el paseo sur del lago: en toda la huella de la losa (salida/lago/orilla.json, «paseo_sur»),
las mallas de salida/suelo quedan al menos 5 cm por debajo, en los tres niveles. Sale con error si no.

    python -X utf8 tools/comprobar_paseo.py      (después de salida/lago/gen.py y tools/suelo_malla.py)
"""
import json
import sys
from pathlib import Path

import numpy as np

R = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(R / 'tools'))
sys.path.insert(0, str(R / 'salida/vehiculos'))
sys.dont_write_bytecode = True
import suelo_1981  # noqa: E402
from obstaculos import glb  # noqa: E402

S = suelo_1981.muestras_paseo()                       # (n, 3): x, y, z de la losa, cada 25 cm
lo, hi = S[:, :2].min(0), S[:, :2].max(0)
inst = json.loads((R / 'salida/suelo/instancias.json').read_text(encoding='utf-8'))['instancias']
fallo = False
for q in ('', '_lod1', '_lod2'):
    alto = np.full(len(S), -1e9)
    for malla, L in inst.items():
        x, y = L[0][:2]
        if 'agua' in malla or x + 110 < lo[0] or x - 110 > hi[0] or y + 110 < lo[1] or y - 110 > hi[1]:
            continue
        for t in glb(R / f'salida/suelo/{malla}{q}.glb') + [x, y, 0]:
            a, b, c = t
            if t[:, 0].max() < lo[0] or t[:, 0].min() > hi[0] or t[:, 1].max() < lo[1] or t[:, 1].min() > hi[1]:
                continue
            d = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])
            if abs(d) < 1e-6:                          # faldones verticales
                continue
            u = ((S[:, 0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (S[:, 1] - a[1])) / d
            v = ((b[0] - a[0]) * (S[:, 1] - a[1]) - (S[:, 0] - a[0]) * (b[1] - a[1])) / d
            m = (u >= -1e-6) & (v >= -1e-6) & (u + v <= 1 + 1e-6)
            alto[m] = np.maximum(alto[m], (a[2] + u * (b[2] - a[2]) + v * (c[2] - a[2]))[m])
    mal = alto > S[:, 2] - .05
    print(f'nivel{q or "_lod0"}: {len(S)} puntos de la losa, {int(mal.sum())} con el terreno a menos de 5 cm; holgura mínima {float((S[:, 2] - alto).min()) * 100:.1f} cm')
    if mal.any():
        fallo = True
        for p, z in zip(S[mal][:5], alto[mal][:5]):
            print('   ', np.round(p, 2).tolist(), 'terreno', round(float(z), 3))
sys.exit(1 if fallo else 0)
