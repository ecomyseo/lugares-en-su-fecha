"""Pasa puntos señalados en una captura a metros del mapa, con la cámara ya calculada.

Uso: python -I al_suelo.py <camaras.json> <salida.json>
"""
import json
import math
import sys

import numpy as np

CAM = json.load(open(sys.argv[1], encoding="utf-8"))
# nombre: (foto, u, v, altura del punto señalado en metros)
PUNTOS = {
    "cartel": ("so_norte", 1612, 1113, 0), "papelera": ("so_norte", 1582, 1170, 0),
    "farola_so_1": ("so_norte", 386, 923, 0), "farola_so_2": ("so_norte", 1038, 903, 0),
    "magnolia": ("so_norte", 1352, 945, 0),
    "acera_1": ("so_norte", 640, 1280, 0), "acera_2": ("so_norte", 1100, 1371, 0), "acera_3": ("so_norte", 2556, 1360, 0),
    "arbol_callejon": ("hebert", 1024, 812, 0), "farola_hebert": ("hebert", 782, 345, 4.25),
    "poste_callejon": ("hebert", 1438, 945, 0),
    "senal_maestri": ("maestri_este", 413, 1003, 0),
}
res = {}
for nombre, (foto, u, v, alto) in PUNTOS.items():
    c = CAM[foto]
    w, h = c["tam"]
    f = w / 2 / math.tan(math.radians(c["campo"]) / 2)
    cy, sy = math.cos(math.radians(c["rumbo"])), math.sin(math.radians(c["rumbo"]))
    cp, sp = math.cos(math.radians(c["cabeceo"])), math.sin(math.radians(c["cabeceo"]))
    frente, der, arr = np.array((cp * cy, cp * sy, sp)), np.array((sy, -cy, 0)), np.array((-sp * cy, -sp * sy, cp))
    rayo = frente * f + der * (u - w / 2) - arr * (v - h / 2)
    t = (alto - c["pos"][2]) / rayo[2]
    if t <= 0:
        print("NO CORTA", nombre)
        continue
    p = np.array(c["pos"]) + rayo * t
    res[nombre] = [round(float(p[0]), 2), round(float(p[1]), 2)]
print(res)
json.dump(res, open(sys.argv[2], "w", encoding="utf-8"))
