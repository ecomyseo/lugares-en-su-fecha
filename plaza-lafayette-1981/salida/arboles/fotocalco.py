"""Pasa píxeles de las capturas de referencia a metros del juego con las cámaras calibradas (solo medir, nunca textura)."""
import json
import math
from pathlib import Path

import numpy as np

CAM = json.loads(Path("D:/dev/plaza-lafayette/referencia/camaras.json").read_text(encoding="utf-8"))
# La cámara vieja de hebert.png estaba desviada 21°: mandan las resueltas en referencia/traspaso.
for _n in ("hebert", "callejon"):
    CAM[_n] = json.loads((Path(__file__).resolve().parents[2] / f"referencia/traspaso/camara_{_n}.json").read_text(encoding="utf-8"))


def ejes(c):
    r, k = math.radians(c["rumbo"]), math.radians(c["cabeceo"])
    frente = np.array((math.cos(k) * math.cos(r), math.cos(k) * math.sin(r), math.sin(k)))
    der = np.array((math.sin(r), -math.cos(r), 0))
    arriba = np.cross(der, frente)
    f = c["tam"][0] / 2 / math.tan(math.radians(c["campo"]) / 2)
    return np.array(c["pos"], float), frente, der, arriba, f


def rayo(foto, u, v):
    c = CAM[foto] if isinstance(foto, str) else foto
    o, fr, de, ar, f = ejes(c)
    return o, fr * f + de * (u - c["tam"][0] / 2) - ar * (v - c["tam"][1] / 2)


def suelo(foto, u, v, z=0.0):
    o, d = rayo(foto, u, v)
    return o + d * (z - o[2]) / d[2]


def plano(foto, u, v, p0, atras=0.0):
    """Punto del rayo en el plano vertical que mira a la cámara y pasa por p0 (`atras` metros más lejos)."""
    o, d = rayo(foto, u, v)
    c = CAM[foto] if isinstance(foto, str) else foto
    r = math.radians(c["rumbo"])
    n = np.array((math.cos(r), math.sin(r), 0))
    t = ((np.array((p0[0], p0[1], 0)) - o) @ n + atras) / (d @ n)
    return o + d * t
