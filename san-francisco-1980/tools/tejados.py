"""python -X utf8 tools/tejados.py : alturas de las cubiertas medidas con láser, en la rejilla del plano -> datos/base/tejados.npz

Rejilla en el sistema de calle, 10 celdas por metro (la misma que tools/plano.py). `z23` y `z10`: altitud de lo más alto en cada celda según los vuelos de 2023 y 2010.
Donde los dos vuelos no coinciden manda 2010, más cercano a 1981. Imprime qué edificios cambiaron entre los dos.
"""
import sys
import time
from pathlib import Path

import cv2
import numpy as np
from numba import njit
from scipy.ndimage import distance_transform_edt

sys.path.insert(0, str(Path(__file__).parent))
import geo

S0, S1, T0, T1, PX = -85, 765, -104, 108, 10
W, H = (S1 - S0) * PX, (T1 - T0) * PX


@njit(cache=True)
def maximo(i, j, z, out):
    for k in range(len(z)):
        if 0 <= i[k] < out.shape[0] and 0 <= j[k] < out.shape[1] and z[k] > out[i[k], j[k]]:
            out[i[k], j[k]] = z[k]


def rejilla(ano, paso):
    """Altitud máxima por celda de `paso` décimas de metro, sin picos sueltos (antenas, cables, pájaros) y sin huecos."""
    d = np.load(geo.BASE / f"lidar_{ano}.npz")
    p, c = d["xyz"], d["clase"]
    p = p[(c != 7) & (c != 18)]
    s, t = geo.a_calle(p[:, 0].astype(np.float64), p[:, 1].astype(np.float64))
    e = PX / paso
    h, w = int(H / paso), int(W / paso)
    out = np.full((h, w), -99, np.float32)
    maximo(np.floor((T1 - t) * e).astype(np.int64), np.floor((s - S0) * e).astype(np.int64), p[:, 2], out)
    vacio = out < -90
    i = distance_transform_edt(vacio, return_distances=False, return_indices=True)
    out = out[i[0], i[1]]
    m = cv2.medianBlur(out, 5)
    out = np.where(out - m > .8, m, out)                                                  # pico más alto que su entorno
    out = cv2.medianBlur(out, 3)
    return (out if paso == 1 else cv2.resize(out, (W, H), interpolation=cv2.INTER_LINEAR)), float(vacio.mean())


def main():
    t0 = time.time()
    z23, v23 = rejilla(2023, 1)
    print(f"2023: {v23:.0%} de celdas sin punto propio, {time.time() - t0:.0f} s", flush=True)
    z10, v10 = rejilla(2010, 4)
    print(f"2010: {v10:.0%} de celdas sin punto propio, {time.time() - t0:.0f} s", flush=True)
    np.savez(geo.BASE / "tejados.npz", z23=z23, z10=z10)
    for p, g in geo.capa("edificios"):
        a = max((q[0] for q in geo.anillos(g)), key=lambda q: abs(geo.area(q)))
        s, t = geo.a_calle(a[:, 0], a[:, 1])
        if s.max() < S0 or s.min() > S1 or t.max() < T0 or t.min() > T1 or abs(geo.area(a)) < 40:
            continue
        m = np.zeros((H, W), np.uint8)
        cv2.fillPoly(m, [np.round(np.column_stack([(s - S0) * PX, (T1 - t) * PX])).astype(np.int32)], 1)
        y0, y1, x0, x1 = max(0, int((T1 - t.max()) * PX)), int((T1 - t.min()) * PX), max(0, int((s.min() - S0) * PX)), int((s.max() - S0) * PX)
        m = cv2.erode(m[y0:y1, x0:x1], np.ones((15, 15), np.uint8)) > 0
        if m.sum() < 200:
            continue
        d = (z23[y0:y1, x0:x1] - z10[y0:y1, x0:x1])[m]
        if abs(np.median(d)) > 1 or (np.abs(d) > 2).mean() > .25:
            print("  cambió entre 2010 y 2023:", p.get("sf16_bldgid"), "mediana", round(float(np.median(d)), 1), "m;", f"{(np.abs(d) > 2).mean():.0%} de la cubierta")
    print(round(time.time() - t0), "s")


if __name__ == "__main__":
    main()
