"""Coches aparcados: python -X utf8 salida/vehiculos/gen.py
Octubre de 1981: plazas anotadas sobre la ortofoto de 1995, filtradas y completadas con la de 17/02/1983. Recortes (píxeles del recorte: x = x0 + px/esc, y = y1 - py/esc)."""
import json
import math
import random
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parents[1]
sys.path[:0] = [str(AQUI), str(RAIZ / "blender"), str(RAIZ / "tools")]
from kit import Pieza  # noqa: E402
from cota import cota  # noqa: E402
import coches  # noqa: E402
import obstaculos as ob  # noqa: E402
from lamina import base  # noqa: E402


def recorte(x0, y1, esc, puntos, eje):
    """eje: ángulo del coche en grados (antihorario desde el este) o función (x, y)."""
    out = []
    for px_, py in puntos:
        x, y = x0 + px_ / esc, y1 - py / esc
        out.append((x, y, eje(x, y) if callable(eje) else eje))
    return out


def columna(x0, y1, esc, a, b, paso=2.75):
    """Fila continua entre dos píxeles: coches perpendiculares a la fila."""
    A, B = np.array([x0 + a[0] / esc, y1 - a[1] / esc]), np.array([x0 + b[0] / esc, y1 - b[1] / esc])
    L = np.linalg.norm(B - A)
    n = int(L / paso) + 1
    g = math.degrees(math.atan2(*(B - A)[::-1])) + 90
    return [(*(A + (B - A) * (i / max(n - 1, 1))), g) for i in range(n)]


def radial(cx, cy):
    return lambda x, y: math.degrees(math.atan2(y - cy, x - cx))


def plazas():
    L = {}
    L["personal_oeste"] = [p for a, b in (((380, 180), (490, 440)), ((565, 180), (660, 390)), ((670, 400), (775, 575)), ((815, 230), (915, 530)), ((945, 145), (1075, 430)))
                           for p in columna(-170, -570, 10, a, b)] + recorte(-170, -570, 10, [(62, 245), (245, 490)], 23)
    L["este_norte_fila"] = recorte(190, -690, 10, [(195, 115), (240, 112), (300, 140), (342, 148), (385, 160), (422, 172), (458, 186), (496, 196)], 73)
    L["este_sur_fila"] = recorte(190, -690, 10, [(192, 278), (232, 290), (262, 302), (296, 314), (336, 330), (397, 348), (430, 358), (471, 362)], 73)
    L["golf_sur"] = recorte(170, -815, 10, [(235, 90), (275, 148), (272, 238), (265, 325), (248, 415), (252, 478), (232, 558), (202, 795), (122, 180), (120, 213)], -4)
    L["entrada_arriba"] = recorte(135, -625, 10, [(258, 143), (248, 207), (297, 240), (376, 212), (413, 252), (512, 148), (330, 188), (452, 265), (515, 68)], 55)
    L["entrada_abajo"] = recorte(135, -625, 10, [(135, 290), (185, 312), (250, 356), (300, 390), (330, 402)], 55)
    L["entrada_norte"] = recorte(85, -560, 10, [(253, 490), (320, 650), (378, 45), (508, 42), (590, 122), (626, 124)], 50)
    L["grande"] = recorte(180, -420, 5, [(558, 552)], 40) + recorte(180, -420, 5, [(155, 335)], 58)
    c = radial(345, -140)
    L["semicirculo"] = (recorte(275, -60, 10, [(225, 32), (85, 130), (35, 188), (165, 245), (210, 285), (250, 242)], c)
                        + recorte(340, -50, 10, [(85, 45), (230, 220), (275, 250), (250, 275), (425, 355), (525, 232), (542, 262), (480, 200), (372, 292)], c))
    g = radial(3, -6)
    L["glorieta"] = recorte(-90, 0, 5, [(210, 140), (226, 166), (245, 190), (263, 214), (285, 234), (335, 260), (358, 273), (380, 284), (402, 290), (428, 292), (455, 291), (480, 290), (512, 290)], g)
    # calle al este del museo: en línea, a los dos lados
    L["calle_museo"] = (recorte(130, 100, 5, [(380, 378), (375, 412), (372, 443), (368, 480), (364, 516), (361, 573), (359, 606)], 84)
                        + recorte(130, 100, 5, [(462, 400), (453, 446), (446, 505), (441, 545), (437, 590), (432, 636), (440, 680)], 78))
    # aparcamientos de la ortofoto de 17/02/1983: el grande junto a la entrada del zoo y el que había al norte del museo
    for i, (a, b) in enumerate((((95, 579), (193, 627)), ((89, 597), (186, 645)), ((84, 611), (159, 650)))):
        L[f"zoo_1983_{i}"] = columna(0, 0, 1, a, b, 2.9)
    L["museo_1983"] = columna(0, 0, 1, (170, -62), (196, -80), 2.9) + columna(0, 0, 1, (163, -73), (189, -91), 2.9)
    return L


CLARO = ["#d8d8d2", "#a9adb0", "#c3b59a"]          # blanco, plata, beige
OSCURO = ["#17264a", "#4c0e16", "#12141a"]         # azul marino, granate, negro
MEDIO = ["#8c1512", "#14565a", "#585d63"]          # rojo, verde azulado, gris
TIPOS = ["cuadrada", "sedan70", "ranchera", "utilitario", "escarabajo", "camioneta"]      # parque móvil de 1981: sin monovolúmenes ni todoterrenos modernos
PESOS = [26, 28, 11, 9, 8, 18]


def placas():
    """Matrículas de Texas sin número real (Texas no usaba vocales) y el rótulo del taxi."""
    (AQUI / "tex").mkdir(exist_ok=True)
    im = Image.new("RGB", (512, 256), "#f4f4ee")
    d = ImageDraw.Draw(im)
    g = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", 56)
    p = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", 26)
    for k, t in enumerate(("OOO·00O", "AEI·00O")):
        y = k * 128
        d.rectangle([0, y, 255, y + 127], outline="#8a8a88", width=4)
        d.text((128, y + 24), "TEXAS", font=p, fill="#b0202a", anchor="mm")
        d.text((128, y + 80), t, font=g, fill="#16223c", anchor="mm")
    d.rectangle([256, 0, 511, 63], fill="#f0c020")
    d.text((384, 32), "YELLOW CAB", font=ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", 34), fill="#111111", anchor="mm")
    im.save(AQUI / "tex" / "placas.png")


def main():
    placas()
    rng = random.Random(1981)
    o83 = cv2.imread(str(RAIZ / "datos/base/orto_1983.png")).astype(np.int16)
    rojo = (o83[..., 2] - o83[..., 1]) > 22                        # vegetación en febrero de 1983: ahí no se aparcaba
    capas = ob.construir()
    sitios = ob.Sitios()
    gris = cv2.imread(str(RAIZ / "datos/base/orto_1995_gris.png"), 0)
    puestos, fuera = [], []
    for zona, lista in plazas().items():
        for i, (x, y, giro) in enumerate(lista):
            if rojo[int(600 - y) - 1:int(600 - y) + 2, int(x + 1068) - 1:int(x + 1068) + 2].mean() > .5:
                fuera.append((zona, round(x, 1), round(y, 1), "vegetación en 1983"))
                continue
            if zona.startswith("zoo_1983") and rng.random() < .2:       # huecos libres
                continue
            if zona == "calle_museo" and i == 2:
                tipo = "taxi"
            else:
                tipo = rng.choices(TIPOS, PESOS)[0]
            if zona in ("glorieta", "semicirculo", "personal_oeste") and tipo == "cuadrada":
                tipo = rng.choice(["sedan70", "utilitario"])
            d = coches.M["cuadrada" if tipo == "taxi" else tipo]
            q = gris[int(600 - y) - 1:int(600 - y) + 2, int(x + 1068) - 1:int(x + 1068) + 2]
            b = float(q.max())
            tono = CLARO if b > 165 else OSCURO if b < 95 else MEDIO
            color = "#e3a81a" if tipo == "taxi" else tono[TIPOS.index(tipo) % 3]       # un color por tipo y claridad: pocas mallas
            if rng.random() < .5 and zona not in ("calle_museo", "glorieta"):
                giro += 180
            hacer = lambda u, v: ob.rect(u, v, giro, d["L"] + .15, d["W"] + .22)
            r = ob.busca(capas, sitios, x, y, hacer, ("duro", "agua", "tronco", "via"), radio=1.75)
            if r is None:
                fuera.append((zona, round(x, 1), round(y, 1), ob.choca(capas, hacer(x, y), ("duro", "agua", "tronco", "via")) or "otro coche"))
                continue
            u, v, poli = r
            sitios.pon(poli)
            puestos.append(dict(zona=zona, tipo=tipo, color=color, x=round(float(u), 3), y=round(float(v), 3), giro=round(giro % 360, 1), ortofoto=[round(float(x), 2), round(float(y), 2)], poli=poli.round(3).tolist()))

    pz = Pieza("vehiculos")
    pz.material("vehiculos_pintura", tipo="opaco", color=[1, 1, 1], color_vertice=True, rugosidad=.24)
    pz.material("vehiculos_cristal", tipo="cristal")
    pz.material("vehiculos_luna", tipo="luna", color=[.018, .024, .028], rugosidad=.14)
    pz.material("vehiculos_placas", tipo="opaco", color="tex/placas.png", color_vertice=True, rugosidad=.4)
    grupos = {}
    for p in puestos:
        grupos.setdefault((p["tipo"], p["color"]), []).append(p)
    for k, ((tipo, color), L) in enumerate(sorted(grupos.items())):
        inst = [(p["x"], p["y"], float(cota(p["x"], p["y"])), p["giro"], 1) for p in L]
        nombre = f"{tipo}_{color[1:]}"
        m = pz.malla(nombre, instancias=inst, colision="caja", pantallas=(1.0, .10, .03))
        coches.coche(m, "cuadrada" if tipo == "taxi" else tipo, color, taxi=tipo == "taxi", placa=k)
        for p in L:
            p["malla"] = nombre
    pz.guardar(rayos=24, dist=1.2, fuerza=.75)
    (AQUI / "huellas.json").write_text(json.dumps(puestos), encoding="utf-8")
    (AQUI / "descartados.json").write_text(json.dumps(fuera), encoding="utf-8")
    lamina(puestos)
    print(len(puestos), "coches;", len(fuera), "plazas descartadas", fuera)


def lamina(puestos):
    """Coches sobre la ortofoto: a la izquierda limpia, a la derecha con las huellas puestas."""
    zonas = [(-175, -50, -640, -570), (75, 200, -665, -555), (165, 260, -900, -680), (275, 430, -130, -40), (-60, 30, -70, -10), (185, 240, -40, 35)]
    E = 6
    filas = []
    for x0, x1, y0, y1 in zonas:
        a = base(x0, x1, y0, y1, E)
        b = a.copy()
        for p in puestos:
            q = np.asarray(p["poli"])
            pts = np.round(np.c_[(q[:, 0] - x0) * E, (y1 - q[:, 1]) * E]).astype(np.int32)
            cv2.polylines(b, [pts], True, (0, 255, 255), 1, cv2.LINE_AA)
        cv2.putText(a, f"x {x0}..{x1}  y {y0}..{y1}", (6, 16), 0, .5, (255, 255, 255), 1, cv2.LINE_AA)
        filas.append(np.hstack([a, np.full((a.shape[0], 8, 3), 255, np.uint8), b]))
    W = max(f.shape[1] for f in filas)
    im = np.vstack([np.pad(f, ((0, 8), (0, W - f.shape[1]), (0, 0)), constant_values=255) for f in filas])
    cv2.imwrite(str(AQUI / "lamina_coches.jpg"), im, [cv2.IMWRITE_JPEG_QUALITY, 90])


if __name__ == "__main__":
    main()
