"""El suelo tal como se pinta (salida/suelo): qué hay en (x, y) y a qué cota. Lectura de sus GLB; no escribe nada."""
import json
import struct
from pathlib import Path

import numpy as np

D = Path("D:/dev/boston-1981/salida/suelo")
CAPAS = ("calzada", "adoquin", "acera", "ladrillo", "hierba", "patio", "muelle", "fondo")
RODADA = (0, 1)
PEATON = (2, 3)
CELDA = 4.0


def _carga():
    inst = json.loads((D / "instancias.json").read_text(encoding="utf-8"))["instancias"]
    T, K = [], []
    for nombre, lista in inst.items():
        b = (D / f"{nombre}.glb").read_bytes()
        n = struct.unpack("<I", b[12:16])[0]
        g = json.loads(b[20:20 + n])
        bin_ = b[28 + n:]

        def acc(i):
            a = g["accessors"][i]
            v = g["bufferViews"][a["bufferView"]]
            tipo = {5126: np.float32, 5123: np.uint16, 5125: np.uint32}[a["componentType"]]
            ancho = {"SCALAR": 1, "VEC3": 3}[a["type"]]
            assert v.get("byteStride") in (None, ancho * tipo().itemsize)
            return np.frombuffer(bin_, tipo, a["count"] * ancho, v.get("byteOffset", 0) + a.get("byteOffset", 0)).reshape(-1, ancho)

        ox, oy, oz = lista[0][:3]
        for m in g["meshes"]:
            for p in m["primitives"]:
                capa = g["materials"][p["material"]]["name"].replace("suelo_", "")
                if capa not in CAPAS:
                    continue
                P = acc(p["attributes"]["POSITION"]).astype(float)
                I = acc(p["indices"]).ravel() if "indices" in p else np.arange(len(P))
                t = P[I].reshape(-1, 3, 3)
                T.append(np.stack([t[..., 0] + ox, -t[..., 2] + oy, t[..., 1] + oz], -1))
                K.append(np.full(len(t), CAPAS.index(capa)))
    T, K = np.concatenate(T), np.concatenate(K)
    # solo caras que se pisan (no muros ni bordillos)
    n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
    plano = np.abs(n[:, 2]) > .5 * (np.linalg.norm(n, axis=1) + 1e-12)
    return T[plano], K[plano]


_T, _K = _carga()
_rejilla = {}
_lo = np.floor(_T[:, :, :2].min(1) / CELDA).astype(int)
_hi = np.floor(_T[:, :, :2].max(1) / CELDA).astype(int)
for _i, ((_a, _b), (_c, _d)) in enumerate(zip(_lo, _hi)):
    for _x in range(_a, _c + 1):
        for _y in range(_b, _d + 1):
            _rejilla.setdefault((_x, _y), []).append(_i)
_rejilla = {k: np.array(v) for k, v in _rejilla.items()}


def suelo(x, y):
    """(capa, z) de lo que se pisa en (x, y), la más alta; (None, None) si no hay nada."""
    ids = _rejilla.get((int(x // CELDA), int(y // CELDA)))
    if ids is None:
        return None, None
    t = _T[ids]
    a, b, c = t[:, 0], t[:, 1], t[:, 2]
    d = (b[:, 1] - c[:, 1]) * (a[:, 0] - c[:, 0]) + (c[:, 0] - b[:, 0]) * (a[:, 1] - c[:, 1])
    ok = np.abs(d) > 1e-9
    d = np.where(ok, d, 1)
    u = ((b[:, 1] - c[:, 1]) * (x - c[:, 0]) + (c[:, 0] - b[:, 0]) * (y - c[:, 1])) / d
    v = ((c[:, 1] - a[:, 1]) * (x - c[:, 0]) + (a[:, 0] - c[:, 0]) * (y - c[:, 1])) / d
    w = 1 - u - v
    dentro = ok & (u >= -1e-6) & (v >= -1e-6) & (w >= -1e-6)
    if not dentro.any():
        return None, None
    z = u * a[:, 2] + v * b[:, 2] + w * c[:, 2]
    i = np.flatnonzero(dentro)[np.argmax(z[dentro])]
    return int(_K[ids[i]]), float(z[i])
