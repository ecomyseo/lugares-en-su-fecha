"""Lo que los mandos necesitan de la zona de Bethesda, sacado de los datos del juego (solo lectura) a central-park-1981/web/mandos/:
plano.png y mandos.json (plano, nombres de lugar, sonidos), blando.bin (dónde se pisa blando) y sonido/.

    python -X utf8 datos_zona.py
"""
import json
import shutil
import sys

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, "D:/dev/central-park-1981/tools")
import geo  # noqa: E402
import suelo as S  # noqa: E402

JUEGO = geo.RAIZ
SAL = JUEGO / "web/mandos"
(SAL / "sonido").mkdir(parents=True, exist_ok=True)
X0, Y0, LADO = -305.0, -400.0, 700.0          # cuadrado del plano: el centro de la zona es (45, -50)
N = 1400

TONO = {"agua": (122, 146, 140), "calzada": (150, 142, 132), "acera_hex": (206, 198, 180), "bordillo": (190, 182, 166), "cesped": (166, 172, 122),
        "tierra": (186, 170, 134), "senda": (232, 224, 204), "herradura": (170, 134, 98), "adoquin": (176, 166, 148), "roca": (150, 146, 138),
        "edificio": (150, 108, 90), "pista": (200, 176, 140), "losa": (220, 210, 188), "escalera": (200, 190, 168), "arena": (222, 206, 160),
        "hormigon": (204, 200, 188), "muro": (120, 112, 100), "bosque": (128, 142, 96), "pradera": (178, 184, 124)}


def px(a, n=N):
    return [((u - X0) * n / LADO, (Y0 + LADO - v) * n / LADO) for u, v in a]


def plano():
    paso = LADO / N
    x, y = np.meshgrid(X0 + (np.arange(N) + 0.5) * paso, Y0 + LADO - (np.arange(N) + 0.5) * paso)
    tipo = S.tipo(x.ravel(), y.ravel()).reshape(N, N)
    tabla = np.full((256, 3), (214, 206, 186), np.uint8)
    for i, nombre in enumerate(S.NOMBRES):
        tabla[i] = TONO[nombre]
    im = Image.fromarray(tabla[tipo], "RGB")
    g = ImageDraw.Draw(im)
    for pr, q in geo.capa("edificios"):
        if int(pr.get("construction_year") or 1920) <= 1981:
            for p in geo.anillos(q):
                g.polygon(px(p[0]), fill=(150, 108, 90), outline=(92, 64, 52))
    copas = Image.new("RGBA", im.size, (0, 0, 0, 0))
    gc = ImageDraw.Draw(copas)
    for e in json.loads((JUEGO / "salida/arboles/arboles.json").read_text(encoding="utf-8")):
        (cx, cy), r = px([(e["x"], e["y"])])[0], e["copa_m"] / 2 * N / LADO
        if -r < cx < N + r and -r < cy < N + r:
            gc.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(96, 118, 66, 80), outline=(70, 90, 46, 110))
    im.paste(copas, (0, 0), copas)
    im.save(SAL / "plano.png", optimize=True)


def blando():
    """Rejilla de 1 m, fila 0 al sur: 1 donde se pisa hierba, tierra u hojarasca."""
    n = int(LADO)
    x, y = np.meshgrid(X0 + np.arange(n) + 0.5, Y0 + np.arange(n) + 0.5)
    t = S.tipo(x.ravel(), y.ravel())
    np.isin(t, (S.CESPED, S.TIERRA, S.BOSQUE, S.PRADERA, S.ROCA)).astype(np.uint8).tofile(SAL / "blando.bin")


def lugares():
    """De lo concreto a lo general. z: cotas (absolutas) entre las que vale el nombre."""
    calles = json.loads((JUEGO / "datos/unreal/calles.json").read_text(encoding="utf-8"))
    cerca = lambda p: any(X0 - 50 < p[i] < X0 + LADO + 50 and Y0 - 50 < p[i + 1] < Y0 + LADO + 50 for i in range(0, len(p), 2))
    circulo = lambda x, y, r: [round(float(v), 1) for k in range(16) for v in (x + r * np.cos(k * np.pi / 8), y + r * np.sin(k * np.pi / 8))]
    # la arcada y la terraza comparten sitio en planta y las separa la cota
    zonas = [{"n": "Arcada de Bethesda", "p": circulo(33, -86, 17), "z": [0, 22]},
             {"n": "Terraza de Bethesda", "p": circulo(25, -110, 30), "z": [22, 40]},
             {"n": "Fuente de Bethesda", "p": circulo(50.5, -32, 17), "z": [0, 22]},
             {"n": "Plaza de Bethesda", "p": circulo(47, -40, 34), "z": [0, 22]},
             {"n": "Bow Bridge", "p": circulo(-32.8, 128.35, 16)}]
    zonas += [z for z in calles["zonas"] if cerca(z["p"]) and "Bethesda" not in z["n"]]
    tramos = [t for t in calles["tramos"] if cerca(t["p"]) and "Bethesda" not in t["n"] and t["n"] != "Bow Bridge"]
    return {"zonas": zonas, "tramos": tramos}


def sonido():
    datos = JUEGO / "datos/sonido"
    for n in json.loads((datos / "sonido.json").read_text(encoding="utf-8")):
        if n.startswith(("pajaro", "pato", "paso", "agua", "viento", "ciudad")):
            shutil.copy(datos / f"{n}.wav", SAL / "sonido" / f"{n}.wav")
    shutil.copy(JUEGO / "salida/CREDITOS_SONIDO.md", SAL / "sonido/CREDITOS_SONIDO.md")


if __name__ == "__main__":
    plano()
    blando()
    sonido()
    datos = {
        "plano": {"f": "mandos/plano.png", "x0": X0, "y0": Y0, "x1": X0 + LADO, "y1": Y0 + LADO},
        "rotulos": [{"n": n, "p": p} for n, p in (("Fuente de Bethesda", [62, -22]), ("Arcada", [33, -86]), ("Bow Bridge", [-33, 140]),
                                                  ("The Lake", [-70, 215]), ("The Mall", [-35, -235]), ("The Ramble", [150, 250]))],
        "blando": {"f": "mandos/blando.bin", "origen": [X0, Y0], "n": int(LADO)},
        "fuente": [50.5, -32, 19.5],
        "lugares": lugares(),
    }
    (SAL / "mandos.json").write_text(json.dumps(datos, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print("plano", N, "px;", len(datos["lugares"]["zonas"]), "zonas,", len(datos["lugares"]["tramos"]), "tramos")
