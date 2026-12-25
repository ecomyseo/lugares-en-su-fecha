"""blender -b -P render.py -- salida.png modelo[,modelo...] [vista] [lod] : renders de control en Cycles (CPU).
vista: tres (3/4 delantero), lado, atras."""
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

AQUI = Path(__file__).parent
arg = sys.argv[sys.argv.index("--") + 1:]
salida, nombres = arg[0], arg[1].split(",")
vista = arg[2] if len(arg) > 2 else "tres"
lod = arg[3] if len(arg) > 3 else "0"
MATS = json.loads((AQUI / "materiales.json").read_text(encoding="utf-8"))
COL = [[0.16, 0.09, 0.03], [0.02, 0.05, 0.16], [0.30, 0.02, 0.02], [0.45, 0.33, 0.14], [0.55, 0.55, 0.52],
       [0.04, 0.10, 0.05], [0.10, 0.20, 0.32], [0.22, 0.23, 0.24]]
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene


def material(n, tono):
    d = MATS[n]
    m = bpy.data.materials.new(n)
    m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    b = N["Principled BSDF"]
    if isinstance(d["rugosidad"], str):
        t = N.new("ShaderNodeTexImage")
        t.image = bpy.data.images.load(str(AQUI / d["rugosidad"]), check_existing=True)
        t.image.colorspace_settings.name = "Non-Color"
        L.new(t.outputs["Color"], b.inputs["Roughness"])
    else:
        b.inputs["Roughness"].default_value = d["rugosidad"]
    b.inputs["Metallic"].default_value = d["metal"]
    if isinstance(d["color"], str):
        t = N.new("ShaderNodeTexImage")
        t.image = bpy.data.images.load(str(AQUI / d["color"]), check_existing=True)
        if d.get("tono"):
            mx = N.new("ShaderNodeMix")
            mx.data_type, mx.blend_type = "RGBA", "MULTIPLY"
            mx.inputs[0].default_value = 1
            L.new(t.outputs["Color"], mx.inputs[6])
            mx.inputs[7].default_value = (*tono, 1)
            L.new(mx.outputs[2], b.inputs["Base Color"])
        else:
            L.new(t.outputs["Color"], b.inputs["Base Color"])
    else:
        b.inputs["Base Color"].default_value = (*d["color"], 1)
    if d.get("normal"):
        t = N.new("ShaderNodeTexImage")
        t.image = bpy.data.images.load(str(AQUI / d["normal"]), check_existing=True)
        t.image.colorspace_settings.name = "Non-Color"
        nm = N.new("ShaderNodeNormalMap")
        L.new(t.outputs["Color"], nm.inputs["Color"])
        L.new(nm.outputs["Normal"], b.inputs["Normal"])
    return m


col = 1 if len(nombres) < 4 else (3 if len(nombres) > 6 else 2)
largos = max(14.0 if "autobus" in nombres[0] else 6.4, 6.4)
filas = math.ceil(len(nombres) / col)
for i, n in enumerate(nombres):
    antes = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(AQUI / (n + (f"_lod{lod}" if lod != "0" else "") + ".glb")))
    for o in set(bpy.data.objects) - antes:
        if o.type != "MESH":
            continue
        for s in o.material_slots:
            s.material = material(s.material.name.split(".")[0], COL[i % len(COL)])
        o.location = ((i % col) * largos, -(i // col) * 4.6, 0) if vista != "lado" else ((i % col) * largos, 0, -(i // col) * 2.6)
suelo = bpy.data.materials.new("s")
suelo.use_nodes = True
suelo.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.11, 0.105, 0.10, 1)
if vista != "lado":
    bpy.ops.mesh.primitive_plane_add(size=300, location=(0, 0, 0))
    bpy.context.object.data.materials.append(suelo)
w = bpy.data.worlds.new("w")
sc.world = w
w.use_nodes = True
w.node_tree.nodes["Background"].inputs["Color"].default_value = (0.42, 0.55, 0.75, 1)
w.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.8
sol = bpy.data.lights.new("sol", "SUN")
sol.energy, sol.color, sol.angle = 4.0, (1.0, 0.86, 0.66), 0.01
o = bpy.data.objects.new("sol", sol)
sc.collection.objects.link(o)
o.rotation_euler = (math.radians(62), 0, math.radians(35))
cam = bpy.data.cameras.new("c")
cam.lens = 70
c = bpy.data.objects.new("c", cam)
sc.collection.objects.link(c)
sc.camera = c
cen = Vector(((col - 1) * largos / 2, -(filas - 1) * 2.3, 0.7))
ancho = col * largos
if vista == "lado":
    cam.type, cam.ortho_scale = "ORTHO", ancho * 1.02
    cen = Vector(((col - 1) * largos / 2, 0, 0.8 - (filas - 1) * 1.3))
    d = Vector((0, -1, 0))
    res = (1800, int(1800 * filas * 2.6 / (ancho * 1.02)))
else:
    d = Vector((1, -0.85, 0.42) if vista == "tres" else (-1, -0.8, 0.42)).normalized()
    res = (1800, 1100 if len(nombres) > 3 else 1000)
dist = max(ancho, filas * 5.5) * 1.9 + 3
c.location = cen + d * dist
c.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
sc.render.engine = "CYCLES"
sc.cycles.samples = 24
sc.cycles.use_denoising = True
sc.render.resolution_x, sc.render.resolution_y = res
sc.render.filepath = salida
sc.view_settings.view_transform = "Standard"
bpy.ops.render.render(write_still=True)
