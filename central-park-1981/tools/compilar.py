"""Compila el módulo de C++ (editor) y enseña solo los errores. Uso: python tools/compilar.py"""
import re
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
registro = RAIZ / "renders" / "compilar.txt"
with open(registro, "w", encoding="utf-8", errors="replace") as f:
    r = subprocess.run(["D:/Epic Games/UE_5.8/Engine/Build/BatchFiles/Build.bat", "CentralPark1981Editor", "Win64", "Development",
                        f"-Project={RAIZ.as_posix()}/unreal/CentralPark1981.uproject", "-WaitMutex", "-NoHotReload"],
                       stdin=subprocess.DEVNULL, stdout=f, stderr=f)
texto = registro.read_text(encoding="utf-8", errors="replace").splitlines()
malos = [x for x in texto if re.search(r"error|warning C\d|fatal", x, re.I)]
print("\n".join(x[:260] for x in malos[:25]))
print("compilado" if r.returncode == 0 else f"FALLO {r.returncode}", "|", texto[-1][:160] if texto else "")
sys.exit(r.returncode)
