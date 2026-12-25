"""Empaqueta el juego para Windows de 64 bits en D:/dev/central-park-1981/juego (BuildCookRun).

Uso: python tools/empaquetar.py [--shipping]        registro en renders/empaquetar.log
Antes: python tools/importar_unreal.py
"""
import subprocess
import sys

import juego

uat = "D:/Epic Games/UE_5.8/Engine/Build/BatchFiles/RunUAT.bat"
config = "Shipping" if "--shipping" in sys.argv else "Development"
registro = juego.RAIZ / "renders" / "empaquetar.log"
orden = [uat, "BuildCookRun", f"-project={juego.PROYECTO.as_posix()}", "-noP4", "-utf8output", "-platform=Win64",
         f"-clientconfig={config}", "-build", "-cook", "-stage", "-pak", "-archive", "-nocompileeditor", "-nodebuginfo",
         f"-archivedirectory={(juego.RAIZ / 'juego').as_posix()}", "-map=/Game/CentralPark/Mapa",
         "-ubtargs=-MaxParallelActions=3"]
with open(registro, "w", encoding="utf-8") as f:
    r = subprocess.run(orden, stdin=subprocess.DEVNULL, stdout=f, stderr=f)
texto = registro.read_text(encoding="utf-8", errors="ignore").splitlines()
for x in [x for x in texto if ": error" in x.lower() or "Error:" in x][:20]:
    print(x[:260])
for x in texto[-6:]:
    print(x[:260])
hay = (juego.RAIZ / "juego" / "Windows" / "CentralPark1981.exe").exists()
print(f"BuildCookRun: {r.returncode} | {'juego/Windows/CentralPark1981.exe' if hay else 'SIN EJECUTABLE'}")
sys.exit(r.returncode or (0 if hay else 1))
