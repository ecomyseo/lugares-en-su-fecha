"""Lanzar el juego sin ventana con un guion (-VGuion=) y leer lo que anota. Lo usan capturar, medir y probar."""
import json
import re
import subprocess
import time
from pathlib import Path

import geo

RAIZ = geo.RAIZ
PROYECTO = RAIZ / "unreal" / "CentralPark1981.uproject"
EDITOR = Path("D:/Epic Games/UE_5.8/Engine/Binaries/Win64/UnrealEditor.exe")
EMPAQUETADO = RAIZ / "juego" / "Windows" / "CentralPark1981" / "Binaries" / "Win64" / "CentralPark1981.exe"
TAM = (1600, 900)
# calidad para capturas: lo mismo que se juega, con más resolución, sombras y detalle a distancia (no da para 30 fotogramas)
FOTO = ["r.ScreenPercentage 150", "r.TemporalAA.Upsampling 0", "r.TemporalAASamples 16", "r.Shadow.MaxCSMResolution 4096", "r.Shadow.CSM.MaxCascades 4",
        "r.ShadowQuality 5", "r.Shadow.FilterMethod 0", "r.AmbientOcclusionLevels 3", "r.AmbientOcclusion.Method 1", "r.AmbientOcclusionMaxQuality 100", "r.SSR.Quality 4", "r.MaxAnisotropy 16",
        "r.Streaming.PoolSize 2500", "r.StaticMeshLODDistanceScale 0.4", "foliage.LODDistanceScale 2.5", "v.Hierba 1.5", "v.SombraLejana 12288",
        "r.BloomQuality 5", "r.Streaming.FullyLoadUsedTextures 1"]


def pasos_de_camaras(nombres=(), segundos=4.0, fotos=True):
    """Pasos del guion para las vistas de datos/camaras.json (todas o las nombradas)."""
    suelo = geo.Terreno()
    pasos = []
    for c in json.loads((RAIZ / "datos" / "camaras.json").read_text(encoding="utf-8"))["camaras"]:
        if nombres and not any(n in c["nombre"] for n in nombres):
            continue
        x, y, h = c["mira"]
        base = 0.0 if c.get("mira_base") == "mar" else float(suelo(x, y)[0])
        p = {"tipo": "camara", "pos": c["pos"], "base": c["base"], "altura": c["altura"], "mira": [x, y, base + h],
             "fov": c.get("fov", 70), "s": segundos}
        if fotos:
            p["foto"] = c["nombre"]
        p["nombre"] = c["nombre"]
        pasos.append(p)
    return pasos


def jugar(pasos, carpeta, registro, tope=900, empaquetado=False, foto=False, tam=TAM):
    """Ejecuta el guion y devuelve las líneas GUION. Solo mata, si hace falta, el proceso que abre."""
    carpeta = Path(carpeta)
    carpeta.mkdir(parents=True, exist_ok=True)
    guion = carpeta / "guion.json"
    if foto:
        pasos = [{"tipo": "consola", "orden": o, "s": 0.05} for o in FOTO] + [{"tipo": "recapturar", "s": 1.0}] + pasos
    guion.write_text(json.dumps({"salida": carpeta.as_posix(), "pasos": pasos + [{"tipo": "salir"}]}, ensure_ascii=False),
                     encoding="utf-8")
    registro = Path(registro)
    if empaquetado:
        orden = [str(EMPAQUETADO)]
    else:
        orden = [str(EDITOR), str(PROYECTO), "/Game/CentralPark/Mapa", "-game"]
    orden += [f"-VGuion={guion.as_posix()}", "-RenderOffscreen", "-ForceRes", f"-ResX={tam[0]}", f"-ResY={tam[1]}",
              "-unattended", "-nosplash", "-nosound", "-stdout", "-FullStdOutLogOutput", f"-abslog={registro.as_posix()}",
              "-ExecCmds=r.VSync 0,t.MaxFPS 0"]
    proc = subprocess.Popen(orden, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    inicio = time.time()
    try:
        proc.wait(tope)
    except subprocess.TimeoutExpired:
        proc.kill()
        print(f"AVISO: el juego no terminó en {tope} s y se ha cerrado")
    texto = registro.read_text(encoding="utf-8", errors="ignore") if registro.exists() else ""
    lineas = [x[x.find("GUION"):] for x in texto.splitlines() if "GUION " in x]
    graves = sorted({x[x.find("]Log") + 1:][:220] for x in texto.splitlines()
                     if re.search(r"Error:|Fatal|Failed to compile|CENTRALPARK", x) and "Callstack" not in x})
    print(f"juego: {time.time() - inicio:.0f} s, salida {proc.poll()}, registro {registro}")
    for x in graves[:25]:
        print("  ", x)
    return lineas
