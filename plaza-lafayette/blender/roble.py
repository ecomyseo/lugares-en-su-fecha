"""Roble de Virginia (live oak) de Lafayette Square.

El tronco y las ramas principales se definen en coordenadas de la foto de referencia
(1161x662) más una profundidad, así que desde la cámara de referencia la silueta coincide.
Las ramas secundarias, las ramillas y las hojas se generan a partir de ese esqueleto.

Uso: blender -b -P roble.py -- <carpeta_renders> [muestras]
"""
import math
import random
import sys

import bpy
from mathutils import Matrix, Vector, kdtree, noise

SALIDA = sys.argv[sys.argv.index("--") + 1]
MUESTRAS = int(sys.argv[sys.argv.index("--") + 2]) if len(sys.argv) > sys.argv.index("--") + 2 else 48

W, H = 1161, 662
F = 600.0          # distancia focal en píxeles
CX = W / 2.0
HORIZONTE = 555.0  # fila del horizonte en la foto
OJO = 2.5          # altura de la cámara (m)
DIST = 19.0        # distancia al tronco (m)

rng = random.Random(globals().get("SEMILLA", 7))
EN_ESCENA = globals().get("EN_ESCENA", False)  # escena.py reutiliza este generador


def p3(u, v, dz=0.0):
    z = DIST + dz
    return Vector(((u - CX) / F * z, z, OJO + (HORIZONTE - v) / F * z))


def proyectar(p):
    return CX + p.x / p.y * F, HORIZONTE - (p.z - OJO) / p.y * F


# (u, v, profundidad, grosor en píxeles)
TRONCO = [(700, 652, 0, 92), (700, 628, 0, 74), (701, 585, 0, 62), (700, 545, 0, 64), (696, 512, 0, 76), (695, 492, 0, 62)]

PRINCIPALES = [
    # gran rama izquierda y sus tres brazos
    [(696, 520, 0, 52), (660, 474, -.3, 46), (610, 450, -.6, 42), (548, 434, -.8, 38), (500, 420, -1, 36), (478, 395, -1, 34)],
    [(478, 395, -1, 27), (455, 357, -1.4, 25), (420, 337, -1.8, 24), (372, 326, -2.3, 23), (300, 332, -3, 21), (222, 321, -3.6, 19),
     (150, 311, -4.2, 17), (88, 301, -4.6, 15), (18, 291, -5, 13), (-62, 268, -5.2, 9), (-120, 232, -5.2, 5)],
    [(480, 400, -1, 22), (440, 391, -1.6, 20), (398, 401, -2.2, 17), (352, 421, -2.8, 15), (303, 424, -3.2, 14), (268, 430, -3.4, 13),
     (245, 414, -3.6, 11), (222, 394, -3.8, 9), (196, 368, -4, 7), (146, 343, -4.2, 4)],
    [(478, 398, -1, 30), (520, 377, -.4, 30), (548, 348, .2, 29), (536, 321, .5, 27), (505, 296, .8, 25), (496, 270, 1, 24),
     (514, 236, 1.2, 22), (531, 210, 1.4, 20), (521, 160, 1.5, 16), (500, 102, 1.8, 13), (474, 56, 2, 9), (448, 2, 2.2, 6)],
    # dos ramas centrales que suben
    [(690, 506, .3, 40), (671, 452, .8, 36), (650, 400, 1.3, 32), (624, 340, 1.8, 28), (590, 286, 2.3, 24), (560, 242, 2.8, 20),
     (548, 206, 3, 17), (556, 160, 3.2, 14), (540, 108, 3.4, 11), (528, 52, 3.6, 7)],
    [(696, 500, .4, 36), (688, 452, .9, 30), (681, 406, 1.6, 27), (694, 352, 2.2, 25), (681, 300, 2.6, 23), (689, 238, 3, 18),
     (674, 188, 3.3, 14), (657, 126, 3.6, 11), (649, 74, 3.8, 8), (622, 30, 4, 5)],
    # gran rama derecha y sus horquillas
    [(704, 512, -.2, 48), (736, 476, -.5, 40), (772, 448, -.8, 36), (808, 412, -1, 33), (836, 370, -1.2, 29), (853, 328, -1.3, 27),
     (877, 317, -1.4, 22), (912, 325, -1.5, 19), (948, 318, -1.6, 16), (965, 298, -1.6, 14)],
    [(965, 298, -1.6, 13), (951, 262, -1.5, 13), (974, 226, -1.4, 12), (1000, 188, -1.3, 11), (1031, 150, -1.2, 10), (1062, 112, -1, 9),
     (1099, 62, -.8, 7), (1124, 14, -.6, 5)],
    [(853, 328, -1.2, 19), (869, 277, -.5, 17), (851, 220, .2, 15), (831, 176, .6, 13), (812, 150, 1, 11), (801, 92, 1.4, 8), (806, 40, 1.8, 5)],
    [(960, 310, -1.6, 9), (986, 345, -1.8, 8), (978, 380, -2, 7), (988, 406, -2, 7), (975, 436, -2, 6), (944, 452, -2, 4)],
    [(690, 340, 2.2, 13), (714, 346, 1.4, 13), (760, 351, .6, 12), (800, 340, 0, 11), (840, 322, -.6, 9), (866, 288, -1, 6)],
    # rama baja derecha, casi horizontal
    [(712, 562, -.2, 40), (740, 549, -.6, 31), (778, 538, -1, 27), (826, 543, -1.4, 25), (874, 526, -1.7, 23), (931, 512, -2, 19),
     (954, 498, -2.1, 14), (978, 480, -2.2, 9), (1012, 476, -2.3, 4)],
    # ramas altas hacia delante (quedan por encima del encuadre), para que la copa sea redonda
    [(560, 242, 2.8, 17), (590, 150, 0, 14), (625, 40, -3, 11), (660, -70, -5.5, 8), (690, -150, -7, 4)],
    [(851, 220, .2, 14), (890, 110, -2.5, 12), (925, 0, -4.5, 9), (955, -100, -6, 6), (975, -170, -7, 3)],
    [(505, 120, 1.8, 13), (430, 40, -1, 11), (330, -40, -3.5, 8), (230, -90, -5, 4)],
    # ramas traseras (no se ven en la foto): dan volumen por detrás
    [(694, 505, .5, 42), (660, 455, 2.5, 32), (610, 420, 4.5, 26), (560, 370, 6, 21), (480, 350, 7.5, 17), (400, 300, 9, 12), (340, 290, 10, 6)],
    [(700, 500, .6, 42), (725, 430, 3, 32), (770, 390, 5.5, 26), (830, 340, 7, 20), (900, 330, 8.5, 15), (960, 290, 10, 7)],
    [(697, 495, .6, 36), (690, 400, 3, 26), (640, 320, 4.5, 20), (650, 240, 6, 15), (620, 170, 7, 9), (600, 120, 8, 5)],
]


def radio_px(w, dz):
    return w * 0.5 / F * (DIST + dz)


def catmull(puntos, radios, paso=0.22):
    """Curva suave que pasa por los puntos, remuestreada cada `paso` metros."""
    ps = [puntos[0] * 2 - puntos[1]] + puntos + [puntos[-1] * 2 - puntos[-2]]
    rs = [radios[0]] + radios + [radios[-1]]
    salida, rsal = [], []
    for i in range(1, len(ps) - 2):
        a, b, c, d = ps[i - 1], ps[i], ps[i + 1], ps[i + 2]
        n = max(2, int((c - b).length / paso))
        for k in range(n):
            t = k / n
            t2, t3 = t * t, t * t * t
            salida.append(0.5 * ((2 * b) + (-a + c) * t + (2 * a - 5 * b + 4 * c - d) * t2 + (-a + 3 * b - 3 * c + d) * t3))
            rsal.append(rs[i] * (1 - t) + rs[i + 1] * t)
    salida.append(ps[-2])
    rsal.append(rs[-2])
    return salida, rsal


def retorcer(pts, rads, fuerza, escala):
    """Nudos y quiebros pequeños, sin mover el origen de la rama."""
    for i in range(1, len(pts)):
        n = noise.noise_vector(pts[i] * escala)
        pts[i] = pts[i] + n * fuerza * rads[i] * min(1.0, i / 4)
    return pts


class Malla:
    def __init__(self):
        self.v, self.f = [], []

    def tubo(self, pts, rads, lados, nudos=0.0, raices=0.0):
        base = len(self.v)
        normal = None
        for i, p in enumerate(pts):
            t = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
            if normal is None:
                normal = t.orthogonal().normalized()
            else:
                normal = (normal - t * normal.dot(t)).normalized()
            bi = t.cross(normal)
            for k in range(lados):
                a = math.tau * k / lados
                r = rads[i]
                if nudos:
                    r *= 1 + nudos * noise.noise(Vector((a * 2.2, p.z * 1.7, p.x * 1.3)))
                    r *= 1 + nudos * 0.8 * max(0.0, math.sin(a * 7 + noise.noise(p * 0.8) * 4))
                if raices and p.z < 1.2:
                    r *= 1 + raices * (1 - max(p.z, 0) / 1.2) ** 2 * (1 + math.sin(a * 5))
                self.v.append(p + (normal * math.cos(a) + bi * math.sin(a)) * r)
        for i in range(len(pts) - 1):
            for k in range(lados):
                a = base + i * lados + k
                b = base + i * lados + (k + 1) % lados
                self.f.append((a, b, b + lados, a + lados))
        fin = base + (len(pts) - 1) * lados
        self.f.append(tuple(fin + k for k in range(lados)))

    def objeto(self, nombre, material, suave=True):
        me = bpy.data.meshes.new(nombre)
        me.from_pydata(self.v, [], self.f)
        if suave:
            me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
        me.materials.append(material)
        ob = bpy.data.objects.new(nombre, me)
        bpy.context.collection.objects.link(ob)
        return ob


def al_azar():
    while True:
        v = Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-1, 1)))
        if 0.05 < v.length <= 1:
            return v.normalized()


def rama_quebrada(origen, direccion, largo, r0, tramos, quiebro, subida):
    pts, rads = [origen], [r0]
    d = direccion.normalized()
    for i in range(1, tramos + 1):
        d = (d + al_azar() * quiebro + Vector((0, 0, subida))).normalized()
        pts.append(pts[-1] + d * (largo / tramos) * rng.uniform(0.7, 1.3))
        rads.append(max(0.006, r0 * (1 - 0.8 * i / tramos)))
    return pts, rads


# ---------------------------------------------------------------- límites de la copa
TOPE_V = [(-200, 370), (100, 368), (290, 372), (450, 400), (560, 392), (660, 405), (770, 425), (860, 470), (960, 468), (1060, 410), (1400, 390)]


def v_maxima(u):
    for (a, va), (b, vb) in zip(TOPE_V, TOPE_V[1:]):
        if a <= u <= b:
            return va + (vb - va) * (u - a) / (b - a)
    return 390.0


CENTRO = Vector((1.0, DIST + 1.0, 8.5))
RADIOS = Vector((17.0, 13.0, 9.0))


def en_copa(p, holgura=1.0):
    q = p - CENTRO
    if (q.x / RADIOS.x) ** 2 + (q.y / RADIOS.y) ** 2 + (q.z / RADIOS.z) ** 2 > holgura:
        return False
    if p.z < 3.6:
        return False
    if p.y < DIST + 3 and p.y > 4:
        u, v = proyectar(p)
        if v > v_maxima(u):
            return False
    return True


# ---------------------------------------------------------------- materiales
def material_corteza():
    m = bpy.data.materials.new("corteza")
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    coord = nt.nodes.new("ShaderNodeTexCoord")
    esc = nt.nodes.new("ShaderNodeMapping")
    esc.inputs["Scale"].default_value = (1.0, 1.0, 0.28)
    nt.links.new(coord.outputs["Object"], esc.inputs["Vector"])
    surcos = nt.nodes.new("ShaderNodeTexVoronoi")
    surcos.feature = "DISTANCE_TO_EDGE"
    surcos.inputs["Scale"].default_value = 11.0
    nt.links.new(esc.outputs["Vector"], surcos.inputs["Vector"])
    ruido = nt.nodes.new("ShaderNodeTexNoise")
    ruido.inputs["Scale"].default_value = 3.0
    ruido.inputs["Detail"].default_value = 8.0
    nt.links.new(coord.outputs["Object"], ruido.inputs["Vector"])
    rampa = nt.nodes.new("ShaderNodeValToRGB")
    rampa.color_ramp.elements[0].position = 0.35
    rampa.color_ramp.elements[0].color = (0.008, 0.006, 0.005, 1)
    rampa.color_ramp.elements[1].position = 0.7
    rampa.color_ramp.elements[1].color = (0.060, 0.046, 0.035, 1)
    nt.links.new(ruido.outputs["Fac"], rampa.inputs["Fac"])
    nt.links.new(rampa.outputs["Color"], bsdf.inputs["Base Color"])
    bulto = nt.nodes.new("ShaderNodeBump")
    bulto.inputs["Strength"].default_value = 0.9
    bulto.inputs["Distance"].default_value = 0.06
    nt.links.new(surcos.outputs["Distance"], bulto.inputs["Height"])
    nt.links.new(bulto.outputs["Normal"], bsdf.inputs["Normal"])
    bsdf.inputs["Roughness"].default_value = 0.92
    return m


def material_hoja():
    m = bpy.data.materials.new("hoja")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.remove(nt.nodes["Principled BSDF"])
    salida = nt.nodes["Material Output"]
    azar = nt.nodes.new("ShaderNodeObjectInfo")
    rampa = nt.nodes.new("ShaderNodeValToRGB")
    e = rampa.color_ramp.elements
    e[0].position, e[0].color = 0.0, (0.052, 0.100, 0.022, 1)
    e[1].position, e[1].color = 1.0, (0.230, 0.320, 0.068, 1)
    rampa.color_ramp.elements.new(0.55).color = (0.100, 0.175, 0.036, 1)
    nt.links.new(azar.outputs["Random"], rampa.inputs["Fac"])
    cara = nt.nodes.new("ShaderNodeBsdfPrincipled")
    cara.inputs["Roughness"].default_value = 0.42
    nt.links.new(rampa.outputs["Color"], cara.inputs["Base Color"])
    luz = nt.nodes.new("ShaderNodeBsdfTranslucent")
    claro = nt.nodes.new("ShaderNodeHueSaturation")
    claro.inputs["Value"].default_value = 2.6
    nt.links.new(rampa.outputs["Color"], claro.inputs["Color"])
    nt.links.new(claro.outputs["Color"], luz.inputs["Color"])
    mezcla = nt.nodes.new("ShaderNodeMixShader")
    mezcla.inputs["Fac"].default_value = 0.56
    nt.links.new(cara.outputs["BSDF"], mezcla.inputs[1])
    nt.links.new(luz.outputs["BSDF"], mezcla.inputs[2])
    nt.links.new(mezcla.outputs["Shader"], salida.inputs["Surface"])
    return m


# ---------------------------------------------------------------- construcción
if not EN_ESCENA:
    bpy.ops.wm.read_factory_settings(use_empty=True)
corteza = material_corteza()
hoja = material_hoja()
madera = Malla()
esqueleto = []  # (punto, radio) para colgar ramillas

pts = [p3(u, v, d) for u, v, d, _ in TRONCO]
pts[0].z = -0.1
rads = [radio_px(w, d) for _, _, d, w in TRONCO]
a, r = catmull(pts, rads, 0.12)
madera.tubo(a, r, 40, nudos=0.10, raices=0.22)

limbos = []
for def_rama in PRINCIPALES:
    pts = [p3(u, v, d) for u, v, d, _ in def_rama]
    rads = [radio_px(w, d) * 1.14 for _, _, d, w in def_rama]
    a, r = catmull(pts, rads, 0.2)
    a = retorcer(a, r, 0.55, 1.1)
    madera.tubo(a, r, 18, nudos=0.09)
    limbos.append((a, r))
    esqueleto += list(zip(a[::3], r[::3]))

secundarias = []
for a, r in limbos:
    i = int(len(a) * 0.22)
    while i < len(a):
        t = (a[min(i + 1, len(a) - 1)] - a[i - 1]).normalized()
        lado = t.orthogonal().normalized()
        lado.rotate(Matrix.Rotation(rng.uniform(0, math.tau), 3, t))
        fuera = Vector((a[i].x - CENTRO.x, a[i].y - CENTRO.y, 0)).normalized()
        d = lado * 0.8 + t * 0.35 + fuera * 0.45 + Vector((0, 0, 0.55))
        largo = rng.uniform(1.8, 4.6)
        s, sr = rama_quebrada(a[i], d, largo, min(r[i] * 0.55, 0.13), 8, 0.55, 0.06)
        if en_copa(s[-1], 1.15) or rng.random() < 0.15:
            madera.tubo(s, sr, 8)
            secundarias.append((s, sr))
            esqueleto += list(zip(s[2:], sr[2:]))
        i += rng.randint(3, 6)
    # la punta de cada rama principal se abre en varias
    for _ in range(4):
        t = (a[-1] - a[-4]).normalized()
        s, sr = rama_quebrada(a[-1], t + al_azar() * 0.8, rng.uniform(1.5, 3.0), r[-1] * 0.8, 6, 0.5, 0.08)
        madera.tubo(s, sr, 7)
        secundarias.append((s, sr))
        esqueleto += list(zip(s[1:], sr[1:]))

sitios = []  # dónde van los manojos de hojas
for a, r in secundarias:
    for i in range(2, len(a)):
        for _ in range(2):
            d = al_azar() + Vector((0, 0, 0.35))
            s, sr = rama_quebrada(a[i], d, rng.uniform(0.6, 1.7), min(r[i] * 0.5, 0.035), 4, 0.6, 0.05)
            if en_copa(s[-1], 1.1):
                madera.tubo(s, sr, 5)
                sitios.append(s[-1])
                sitios.append(s[2] + al_azar() * 0.25)


visibles = []  # (u, v, profundidad, radio en píxeles) de las ramas que la foto deja ver
for a_, r_ in limbos[:-3]:
    for p, rr in zip(a_[::2], r_[::2]):
        if p.y > 4 and rr / p.y * F > 2.6:
            u, v = proyectar(p)
            visibles.append((u, v, p.y, rr / p.y * F))


def tapa(p):
    if p.y < 4:
        return False
    u, v = proyectar(p)
    # bajo y junto a la rama larga izquierda la foto deja ver el fondo
    if u < 330 and 262 < v < 380:
        return True
    return any(p.y < lz + 0.8 and (u - lu) ** 2 + (v - lv) ** 2 < (lr + 18) ** 2 for lu, lv, lz, lr in visibles)


class Cercano:
    """Busca la rama o ramilla más próxima, incluidas las recién creadas."""

    def __init__(self, datos):
        self.datos, self.nuevos, self.kd = list(datos), [], None
        self.rehacer()

    def rehacer(self):
        self.datos += self.nuevos
        self.nuevos = []
        self.kd = kdtree.KDTree(len(self.datos))
        for i, (q, _) in enumerate(self.datos):
            self.kd.insert(q, i)
        self.kd.balance()

    def buscar(self, p):
        _, i, d = self.kd.find(p)
        mejor = self.datos[i]
        for e in self.nuevos:
            if (e[0] - p).length < d:
                mejor, d = e, (e[0] - p).length
        return mejor, d


cercano = Cercano(esqueleto)


def ramilla_hasta(p):
    """Cuelga un punto de follaje de la rama o ramilla más cercana."""
    (q, rq), dist = cercano.buscar(p)
    if dist > 6.5:
        return False
    if dist < 0.25:
        return True
    medio = q.lerp(p, 0.5) + al_azar() * dist * 0.22
    a, r = catmull([q, medio, p], [min(rq * 0.6, 0.045), 0.022, 0.007], 0.3)
    a = retorcer(a, r, 4.0, 2.3)
    madera.tubo(a, r, 5)
    cercano.nuevos.extend(zip(a[1:], r[1:]))
    if len(cercano.nuevos) > 400:
        cercano.rehacer()
    return True


def hueco(p):
    """Claros en la copa por los que se ven el cielo y la estructura."""
    return noise.noise(p * 0.55) < -0.11 or (tapa(p) and rng.random() < 0.95)


# copa densa donde la foto la muestra densa: (u, v, radio_u, radio_v, cuántos)
MASAS = [
    (40, 150, 150, 120, 150), (60, 260, 130, 80, 70), (200, 120, 150, 110, 150), (240, 230, 120, 80, 75), (130, 340, 120, 35, 30),
    (360, 110, 140, 100, 130), (390, 220, 100, 80, 55), (330, 300, 90, 50, 30), (520, 90, 150, 100, 150), (450, 190, 80, 80, 40),
    (690, 110, 160, 100, 160), (620, 210, 90, 70, 45), (760, 230, 110, 90, 80), (870, 100, 160, 110, 160), (940, 210, 100, 80, 70),
    (1060, 130, 150, 130, 140), (1100, 260, 90, 80, 45), (900, 390, 90, 60, 55), (1000, 330, 90, 70, 45), (800, 390, 70, 50, 35),
    (640, 340, 60, 50, 18), (560, 390, 70, 40, 16), (420, 280, 60, 50, 18), (600, 20, 560, 60, 260),
]
for u, v, ru, rv, n in MASAS:
    n = int(n * 0.85)
    hechos = 0
    for _ in range(n * 4):
        if hechos >= n:
            break
        x, y = rng.uniform(-1, 1), rng.uniform(-1, 1)
        if x * x + y * y > 1:
            continue
        p = p3(u + x * ru, v + y * rv, rng.uniform(-4.5, 7.0))
        if p.z < 3.6 or p.z > 18.5 or hueco(p):
            continue
        if ramilla_hasta(p):
            sitios.append(p)
            hechos += 1

# volumen trasero y lateral de la copa, que la foto no ve
for _ in range(1400):
    d = al_azar()
    k = rng.uniform(0.55, 1.0)
    p = CENTRO + Vector((d.x * RADIOS.x * k, abs(d.y) * RADIOS.y * k, d.z * RADIOS.z * k))
    if p.z > 4.5 and not hueco(p) and ramilla_hasta(p):
        sitios.append(p)

# mitad delantera alta de la copa, sin tapar la vista de referencia
for _ in range(1600):
    d = al_azar()
    k = rng.uniform(0.5, 1.0)
    p = CENTRO + Vector((d.x * RADIOS.x * k, -abs(d.y) * RADIOS.y * k, abs(d.z) * RADIOS.z * k))
    if p.z < 7.5 or p.y < 6 or proyectar(p)[1] > 170 or hueco(p):
        continue
    if ramilla_hasta(p):
        sitios.append(p)

# ninguna rama principal acaba pelada
for a, r in limbos:
    for i in range(int(len(a) * 0.55), len(a), 2):
        for _ in range(3):
            p = a[i] + al_azar() * rng.uniform(0.4, 1.5)
            madera.tubo([a[i], a[i].lerp(p, 0.5) + al_azar() * 0.15, p], [0.025, 0.014, 0.006], 4)
            sitios.append(p)

# las ramas secundarias y sus hojas tampoco deben tapar las principales
sitios =[p for p in sitios if not (tapa(p) and rng.random() < 0.85)]
madera.objeto("roble_madera", corteza)


def manojo(semilla):
    """Ramillete de hojas pequeñas y alargadas, como las del live oak."""
    r = random.Random(semilla)
    m = Malla()
    forma = [(0, 0), (0.28, 0.27), (0.68, 0.24), (1.0, 0.0), (0.68, -0.24), (0.28, -0.27)]
    for _ in range(9):
        fin = Vector((r.uniform(-1, 1), r.uniform(-1, 1), r.uniform(-0.6, 0.8))).normalized() * r.uniform(0.2, 0.5)
        eje = fin.normalized()
        for j in range(17):
            o = fin * (0.25 + 0.75 * j / 16) + Vector((r.uniform(-.05, .05), r.uniform(-.05, .05), r.uniform(-.05, .05)))
            largo = r.uniform(0.085, 0.13)
            d = (eje + Vector((r.uniform(-1, 1), r.uniform(-1, 1), r.uniform(-1, .6))) * 1.1).normalized()
            lado = d.orthogonal().normalized()
            lado.rotate(Matrix.Rotation(r.uniform(0, math.tau), 3, d))
            alza = d.cross(lado)
            base = len(m.v)
            for t, s in forma:
                m.v.append(o + d * t * largo + lado * s * largo + alza * (abs(s) * largo * 0.35))
            m.f.append((base, base + 1, base + 2, base + 3))
            m.f.append((base, base + 3, base + 4, base + 5))
        m.tubo([Vector((0, 0, 0)), fin * 0.6, fin], [0.007, 0.004, 0.002], 3)
    me = bpy.data.meshes.new(f"manojo{semilla}")
    me.from_pydata(m.v, [], m.f)
    me.materials.append(hoja)
    return me


manojos = [manojo(i) for i in range(6)]
col_hojas = bpy.data.collections.new("hojas")
bpy.context.scene.collection.children.link(col_hojas)
for i, p in enumerate(sitios):
    ob = bpy.data.objects.new(f"h{i}", manojos[i % 6])
    ob.location = p
    ob.rotation_euler = (rng.uniform(-0.5, 0.5), rng.uniform(-0.5, 0.5), rng.uniform(0, math.tau))
    e = rng.uniform(0.75, 1.3)
    ob.scale = (e, e, e)
    col_hojas.objects.link(ob)
print("MANOJOS", len(sitios), "HOJAS", len(sitios) * 153, "VERTICES_MADERA", len(madera.v))


# ---------------------------------------------------------------- escena de prueba
def plano(nombre, x0, y0, x1, y1, z, color):
    m = bpy.data.materials.new(nombre)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = 0.95
    me = bpy.data.meshes.new(nombre)
    me.from_pydata([(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], [], [(0, 1, 2, 3)])
    me.materials.append(m)
    bpy.context.scene.collection.objects.link(bpy.data.objects.new(nombre, me))


plano("cesped", -150, -80, 150, 200, 0.0, (0.16, 0.22, 0.075))
plano("paseo", -60, 24, 60, 31, 0.01, (0.55, 0.52, 0.47))

escena = bpy.context.scene
mundo = bpy.data.worlds.new("cielo")
escena.world = mundo
mundo.use_nodes = True
fondo = mundo.node_tree.nodes["Background"]
fondo.inputs["Color"].default_value = (0.72, 0.80, 0.92, 1)
fondo.inputs["Strength"].default_value = 1.35
sol = bpy.data.lights.new("sol", "SUN")
sol.energy = 3.5
sol.color = (1.0, 0.95, 0.86)
sol.angle = math.radians(1.5)
osol = bpy.data.objects.new("sol", sol)
osol.rotation_euler = (math.radians(38), math.radians(-28), 0)
escena.collection.objects.link(osol)

camara = bpy.data.cameras.new("cam")
camara.sensor_width = 36
camara.sensor_fit = "HORIZONTAL"
camara.lens = F * 36 / W
cam = bpy.data.objects.new("cam", camara)
escena.collection.objects.link(cam)
escena.camera = cam

escena.render.engine = "CYCLES"
escena.cycles.device = "CPU"
escena.cycles.samples = MUESTRAS
escena.cycles.use_denoising = True
escena.cycles.max_bounces = 5
escena.cycles.transparent_max_bounces = 8
escena.render.image_settings.file_format = "PNG"
escena.view_settings.view_transform = "Standard"

cam.location = (0, 0, OJO)
cam.rotation_euler = (math.radians(90), 0, 0)
camara.shift_y = (HORIZONTE - H / 2) / W
escena.render.resolution_x, escena.render.resolution_y = W, H
escena.render.filepath = f"{SALIDA}/roble_frente.png"
bpy.ops.render.render(write_still=True)

# segunda vista, girada, para comprobar que es un árbol entero y no una fachada
ang = math.radians(75)
objetivo = Vector((0, DIST, 6.5))
cam.location = objetivo + Vector((math.sin(ang) * 34, -math.cos(ang) * 34, -3.5))
cam.rotation_euler = (objetivo - cam.location).to_track_quat("-Z", "Y").to_euler()
camara.shift_y = 0
camara.lens = 24
escena.render.filepath = f"{SALIDA}/roble_lado.png"
bpy.ops.render.render(write_still=True)

bpy.ops.wm.save_as_mainfile(filepath=f"{SALIDA}/roble.blend", compress=True)
print("HECHO")
