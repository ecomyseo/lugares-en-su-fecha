"""Comprobación en Cycles por CPU.  blender -b -t 3 -P render.py -- trabajo.json
trabajo.json: {"mallas": [[fichero.glb, [x,y,z], giro_grados]], "vistas": [[salida.png, ojo, mira, fov_grados]], "suelo": z | null, "muestras": 32}
Sol del contrato: azimut 243, altura 39."""
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

AQUI = Path(__file__).resolve().parent
T = json.loads(Path(sys.argv[sys.argv.index("--") + 1]).read_text(encoding="utf-8"))
mats = json.loads((AQUI / "materiales.json").read_text(encoding="utf-8"))
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene


def material(mt, ranura):
    d = mats.get(ranura, {})
    mt.use_nodes = True
    nt = mt.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bs = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bs.outputs[0], out.inputs[0])
    if d.get("tipo") in ("cristal", "vidrio"):
        tr = nt.nodes.new("ShaderNodeBsdfTransparent")
        gl = nt.nodes.new("ShaderNodeBsdfGlossy")
        gl.inputs["Roughness"].default_value = 0.03
        fr = nt.nodes.new("ShaderNodeFresnel")
        mx = nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(fr.outputs[0], mx.inputs[0])
        nt.links.new(tr.outputs[0], mx.inputs[1])
        nt.links.new(gl.outputs[0], mx.inputs[2])
        nt.links.new(mx.outputs[0], out.inputs[0])
        return

    def img(f, color=True):
        n = nt.nodes.new("ShaderNodeTexImage")
        n.image = bpy.data.images.load(str(AQUI / f), check_existing=True)
        if not color:
            n.image.colorspace_settings.name = "Non-Color"
        return n

    base = d.get("color", [0.3, 0.3, 0.3])
    if isinstance(base, str):
        col = img(base).outputs[0]
    else:
        rgb = nt.nodes.new("ShaderNodeRGB")
        rgb.outputs[0].default_value = (*base[:3], 1)
        col = rgb.outputs[0]
    if d.get("color_vertice"):
        va = nt.nodes.new("ShaderNodeVertexColor")
        mu = nt.nodes.new("ShaderNodeVectorMath")
        mu.operation = "MULTIPLY"
        nt.links.new(col, mu.inputs[0])
        nt.links.new(va.outputs[0], mu.inputs[1])
        col = mu.outputs[0]
    nt.links.new(col, bs.inputs["Base Color"])
    r = d.get("rugosidad", 0.8)
    if isinstance(r, str):
        nt.links.new(img(r, False).outputs[0], bs.inputs["Roughness"])
    else:
        bs.inputs["Roughness"].default_value = r
    bs.inputs["Metallic"].default_value = d.get("metal", 0.0)
    if isinstance(d.get("normal"), str):
        nm = nt.nodes.new("ShaderNodeNormalMap")
        nt.links.new(img(d["normal"], False).outputs[0], nm.inputs["Color"])
        nt.links.new(nm.outputs[0], bs.inputs["Normal"])


hechos, cache = set(), {}
for f, pos, giro in T["mallas"]:
    if f not in cache:
        antes = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=f)
        cache[f] = [o for o in set(bpy.data.objects) - antes]
        obs = cache[f]
    else:
        obs = []
        for o in cache[f]:
            c = o.copy()
            sc.collection.objects.link(c)
            obs.append(c)
    for o in obs:
        o.rotation_mode = "XYZ"
        o.location = pos
        o.rotation_euler = (0, 0, math.radians(giro))
for o in sc.objects:
    if o.type == "MESH":
        for mt in o.data.materials:
            base = mt.name.split(".")[0]
            if mt.name not in hechos:
                hechos.add(mt.name)
                material(mt, base)

if T.get("suelo") is not None or T.get("terreno"):
    mt = bpy.data.materials.new("suelo")
    mt.use_nodes = True
    bs = mt.node_tree.nodes["Principled BSDF"]
    bs.inputs["Base Color"].default_value = (0.07, 0.068, 0.065, 1)
    bs.inputs["Roughness"].default_value = 0.85
    if T.get("terreno"):
        v, c = T["terreno"]
    else:
        z = T["suelo"]
        v, c = [[-300, -300, z], [300, -300, z], [300, 300, z], [-300, 300, z]], [[0, 1, 2, 3]]
    me = bpy.data.meshes.new("suelo")
    me.from_pydata(v, [], c)
    me.materials.append(mt)
    sc.collection.objects.link(bpy.data.objects.new("suelo", me))

w = bpy.data.worlds.new("w")
sc.world = w
w.use_nodes = True
bg = w.node_tree.nodes["Background"]
bg.inputs[0].default_value = (0.45, 0.60, 0.85, 1)
bg.inputs[1].default_value = 0.75
sol = bpy.data.objects.new("sol", bpy.data.lights.new("sol", "SUN"))
sol.data.energy = 3.6
sol.data.color = (1.0, 0.93, 0.82)
sol.data.angle = math.radians(0.5)
az, al = math.radians(243), math.radians(39)
sol.rotation_euler = Vector((math.sin(az) * math.cos(al), math.cos(az) * math.cos(al), math.sin(al))).to_track_quat("Z", "Y").to_euler()
sc.collection.objects.link(sol)
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
sc.collection.objects.link(cam)
sc.camera = cam
sc.render.engine = "CYCLES"
sc.cycles.samples = T.get("muestras", 32)
sc.cycles.use_denoising = True
sc.render.resolution_x, sc.render.resolution_y = 960, 540
sc.view_settings.view_transform = "AgX"
for f, ojo, mira, fov in T["vistas"]:
    cam.location = ojo
    cam.rotation_euler = (Vector(mira) - Vector(ojo)).to_track_quat("-Z", "Y").to_euler()
    cam.data.angle = math.radians(fov)
    cam.data.clip_end = 3000
    sc.render.filepath = f
    bpy.ops.render.render(write_still=True)
    print("RENDER", f, flush=True)
