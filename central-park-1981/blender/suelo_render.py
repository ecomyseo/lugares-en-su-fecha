"""Renders de comprobación del suelo con las mallas exportadas (LOD0) y las instancias cercanas.
    blender.exe -b -t 2 -P blender/suelo_render.py -- nombre:x,y,rumbo[,alto,cabeceo,lente] ...
rumbo en grados desde el norte en horario; alto sobre el suelo (1,65); cabeceo en grados (negativo mira abajo)."""
import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, "D:/dev/central-park-1981/tools")
SAL = Path("D:/dev/central-park-1981/salida/suelo")
REN = Path("D:/dev/central-park-1981/renders")
inst = json.loads((SAL / "instancias.json").read_text(encoding="utf-8"))
MATS = json.loads((SAL / "materiales.json").read_text(encoding="utf-8"))
D = np.load(SAL / "altura.npz")
S = D["S"]
TIPO = D["tipo"]
G = math.radians(28.9)


def altura(x, y):
    a, b = x * math.sin(G) + y * math.cos(G), x * math.cos(G) - y * math.sin(G)
    z = S[int((1180 - a) / 0.5), int((b + 520) / 0.5)]
    return float(z) + (0.0 if TIPO[int((1180 - a) / 0.25), int((b + 520) / 0.25)] in (0, 1, 8) else 0.15)


def hazmat(nombre):
    d = MATS[nombre]
    m = bpy.data.materials.new(nombre + "_r")
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    if d["tipo"] == "agua":
        b.inputs["Base Color"].default_value = (0.022, 0.030, 0.018, 1)
        b.inputs["Roughness"].default_value = 0.06
        n = nt.nodes.new("ShaderNodeTexNoise")
        n.inputs["Scale"].default_value = 0.9
        geo_ = nt.nodes.new("ShaderNodeNewGeometry")
        nt.links.new(geo_.outputs["Position"], n.inputs["Vector"])
        bu = nt.nodes.new("ShaderNodeBump")
        bu.inputs["Distance"].default_value = 0.04
        bu.inputs["Strength"].default_value = 0.35
        nt.links.new(n.outputs["Fac"], bu.inputs["Height"])
        nt.links.new(bu.outputs["Normal"], b.inputs["Normal"])
        return m
    uv = nt.nodes.new("ShaderNodeUVMap")

    def tex(ruta, escala=1.0, dato=False):
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = bpy.data.images.load(str(SAL / ruta), check_existing=True)
        if dato:
            t.image.colorspace_settings.name = "Non-Color"
        mp = nt.nodes.new("ShaderNodeMapping")
        mp.inputs["Scale"].default_value = (escala, escala, 1)
        if escala != 1.0 and escala < 1:
            mp.inputs["Rotation"].default_value = (0, 0, 0.63)
        nt.links.new(uv.outputs["UV"], mp.inputs["Vector"])
        nt.links.new(mp.outputs["Vector"], t.inputs["Vector"])
        return t.outputs["Color"]

    def mezcla(f, a, c, modo="MIX"):
        n = nt.nodes.new("ShaderNodeMix")
        n.data_type, n.blend_type = "RGBA", modo
        if isinstance(f, float):
            n.inputs[0].default_value = f
        else:
            nt.links.new(f, n.inputs[0])
        nt.links.new(a, n.inputs[6])
        nt.links.new(c, n.inputs[7])
        return n.outputs[2]

    color = tex(d["color"])
    nor = tex(d["normal"], 1.0, True)
    if d["tipo"] == "suelo":
        ruido = nt.nodes.new("ShaderNodeTexNoise")
        ruido.inputs["Scale"].default_value = 0.23
        ruido.inputs["Detail"].default_value = 7
        ruido.inputs["Roughness"].default_value = 0.68
        geo_ = nt.nodes.new("ShaderNodeNewGeometry")
        nt.links.new(geo_.outputs["Position"], ruido.inputs["Vector"])
        rango = nt.nodes.new("ShaderNodeMapRange")
        corte = 0.5 + (0.5 - d["me"]) * 0.28
        rango.inputs["From Min"].default_value = corte - 0.04
        rango.inputs["From Max"].default_value = corte + 0.06
        nt.links.new(ruido.outputs["Fac"], rango.inputs["Value"])
        color = mezcla(rango.outputs[0], color, tex(f"tex/{d['b']}.png", 0.83))
    vc = nt.nodes.new("ShaderNodeVertexColor")
    vc.layer_name = "Color"
    color = mezcla(1.0, color, vc.outputs["Color"], "MULTIPLY")
    nt.links.new(color, b.inputs["Base Color"])
    nm = nt.nodes.new("ShaderNodeNormalMap")
    nm.inputs["Strength"].default_value = 1.0
    nt.links.new(nor, nm.inputs["Color"])
    nt.links.new(nm.outputs["Normal"], b.inputs["Normal"])
    r = d.get("rugosidad", 0.9)
    if isinstance(r, str):
        nt.links.new(tex(r, 1.0, True), b.inputs["Roughness"])
    else:
        b.inputs["Roughness"].default_value = r
    b.inputs["Specular IOR Level"].default_value = 0.25
    return m


bpy.ops.wm.read_factory_settings(use_empty=True)
esc = bpy.context.scene
vistas = []
for a in sys.argv[sys.argv.index("--") + 1:]:
    n, v = a.split(":")
    v = [float(q) for q in v.split(",")]
    v += [1.65, -6.0, 24.0][len(v) - 3:]
    vistas.append((n, v))
cargadas, hechos = {}, {}


def cargar(nombre):
    if nombre not in cargadas:
        antes = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=str(SAL / f"{nombre}.glb"))
        ob = [o for o in bpy.data.objects if o not in antes and o.type == "MESH"][0]
        for k, s in enumerate(ob.material_slots):
            ran = s.material.name.split(".")[0]
            if ran not in hechos:
                hechos[ran] = hazmat(ran)
            ob.data.materials[k] = hechos[ran]
        me = ob.data
        if me.color_attributes and me.color_attributes[0].name != "Color":
            me.color_attributes[0].name = "Color"
        bpy.data.objects.remove(ob)
        cargadas[nombre] = me
    return cargadas[nombre]


puestos = set()
for _, v in vistas:
    px, py = v[0], v[1]
    for nombre, sitios in inst["instancias"].items():
        for k, (x, y, z, g, e) in enumerate(sitios):
            d = math.hypot(x - px, y - py)
            muro = nombre.startswith(("suelo_muro", "suelo_bloque"))
            if nombre.startswith("suelo_agua"):
                cerca = True
            else:
                cerca = d < (160 if muro else 480 if nombre.startswith(("suelo_marcas", "suelo_escaleras")) else 520)
            if not cerca or (nombre, k) in puestos:
                continue
            puestos.add((nombre, k))
            ob = bpy.data.objects.new(nombre, cargar(nombre))
            ob.location, ob.rotation_euler, ob.scale = (x, y, z), (0, 0, math.radians(g)), (e, e, e)
            esc.collection.objects.link(ob)

sol = bpy.data.objects.new("sol", bpy.data.lights.new("sol", "SUN"))
sol.data.energy, sol.data.color, sol.data.angle = 4.2, (1.0, 0.9, 0.76), math.radians(0.53)
az, el = math.radians(222), math.radians(30)                # 24 de octubre, 15:15: sol bajo del suroeste
dir_sol = Vector((math.sin(az) * math.cos(el), math.cos(az) * math.cos(el), math.sin(el)))
sol.rotation_euler = dir_sol.to_track_quat("Z", "Y").to_euler()
esc.collection.objects.link(sol)
mundo = bpy.data.worlds.new("cielo")
mundo.use_nodes = True
fondo = mundo.node_tree.nodes["Background"]
fondo.inputs["Color"].default_value = (0.42, 0.56, 0.80, 1)
fondo.inputs["Strength"].default_value = 0.75
esc.world = mundo
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
esc.collection.objects.link(cam)
esc.camera = cam
esc.render.engine = "CYCLES"
esc.cycles.samples = 24
esc.cycles.use_denoising = True
esc.cycles.max_bounces = 4
esc.render.resolution_x, esc.render.resolution_y = 960, 540
esc.view_settings.view_transform = "AgX"
esc.view_settings.look = "AgX - Medium High Contrast"
esc.render.image_settings.file_format = "JPEG"
esc.render.image_settings.quality = 92
for nombre, (x, y, rumbo, alto, cab, lente) in vistas:
    cam.location = (x, y, altura(x, y) + alto)
    cam.rotation_euler = (math.radians(90 + cab), 0, -math.radians(rumbo))
    cam.data.lens = lente
    cam.data.clip_end = 4000
    esc.render.filepath = str(REN / f"suelo_{nombre}.jpg")
    bpy.ops.render.render(write_still=True)
    print("render", nombre, flush=True)
