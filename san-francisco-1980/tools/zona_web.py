"""Lo que el motor web (D:/dev/motor-web) necesita de la calle, sacado de los datos del proyecto:

    python -X utf8 tools/zona_web.py

web/zona.json       centro, sol, límite por el que se anda, vistas y cómo reparte la fábrica
web/luz_zona.json   qué hornear y las rejillas de sondas, en ejes de calle (s, t, altura sobre el suelo)
web/datos/luz/perfil.bin   cota del suelo cada 4 m en (s, t), para esas rejillas
web/mandos/         plano del mapa, nombres de los sitios y sonidos
"""
import json
import math
import shutil
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

sys.path.insert(0, "D:/dev/san-francisco-1980/tools")
import geo  # noqa: E402
from cota import cota  # noqa: E402

R = Path("D:/dev/san-francisco-1980")
WEB, SALIDA = R / "web", R / "salida"
O, US, NT, LARGO = geo.eje_california()
CENTRO_ST = (350.0, 0.0)
CZ = 55.0
AZIMUT, ALTURA = 243.0, 39.0                     # sábado 6 de septiembre de 1980, 16:00 (23:00 UTC)
CONVERGENCIA = (-122.4092 + 123) * math.sin(math.radians(37.792))      # la cuadrícula UTM respecto al norte verdadero


def xy(s, t):
    x, y = geo.de_calle(s, t)
    return float(x), float(y)


def suelo(s, t):
    return float(cota(*geo.de_calle(s, t)))


CX, CY = (round(v, 1) for v in xy(*CENTRO_ST))


# ---------------------------------------------------------------- por dónde se anda
def limite():
    """La calle con el arranque de las que cruzan, el parque, la plaza, la escalinata de la catedral y los patios de los hoteles."""
    P, s0, t0 = 4, -80, -112                      # celdas por metro
    m = np.zeros((230 * P, 830 * P), np.uint8)
    px = lambda q: np.round((np.asarray(q, float) - (s0, t0)) * P).astype(np.int32)
    caja = lambda a, b, c, d: cv2.rectangle(m, tuple(map(int, px((a, b)))), tuple(map(int, px((c, d)))), 1, -1)
    caja(-14, -11.6, 727, 13.6)
    for a, b, c, d in ((-10.5, -42, 10.5, 104), (62.5, 9, 71, 100), (138, -42, 154, 62), (285, -42, 302, 48), (362, 9, 369, 45), (432, -42, 449, 42), (576, -42, 587, 60),
                       (603, -96, 609.5, 0), (708, -42, 726, 42)):
        caja(a, b, c, d)
    ter = json.loads((R / "datos/terrenos.json").read_text(encoding="utf-8"))
    for pieza, poligonos in ter.items():
        if pieza == "mansion":                    # la casa se mira desde la verja
            continue
        for q in poligonos:
            a = np.array(q, float)
            st = np.stack(geo.a_calle(a[:, 0], a[:, 1]), -1)
            if pieza == "catedral":
                st = np.maximum(st, (-62, -200))
            cv2.fillPoly(m, [px(st)], 1)
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((13, 13), np.uint8))        # une los patios con su acera
    cs, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    c = cv2.approxPolyDP(max(cs, key=cv2.contourArea), 1.2, True)[:, 0]
    st = c / P + (s0, t0)
    return [[round(v, 2) for v in xy(*q)] for q in st]


# ---------------------------------------------------------------- vistas
def vista(nombre, titulo, ojo, mira, fov_h):
    """ojo y mira en (s, t, altura sobre el suelo); fov horizontal en 16:9."""
    p = [*xy(*ojo[:2]), suelo(*ojo[:2]) + ojo[2]]
    q = [*xy(*mira[:2]), suelo(*mira[:2]) + mira[2]]
    v = 2 * math.degrees(math.atan(math.tan(math.radians(fov_h) / 2) * 9 / 16))
    return {"nombre": nombre, "titulo": titulo, "pos": [round(x, 2) for x in p], "mira": [round(x, 2) for x in q], "fov": round(v, 1), "fov_h": fov_h}


VISTAS = [
    vista("salida", "California Street desde Huntington Park", (73, 11.6, 1.65), (300, 1, -1.5), 72),
    vista("haer", "Hacia la bahía desde Nob Hill, como en la foto de septiembre de 1981", (222, 5, 2.4), (300, 1, .5), 45),
    vista("mansion", "La casa: la mansión Flood", (101, -9.8, 1.65), (101, 34, 7.0), 72),
    vista("verja", "La verja de bronce", (84, 11.6, 1.65), (95, 14, 1.2), 66),
    vista("parque", "Huntington Park y la Fuente de las Tortugas", (22, 38, 1.65), (34.3, 56, 1.2), 66),
    vista("catedral", "Grace Cathedral desde el parque", (13, 24, 1.65), (-42, 44, 20), 76),
    vista("garita", "La garita de Powell y el garaje del indio", (281, -8.6, 1.65), (330, -9, 3.5), 60),
    vista("fairmont", "El Fairmont y la torre de KSFO", (314, -10.4, 1.65), (268, 26, 24), 76),
    vista("stockton", "Chinatown desde Stockton, como en la foto de mayo de 1983", (452, 11.2, 1.65), (570, 3, 6), 60),
    vista("cruce_grant", "Grant con California, como en la foto de agosto de 1979", (564, -2.5, 1.65), (640, -6, 5.5), 50),
    vista("pagodas", "Las dos pagodas", (590, 3.5, 1.65), (560, 0, 9), 82),
    vista("iglesia", "Old St. Mary's", (579, -7.2, 1.65), (603, 22, 9), 76),
    vista("plaza", "La entrada de la plaza St. Mary's, con el palo de los altavoces", (603, -4, 1.65), (616, -40, 6), 72),
    vista("sun_yat_sen", "Sun Yat-sen, en la plaza", (622, -44, 1.65), (612.9, -53.4, 3.2), 62),
    vista("porter", "La esquina de Grant en agosto de 1979 (Jon Porter)", (570, -3, 2.0), (640, -13, 6), 52),
    {**vista("porter_kearny", "California desde Kearny en 1979 (Jon Porter)", (716, -18, 14), (590, 0, 6), 30), "aire": True},  # La foto de Porter se toma a 14 m sobre la calle.
    vista("welsh_a", "Bajando de Stockton en mayo de 1983 (Tim Welsh)", (448, 8, 1.7), (700, 0, -6), 55),
    vista("welsh_b", "La acera sur en mayo de 1983 (Tim Welsh)", (455, -10.5, 1.7), (700, 2, -6), 55),
    vista("escalera", "La escalera en chaflán de St. Mary's Square", (601, -5.5, 1.65), (616, -18, 2.5), 66),
    vista("reloj_oeste", "El reloj del oeste de Old St. Mary's", (573, 2, 1.65), (598, 22, 18), 50),
    vista("fairmont_entrada", "La explanada del Fairmont en Mason", (152, 10.4, 1.65), (168, 34, 3), 72),
    vista("cenital_plaza", "St. Mary's Square a vista de pájaro", (629, -54, 95), (629, -52, 0), 55),
    vista("cenital_parque", "Huntington Park a vista de pájaro", (34, 54, 95), (34, 56, 0), 55),
    vista("kearny", "Cuesta arriba desde Kearny", (721, 4, 1.65), (600, 0, 6), 60),
]

PASEO = [(66, 10.6), (135, 10.6), (150, 10.6), (280, 10.8), (300, 10.8), (360, 10.8), (436, 10.8), (448, 10.8), (575, 10.8), (588, 10.8), (700, 10.8)]
VUELTA = [(700, -10), (640, -10), (612, -12), (580, -10), (448, -10), (434, -10), (302, -10), (285, -10), (150, -10), (8, -10)]


def recorrido(nombre, puntos):
    return {"nombre": nombre, "puntos": [[round(v, 2) for v in xy(*p)] for p in puntos], "desde": round(suelo(*puntos[0]), 2), "acaba": round(suelo(*puntos[-1]), 2)}


def suelos_de_las_piezas():
    """Mallas por las que se anda: el suelo de la calle y los que hacen el parque, la plaza, los patios y las escalinatas."""
    s = ["suelo/"]
    for f in sorted(SALIDA.glob("*/instancias.json")):
        if f.parent.name in ("suelo", "fondo", "vehiculos", "gente", "carteles", "mobiliario"):
            continue
        for n in json.loads(f.read_text(encoding="utf-8")).get("mallas", {}):
            # sin «losa», «escalera» y «acera», St. Mary's Square y las escaleras del parque eran muros: no se podía entrar
            if not n.startswith("muro") and any(k in n for k in ("suelo", "pavimento", "escalinata", "escalera", "losa", "acera", "solar", "camino", "patio", "jardin", "cesped", "terraza")):
                s.append(f"{f.parent.name}/{n}")
    return s


def zona():
    andar = suelos_de_las_piezas()
    return {
        "nombre": "California Street, 1980", "desvio": round(CONVERGENCIA, 2),
        "centro": [CX, CY, CZ],
        "radios": {"detalle": 520, "medio": 1400},
        "sol": {"azimut": AZIMUT, "altura": ALTURA, "azimut_cuadricula": round(AZIMUT - CONVERGENCIA, 2), "momento_utc": "1980-09-06T23:00:00Z"},
        "inicio": [*(round(v, 2) for v in xy(73, 11.6)), round(suelo(73, 11.6), 2)],
        "limite": limite(),
        "vistas": VISTAS,
        "recorridos": [recorrido("acera norte, de Huntington Park a Kearny", PASEO), recorrido("acera sur, de vuelta", VUELTA)],
        "solidos": [],
        "fabrica": {
            "radios": {"*": 99999},
            "fuera": ["carteles/carteles_grant_antes"],          # la banderola SING CHONG de antes de 1979 cae sobre el museo de cera
            "niveles": {"vegetacion/": [30, 95], "mobiliario/": [28, 80]},
            "cortes": [45, 150],
            "celdas": [72, 288, 1600],
            "tope_objeto": 12000,
            "alcance_por_radio": 260,
            "instanciar": ["vegetacion/", "mobiliario/farola", "mobiliario/parquimetro", "mansion/"],
            "suelo": andar,
            "alturas": {"medio": 700, "mallas": [*andar, "fondo/fondo_suelo"]},
            "troncos": {"mallas": ["vegetacion/"], "radio": .2, "alto_min": 3},
            "vetos": [], "rampas": [], "recortes": [], "matas": ['mata_cerca_a', 'mata_cerca_b', 'mata_lejos_a', 'mata_lejos_b'],
            "texel": {"min": .0022, "por_metro": .0016, "lado_sin_uso": 256, "normal_suelo": .6, "rugosidad": .5},
            "rejillas_alfa": {},
        },
    }


# ---------------------------------------------------------------- luz
def perfil():
    """Cota del suelo cada 4 m, suavizada: sobre ella van las sondas, así que la rejilla baja con la calle."""
    s0, t0, paso, ns, nt = -180.0, -140.0, 4.0, 262, 71
    S, T = np.meshgrid(s0 + np.arange(ns) * paso, t0 + np.arange(nt) * paso)
    x, y = geo.de_calle(np.clip(S, -140, 800), np.clip(T, -104, 108))
    z = np.asarray(cota(x.ravel(), y.ravel()), float).reshape(S.shape)
    z = cv2.GaussianBlur(np.nan_to_num(z, nan=float(np.nanmedian(z))).astype(np.float32), (0, 0), 1.6, borderType=cv2.BORDER_REPLICATE)
    (WEB / "datos/luz").mkdir(parents=True, exist_ok=True)
    (z - CZ).astype("<f4").tofile(WEB / "datos/luz/perfil.bin")
    return {"f": "luz/perfil.bin", "origen": [s0, t0], "paso": paso, "n": [ns, nt]}


def luz():
    ox, oy = xy(0, 0)
    return {
        "nombre": "california_1980", "salida": str(SALIDA).replace("\\", "/"), "web": str(WEB).replace("\\", "/"),
        "centro": [CX, CY, CZ],
        "sol": {"azimut": round(AZIMUT - CONVERGENCIA, 2), "altura": ALTURA},
        "exposicion": 1.0, "niebla_densidad": .00009, "niebla_altura": 260,
        "marco": {"origen": [ox - CX, oy - CY], "cos": float(US[0]), "sen": float(US[1]), "perfil": perfil(),
                  "calle": {"desde": -12, "hasta": 728, "paso": 24, "mitad": 12.6}},   # reflejos de la acera de enfrente en los vidrios
        "foco": [CX, CY], "radio_detalle": 99999, "radio_arboles": 99999, "radio_obra": 99999,
        "pieza_arboles": "vegetacion", "nivel_obra": 1,
        "piezas": {p.parent.name: "" for p in sorted(SALIDA.glob("*/instancias.json")) if p.parent.name not in ("comun", "carteles") and "prueba" not in p.parent.name},
        "rejillas": [
            {"nombre": "cerca", "desde": [-24, -20, .5], "hasta": [732, 20.5, 25], "paso": [3, 1.5, 1.75]},
            {"nombre": "manzanas", "desde": [-150, -108, .8], "hasta": [812, 110, 20.8], "paso": [6.5, 4, 2.5]},
            {"nombre": "ciudad", "desde": [-176, -136, 4], "hasta": [856, 136, 104], "paso": [16, 12, 10]},
        ],
        "muestras": {"cerca": 128, "manzanas": 96, "ciudad": 96},
        "vistas": {}, "puntos": {},
    }


# ---------------------------------------------------------------- mapa, nombres y sonido
def mandos():
    D = WEB / "mandos"
    (D / "sonido").mkdir(parents=True, exist_ok=True)
    im = Image.open(SALIDA / "plano/base.png").convert("RGB")
    ancho = 2600
    im = im.resize((ancho, round(ancho * im.height / im.width)), Image.LANCZOS)
    im.save(D / "plano.jpg", quality=88)
    s0, s1, t1, t0 = -85.0, 765.0, 108.0, -104.0                      # lo que abarca base.png
    x0, y0 = xy(s0, t1)
    n = 860                                                            # dónde se pisa blando, a 1 m, fila 0 al sur
    bx, by = math.floor(CX - n / 2), math.floor(CY - n / 2)
    X, Y = np.meshgrid(bx + np.arange(n) + .5, by + np.arange(n) + .5)
    b = np.zeros((n, n), np.uint8)
    for o in json.loads((R / "datos/objetos.json").read_text(encoding="utf-8")):
        if o["tipo"] in ("cesped", "parterre", "seto") and o.get("poligono"):
            q = np.round((np.array(o["poligono"], float) - (bx, by))).astype(np.int32)
            cv2.fillPoly(b, [q], 1)
    b.tofile(D / "blando.bin")

    tramo = lambda nombre, *st: {"n": nombre, "p": [round(v, 1) for q in st for v in xy(*q)]}
    zona_ = lambda nombre, s0_, t0_, s1_, t1_: {"n": nombre, "p": [round(v, 1) for q in ((s0_, t0_), (s1_, t0_), (s1_, t1_), (s0_, t1_)) for v in xy(*q)]}
    nombres = [("Taylor St", 0), ("Mason St", 146.5), ("Powell St", 293.3), ("Stockton St", 440.6), ("Grant Ave", 581.5), ("Kearny St", 717)]
    tramos = [tramo(f"California St con {n_}", (s - 10, 0), (s + 10, 0)) for n_, s in nombres]
    for (a, sa), (c, sc) in zip(nombres, nombres[1:]):
        tramos.append(tramo(f"California St, entre {a} y {c}", (sa + 11, 0), (sc - 11, 0)))
        tramos.append(tramo(f"California St, entre {a} y {c}", (sa + 11, 10.6), (sc - 11, 10.6)))
        tramos.append(tramo(f"California St, entre {a} y {c}", (sa + 11, -10.2), (sc - 11, -10.2)))
    tramos += [tramo(n_, (s, -100), (s, -14)) for n_, s in nombres] + [tramo(n_, (s, 14), (s, 104)) for n_, s in nombres]
    tramos += [tramo("Cushman St", (66.7, 14), (66.7, 100)), tramo("Joice St", (365.2, 14), (365.2, 60)), tramo("Quincy St", (606.8, -98), (606.8, -12))]
    zonas = [zona_("Huntington Park", 10, 14, 61, 100), zona_("Mansión Flood", 71, 14, 139, 100), zona_("Grace Cathedral", -137, 10, -9, 97),
             zona_("St. Mary's Square", 609, -96, 668, -12), zona_("Old St. Mary's", 586, 13, 632, 66), zona_("Hotel Fairmont", 154, 12, 286, 101),
             zona_("Hotel Mark Hopkins", 154, -95, 220, -11), zona_("Stanford Court", 220, -95, 286, -11)]
    datos = {
        "plano": {"f": "mandos/plano.jpg", "marco": {"origen": [x0, y0], "cos": float(US[0]), "sen": float(US[1]), "ancho_m": s1 - s0, "alto_m": t1 - t0}},
        "rotulos": [{"n": n_, "p": [round(v, 1) for v in xy(s, t)]} for n_, s, t in (
            ("Huntington Park", 36, 78), ("Mansión Flood", 101, 84), ("Fairmont", 215, 60), ("Mark Hopkins", 186, -52), ("Stanford Court", 252, -52), ("Chinatown", 556, 66),
            ("Old St. Mary's", 610, 72), ("St. Mary's Square", 642, -62), ("Taylor", 0, -86), ("Mason", 146.5, 86), ("Powell", 293.3, 86), ("Stockton", 440.6, 86), ("Grant", 581.5, 92),
            ("Kearny", 717, 86))],
        "blando": {"f": "mandos/blando.bin", "origen": [bx, by], "n": n},
        "fuente": [*(round(v, 1) for v in xy(34.25, 56.0)), round(suelo(34.25, 56.0) + 1.5, 1)],
        "lugares": {"zonas": zonas, "tramos": tramos},
    }
    (D / "mandos.json").write_text(json.dumps(datos, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    origen = Path("D:/dev/central-park-1981/web/mandos/sonido")
    for f in origen.iterdir():
        if not (D / "sonido" / f.name).exists():
            shutil.copy(f, D / "sonido" / f.name)


if __name__ == "__main__":
    WEB.mkdir(exist_ok=True)
    escribe = lambda n, d: (WEB / n).write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    z = zona()
    escribe("zona.json", z)
    escribe("luz_zona.json", luz())
    mandos()
    print("centro", z["centro"], "| límite", len(z["limite"]), "puntos | suelos", len(z["fabrica"]["suelo"]), z["fabrica"]["suelo"][:12])
    for v in VISTAS:
        print(" ", v["nombre"], v["pos"], v["fov"])
    r = [[int((h - d) / p + 1e-6) + 1 for d, h, p in zip(q["desde"], q["hasta"], q["paso"])] for q in luz()["rejillas"]]
    print("sondas", r, [int(np.prod(q)) for q in r])
