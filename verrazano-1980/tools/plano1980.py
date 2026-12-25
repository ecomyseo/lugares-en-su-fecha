"""Catastro de 1980: regenera datos/edificios1980.json, datos/arboles1980.json, datos/cambios1980.json y renders/plano1980.jpg.

Uso: python tools/plano1980.py   (opcional: "sinrender")
Fuentes: catastro y PLUTO de hoy, foto1996, foto1951, topográfico USGS The Narrows 1966 fotorrevisado en 1981
(_dl/catastro/NY_The_Narrows_139989_1966_24000_geo.tif), censo de árboles de 1995 y la captura de 1980 (solo mirada:
de ella salen posiciones de árboles anotadas a mano, no píxeles).
"""
import json
import math
import sys

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

import arboles_parque
import geo

LIM = 760.0
DATOS = geo.RAIZ / "datos"

# --------------------------------------------------------------------------------------------- recortes usados al digitalizar
# Cada entrada: píxel del recorte -> metros locales: x = x0 + px*kx, y = y0 - py*ky
T = {
    "a": (0, 0, .27143), "d": (380, -380, .27143), "t": (430, 0, .18571), "fz": (290, 0, .27143),
    "tz": (285, 21, .27143),   # topográfico 1981, ya corregido (-5 m E, +21 m N) contra la foto de 1996
    "n": (-300, 380, .27143), "q": (-30, 260, 1 / 7),
}


def hoja(cx, cy):
    return (cx - 30, cy + 30, .24)


F96 = "foto de 1996"
TOPO = "topográfico USGS 1981"
# (recorte, píxeles, plantas, alto_m, clase, uso, calle, seguro, nota)
DIG = [
    # --- viviendas en hilera de la orilla del fuerte (en pie en 1981 y 1996, demolidas después)
    ("d", [(12, 560), (203, 494), (214, 522), (22, 589)], 2, 7.5, "B9", "vivienda militar en hilera", "", True, F96 + " y " + TOPO),
    ("d", [(218, 605), (405, 543), (416, 576), (228, 639)], 2, 7.5, "B9", "vivienda militar en hilera", "", True, F96 + " y " + TOPO),
    ("d", [(437, 657), (626, 595), (636, 627), (447, 691)], 2, 7.5, "B9", "vivienda militar en hilera", "", True, F96 + " y " + TOPO),
    ("d", [(615, 700), (805, 637), (815, 672), (626, 735)], 2, 7.5, "B9", "vivienda militar en hilera", "", True, F96 + " y " + TOPO),
    ("d", [(508, 865), (767, 865), (767, 893), (508, 893)], 2, 7.5, "B9", "vivienda militar en hilera", "", True, F96 + " y " + TOPO),
    ("d", [(824, 804), (1053, 716), (1066, 744), (837, 834)], 2, 7.5, "B9", "vivienda militar en hilera", "", True, F96 + " y " + TOPO),
    ("d", [(1124, 723), (1381, 746), (1378, 776), (1121, 753)], 2, 7.5, "B9", "vivienda militar en hilera", "", True, F96 + " y " + TOPO),
    # --- torres de ladrillo marrón en cruz del fuerte (alto medido por sombra, +-3 m)
    ("t", [(200, 435), (238, 432), (232, 362), (318, 345), (325, 400), (362, 395), (358, 330), (432, 320), (440, 398), (492, 390),
           (486, 310), (555, 298), (562, 372), (628, 360), (636, 420), (575, 428), (580, 485), (515, 492), (508, 440), (440, 450),
           (448, 505), (388, 512), (380, 455), (318, 465), (325, 532), (265, 538), (258, 488), (208, 495)],
     8, 24.0, "D7", "torre de viviendas militares (ladrillo marrón)", "", True, F96 + " y " + TOPO + "; alto por sombra"),
    ("t", [(85, 610), (145, 585), (170, 635), (228, 608), (255, 665), (195, 695), (222, 748), (282, 720), (305, 775), (245, 800),
           (280, 855), (205, 875), (180, 830), (120, 862), (95, 810), (158, 778), (130, 725), (70, 748), (42, 692), (110, 660)],
     8, 24.0, "D7", "torre de viviendas militares (ladrillo marrón)", "", True, F96 + " y " + TOPO + "; alto por sombra"),
    ("t", [(338, 910), (395, 855), (445, 890), (490, 848), (440, 808), (500, 748), (548, 782), (590, 740), (510, 690), (548, 660),
           (605, 700), (600, 650), (660, 690), (645, 730), (690, 770), (625, 830), (575, 790), (535, 835), (605, 870), (555, 925),
           (500, 885), (455, 930), (530, 975), (470, 1050), (420, 1010), (400, 1015), (345, 985), (390, 945)],
     8, 24.0, "D7", "torre de viviendas militares (ladrillo marrón)", "", True, F96 + " y " + TOPO + "; alto por sombra"),
    ("t", [(792, 590), (800, 530), (855, 535), (868, 495), (932, 510), (915, 565), (975, 578), (988, 532), (1050, 545), (1035, 595),
           (1100, 610), (1118, 570), (1182, 585), (1165, 635), (1225, 650), (1240, 605), (1300, 620), (1285, 675), (1332, 688),
           (1315, 750), (1260, 740), (1245, 805), (1185, 795), (1195, 730), (1135, 715), (1122, 775), (1065, 760), (1080, 700),
           (1010, 688), (995, 740), (935, 725), (950, 668), (890, 650), (878, 695), (820, 685), (830, 605)],
     8, 24.0, "D7", "torre de viviendas militares (ladrillo marrón)", "", True, F96 + " y " + TOPO + "; alto por sombra"),
    ("t", [(590, 0), (700, 0), (660, 232), (565, 215)], 2, 8.0, "Y4", "edificio militar", "", True, F96 + " y " + TOPO),
    # --- otros del fuerte que el catastro de hoy no tiene
    ("a", [(622, 594), (719, 617), (710, 672), (610, 648)], 1, 4.0, "Y4", "nave blanca", "", False, F96),
    ("a", [(1062, 655), (1112, 672), (1082, 765), (1025, 745)], 2, 9.0, "A9", "casa de mando con tejado a cuatro aguas", "", True, F96),
    ("fz", [(178, 722), (204, 735), (112, 890), (86, 877)], 1, 4.0, "Y4", "barracón blanco alargado", "", True, F96 + " y " + TOPO),
    ("a", [(1190, 885), (1272, 902), (1265, 932), (1182, 914)], 1, 3.5, "Y4", "caseta de la piscina", "", True, F96),
    ("a", [(1108, 1100), (1172, 1117), (1162, 1150), (1098, 1133)], 1, 3.5, "Y4", "vestuario de la piscina", "", True, F96),
    ("fz", [(212, 1213), (336, 1262), (318, 1318), (182, 1272)], 2, 7.0, "Y4", "edificio militar", "", True, F96 + " y " + TOPO),
    ("fz", [(445, 8), (560, 38), (525, 88), (432, 45)], 2, 7.0, "Y4", "edificio militar", "", True, F96),
    ("tz", [(255, 848), (300, 835), (370, 905), (350, 965), (255, 920)], 2, 8.0, "Y4", "edificio militar", "", False, TOPO + "; en 1996 ya era aparcamiento"),
    # --- cuatro barracones en hilera (en el topográfico de 1981; en 1996 aparcamiento)
    ("tz", [(436, 748), (494, 668), (530, 695), (472, 773)], 2, 7.0, "Y4", "barracón", "", False, TOPO + "; alto supuesto"),
    ("tz", [(508, 792), (562, 712), (598, 736), (542, 818)], 2, 7.0, "Y4", "barracón", "", False, TOPO + "; alto supuesto"),
    ("tz", [(562, 845), (630, 755), (668, 780), (600, 870)], 2, 7.0, "Y4", "barracón", "", False, TOPO + "; alto supuesto"),
    ("tz", [(618, 912), (690, 818), (724, 842), (655, 938)], 2, 7.0, "Y4", "barracón", "", False, TOPO + "; alto supuesto"),
    # --- Shore Road y 3.a Avenida: casas que dieron paso a los pisos de 2004-2024
    ("n", [(295, 410), (370, 378), (388, 418), (312, 450)], 3, 10.0, "S2", "casona de tejado verde", "Shore Road", True, F96),
    ("n", [(305, 462), (368, 438), (395, 512), (330, 528)], 3, 10.0, "A7", "casona de teja roja", "Shore Road", True, F96),
    ("n", [(505, 335), (570, 362), (552, 405), (490, 378)], 3, 9.0, "A5", "casa de tejado verde", "3 Avenue", True, F96),
    ("n", [(483, 385), (548, 408), (520, 465), (462, 440)], 3, 9.0, "A5", "casa", "3 Avenue", True, F96),
    # --- 4.a Avenida: solares de 1985-1987, lo que se ve en 1951
    ("q", [(505, 550), (632, 620), (598, 682), (472, 612)], 3, 10.0, "C0", "casa", "4 Avenue", False, "foto de 1951"),
    ("q", [(615, 375), (695, 262), (780, 310), (715, 425)], 3, 10.0, "C0", "casa", "4 Avenue", False, "foto de 1951"),
    (hoja(-302, 670), [(60, 120), (110, 95), (130, 135), (80, 162)], 2, 8.5, "A5", "casa", "95 Street", True, F96),
    (hoja(232, 682), [(105, 155), (190, 175), (180, 215), (95, 195)], 1, 4.5, "K1", "local", "", True, F96),
    (hoja(746, 177), [(110, 130), (130, 100), (215, 140), (195, 175)], 2, 9.0, "W2", "Poly Prep, cuerpo de tejado blanco", "", False, F96),
]

# Entidades del catastro (índice en edificios.geojson) con año <= 1980 o sin año que NO estaban en 1980
FUERA = {
    2442, 2437, 2439, 2416, 2428, 2419, 2410, 2438, 2455, 2426, 2456, 2413, 2461, 2435,   # viviendas nuevas del fuerte
    2429, 2458,                                                                            # sin año, sobre las torres
    2452, 2443, 2425,                                                                      # restos sueltos de la torre este
    2424, 2446,                # contornos de hoy más grandes que lo que había: se digitalizan de la foto de 1996
}
# Posteriores a 1980 cuya huella ya tenía un edificio en 1996 (o es claramente anterior): se conservan como antecesor
ANTECESOR = {2750: 8.5, 967: 8.5, 938: 8.5, 2028: 8.5, 2678: 8.0, 2679: 8.0, 2666: 8.5, 1101: 9.0, 1078: 9.0, 1210: 9.0, 1207: 9.0,
             2040: 8.0, 1245: 8.5, 2577: 8.0, 2601: 8.0, 2570: 8.0, 93: 4.0, 150: 4.0, 123: 4.0, 68: 4.0, 3110: 9.0, 3132: 9.0,
             1098: 11.0, 2138: 5.0, 1894: 7.0, 1857: 4.0, 1157: 13.0}
DIG += [
    ("fz", [(735, 925), (797, 832), (848, 868), (860, 855), (993, 955), (925, 1030), (800, 940), (772, 955)], 2, 5.5, "Y4",
     "edificio militar de tejado oscuro", "", True, F96 + " y " + TOPO),
    ("fz", [(240, 1125), (355, 990), (345, 975), (420, 912), (500, 978), (455, 1003), (440, 990), (395, 1040), (500, 1130),
            (420, 1208), (340, 1135), (300, 1167)], 2, 7.0, "Y4", "edificio militar en E de tejado claro", "", True, F96 + " y " + TOPO),
]

USOS = {"A": "vivienda unifamiliar", "B": "vivienda bifamiliar", "C": "pisos sin ascensor", "D": "pisos con ascensor", "E": "almacén",
        "F": "industria", "G": "garaje o taller", "H": "hotel", "I": "sanidad", "J": "teatro", "K": "comercio", "M": "templo",
        "N": "residencia", "O": "oficinas", "P": "club o local social", "R": "comunidad de propietarios", "S": "vivienda con tienda",
        "V": "solar o anejo", "W": "colegio", "Y": "gobierno o militar", "Z": "varios", "Q": "parque o recreo", "T": "transporte",
        "U": "servicios públicos", "L": "lofts"}


def area_signo(p):
    x, y = p[:, 0], p[:, 1]
    return float(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1))) / 2


def orienta(p, antihorario=True):
    p = np.asarray(p, float)
    if len(p) > 1 and np.allclose(p[0], p[-1]):
        p = p[:-1]
    return p if (area_signo(p) > 0) == antihorario else p[::-1]


class Rejilla:
    """Máscara en metros locales, norte arriba."""

    def __init__(self, paso=0.5, medio=LIM + 40):
        self.p, self.m = paso, medio
        self.n = int(2 * medio / paso)
        self.im = Image.new("L", (self.n, self.n), 0)
        self.d = ImageDraw.Draw(self.im)

    def px(self, x, y):
        return (x + self.m) / self.p, (self.m - y) / self.p

    def poli(self, pts, v=255):
        if len(pts) > 2:
            self.d.polygon([self.px(*q) for q in pts], fill=int(v))

    def circulo(self, x, y, r, v=255):
        a, b = self.px(x, y)
        k = r / self.p
        self.d.ellipse([a - k, b - k, a + k, b + k], fill=int(v))

    def array(self):
        return np.asarray(self.im)


# --------------------------------------------------------------------------------------------------------------- edificios
def edificios():
    pl = {x["bbl"].split(".")[0]: x for x in json.loads((geo.DL / "pluto.json").read_text(encoding="utf-8"))}
    capa = geo.capa("edificios")
    bruto, mayor = [], {}
    for i, (pr, g) in enumerate(capa):
        anio = int(pr.get("construction_year") or 0)
        bbl = pr.get("mappluto_bbl") or pr.get("base_bbl")
        r = pl.get(bbl, {})
        anio = anio or int(r.get("yearbuilt") or 0)
        for poli in geo.anillos(g):
            ext = orienta(poli[0])
            c = ext.mean(0)
            if abs(c[0]) > LIM or abs(c[1]) > LIM or i in FUERA:
                continue
            fuerte = c[0] > -20 and c[1] < 0
            if anio > 1980 and i not in ANTECESOR:
                continue
            a = abs(area_signo(ext))
            mayor[bbl] = max(mayor.get(bbl, (0, -1)), (a, i))
            bruto.append((i, bbl, r, pr, ext, [orienta(h, False) for h in poli[1:]], anio, a, fuerte))
    out = []
    for i, bbl, r, pr, ext, huecos, anio, a, fuerte in bruto:
        alto = float(pr.get("height_roof") or 0) * geo.PIE
        garaje = pr.get("feature_code") == "5110"
        pisos = float(r.get("numfloors") or 0)
        if alto < 2:
            alto = 3.0 if garaje or a < 60 else max(3.2, pisos * 3.1)
        principal = mayor[bbl][1] == i and not garaje and not fuerte
        plantas = int(round(pisos)) if principal and 1 <= pisos and abs(pisos * 3.1 - alto) < 4 else max(1, int(round(alto / 3.1)))
        clase = "G0" if garaje else (r.get("bldgclass") or "")
        seguro, nota = True, ""
        if i in ANTECESOR:
            alto = min(alto, ANTECESOR[i])
            plantas = max(1, int(round(alto / 3.1)))
            seguro, nota = False, f"el catastro da {anio}; huella de hoy usada para el edificio que había (visto en 1996)"
            clase = clase if clase[:1] in ("A", "B", "K", "G") else "A5"
            anio = 0
        elif anio % 10 == 0 or anio in (1925, 1931, 1899, 1901):
            nota = "año aproximado del catastro"
        direccion = "" if fuerte else (r.get("address") or "")
        out.append({"id": f"c{i}", "origen": "catastro", "puntos": ext, "huecos": huecos, "alto": alto, "plantas": plantas,
                    "clase": clase, "anio": anio, "direccion": direccion,
                    "uso": "garaje o anejo" if garaje else ("militar" if fuerte else USOS.get(clase[:1], "")),
                    "seguro": seguro, "nota": nota})
    for n, (rec, pts, plantas, alto, clase, uso, calle, seguro, nota) in enumerate(DIG):
        x0, y0, k = T[rec] if isinstance(rec, str) else rec
        p = np.array([(x0 + u * k, y0 - v * k) for u, v in pts])
        if uso.startswith("torre"):
            p = p + (2.0, -2.0)   # el tejado se ve desplazado hacia el noroeste respecto a la planta
        out.append({"id": f"d{n:03d}", "origen": "digitalizado", "puntos": orienta(p), "huecos": [], "alto": alto, "plantas": plantas,
                    "clase": clase, "anio": 0, "direccion": calle, "uso": uso, "seguro": seguro, "nota": nota})
    return out


def frentes(eds):
    """suelo y calle_frente (lados desde cuyo centro, hacia fuera, se llega a la calzada sin cruzar otro edificio)."""
    via, casas = Rejilla(), Rejilla()
    for _, g in geo.capa("calzada"):
        for poli in geo.anillos(g):
            via.poli(poli[0])
            for h in poli[1:]:
                via.poli(h, 0)
    for n, e in enumerate(eds):
        casas.poli(e["puntos"])
    v, c = via.array(), casas.array()
    ter = geo.Terreno()
    for e in eds:
        p = e["puntos"]
        e["suelo"] = float(np.median(ter(p[:, 0], p[:, 1])))
        lados = []
        for i in range(len(p)):
            a, b = p[i], p[(i + 1) % len(p)]
            d = b - a
            largo = float(np.hypot(*d))
            if largo < 2.0:
                continue
            nx, ny = d[1] / largo, -d[0] / largo
            for s in np.arange(0.8, 24, 0.5):
                q = (a + b) / 2 + np.array([nx, ny]) * s
                u, w = via.px(*q)
                if not (0 <= u < via.n and 0 <= w < via.n):
                    break
                if c[int(w), int(u)]:
                    break
                if v[int(w), int(u)]:
                    lados.append(i)
                    break
        e["calle_frente"] = lados


# ------------------------------------------------------------------------------------------------------------------ árboles
CRECE = {"PLATANUS": .40, "ACER": .28, "GLEDITSIA": .38, "TILIA": .28, "QUERCUS": .38, "GINKGO": .18, "PYRUS": .30, "ULMUS": .40,
         "LIQUIDAMBAR": .30, "ZELKOVA": .35}   # pulgadas de diámetro al año


def medidas(dbh_cm):
    return round(3 + 19 * (1 - math.exp(-dbh_cm / 42)), 1), round(min(18.0, 2.2 + dbh_cm * .15), 1)


def separa(x, y, puestos, bordes):
    """El censo de 1995 pone en el mismo punto todos los árboles de un portal: se reparten a lo largo del bordillo más
    cercano, cada 7 m."""
    ini, fin = bordes
    d = fin - ini
    largo2 = np.maximum((d * d).sum(1), 1e-9)
    t = np.clip(((np.array([x, y]) - ini) * d).sum(1) / largo2, 0, 1)
    i = int(np.argmin((((ini + d * t[:, None]) - (x, y)) ** 2).sum(1)))
    u = d[i] / math.sqrt(largo2[i])
    for k in (0, 1, -1, 2, -2, 3, -3, 4, -4):
        a, b = x + u[0] * 7 * k, y + u[1] * 7 * k
        if all(math.hypot(a - c, b - e) > 4 for c, e in puestos):
            puestos.append((a, b))
            return a, b
    puestos.append((x, y))
    return x, y


def calle():
    out = []
    puestos = []
    bordes = []
    for _, g in geo.capa("calzada"):
        for poli in geo.anillos(g):
            for an in poli:
                bordes.append(an)
    ini = np.vstack([a[:-1] for a in bordes])
    fin = np.vstack([a[1:] for a in bordes])
    bordes = (ini, fin)
    for t in json.loads((geo.DL / "arboles1995.json").read_text(encoding="utf-8")):
        sp = (t.get("spc_latin") or "").strip()
        if t.get("condition") in ("Dead", "Stump", "Planting Space") or not sp or sp.startswith(("PLANTING", "STUMP", "UNKNOWN DEAD")):
            continue
        d95 = float(t.get("diameter") or 0)
        gen = sp.split()[0]
        if gen in ("PYRUS", "ZELKOVA") and d95 <= 9:   # se plantan en masa en los años 80
            continue
        d80 = d95 - 15 * CRECE.get(gen, .28)
        if d80 < 2 or d95 > 60:
            continue
        x, y = geo.de_pies(float(t["x"]), float(t["y"]))
        x, y = separa(float(x), float(y), puestos, bordes)
        if abs(x) > LIM or abs(y) > LIM:
            continue
        dbh = round(d80 * 2.54, 1)
        alto, copa = medidas(dbh)
        esp = "Platanus x acerifolia" if sp == "PLATANUS ACERIFOLIA" else sp.capitalize()
        if sp.startswith("UNKNOWN"):
            esp = "Platanus x acerifolia"
        out.append({"x": float(x), "y": float(y), "especie": esp, "dbh_cm": dbh, "alto_m": alto, "copa_m": copa, "tipo": "calle",
                    "seguro": True})
    return out


# Parque John Paul Jones, primera lectura: posiciones y especies malas. Ya no se usan (manda datos/arboles_parque1980.json), pero siguen en la
# lista, marcadas «retirado», para que colocar.py gaste los mismos números al azar. Copas anotadas a mano sobre la captura de 1980 (píxeles del recorte ampliado y radio),
# en el recorte ya llevado al terreno con una afín de tres puntos (monumento, pórtico del puente y rampa).
CAP = [(265, 480, 30), (330, 540, 15), (285, 580, 32), (390, 560, 42), (425, 670, 50), (385, 795, 48), (265, 800, 14), (130, 570, 35),
       (90, 520, 20), (340, 495, 10), (420, 260, 40), (460, 320, 45), (430, 380, 40), (540, 430, 50), (590, 500, 55), (560, 560, 40),
       (600, 550, 40), (480, 250, 30), (390, 300, 30), (500, 180, 30), (560, 200, 35), (620, 300, 40), (690, 370, 40), (640, 340, 35),
       (680, 420, 30), (580, 130, 20), (540, 240, 25), (705, 480, 20), (665, 520, 18), (730, 545, 16), (765, 625, 30), (785, 675, 25),
       (645, 690, 18), (735, 710, 20), (690, 760, 18), (760, 800, 14), (520, 785, 8), (560, 890, 8), (800, 200, 30), (870, 240, 35),
       (930, 280, 30), (990, 300, 30), (1060, 250, 25), (1130, 300, 30), (1190, 380, 30), (1080, 465, 35), (1050, 510, 30),
       (1190, 540, 45), (1220, 590, 35), (1095, 660, 40), (1130, 720, 35), (1050, 765, 20), (1265, 780, 15), (1140, 840, 10),
       (1320, 650, 45), (1360, 560, 40), (1340, 450, 35), (1270, 420, 30), (1240, 330, 30), (900, 170, 30), (1000, 180, 25),
       (760, 180, 25), (720, 240, 25), (75, 500, 25)]
JPJ = [(-95, 40), (-72, 88), (-45, 108), (42, 78), (122, 22), (132, 4), (96, -24), (10, -52), (-75, -95), (-102, -60), (-98, -10)]


def parque_jpj(ya):
    out = []
    for n, (u, v, r) in enumerate(CAP):
        # el warp usado al anotar está en píxeles de 1400 px = 240 m desde (-130, 100)
        x, y = -130 + u * 240 / 1400, 100 - v * 240 / 1400
        if any(math.hypot(x - t["x"], y - t["y"]) < 3.5 for t in ya):
            continue
        copa = round(max(2.5, 2 * r * 240 / 1400 * .85), 1)
        dbh = round(min(80, max(8, (copa - 2.2) / .15)), 1)
        esp = ("Platanus x acerifolia", "Quercus palustris", "Acer platanoides", "Tilia cordata")[(n * 7) % 4]
        out.append({"x": x, "y": y, "especie": esp, "dbh_cm": dbh, "alto_m": medidas(dbh)[0], "copa_m": copa, "tipo": "parque",
                    "seguro": False})
    return out


SIN_ARBOLES = [   # pistas, diamantes, praderas y obras de paso
    [(-175, -135), (-140, -100), (-100, -92), (130, -28), (330, 75), (330, 20), (140, -75), (-40, -160), (-150, -200)],   # puente
    [(-280, 145), (-232, 205), (-200, 180), (-250, 118)],                                  # tenis de Shore Road
    [(442, -385), (690, -420), (680, -520), (435, -475)],                                  # campo del fuerte
    [(655, 165), (765, 165), (765, -10), (640, 0)],                                        # pista de atletismo
    [(215, 130), (260, 250), (330, 330), (360, 300), (290, 170), (235, 105)],              # canchas bajo el lazo
    [(-168, 186), (-148, 218), (-55, 160), (-35, 138), (-72, 78), (-88, 80), (-155, 140)],  # manzana que en 1980 era solar
]
CIRCULOS = [(-500, 548, 38), (-437, 424, 42), (-400, 330, 18)]                             # diamantes del parque de Shore Road


def detectados(eds, ya):
    """Copas oscuras en la foto de 1996 fuera de edificios, calzada, aparcamientos y campos."""
    P = 0.5
    m = LIM
    n = int(2 * m / P)
    img = np.array(geo.Foto("foto1996").recorte(-m, -m, m, m, n).convert("RGB"), np.float32)
    R, G, B = img[..., 0], img[..., 1], img[..., 2]
    L = .3 * R + .59 * G + .11 * B
    med = ndimage.uniform_filter(L, 7)
    rugoso = np.sqrt(np.maximum(ndimage.uniform_filter(L * L, 7) - med * med, 0))
    verde = (L < 96) & (G >= R + 3)                       # copa en hoja
    desnudo = (L < 112) & (rugoso > 13) & (G >= R - 8)    # ramaje sin hoja (parte del vuelo de primavera)
    libre = Rejilla(P, m)
    for nombre in ("calzada", "aparcamientos"):
        for _, g in geo.capa(nombre):
            for poli in geo.anillos(g):
                libre.poli(poli[0])
    for _, g in geo.capa("estructuras_via"):
        for poli in geo.anillos(g):
            libre.poli(poli[0])
    for e in eds:
        libre.poli(e["puntos"])
    for p in SIN_ARBOLES + [JPJ]:
        libre.poli(p)
    for c in CIRCULOS:
        libre.circulo(*c)
    osm = json.loads((geo.DL / "osm.json").read_text(encoding="utf-8"))
    for v in osm["vias"]:                                   # hay tramos de calle y autopista que faltan en calzada
        ancho = {"motorway": 14, "motorway_link": 9, "primary": 11, "secondary": 9, "tertiary": 9, "residential": 7}.get(v["tags"].get("highway"))
        if ancho:
            ll = np.array([osm["nodos"][i] for i in v["nodos"] if i in osm["nodos"]])
            if len(ll) > 1:
                x, y = geo.a_local(ll[:, 0], ll[:, 1])
                libre.d.line([libre.px(a, b) for a, b in zip(x, y)], fill=255, width=int(ancho / P), joint="curve")
    ocupado = ndimage.binary_dilation(libre.array() > 0, iterations=4)
    ter = geo.Terreno()
    xs = -m + (np.arange(n) + .5) * P
    X, Y = np.meshgrid(xs, -xs)
    z = ter(X.ravel(), Y.ravel()).reshape(n, n)
    orilla = ndimage.binary_dilation(z < 0.6, iterations=14)        # escollera y paseo, sin árboles
    mask = (verde | desnudo) & ~ocupado & ~orilla
    mask = ndimage.binary_opening(mask, iterations=1)
    mask = ndimage.binary_closing(mask, iterations=2) & ~ocupado
    dist = ndimage.distance_transform_edt(mask) * P
    suave = ndimage.gaussian_filter(dist, 1.5) + ndimage.gaussian_filter(np.where(mask, 130 - L, 0), 3) / 90
    picos = np.argwhere((suave == ndimage.maximum_filter(suave, 9)) & (dist >= 1.4))
    picos = picos[np.argsort(-dist[picos[:, 0], picos[:, 1]])]
    puestos = [(t["x"], t["y"], t["copa_m"] / 2) for t in ya]
    celdas = {}
    for x, y, r in puestos:
        celdas.setdefault((int(x // 12), int(y // 12)), []).append((x, y, r))
    out = []
    parques = json.loads((geo.DL / "catastro" / "arboles_parques.geojson").read_text(encoding="utf-8"))["features"]
    pts, gen = [], []
    for f in parques:
        g = f["properties"].get("genusspecies") or ""
        if g.startswith("Unknown") or not g:
            continue
        lon, lat = map(float, f["geometry"]["coordinates"]) if isinstance(f["geometry"], dict) else map(float, f["properties"]["geometry"][7:-1].split())
        x, y = geo.a_local(lon, lat)
        pts.append((float(x), float(y)))
        gen.append(g.split(" - ")[0])
    pts = np.array(pts)
    azar = np.random.default_rng(1980)
    casas = Rejilla(P, m)
    for e in eds:
        casas.poli(e["puntos"])
    casas = casas.array()[:n, :n] > 0
    lejos = ndimage.distance_transform_edt(~casas) * P        # metros hasta el edificio más cercano
    manzana = ndimage.uniform_filter(casas.astype(np.float32), 121)   # fracción edificada en 60 m
    for f, c in picos:
        x, y = float(xs[c]), float(-xs[f])
        if abs(x) > LIM or abs(y) > LIM:
            continue
        r = float(np.clip(dist[f, c] + 1.0, 2.0, 5.5))
        if lejos[f, c] < 2.5:
            continue
        r = min(r, float(lejos[f, c]) + 0.5)
        cx, cy = int(x // 12), int(y // 12)
        if any((x - a) ** 2 + (y - b) ** 2 < (.85 * (r + s)) ** 2
               for i in (-1, 0, 1) for j in (-1, 0, 1) for a, b, s in celdas.get((cx + i, cy + j), [])):
            continue
        celdas.setdefault((cx, cy), []).append((x, y, r))
        fuerte = x > -20 and y < -20
        ladera = (x < -240 or (x > 300 and y > 0 and dist[f, c] > 2.5)) and manzana[f, c] < .12
        d2 = np.hypot(*(pts - (x, y)).T)
        i = int(d2.argmin())
        if d2[i] < 8:
            esp = gen[i]
        else:
            lista = (["Robinia pseudoacacia", "Prunus serotina", "Ailanthus altissima", "Acer platanoides", "Quercus rubra"] if ladera
                     else ["Platanus x acerifolia", "Acer platanoides", "Quercus palustris", "Tilia cordata"])
            esp = lista[int(azar.integers(len(lista)))]
        patio = not fuerte and not ladera and manzana[f, c] >= .2
        copa = round(2 * r * (.85 if not patio else .8), 1)   # dieciséis años menos que en la foto
        dbh = round(float(np.clip((copa - 2.2) / .15, 8, 70)), 1)
        out.append({"x": x, "y": y, "especie": esp, "dbh_cm": dbh, "alto_m": medidas(dbh)[0], "copa_m": copa,
                    "tipo": "patio" if patio else ("ladera" if ladera else "parque"), "seguro": False})
    return out


# ------------------------------------------------------------------------------------------------------------------ cambios
def c(ident, que, accion, puntos, fuente, seguro):
    return {"id": ident, "que": que, "accion": accion, "puntos": puntos, "fuente": fuente, "seguro": seguro}


CAMBIOS = [
    c("solar_shore_road", "Manzana entre Shore Road, 101 Street y 4 Avenue (hoy casas adosadas de 1983): solar sin edificar, con hierba (árboles sin fuente: no se colocan)",
      "poner", [[-165, 185], [-148, 213], [-60, 160], [-40, 140], [-78, 85], [-92, 90], [-150, 140]],
      "foto de 1951 y topográfico 1981 (solar en blanco)", False),
    c("macizo_jpj", "Macizo de flores redondo del parque John Paul Jones", "quitar (césped)", [[25.6, 2.4]], "captura de 1980: no está", True),
    c("mastil_jpj", "Mástil inaugurado el 27-10-1980 en el parque John Paul Jones; emplazamiento exacto sin fuente", "poner",
      [[-16.6, 54.3]], "encargo; se propone junto al monumento", False),
    c("campo_fuerte", "Viviendas sobre el campo deportivo del fuerte (hoy): pradera abierta", "quitar viviendas y sus viales",
      [[442, -385], [690, -420], [680, -520], [435, -475]], "foto de 1996 y topográfico 1981", True),
    c("diamante_fuerte_1", "Diamante de béisbol de tierra", "poner", [[484, -397]], "foto de 1996 (en 1980 sin fuente directa)", False),
    c("diamante_fuerte_2", "Diamante de béisbol de tierra", "poner", [[716, -430]], "foto de 1996", False),
    c("diamante_fuerte_3", "Diamante de béisbol de tierra", "poner", [[590, -490]], "foto de 1996", False),
    c("barracones_fuerte", "Cuatro barracones en hilera donde en 1996 hay aparcamiento", "quitar aparcamiento",
      [[403, -181], [480, -181], [480, -235], [403, -235]], "topográfico 1981", False),
    c("viviendas_orilla", "Viviendas en hilera de la orilla sur del fuerte (hoy sustituidas)", "poner patios, senderos y aparcamientos como en 1996",
      [[380, -500], [760, -500], [760, -625], [380, -625]], "foto de 1996 y topográfico 1981", True),
    c("piscina_club", "Piscina del club de oficiales", "poner", [[113, -270]], "foto de 1996 y topográfico 1981", True),
    c("piscina_fuerte", "Segunda piscina del fuerte (vaso grande y pequeño)", "poner", [[322, -270]], "foto de 1996 y topográfico 1981", True),
    c("pistas_tenis_fuerte", "Dos pistas de tenis de tierra roja", "poner", [[87, -386]], "foto de 1996; existencia en 1980 sin fuente", False),
    c("pistas_shore", "Pistas de tenis junto a Shore Road", "conservar", [[-255, 165]], "foto de 1996", False),
    c("control_fuerte", "Barreras, garitas blindadas y bolardos de seguridad actuales en las puertas del fuerte", "quitar",
      [[225, -90]], "son posteriores a 2001", True),
    c("carril_hov", "Rampa central de autobuses y HOV y barrera móvil (obra de 2017) en el acceso y el tablero", "quitar",
      [[150, -20], [330, 80], [520, 260]], "encargo (obra de 2017)", True),
    c("nave_fuerte", "El barracón blanco alargado (edificio d014 aprox.) pisa la calzada de hoy: el vial actual es posterior",
      "quitar ese tramo de calzada", [[329, -219]], "foto de 1996 y topográfico 1981", False),
    c("carriles_bici", "Carriles bici pintados, orejas de acera y señalización peatonal moderna", "quitar", [], "posteriores a 1980", True),
    c("solares_4a_avenida", "Edificios de 1983-1993 cuyo estado en 1980 no consta: quedan como solar", "no poner",
      [[-14, 301], [36, 108], [-82, 536], [-255, 469], [-305, 591]], "catastro (año de obra) y foto de 1951", False),
    c("solares_2003", "Solares de la 97 Street y Fort Hamilton Parkway (obras de 2002-2003), vacíos en 1996; en 1951 había casas",
      "no poner", [[252, 342], [275, 301], [73, 325]], "foto de 1996", False),
]


# -------------------------------------------------------------------------------------------------------------------- salida
def red(o):
    if isinstance(o, np.ndarray):
        return [red(v) for v in o]
    if isinstance(o, (list, tuple)):
        return [red(v) for v in o]
    if isinstance(o, dict):
        return {k: red(v) for k, v in o.items()}
    if isinstance(o, (float, np.floating)):
        return round(float(o), 2)
    if isinstance(o, np.integer):
        return int(o)
    return o


def guarda(nombre, dato):
    (DATOS / nombre).write_text(json.dumps(red(dato), ensure_ascii=False, separators=(",", ":")), encoding="utf-8")


def render(eds, arb):
    px = 3600
    im = geo.Foto("foto1996").recorte(-LIM, -LIM, LIM, LIM, px).convert("RGB")
    d = ImageDraw.Draw(im)
    k = px / (2 * LIM)
    P = lambda x, y: ((x + LIM) * k, (LIM - y) * k)
    for t in arb:
        a, b = P(t["x"], t["y"])
        r = t["copa_m"] / 2 * k
        col = {"calle": (0, 255, 0), "parque": (255, 255, 0), "ladera": (255, 140, 0), "patio": (255, 0, 255)}[t["tipo"]]
        d.ellipse([a - r, b - r, a + r, b + r], outline=col)
    for e in eds:
        col = (255, 40, 40) if e["origen"] == "digitalizado" else (0, 255, 255)
        d.line([P(*q) for q in list(e["puntos"]) + [e["puntos"][0]]], fill=col, width=2)
        for i in e["calle_frente"]:
            p = e["puntos"]
            d.line([P(*p[i]), P(*p[(i + 1) % len(p)])], fill=(255, 255, 255), width=1)
    im.save(geo.RAIZ / "renders" / "plano1980.jpg", quality=88)


def main():
    eds = edificios()
    frentes(eds)
    arb = calle()
    arb += parque_jpj(arb)
    arb += detectados(eds, arb)
    arb = arboles_parque.poner(arb)      # el parque, árbol a árbol como en la foto de 1980; los de CAP y los demás de esa zona quedan «retirado»
    guarda("edificios1980.json", eds)
    guarda("arboles1980.json", arb)
    guarda("cambios1980.json", CAMBIOS)
    tipos = {}
    arb = [t for t in arb if not t.get("retirado")]
    for t in arb:
        tipos[t["tipo"]] = tipos.get(t["tipo"], 0) + 1
    print(len(eds), "edificios,", sum(e["origen"] == "digitalizado" for e in eds), "digitalizados;", len(arb), "árboles", tipos)
    if "sinrender" not in sys.argv:
        render(eds, arb)


if __name__ == "__main__":
    main()
