"""Renders de comprobación con blender/ver.py: python vistas.py nombre [nombre...]"""
import subprocess
import sys

sys.path.insert(0, "D:/dev/hermann-park-1994/tools")
import geo  # noqa: E402

cota = geo.terreno()
V = {  # desde (x, y, altura sobre el suelo), hacia, fov
    "entrada": ((66, -598, 1.7), (44, -622, 2.5), 62),
    "acuario": ((-4, -622, 1.7), (9, -590, 3.5), 65),
    "aves": ((-10, -726, 1.7), (-40, -766, 3), 65),
    "concesion": ((-105, -860, 1.7), (-75, -884, 2), 65),
    "primates": ((20, -908, 1.7), (30, -880, 3), 65),
    "elefantes": ((92, -892, 2.6), (118, -900, 1.2), 55),
    "tigre": ((-48, -1014, 1.6), (-53, -1020, .8), 50),
    "brown": ((125, -650, 4), (112, -715, 4), 60),
    "cenital": ((-40, -879, 700), (-40, -878, 0), 52),
}
for n in sys.argv[1:]:
    a, b, fov = V[n]
    p = lambda q: f"{q[0]},{q[1]},{float(cota(q[0], q[1])) + q[2]:.2f}"
    an, al = (700, 900) if n == "cenital" else (800, 450)
    r = subprocess.run(["D:/dev/blender/blender-4.2.3-windows-x64/blender.exe", "-b", "-t", "3", "--factory-startup", "-P", "D:/dev/hermann-park-1994/blender/ver.py", "--",
                        f"D:/dev/hermann-park-1994/salida/zoo/rev/r_{n}.jpg", "--piezas", "zoo", "--suelo", "--mundo", f"--desde={p(a)}", f"--hacia={p(b)}",
                        "--fov", str(fov), "--ancho", str(an), "--alto", str(al), "--muestras", "12"], capture_output=True, text=True, stdin=subprocess.DEVNULL)
    print(n, r.returncode, [x for x in r.stdout.splitlines() + r.stderr.splitlines() if "Error" in x][:5], flush=True)
