"""Suelo compartido de Central Park 1981: altura y tipo de suelo en cualquier punto (vectorizado). Dueño: pieza «suelo».

    import sys; sys.path.insert(0, "D:/dev/central-park-1981/tools"); import suelo
    z = suelo.altura(x, y)            # m NAVD88; x, y números o matrices (coordenadas de geo.py)
    t = suelo.tipo(x, y)              # códigos uint8; suelo.NOMBRES[t]
    suelo.es(x, y, "cesped", "tierra")  # máscara booleana

Usa salida/suelo/altura.npz (plano definitivo, lo escribe tools/suelo_plano.py). Si no existe aún, una versión provisional con
terreno.tif y las capas oficiales. El agua devuelve el FONDO (bajo la lámina); la cota de cada lámina está en datos/cotas.json.
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
import geo

NOMBRES = ["agua", "calzada", "acera_hex", "bordillo", "cesped", "tierra", "senda", "herradura", "adoquin", "roca",
           "edificio", "pista", "losa", "escalera", "arena", "hormigon", "muro", "bosque", "pradera"]
(AGUA, CALZADA, ACERA_HEX, BORDILLO, CESPED, TIERRA, SENDA, HERRADURA, ADOQUIN, ROCA, EDIFICIO, PISTA, LOSA, ESCALERA, ARENA,
 HORMIGON, MURO, BOSQUE, PRADERA) = range(len(NOMBRES))
FUERA = 255
BAJOS = (AGUA, CALZADA, ADOQUIN)
ALZA = 0.15

# rejilla girada con la cuadrícula de Manhattan: a = a lo largo de las avenidas (hacia el «norte»), b = hacia la Quinta
U = np.array([np.sin(geo.GIRO), np.cos(geo.GIRO)])
W = np.array([U[1], -U[0]])
A0, A1, B0, B1 = -1150.0, 1180.0, -520.0, 520.0
R = 0.25                                            # metros por celda del ráster de tipos; el de alturas va a 2R
ALTO, ANCHO = int(round((A1 - A0) / R)), int(round((B1 - B0) / R))
_DATOS = None


def ab(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float)
    return x * U[0] + y * U[1], x * W[0] + y * W[1]


def xy(a, b):
    a, b = np.asarray(a, float), np.asarray(b, float)
    return a * U[0] + b * W[0], a * U[1] + b * W[1]


def pix(p, r=R):
    """Puntos (N,2) en metros locales -> coordenadas de píxel (columna, fila) del ráster de paso r, para OpenCV."""
    a, b = ab(p[:, 0], p[:, 1])
    return np.column_stack([(b - B0) / r - 0.5, (A1 - a) / r - 0.5])


def centros(r):
    """Coordenadas x, y (matrices float32) de los centros de celda de paso r."""
    a = A1 - (np.arange(int(round((A1 - A0) / r))) + 0.5) * r
    b = B0 + (np.arange(int(round((B1 - B0) / r))) + 0.5) * r
    x = a[:, None] * U[0] + b[None] * W[0]
    y = a[:, None] * U[1] + b[None] * W[1]
    return x, y


def _cargar():
    global _DATOS
    if _DATOS is None:
        f = geo.RAIZ / "salida/suelo/altura.npz"
        if f.exists():
            d = np.load(f)
            _DATOS = d["S"], d["tipo"]
        else:
            _DATOS = _provisional()
    return _DATOS


def _provisional():
    import json

    import cv2
    x, y = centros(1.0)
    S = geo.Terreno()(x.ravel(), y.ravel()).reshape(x.shape).astype(np.float32)
    t = np.full((ALTO, ANCHO), CESPED, np.uint8)

    def pinta(q, v):
        cv2.fillPoly(t, [np.round(pix(a) * 8).astype(np.int32) for a in q], v, cv2.LINE_8, 3)

    for capa, v in (("calzada", CALZADA), ("edificios", EDIFICIO), ("agua", AGUA)):
        for _, g in geo.capa(capa):
            for q in geo.anillos(g):
                pinta(q, v)
    o = json.loads((geo.DL / "osm.json").read_text(encoding="utf-8"))
    for via in o["vias"]:
        k = [n for n in via["nodos"] if n in o["nodos"]]
        if len(k) < 3 or via["tags"].get("natural") != "bare_rock":
            continue
        q = np.array([o["nodos"][n] for n in k])
        pinta([np.column_stack(geo.a_local(q[:, 0], q[:, 1]))], ROCA)
    return S, t


def altura(x, y):
    from scipy.ndimage import map_coordinates
    S, _ = _cargar()
    r = (A1 - A0) / S.shape[0]
    escalar = np.isscalar(x)
    x, y = np.atleast_1d(np.asarray(x, float)), np.atleast_1d(np.asarray(y, float))
    a, b = ab(x, y)
    fi, co = (A1 - a) / r - 0.5, (b - B0) / r - 0.5
    z = map_coordinates(S, [fi.ravel(), co.ravel()], order=1, mode="nearest").reshape(x.shape)
    fuera = (a < A0) | (a > A1) | (b < B0) | (b > B1)
    if fuera.any():
        z[fuera] = geo.Terreno()(x[fuera], y[fuera])
    t = tipo(x, y).reshape(z.shape)
    z = z + np.where(np.isin(t, BAJOS) | (t == FUERA), 0.0, ALZA).astype(np.float32)          # bordillo: todo lo que no es calzada queda 15 cm arriba
    return z[0] if escalar else z


def tipo(x, y):
    _, t = _cargar()
    x, y = np.atleast_1d(np.asarray(x, float)), np.atleast_1d(np.asarray(y, float))
    a, b = ab(x, y)
    i = np.floor((A1 - a) / R).astype(np.int64)
    j = np.floor((b - B0) / R).astype(np.int64)
    dentro = (i >= 0) & (i < ALTO) & (j >= 0) & (j < ANCHO)
    out = np.full(x.shape, FUERA, np.uint8)
    out[dentro] = t[i[dentro], j[dentro]]
    return out


def es(x, y, *nombres):
    return np.isin(tipo(x, y), [NOMBRES.index(n) for n in nombres])
