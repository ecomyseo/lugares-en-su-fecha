"""Fotogramas por segundo del juego a 1280x720 sin ventana: cuenta 300 fotogramas ya cargado.

Uso: python -I medir_fps.py
"""
import glob
import os
import re
import subprocess
import time

RAIZ = "D:/dev/plaza-lafayette"
FOTOGRAMAS = 1800      # se descartan los dos primeros tercios (carga y sombreadores)
ruta = f"{RAIZ}/renders/fps.log"
log = open(ruta, "w", encoding="utf-8")
proc = subprocess.Popen(
    ["D:/Epic Games/UE_5.8/Engine/Binaries/Win64/UnrealEditor.exe", f"{RAIZ}/unreal/PlazaLafayette.uproject",
     "-game", "-RenderOffscreen", "-ResX=1280", "-ResY=720", "-unattended", "-nosplash", "-nosound", "-stdout",
     "-FullStdOutLogOutput", f"-csvCaptureFrames={FOTOGRAMAS}"],
    stdin=subprocess.DEVNULL, stdout=log, stderr=log)
inicio, hallado = time.time(), None
while time.time() - inicio < 200 and proc.poll() is None and not hallado:
    time.sleep(3)
    hallado = re.search(r'captureduration="([\d.]+)"', open(ruta, encoding="utf-8", errors="ignore").read())
if proc.poll() is None:
    proc.kill()          # solo el proceso abierto aquí
if not hallado:
    raise SystemExit("SIN MEDIDA")
ficheros = glob.glob(os.path.expandvars("%LOCALAPPDATA%/UnrealEngine/5.8/Saved/Profiling/CSV/*.csv"))
lineas = open(max(ficheros, key=os.path.getmtime), encoding="utf-8", errors="ignore").read().splitlines()
cabecera = next(x for x in reversed(lineas) if "FrameTime" in x).split(",")
filas = [x.split(",") for x in lineas[1:] if x and x[0] != "[" and "FrameTime" not in x]
filas = filas[len(filas) * 2 // 3:]


def mediana(nombre):
    i = cabecera.index(nombre)
    v = sorted(float(f[i]) for f in filas if len(f) > i and f[i])
    return v[len(v) // 2]


print(f"FPS {1000 / mediana('FrameTime'):.0f} | gráfica {mediana('GPUTime'):.1f} ms | primitivas {mediana('RHI/PrimitivesDrawn'):.0f}"
      f" | llamadas {mediana('RHI/DrawCalls'):.0f} | captura total {float(hallado.group(1)):.0f} s")
