"""Arranca el juego sin ventana, pide una captura y cierra el proceso que ha abierto.

Uso: python -I probar_unreal.py <fotogramas_de_espera> <segundos_como_mucho>
"""
import glob
import os
import subprocess
import sys
import time

RAIZ = "D:/dev/plaza-lafayette"
espera, tope = int(sys.argv[1]), int(sys.argv[2])
fotos = f"{RAIZ}/unreal/Saved/Screenshots"


def capturas():
    """Ruta y fecha: el motor puede reescribir un nombre que ya existía."""
    return {(f, os.path.getmtime(f)) for f in glob.glob(f"{fotos}/**/*.png", recursive=True)}


antes = capturas()
log = open(f"{RAIZ}/renders/juego.log", "w", encoding="utf-8")
proc = subprocess.Popen(
    ["D:/Epic Games/UE_5.8/Engine/Binaries/Win64/UnrealEditor.exe", f"{RAIZ}/unreal/PlazaLafayette.uproject",
     "-game", "-RenderOffscreen", "-ResX=1280", "-ResY=720", "-unattended", "-nosplash", "-nosound", "-stdout",
     "-FullStdOutLogOutput", f"-ExecCmds=r.HighResScreenshotDelay {espera}, HighResShot 1280x720"],
    stdin=subprocess.DEVNULL, stdout=log, stderr=log)
inicio = time.time()
nuevas = set()
while time.time() - inicio < tope and proc.poll() is None:
    nuevas = capturas() - antes
    if nuevas:
        time.sleep(4)
        break
    time.sleep(3)
if proc.poll() is None:
    proc.kill()          # solo el proceso abierto aquí
print("CAPTURAS", sorted(nuevas), f"| {time.time() - inicio:.0f}s | salida {proc.poll()}")
