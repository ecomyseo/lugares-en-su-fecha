"""Troncos que la cámara de cada foto tiene delante: columna, pie y distancia, para contrastarlos con la foto.

Uso: python -I en_encuadre.py <arboles_lidar.json> <camaras.json> <metros> nombre [nombre ...]
"""
import json
import math
import sys

arboles = json.load(open(sys.argv[1], encoding="utf-8"))
camaras = json.load(open(sys.argv[2], encoding="utf-8"))
for n in sys.argv[4:]:
    c = camaras[n]
    w, h = c["tam"]
    f = w / 2 / math.tan(math.radians(c["campo"]) / 2)
    yaw, pitch = math.radians(c["rumbo"]), math.radians(c["cabeceo"])
    lista = []
    for i, a in enumerate(arboles):
        vx, vy = a["base"][0] - c["pos"][0], a["base"][1] - c["pos"][1]
        delante = vx * math.cos(yaw) + vy * math.sin(yaw)
        if not 0 < delante < float(sys.argv[3]):
            continue
        u = w / 2 + f * (vx * math.sin(yaw) - vy * math.cos(yaw)) / delante
        if -60 < u < w + 60:
            v = h / 2 + f * math.tan(pitch) + f * c["pos"][2] / delante
            nombre = a["calco"]["n"] + "/" + a["calco"]["foto"] if a.get("calco") else f"escaneo {i}"
            lista.append((int(u), int(v), round(delante), nombre))
    print(n, sorted(lista))
