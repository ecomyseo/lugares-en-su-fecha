"""Empaqueta el juego para Windows de 64 bits en D:/dev/verrazano-1980/juego (BuildCookRun).

Uso: python tools/empaquetar.py [--shipping] [--sin-compilar]        registro en renders/empaquetar.log
--sin-compilar usa el ejecutable que ya hay en unreal/Binaries (cuando solo han cambiado el mapa o las piezas): diez minutos en vez de treinta.
Antes: python tools/importar_unreal.py
"""
import subprocess
import sys

import juego

desconocidas = set(sys.argv[1:]) - {"--shipping", "--sin-compilar"}
if desconocidas:
    raise SystemExit(f"opción desconocida: {' '.join(sorted(desconocidas))}\n{__doc__}")
uat = "D:/Epic Games/UE_5.8/Engine/Build/BatchFiles/RunUAT.bat"
config = "Shipping" if "--shipping" in sys.argv else "Development"
registro = juego.RAIZ / "renders" / "empaquetar.log"
if "--sin-compilar" in sys.argv and (config != "Development" or not (juego.RAIZ / "unreal/Binaries/Win64/Verrazano1980.target").exists()):
    raise SystemExit("no hay ejecutable compilado de Development: quita --sin-compilar")
orden = [uat, "BuildCookRun", f"-project={juego.PROYECTO.as_posix()}", "-noP4", "-utf8output", "-platform=Win64",
         f"-clientconfig={config}", *([] if "--sin-compilar" in sys.argv else ["-build"]), "-cook", "-stage", "-pak", "-archive", "-nocompileeditor", "-nodebuginfo",
         f"-archivedirectory={(juego.RAIZ / 'juego').as_posix()}", "-map=/Game/Verrazano/Mapa",
         "-ubtargs=-MaxParallelActions=3"]
with open(registro, "w", encoding="utf-8") as f:
    r = subprocess.run(orden, stdin=subprocess.DEVNULL, stdout=f, stderr=f)
texto = registro.read_text(encoding="utf-8", errors="ignore").splitlines()
for x in [x for x in texto if ": error" in x.lower() or "Error:" in x][:20]:
    print(x[:260])
for x in texto[-6:]:
    print(x[:260])
hay = (juego.RAIZ / "juego" / "Windows" / "Verrazano1980.exe").exists()
print(f"BuildCookRun: {r.returncode} | {'juego/Windows/Verrazano1980.exe' if hay else 'SIN EJECUTABLE'}")
sys.exit(r.returncode or (0 if hay else 1))
