"""Datos que necesita el juego además de las piezas: suelo, calles, carriles, mapa cenital, texturas de agua y nubes y sol.

Uso: python tools/preparar_datos.py     (lo llama solo tools/importar_unreal.py)
Deja todo en datos/unreal/ y copia lo que lee el juego a unreal/Content/Datos/.
"""
import datetime as dt
import json
import math
import re
import shutil
import struct
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(__import__("pathlib").Path(__file__).parent))
import geo

SALIDA = geo.RAIZ / "datos" / "unreal"
CONTENIDO = geo.RAIZ / "unreal" / "Content" / "Datos"
MEDIO_MAPA = 900.0            # el mismo que en VHud.cpp
MOMENTO = dt.datetime(1980, 10, 27, 20, 15, tzinfo=dt.timezone.utc)      # 15:15 hora del este, ya sin horario de verano


def guardar(nombre, dato):
    (SALIDA / nombre).write_text(json.dumps(dato, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")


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
    # convergencia de la cuadrícula UTM (meridiano central -75): el eje y del juego no es exactamente el norte
    gamma = (geo.LON + 75) * math.sin(fi)
    guardar("sol.json", {"azimut": math.degrees(az) % 360, "altura": math.degrees(alt),
                         "azimut_cuadricula": (math.degrees(az) - gamma) % 360, "momento_utc": MOMENTO.isoformat()})
    print(f"sol: azimut {math.degrees(az) % 360:.1f}, altura {math.degrees(alt):.1f}")


# ------------------------------------------------------------------ suelo
def suelo():
    t = geo.Terreno()
    n, medio = 1000, 1000.0
    paso = 2 * medio / n
    x = -medio + (np.arange(n) + 0.5) * paso
    xx, yy = np.meshgrid(x, x[::-1])
    a = t(xx.ravel(), yy.ravel()).astype("<f4")
    (SALIDA / "suelo.bin").write_bytes(struct.pack("<if", n, medio) + a.tobytes())
    return t


def cesped():
    """Cota fina (cm) y densidad de césped cada 0,5 m para las matas de cerca (VHierba.cpp)."""
    origen = geo.RAIZ / "salida" / "suelo" / "_trabajo" / "trabajo.npz"
    destino = CONTENIDO / "cesped.bin"
    if destino.exists() and destino.stat().st_mtime > max(origen.stat().st_mtime, __import__("pathlib").Path(__file__).stat().st_mtime):
        return
    d = np.load(origen)
    s, tipo = d["S"], d["tipo"]
    m = s.shape[0]
    verde = (tipo == 4).astype(np.float32).reshape(m, 2, m, 2).mean((1, 3))
    # calvas y zonas pisadas
    calvas = np.kron(ruido(380, 1.3, 5, 2, 150), np.ones((8, 8)))[:m, :m]
    verde *= np.clip(1.6 - calvas * 1.1, 0.25, 1)
    cota = np.clip(np.round((s + 0.15) * 100), 0, 65535).astype("<u2")          # el césped va 15 cm por encima de la calzada
    destino.write_bytes(struct.pack("<if", m, 760.0) + cota.tobytes() + (verde * 255).astype(np.uint8).tobytes())
    print(f"césped: {m} x {m}, {verde.mean() * 1520 ** 2 / 1e4:.1f} ha")


# ------------------------------------------------------------------ calles
TIPOS = {"ST": "Street", "AVE": "Avenue", "RD": "Road", "PL": "Place", "DR": "Drive", "BLVD": "Boulevard", "LN": "Lane",
         "CT": "Court", "CIR": "Circle", "TER": "Terrace", "PKWY": "Parkway", "EXPY": "Expressway", "WALK": "Walk",
         "LOOP": "Loop", "BRG": "Bridge"}


def nombre_calle(n):
    n = " ".join((n or "").split())
    if not n or re.search(r"ALLEY|DRIVEWAY|PEDESTRIAN|FERRY|OPAS|GREENWAY|PATH", n):
        return None
    if n.startswith("VERRAZZANO"):
        return "Puente Verrazano-Narrows"
    for carretera, nombre in (("BELT P", "Belt Parkway"), ("GOWANUS", "Gowanus Expressway")):
        if n.startswith(carretera):
            return nombre
    m = re.fullmatch(r"(\d+) (ST|AVE)", n)
    if m:
        return f"Calle {m[1]}" if m[2] == "ST" else f"{m[1]}.ª Avenida"
    partes = [TIPOS.get(p, p.capitalize()) for p in n.split()]
    return " ".join(partes).replace("Mc Arthur", "McArthur")


ZONAS = {"John Paul Jones Park": "Parque John Paul Jones", "Fort Hamilton Memorial Park": "Parque conmemorativo de Fort Hamilton",
         "Shore Park and Parkway": "Shore Park", "Belt Parkway/Shore Parkway": "Belt Parkway",
         "John J Carty Park": "Parque John J. Carty", "Dyker Beach Park": "Dyker Beach Park"}


def plano(a):
    return [round(float(v), 1) for v in np.asarray(a).ravel()]


def linea_puente():
    """Eje del puente: por el centro de la torre de Brooklyn y el estribo, prolongado hasta Staten Island."""
    a, b = np.array([-366.0, -269.0]), np.array([2.0, -104.0])
    d = (b - a) / np.linalg.norm(b - a)
    return [b + d * 120, a - d * 2150]


def calles():
    tramos, zonas = [], []
    for pr, g in geo.capa("ejes"):
        n = nombre_calle(pr.get("full_street_name"))
        if n:
            tramos += [{"n": n, "p": plano(l)} for l in geo.lineas(g)]
    for pr, g in geo.capa("parques"):
        n = ZONAS.get(pr["park_name"])
        if n:
            zonas += [{"n": n, "p": plano(p[0])} for p in geo.anillos(g)]
    osm = json.loads((geo.DL / "osm.json").read_text(encoding="utf-8"))
    for v in osm["vias"]:
        if v["tags"].get("military") == "base" and v["tags"].get("name") == "Fort Hamilton":
            lonlat = np.array([osm["nodos"][i] for i in v["nodos"] if i in osm["nodos"]])
            x, y = geo.a_local(lonlat[:, 0], lonlat[:, 1])
            zonas.append({"n": "Fuerte Hamilton", "p": plano(np.column_stack([x, y]))})
    guardar("calles.json", {"tramos": tramos, "zonas": zonas, "puente": plano(linea_puente())})
    print(f"calles: {len(tramos)} tramos, {len(zonas)} zonas")


# ------------------------------------------------------------------ carriles
def trafico():
    import trafico as red                                     # escribe datos/unreal/trafico.json (carriles enlazados y cruces)
    red.construir()


# ------------------------------------------------------------------ mapa cenital
def mapa(t):
    lado = 2048
    esc = lado / (2 * MEDIO_MAPA)

    def px(a):
        return [((x + MEDIO_MAPA) * esc, (MEDIO_MAPA - y) * esc) for x, y in a]

    # fondo: agua donde el terreno no asoma
    x = -MEDIO_MAPA + (np.arange(lado) + 0.5) / esc
    xx, yy = np.meshgrid(x, x[::-1])
    z = t(xx.ravel(), yy.ravel()).reshape(lado, lado)
    base = np.where((z > 0.35)[..., None], np.array([214, 206, 186], np.uint8), np.array([122, 146, 140], np.uint8))
    im = Image.fromarray(base.astype(np.uint8), "RGB")
    g = ImageDraw.Draw(im)

    def poligonos(capa, color, borde=None, vale=lambda pr: True):
        try:
            for pr, geom in geo.capa(capa):
                if vale(pr):
                    for p in geo.anillos(geom):
                        g.polygon(px(p[0]), fill=color, outline=borde)
        except FileNotFoundError:
            print("AVISO falta la capa", capa)

    poligonos("parques", (166, 172, 122))
    poligonos("calzada", (122, 116, 108))
    poligonos("aparcamientos", (168, 160, 148))

    def antes_de_1981(pr):
        for k in ("cnstrct_yr", "construction_year", "cnstrct_year"):
            if pr.get(k):
                return float(pr[k]) <= 1980
        return True

    poligonos("edificios", (150, 108, 90), (92, 64, 52), antes_de_1981)
    a, b = linea_puente()
    g.line(px([a, b]), fill=(70, 66, 62), width=int(36 * esc))
    g.line(px([a, b]), fill=(226, 222, 210), width=int(28 * esc))

    letra = lambda n: ImageFont.truetype("C:/Windows/Fonts/georgiab.ttf", n)

    def rotulo(texto, pos, tam=30, giro=0):
        f = letra(tam)
        c = f.getbbox(texto)
        capa = Image.new("RGBA", (c[2] + 16, c[3] + 16), (0, 0, 0, 0))
        ImageDraw.Draw(capa).text((8, 8), texto, font=f, fill=(30, 24, 18, 255), stroke_width=4, stroke_fill=(245, 240, 226, 255))
        capa = capa.rotate(giro, expand=True, resample=Image.BICUBIC)
        cx, cy = px([pos])[0]
        im.paste(capa, (int(cx - capa.width / 2), int(cy - capa.height / 2)), capa)

    rotulo("Parque John Paul Jones", (5, 20), 26)
    rotulo("Fuerte Hamilton", (330, -240), 34)
    rotulo("Puente Verrazano-Narrows", (-560, -356), 30, 24)
    rotulo("Shore Road", (-330, 300), 28, -62)
    rotulo("4.ª Avenida", (130, 362), 28, 58)
    rotulo("Belt Parkway", (-430, 180), 26, -62)
    rotulo("Fort Hamilton Parkway", (330, 345), 24, 55)
    rotulo("The Narrows", (-620, -80), 44, 0)
    rotulo("N", (-830, 815), 46)
    g.polygon(px([(-830, 872), (-848, 838), (-812, 838)]), fill=(30, 24, 18))
    im.save(SALIDA / "mapa.png")


# ------------------------------------------------------------------ texturas propias
def normal_de_altura(h, fuerza):
    dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * fuerza
    dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * fuerza
    n = np.dstack([-dx, -dy, np.ones_like(h)])
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    return Image.fromarray(((n * 0.5 + 0.5) * 255).astype(np.uint8), "RGB")


def ruido(n, pendiente, semilla, minimo=1, maximo=200, estirar=1.0):
    """Ruido periódico (se repite sin costuras) de espectro f^-pendiente, en 0..1."""
    rng = np.random.default_rng(semilla)
    fx = np.fft.fftfreq(n) * n
    kx, ky = np.meshgrid(fx, fx)
    k = np.hypot(kx * estirar, ky)
    esp = np.where((k >= minimo) & (k <= maximo), np.maximum(k, 1) ** -pendiente, 0)
    h = np.fft.ifft2(esp * np.exp(2j * np.pi * rng.random((n, n)))).real
    return (h - h.min()) / (h.max() - h.min())


def texturas():
    normal_de_altura(ruido(512, 1.7, 7, 3, 90, 1.6), 14).save(SALIDA / "agua_n.png")
    # nubes altas y ligeras: cirros estirados, con huecos grandes
    a = ruido(1024, 2.2, 11, 3, 300, 0.45)
    b = ruido(1024, 1.6, 23, 12, 400, 0.3)
    c = np.clip((a * 0.7 + b * 0.3 - 0.50) * 3.2, 0, 1) ** 1.3
    Image.fromarray((c * 255).astype(np.uint8), "L").save(SALIDA / "nubes.png")
    Image.new("RGB", (4, 4), (255, 255, 255)).save(SALIDA / "blanco.png")
    Image.new("RGB", (4, 4), (128, 128, 255)).save(SALIDA / "plana_n.png")


def main():
    SALIDA.mkdir(parents=True, exist_ok=True)
    CONTENIDO.mkdir(parents=True, exist_ok=True)
    sol()
    trafico()
    cesped()
    fijos = [SALIDA / n for n in ("suelo.bin", "calles.json", "mapa.png", "agua_n.png", "nubes.png", "blanco.png", "plana_n.png")]
    terreno = (geo.RAIZ / "salida/suelo/altura.npz").stat().st_mtime
    if not all(f.exists() and f.stat().st_mtime > max(__import__("os").path.getmtime(__file__), terreno) for f in fijos):
        t = suelo()
        calles()
        mapa(t)
        texturas()
    for n in ("suelo.bin", "calles.json", "trafico.json"):
        shutil.copy(SALIDA / n, CONTENIDO / n)


if __name__ == "__main__":
    main()
