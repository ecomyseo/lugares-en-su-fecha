"""blender -b -t 3 -P ver_carteles.py -- vista [vista ...] : render de comprobación (CPU) con fachadas y suelo de referencia."""
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

RAIZ = Path("D:/dev/san-francisco-1980")
AQUI = RAIZ / "salida" / "carteles"
sys.path.insert(0, str(RAIZ / "tools"))
# el Python de Blender no trae pyproj: la recta de la calle se lee del fichero
eje = json.loads((RAIZ / "datos" / "eje.json").read_text(encoding="utf-8"))
O, U = eje["origen"], eje["u"]
N = (-U[1], U[0])


def pos(s, t, z=0.0):
    return Vector((O[0] + s * U[0] + t * N[0], O[1] + s * U[1] + t * N[1], z))


# (ojo s, t), (mira s, t, altura sobre el ojo-suelo), suelo, focal
VISTAS = {
    "ksfo": ((254, 1.0), (268, 13.5, 5.2), 35),
    "fairmont": ((204, 3.0), (232, 12.5, 4.0), 30),
    "escudo": ((266, 2.0), (274.5, 14.0, 5.4), 35),
    "garaje": ((306, 2.5), (327, -11.0, 6.0), 32),
    "mohawk": ((315, -3.0), (327, -10.6, 7.4), 40),
    "garita": ((289, -2.0), (301, -10.0, 2.4), 32),
    "powell": ((272, 3.0), (284, 11.0, 2.4), 32),
    "grant": ((556, -3.0), (576, 13.0, 5.0), 26),
    "grant2": ((600, 6.0), (578, 30.0, 4.5), 30),
    "se": ((566, -1.0), (592, -10.0, 4.8), 32),
    "torre": ((556, -6.0), (575, 13.5, 9.0), 30),
    "sur": ((535, 4.0), (552, -11.0, 5.0), 30),
    "hopkins": ((171, -10.0), (174, -28.0, 4.5), 28),
    "plaza": ((600, -2.0), (612, -11.5, 2.4), 32),
}


def lineal_suelo():
    z = json.loads((AQUI / "suelo_ref.json").read_text())
    return z


ref = lineal_suelo()


def zs(s, t):
    clave = min(ref["s"], key=lambda v: abs(v - s))
    i = ref["s"].index(clave)
    j = min(range(len(ref["t"])), key=lambda k: abs(ref["t"][k] - t))
    return ref["z"][i][j]


bpy.ops.wm.read_factory_settings(use_empty=True)
esc = bpy.context.scene
mats = json.loads((AQUI / "materiales.json").read_text(encoding="utf-8"))


def material(nombre):
    m = bpy.data.materials.new(nombre + "_v")
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    d = mats[nombre]
    t = nt.nodes.new("ShaderNodeTexImage")
    t.image = bpy.data.images.load(str(AQUI / d["color"]))
    c = nt.nodes.new("ShaderNodeVertexColor")
    c.layer_name = "Color"
    x = nt.nodes.new("ShaderNodeMix")
    x.data_type = "RGBA"
    x.blend_type = "MULTIPLY"
    x.inputs[0].default_value = 1
    nt.links.new(t.outputs["Color"], x.inputs[6])
    nt.links.new(c.outputs["Color"], x.inputs[7])
    nt.links.new(x.outputs[2], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = d.get("rugosidad", .6)
    b.inputs["Metallic"].default_value = d.get("metal", 0)
    if d["tipo"] == "recortado":
        nt.links.new(t.outputs["Alpha"], b.inputs["Alpha"])
    return m


cache = {}
inst = json.loads((AQUI / "instancias.json").read_text(encoding="utf-8"))
sin_antes = "--sin-antes" in sys.argv
for nombre, lista in inst["instancias"].items():
    if sin_antes and nombre.endswith("_antes"):
        continue
    antes = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(AQUI / (nombre + ".glb")))
    for o in set(bpy.data.objects) - antes:
        if o.type != "MESH":
            continue
        o.location = Vector(lista[0][:3])
        for sl in o.material_slots:
            n = sl.material.name.split(".")[0]
            cache.setdefault(n, material(n))
            sl.material = cache[n]
        if o.data.color_attributes:
            o.data.color_attributes[0].name = "Color"


def liso(nombre, col, rug=.85):
    m = bpy.data.materials.new(nombre)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*col, 1)
    b.inputs["Roughness"].default_value = rug
    return m


def malla(nombre, V, F, m):
    me = bpy.data.meshes.new(nombre)
    me.from_pydata(V, [], F)
    o = bpy.data.objects.new(nombre, me)
    me.materials.append(m)
    esc.collection.objects.link(o)


# suelo de referencia y muros en las huellas
V, F = [], []
ns, nt_ = len(ref["s"]), len(ref["t"])
for i, s in enumerate(ref["s"]):
    for j, t in enumerate(ref["t"]):
        V.append(pos(s, t, ref["z"][i][j] - .005))
for i in range(ns - 1):
    for j in range(nt_ - 1):
        a = i * nt_ + j
        F.append((a, a + nt_, a + nt_ + 1, a + 1))
malla("suelo", V, F, liso("asfalto", (.09, .09, .095)))
V, F = [], []
for (a, b, za, zb, h) in ref["muros"]:
    n = len(V)
    V += [pos(a[0], a[1], za - 1.5), pos(b[0], b[1], zb - 1.5), pos(b[0], b[1], zb + h), pos(a[0], a[1], za + h)]
    F.append((n, n + 1, n + 2, n + 3))
malla("muros", V, F, liso("piedra", (.38, .35, .30)))

mundo = bpy.data.worlds.new("w")
esc.world = mundo
mundo.use_nodes = True
bg = mundo.node_tree.nodes["Background"]
bg.inputs[0].default_value = (.42, .55, .80, 1)
bg.inputs[1].default_value = .9
sol = bpy.data.lights.new("sol", "SUN")
sol.energy = 3.6
sol.color = (1, .94, .85)
sol.angle = math.radians(.5)
os_ = bpy.data.objects.new("sol", sol)
esc.collection.objects.link(os_)
az, el = math.radians(243), math.radians(39)
d = Vector((math.sin(az) * math.cos(el), math.cos(az) * math.cos(el), math.sin(el)))
os_.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
cam = bpy.data.cameras.new("c")
oc = bpy.data.objects.new("c", cam)
esc.collection.objects.link(oc)
esc.camera = oc
esc.render.engine = "CYCLES"
esc.cycles.samples = 28
esc.cycles.use_denoising = True
esc.render.resolution_x, esc.render.resolution_y = 960, 540
esc.view_settings.view_transform = "AgX"
esc.view_settings.look = "AgX - Medium High Contrast"
for v in sys.argv[sys.argv.index("--") + 1:]:
    if v.startswith("--"):
        continue
    (es, et), (ms, mt, mh), foc = VISTAS[v]
    ze = zs(es, et) + 1.65
    ojo = pos(es, et, ze)
    mira = pos(ms, mt, zs(ms, mt) + mh)
    oc.location = ojo
    oc.rotation_euler = (mira - ojo).to_track_quat("-Z", "Y").to_euler()
    cam.lens = foc
    esc.render.filepath = str(RAIZ / "renders" / f"carteles_{v}.png")
    bpy.ops.render.render(write_still=True)
    print("render", v)
