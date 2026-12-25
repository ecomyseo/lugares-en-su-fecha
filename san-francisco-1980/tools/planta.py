"""Planta cenital de lo construido, en coordenadas de calle, para ponerla al lado de las aéreas.

    python -X utf8 tools/planta.py s0 s1 t0 t1 salida.png [px por metro=8] [norte]

Lee los GLB de nivel 1 (o 0) de cada pieza con sus instancias, los pinta con z-buffer desde arriba, con el sol del juego
(sin sombra arrojada) y rejilla cada 10 m. Con «norte», la imagen va girada como la aérea (norte arriba).
"""
import json
import math
import struct
import sys
from pathlib import Path

import numpy as np
from numba import njit
from PIL import Image, ImageDraw

R = Path(__file__).parents[1]
sys.path.insert(0, str(R / "tools"))
import geo  # noqa: E402

TIPOS = {5120: "i1", 5121: "u1", 5122: "<i2", 5123: "<u2", 5125: "<u4", 5126: "<f4"}
ANCHO = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}
NORMA = {"u1": 255.0, "<u2": 65535.0, "i1": 127.0, "<i2": 32767.0}


def glb(f):
    """(vértices en ejes del juego, color por vértice o None, triángulos, material) de cada primitiva."""
    b = f.read_bytes()
    n = struct.unpack("<I", b[12:16])[0]
    j, d = json.loads(b[20:20 + n]), b[28 + n:]

    def acc(i, norma=False):
        a = j["accessors"][i]
        v = j["bufferViews"][a["bufferView"]]
        t, k = np.dtype(TIPOS[a["componentType"]]), ANCHO[a["type"]]
        paso = v.get("byteStride", t.itemsize * k)
        ini = v.get("byteOffset", 0) + a.get("byteOffset", 0)
        crudo = np.frombuffer(d, np.uint8, paso * (a["count"] - 1) + t.itemsize * k, ini)
        q = crudo[np.arange(a["count"])[:, None] * paso + np.arange(t.itemsize * k)].copy().view(t).reshape(a["count"], k)
        return q / NORMA[t.str if t.str in NORMA else t.name if t.name in NORMA else "u1"] if norma and t.kind != "f" else q

    out = []
    for m in j["meshes"]:
        for p in m["primitives"]:
            at = p["attributes"]
            v = acc(at["POSITION"]).astype(float)
            c = acc(at["COLOR_0"], True)[:, :3].astype(float) if "COLOR_0" in at else None
            ix = acc(p["indices"]).ravel().astype(np.int64) if "indices" in p else np.arange(len(v))
            mat = j["materials"][p["material"]]["name"] if "material" in p else ""
            out.append((np.stack([v[:, 0], -v[:, 2], v[:, 1]], -1), c, ix.reshape(-1, 3), mat))
    return out


@njit(cache=True)
def pinta(X, Y, Z, C, im, zb):
    h, w = zb.shape
    for i in range(X.shape[0]):
        x0, x1, x2 = X[i]
        y0, y1, y2 = Y[i]
        a = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)
        if abs(a) < 1e-9:
            continue
        u0, u1 = max(0, int(min(x0, x1, x2))), min(w - 1, int(max(x0, x1, x2)) + 1)
        v0, v1 = max(0, int(min(y0, y1, y2))), min(h - 1, int(max(y0, y1, y2)) + 1)
        for v in range(v0, v1 + 1):
            for u in range(u0, u1 + 1):
                px, py = u + .5, v + .5
                l1 = ((px - x0) * (y2 - y0) - (x2 - x0) * (py - y0)) / a
                l2 = ((x1 - x0) * (py - y0) - (px - x0) * (y1 - y0)) / a
                if l1 < 0 or l2 < 0 or l1 + l2 > 1:
                    continue
                z = Z[i, 0] + l1 * (Z[i, 1] - Z[i, 0]) + l2 * (Z[i, 2] - Z[i, 0])
                if z > zb[v, u]:
                    zb[v, u] = z
                    im[v, u, 0], im[v, u, 1], im[v, u, 2] = C[i]


def color_base(pieza, mats, nombre, cache={}):
    k = (pieza, nombre)
    if k not in cache:
        m = mats.get(nombre) or COMUN.get(nombre) or {}
        c = m.get("media") or m.get("color")
        if isinstance(c, str) and c.startswith("#"):
            c = [int(c[i:i + 2], 16) / 255 for i in (1, 3, 5)]
        elif isinstance(c, str):
            f = R / "salida" / pieza / c
            f = f if f.exists() else R / "salida" / "comun" / c
            c = [.5, .5, .5]
            if f.exists():
                a = np.asarray(Image.open(f).convert("RGBA").resize((32, 32)), float) / 255
                p = a[..., 3:] + 1e-4
                c = list((a[..., :3] * p).sum((0, 1)) / p.sum((0, 1)))
        c = list(c)[:3] if isinstance(c, (list, tuple)) else [.5, .5, .5]
        if max(c) > 1.5:
            c = [v / 255 for v in c]
        t = m.get("tinte")
        if isinstance(t, (list, tuple)):
            c = [a * b for a, b in zip(c, t)]
        cache[k] = np.array(c, float)
    return cache[k]


f = R / "salida" / "comun" / "materiales.json"
COMUN = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}


def main():
    s0, s1, t0, t1 = map(float, sys.argv[1:5])
    sal = sys.argv[5]
    E = float(sys.argv[6]) if len(sys.argv) > 6 else 8
    norte = "norte" in sys.argv
    W, H = round((s1 - s0) * E), round((t1 - t0) * E)
    o = np.array(geo.de_calle(0, 0), float)
    us, ut = np.array(geo.de_calle(1, 0), float) - o, np.array(geo.de_calle(0, 1), float) - o
    M = np.linalg.inv(np.stack([us, ut], 1))
    if norte:                                                       # x este, y norte alrededor del centro
        c = np.array(geo.de_calle((s0 + s1) / 2, (t0 + t1) / 2), float)
        a, b = np.abs(us) * (s1 - s0) + np.abs(ut) * (t1 - t0)
        W, H = round(a * E), round(b * E)
    im, zb = np.full((H, W, 3), .12), np.full((H, W), -1e9)
    sol = np.array([-.69, -.35, .63])

    def lienzo(p):
        if norte:
            return (p[..., 0] - c[0]) * E + W / 2, H / 2 - (p[..., 1] - c[1]) * E
        q = (p[..., :2] - o) @ M.T
        return (q[..., 0] - s0) * E, (t1 - q[..., 1]) * E

    for inst in sorted((R / "salida").glob("*/instancias.json")):
        pieza = inst.parent.name
        if "prueba" in pieza or pieza == "comun":
            continue
        d = json.loads(inst.read_text(encoding="utf-8"))
        fm = inst.parent / "materiales.json"
        mats = json.loads(fm.read_text(encoding="utf-8")) if fm.exists() else {}
        for malla, lista in d.get("instancias", {}).items():
            g = inst.parent / f"{malla}_lod1.glb"
            g = g if g.exists() and pieza != "vegetacion" else inst.parent / f"{malla}.glb"
            if not g.exists():
                continue
            prims = None
            for q in lista:
                x, y, z = q[:3]
                gi, e = math.radians(q[3] if len(q) > 3 else 0), q[4] if len(q) > 4 else 1
                ex, ey, ez = e if isinstance(e, list) else (e, e, e)
                if prims is None:
                    prims = glb(g)
                    rad = max((np.abs(p[0]).max() for p in prims), default=0) * 1.5
                u, v = lienzo(np.array([[x, y, z]]))
                if u[0] < -rad * E or u[0] > W + rad * E or v[0] < -rad * E or v[0] > H + rad * E:
                    continue
                co, se = math.cos(gi), math.sin(gi)
                for p, col, ix, mat in prims:
                    a = p * (ex, ey, ez)
                    a = np.stack([a[:, 0] * co - a[:, 1] * se + x, a[:, 0] * se + a[:, 1] * co + y, a[:, 2] + z], -1)
                    T = a[ix]
                    n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
                    n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12
                    n[n[:, 2] < 0] *= -1
                    luz = .42 + .75 * np.clip(n @ sol, 0, 1)
                    base = color_base(pieza, mats, mat)
                    C = (base if col is None else base * col[ix].mean(1)) * luz[:, None]
                    U, V = lienzo(T)
                    pinta(U.astype(float), V.astype(float), T[..., 2].astype(float), np.broadcast_to(C, (len(T), 3)).astype(float).copy(), im, zb)
    img = Image.fromarray((np.clip(im, 0, 1) ** .9 * 255).astype(np.uint8))
    dr = ImageDraw.Draw(img)

    def pt(s, t):
        u, v = lienzo(np.array([geo.de_calle(s, t)], float))
        return float(u[0]), float(v[0])

    for s in range(int(math.ceil(s0 / 10) * 10), int(s1) + 1, 10):
        dr.line([pt(s, t0), pt(s, t1)], fill=(255, 230, 0) if s % 50 == 0 else (0, 200, 200))
        dr.text(pt(s, t0 + 3), str(s), fill=(255, 255, 255))
    for t in range(int(math.ceil(t0 / 10) * 10), int(t1) + 1, 10):
        dr.line([pt(s0, t), pt(s1, t)], fill=(255, 230, 0) if t % 50 == 0 else (0, 200, 200))
        dr.text(pt(s0 + .5, t), str(t), fill=(255, 255, 255))
    img.save(sal)
    print(sal, img.size)


main()
