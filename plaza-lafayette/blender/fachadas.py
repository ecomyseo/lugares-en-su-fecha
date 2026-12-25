"""Fachadas reales de los edificios de la plaza.

Donde hay foto libre (Wikimedia Commons, ver datos/creditos.txt) el muro lleva la textura rectificada de la foto
(tools/rectificar.py) y relieve encima; donde no la hay, geometría propia siguiendo las capturas.

pone(lote, a, b, n, alto, material) -> True si ese tramo de muro ya lo ha pintado aquí.
sin_adornos(nombre) -> True si el edificio no debe recibir toldos, balcones ni escalinatas genéricas.
"""
import math

import numpy as np
from mathutils import Vector

# Cada fachada: A = extremo izquierdo y B = derecho vistos desde la calle (x este, y norte, metros).
FACHADAS = [
    dict(a=(-71.8, 15.9), b=(-67.3, 36.1), clase="gallier"),
    dict(a=(-76.4, -13.9), b=(-72.5, 2.7), tex="fachada_soule_este", cornisa="crema"),
    dict(a=(-72.5, 2.7), b=(-111.1, 11.3), tex="fachada_soule_norte", cornisa="crema"),
    dict(a=(70.9, -24.2), b=(56.2, -82.8), tex="fachada_corte_oeste", cornisa="marmol", clase="corte",
         muro="piedra_corte"),
    dict(a=(153.2, -42.3), b=(70.9, -24.2), tex="fachada_corte_norte", cornisa="marmol", muro="piedra_corte"),
    dict(a=(86.0, 36.6), b=(80.3, 12.2), tex="fachada_hale_oeste", z0=5.0, clase="hale"),
    dict(a=(92.5, 71.0), b=(84.6, 37.0), tex="fachada_hale_oeste", z0=5.0, clase="hale"),
    dict(a=(80.3, 12.2), b=(92.2, 9.5), tex="fachada_hale_sur", z0=5.0, clase="hale"),
    dict(a=(-16.4, 70.1), b=(67.0, 51.2), tex="fachada_poydras", z0_rel=0.393, clase="poydras"),
    dict(a=(-78.1, -21.1), b=(-76.4, -13.9), clase="rojo", muro="estuco_rojo"),
    dict(a=(-76.4, -13.9), b=(-115.0, -5.0), liso="estuco_rojo", bajo=17.0),
    dict(a=(-116.7, -12.2), b=(-78.1, -21.1), liso="estuco_rojo", bajo=17.0),
    dict(a=(-115.0, -5.0), b=(-116.7, -12.2), liso="estuco_rojo", bajo=17.0),
    dict(a=(-85.4, -53.1), b=(-78.3, -22.2), clase="torre", muro="ladrillo_salmon"),
    dict(a=(-78.3, -22.2), b=(-120.3, -12.7), clase="torre", muro="ladrillo_salmon"),
    dict(a=(13.8, -75.7), b=(-23.6, -66.7), clase="hebert_centro", muro="caliza"),
    dict(a=(-23.9, -68.1), b=(-35.7, -65.2), clase="hebert_entrada", muro="caliza", asta=True),
    dict(a=(31.0, -83.7), b=(23.5, -81.9), clase="hebert_entrada", muro="caliza"),
    dict(a=(-36.3, -67.8), b=(-43.8, -66.0), clase="hebert_cuadros", muro="caliza"),
    dict(a=(-48.8, -55.7), b=(-65.7, -51.8), clase="hotel_norte", muro="ladrillo_salmon"),
    dict(a=(-53.5, -75.9), b=(-48.8, -55.7), clase="hotel_este", muro="crema"),
]
HECHAS = set()


def sin_adornos(nombre):
    return any(c in nombre for c in ("Gallier", "Soule", "Hebert", "Hotel", "Court", "Hale", "Blake"))


def altura(nombre, alto):
    """Gallier Hall: el frontón sobresale de la cubierta (entablamento a 19,4 m según la foto frontal)."""
    return 19.4 if "Gallier" in nombre else alto


def colores(material):
    material("crema", (0.62, 0.55, 0.38), rugoso=0.8)
    material("estuco_rojo", (0.23, 0.012, 0.022), rugoso=0.85)
    material("postigo", (0.008, 0.028, 0.018), rugoso=0.6)
    material("verde_marco", (0.03, 0.13, 0.10), rugoso=0.55)
    material("granito_oscuro", (0.055, 0.028, 0.026), rugoso=0.28)
    material("caliza_relieve", (0.60, 0.57, 0.50), rugoso=0.7)
    material("blanco_piedra", (0.72, 0.70, 0.66), rugoso=0.75)
    material("piedra_corte", (0.36, 0.39, 0.40), rugoso=0.8)


class Muro:
    """Coordenadas de fachada: s a lo largo (desde A), z altura, f hacia fuera."""

    def __init__(self, lote, a, b):
        self.lote, self.a = lote, Vector(a)
        d = Vector(b) - self.a
        self.largo = d.length
        self.t = d.normalized()
        self.n = Vector((self.t.y, -self.t.x))
        self.giro = math.atan2(self.t.y, self.t.x)

    def p(self, s, z, f=0.0):
        q = self.a + self.t * s + self.n * f
        return Vector((q.x, q.y, z))

    def cara(self, mat, s0, s1, z0, z1, f=0.0, uv=None):
        pts = [self.p(s0, z0, f), self.p(s1, z0, f), self.p(s1, z1, f), self.p(s0, z1, f)]
        if uv is None:
            uv = [(s0 / 3, z0 / 3), (s1 / 3, z0 / 3), (s1 / 3, z1 / 3), (s0 / 3, z1 / 3)]
        self.lote.cara(mat, pts, uv)

    def caja(self, mat, s, z, ancho, alto, fondo, f=0.0):
        """s centro a lo largo, z base, f cara trasera."""
        c = self.p(s, z + alto / 2, f + fondo / 2)
        self.lote.caja(mat, (c.x, c.y, c.z), (ancho, fondo, alto), self.giro)

    def barra(self, mat, s0, z0, f0, s1, z1, f1, r, lados=5):
        self.lote.barra(mat, self.p(s0, z0, f0), self.p(s1, z1, f1), r, r, lados)

    def ventana(self, s, z, w, h, marco="marco_blanco", vidrio="vidrio", f=0.0, postigos=False):
        self.cara(vidrio, s - w / 2, s + w / 2, z, z + h, f + 0.03)
        self.caja(marco, s, z - 0.16, w + 0.34, 0.16, 0.2, f)
        self.caja(marco, s, z + h, w + 0.28, 0.2, 0.15, f)
        for dx in (-w / 2, 0, w / 2):
            self.caja(marco, s + dx, z, 0.08, h, 0.08, f)
        self.caja(marco, s, z + h * 0.55, w, 0.07, 0.07, f)
        if postigos:
            for lado in (-1, 1):
                self.caja("postigo", s + lado * (w / 2 + w * 0.27), z, w * 0.5, h, 0.07, f)

    def reja(self, s0, s1, z, f, paso=0.14):
        """Barandilla de hierro forjado con su greca."""
        for zz, r in ((z + 1.02, 0.035), (z + 0.86, 0.015), (z + 0.14, 0.02)):
            self.barra("hierro", s0, zz, f, s1, zz, f, r)
        s = s0
        k = 0
        while s <= s1:
            self.barra("hierro", s, z, f, s, z + 1.02, f, 0.014, 4)
            if k % 4 == 0 and s + paso * 4 <= s1:
                for za, zb in ((z + 0.14, z + 0.86), (z + 0.86, z + 0.14)):
                    self.barra("hierro", s, za, f, s + paso * 4, zb, f, 0.009, 4)
            s += paso
            k += 1


def texturado(m, material, spec, alto):
    z0 = spec.get("z0_rel", 0) * alto if "z0_rel" in spec else spec.get("z0", 0.0)
    tex = spec["tex"]
    material(tex, textura=tex, rugoso=0.75)
    return tex, z0


def pone(lote, a, b, n, alto, material):
    for i, spec in enumerate(FACHADAS):
        A, B = Vector(spec["a"]), Vector(spec["b"])
        t = (B - A).normalized()
        nf = Vector((t.y, -t.x))
        L = (B - A).length
        fuera = [abs((q - A).dot(nf)) for q in (a, b)]
        s = [(q - A).dot(t) for q in (a, b)]
        if max(fuera) > 2.6 or min(s) < -2.0 or max(s) > L + 2.0:
            continue
        colores(material)
        alineado = n.dot(nf) > 0.8
        if not alineado:
            if (b - a).length < 3.6 and "liso" not in spec:     # escalón pequeño de la misma fachada
                canto = Muro(lote, a, b)
                if spec.get("clase") == "corte":        # el canto del pabellón, con una pilastra lisa de la foto
                    material(spec["tex"], textura=spec["tex"], rugoso=0.75)
                    canto.cara(spec["tex"], 0, canto.largo, 0, alto, 0, [(0.776, 0), (0.796, 0), (0.796, 1), (0.776, 1)])
                else:
                    canto.cara(spec.get("muro", "caliza"), 0, canto.largo, 0, alto)
                return True
            continue
        m = Muro(lote, a, b)
        largo = m.largo
        if "liso" in spec:
            m.cara(spec["liso"], 0, largo, 0, min(alto, spec.get("bajo", alto)))
            return True
        if "tex" in spec:
            tex, z0 = texturado(m, material, spec, alto)
            u0, u1 = s[0] / L, s[1] / L
            m.cara(tex, 0, largo, z0, alto, 0.02, [(u0, 0), (u1, 0), (u1, 1), (u0, 1)])
            if spec.get("cornisa"):
                m.caja(spec["cornisa"], largo / 2, alto - 0.05, largo + 0.5, 0.3, 0.6)
                if spec.get("clase") != "corte":
                    m.caja(spec["cornisa"], largo / 2, alto * 0.935, largo + 0.3, 0.14, 0.45)
            if spec.get("clase") in ("hale", "poydras"):
                zocalo(m, spec["clase"], z0)
            if spec.get("clase") == "corte":
                if i not in HECHAS:
                    HECHAS.add(i)
                    escalinata_corte(Muro(lote, A, B))
                if u0 < 0.494 < u1:
                    relieve_corte(m, tex, s, L, alto)
            return True
        clase = spec["clase"]
        if clase == "gallier":
            if i not in HECHAS:
                HECHAS.add(i)
                gallier(Muro(lote, A, B), material)
            return True
        m.cara(spec["muro"], 0, largo, 0, alto)
        delante = Muro(lote, A + nf * 0.07, B + nf * 0.07)
        if i not in HECHAS:
            HECHAS.add(i)
            {"rojo": rojo, "torre": torre, "hebert_centro": hebert_centro, "hebert_entrada": hebert_entrada,
             "hebert_cuadros": hebert_cuadros, "hotel_norte": hotel_norte, "hotel_este": hotel_este}[clase](
                delante, alto, spec)
        return True
    return False


def zocalo(m, clase, z0):
    """Plantas bajas que en las fotos tapan árboles o coches: acristalado retranqueado, pilares y forjados."""
    L = m.largo
    m.cara("vidrio" if clase == "hale" else "vidrio_azul", 0, L, 0, z0, -0.01)
    m.caja("fachada", L / 2, z0 - 0.5, L, 0.6, 0.7)
    if clase == "poydras":
        z = 6.0
        while z < z0 - 1:
            m.caja("fachada", L / 2, z, L, 1.1, 0.35)
            z += 3.9
    paso = 9.0 if clase == "poydras" else 6.0
    for k in range(int(L / paso) + 1):
        s = min(L - 0.4, 0.4 + k * paso)
        if clase == "poydras":
            q = m.p(s, 0, 0.9)
            m.lote.torno("fachada", (q.x, q.y, 0), [(0.65, 0), (0.55, 0.4), (0.55, 6.0)], 14)
        else:
            m.caja("fachada", s, 0, 0.8, z0, 0.5)


def relieve_corte(m, tex, s, L, alto):
    """Columnata, entablamento y balcón en volumen, con la misma foto proyectada de frente."""
    k = m.largo / (s[1] - s[0])

    def S(u):
        return (u * L - s[0]) * k

    def losa(u0, u1, v0, v1, f):
        a, b, z0, z1 = S(u0), S(u1), v0 * alto, v1 * alto
        m.cara(tex, a, b, z0, z1, f, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)])
        for z, orden in ((z1, 1), (z0, -1)):
            m.lote.cara("piedra_corte", [m.p(a, z, f), m.p(b, z, f), m.p(b, z, 0), m.p(a, z, 0)][::orden])
        for x, orden in ((a, 1), (b, -1)):
            m.lote.cara("piedra_corte", [m.p(x, z0, 0), m.p(x, z0, f), m.p(x, z1, f), m.p(x, z1, 0)][::orden])

    losa(0.246, 0.718, 1 - 158 / 712, 1 - 70 / 712, 0.95)          # entablamento
    losa(0.252, 0.700, 1 - 492 / 712, 1 - 444 / 712, 0.95)         # balcón
    r = 25 / 2048 * L * k
    v0, v1 = 1 - 440 / 712, 1 - 180 / 712
    for x in (617, 748, 878, 1012, 1142, 1270, 1400):
        u = x / 2048
        losa(u - 34 / 2048, u + 34 / 2048, v1, 1 - 158 / 712, 0.9)      # capitel
        arco = [(math.cos(math.pi * (1 - j / 8)), 0.06 + math.sin(math.pi * (1 - j / 8)) * r * 0.95) for j in range(9)]
        for (c0, f0), (c1, f1) in zip(arco, arco[1:]):
            s0, s1 = S(u) + r * c0, S(u) + r * c1
            u0, u1 = u + 25 / 2048 * c0, u + 25 / 2048 * c1
            m.lote.cara(tex, [m.p(s0, v0 * alto, f0), m.p(s1, v0 * alto, f1), m.p(s1, v1 * alto, f1),
                              m.p(s0, v1 * alto, f0)], [(u0, v0), (u1, v0), (u1, v1), (u0, v1)])
    # pretil: en la foto hay cielo por encima de la balaustrada del cuerpo central
    m.cara("piedra_corte", S(0.242), S(0.722), alto * 0.955, alto, 0.05)


def escalinata_corte(m):
    L = m.largo
    for k in range(6):
        m.caja("granito_gris", L * 0.53, k * 0.17, L * 0.48, 0.17, 2.6 - k * 0.42)


def gallier(m, material):
    """Gallier Hall: medidas tomadas de la foto frontal (55,8 px = 1 m; la puerta está en la columna 948)."""
    material("fachada_gallier_fronton", textura="fachada_gallier_fronton", rugoso=0.7)
    material("fachada_gallier_puerta", textura="fachada_gallier_puerta", rugoso=0.7)
    L = m.largo

    def S(x):
        return L / 2 + (x - 948) / 55.8

    def Z(y):
        return (1345 - y) / 55.8

    zb, zc = 5.1, Z(455)
    cubierta = Z(262)
    # fondo del pórtico, puerta y ventanas
    m.cara("marmol", 0, L, 0, zc, -4.6)
    m.cara("fachada_gallier_puerta", S(878), S(1012), zb, Z(668), -4.55, [(0, 0), (1, 0), (1, 1), (0, 1)])
    for x in (600, 1296):
        for z in (6.2, 11.4):
            m.ventana(S(x), z, 1.0, 3.2, "marmol", "vidrio", -4.6)
    m.caja("marmol", L / 2, Z(668), 4.4, 0.45, 0.4, -4.6)
    m.caja("granito_gris", L / 2, zb - 0.3, L, 0.3, 4.6, -4.6)          # suelo del pórtico
    m.cara("marmol", 0, L, zc, zc + 0.01, -2.3)
    m.lote.cara("cornisa", [m.p(0, zc, -4.6), m.p(L, zc, -4.6), m.p(L, zc, 0), m.p(0, zc, 0)])     # techo
    for s in (0.6, L - 0.6):
        m.caja("marmol", s, 0, 1.2, cubierta, 1.1, -1.2)

    def columna(x, f, r):
        s = S(x)
        q = m.p(s, zb, f)
        h = zc - zb
        m.lote.torno("marmol", (q.x, q.y, zb), [(r * 1.28, 0), (r * 1.28, 0.18), (r * 1.08, 0.3), (r * 1.14, 0.45)], 28)
        m.lote.torno("marmol", (q.x, q.y, zb), [(r, 0.45), (r * 0.98, h * 0.35), (r * 0.78, h - 0.55)], 28, estrias=0.07)
        m.lote.torno("marmol", (q.x, q.y, zb), [(r * 0.8, h - 0.55), (r, h - 0.35)], 28)
        m.caja("marmol", s, zc - 0.22, r * 2.5, 0.22, r * 2.2, f - r * 1.1)
        for lado in (-1, 1):          # volutas jónicas
            m.barra("marmol", s + lado * r * 0.95, zc - 0.45, f - r, s + lado * r * 0.95, zc - 0.45, f + r, 0.27, 14)

    for x in (453, 650, 845, 1042, 1240, 1443):
        columna(x, -0.9, 0.8)
        m.caja("granito_gris", S(x), 0, 2.0, zb, 1.9, -1.85)
        m.caja("granito_gris", S(x), zb - 0.25, 2.3, 0.25, 2.15, -1.95)
    for x in (530, 700, 1195, 1365):
        columna(x, -3.4, 0.7)
    for x0, x1 in ((548, 757), (877, 993), (1107, 1224)):               # verja entre pedestales
        s = S(x0)
        while s < S(x1):
            m.barra("hierro", s, 1.7, -0.3, s, 4.1, -0.3, 0.018, 4)
            s += 0.17
        m.barra("hierro", S(x0), 3.9, -0.3, S(x1), 3.9, -0.3, 0.03)
    for k in range(8):                                                   # escalinata
        m.caja("granito_gris", (S(358) + S(1516)) / 2, k * 0.21, S(1516) - S(358), 0.21, 2.9 - k * 0.34)
    for x in (282, 1595):                                                # plintos laterales con farol
        m.caja("granito_gris", S(x), 0, 3.6, 3.6, 3.0, 0.1)
        m.caja("granito_gris", S(x), 3.6, 3.9, 0.4, 3.3, -0.05)
        q = m.p(S(x), 4.0, 1.5)
        m.lote.torno("hierro", (q.x, q.y, 4.0), [(0.3, 0), (0.12, 0.5), (0.07, 3.6), (0.14, 3.8)], 10)
        m.lote.torno("globo", (q.x, q.y, 7.8), [(0.22, 0), (0.34, 0.55)], 4)
        m.lote.torno("hierro", (q.x, q.y, 8.35), [(0.42, 0), (0.06, 0.4), (0.0, 0.6)], 4)
    # entablamento y frontón: cuerpo de mármol y la foto por delante
    m.caja("marmol", L / 2, zc, S(1470) - S(432), Z(300) - zc, 4.55, -4.6)
    cuad = [(398, 90), (1502, 90), (1470, 456), (430, 456)]
    uv_de = homografia(cuad, [(0, 1), (1, 1), (1, 0), (0, 0)])
    u_ancho, z0, z1 = (S(398), S(1502)), Z(456), Z(90)
    contorno = [(432, 455), (1470, 455), (1500, 300), (1508, 262), (945, 92), (394, 262), (400, 300)]
    pts, uvs = [], []
    for x, y in contorno:
        u, v = uv_de(x, y)
        u, v = min(max(u, 0.0), 1.0), min(max(v, 0.0), 1.0)
        pts.append(m.p(u_ancho[0] + u * (u_ancho[1] - u_ancho[0]), z0 + v * (z1 - z0), 0.05))
        uvs.append((u, v))
    m.lote.cara("fachada_gallier_fronton", pts, uvs)
    cima = (S(945), Z(92))
    for x in (394, 1508):                                                # faldones del tejado del pórtico
        alero = (S(x), Z(262))
        cara = [m.p(alero[0], alero[1], 0.04), m.p(cima[0], cima[1], 0.04), m.p(cima[0], cima[1], -5.0), m.p(alero[0], alero[1], -5.0)]
        if x > 900:
            cara.reverse()
        m.lote.cara("cornisa", cara)
        m.barra("cornisa", alero[0], alero[1], 0.15, cima[0], cima[1], 0.15, 0.2, 8)
    m.caja("cornisa", L / 2, Z(312), S(1500) - S(398), 0.28, 0.55, -0.1)


def homografia(origen, destino):
    a, b = [], []
    for (x, y), (u, v) in zip(origen, destino):
        a.append([x, y, 1, 0, 0, 0, -u * x, -u * y])
        a.append([0, 0, 0, x, y, 1, -v * x, -v * y])
        b += [u, v]
    h = np.linalg.solve(np.array(a, float), np.array(b, float))

    def f(x, y):
        k = h[6] * x + h[7] * y + 1
        return float((h[0] * x + h[1] * y + h[2]) / k), float((h[3] * x + h[4] * y + h[5]) / k)

    return f


def rojo(m, alto, spec):
    """Casa roja con dos galerías de hierro forjado, postigos verdes y portal blanco (junto a Soule College)."""
    L = m.largo
    m.caja("granito_gris", L / 2, 0, L, 0.6, 0.1)
    for s in (0.9,):                                                     # portal
        m.caja("marco_blanco", s - 0.75, 0.3, 0.3, 3.9, 0.45)
        m.caja("marco_blanco", s + 0.75, 0.3, 0.3, 3.9, 0.45)
        m.caja("marco_blanco", s, 4.2, 2.1, 0.45, 0.55)
        m.cara("marco_oscuro", s - 0.55, s + 0.55, 0.3, 3.7, 0.04)
    for s in (3.4, 5.6):
        m.ventana(s, 1.2, 1.0, 2.6, postigos=True)
    for z in (5.0, 8.9):
        for s in (1.3, 3.7, 6.1):
            m.ventana(s, z + 0.15, 1.0, 2.8, postigos=True)
        m.caja("hierro", L / 2, z - 0.16, L, 0.16, 1.45)
        m.reja(0.05, L - 0.05, z, 1.4)
        for s in (0.08, L * 0.34, L * 0.66, L - 0.08):                   # pies derechos y cartelas
            m.barra("hierro", s, z, 1.4, s, z + 3.72, 1.4, 0.045, 8)
            for lado in (-1, 1):
                if 0 < s + lado * 0.6 < L:
                    m.barra("hierro", s, z + 2.9, 1.4, s + lado * 0.6, z + 3.7, 1.4, 0.02)
        k = 0.1
        while k < L:
            m.barra("hierro", k, z + 3.45, 1.4, k + 0.18, z + 3.72, 1.4, 0.012, 4)
            m.barra("hierro", k + 0.18, z + 3.45, 1.4, k, z + 3.72, 1.4, 0.012, 4)
            k += 0.22
    m.caja("hierro", L / 2, 12.65, L, 0.1, 1.55)
    for s in (1.3, 3.7, 6.1):
        m.ventana(s, 13.1, 0.9, 1.7)
    m.caja("estuco_rojo", L / 2, alto - 0.5, L, 0.9, 0.35)
    for k in range(int(L / 0.45)):
        m.caja("crema", 0.25 + k * 0.45, alto - 0.75, 0.16, 0.25, 0.3)


def torre(m, alto, spec):
    """Torre de ladrillo claro con columnas y aleros curvos que asoma detrás de Soule College."""
    L = m.largo
    n = max(2, int(L / 4.2))
    paso = L / n
    z = 4.0
    planta = 0
    while z < alto - 3:
        for k in range(n):
            m.ventana(paso * (k + 0.5), z + 0.6, 2.0, 2.2, "blanco_piedra", "vidrio_azul")
        planta += 1
        if planta % 4 == 0:
            m.caja("blanco_piedra", L / 2, z + 3.2, L, 0.35, 0.45)
        z += 3.4
    for s in (1.0, L * 0.35, L * 0.65, L - 1.0):
        q = m.p(s, alto - 16, 0.5)
        m.lote.torno("blanco_piedra", (q.x, q.y, alto - 16), [(0.65, 0), (0.6, 14.5), (0.9, 15), (0.9, 15.4)], 16)
    for z, f in ((alto - 16.4, 0.9), (alto - 0.6, 1.5)):
        m.caja("blanco_piedra", L / 2, z, L + 0.8, 0.7, f)
    q = m.p(L * 0.45, alto - 3.5, -6.4)
    m.lote.torno("blanco_piedra", (q.x, q.y, q.z), [(7.4, 0), (7.4, 0.5), (6.9, 0.6), (6.9, 5.4), (7.9, 5.6), (7.9, 6.5)], 32)


def cuadricula(m, desde, hasta, alto, zini, planta=4.0, paso=3.1, w=1.05, h=1.7):
    z = zini
    while z + h < alto - 1.5:
        s = desde + paso / 2
        while s < hasta:
            m.ventana(s, z, w, h, "marco_oscuro", "vidrio")
            s += paso
        z += planta


def relieve_figura(m, s, z):
    """Altorrelieve de piedra sobre el zócalo de Hebert."""
    m.caja("caliza_relieve", s, z, 2.6, 0.3, 0.35)
    m.caja("caliza_relieve", s, z + 0.3, 2.2, 3.4, 0.12)
    for ds, h in ((-0.45, 2.2), (0.35, 2.7)):
        m.barra("caliza_relieve", s + ds, z + 0.3, 0.2, s + ds * 0.7, z + h, 0.22, 0.3, 8)
        q = m.p(s + ds * 0.7, z + h, 0.22)
        m.lote.torno("caliza_relieve", (q.x, q.y, q.z), [(0.12, 0), (0.22, 0.2), (0.14, 0.42)], 10)
        m.barra("caliza_relieve", s + ds * 0.7, z + h * 0.8, 0.22, s - ds * 0.4, z + h * 1.05, 0.22, 0.09, 6)


def hebert_centro(m, alto, spec):
    """Cuerpo central: zócalo de granito oscuro, ventanales verdes altos y relieves (foto c45 y capturas)."""
    L = m.largo
    m.caja("granito_oscuro", L / 2, 0, L, 2.4, 0.18)
    A, t = m.a, m.t
    for x in (8.0, 4.8, -1.5, -4.5, -7.4, -10.5):
        s = (x - A.x) / t.x
        if 0.8 < s < L - 0.8:
            m.ventana(s, 2.5, 1.15, 4.1, "verde_marco", "vidrio", 0.04)
            m.caja("verde_marco", s, 4.0, 1.15, 0.08, 0.1, 0.04)
    for x in (-15.0, 11.5):
        relieve_figura(m, (x - A.x) / t.x, 3.4)
    for x in (-19.5, 2.0):
        s = (x - A.x) / t.x
        if 0.8 < s < L - 0.8:
            m.ventana(s, 2.5, 1.15, 4.1, "verde_marco", "vidrio", 0.04)
    m.caja("cornisa", L / 2, 7.6, L, 0.35, 0.3)
    cuadricula(m, 0.6, L - 0.6, alto, 9.0)
    m.caja("cornisa", L / 2, alto - 0.6, L + 0.4, 0.8, 0.5)


def hebert_entrada(m, alto, spec):
    """Portal acristalado de tres pisos con escalinata de granito (capturas del callejón)."""
    L = m.largo
    c = L / 2
    ancho = min(5.6, L - 1.4)
    for k in range(7):
        m.caja("granito_oscuro", c, k * 0.17, min(L + 1.0, 11.0) - k * 0.45, 0.17, 3.4 - k * 0.45)
    m.caja("granito_oscuro", (c - ancho / 2) / 2, 0, c - ancho / 2, 3.9, 0.2)
    m.caja("granito_oscuro", L - (c - ancho / 2) / 2, 0, c - ancho / 2, 3.9, 0.2)
    m.caja("granito_oscuro", c, 1.1, ancho + 0.5, 9.6, 0.05)
    m.cara("vidrio", c - ancho / 2, c + ancho / 2, 1.2, 10.3, 0.08)
    for k in range(int(ancho / 1.05) + 1):
        m.caja("marco_oscuro", c - ancho / 2 + k * ancho / int(ancho / 1.05), 1.2, 0.11, 9.1, 0.16)
    for z in (1.2, 3.6, 4.4, 5.9, 7.4, 8.9, 10.3):
        m.caja("marco_oscuro", c, z, ancho, 0.11, 0.18)
    m.caja("cornisa", c, 10.7, ancho + 1.2, 0.5, 0.35)
    cuadricula(m, 0.3, L - 0.3, alto, 12.5, paso=2.4)
    if spec.get("asta"):
        q = m.p(L + 1.6, 0, 1.0)
        m.lote.barra("marco_blanco", (q.x, q.y, 4.0), (q.x, q.y, 14.5), 0.08, 0.05, 10)
        for k in range(7):                                               # bandera
            z = 13.0 + k * 0.17
            m.cara("estuco_rojo" if k % 2 == 0 else "marco_blanco", L + 1.62, L + 3.2, z, z + 0.17, 1.0)
        m.cara("cartel_azul", L + 1.62, L + 2.4, 13.6, 14.19, 1.02)


def hebert_cuadros(m, alto, spec):
    """Paño liso con dos columnas de ventanucos cuadrados (capturas del callejón)."""
    L = m.largo
    m.caja("granito_oscuro", L / 2, 0, L, 3.9, 0.2)
    for z0 in (5.6, 10.6, 15.6, 20.6, 25.6, 30.6):
        for fila in range(3):
            for s in (L * 0.55, L * 0.55 + 0.9):
                z = z0 + fila * 0.85
                m.cara("vidrio", s, s + 0.45, z, z + 0.45, 0.03)
                m.caja("cornisa", s + 0.22, z - 0.06, 0.55, 0.06, 0.08)
    m.caja("cornisa", L / 2, alto - 0.6, L + 0.3, 0.8, 0.4)


def hotel_norte(m, alto, spec):
    """Lafayette Hotel hacia S. Maestri: planta baja crema con toldos azules; ladrillo y balcones encima."""
    L = m.largo
    m.cara("crema", 0, L, 0, 4.6, 0.04)
    m.caja("crema", L / 2, 0, L, 0.9, 0.14)
    for k in range(3):
        s = L * (k + 0.5) / 3
        m.cara("vidrio", s - 1.7, s + 1.7, 0.9, 3.5, 0.08)
        for ds in (-1.7, 0, 1.7):
            m.caja("marco_oscuro", s + ds, 0.9, 0.1, 2.6, 0.12, 0.04)
        m.lote.cara("toldo", [m.p(s - 2.0, 4.05, 0.08), m.p(s + 2.0, 4.05, 0.08), m.p(s + 2.0, 3.0, 1.25), m.p(s - 2.0, 3.0, 1.25)][::-1])
        m.cara("toldo", s - 2.0, s + 2.0, 2.72, 3.0, 1.25)
        for ds in (-2.0, 2.0):
            m.lote.cara("toldo", [m.p(s + ds, 4.05, 0.08), m.p(s + ds, 3.0, 1.25), m.p(s + ds, 3.0, 0.08)])
    m.caja("crema", L / 2, 4.5, L + 0.2, 0.35, 0.3)
    z = 5.3
    piso = 0
    while z + 2.4 < alto - 1.2:
        for k in range(5):
            m.ventana(L * (k + 0.5) / 5, z, 1.25, 2.4, "marco_blanco")
            m.caja("crema", L * (k + 0.5) / 5, z + 2.6, 1.7, 0.22, 0.16)
        if piso == 0:
            m.caja("crema", L / 2, z - 0.45, L, 0.16, 1.15)
            m.reja(0.1, L - 0.1, z - 0.29, 1.08)
            for k in range(6):
                s = 0.3 + k * (L - 0.6) / 5
                m.barra("hierro", s, z - 1.0, 0.1, s, z - 0.45, 0.95, 0.035)
        piso += 1
        z += 3.7
    m.caja("cornisa", L / 2, alto - 0.7, L + 0.4, 0.8, 0.55)


def hotel_este(m, alto, spec):
    """Pared del callejón: crema, ventanas sueltas, dos puertas, bajantes, contenedores y barandilla."""
    L = m.largo
    for s, w, h in ((L * 0.35, 1.3, 2.6), (L * 0.62, 1.1, 2.5)):
        m.cara("marco_oscuro", s - w / 2, s + w / 2, 0.1, 0.1 + h, 0.04)
        m.caja("cornisa", s, 0.1 + h, w + 0.3, 0.18, 0.15)
    for z in (4.6, 8.4, 12.2, 16.0, 19.8):
        for s in (L * 0.2, L * 0.5, L * 0.82):
            if z < alto - 3:
                m.ventana(s, z, 0.8, 1.1, "crema")
    for s in (L * 0.09, L * 0.72):
        m.barra("cornisa", s, 0.2, 0.12, s, alto - 0.5, 0.12, 0.09, 8)
    for k in range(6):                                                   # contenedores
        s = L * 0.55 + k * 0.95
        if s < L - 0.6:
            m.caja("marco_oscuro", s, 0.15, 0.75, 1.1, 0.8, 0.25)
            m.caja("marco_oscuro", s, 1.25, 0.8, 0.1, 0.9, 0.2)
    m.reja(0.5, L * 0.85, 0.0, 2.3)
    m.caja("cornisa", L / 2, alto - 0.7, L + 0.3, 0.8, 0.4)
