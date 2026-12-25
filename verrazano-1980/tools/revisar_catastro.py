"""Contrasta edificios1980.json con lo observado en 1980: qué hay en cada punto anotado y qué alturas salen."""
import collections
import json
import sys

import numpy as np

sys.path.insert(0, "D:/dev/verrazano-1980/tools")
import geo

E = json.loads((geo.RAIZ / "datos/edificios1980.json").read_text(encoding="utf-8"))
A = [a for a in json.loads((geo.RAIZ / "datos/arboles1980.json").read_text(encoding="utf-8")) if not a.get("retirado")]
print(len(E), "edificios", len(A), "árboles", collections.Counter(a["tipo"] for a in A))
print("alto percentiles", np.percentile([e["alto"] for e in E], (0, 5, 50, 95, 99, 100)).round(1))
print("más altos", [(round(e["alto"]), e.get("plantas"), e.get("direccion"), e["origen"], [round(v) for v in np.mean(e["puntos"], 0)])
                    for e in sorted(E, key=lambda e: -e["alto"])[:12]])


def dentro(p, x, y):
    p, r, j = np.asarray(p), False, len(p) - 1
    for i in range(len(p)):
        if (p[i][1] > y) != (p[j][1] > y) and x < (p[j][0] - p[i][0]) * (y - p[i][1]) / (p[j][1] - p[i][1]) + p[i][0]:
            r = not r
        j = i
    return r


PUNTOS = {"solar vacío (no debe haber)": [(-120, 170), (-90, 130), (-140, 200), (-60, 130)],
          "explanada 4ª/101 (no debe haber)": [(66, 125)], "solar 97-99 (no)": [(271, 325)],
          "torres en cruz (sí, altas)": [(510, -77), (463, -143), (539, -143), (517, -183), (633, -125)],
          "barracones (sí)": [(427, -183), (445, -198), (461, -213), (475, -228)], "conjunto en L (sí)": [(401, -291)],
          "en U (sí)": [(510, 100), (456, 28), (423, -16)], "naves (sí)": [(619, -226), (604, -277)], "oficiales (sí)": [(246, -161)],
          "hospital (sí, alto)": [(706, -277)], "club del fuerte (sí)": [(150, -240)], "casa grande (sí)": [(554, -30)]}
for n, ps in PUNTOS.items():
    print(n)
    for x, y in ps:
        c = [e for e in E if dentro(e["puntos"], x, y)]
        if not c:
            q = min(E, key=lambda e: min(np.hypot(*(np.asarray(e["puntos"]) - (x, y)).T)))
            d = min(np.hypot(*(np.asarray(q["puntos"]) - (x, y)).T))
            print("   ", (x, y), "nada; el más cercano a", round(d), "m", q["origen"], q["alto"], q.get("nota"))
        for e in c:
            print("   ", (x, y), e["origen"], "alto", e["alto"], "año", e.get("anio"), e.get("direccion"), e.get("nota"))
