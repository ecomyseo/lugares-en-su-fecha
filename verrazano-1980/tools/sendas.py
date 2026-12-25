"""Bordes lisos de las sendas del parque: del ráster del suelo (celdas de 25 cm) a polilíneas sin escalones.

    python -X utf8 tools/sendas.py          -> datos/sendas_parque.json (lo usan blender/suelo_malla.py y tools/hierba.py)

Se suaviza el contorno de lo duro (senda, paseo, acera y hormigón) frente a lo demás dentro del parque; el trazado no cambia.
"""
import json
from pathlib import Path

import contourpy
import cv2
import numpy as np
from matplotlib.path import Path as Contorno
from scipy.ndimage import gaussian_filter

import geo

R = Path(__file__).resolve().parents[1]
L, PASO = 760.0, .25
CESPED, TIERRA = 4, 5
DUROS = (2, 6, 8, 13)                                   # acera, hormigón, senda, paseo (suelo_tipos)


def simplifica(p, tol):
    return cv2.approxPolyDP(p.astype(np.float32).reshape(-1, 1, 2), tol, False).reshape(-1, 2).astype(float)


def main():
    tipo = np.load(R / "salida/suelo/_trabajo/trabajo.npz")["TIPO".lower()]
    parque = None
    for prop, g in geo.capa("parques"):
        if prop.get("park_name") == "John Paul Jones Park":
            parque = geo.anillos(g)[0][0]
    x0, y0 = parque.min(0) - 6
    x1, y1 = parque.max(0) + 6
    j0, j1 = int((x0 + L) / PASO), int((x1 + L) / PASO)
    i0, i1 = int((L - y1) / PASO), int((L - y0) / PASO)
    xs, ys = -L + (np.arange(j0, j1) + .5) * PASO, L - (np.arange(i0, i1) + .5) * PASO
    duro = np.isin(tipo[i0:i1, j0:j1], DUROS).astype(float)
    liso = gaussian_filter(duro, 2.6)                   # 0,65 m: quita el escalón sin mover el borde
    anillos = [simplifica(p, .04) for p in contourpy.contour_generator(xs, ys, liso).lines(.5)]
    anillos = [p for p in anillos if len(p) > 3]
    dentro = Contorno(parque)
    bordillo = []
    for p in anillos:
        d = np.diff(p, axis=0)
        largo = np.maximum(np.linalg.norm(d, axis=1), 1e-9)
        n = np.c_[-d[:, 1], d[:, 0]] / largo[:, None]
        m = (p[:-1] + p[1:]) / 2
        vale = np.zeros(len(d), bool)
        for signo in (1, -1):                           # bordillo solo donde al otro lado hay césped o tierra
            q = m + n * signo * .5
            jj, ii = ((q[:, 0] + L) / PASO).astype(int), ((L - q[:, 1]) / PASO).astype(int)
            vale |= np.isin(tipo[ii, jj], (CESPED, TIERRA))
        vale &= dentro.contains_points(m, radius=0)
        bordillo += [[*p[k].round(3).tolist(), *p[k + 1].round(3).tolist()] for k in np.nonzero(vale)[0]]
    f = R / "datos/sendas_parque.json"
    f.write_text(json.dumps({"parque": parque.round(3).tolist(), "anillos": [p.round(3).tolist() for p in anillos], "bordillo": bordillo},
                            separators=(",", ":")), encoding="utf-8")
    print(f"{len(anillos)} contornos, {sum(len(p) for p in anillos)} puntos, {len(bordillo)} tramos de bordillo")


if __name__ == "__main__":
    main()
