"""python -X utf8 salida/arboles/fotos81.py [hebert callejon robles so_norte] : captura del usuario | juego, con los edificios, el suelo y
los monumentos de verdad (Cycles por CPU con referencia/traspaso/ver_sol.py, de uno en uno). -> referencia/arboles/<nombre>_lado.jpg
"""
import json
import math
import os
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy.optimize import least_squares

AQUI = Path(__file__).parent
R = AQUI.parents[1]
REF = Path("D:/dev/plaza-lafayette/referencia")
sys.path.insert(0, str(AQUI))
sys.path.insert(0, str(R / "tools"))
import fotocalco as fc  # noqa: E402
from cota import cota  # noqa: E402


def camara_callejon():
    """callejon.png no está calibrada: se ajusta con puntos cuyo sitio se conoce por hebert.png (datos/investigacion/realidad_hebert.md)."""
    w, h = Image.open(REF / "callejon.png").size
    pts = [((-43.9, -65.8, 0), (566, 436)), ((-50.2, -60.95, .3), (800, 585)), ((-49.4, -60.75, 0), (766, 565)), ((-45.7, -65.6, .3), (628, 458)),
           ((-49.4, -60.75, 4.6), (765, 118)), ((-42.7, -62.5, .0), (345, 478))]
    P = np.array([p for p, _ in pts], float)
    U = np.array([u for _, u in pts], float)

    def error(q):
        x, y, z, rumbo, cab, campo = q
        o, fr, de, ar, f = fc.ejes(dict(pos=(x, y, z), rumbo=rumbo, cabeceo=cab, campo=campo, tam=(w, h)))
        d = P - o
        z_ = d @ fr
        return np.concatenate([w / 2 + f * (d @ de) / z_ - U[:, 0], h / 2 - f * (d @ ar) / z_ - U[:, 1]])

    q = least_squares(error, (-47, -52, 2.5, -90, 0, 80), bounds=((-60, -62, 1.8, -130, -25, 50), (-35, -40, 3.2, -60, 20, 110))).x
    print("callejon:", q.round(2), "error medio", round(float(np.abs(error(q)).mean()), 1), "px")
    return dict(pos=list(q[:3]), rumbo=float(q[3]), cabeceo=float(q[4]), campo=float(q[5]), tam=[w, h])


def main(nombres):
    cams = json.loads((REF / "camaras.json").read_text(encoding="utf-8"))
    cams["callejon"] = camara_callejon()
    piezas = ",".join(p.name for p in (R / "salida").iterdir() if (p / "instancias.json").exists() and p.name != "vehiculos")
    (R / "referencia/arboles").mkdir(exist_ok=True)
    for n in nombres or ["hebert", "callejon", "robles", "so_norte"]:
        c = cams[n]
        x, y, z = c["pos"]
        g, k = math.radians(c["rumbo"]), math.radians(c["cabeceo"])
        desde = (x, y, cota(x, y) + z)
        hacia = [desde[i] + 30 * v for i, v in enumerate((math.cos(k) * math.cos(g), math.cos(k) * math.sin(g), math.sin(k)))]
        w = 960
        h = round(w * c["tam"][1] / c["tam"][0])
        sal = AQUI / "_trabajo" / f"{n}_web.png"
        sal.unlink(missing_ok=True)
        caja = f"{x - 130:.0f},{x + 130:.0f},{y - 130:.0f},{y + 130:.0f}"
        r = subprocess.run(["D:/dev/blender/blender-4.2.3-windows-x64/blender.exe", "-b", "-t", "3", "--factory-startup", "-P", str(R / "referencia/traspaso/ver_sol.py"), "--",
                            str(sal), "--piezas", piezas, "--mundo", "--desde=" + ",".join(f"{v:.2f}" for v in desde), "--hacia=" + ",".join(f"{v:.2f}" for v in hacia),
                            "--fov", str(round(c["campo"], 2)), "--ancho", str(w), "--alto", str(h), "--muestras", "16", "--luz", "1.5", "--caja=" + caja],
                           capture_output=True, text=True, stdin=subprocess.DEVNULL, env={**os.environ, "SOL_AZ": "232", "SOL_ALT": "40"})
        if not sal.exists():
            print(r.stdout[-3000:], r.stderr[-2000:])
            continue
        foto = Image.open(REF / f"{n}.png").convert("RGB").resize((w, h))
        o = Image.new("RGB", (2 * w + 8, h))
        o.paste(foto, (0, 0))
        o.paste(Image.open(sal).convert("RGB"), (w + 8, 0))
        d = ImageDraw.Draw(o)
        d.rectangle((w + 8, 0, w + 150, 16), fill=(0, 0, 0))
        d.text((w + 13, 3), "JUEGO 1981 " + n, fill=(255, 255, 0))
        o.save(R / f"referencia/arboles/{n}_lado.jpg", quality=92)
        print(n, "hecho", flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])
    hojas = [Image.open(R / f"referencia/arboles/{n}_lado.jpg") for n in ("so_norte", "robles", "hebert") if (R / f"referencia/arboles/{n}_lado.jpg").exists()]
    lam = Image.new("RGB", (max(h.width for h in hojas), sum(h.height + 8 for h in hojas)))
    y = 0
    for h in hojas:
        lam.paste(h, (0, y))
        y += h.height + 8
    lam.save(R / "referencia/arboles_lamina.jpg", quality=90)
