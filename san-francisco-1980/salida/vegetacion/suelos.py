"""Cota del suelo que han hecho otras piezas (parque, plaza, mansión, catedral), leída de sus GLB de nivel 0.

`cota_de_pieza(x, y, z_guia)` -> (z, "pieza/malla") del triángulo casi horizontal más cercano a z_guia bajo ese punto, o None.
Sin dependencias fuera de numpy.
"""
import json
import math
import re
import struct
from pathlib import Path

import numpy as np

SALIDA = Path(__file__).parents[1]
SUELOS = re.compile(r"losa|cesped|suelo|solar|jardin|parterre|pavimento|camino|plaza|terraza|arenero|solado|patio|terreno|loseta", re.I)
_TIPOS = {5120: "i1", 5121: "u1", 5122: "<i2", 5123: "<u2", 5125: "<u4", 5126: "<f4"}
_ANCHO = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}


def leer_glb(f, solo=None):
    """Triángulos (N, 3, 3) en ejes del juego (x este, y norte, z arriba)."""
    b = f.read_bytes()
    n = struct.unpack("<I", b[12:16])[0]
    j = json.loads(b[20:20 + n])
    datos = b[28 + n:]

    def acc(i):
        a = j["accessors"][i]
        v = j["bufferViews"][a["bufferView"]]
        t, k = np.dtype(_TIPOS[a["componentType"]]), _ANCHO[a["type"]]
        ini = v.get("byteOffset", 0) + a.get("byteOffset", 0)
        paso = v.get("byteStride", t.itemsize * k)
        crudo = np.frombuffer(datos, np.uint8, paso * (a["count"] - 1) + t.itemsize * k, ini)
        idx = np.arange(a["count"])[:, None] * paso + np.arange(t.itemsize * k)
        return crudo[idx].copy().view(t).reshape(a["count"], k)

    out = []

    def nodo(i, m):
        nd = j["nodes"][i]
        local = np.eye(4)
        if "matrix" in nd:
            local = np.array(nd["matrix"], float).reshape(4, 4).T
        else:
            x, y, z, w = nd.get("rotation", [0, 0, 0, 1])
            r = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                          [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                          [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
            local[:3, :3] = r * np.array(nd.get("scale", [1, 1, 1]), float)
            local[:3, 3] = nd.get("translation", [0, 0, 0])
        m = m @ local
        if "mesh" in nd:
            for p in j["meshes"][nd["mesh"]]["primitives"]:
                if solo and not solo.search(j["materials"][p["material"]]["name"]):
                    continue
                v = acc(p["attributes"]["POSITION"]).astype(float)
                v = v @ m[:3, :3].T + m[:3, 3]
                ix = acc(p["indices"]).ravel() if "indices" in p else np.arange(len(v))
                out.append(v[ix.astype(int)].reshape(-1, 3, 3))
        for h in nd.get("children", []):
            nodo(h, m)

    for i in j["scenes"][j.get("scene", 0)]["nodes"]:
        nodo(i, np.eye(4))
    if not out:
        return np.zeros((0, 3, 3))
    t = np.concatenate(out)
    return np.stack([t[..., 0], -t[..., 2], t[..., 1]], -1)


def cargar():
    tris, nombres = [], []
    for pieza in ("parque", "plaza", "mansion", "catedral"):
        f = SALIDA / pieza / "instancias.json"
        if not f.exists():
            continue
        d = json.loads(f.read_text(encoding="utf-8"))
        for malla, lista in d.get("instancias", {}).items():
            g = SALIDA / pieza / f"{malla}.glb"
            if not SUELOS.search(malla) or not g.exists():
                continue
            base = leer_glb(g)
            for x, y, z, giro, esc in lista:
                a = math.radians(giro)
                r = np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]])
                t = (base * esc) @ r.T + np.array([x, y, z])
                nz = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
                lon = np.linalg.norm(nz, axis=1)
                t = t[(lon > .02) & (nz[:, 2] > .7 * lon)]           # solo lo que mira hacia arriba y no es una hoja (menos de 1 dm²)
                tris.append(t)
                nombres += [f"{pieza}/{malla}"] * len(t)
    return (np.concatenate(tris) if tris else np.zeros((0, 3, 3))), np.array(nombres)


TRIS, NOMBRES = cargar()


def cota_de_pieza(x, y, z_guia, margen=1.2):
    if not len(TRIS):
        return None
    a, b, c = TRIS[:, 0], TRIS[:, 1], TRIS[:, 2]
    d = (b[:, 1] - c[:, 1]) * (a[:, 0] - c[:, 0]) + (c[:, 0] - b[:, 0]) * (a[:, 1] - c[:, 1])
    ok = np.abs(d) > 1e-9
    d = np.where(ok, d, 1)
    u = ((b[:, 1] - c[:, 1]) * (x - c[:, 0]) + (c[:, 0] - b[:, 0]) * (y - c[:, 1])) / d
    v = ((c[:, 1] - a[:, 1]) * (x - c[:, 0]) + (a[:, 0] - c[:, 0]) * (y - c[:, 1])) / d
    ok &= (u >= -1e-6) & (v >= -1e-6) & (u + v <= 1 + 1e-6)
    if not ok.any():
        return None
    z = u * a[:, 2] + v * b[:, 2] + (1 - u - v) * c[:, 2]
    z = np.where(ok & (np.abs(z - z_guia) < margen), z, -1e9)
    i = int(z.argmax())                                             # la capa de arriba de las que caen cerca
    return (float(z[i]), str(NOMBRES[i])) if z[i] > -1e8 else None
