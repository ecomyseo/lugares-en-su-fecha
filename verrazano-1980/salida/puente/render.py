"""blender -b -P render.py -- [vista ...] : renders de comprobación (Cycles CPU) en renders/. Terreno y foto solo de apoyo."""
import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

AQUI = Path(__file__).parent
TRA = AQUI / "_trabajo"
OUT = AQUI / "renders"
OUT.mkdir(exist_ok=True)
meta = json.loads((TRA / "meta.json").read_text())
bpy.ops.wm.open_mainfile(filepath=str(TRA / "puente.blend"))
sc = bpy.context.scene
T1, T2 = np.array(meta["torre"]["T1"]), np.array(meta["torre"]["T2"])
D = (T1 - T2) / np.linalg.norm(T1 - T2)
N = np.array([-D[1], D[0]])


def P(u, t, z):
    v = T1 + D * u + N * t
    return (float(v[0]), float(v[1]), float(z))


# colocar las mallas
for ob in list(sc.collection.children["lod0"].objects):
    ob.location = ob["origen"].to_list()
torre = bpy.data.objects["torre"]
torre.location = (*T1, 0)
torre.rotation_euler.z = math.radians(meta["torre"]["ang"])
t2 = torre.copy()
t2.location = (*T2, 0)
sc.collection.children["lod0"].objects.link(t2)
capas = bpy.context.view_layer.layer_collection.children


def material(nombre, color, rug=0.9, img=None):
    m = bpy.data.materials.new(nombre)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rug
    if img:
        t = m.node_tree.nodes.new("ShaderNodeTexImage")
        t.image = bpy.data.images.load(img)
        t.extension = "EXTEND"
        m.node_tree.links.new(t.outputs["Color"], b.inputs["Base Color"])
    return m


def rejilla(nombre, xs, Z, mat, uv=None):
    n = len(xs)
    X, Y = np.meshgrid(xs, xs)
    v = np.column_stack([X.ravel(), Y.ravel(), Z.ravel()])
    f = [(j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i) for j in range(n - 1) for i in range(n - 1)]
    me = bpy.data.meshes.new(nombre)
    me.from_pydata(v.tolist(), [], f)
    me.materials.append(mat)
    if uv:
        a = me.uv_layers.new()
        co = np.array([v[k][:2] for q in f for k in q])
        a.data.foreach_set("uv", ((co + uv) / (2 * uv)).astype(np.float32).ravel())
    ob = bpy.data.objects.new(nombre, me)
    sc.collection.objects.link(ob)
    return ob


z = np.load(TRA / "terreno.npz")
cerca = np.where((z["Z"] < 0.6) | (z["Z"] > 70), -3.0, z["Z"])
rejilla("tierra", z["xs"], cerca, material("tierra", (0.1, 0.1, 0.07), img=str(TRA / "foto.jpg")), uv=990)
XL, YL = np.meshgrid(z["xl"], z["xl"])
lejos = np.where((z["ZL"] < 0.8) | (z["ZL"] > 135), -4.0, z["ZL"] + 2)
lejos = np.where((abs(XL) < 1000) & (abs(YL) < 1000), -6.0, lejos)
rejilla("lejos", z["xl"], lejos, material("lejos", (0.055, 0.06, 0.035)))
agua = material("agua", (0.045, 0.06, 0.07), 0.12)
nt = agua.node_tree
ru = nt.nodes.new("ShaderNodeTexNoise")
ru.inputs["Scale"].default_value = 0.18
ge = nt.nodes.new("ShaderNodeNewGeometry")
nt.links.new(ge.outputs["Position"], ru.inputs["Vector"])
bu = nt.nodes.new("ShaderNodeBump")
bu.inputs["Strength"].default_value = 0.35
bu.inputs["Distance"].default_value = 1.2
nt.links.new(ru.outputs["Fac"], bu.inputs["Height"])
nt.links.new(bu.outputs["Normal"], nt.nodes["Principled BSDF"].inputs["Normal"])
bpy.ops.mesh.primitive_plane_add(size=30000, location=(0, 0, 0.3))
bpy.context.object.data.materials.append(agua)

# sol de media tarde de finales de octubre: suroeste, bajo
w = bpy.data.worlds.new("cielo")
sc.world = w
w.use_nodes = True
w.node_tree.nodes["Background"].inputs["Color"].default_value = (0.36, 0.52, 0.8, 1)
w.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.75
sol = bpy.data.lights.new("sol", "SUN")
sol.energy = 3.8
sol.color = (1.0, 0.86, 0.66)
sol.angle = math.radians(0.5)
o = bpy.data.objects.new("sol", sol)
sc.collection.objects.link(o)
az, el = math.radians(232), math.radians(22)
hacia = Vector((math.sin(az) * math.cos(el), math.cos(az) * math.cos(el), math.sin(el)))
o.rotation_euler = hacia.to_track_quat("Z", "Y").to_euler()

sc.render.engine = "CYCLES"
sc.cycles.samples = 16
sc.cycles.use_denoising = True
sc.cycles.max_bounces = 3
sc.view_settings.view_transform = "Standard"
sc.render.image_settings.file_format = "JPEG"
sc.render.image_settings.quality = 90
cam = bpy.data.cameras.new("cam")
co = bpy.data.objects.new("cam", cam)
sc.collection.objects.link(co)
sc.camera = co
cam.clip_end = 40000

VISTAS = {
    # nombre: (ojo, mira, focal mm, ancho, alto) ; focal 0 = ortográfica (ancho en metros en la mira)
    "paseo": ((-288, 105, None), (-640, -390, 85), 22, 1280, 800),
    "parque": ((45, 45, None), (-130, -170, 48), 24, 1280, 800),
    "tablero": (P(-190, -5.9, 72.2 + 1.7), P(0, -2, 105), 26, 1280, 900),
    "centro": (P(-640, -5.9, 81.3), P(-100, 0, 110), 30, 1280, 900),
    "staten": ((-1750, -2150, 7), (-1100, -620, 80), 45, 1400, 800),
    "lado": ((-1500, 1100, 70), (-700, -420, 90), 40, 1500, 700),
    "torre": ((-520, -70, 40), (-372, -264, 105), 36, 900, 1200),
    "anclaje": ((70, -270, 22), (-60, -135, 40), 28, 1280, 850),
    "accesos": ((520, -300, 190), (180, 20, 20), 32, 1400, 900),
    "bajo": ((300, -120, 14), (150, 30, 24), 22, 1280, 800),
    "celosia": (P(-90, 120, 45), P(-40, 0, 62), 45, 1280, 800),
    "captura1980": ((20, -30, 900), 470, 0, 1130, 847),
    "foto1996": ((110, 0, 900), 1220, 0, 1500, 1106),
}
pedidas = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else list(VISTAS)
for nombre in pedidas:
    if nombre == "lod2":                              # el nivel lejano, desde donde se usará
        capas["lod0"].exclude = True
        for ob in sc.collection.children["lod2"].objects:
            ob.location = ob["origen"].to_list()
        a = bpy.data.objects["torre_lod2"]
        a.location = (*T1, 0)
        a.rotation_euler.z = torre.rotation_euler.z
        b = a.copy()
        b.location = (*T2, 0)
        sc.collection.children["lod2"].objects.link(b)
        ojo, mira, f, W, H = VISTAS["lado"]
    else:
        ojo, mira, f, W, H = VISTAS[nombre]
    for n in ("lod1", "lod2"):
        capas[n].exclude = not (nombre == n)
    capas["lod0"].exclude = nombre == "lod2"
    sc.render.resolution_x, sc.render.resolution_y = W, H
    if ojo[2] is None:                                # a la altura de los ojos sobre el terreno
        xs = z["xs"]
        h = z["Z"][int(round((ojo[1] - xs[0]) / 6)), int(round((ojo[0] - xs[0]) / 6))]
        ojo = (ojo[0], ojo[1], float(max(h, 0.5)) + 1.7)
        print("OJO", nombre, ojo)
    co.location = ojo
    if f == 0:
        cam.type = "ORTHO"
        cam.ortho_scale = mira
        co.rotation_euler = (0, 0, 0)
    else:
        cam.type = "PERSP"
        cam.lens = f
        co.rotation_euler = (Vector(mira) - Vector(ojo)).to_track_quat("-Z", "Y").to_euler()
    sc.render.filepath = str(OUT / f"{nombre}.jpg")
    bpy.ops.render.render(write_still=True)
    print("HECHO", nombre, flush=True)
