"""Datos que necesita el juego además de las piezas: sol, suelo, láminas de agua, césped, nombres, mapa cenital, zona de luz y reflejos de los lagos.

Uso: python -X utf8 tools/preparar_datos.py [--todo]     (lo llama solo tools/importar_unreal.py)
Deja todo en datos/unreal/ y copia lo que lee el juego a unreal/Content/Datos/. Lo que ya está al día no se repite.
"""
import datetime as dt
import json
import math
import re
import shutil
import struct
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).parent))
import geo
import suelo as S

SALIDA = geo.RAIZ / "datos" / "unreal"
CONTENIDO = geo.RAIZ / "unreal" / "Content" / "Datos"
MEDIO_MAPA = 1200.0                       # el mismo que en VHud.cpp (tools/clonar_verrazano.py)
MEDIO = 1300.0                            # suelo, agua, césped, zona y reflejos
MOMENTO = dt.datetime(1981, 10, 24, 19, 15, tzinfo=dt.timezone.utc)      # 15:15 en Nueva York; el horario de verano acabó al día siguiente
ARBOLES = geo.RAIZ / "salida/arboles/arboles.json"
ALTURA = geo.RAIZ / "salida/suelo/altura.npz"
EDIFICIOS = geo.DL / "edificios.geojson"
YO = Path(__file__)


def guardar(nombre, dato):
    (SALIDA / nombre).write_text(json.dumps(dato, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")


def al_dia(destino, *origenes):
    return "--todo" not in sys.argv and destino.exists() and destino.stat().st_mtime > max(f.stat().st_mtime for f in (*origenes, YO) if f.exists())


def centros(n, medio=MEDIO):
    v = (np.arange(n) + 0.5) * 2 * medio / n - medio
    return np.meshgrid(v, -v)


def en_filas(f, x, y, n=400):
    """Aplica f(x, y) por tandas de filas: las rejillas grandes no caben de golpe."""
    return np.vstack([np.asarray(f(x[i:i + n].ravel(), y[i:i + n].ravel()), np.float32).reshape(x[i:i + n].shape) for i in range(0, x.shape[0], n)])


# ------------------------------------------------------------------ sol
def sol():
    """Algoritmo de la NOAA: azimut desde el norte geográfico (horario) y altura, en grados."""
    d = (MOMENTO - dt.datetime(2000, 1, 1, 12, tzinfo=dt.timezone.utc)).total_seconds() / 86400
    t = d / 36525
    l0 = (280.46646 + t * 36000.76983) % 360
    m = math.radians(357.52911 + t * 35999.05029)
    c = (1.914602 - 0.004817 * t) * math.sin(m) + 0.019993 * math.sin(2 * m)
    lam = math.radians(l0 + c - 0.00569 - 0.00478 * math.sin(math.radians(125.04 - 1934.136 * t)))
    eps = math.radians(23.439291 - 0.0130042 * t)
    dec = math.asin(math.sin(eps) * math.sin(lam))
    ra = math.degrees(math.atan2(math.cos(eps) * math.sin(lam), math.cos(lam)))
    gmst = (280.46061837 + 360.98564736629 * d) % 360
    h = math.radians((gmst + geo.LON - ra + 180) % 360 - 180)
    fi = math.radians(geo.LAT)
    alt = math.asin(math.sin(fi) * math.sin(dec) + math.cos(fi) * math.cos(dec) * math.cos(h))
    az = math.atan2(-math.sin(h), math.tan(dec) * math.cos(fi) - math.sin(fi) * math.cos(h))
    gamma = (geo.LON + 75) * math.sin(fi)          # convergencia de la cuadrícula UTM: el eje y del juego no es exactamente el norte
    guardar("sol.json", {"azimut": math.degrees(az) % 360, "altura": math.degrees(alt), "azimut_cuadricula": (math.degrees(az) - gamma) % 360,
                         "momento_utc": MOMENTO.isoformat()})
    print(f"sol: azimut {math.degrees(az) % 360:.1f}, altura {math.degrees(alt):.1f}, cuadrícula {gamma:.2f}")


# ------------------------------------------------------------------ rejillas que lee el juego
def laminas():
    c = json.loads((geo.RAIZ / "datos/cotas.json").read_text(encoding="utf-8"))["agua"]
    return [(v["z"], *v["centro"]) for v in c.values()]


def suelo_y_agua():
    if al_dia(SALIDA / "agua.bin", ALTURA) and al_dia(SALIDA / "suelo.bin", ALTURA):
        return
    n = 1300
    x, y = centros(n)
    z = en_filas(S.altura, x, y)
    (SALIDA / "suelo.bin").write_bytes(struct.pack("<if", n, MEDIO) + z.astype("<f4").tobytes())
    # agua a 1 m: la lámina más cercana manda en cada mancha de agua del plano
    n = 2600
    x, y = centros(n)
    agua = (en_filas(S.tipo, x, y) == S.AGUA).astype(np.uint8)
    k, manchas = cv2.connectedComponents(agua)
    fondo = en_filas(S.altura, x, y)
    lam = np.full((n, n), -1000.0, "<f4")
    for i in range(1, k):
        m = manchas == i
        if m.sum() < 12:
            continue
        cx, cy, zf = float(x[m].mean()), float(y[m].mean()), float(np.median(fondo[m]))
        cota = min(laminas(), key=lambda v: math.hypot(v[1] - cx, v[2] - cy) + 40 * max(0, zf - v[0]))[0]
        if zf < cota:
            lam[m] = cota
    (SALIDA / "agua.bin").write_bytes(struct.pack("<if", n, MEDIO) + lam.tobytes())
    print(f"suelo de {z.min():.1f} a {z.max():.1f} m; agua {float((lam > -999).sum()) / 1e4:.1f} ha en {k - 1} manchas")


def cesped():
    """Cota fina (cm) y densidad de césped de cada metro para las matas de cerca (VHierba.cpp)."""
    destino = CONTENIDO / "cesped.bin"
    if al_dia(destino, ALTURA):
        return
    n = 2600
    x, y = centros(n)
    z, t = en_filas(S.altura, x, y), en_filas(S.tipo, x, y)
    verde = np.where(t == S.CESPED, 0.75, np.where(t == S.PRADERA, 0.95, np.where(t == S.BOSQUE, 0.10, 0.0))).astype(np.float32)
    calvas = cv2.resize(ruido(520, 1.3, 5, 2, 200).astype(np.float32), (n, n), interpolation=cv2.INTER_CUBIC)
    verde *= np.clip(1.6 - calvas * 1.25, 0.12, 1)                       # el césped del parque en 1981: ralo y pisado
    cota = np.clip(np.round(z * 100), 0, 65535).astype("<u2")
    destino.write_bytes(struct.pack("<if", n, MEDIO) + cota.tobytes() + (verde * 255).astype(np.uint8).tobytes())
    print(f"césped: {verde.sum() / 1e4:.1f} ha")


# ------------------------------------------------------------------ nombres
# los de 1981; lo que se bautizó o se construyó después no sale (Strawberry Fields, 1985; los nombres de donantes, etc.)
AVENIDAS = {"5th Avenue": "Quinta Avenida", "Central Park West": "Central Park West", "East Drive": "East Drive", "West Drive": "West Drive", "Center Drive": "Center Drive",
            "Terrace Drive": "Terrace Drive (calle 72)", "72nd Street Transverse": "Terrace Drive (calle 72)", "Central Park Outer Loop": "", "Central Park Driveway": "Center Drive",
            "65th Street Transverse": "Transversal de la calle 65", "79th Street Transverse": "Transversal de la calle 79", "Columbus Circle": "Columbus Circle",
            "Literary Walk": "Literary Walk", "Bow Bridge": "Bow Bridge", "Bethesda Arcade": "Arcada de Bethesda", "Ramble Stone Arch": "Arco de piedra del Ramble",
            "Central Park South": "Central Park South (calle 59)", "East 59th Street": "Calle 59 Este"}
LUGARES = {"Sheep Meadow": "Sheep Meadow", "Conservatory Water": "Conservatory Water", "Cedar Hill": "Cedar Hill", "Bethesda Fountain": "Fuente de Bethesda",
           "Cherry Hill Fountain": "Cherry Hill", "Central Park Zoo": "Zoológico", "Cleopatra's Needle": "La Aguja de Cleopatra", "Hecksher Playground": "Heckscher Playground",
           "Heckscher Ballfields": "Campos de Heckscher", "The Lake": "The Lake", "The Pond": "The Pond", "The Ramble": "The Ramble", "The Mall": "The Mall", "Great Lawn": "Great Lawn",
           "Adventure Playground": "Adventure Playground", "Wollman Rink": "Wollman Rink", "Turtle Pond": "Belvedere Lake"}


def plano(a):
    return [round(float(v), 1) for v in np.asarray(a).ravel()]


def linea_osm(o, via):
    q = np.array([o["nodos"][i] for i in via["nodos"] if i in o["nodos"]], float)
    return np.column_stack(geo.a_local(q[:, 0], q[:, 1])) if len(q) else np.zeros((0, 2))


def calles():
    o = json.loads((geo.DL / "osm.json").read_text(encoding="utf-8"))
    tramos, zonas, hay = [], [], set()
    for v in o["vias"]:
        n = v["tags"].get("name")
        if not n:
            continue
        p = linea_osm(o, v)
        if len(p) < 2 or np.abs(p).max() > 1290:
            continue
        if "highway" in v["tags"]:
            m = re.fullmatch(r"(East|West) (\d+)(st|nd|rd|th) Street", n)
            nombre = AVENIDAS.get(n) or (f"Calle {m[2]} {'Este' if m[1] == 'East' else 'Oeste'}" if m else None)
            if nombre:
                tramos.append({"n": nombre, "p": plano(p)})
        elif n in LUGARES and len(p) > 3:
            zonas.append({"n": LUGARES[n], "p": plano(p)})
            hay.add(n)
    # los lagos, por su contorno en el plano del suelo; lo que el plano no dibuja, a mano con las medidas de datos/cotas.json
    b = (SALIDA / "agua.bin").read_bytes()
    n = struct.unpack("<i", b[:4])[0]
    lam = np.frombuffer(b, "<f4", offset=8).reshape(n, n)
    for nombre, z in (("The Lake", 16.57), ("The Pond", 9.2), ("Belvedere Lake", 30.02), ("Reservoir", 34.87)):
        for q in cv2.findContours((np.abs(lam - z) < 0.01).astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)[0]:
            if cv2.contourArea(q) > 400:
                q = cv2.approxPolyDP(q, 1.5, True)[:, 0].astype(float)
                zonas.append({"n": nombre, "p": plano(np.column_stack([q[:, 0] - MEDIO, MEDIO - q[:, 1]]))})
                hay.add({"Belvedere Lake": "Turtle Pond"}.get(nombre, nombre))
    zonas.append({"n": "Great Lawn", "p": plano([[398 + 92 * math.cos(k / 8 * math.pi) - 60 * math.sin(k / 8 * math.pi), 752 + 60 * math.cos(k / 8 * math.pi) + 150 * math.sin(k / 8 * math.pi)] for k in range(16)])})
    (x0, y0), (x1, y1) = (-75.6, -467.2), (15.1, -210.8)                                 # eje del Mall
    ux, uy = (x1 - x0) / math.hypot(x1 - x0, y1 - y0), (y1 - y0) / math.hypot(x1 - x0, y1 - y0)
    zonas.append({"n": "The Mall", "p": plano([[x0 - uy * 22, y0 + ux * 22], [x1 - uy * 22, y1 + ux * 22], [x1 + uy * 22, y1 - ux * 22], [x0 + uy * 22, y0 - ux * 22]])})
    hay |= {"Great Lawn", "The Mall"}
    # de más pequeña a más grande: la primera que contiene el punto es la que se lee
    def area(p):
        q = np.array(p).reshape(-1, 2)
        return abs(np.dot(q[:, 0], np.roll(q[:, 1], 1)) - np.dot(q[:, 1], np.roll(q[:, 0], 1))) / 2
    zonas.sort(key=lambda e: area(e["p"]))
    esquinas = [S.xy(a, b) for a, b in ((-1075, -465), (-1075, 465), (1075, 465), (1075, -465))]
    zonas.append({"n": "Central Park", "p": plano([[float(p[0]), float(p[1])] for p in esquinas])})
    guardar("calles.json", {"tramos": tramos, "zonas": zonas, "puente": []})
    print(f"nombres: {len(tramos)} tramos, {len(zonas)} zonas; faltan {sorted(set(LUGARES) - hay)}")


# ------------------------------------------------------------------ mapa cenital
TONO = {"agua": (122, 146, 140), "calzada": (150, 142, 132), "acera_hex": (206, 198, 180), "bordillo": (190, 182, 166), "cesped": (166, 172, 122), "tierra": (186, 170, 134),
        "senda": (222, 214, 192), "herradura": (170, 134, 98), "adoquin": (176, 166, 148), "roca": (150, 146, 138), "edificio": (150, 108, 90), "pista": (200, 176, 140),
        "losa": (214, 204, 182), "escalera": (200, 190, 168), "arena": (222, 206, 160), "hormigon": (204, 200, 188), "muro": (120, 112, 100), "bosque": (128, 142, 96),
        "pradera": (178, 184, 124)}


def mapa():
    if al_dia(SALIDA / "mapa.png", ALTURA, EDIFICIOS):
        return
    n = 2048
    esc = n / (2 * MEDIO_MAPA)
    x, y = centros(n, MEDIO_MAPA)
    t = en_filas(S.tipo, x, y).astype(int)
    tabla = np.full((256, 3), (214, 206, 186), np.uint8)
    for i, nombre in enumerate(S.NOMBRES):
        tabla[i] = TONO[nombre]
    im = Image.fromarray(tabla[t], "RGB")
    g = ImageDraw.Draw(im)
    px = lambda a: [((u + MEDIO_MAPA) * esc, (MEDIO_MAPA - v) * esc) for u, v in a]
    for pr, q in geo.capa("calzada"):
        for p in geo.anillos(q):
            if np.abs(p[0]).max() < 2000 and (S.tipo(p[0][:, 0], p[0][:, 1]) == S.FUERA).mean() > 0.5:
                g.polygon(px(p[0]), fill=TONO["calzada"])
    for pr, q in geo.capa("edificios"):
        if int(pr.get("construction_year") or 1920) <= 1981:
            for p in geo.anillos(q):
                g.polygon(px(p[0]), fill=(150, 108, 90), outline=(92, 64, 52))
    a = json.loads(ARBOLES.read_text(encoding="utf-8"))
    copas = Image.new("RGBA", im.size, (0, 0, 0, 0))
    gc = ImageDraw.Draw(copas)
    for e in a:
        (cx, cy), r = px([(e["x"], e["y"])])[0], e["copa_m"] / 2 * esc
        gc.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(96, 118, 66, 90))
    im.paste(copas, (0, 0), copas)

    def rotulo(texto, pos, tam=30, giro=0):
        f = ImageFont.truetype("C:/Windows/Fonts/georgiab.ttf", tam)
        c = f.getbbox(texto)
        capa = Image.new("RGBA", (c[2] + 16, c[3] + 16), (0, 0, 0, 0))
        ImageDraw.Draw(capa).text((8, 8), texto, font=f, fill=(30, 24, 18, 255), stroke_width=4, stroke_fill=(245, 240, 226, 255))
        capa = capa.rotate(giro, expand=True, resample=Image.BICUBIC)
        cx, cy = px([pos])[0]
        im.paste(capa, (int(cx - capa.width / 2), int(cy - capa.height / 2)), capa)

    for texto, pos, tam, giro in (("The Lake", (-60, 250), 34, 0), ("The Pond", (-250, -905), 28, 0), ("Sheep Meadow", (-306, -344), 30, 0), ("Great Lawn", (400, 750), 32, 0),
                                  ("The Ramble", (150, 330), 28, 0), ("The Mall", (-45, -370), 26, 61), ("Conservatory Water", (385, -35), 22, 0), ("Zoológico", (110, -760), 24, 0),
                                  ("Belvedere Lake", (290, 575), 22, 0), ("Central Park West", (-440, 330), 28, 61), ("Quinta Avenida", (480, -150), 28, 61),
                                  ("Calle 59", (-250, -1040), 28, -29), ("Bethesda", (55, -60), 24, 0)):
        rotulo(texto, pos, tam, giro)
    im.save(SALIDA / "mapa.png")
    print("mapa cenital hecho")


# ------------------------------------------------------------------ zona de luz y reflejos
# color medio de la copa el 24 de octubre, en sRGB; lo que no está es verde amarillento
OTONO = {"Acer": (176, 104, 40), "Acer rubrum": (150, 52, 30), "Quercus rubra": (120, 58, 30), "Quercus": (128, 92, 44), "Ulmus": (150, 134, 52), "Ginkgo": (196, 170, 44),
         "Prunus": (150, 96, 44), "Fraxinus": (160, 128, 50), "Platanus": (128, 118, 54), "Pinus": (52, 70, 44), "Robinia": (142, 138, 62), "Liquidambar": (140, 54, 36),
         "Liriodendron": (182, 150, 48), "Salix": (150, 150, 70), "Fagus": (150, 104, 50), "Sassafras": (182, 96, 36), "Gleditsia": (186, 158, 52)}
FACHADA = [(172, 158, 136), (150, 118, 96), (186, 176, 158), (132, 96, 78), (164, 142, 116)]


def color_copa(especie):
    return OTONO.get(especie) or OTONO.get(especie.split()[0]) or (124, 122, 58)


def sombra_cielo(h, opaca):
    """Fracción de cielo visible (con peso del coseno) desde el suelo entre obstáculos de altura h (metros por píxel = 1)."""
    n = h.shape[0]
    suma = np.zeros((n, n), np.float32)
    for k in range(12):
        a = 2 * math.pi * k / 12
        tope = np.zeros((n, n), np.float32)
        for d in (1, 2, 3, 5, 8, 12, 18, 27, 40, 60, 90):
            m = np.float32([[1, 0, -math.cos(a) * d], [0, 1, math.sin(a) * d]])
            np.maximum(tope, cv2.warpAffine(h, m, (n, n), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT) / d, out=tope)
        suma += 1 / (1 + tope * tope)
    return 1 - (1 - suma / 12) * opaca


def zona_y_reflejo():
    if al_dia(SALIDA / "zona.png", ARBOLES, ALTURA, EDIFICIOS) and al_dia(SALIDA / "reflejo.png", ARBOLES, ALTURA, EDIFICIOS):
        return
    n = 2600
    x, y = centros(n)
    cota, tipo = en_filas(S.altura, x, y), en_filas(S.tipo, x, y).astype(int)
    px = lambda p: np.stack([(np.asarray(p, float)[..., 0] + MEDIO) * n / (2 * MEDIO), (MEDIO - np.asarray(p, float)[..., 1]) * n / (2 * MEDIO)], -1)
    rng = np.random.default_rng(24)

    tabla = np.full((256, 3), (120, 110, 90), np.uint8)
    for i, nombre in enumerate(S.NOMBRES):
        tabla[i] = {"cesped": (104, 108, 56), "pradera": (112, 114, 58), "bosque": (96, 78, 48), "tierra": (120, 98, 70), "roca": (112, 108, 100)}.get(nombre, (140, 134, 122))
    color = tabla[tipo].copy()

    alto = np.zeros((n, n), np.float32)
    ed = [(float(pr.get("height_roof") or 0) * 0.3048, p[0], i) for i, (pr, g) in enumerate(geo.capa("edificios"))
          if int(pr.get("construction_year") or 1920) <= 1981 for p in geo.anillos(g)]
    for h, p, i in sorted(ed, key=lambda e: e[0]):
        q = [np.round(px(p) * 16).astype(np.int32)]
        cv2.fillPoly(alto, q, h, cv2.LINE_8, 4)
        cv2.fillPoly(color, q, FACHADA[i % len(FACHADA)], cv2.LINE_8, 4)

    copas, hojas = np.zeros((n, n), np.float32), np.zeros((n, n), np.float32)
    arboles = json.loads(ARBOLES.read_text(encoding="utf-8"))
    for a in sorted(arboles, key=lambda a: a["alto_m"]):
        c, r = px([a["x"], a["y"]]), max(1.5, a["copa_m"] / 2)
        i0, i1, j0, j1 = int(max(0, c[1] - r * 2.6)), int(min(n, c[1] + r * 2.6 + 1)), int(max(0, c[0] - r * 2.6)), int(min(n, c[0] + r * 2.6 + 1))
        if i0 >= i1 or j0 >= j1:
            continue
        yy, xx = np.mgrid[i0:i1, j0:j1].astype(np.float32)
        d = np.hypot(xx + 0.5 - c[0], yy + 0.5 - c[1])
        cupula = np.where(d < r, a["alto_m"] * (0.72 + 0.28 * np.sqrt(np.clip(1 - (d / r) ** 2, 0, 1))), 0)
        mejor = cupula > copas[i0:i1, j0:j1]
        copas[i0:i1, j0:j1][mejor] = cupula[mejor]
        color[i0:i1, j0:j1][mejor] = np.clip(np.array(color_copa(a["especie"])) * rng.uniform(0.82, 1.15), 0, 255)
        dv = np.hypot(xx + 0.5 - c[0] - r * 0.5, yy + 0.5 - c[1] - r * 0.5)                    # el viento del noroeste las arrastra hacia el sureste
        perenne = a["especie"].split()[0] in ("Pinus", "Taxodium", "Tsuga", "Picea")
        hojas[i0:i1, j0:j1] += np.exp(-(dv / (r * 1.15)) ** 2) * (0.1 if perenne else rng.uniform(0.35, 0.85))
    hojas = np.where(alto > 0, 0, 1 - np.exp(-1.1 * hojas))

    # reflejos: color y cota del punto más alto de cada metro
    cima = np.clip(cota + np.maximum(alto, copas), 0, 255)
    cima[tipo == S.AGUA] = np.clip(np.where(copas > 0, cota + copas, cota - 1), 0, 255)[tipo == S.AGUA]
    cv2.imwrite(str(SALIDA / "reflejo.png"), cv2.resize(np.dstack([color[..., ::-1].astype(np.float32), cima]), (2048, 2048), interpolation=cv2.INTER_AREA).round().astype(np.uint8))

    cielo = sombra_cielo(alto, 1.0) * sombra_cielo(copas, 0.55)
    cielo = np.where(alto > 0, cv2.dilate(np.where(alto > 0, 0, cielo).astype(np.float32), np.ones((5, 5), np.uint8)), cielo)
    cielo = cv2.GaussianBlur(cielo.astype(np.float32), (0, 0), 0.8)
    alrededor = cv2.GaussianBlur(cv2.dilate(np.maximum(alto, copas), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (17, 17))), (0, 0), 3)
    # canales R hojas, G cielo visible, B altura de alrededor / 64, A cota / 64 (OpenCV escribe BGRA)
    out = (np.dstack([np.clip(alrededor / 64, 0, 1), cielo, np.clip(hojas, 0, 1), np.clip(cota, 0, 63.7) / 64]) * 255 + 0.5).astype(np.uint8)
    cv2.imwrite(str(SALIDA / "zona.png"), cv2.resize(out, (2048, 2048), interpolation=cv2.INTER_AREA))
    ver = np.hstack([cv2.resize(out[..., k], (600, 600), interpolation=cv2.INTER_AREA) for k in (2, 1, 0, 3)])
    cv2.imwrite(str(geo.RAIZ / "renders/zona.jpg"), np.hstack([cv2.cvtColor(ver, cv2.COLOR_GRAY2BGR), cv2.resize(color[..., ::-1], (600, 600), interpolation=cv2.INTER_AREA)]))
    print(f"zona: hojas {hojas.mean():.2f}, cielo {cielo[alto <= 0].mean():.2f}, árboles {len(arboles)}, edificios {len(ed)}")


def ruido(n, pendiente, semilla, minimo=1, maximo=200, estirar=1.0):
    """Ruido periódico (se repite sin costuras) de espectro f^-pendiente, en 0..1."""
    rng = np.random.default_rng(semilla)
    fx = np.fft.fftfreq(n) * n
    kx, ky = np.meshgrid(fx, fx)
    k = np.hypot(kx * estirar, ky)
    esp = np.where((k >= minimo) & (k <= maximo), np.maximum(k, 1) ** -pendiente, 0)
    h = np.fft.ifft2(esp * np.exp(2j * np.pi * rng.random((n, n)))).real
    return (h - h.min()) / (h.max() - h.min())


def main():
    SALIDA.mkdir(parents=True, exist_ok=True)
    CONTENIDO.mkdir(parents=True, exist_ok=True)
    sol()
    suelo_y_agua()
    cesped()
    calles()
    mapa()
    zona_y_reflejo()
    if not (SALIDA / "trafico.json").exists():
        guardar("trafico.json", {"carriles": [], "cruces": []})
    for n in ("suelo.bin", "agua.bin", "calles.json", "trafico.json"):
        shutil.copy(SALIDA / n, CONTENIDO / n)


if __name__ == "__main__":
    main()
