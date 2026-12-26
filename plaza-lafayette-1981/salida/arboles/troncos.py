"""Dónde va cada tronco. El centro de la copa del láser no es el pie del árbol: manda la base calcada o medida en una captura, luego el
tronco medido de plano_plaza.json (versión de Unreal) bajo esa copa, y si no, el centro del láser sacado de calzada, vías, sendas y edificios.
"""
import json
import math
from pathlib import Path

import numpy as np
from scipy import ndimage

R = Path(__file__).resolve().parents[2]
PLANO = json.loads(Path("D:/dev/plaza-lafayette/datos/plano_plaza.json").read_text(encoding="utf-8"))["arboles"]
ADULTOS = {"Southern Live Oak": "roble", "Southern Magnolia": "magnolia", "American Sycamore": "sicomoro"}
FIJOS = {13: "A38", 14: "A34", 15: "A34", 17: "A8"}          # los ejemplos del encargo; 14 y 15 son un solo árbol con la copa partida
MARGEN = .4

_T = np.load(R / "datos/suelo/tipos.npz")
_NOMBRES = [str(n) for n in _T["nombres"]]
_RES, _X0, _Y1 = float(_T["res"]), float(_T["x0"]), float(_T["y1"])
_VETADO = np.isin(_T["t"], [_NOMBRES.index(n) for n in ("asfalto", "via", "senda", "edificio")])
# metros desde el centro de cada celda hasta la celda vetada más cercana (media celda menos hasta su borde)
_DIST = ndimage.distance_transform_edt(~_VETADO) * _RES - _RES / 2


def holgura(x, y):
    i = min(_DIST.shape[0] - 1, max(0, int((_Y1 - y) / _RES)))
    j = min(_DIST.shape[1] - 1, max(0, int((x - _X0) / _RES)))
    return float(_DIST[i, j])


def sacar(x, y):
    """El punto válido más cercano, del lado de la plaza (como fuera_de_calzada de la versión de Unreal)."""
    if holgura(x, y) >= MARGEN:
        return float(x), float(y)
    g = np.arange(-25, 25.01, .25)
    dx, dy = np.meshgrid(g, g)
    px, py = (x + dx).ravel(), (y + dy).ravel()
    i = np.clip(((_Y1 - py) / _RES).astype(int), 0, _DIST.shape[0] - 1)
    j = np.clip(((px - _X0) / _RES).astype(int), 0, _DIST.shape[1] - 1)
    vale = _DIST[i, j] >= MARGEN
    coste = np.hypot(dx.ravel(), dy.ravel()) + .5 * np.maximum(np.hypot(px, py) - math.hypot(x, y), 0)
    k = int(np.argmin(np.where(vale, coste, np.inf)))
    assert vale[k], (x, y)
    return round(float(px[k]), 2), round(float(py[k]), 2)


def repartir(L, excluidas=()):
    """{índice del láser: (ficha de plano_plaza)}: cada tronco una sola vez, primero los fijos y luego por cercanía."""
    por_id = {t["id"]: t for t in PLANO}
    suyo = {i: por_id[k] for i, k in FIJOS.items() if i != 15}
    cogidos = {t["id"] for t in suyo.values()}
    pares = []
    for i, a in enumerate(L):
        if i in suyo or i in excluidas or len(a["puntos"]) < 60 or a.get("calco"):
            continue
        P = np.array(a["puntos"], float)[:, :2] + a["base"]
        c = P.mean(0)
        radio = float(np.percentile(np.hypot(*(P - c).T), 92))
        for t in PLANO:
            d = math.hypot(t["x"] - c[0], t["y"] - c[1])
            if t["especie"] in ADULTOS and d < max(4.0, radio * .9):
                pares.append((0 if t["especie"] != "Southern Live Oak" else 1, d, i, t["id"]))
    # los calcos ya tienen su pie: el tronco del plano que esté a su lado queda cogido
    for a in L:
        if a.get("calco"):
            cerca = min(PLANO, key=lambda t: math.hypot(t["x"] - a["base"][0], t["y"] - a["base"][1]))
            if math.hypot(cerca["x"] - a["base"][0], cerca["y"] - a["base"][1]) < 3:
                cogidos.add(cerca["id"])
    for _, d, i, k in sorted(pares):
        if i not in suyo and k not in cogidos:
            suyo[i] = por_id[k]
            cogidos.add(k)
    return suyo
