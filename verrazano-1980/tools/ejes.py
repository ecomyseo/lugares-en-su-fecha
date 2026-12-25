"""Ejes de las autopistas a ras de suelo, corregidos: el eje oficial se aparta hasta 2 m del centro de la calzada.

    from ejes import autopistas
    for v in autopistas():      # [{nombre, clase, carriles, ancho_carril, puntos (Nx2, en el sentido de la marcha)}]
Los calcula suelo_plano.py con la máscara fina de calzada y los guarda en salida/suelo/_trabajo/ejes_via.json."""
import json
from pathlib import Path

import numpy as np
from scipy import ndimage

F = Path(__file__).resolve().parent.parent / "salida/suelo/_trabajo/ejes_via.json"
BELT = 3                          # la Belt Parkway tenía tres carriles por sentido en todo el tramo


def carriles_de(p):
    if p.get("full_street_name") == "BELT PKWY":
        return BELT
    return max(1, int(float(p.get("number_travel_lanes") or 1)))


def remuestrear(l, paso):
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(l, axis=0), axis=1))])
    t = np.linspace(0, s[-1], max(2, int(round(s[-1] / paso)) + 1))
    return np.column_stack([np.interp(t, s, l[:, 0]), np.interp(t, s, l[:, 1])])


def normales(q):
    """Unitarios a la izquierda de la marcha."""
    d = np.gradient(q, axis=0)
    d /= np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-6)
    return np.column_stack([-d[:, 1], d[:, 0]])


def centrar(q, es_calzada, carriles, ancho=3.6, paso=2.0):
    """q (puntos en el sentido de la marcha, cada `paso` m) llevado al centro de sus carriles. Devuelve (q, ancho de carril).

    Se mide la calzada a cada lado; donde se junta con un ramal (más ancha de la cuenta) manda el borde de la izquierda, que es
    el de la mediana, y donde no se ve (bajo un paso) se interpola."""
    n = normales(q)
    k = np.arange(0, 9.01, 0.25)
    izq = es_calzada(q[:, None] + n[:, None] * k[None, :, None])
    der = es_calzada(q[:, None] - n[:, None] * k[None, :, None])
    a = np.where(izq.all(1), 9.0, izq.argmin(1) * 0.25)
    b = np.where(der.all(1), 9.0, der.argmin(1) * 0.25)
    pide = carriles * ancho
    vale = (a > 0.3) & (b > 0.3) & (a + b > pide * 0.7)
    if vale.sum() < 3:
        return q, ancho
    simple = vale & (a + b < pide + 2.4)
    tipico = float(np.median((a + b)[simple])) if simple.sum() >= 3 else pide
    w = min(ancho, max(2.9, (tipico - 0.3) / carriles))
    desp = np.where(simple, (a - b) / 2, a - tipico / 2)              # + a la izquierda
    desp = np.clip(desp, -3.5, 3.5)
    i = np.arange(len(q))
    desp = np.interp(i, i[vale], desp[vale])
    desp = ndimage.median_filter(desp, max(3, int(44 / paso) | 1), mode="nearest")
    desp = ndimage.gaussian_filter1d(desp, 14 / paso, mode="nearest")
    return q + n * desp[:, None], w


def encadenar(tramos, junto=2.0):
    """tramos: [(clave, puntos en el sentido de la marcha, partes)]. Une los que siguen uno a otro con la misma clave."""
    resto, out = list(tramos), []
    while resto:
        clave, q, partes = resto.pop()
        cambia = True
        while cambia:
            cambia = False
            for i, (c, r, pr) in enumerate(resto):
                if c != clave:
                    continue
                if np.linalg.norm(q[-1] - r[0]) < junto:
                    q, partes = np.vstack([q, r[1:]]), partes + pr
                elif np.linalg.norm(r[-1] - q[0]) < junto:
                    q, partes = np.vstack([r, q[1:]]), pr + partes
                else:
                    continue
                resto.pop(i)
                cambia = True
                break
        out.append((clave, q, partes))
    return out


def guardar(vias):
    F.write_text(json.dumps([{**v, "puntos": np.round(v["puntos"], 2).tolist()} for v in vias], separators=(",", ":")), encoding="utf-8")


def autopistas():
    vias = json.loads(F.read_text(encoding="utf-8"))
    for v in vias:
        v["puntos"] = np.array(v["puntos"], float)
    return vias
