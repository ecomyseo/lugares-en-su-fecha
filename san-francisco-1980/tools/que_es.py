"""Dice de qué pieza y malla es lo que se ve en un punto de una captura del navegador.

    python -X utf8 tools/que_es.py <vista de zona.json> <ancho> <alto> <px> <py> [<px> <py> ...]
"""
import json
import math
import struct
import sys
from pathlib import Path

import numpy as np

RAIZ = Path(__file__).resolve().parent.parent
T = {5120: "i1", 5121: "u1", 5122: "<i2", 5123: "<u2", 5125: "<u4", 5126: "<f4"}


def primitivas(f):
    b = f.read_bytes()
    n = struct.unpack("<I", b[12:16])[0]
    j = json.loads(b[20:20 + n])
    base = 20 + n + 8

    def leer(i, c):
        a = j["accessors"][i]
        w = j["bufferViews"][a["bufferView"]]
        return np.frombuffer(b, T[a["componentType"]], a["count"] * c, base + w.get("byteOffset", 0) + a.get("byteOffset", 0)).reshape(-1, c)
    for m in j["meshes"]:
        for p in m["primitives"]:
            P = leer(p["attributes"]["POSITION"], 3)
            yield j["materials"][p["material"]]["name"], np.column_stack([P[:, 0], -P[:, 2], P[:, 1]]).astype(float), leer(p["indices"], 1).reshape(-1, 3)


def main():
    vista, W, H, *pts = sys.argv[1], *map(float, sys.argv[2:])
    v = next(x for x in json.loads((RAIZ / "web/zona.json").read_text(encoding="utf-8"))["vistas"] if x["nombre"] == vista)
    o = np.array(v["pos"], float)
    d = np.array(v["mira"], float) - o
    d /= np.linalg.norm(d)
    r = np.cross(d, [0, 0, 1])
    r /= np.linalg.norm(r)
    u = np.cross(r, d)
    k = math.tan(math.radians(v["fov"]) / 2)
    rayos = [d + r * ((px - W / 2) / (H / 2)) * k - u * ((py - H / 2) / (H / 2)) * k for px, py in zip(pts[::2], pts[1::2])]
    rayos = [q / np.linalg.norm(q) for q in rayos]
    dan = [[] for _ in rayos]
    for f in sorted((RAIZ / "salida").glob("*/instancias.json")):
        D = json.loads(f.read_text(encoding="utf-8"))
        for m, ins in D["instancias"].items():
            if len(ins) > 40 or not (f.parent / f"{m}.glb").exists():
                continue
            prims = list(primitivas(f.parent / f"{m}.glb"))
            for x, y, z, giro, esc in ins:
                c, s = math.cos(math.radians(giro)) * esc, math.sin(math.radians(giro)) * esc
                for nombre, P, I in prims:
                    Q = np.column_stack([P[:, 0] * c - P[:, 1] * s + x, P[:, 0] * s + P[:, 1] * c + y, P[:, 2] * esc + z])
                    lo, hi = Q.min(0), Q.max(0)
                    for n, ra in enumerate(rayos):
                        with np.errstate(divide="ignore", invalid="ignore"):
                            a, b = (lo - o) / ra, (hi - o) / ra
                        if np.nanmin(np.maximum(a, b)) < max(np.nanmax(np.minimum(a, b)), 0):
                            continue                                  # el rayo no toca la caja
                        A = Q[I[:, 0]]
                        e1, e2 = Q[I[:, 1]] - A, Q[I[:, 2]] - A
                        h = np.cross(ra, e2)
                        de = (e1 * h).sum(1)
                        de[np.abs(de) < 1e-12] = 1e-12
                        S = o - A
                        uu = (S * h).sum(1) / de
                        g = np.cross(S, e1)
                        vv = (g @ ra) / de
                        t = (e2 * g).sum(1) / de
                        ok = (uu >= 0) & (vv >= 0) & (uu + vv <= 1) & (t > .5)
                        if ok.any():
                            t0 = float(t[ok].min())
                            dan[n].append((round(t0, 1), f.parent.name, m, nombre, [round(q, 1) for q in o + ra * t0]))
    for n, b in enumerate(dan):
        print(f"({pts[2 * n]:.0f}, {pts[2 * n + 1]:.0f})")
        for q in sorted(b)[:3]:
            print("   ", *q)


if __name__ == "__main__":
    main()
