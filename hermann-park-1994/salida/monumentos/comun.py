"""Ayudas comunes a las piezas museo, teatro y monumentos: esculturas por campos de distancia, rótulos, figuras y utilidades."""
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, "D:/dev/hermann-park-1994/blender")
from kit import *  # noqa: E402,F401,F403
import kit  # noqa: E402
import geo  # noqa: E402

_T = geo.terreno()


def cota(x, y):
    return float(_T(np.array([float(x)]), np.array([float(y)]))[0])


def arr(*v):
    return np.array(v, float)


# ------------------------------------------------------------ esculturas

class Escultura:
    """Unión suave de conos redondeados, elipsoides y cajas; se convierte en malla por «surface nets»."""

    def __init__(self):
        self.p = []

    def cono(self, a, b, ra, rb=None, k=.04):
        a, b = np.asarray(a, float), np.asarray(b, float)
        rb = ra if rb is None else rb
        r = max(ra, rb)
        self.p.append(("c", np.minimum(a, b) - r, np.maximum(a, b) + r, (a, b, ra, rb), k))
        return self

    def cadena(self, puntos, radios, k=.04):
        for i in range(len(puntos) - 1):
            self.cono(puntos[i], puntos[i + 1], radios[i], radios[i + 1], k)
        return self

    def elipse(self, c, r, k=.05, giro_y=0.0):
        """Elipsoide; giro_y: inclinación en el plano x-z, en grados."""
        c, r = np.asarray(c, float), np.asarray(r, float)
        m = r.max()
        g = math.radians(giro_y)
        R = np.array([[math.cos(g), 0, math.sin(g)], [0, 1, 0], [-math.sin(g), 0, math.cos(g)]])
        self.p.append(("e", c - m, c + m, (c, r, R), k))
        return self

    def malla(self, vox):
        lo = np.min([q[1] for q in self.p], 0) - 3 * vox - .08
        hi = np.max([q[2] for q in self.p], 0) + 3 * vox + .08
        n = np.ceil((hi - lo) / vox).astype(int) + 1
        D = np.full(n, 1.0, np.float32)
        ejes = [lo[i] + vox * np.arange(n[i]) for i in range(3)]
        for tipo, a, b, d, k in self.p:
            margen = k + 2 * vox
            i0 = np.maximum(((a - margen - lo) / vox).astype(int), 0)
            i1 = np.minimum(((b + margen - lo) / vox).astype(int) + 2, n)
            sl = tuple(slice(i0[i], i1[i]) for i in range(3))
            P = np.stack(np.meshgrid(*[ejes[i][sl[i]] for i in range(3)], indexing="ij"), -1)
            if tipo == "c":
                p0, p1, r0, r1 = d
                v = p1 - p0
                t = np.clip((P - p0) @ v / max(v @ v, 1e-9), 0, 1)
                s = np.linalg.norm(P - p0 - t[..., None] * v, axis=-1) - (r0 + (r1 - r0) * t)
            else:
                c, r, R = d
                q = (P - c) @ R
                k0 = np.linalg.norm(q / r, axis=-1)
                k1 = np.maximum(np.linalg.norm(q / (r * r), axis=-1), 1e-9)
                s = k0 * (k0 - 1) / k1
                s = np.where(k0 < 1e-6, -r.min(), s)
            v0 = D[sl]
            h = np.clip(.5 + .5 * (v0 - s) / k, 0, 1)
            D[sl] = v0 + (s - v0) * h - k * h * (1 - h)
        return _redes(D, lo, vox)


def _redes(D, lo, vox):
    n = D.shape
    dentro = D < 0
    suma = np.zeros((n[0] - 1, n[1] - 1, n[2] - 1, 3))
    cuenta = np.zeros(suma.shape[:3])
    aristas = []
    for eje in range(3):
        a = [slice(None)] * 3
        b = [slice(None)] * 3
        a[eje], b[eje] = slice(0, -1), slice(1, None)
        cruce = dentro[tuple(a)] != dentro[tuple(b)]
        I = np.argwhere(cruce)
        if not len(I):
            continue
        J = I.copy()
        J[:, eje] += 1
        d0, d1 = D[tuple(I.T)], D[tuple(J.T)]
        pos = I.astype(float)
        pos[:, eje] += d0 / (d0 - d1)
        o1, o2 = (eje + 1) % 3, (eje + 2) % 3
        ok = (I[:, o1] > 0) & (I[:, o2] > 0) & (I[:, o1] < n[o1] - 1) & (I[:, o2] < n[o2] - 1)
        I, pos, signo = I[ok], pos[ok], dentro[tuple(I[ok].T)]
        celdas = []
        for u, v in ((1, 1), (0, 1), (0, 0), (1, 0)):
            C = I.copy()
            C[:, o1] -= u
            C[:, o2] -= v
            np.add.at(suma, tuple(C.T), pos)
            np.add.at(cuenta, tuple(C.T), 1)
            celdas.append(C)
        aristas.append((celdas, signo))
    ids = -np.ones(cuenta.shape, int)
    act = cuenta > 0
    ids[act] = np.arange(act.sum())
    V = lo + vox * suma[act] / cuenta[act][:, None]
    F = []
    for celdas, signo in aristas:
        q = np.stack([ids[tuple(C.T)] for C in celdas], 1)
        q = np.where(signo[:, None], q, q[:, ::-1])
        F.append(np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]]))
    F = np.concatenate(F)
    # las caras deben mirar hacia fuera: volumen con signo positivo
    P = V[F]
    if np.einsum("ij,ij->i", P[:, 0], np.cross(P[:, 1], P[:, 2])).sum() < 0:
        F = F[:, ::-1]
    return V, F


def esculpe(m, esc, slot, color, voxeles=(.035, .08, .18)):
    """Añade la escultura a la malla `m`, una resolución por nivel de detalle."""
    for nivel, vox in enumerate(voxeles):
        V, F = esc.malla(vox)
        with m.en(nivel):
            m.malla_suelta(V, F, slot, color, suave=80)


def figura(alto, o=(0, 0, 0), giro=0.0, brazos="caidos", paso=0.0, capa=False, falda=False):
    """Figura humana de pie mirando a -y antes de girar (giro en grados, antihorario). brazos: caidos | ofrece | alto | sable."""
    e = Escultura()
    g = math.radians(giro)
    R = np.array([[math.cos(g), -math.sin(g), 0], [math.sin(g), math.cos(g), 0], [0, 0, 1]])
    s = alto / 1.8

    def P(x, y, z):
        return np.asarray(o, float) + R @ (arr(x, y, z) * s)

    def c(a, b, ra, rb, k=.025):
        e.cono(P(*a), P(*b), ra * s, rb * s, k * s)
    for l, d in ((-1, 1), (1, -1)):
        px = d * paso
        c((l * .10, 0, .95), (l * .12, -px * .5, .52), .095, .065)
        c((l * .12, -px * .5, .52), (l * .13, -px, .09), .062, .045)
        c((l * .13, -px + .03, .055), (l * .14, -px - .15, .04), .055, .045)
    c((0, 0, .93), (0, 0, 1.15), .145, .125, .06)
    c((0, 0, 1.15), (0, -.01, 1.40), .125, .165, .06)
    c((-.17, 0, 1.45), (.17, 0, 1.45), .085, .085, .06)
    c((0, 0, 1.45), (0, -.01, 1.58), .06, .055)
    e.elipse(P(0, -.015, 1.67), arr(.092, .105, .12) * s, .02 * s)
    e.elipse(P(0, .01, 1.71), arr(.108, .118, .09) * s, .015 * s)           # pelo
    c((0, -.11, 1.66), (0, -.125, 1.64), .018, .016, .01)
    for l in (-1, 1):
        h = (l * .24, 0, 1.45)
        if brazos == "ofrece":
            codo, mano = (l * .24, -.10, 1.17), (l * .07, -.34, 1.18)
        elif brazos == "alto" and l > 0:
            codo, mano = (.46, -.05, 1.60), (.55, -.10, 1.90)
        elif brazos == "sable" and l < 0:
            codo, mano = (-.34, -.02, 1.18), (-.30, -.20, .98)
        else:
            codo, mano = (l * .30, .02, 1.15), (l * .31, -.04, .86)
        c(h, codo, .065, .048)
        c(codo, mano, .047, .033)
        e.elipse(P(mano[0], mano[1] - .02, mano[2] - .02), arr(.035, .045, .055) * s, .015 * s)
    if capa:
        c((-.16, .09, 1.45), (-.28, .2, .65), .06, .09, .1)
        c((.16, .09, 1.45), (.28, .2, .65), .06, .09, .1)
        c((0, .12, 1.40), (0, .24, .62), .12, .15, .12)
    if falda:
        c((0, 0, 1.05), (0, .0, .55), .15, .23, .05)
    return e


# ------------------------------------------------------------ rótulos y texturas

def fuente(px, negrita=False, serif=True):
    n = ("timesbd.ttf" if negrita else "times.ttf") if serif else ("arialbd.ttf" if negrita else "arial.ttf")
    return ImageFont.truetype("C:/Windows/Fonts/" + n, px)


def material_png(pz, nombre, imagen, tipo="recortado", rugosidad=.7):
    """Da de alta una textura propia (imagen PIL) como material de la pieza; UV de 0 a 1."""
    (pz.dir / "tex").mkdir(parents=True, exist_ok=True)
    imagen.save(pz.dir / "tex" / f"{nombre}.png")
    ranura = f"{pz.nombre}_{nombre}"
    pz.material(ranura, tipo=tipo, color=f"tex/{nombre}.png", color_vertice=True, lado_m=1.0, media=[1, 1, 1], rugosidad=rugosidad)
    return ranura


def rotulo(pz, nombre, lineas, color, alto_linea_px=96, negrita=False):
    """Texto centrado, con fondo transparente. Devuelve (ranura, proporción ancho/alto)."""
    f = fuente(int(alto_linea_px * .82), negrita)
    ancho = int(max(f.getlength(t) for t in lineas)) + 16
    im = Image.new("RGBA", (ancho, alto_linea_px * len(lineas) + 8), color[:7] + "00")
    d = ImageDraw.Draw(im)
    for i, t in enumerate(lineas):
        d.text((ancho / 2, 4 + alto_linea_px * (i + .5)), t, font=f, fill=color, anchor="mm")
    return material_png(pz, nombre, im), ancho / im.height


def cartel(m, f, a, b, w, h, c, ranura):
    """Plano con la textura entera: esquina inferior izquierda (a, b) del marco f."""
    Q = f.p([a, a + w, a + w, a], [b, b, b + h, b + h], c)
    m.cuad(Q, ranura, UV=[[0, 1], [1, 1], [1, 0], [0, 0]])


# ------------------------------------------------------------ geometría menuda

def placa(m, pts, slot, color=None, arriba=(0, 0, 1)):
    """Polígono plano convexo en 3D, visto desde el lado hacia el que apunta `arriba`."""
    P = np.asarray(pts, float)
    n = np.cross(P[1] - P[0], P[2] - P[0])
    if n @ np.asarray(arriba, float) < 0:
        P = P[::-1]
    m.tri([[P[0], P[i], P[i + 1]] for i in range(1, len(P) - 1)], slot, color)


def losa(m, pts, z0, z1, slot, color=None, tapa_slot=None, tapa_color=None):
    """Prisma sobre un polígono cualquiera (x, y) entre z0 y z1, con tapa."""
    p = np.asarray(pts, float)
    if geo.area(p) < 0:
        p = p[::-1]
    m.prisma(p, z0, z1, slot, color, tapa=False)
    T = kit.triangular(p)
    m.tri(np.column_stack([p, np.full(len(p), z1)])[T], tapa_slot or slot, tapa_color or color)


def circulo(cx, cy, r, n=48, a0=0.0, a1=360.0):
    t = np.radians(np.linspace(a0, a1, n, endpoint=(a1 - a0) < 360))
    return np.column_stack([cx + r * np.cos(t), cy + r * np.sin(t)])


def bordillo(m, puntos, ancho, alto, slot, color, cerrado=False, z=None):
    """Bordillo que sigue el terreno a lo largo de una línea (x, y)."""
    p = np.asarray(puntos, float)
    if cerrado:
        p = np.vstack([p, p[:1]])
    d = np.gradient(p, axis=0)
    d /= np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-9)
    n = np.column_stack([-d[:, 1], d[:, 0]]) * ancho / 2
    zz = np.array([cota(*q) for q in p]) if z is None else np.full(len(p), z)
    I, D = p + n, p - n
    for i in range(len(p) - 1):
        a, b = (np.r_[I[i], zz[i] + alto], np.r_[I[i + 1], zz[i + 1] + alto])
        c, e = (np.r_[D[i + 1], zz[i + 1] + alto], np.r_[D[i], zz[i] + alto])
        placa(m, [a, b, c, e], slot, color)
        for u, v, fuera in ((a, b, n[i]), (e, c, -n[i])):
            placa(m, [u, v, v - [0, 0, alto + .1], u - [0, 0, alto + .1]], slot, color, arriba=np.r_[fuera, 0])
