"""Planta del parque John Paul Jones por cuadros de 50 x 50 m: la aérea de 1980, la planta del juego y la ortofoto de 1996, a la misma
escala y con la misma rejilla.

    python -X utf8 tools/planta_parque.py <carpeta de salida> [captura de 1980]

Sin la captura, sale solo el juego y 1996. La captura de 1980 (historicaerials.com) solo se mira: no se copia al proyecto, y las láminas
que la llevan tienen que ir a una carpeta temporal. Encaja con los árboles de datos/arboles_parque1980.json (error de unos 3 a 5 m).
La foto de 1996 es apoyo, no prueba: está fuera de las fechas y allí ya hay cosas nuevas (el macizo redondo).
Escribe también datos/revision/cuadros.json si no existe.
"""
import json
import math
import sys
from pathlib import Path

import numpy as np
from matplotlib.path import Path as Contorno
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter, map_coordinates
from scipy.optimize import differential_evolution

sys.path.insert(0, str(Path(__file__).parent))
import geo
from suelo_altura import _datos, tipo
from zona_web import PARQUE, TONO

R = geo.RAIZ
LADO, E = 50, 8                                   # metros de cuadro y píxeles por metro
OBELISCO = (-16.55, 52.05)
COLOR = {"platano": (214, 180, 60), "arce": (200, 80, 50), "roble": (150, 100, 50), "tilo": (120, 170, 60), "abeto": (20, 90, 60),
         "arbusto": (90, 130, 90), "peral": (230, 120, 160), "acacia": (170, 190, 90), "pino": (30, 80, 50), "ginkgo": (240, 220, 60),
         "olmo": (100, 140, 40), "seto": (60, 100, 60)}


def cuadros():
    """Cuadros de 50 m que tocan el parque, de norte a sur y de oeste a este."""
    P = Contorno(PARQUE)
    xs, ys = np.meshgrid(np.arange(.5, LADO, 2), np.arange(.5, LADO, 2))
    out = []
    for fila, y0 in enumerate(range(100, -151, -LADO)):
        for col, x0 in enumerate(range(-100, 101, LADO)):
            dentro = P.contains_points(np.c_[x0 + xs.ravel(), y0 + ys.ravel()]).mean()
            if dentro > .02:
                out.append({"id": f"{'ABCDEF'[fila]}{col + 1}", "x0": x0, "y0": y0, "x1": x0 + LADO, "y1": y0 + LADO,
                            "parte_en_el_parque": round(float(dentro), 2)})
    return out


def encaje(captura):
    """Semejanza metros -> píxel de la captura: la que pone los árboles leídos en 1980 sobre lo oscuro, con el obelisco como ancla."""
    a = np.asarray(Image.open(captura).convert("L").crop((300, 0, 960, 520)).resize((1320, 1040), Image.LANCZOS), float)
    osc = gaussian_filter(a, 25) - gaussian_filter(a, 4)
    osc[:120, :950] = 0                           # el aviso de la web tapa la franja de arriba
    P = np.array([(t["x"], t["y"]) for t in json.loads((R / "datos/arboles_parque1980.json").read_text(encoding="utf-8"))])

    def matriz(q):
        s, g, u, v = q
        c, sn = math.cos(g), math.sin(g)
        M = np.array([[s * c, -s * sn], [-s * sn, -s * c]])
        return M, np.array([u, v]) - M @ np.array(OBELISCO)

    def f(q):
        M, t = matriz(q)
        p = P @ M.T + t
        return -np.clip(map_coordinates(osc, [p[:, 1], p[:, 0]], order=1, cval=-10), -15, 25).mean()

    q = differential_evolution(f, [(4.3, 6.5), (-.15, .15), (565, 610), (190, 240)], seed=1, popsize=60, tol=1e-7, maxiter=300).x
    M, t = matriz(q)
    print(f"captura de 1980: {q[0] / 2:.2f} px/m, giro {math.degrees(q[1]):.1f} grados")
    return M / 2, t / 2 + (300, 0)                # a píxeles de la captura entera


def malla(c):
    n = LADO * E
    return np.meshgrid(c["x0"] + (np.arange(n) + .5) / E, c["y1"] - (np.arange(n) + .5) / E)


def aerea(c, captura, T):
    X, Y = malla(c)
    M, t = T
    px = M[0, 0] * X + M[0, 1] * Y + t[0]
    py = M[1, 0] * X + M[1, 1] * Y + t[1]
    v = map_coordinates(captura, [py, px], order=3, cval=0)
    return Image.fromarray(np.clip(v * 2.1, 0, 255).astype(np.uint8)).convert("RGB")


def juego(c):
    """Lo que el juego tiene: suelo por tipos, árboles con su copa y especie, y las piezas del parque."""
    nombres = [str(n) for n in _datos()["nombres"]]
    X, Y = malla(c)
    tabla = np.full((256, 3), (214, 206, 186), np.uint8)
    for i, k in enumerate(nombres):
        tabla[i] = TONO.get(k, (214, 206, 186))
    im = Image.fromarray(tabla[tipo(X, Y)], "RGB")
    g = ImageDraw.Draw(im, "RGBA")
    p = lambda x, y: ((x - c["x0"]) * E, (c["y1"] - y) * E)
    arb = json.loads((R / "datos/arboles1980.json").read_text(encoding="utf-8"))
    parque = json.loads((R / "datos/arboles_parque1980.json").read_text(encoding="utf-8"))
    for a in arb if isinstance(arb, list) else arb["arboles"]:
        if a.get("retirado") or not (c["x0"] - 9 < a["x"] < c["x1"] + 9 and c["y0"] - 9 < a["y"] < c["y1"] + 9):
            continue
        u, v = p(a["x"], a["y"])
        r = a.get("copa_m", 6) / 2 * E
        g.ellipse([u - r, v - r, u + r, v + r], fill=(70, 100, 50, 60), outline=(50, 80, 40, 160))
    for t in parque:
        if c["x0"] <= t["x"] < c["x1"] and c["y0"] <= t["y"] < c["y1"]:
            u, v = p(t["x"], t["y"])
            gen = t["especie"].split()[0].lower()
            tono = COLOR.get({"platanus": "platano", "acer": "arce", "quercus": "roble", "tilia": "tilo", "crataegus": "peral",
                              "conifera": "abeto"}.get(gen, gen), (120, 120, 120))
            g.ellipse([u - 4, v - 4, u + 4, v + 4], fill=tono + (255,), outline=(0, 0, 0, 255))
            g.text((u + 5, v - 5), t["id"] + ("" if t["especie_probada"] else "?"), fill=(0, 0, 0, 255))
    inst = json.loads((R / "salida/parque/instancias.json").read_text(encoding="utf-8"))["instancias"]
    for n, v_ in inst.items():
        for q in v_:
            if c["x0"] <= q[0] < c["x1"] and c["y0"] <= q[1] < c["y1"]:
                u, v = p(q[0], q[1])
                g.rectangle([u - 3, v - 3, u + 3, v + 3], fill=(200, 0, 0, 255))
                if n not in ("verja_2m", "plaza_obelisco"):
                    g.text((u + 4, v + 1), n.split("_")[0], fill=(160, 0, 0, 255))
    return im


def rotula(im, c, titulo):
    g = ImageDraw.Draw(im)
    for k in range(0, LADO + 1, 10):
        g.line([k * E, 0, k * E, LADO * E], fill=(255, 220, 0))
        g.line([0, k * E, LADO * E, k * E], fill=(255, 220, 0))
    q = [((x - c["x0"]) * E, (c["y1"] - y) * E) for x, y in PARQUE]
    g.line(q + q[:1], fill=(255, 0, 255), width=2)
    g.rectangle([0, 0, 250, 14], fill=(0, 0, 0))
    g.text((3, 2), f"{c['id']} {titulo}  x {c['x0']}..{c['x1']}  y {c['y0']}..{c['y1']}", fill=(255, 255, 255))
    return im


def main():
    sal = Path(sys.argv[1])
    sal.mkdir(parents=True, exist_ok=True)
    lista = cuadros()
    f96 = geo.Foto("foto1996")
    captura = T = None
    if len(sys.argv) > 2:
        T = encaje(sys.argv[2])
        captura = np.asarray(Image.open(sys.argv[2]).convert("L"), float)
    filas = []
    for c in lista:
        tiras = [rotula(aerea(c, captura, T), c, "1980")] if T else []
        tiras += [rotula(juego(c), c, "juego"),
                  rotula(f96.recorte(c["x0"], c["y0"], c["x1"], c["y1"], LADO * E).convert("RGB"), c, "1996")]
        f = Image.new("RGB", (len(tiras) * (LADO * E + 8), LADO * E), (255, 255, 255))
        for i, t in enumerate(tiras):
            f.paste(t, (i * (LADO * E + 8), 0))
        filas.append(f)
    for n in range(0, len(filas), 3):
        grupo = filas[n:n + 3]
        lam = Image.new("RGB", (grupo[0].width, len(grupo) * (LADO * E + 8)), (255, 255, 255))
        for i, f in enumerate(grupo):
            lam.paste(f, (0, i * (LADO * E + 8)))
        lam.save(sal / f"cuadros_{n // 3 + 1}.png")
    destino = R / "datos/revision/cuadros.json"
    if not destino.exists():
        destino.write_text(json.dumps([{**c, "estado": "pendiente", "nota": ""} for c in lista], ensure_ascii=False, indent=1), encoding="utf-8")
    print(len(lista), "cuadros,", math.ceil(len(filas) / 3), "láminas en", sal)


if __name__ == "__main__":
    main()
