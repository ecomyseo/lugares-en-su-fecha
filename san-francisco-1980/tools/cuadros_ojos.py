"""Pinta a la altura de los ojos los cuadros que quedan pendientes, para compararlos con las fotos de época sin abrir el navegador.

    python -X utf8 tools/cuadros_ojos.py [C01C C02C ...]      ->  datos/revision/ojos/<cuadro>.jpg
"""
import json
import subprocess
import sys
from pathlib import Path

R = Path(__file__).resolve().parents[1]
BLENDER = "D:/dev/blender/blender-4.2.3-windows-x64/blender.exe"
CAMARAS = {
    "C01C": (-317.01, -45.08, 91.01, -380.64, -58.68, 98.76), "C02C": (-345.62, -55.91, 92.52, -304.36, -60.22, 93.95),
    "C03B": (-281.01, -48.23, 89.91, -242.55, -66.18, 92.57), "C03C": (-228.22, -30.35, 89.64, -288.23, -35.24, 92.31),
    "C05D": (-175.78, -28.74, 89.23, -143.86, 11.02, 93.47), "C06B": (-138.62, -20.55, 89.05, -103.78, -47.21, 95.37),
    "C08C": (-59.53, -8.44, 80.64, 9.03, 5.98, 76.94), "C08D": (-34.22, -8.29, 77.72, -10.68, 33.12, 84.19),
    "C09D": (10.01, 0.06, 74.68, 41.28, 43.77, 77.95), "C13C": (196.79, 35.11, 46.85, 265.03, 51.5, 36.43),
    "C14D": (266.67, 41.63, 34.02, 292.18, 83.37, 39.3), "C16C": (344.77, 59.66, 24.98, 413.17, 75.07, 20.84),
    "C17C": (403.96, 69.48, 17.36, 472.36, 84.89, 19.24),
}


def main():
    sale = R / "datos/revision/ojos"
    sale.mkdir(parents=True, exist_ok=True)
    piezas = ",".join(sorted(p.parent.name for p in (R / "salida").glob("*/instancias.json")))
    pide = sys.argv[1:] or list(CAMARAS)
    fines = {c: sale / f"{c}.jpg" for c in pide}
    for f in fines.values():
        f.unlink(missing_ok=True)
    lista = sale / "vistas.json"
    lista.write_text(json.dumps({str(fines[c]): CAMARAS[c] for c in pide}, indent=1), encoding="utf-8")
    x, y, z, a, b, h = CAMARAS[pide[0]]
    with open(sale / "ojos.log", "w", encoding="utf-8") as reg:
        r = subprocess.run([BLENDER, "-b", "-t", "4", "--factory-startup", "--python-exit-code", "1", "-P", str(R / "blender/ver.py"), "--", str(fines[pide[0]]),
                            "--piezas", piezas, "--mundo", f"--desde={x},{y},{z}", f"--hacia={a},{b},{h}", "--fov", "55", "--vistas", str(lista),
                            "--ancho", "1280", "--alto", "720", "--muestras", "32"],
                           stdin=subprocess.DEVNULL, stdout=reg, stderr=reg, creationflags=subprocess.BELOW_NORMAL_PRIORITY_CLASS)
    mal = [c for c, f in fines.items() if not f.exists()]
    print("sin pintar:", mal or "ninguna", "código", r.returncode)
    sys.exit(bool(mal or r.returncode))


if __name__ == "__main__":
    main()
