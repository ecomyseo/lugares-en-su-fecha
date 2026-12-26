"""Mobiliario: python -X utf8 salida/mobiliario/gen.py   (después de vehiculos/gen.py y antes de gente/gen.py).

No hay ninguna fuente fechada que sitúe cada pieza: las posiciones son supuestas (ver NOTAS.md). Cada modelo mira a +x."""
import json
import math
import random
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parents[1]
sys.path[:0] = [str(AQUI.parent / "vehiculos"), str(RAIZ / "blender"), str(RAIZ / "tools")]
from kit import Pieza, Marco  # noqa: E402
from cota import cota  # noqa: E402
import obstaculos as ob  # noqa: E402

rng = random.Random(1015)
PINTA, LETRAS, MALLA = "mobiliario_pintura", "mobiliario_letras", "mobiliario_tela"
ZOO = np.array([(-280, -1190), (130, -1190), (130, -660), (-280, -660)], float)      # el zoo trae sus bancos y papeleras
PARQUE = np.array([(-440, -1420), (-440, -80), (-60, 240), (60, 240), (80, 90), (300, -20), (640, -350), (780, -800), (600, -1150), (250, -1420)], float)
M = Marco((0, 0, 0), (1, 0, 0))


def pt(x, y, z):
    return np.array([x, y, z], float)


def caja(m, x0, x1, y0, y1, z0, z1, color):
    v = lambda i, j, k: pt(x1 if i else x0, y1 if j else y0, z1 if k else z0)
    c = pt((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)
    for s in ([(0, 0, 0), (0, 1, 0), (0, 1, 1), (0, 0, 1)], [(1, 0, 0), (1, 1, 0), (1, 1, 1), (1, 0, 1)], [(0, 0, 0), (1, 0, 0), (1, 0, 1), (0, 0, 1)],
              [(0, 1, 0), (1, 1, 0), (1, 1, 1), (0, 1, 1)], [(0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1)], [(0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0)]):
        Q = np.array([v(*k) for k in s])
        if np.dot(np.cross(Q[1] - Q[0], Q[2] - Q[0]), Q.mean(0) - c) < 0:
            Q = Q[::-1]
        m.cuad([Q], PINTA, color)


def tubo(m, a, b, r, color, n=8, r1=None):
    a, b = np.asarray(a, float), np.asarray(b, float)
    r1 = r if r1 is None else r1
    d = (b - a) / np.linalg.norm(b - a)
    u = np.cross(d, [0, 0, 1] if abs(d[2]) < .9 else [1, 0, 0])
    u /= np.linalg.norm(u)
    v = np.cross(d, u)
    D = [u * math.cos(t) + v * math.sin(t) for t in np.linspace(0, 2 * math.pi, n + 1)]
    for i in range(n):
        m.cuad([[a + D[i] * r, a + D[i + 1] * r, b + D[i + 1] * r1, b + D[i] * r1]], PINTA, color, N=[[D[i], D[i + 1], D[i + 1], D[i]]])
        m.tri([[b, b + D[i] * r1, b + D[i + 1] * r1]], PINTA, color)


def niveles(m, f):
    for n in (0, 1, 2):
        with m.en(n):
            f(m, n)


def farola_cobra(m, n):
    lados = (8, 5, 3)[n]
    tubo(m, pt(0, 0, 0), pt(0, 0, 8.6), .13, "#8d918f", lados, .08)
    brazo = [pt(0, 0, 8.5), pt(.35, 0, 9.05), pt(1.0, 0, 9.35), pt(1.9, 0, 9.4)]
    if n == 2:
        brazo = [brazo[0], brazo[-1]]
    for a, b in zip(brazo[:-1], brazo[1:]):
        tubo(m, a, b, .045, "#8d918f", max(3, lados // 2))
    caja(m, 1.75, 2.35, -.16, .16, 9.28, 9.46, "#7b807e")
    if n == 0:
        caja(m, 1.95, 2.28, -.11, .11, 9.20, 9.28, "#d8d6c4")
        tubo(m, pt(0, 0, 0), pt(0, 0, .12), .25, "#a8a59d", 8)


def farola_paseo(m, n):
    lados = (8, 5, 3)[n]
    tubo(m, pt(0, 0, 0), pt(0, 0, 3.4), .07, "#27302a", lados, .05)
    tubo(m, pt(0, 0, 3.4), pt(0, 0, 3.85), .12, "#e4e0cc", lados, .2)
    tubo(m, pt(0, 0, 3.85), pt(0, 0, 4.02), .27, "#27302a", lados, .02)
    if n == 0:
        tubo(m, pt(0, 0, 0), pt(0, 0, .35), .13, "#27302a", 8, .08)


def banco(m, n):
    madera, hierro = "#6e4a2c", "#2b2d2c"
    for y in (-.82, .82):
        caja(m, -.27, .22, y - .04, y + .04, 0, .43, hierro)
        caja(m, -.30, -.23, y - .03, y + .03, .43, .88, hierro)
    if n == 0:
        for x in (-.21, -.075, .06, .195):
            caja(m, x - .058, x + .058, -.92, .92, .43, .462, madera)
        for z in (.58, .72, .86):
            caja(m, -.285, -.255, -.92, .92, z - .055, z + .055, madera)
        for y in (-.90, .90):
            caja(m, -.24, .24, y - .03, y + .03, .62, .66, hierro)
    else:
        caja(m, -.27, .25, -.92, .92, .42, .462, madera)
        caja(m, -.29, -.25, -.92, .92, .54, .90, madera)


def papelera(color):
    def f(m, n):
        lados = (12, 7, 4)[n]
        tubo(m, pt(0, 0, .02), pt(0, 0, .92), .29, color, lados)
        if n == 0:
            for z in (.06, .48, .88):
                tubo(m, pt(0, 0, z), pt(0, 0, z + .035), .305, color, lados)
            tubo(m, pt(0, 0, .92), pt(0, 0, .935), .24, "#101010", lados)
    return f


def mesa(m, n):
    madera, hierro = "#7a5a3a", "#55584f"
    caja(m, -.38, .38, -.92, .92, .72, .77, madera)
    for x in (-.68, .68):
        caja(m, x - .14, x + .14, -.92, .92, .43, .47, madera)
    for y in (-.66, .66):
        if n < 2:
            for x in (-.55, .55):
                tubo(m, pt(x * 1.3, y, 0), pt(x * .45, y, .73), .035, hierro, 4)
            tubo(m, pt(-.78, y, .41), pt(.78, y, .41), .03, hierro, 4)
        else:
            caja(m, -.5, .5, y - .04, y + .04, 0, .72, hierro)


def poste(m, n):
    tubo(m, pt(0, 0, 0), pt(0, 0, .75), .09, "#5d4934", (8, 5, 4)[n])


def farola_alta(m, n):
    """Poste recto y alto con la luminaria en la cabeza (aparcamiento grande; Cite, 1983)."""
    lados = (8, 5, 3)[n]
    tubo(m, pt(0, 0, 0), pt(0, 0, 11.5), .14, "#8d918f", lados, .07)
    caja(m, -.45, .45, -.16, .16, 11.5, 11.72, "#6f7472")
    if n == 0:
        caja(m, -.4, .4, -.12, .12, 11.44, 11.5, "#d8d6c4")
        tubo(m, pt(0, 0, 0), pt(0, 0, .5), .3, "#a8a59d", 10)


def farola_lago(m, n):
    """Poste alto y oscuro con caja de luz, junto al puente a pie del lago (Bill Block, 1984, 2:18, y 1989, 6:06)."""
    tubo(m, pt(0, 0, 0), pt(0, 0, 9.0), .09, "#3b332c", (8, 5, 3)[n], .06)
    caja(m, -.15, .55, -.17, .17, 8.9, 9.1, "#2e2a26")
    if n == 0:
        caja(m, -.08, .48, -.12, .12, 8.88, 8.9, "#d8d6c4")


def cartel_blanco(m, n):
    """Cartel blanco de la orilla; en el vídeo de 1989 (7:30 y 7:40) no se lee, así que va sin letra."""
    tubo(m, pt(0, 0, 0), pt(0, 0, 2.3), .04, "#8d918f", (6, 4, 3)[n])
    caja(m, .04, .065, -.32, .32, 1.6, 2.3, "#e9e8e2")


def verja(m, n):
    """Tramo de 3 m de tela metálica de 2,4 m, a lo largo de +x (Turner, Cite, 1983)."""
    for x in (-1.5, 1.5):
        tubo(m, pt(x, 0, -.2), pt(x, 0, 2.45), .035, "#8f9492", (6, 4, 3)[n])
    tubo(m, pt(-1.5, 0, 2.38), pt(1.5, 0, 2.38), .025, "#8f9492", 4)
    for s_ in (1, -1):
        q = [pt(-1.5 * s_, .004 * s_, .06), pt(1.5 * s_, .004 * s_, .06), pt(1.5 * s_, .004 * s_, 2.36), pt(-1.5 * s_, .004 * s_, 2.36)]
        m.cuad([q], MALLA, "#ffffff", UV=[[(0, 1), (1, 1), (1, 0), (0, 0)]])


def tela():
    """Textura de rombos sobre fondo transparente."""
    im = Image.new("RGBA", (512, 512), (150, 156, 154, 0))
    d = ImageDraw.Draw(im)
    for k in range(-512, 1024, 32):
        d.line([(k, 0), (k + 512, 512)], fill=(150, 156, 154, 255), width=3)
        d.line([(k, 0), (k - 512, 512)], fill=(150, 156, 154, 255), width=3)
    (AQUI / "tex").mkdir(exist_ok=True)
    im.save(AQUI / "tex" / "tela.png")


ROTULOS = []          # nombres de las calles en el atlas, una fila de 64 px cada uno


def atlas():
    (AQUI / "tex").mkdir(exist_ok=True)
    im = Image.new("RGB", (1024, 1024), "#1d5b3a")
    d = ImageDraw.Draw(im)
    fuente = lambda s: ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", s)
    d.rectangle([0, 0, 255, 255], fill="#b3141a")
    d.text((128, 128), "STOP", font=fuente(92), fill="#ffffff", anchor="mm")
    d.rectangle([256, 0, 511, 255], fill="#9a9c9a")
    for i, t in enumerate(ROTULOS):
        y = 256 + i * 96
        d.rectangle([4, y + 4, 1019, y + 91], outline="#e8eee8", width=5)
        d.text((512, y + 48), t.upper(), font=fuente(62), fill="#f2f5f0", anchor="mm")
    im.save(AQUI / "tex" / "rotulos.png")


def stop(m, n):
    tubo(m, pt(0, 0, 0), pt(0, 0, 2.15), .035, "#77797a", (6, 4, 3)[n])
    a = [math.pi / 8 + i * math.pi / 4 for i in range(8)]
    R = .41
    V = [pt(.045, R * math.cos(t), 2.45 + R * math.sin(t)) for t in a]
    UV = [(128 + 128 * math.cos(t) / math.cos(math.pi / 8), 128 - 128 * math.sin(t) / math.cos(math.pi / 8)) for t in a]
    c, cu = pt(.045, 0, 2.45), (128, 128)
    for i in range(8):
        j = (i + 1) % 8
        m.tri([[c, V[i], V[j]]], LETRAS, "#ffffff", UV=[[(u / 1024, v / 1024) for u, v in (cu, UV[i], UV[j])]])
        atras = lambda p: p - [.012, 0, 0]
        m.tri([[atras(c), atras(V[j]), atras(V[i])]], PINTA, "#9a9c9a")


def placa_calle(i):
    def f(m, n):
        tubo(m, pt(0, 0, 0), pt(0, 0, 2.75), .035, "#77797a", (6, 4, 3)[n])
        y0 = 256 + i * 96
        for s in (1, -1):
            q = [pt(.012 * s, -.55 * s, 2.75), pt(.012 * s, .55 * s, 2.75), pt(.012 * s, .55 * s, 2.93), pt(.012 * s, -.55 * s, 2.93)]
            m.cuad([q], LETRAS, "#ffffff", UV=[[(0, (y0 + 96) / 1024), (1, (y0 + 96) / 1024), (1, y0 / 1024), (0, y0 / 1024)]])
    return f


# ------------------------------------------------------------------ colocación

def dentro(poli, x, y):
    import cv2
    return cv2.pointPolygonTest(np.asarray(poli, np.float32), (float(x), float(y)), False) > 0


def muestrea(linea, paso, desde=0.0):
    """(punto, tangente) cada `paso` metros."""
    q = np.asarray(linea, float)[:, :2]
    s = desde
    for a, b in zip(q[:-1], q[1:]):
        L = np.linalg.norm(b - a)
        while s < L:
            yield a + (b - a) * s / L, (b - a) / L
            s += paso
        s -= L


def calles():
    out = {}
    for e in json.loads((RAIZ / "datos/inventario.json").read_text(encoding="utf-8"))["elementos"]:
        if e["tipo"] == "calle" and e.get("linea_local") and e.get("estado_1994") != "no" and "Cambridge" not in e["nombre"] and "Museum Circle" not in e["nombre"]:
            out.setdefault(e["nombre"].split(" (")[0], []).append(np.asarray(e["linea_local"], float)[:, :2])
    return out


def main():
    capas = ob.construir()
    # los paseos (hormigón y senda del suelo): el mobiliario se aparta a su borde
    d_ = np.load(RAIZ / "datos/suelo/tipos.npz")
    nombres_ = [str(x) for x in d_["nombres"]]
    es = np.isin(d_["t"], [nombres_.index(n) for n in ("hormigon", "senda")])
    cx_ = ((ob.X0 + (np.arange(ob.NX) + .5) * ob.RES - float(d_["x0"])) / float(d_["res"])).astype(int)
    cy_ = ((float(d_["y1"]) - (ob.Y1 - (np.arange(ob.NY) + .5) * ob.RES)) / float(d_["res"])).astype(int)
    capas["paseo"] = es[np.clip(cy_, 0, es.shape[0] - 1)][:, np.clip(cx_, 0, es.shape[1] - 1)].astype(np.uint8)
    sitios = ob.Sitios()
    sitios.cargar("salida/vehiculos/huellas.json")
    puestos = {}
    TODO = ("duro", "agua", "tronco", "via", "calzada")

    def pon(tipo, x, y, giro, radio=None, caja_=None, busca=2.5, cuales=TODO, zoo=False):
        if (tipo != "verja" and not dentro(PARQUE, x, y)) or (not zoo and dentro(ZOO, x, y)):
            return False
        hacer = (lambda u, v: ob.disco(u, v, radio)) if radio else (lambda u, v: ob.rect(u, v, giro, *caja_))
        r = ob.busca(capas, sitios, x, y, hacer, cuales + ("paseo",), radio=busca)
        if r is None and tipo not in ("verja", "poste") and ob.choca(capas, hacer(x, y), ("paseo",)):      # caía en un paseo: a su borde
            r = ob.busca(capas, sitios, x, y, hacer, cuales + ("paseo",), radio=8)
        if r is None:
            return False
        u, v, poli = r
        sitios.pon(poli)
        puestos.setdefault(tipo, []).append(dict(x=round(float(u), 3), y=round(float(v), 3), giro=round(giro % 360, 1), poli=np.round(poli, 3).tolist()))
        return True

    C = calles()
    cuenta = lambda t: len(puestos.get(t, []))
    # farolas de brazo curvo: alternas, a lo largo de las calles del parque y sus bordes
    for nombre, paso in (("Hermann Park Drive", 48), ("Hermann Lake Drive", 45), ("Zoo Circle Drive", 45), ("MacGregor Drive", 60), ("Fannin Street", 60), ("Hermann Circle Drive", 50), ("Hermann Drive", 60)):
        for tramo in C.get(nombre, []):
            for i, (p, t) in enumerate(muestrea(tramo, paso, 12)):
                if cuenta("farola_cobra") >= 90:
                    break
                n = np.array([-t[1], t[0]]) * (1 if i % 2 else -1)
                for d in (5.0, 6.5, 8.0, 9.5):
                    q = p + n * d
                    if pon("farola_cobra", *q, math.degrees(math.atan2(-n[1], -n[0])), radio=.2, busca=0):
                        break
    # glorieta de Sam Houston: báculos de brazo curvo por fuera del anillo, mirando al centro (foto de Cite, 1983)
    for k in range(8):
        a = math.tau * (k + .5) / 8
        pon("farola_cobra", 2.2 + 53 * math.cos(a), -2.6 + 53 * math.sin(a), math.degrees(a) + 180, radio=.2, busca=4)
    # aparcamiento grande: postes rectos altos en retícula
    zonas = [np.array(e["poligono_local"], float)[:, :2] for e in json.loads((RAIZ / "datos/inventario.json").read_text(encoding="utf-8"))["elementos"]
             if e["id"] in ("aparcamiento_noreste", "aparcamiento_entrada", "aparcamiento_sureste")]
    for x in np.arange(90, 310, 36.0):
        for y in np.arange(-790, -460, 36.0):
            if any(dentro(z, x, y) for z in zonas):
                pon("farola_alta", x, y, 0, radio=.35, busca=3, cuales=("duro", "agua", "tronco", "via"))
    # verja alta de tela metálica en el lado del parque de Hermann Drive, desde San Jacinto hacia el este
    c_ = json.loads((RAIZ / "datos/suelo/calco_1995.json").read_text(encoding="utf-8"))
    eje = np.array(next(l for l in c_["lineas"] if l["id"] == "hermann_dr")["puntos"], float)[:, :2]
    for p, t in muestrea(eje, 3.0, 1.5):
        if not 20 <= p[0] <= 640:
            continue
        derecha = np.array([t[1], -t[0]]) * (1 if t[0] > 0 else -1)     # hacia el sur: el lado del parque
        for d in (7.5, 8.5, 9.5):
            q = p + derecha * d
            if pon("verja", *q, math.degrees(math.atan2(t[1], t[0])), caja_=(2.9, .1), busca=0, cuales=("duro", "agua", "tronco", "via", "calzada")):
                break
    # lago: bancos mirando al agua, papeleras y farolas de paseo
    lago = json.loads((RAIZ / "datos/inventario.json").read_text(encoding="utf-8"))["elementos"]
    orilla = json.loads((RAIZ / "datos/lago_1995.json").read_text(encoding="utf-8"))["elementos"]["lago_mcgovern"]["puntos"]
    next(e for e in lago if e["id"] == "lago_mcgovern")["poligono_local"] = [list(ob.geo.a_local(*p)) for p in orilla]
    for ident, paso, fuera, tope in (("lago_mcgovern", 17, 5.5, 48), ("estanque_largo", 24, 6.0, 14)):
        poli = np.array(next(e for e in lago if e["id"] == ident)["poligono_local"], float)
        area = np.sum(poli[:, 0] * np.roll(poli[:, 1], -1) - np.roll(poli[:, 0], -1) * poli[:, 1])
        hechos = 0
        for i, (p, t) in enumerate(muestrea(np.vstack([poli, poli[:1]]), paso, 4)):
            if hechos >= tope:
                break
            n = np.array([t[1], -t[0]]) * (1 if area > 0 else -1)       # hacia tierra
            q = p + n * fuera
            g = math.degrees(math.atan2(-n[1], -n[0]))
            if pon("banco", *q, g, caja_=(.75, 2.0), busca=2):
                hechos += 1
                lado = q + t * 2.0
                if i % 3 == 0:
                    pon("papelera_parda", *lado, 0, radio=.32)
                if i % 3 == 1 and ident == "lago_mcgovern":
                    pon("farola_lago", *(q - t * 3.2), g, radio=.25)
    for x, y, g in ((-88.5, -419.5, 200), (-93.5, -404.5, 60), (-66.5, -389.0, 150)):       # junto a los dos puentes del brazo
        pon("cartel_blanco", x, y, g, radio=.2)
    pon("farola_lago", -90.5, -421.5, 30, radio=.25)
    # plazas: museo, teatro y entrada del zoo
    # la plaza de entrada del museo es de 1989: sin bancos ahí
    for cx, cy, R, nb, zoo in ((196, -322, 16, 6, False),  (6.8, -640.6, 15, 6, True)):
        for k in range(nb):
            a = 2 * math.pi * (k + .5) / nb
            x, y = cx + R * math.cos(a), cy + R * math.sin(a)
            if pon("banco", x, y, math.degrees(a) + 180, caja_=(.75, 2.0), busca=4, zoo=zoo):
                pon("papelera_verde", x + 2.2 * math.sin(a), y - 2.2 * math.cos(a), 0, radio=.32, zoo=zoo)
            if k % 2 == 0:
                pon("farola_paseo", cx + (R + 3) * math.cos(a + .4), cy + (R + 3) * math.sin(a + .4), 0, radio=.25, busca=3, zoo=zoo)
    # merenderos: bosque del oeste y junto a los aparcamientos
    for cx, cy, rx, ry, n in ((-260, -640, 55, 80, 9), (-200, -470, 50, 45, 5), (110, -310, 30, 40, 3), (330, -420, 30, 25, 3)):
        hechos = 0
        for _ in range(300):
            if hechos >= n:
                break
            x, y = cx + rng.uniform(-rx, rx), cy + rng.uniform(-ry, ry)
            g = rng.uniform(0, 180)
            if pon("mesa", x, y, g, caja_=(1.9, 2.1), busca=0):
                hechos += 1
                if hechos % 2:
                    pon("papelera_verde", x + 2.3, y + 1.1, 0, radio=.32)
    # papeleras verdes junto a las calles del parque
    for nombre in ("Hermann Park Drive", "Hermann Lake Drive"):
        for tramo in C.get(nombre, []):
            for p, t in muestrea(tramo, 90, 30):
                if cuenta("papelera_verde") < 34:
                    n = np.array([-t[1], t[0]])
                    any(pon("papelera_verde", *(p + n * d), 0, radio=.32, busca=0) for d in (5.5, 7.0, 8.5))
    # postes de madera en el borde norte del aparcamiento grande
    for p, t in muestrea([(150, -538), (185, -480), (200.7, -454.7), (289.2, -500.3)], 2.4):
        pon("poste", *p, 0, radio=.12, busca=0, cuales=("duro", "agua", "tronco", "via"))
    # cruces: stop y rótulo con el nombre
    nombres = list(C)
    cruces = []
    for i, a in enumerate(nombres):
        for b in nombres[i + 1:]:
            A = np.concatenate([np.array([p for p, _ in muestrea(q, 2)]) for q in C[a]])
            B = np.concatenate([np.array([p for p, _ in muestrea(q, 2)]) for q in C[b]])
            d = np.hypot(*(A[:, None] - B[None]).transpose(2, 0, 1))
            k = np.unravel_index(d.argmin(), d.shape)
            p = (A[k[0]] + B[k[1]]) / 2
            if d[k] < 7 and dentro(PARQUE, *p) and all(np.linalg.norm(p - c[0]) > 30 for c in cruces):
                ta = A[min(k[0] + 1, len(A) - 1)] - A[max(k[0] - 1, 0)]
                tb = B[min(k[1] + 1, len(B) - 1)] - B[max(k[1] - 1, 0)]
                cruces.append((p, a, b, ta / (np.linalg.norm(ta) + 1e-9), tb / (np.linalg.norm(tb) + 1e-9)))
    for p, a, b, ta, tb in cruces[:14]:
        for nombre, t, otra in ((a, ta, tb),):
            if nombre not in ROTULOS and len(ROTULOS) < 8:
                ROTULOS.append(nombre)
        for d in (8, 10, 12, 14):
            q = p + ta * d + np.array([-ta[1], ta[0]]) * d * .7
            if pon("stop", *q, math.degrees(math.atan2(ta[1], ta[0])), radio=.3, busca=2):
                break
        for nombre, t in ((a, ta), (b, tb)):
            if nombre in ROTULOS:
                for d in (8, 10, 12, 14):
                    q = p - t * d + np.array([t[1], -t[0]]) * d * .8
                    # el plano de la placa (yz local) va a lo largo de su calle
                    if pon(f"rotulo_{ROTULOS.index(nombre)}", *q, math.degrees(math.atan2(t[1], t[0])) + 90, radio=.55, busca=2):
                        break

    atlas()
    tela()
    pz = Pieza("mobiliario")
    pz.material(PINTA, tipo="opaco", color=[1, 1, 1], color_vertice=True, rugosidad=.55)
    pz.material(LETRAS, tipo="opaco", color="tex/rotulos.png", color_vertice=True, rugosidad=.4)
    pz.material(MALLA, tipo="recortado", color="tex/tela.png", color_vertice=True, lado_m=1.0, media=[.3, .32, .31], rugosidad=.5)
    modelos = {"farola_lago": (farola_lago, "caja", (1.0, .10, .03)), "cartel_blanco": (cartel_blanco, "caja", (1.0, .10, .03)), "farola_alta": (farola_alta, "caja", (1.0, .10, .03)), "verja": (verja, "caja", (1.0, .10, .03)),
               "farola_cobra": (farola_cobra, "caja", (1.0, .10, .03)), "farola_paseo": (farola_paseo, "caja", (1.0, .10, .03)), "banco": (banco, "caja", (1.0, .10, .03)),
               "mesa": (mesa, "caja", (1.0, .10, .03)), "papelera_verde": (papelera("#2e5a3a"), "caja", (1.0, .08, .03)), "papelera_parda": (papelera("#5a3d28"), "caja", (1.0, .08, .03)),
               "poste": (poste, "caja", (1.0, .06, .02)), "stop": (stop, "caja", (1.0, .10, .03))}
    for i in range(len(ROTULOS)):
        modelos[f"rotulo_{i}"] = (placa_calle(i), "caja", (1.0, .10, .03))
    for tipo, L in puestos.items():
        f, col, pant = modelos[tipo]
        inst = [(p["x"], p["y"], float(cota(p["x"], p["y"])), p["giro"], 1) for p in L]
        niveles(pz.malla(tipo, instancias=inst, colision=col, pantallas=pant), f)
    pz.guardar(rayos=24, dist=1.0, fuerza=.7)
    (AQUI / "huellas.json").write_text(json.dumps([dict(tipo=t, **p) for t, L in puestos.items() for p in L]), encoding="utf-8")
    print({k: len(v) for k, v in puestos.items()}, "rótulos:", ROTULOS)


if __name__ == "__main__":
    main()
