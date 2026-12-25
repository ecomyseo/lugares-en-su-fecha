"""Recorre el juego por guion y comprueba lo que hace el personaje, la cámara libre, el mapa y el tráfico.

Uso: python tools/probar_unreal.py [--empaquetado]     -> renders/prueba/*.png y renders/prueba.log
"""
import re
import sys

import juego


def paso(tipo, s=0.5, **mas):
    return dict(tipo=tipo, s=s, **mas)


def mantener(teclas, s, **mas):
    return paso("mantener", s, teclas=teclas, **mas)


PASOS = [
    paso("ir", 3.0, pos=[40, 30], altura=1.65, mira=[-60, -40, 14], foto="p01_inicio"),
    mantener(["W"], 4.0),                                                  # 1: andar
    mantener(["W", "LeftShift"], 3.0),                                     # 2: correr
    mantener(["SpaceBar"], 0.3),                                           # 3: saltar (en el aire)
    paso("esperar", 1.5),                                                  # 4: aterrizar
    mantener(["LeftControl"], 1.5, foto="p02_agachado"),                   # 5
    paso("pulsar", 0.3, tecla="F"),                                        # 7 (el 6 es la foto): despegar
    mantener(["SpaceBar"], 3.0),                                           # 7: subir
    paso("pulsar", 0.2, tecla="MouseScrollUp"),
    paso("mirar", 1.5, cabeceo=-35, guinada=143, foto="p03_volando"),
    paso("pulsar", 2.5, tecla="F"),                                        # volver al suelo
    paso("pulsar", 1.5, tecla="M", foto="p04_mapa"),
    paso("pulsar", 0.5, tecla="M"),
    # agua: desde la orilla, corriendo hacia el estrecho
    paso("ir", 3.0, pos=[-182, -140], altura=1.65, mira=[-400, -140, 3]),
    mantener(["W", "LeftShift"], 25.0, foto="p05_orilla"),
    # límite de la zona
    paso("ir", 3.0, pos=[695, 300], altura=1.65, mira=[900, 300, 10]),
    mantener(["W", "LeftShift"], 8.0),
    # sobre el agua con la cámara libre y bajar
    paso("camara", 1.0, pos=[-500, -100], base="mar", altura=60, mira=[-400, -100, 50], fov=80),
    paso("pulsar", 3.0, tecla="F", foto="p06_bajar_sobre_agua"),
    paso("esperar", 1.0),
]

lineas = juego.jugar(PASOS, juego.RAIZ / "renders" / "prueba", juego.RAIZ / "renders" / "prueba.log", tope=900,
                     empaquetado="--empaquetado" in sys.argv)
for x in lineas:
    print(x)

RE = re.compile(r"GUION (.+?) \| pos (\S+) (\S+) (\S+) \| suelo (\S+) \| (volando|a pie) \| vel (\S+) \| mapa (\d) \| "
                r"lugar \"(.*)\" \| coches (\d+) hueco (\S+)")
estados = []
for x in lineas:
    m = RE.match(x)
    if m:
        estados.append(dict(que=m[1], x=float(m[2]), y=float(m[3]), z=float(m[4]), suelo=float(m[5]), modo=m[6],
                            vel=float(m[7]), mapa=int(m[8]), lugar=m[9], coches=int(m[10]), hueco=float(m[11])))
fin = {}
for e in estados:
    m = re.match(r"paso (\d+) ", e["que"])
    if m:
        fin[int(m[1])] = e

fallos = []


def comprobar(nombre, bien, dato=""):
    print(("BIEN " if bien else "FALLO ") + nombre, dato)
    if not bien:
        fallos.append(nombre)


if len(fin) < len(PASOS):
    comprobar("el guion llega al final", False, f"{len(fin)} de {len(PASOS)} pasos")
else:
    comprobar("aparece de pie en el parque", fin[0]["modo"] == "a pie" and abs(fin[0]["z"] - fin[0]["suelo"] - 0.9) < 0.6, fin[0])
    comprobar("anda a 1,6 m/s", abs(fin[1]["vel"] - 1.6) < 0.15, fin[1]["vel"])
    comprobar("corre a 4,5 m/s", abs(fin[2]["vel"] - 4.5) < 0.4, fin[2]["vel"])
    comprobar("salta", fin[3]["z"] > fin[4]["z"] + 0.15, (fin[3]["z"], fin[4]["z"]))
    comprobar("se agacha", fin[5]["z"] < fin[4]["z"] - 0.15, (fin[4]["z"], fin[5]["z"]))
    comprobar("F despega", fin[6]["modo"] == "volando")
    comprobar("sube volando", fin[7]["z"] > fin[6]["z"] + 30, (fin[6]["z"], fin[7]["z"]))
    comprobar("F deja en el suelo", fin[10]["modo"] == "a pie" and fin[10]["z"] - fin[10]["suelo"] < 2.0, fin[10])
    comprobar("M abre el mapa", fin[11]["mapa"] == 1)
    comprobar("M lo cierra", fin[12]["mapa"] == 0)
    comprobar("no se hunde en el agua", fin[14]["z"] - 0.9 > 0.15 and fin[14]["modo"] == "a pie", fin[14])
    comprobar("no sale de la zona", fin[16]["x"] <= 707.5, fin[16]["x"])
    comprobar("bajar sobre el agua acaba en seco", fin[18]["modo"] == "a pie" and fin[19]["z"] > 0.9, fin[19])
    comprobar("dice el nombre del lugar", any(e["lugar"] for e in estados), sorted({e["lugar"] for e in estados}))
    e = estados[-1]
    comprobar("hay tráfico y no se solapa", e["coches"] > 0 and e["hueco"] > 0.3, (e["coches"], e["hueco"]))
if fallos:
    raise SystemExit(f"{len(fallos)} comprobaciones fallan")
print("todo bien")
