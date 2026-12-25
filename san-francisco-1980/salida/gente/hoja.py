"""blender -b -t 3 --factory-startup -P hoja.py -- salida.jpg malla[,malla...] [--cara] [--nivel 1]
Pinta las figuras en fila, a la altura de los ojos y con sol de tarde, para mirarlas de cerca."""
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

AQUI = Path(__file__).parent
a = sys.argv[sys.argv.index("--") + 1:]
salida, mallas = a[0], a[1].split(",")
cara, nivel = "--cara" in a, int(a[a.index("--nivel") + 1]) if "--nivel" in a else 0
bpy.ops.wm.read_factory_settings(use_empty=True)
esc = bpy.context.scene
FICHAS = json.loads((AQUI / "materiales.json").read_text(encoding="utf-8"))
HECHOS = {}


def material(r):
    if r in HECHOS:
        return HECHOS[r]
    f = FICHAS[r]
    m = HECHOS[r] = bpy.data.materials.new(r)
    m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    b = N["Principled BSDF"]
    ti = N.new("ShaderNodeTexImage")
    ti.image = bpy.data.images.load(str(AQUI / f["color"]))
    vc = N.new("ShaderNodeVertexColor")
    mz = N.new("ShaderNodeMix")
    mz.data_type, mz.blend_type = "RGBA", "MULTIPLY"
    mz.inputs[0].default_value = 1
    L.new(ti.outputs[0], mz.inputs[6])
    L.new(vc.outputs[0], mz.inputs[7])
    L.new(mz.outputs[2], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = f["rugosidad"]
    b.inputs["Specular IOR Level"].default_value = .25
    if f.get("normal"):
        tn = N.new("ShaderNodeTexImage")
        tn.image = bpy.data.images.load(str(AQUI / f["normal"]))
        tn.image.colorspace_settings.name = "Non-Color"
        nm = N.new("ShaderNodeNormalMap")
        nm.inputs["Strength"].default_value = .8
        L.new(tn.outputs[0], nm.inputs["Color"])
        L.new(nm.outputs[0], b.inputs["Normal"])
    if f["tipo"] == "recortado":
        g = N.new("ShaderNodeMath")
        g.operation = "GREATER_THAN"
        g.inputs[1].default_value = .4
        L.new(ti.outputs[1], g.inputs[0])
        L.new(g.outputs[0], b.inputs["Alpha"])
    return m


paso = .45 if cara else .95
for i, n in enumerate(mallas):
    antes = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(AQUI / f"{n}{'' if not nivel else f'_lod{nivel}'}.glb"), merge_vertices=False)
    for o in set(bpy.data.objects) - antes:
        if o.type == "MESH":
            for k, s in enumerate(o.material_slots):
                s.material = material(s.material.name.split(".")[0])
        if o.parent is None:
            o.location.y += (i - (len(mallas) - 1) / 2) * paso
suelo = bpy.data.meshes.new("s")
suelo.from_pydata([(-9, -9, 0), (9, -9, 0), (9, 9, 0), (-9, 9, 0)], [], [(0, 1, 2, 3)])
g = bpy.data.materials.new("g")
g.use_nodes = True
g.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (.22, .21, .2, 1)
suelo.materials.append(g)
esc.collection.objects.link(bpy.data.objects.new("s", suelo))
ancho = paso * len(mallas)
cam = bpy.data.objects.new("c", bpy.data.cameras.new("c"))
if cara:
    cam.location, mira = Vector((1.6, -.35, 1.65)), Vector((0, 0, 1.52))
    cam.data.angle = 2 * math.atan((ancho + .1) / 2 / 1.65)
else:
    d = max(3.0, ancho * 1.15)
    cam.location, mira = Vector((d, -d * .25, 1.6)), Vector((0, 0, .95))
    cam.data.angle = 2 * math.atan((max(ancho, 1.6) + .2) / 2 / d)
cam.rotation_euler = (mira - cam.location).to_track_quat("-Z", "Y").to_euler()
esc.collection.objects.link(cam)
esc.camera = cam
sol = bpy.data.objects.new("sol", bpy.data.lights.new("sol", "SUN"))
sol.rotation_euler = Vector((.65, -.45, .62)).to_track_quat("Z", "Y").to_euler()
sol.data.energy, sol.data.color = 4.0, (1, .945, .86)
esc.collection.objects.link(sol)
w = bpy.data.worlds.new("w")
esc.world = w
w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (.45, .58, .8, 1)
w.node_tree.nodes["Background"].inputs[1].default_value = .7
r = esc.render
r.engine = "CYCLES"
esc.cycles.device = "CPU"
esc.cycles.samples = 16
esc.cycles.use_denoising = True
r.resolution_x = 1600
r.resolution_y = int(1600 * min(1.1, max(.45, 2.0 / max(ancho, 1.6)))) if not cara else int(1600 * max(.3, .5 / (ancho + .1)))
r.image_settings.file_format = "JPEG"
r.image_settings.quality = 92
esc.view_settings.view_transform = "AgX"
esc.view_settings.look = "AgX - Medium High Contrast"
r.filepath = salida
bpy.ops.render.render(write_still=True)
