"""Rehace toda la pieza «suelo» de una vez:  nice -n 15 python -X utf8 gen.py
Necesita shapely en _lib/ (python -m pip install --target _lib --no-deps shapely)."""
import subprocess
import sys
from pathlib import Path

AQUI = Path(__file__).parent
for guion in (AQUI / "terrenos.py", Path("D:/dev/san-francisco-1980/tools/cota.py"), AQUI / "texturas.py", AQUI / "build.py", AQUI / "comprobar.py"):
    print("==", guion.name, flush=True)
    subprocess.run([sys.executable, "-X", "utf8", str(guion)], check=True, stdin=subprocess.DEVNULL, cwd=str(AQUI))
