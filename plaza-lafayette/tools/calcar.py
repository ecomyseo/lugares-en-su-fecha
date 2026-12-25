"""Pasa los árboles calcados en las fotos a metros: pie, grosor, tronco y ramas.

Uso: python -I calcar.py <calcos.json> <salida.json> <camaras.json> [<camaras2.json> ...]
Cada punto es [u, v, ancho_px]. Visto desde la cámara de su foto, lo calcado queda donde está en la foto;
la profundidad de las ramas (que una sola foto no da) se reparte a un lado y otro del tronco.
"""
import json
import math
import os
import sys

import numpy as np

CAM = {}
for f in sys.argv[3:]:
    CAM.update(json.load(open(f, encoding="utf-8")))


class Camara:
    def __init__(self, c):
        self.w, self.h = c["tam"]
        self.pos = np.array(c["pos"])
        self.f = self.w / 2 / math.tan(math.radians(c["campo"]) / 2)
        yaw, pitch = math.radians(c["rumbo"]), math.radians(c["cabeceo"])
        cy, sy, cp, sp = math.cos(yaw), math.sin(yaw), math.cos(pitch), math.sin(pitch)
        self.frente = np.array((cp * cy, cp * sy, sp))
        self.der = np.array((sy, -cy, 0))
        self.arr = np.array((-sp * cy, -sp * sy, cp))
        self.llano = np.array((cy, sy, 0))

    def rayo(self, u, v):
        return self.frente + self.der * (u - self.w / 2) / self.f - self.arr * (v - self.h / 2) / self.f

    def en_plano(self, u, v, dist):
        r = self.rayo(u, v)
        return self.pos + r * (dist / (r @ self.llano))


def calcar(a, k):
    cam = Camara(CAM[a["foto"]])
    u, v = a["base"]
    if "dist" in a:
        base = cam.en_plano(u, v, a["dist"])
    else:
        r = cam.rayo(u, v)
        if r[2] > -1e-3:
            raise SystemExit(f"{a['n']}: el pie está por encima del horizonte")
        base = cam.pos - r * (cam.pos[2] / r[2])
    dist = float((base - cam.pos) @ cam.llano)

    def punto(q, fondo=0.0):
        p = cam.en_plano(q[0], q[1], dist + fondo)
        radio = q[2] / 2 * float((p - cam.pos) @ cam.frente) / cam.f
        return [round(float(p[0]), 3), round(float(p[1]), 3), round(float(max(p[2], -0.1)), 3), round(float(radio), 3)]

    tronco = [punto(q) for q in a["tronco"]]
    tronco[0][2] = -0.1
    ramas = []
    for i, rama in enumerate(a["ramas"]):
        lado = (1, -1, 0.45, -0.55, 0.8, -0.8)[(i + k) % 6]
        largo, pts = 0.0, [punto(rama[0])]
        for q0, q in zip(rama, rama[1:]):
            largo += math.hypot(q[0] - q0[0], q[1] - q0[1]) * dist / cam.f
            pts.append(punto(q, lado * 0.55 * largo))
        ramas.append(pts)
    return {"n": a["n"], "foto": a["foto"], "especie": a["especie"], "base": [round(float(base[0]), 2), round(float(base[1]), 2)],
            "dist": round(dist, 1), "tronco": tronco, "ramas": ramas}


DATOS = json.load(open(sys.argv[1], encoding="utf-8"))
arboles = [calcar(a, k) for k, a in enumerate(DATOS["arboles"])]
# el mismo árbol calcado en dos fotos: manda la que lo tiene más cerca
quedan = []
for a in sorted(arboles, key=lambda a: a["dist"]):
    otro = next((b for b in quedan if b["foto"] != a["foto"] and math.dist(a["base"], b["base"]) < 3.5), None)
    if otro:
        print(f"{a['n']} ({a['foto']}) es el mismo que {otro['n']} ({otro['foto']}), a {math.dist(a['base'], otro['base']):.1f} m")
    else:
        quedan.append(a)
for a in quedan:
    t = a["tronco"]
    medio = t[min(2, len(t) - 1)]
    alto = max(p[2] for r in a["ramas"] for p in r)
    print(f"{a['n']:3} {a['especie']:10} pie {a['base']} a {a['dist']:5} m  diámetro {2 * medio[3]:.2f}  ramas hasta {alto:.1f} m")
for a in quedan:
    if a["n"] in DATOS["anillos"]:
        a["anillo"] = DATOS["anillos"][a["n"]]
    if a["n"] in DATOS.get("parterres", {}):
        a["parterre"] = DATOS["parterres"][a["n"]]
json.dump(quedan, open(sys.argv[2], "w", encoding="utf-8"))

# farolas del parque: donde la foto muestra el pie (o a la distancia dada si el pie queda tapado)
farolas = []
for f in DATOS["farolas_parque"]:
    cam = Camara(CAM[f[0]])
    if len(f) > 3:
        p = cam.en_plano(f[1], cam.h / 2, f[3])
    else:
        r = cam.rayo(f[1], f[2])
        p = cam.pos - r * (cam.pos[2] / r[2])
    farolas.append([round(float(p[0]), 2), round(float(p[1]), 2)])
print("farolas del parque", farolas)
with open(os.path.join(os.path.dirname(sys.argv[2]), "objetos_foto.json"), "w", encoding="utf-8") as fh:
    json.dump({"farola_parque": farolas}, fh)
