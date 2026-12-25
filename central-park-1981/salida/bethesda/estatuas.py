"""Paso 5 (Blender): estatuas con su pedestal, Ángel, mástiles -> glb, instancias.json y materiales.json (sobre arq.json de gen.py).
blender -b -t 2 -P estatuas.py"""
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Vector, noise

AQUI = Path(__file__).parent
sys.path.insert(0, str(AQUI))
from est_lista import TMP
from lib import Malla, exporta

bpy.ops.wm.read_factory_settings(use_empty=True)
D = json.loads((AQUI / "_datos.json").read_text(encoding="utf-8"))
ARQ = json.loads((AQUI / "arq.json").read_text(encoding="utf-8"))
MALLAS, INST = ARQ["mallas"], ARQ["instancias"]
FUENTE = {}


def figura(fuente, alto, x=0.0, y=0.0, z=0.0, giro=0.0):
    """Copia de la malla reducida (alto 1) a escala, ya con su pátina."""
    if fuente not in FUENTE:
        with bpy.data.libraries.load(str(TMP / f"{fuente}_bajo.blend")) as (de, a):
            a.objects = ["bajo"]
        FUENTE[fuente] = a.objects[0]
    o = FUENTE[fuente].copy()
    o.data = o.data.copy()
    bpy.context.scene.collection.objects.link(o)
    pie = min(o.data.vertices[i].co.z for p in o.data.polygons for i in p.vertices)
    o.data.transform(Matrix.Translation((x, y, z - 0.02 - pie * alto)) @ Matrix.Rotation(math.radians(giro), 4, "Z") @ Matrix.Scale(alto, 4))
    while o.data.color_attributes:
        o.data.color_attributes.remove(o.data.color_attributes[0])
    o.data.color_attributes.new("Col", "FLOAT_COLOR", "CORNER")
    col = o.data.color_attributes["Col"]
    o.data.color_attributes.active_color = col
    for c in col.data:
        c.color = (1, 1, 1, 1)
    return o


def pone(nombre, x, y, z, giro):
    INST.setdefault(nombre, []).append([round(x, 3), round(y, 3), round(z, 3), round(giro, 2), 1.0])


def cierra(nombre, partes, colision="compleja", dist=0):
    bpy.ops.object.select_all(action="DESELECT")
    for o in partes:
        o.select_set(True)
    bpy.context.view_layer.objects.active = partes[0]
    if len(partes) > 1:
        bpy.ops.object.join()
    o = bpy.context.view_layer.objects.active
    o.name = nombre
    tris, n = exporta(o)
    MALLAS[nombre] = {"lods": n, "colision": colision, "sombra": True, "distancia_max": dist, "pantallas": [1.0, 0.25, 0.08][:n], "tris": tris}
    INST[nombre] = []
    bpy.data.objects.remove(o)
    print(nombre, tris, n)


def pedestal(m, alto, ancho, largo=None):
    """Pedestal de granito: zócalo de tres gradas, dado con cartela y cornisa. El frente mira a +x."""
    l, a = (largo or ancho) / 2, ancho / 2
    for d, z0, z1 in ((.42, -.4, .18), (.24, .18, .36), (.1, .36, .52)):
        m.caja((-l - d, -a - d, z0), (l + d, a + d, z1), "granito", .04)
    m.caja((-l, -a, .52), (l, a, alto - .3), "granito", .03)
    for s in (-1, 1):
        m.caja((s * l - .03, -a * .7, .75), (s * l + .03, a * .7, alto - .55), "granito", .015)
    m.caja((-l - .08, -a - .08, alto - .3), (l + .08, a + .08, alto - .18), "granito", .04)
    m.caja((-l - .18, -a - .18, alto - .18), (l + .18, a + .18, alto - .06), "granito", .05)
    m.caja((-l - .04, -a - .04, alto - .06), (l + .04, a + .04, alto), "granito", .02)


def roca(m, r, alto, semilla):
    """Peñasco de granito (pedestal de Balto y de las águilas)."""
    n, k = 20, 8
    anillos = []
    for j in range(k + 1):
        t = j / k
        rr = r * (1.0 - 0.55 * t ** 2.5)
        anillo = []
        for i in range(n):
            g = i * math.tau / n
            f = 1 + 0.35 * noise.noise(Vector((math.cos(g) * 1.6 + semilla, math.sin(g) * 1.6, t * 2.3)))
            zz = -0.3 + (alto + 0.3) * t + (0.14 * noise.noise(Vector((g * 2, t * 5, semilla))) if 0 < j < k else 0)
            anillo.append((rr * f * math.cos(g), rr * f * math.sin(g) * .75, zz))
        anillos.append(anillo)
    for j in range(k):
        for i in range(n):
            q = (i + 1) % n
            m.cara([anillos[j][i], anillos[j][q], anillos[j + 1][q], anillos[j + 1][i]], "granito")
    for i in range(n):
        m.cara([anillos[k][i], anillos[k][(i + 1) % n], (0, 0, alto + .03)], "granito")


def estatua(nombre, sitio, partes_de, base=None):
    """base(m) dibuja el pedestal; partes_de = [(fuente, alto, x, y, z)]."""
    x, y, z, g = D["sitios"][sitio]
    partes = []
    if base:
        m = Malla("p_" + nombre, base=0.0)
        base(m)
        partes.append(m.objeto())
    partes += [figura(*p) for p in partes_de]
    cierra("bethesda_" + nombre, partes)
    pone("bethesda_" + nombre, x, y, z, g)


def peregrino_extra(m):
    """Sombrero de ala y mosquetón junto a la figura de pie."""
    pedestal(m, 2.4, 1.3)
    m.torno((0.0, 0, 2.4 + 2.62), [(.33, 0), (.33, .03), (.17, .05), (.14, .26), (.001, .28)], "bronce", 16)
    m.tubo([(.42, -.3, 2.4), (.34, -.3, 3.2), (.2, -.3, 4.0)], [.05, .035, .022], "bronce", 8)


def espadas(m):
    """Pedestal y las dos espadas cruzadas en alto del rey Jagiello."""
    pedestal(m, 3.6, 2.0, 3.6)
    for s in (-1, 1):
        a, b = Vector((.25, s * .55, 3.6 + 3.0)), Vector((.25, -s * .55, 3.6 + 4.6))
        m.tubo([a, b], [.045, .02], "bronce", 6)
        m.tubo([a.lerp(b, .14) + Vector((0, .16, 0)), a.lerp(b, .14) - Vector((0, .16, 0))], .03, "bronce", 6)


estatua("shakespeare", "shakespeare", [("taine", 2.7, 0, 0, 2.9)], lambda m: pedestal(m, 2.9, 1.5))
estatua("peregrino", "peregrino", [("taine", 2.7, 0, 0, 2.4)], peregrino_extra)
estatua("scott", "scott", [("schiller", 2.2, 0, 0, 2.0)], lambda m: pedestal(m, 2.0, 1.7))
estatua("burns", "burns", [("andersen", 2.1, 0, 0, 1.9)], lambda m: pedestal(m, 1.9, 1.6))
estatua("halleck", "halleck", [("mommsen", 2.0, 0, 0, 1.9)], lambda m: pedestal(m, 1.9, 1.5))
estatua("indio", "indio", [("amerind", 2.3, 0, 0, 1.6)], lambda m: pedestal(m, 1.6, 1.3, 1.8))
estatua("aguilas", "aguilas", [("aguila", 1.7, 0, 0, 1.25)], lambda m: roca(m, 1.1, 1.3, 3))
estatua("andersen", "andersen", [("andersen", 2.0, 0, 0, .5)],
        lambda m: (m.caja((-.9, -1.5, -.3), (.8, 1.5, .28), "granito", .05), m.caja((-.55, -1.1, .28), (.35, 1.1, .52), "granito", .05)))
estatua("balto", "balto", [("husky", 1.45, 0, 0, 1.7)], lambda m: roca(m, 1.7, 1.8, 11))
estatua("alicia", "alicia", [("alicia", 3.4, 0, 0, .2)],
        lambda m: m.torno((0, 0, 0), [(3.6, -.3), (3.6, .14), (3.3, .2), (2.9, .24), (.001, .26)], "granito", 48))
estatua("jagiello", "jagiello", [("napoleon", 4.0, 0, 0, 3.6)], espadas)
estatua("sherman", "sherman", [("napoleon", 3.9, -.7, 0, 3.2), ("angel", 2.7, 2.0, 0, 3.2)], lambda m: pedestal(m, 3.2, 2.4, 5.6))
estatua("bolivar", "bolivar", [("marco", 4.3, 0, 0, 4.4)], lambda m: pedestal(m, 4.4, 2.2, 3.8))
estatua("sanmartin", "sanmartin", [("napoleon", 4.2, 0, 0, 3.8)], lambda m: pedestal(m, 3.8, 2.0, 3.6))
estatua("marti", "marti", [("marco", 4.3, 0, 0, 3.8)], lambda m: pedestal(m, 3.8, 2.2, 3.8))
estatua("setimo", "setimo", [("soldado", 2.7, 0, 0, 2.6)], lambda m: pedestal(m, 2.6, 2.4))

# el Ángel de las Aguas, sobre la taza alta, mirando a la arcada
fx, fy, fz = ARQ["fuente"]
cierra("bethesda_angel", [figura("angel", 2.5)])
pone("bethesda_angel", fx, fy, fz + 6.73, 255.5)
MALLAS["bethesda_angel"]["colision"] = "ninguna"

# dos mástiles con gallardete junto al lago (F019)
m = Malla("bethesda_mastil", mugre=False)
m.torno((0, 0, 0), [(.45, -.3), (.45, .5), (.3, .62), (.14, .9), (.1, 6.0), (.06, 11.0), (.001, 11.05)], "hierro", 12)
m.torno((0, 0, 11.0), [(.001, 0), (.13, .12), (.001, .26)], "bronce", 10)
m.tubo([(0, -.5, 9.9), (0, .5, 9.9)], .025, "hierro", 6)
n = 8
for i in range(n):
    za, zb = 9.88 - 3.6 * i / n, 9.88 - 3.6 * (i + 1) / n
    wa, wb = .48 * (1 - i / n) + .04, .48 * (1 - (i + 1) / n) + .04
    oa, ob = .16 * math.sin(i * .9), .16 * math.sin((i + 1) * .9)
    q = [(oa, -wa, za), (oa, wa, za), (ob, wb, zb), (ob, -wb, zb)]
    m.cara(q, "tela")
    m.cara(q[::-1], "tela")
cierra("bethesda_mastil", [m.objeto()], "caja")
co, si = math.cos(math.radians(D["giro"])), math.sin(math.radians(D["giro"]))
ox, oy, oz = D["origen"]
zp = D["plaza"]
for u in (-12.0, 12.0):
    z = zp["z"][73][int(u - zp["u"][0])]
    pone("bethesda_mastil", ox + u * co - 73 * si, oy + u * si + 73 * co, oz + z, D["giro"])

(AQUI / "instancias.json").write_text(json.dumps({"mallas": {k: {a: b for a, b in v.items() if a != "tris"} for k, v in MALLAS.items()},
                                                  "instancias": INST}), encoding="utf-8")
mat = json.loads((AQUI / "materiales_base.json").read_text(encoding="utf-8"))
for f in FUENTE:
    mat["beth_est_" + f] = {"tipo": "opaco", "color": f"tex/est_{f}.png", "normal": f"tex/est_{f}_n.png", "rugosidad": 0.45, "metal": 0.55}
mat["beth_tela"] = {"tipo": "opaco", "color": [0.55, 0.56, 0.52], "rugosidad": 0.8, "metal": 0.0, "color_vertice": True}
(AQUI / "materiales.json").write_text(json.dumps(mat, ensure_ascii=False, indent=1), encoding="utf-8")
(AQUI / "tris.json").write_text(json.dumps({k: v.get("tris") for k, v in MALLAS.items()}), encoding="utf-8")
print("TOTAL", sum(v.get("tris", 0) for v in MALLAS.values()), "mallas", len(MALLAS))
