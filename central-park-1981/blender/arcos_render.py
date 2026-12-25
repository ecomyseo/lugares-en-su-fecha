"""Renders de comprobación. blender -b -t 2 -P blender/arcos_render.py -- Nombre:vista[,vista] ...

Vistas: f (de frente, a la altura de los ojos), o (oblicua), d (desde el tablero), i (dentro del paso), c (de cerca), F (frente del otro lado).
Importa los .glb exportados (así se comprueba también la exportación) y monta los materiales de materiales.json.
"""
import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

RAIZ = Path("D:/dev/central-park-1981")
SAL = RAIZ / "salida" / "arcos"
REN = RAIZ / "renders"
ARCOS = {a["nombre"]: a for a in json.loads((RAIZ / "datos" / "arcos.json").read_text(encoding="utf-8"))["arcos"]}
MAT = json.loads((SAL / "materiales.json").read_text())


def material(nombre):
    m = bpy.data.materials.new(nombre + "_r")
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    d = MAT[nombre]
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(str(SAL / d["color"]), check_existing=True)
    if d.get("color_vertice"):
        at = nt.nodes.new("ShaderNodeVertexColor")
        at.layer_name = "Col"
        mx = nt.nodes.new("ShaderNodeMix")
        mx.data_type, mx.blend_type = "RGBA", "MULTIPLY"
        mx.inputs[0].default_value = 1.0
        nt.links.new(tex.outputs[0], mx.inputs[6])
        nt.links.new(at.outputs[0], mx.inputs[7])
        nt.links.new(mx.outputs[2], bsdf.inputs["Base Color"])
    else:
        nt.links.new(tex.outputs[0], bsdf.inputs["Base Color"])
    if d["tipo"] in ("recortado", "hoja"):
        nt.links.new(tex.outputs[1], bsdf.inputs["Alpha"])
    if d.get("normal"):
        nm = nt.nodes.new("ShaderNodeTexImage")
        nm.image = bpy.data.images.load(str(SAL / d["normal"]), check_existing=True)
        nm.image.colorspace_settings.name = "Non-Color"
        n = nt.nodes.new("ShaderNodeNormalMap")
        nt.links.new(nm.outputs[0], n.inputs["Color"])
        nt.links.new(n.outputs[0], bsdf.inputs["Normal"])
    r = d.get("rugosidad", 0.85)
    if isinstance(r, str):
        rt = nt.nodes.new("ShaderNodeTexImage")
        rt.image = bpy.data.images.load(str(SAL / r), check_existing=True)
        rt.image.colorspace_settings.name = "Non-Color"
        nt.links.new(rt.outputs[0], bsdf.inputs["Roughness"])
    else:
        bsdf.inputs["Roughness"].default_value = r
    bsdf.inputs["Metallic"].default_value = d.get("metal", 0.0)
    return m


def liso(nombre, color, rug=0.9):
    m = bpy.data.materials.new(nombre)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rug
    return m


def terreno(n, a):
    Z = np.load(SAL / "terreno" / f"{n}.npy")
    N = Z.shape[0]
    q = [-40 + 80 * i / (N - 1) for i in range(N)]
    P = [(q[j], q[i], float(Z[i, j]) - 0.02) for i in range(N) for j in range(N)]
    F = [(i * N + j, i * N + j + 1, (i + 1) * N + j + 1, (i + 1) * N + j) for i in range(N - 1) for j in range(N - 1)]
    me = bpy.data.meshes.new("suelo")
    me.from_pydata(P, [], F)
    hier = liso("hierba", (0.055, 0.07, 0.022))
    nt = hier.node_tree
    ru = nt.nodes.new("ShaderNodeTexNoise")
    ru.inputs["Scale"].default_value = 2.2
    ru.inputs["Detail"].default_value = 9
    co = nt.nodes.new("ShaderNodeNewGeometry")
    nt.links.new(co.outputs["Position"], ru.inputs["Vector"])
    ra = nt.nodes.new("ShaderNodeValToRGB")
    ra.color_ramp.elements[0].position, ra.color_ramp.elements[0].color = 0.38, (0.035, 0.05, 0.014, 1)
    ra.color_ramp.elements[1].position, ra.color_ramp.elements[1].color = 0.68, (0.17, 0.12, 0.05, 1)
    nt.links.new(ru.outputs[0], ra.inputs[0])
    nt.links.new(ra.outputs[0], nt.nodes["Principled BSDF"].inputs["Base Color"])
    me.materials.append(hier)
    cam_m = liso("camino", (0.13, 0.125, 0.115))
    me.materials.append(cam_m)
    u, v = a["u"], a["v"]
    for p in me.polygons:
        p.use_smooth = True
        c = p.center
        s = c.x * u[0] + c.y * u[1]
        t = c.x * v[0] + c.y * v[1]
        ancho = min(a["luz"] / 2 - 0.3, 2.6)
        if n not in ("Gapstow", "Oak", "Balcony") and abs(s) < ancho and abs(t) < a["ancho"] / 2 + 18:
            p.material_index = 1
    o = bpy.data.objects.new("suelo", me)
    bpy.context.scene.collection.objects.link(o)
    if n in ("Gapstow", "Oak", "Balcony"):
        bpy.ops.mesh.primitive_plane_add(size=80, location=(0, 0, 0.0))
        w = bpy.context.object
        w.data.materials.append(liso("agua", (0.012, 0.016, 0.008), 0.06))
        nt = w.data.materials[0].node_tree
        ru = nt.nodes.new("ShaderNodeTexNoise")
        ru.inputs["Scale"].default_value = 0.6
        bu = nt.nodes.new("ShaderNodeBump")
        bu.inputs["Strength"].default_value = 0.08
        co = nt.nodes.new("ShaderNodeNewGeometry")
        nt.links.new(co.outputs["Position"], ru.inputs["Vector"])
        nt.links.new(ru.outputs[0], bu.inputs["Height"])
        nt.links.new(bu.outputs[0], nt.nodes["Principled BSDF"].inputs["Normal"])


def vista(a, v):
    u, w = Vector((a["u"][0], a["u"][1], 0)), Vector((a["v"][0], a["v"][1], 0))
    P = lambda s, t, z: u * s + w * t + Vector((0, 0, z))
    W, luz, L = a["ancho"] / 2, a["luz"] / 2, a["largo"]
    H = a["cota_arriba"] - a["cota_abajo"]
    # el frente que mira al sol (suroeste) es el que se enseña
    lado = 1 if w.dot(Vector((-0.55, -0.83, 0))) > 0 else -1
    dist = max(11.0, min(22.0, max(luz * 2.6, L * 0.62)))
    if v == "f":
        return P(1.0, lado * (W + dist), 1.75), P(0, lado * W, H * 0.52), 30
    if v == "F":
        return P(-1.0, -lado * (W + dist), 1.75), P(0, -lado * W, H * 0.52), 30
    if v == "o":
        return P(dist * 0.62, lado * (W + dist * 0.72), 2.3), P(0, lado * W, H * 0.45), 32
    if v == "c":
        return P(luz + 2.4, lado * (W + 3.6), 1.65), P(luz * 0.6, lado * W, H * 0.55), 28
    if v == "i":
        return P(luz * 0.35, lado * (W + 1.5), 1.65), P(-luz * 0.25, lado * (W - 7), 1.55), 24
    if v == "d":
        return P(-L * 0.36, -W * 0.15, H + 1.65), P(L * 0.12, lado * W, H + 0.45), 28
    raise ValueError(v)


def principal():
    REN.mkdir(exist_ok=True)
    mats = {}
    for arg in sys.argv[sys.argv.index("--") + 1:]:
        n, vs = arg.split(":")
        a = ARCOS[n]
        bpy.ops.wm.read_factory_settings(use_empty=True)
        mats = {}
        sc = bpy.context.scene
        for f in (f"arco_{n}.glb", f"arco_{n}_pintadas.glb", f"arco_{n}_hiedra.glb"):
            if (SAL / f).exists():
                bpy.ops.import_scene.gltf(filepath=str(SAL / f))
        for o in [o for o in sc.objects if o.type == "MESH"]:
            for i, s in enumerate(o.material_slots):
                base = s.material.name.split(".")[0]
                if base not in mats:
                    mats[base] = material(base)
                s.material = mats[base]
            if o.data.color_attributes:
                o.data.color_attributes[0].name = "Col"
        terreno(n, a)
        sol = bpy.data.objects.new("sol", bpy.data.lights.new("sol", "SUN"))
        sol.data.energy, sol.data.color, sol.data.angle = 3.6, (1.0, 0.88, 0.72), math.radians(0.6)
        sc.collection.objects.link(sol)
        d = Vector((-0.52, -0.70, 0.49)).normalized()      # 24 de octubre, 15:15
        sol.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
        wd = bpy.data.worlds.new("cielo")
        sc.world = wd
        wd.use_nodes = True
        bg = wd.node_tree.nodes["Background"]
        bg.inputs[0].default_value = (0.42, 0.55, 0.78, 1)
        bg.inputs[1].default_value = 0.85
        cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
        sc.collection.objects.link(cam)
        sc.camera = cam
        sc.render.engine = "CYCLES"
        sc.cycles.device = "CPU"
        sc.cycles.samples = 14
        sc.cycles.use_denoising = True
        sc.cycles.max_bounces = 4
        sc.render.threads_mode, sc.render.threads = "FIXED", 2
        sc.render.resolution_x, sc.render.resolution_y = 960, 630
        sc.render.image_settings.file_format = "JPEG"
        sc.render.image_settings.quality = 90
        sc.view_settings.view_transform = "AgX"
        sc.view_settings.look = "AgX - Medium High Contrast"
        sc.view_settings.exposure = 0.55
        Zt = np.load(SAL / "terreno" / f"{n}.npy")
        for v in vs.split(","):
            pos, mira, lente = vista(a, v)
            i = min(160, max(0, int(round((pos.y + 40) * 2))))
            j = min(160, max(0, int(round((pos.x + 40) * 2))))
            pos.z = max(pos.z, float(Zt[i, j]) + 1.65)
            cam.location = pos
            cam.data.lens = lente
            cam.rotation_euler = (pos - mira).to_track_quat("Z", "Y").to_euler()
            sc.render.filepath = str(REN / f"arcos_{n}_{v}.jpg")
            bpy.ops.render.render(write_still=True)
            print("RENDER", sc.render.filepath, flush=True)


principal()
