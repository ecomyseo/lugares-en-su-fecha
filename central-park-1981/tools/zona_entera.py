"""Genera web_entero/ (el parque entero en el navegador) a partir de web/zona.json, que manda en todo lo de Bethesda.

    python -X utf8 tools/zona_entera.py
    node D:/dev/motor-web/fabrica/piezas/fabrica.mjs D:/dev/central-park-1981/web_entero
    python -X utf8 tools/zona_entera.py                      (otra vez: pone las cotas de las vistas con alturas.bin)
    python -X utf8 D:/dev/motor-web/fabrica/luz/cielo.py tools/luz_entera_zona.json
    python -X utf8 D:/dev/motor-web/fabrica/luz/hornear.py tools/luz_entera_zona.json

Recortes, rampas, vetos y arreglos de Bethesda se heredan: si web/zona.json cambia, se repite todo.
"""
import json
import math
import shutil
from pathlib import Path

import numpy as np

RAIZ = Path(__file__).resolve().parent.parent
WEB, ENTERO = RAIZ / "web", RAIZ / "web_entero"
# Recortar() de unreal/Source/CentralPark1981/VJuego.cpp: U a lo largo (calles 59 a 85), W a lo ancho
U, W = (0.483282, 0.875465), (0.875465, -0.483282)
LARGO, ANCHO, MARGEN = 1075.0, 465.0, 1.0
SUR = 1100.0          # Grand Army Plaza y Columbus Circle quedan un poco por debajo de la calle 59
# caja de Bethesda en ejes del juego, la que lleva la rejilla fina de luz
BETHESDA = (-30.0, -150.0, 120.0, 12.0)
COTA_BETHESDA = 16.4

# (nombre, título, ojo [x, y], altura sobre el suelo, mira [x, y, altura sobre el suelo], fov horizontal)
VISTAS = [
    ("gapstow", "Gapstow y el Plaza", (-190, -835), 3.0, (-150, -1050, 20), 70),
    ("zoo", "El zoo", (-10, -790), 1.65, (-50, -745, 3), 75),
    ("carrusel", "El Carrusel", (-296, -548), 1.65, (-318, -522, 3), 75),
    ("el_mall", "The Mall", (10.4, -173.2), 1.65, (-45, -330, 4), 75),
    ("bow_bridge", "Bow Bridge y Central Park West", (40, 118), 3.0, (-340, 230, 25), 70),
    ("belvedere", "El castillo del Belvedere", (228, 590), 1.65, (207, 525, 12), 70),
    ("great_lawn", "Great Lawn hacia el sur", (395, 830), 1.65, (205, 526, 14), 70),
    ("obelisco", "El obelisco", (482, 538), 1.65, (499, 566, 11), 70),
    ("sheep_meadow", "Sheep Meadow y las torres de la calle 59", (-255, -270), 1.65, (-420, -700, 30), 70),
    ("tavern", "Tavern on the Green", (-455, -262), 1.65, (-495, -264, 4), 75),
    ("conservatory", "Conservatory Water", (345, -85), 1.65, (380, 40, 3), 75),
    ("ramble", "Una senda del Ramble", (110, 330), 1.65, (135, 375, 1.5), 75),
    ("east_drive", "East Drive", (215, 20), 1.65, (285, 250, 4), 75),
    ("quinta", "La Quinta Avenida", (330, -380), 1.65, (470, -130, 10), 80),
    ("pond", "The Pond y el Plaza", (-225, -880), 1.65, (-193.8, -853.7, 2), 65),
]


def leer(f):
    return json.loads(Path(f).read_text(encoding="utf-8-sig"))


def escribir(f, d):
    Path(f).parent.mkdir(parents=True, exist_ok=True)
    Path(f).write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")


def esquina(a, b):
    return [round(U[0] * a + W[0] * b, 2), round(U[1] * a + W[1] * b, 2)]


class Alturas:
    """web_entero/datos/alturas.bin, si la fábrica ya ha pasado."""

    def __init__(self):
        m = ENTERO / "datos" / "mundo.json"
        self.a = None
        if m.exists():
            d = leer(m)["alturas"]
            (self.x, self.y), (nx, ny), self.paso = d["origen"], d["n"], d["paso"]
            self.a = np.fromfile(ENTERO / "datos" / d["f"], "<f4").reshape(ny, nx)

    def __call__(self, x, y):
        ny, nx = self.a.shape
        i = np.clip(np.rint((np.asarray(x) - self.x) / self.paso).astype(int), 0, nx - 1)
        j = np.clip(np.rint((np.asarray(y) - self.y) / self.paso).astype(int), 0, ny - 1)
        return self.a[j, i]


def vistas(heredadas, alturas):
    salen = []
    for nombre, titulo, pos, alto, mira, fov_h in VISTAS:
        fov = round(2 * math.degrees(math.atan(math.tan(math.radians(fov_h) / 2) * 9 / 16)), 1)
        v = {"nombre": nombre, "titulo": titulo, "pos": list(pos), "altura": alto, "mira": list(mira), "fov": fov, "fov_h": fov_h}
        if alturas.a is not None:
            v["pos"] = [pos[0], pos[1], round(float(alturas(*pos)) + alto, 2)]
            v["mira"] = [mira[0], mira[1], round(float(alturas(mira[0], mira[1])) + mira[2], 2)]
        salen.append(v)
    # la primera de todas sigue siendo la de salida de Bethesda
    return heredadas[:3] + salen + [h for h in heredadas[3:] if h["nombre"] in ("orilla_bow", "02_bethesda")]


def zona():
    z = leer(WEB / "zona.json")
    alturas = Alturas()
    z["nombre"] = "Central Park entero"
    z["radios"] = {"detalle": 3000, "medio": 4000}
    a, b = LARGO - MARGEN, ANCHO - MARGEN
    z["limite"] = [esquina(-SUR, -b), esquina(a, -b), esquina(a, b), esquina(-SUR, b)]
    z["vistas"] = vistas(z["vistas"], alturas)
    f = z["fabrica"]
    f["radios"] = {"*": 99999}
    f["niveles"] = {"suelo/": [90, 240], "arboles/": [22, 75]}
    f["cortes"] = [90, 240]
    f["celdas"] = [360, 360, 360]
    f["celdas_pieza"] = {"edificios/": 600}
    f["radio_min"] = {"90": 1.5, "240": 7}
    f["distancia_max"] = {"mobiliario/banco": 220, "mobiliario/gente": 220, "mobiliario/farola": 420, "mobiliario/barandilla": 320,
                          "vehiculos/": 350, "suelo/suelo_muro": 420, "suelo/suelo_bloque": 280}
    f["tope"] = {"vehiculos/": 2000}
    f["lado_max"] = {"vehiculos/": 512, "mobiliario/": 1024, **{f"suelo/tex/{n}_b.png": 1024 for n in
                     ("cesped", "bosque", "tierra", "roca", "senda", "asfalto", "hormigon")}}
    # a ningún edificio se llega: todos desde su nivel 1 (el 0 de la primera fila no cabía en disco ni en la gráfica)
    f["desde_nivel"] = {"edificios/ed_frente": 1, "edificios/ed_fila": 1, "edificios/ed_mon": 1, "edificios/ed_barrio": 1}
    f["colision"] = {"paso": 0.6, "capas": 2}
    f["alturas"]["medio"] = 1200
    f["alturas"]["paso"] = 2
    f["compresion"] = "high"
    f["instanciar"] = ["arboles/", "vehiculos/"]
    f["suelo"] = f["suelo"] + [p for p in ("arcos/",) if p not in f["suelo"]]
    escribir(ENTERO / "zona.json", z)
    return z, alturas


def copiar():
    ENTERO.mkdir(exist_ok=True)
    for n in ("index.html", "jugar_web.bat"):
        shutil.copy2(WEB / n, ENTERO / n)
    shutil.copytree(WEB / "mandos", ENTERO / "mandos", dirs_exist_ok=True)


def zona_luz(z, alturas):
    """Rejillas en los ejes del parque (luz.json «marco»): (a lo largo, a lo ancho, altura sobre el suelo)."""
    centro = z["centro"]
    s = lambda x, y: x * U[0] + y * U[1]
    t = lambda x, y: -x * U[1] + y * U[0]            # el eje t de «marco» es U girado 90° a la izquierda
    paso = 4.0
    ns, nt = int(2 * LARGO / paso) + 1, int(2 * ANCHO / paso) + 1
    S, T = np.meshgrid(-LARGO + paso * np.arange(ns), -ANCHO + paso * np.arange(nt))
    X, Y = S * U[0] - T * U[1], S * U[1] + T * U[0]
    suelo = alturas(X, Y).astype(np.float64)
    # en Bethesda hay dos pisos: allí el «suelo» de las rejillas es plano, a la cota de la plaza, con 12 m de transición
    x0, y0, x1, y1 = BETHESDA
    fuera = np.hypot(np.maximum.reduce([x0 - X, X - x1, 0 * X]), np.maximum.reduce([y0 - Y, Y - y1, 0 * Y]))
    k = np.clip(fuera / 12.0, 0, 1)
    suelo = suelo * k + COTA_BETHESDA * (1 - k)
    (ENTERO / "datos" / "luz").mkdir(parents=True, exist_ok=True)
    (suelo - centro[2]).astype("<f4").tofile(ENTERO / "datos" / "luz" / "perfil.bin")

    esquinas = [(x, y) for x in (x0, x1) for y in (y0, y1)]
    ss, tt = [s(*p) for p in esquinas], [t(*p) for p in esquinas]
    # la fina, solo lo andable de Bethesda (no toda la caja girada)
    andable = leer(WEB / "zona.json")["limite"]
    sa, ta = [s(*p) for p in andable], [t(*p) for p in andable]
    fina = {"nombre": "cerca", "desde": [math.floor(min(sa)) - 8, math.floor(min(ta)) - 8, 0.0],
            "hasta": [math.ceil(max(sa)) + 8, math.ceil(max(ta)) + 8, 15.0], "paso": [2.5, 2.5, 1.5]}
    media = {"nombre": "media", "desde": [-LARGO, -ANCHO, 1.2], "hasta": [LARGO, ANCHO, 4.7], "paso": [8, 8, 3.5]}
    alta = {"nombre": "alta", "desde": [-LARGO, -ANCHO, 8.0], "hasta": [LARGO, ANCHO, 40.0], "paso": [20, 20, 16]}
    base = leer(Path("D:/dev/motor-web/fabrica/luz/zona.json"))
    cs, cn = U
    d = {
        "nombre": "central_park_entero", "salida": base["salida"], "web": str(ENTERO).replace("\\", "/"), "centro": centro,
        "sol": base["sol"], "exposicion": base["exposicion"], "niebla_densidad": base["niebla_densidad"], "niebla_altura": base["niebla_altura"],
        "foco": base["foco"], "radio_detalle": 90, "radio_arboles": 9000, "radio_obra": 9000, "nivel_obra": 1, "hilos": 3,
        # para saber qué sondas quedan dentro de algo no hacen falta las piezas menudas ni las torres lejanas
        "sin_solido": "suelo_(muro|bloque)|ed_(torres|manzanas|barrio|fila|hito)",
        "piezas": {**base["piezas"], "edificios": "^ed", "sur": "^sur_(?!caballo|luces)"},
        "marco": {"origen": [-centro[0], -centro[1]], "cos": cs, "sen": cn,
                  "perfil": {"f": "luz/perfil.bin", "origen": [-LARGO, -ANCHO], "paso": paso, "n": [ns, nt]}},
        "rejillas": [fina, media, alta],
        "muestras": {"cerca": 112, "media": 48, "alta": 32},
        "vistas": {}, "puntos": {},
    }
    escribir(RAIZ / "tools" / "luz_entera_zona.json", d)
    n = [[int(math.floor((r["hasta"][i] - r["desde"][i]) / r["paso"][i] + 1e-6)) + 1 for i in range(3)] for r in d["rejillas"]]
    print("rejillas:", n, "sondas:", [a * b * c for a, b, c in n])


if __name__ == "__main__":
    copiar()
    z, alturas = zona()
    if alturas.a is None:
        print("web_entero/zona.json escrito; falta pasar la fábrica y repetir para las cotas de las vistas y la luz")
    else:
        zona_luz(z, alturas)
        print("web_entero/zona.json y tools/luz_entera_zona.json escritos")
