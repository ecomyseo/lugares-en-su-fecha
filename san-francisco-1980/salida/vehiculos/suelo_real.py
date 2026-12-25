"""Superficie que de verdad se ve bajo los solares y la cubierta: las mallas de las piezas que la construyen.

`tools/cota.py` es el terreno. En los solares de Kearny, en la losa del garaje de la plaza y en la cubierta del 1045
hay obra encima (o por debajo) del terreno, y un coche asentado con la cota quedaba flotando hasta 11 m.
"""
import json
import struct
from functools import lru_cache
from pathlib import Path

import numpy as np

SALIDA = Path(__file__).resolve().parents[1]
CEL = 4.0
# lote de `gen.py` -> ficheros de malla cuya cara de arriba pisan los coches (todas en coordenadas del mundo)
FUENTES = {
    "solar_APS1": ("plaza/losa.glb",),
    "solar_PZ135": ("plaza/solar.glb",),
    "solar_PS008": ("suelo/suelo_c*.glb",),
    "solar_SG003": ("suelo/suelo_c*.glb",),
    "cubierta_1045": ("masonic/garaje1045.glb",),
}


def _triangulos(f):
    """Triángulos (n, 3, 3) de un GLB en ejes del juego (x este, y norte, z arriba)."""
    b = f.read_bytes()
    n = struct.unpack("<I", b[12:16])[0]
    j, d = json.loads(b[20:20 + n]), b[28 + n:]

    def acc(i):
        a = j["accessors"][i]
        v = j["bufferViews"][a["bufferView"]]
        t = np.dtype({5121: "u1", 5123: "<u2", 5125: "<u4", 5126: "<f4"}[a["componentType"]])
        k = {"SCALAR": 1, "VEC3": 3}[a["type"]]
        paso = v.get("byteStride", t.itemsize * k)
        ini = v.get("byteOffset", 0) + a.get("byteOffset", 0)
        crudo = np.frombuffer(d, np.uint8, paso * (a["count"] - 1) + t.itemsize * k, ini)
        return crudo[np.arange(a["count"])[:, None] * paso + np.arange(t.itemsize * k)].copy().view(t).reshape(a["count"], k)

    out = []
    for m in j["meshes"]:
        for p in m["primitives"]:
            v = acc(p["attributes"]["POSITION"]).astype(float)
            v = np.stack([v[:, 0], -v[:, 2], v[:, 1]], -1)
            out.append(v[acc(p["indices"]).ravel().astype(np.int64).reshape(-1, 3)])
    return np.concatenate(out)


@lru_cache(maxsize=None)
def _indice(lote):
    """(triángulos horizontales, rejilla celda -> índices) de las mallas que pisa un lote."""
    T = np.concatenate([_triangulos(f) for patron in FUENTES[lote] for f in sorted(SALIDA.glob(patron))])
    n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
    largo = np.linalg.norm(n, axis=1)
    T = T[(largo > 1e-9) & (np.abs(n[:, 2]) > 0.8 * largo)]
    rej = {}
    lo, hi = np.floor(T[..., :2].min(1) / CEL).astype(int), np.floor(T[..., :2].max(1) / CEL).astype(int)
    for k in range(len(T)):
        for cx in range(lo[k, 0], hi[k, 0] + 1):
            for cy in range(lo[k, 1], hi[k, 1] + 1):
                rej.setdefault((cx, cy), []).append(k)
    return T, {c: np.array(v) for c, v in rej.items()}


def altura(lote, x, y):
    """Cota de la cara más alta bajo (x, y), o nan si la obra no llega ahí."""
    T, rej = _indice(lote)
    ids = rej.get((int(np.floor(x / CEL)), int(np.floor(y / CEL))))
    if ids is None:
        return float("nan")
    A, B, C = T[ids, 0], T[ids, 1], T[ids, 2]
    det = (B[:, 0] - A[:, 0]) * (C[:, 1] - A[:, 1]) - (C[:, 0] - A[:, 0]) * (B[:, 1] - A[:, 1])
    det = np.where(np.abs(det) < 1e-9, np.nan, det)
    l1 = ((x - A[:, 0]) * (C[:, 1] - A[:, 1]) - (C[:, 0] - A[:, 0]) * (y - A[:, 1])) / det
    l2 = ((B[:, 0] - A[:, 0]) * (y - A[:, 1]) - (x - A[:, 0]) * (B[:, 1] - A[:, 1])) / det
    dentro = (l1 >= -1e-6) & (l2 >= -1e-6) & (l1 + l2 <= 1 + 1e-6)
    if not dentro.any():
        return float("nan")
    z = A[:, 2] + l1 * (B[:, 2] - A[:, 2]) + l2 * (C[:, 2] - A[:, 2])
    return float(z[dentro].max())


def asienta(lote, x, y, giro):
    """¿Cabe un coche? Las 3 x 13 muestras de su huella se separan menos de 17 cm de un plano (bordillos y muros, fuera).
    Devuelve la pendiente del plano o None si no hay sitio."""
    u = np.array([np.cos(np.radians(giro)), np.sin(np.radians(giro))])
    v = np.array([-u[1], u[0]])
    q = [(a, b) for a in np.linspace(-2.4, 2.4, 13) for b in (-0.9, 0.0, 0.9)]
    z = np.array([altura(lote, x + u[0] * a + v[0] * b, y + u[1] * a + v[1] * b) for a, b in q])
    if np.isnan(z).any():
        return None
    M = np.array([[a, b, 1.0] for a, b in q])
    coef = np.linalg.lstsq(M, z, rcond=None)[0]
    pend = float(np.hypot(coef[0], coef[1]))
    return pend if np.abs(M @ coef - z).max() < 0.17 and pend < 0.32 else None
