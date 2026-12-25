"""Cielo y sondas de la luz del parque con los guiones de motor-web, sin pasar de tres núcleos:

    python -X utf8 tools/hornear_web.py [--todo]

No arranca si hay otro Blender horneando luz o quedan menos de 4 GB libres.
"""
import ctypes
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
LUZ = Path("D:/dev/motor-web/fabrica/luz")
sys.path.insert(0, str(LUZ))
import comun  # noqa: E402
import hornear  # noqa: E402


def libre_gb():
    class M(ctypes.Structure):
        _fields_ = [("largo", ctypes.c_ulong), ("carga", ctypes.c_ulong)] + [(n, ctypes.c_ulonglong) for n in "abcdefg"]

    m = M()
    m.largo = ctypes.sizeof(M)
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
    return m.b / 2**30


def otros_horneados():
    r = subprocess.run(["powershell", "-NoProfile", "-Command",
                        "(Get-CimInstance Win32_Process -Filter \"name='blender.exe'\" | Where-Object CommandLine -match 'blender_luz').ProcessId"],
                       capture_output=True, text=True, stdin=subprocess.DEVNULL)
    return r.stdout.split()


def blender(ruta_zona, modo, z):
    registro = z["trabajo"] / f"{modo}.log"
    with open(registro, "w", encoding="utf-8") as f:
        p = subprocess.Popen([hornear.BLENDER, "-b", "-t", "3", "--python-exit-code", "1", "-P", str(LUZ / "blender_luz.py"), "--", str(ruta_zona), modo],
                             stdin=subprocess.DEVNULL, stdout=f, stderr=f, creationflags=subprocess.BELOW_NORMAL_PRIORITY_CLASS)
        print("Blender", p.pid, flush=True)
        try:
            p.wait()
        finally:
            if p.poll() is None:
                p.kill()
    for x in registro.read_text(encoding="utf-8", errors="replace").splitlines():
        if x.startswith("LUZ") or any(k in x for k in ("Error", "ERROR", "Warning", "WARN", "Traceback")):
            print(x)
    if p.returncode:
        sys.exit(f"Blender salió con {p.returncode}; registro en {registro}")


if __name__ == "__main__":
    otros = otros_horneados()
    if otros:
        sys.exit(f"Hay otro horneado en marcha (PID {', '.join(otros)}): no se lanza.")
    if libre_gb() < 4:
        sys.exit(f"Quedan {libre_gb():.1f} GB libres (hacen falta 4): no se lanza.")
    ruta = RAIZ / "web/luz_zona.json"
    z = comun.zona(ruta)
    subprocess.run([sys.executable, "-X", "utf8", str(LUZ / "cielo.py"), str(ruta)], check=True, stdin=subprocess.DEVNULL)
    if "--todo" in sys.argv:
        for f in [*z["trabajo"].glob("*.npz"), *z["trabajo"].glob("*_validas.npy")]:
            f.unlink()
    blender(ruta, "sondas", z)
    hornear.componer(z)
