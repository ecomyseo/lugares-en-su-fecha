"""Altura y tipo del suelo pisable (pieza Suelo), para apoyar objetos encima.

    from suelo_altura import altura, tipo, nombre_tipo
    z = altura(x, y)          # metros; admite escalares o vectores (mismas unidades que geo.py)
    t = tipo(x, y)            # código; nombre_tipo(t) -> "calzada", "acera", "cesped", "agua", "edificio"...

Rejilla de 0,5 m en salida/suelo/altura.npz, |x|,|y| <= 760 m. Fuera de ella devuelve el borde.
En "edificio" la altura es la del terreno bajo la casa. Sobre los viaductos de Puente da el suelo de debajo.
En los dos pasos de calle (Shore Road sobre la Belt y la 92 sobre la Gowanus) da el tablero; con bajo=True, la autopista de debajo.
"""
from pathlib import Path

import numpy as np

_d = None


def _datos():
    global _d
    if _d is None:
        with np.load(Path(__file__).resolve().parent.parent / "salida/suelo/altura.npz") as f:
            _d = {k: f[k] for k in f.files}
    return _d


def _ij(x, y):
    d = _datos()
    c = (np.asarray(x, float) - float(d["x0"])) / float(d["paso"]) - 0.5
    f = (float(d["y1"]) - np.asarray(y, float)) / float(d["paso"]) - 0.5
    n = d["z"].shape[0] - 1
    return np.clip(f, 0, n), np.clip(c, 0, n), n


def altura(x, y, bajo=False):
    f, c, n = _ij(x, y)
    z = _datos()["bajo" if bajo else "z"]
    i, j = np.minimum(f.astype(int), n - 1), np.minimum(c.astype(int), n - 1)
    a, b = f - i, c - j
    # no se interpola a través de un bordillo o un muro: en saltos de más de 8 cm se toma la celda más próxima
    q = np.stack([z[i, j], z[i, j + 1], z[i + 1, j], z[i + 1, j + 1]])
    lin = q[0] * (1 - a) * (1 - b) + q[1] * (1 - a) * b + q[2] * a * (1 - b) + q[3] * a * b
    prox = z[np.rint(f).astype(int), np.rint(c).astype(int)]
    r = np.where(q.max(0) - q.min(0) > 0.08, prox, lin)
    return float(r) if r.ndim == 0 else r


def tipo(x, y):
    f, c, _ = _ij(x, y)
    r = _datos()["tipo"][np.rint(f).astype(int), np.rint(c).astype(int)]
    return int(r) if r.ndim == 0 else r


def nombre_tipo(t):
    return str(_datos()["nombres"][int(t)])
