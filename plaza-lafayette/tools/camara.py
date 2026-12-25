"""Calcula desde dónde y hacia dónde se hizo cada captura, a partir de puntos reconocibles.

x = este, y = norte (metros, como plaza.json). Uso: python -I camara.py <plaza.json> <salida.json>
"""
import json
import math
import sys

import numpy as np
from scipy.optimize import least_squares

D = json.load(open(sys.argv[1], encoding="utf-8"))


def calle(nombre, cerca):
    """Tramo de la calle más próximo a `cerca`: (punto, dirección unitaria)."""
    mejor = None
    for c in D["calles"]:
        if c["nombre"] != nombre or c["tipo"] == "footway":
            continue
        for a, b in zip(c["puntos"], c["puntos"][1:]):
            a, b = np.array(a), np.array(b)
            d = (b - a) / np.linalg.norm(b - a)
            k = np.clip((np.array(cerca) - a) @ d, 0, np.linalg.norm(b - a))
            dist = np.linalg.norm(np.array(cerca) - a - d * k)
            if mejor is None or dist < mejor[0]:
                mejor = (dist, a, d)
    return mejor[1], mejor[2]


sc_p, sc_d = calle("Saint Charles Avenue", (-68, -20))
if sc_d[1] < 0:
    sc_d = -sc_d
sm_p, sm_d = calle("South Maestri Street", (-20, -60))
if sm_d[0] < 0:
    sm_d = -sm_d

# puntos: (u, v, X, Y, Z); None en u o v = no se usa esa coordenada
FOTOS = {
    "so_norte": {
        "tam": (2557, 1372), "inicio": (-68, -46, 2.5, 72, 6, 1050),
        "puntos": [(750, 440, -72, 3, 20.2), (748, 848, -72, 3, 0), (855, None, -69.5, 26, 14)],
        "fuga": [(1140, 800, sc_d)],
        # (u, v) sobre el suelo que caen en un bordillo: (punto, dirección, desplazamiento a la derecha)
        "bordillos": [((650, 1215), sc_p, sc_d, 5.5), ((860, 1050), sc_p, sc_d, 5.5), ((1000, 935), sc_p, sc_d, 5.5),
                      ((100, 978), sc_p, sc_d, -5.5), ((400, 925), sc_p, sc_d, -5.5)],
    },
    "maestri_este": {
        "tam": (1995, 1351), "inicio": (-62, -47, 2.5, -13, 0, 1000),
        "puntos": [(1300, None, -49, -56, 4), (952, 340, 14, -76, 47)],
        "fuga": [(836, 718, sm_d)],
        "bordillos": [((100, 1265), sm_p, sm_d, -4.5), ((330, 1078), sm_p, sm_d, -4.5), ((535, 945), sm_p, sm_d, -4.5),
                      ((1400, 1050), sm_p, sm_d, 4.5), ((1700, 1170), sm_p, sm_d, 4.5)],
    },
    "hebert": {
        "tam": (2042, 1292), "inicio": (-40, -48, 2.5, -100, 5, 1100),
        "puntos": [(892, 885, -44, -66, 0), (405, None, -36, -68, 5), (1775, None, -49, -56, 4)],
        "fuga": [], "bordillos": [],
    },
}


def base(yaw, pitch):
    cy, sy, cp, sp = math.cos(yaw), math.sin(yaw), math.cos(pitch), math.sin(pitch)
    return np.array((cp * cy, cp * sy, sp)), np.array((sy, -cy, 0)), np.array((-sp * cy, -sp * sy, cp))


def resolver(nombre, d):
    w, h = d["tam"]
    x0 = np.array(d["inicio"], float)
    x0[3:5] = np.radians(x0[3:5])

    def residuos(p):
        x, y, z, yaw, pitch, f = p
        c = np.array((x, y, z))
        fwd, der, arr = base(yaw, pitch)
        r = []
        for u, v, X, Y, Z in d["puntos"]:
            q = np.array((X, Y, Z)) - c
            prof = max(q @ fwd, 0.5)
            if u is not None:
                r.append((w / 2 + f * (q @ der) / prof - u) / 25)
            if v is not None:
                r.append((h / 2 - f * (q @ arr) / prof - v) / 40)
        for u, v, dirc in d["fuga"]:
            q = np.array((dirc[0], dirc[1], 0))
            r.append((w / 2 + f * (q @ der) / (q @ fwd) - u) / 25)
            r.append((h / 2 - f * (q @ arr) / (q @ fwd) - v) / 25)
        for (u, v), pie, dirc, lado in d["bordillos"]:
            rayo = fwd * f + der * (u - w / 2) - arr * (v - h / 2)
            if rayo[2] > -1e-3:
                r.append(20.0)
                continue
            s = c + rayo * (-c[2] / rayo[2])
            derecha = np.array((dirc[1], -dirc[0]))
            r.append(((s[:2] - pie) @ derecha - lado) / 0.6)
        # lo que se sabe de antemano
        r += [(z - 2.5) / 0.15, (f - x0[5]) / 130, (x - x0[0]) / 12, (y - x0[1]) / 12,
              (yaw - x0[3]) / 0.35, (pitch - x0[4]) / 0.08]
        return np.array(r)

    s = least_squares(residuos, x0, loss="soft_l1")
    x, y, z, yaw, pitch, f = s.x
    n = sum((u is not None) + (v is not None) for u, v, *_ in d["puntos"]) + 2 * len(d["fuga"]) + len(d["bordillos"])
    error = float(np.sqrt(np.mean(residuos(s.x)[:n] ** 2)))
    hfov = 2 * math.degrees(math.atan(w / 2 / f))
    print(f"{nombre}: pos ({x:.1f}, {y:.1f}, {z:.2f}) rumbo {math.degrees(yaw):.0f} cabeceo {math.degrees(pitch):.1f} "
          f"campo {hfov:.0f} error {error:.2f}")
    return {"tam": [w, h], "pos": [x, y, z], "rumbo": math.degrees(yaw), "cabeceo": math.degrees(pitch), "campo": hfov}


json.dump({n: resolver(n, d) for n, d in FOTOS.items()}, open(sys.argv[2], "w", encoding="utf-8"), indent=1)
