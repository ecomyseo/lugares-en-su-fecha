"""blender -b -t 2 -P gen.py -- [nombres...] : modelos de árbol y arbusto (lod0, lod1, lod2) y vistas para el lod2.

Madera: tubos sobre curvas, con raíces abiertas. Hoja: ramillos recortados (tex/hojas.png, 4x4) doblados por el nervio
y orientados cada uno a su aire; a 0,75 m de ramillo la hoja mide unos 10 cm. El olmo americano tiene su propio porte
(cruz baja, ramas que suben en jarrón, se arquean y cuelgan); el sauce, cortinas. El lod2 son tres láminas cruzadas con
el propio árbol renderizado (las junta colocar.py en tex/lejos.png).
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
Z = Vector((0, 0, 1))
AUREO = 2.39996

# H alto, R radio de copa, r radio del tronco (a 1,4 m), hb altura de la cruz, n ramillos en lod0, lado del ramillo (m),
# hojas = celdas del atlas (repetidas = más peso), corteza = tira, pelado = fracción de puntas sin hoja
ESP = {
    "olmo_a": dict(porte="olmo", H=23, R=11.5, r=.64, hb=4.6, ramas=5, sesgo=.45, n=4600, lado=.80, hojas=[0, 0, 0, 1], corteza=4, pelado=.33),
    "olmo_b": dict(porte="olmo", H=21, R=10.5, r=.55, hb=3.8, ramas=6, sesgo=.35, n=4200, lado=.78, hojas=[0, 0, 1, 1], corteza=4, pelado=.38),
    "olmo_c": dict(porte="olmo", H=19, R=9.5, r=.46, hb=3.4, ramas=6, sesgo=0, n=4500, lado=.76, hojas=[1, 1, 0], corteza=4, pelado=.16),
    "olmo_joven": dict(porte="olmo", H=11, R=4.6, r=.14, hb=2.6, ramas=4, sesgo=0, n=1300, lado=.66, hojas=[1, 1, 0], corteza=4, pelado=.14),
    "olmo_seco": dict(porte="olmo", H=20, R=9.0, r=.56, hb=3.6, ramas=6, sesgo=0, n=1700, lado=.76, hojas=[0], corteza=4, pelado=.34, secas=2),
    "roble_rojo": dict(porte="copa", H=20, R=8.6, r=.43, hb=3.2, ramas=7, n=4800, lado=.84, hojas=[2, 2, 3], corteza=3, pelado=.08, forma="redonda"),
    "roble": dict(porte="copa", H=17, R=6.6, r=.32, hb=3.0, ramas=9, n=3000, lado=.78, hojas=[12], atlas=1, corteza=3, pelado=.08, forma="oval", guia=True),
    "arce_rojo": dict(porte="copa", H=13, R=5.2, r=.23, hb=2.3, ramas=7, n=2500, lado=.70, hojas=[4, 4, 4, 5], corteza=1, pelado=.12, forma="oval"),
    "arce": dict(porte="copa", H=14, R=6.0, r=.28, hb=2.6, ramas=7, n=2800, lado=.76, hojas=[11, 11, 11, 11], atlas=1, corteza=1, pelado=.10, forma="redonda"),
    "platano": dict(porte="copa", H=22, R=9.2, r=.50, hb=4.2, ramas=6, n=3500, lado=.95, hojas=[6, 6, 6, 1], corteza=0, pelado=.14, forma="redonda"),
    "tilo": dict(porte="copa", H=15, R=5.2, r=.28, hb=2.6, ramas=10, n=2800, lado=.70, hojas=[7], corteza=1, pelado=.12, forma="oval", guia=True),
    "cerezo_negro": dict(porte="copa", H=14, R=4.8, r=.23, hb=3.0, ramas=6, n=2100, lado=.70, hojas=[14], atlas=1, corteza=2, pelado=.13, forma="oval", tuerce=1.0),
    "cerezo": dict(porte="copa", H=7.5, R=4.4, r=.21, hb=1.4, ramas=6, n=2000, lado=.62, hojas=[15], atlas=1, corteza=2, pelado=.16, forma="plana"),
    "robinia": dict(porte="copa", H=16, R=5.4, r=.26, hb=4.2, ramas=6, n=2000, lado=.90, hojas=[9], corteza=6, pelado=.20, forma="oval", tuerce=1.3),
    "sauce": dict(porte="sauce", H=13, R=7.0, r=.50, hb=2.0, ramas=7, n=3000, lado=.80, hojas=[10], corteza=6, pelado=0),
    "cipres": dict(porte="guia", H=18, R=3.6, r=.34, hb=2.4, ramas=46, n=2800, lado=.66, hojas=[11], corteza=7, pelado=0, forma="cono"),
    "haya": dict(porte="copa", H=18, R=8.4, r=.56, hb=2.2, ramas=8, n=4200, lado=.74, hojas=[12, 12, 12, 1], corteza=5, pelado=.05, forma="redonda"),
    "tulipero": dict(porte="guia", H=23, R=5.6, r=.40, hb=6.5, ramas=30, n=2900, lado=.82, hojas=[5, 7, 7], corteza=6, pelado=0, forma="oval"),
    "ginkgo": dict(porte="guia", H=13, R=3.4, r=.20, hb=2.6, ramas=26, n=2000, lado=.56, hojas=[1], corteza=6, pelado=0, forma="cono"),
    "cornejo": dict(porte="copa", H=5.2, R=3.0, r=.10, hb=1.2, ramas=6, n=1100, lado=.52, hojas=[13], corteza=2, pelado=.08, forma="plana"),
    "pino": dict(porte="pino", H=16, R=4.6, r=.30, hb=3.6, ramas=22, n=2300, lado=.66, hojas=[14], corteza=7, pelado=0),
    "arbusto": dict(porte="mata", H=2.3, R=1.6, r=.022, hb=.1, ramas=16, n=420, lado=.46, hojas=[15, 15, 1], corteza=3, pelado=0),
    "arbusto_rojo": dict(porte="mata", H=1.7, R=1.3, r=.018, hb=.1, ramas=14, n=300, lado=.42, hojas=[13, 13, 15], corteza=3, pelado=0),
    "seto": dict(porte="mata", H=1.1, R=.75, r=.016, hb=.1, ramas=14, n=250, lado=.38, hojas=[15], corteza=3, pelado=0),
    "cerezo_negro_b": dict(porte="copa", H=11, R=4.6, r=.19, hb=2.0, ramas=5, n=1700, lado=.70, hojas=[14], atlas=1, corteza=2, pelado=.2, forma="redonda", tuerce=1.7),
    "falso_platano": dict(porte="copa", H=17, R=7.0, r=.34, hb=2.8, ramas=7, n=3200, lado=.80, hojas=[0], atlas=1, corteza=1, pelado=.12, forma="redonda"),
    "fresno": dict(porte="copa", H=19, R=6.4, r=.33, hb=4.0, ramas=7, n=1300, lado=.92, hojas=[1], atlas=1, corteza=3, pelado=.3, forma="oval"),
    "olmo_ingles": dict(porte="copa", H=21, R=6.2, r=.46, hb=3.4, ramas=10, n=3800, lado=.74, hojas=[10], atlas=1, corteza=4, pelado=.06, forma="oval", guia=True),
    "ailanto": dict(porte="copa", H=16, R=5.8, r=.27, hb=4.0, ramas=5, n=1600, lado=1.0, hojas=[2], atlas=1, corteza=5, pelado=.14, forma="redonda", tuerce=.9),
    "roble_turco": dict(porte="copa", H=18, R=7.2, r=.36, hb=3.0, ramas=8, n=3600, lado=.76, hojas=[3], atlas=1, corteza=3, pelado=.05, forma="oval"),
    "morera": dict(porte="copa", H=10, R=5.4, r=.30, hb=1.8, ramas=6, n=2200, lado=.70, hojas=[4], atlas=1, corteza=6, pelado=.12, forma="redonda", tuerce=1.2),
    "almez": dict(porte="copa", H=17, R=7.0, r=.34, hb=3.2, ramas=7, n=3000, lado=.72, hojas=[5], atlas=1, corteza=5, pelado=.14, forma="redonda"),
    "sasafras": dict(porte="copa", H=13, R=4.2, r=.22, hb=3.2, ramas=8, n=1900, lado=.66, hojas=[6], atlas=1, corteza=4, pelado=.1, forma="oval", tuerce=1.4, guia=True),
    "carpe": dict(porte="copa", H=8.5, R=4.0, r=.15, hb=1.6, ramas=7, n=1700, lado=.60, hojas=[7], atlas=1, corteza=5, pelado=.08, forma="redonda", tuerce=.9),
    "liquidambar": dict(porte="guia", H=19, R=4.8, r=.32, hb=3.0, ramas=34, n=3000, lado=.72, hojas=[8], atlas=1, corteza=3, pelado=0, forma="oval"),
    "tilo_plata": dict(porte="copa", H=18, R=6.4, r=.36, hb=2.8, ramas=9, n=3300, lado=.72, hojas=[9], atlas=1, corteza=5, pelado=.08, forma="oval", guia=True),
    "gleditsia": dict(porte="copa", H=14, R=6.6, r=.27, hb=3.2, ramas=6, n=1700, lado=.90, hojas=[13], atlas=1, corteza=2, pelado=.16, forma="plana"),
}
ORDEN = list(ESP)
SIN_LEJOS = ("arbusto", "arbusto_rojo", "seto")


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
        self.hoja_mat = 1

    def tubo(self, pts, rads, lados, tira, raices=0.0, rugoso=0.0):
        rep = max(1, int(round(2 * math.pi * rads[min(1, len(rads) - 1)] / 0.8)))
        lados = max(3, int(math.ceil(lados / rep)) * rep)
        porv = lados // rep
        t0 = (pts[1] - pts[0]).normalized()
        u = t0.orthogonal().normalized()
        base = len(self.v)
        for i, p in enumerate(pts):
            t = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
            u = (u - t * u.dot(t)).normalized()
            w = t.cross(u)
            for k in range(lados + 1):
                a = 2 * math.pi * (k % lados) / lados
                radio = rads[i]
                if raices and p.z < 1.3:
                    radio *= 1 + raices * max(0, 1 - max(p.z, 0) / 1.3) ** 2.5 * (1.4 + math.sin(a * 5 + 1.7) + .5 * math.sin(a * 3))
                d = u * math.cos(a) + w * math.sin(a)
                if rugoso:
                    radio *= 1 + rugoso * noise.noise((p + d * radio) * 2.6)
                self.v.append(p + d * radio)
                self.n.append(tuple(d))
        l0 = 0.0
        for i in range(len(pts) - 1):
            l1 = l0 + (pts[i + 1] - pts[i]).length / 3.2
            for k in range(lados):
                a, b = base + i * (lados + 1) + k, base + (i + 1) * (lados + 1) + k
                self.f.append((a, a + 1, b + 1, b))
                u0 = (tira + 0.004 + 0.992 * (k % porv) / porv) / 8
                u1 = (tira + 0.004 + 0.992 * (k % porv + 1) / porv) / 8
                self.uv.append(((u0, l0), (u1, l0), (u1, l1), (u0, l1)))
                self.mat.append(0)
            l0 = l1

    def ramillo(self, pie, eje, normal, largo, ancho, celda, centro, rng, plano=False):
        """Ramillo de hoja: doblado por el nervio (4 triángulos) y con la punta caída; en lod1, plano (2)."""
        eje = eje.normalized()
        lado = eje.cross(normal)
        if lado.length < 1e-3:
            lado = eje.orthogonal()
        lado.normalize()
        alto = lado.cross(eje).normalized()
        if alto.z < 0:
            alto = -alto
        ala = 0 if plano else ancho * rng.uniform(.10, .24)
        caida = largo * rng.uniform(.04, .22)
        cx, cy = celda % 4, celda // 4
        us = [cx / 4 + 0.001, cx / 4 + 0.125, (cx + 1) / 4 - 0.001]
        v0, v1 = 1 - (cy + 1) / 4 + 0.001, 1 - cy / 4 - 0.001
        if rng.random() < .5:
            us = us[::-1]
        columnas = (0, 2) if plano else (0, 1, 2)
        base = len(self.v)
        for j in range(2):
            for i in columnas:
                p = pie + lado * ancho * (i - 1) / 2 + eje * largo * (j - .03) + alto * (-ala if i != 1 else 0) - Z * caida * j
                self.v.append(p)
                n = p - centro
                n = Vector((n.x, n.y, n.z * 0.8)).normalized() * .8 + Z * .45 + alto * .45 + lado * (.3 * (i - 1))
                self.n.append(tuple(n.normalized()))
        m = len(columnas)
        for i in range(m - 1):
            a = base + i
            cara = (a, a + 1, a + m + 1, a + m)
            ua, ub = us[columnas[i]], us[columnas[i + 1]]
            uvs = ((ua, v0), (ub, v0), (ub, v1), (ua, v1))
            if (self.v[a + 1] - self.v[a]).cross(self.v[a + m] - self.v[a]).dot(alto) < 0:
                cara, uvs = cara[::-1], uvs[::-1]
            self.f.append(cara)
            self.uv.append(uvs)
            self.mat.append(self.hoja_mat)

    def triangulos(self):
        return sum(len(f) - 2 for f in self.f)

    def objeto(self, nombre, materiales):
        me = bpy.data.meshes.new(nombre)
        me.from_pydata([tuple(p) for p in self.v], [], self.f)
        uvl = me.uv_layers.new(name="UVMap")
        uvl.data.foreach_set("uv", [c for cara in self.uv for par in cara for c in par])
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
# cada línea: (nivel, puntos, radios). cada grumo: (centro, radio, dirección, seco)
def azar(rng, s):
    return Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-.8, 1))) * s


def tronco(rng, c, hasta, inclina=.25, guia=False):
    r = c["r"]
    top = Vector((rng.uniform(-inclina, inclina), rng.uniform(-inclina, inclina), hasta))
    pts = [Vector((0, 0, -.3)), Vector((0, 0, .15)), Vector((0, 0, .7)), top * .45 + Vector((rng.uniform(-.08, .08), rng.uniform(-.08, .08), hasta * .12)), top]
    rads = [r * 1.35, r * 1.2, r * 1.04, r * .94, r * (.12 if guia else .82)]
    return catmull(pts, rads, .55)


def punto(curva, f):
    pts, rads = curva
    i = min(len(pts) - 2, max(0, int(f * (len(pts) - 1))))
    k = f * (len(pts) - 1) - i
    return pts[i].lerp(pts[i + 1], k), rads[i] + (rads[i + 1] - rads[i]) * k, (pts[i + 1] - pts[i]).normalized()


def olmo(c, rng):
    H, R, r, hb = c["H"], c["R"], c["r"], c["hb"]
    lineas, grumos = [], []
    eje = tronco(rng, c, hb, .2)
    lineas.append((0, *eje))
    cruz = eje[0][-1]
    n = c["ramas"]
    fase = rng.uniform(0, 6.3)
    for i in range(n):
        a = fase + i * 2 * math.pi / n + rng.uniform(-.35, .35)
        d = Vector((math.cos(a), math.sin(a), 0))
        lado = Vector((-d.y, d.x, 0))
        alcance = R * rng.uniform(.72, 1.0) * (1 + c["sesgo"] * d.x)          # +x: hacia el paseo
        alto = (H - hb) * rng.uniform(.80, 1.0)
        if i == 0 and c["sesgo"] == 0:
            alcance *= .4
            alto = H - hb
        ini = cruz - Z * rng.uniform(0, .9)
        ctrl = [ini,
                ini + d * alcance * .14 + Z * alto * .34 + lado * rng.uniform(-.5, .5),
                ini + d * alcance * .36 + Z * alto * .66 + lado * rng.uniform(-1.0, 1.0),
                ini + d * alcance * .66 + Z * alto * .87 + lado * rng.uniform(-1.2, 1.2),
                ini + d * alcance * .98 + Z * alto * .80 + lado * rng.uniform(-1.4, 1.4),
                ini + d * alcance * 1.12 + Z * alto * .62 + lado * rng.uniform(-1.6, 1.6)]
        rb = r * rng.uniform(.52, .68)
        rama = catmull(ctrl, [rb, rb * .8, rb * .6, rb * .38, rb * .18, .018], .8)
        lineas.append((1, *rama))
        seca = i < c.get("secas", 0) + (0 if c["sesgo"] else 0) and i > 0
        largo = sum((rama[0][j + 1] - rama[0][j]).length for j in range(len(rama[0]) - 1))
        m = int(largo / 1.25)
        for k in range(m):
            f = .22 + .78 * (k + rng.random()) / m
            p, rp, t = punto(rama, f)
            giro = 1 if (k % 2) else -1
            s = t.cross(Z).normalized() if t.cross(Z).length > .1 else lado
            dr = (s * giro * rng.uniform(.6, 1.0) + t * rng.uniform(.1, .6) + Z * rng.uniform(-.1, .75) + azar(rng, .25)).normalized()
            ll = R * rng.uniform(.18, .40) * (1.15 - f * .45)
            sec = catmull([p, p + dr * ll * .45 + Z * ll * .12, p + dr * ll * .82 + Z * ll * .06, p + dr * ll - Z * ll * rng.uniform(.15, .42)],
                          [min(rp * .6, r * .22), min(rp * .4, r * .13), .03, .012], .6)
            lineas.append((2, *sec))
            muerta = seca or rng.random() < c["pelado"] * .5
            for fr in (.5, .78, 1.0):
                q, _, tq = punto(sec, min(fr, .999))
                fin = q + Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-.8, .6))) * R * .085
                lineas.append((3, [q, q.lerp(fin, .55) + Z * .15, fin], [.016, .01, .004]))
                grumos.append((fin, R * .085, fin - q, muerta))
        grumos.append((rama[0][-1].copy(), R * .08, d, seca))
        # copa interior: ramas cortas que suben desde los brazos
        for f in (.45, .62, .78):
            p, rp, t = punto(rama, f)
            fin = p + Vector((rng.uniform(-.6, .6), rng.uniform(-.6, .6), rng.uniform(.5, 1.0))) * R * .2
            fin.z = min(fin.z, H - .4)
            lineas.append((2, [p, p.lerp(fin, .5) + azar(rng, .3), fin], [min(.07, rp * .5), .03, .008]))
            grumos.append((fin, R * .1, fin - p, seca))
    # brotes en el tronco, muy del olmo
    for _ in range(int(14 * r / .5)):
        z = rng.uniform(2.2, hb)
        a = rng.uniform(0, 6.3)
        p = Vector((math.cos(a) * r * .9, math.sin(a) * r * .9, z))
        fin = p + Vector((math.cos(a), math.sin(a), rng.uniform(.3, 1.2))) * rng.uniform(.25, .55)
        lineas.append((3, [p, fin], [.012, .004]))
        if rng.random() < .35:
            grumos.append((fin, .18, fin - p, False))
    return lineas, grumos


def silueta(forma, t):
    if forma == "cono":
        return max(.12, min(1.0, 0.5 + t * 3) * (1 - t * 0.85))
    if forma == "oval":
        return max(.2, math.sin(math.pi * (0.1 + 0.83 * t)) ** 0.7)
    if forma == "plana":
        return max(.25, math.sin(math.pi * (0.12 + 0.8 * t)) ** 0.45)
    return max(.25, math.sin(math.pi * (0.1 + 0.82 * t)) ** 0.5)


def copa(c, rng):
    H, R, r, hb = c["H"], c["R"], c["r"], c["hb"]
    lineas, grumos = [], []
    tuerce = c.get("tuerce", .5)
    guia = c.get("guia", False)
    eje = tronco(rng, c, H * .93 if guia else hb * 1.15, .25 + tuerce * .25, guia)
    lineas.append((0, *eje))
    paso = max(.9, R * .27)
    pts = []
    nobj = int(min(150, max(26, (R * R * (H - hb)) / paso ** 3 * 2.4)))
    fase = rng.uniform(0, 6.3)
    k = 0
    while len(pts) < nobj and k < 8000:
        k += 1
        t = rng.random()
        rmax = R * silueta(c["forma"], t) * (1 + 0.22 * math.sin(3 * (k * AUREO) + fase + t * 7))
        rho = rmax * rng.random() ** 0.30 * 0.92 * (1.22 if rng.random() < .12 else 1.0)
        a = k * AUREO + rng.uniform(-.4, .4)
        p = Vector((rho * math.cos(a), rho * math.sin(a), hb + t * (H - hb - paso * .5)))
        if all((p - q).length > paso * .66 for q in pts) or k > 5000:
            pts.append(p)
    # ramas principales: agrupan las puntas por sector
    g = np.array([tuple(p) for p in pts])
    esc = np.array((1, 1, 1.5 if guia else .6))
    nr = c["ramas"]
    cen = (g * esc)[np.random.default_rng(len(pts)).choice(len(g), min(nr, len(g)), replace=False)]
    for _ in range(12):
        eti = (((g * esc)[:, None] - cen[None]) ** 2).sum(2).argmin(1)
        for i in range(len(cen)):
            if (eti == i).any():
                cen[i] = (g * esc)[eti == i].mean(0)
    for i in range(len(cen)):
        mios = [pts[j] for j in range(len(pts)) if eti[j] == i]
        if not mios:
            continue
        fin = sum(mios, Vector()) / len(mios)
        if guia:
            z = max(hb * .85, min(fin.z - math.hypot(fin.x, fin.y) * .6, H * .88))
            q = min(eje[0], key=lambda p: abs(p.z - z))
            rb = max(.04, eje[1][eje[0].index(q)] * .6)
        else:
            q = min(eje[0], key=lambda p: abs(p.z - rng.uniform(hb * .75, hb * 1.15)))
            rb = r * rng.uniform(.48, .68)
        ini = q.copy()
        d = fin - ini
        L = d.length
        p1 = ini + d * .28 + azar(rng, L * .08 * tuerce) + Z * L * .14
        p2 = ini + d * .66 + azar(rng, L * .11 * tuerce) + Z * L * .08
        la = catmull([ini, p1, p2, fin], [rb, rb * .72, rb * .42, .03], max(.3, L / 8))
        lineas.append((1, *la))
        for gr in mios:
            desde = len(la[0]) // 4
            j = min(range(desde, len(la[0])), key=lambda n: (la[0][n] - gr).length + la[1][n] * 2)
            a, ra = la[0][j], min(la[1][j] * .72, r * .3)
            dist = (gr - a).length
            if dist < .2:
                grumos.append((gr, paso * .62, gr - centro_copa(c), False))
                continue
            m = a.lerp(gr, .5) + azar(rng, dist * .16 * tuerce) + Z * dist * .1
            sa = catmull([a, m, gr], [ra, max(.014, ra * .6), .01], max(.25, dist / 4))
            lineas.append((2, *sa))
            seco = rng.random() < c["pelado"]
            grumos.append((gr, paso * .55, gr - a, seco))
            for _ in range(3):
                b, rb2, _t = punto(sa, rng.uniform(.3, .9))
                e = (gr - a).normalized() + Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-.6, .8)))
                f = b + e.normalized() * paso * rng.uniform(.45, .85)
                lineas.append((3, [b, b.lerp(f, .5) + azar(rng, .1), f], [min(.02, rb2 * .7), .01, .004]))
                grumos.append((f, paso * .38, f - b, seco or rng.random() < c["pelado"] * .4))
    return lineas, grumos


def centro_copa(c):
    return Vector((0, 0, c["hb"] + (c["H"] - c["hb"]) * .45))


def con_guia(c, rng):
    """Eje central hasta arriba y pisos de ramas: ciprés calvo, tulipero, ginkgo."""
    H, R, r, hb = c["H"], c["R"], c["r"], c["hb"]
    lineas, grumos = [], []
    eje = tronco(rng, c, H * .97, .2, True)
    lineas.append((0, *eje))
    n = c["ramas"]
    for i in range(n):
        f = i / (n - 1)
        z = hb + (H * .93 - hb) * f + rng.uniform(-.35, .35)
        ini = min(eje[0], key=lambda p: abs(p.z - z)).copy()
        a = i * AUREO + rng.uniform(-.5, .5)
        d = Vector((math.cos(a), math.sin(a), 0))
        ll = R * silueta(c["forma"], f) * rng.uniform(.75, 1.15)
        sube = .55 if c["forma"] == "oval" else .08
        fin = ini + d * ll + Z * ll * sube
        la = catmull([ini, ini + d * ll * .35 + Z * ll * (sube * .2), ini + d * ll * .72 + Z * ll * sube * .65, fin],
                     [max(.03, r * .38 * (1 - .6 * f)), .045, .025, .008], .45)
        lineas.append((1, *la))
        grumos.append((fin, .55, d, False))
        lat = Vector((-d.y, d.x, 0))
        for k, fr in enumerate((.3, .48, .66, .84)):
            q, rq, _t = punto(la, fr)
            g = q + lat * (1 if k % 2 else -1) * ll * rng.uniform(.12, .34) * (1 - fr * .5) + d * .25 + Z * rng.uniform(-.25, .35)
            lineas.append((2, [q, g], [min(.02, rq), .006]))
            grumos.append((g, .5, g - q, False))
    grumos.append((eje[0][-1] + Z * .2, .4, Z, False))
    return lineas, grumos


def pino(c, rng):
    H, R, r, hb = c["H"], c["R"], c["r"], c["hb"]
    lineas, grumos = [], []
    eje = tronco(rng, c, H * .96, .25, True)
    lineas.append((0, *eje))
    n = c["ramas"]
    for i in range(n):
        f = i / (n - 1)
        z = hb + (H * .9 - hb) * f + rng.uniform(-.3, .3)
        ini = min(eje[0], key=lambda p: abs(p.z - z)).copy()
        a = i * AUREO + rng.uniform(-.5, .5)
        ll = R * (1.05 - .75 * f) * rng.uniform(.6, 1.15)
        d = Vector((math.cos(a), math.sin(a), 0))
        fin = ini + d * ll + Z * rng.uniform(0, .7)
        la = catmull([ini, ini + d * ll * .35 - Z * .25 + azar(rng, .2), ini + d * ll * .72 - Z * .1 + azar(rng, .2), fin],
                     [max(.035, r * .4 * (1 - .5 * f)), .05, .032, .012], .45)
        lineas.append((1, *la))
        grumos.append((fin, .5, d, False))
        for fr in (.45, .65, .85):
            q, _r, _t = punto(la, fr)
            g = q + Vector((-d.y, d.x, 0)) * rng.uniform(-1.1, 1.1) * (1 - .5 * f) + Z * rng.uniform(-.1, .55)
            lineas.append((2, [q, g], [.022, .008]))
            grumos.append((g, .48, g - q, False))
    grumos += [(eje[0][-1] + Z * .1, .45, Z, False)]
    return lineas, grumos


def sauce(c, rng):
    H, R, r, hb = c["H"], c["R"], c["r"], c["hb"]
    lineas, grumos = [], []
    eje = tronco(rng, c, hb, .5)
    lineas.append((0, *eje))
    cruz = eje[0][-1]
    for i in range(c["ramas"]):
        a = i * 2 * math.pi / c["ramas"] + rng.uniform(-.4, .4)
        d = Vector((math.cos(a), math.sin(a), 0))
        ll = R * rng.uniform(.6, .95)
        alto = (H - hb) * rng.uniform(.75, 1.0)
        rb = r * rng.uniform(.45, .65)
        la = catmull([cruz, cruz + d * ll * .2 + Z * alto * .55 + azar(rng, .4), cruz + d * ll * .5 + Z * alto * .92 + azar(rng, .5),
                      cruz + d * ll * .85 + Z * alto * .86, cruz + d * ll + Z * alto * .62], [rb, rb * .7, rb * .4, .05, .012], .7)
        lineas.append((1, *la))
        for k in range(13):
            f = .3 + .7 * (k + rng.random()) / 13
            p, rp, t = punto(la, min(f, .999))
            s = t.cross(Z)
            s = s.normalized() if s.length > .1 else d
            q = p + s * rng.uniform(-1.6, 1.6) + d * rng.uniform(-.4, 1.0) + Z * rng.uniform(-.3, .7)
            lineas.append((2, [p, p.lerp(q, .5) + Z * .4, q], [min(rp * .5, .045), .02, .008]))
            grumos.append((q, .5, q - p, False))
            if k % 3 == 0:
                grumos.append((p.lerp(q, .5), .5, q - p, False))
    return lineas, grumos


def mata(c, rng):
    H, R, r = c["H"], c["R"], c["r"]
    lineas, grumos = [], []
    for i in range(c["ramas"]):
        a = i * AUREO + rng.uniform(-.5, .5)
        abre = rng.uniform(.1, 1.0)
        ini = Vector((rng.uniform(-.25, .25), rng.uniform(-.25, .25), -.08))
        fin = Vector((math.cos(a) * R * abre, math.sin(a) * R * abre, H * rng.uniform(.6, 1.05) * (1.05 - .5 * abre)))
        m1 = ini.lerp(fin, .4) + Z * H * .16 + azar(rng, .1)
        m2 = ini.lerp(fin, .75) + Z * H * .1 + azar(rng, .14)
        la = catmull([ini, m1, m2, fin], [r, r * .75, r * .45, .003], .3)
        lineas.append((1, *la))
        for f in (.3, .5, .68, .85, .999):
            q = punto(la, f)[0] + azar(rng, .14)
            grumos.append((q, R * .24, fin - ini, False))
    return lineas, grumos


PORTES = {"olmo": olmo, "copa": copa, "guia": con_guia, "pino": pino, "sauce": sauce, "mata": mata}


def modelo(nombre, lod):
    c = ESP[nombre]
    rng = random.Random(1981 + ORDEN.index(nombre) * 101)
    lineas, grumos = PORTES[c["porte"]](c, rng)
    m = Malla()
    m.hoja_mat = 1 + c.get("atlas", 0)
    tira, gordo, porte = c["corteza"], c["r"] > .1, c["porte"]
    rl = random.Random(7)
    for nivel, pts, rads in lineas:
        if lod == 0:
            lados = (18 if gordo else 6) if nivel == 0 else {1: 9 if gordo else 3, 2: 4 if gordo else 3, 3: 3}[nivel]
            if nivel == 3 and porte == "olmo" and rl.random() < .45:
                continue
            if nivel >= 2 and len(pts) > 4:
                idx = sorted(set(range(0, len(pts), 2)) | {len(pts) - 1})
                pts, rads = [pts[i] for i in idx], [rads[i] for i in idx]
            m.tubo(pts, rads, lados, tira, raices=0.22 if nivel == 0 and gordo else 0.0, rugoso=0.09 if nivel < 2 and gordo else 0.0)
        else:
            if nivel >= 2 or porte == "mata":
                continue
            if porte in ("guia", "pino") and nivel == 1 and rl.random() < .6:
                continue
            idx = sorted(set(range(0, len(pts), 3)) | {len(pts) - 1})
            m.tubo([pts[i] for i in idx], [rads[i] * 1.1 for i in idx], 8 if nivel == 0 else 3, tira)
    # raíces que asoman y se hunden
    if lod == 0 and gordo and porte != "mata":
        r = c["r"]
        for i in range(rng.randint(5, 7)):
            a = i * 1.1 + rng.uniform(-.3, .3)
            d = Vector((math.cos(a), math.sin(a), 0))
            s = Vector((-d.y, d.x, 0))
            ll = r * rng.uniform(2.2, 4.6)
            la = catmull([d * r * .5 + Z * r * .9, d * r * 1.35 + Z * r * .22, d * ll * .65 + s * rng.uniform(-.25, .25) + Z * .02,
                          d * ll + s * rng.uniform(-.4, .4) - Z * .12], [r * .42, r * .27, r * .12, .02], .25)
            m.tubo(*la, 6, tira, rugoso=.15)

    centro = centro_copa(c)
    rng = random.Random(5000 + ORDEN.index(nombre))
    vivos = [g for g in grumos if not g[3]]
    if porte in ("mata",):
        vivos = grumos
    else:
        sel = random.Random(11)
        pel = c["pelado"] if porte == "olmo" else 0
        vivos = [g for g in vivos if sel.random() > pel]
    n = c["n"] if lod == 0 else int(min(c["n"] * .17, 560))
    lado0 = c["lado"] * (1.0 if lod == 0 else (c["n"] / n) ** .5 * .92)
    pesos = [g[1] ** 2 * rng.uniform(.4, 1.6) for g in vivos]
    total = sum(pesos)
    acum = 0.0
    puestos = 0
    for (g, rg, dire, _s), peso in zip(vivos, pesos):
        acum += peso
        cuantos = int(round(n * acum / total)) - puestos
        puestos += cuantos
        hoja = rng.choice(c["hojas"])                       # cada grumo vira a su ritmo
        for _ in range(cuantos):
            while True:
                d = Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-1, 1)))
                if d.length <= 1:
                    break
            p = g + Vector((d.x * rg, d.y * rg, d.z * rg * (.45 if c.get("forma") == "plana" else .7)))
            lado = lado0 * rng.uniform(.72, 1.18)
            celda = hoja if rng.random() < .82 else rng.choice(c["hojas"])
            fuera = (p - g) * .8 + dire.normalized() * .6 + (p - centro).normalized() * .35
            if porte == "sauce":
                eje = Vector((rng.uniform(-.12, .12), rng.uniform(-.12, .12), -1))
                normal = Vector((math.cos(_ * 2.4), math.sin(_ * 2.4), .1))
                largo = lado * rng.uniform(1.6, 3.6)
                largo = min(largo, max(.5, p.z - .5))
                m.ramillo(p + Z * .25, eje, normal, largo, lado * .55, celda, Vector((0, 0, p.z)), rng, lod > 0)
                continue
            if porte == "pino":
                eje = Vector((rng.uniform(-.7, .7), rng.uniform(-.7, .7), rng.uniform(.15, 1.0)))
                normal = Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-.2, .8)))
            else:
                eje = fuera.normalized() + Vector((rng.uniform(-.8, .8), rng.uniform(-.8, .8), rng.uniform(-.9, .45)))
                normal = Z * rng.uniform(.4, 1.4) + fuera.normalized() * .5 + Vector((rng.uniform(-.9, .9), rng.uniform(-.9, .9), 0))
            pie = p - eje.normalized() * lado * .5
            pie.z = max(pie.z, .04)
            m.ramillo(pie, eje, normal, lado, lado, celda, centro, rng, lod > 0)
    return m


# ------------------------------------------------------------------ materiales de Blender
def material(nombre, png, recorte, normal=None, rugos=None):
    m = bpy.data.materials.new(nombre)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value = 0.85
    b.inputs["Specular IOR Level"].default_value = 0.2

    def tex(f, color=True):
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = bpy.data.images.load(str(AQUI / "tex" / f), check_existing=True)
        if not color:
            t.image.colorspace_settings.name = "Non-Color"
        return t

    t = tex(png)
    nt.links.new(t.outputs["Color"], b.inputs["Base Color"])
    if rugos:
        nt.links.new(tex(rugos, False).outputs["Color"], b.inputs["Roughness"])
    if normal:
        nm = nt.nodes.new("ShaderNodeNormalMap")
        nt.links.new(tex(normal, False).outputs["Color"], nm.inputs["Color"])
        nt.links.new(nm.outputs["Normal"], b.inputs["Normal"])
    if recorte:
        cl = nt.nodes.new("ShaderNodeMath")
        cl.operation = "GREATER_THAN"
        cl.inputs[1].default_value = 0.4
        nt.links.new(t.outputs["Alpha"], cl.inputs[0])
        nt.links.new(cl.outputs[0], b.inputs["Alpha"])
    return m


def exportar(o, fichero):
    bpy.ops.object.select_all(action="DESELECT")
    o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=str(fichero), export_format="GLB", use_selection=True, export_yup=True,
                              export_image_format="NONE", export_materials="EXPORT", export_animations=False)


def preparar_render():
    s = bpy.context.scene
    s.render.engine = "CYCLES"
    s.cycles.samples = 8
    s.cycles.max_bounces = 3
    s.cycles.transparent_max_bounces = 32
    s.render.film_transparent = True
    s.render.image_settings.file_format = "PNG"
    s.render.image_settings.color_mode = "RGBA"
    s.view_settings.view_transform = "Standard"
    s.render.resolution_x = s.render.resolution_y = 320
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
            material("arb_hoja", "hojas.png", True, "hojas_n.png"),
            material("arb_hoja2", "hojas2.png", True, "hojas2_n.png")]
    lejos = []
    for k, nom in enumerate(("lejos", "lejos2")):
        if not (AQUI / "tex" / f"{nom}.png").exists():
            im = bpy.data.images.new(nom, 8, 8, alpha=True)
            im.filepath_raw, im.file_format = str(AQUI / "tex" / f"{nom}.png"), "PNG"
            im.save()
        lejos.append(material(f"arb_{nom}", f"{nom}.png", True))
    cam = preparar_render()
    meta_f = TRA / "meta.json"
    meta = json.loads(meta_f.read_text()) if meta_f.exists() else {}
    celda0 = 0
    for nombre in ORDEN:
        tiene_lejos = nombre not in SIN_LEJOS
        mi_celda = celda0
        celda0 += 3 if tiene_lejos else 0
        if SOLO and nombre not in SOLO:
            continue
        m0, m1 = modelo(nombre, 0), modelo(nombre, 1)
        o0 = m0.objeto(nombre, mats)
        o1 = m1.objeto(nombre + "_lod1", mats)
        exportar(o0, AQUI / f"{nombre}.glb")
        exportar(o1, AQUI / f"{nombre}_lod1.glb")
        v = np.array([tuple(p) for p in m0.v])
        media = float(np.percentile(np.hypot(v[:, 0], v[:, 1]), 99.7))
        alto = float(v[:, 2].max())
        meta[nombre] = dict(alto=alto, radio=media, celda=mi_celda, lejos=tiene_lejos, tri=[m0.triangulos(), m1.triangulos()], tronco=ESP[nombre]["r"])
        o1.hide_render = True
        o2 = None
        if tiene_lejos:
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
                base = len(m2.v)
                for sx, z in ((-1, 0), (1, 0), (1, alto), (-1, alto)):
                    m2.v.append(d * sx * media + Vector((0, 0, z)))
                    m2.n.append(tuple((d * sx * 0.3 + Vector((0, 0, 0.6 + 0.4 * (z > 0)))).normalized()))
                cel = (mi_celda + i) % 64
                hoja_lejos = 3 + (mi_celda + i) // 64
                cx, cy = cel % 8, cel // 8
                u0, u1 = (cx + 0.5 - media / lado) / 8, (cx + 0.5 + media / lado) / 8
                v0 = 1 - (cy + 1) / 8
                v1 = v0 + (alto / lado) / 8
                lado_n = Vector((math.sin(a), -math.cos(a), 0)) * .02
                esq = m2.v[base:]
                m2.v[base:] = [p + lado_n for p in esq]
                m2.v += [p - lado_n for p in esq]
                m2.n += m2.n[base:base + 4]
                m2.f.append(tuple(range(base, base + 4)))
                m2.uv.append(((u0, v0), (u1, v0), (u1, v1), (u0, v1)))
                m2.mat.append(hoja_lejos)
                m2.f.append((base + 7, base + 6, base + 5, base + 4))
                m2.uv.append(((u0, v1), (u1, v1), (u1, v0), (u0, v0)))
                m2.mat.append(hoja_lejos)
            o2 = m2.objeto(nombre + "_lod2", mats + lejos)
            exportar(o2, AQUI / f"{nombre}_lod2.glb")
        print("MODELO", nombre, meta[nombre], flush=True)
        for o in (o0, o1, o2):
            if o:
                bpy.data.objects.remove(o)
        meta_f.write_text(json.dumps(meta, indent=1))
    suelo()
    mj = {"arb_corteza": {"tipo": "opaco", "color": "tex/corteza.png", "normal": "tex/corteza_n.png", "rugosidad": "tex/corteza_r.png", "metal": 0.0},
          "arb_hoja": {"tipo": "hoja", "color": "tex/hojas.png", "normal": "tex/hojas_n.png", "rugosidad": 0.72, "metal": 0.0, "variacion": 0.3},
          "arb_hoja2": {"tipo": "hoja", "color": "tex/hojas2.png", "normal": "tex/hojas2_n.png", "rugosidad": 0.72, "metal": 0.0, "variacion": 0.3},
          "arb_lejos": {"tipo": "hoja", "color": "tex/lejos.png", "rugosidad": 0.9, "metal": 0.0, "variacion": 0.3},
          "arb_lejos2": {"tipo": "hoja", "color": "tex/lejos2.png", "rugosidad": 0.9, "metal": 0.0, "variacion": 0.3},
          "arb_hojarasca": {"tipo": "recortado", "color": "tex/hojarasca.png", "normal": "tex/hojarasca_n.png", "rugosidad": 0.8, "metal": 0.0},
          "arb_hierba": {"tipo": "hoja", "color": "tex/hierba.png", "rugosidad": 0.85, "metal": 0.0}}
    (AQUI / "materiales.json").write_text(json.dumps(mj, indent=1))


def suelo():
    """hojarasca, hojarasca_bordillo y hierba_a, hierba_b, hierba_c."""
    hs = material("arb_hojarasca", "hojarasca.png", True, "hojarasca_n.png")
    hb = material("arb_hierba", "hierba.png", True)
    for nombre, (ax, ay), uv in (("hojarasca", (1.0, 1.0), (0.0, 0.0, 0.5, 1.0)), ("hojarasca_bordillo", (1.2, 0.3), (0.5, 0.75, 1.0, 1.0))):
        m = Malla()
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
    for nombre, ancho, alto, celdas, semilla in (("hierba_a", .46, .14, (0, 0, 1), 1), ("hierba_b", .55, .16, (1, 0, 1), 2),
                                                 ("hierba_c", .55, .40, (2, 3, 3), 3)):
        rng = random.Random(semilla)
        m = Malla()
        for k in range(5):
            a = k * math.pi / 5 + rng.uniform(-.2, .2)
            d = Vector((math.cos(a), math.sin(a), 0))
            fuera = Vector((-d.y, d.x, 0))
            abre = .13 if nombre == "hierba_c" else .24
            c0 = Vector((rng.uniform(-abre, abre), rng.uniform(-abre, abre), -.012))
            w, h = ancho * rng.uniform(.75, 1.05), alto * rng.uniform(.75, 1.15)
            alza = Vector((0, 0, h)) + fuera * h * rng.uniform(-.3, .3)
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


if __name__ == "__main__":
    main()
