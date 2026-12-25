"""Ajusta la cámara de cada foto libre: brújula y focal de la foto, GPS y puntos reconocibles.

Uso: python -I foto_pose.py <poses.json> <salida.json>
poses.json: {nombre: {"gps": [x, y], "brujula": grados, "horizonte": v, "puntos": [[u, v|null, x, y, z]...]}}
"""
import json
import math
import sys

import numpy as np
from scipy.optimize import least_squares

W, H = 1920, 1440
F = 960 / math.tan(math.radians(67.3) / 2)  # iPhone 12, 26 mm equivalentes


def ejes(yaw, pitch):
    cy, sy, cp, sp = math.cos(yaw), math.sin(yaw), math.cos(pitch), math.sin(pitch)
    return np.array((cp * cy, cp * sy, sp)), np.array((sy, -cy, 0)), np.array((-sp * cy, -sp * sy, cp))


def resolver(nombre, d):
    yaw0 = math.radians(90 - d["brujula"])
    pitch0 = math.atan((d["horizonte"] - H / 2) / F)
    p0 = np.array((*d["gps"], 1.5, yaw0, pitch0))
    puntos = d.get("puntos", [])

    def res(p):
        x, y, z, yaw, pitch = p
        fr, de, ar = ejes(yaw, pitch)
        r = []
        for u, v, X, Y, Z in puntos:
            q = np.array((X, Y, Z)) - (x, y, z)
            prof = max(q @ fr, 0.5)
            r.append((W / 2 + F * (q @ de) / prof - u) / 20)
            if v is not None:
                r.append((H / 2 - F * (q @ ar) / prof - v) / 25)
        r += [(x - p0[0]) / 7, (y - p0[1]) / 7, (z - 1.5) / 0.1,
              (yaw - yaw0) / math.radians(2.5), (pitch - pitch0) / math.radians(1.2)]
        return np.array(r)

    s = least_squares(res, p0, loss="soft_l1")
    x, y, z, yaw, pitch = s.x
    n = sum(1 + (q[1] is not None) for q in puntos)
    err = float(np.sqrt(np.mean(res(s.x)[:n] ** 2))) * 20 if n else 0.0
    print(f"{nombre}: ({x:.1f}, {y:.1f}, {z:.2f}) gps se corrige ({x - p0[0]:.1f}, {y - p0[1]:.1f}) "
          f"brújula {90 - math.degrees(yaw):.0f} cabeceo {math.degrees(pitch):.1f} error {err:.0f} px")
    return {"tam": [W, H], "pos": [float(x), float(y), float(z)], "rumbo": math.degrees(yaw),
            "cabeceo": math.degrees(pitch), "campo": 67.3}


poses = json.load(open(sys.argv[1], encoding="utf-8"))
json.dump({n: resolver(n, d) for n, d in poses.items()}, open(sys.argv[2], "w", encoding="utf-8"), indent=1)
