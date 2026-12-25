"""blender -b -P gen.py : mallas del parque John Paul Jones (cañón, balas, obelisco, mástil, roca, bancos, verjas, papeleras,
fuente, porterías) -> <malla>.glb, <malla>_lod1.glb y materiales.json. Cada malla tiene el origen en su pie; el frente
(o la boca del cañón, o el largo del banco) va como se indica en cada función. Las coloca colocar.py."""
import json
import math
import random
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector, noise

AQUI = Path(__file__).parent
REG = json.loads((AQUI / "regiones.json").read_text())
V = Vector
rng = random.Random(1916)

MATS = {
    "parque_piedra": {"tipo": "opaco", "color": "tex/parque.png", "normal": "tex/parque_n.png", "rugosidad": "tex/parque_r.png", "metal": 0.0},
    "parque_metal": {"tipo": "opaco", "color": "tex/parque.png", "normal": "tex/parque_n.png", "rugosidad": 0.42, "metal": 0.45},
    "parque_red": {"tipo": "recortado", "color": "tex/parque_red.png", "rugosidad": 0.6, "metal": 0.0},
}
NOMBRES = list(MATS)
PIEDRA, METAL, RED = 0, 1, 2


class Malla:
    def __init__(self):
        self.v, self.n, self.f, self.uv, self.mat, self.suave = [], [], [], [], [], []

    def poli(self, pts, uvs, mat, normales=None):
        k = len(self.v)
        self.v += [V(p) for p in pts]
        self.n += [tuple(V(n).normalized()) for n in normales] if normales else [(0.0, 0.0, 0.0)] * len(pts)
        self.f.append(tuple(range(k, k + len(pts))))
        self.uv.append(uvs)
        self.mat.append(mat)
        self.suave.append(normales is not None)

    def quad(self, q, reg, mat=PIEDRA, normales=None, ajustar=False, uv0=None):
        """q = 4 puntos (abajo izq, abajo der, arriba der, arriba izq). La textura va a escala real dentro de su región
        (si la cara no cabe, se parte); con ajustar=True la región entera se estira a la cara (placas, banderas)."""
        x, y, w, h, mw, mh = REG[reg]
        q = [V(p) for p in q]
        ancho = max((q[1] - q[0]).length, (q[2] - q[3]).length)
        alto = max((q[3] - q[0]).length, (q[2] - q[1]).length)
        nu = 1 if ajustar else max(1, math.ceil(ancho / (mw * .98)))
        nv = 1 if ajustar else max(1, math.ceil(alto / (mh * .98)))
        du, dv = (1.0, 1.0) if ajustar else (ancho / nu / mw, alto / nv / mh)
        du, dv = min(du, .99), min(dv, .99)

        def p(a, b, lst):
            lo = lst[0].lerp(lst[1], a)
            hi = lst[3].lerp(lst[2], a)
            return lo.lerp(hi, b)

        for i in range(nu):
            for j in range(nv):
                c = [(i / nu, j / nv), ((i + 1) / nu, j / nv), ((i + 1) / nu, (j + 1) / nv), (i / nu, (j + 1) / nv)]
                if ajustar:
                    ou = ov = 0.003
                    du = dv = 0.994
                elif uv0 is not None:
                    ou, ov = min(uv0[0] % 1.0, 1 - du), min(uv0[1] % 1.0, 1 - dv)
                else:
                    ou, ov = rng.random() * (1 - du), rng.random() * (1 - dv)
                uvs = []
                for a, b in ((0, 0), (1, 0), (1, 1), (0, 1)):
                    U, Vv = ou + a * du, ov + b * dv
                    uvs.append(((x + U * w) / 2048, 1 - (y + (1 - Vv) * h) / 2048))
                nn = [p(a, b, [V(n) for n in normales]) for a, b in c] if normales else None
                self.poli([p(a, b, q) for a, b in c], uvs, mat, nn)

    def caja(self, centro, tam, reg, mat=PIEDRA, giro=0.0, abajo=False):
        self.tronco(centro, tam[:2], tam[:2], tam[2], reg, mat, giro, abajo=abajo, centrada=True)

    def tronco(self, base, abajo_t, arriba_t, alto, reg, mat=PIEDRA, giro=0.0, abajo=False, centrada=False, tapa=True):
        """Tronco de pirámide rectangular; base = centro de la cara de abajo (o el centro si centrada)."""
        c = V(base) - (V((0, 0, alto / 2)) if centrada else V((0, 0, 0)))
        R = Matrix.Rotation(math.radians(giro), 3, "Z")

        def esq(t, z):
            a, b = t[0] / 2, t[1] / 2
            return [c + R @ V((sx * a, sy * b, z)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]

        e0, e1 = esq(abajo_t, 0), esq(arriba_t, alto)
        for i in range(4):
            j = (i + 1) % 4
            self.quad((e0[i], e0[j], e1[j], e1[i]), reg, mat)
        if tapa:
            self.quad((e1[0], e1[1], e1[2], e1[3]), reg, mat)
        if abajo:
            self.quad((e0[3], e0[2], e0[1], e0[0]), reg, mat)

    def revolucion(self, perfil, lados, reg, mat, origen=(0, 0, 0), eje="Z", suave=True):
        """perfil = [(t a lo largo del eje, radio)]."""
        o = V(origen)
        base = {"Z": (V((1, 0, 0)), V((0, 1, 0)), V((0, 0, 1))), "X": (V((0, 1, 0)), V((0, 0, 1)), V((1, 0, 0))),
                "Y": (V((0, 0, 1)), V((1, 0, 0)), V((0, 1, 0)))}[eje]
        u, w, t = base
        for i in range(len(perfil) - 1):
            (a0, r0), (a1, r1) = perfil[i], perfil[i + 1]
            pend = V((a1 - a0, r0 - r1)).normalized()          # normal del perfil: (radial, axial)
            for k in range(lados):
                p0, p1 = 2 * math.pi * k / lados, 2 * math.pi * (k + 1) / lados
                d0, d1 = u * math.cos(p0) + w * math.sin(p0), u * math.cos(p1) + w * math.sin(p1)
                n0, n1 = d0 * pend.x + t * pend.y, d1 * pend.x + t * pend.y
                q = (o + t * a0 + d0 * r0, o + t * a0 + d1 * r0, o + t * a1 + d1 * r1, o + t * a1 + d0 * r1)
                if r0 < 1e-4:
                    q = (o + t * a0 + d0 * 1e-4, o + t * a0 + d1 * 1e-4, q[2], q[3])
                uv0 = (k * 0.37 % 0.6, i * 0.23 % 0.5)
                self.quad(q, reg, mat, (n0, n1, n1, n0) if suave else None, uv0=uv0)

    def tubo(self, a, b, r, lados, reg, mat=METAL, r1=None):
        a, b = V(a), V(b)
        t = (b - a).normalized()
        u = t.orthogonal().normalized()
        w = t.cross(u)
        r1 = r if r1 is None else r1
        for k in range(lados):
            p0, p1 = 2 * math.pi * k / lados, 2 * math.pi * (k + 1) / lados
            d0, d1 = u * math.cos(p0) + w * math.sin(p0), u * math.cos(p1) + w * math.sin(p1)
            self.quad((a + d0 * r, a + d1 * r, b + d1 * r1, b + d0 * r1), reg, mat, (d0, d1, d1, d0), uv0=(k * .13, .1))

    def exportar(self, nombre):
        me = bpy.data.meshes.new(nombre)
        me.from_pydata([tuple(p) for p in self.v], [], self.f)
        uvl = me.uv_layers.new(name="UVMap")
        uvl.data.foreach_set("uv", [c for cara in self.uv for par in cara for c in par])
        usados = sorted(set(self.mat))
        for i in usados:
            n = NOMBRES[i]
            me.materials.append(bpy.data.materials.get(n) or bpy.data.materials.new(n))
        me.polygons.foreach_set("material_index", [usados.index(m) for m in self.mat])
        me.polygons.foreach_set("use_smooth", self.suave)
        me.update()
        me.normals_split_custom_set_from_vertices(self.n)
        o = bpy.data.objects.new(nombre, me)
        bpy.context.scene.collection.objects.link(o)
        bpy.ops.object.select_all(action="DESELECT")
        o.select_set(True)
        bpy.ops.export_scene.gltf(filepath=str(AQUI / f"{nombre}.glb"), export_format="GLB", use_selection=True, export_yup=True,
                                  export_image_format="NONE", export_animations=False)
        tri = sum(len(f) - 2 for f in self.f)
        bpy.data.objects.remove(o)
        return tri


# ------------------------------------------------------------------ cañón Rodman de 20 pulgadas (boca hacia +x)
def canon(lod):
    m = Malla()
    L = 28 if lod == 0 else 12
    EJE = 1.45
    perfil = [(-2.62, 1e-4), (-2.60, .17), (-2.52, .24), (-2.44, .19), (-2.38, .22), (-2.36, .62), (-2.30, .74), (-2.18, .755),
              (-2.14, .805), (-1.5, .815), (-.55, .815), (.1, .775), (.8, .68), (1.6, .575), (2.4, .49), (3.05, .44), (3.28, .435),
              (3.45, .475), (3.55, .48), (3.57, .44), (3.57, .255)]
    m.revolucion(perfil, L, "canon", METAL, (0, 0, EJE), "X")
    m.revolucion([(3.57, .255), (2.9, .254), (2.9, 1e-4)], L, "hierro", PIEDRA, (0, 0, EJE), "X", suave=False)
    for s in (-1, 1):
        m.revolucion([(0, .27), (.24, .27), (.27, .235), (.27, 1e-4)], 16 if lod == 0 else 8, "canon", METAL,
                     (0, 0, EJE), "Y", suave=False) if s > 0 else None
        m.tubo((0, s * .7, EJE), (0, s * 1.02, EJE), .27, 16 if lod == 0 else 8, "canon")
        m.revolucion([(0, 1e-4), (0, .27)] if s < 0 else [(0, .27), (0, 1e-4)], 16 if lod == 0 else 8, "canon", METAL,
                     (0, s * 1.02, EJE), "Y", suave=False)
        # cureña: dos gualderas triangulares de hierro remachado
        cara = [(-2.25, .12), (.78, .12), (.40, 1.50), (-.36, 1.50)]
        for dy, orden in ((.99, 1), (.88, -1)):
            q = [V((x, s * dy, z)) for x, z in cara]
            if orden * s < 0:
                q = [q[1], q[0], q[3], q[2]]
            m.quad(q, "hierro", METAL)
        for i in range(4):
            a, b = cara[i], cara[(i + 1) % 4]
            m.quad((V((a[0], s * .88, a[1])), V((a[0], s * .99, a[1])), V((b[0], s * .99, b[1])), V((b[0], s * .88, b[1]))), "hierro", METAL)
            if lod == 0 and i != 3 or lod == 0:
                n = int(math.hypot(b[0] - a[0], b[1] - a[1]) / .24)
                for k in range(n):
                    t = (k + .5) / n
                    px, pz = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
                    px, pz = px + (-.33 - px) * .07, pz + (.75 - pz) * .09
                    m.revolucion([(0, .032), (.022, .02), (.024, 1e-4)] if s > 0 else [(-.024, 1e-4), (-.022, .02), (0, .032)], 6,
                                 "hierro", METAL, (px, s * .99, pz), "Y", suave=False)
    for x in (-1.6, .35):
        m.caja((x, 0, .35), (.16, 1.8, .14), "hierro", METAL)
    m.tronco((-.7, 0, 0), (4.5, 2.6), (4.4, 2.5), .12, "hormigon")
    return m


def bola(m, c, r, lod):
    n = 7 if lod == 0 else 4
    perfil = [(-r * math.cos(math.pi * i / n), r * math.sin(math.pi * i / n) if 0 < i < n else 1e-4) for i in range(n + 1)]
    lados = 14 if lod == 0 else 8
    u, w = V((1, 0, 0)), V((0, 1, 0))
    for i in range(n):
        for k in range(lados):
            q, nn = [], []
            for a, b in ((i, k), (i, k + 1), (i + 1, k + 1), (i + 1, k)):
                t, rr = perfil[a]
                ang = 2 * math.pi * b / lados
                d = u * math.cos(ang) * rr + w * math.sin(ang) * rr + V((0, 0, t))
                q.append(V(c) + d)
                nn.append(d)
            m.quad(q, "canon", METAL, nn, uv0=(k * .07, i * .09))


def balas_fila(lod):                       # nueve en línea (a lo largo de y)
    m = Malla()
    for i in range(9):
        bola(m, (0, (i - 4) * .53, .33), .254, lod)
    m.caja((0, 0, .04), (.66, 4.95, .08), "hormigon")
    return m


def balas_monton(lod):
    m = Malla()
    r = .254
    for i in range(3):
        for j in range(2):
            bola(m, ((i - 1) * 2 * r, (j - .5) * 2 * r, .08 + r), r, lod)
    for i in range(2):
        bola(m, ((i - .5) * 2 * r, 0, .08 + r + r * 1.42), r, lod)
    m.caja((0, 0, .04), (1.75, 1.25, .08), "hormigon")
    return m


# ------------------------------------------------------------------ obelisco de la Dover Patrol (frente hacia +x), 22,86 m
def bloques(m, z0, z1, ab, ar, hiladas, por_cara):
    """Fábrica de sillería: cada sillar es una cara propia con su junta rehundida."""
    J = .012
    for h in range(hiladas):
        t0, t1 = h / hiladas, (h + 1) / hiladas
        a0 = V((ab[0] + (ar[0] - ab[0]) * t0, ab[1] + (ar[1] - ab[1]) * t0))
        a1 = V((ab[0] + (ar[0] - ab[0]) * t1, ab[1] + (ar[1] - ab[1]) * t1))
        za, zb = z0 + (z1 - z0) * t0, z0 + (z1 - z0) * t1
        # junta: un zócalo rehundido detrás
        m.tronco((0, 0, za), (a0.x - 2 * J, a0.y - 2 * J), (a1.x - 2 * J, a1.y - 2 * J), zb - za, "hormigon", tapa=False)
        for cara in range(4):
            def punto(s, z, t):
                a = a0.lerp(a1, t)
                if cara == 0:
                    return V((a.x / 2, (s - .5) * a.y, z))
                if cara == 1:
                    return V(((.5 - s) * a.x, a.y / 2, z))
                if cara == 2:
                    return V((-a.x / 2, (.5 - s) * a.y, z))
                return V(((s - .5) * a.x, -a.y / 2, z))

            n = por_cara if por_cara > 1 else 1
            cortes = [0.0] + [min(.97, max(.03, (i + (.5 if h % 2 else 0)) / n)) for i in range(0 if h % 2 else 1, n)] + [1.0]
            ancho = (a0.y if cara in (0, 2) else a0.x)
            for s0, s1 in zip(cortes, cortes[1:]):
                e = J / 2 / ancho
                m.quad((punto(s0 + e, za + J, t0), punto(s1 - e, za + J, t0), punto(s1 - e, zb, t1), punto(s0 + e, zb, t1)), "granito")
        m.quad((V((-a1.x / 2, -a1.y / 2, zb)), V((a1.x / 2, -a1.y / 2, zb)), V((a1.x / 2, a1.y / 2, zb)), V((-a1.x / 2, a1.y / 2, zb))), "granito")


def obelisco(lod):
    m = Malla()
    bloques(m, -.3, .55, (7.1, 6.9), (7.1, 6.9), 1, 6)
    bloques(m, .55, 1.25, (6.7, 6.5), (6.7, 6.5), 1, 5)
    bloques(m, 1.25, 4.75, (5.9, 5.6), (4.7, 4.4), 5, 4)          # pedestal ataludado
    for giro in (0, 90, 180, 270):                                # resaltos centrales de cada cara
        R = Matrix.Rotation(math.radians(giro), 3, "Z")
        d0, d1, an = (5.9 / 2, 4.7 / 2, 2.6) if giro in (0, 180) else (5.6 / 2, 4.4 / 2, 2.4)
        q = [R @ V((d0 + .14, -an / 2, 1.25)), R @ V((d0 + .14, an / 2, 1.25)), R @ V((d1 + .24, an / 2, 4.9)), R @ V((d1 + .24, -an / 2, 4.9))]
        m.quad(q, "granito")
        atras = [R @ V((d0 - .3, -an / 2, 1.25)), R @ V((d0 - .3, an / 2, 1.25)), R @ V((d1 - .3, an / 2, 4.9)), R @ V((d1 - .3, -an / 2, 4.9))]
        m.quad((atras[0], q[0], q[3], atras[3]), "granito")
        m.quad((q[1], atras[1], atras[2], q[2]), "granito")
        m.quad((q[3], q[2], atras[2], atras[3]), "granito")
        if giro == 0:                                             # lápida con la inscripción y su marco
            def pt(y, z, mas):
                t = (z - 1.25) / 3.65
                return V((d0 + .14 + (d1 + .24 - d0 - .14) * t + mas, y, z))
            m.quad((pt(-.62, 1.85, .012), pt(.62, 1.85, .012), pt(.62, 3.65, .012), pt(-.62, 3.65, .012)), "insc_frente", ajustar=True)
            for ya, yb, za, zb in ((-.78, -.62, 1.7, 3.8), (.62, .78, 1.7, 3.8), (-.62, .62, 3.65, 3.8), (-.62, .62, 1.7, 1.85)):
                q2 = [pt(ya, za, .07), pt(yb, za, .07), pt(yb, zb, .07), pt(ya, zb, .07)]
                b2 = [pt(ya, za, 0), pt(yb, za, 0), pt(yb, zb, 0), pt(ya, zb, 0)]
                m.quad(q2, "granito")
                for i in range(4):
                    j = (i + 1) % 4
                    m.quad((b2[i], b2[j], q2[j], q2[i]), "granito")
    bloques(m, 4.75, 5.35, (4.85, 4.55), (4.85, 4.55), 1, 3)
    bloques(m, 5.35, 5.95, (3.9, 3.7), (3.9, 3.7), 1, 3)
    bloques(m, 5.95, 6.45, (3.3, 3.1), (3.3, 3.1), 1, 2)
    m.tronco((0, 0, 6.45), (3.0, 2.85), (2.45, 2.32), .5, "granito")
    bloques(m, 6.95, 21.9, (2.45, 2.32), (1.45, 1.37), 17, 2)      # fuste
    m.tronco((0, 0, 21.9), (1.6, 1.52), (1.6, 1.52), .2, "granito")
    m.tronco((0, 0, 22.1), (1.5, 1.42), (.04, .04), .76, "cobre", METAL)
    return m


def plaza(lod):                      # plataforma de losas alrededor del obelisco, con bordillo de granito
    m = Malla()
    m.tronco((0, 0, -.5), (13.0, 13.0), (13.0, 13.0), .5, "losas")
    for x, y, w, h in ((0, 6.62, 13.5, .25), (0, -6.62, 13.5, .25), (6.62, 0, .25, 13.0), (-6.62, 0, .25, 13.0)):
        m.tronco((x, y, -.5), (w, h), (w, h), .53, "granito")
    return m


# ------------------------------------------------------------------ mástil del USS Daniel (21,34 m), banderas hacia +x
def bandera(m, asta, ancho, alto, reg, caida, lod):
    n = 10 if lod == 0 else 4
    pts = []
    for i in range(n + 1):
        t = i / n
        onda = math.sin(t * 7.5 + asta.z) * .14 * t * ancho
        z = -caida * t ** 1.5 * ancho
        pts.append((asta + V((t * ancho * .96, onda, z - alto)), asta + V((t * ancho * .96, onda, z))))
    x, y, w, h = REG[reg][:4]
    for i in range(n):
        for dorso in (False, True):
            q = [pts[i][0], pts[i + 1][0], pts[i + 1][1], pts[i][1]]
            us = [i / n, (i + 1) / n, (i + 1) / n, i / n]
            vs = [0, 0, 1, 1]
            uv = [((x + .5 + u * (w - 1)) / 2048, 1 - (y + .5 + (1 - v) * (h - 1)) / 2048) for u, v in zip(us, vs)]
            if dorso:
                q = [p + V((0, .006, 0)) for p in q][::-1]
                uv = uv[::-1]
            m.poli(q, uv, PIEDRA)


def mastil(lod):
    m = Malla()
    L = 14 if lod == 0 else 6
    m.tronco((0, 0, -.2), (2.0, 2.0), (1.9, 1.9), .4, "hormigon")
    m.tronco((0, 0, .2), (1.3, 1.3), (1.15, 1.15), .42, "granito")
    m.quad((V((1.30, -.34, .215)), V((1.30, .34, .215)), V((.70, .34, .34)), V((.70, -.34, .34))), "placa_mastil", METAL, ajustar=True)
    m.tronco((1.0, 0, -.2), (.66, .76), (.62, .72), .40, "hormigon")
    m.revolucion([(.6, .24), (.75, .24), (.8, .19), (9, .165), (17, .115), (17.05, .14), (17.25, .14), (17.3, .085), (21.1, .05),
                  (21.14, .09), (21.24, .11), (21.34, 1e-4)], L, "blanco", PIEDRA)
    m.tubo((0, -2.9, 16.3), (0, 0, 16.3), .045, 8, "blanco", PIEDRA, .085)
    m.tubo((0, 0, 16.3), (0, 2.9, 16.3), .085, 8, "blanco", PIEDRA, .045)
    m.tubo((.1, 0, 12.4), (2.6, 0, 14.6), .07, 8, "blanco", PIEDRA, .045)          # pico de cangreja
    for s in (-1, 1):
        m.tubo((0, s * 2.75, 16.3), (0, 0, 19.6), .012, 4, "hierro")               # obenques de la verga
        m.tubo((0, s * 2.75, 16.3), (.12, s * .32, 1.1), .009, 3, "blanco", PIEDRA)  # drizas
    m.tubo((2.55, 0, 14.55), (.2, 0, 1.4), .009, 3, "blanco", PIEDRA)
    bandera(m, V((.1, 0, 20.9)), 2.7, 1.55, "bandera_us", .22, lod)
    bandera(m, V((.05, -2.6, 16.15)), 1.5, .95, "bandera_navy", .35, lod)
    bandera(m, V((.05, 2.6, 16.15)), 1.5, .95, "bandera_ny", .35, lod)
    return m


# ------------------------------------------------------------------ peñasco con la placa de 1916 (placa hacia +x)
def roca(lod):
    m = Malla()
    n, lados = (16, 28) if lod == 0 else (8, 12)

    def punto(i, k):
        th, fi = math.pi * i / n * .80, 2 * math.pi * k / lados
        d = V((math.sin(th) * math.cos(fi), math.sin(th) * math.sin(fi), math.cos(th)))
        f = 1 + .20 * noise.noise(d * 1.7 + V((3, 1, 2))) + .09 * noise.noise(d * 4.3) + .045 * noise.noise(d * 9.0)
        p = V((d.x * .80 * f, d.y * .98 * f, .62 + d.z * .98 * f))
        if p.x > .58:
            p.x = .58 + (p.x - .58) * .06
        p.z = max(p.z, -.15)
        return p

    x0, y0, w, h = REG["roca"][:4]
    tri = lambda a: .004 + .992 * (1 - abs(a % 2 - 1))
    for i in range(n):
        for k in range(lados):
            ids = ((i + 1, k), (i + 1, k + 1), (i, k + 1), (i, k))
            uv = [((x0 + tri(kk / lados * 4) * w) / 2048, 1 - (y0 + tri(ii / n * 1.6) * h) / 2048) for ii, kk in ids]
            m.poli([punto(*c) for c in ids], uv, PIEDRA)
    m.quad((V((.625, -.47, .50)), V((.625, .47, .50)), V((.615, .47, 1.20)), V((.615, -.47, 1.20))), "placa_roca", METAL, ajustar=True)
    return m


# ------------------------------------------------------------------ mobiliario
def banco(lod):                      # 2,4 m a lo largo de x; el que se sienta mira a +y
    m = Malla()
    for x in (-1.05, 0, 1.05):
        m.tronco((x, .12, 0), (.11, .16), (.10, .12), .43, "hormigon")
        m.tronco((x, -.23, 0), (.11, .15), (.10, .10), .62, "hormigon")
        m.quad((V((x - .05, -.28, .62)), V((x + .05, -.28, .62)), V((x + .05, -.40, .93)), V((x - .05, -.40, .93))), "hormigon")
        m.quad((V((x - .05, -.19, .62)), V((x - .05, -.32, .93)), V((x + .05, -.32, .93)), V((x + .05, -.19, .62))), "hormigon")
        for s in (-.05, .05):
            q = [V((x + s, -.28, .62)), V((x + s, -.19, .62)), V((x + s, -.32, .93)), V((x + s, -.40, .93))]
            m.quad(q if s > 0 else q[::-1], "hormigon")
        m.caja((x, -.03, .40), (.09, .50, .07), "hormigon")
    for y in (-.13, .02, .17):
        m.caja((0, y, .455), (2.4, .125, .04), "verde")
    for z, y in ((.66, -.245), (.83, -.315)):
        m.caja((0, y, z), (2.4, .04, .125), "verde")
    return m


def verja(lod):                      # tramo de 2 m a lo largo de x, 1,1 m de alto
    m = Malla()
    if lod:
        x0, y0 = 0, 512
        uv = [(0.002, 1 - 1023.5 / 1024), (.998, 1 - 1023.5 / 1024), (.998, 1 - 512.5 / 1024), (0.002, 1 - 512.5 / 1024)]
        for s in (1, -1):
            q = [V((-s, s * .004, 0)), V((s, s * .004, 0)), V((s, s * .004, 1.1)), V((-s, s * .004, 1.1))]
            m.poli(q, uv, RED)
        return m
    for k in range(14):
        x = -1 + (k + .5) * 2 / 14
        m.tubo((x, 0, -.05), (x, 0, 1.06), .011, 4, "hierro")
        m.revolucion([(1.06, .02), (1.11, 1e-4)], 4, "hierro", METAL, (x, 0, 0), suave=False)
    for z in (.14, .96):
        m.caja((0, 0, z), (2.0, .028, .035), "hierro", METAL)
    m.caja((-1, 0, .52), (.05, .05, 1.16), "hierro", METAL)
    return m


def papelera(lod):                   # cesta de alambre verde de Parques
    m = Malla()
    lados = 14 if lod == 0 else 8
    for k in range(lados):
        a0, a1 = 2 * math.pi * k / lados, 2 * math.pi * (k + 1) / lados
        q = [V((.25 * math.cos(a0), .25 * math.sin(a0), .03)), V((.25 * math.cos(a1), .25 * math.sin(a1), .03)),
             V((.31 * math.cos(a1), .31 * math.sin(a1), .86)), V((.31 * math.cos(a0), .31 * math.sin(a0), .86))]
        u0, u1 = (512 + 512 * k / lados) / 1024, (512 + 512 * (k + 1) / lados) / 1024
        uv = [(u0, 1 - 255 / 1024), (u1, 1 - 255 / 1024), (u1, 1 - 1 / 1024), (u0, 1 - 1 / 1024)]
        m.poli(q, uv, RED)
        m.tubo(q[3], q[2], .016, 5, "verde", PIEDRA)
        m.tubo(q[0], q[1], .014, 4, "verde", PIEDRA)
    return m


def fuente(lod):                     # bebedero de hormigón
    m = Malla()
    L = 16 if lod == 0 else 8
    m.tronco((0, 0, -.1), (.8, .8), (.78, .78), .16, "hormigon")
    m.revolucion([(.06, .17), (.2, .13), (.66, .115), (.76, .2), (.84, .255), (.9, .255), (.9, .21), (.85, .17), (.83, 1e-4)], L,
                 "hormigon", PIEDRA)
    m.tubo((.13, 0, .84), (.13, 0, .94), .016, 6, "hierro")
    m.tubo((.13, 0, .94), (.08, 0, .97), .016, 6, "hierro")
    return m


def porteria(lod):                   # de fútbol, 7,3 x 2,4 m, boca hacia +x
    m = Malla()
    L = 8 if lod == 0 else 5
    an, al, fondo = 3.66, 2.44, 1.7
    for s in (-1, 1):
        m.tubo((0, s * an, -.1), (0, s * an, al), .06, L, "blanco", PIEDRA)
        m.tubo((0, s * an, al), (-.8, s * an, al), .025, 5, "blanco", PIEDRA)
        m.tubo((-.8, s * an, al), (-fondo, s * an, 0), .025, 5, "blanco", PIEDRA)
    m.tubo((0, -an - .06, al), (0, an + .06, al), .06, L, "blanco", PIEDRA)
    m.tubo((-fondo, -an, .03), (-fondo, an, .03), .025, 5, "blanco", PIEDRA)

    def red(q):
        a, b = max((V(q[1]) - V(q[0])).length, .1) / 1.5, max((V(q[3]) - V(q[0])).length, .1) / 1.5
        nu, nv = math.ceil(a), math.ceil(b)
        for i in range(nu):
            for j in range(nv):
                def p(u, v):
                    return V(q[0]).lerp(V(q[1]), u).lerp(V(q[3]).lerp(V(q[2]), u), v)
                u1, v1 = min(1, a - i), min(1, b - j)
                c = [p(i / a, j / b), p((i + u1) / a, j / b), p((i + u1) / a, (j + v1) / b), p(i / a, (j + v1) / b)]
                uv = [(U * .5, 1 - (512 - Vv * 512) / 1024) for U, Vv in ((0, 0), (u1, 0), (u1, v1), (0, v1))]
                m.poli(c, uv, RED)

    red(((-.8, -an, al), (-.8, an, al), (-fondo, an, 0), (-fondo, -an, 0))[::-1])
    red(((0, -an, al), (0, an, al), (-.8, an, al), (-.8, -an, al)))
    for s in (-1, 1):
        red(((-fondo, s * an, 0), (0, s * an, 0), (0, s * an, al), (-.8, s * an, al)))
    return m


def palos_rugby(lod):                # palos de fútbol americano en H
    m = Malla()
    L = 8 if lod == 0 else 5
    for s in (-1, 1):
        m.tubo((0, s * 2.82, -.1), (0, s * 2.82, 9.1), .065, L, "blanco", PIEDRA, .045)
    m.tubo((0, -2.82, 3.05), (0, 2.82, 3.05), .06, L, "blanco", PIEDRA)
    return m


PIEZAS = {"canon_rodman": canon, "balas_fila": balas_fila, "balas_monton": balas_monton, "obelisco_dover": obelisco,
          "plaza_obelisco": plaza, "mastil_1980": mastil, "roca_1776": roca, "banco": banco, "verja_2m": verja,
          "papelera": papelera, "fuente_beber": fuente, "porteria": porteria, "palos_futbol": palos_rugby}
SIN_LOD = {"obelisco_dover", "plaza_obelisco", "palos_futbol"}

bpy.ops.wm.read_factory_settings(use_empty=True)
tri = {}
for nombre, fn in PIEZAS.items():
    tri[nombre] = [fn(0).exportar(nombre)]
    if nombre not in SIN_LOD:
        tri[nombre].append(fn(1).exportar(nombre + "_lod1"))
    print("PIEZA", nombre, tri[nombre])
(AQUI / "materiales.json").write_text(json.dumps(MATS, indent=1))
(AQUI / "piezas.json").write_text(json.dumps(tri))
