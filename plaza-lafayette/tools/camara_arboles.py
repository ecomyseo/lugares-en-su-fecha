"""Busca desde dónde se hizo una foto usando los pies de los troncos visibles y monumentos.

Uso: python -I camara_arboles.py <plaza.json> <fotos.json> <camaras.json>
fotos.json: {nombre: {"tam": [w, h], "troncos": [[u, v]...], "fijos": [[u, v, x, y, z]...],
                      "cerca": [x, y, radio], "campo": [min, max]}}
Prueba miles de posiciones, empareja cada tronco con un árbol del LiDAR (uno a uno) y afina las mejores.
"""
import json
import math
import sys

import numpy as np
from scipy.optimize import least_squares, linear_sum_assignment

D = json.load(open(sys.argv[1], encoding="utf-8"))
ARBOLES = np.array([(a["x"], a["y"]) for a in D["arboles"]])


VIAS = [(np.array(a, float), np.array(b, float)) for c in D["calles"] if c["tipo"] not in ("footway", "path", "pedestrian", "steps")
        for a, b in zip(c["puntos"], c["puntos"][1:])]
VA = np.array([a for a, _ in VIAS])
VD = np.array([b - a for a, b in VIAS])


def a_la_via(q):
    """Vector desde el eje de calzada más cercano: el coche de las fotos va por la calle."""
    k = np.clip(((q - VA) * VD).sum(1) / np.maximum((VD ** 2).sum(1), 1e-9), 0, 1)
    d = q - VA - VD * k[:, None]
    return d[np.argmin((d ** 2).sum(1))]


def ejes(yaw, pitch):
    cy, sy, cp, sp = math.cos(yaw), math.sin(yaw), math.cos(pitch), math.sin(pitch)
    return np.array((cp * cy, cp * sy, sp)), np.array((sy, -cy, 0)), np.array((-sp * cy, -sp * sy, cp))


def resolver(nombre, d, semilla=1, intentos=40000):
    w, h = d["tam"]
    tr = np.array(d["troncos"], float)
    fijos = d.get("fijos", [])
    cx, cy_, radio = d["cerca"]
    rng = np.random.default_rng(semilla)

    def proyectar(p, puntos):
        x, y, z, yaw, pitch, f = p
        fr, de, ar = ejes(yaw, pitch)
        q = puntos - np.array((x, y, z))
        prof = np.maximum(q @ fr, 0.5)
        return np.c_[w / 2 + f * (q @ de) / prof, h / 2 - f * (q @ ar) / prof], q @ fr

    bases = np.c_[ARBOLES, np.zeros(len(ARBOLES))]

    def emparejar(p):
        uv, prof = proyectar(p, bases)
        # error en u (respecto al ancho) y en v (el pie dice la distancia)
        du = (uv[None, :, 0] - tr[:, None, 0]) / 40
        dv = (uv[None, :, 1] - tr[:, None, 1]) / 25
        coste = np.minimum(du ** 2 + dv ** 2, 60)
        coste[:, prof < 1] = 1e4
        i, j = linear_sum_assignment(coste)
        return j, float(coste[i, j].mean())

    def coste_fijos(p):
        if not fijos:
            return 0.0
        f = np.array(fijos, float)  # v vacía (null) = solo cuenta la columna
        uv, prof = proyectar(p, f[:, 2:5])
        return float(np.minimum((np.nan_to_num((uv - f[:, :2]) / 35) ** 2).sum(1) + (prof < 1) * 1e4, 100).mean())

    candidatos = []
    for _ in range(intentos):
        r, a = radio * math.sqrt(rng.random()), rng.random() * 2 * math.pi
        x, y = cx + r * math.cos(a), cy_ + r * math.sin(a)
        if d.get("en_calle"):
            x, y = np.array((x, y)) - a_la_via(np.array((x, y))) + rng.normal(0, 1.2, 2)
        hfov = math.radians(rng.uniform(*d["campo"]))
        f = w / 2 / math.tan(hfov / 2)
        if fijos:  # apuntar de forma que el primer punto fijo caiga en su columna
            u0, v0, fx, fy, fz = fijos[0]
            yaw = math.atan2(fy - y, fx - x) + math.atan((u0 - w / 2) / f) + rng.normal(0, 0.04)
        else:
            yaw = rng.uniform(-math.pi, math.pi)
        cabeceo = math.radians(rng.uniform(-2, 14))
        if "horizonte" in d:
            cabeceo = math.atan((d["horizonte"] - h / 2) / f)
        p = np.array((x, y, rng.uniform(2.3, 2.7), yaw, cabeceo, f))
        cf = coste_fijos(p)
        if cf > 25:
            continue
        candidatos.append((emparejar(p)[1] + 2 * cf, tuple(p)))
    candidatos.sort()

    mejor = None
    for _, p0 in candidatos[:150]:
        p = np.array(p0)
        for _ in range(3):
            j, _c = emparejar(p)

            def res(q):
                uv, _ = proyectar(q, bases[j])
                r = list(((uv - tr) / np.array((35, 22))).ravel())
                if fijos:
                    f_ = np.array(fijos, float)
                    r += list(np.nan_to_num((proyectar(q, f_[:, 2:5])[0] - f_[:, :2]) / 20).ravel())
                r += [(q[2] - 2.5) / 0.15] + ([] if "horizonte" in d else [(q[4] - 0.15) / 0.1])
                if "horizonte" in d:
                    r.append((h / 2 + q[5] * math.tan(q[4]) - d["horizonte"]) / 8)
                # el visor de las capturas abre entre 85 y 105 grados
                r.append((2 * math.degrees(math.atan(w / 2 / q[5])) - sum(d["campo"]) / 2) / 5)
                if d.get("en_calle"):
                    r += list(a_la_via(q[:2]) / 1.5)
                return np.array(r)

            p = least_squares(res, p, loss="soft_l1", max_nfev=60).x
        j, c = emparejar(p)
        total = c + 2 * coste_fijos(p)
        if mejor is None or total < mejor[0]:
            mejor = (total, p, j)
    total, p, j = mejor
    x, y, z, yaw, pitch, f = p
    hfov = 2 * math.degrees(math.atan(w / 2 / f))
    print(f"{nombre}: pos ({x:.1f}, {y:.1f}, {z:.2f}) rumbo {math.degrees(yaw):.0f} cabeceo {math.degrees(pitch):.1f} "
          f"campo {hfov:.0f} coste {total:.2f} árboles {list(map(int, j))}")
    return {"tam": [w, h], "pos": [float(x), float(y), float(z)], "rumbo": math.degrees(yaw),
            "cabeceo": math.degrees(pitch), "campo": hfov, "arboles": [int(k) for k in j]}


def main():
    fotos = json.load(open(sys.argv[2], encoding="utf-8"))
    cam = json.load(open(sys.argv[3], encoding="utf-8"))
    for n, d in fotos.items():
        cam[n] = resolver(n, d)
    json.dump(cam, open(sys.argv[3], "w", encoding="utf-8"), indent=1)


main()
