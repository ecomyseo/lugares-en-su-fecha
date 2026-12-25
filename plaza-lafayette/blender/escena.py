"""Monta Lafayette Square entera a partir de datos/plaza.json (LiDAR + OpenStreetMap).

Uso: blender -b -P escena.py -- <carpeta_renders> <muestras> <plaza.json> <carpeta_texturas> [vistas,separadas,por,comas]
"""
import json
import math
import os
import random
import sys

import bpy
from mathutils import Matrix, Vector
from mathutils.geometry import tessellate_polygon

ARGS = sys.argv[sys.argv.index("--") + 1:]
RENDERS, MUESTRAS, DATOS, TEX = ARGS[0], int(ARGS[1]), ARGS[2], ARGS[3]
VISTAS = ARGS[4].split(",") if len(ARGS) > 4 else ["aerea", "esquina", "maestri", "centro"]
AQUI = os.path.dirname(os.path.abspath(__file__))
D = json.load(open(DATOS, encoding="utf-8"))
azar = random.Random(21)

bpy.ops.wm.read_factory_settings(use_empty=True)
escena = bpy.context.scene


# ---------------------------------------------------------------- materiales
MATS = {}


def material(nombre, color=None, textura=None, rugoso=0.8, metal=0.0, tinte=None, relieve=0.0):
    if nombre in MATS:
        return MATS[nombre]
    m = bpy.data.materials.new(nombre)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value = rugoso
    b.inputs["Metallic"].default_value = metal
    if textura:
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = bpy.data.images.load(f"{TEX}/{textura}.png", check_existing=True)
        salida = t.outputs["Color"]
        if tinte:
            mz = nt.nodes.new("ShaderNodeMix")
            mz.data_type, mz.blend_type = "RGBA", "MULTIPLY"
            mz.inputs["Factor"].default_value = 1.0
            nt.links.new(salida, mz.inputs[6])
            mz.inputs[7].default_value = (*tinte, 1)
            salida = mz.outputs[2]
        nt.links.new(salida, b.inputs["Base Color"])
        if relieve:
            bu = nt.nodes.new("ShaderNodeBump")
            bu.inputs["Strength"].default_value = relieve
            bu.inputs["Distance"].default_value = 0.03
            nt.links.new(t.outputs["Color"], bu.inputs["Height"])
            nt.links.new(bu.outputs["Normal"], b.inputs["Normal"])
    else:
        b.inputs["Base Color"].default_value = (*color, 1)
    MATS[nombre] = m
    return m


for nombre, tex, rug, rel in [
    ("ladrillo_suelo", "ladrillo_suelo", .85, .5), ("asfalto", "asfalto", .9, .2), ("cesped", "cesped", .95, .6),
    ("tierra", "tierra", .95, .6), ("hormigon", "hormigon", .85, .3), ("ladrillo_rojo", "ladrillo_rojo", .85, .5),
    ("ladrillo_salmon", "ladrillo_salmon", .85, .5), ("ladrillo_pardo", "ladrillo_pardo", .85, .5),
    ("caliza", "caliza", .7, .25), ("marmol", "marmol", .55, .2), ("granito_rojo", "granito_rojo", .3, .1),
    ("granito_gris", "granito_gris", .6, .2), ("estuco", "estuco", .9, .2), ("fachada", "hormigon_fachada", .75, .25),
    ("corteza", "corteza", .95, 1.0),
]:
    material(nombre, textura=tex, rugoso=rug, relieve=rel)
material("vidrio", (0.016, 0.026, 0.034), rugoso=0.06, metal=0.6)
material("vidrio_azul", (0.035, 0.075, 0.12), rugoso=0.08, metal=0.7)
material("marco_blanco", (0.72, 0.70, 0.64), rugoso=0.6)
material("marco_oscuro", (0.018, 0.02, 0.018), rugoso=0.5, metal=0.4)
material("hierro", (0.008, 0.008, 0.009), rugoso=0.45, metal=0.7)
material("verde_farola", (0.012, 0.075, 0.045), rugoso=0.4, metal=0.5)
material("globo", (0.82, 0.84, 0.80), rugoso=0.15)
material("toldo", (0.008, 0.012, 0.07), rugoso=0.7)
material("cubierta", (0.11, 0.11, 0.115), rugoso=0.95)
material("cornisa", (0.62, 0.58, 0.50), rugoso=0.75)
material("pintura_blanca", (0.75, 0.75, 0.72), rugoso=0.7)
material("pintura_amarilla", (0.75, 0.48, 0.02), rugoso=0.7)
material("carril", (0.20, 0.18, 0.16), rugoso=0.35, metal=0.8)
material("bronce", (0.045, 0.072, 0.055), rugoso=0.42, metal=0.85)
material("papelera", (0.085, 0.040, 0.022), rugoso=0.55, metal=0.5)
material("cartel_azul", (0.015, 0.11, 0.16), rugoso=0.5)
material("madera_banco", (0.02, 0.055, 0.035), rugoso=0.6)


# ---------------------------------------------------------------- acumulador de mallas
class Lote:
    def __init__(self):
        self.g = {}

    def cara(self, mat, pts, uvs=None):
        v, f, u = self.g.setdefault(mat, ([], [], []))
        base = len(v)
        v.extend(pts)
        f.append(tuple(range(base, base + len(pts))))
        if uvs is None:
            uvs = [(p[0] / 2.0, p[1] / 2.0) for p in pts]
        u.extend(uvs)

    def poligono(self, mat, puntos, z, escala=2.0):
        pts = [Vector((x, y, z)) for x, y in puntos]
        for tri in tessellate_polygon([pts]):
            t = [pts[i] for i in tri]
            if (t[1] - t[0]).cross(t[2] - t[0]).z < 0:
                t.reverse()
            self.cara(mat, t, [(p.x / escala, p.y / escala) for p in t])

    def caja(self, mat, centro, tam, giro=0.0):
        cx, cy, cz = centro
        a, b, c = tam[0] / 2, tam[1] / 2, tam[2] / 2
        co, se = math.cos(giro), math.sin(giro)

        def p(x, y, z):
            return Vector((cx + x * co - y * se, cy + x * se + y * co, cz + z))

        e = [p(-a, -b, -c), p(a, -b, -c), p(a, b, -c), p(-a, b, -c), p(-a, -b, c), p(a, -b, c), p(a, b, c), p(-a, b, c)]
        for q, w, h in (((0, 1, 5, 4), tam[0], tam[2]), ((1, 2, 6, 5), tam[1], tam[2]), ((2, 3, 7, 6), tam[0], tam[2]),
                        ((3, 0, 4, 7), tam[1], tam[2]), ((4, 5, 6, 7), tam[0], tam[1]), ((3, 2, 1, 0), tam[0], tam[1])):
            self.cara(mat, [e[i] for i in q], [(0, 0), (w / 2, 0), (w / 2, h / 2), (0, h / 2)])

    def torno(self, mat, centro, perfil, lados=12, estrias=0.0, giro=0.0):
        """Sólido de revolución: perfil = [(radio, altura), ...]."""
        c = Vector(centro)
        for (r0, z0), (r1, z1) in zip(perfil, perfil[1:]):
            for k in range(lados):
                q = []
                for r, z, kk in ((r0, z0, k), (r0, z0, k + 1), (r1, z1, k + 1), (r1, z1, k)):
                    a = math.tau * kk / lados + giro
                    rr = r * (1 - estrias * (kk % 2))
                    q.append(c + Vector((math.cos(a) * rr, math.sin(a) * rr, z)))
                self.cara(mat, q, [(k / lados * 3, z0 / 2), ((k + 1) / lados * 3, z0 / 2),
                                   ((k + 1) / lados * 3, z1 / 2), (k / lados * 3, z1 / 2)])
        r, z = perfil[-1]
        if r > 0.02:
            self.cara(mat, [c + Vector((math.cos(math.tau * k / lados + giro) * r, math.sin(math.tau * k / lados + giro) * r, z))
                            for k in range(lados)])

    def barra(self, mat, a, b, ra, rb, lados=8):
        a, b = Vector(a), Vector(b)
        t = (b - a).normalized()
        n = t.orthogonal().normalized()
        m = t.cross(n)
        for k in range(lados):
            q = []
            for p, r, kk in ((a, ra, k), (a, ra, k + 1), (b, rb, k + 1), (b, rb, k)):
                ang = math.tau * kk / lados
                q.append(p + (n * math.cos(ang) + m * math.sin(ang)) * r)
            self.cara(mat, q)

    def crear(self, prefijo, col=None, suaves=()):
        col = col or escena.collection
        obs = []
        for mat, (v, f, u) in self.g.items():
            me = bpy.data.meshes.new(f"{prefijo}_{mat}")
            me.from_pydata(v, [], f)
            capa = me.uv_layers.new(name="UVMap")
            capa.data.foreach_set("uv", [x for par in u for x in par])
            if mat in suaves:
                me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
            me.materials.append(MATS[mat])
            ob = bpy.data.objects.new(f"{prefijo}_{mat}", me)
            col.objects.link(ob)
            obs.append(ob)
        return obs


def coleccion(nombre):
    """Colección que no está en la escena: solo se usa como plantilla para instanciar."""
    return bpy.data.collections.new(nombre)


def instancia(col, pos, giro=0.0, escala=(1, 1, 1), nombre="i"):
    if PIEZA_DE.get(col.name) and PIEZA_DE[col.name] not in PIEZAS:
        return None
    e = bpy.data.objects.new(nombre, None)
    e.instance_type = "COLLECTION"
    e.instance_collection = col
    e.location = pos
    e.rotation_euler = (0, 0, giro)
    e.scale = escala
    escena.collection.objects.link(e)
    return e


# ---------------------------------------------------------------- geometría 2D
def area(p):
    return sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(p, p[1:] + p[:1])) / 2


def limpio(puntos):
    p = [Vector((x, y)) for x, y in puntos]
    if (p[0] - p[-1]).length < 0.05:
        p.pop()
    if area(p) < 0:
        p.reverse()
    return p


def ampliar(p, d):
    """Desplaza el contorno (antihorario) d metros hacia fuera."""
    res = []
    for i, b in enumerate(p):
        e1, e2 = (b - p[i - 1]).normalized(), (p[(i + 1) % len(p)] - b).normalized()
        n1, n2 = Vector((e1.y, -e1.x)), Vector((e2.y, -e2.x))
        k = 1 + n1.dot(n2)
        res.append(b + ((n1 + n2) / k if k > 0.35 else n1) * d)
    return res


def dentro(q, p):
    hay = False
    for a, b in zip(p, p[1:] + p[:1]):
        if (a.y > q.y) != (b.y > q.y) and q.x < (b.x - a.x) * (q.y - a.y) / (b.y - a.y) + a.x:
            hay = not hay
    return hay


def dist_seg(q, a, b):
    ab = b - a
    t = max(0.0, min(1.0, (q - a).dot(ab) / max(ab.length_squared, 1e-9)))
    return (q - a - ab * t).length


PARQUE = limpio(D["parque"])
ANCHO = {"primary": 14.0, "primary_link": 7.0, "secondary": 12.0, "tertiary": 11.0, "residential": 9.0,
         "unclassified": 9.0, "service": 4.0}
CALLES = [(c, [Vector(p) for p in c["puntos"]], ANCHO[c["tipo"]]) for c in D["calles"] if c["tipo"] in ANCHO]
SENDAS = [[Vector(p) for p in c["puntos"]] for c in D["calles"]
          if c["tipo"] == "footway" and sum(dentro(Vector(p), PARQUE) for p in c["puntos"]) > len(c["puntos"]) * 0.6]


def a_calle(q, sin=None):
    """Distancia al borde de la calzada más próxima (negativa = dentro)."""
    mejor = 1e9
    for c, pts, ancho in CALLES:
        if c is sin:
            continue
        for a, b in zip(pts, pts[1:]):
            mejor = min(mejor, dist_seg(q, a, b) - ancho / 2)
    return mejor


def a_senda(q):
    return min(dist_seg(q, a, b) for s in SENDAS for a, b in zip(s, s[1:]))


CAPA = [0]


def cinta(lote, mat, pts, ancho, z, escala=2.0, despl=0.0):
    for a, b in zip(pts, pts[1:]):
        CAPA[0] = (CAPA[0] + 1) % 37
        zc = z + CAPA[0] * 9e-5      # dos tramos solapados nunca quedan en el mismo plano
        t = (b - a).normalized()
        n = Vector((-t.y, t.x))
        a2, b2 = a - t * min(ancho * 0.25, 1.0) + n * despl, b + t * min(ancho * 0.25, 1.0) + n * despl
        q = [a2 - n * ancho / 2, b2 - n * ancho / 2, b2 + n * ancho / 2, a2 + n * ancho / 2]
        lote.cara(mat, [Vector((p.x, p.y, zc)) for p in q], [(p.x / escala, p.y / escala) for p in q])


# ---------------------------------------------------------------- suelo (sale del plano medido)
MONU = {m["nombre"]: m for m in D["monumentos"] if m["nombre"]}
M = D["medio"] + 120
# piezas que ya están hechas sobre el plano; árboles, farolas y mobiliario se añaden cuando tengan su visto bueno
PIEZAS = os.environ.get("PIEZAS", "suelo,edificios,monumentos").split(",")
PIEZA_DE = {"farola": "farolas", "farola3": "farolas", "farola_parque": "farolas", "banco": "mobiliario",
            "bolardo": "mobiliario", "papelera": "mobiliario", "cartel": "mobiliario", "senal": "mobiliario"}


# ---------------------------------------------------------------- edificios
ESTILOS = {
    "F. Edward Hebert": dict(muro="caliza", vano=3.1, ancho=1.25, alto=2.2, planta=4.0, bajo=4.2, marco="marco_oscuro", zocalo="granito_rojo"),
    "Lafayette Hotel": dict(muro="ladrillo_salmon", vano=3.3, ancho=1.3, alto=2.4, planta=3.7, bajo=4.4, marco="marco_blanco", zocalo="estuco", balcones=(1,), toldos=True),
    "Soule College": dict(muro="ladrillo_rojo", vano=2.9, ancho=1.15, alto=2.4, planta=4.0, bajo=4.2, marco="marco_blanco", zocalo="ladrillo_rojo", balcones=(1, 2)),
    "Gallier Hall": dict(muro="marmol", vano=4.0, ancho=1.6, alto=3.0, planta=5.0, bajo=2.6, marco="marco_blanco", zocalo="granito_gris"),
    "Pan-American": dict(muro="fachada", cinta=True, planta=3.9, bajo=6.0, vidrio="vidrio_azul", zocalo="granito_gris"),
    "Blake": dict(muro="marmol", vano=2.6, ancho=1.3, alto=1.8, planta=3.5, bajo=5.0, marco="marco_oscuro", zocalo="granito_gris"),
    "Hale Boggs": dict(muro="fachada", vano=2.2, ancho=1.2, alto=2.0, planta=3.9, bajo=5.0, marco="marco_oscuro", zocalo="granito_gris", vidrio="vidrio_azul"),
    "Court of Appeals": dict(muro="caliza", vano=3.8, ancho=1.7, alto=2.9, planta=5.6, bajo=4.6, marco="marco_blanco", zocalo="granito_gris"),
}
GENERICOS = [
    dict(muro="ladrillo_pardo", vano=3.0, ancho=1.2, alto=2.0, planta=3.6, bajo=4.0, marco="marco_blanco", zocalo="granito_gris"),
    dict(muro="estuco", vano=3.2, ancho=1.3, alto=2.1, planta=3.7, bajo=4.2, marco="marco_blanco", zocalo="estuco"),
    dict(muro="fachada", vano=2.8, ancho=1.6, alto=1.8, planta=3.5, bajo=4.0, marco="marco_oscuro", zocalo="granito_gris"),
    dict(muro="ladrillo_rojo", vano=2.9, ancho=1.1, alto=2.2, planta=3.8, bajo=4.0, marco="marco_blanco", zocalo="granito_gris"),
]
casas = Lote()
# sin nombre en el mapa, pero en las capturas es de ladrillo rojo con balcones de hierro
ROJO_BALCONES = dict(muro="ladrillo_rojo", vano=2.8, ancho=1.15, alto=2.4, planta=3.6, bajo=4.0, marco="marco_blanco",
                     zocalo="estuco", balcones=(1, 2))


def estilo(nombre, i):
    centro = sum((Vector(p) for p in D["edificios"][i]["puntos"]), Vector((0, 0))) / len(D["edificios"][i]["puntos"])
    if not nombre and (centro - Vector((-93, -13))).length < 6:
        return ROJO_BALCONES
    for clave, e in ESTILOS.items():
        if clave in nombre:
            return e
    return GENERICOS[i % len(GENERICOS)]


def muro(mat, a, b, z0, z1, n, sep=0.0):
    a2, b2 = a + n * sep, b + n * sep
    largo = (b - a).length
    casas.cara(mat, [Vector((a2.x, a2.y, z0)), Vector((b2.x, b2.y, z0)), Vector((b2.x, b2.y, z1)), Vector((a2.x, a2.y, z1))],
               [(0, z0 / 3), (largo / 3, z0 / 3), (largo / 3, z1 / 3), (0, z1 / 3)])


def relieve(mat, o, t, n, s, z, w, h, fondo, sale=0.0):
    """Caja pegada a la fachada: s a lo largo del muro, z la base."""
    c = o + t * s + n * (sale + fondo / 2)
    casas.caja(mat, (c.x, c.y, z + h / 2), (w, fondo, h), math.atan2(t.y, t.x))


def ventana(o, t, n, s, z, w, h, marco, vidrio):
    c = o + t * s
    q = [c - t * w / 2 + n * 0.03, c + t * w / 2 + n * 0.03]
    casas.cara(vidrio, [Vector((q[0].x, q[0].y, z)), Vector((q[1].x, q[1].y, z)), Vector((q[1].x, q[1].y, z + h)),
                        Vector((q[0].x, q[0].y, z + h))])
    relieve(marco, o, t, n, s, z - 0.14, w + 0.3, 0.14, 0.2)
    relieve(marco, o, t, n, s, z + h, w + 0.24, 0.18, 0.14)
    for dx in (-w / 2, 0, w / 2):
        relieve(marco, o, t, n, s + dx, z, 0.07, h, 0.08)
    relieve(marco, o, t, n, s, z + h * 0.55, w, 0.06, 0.07)


def balcon(o, t, n, largo, z):
    relieve("cornisa", o, t, n, largo / 2, z - 0.18, largo, 0.18, 1.1)
    relieve("hierro", o, t, n, largo / 2, z + 1.02, largo, 0.07, 0.07, sale=1.02)
    relieve("hierro", o, t, n, largo / 2, z + 0.14, largo, 0.04, 0.04, sale=1.03)
    s = 0.1
    while s < largo:
        relieve("hierro", o, t, n, s, z, 0.03, 1.02, 0.03, sale=1.03)
        s += 0.16
    s = 0.6
    while s < largo:
        relieve("hierro", o, t, n, s, z - 0.75, 0.08, 0.6, 0.08, sale=0.1)
        casas.barra("hierro", (o + t * s + n * 0.12).to_3d() + Vector((0, 0, z - 0.7)),
                    (o + t * s + n * 1.0).to_3d() + Vector((0, 0, z - 0.2)), 0.035, 0.035, 5)
        s += 3.2


def portico(o, t, n, largo, alto):
    """Pórtico jónico de Gallier Hall: seis columnas, friso y frontón."""
    ancho, z0, h = min(largo * 0.9, 22.0), 2.4, 10.8
    centro = largo / 2
    for k in range(7):
        relieve("granito_gris", o, t, n, centro, k * 0.34, ancho + 1.4, 0.34, 5.6 - k * 0.4)
    for k in range(6):
        s = centro - ancho / 2 + 1.0 + k * (ancho - 2.0) / 5
        c = o + t * s + n * 2.6
        casas.torno("marmol", (c.x, c.y, z0), [(0.92, 0), (0.92, 0.25), (0.74, 0.45), (0.70, 3.5), (0.58, h - 0.6), (0.72, h - 0.45)],
                    24, estrias=0.07)
        relieve("marmol", o, t, n, s, z0 + h - 0.45, 1.9, 0.45, 1.5, sale=1.85)
        for lado in (-0.75, 0.75):
            p = o + t * (s + lado) + n * 2.6
            casas.barra("marmol", (p.x - n.x * 0.75, p.y - n.y * 0.75, z0 + h - 0.62),
                        (p.x + n.x * 0.75, p.y + n.y * 0.75, z0 + h - 0.62), 0.24, 0.24, 14)
    relieve("marmol", o, t, n, centro, z0 + h, ancho, 1.0, 3.5)
    relieve("cornisa", o, t, n, centro, z0 + h + 1.0, ancho + 0.8, 0.45, 3.9)
    base = z0 + h + 1.45
    iz, de, cima = o + t * (centro - ancho / 2) + n * 3.5, o + t * (centro + ancho / 2) + n * 3.5, o + t * centro + n * 3.5
    a, b, c = Vector((iz.x, iz.y, base)), Vector((de.x, de.y, base)), Vector((cima.x, cima.y, base + 3.4))
    casas.cara("marmol", [a, b, c])
    atras = Vector((-n.x * 3.5, -n.y * 3.5, 0))
    casas.cara("cornisa", [a, c, c + atras, a + atras])
    casas.cara("cornisa", [c, b, b + atras, c + atras])
    casas.barra("cornisa", a, c, 0.22, 0.22, 6)
    casas.barra("cornisa", c, b, 0.22, 0.22, 6)


def fachada_al_parque(a, b, n):
    medio = (a + b) / 2
    return (b - a).length > 7 and min(dist_seg(medio, p, q) for p, q in zip(PARQUE, PARQUE[1:] + PARQUE[:1])) < 45 and n.dot(-medio) > 0


sys.path.insert(0, AQUI)
import fachadas  # noqa: E402

for i, e in enumerate(D["edificios"]):
    p = limpio(e["puntos"])
    if len(p) < 3 or min(v.length for v in p) > D["medio"] + 30:
        continue
    est = estilo(e["nombre"], i)
    alto = fachadas.altura(e["nombre"], max(e["alto"], 5.0))
    casas.poligono("cubierta", p, alto, 4.0)
    principales = []
    for a, b in zip(p, p[1:] + p[:1]):
        largo = (b - a).length
        if largo < 0.3:
            continue
        t = (b - a) / largo
        n = Vector((t.y, -t.x))
        if fachadas.pone(casas, a, b, n, alto, material):      # muro con la fachada real de una foto
            continue
        muro(est["muro"], a, b, 0, alto, n)
        muro("cornisa", a, b, alto, alto + 0.6, n, 0.05)
        relieve("cornisa", a, t, n, largo / 2, alto - 0.35, largo, 0.35, 0.35)
        muro(est["zocalo"], a, b, 0, 1.2 if not est.get("cinta") else est["bajo"] * 0.2, n, 0.04)
        if largo < 3.2:
            continue
        plantas = max(0, int((alto - est["bajo"] - 0.8) / est["planta"]))
        if est.get("cinta"):
            vid = est["vidrio"]
            muro(vid, a, b, 1.2, est["bajo"] - 0.8, n, 0.06)
            for k in range(plantas):
                z = est["bajo"] + k * est["planta"]
                muro(vid, a, b, z + 1.0, z + est["planta"] - 0.35, n, 0.04)
                relieve("cornisa", a, t, n, largo / 2, z + 0.85, largo, 0.14, 0.2)
            s = 3.0
            while s < largo:
                relieve("marco_oscuro", a, t, n, s, est["bajo"], 0.09, plantas * est["planta"], 0.1)
                s += 3.0
            continue
        vanos = max(1, int(largo / est["vano"]))
        paso = largo / vanos
        lejos = min((a + b).length / 2, 1e9) > 110
        for k in range(plantas):
            z = est["bajo"] + k * est["planta"] + 0.7
            for v in range(vanos):
                if lejos:
                    muro(est.get("vidrio", "vidrio"), a + t * (paso * (v + 0.5) - est["ancho"] / 2),
                         a + t * (paso * (v + 0.5) + est["ancho"] / 2), z, z + est["alto"], n, 0.04)
                else:
                    ventana(a, t, n, paso * (v + 0.5), z, est["ancho"], est["alto"], est["marco"], est.get("vidrio", "vidrio"))
        for v in range(vanos):  # planta baja
            ventana(a, t, n, paso * (v + 0.5), 1.0, min(paso * 0.65, 2.2), est["bajo"] - 1.9, est["marco"], "vidrio")
        if fachada_al_parque(a, b, n):
            principales.append((a, t, n, largo))
    if principales and not fachadas.sin_adornos(e["nombre"]):
        # la fachada de los toldos/balcones es la que da a la calle de la captura
        if "Hotel" in e["nombre"] or "Hebert" in e["nombre"]:
            cara = Vector((0.23, 0.97))
        elif "Gallier" in e["nombre"] or "Soule" in e["nombre"] or est is ROJO_BALCONES:
            cara = Vector((0.97, -0.23))
        else:
            cara = None
        principales.sort(key=lambda q: -q[3] * (max(0.05, q[2].dot(cara)) ** 3 if cara else 1))
        a, t, n, largo = principales[0]
        for k in est.get("balcones", ()):
            balcon(a, t, n, largo, est["bajo"] + (k - 1) * est["planta"] + 0.25)
        if est.get("toldos"):
            s = 3.0
            while s < largo - 2:
                c0, c1 = a + t * (s - 1.3), a + t * (s + 1.3)
                casas.cara("toldo", [Vector((c0.x + n.x * .05, c0.y + n.y * .05, 3.6)), Vector((c1.x + n.x * .05, c1.y + n.y * .05, 3.6)),
                                     Vector((c1.x + n.x * 1.3, c1.y + n.y * 1.3, 2.7)), Vector((c0.x + n.x * 1.3, c0.y + n.y * 1.3, 2.7))])
                relieve("toldo", a, t, n, s, 2.45, 2.6, 0.27, 0.03, sale=1.28)
                s += 3.3
        if "Gallier" in e["nombre"]:
            portico(a, t, n, largo, alto)
        if "Hebert" in e["nombre"]:
            for k in range(6):
                relieve("granito_gris", a, t, n, largo / 2, k * 0.17, 11 - k * 0.5, 0.17, 3.2 - k * 0.42)
            relieve("marco_oscuro", a, t, n, largo / 2, 1.0, 5.4, 9.2, 0.12)
            for k in range(5):
                relieve("vidrio", a, t, n, largo / 2 - 2.0 + k, 1.2, 0.86, 8.8, 0.05, sale=0.1)
            for k in range(1, 7):
                relieve("marco_oscuro", a, t, n, largo / 2, 1.0 + k * 1.3, 5.2, 0.1, 0.08, sale=0.12)
            m = a + t * (largo / 2 - 8) + n * 1.2
            casas.barra("marco_blanco", (m.x, m.y, 0), (m.x, m.y, 13), 0.09, 0.05, 10)
            casas.cara("cartel_azul", [Vector((m.x + t.x * d_, m.y + t.y * d_, z_)) for d_, z_ in
                                       ((0.05, 11.6), (2.0, 11.4), (2.0, 12.7), (0.05, 12.9))])


# ---------------------------------------------------------------- árboles
def cargar_roble(semilla):
    """Ejecuta el generador del roble (roble.py) y lo guarda como plantilla."""
    antes = set(bpy.data.objects)
    fuente = open(f"{AQUI}/roble.py", encoding="utf-8").read()
    fuente = fuente.split("# ---------------------------------------------------------------- escena de prueba")[0]
    ns = {"EN_ESCENA": True, "SEMILLA": semilla}
    exec(compile(fuente, "roble.py", "exec"), ns)
    col = coleccion(f"roble{semilla}")
    hojas_col = ns["col_hojas"]
    nuevos = [o for o in bpy.data.objects if o not in antes]
    k = 0
    for o in nuevos:
        for c in list(o.users_collection):
            c.objects.unlink(o)
        if o.type == "MESH" and o.name.startswith("h"):
            k += 1
            if k % 2:        # la mitad de ramilletes, más grandes: mismo aspecto y la mitad de memoria
                bpy.data.objects.remove(o)
                continue
            o.scale = o.scale * 1.2
        col.objects.link(o)
    escena.collection.children.unlink(hojas_col)
    col.instance_offset = (ns["p3"](700, 652).x, ns["DIST"], 0)
    return col, ns


_, ns_roble = cargar_roble(7)          # de aquí salen la corteza, los ramilletes de hojas y los tubos
Malla, catmull = ns_roble["Malla"], ns_roble["catmull"]
manojos = ns_roble["manojos"]
sys.path.insert(0, AQUI)
import arbol_lidar  # noqa: E402


def hoja_grande(semilla):
    """Ramillete de magnolia: hojas grandes, rígidas y brillantes."""
    r = random.Random(semilla)
    v, f = [], []
    forma = [(0, 0), (0.25, 0.22), (0.65, 0.2), (1.0, 0.0), (0.65, -0.2), (0.25, -0.22)]
    for _ in range(70):
        o = Vector((r.gauss(0, .2), r.gauss(0, .2), r.gauss(0, .16)))
        d = Vector((r.uniform(-1, 1), r.uniform(-1, 1), r.uniform(-.5, .8))).normalized()
        lado = d.orthogonal().normalized()
        lado.rotate(Matrix.Rotation(r.uniform(0, math.tau), 3, d))
        largo = r.uniform(0.17, 0.26)
        base = len(v)
        for t, s in forma:
            v.append(o + d * t * largo + lado * s * largo)
        f += [(base, base + 1, base + 2, base + 3), (base, base + 3, base + 4, base + 5)]
    me = bpy.data.meshes.new(f"magnolia{semilla}")
    me.from_pydata(v, [], f)
    me.materials.append(material("hoja_magnolia", (0.022, 0.065, 0.014), rugoso=0.22))
    return me


esquina_so = min(PARQUE, key=lambda v: v.x + v.y)


def fuera_de_calzada(q):
    """El LiDAR da el centro de la copa; el tronco nunca está en el asfalto."""
    for _ in range(3):
        for c, pts, ancho in CALLES:
            for a, b in zip(pts, pts[1:]):
                ab = b - a
                k = max(0.0, min(1.0, (q - a).dot(ab) / max(ab.length_squared, 1e-9)))
                pie = a + ab * k
                if (q - pie).length < ancho / 2 + 1.0:
                    n = q - pie
                    n = n.normalized() if n.length > 0.05 else Vector((-ab.y, ab.x)).normalized()
                    q = pie + n * (ancho / 2 + 1.05)
    return q


LIDAR = json.load(open(os.path.join(os.path.dirname(DATOS), "arboles_lidar.json"), encoding="utf-8")) if "arboles" in PIEZAS else []
ESPECIES = ["roble", "magnolia", "platano", "roble_copa"]
MADERA = {}        # por trozo del mapa y corteza: (troncos, ramas)
FOLLAJE = []       # x, y, z, rx, ry, rz, escala, especie
TRONCOS = []
for i, a in enumerate(LIDAR):
    calco = a.get("calco")
    if not a["puntos"] and not calco:
        continue
    especie = calco["especie"] if calco else "roble"
    origen = Vector(a["base"])
    copa = [(origen.x + p[0], origen.y + p[1], p[2]) for p in a["puntos"]]
    if calco and not copa:          # el láser no separó su copa: hojas alrededor de las puntas calcadas
        for rama in calco["ramas"]:
            fin = rama[-1]
            copa += [(fin[0] + azar.gauss(0, .8), fin[1] + azar.gauss(0, .8), fin[2] + azar.gauss(0, .6)) for _ in range(35)]
    base = origen if a["tronco"] else fuera_de_calzada(origen)
    trozo = (int((base.x + D["medio"]) // 90), int((base.y + D["medio"]) // 90))
    corteza = "platano" if especie == "platano" else "roble"
    tronco, ramas = MADERA.setdefault((trozo, corteza), (Malla(), Malla()))
    if calco:
        arbol_lidar.calcado(calco, copa, tronco, ramas, catmull, azar, i)
    else:
        arbol_lidar.crear((base.x, base.y), copa, tronco, ramas, catmull, azar, i)
    TRONCOS.append(base)
    if calco:          # hojas también a lo largo de las ramas calcadas: la copa de la foto es cerrada
        for rama in calco["ramas"]:
            for p_, q_ in zip(rama[len(rama) // 3:], rama[len(rama) // 3 + 1:]):
                p_, q_ = Vector(p_[:3]), Vector(q_[:3])
                for k_ in range(max(1, int((q_ - p_).length / 0.5))):
                    m_ = p_.lerp(q_, azar.random())
                    copa += [(m_.x + azar.gauss(0, .9), m_.y + azar.gauss(0, .9), m_.z + azar.gauss(0.35, .6)) for _ in range(3)]
    for p in copa:
        # el láser ve sobre todo la parte de arriba: debajo se añade un segundo ramillete
        for z in (p[2], p[2] - azar.uniform(0.5, 1.2) if azar.random() < 0.35 else None):
            if z is not None and z > 2.0:
                FOLLAJE.append((p[0] + azar.uniform(-.2, .2), p[1] + azar.uniform(-.2, .2), z + azar.uniform(-.15, .15),
                                azar.uniform(-.6, .6), azar.uniform(-.6, .6), azar.uniform(0, math.tau),
                                azar.uniform(0.95, 1.35), ESPECIES.index(especie)))
print("ARBOLES", len(TRONCOS), "| CALCADOS", sum(bool(a.get("calco")) for a in LIDAR), "| RAMILLETES", len(FOLLAJE))

arbolado = bpy.data.collections.new("arbolado")
follaje = bpy.data.collections.new("follaje")
escena.collection.children.link(arbolado)
escena.collection.children.link(follaje)
def corteza_de(nombre):
    """Corteza proyectada en caja (los tubos no traen UV); la misma textura que en Unreal."""
    m = material(nombre, textura=nombre if nombre != "corteza_roble" else "corteza", rugoso=0.9, relieve=0.8)
    nt = m.node_tree
    t = next(n for n in nt.nodes if n.type == "TEX_IMAGE")
    coord, esc = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeMapping")
    esc.inputs["Scale"].default_value = (0.9, 0.9, 0.45)
    t.projection, t.projection_blend = "BOX", 0.3
    nt.links.new(coord.outputs["Object"], esc.inputs["Vector"])
    nt.links.new(esc.outputs["Vector"], t.inputs["Vector"])
    return m


CORTEZAS = {"roble": corteza_de("corteza_roble"), "platano": corteza_de("corteza_platano")}
for ((tx, ty), corteza), mallas in MADERA.items():
    for m, nombre in zip(mallas, ("troncos", "ramas")):
        ob = m.objeto(f"madera_{nombre}_{tx}{ty}_{corteza}", CORTEZAS[corteza])
        escena.collection.objects.unlink(ob)
        arbolado.objects.link(ob)

# hojas: una cara diminuta por ramillete; Blender pone en cada una el ramillete completo
PALMADA = [(0, 0), (0.12, 0.34), (0.42, 0.52), (0.5, 0.22), (1.0, 0.0), (0.5, -0.22), (0.42, -0.52), (0.12, -0.34)]
LOBULADA = [(0, 0), (0.3, 0.26), (0.45, 0.14), (0.68, 0.24), (1.0, 0.0), (0.68, -0.24), (0.45, -0.14), (0.3, -0.26)]


def hoja_forma(semilla, forma, nombre, color, cuantas, tam):
    """Ramillete de hojas de una especie (plátano: anchas y palmeadas; roble de parque: lobuladas)."""
    r = random.Random(semilla)
    v, f = [], []
    for _ in range(cuantas):
        o = Vector((r.gauss(0, .2), r.gauss(0, .2), r.gauss(0, .15)))
        d = Vector((r.uniform(-1, 1), r.uniform(-1, 1), r.uniform(-.6, .7))).normalized()
        lado = d.orthogonal().normalized()
        lado.rotate(Matrix.Rotation(r.uniform(0, math.tau), 3, d))
        largo = r.uniform(*tam)
        base = len(v)
        v += [o + d * t * largo + lado * s_ * largo for t, s_ in forma]
        f.append(tuple(range(base, base + len(forma))))
    me = bpy.data.meshes.new(f"{nombre}{semilla}")
    me.from_pydata(v, [], f)
    me.materials.append(material(nombre, color, rugoso=0.45))
    return me


VARIANTES = [(mz, 0) for mz in manojos] + [(hoja_grande(k), 1) for k in (1, 2, 3)]
VARIANTES += [(hoja_forma(k, PALMADA, "hoja_platano", (0.11, 0.2, 0.03), 85, (0.14, 0.22)), 2) for k in (1, 2, 3)]
VARIANTES += [(hoja_forma(k, LOBULADA, "hoja_copa", (0.028, 0.075, 0.014), 150, (0.1, 0.16)), 3) for k in (1, 2, 3)]
listas = [[] for _ in VARIANTES]
cuales = {e: [k for k, v in enumerate(VARIANTES) if v[1] == e] for e in range(len(ESPECIES))}
for n, h in enumerate(FOLLAJE):
    grupo = cuales[h[7]]
    listas[grupo[n % len(grupo)]].append(h)
for k, hojas in enumerate(listas):
    v, f = [], []
    for x, y, z, rx, ry, rz, e, _ in hojas:
        m = Matrix.Rotation(rz, 3, "Z") @ Matrix.Rotation(ry, 3, "Y") @ Matrix.Rotation(rx, 3, "X")
        base_i = len(v)
        for dx, dy in ((-0.5, -0.5), (0.5, -0.5), (0.5, 0.5), (-0.5, 0.5)):
            v.append(Vector((x, y, z)) + m @ Vector((dx * e, dy * e, 0)))
        f.append((base_i, base_i + 1, base_i + 2, base_i + 3))
    me = bpy.data.meshes.new(f"puntos{k}")
    me.from_pydata(v, [], f)
    padre = bpy.data.objects.new(f"copas{k}", me)
    padre.instance_type = "FACES"
    padre.use_instance_faces_scale = True
    padre.show_instancer_for_render = False
    hijo = bpy.data.objects.new(f"ramillete{k}", VARIANTES[k][0])
    hijo.parent = padre
    follaje.objects.link(padre)
    follaje.objects.link(hijo)
with open(os.path.join(os.path.dirname(DATOS), "follaje.json"), "w", encoding="utf-8") as fh:
    json.dump([[round(c, 2) for c in h] for h in FOLLAJE], fh)


# ---------------------------------------------------------------- mobiliario
def plantilla(nombre, construir, suaves=()):
    col = coleccion(nombre)
    l = Lote()
    construir(l)
    l.crear(nombre, col, suaves)
    return col


def globo(l, x, y, z, r=0.23):
    l.torno("verde_farola", (x, y, z), [(0.09, 0), (0.16, 0.06), (0.11, 0.12)], 12)
    l.torno("globo", (x, y, z + 0.12), [(r * .5, 0), (r * .95, r * .55), (r, r), (r * .75, r * 1.7), (r * .25, r * 2.15), (0.01, r * 2.3)], 16)
    l.torno("verde_farola", (x, y, z + 0.12 + r * 2.25), [(0.07, 0), (0.035, 0.07), (0.05, 0.11), (0.0, 0.17)], 8)


def fuste(l, alto):
    l.torno("verde_farola", (0, 0, 0), [(0.30, 0), (0.30, 0.18), (0.22, 0.28), (0.24, 0.55), (0.14, 0.80), (0.12, 1.1), (0.14, 1.2),
                                        (0.085, 1.3), (0.062, alto - 0.3), (0.10, alto - 0.22), (0.07, alto)], 24, estrias=0.09)


def farola_simple(l):
    fuste(l, 4.0)
    globo(l, 0, 0, 3.98, 0.27)


def farola_triple(l):
    fuste(l, 4.9)
    globo(l, 0, 0, 4.88, 0.24)
    for lado in (-1, 1):
        ant = (0, 0, 4.25)
        for k in range(1, 7):
            t = k / 6
            p = (lado * 0.62 * t, 0, 4.25 + 0.28 * math.sin(t * math.pi) + 0.22 * t)
            l.barra("verde_farola", ant, p, 0.04, 0.035, 6)
            ant = p
        globo(l, lado * 0.62, 0, 4.45, 0.2)


def bolardo(l):
    l.torno("hierro", (0, 0, 0), [(0.11, 0), (0.09, 0.1), (0.07, 0.75), (0.1, 0.8), (0.07, 0.86), (0.095, 0.95), (0.0, 1.03)], 12)


def banco(l):
    for k in range(4):
        l.caja("madera_banco", (0, -0.2 + k * 0.13, 0.46), (1.8, 0.11, 0.05))
    for k in range(3):
        l.caja("madera_banco", (0, 0.3 + k * 0.03, 0.62 + k * 0.15), (1.8, 0.05, 0.11))
    for x in (-0.8, 0.8):
        l.caja("hierro", (x, -0.2, 0.22), (0.07, 0.07, 0.45))
        l.caja("hierro", (x, 0.24, 0.45), (0.07, 0.07, 0.9))
        l.caja("hierro", (x, 0.02, 0.66), (0.07, 0.5, 0.05))


def papelera(l):
    l.caja("papelera", (0, 0, 0.5), (0.62, 0.62, 1.0))
    l.caja("hierro", (0, 0, 1.03), (0.7, 0.7, 0.08))
    for k in range(-2, 3):
        for s in (-1, 1):
            l.caja("hierro", (k * 0.11, s * 0.315, 0.5), (0.035, 0.015, 0.75))
            l.caja("hierro", (s * 0.315, k * 0.11, 0.5), (0.015, 0.035, 0.75))


def cartel(l):
    for x in (-0.65, 0.65):
        l.torno("verde_farola", (x, 0, 0), [(0.14, 0), (0.07, 0.15), (0.06, 2.35), (0.09, 2.4), (0.0, 2.55)], 12)
    l.caja("cartel_azul", (0, 0, 1.5), (1.2, 0.07, 1.6))
    for y in (-0.04, 0.04):
        l.caja("pintura_blanca", (0, y, 1.6), (1.02, 0.01, 0.82))


def senal(l):
    l.barra("carril", (0, 0, 0), (0, 0, 2.6), 0.035, 0.035, 8)
    for x in (-0.17, 0.17):
        l.caja("pintura_blanca", (x, 0, 2.35), (0.31, 0.02, 0.45))


def farola_parque(l):
    """Farola del interior del parque: fuste negro fino y farolillo de cuatro caras."""
    l.torno("hierro", (0, 0, 0), [(0.2, 0), (0.2, 0.12), (0.13, 0.22), (0.11, 0.55), (0.075, 0.7), (0.05, 3.25), (0.08, 3.32), (0.06, 3.4)], 12)
    l.torno("globo", (0, 0, 3.4), [(0.11, 0), (0.2, 0.42)], 4, giro=math.pi / 4)
    l.torno("hierro", (0, 0, 3.82), [(0.27, 0), (0.25, 0.04), (0.08, 0.2), (0.03, 0.22), (0.04, 0.3), (0.0, 0.34)], 4, giro=math.pi / 4)
    for k in range(4):
        a = math.pi / 4 + k * math.pi / 2
        l.barra("hierro", (0.11 * math.cos(a), 0.11 * math.sin(a), 3.4), (0.2 * math.cos(a), 0.2 * math.sin(a), 3.82), 0.012, 0.012, 4)


FAROLA_PARQUE = plantilla("farola_parque", farola_parque)
for x_, y_ in json.load(open(os.path.join(os.path.dirname(DATOS), "objetos_foto.json"), encoding="utf-8"))["farola_parque"]:
    instancia(FAROLA_PARQUE, (x_, y_, 0))
FAROLA1, FAROLA3 = plantilla("farola", farola_simple, ("verde_farola", "globo")), plantilla("farola3", farola_triple, ("verde_farola", "globo"))
BOLARDO, BANCO = plantilla("bolardo", bolardo, ("hierro",)), plantilla("banco", banco)
PAPELERA, CARTEL, SENAL = plantilla("papelera", papelera), plantilla("cartel", cartel), plantilla("senal", senal)

ANCLAS = json.load(open(os.path.join(os.path.dirname(DATOS), "anclas.json"), encoding="utf-8"))
MEDIDAS = [Vector(ANCLAS[k]) for k in ("farola_so_1", "farola_so_2", "farola_hebert")]


def sin_medida(q):
    return all((Vector((q.x, q.y)) - m).length > 11 for m in MEDIDAS)


for m_, col_ in zip(MEDIDAS, (FAROLA3, FAROLA3, FAROLA1)):
    instancia(col_, (m_.x, m_.y, 0))
lados = list(zip(PARQUE, PARQUE[1:] + PARQUE[:1]))
for a, b in lados:
    largo = (b - a).length
    t = (b - a) / largo
    n = Vector((t.y, -t.x))
    oeste = n.x < -0.7
    sur_norte = abs(n.y) > 0.7
    s = 5.0
    while s < largo - 3:
        for fuera in (5.5, 4.5, 3.5, 2.5, 1.5, 0.6):
            q = a + t * s + n * fuera
            if a_calle(q) > 0.5:
                if not sin_medida(q):
                    break
                instancia(FAROLA3 if oeste else FAROLA1, (q.x, q.y, 0), math.atan2(t.y, t.x))
                break
        s += 21.0
    if sur_norte:
        s = 2.0
        while s < largo - 2:
            q = a + t * s - n * 0.9
            if a_calle(q) > 0.3:
                instancia(BOLARDO, (q.x, q.y, 0))
            s += 2.6
        s = 14.0
        while s < largo - 5:
            q = a + t * s + n * 2.2
            if a_calle(q) > 0.2:
                instancia(SENAL, (q.x, q.y, 0), math.atan2(t.y, t.x))
            s += 31.0
# farolas en las aceras de enfrente
for c, pts, ancho in CALLES:
    if c["tipo"] == "service":
        continue
    for a, b in zip(pts, pts[1:]):
        largo = (b - a).length
        t = (b - a) / max(largo, 1e-6)
        n = Vector((-t.y, t.x))
        for lado in (-1, 1):
            s = 8.0
            while s < largo:
                q = a + t * s + n * lado * (ancho / 2 + 1.0)
                if q.length < D["medio"] and a_calle(q, sin=c) > 0.8 and min(dist_seg(q, p, r) for p, r in lados) > 9:
                    if sin_medida(q):
                        instancia(FAROLA1, (q.x, q.y, 0))
                s += 26.0
# bancos junto a los paseos
for s_ in SENDAS:
    resto = 4.0
    for a, b in zip(s_, s_[1:]):
        largo = (b - a).length
        t = (b - a) / max(largo, 1e-6)
        n = Vector((-t.y, t.x))
        while resto < largo:
            q = a + t * resto + n * 2.3
            if dentro(q, PARQUE) and a_senda(q) > 1.8 and all((q - k).length > 1.6 for k in TRONCOS):
                instancia(BANCO, (q.x, q.y, 0), math.atan2(t.y, t.x))
            resto += 13.0
        resto -= largo
# esquina suroeste: cartel de bienvenida y papelera, en el sitio medido en la captura
instancia(CARTEL, (*ANCLAS["cartel"], 0), math.radians(-39))
instancia(PAPELERA, (*ANCLAS["papelera"], 0), math.radians(10))
for o in D["objetos"]:
    if o["tipo"] == "waste_basket" and max(map(abs, o["pos"])) < D["medio"]:
        instancia(PAPELERA, (*o["pos"], 0))


# ---------------------------------------------------------------- estatuas
def figura(l, mat, x, y, z, alto, giro=0.0):
    """Figura de pie con levita y un brazo extendido."""
    k = alto / 2.0
    co, se = math.cos(giro), math.sin(giro)

    def p(px, py, pz):
        return (x + (px * co - py * se) * k, y + (px * se + py * co) * k, z + pz * k)

    for lado in (-0.11, 0.11):
        l.barra(mat, p(lado, 0, 0), p(lado * 0.8, 0, 0.85), 0.085 * k, 0.11 * k, 12)
        l.barra(mat, p(lado, -0.02, 0.04), p(lado, -0.18, 0.03), 0.07 * k, 0.05 * k, 10)
    l.torno(mat, p(0, 0.03, 0.5), [(0.33 * k, 0), (0.24 * k, 0.35 * k), (0.2 * k, 0.55 * k), (0.25 * k, 0.85 * k), (0.21 * k, 0.98 * k), (0.08 * k, 1.05 * k)], 18, estrias=0.1)
    l.torno(mat, p(0, 0, 1.55), [(0.06 * k, 0), (0.11 * k, 0.07 * k), (0.125 * k, 0.17 * k), (0.1 * k, 0.26 * k), (0.0, 0.3 * k)], 16)
    l.barra(mat, p(0.23, 0, 1.45), p(0.34, -0.05, 1.05), 0.075 * k, 0.06 * k, 10)
    l.barra(mat, p(0.34, -0.05, 1.05), p(0.33, -0.1, 0.82), 0.06 * k, 0.045 * k, 10)
    l.barra(mat, p(-0.23, 0, 1.45), p(-0.38, -0.18, 1.22), 0.075 * k, 0.06 * k, 10)
    l.barra(mat, p(-0.38, -0.18, 1.22), p(-0.5, -0.5, 1.3), 0.06 * k, 0.04 * k, 10)


mon = Lote()
x, y = MONU["Clay Monument"]["pos"]
for k, r in enumerate((4.6, 3.9, 3.2)):
    mon.torno("granito_gris", (x, y, k * 0.32), [(r, 0), (r, 0.32)], 8, giro=math.pi / 8)
mon.torno("granito_gris", (x, y, 0.96), [(2.2, 0), (2.2, 0.35), (1.9, 0.55), (1.6, 0.7), (1.6, 2.0), (1.95, 2.15), (1.95, 2.35),
                                         (1.2, 2.55), (1.05, 2.8), (0.82, 5.3), (1.15, 5.45), (1.15, 5.7), (0.85, 5.85)], 4, giro=math.pi / 4)
figura(mon, "bronce", x, y, 6.8, 3.0, math.radians(-70))
x, y = MONU["Franklin Monument"]["pos"]
mon.torno("granito_gris", (x, y, 0), [(1.5, 0), (1.5, 0.3), (1.1, 0.4), (0.95, 2.0), (1.15, 2.15), (1.15, 2.3)], 4, giro=math.pi / 4)
figura(mon, "bronce", x, y, 2.3, 2.3, math.radians(-90))
x, y = MONU["McDonogh Monument"]["pos"]
# el monumento a McDonogh se retiró en 2020: queda el parterre redondo con una copa de piedra y una palmera
mon.torno("granito_gris", (x, y, 0), [(3.6, 0), (3.6, 0.45), (3.4, 0.5), (0.5, 0.75), (0.42, 1.2), (0.6, 1.35), (1.5, 1.75), (1.55, 1.95), (1.4, 1.95)], 32)
mon.barra("tronco_palma", (x, y, 1.9), (x + 0.05, y, 3.0), 0.16, 0.11, 8)
for k in range(14):
    ang, sube = math.tau * k / 14, 0.55 if k % 2 else 0.95
    ant = Vector((x + 0.05, y, 3.0))
    for paso_ in range(1, 6):
        t_ = paso_ / 5
        p_ = Vector((x + math.cos(ang) * 1.5 * t_, y + math.sin(ang) * 1.5 * t_, 3.0 + sube * math.sin(t_ * 2.3) ))
        mon.barra("hoja_palma", ant, p_, 0.11 * (1.15 - t_), 0.11 * (1.1 - t_), 4)
        ant = p_


# ---------------------------------------------------------------- suelo del plano medido
import suelo as pieza_suelo  # noqa: E402

with open(os.path.join(os.path.dirname(DATOS), "plano_plaza.json"), encoding="utf-8") as fh_:
    PLANO = json.load(fh_)
pieza_suelo.construir(PLANO, D, Lote, material, instancia, D["medio"])
casas.crear("edificios")
material("tronco_palma", (0.12, 0.08, 0.05), rugoso=0.9)
material("hoja_palma", (0.05, 0.13, 0.03), rugoso=0.5)
if "monumentos" in PIEZAS:
    mon.crear("monumentos", suaves=("bronce",))

# ---------------------------------------------------------------- luz, cámaras y render
mundo = bpy.data.worlds.new("cielo")
escena.world = mundo
mundo.use_nodes = True
nt = mundo.node_tree
coord = nt.nodes.new("ShaderNodeTexCoord")
sep = nt.nodes.new("ShaderNodeSeparateXYZ")
nt.links.new(coord.outputs["Generated"], sep.inputs[0])
rampa = nt.nodes.new("ShaderNodeValToRGB")
el = rampa.color_ramp.elements
el[0].position, el[0].color = 0.0, (0.66, 0.75, 0.86, 1)
el[1].position, el[1].color = 0.6, (0.15, 0.32, 0.72, 1)
nt.links.new(sep.outputs["Z"], rampa.inputs["Fac"])
nt.links.new(rampa.outputs["Color"], nt.nodes["Background"].inputs["Color"])
nt.nodes["Background"].inputs["Strength"].default_value = 2.6
sol = bpy.data.lights.new("sol", "SUN")
sol.energy, sol.color, sol.angle = 4.2, (1.0, 0.94, 0.84), math.radians(0.6)
osol = bpy.data.objects.new("sol", sol)
osol.rotation_euler = (math.radians(30), math.radians(22), 0)
escena.collection.objects.link(osol)

camara = bpy.data.cameras.new("cam")
camara.sensor_width = 36
camara.clip_end = 2000
cam = bpy.data.objects.new("cam", camara)
escena.collection.objects.link(cam)
escena.camera = cam
escena.render.engine = "CYCLES"
escena.cycles.device = "CPU"
escena.cycles.samples = MUESTRAS
escena.cycles.use_denoising = True
escena.cycles.max_bounces = 4
escena.render.resolution_x, escena.render.resolution_y = 1280, 720
escena.view_settings.view_transform = "AgX"
escena.view_settings.exposure = 1.7 if "arboles" in PIEZAS else 0.35     # sin copas no hay sombra que compensar

so, se = esquina_so, max(PARQUE, key=lambda v: v.x - v.y)
no = max(PARQUE, key=lambda v: v.y - v.x)
dir_sur = (se - so).normalized()
fuera_sur = Vector((dir_sur.y, -dir_sur.x))
dir_oeste = (no - so).normalized()
fuera_oeste = Vector((-dir_oeste.y, dir_oeste.x))
p_esq = so + fuera_oeste * 4.0 - dir_oeste * 9

def en_calle(nombre, q):
    """Punto de la calle `nombre` más cercano a q."""
    mejor, res = 1e9, q
    for c, pts, ancho in CALLES:
        if c["nombre"] != nombre:
            continue
        for a, b in zip(pts, pts[1:]):
            ab = b - a
            k = max(0.0, min(1.0, (q - a).dot(ab) / max(ab.length_squared, 1e-9)))
            if (q - a - ab * k).length < mejor:
                mejor, res = (q - a - ab * k).length, a + ab * k
    return res


p_mae = en_calle("South Maestri Street", so + dir_sur * 2)
mae_fin = en_calle("South Maestri Street", so + dir_sur * 70)
CAMARAS = {
    "aerea": ((-135, -170, 150), (0, 5, 0), 38),
    "planta": ((0, -1, 330), (0, 0, 0), 45),
    "esquina": ((p_esq.x, p_esq.y, 2.5), (*(no + fuera_oeste * 1.0 - dir_oeste * 20), 6.5), 19),
    "maestri": ((p_mae.x, p_mae.y, 2.5), (mae_fin.x, mae_fin.y, 6.0), 19),
    "centro": ((-24, -15, 2.0), (0, 1, 5.5), 24),
    "cenital": ((0, -2.5, 320), (0, -2.5, 0), 50),       # en ortográfica: se compara con el plano y la foto aérea
}
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(os.path.dirname(AQUI), "plaza.blend"), compress=True)
print("GUARDADO")
for nombre in VISTAS:
    if nombre not in CAMARAS:
        continue
    pos, objetivo, lente = CAMARAS[nombre]
    cam.location = pos
    cam.rotation_euler = (Vector(objetivo) - Vector(pos)).to_track_quat("-Z", "Y").to_euler()
    camara.lens = lente
    camara.type = "ORTHO" if nombre == "cenital" else "PERSP"
    camara.ortho_scale = 185.0
    if nombre == "cenital":
        cam.rotation_euler = (0, 0, 0)
        escena.render.resolution_x, escena.render.resolution_y = 1260, 1295
    else:
        escena.render.resolution_x, escena.render.resolution_y = 1280, 720
    escena.render.filepath = f"{RENDERS}/plaza_{nombre}.png"
    bpy.ops.render.render(write_still=True)
    print("RENDER", nombre)
print("HECHO")
