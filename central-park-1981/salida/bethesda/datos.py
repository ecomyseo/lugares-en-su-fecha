"""Paso 1 (python del sistema): alturas del suelo y posiciones -> _datos.json. Repetir si cambia la pieza «suelo»."""
import json
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, "D:/dev/central-park-1981/tools")
import geo
import suelo

AQUI = Path(__file__).parent
BETA = math.radians(14.5)                      # rumbo del eje de la terraza (arcada -> fuente)
ORIGEN = (34.1, -81.2, 17.6)                   # boca norte de la arcada, cota del piso
V = np.array([math.sin(BETA), math.cos(BETA)])
U = np.array([V[1], -V[0]])


def mundo(u, v):
    return ORIGEN[0] + u * U[0] + v * V[0], ORIGEN[1] + u * U[1] + v * V[1]


def alt(x, y):
    return float(suelo.altura(x, y))


d = {"origen": ORIGEN, "giro": -14.5}
# rejilla de la plaza en coordenadas de la terraza, cota relativa al origen y tipo de suelo
us, vs = np.arange(-24.0, 24.1, 1.0), np.arange(0.0, 82.1, 1.0)
uu, vv = np.meshgrid(us, vs)
x, y = mundo(uu, vv)
d["plaza"] = {"u": us.tolist(), "v": vs.tolist(), "z": np.round(suelo.altura(x, y) - ORIGEN[2], 3).tolist(),
              "ok": (~suelo.es(x, y, "agua", "cesped", "tierra", "bosque")).astype(int).tolist()}


def ll(lat, lon):
    a, b = geo.a_local(lon, lat)
    return float(a), float(b)


# estatuas y piezas sueltas: (x, y, z, giro) ; giro = antihorario desde el este hacia donde mira
sitios = {
    "shakespeare": (-75.6, -533.9, 241), "scott": (-73.5, -495.9, 330), "burns": (-92.7, -490.4, 330), "halleck": (-57.1, -437.7, 151),
    "indio": (-142.4, -470.5, 60), "aguilas": (-91.4, -233.1, 151), "setimo": (-424.3, -98.0, 0),
    "alicia": (*ll(40.77491, -73.96630), 151), "andersen": (*ll(40.77442, -73.96708), 330), "peregrino": (*ll(40.77350, -73.96842), 241),
    "balto": (*ll(40.76996, -73.97101), 180), "jagiello": (*ll(40.77946, -73.96579), 241), "sherman": (-127.5, -1088.4, 241),
    "bolivar": (-358.0, -991.3, 241), "sanmartin": (-430.3, -955.1, 241), "marti": (-382.7, -954.2, 241),
    "cherry": (-110.4, 9.3, 0), "pabellon": (-135.3, 338.8, -38), "concha": (33.6, -212.4, 163.5),
}
for k, p in list(sitios.items()):                  # si cae en el agua, a la orilla más cercana
    if bool(suelo.es(p[0], p[1], "agua")):
        for r in np.arange(1.0, 60.0, 1.0):
            a = np.linspace(0, math.tau, 72)
            xs, ys = p[0] + r * np.cos(a), p[1] + r * np.sin(a)
            libres = np.where(~suelo.es(xs, ys, "agua"))[0]
            if len(libres):
                i = libres[0]
                sitios[k] = (float(xs[i] + 2 * math.cos(a[i])), float(ys[i] + 2 * math.sin(a[i])), p[2])
                print("movido", k, round(float(r), 1), "m")
                break
d["sitios"] = {k: [round(p[0], 2), round(p[1], 2), round(alt(p[0], p[1]), 2), p[2]] for k, p in sitios.items()}
p0, p1 = np.array([-21.0, 109.5]), np.array([-44.6, 147.2])      # Bow Bridge (OSM)
dr = (p1 - p0) / np.linalg.norm(p1 - p0)
c = (p0 + p1) / 2
d["arco"] = {"c": c.round(2).tolist(), "giro": round(math.degrees(math.atan2(dr[1], dr[0])), 2), "agua": 16.57,
             "perfil": [[s, round(alt(*(c + dr * s)), 2)] for s in range(-24, 25, 2)]}
(AQUI / "_datos.json").write_text(json.dumps(d), encoding="utf-8")


# hueco que hay que abrir en el suelo (mismo formato que datos/arcos.json; lo escribe su dueño)
def poli(pts):
    return [[round(float(c), 2) for c in mundo(*p)] for p in pts]


(AQUI / "huecos.json").write_text(json.dumps([
    {"nombre": "bethesda_arcada", "hueco": poli([(-24, -27.5), (24, -27.5), (24, 13), (-24, 13)]), "cota_abajo": ORIGEN[2] - 0.1,
     "cota_arriba": ORIGEN[2] + 5.9},
    {"nombre": "bethesda_escalinata_central", "hueco": poli([(-6.3, -51.5), (6.3, -51.5), (6.3, -27.5), (-6.3, -27.5)]),
     "cota_abajo": ORIGEN[2] - 0.1, "cota_arriba": ORIGEN[2] + 5.9}], indent=1), encoding="utf-8")
print(d["sitios"])
print(d["arco"]["perfil"])
