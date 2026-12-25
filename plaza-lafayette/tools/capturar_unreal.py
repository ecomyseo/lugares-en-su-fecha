"""Captura en Unreal la misma vista que cada foto (arranca el juego sin ventana, una vez por foto).

Uso: python -I capturar_unreal.py <camaras.json> <carpeta_salida> [nombres]
"""
import glob
import json
import os
import shutil
import subprocess
import sys
import time

RAIZ = "D:/dev/plaza-lafayette"
CAMARAS = json.load(open(sys.argv[1], encoding="utf-8"))
SALIDA = sys.argv[2]
FOTOS = f"{RAIZ}/unreal/Saved/Screenshots"


def capturas():
    return {(f, os.path.getmtime(f)) for f in glob.glob(f"{FOTOS}/**/*.png", recursive=True)}


for nombre, c in CAMARAS.items():
    if len(sys.argv) > 3 and nombre not in sys.argv[3].split(","):
        continue
    x, y, z = c["pos"]
    w, h = c["tam"][0] // 2, c["tam"][1] // 2
    ordenes = (f"BugItGo {x * 100:.0f} {-y * 100:.0f} {z * 100:.0f} {c['cabeceo']:.1f} {-c['rumbo']:.1f} 0,"
               f"fov {c['campo']:.1f},r.HighResScreenshotDelay 450,HighResShot {w}x{h}")
    antes = capturas()
    log = open(f"{RAIZ}/renders/juego_{nombre}.log", "w", encoding="utf-8")
    proc = subprocess.Popen(
        ["D:/Epic Games/UE_5.8/Engine/Binaries/Win64/UnrealEditor.exe", f"{RAIZ}/unreal/PlazaLafayette.uproject",
         "/Game/Plaza/Mapa?game=/Script/Engine.GameModeBase",     # cámara libre, sin personaje que la desplace
         "-game", "-RenderOffscreen", f"-ResX={w}", f"-ResY={h}", "-unattended", "-nosplash", "-nosound", "-stdout",
         "-FullStdOutLogOutput", f"-ExecCmds={ordenes}"],
        stdin=subprocess.DEVNULL, stdout=log, stderr=log)
    inicio, nuevas = time.time(), set()
    while time.time() - inicio < 200 and proc.poll() is None and not nuevas:
        time.sleep(3)
        nuevas = capturas() - antes
    time.sleep(3)
    if proc.poll() is None:
        proc.kill()          # solo el proceso abierto aquí
    if nuevas:
        shutil.copy(sorted(nuevas, key=lambda n: n[1])[-1][0], f"{SALIDA}/{nombre}_unreal.png")
        print("CAPTURA", nombre, f"{time.time() - inicio:.0f}s")
    else:
        print("SIN CAPTURA", nombre)
