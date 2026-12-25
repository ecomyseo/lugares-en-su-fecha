"""blender -b -P gen.py -- [solo nombres...] : modelos de árbol (lod0, lod1, lod2), materiales.json y las vistas para el lod2.

Tronco y ramas son tubos sobre curvas; las hojas, tarjetas recortadas del atlas tex/hojas.png. El lod2 son tres láminas
con el propio árbol renderizado (vistas en _trabajo/, las junta colocar.py en tex/lejos.png).
"""
import json
import math
import random
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector, noise

AQUI = Path(__file__).parent
TRA = AQUI / "_trabajo"
TRA.mkdir(exist_ok=True)
SOLO = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []

# H alto, R radio de copa, r radio del tronco, hb altura de la cruz, forma de copa, guia (tronco que sigue hasta arriba),
# n tarjetas, lado de tarjeta (m), celdas del atlas de hojas (con peso), tira de corteza, fraccion de grumos pelados
ESP = {
    "platano_g": dict(H=19, R=7.8, r=.43, hb=3.6, forma="redonda", guia=False, n=1650, lado=1.08, hojas=[0, 0, 0, 1, 1, 15], corteza=0, pelado=.16, ramas=7),
    "platano_m": dict(H=14, R=5.8, r=.27, hb=3.0, forma="redonda", guia=False, n=1400, lado=.93, hojas=[0, 0, 1, 1, 15], corteza=0, pelado=.14, ramas=6),
    "platano_p": dict(H=9, R=3.4, r=.12, hb=2.4, forma="oval", guia=True, n=850, lado=.76, hojas=[0, 0, 1], corteza=0, pelado=.11, ramas=7),
    "arce_noruego": dict(H=13, R=5.6, r=.25, hb=2.6, forma="redonda", guia=False, n=1700, lado=.84, hojas=[2, 2, 2, 3, 15], corteza=1, pelado=.09, ramas=7),
    "arce_plateado": dict(H=17, R=7.0, r=.38, hb=2.8, forma="vaso", guia=False, n=1600, lado=.97, hojas=[4, 4, 2], corteza=2, pelado=.15, ramas=6),
    "roble_pantanos": dict(H=16, R=5.8, r=.30, hb=2.8, forma="piramide", guia=True, n=1600, lado=.86, hojas=[5, 5, 5, 6, 15], corteza=3, pelado=.09, ramas=15),
    "tilo": dict(H=13, R=4.6, r=.25, hb=2.6, forma="oval", guia=True, n=1500, lado=.80, hojas=[7, 7, 15, 8], corteza=4, pelado=.12, ramas=11),
    "acacia": dict(H=13, R=5.8, r=.22, hb=3.0, forma="plana", guia=False, n=1100, lado=.98, hojas=[9], corteza=5, pelado=.22, ramas=6),
    "ginkgo": dict(H=13, R=3.4, r=.21, hb=2.6, forma="piramide", guia=True, n=1200, lado=.72, hojas=[10], corteza=5, pelado=.09, ramas=13),
    "peral": dict(H=7.5, R=2.9, r=.12, hb=2.0, forma="oval", guia=False, n=850, lado=.64, hojas=[11, 11, 11, 6], corteza=6, pelado=.08, ramas=6),
    "pino_negro": dict(H=11, R=4.2, r=.21, hb=2.6, forma="pino", guia=True, n=1500, lado=.68, hojas=[12], corteza=7, pelado=0, ramas=15),
    "olmo": dict(H=18, R=7.6, r=.38, hb=3.2, forma="vaso", guia=False, n=1650, lado=.96, hojas=[8, 8, 7, 15], corteza=4, pelado=.15, ramas=7),
    "arbusto": dict(H=2.2, R=1.5, r=.022, hb=.15, forma="mata", guia=False, n=520, lado=.46, hojas=[13, 13, 8], corteza=3, pelado=0, ramas=15),
    "seto": dict(H=1.15, R=.55, r=.02, hb=.1, forma="seto", guia=False, n=330, lado=.42, hojas=[14], corteza=3, pelado=0, ramas=10),
    # parque en 1980: plátanos y arces altos de hilera, y robles y arces recién plantados (al final, para no mover semillas ni celdas de los demás)
    "platano_alto": dict(H=22, R=4.8, r=.36, hb=5.0, forma="oval", guia=False, n=1650, lado=1.02, hojas=[0, 0, 0, 1, 1, 15], corteza=0, pelado=.16, ramas=7),
    "arce_alto": dict(H=21, R=4.6, r=.32, hb=4.6, forma="oval", guia=False, n=1700, lado=.86, hojas=[2, 2, 2, 3, 15], corteza=1, pelado=.10, ramas=7),
    "arce_joven": dict(H=8.5, R=2.7, r=.105, hb=2.0, forma="oval", guia=True, n=620, lado=.68, hojas=[2, 2, 2, 3], corteza=1, pelado=.08, ramas=8),
    "roble_joven": dict(H=7.0, R=1.9, r=.08, hb=1.3, forma="piramide", guia=True, n=430, lado=.60, hojas=[5, 5, 5, 6], corteza=3, pelado=.07, ramas=13),
    # perenne de copa cerrada y cónica (los dos de la punta norte del parque)
    "abeto": dict(H=8, R=2.4, r=.17, hb=.6, forma="cono", guia=True, n=1900, lado=.58, hojas=[12], corteza=7, pelado=0, ramas=20),
}
ORDEN = list(ESP)


def catmull(pts, rads, paso):
    p = [pts[0] * 2 - pts[1]] + pts + [pts[-1] * 2 - pts[-2]]
    out, r = [], []
    for i in range(1, len(p) - 2):
        n = max(1, int(round((p[i + 1] - p[i]).length / paso)))
        for k in range(n):
            t = k / n
            a, b, c, d = p[i - 1], p[i], p[i + 1], p[i + 2]
            out.append(0.5 * ((2 * b) + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
            r.append(rads[i - 1] + (rads[i] - rads[i - 1]) * t)
    out.append(pts[-1].copy())
    r.append(rads[-1])
    return out, r


class Malla:
    def __init__(self):
        self.v, self.f, self.uv, self.mat, self.n = [], [], [], [], []

    def tubo(self, pts, rads, lados, tira, raices=0.0, rugoso=0.0):
        rep = max(1, int(round(2 * math.pi * rads[min(1, len(rads) - 1)] / 0.8)))
        lados = max(3, int(math.ceil(lados / rep)) * rep)
        porv = lados // rep
        t0 = (pts[1] - pts[0]).normalized()
        u = t0.orthogonal().normalized()
        base = len(self.v)
        largo = 0.0
        for i, p in enumerate(pts):
            t = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
            u = (u - t * u.dot(t)).normalized()
            w = t.cross(u)
            if i:
                largo += (p - pts[i - 1]).length
            for k in range(lados + 1):
                a = 2 * math.pi * (k % lados) / lados
                radio = rads[i]
                if raices and p.z < 1.0:
                    radio *= 1 + raices * max(0, 1 - max(p.z, 0)) ** 2.5 * (1.3 + math.sin(a * 5 + 1.7))
                d = u * math.cos(a) + w * math.sin(a)
                if rugoso:
                    radio *= 1 + rugoso * noise.noise((p + d * radio) * 3.1)
                self.v.append(p + d * radio)
                self.n.append((0.0, 0.0, 0.0))
        for i in range(len(pts) - 1):
            l0 = sum((pts[j + 1] - pts[j]).length for j in range(i)) / 3.2
            l1 = l0 + (pts[i + 1] - pts[i]).length / 3.2
            for k in range(lados):
                a, b = base + i * (lados + 1) + k, base + (i + 1) * (lados + 1) + k
                self.f.append((a, a + 1, b + 1, b))
                u0 = (tira + 0.004 + 0.992 * (k % porv) / porv) / 8
                u1 = (tira + 0.004 + 0.992 * (k % porv + 1) / porv) / 8
                self.uv.append(((u0, l0), (u1, l0), (u1, l1), (u0, l1)))
                self.mat.append(0)

    def tarjeta(self, pie, eje, ancho, lado, celda, centro, rng, espejo, pliegue=False):
        eje = eje.normalized()
        ancho = (ancho - eje * ancho.dot(eje)).normalized()
        if pliegue:
            return self.plegada(pie, eje, ancho, lado, celda, centro, rng, espejo)
        a = pie - ancho * lado / 2 - eje * lado * 0.03
        b = a + ancho * lado
        q = [a, b, b + eje * lado, a + eje * lado]
        base = len(self.v)
        for p in q:
            self.v.append(p)
            n = (p - centro)
            n = Vector((n.x, n.y, n.z * 0.7)).normalized() + Vector((0, 0, 0.55))
            self.n.append(tuple(n.normalized()))
        cx, cy = celda % 4, celda // 4
        u0, u1 = cx / 4 + 0.002, (cx + 1) / 4 - 0.002
        v0, v1 = 1 - (cy + 1) / 4 + 0.002, 1 - cy / 4 - 0.002
        if espejo:
            u0, u1 = u1, u0
        cara = tuple(range(base, base + 4))
        uvs = ((u0, v0), (u1, v0), (u1, v1), (u0, v1))
        if (b - a).cross(q[3] - a).dot(Vector(self.n[base])) < 0:
            cara, uvs = cara[::-1], uvs[::-1]
        self.f.append(cara)
        self.uv.append(uvs)
        self.mat.append(1)

    def plegada(self, pie, eje, ancho, lado, celda, centro, rng, espejo):
        """El mismo ramillo en 2x2 paños: doblado por el tallo y con la punta caída; de canto no se queda en una raya."""
        alto = ancho.cross(eje)
        if alto.z < 0:
            alto = -alto
        ala, caida = lado * rng.uniform(.10, .22), lado * rng.uniform(.10, .28)
        cx, cy = celda % 4, celda // 4
        us = [cx / 4 + 0.002, cx / 4 + 0.125, (cx + 1) / 4 - 0.002]
        vs = [1 - (cy + 1) / 4 + 0.002, 1 - cy / 4 - 0.125, 1 - cy / 4 - 0.002]
        if espejo:
            us = us[::-1]
        base = len(self.v)
        for j in range(3):
            for i in range(3):
                p = pie + ancho * lado * (i - 1) / 2 + eje * lado * (j / 2 - .03) + alto * (ala * (0 if i == 1 else -1)) + Vector((0, 0, -caida * (j / 2) ** 2))
                self.v.append(p)
                n = p - centro
                n = Vector((n.x, n.y, n.z * 0.7)).normalized() + Vector((0, 0, 0.55)) + ancho * (.35 * (i - 1))
                self.n.append(tuple(n.normalized()))
        for j in range(2):
            for i in range(2):
                a = base + j * 3 + i
                cara, uvs = (a, a + 1, a + 4, a + 3), ((us[i], vs[j]), (us[i + 1], vs[j]), (us[i + 1], vs[j + 1]), (us[i], vs[j + 1]))
                if (self.v[a + 1] - self.v[a]).cross(self.v[a + 3] - self.v[a]).dot(Vector(self.n[a])) < 0:
                    cara, uvs = cara[::-1], uvs[::-1]
                self.f.append(cara)
                self.uv.append(uvs)
                self.mat.append(1)

    def triangulos(self):
        return sum(len(f) - 2 for f in self.f)

    def objeto(self, nombre, materiales):
        me = bpy.data.meshes.new(nombre)
        me.from_pydata([tuple(p) for p in self.v], [], self.f)
        uvl = me.uv_layers.new(name="UVMap")
        plano = [c for cara in self.uv for par in cara for c in par]
        uvl.data.foreach_set("uv", plano)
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


def silueta(forma, t):
    """Radio relativo de la copa a la altura relativa t (0 = cruz, 1 = cima)."""
    if forma == "piramide":
        return max(.12, min(1.0, 0.55 + t * 3) * (1 - t * 0.86))
    if forma == "pino":
        return max(.15, min(1.0, 0.5 + t * 2.2) * (1 - t * 0.75))
    if forma == "cono":
        return max(.1, 1 - t * 0.92)
    if forma == "oval":
        return max(.15, math.sin(math.pi * (0.1 + 0.83 * t)) ** 0.7)
    if forma == "vaso":
        return max(.2, math.sin(math.pi * (0.08 + 0.84 * t ** 1.25)) ** 0.6 * (0.55 + 0.45 * t))
    if forma == "plana":
        return max(.2, math.sin(math.pi * (0.08 + 0.85 * t)) ** 0.55)
    return max(.2, math.sin(math.pi * (0.09 + 0.84 * t)) ** 0.5)


def esqueleto(nombre):
    """Tronco, ramas principales, secundarias y grumos de hoja. Devuelve listas de (puntos, radios)."""
    c = ESP[nombre]
    rng = random.Random(1980 + ORDEN.index(nombre) * 101)
    H, R, r, hb = c["H"], c["R"], c["r"], c["hb"]
    forma = c["forma"]
    azar = lambda s: Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-.7, 1))) * s
    bajo = hb * (1.15 if forma not in ("mata", "seto") else 1.0)
    # grumos de la copa
    paso = max(c["lado"] * 1.25, R * 0.30)
    grumos = []
    nobj = int(min(90 if forma == "cono" else 58, max(16, (R * R * (H - bajo)) / paso ** 3 * 2.3)))
    fase = rng.uniform(0, 6.3)
    k = 0
    while len(grumos) < nobj and k < 6000:
        k += 1
        t = rng.random()
        rmax = R * silueta(forma, t) * (1 + 0.16 * math.sin(3 * (k * 2.39996) + fase + t * 7))
        rho = rmax * (rng.random() ** 0.28) * 0.86 * (1.28 if rng.random() < .13 and forma not in ("seto",) else 1.0)
        a = k * 2.39996 + rng.uniform(-.4, .4)
        p = Vector((rho * math.cos(a), rho * math.sin(a), bajo + t * (H - bajo - paso * 0.35)))
        if forma == "seto":
            p = Vector((rng.uniform(-.85, .85), rng.uniform(-.25, .25), rng.uniform(.25, H - .18)))
        if all((p - q).length > paso * (0.72 if forma != "seto" else .5) for q in grumos) or k > 3000:
            grumos.append(p)
    lineas = []      # (nivel, puntos, radios)
    if forma == "mata":
        grumos = []
        for i in range(c["ramas"]):
            a = i * 2.39996 + rng.uniform(-.5, .5)
            largo = rng.uniform(.55, 1.0)
            abre = rng.uniform(.15, 1.0)
            ini = Vector((rng.uniform(-.2, .2), rng.uniform(-.2, .2), -.08))
            fin = Vector((math.cos(a) * R * abre, math.sin(a) * R * abre, H * largo * (1.05 - .45 * abre)))
            m1 = ini.lerp(fin, .4) + Vector((0, 0, H * .18)) + azar(.12)
            m2 = ini.lerp(fin, .75) + Vector((0, 0, H * .10)) + azar(.15)
            la = catmull([ini, m1, m2, fin], [r, r * .75, r * .45, .004], .3)
            lineas.append((1, *la))
            n_pts = len(la[0])
            grumos += [la[0][int(n_pts * f)] + azar(.1) for f in (.45, .72)] + [fin]
        return c, rng, lineas, grumos, paso
    if c["guia"]:
        alto = H * 0.95
        tronco = [Vector((0, 0, -.25))]
        rads = [r * 1.12]
        for i in range(1, 6):
            z = alto * i / 5
            k_inc = (.45 * math.sin(i * 1.25), .2 * math.sin(i * 2.1)) if forma == "pino" else (0, 0)
            tronco.append(Vector((rng.uniform(-.12, .12) + k_inc[0], rng.uniform(-.12, .12) + k_inc[1], z)))
            rads.append(max(.02, r * (1 - 0.92 * i / 5) ** 0.85))
        tronco.insert(1, Vector((0, 0, .35)))
        rads.insert(1, r)
        eje = catmull(tronco, rads, 0.9)
        lineas.append((0, *eje))
    elif forma in ("mata", "seto"):
        eje = None
    else:
        cruz = Vector((rng.uniform(-.25, .25), rng.uniform(-.25, .25), hb))
        tronco = [Vector((0, 0, -.25)), Vector((0, 0, .35)), cruz * 0.55 + Vector((0, 0, hb * .05)), cruz,
                  cruz + Vector((rng.uniform(-.3, .3), rng.uniform(-.3, .3), hb * .45))]
        eje = catmull(tronco, [r * 1.15, r, r * .9, r * .86, r * .5], 0.45)
        lineas.append((0, *eje))
    if forma == "pino":
        grumos = []
        for i in range(c["ramas"]):
            f = i / (c["ramas"] - 1)
            z = hb + (H * .88 - hb) * f + rng.uniform(-.35, .35)
            ini = min(eje[0], key=lambda p: abs(p.z - z)).copy()
            a = i * 2.39996 + rng.uniform(-.5, .5)
            largo = R * (1.05 - .7 * f) * rng.uniform(.65, 1.15)
            d = Vector((math.cos(a), math.sin(a), 0))
            fin = ini + d * largo + Vector((0, 0, rng.uniform(-.1, .45)))
            m1 = ini + d * largo * .35 + Vector((0, 0, -.25)) + azar(.2)
            m2 = ini + d * largo * .72 + Vector((0, 0, -.1)) + azar(.25)
            la = catmull([ini, m1, m2, fin], [max(.035, r * .42 * (1 - .5 * f)), .05, .032, .012], .35)
            lineas.append((1, *la))
            grumos.append(fin.copy())
            for frac in (.35, .55, .72, .88):
                q = la[0][int(len(la[0]) * frac)]
                g = q + Vector((-d.y, d.x, 0)) * rng.uniform(-1.1, 1.1) * (1 - .5 * f) + Vector((0, 0, rng.uniform(-.2, .55)))
                lineas.append((2, [q.copy(), g], [.022, .008]))
                grumos.append(g)
        top = eje[0][-1]
        grumos += [top + Vector((0, 0, .1)), top + azar(.5), top + Vector((.6, .2, -.4))]
        return c, rng, lineas, grumos, paso
    # reparto de los grumos entre las ramas principales (por sector y altura)
    nr = c["ramas"]
    g = np.array([tuple(p) for p in grumos])
    esc = np.array((1, 1, 1.6 if c["guia"] else 0.55))
    ng = np.random.default_rng(7 + ORDEN.index(nombre))
    cen = (g * esc)[ng.choice(len(g), min(nr, len(g)), replace=False)]
    for _ in range(12):
        eti = (((g * esc)[:, None] - cen[None]) ** 2).sum(2).argmin(1)
        for i in range(len(cen)):
            if (eti == i).any():
                cen[i] = (g * esc)[eti == i].mean(0)
    for i in range(len(cen)):
        mios = [grumos[j] for j in range(len(grumos)) if eti[j] == i]
        if not mios:
            continue
        fin = sum(mios, Vector()) / len(mios)
        if forma in ("mata", "seto"):
            ini = Vector((rng.uniform(-.12, .12), rng.uniform(-.08, .08), -.1))
            if forma == "seto":
                ini.x = fin.x * 0.8
            rb = r
        elif c["guia"]:
            z = max(hb * .85, min(fin.z - math.hypot(fin.x, fin.y) * (0.35 if forma in ("piramide", "cono") else 0.7), H * .9))
            q = min(eje[0], key=lambda p: abs(p.z - z))
            ini = q.copy()
            rb = max(.035, eje[1][eje[0].index(q)] * 0.55)
        else:
            z = rng.uniform(hb * .8, hb * 1.25)
            q = min(eje[0], key=lambda p: abs(p.z - z))
            ini = q.copy()
            rb = r * rng.uniform(.48, .66)
        d = fin - ini
        p1 = ini + d * .3 + azar(d.length * .07) + Vector((0, 0, d.length * (0.14 if forma in ("redonda", "vaso", "plana") else -0.02)))
        p2 = ini + d * .68 + azar(d.length * .09) + Vector((0, 0, d.length * .06))
        la = catmull([ini, p1, p2, fin], [rb, rb * .72, rb * .42, .035 if r > .1 else .012], max(.25, d.length / 8))
        lineas.append((1, *la))
        for gr in mios:
            desde = len(la[0]) // 4
            q = min(range(desde, len(la[0])), key=lambda n: (la[0][n] - gr).length + la[1][n] * 2)
            a, ra = la[0][q], min(la[1][q] * .7, r * .3)
            dist = (gr - a).length
            if dist < .15:
                continue
            m = a.lerp(gr, .5) + azar(dist * .14) + Vector((0, 0, dist * .1))
            sa = catmull([a, m, gr], [ra, max(.012, ra * .6), .012 if r > .1 else .006], max(.2, dist / 4))
            lineas.append((2, *sa))
    return c, rng, lineas, grumos, paso


def ramilla(m, g, d, r, tira, rng):
    """Ramilla en zigzag con dos brotes laterales; devuelve la punta."""
    q, largo = [g], d.length
    for k in range(1, 5):
        q.append(g + d * k / 4 + Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-.6, .8))) * largo * .06 * (1 if k < 4 else .4))
    m.tubo(q, [r, r * .8, r * .6, r * .42, r * .2], 3, tira)
    for k in (2, 3):
        e = (d.normalized() + Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-.5, .8)))).normalized() * largo * rng.uniform(.18, .32)
        m.tubo([q[k], q[k] + e * .5 + Vector((0, 0, largo * .015)), q[k] + e], [r * .4, r * .28, r * .15], 3, tira)
    return q[-1]


def conifera(nombre, lod):
    """Perenne de copa cerrada: pisos de ramos planos que cuelgan, más horizontales y largos abajo. Ranura 3: tex/abeto.png (dos ramos)."""
    c = ESP[nombre]
    rng = random.Random(1980 + ORDEN.index(nombre) * 101)
    H, R, r, hb = c["H"], c["R"], c["r"], c["hb"]
    m = Malla()
    tronco = [Vector((0, 0, -.25)), Vector((0, 0, .3)), Vector((.03, -.02, H * .4)), Vector((-.02, .03, H * .75)), Vector((0, 0, H * .97))]
    m.tubo(tronco, [r * 1.25, r, r * .72, r * .36, .012], 12 if lod == 0 else 6, c["corteza"], raices=.16, rugoso=.06 if lod == 0 else 0)
    pisos = 24 if lod == 0 else 14
    for i in range(pisos):
        t = i / (pisos - 1)
        z = hb + (H * .965 - hb) * t ** .93
        largo = R * (1 - t) ** .82 + .20
        n = (12 if lod == 0 else 7) if t < .75 else 7 if lod == 0 else 5
        for k in range(n):
            a = k * 2 * math.pi / n + i * 2.39996 + rng.uniform(-.22, .22)
            L = largo * rng.uniform(.84, 1.10)
            sube = math.radians(-14 + 62 * t ** 1.7 + rng.uniform(-7, 7))
            d = Vector((math.cos(a) * math.cos(sube), math.sin(a) * math.cos(sube), math.sin(sube)))
            u = Vector((-math.sin(a), math.cos(a), 0))
            u = (u + Vector((0, 0, rng.uniform(-.28, .28)))).normalized()
            alto = u.cross(d).normalized()
            alto = alto if alto.z > 0 else -alto
            pie = Vector((0, 0, z + rng.uniform(-.09, .09))) + d * .03
            d0 = d
            for v in range(3 if lod == 0 else 2):                       # 0 el ramo; 1 relleno caído junto al tronco, que lo tapa; 2 otro ladeado, que tapa el canto del primero
                ll, w = ((L, L * .46), (max(.5, L * .60), max(.5, L * .50)), (L * .74, L * .36))[v]
                g = rng.choice((-1, 1)) * math.radians(rng.uniform(42, 66)) if v == 2 else 0
                uu, aa = u * math.cos(g) + alto * math.sin(g), alto * math.cos(g) - u * math.sin(g)
                if v == 1:
                    b, cae = a + math.pi / n, math.radians(rng.uniform(-62, -44))
                    d = Vector((math.cos(b) * math.cos(cae), math.sin(b) * math.cos(cae), math.sin(cae)))
                    uu = Vector((-math.sin(b), math.cos(b), 0))
                    aa = d.cross(uu) if d.cross(uu).z > 0 else uu.cross(d)
                w = max(w, .34)
                filas = 3 if lod == 0 else 2
                x0 = .5 * rng.randint(0, 1)
                base = len(m.v)
                for j in range(filas + 1):
                    q = j / filas
                    for s in (-1, 0, 1):
                        p = pie + (d if v == 1 else d0) * ll * q + uu * w * .5 * s - aa * (.10 * w * abs(s)) + Vector((0, 0, -.13 * ll * (q * q - .55 * q ** 4)))
                        p.z = max(p.z, .05)
                        m.v.append(p)
                        nn = Vector((p.x, p.y, 0)).normalized() * .75 + aa * .7 + Vector((0, 0, .25))
                        m.n.append(tuple(nn.normalized()))
                for j in range(filas):
                    for s in range(2):
                        q = base + j * 3 + s
                        cara = (q, q + 1, q + 4, q + 3)
                        us, vs = (x0 + .002 + .248 * s, x0 + .25 + .248 * s), (j / filas, (j + 1) / filas)
                        uvs = ((us[0], vs[0]), (us[1], vs[0]), (us[1], vs[1]), (us[0], vs[1]))
                        if (m.v[q + 1] - m.v[q]).cross(m.v[q + 3] - m.v[q]).dot(Vector(m.n[q])) < 0:
                            cara, uvs = cara[::-1], uvs[::-1]
                        m.f.append(cara)
                        m.uv.append(uvs)
                        m.mat.append(3)
    return m


# los del parque: copa cerrada como en las fotos (más tarjetas y algo mayores, grumos que se tocan y menos rama pelada)
FRONDOSOS = ("platano_g", "platano_m", "platano_p", "platano_alto", "arce_noruego", "arce_alto", "arce_joven", "roble_pantanos", "roble_joven")
for _n in FRONDOSOS:
    ESP[_n].update(n=int(ESP[_n]["n"] * 1.2), lado=ESP[_n]["lado"] * 1.1, pelado=ESP[_n]["pelado"] * .4)


def modelo(nombre, lod):
    if ESP[nombre]["forma"] == "cono":
        return conifera(nombre, lod)
    c, rng, lineas, grumos, paso = esqueleto(nombre)
    m = Malla()
    tira = c["corteza"]
    gordo = c["r"] > .1
    for nivel, pts, rads in lineas:
        if lod == 0:
            lados = 14 if nivel == 0 and gordo else {0: 8, 1: 7 if gordo else 4, 2: 4 if gordo else 3}[nivel]
            m.tubo(pts, rads, lados, tira, raices=0.16 if nivel == 0 else 0.0, rugoso=0.07 if nivel < 2 and gordo else 0.0)
        else:
            if nivel == 2 and (rng.random() < 0.62 or not gordo):
                continue
            idx = sorted(set(range(0, len(pts), 2 if nivel < 2 else 4)) | {len(pts) - 1})
            if nivel == 2:
                idx = [0, len(pts) - 1]
            m.tubo([pts[i] for i in idx], [rads[i] * (1.1 if nivel else 1) for i in idx], {0: 8, 1: 4, 2: 3}[nivel], tira,
                   raices=0.12 if nivel == 0 else 0.0)
    centro = Vector((0, 0, c["hb"] + (c["H"] - c["hb"]) * 0.45))
    rng = random.Random(5000 + ORDEN.index(nombre))
    pelados = set(rng.sample(range(len(grumos)), int(len(grumos) * c["pelado"])))
    vivos = [g for i, g in enumerate(grumos) if i not in pelados]
    sobran = [g for i, g in enumerate(grumos) if i in pelados]
    n = c["n"] if lod == 0 else int(min(c["n"] * 0.3, 520))
    lado0 = c["lado"] * (1.0 if lod == 0 else (c["n"] / n) ** 0.5 * 0.98)
    pesos = [rng.uniform(.55, 1.35) for _ in vivos]
    total = sum(pesos)
    for g, peso in zip(vivos, pesos):
        hoja = rng.choice(c["hojas"])                       # cada grumo vira a su ritmo
        rg = paso * (0.73 if nombre in FRONDOSOS else 0.60) * (0.75 + 0.35 * peso)
        if c["forma"] == "pino":
            rg = .50 * (0.75 + 0.35 * peso)
        elif c["forma"] == "mata":
            rg = .30
        for _ in range(max(1, int(round(n * peso / total)))):
            while True:
                d = Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-1, 1)))
                if d.length <= 1:
                    break
            d = d * (d.length ** -0.35 if d.length > 1e-3 else 1)
            p = g + Vector((d.x * rg, d.y * rg, d.z * rg * {"plana": .4, "pino": .55}.get(c["forma"], .75)))
            lado = lado0 * rng.uniform(.75, 1.2)
            fuera = (p - g).normalized() * 0.7 + (p - centro).normalized() * 0.5
            eje = fuera + Vector((rng.uniform(-.8, .8), rng.uniform(-.8, .8), rng.uniform(-1.0, .5)))
            normal = fuera + Vector((rng.uniform(-.6, .6), rng.uniform(-.6, .6), rng.uniform(.2, 1.4)))
            if c["forma"] == "pino":                        # penachos casi de pie, vistos de lado y desde arriba
                eje = Vector((rng.uniform(-.7, .7), rng.uniform(-.7, .7), rng.uniform(.15, 1.0)))
                normal = Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-.2, .8)))
            ancho = eje.cross(normal)
            if ancho.length < 1e-3:
                ancho = eje.orthogonal()
            pie = p - eje.normalized() * lado * 0.55
            pie.z = max(pie.z, 0.04)
            m.tarjeta(pie, eje, ancho, lado, hoja if rng.random() < .85 else rng.choice(c["hojas"]), centro, rng, rng.random() < .5, lod == 0 and gordo)
    if lod == 0 and c["forma"] not in ("pino", "cono", "mata", "seto"):
        for g in vivos:
            for _ in range(2):
                d = (g - centro).normalized() + Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-.7, .9)))
                d = d.normalized() * paso * rng.uniform(.5, .85)
                punta = ramilla(m, g, d, .016, tira, rng)
                # la punta acaba en hojas: una ramilla larga y desnuda contra el cielo delata el modelo
                e = d.normalized() + Vector((rng.uniform(-.4, .4), rng.uniform(-.4, .4), rng.uniform(-.7, .1)))
                m.tarjeta(punta - e.normalized() * lado0 * .35, e, e.cross(Vector((rng.uniform(-.5, .5), rng.uniform(-.5, .5), 1))), lado0 * rng.uniform(.6, .85),
                          rng.choice(c["hojas"]), centro, rng, rng.random() < .5, True)
    # ramillas peladas: se ve la rama donde ya cayó la hoja
    if lod == 0:
        for g in sobran:
            for _ in range(5 if gordo else 3):
                d = Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-.4, 1))).normalized() * paso * rng.uniform(.3, .6)
                ramilla(m, g, d, .014, tira, rng)
    return m


# ------------------------------------------------------------------ materiales de Blender
def material(nombre, png, recorte, normal=None, rugos=None):
    m = bpy.data.materials.new(nombre)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value = 0.85
    b.inputs["Specular IOR Level"].default_value = 0.2
    if rugos:
        tr = nt.nodes.new("ShaderNodeTexImage")
        tr.image = bpy.data.images.load(str(AQUI / "tex" / rugos))
        tr.image.colorspace_settings.name = "Non-Color"
        nt.links.new(tr.outputs["Color"], b.inputs["Roughness"])
    t = nt.nodes.new("ShaderNodeTexImage")
    t.image = bpy.data.images.load(str(AQUI / "tex" / png))
    nt.links.new(t.outputs["Color"], b.inputs["Base Color"])
    if recorte:
        cl = nt.nodes.new("ShaderNodeMath")
        cl.operation = "GREATER_THAN"
        cl.inputs[1].default_value = 0.4
        nt.links.new(t.outputs["Alpha"], cl.inputs[0])
        nt.links.new(cl.outputs[0], b.inputs["Alpha"])
    if normal:
        tn = nt.nodes.new("ShaderNodeTexImage")
        tn.image = bpy.data.images.load(str(AQUI / "tex" / normal))
        tn.image.colorspace_settings.name = "Non-Color"
        nm = nt.nodes.new("ShaderNodeNormalMap")
        nt.links.new(tn.outputs["Color"], nm.inputs["Color"])
        nt.links.new(nm.outputs["Normal"], b.inputs["Normal"])
    return m


def exportar(o, fichero):
    bpy.ops.object.select_all(action="DESELECT")
    o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=str(fichero), export_format="GLB", use_selection=True, export_yup=True,
                              export_image_format="NONE", export_materials="EXPORT", export_animations=False)


def preparar_render():
    s = bpy.context.scene
    s.render.engine = "CYCLES"
    s.cycles.samples = 10
    s.cycles.max_bounces = 3
    s.cycles.transparent_max_bounces = 24
    s.render.film_transparent = True
    s.render.image_settings.file_format = "PNG"
    s.render.image_settings.color_mode = "RGBA"
    s.view_settings.view_transform = "Standard"
    s.render.resolution_x = s.render.resolution_y = 384
    s.world = bpy.data.worlds.new("w")
    s.world.use_nodes = True
    f = s.world.node_tree.nodes["Background"]
    f.inputs["Color"].default_value = (1, 1, 1, 1)
    f.inputs["Strength"].default_value = 0.95
    sol = bpy.data.objects.new("sol", bpy.data.lights.new("sol", "SUN"))
    sol.data.energy = 1.2
    sol.rotation_euler = (0.35, 0.3, 0)
    s.collection.objects.link(sol)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    cam.data.type = "ORTHO"
    s.collection.objects.link(cam)
    s.camera = cam
    return cam


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = [material("arb_corteza", "corteza.png", False, "corteza_n.png", "corteza_r.png"),
            material("arb_hoja", "hojas.png", True, "hojas_n.png")]
    if not (AQUI / "tex" / "lejos.png").exists():
        im = bpy.data.images.new("lejos", 8, 8, alpha=True)
        im.filepath_raw, im.file_format = str(AQUI / "tex" / "lejos.png"), "PNG"
        im.save()
    lejos = material("arb_lejos", "lejos.png", True)
    mats_l = mats + [lejos, material("arb_abeto", "abeto.png", True, "abeto_n.png")]
    cam = preparar_render()
    meta_f = TRA / "meta.json"
    meta = json.loads(meta_f.read_text()) if meta_f.exists() else {}
    for k, nombre in enumerate(ORDEN):
        if SOLO and nombre not in SOLO:
            continue
        m0, m1 = modelo(nombre, 0), modelo(nombre, 1)
        o0 = m0.objeto(nombre, mats_l)
        o1 = m1.objeto(nombre + "_lod1", mats_l)
        exportar(o0, AQUI / f"{nombre}.glb")
        exportar(o1, AQUI / f"{nombre}_lod1.glb")
        v = np.array([tuple(p) for p in m0.v])
        media = float(np.percentile(np.hypot(v[:, 0], v[:, 1]), 99.8))
        alto = float(v[:, 2].max())
        o1.hide_render = True
        o0.hide_render = False
        lado = max(2 * media, alto)
        cam.data.ortho_scale = lado
        for i in range(3):
            a = math.radians(i * 60)
            # la cámara mira hacia (-sin a, cos a); la lámina va por (cos a, sin a)
            cam.location = (math.sin(a) * 80, -math.cos(a) * 80, lado / 2)
            cam.rotation_euler = (math.radians(90), 0, a)
            bpy.context.scene.render.filepath = str(TRA / f"{nombre}_{i}.png")
            bpy.ops.render.render(write_still=True)
        # láminas: la foto es cuadrada de `lado`; se recorta a 2*media de ancho y alto de alto
        m2 = Malla()
        celda0 = k * 3
        for i in range(3):
            a = math.radians(i * 60)
            d = Vector((math.cos(a), math.sin(a), 0))
            base = len(m2.v)
            for sx, z in ((-1, 0), (1, 0), (1, alto), (-1, alto)):
                p = d * sx * media + Vector((0, 0, z))
                m2.v.append(p)
                nrm = d * sx * 0.12 + Vector((0, 0, 0.6 + 0.4 * (z > 0)))
                m2.n.append(tuple(nrm.normalized()))
            cel = celda0 + i
            cx, cy = cel % 8, cel // 8
            u0 = (cx + 0.5 - media / lado) / 8
            u1 = (cx + 0.5 + media / lado) / 8
            v0 = 1 - (cy + 1) / 8
            v1 = v0 + (alto / lado) / 8
            # dos caras opuestas separadas 2 cm: así ninguna se ve por el revés (el motor invierte la normal del revés)
            lado_n = Vector((math.sin(a), -math.cos(a), 0)) * .02
            esq = m2.v[base:]
            m2.v[base:] = [p + lado_n for p in esq]
            m2.v += [p - lado_n for p in esq]
            m2.n += m2.n[base:base + 4]
            m2.f.append(tuple(range(base, base + 4)))
            m2.uv.append(((u0, v0), (u1, v0), (u1, v1), (u0, v1)))
            m2.mat.append(2)
            m2.f.append((base + 7, base + 6, base + 5, base + 4))
            m2.uv.append(((u0, v1), (u1, v1), (u1, v0), (u0, v0)))
            m2.mat.append(2)
        o2 = m2.objeto(nombre + "_lod2", mats + [lejos])
        exportar(o2, AQUI / f"{nombre}_lod2.glb")
        meta[nombre] = dict(alto=alto, radio=media, celda=celda0, tri=[m0.triangulos(), m1.triangulos(), m2.triangulos()],
                            tronco=ESP[nombre]["r"])
        print("MODELO", nombre, meta[nombre])
        for o in (o0, o1, o2):
            bpy.data.objects.remove(o)
    meta_f.write_text(json.dumps(meta, indent=1))
    suelo(mats)
    mj = {"arb_corteza": {"tipo": "opaco", "color": "tex/corteza.png", "normal": "tex/corteza_n.png", "rugosidad": "tex/corteza_r.png", "metal": 0.0},
          "arb_hoja": {"tipo": "hoja", "color": "tex/hojas.png", "normal": "tex/hojas_n.png", "rugosidad": 0.72, "metal": 0.0},
          "arb_abeto": {"tipo": "hoja", "color": "tex/abeto.png", "normal": "tex/abeto_n.png", "rugosidad": 0.7, "metal": 0.0},
          "arb_lejos": {"tipo": "hoja", "color": "tex/lejos.png", "rugosidad": 0.9, "metal": 0.0},
          "arb_hojarasca": {"tipo": "recortado", "color": "tex/hojarasca.png", "normal": "tex/hojarasca_n.png", "rugosidad": 0.8, "metal": 0.0},
          "arb_hierba": {"tipo": "hoja", "color": "tex/hierba.png", "rugosidad": 0.85, "metal": 0.0}}
    (AQUI / "materiales.json").write_text(json.dumps(mj, indent=1))


def suelo(mats):
    """hojarasca, hojarasca_bordillo y hierba_a, hierba_b, hierba_c."""
    hs = material("arb_hojarasca", "hojarasca.png", True, "hojarasca_n.png")
    hb = material("arb_hierba", "hierba.png", True)
    for nombre, (ax, ay), uv in (("hojarasca", (1.0, 1.0), (0.0, 0.0, 0.5, 1.0)),
                                 ("hojarasca_bordillo", (1.2, 0.3), (0.5, 0.75, 1.0, 1.0))):
        m = Malla()
        # rejilla 3x3 con algo de relieve: las hojas no están planas
        rng = random.Random(77)
        for j in range(4):
            for i in range(4):
                z = 0.0 if i in (0, 3) or j in (0, 3) else rng.uniform(.012, .045)
                m.v.append(Vector((-ax + 2 * ax * i / 3, -ay + 2 * ay * j / 3, z)))
                m.n.append((0.0, 0.0, 1.0))
        u = lambda i: uv[0] + (uv[2] - uv[0]) * (0.003 + 0.994 * i / 3)
        v = lambda j: uv[1] + (uv[3] - uv[1]) * (0.003 + 0.994 * j / 3)
        for j in range(3):
            for i in range(3):
                a = j * 4 + i
                m.f.append((a, a + 1, a + 5, a + 4))
                m.uv.append(((u(i), v(j)), (u(i + 1), v(j)), (u(i + 1), v(j + 1)), (u(i), v(j + 1))))
                m.mat.append(0)
        o = m.objeto(nombre, [hs])
        exportar(o, AQUI / f"{nombre}.glb")
        bpy.data.objects.remove(o)
    # matas: tarjetas cruzadas y algo vencidas; (ancho, alto, celdas)
    for nombre, ancho, alto, celdas, semilla in (("hierba_a", .46, .14, (0, 0, 1), 1), ("hierba_b", .55, .15, (1, 0, 1), 2),
                                                  ("hierba_c", .55, .36, (2, 3, 3), 3)):
        rng = random.Random(semilla)
        m = Malla()
        for k in range(4):
            a = k * math.pi / 4 + rng.uniform(-.2, .2)
            d = Vector((math.cos(a), math.sin(a), 0))
            fuera = Vector((-d.y, d.x, 0))
            abre = .13 if nombre == "hierba_c" else .24
            c0 = Vector((rng.uniform(-abre, abre), rng.uniform(-abre, abre), -.012))
            w, h = ancho * rng.uniform(.75, 1.05), alto * rng.uniform(.75, 1.15)
            alza = Vector((0, 0, h)) + fuera * h * rng.uniform(-.22, .22)
            base = len(m.v)
            m.v += [c0 - d * w / 2, c0 + d * w / 2, c0 + d * w / 2 + alza, c0 - d * w / 2 + alza]
            m.n += [(0.0, 0.0, 1.0)] * 4
            cel = celdas[k % 3]
            u0, v0 = (cel % 2) * .5 + .002, .5 - (cel // 2) * .5 + .002
            uvs = ((u0, v0), (u0 + .496, v0), (u0 + .496, v0 + .496), (u0, v0 + .496))
            m.f.append(tuple(range(base, base + 4)))
            m.uv.append(uvs)
            m.mat.append(0)
            otra = len(m.v)
            m.v += [p - fuera * .004 for p in m.v[base:base + 4]]
            m.n += [(0.0, 0.0, 1.0)] * 4
            m.f.append(tuple(range(otra, otra + 4))[::-1])
            m.uv.append(uvs[::-1])
            m.mat.append(0)
        o = m.objeto(nombre, [hb])
        exportar(o, AQUI / f"{nombre}.glb")
        bpy.data.objects.remove(o)


main()
