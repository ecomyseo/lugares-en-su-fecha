"""Lo que el motor web (D:/dev/motor-web) necesita del parque John Paul Jones, sacado de los datos del proyecto:

    python -X utf8 tools/zona_web.py             -> web/zona.json, web/luz_zona.json, web/mandos/ y web/tex/
    python -X utf8 tools/zona_web.py --probar    -> tras pasar la fábrica: ranuras, texturas, vistas, recorridos y sólidos

Se puede repetir cuando cambien las piezas. Luego:

    node tools/fabrica_web.mjs
    python -X utf8 tools/hornear_web.py
"""
import json
import math
import shutil
import sys
import wave
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).parent))
import geo  # noqa: E402
from suelo_altura import _datos, altura, tipo  # noqa: E402

R = geo.RAIZ
WEB, SALIDA, DAT = R / "web", R / "salida", R / "datos"
CENTRO = [5.0, 5.0, 14.0]
SOL = json.loads((DAT / "unreal/sol.json").read_text(encoding="utf-8"))          # 27/10/1980, 15:15
DESVIO = round(SOL["azimut"] - SOL["azimut_cuadricula"], 2)                      # cuadrícula UTM respecto al norte verdadero
NOMBRES = [str(n) for n in _datos()["nombres"]]


def cota(x, y):
    return float(altura(x, y))


def contorno_parque():
    for prop, g in geo.capa("parques"):
        if prop.get("park_name") == "John Paul Jones Park":
            return geo.anillos(g)[0][0]
    raise SystemExit("No está John Paul Jones Park en parques.geojson")


PARQUE = contorno_parque()


# ---------------------------------------------------------------- por dónde se anda
def limite():
    """El parque, sus sendas y las aceras pegadas a él; las calzadas quedan fuera."""
    P, x0, x1, y0, y1 = 4, -140, 160, -140, 150
    X, Y = np.meshgrid(x0 + (np.arange((x1 - x0) * P) + .5) / P, y0 + (np.arange((y1 - y0) * P) + .5) / P)
    t = tipo(X, Y)
    es = lambda *n: np.isin(t, [NOMBRES.index(k) for k in n])
    m = np.zeros(t.shape, np.uint8)
    cv2.fillPoly(m, [np.round((PARQUE - (x0, y0)) * P).astype(np.int32)], 1)
    cerca = cv2.dilate(m, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (18 * P + 1, 18 * P + 1))) > 0
    m = (((m > 0) | (cerca & es("acera", "senda", "bordillo"))) & ~es("calzada", "agua", "edificio", "aparcamiento")).astype(np.uint8)
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((3 * P, 3 * P), np.uint8))
    cs, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    c = cv2.approxPolyDP(max(cs, key=cv2.contourArea), 2.0, True)[:, 0]
    return [[round(float(a), 2), round(float(b), 2)] for a, b in c / P + (x0, y0)]


# ---------------------------------------------------------------- vistas
def vista(nombre, titulo, ojo, mira, fov_h, ojos=1.65):
    """ojo (x, y) y mira (x, y, altura sobre el suelo de ese punto)."""
    v = 2 * math.degrees(math.atan(math.tan(math.radians(fov_h) / 2) * 9 / 16))
    return {"nombre": nombre, "titulo": titulo, "pos": [ojo[0], ojo[1], round(cota(*ojo) + ojos, 2)],
            "mira": [mira[0], mira[1], round(cota(mira[0], mira[1]) + mira[2], 2)], "fov": round(v, 1), "fov_h": fov_h}


def vistas():
    return [
        vista("parque", "Parque John Paul Jones", (55, 45), (-20, 0, 6), 75),
        vista("canon", "El cañón Rodman", (-30, 58), (-42, 69, 1.5), 70),
        vista("obelisco", "El obelisco de la Dover Patrol", (2, 34), (-16, 52, 8), 78),
        vista("puente", "El puente Verrazano-Narrows entre los árboles", (8, 22), (-370, -264, 75), 75),
        vista("bahia", "Hacia la bahía", (-52, 8), (-400, -20, 6), 66),
        vista("casas", "Las casas al otro lado de la calle 101", (10, 40), (60, 110, 8), 80),
        vista("prado", "El prado y la torre del puente", (12, 46), (-90, -60, 14), 80),
        vista("alto", "El parque desde arriba (como en las fotos desde el puente)", (60, -50), (-20, 40, 3), 68, ojos=32),
    ]


def recorridos():
    """Las sendas de OpenStreetMap que caen dentro del parque."""
    osm = json.loads((geo.DL / "osm.json").read_text(encoding="utf-8"))
    # las vías de OSM cruzan la plazoleta del obelisco por dentro de su verja: ese trozo se quita
    dentro = lambda p: cv2.pointPolygonTest(PARQUE.astype(np.float32), (float(p[0]), float(p[1])), True) > 1.0 and math.dist(p, (-16.55, 52.05)) > 9.5
    tramos = []
    for via in osm["vias"]:
        if via.get("tags", via.get("etiquetas", {})).get("highway") not in ("footway", "path", "pedestrian"):
            continue
        q = np.array([osm["nodos"][k] for k in via["nodos"] if k in osm["nodos"]])
        if len(q) < 2:
            continue
        trozo = []
        for p in np.column_stack(geo.a_local(q[:, 0], q[:, 1])):
            if dentro(p):
                trozo.append(p)
                continue
            if len(trozo) > 1:
                tramos.append(trozo)
            trozo = []
        if len(trozo) > 1:
            tramos.append(trozo)
    largo = lambda t: float(sum(np.linalg.norm(b - a) for a, b in zip(t, t[1:])))
    tramos.sort(key=largo, reverse=True)
    return [{"nombre": f"senda {i + 1}", "puntos": [[round(float(a), 2), round(float(b), 2)] for a, b in t],
             "desde": round(cota(*t[0]), 2), "acaba": round(cota(*t[-1]), 2)} for i, t in enumerate(tramos[:8])]


def solidos():
    s = lambda n, desde, centro, radio: {"nombre": n, "desde": [*desde, round(cota(*desde), 2)], "centro": list(centro), "radio": radio}
    return [s("obelisco", (-11.0, 47.0), (-16.55, 52.05), 2.6), s("cañón Rodman", (-40.0, 66.0), (-42.7, 69.7), 1.0),
            s("mástil", (6.0, 39.5), (2.6, 39.5), 0.3), s("peñasco de 1776", (-2.5, 71.4), (-5.6, 71.4), 0.6)]


def zona():
    return {
        "nombre": "Parque John Paul Jones, 1980", "desvio": DESVIO, "centro": CENTRO,
        "radios": {"detalle": 140, "medio": 500},
        "sol": {"azimut": round(SOL["azimut"], 2), "altura": round(SOL["altura"], 2), "azimut_cuadricula": round(SOL["azimut_cuadricula"], 2),
                "momento_utc": "1980-10-27T20:15:00Z"},
        "inicio": [55.0, 45.0, round(cota(55, 45), 2)],
        "limite": limite(),
        "vistas": vistas(),
        "recorridos": recorridos(),
        "solidos": solidos(),
        "fabrica": {
            # la primera entrada que casa manda: los coches y lo menudo, solo cerca; puente, casas, bahía y entorno, enteros como fondo
            "radios": {"vehiculos/": 320, "calle/": 280, "*": 99999},
            "fuera": [],
            # la verja, entera siempre (a lo lejos sus recortes se cierran en negro) y las torres del puente, sin reducir
            "niveles": {"arboles/arbusto": [30, 90], "arboles/": [42, 130], "vehiculos/": [30, 90], "parque/verja": [400], "puente/torre": [900, 2000]},
            "cortes": [140, 900],
            "celdas": [80, 320, 1600],
            "tope_objeto": 9000,
            "alcance_por_radio": 260,
            "instanciar": ["arboles/", "vehiculos/", "parque/banco", "parque/verja", "puente/torre"],
            "suelo": ["suelo/", "parque/plaza_obelisco"],
            "alturas": {"medio": 250, "mallas": ["suelo/", "parque/plaza_obelisco"]},
            "troncos": {"mallas": ["arboles/"], "radio": 0.3, "alto_min": 4},
            # briznas alrededor del jugador, según el mapa de tools/hierba.py (hay que pasarlo antes que la fábrica)
            "matas": ["mata_cerca_a", "mata_cerca_b", "mata_lejos_a", "mata_lejos_b"], "vetos": [], "rampas": [], "recortes": [],
            # fichas solo de la web (las aplica tools/fabrica_web.mjs): césped escaneado y segado; la versión de Unreal no cambia
            "fichas": {
                "suelo_cesped": {"a": "cesped_a_web", "b": "cesped_b_web", "ea": 1.0, "eb": 0.8, "me": 0.34, "Brillo": 0.12,
                                 "hojas": 0.4, "hojarasca": 0.25, "macro": 0.6},
                "cesped_brizna": {"segada": True, "tinte": [0.7, 1.05, 0.75]},
            },
            "texel": {"min": 0.0022, "por_metro": 0.0016, "lado_sin_uso": 256, "normal_suelo": 0.6, "rugosidad": 0.5},
            "rejillas_alfa": {"arboles/tex/lejos": 8},
        },
    }


# ---------------------------------------------------------------- luz
def luz():
    return {
        "nombre": "brooklyn_parque_1980", "salida": SALIDA.as_posix(), "web": WEB.as_posix(), "centro": CENTRO,
        "sol": {"azimut": round(SOL["azimut_cuadricula"], 2), "altura": round(SOL["altura"], 2)},
        "hilos": 3, "exposicion": 1.15,"niebla_densidad": 0.00014, "niebla_altura": 220,
        "foco": [0, 10], "radio_detalle": 80, "radio_arboles": 240, "radio_obra": 230,
        "pieza_arboles": "arboles", "nivel_obra": 0,
        "piezas": {"suelo": "", "parque": "", "arboles": "^(?!hierba|hojarasca)", "edificios": "", "puente": ""},
        "rejillas": [
            {"nombre": "cerca", "desde": [-95, -105, 9], "hasta": [115, 110, 28.5], "paso": [4, 4, 1.75]},
            {"nombre": "zona", "desde": [-300, -300, 1], "hasta": [300, 300, 81], "paso": [15, 15, 8]},
        ],
        "muestras": {"cerca": 80, "zona": 48},
        "vistas": {}, "puntos": {},
    }


# ---------------------------------------------------------------- mapa, nombres y sonido
TONO = {"agua": (122, 146, 150), "calzada": (150, 142, 132), "acera": (206, 198, 180), "bordillo": (190, 182, 166), "cesped": (166, 176, 124),
        "tierra": (186, 170, 134), "hormigon": (204, 200, 188), "aparcamiento": (160, 154, 146), "senda": (232, 224, 204), "mediana": (176, 170, 150),
        "escollera": (140, 136, 128), "edificio": (150, 108, 90), "pista": (200, 176, 140), "paseo": (214, 202, 182)}


def mandos():
    D = WEB / "mandos"
    (D / "sonido").mkdir(parents=True, exist_ok=True)
    x0, y0, x1, y1 = -150.0, -140.0, 160.0, 170.0
    n = 1400
    X, Y = np.meshgrid(x0 + (np.arange(n) + .5) * (x1 - x0) / n, y1 - (np.arange(n) + .5) * (y1 - y0) / n)
    tabla = np.full((256, 3), (214, 206, 186), np.uint8)
    for i, k in enumerate(NOMBRES):
        tabla[i] = TONO.get(k, (214, 206, 186))
    im = Image.fromarray(tabla[tipo(X, Y)], "RGB")
    px = lambda x, y: ((x - x0) * n / (x1 - x0), (y1 - y) * n / (y1 - y0))
    copas = Image.new("RGBA", im.size, (0, 0, 0, 0))
    g = ImageDraw.Draw(copas)
    ar = json.loads((DAT / "arboles1980.json").read_text(encoding="utf-8"))
    for a in ar if isinstance(ar, list) else ar["arboles"]:
        if a.get("retirado") or not (x0 < a["x"] < x1 and y0 < a["y"] < y1):
            continue
        (cx, cy), r = px(a["x"], a["y"]), a["copa_m"] / 2 * n / (x1 - x0)
        g.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(96, 118, 66, 90), outline=(70, 90, 46, 130))
    im.paste(copas, (0, 0), copas)
    im.save(D / "plano.png", optimize=True)

    lado = 300
    bx, by = -150.0, -140.0
    X, Y = np.meshgrid(bx + np.arange(lado) + .5, by + np.arange(lado) + .5)     # fila 0 al sur
    np.isin(tipo(X, Y), [NOMBRES.index("cesped"), NOMBRES.index("tierra")]).astype(np.uint8).tofile(D / "blando.bin")

    calles = json.loads((DAT / "unreal/calles.json").read_text(encoding="utf-8"))
    cerca = lambda p: any(x0 - 30 < p[i] < x1 + 30 and y0 - 30 < p[i + 1] < y1 + 30 for i in range(0, len(p), 2))
    circulo = lambda x, y, r: [round(x + r * f(k * math.pi / 8), 1) if f is math.cos else round(y + r * f(k * math.pi / 8), 1) for k in range(16) for f in (math.cos, math.sin)]
    zonas = [{"n": "Obelisco de la Dover Patrol", "p": circulo(-16.55, 52.05, 9)}, {"n": "Cañón Rodman", "p": circulo(-42.7, 69.7, 8)}]
    zonas += [z for z in calles["zonas"] if cerca(z["p"])]
    datos = {
        "plano": {"f": "mandos/plano.png", "x0": x0, "y0": y0, "x1": x1, "y1": y1},
        "rotulos": [{"n": k, "p": p} for k, p in (("Obelisco", [-16.5, 61]), ("Cañón Rodman", [-52, 76]), ("Mástil", [10, 39]),
                                                  ("Parque John Paul Jones", [6, 6]), ("Calle 101", [52, 72]), ("4.ª Avenida", [-52, 90]),
                                                  ("Fort Hamilton Parkway", [108, -18]), ("Puente Verrazano-Narrows", [-40, -112]))],
        "blando": {"f": "mandos/blando.bin", "origen": [bx, by], "n": lado},
        "fuente": [-300.0, 0.0, 0.5],                                          # el agua que se oye es la de la orilla
        "lugares": {"zonas": zonas, "tramos": [t for t in calles["tramos"] if cerca(t["p"])]},
    }
    (D / "mandos.json").write_text(json.dumps(datos, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    sonidos(D / "sonido")


def sonidos(D):
    """Los .wav del juego con los nombres que pide el motor: las gaviotas van donde él pone pájaros y no hay patos."""
    o = DAT / "sonido"
    for n in ("agua", "viento"):
        shutil.copy(o / f"{n}.wav", D / f"{n}.wav")
    for i in range(1, 6):
        for p in ("duro", "hierba", "hojas"):
            shutil.copy(o / f"paso_{p}_{i}.wav", D / f"paso_{p}_{i}.wav")
    gaviotas = sorted(o.glob("gaviota_*.wav"))
    for i in range(33):
        shutil.copy(gaviotas[i % len(gaviotas)], D / f"pajaro_{i + 1:02d}.wav")

    def leer(f):
        with wave.open(str(f)) as w:
            return w.getparams(), np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32).reshape(-1, w.getnchannels())

    pc, ciudad = leer(o / "ciudad.wav")                      # el motor no tiene canal para el puente: se suma al de la ciudad
    pp, puente = leer(o / "puente.wav")
    if (pc.framerate, pc.sampwidth) != (pp.framerate, pp.sampwidth):
        raise SystemExit("puente.wav y ciudad.wav no tienen la misma frecuencia")
    ciudad = ciudad + 0.7 * np.resize(puente[:, :1], (len(ciudad), 1))      # el puente es mono: a los dos lados
    with wave.open(str(D / "ciudad.wav"), "wb") as w:
        w.setparams(pc)
        w.writeframes(np.clip(ciudad, -32767, 32767).astype(np.int16).tobytes())
    with wave.open(str(D / "pato_01.wav"), "wb") as w:       # silencio: en este parque no hay patos
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(22050)
        w.writeframes(bytes(2205))


def texturas_propias():
    """Lo que index.html cambia sobre los materiales del motor, que trae datos de Central Park."""
    D = WEB / "tex"
    D.mkdir(parents=True, exist_ok=True)
    # densidad de hojas caídas: cuadrado de 1.024 m de src/materiales/suelo.js, norte arriba
    zona_ = cv2.imread(str(DAT / "unreal/zona.png"), cv2.IMREAD_UNCHANGED)[..., 2]      # canal R
    xs = 45 - 512 + np.arange(1024) + .5
    ys = -(50 - 512 + np.arange(1024) + .5)
    mx = ((xs + 768) - .5).astype(np.float32)
    my = ((768 - ys) - .5).astype(np.float32)
    im = cv2.remap(zona_, np.tile(mx, (1024, 1)), np.tile(my[:, None], (1, 1024)), cv2.INTER_LINEAR)
    cv2.imwrite(str(D / "arbolado.png"), im)
    for n in ("valla", "baranda"):
        shutil.copy(SALIDA / "suelo/tex" / f"{n}.png", D / f"{n}.png")


# ---------------------------------------------------------------- comprobación
def probar():
    mundo = json.loads((WEB / "datos/mundo.json").read_text(encoding="utf-8"))
    col = json.loads((WEB / "datos/colision.json").read_text(encoding="utf-8"))
    z = json.loads((WEB / "zona.json").read_text(encoding="utf-8"))
    fallos = []
    usadas = {r for l in mundo["lotes"] for r in l["ranuras"]}
    fallos += [f"ranura sin ficha: {r}" for r in usadas if r not in mundo["materiales"]]
    for r, d in mundo["materiales"].items():
        claves = [d.get(k) for k in ("color", "normal") if isinstance(d.get(k), str)]
        if d["tipo"] == "suelo":
            claves = [f"tex/{d[k]}.png" for k in "ab"]
        if d["tipo"] not in ("agua", "vidrio", "cristal", "hierba", "ventana"):
            fallos += [f"{r}: falta la textura {c}" for c in claves if f"{d['pieza']}/{c}" not in mundo["texturas"]]
    datos = np.fromfile(WEB / "datos/colision.bin", np.int16)
    nx, ny = col["n"]

    def pisos(x, y):
        i, j = int((x - col["origen"][0]) // col["paso"]), int((y - col["origen"][1]) // col["paso"])
        if not (0 <= i < nx and 0 <= j < ny):
            return []
        v = [int(datos[(c * ny + j) * nx + i]) for c in range(col["capas"])]
        return [col["z0"] + k * col["escala"] for k in v if k != col["vacio"]]

    for v in z["vistas"]:
        p = pisos(v["pos"][0], v["pos"][1])
        if v["nombre"] != "alto" and not any(0.8 < v["pos"][2] - h < 2.6 for h in p):
            fallos.append(f"vista {v['nombre']}: el ojo no está sobre un piso andable ({p})")
    for r in z["recorridos"]:
        total = mal = 0
        for a, b in zip(r["puntos"], r["puntos"][1:]):
            for t in np.linspace(0, 1, max(2, int(math.dist(a, b) / 0.5))):
                x, y = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
                total += 1
                mal += not pisos(x, y)
        print(f"{r['nombre']}: {total} puntos, {mal} sin piso")
    for s in z["solidos"]:
        if pisos(*s["centro"]):
            fallos.append(f"se puede pisar dentro de {s['nombre']}: {pisos(*s['centro'])}")
        if not pisos(*s["desde"][:2]):
            fallos.append(f"sin piso delante de {s['nombre']}")
    dif = []
    for r in z["recorridos"]:
        for x, y in r["puntos"]:
            dif += [min((abs(h - cota(x, y)) for h in pisos(x, y)), default=0)]
    print(f"cota de colisión frente a la del suelo, en las sendas: máximo {max(dif):.2f} m")
    print(f"materiales {len(mundo['materiales'])}, texturas {len(mundo['texturas'])}")
    print("FALLOS:", *fallos, sep="\n  ") if fallos else print("sin fallos")


if __name__ == "__main__":
    if "--probar" in sys.argv:
        probar()
        raise SystemExit
    WEB.mkdir(exist_ok=True)
    escribe = lambda n, d: (WEB / n).write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    z = zona()
    escribe("zona.json", z)
    escribe("luz_zona.json", luz())
    mandos()
    texturas_propias()
    print("límite", len(z["limite"]), "puntos | vistas", len(z["vistas"]), "| recorridos", len(z["recorridos"]), "| desvío", z["desvio"])
    for v in z["vistas"]:
        print(" ", v["nombre"], v["pos"], v["fov"])
