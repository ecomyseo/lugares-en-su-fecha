"""Renders de control del Fondo: blender -t 3 -b -P render.py -- [nombres]  -> _trabajo/<nombre>.png"""
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

AQUI = Path(__file__).resolve().parent
OUT = AQUI / "_trabajo"
OUT.mkdir(exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
MAT = json.loads((AQUI / "materiales.json").read_text())
NIEBLA = (0.42, 0.50, 0.62)


def material(nombre, d):
    m = bpy.data.materials.new("m_" + nombre)
    m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    b = N["Principled BSDF"]
    b.inputs["Roughness"].default_value = d.get("rugosidad", 0.8)
    b.inputs["Specular IOR Level"].default_value = 0.2
    color = None
    if isinstance(d["color"], str):
        t = N.new("ShaderNodeTexImage")
        t.image = bpy.data.images.load(str(AQUI / d["color"]))
        color = t.outputs["Color"]
        if d["tipo"] == "recortado":
            g = N.new("ShaderNodeMath")
            g.operation = "GREATER_THAN"
            g.inputs[1].default_value = 0.4
            L.new(t.outputs["Alpha"], g.inputs[0])
            L.new(g.outputs[0], b.inputs["Alpha"])
    if d.get("color_vertice"):
        v = N.new("ShaderNodeVertexColor")
        mx = N.new("ShaderNodeMix")
        mx.data_type = "RGBA"
        mx.blend_type = "MULTIPLY"
        mx.inputs[0].default_value = 1
        L.new(color, mx.inputs[6])
        L.new(v.outputs["Color"], mx.inputs[7])
        color = mx.outputs[2]
    L.new(color, b.inputs["Base Color"])
    niebla(m, b.outputs[0])
    return m


def niebla(m, salida):
    N, L = m.node_tree.nodes, m.node_tree.links
    cam = N.new("ShaderNodeCameraData")
    f = N.new("ShaderNodeMath")
    f.operation = "MULTIPLY"
    f.inputs[1].default_value = -1 / 26000
    L.new(cam.outputs["View Distance"], f.inputs[0])
    e = N.new("ShaderNodeMath")
    e.operation = "EXPONENT"
    L.new(f.outputs[0], e.inputs[0])
    em = N.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*NIEBLA, 1)
    mix = N.new("ShaderNodeMixShader")
    L.new(e.outputs[0], mix.inputs[0])
    L.new(em.outputs[0], mix.inputs[1])
    L.new(salida, mix.inputs[2])
    L.new(mix.outputs[0], N["Material Output"].inputs["Surface"])


mats = {k: material(k, d) for k, d in MAT.items()}
INST = json.loads((AQUI / "instancias.json").read_text())["instancias"]
for nombre in INST:                                          # solo LOD0, cada malla en su instancia (como en el juego)
    antes = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(AQUI / f"{nombre}.glb"))
    for o in set(bpy.data.objects) - antes:
        for s in o.material_slots:
            s.material = mats[s.material.name.split(".")[0]]
        for k, (x, y, z, giro, escala) in enumerate(INST[nombre]):
            c = o if k == 0 else o.copy()                      # copias que comparten malla, como las instancias del juego
            if k:
                sc.collection.objects.link(c)
            c.location, c.rotation_mode = (x, y, z), "XYZ"
            c.rotation_euler, c.scale = (0, 0, math.radians(giro)), (escala,) * 3


def plano(nombre, x0, y0, x1, y1, z, color, rug):
    me = bpy.data.meshes.new(nombre)
    me.from_pydata([(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], [], [(0, 1, 2, 3)])
    m = bpy.data.materials.new(nombre)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rug
    if nombre == "agua":
        N, L = m.node_tree.nodes, m.node_tree.links
        geo = N.new("ShaderNodeNewGeometry")
        t = N.new("ShaderNodeTexNoise")
        t.inputs["Scale"].default_value = 0.09
        L.new(geo.outputs["Position"], t.inputs["Vector"])
        bu = N.new("ShaderNodeBump")
        bu.inputs["Strength"].default_value = 0.35
        bu.inputs["Distance"].default_value = 3.0
        L.new(t.outputs["Fac"], bu.inputs["Height"])
        L.new(bu.outputs["Normal"], b.inputs["Normal"])
    niebla(m, b.outputs[0])
    me.materials.append(m)
    sc.collection.objects.link(bpy.data.objects.new(nombre, me))


plano("agua", -40000, -40000, 40000, 40000, 0.0, (0.035, 0.065, 0.085), 0.18)
# hueco de la zona jugable: un suelo pardo solo para que no se vea agua bajo los pies (la orilla real es de Suelo)
import numpy as np
with np.load(AQUI.parent / "suelo/altura.npz") as F:
    Z, x0, y1, paso = F["z"], float(F["x0"]), float(F["y1"]), float(F["paso"])
k = 16
Z = Z[::k, ::k]
n = Z.shape[0]
vs = [(x0 + i * k * paso, y1 - j * k * paso, float(Z[j, i])) for j in range(n) for i in range(n)]
fs = [(j * n + i, (j + 1) * n + i, (j + 1) * n + i + 1, j * n + i + 1) for j in range(n - 1) for i in range(n - 1)]
me = bpy.data.meshes.new("dentro")
me.from_pydata(vs, [], fs)
m = bpy.data.materials.new("dentro")
m.use_nodes = True
m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.1, 0.09, 0.055, 1)
niebla(m, m.node_tree.nodes["Principled BSDF"].outputs[0])
me.materials.append(m)
sc.collection.objects.link(bpy.data.objects.new("dentro", me))

w = bpy.data.worlds.new("w")
sc.world = w
w.use_nodes = True
N, L = w.node_tree.nodes, w.node_tree.links
tc = N.new("ShaderNodeTexCoord")
sep = N.new("ShaderNodeSeparateXYZ")
L.new(tc.outputs["Generated"], sep.inputs[0])
rampa = N.new("ShaderNodeValToRGB")
e = rampa.color_ramp.elements
e[0].position, e[0].color = 0.0, (*NIEBLA, 1)
e[1].position, e[1].color = 0.35, (0.14, 0.27, 0.55, 1)
L.new(sep.outputs["Z"], rampa.inputs[0])
L.new(rampa.outputs[0], N["Background"].inputs["Color"])
sol = bpy.data.lights.new("sol", "SUN")
sol.energy = 3.6
sol.color = (1.0, 0.86, 0.66)
o = bpy.data.objects.new("sol", sol)
sc.collection.objects.link(o)
az, el = math.radians(235.2), math.radians(16.9)          # 27 de octubre de 1980, 15:15
d = Vector((math.sin(az) * math.cos(el), math.cos(az) * math.cos(el), math.sin(el)))
o.rotation_euler = d.to_track_quat("Z", "Y").to_euler()

sc.render.engine = "CYCLES"
sc.cycles.samples = 12
sc.cycles.transparent_max_bounces = 32
sc.render.resolution_x, sc.render.resolution_y = 1280, 720
sc.view_settings.view_transform = "Standard"
cam = bpy.data.cameras.new("c")
cam.clip_end = 60000
co = bpy.data.objects.new("c", cam)
sc.collection.objects.link(co)
sc.camera = co
def rumbo(p, az, cabeceo=0.0):
    a = math.radians(az)
    return (p[0] + 1000 * math.sin(a), p[1] + 1000 * math.cos(a), p[2] + 1000 * math.tan(math.radians(cabeceo)))


PASEO, BAJO, SUR, PARQUE, TAB = (-330, 130, 4.6), (-185, -183, 4.2), (0, -385, 4), (0, 20, 20), (-645, -384, 78)
ESTATUA = (-985, 8680, 45)
VISTAS = {  # pos, mira, fov horizontal (75 es el del juego)
    "paseo_o": (PASEO, rumbo(PASEO, 270, 2), 75),
    "paseo_so": (PASEO, rumbo(PASEO, 225, 2), 75),
    "bajo_o": (BAJO, rumbo(BAJO, 270, 3), 75),
    "bajo_so": (BAJO, rumbo(BAJO, 225, 3), 75),
    "sur_so": (SUR, rumbo(SUR, 225, 2), 75),
    "sur_s": (SUR, rumbo(SUR, 180, 2), 75),
    "parque_o": (PARQUE, rumbo(PARQUE, 270, -2), 75),
    "tab_n": (TAB, rumbo(TAB, 0, -5), 75),
    "tab_estatua": (TAB, ESTATUA, 8),
    "zoom_wadsworth": (TAB, (-2420, -420, 20), 22),
    "zoom_manhattan": (TAB, (-700, 11800, 150), 14),
    "zoom_stgeorge": (TAB, (-3400, 3600, 20), 20),
    "zoom_coney": ((-645, -384, 78), (4560, -3900, 30), 30),
    "tab_o": (TAB, rumbo(TAB, 270, -7), 75),
    "tab_so": (TAB, rumbo(TAB, 225, -6), 75),
    "tab_s": (TAB, rumbo(TAB, 180, -5), 75),
}
pedidas = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else list(VISTAS)
for n in pedidas:
    p, m, fov = VISTAS[n]
    co.location = p
    co.rotation_euler = (Vector(m) - Vector(p)).to_track_quat("-Z", "Y").to_euler()
    cam.angle = math.radians(fov)
    sc.render.filepath = str(OUT / f"{n}.png")
    bpy.ops.render.render(write_still=True)
    print("render", n, flush=True)
