"""Hoja de perfiles de los animales (rev/animales.png): vista por el eje corto, z arriba."""
import glob

import cv2
import numpy as np

Z = "D:/dev/hermann-park-1994/salida/zoo"
fs = sorted(glob.glob(Z + "/gen/animales/*.npz"))
hoja = np.full((4 * 300, 4 * 400, 3), 210, np.uint8)
for k, f in enumerate(fs):
    d = np.load(f)
    V, F, C = d["V"], d["F"], d["C"].mean(1)
    ext = V.max(0) - V.min(0)
    h = int(np.argmax(ext[:2]))
    o = 1 - h
    s = min(360 / max(ext[h], 1e-9), 250 / max(ext[2], 1e-9))
    P = np.c_[(V[:, h] - V[:, h].min()) * s + 20, 280 - (V[:, 2] - V[:, 2].min()) * s]
    celda = hoja[(k // 4) * 300:(k // 4 + 1) * 300, (k % 4) * 400:(k % 4 + 1) * 400]
    n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    for i in np.argsort(V[F, o].mean(1) * (1 if h == 0 else -1))[::-1]:
        col = np.clip(C[i] ** (1 / 2.2) * (.55 + .45 * abs(n[i, o])) * 255, 0, 255)
        cv2.fillConvexPoly(celda, P[F[i]].astype(np.int32), [float(x) for x in col[::-1]])
    cv2.putText(celda, f.split("\\")[-1][:-4], (10, 20), 0, .6, (0, 0, 0), 1)
cv2.imwrite(Z + "/rev/animales.png", hoja)
