"""blender -b -P gen.py : modela el mobiliario de la calle (lod0, lod1, lod2), lo exporta y escribe materiales.json.
+x = frente de la pieza (hacia la calzada o hacia el tráfico), z arriba, origen en el pie (rótulos: en su centro)."""
import json
import math
import sys
from pathlib import Path

import numpy as np

AQUI = Path(__file__).parent
sys.path.insert(0, str(AQUI))
sys.path.insert(0, str(AQUI.parent / "vehiculos"))
from atlas import CALLE, ROTULOS, uv  # noqa: E402
from malla import Malla, exportar  # noqa: E402

M, ROT, LUZ = "calle_metal", "calle_rotulo", "calle_luz"
LADOS = (8, 6, 4)


class P(Malla):
    def __init__(self, lod):
        super().__init__()
        self.lod, self.l = lod, LADOS[lod]

    def t(self, camino, r, c, r2=None, lados=None, tapas=False):
        self.tubo(camino, r, M, lados or self.l, uv(c, margen=20), r2, tapas)

    def c(self, centro, dim, c, giro=0.0, mat=M):
        self.caja(centro, dim, mat, uv(c, margen=12), giro, suelo=self.lod == 0)

    def placa(self, centro, n, ancho, alto, celda, mat=M, atlas=CALLE):
        """Cara plana con textura mirando hacia n (horizontal)."""
        c, n = np.array(centro, float), np.array(n, float)
        r = np.cross((0, 0, 1), n)
        u0, v0, u1, v1 = uv(celda, atlas)
        h = np.array((0, 0, alto / 2))
        self.cara([c - r * ancho / 2 - h, c + r * ancho / 2 - h, c + r * ancho / 2 + h, c - r * ancho / 2 + h], mat,
                  [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], n)

    def chapa(self, z, ancho, alto, celda, detras="galv", x=0.0):
        """Señal de chapa mirando a +x, con dorso metálico."""
        self.placa((x + 0.006, 0, z), (1, 0, 0), ancho, alto, celda)
        self.placa((x - 0.006, 0, z), (-1, 0, 0), ancho, alto, detras)


def farola(p, alto=8.2, brazo=2.4):
    p.t([(0, 0, 0), (0, 0, 0.45)], 0.19, "alum", 0.16, tapas=p.lod == 0)
    p.t([(0, 0, 0.45), (0, 0, alto)], 0.125, "alum", 0.075)
    n = (7, 4, 2)[p.lod]
    arco = [(brazo * math.sin(a), 0, alto - 0.35 + 0.75 * (1 - math.cos(a))) for a in np.linspace(0, math.pi / 2, n)]
    arco = [(x, y, alto - 0.35 + 0.85 * math.sin(math.pi / 2 * x / brazo)) for x, y, _ in arco]
    p.t(arco, 0.05, "alum", 0.038)
    z = alto + 0.5
    if p.lod < 2:
        p.t([(0, 0, alto - 1.1), (brazo * 0.62, 0, z - 0.19)], 0.022, "alum", lados=4)
        # luminaria cobra: carcasa ahusada y lente colgante
        p.t([(brazo - 0.1, 0, z), (brazo + 0.18, 0, z + 0.01)], 0.07, "plata", 0.19)
        p.t([(brazo + 0.18, 0, z + 0.01), (brazo + 0.62, 0, z - 0.02)], 0.19, "plata", 0.08, tapas=True)
        p.t([(brazo + 0.3, 0, z - 0.13), (brazo + 0.3, 0, z - 0.24)], 0.13, "bombilla", 0.06, tapas=True)
    else:
        p.c((brazo + 0.25, 0, z), (0.7, 0.3, 0.2), "plata")


def farola_autopista(p):
    farola(p, 9.6, 2.0)


def farola_paseo(p):
    """Farola de fundición del pretil del paseo (foto de 1999 junto al puente): basa labrada, fuste fino y farol que se abre hacia arriba."""
    L = (12, 8, 5)[p.lod]
    if p.lod < 2:
        p.t([(0, 0, -0.05), (0, 0, 0.09)], 0.30, "negro", 0.29, lados=8, tapas=True)
        perfil = [(0.09, 0.235), (0.20, 0.20), (0.26, 0.155), (0.34, 0.165), (0.98, 0.145), (1.06, 0.17), (1.12, 0.17), (1.20, 0.135),
                  (1.28, 0.165), (1.34, 0.165), (1.42, 0.085)]
        if p.lod:
            perfil = [perfil[k] for k in (0, 2, 4, 8, 10)]
        for (z0, r0), (z1, r1) in zip(perfil, perfil[1:]):
            p.t([(0, 0, z0), (0, 0, z1)], r0, "negro", r1, lados=L)
        if p.lod == 0:                                                   # nervios de la basa
            for a in np.arange(8) * math.pi / 4:
                p.c((0.155 * math.cos(a), 0.155 * math.sin(a), 0.65), (0.035, 0.05, 0.60), "negro", a)
    else:
        p.t([(0, 0, 0), (0, 0, 1.38)], 0.20, "negro", 0.15, lados=L)
    p.t([(0, 0, 1.40), (0, 0, 3.62)], 0.078, "negro", 0.058, lados=L)
    if p.lod == 0:                                                       # estrías del fuste
        for a in np.arange(8) * math.pi / 4 + 0.2:
            p.t([(0.074 * math.cos(a), 0.074 * math.sin(a), 1.44), (0.055 * math.cos(a), 0.055 * math.sin(a), 3.6)], 0.009, "negro", 0.007, lados=3)
    for z0, r0, z1, r1 in ((3.60, 0.075, 3.66, 0.105), (3.66, 0.105, 3.92, 0.115), (3.92, 0.115, 3.96, 0.13)):
        p.t([(0, 0, z0), (0, 0, z1)], r0, "negro", r1, lados=L)
    p.t([(0, 0, 3.95), (0, 0, 4.42)], 0.105, "bombilla", 0.195, lados=8 if p.lod < 2 else 5)
    if p.lod < 2:                                                        # costillas del farol, aro y sombrerete
        for a in np.arange(8) * math.pi / 4 + math.pi / 8:
            p.t([(0.112 * math.cos(a), 0.112 * math.sin(a), 3.95), (0.203 * math.cos(a), 0.203 * math.sin(a), 4.43)], 0.014, "negro", 0.014, lados=3)
        p.t([(0, 0, 4.42), (0, 0, 4.47)], 0.225, "negro", 0.225, lados=8, tapas=True)
        p.t([(0, 0, 4.47), (0, 0, 4.58)], 0.205, "negro", 0.11, lados=8)
        p.t([(0, 0, 4.58), (0, 0, 4.63)], 0.11, "negro", 0.03, lados=8, tapas=True)
    else:
        p.t([(0, 0, 4.42), (0, 0, 4.60)], 0.22, "negro", 0.06, lados=5, tapas=True)


def cabeza_semaforo(p, base, n, encendida):
    """Caja amarilla de tres luces mirando hacia n, con viseras."""
    n = np.array(n, float)
    lat = np.cross((0, 0, 1), n)
    g = math.atan2(n[1], n[0])
    b = np.array(base, float)
    p.c(b, (0.24, 0.33, 1.07), "amarillo", g)
    if p.lod == 2:
        p.placa(b + n * 0.13, n, 0.24, 0.9, "negro")
        return
    for k, color in enumerate(("lente_roja", "lente_ambar", "lente_verde")):
        c = b + n * 0.125 + (0, 0, 0.33 - 0.33 * k)
        luz = encendida == color
        celda = {"lente_roja": "luz_roja", "lente_verde": "luz_verde"}.get(color, color) if luz else color
        p.disco(c, 0.105, n, LUZ if luz else M, uv(celda), 12 if p.lod == 0 else 6)
        if p.lod == 0:
            arco = [c + lat * 0.125 * math.cos(a) + np.array((0, 0, 0.125 * math.sin(a))) for a in np.linspace(0, math.pi, 7)]
            for a, a2 in zip(arco, arco[1:]):
                q = [a, a2, a2 + n * 0.17 - (0, 0, 0.02), a + n * 0.17 - (0, 0, 0.02)]
                u0, v0, u1, v1 = uv("negro", margen=20)
                for s in (1, -1):
                    p.cara(q, M, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], ((a + a2) / 2 - c) * s)


def semaforo(p):
    p.t([(0, 0, 0), (0, 0, 0.5)], 0.17, "verde", 0.11, tapas=p.lod == 0)
    p.t([(0, 0, 0.5), (0, 0, 3.55)], 0.085, "verde")
    p.t([(0, 0, 3.55), (0, 0, 4.75)], 0.04, "amarillo")
    for n, luz in (((1, 0, 0), "lente_verde"), ((0, 1, 0), "lente_roja")):
        n = np.array(n, float)
        base = n * 0.27 + (0, 0, 3.95)
        cabeza_semaforo(p, base, n, luz)
        if p.lod < 2:
            for z in (3.44, 4.46):
                p.t([(0, 0, z), tuple(n * 0.22 + (0, 0, z))], 0.028, "amarillo", lados=4)
            c = n * 0.19 + (0, 0, 2.75)
            p.c(c, (0.16, 0.36, 0.36), "amarillo", math.atan2(n[1], n[0]))
            p.placa(c + n * 0.085, n, 0.3, 0.3, "dont" if luz == "lente_verde" else "walk", LUZ)


def poste(p, alto, r=0.035, c="galv"):
    p.t([(0, 0, 0), (0, 0, alto)], r, c, lados=max(4, p.l - 2), tapas=p.lod == 0)


def poste_rotulo(p):
    poste(p, 2.94, 0.035)
    if p.lod == 0:
        for z in (3.02, 3.21):  # soportes bajo cada placa
            p.c((0, 0, z - 0.094), (0.07, 0.07, 0.03), "galv")


def rotulo(p, clave):
    w, h = 0.84, 0.165
    p.placa((0, 0.007, 0), (0, 1, 0), w, h, clave, ROT, ROTULOS)
    p.placa((0, -0.007, 0), (0, -1, 0), w, h, clave, ROT, ROTULOS)


def sentido_unico(p):
    """Flecha hacia +x: cada cara con su dibujo para que no se lea al revés."""
    p.placa((0, 0.045, 0), (0, 1, 0), 0.9, 0.3, "uno_i")        # visto desde +y, +x queda a la izquierda
    p.placa((0, -0.045, 0), (0, -1, 0), 0.9, 0.3, "uno_d")


def stop(p):
    poste(p, 2.2, 0.032)
    r = 0.41
    esq = [(0.036, r * math.cos(a), 2.45 + r * math.sin(a)) for a in (math.pi / 8 + i * math.pi / 4 for i in range(8))]
    u0, v0, u1, v1 = uv("stop", margen=2)
    um, vm = (u0 + u1) / 2, (v0 + v1) / 2
    k = (u1 - u0) / 2 / r * 1.0
    p.cara(esq, M, [(um + y * k, vm + (z - 2.45) * k) for _, y, z in esq], (1, 0, 0))
    g = uv("galv", margen=40)
    p.cara([(x - 0.008, y, z) for x, y, z in esq], M, [(g[0], g[1])] * 8, (-1, 0, 0))


def no_aparcar(p):
    poste(p, 2.62, 0.028)
    p.chapa(2.35, 0.31, 0.46, "aparcar", x=0.03)


def parada_bus(p):
    poste(p, 3.0, 0.035)
    p.chapa(2.7, 0.34, 0.5, "parada", x=0.035)
    p.placa((0.022, 0, 2.7), (-1, 0, 0), 0.34, 0.5, "parada")


def parquimetro(p):
    poste(p, 1.08, 0.03)
    p.c((0, 0, 1.11), (0.11, 0.13, 0.07), "gris")
    p.c((0, 0, 1.25), (0.14, 0.21, 0.22), "gris")
    n = (7, 5, 3)[p.lod]
    arco = [(0.105 * math.cos(a), 1.36 + 0.09 * math.sin(a)) for a in np.linspace(0, math.pi, n)]
    g = uv("gris", margen=30)
    for (y0, z0), (y1, z1) in zip(arco, arco[1:]):
        p.cara([(-0.07, y0, z0), (0.07, y0, z0), (0.07, y1, z1), (-0.07, y1, z1)], M,
               [(g[0], g[1]), (g[2], g[1]), (g[2], g[3]), (g[0], g[3])], (0, y0 + y1, z0 + z1 - 2.72))
    for s in (1, -1):
        p.cara([(s * 0.07, y, z) for y, z in arco], M, [(g[0], g[1])] * n, (s, 0, 0))
        p.placa((s * 0.072, 0, 1.3), (s, 0, 0), 0.17, 0.17, "parq")


def hidrante(p):
    l = (12, 8, 5)[p.lod]
    for z0, z1, r0, r1, c in ((0, 0.07, 0.19, 0.19, "hierro"), (0.07, 0.52, 0.125, 0.12, "hierro"),
                              (0.52, 0.58, 0.17, 0.17, "hierro"), (0.58, 0.68, 0.14, 0.09, "plata"),
                              (0.68, 0.76, 0.045, 0.03, "plata")):
        p.t([(0, 0, z0), (0, 0, z1)], r0, c, r1, l, tapas=p.lod < 2)
    if p.lod < 2:
        for x, y in ((0.2, 0), (0, 0.18), (0, -0.18)):
            p.t([(0, 0, 0.38), (x, y, 0.38)], 0.072 if x else 0.055, "hierro", lados=l, tapas=True)


def buzon(p):
    ancho, fondo = 0.56, 0.6
    n = (9, 6, 4)[p.lod]
    perfil = [(-fondo / 2, 0.3)] + [(-fondo / 2 * math.cos(a), 0.95 + 0.3 * math.sin(a)) for a in np.linspace(0, math.pi, n)] \
        + [(fondo / 2, 0.3)]
    u0, v0, u1, v1 = uv("azul", margen=8)
    for i, ((x0, z0), (x1, z1)) in enumerate(zip(perfil, perfil[1:] + perfil[:1])):
        p.cara([(x0, -ancho / 2, z0), (x0, ancho / 2, z0), (x1, ancho / 2, z1), (x1, -ancho / 2, z1)], M,
               [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], ((x0 + x1) / 2, 0, (z0 + z1) / 2 - 0.75))
    for s in (1, -1):
        p.cara([(x, s * ancho / 2, z) for x, z in perfil], M,
               [(u0 + (u1 - u0) * (x / fondo + .5), v0 + (v1 - v0) * z / 1.3) for x, z in perfil], (0, s, 0))
        p.placa((0, s * (ancho / 2 + 0.004), 0.82), (0, s, 0), 0.46, 0.3, "buzon")
    for x in (-0.24, 0.24):
        for y in (-0.22, 0.22):
            p.t([(x, y, 0), (x, y, 0.32)], 0.028, "azul", lados=4)
    if p.lod == 0:
        p.c((0.31, 0, 1.08), (0.04, 0.4, 0.05), "negro")


def cabina(p):
    """Cabina abierta Bell de poste: campana de aluminio con rótulo azul."""
    p.t([(-0.3, 0, 0), (-0.3, 0, 1.2)], 0.05, "galv", tapas=p.lod == 0)
    p.c((-0.3, 0, 1.55), (0.06, 0.74, 1.1), "alum")
    for s in (1, -1):
        p.c((-0.04, s * 0.37, 1.6), (0.5, 0.03, 1.0), "alum")
    p.c((-0.04, 0, 2.11), (0.54, 0.78, 0.04), "alum")
    p.c((-0.04, 0, 2.23), (0.5, 0.74, 0.2), "azul")
    p.placa((0.215, 0, 2.23), (1, 0, 0), 0.68, 0.17, "cabina")
    p.c((-0.2, 0, 1.5), (0.14, 0.24, 0.5), "negro")
    if p.lod == 0:
        p.c((-0.12, -0.05, 1.56), (0.06, 0.07, 0.26), "negro")
        p.c((-0.12, 0.07, 1.62), (0.03, 0.07, 0.12), "plata")


def papelera(p):
    """Cesto de malla metálica."""
    n = (20, 10, 8)[p.lod]
    ang = np.linspace(0, 2 * math.pi, n + 1)

    def aro(z, r, g):
        p.t([(r * math.cos(a), r * math.sin(a), z) for a in ang], g, "galv", lados=4 if p.lod == 0 else 3)

    aro(0.04, 0.22, 0.015)
    aro(0.92, 0.3, 0.022)
    if p.lod == 2:
        p.t([(0, 0, 0.04), (0, 0, 0.92)], 0.22, "negro", 0.3, 8)
        return
    aro(0.5, 0.262, 0.008)
    for a in ang[:-1]:
        for giro in (0.33, -0.33):
            p.t([(0.22 * math.cos(a), 0.22 * math.sin(a), 0.04), (0.3 * math.cos(a + giro), 0.3 * math.sin(a + giro), 0.92)],
                0.006, "galv", lados=3)


def poste_madera(p):
    p.t([(0, 0, 0), (0, 0, 10.5)], 0.17, "madera", 0.11, max(5, p.l), True)
    for z in (10.2, 9.5):
        p.c((0, 0, z), (0.1, 2.2, 0.11), "madera")
        if p.lod == 0:
            for y in (-0.95, -0.55, 0.55, 0.95):
                p.t([(0, y, z + 0.05), (0, y, z + 0.17)], 0.035, "verde", 0.025, 5, True)
    if p.lod < 2:
        p.t([(0.3, 0, 8.0), (0.3, 0, 9.0)], 0.22, "gris", lados=p.l + 2, tapas=True)


def cable(p):
    """Vano de 30 m hacia +x, con su flecha."""
    n = (10, 6, 3)[p.lod]
    for y, z in ((-0.95, 10.34), (0.95, 10.34), (-0.55, 9.64), (0.55, 9.64), (0, 8.3)):
        p.t([(30 * i / n, y, z - 1.6 * (i / n) * (1 - i / n)) for i in range(n + 1)], 0.011 if z > 9 else 0.028, "negro", lados=3)


def portico(p, a, b, panel):
    """Celosía sobre la calzada: eje a lo largo de y (de -b a +a), paneles mirando a +x."""
    # con +x = sentido hacia el tráfico que llega, el vano va en y
    y0, y1 = -a, b
    for y in (y0, y1):
        p.t([(0, y, 0), (0, y, 7.7)], 0.19, "galv", 0.17, p.l, True)
        p.c((0, y, 0.2), (0.8, 0.8, 0.4), "hormigon")
    for x in (-0.35, 0.35):
        for z in (6.55, 7.55):
            p.t([(x, y0, z), (x, y1, z)], 0.06, "galv", lados=max(4, p.l - 2))
    n = max(4, int((y1 - y0) / (1.2 if p.lod == 0 else 3.0)))
    ys = np.linspace(y0, y1, n + 1)
    if p.lod < 2:
        for i in range(n):
            for x in (-0.35, 0.35):
                p.t([(x, ys[i], 6.55 if i % 2 else 7.55), (x, ys[i + 1], 7.55 if i % 2 else 6.55)], 0.028, "galv", lados=3)
                p.t([(x, ys[i], 6.55), (x, ys[i], 7.55)], 0.028, "galv", lados=3)
            p.t([(-0.35, ys[i], 7.55), (0.35, ys[i + 1], 7.55)], 0.022, "galv", lados=3)
    luz = y1 - y0
    w = min(6.6, luz * 0.55)
    cy = (y0 + y1) / 2 - (luz * 0.12 if luz > 16 else 0)
    p.placa((0.46, cy, 7.15), (1, 0, 0), w, w * 0.375, f"panel{panel}", ROT, ROTULOS)
    p.placa((0.43, cy, 7.15), (-1, 0, 0), w, w * 0.375, "galv")
    if p.lod == 0:
        for dy in (-w / 3, 0, w / 3):
            p.t([(0.4, cy + dy, 5.75), (1.0, cy + dy, 5.8)], 0.022, "galv", lados=4)
            p.c((1.05, cy + dy, 5.82), (0.2, 0.3, 0.1), "gris")


PIEZAS = {f.__name__: f for f in (farola, farola_autopista, farola_paseo, semaforo, poste_rotulo, sentido_unico, stop, no_aparcar, parada_bus,
                                  parquimetro, hidrante, buzon, cabina, papelera, poste_madera, cable)}


def main():
    solo = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    todo = dict(PIEZAS)
    for clave in sorted(v for v in ROTULOS if not v.startswith("panel")):
        todo[f"rot_{clave}"] = lambda p, c=clave: rotulo(p, c)
    for d in json.loads((AQUI / "porticos.json").read_text(encoding="utf-8")):
        todo[d["nombre"]] = lambda p, d=d: portico(p, d["a"], d["b"], d["panel"])
    usadas = json.loads((AQUI / "instancias.json").read_text(encoding="utf-8"))["mallas"]
    tris = {}
    for nombre in (solo or todo):
        if nombre not in usadas:
            continue
        for lod in (0, 1, 2):
            p = P(lod)
            todo[nombre](p)
            n = exportar(p, nombre + (f"_lod{lod}" if lod else ""), AQUI, suave=50)
            tris.setdefault(nombre, []).append(n)
    print("TRIS", {k: v for k, v in tris.items() if not k.startswith(("rot_", "portico_"))})
    print("FALTAN", [m for m in usadas if m not in todo])
    mats = {
        M: {"tipo": "opaco", "color": "tex/calle.png", "normal": "tex/calle_n.png", "rugosidad": "tex/calle_r.png", "metal": 0.25},
        ROT: {"tipo": "opaco", "color": "tex/rotulos.png", "rugosidad": 0.35, "metal": 0.0},
        LUZ: {"tipo": "emisivo", "color": "tex/calle.png", "rugosidad": 0.2, "metal": 0.0},
    }
    (AQUI / "materiales.json").write_text(json.dumps(mats, indent=1), encoding="utf-8")


main()
