"""Render de comprobación del suelo en Cycles (CPU).  blender -b -t 3 -P ver_suelo.py -- salida s t alto s_mira t_mira alto_mira focal ..."""
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

AQUI = Path(__file__).parent
sys.path.insert(0, str(AQUI))
ARGS = sys.argv[sys.argv.index("--") + 1:]
RAIZ = Path("D:/dev/san-francisco-1980")
eje = json.load(open(RAIZ / "datos" / "eje.json", encoding="utf-8"))
O, U = eje["origen"], eje["u"]
import numpy as np  # noqa: E402

with np.load(RAIZ / "datos" / "base" / "suelo_final.npz") as f:
    Z, X0, Y1, PASO = f["a"], float(f["x0"]), float(f["y1"]), float(f["paso"])


def mundo(s, t, alto):
    x = O[0] + s * U[0] - t * U[1]
    y = O[1] + s * U[1] + t * U[0]
    return Vector((x, y, float(Z[int((Y1 - y) / PASO), int((x - X0) / PASO)]) + alto))


bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
MAT = json.load(open(AQUI / "materiales.json", encoding="utf-8"))


def img(ruta, dato=False):
    i = bpy.data.images.load(str(AQUI / ruta), check_existing=True)
    if dato:
        i.colorspace_settings.name = "Non-Color"
    return i


def material(n):
    d = MAT[n]
    m = bpy.data.materials.new(n + "_r")
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    vc = nt.nodes.new("ShaderNodeVertexColor")
    mul = nt.nodes.new("ShaderNodeMix")
    mul.data_type, mul.blend_type = "RGBA", "MULTIPLY"
    mul.inputs[0].default_value = 1
    nt.links.new(vc.outputs["Color"], mul.inputs[7])
    if isinstance(d["color"], str):
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = img(d["color"])
        nt.links.new(t.outputs["Color"], mul.inputs[6])
        if d["tipo"] == "recortado":
            gt = nt.nodes.new("ShaderNodeMath")
            gt.operation = "GREATER_THAN"
            gt.inputs[1].default_value = .33
            nt.links.new(t.outputs["Alpha"], gt.inputs[0])
            nt.links.new(gt.outputs[0], b.inputs["Alpha"])
    else:
        mul.inputs[6].default_value = (*d["color"], 1)
    tin = nt.nodes.new("ShaderNodeVectorMath")
    tin.operation = "MULTIPLY"
    tin.inputs[1].default_value = d.get("tinte", (1, 1, 1))
    nt.links.new(mul.outputs[2], tin.inputs[0])
    nt.links.new(tin.outputs[0], b.inputs["Base Color"])
    r = d.get("rugosidad", .8)
    if isinstance(r, str):
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = img(r, True)
        nt.links.new(t.outputs["Color"], b.inputs["Roughness"])
    else:
        b.inputs["Roughness"].default_value = r
    b.inputs["Metallic"].default_value = d.get("metal", 0)
    if "normal" in d:
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = img(d["normal"], True)
        nm = nt.nodes.new("ShaderNodeNormalMap")
        nt.links.new(t.outputs["Color"], nm.inputs["Color"])
        nt.links.new(nm.outputs["Normal"], b.inputs["Normal"])
    return m


mats = {n: material(n) for n in MAT}
inst = json.load(open(AQUI / "instancias.json", encoding="utf-8"))
for n in inst["mallas"]:
    bpy.ops.import_scene.gltf(filepath=str(AQUI / f"{n}.glb"))
for o in sc.objects:
    if o.type == "MESH":
        for slot in o.material_slots:
            slot.material = mats[slot.material.name.split(".")[0]]

w = bpy.data.worlds.new("w")
sc.world = w
w.use_nodes = True
bg = w.node_tree.nodes["Background"]
bg.inputs[0].default_value = (.42, .55, .80, 1)
bg.inputs[1].default_value = .75
sol = bpy.data.lights.new("sol", "SUN")
sol.energy, sol.color, sol.angle = 4.0, (1.0, .93, .82), .01
so = bpy.data.objects.new("sol", sol)
sc.collection.objects.link(so)
az, el = math.radians(243), math.radians(39)
dirv = Vector((math.sin(az) * math.cos(el), math.cos(az) * math.cos(el), math.sin(el)))
so.rotation_euler = dirv.to_track_quat("Z", "Y").to_euler()

cam = bpy.data.cameras.new("c")
co = bpy.data.objects.new("c", cam)
sc.collection.objects.link(co)
sc.camera = co
sc.render.engine = "CYCLES"
sc.cycles.device = "CPU"
sc.cycles.samples = 24
sc.cycles.use_denoising = True
sc.render.resolution_x, sc.render.resolution_y = 960, 540
sc.view_settings.view_transform = "AgX"
for i in range(0, len(ARGS), 8):
    nombre = ARGS[i]
    s, t, h, s2, t2, h2, foc = (float(v) for v in ARGS[i + 1:i + 8])
    p, q = mundo(s, t, h), mundo(s2, t2, h2)
    co.location = p
    co.rotation_euler = (q - p).to_track_quat("-Z", "Y").to_euler()
    cam.lens = foc
    sc.render.filepath = str(RAIZ / "renders" / f"suelo_{nombre}.png")
    bpy.ops.render.render(write_still=True)
