"""blender -b -t 3 -P gen.py -- [nombres...] : árboles, setos, arbusto y hiedra (nivel 0, 1 y 2).

Cada árbol se genera a su medida: tronco y ramas en tubos, hoja en ramillos recortados (tex/ramillos.png, 4x4) doblados
por el nervio. El color de vértice lleva la oclusión de dentro de la copa. El nivel 2 son tres láminas cruzadas con el propio
árbol renderizado (tex/lejos.png, 8x8). Se escribe a un temporal y se sustituye, para no dejar nada a medias.
"""
import json
import math
import os
import random
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

AQUI = Path(__file__).parent
TEX = AQUI / "tex"
TRA = AQUI / "_trabajo"
TRA.mkdir(exist_ok=True)
SOLO = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
Z = Vector((0, 0, 1))
AUREO = 2.39996

# H alto, R radio de copa, r radio del tronco, hb altura de la cruz, n ramillos, lado del ramillo (m), celdas del atlas
ARBOL = {
    # plátanos jóvenes de acera, con tutor (HAER, septiembre de 1981)
    "platano_joven_a": dict(porte="guia", H=5.5, R=1.50, r=.058, hb=2.25, n=950, lado=.34, hojas=[0, 1, 3, 3], grumos=34, corteza=0, tutor=True),
    "platano_joven_b": dict(porte="guia", H=5.1, R=1.40, r=.050, hb=2.15, n=820, lado=.33, hojas=[1, 2, 3, 3], grumos=30, corteza=0, tutor=True),
    "platano_joven_c": dict(porte="guia", H=5.9, R=1.68, r=.066, hb=2.40, n=1100, lado=.35, hojas=[0, 1, 1, 3], grumos=38, corteza=0, tutor=True),
    # plátanos ya formados
    "platano_formado_a": dict(porte="guia", H=6.8, R=2.05, r=.11, hb=2.5, n=1450, lado=.44, hojas=[0, 0, 1, 2], grumos=46, corteza=0),
    "platano_formado_b": dict(porte="copa", H=7.4, R=2.9, r=.17, hb=2.6, n=1750, lado=.54, hojas=[0, 1, 1, 2], grumos=60, corteza=0),
    # copas redondas y recortadas de Huntington Park (vista de c. 1960): tronco corto en varios brazos
    "redondo_p": dict(porte="recortado", H=5.3, R=2.3, r=.13, hb=1.9, n=1500, lado=.45, hojas=[4, 5, 6], grumos=56, corteza=1),
    "redondo_m": dict(porte="recortado", H=6.5, R=3.1, r=.18, hb=2.1, n=1900, lado=.55, hojas=[4, 5, 6], grumos=72, corteza=1),
    "redondo_g": dict(porte="recortado", H=7.6, R=3.95, r=.23, hb=2.3, n=2150, lado=.66, hojas=[4, 5, 6], grumos=88, corteza=1),
    # frondosos de la plaza, la catedral y la mansión (especie sin probar)
    "frondoso_m": dict(porte="copa", H=6.2, R=2.9, r=.15, hb=2.2, n=1500, lado=.60, hojas=[7, 8, 9], grumos=55, corteza=2),
    "frondoso_g": dict(porte="copa", H=8.4, R=4.4, r=.24, hb=2.5, n=2000, lado=.80, hojas=[7, 8, 9], grumos=80, corteza=2),
    "frondoso_xg": dict(porte="copa", H=9.2, R=5.8, r=.31, hb=2.6, n=2250, lado=.98, hojas=[7, 8, 9], grumos=100, corteza=2),
    # árbol alto y estrecho junto a Cathedral House
    "alto": dict(porte="guia", H=13.0, R=3.0, r=.22, hb=3.0, n=2100, lado=.66, hojas=[7, 8, 9], grumos=80, corteza=2),
    # arbolillos ante el Sing Fat
    "arbolillo_a": dict(porte="copa", H=4.5, R=1.4, r=.05, hb=2.2, n=480, lado=.40, hojas=[15], grumos=20, corteza=2),
    "arbolillo_b": dict(porte="recortado", H=3.5, R=1.2, r=.055, hb=1.7, n=600, lado=.30, hojas=[4, 5], grumos=26, corteza=1),
}
MATA = {"arbusto_tiesto": dict(H=1.2, R=.58, n=260, lado=.24, hojas=[4, 6, 11])}
SETO = {"seto_a": dict(ancho=.9, alto=1.2)}   # módulo de 1 m de largo
ORDEN = list(ARBOL)


# ------------------------------------------------------------------ malla
class Malla:
    def __init__(self):
        self.v, self.f, self.uv, self.mat, self.n, self.c = [], [], [], [], [], []

    def cara(self, ids, uvs, mat):
        self.f.append(ids)
        self.uv.append(uvs)
        self.mat.append(mat)

    def punto(self, p, n, oc=1.0):
        self.v.append(Vector(p))
        self.n.append(tuple(Vector(n).normalized()))
        self.c.append(oc)
        return len(self.v) - 1

    def tubo(self, pts, rads, lados, tira, oc=1.0):
        t0 = (pts[1] - pts[0]).normalized()
        u = t0.orthogonal().normalized()
        rep = max(1, int(round(2 * math.pi * rads[0] / .8)))        # veces que da la vuelta la tira de corteza
        porv = max(3, math.ceil(lados / rep))
        lados = porv * rep
        base = len(self.v)
        for i, p in enumerate(pts):
            t = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
            u = (u - t * u.dot(t)).normalized()
            w = t.cross(u)
            for k in range(lados + 1):
                a = 2 * math.pi * (k % lados) / lados
                d = u * math.cos(a) + w * math.sin(a)
                self.punto(p + d * rads[i], d, oc)
        l0 = 0.0
        for i in range(len(pts) - 1):
            l1 = l0 + (pts[i + 1] - pts[i]).length / 3.2
            for k in range(lados):
                a, b = base + i * (lados + 1) + k, base + (i + 1) * (lados + 1) + k
                u0 = (tira + .004 + .992 * (k % porv) / porv) / 4
                u1 = (tira + .004 + .992 * (k % porv + 1) / porv) / 4
                self.cara((a, a + 1, b + 1, b), ((u0, l0), (u1, l0), (u1, l1), (u0, l1)), 0)
            l0 = l1

    def ramillo(self, pie, eje, normal, lado_m, celda, centro, oc, rng, plano=False, mat=1, suave=.75):
        eje = eje.normalized()
        lado = eje.cross(normal)
        if lado.length < 1e-3:
            lado = eje.orthogonal()
        lado.normalize()
        alto = lado.cross(eje).normalized()
        if alto.z < 0:
            alto, lado = -alto, -lado
        ala = 0 if plano else lado_m * rng.uniform(.10, .22)
        caida = lado_m * rng.uniform(.03, .18)
        cx, cy = celda % 4, celda // 4
        us = [cx / 4 + .002, cx / 4 + .125, (cx + 1) / 4 - .002]
        v0, v1 = 1 - (cy + 1) / 4 + .002, 1 - cy / 4 - .002
        columnas = (0, 2) if plano else (0, 1, 2)
        base = len(self.v)
        for j in range(2):
            for i in columnas:
                p = pie + lado * lado_m * (i - 1) / 2 + eje * lado_m * j - alto * (ala if i != 1 else 0) - Z * caida * j
                n = p - centro
                n = n.normalized() * suave + Z * .35 + alto * .4 + lado * (.25 * (i - 1))
                self.punto(p, n, oc)
        m = len(columnas)
        for i in range(m - 1):
            a = base + i
            cara = (a, a + 1, a + m + 1, a + m)
            ua, ub = us[columnas[i]], us[columnas[i + 1]]
            uvs = ((ua, v0), (ub, v0), (ub, v1), (ua, v1))
            if (self.v[a + 1] - self.v[a]).cross(self.v[a + m] - self.v[a]).dot(alto) < 0:
                cara, uvs = cara[::-1], uvs[::-1]
            self.cara(cara, uvs, mat)

    def caja(self, x0, x1, y0, y1, z0, z1, mat, oc_bajo=.55, escala=1.0, u_fijo=None):
        """Caja sin fondo, UV en metros / escala."""
        for eje, signo in ((0, -1), (0, 1), (1, -1), (1, 1), (2, 1)):
            lim = ((x0, x1), (y0, y1), (z0, z1))
            o = [a for a in (0, 1, 2) if a != eje]
            esquinas = []
            for a, b in ((0, 0), (1, 0), (1, 1), (0, 1)):
                p = [0.0, 0.0, 0.0]
                p[eje] = lim[eje][(signo + 1) // 2]
                p[o[0]] = lim[o[0]][a]
                p[o[1]] = lim[o[1]][b]
                esquinas.append(Vector(p))
            n = Vector((0, 0, 0))
            n[eje] = signo
            if (esquinas[1] - esquinas[0]).cross(esquinas[2] - esquinas[0]).dot(n) < 0:
                esquinas = esquinas[::-1]
            ids = tuple(self.punto(p, n, oc_bajo if p.z <= z0 + 1e-4 else 1.0) for p in esquinas)
            if u_fijo is None:
                uvs = tuple((p[o[0]] / escala, p[o[1]] / escala) for p in esquinas)
            else:
                uvs = tuple((u_fijo + .2 * (p[o[0]] % 1) / 4, p[o[1]] / 3.2) for p in esquinas)
            self.cara(ids, uvs, mat)

    def triangulos(self):
        return sum(len(f) - 2 for f in self.f)

    def objeto(self, nombre, materiales):
        me = bpy.data.meshes.new(nombre)
        me.from_pydata([tuple(p) for p in self.v], [], self.f)
        uvl = me.uv_layers.new(name="UVMap")
        uvl.data.foreach_set("uv", [c for cara in self.uv for par in cara for c in par])
        col = me.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
        col.data.foreach_set("color", [x for c in self.c for x in (c, c, c, 1.0)])
        me.color_attributes.active_color = col
        usados = sorted(set(self.mat))
        for i in usados:
            me.materials.append(materiales[i])
        me.polygons.foreach_set("material_index", [usados.index(m) for m in self.mat])
        me.polygons.foreach_set("use_smooth", [True] * len(self.f))
        me.update()
        me.normals_split_custom_set_from_vertices(self.n)
        o = bpy.data.objects.new(nombre, me)
        bpy.context.scene.collection.objects.link(o)
        return o


# ------------------------------------------------------------------ esqueletos
def azar(rng, s):
    return Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-.7, 1))) * s


def curva(a, b, rng, sube=.12, tuerce=.08, n=5):
    d = b - a
    L = d.length
    c = a + d * .5 + Z * L * sube + azar(rng, L * tuerce)
    return [a * (1 - t) ** 2 + c * 2 * t * (1 - t) + b * t ** 2 for t in (i / (n - 1) for i in range(n))]


def afina(r0, r1, n):
    return [r0 + (r1 - r0) * i / (n - 1) for i in range(n)]


def esqueleto(c, rng):
    """Devuelve ramas [(nivel, puntos, radios)] y grumos [(centro, radio)]."""
    H, R, r, hb, porte = c["H"], c["R"], c["r"], c["hb"], c["porte"]
    cz, rz = hb + (H - hb) * .52, (H - hb) * .52
    centro = Vector((0, 0, cz))
    ramas, grumos = [], []
    rg = R * (.27 if porte == "recortado" else .26)
    # puntos de la copa: espiral áurea, casi todos hacia la superficie
    N = c["grumos"]
    fase = rng.uniform(0, 6.3)
    pts = []
    for i in range(N):
        z = 1 - 2 * (i + .5) / N
        a = i * AUREO + fase + rng.uniform(-.3, .3)
        rho = math.sqrt(max(0, 1 - z * z))
        d = Vector((rho * math.cos(a), rho * math.sin(a), z))
        k = rng.uniform(.5, .98) if i % 4 else rng.uniform(.15, .55)
        if porte == "recortado":
            k = rng.uniform(.72, .9) if i % 4 else rng.uniform(.2, .6)
        else:
            k *= 1 + .16 * math.sin(3 * a + z * 5 + fase)
        p = centro + Vector((d.x * (R - rg * .55) * k, d.y * (R - rg * .55) * k, d.z * (rz - rg * .4) * k))
        if porte == "recortado" and p.z < hb + .25:
            p.z = hb + .25 + rng.uniform(0, .3)
        pts.append(p)
    if porte == "guia":                                        # eje central hasta arriba
        eje = [Vector((0, 0, -.25)), Vector((0, 0, .6)), Vector((rng.uniform(-.04, .04), rng.uniform(-.04, .04), hb)),
               Vector((rng.uniform(-.1, .1), rng.uniform(-.1, .1), cz)), Vector((0, 0, H - R * .15))]
        ramas.append((0, eje, [r * 1.25, r, r * .85, r * .55, r * .12]))
        for p in pts:
            z = max(hb * .92, min(H * .86, p.z - math.hypot(p.x, p.y) * .75))
            q = Vector((0, 0, z))
            la = curva(q, p, rng, .10, .06)
            ramas.append((1, la, afina(min(r * .45, .012 + R * .012), .004, len(la))))
            grumos.append((p, rg))
        grumos.append((Vector((0, 0, H - rg * .7)), rg * .8))
        return ramas, grumos, centro
    cruz = Vector((rng.uniform(-.08, .08), rng.uniform(-.08, .08), hb if porte == "copa" else hb * .55))
    ramas.append((0, [Vector((0, 0, -.25)), Vector((0, 0, .18)), cruz * .55 + Vector((0, 0, cruz.z * .08)), cruz],
                  [r * 1.4, r * 1.1, r * .95, r * .85]))
    nb = 4 if porte == "recortado" else 6
    brazos = []
    for i in range(nb):
        a = fase + i * 2 * math.pi / nb + rng.uniform(-.3, .3)
        fin = Vector((math.cos(a) * R * .42, math.sin(a) * R * .42, hb + (H - hb) * rng.uniform(.3, .55)))
        if i == 0 and porte == "copa":
            fin = Vector((0, 0, H - (H - hb) * .25))
        la = curva(cruz, fin, rng, .16 if porte == "recortado" else .08, .07, 6)
        ramas.append((1, la, afina(r * .6, r * .2, len(la))))
        brazos.append(la)
    for p in pts:
        la = min(brazos, key=lambda b: (b[-1] - p).length + rng.uniform(0, R * .2))
        q = la[min(range(2, len(la)), key=lambda j: (la[j] - p).length)]
        s = curva(q, p, rng, .08, .1, 4)
        ramas.append((2, s, afina(max(.01, r * .14), .004, len(s))))
        grumos.append((p, rg))
    return ramas, grumos, centro


def arbol(nombre, lod):
    c = ARBOL[nombre]
    rng = random.Random(1981 + ORDEN.index(nombre) * 101)
    ramas, grumos, centro = esqueleto(c, rng)
    m = Malla()
    R, H, hb = c["R"], c["H"], c["hb"]
    for nivel, pts, rads in ramas:
        gordo = rads[0] > .09
        if lod == 0:
            lados = (12 if gordo else 7) if nivel == 0 else (6 if nivel == 1 and gordo else 3)
            if nivel == 2 or (nivel == 1 and c["porte"] == "guia"):
                pts, rads = pts[::2] + ([] if len(pts) % 2 else [pts[-1]]), rads[::2] + ([] if len(rads) % 2 else [rads[-1]])
            m.tubo(pts, rads, lados, c["corteza"], 1.0 if nivel == 0 else .75)
        else:
            if nivel == 2 or (nivel == 1 and c["porte"] == "guia"):
                continue
            idx = sorted(set(range(0, len(pts), 3)) | {len(pts) - 1})
            m.tubo([pts[i] for i in idx], [rads[i] for i in idx], 5 if nivel == 0 else 3, c["corteza"], .8)
    if c.get("tutor"):
        x = c["r"] + .14
        m.tubo([Vector((x, 0, -.2)), Vector((x, 0, 2.05))], [.032, .03], 6 if lod == 0 else 3, 3)
        if lod == 0:
            m.tubo([Vector((x, 0, 2.05)), Vector((x, 0, 2.08))], [.032, .002], 6, 3)
            for z in (1.0, 1.85):
                m.tubo([Vector((x, .02, z)), Vector((0, c["r"] * 1.15, z + .02)), Vector((-c["r"] * 1.15, 0, z)),
                        Vector((0, -c["r"] * 1.15, z - .02)), Vector((x, -.02, z))], [.008] * 5, 3, 2)

    rng = random.Random(5000 + ORDEN.index(nombre))
    n = c["n"] if lod == 0 else int(c["n"] * .23)
    lado0 = c["lado"] * (1.0 if lod == 0 else 1.9)
    pesos = [rng.uniform(.6, 1.4) for _ in grumos]
    total, acum, puestos = sum(pesos), 0.0, 0
    rz = (H - hb) * .52
    for (g, rg), peso in zip(grumos, pesos):
        acum += peso
        cuantos = int(round(n * acum / total)) - puestos
        puestos += cuantos
        celda = rng.choice(c["hojas"])
        for _ in range(cuantos):
            while True:
                d = Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-1, 1)))
                if d.length <= 1:
                    break
            p = g + d * rg * (1.0 if lod == 0 else .8)
            lado = lado0 * rng.uniform(.75, 1.2)
            fuera = (p - g) * .8 + (p - centro).normalized() * .7
            eje = fuera.normalized() + Vector((rng.uniform(-.7, .7), rng.uniform(-.7, .7), rng.uniform(-.8, .45)))
            normal = Z * rng.uniform(.3, 1.3) + fuera.normalized() * .7 + Vector((rng.uniform(-.8, .8), rng.uniform(-.8, .8), 0))
            pie = p - eje.normalized() * lado * .6
            q = p - centro
            hondo = min(1.0, math.sqrt((q.x / R) ** 2 + (q.y / R) ** 2 + (q.z / rz) ** 2))
            oc = (.42 + .58 * hondo ** 1.6) * (.82 + .18 * min(1.0, max(0.0, (p.z - hb) / (H - hb))))
            m.ramillo(pie, eje, normal, lado, celda, centro, oc, rng, lod > 0)
    return m


def mata(nombre, lod):
    c = MATA[nombre]
    rng = random.Random(33)
    m = Malla()
    H, R = c["H"], c["R"]
    # maceta troncocónica de 0,4 m
    lados = 14 if lod == 0 else 8
    m.tubo([Vector((0, 0, 0)), Vector((0, 0, .36)), Vector((0, 0, .36)) + Vector((0, 0, .02)), Vector((0, 0, .42))],
           [.21, .29, .31, .31], lados, 3, .9)
    centro = Vector((0, 0, .42 + (H - .42) / 2))
    n = c["n"] if lod == 0 else c["n"] // 4
    for i in range(n):
        z = 1 - 2 * (i + .5) / n
        a = i * AUREO
        rho = math.sqrt(1 - z * z)
        k = rng.uniform(.45, .9)
        p = centro + Vector((rho * math.cos(a) * R * k, rho * math.sin(a) * R * k, z * (H - .42) / 2 * k))
        fuera = (p - centro).normalized()
        eje = fuera + azar(rng, .7)
        lado = c["lado"] * (1 if lod == 0 else 1.8) * rng.uniform(.8, 1.2)
        m.ramillo(p - eje.normalized() * lado * .55, eje, fuera + Z * .5, lado, rng.choice(c["hojas"]), centro,
                  .45 + .55 * k, rng, lod > 0)
    return m


def seto(nombre, lod):
    c = SETO[nombre]
    W, H = c["ancho"] / 2, c["alto"]
    rng = random.Random(91 + len(nombre) + ord(nombre[-1]))
    m = Malla()
    mete = .075 if lod == 0 else .05 if lod == 1 else .0
    m.caja(-.52, .52, -W + mete, W - mete, -.15, H - mete, 2, .5, 1.0)
    if lod == 2:
        return m
    paso = .115 if lod == 0 else .3
    lado = .20 if lod == 0 else .42
    centro = Vector((0, 0, H * .45))
    caras = [("y", -1, H), ("y", 1, H), ("z", 1, 2 * W)]
    for eje_c, s, alto in caras:
        nu, nv = max(1, round(1.0 / paso)), max(1, round(alto / paso))
        for i in range(nu):
            for j in range(nv):
                u = -.5 + (i + rng.uniform(-.3, 1.3)) / nu          # sin rejilla visible y montando en el módulo vecino
                v = min(1.0, max(0.0, (j + rng.uniform(-.2, 1.2)) / nv))
                if eje_c == "y":
                    p = Vector((u, s * (W - .035 + rng.uniform(-.025, .025)), v * (H - .05)))
                    n = Vector((0, s, .25))
                    arriba = Vector((rng.uniform(-.9, .9), 0, rng.uniform(-.2, 1)))
                    oc = (.6 + .4 * min(1.0, v * 1.4)) * rng.uniform(.8, 1.0)
                else:
                    p = Vector((u, -W + v * 2 * W, H - .04 + rng.uniform(-.025, .03)))
                    n = Vector((0, 0, 1))
                    a = rng.uniform(0, 6.3)
                    arriba = Vector((math.cos(a), math.sin(a), 0))
                    oc = 1.0
                n = n + azar(rng, .28)
                arriba = arriba - n.normalized() * arriba.dot(n.normalized())
                ll = lado * rng.uniform(.85, 1.2)
                pie = p - arriba.normalized() * ll * .5
                pie.z = max(pie.z, -.02)
                m.ramillo(pie, arriba, n, ll, rng.choice((10, 11, 12)), centro, oc, rng, True, suave=.3)
    return m


def hiedra(lod):
    """Paño de hiedra de 2,6 x 7 m pegado a un muro; el muro es el plano y = 0 y la hoja mira a -Y."""
    rng = random.Random(1981)
    m = Malla()
    n = 420 if lod == 0 else 110 if lod == 1 else 34
    lado = .46 if lod == 0 else .85 if lod == 1 else 1.4
    for i in range(n):
        z = 7.0 * ((i + rng.random()) / n)
        medio = 1.3 * (1 - .55 * (z / 7.0) ** 2) * (1 + .22 * math.sin(z * 2.3) + .12 * math.sin(z * 5.1))
        x = rng.uniform(-1, 1) * max(.12, medio - lado * .3) + .25 * math.sin(z * .9)
        p = Vector((x, -rng.uniform(.04, .16), z))
        eje = Vector((rng.uniform(-.6, .6), 0, rng.uniform(-1, .4)))
        if eje.length < .2:
            eje = Vector((0, 0, -1))
        normal = Vector((rng.uniform(-.25, .25), -1, rng.uniform(0, .35)))
        pie = p - eje.normalized() * lado * .5
        ll = lado * rng.uniform(.8, 1.2)
        pie.z = max(pie.z, .03 - min(0.0, eje.normalized().z) * ll * 1.3)      # que ninguna punta se meta en la acera
        m.ramillo(pie, eje, normal, ll,rng.choice((13, 14)), Vector((x, 3, z)),
                  rng.uniform(.7, 1.0), rng, True, suave=.2)
    for v in m.v:
        v.z = max(v.z, 0.0)                                  # nada por debajo de la acera
    return m


# ------------------------------------------------------------------ materiales y exportación
def material(nombre, png, recorte=False, normal=None):
    m = bpy.data.materials.new(nombre)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value = .75
    b.inputs["Specular IOR Level"].default_value = .25
    t = nt.nodes.new("ShaderNodeTexImage")
    t.image = bpy.data.images.load(str(TEX / png), check_existing=True)
    at = nt.nodes.new("ShaderNodeAttribute")
    at.attribute_name = "Col"
    mx = nt.nodes.new("ShaderNodeMix")
    mx.data_type, mx.blend_type = "RGBA", "MULTIPLY"
    mx.inputs["Factor"].default_value = 1.0
    nt.links.new(t.outputs["Color"], mx.inputs["A"])
    nt.links.new(at.outputs["Color"], mx.inputs["B"])
    nt.links.new(mx.outputs["Result"], b.inputs["Base Color"])
    if normal:
        tn = nt.nodes.new("ShaderNodeTexImage")
        tn.image = bpy.data.images.load(str(TEX / normal), check_existing=True)
        tn.image.colorspace_settings.name = "Non-Color"
        nm = nt.nodes.new("ShaderNodeNormalMap")
        nt.links.new(tn.outputs["Color"], nm.inputs["Color"])
        nt.links.new(nm.outputs["Normal"], b.inputs["Normal"])
    if recorte:
        cl = nt.nodes.new("ShaderNodeMath")
        cl.operation = "GREATER_THAN"
        cl.inputs[1].default_value = .4
        nt.links.new(t.outputs["Alpha"], cl.inputs[0])
        nt.links.new(cl.outputs[0], b.inputs["Alpha"])
    return m


def exportar(o, fichero):
    tmp = TRA / ("tmp_" + fichero.name)
    bpy.ops.object.select_all(action="DESELECT")
    o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=str(tmp), export_format="GLB", use_selection=True, export_yup=True,
                              export_image_format="NONE", export_materials="EXPORT", export_animations=False,
                              export_vertex_color="ACTIVE", export_all_vertex_colors=False)
    os.replace(tmp, fichero)


def preparar_render():
    s = bpy.context.scene
    s.render.engine = "CYCLES"
    s.cycles.samples = 12
    s.cycles.max_bounces = 3
    s.cycles.transparent_max_bounces = 48
    s.render.film_transparent = True
    s.render.image_settings.file_format = "PNG"
    s.render.image_settings.color_mode = "RGBA"
    s.view_settings.view_transform = "Standard"
    s.render.resolution_x = s.render.resolution_y = 256
    s.world = bpy.data.worlds.new("w")
    s.world.use_nodes = True
    f = s.world.node_tree.nodes["Background"]
    f.inputs["Color"].default_value = (1, 1, 1, 1)
    f.inputs["Strength"].default_value = .95
    sol = bpy.data.objects.new("sol", bpy.data.lights.new("sol", "SUN"))
    sol.data.energy = 1.2
    sol.rotation_euler = (.35, .3, 0)
    s.collection.objects.link(sol)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    cam.data.type = "ORTHO"
    s.collection.objects.link(cam)
    s.camera = cam
    return cam


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if not (TEX / "lejos.png").exists():
        im = bpy.data.images.new("lejos", 8, 8, alpha=True)
        im.filepath_raw, im.file_format = str(TEX / "lejos.png"), "PNG"
        im.save()
    mats = [material("veg_corteza", "corteza.png", False, "corteza_n.png"),
            material("veg_hoja", "ramillos.png", True, "ramillos_n.png"),
            material("veg_fondo", "fondo.png"),
            material("veg_lejos", "lejos.png", True)]
    cam = preparar_render()
    meta_f = TRA / "meta.json"
    meta = json.loads(meta_f.read_text()) if meta_f.exists() else {}
    todos = ORDEN + list(MATA) + list(SETO) + ["hiedra"]
    for nombre in todos:
        if SOLO and nombre not in SOLO:
            continue
        if nombre in ARBOL:
            ms = [arbol(nombre, 0), arbol(nombre, 1)]
        elif nombre in MATA:
            ms = [mata(nombre, 0), mata(nombre, 1)]
        elif nombre in SETO:
            ms = [seto(nombre, 0), seto(nombre, 1), seto(nombre, 2)]
        else:
            ms = [hiedra(0), hiedra(1), hiedra(2)]
        objs = [m.objeto(nombre + ("" if i == 0 else f"_lod{i}"), mats) for i, m in enumerate(ms)]
        for i, o in enumerate(objs):
            exportar(o, AQUI / (nombre + ("" if i == 0 else f"_lod{i}") + ".glb"))
        v = np.array([tuple(p) for p in ms[0].v])
        media = float(np.percentile(np.hypot(v[:, 0], v[:, 1]), 99.8))
        alto = float(v[:, 2].max())
        meta[nombre] = dict(alto=alto, radio=media, tri=[m.triangulos() for m in ms])
        if nombre in ARBOL:
            for o in objs[1:]:
                o.hide_render = True
            lado = max(2 * media, alto)
            cam.data.ortho_scale = lado
            for i in range(3):
                a = math.radians(i * 60)
                cam.location = (math.sin(a) * 80, -math.cos(a) * 80, lado / 2)
                cam.rotation_euler = (math.radians(90), 0, a)
                bpy.context.scene.render.filepath = str(TRA / f"{nombre}_{i}.png")
                bpy.ops.render.render(write_still=True)
            m2 = Malla()
            for i in range(3):
                a = math.radians(i * 60)
                d = Vector((math.cos(a), math.sin(a), 0))
                cel = ORDEN.index(nombre) * 3 + i
                cx, cy = cel % 8, cel // 8
                u0, u1 = (cx + .5 - media / lado) / 8 + .001, (cx + .5 + media / lado) / 8 - .001
                v0 = 1 - (cy + 1) / 8 + .001
                v1 = v0 + (alto / lado) / 8 - .002
                lado_n = Vector((math.sin(a), -math.cos(a), 0)) * .02
                for cara_i, s in enumerate((1, -1)):
                    ids = []
                    for sx, z in ((-1, 0), (1, 0), (1, alto), (-1, alto)):
                        nn = d * sx * .35 + Z * (.55 + .35 * (z > 0)) + lado_n.normalized() * s * .35
                        ids.append(m2.punto(d * sx * media + Vector((0, 0, z)) + lado_n * s, nn))
                    uvs = ((u0, v0), (u1, v0), (u1, v1), (u0, v1))
                    if s > 0:
                        m2.cara(tuple(ids), uvs, 3)
                    else:
                        m2.cara(tuple(ids[::-1]), uvs[::-1], 3)
            o2 = m2.objeto(nombre + "_lod2", mats)
            exportar(o2, AQUI / f"{nombre}_lod2.glb")
            meta[nombre]["tri"].append(m2.triangulos())
            objs.append(o2)
        print("MODELO", nombre, meta[nombre], flush=True)
        for o in objs:
            bpy.data.objects.remove(o)
        meta_f.write_text(json.dumps(meta, indent=1))
    mj = {"veg_corteza": {"tipo": "opaco", "color": "tex/corteza.png", "normal": "tex/corteza_n.png", "rugosidad": .9, "metal": 0.0},
          "veg_hoja": {"tipo": "hoja", "color": "tex/ramillos.png", "normal": "tex/ramillos_n.png", "rugosidad": .7, "metal": 0.0, "variacion": .25},
          "veg_fondo": {"tipo": "opaco", "color": "tex/fondo.png", "rugosidad": .95, "metal": 0.0},
          "veg_lejos": {"tipo": "hoja", "color": "tex/lejos.png", "rugosidad": .9, "metal": 0.0, "variacion": .25}}
    (AQUI / "materiales.json").write_text(json.dumps(mj, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
