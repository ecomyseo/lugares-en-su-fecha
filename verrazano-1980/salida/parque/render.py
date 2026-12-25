"""blender -b -P render.py -- fila [nombres...] | escena [vistas...] : renders de comprobación de Arboleda y Parque.

"fila": los modelos de árbol puestos en hilera. "escena": el parque con suelo (de salida/suelo/altura.npz), monumentos,
mobiliario y árboles en sus instancias; vistas: ojos, canon, obelisco, mastil, roca, cenital, shore, lejos.
Salida en ../../renders/arboleda_*.png. Sol de las 15:00 EST del 27-10-1980 (azimut 222, altura 25).
"""
import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

AQUI = Path(__file__).parent
SAL = AQUI.parent
RENDERS = SAL.parent / "renders"
ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else ["escena"]
MODO, NOMBRES = ARGS[0], ARGS[1:]
MATS = {}


def material(n, d, carpeta):
    if n in MATS:
        return MATS[n]
    m = bpy.data.materials.new("R_" + n)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    rug = d.get("rugosidad", .8)
    if isinstance(rug, str):
        tr = nt.nodes.new("ShaderNodeTexImage")
        tr.image = bpy.data.images.load(str(carpeta / rug), check_existing=True)
        tr.image.colorspace_settings.name = "Non-Color"
        nt.links.new(tr.outputs["Color"], b.inputs["Roughness"])
    else:
        b.inputs["Roughness"].default_value = rug
    b.inputs["Metallic"].default_value = d.get("metal", 0)
    col = d.get("color", [.3, .3, .3])
    if d.get("tipo") == "suelo":
        # aproximación del material de suelo del motor: la primera capa de foto en coordenadas del mundo
        ge = nt.nodes.new("ShaderNodeNewGeometry")
        mp = nt.nodes.new("ShaderNodeVectorMath")
        mp.operation = "SCALE"
        mp.inputs["Scale"].default_value = 1 / d.get("ea", 2.0)
        nt.links.new(ge.outputs["Position"], mp.inputs[0])
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = bpy.data.images.load(str(carpeta / "tex" / (d["a"] + ".png")), check_existing=True)
        nt.links.new(mp.outputs["Vector"], t.inputs["Vector"])
        nt.links.new(t.outputs["Color"], b.inputs["Base Color"])
        b.inputs["Roughness"].default_value = .92
        MATS[n] = m
        return m
    if isinstance(col, str):
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = bpy.data.images.load(str(carpeta / col), check_existing=True)
        nt.links.new(t.outputs["Color"], b.inputs["Base Color"])
        if d.get("color_vertice"):
            vc = nt.nodes.new("ShaderNodeVertexColor")
            mu = nt.nodes.new("ShaderNodeVectorMath")
            mu.operation = "MULTIPLY"
            nt.links.new(t.outputs["Color"], mu.inputs[0])
            nt.links.new(vc.outputs["Color"], mu.inputs[1])
            nt.links.new(mu.outputs["Vector"], b.inputs["Base Color"])
        if d["tipo"] in ("hoja", "recortado"):
            cl = nt.nodes.new("ShaderNodeMath")
            cl.operation = "GREATER_THAN"
            cl.inputs[1].default_value = 0.4
            nt.links.new(t.outputs["Alpha"], cl.inputs[0])
            nt.links.new(cl.outputs[0], b.inputs["Alpha"])
        if d["tipo"] == "hoja":
            # translucidez de la hoja, como el sombreado de follaje del motor
            tr = nt.nodes.new("ShaderNodeBsdfTranslucent")
            nt.links.new(t.outputs["Color"], tr.inputs["Color"])
            mix = nt.nodes.new("ShaderNodeMixShader")
            fac = nt.nodes.new("ShaderNodeMath")
            fac.operation = "MULTIPLY"
            fac.inputs[1].default_value = 0.35
            nt.links.new(cl.outputs[0], fac.inputs[0])
            tp = nt.nodes.new("ShaderNodeBsdfTransparent")
            m2 = nt.nodes.new("ShaderNodeMixShader")
            nt.links.new(fac.outputs[0], mix.inputs["Fac"])
            nt.links.new(b.outputs["BSDF"], mix.inputs[1])
            nt.links.new(tr.outputs["BSDF"], mix.inputs[2])
            b.inputs["Alpha"].default_value = 1
            for l in list(b.inputs["Alpha"].links):
                nt.links.remove(l)
            nt.links.new(cl.outputs[0], m2.inputs["Fac"])
            nt.links.new(tp.outputs["BSDF"], m2.inputs[1])
            nt.links.new(mix.outputs["Shader"], m2.inputs[2])
            nt.links.new(m2.outputs["Shader"], nt.nodes["Material Output"].inputs["Surface"])
    else:
        b.inputs["Base Color"].default_value = (*col, 1)
    if isinstance(d.get("normal"), str):
        tn = nt.nodes.new("ShaderNodeTexImage")
        tn.image = bpy.data.images.load(str(carpeta / d["normal"]), check_existing=True)
        tn.image.colorspace_settings.name = "Non-Color"
        nm = nt.nodes.new("ShaderNodeNormalMap")
        nt.links.new(tn.outputs["Color"], nm.inputs["Color"])
        nt.links.new(nm.outputs["Normal"], b.inputs["Normal"])
    MATS[n] = m
    return m


def cargar(pieza, fichero):
    carpeta = SAL / pieza
    mj = json.loads((carpeta / "materiales.json").read_text())
    antes = set(bpy.data.objects)
    if not (carpeta / f"{fichero}.glb").exists():
        fichero = fichero.replace("_lod1", "")
    bpy.ops.import_scene.gltf(filepath=str(carpeta / f"{fichero}.glb"))
    nuevos = [o for o in set(bpy.data.objects) - antes]
    o = next(o for o in nuevos if o.type == "MESH")
    for s in o.material_slots:
        n = s.material.name.split(".")[0]
        s.material = material(n, mj[n], carpeta)
    me = o.data
    for x in nuevos:
        bpy.data.objects.remove(x)
    return me


def poner(me, x, y, z, giro=0.0, escala=1.0):
    o = bpy.data.objects.new("i", me)
    o.location, o.rotation_euler, o.scale = (x, y, z), (0, 0, math.radians(giro)), (escala,) * 3
    bpy.context.scene.collection.objects.link(o)
    return o


def liso(nombre, verts, caras, col, rug=.9):
    me = bpy.data.meshes.new(nombre)
    me.from_pydata(verts, [], caras)
    me.materials.append(material(nombre, {"color": col, "rugosidad": rug, "tipo": "opaco"}, SAL))
    o = bpy.data.objects.new(nombre, me)
    bpy.context.scene.collection.objects.link(o)


def suelo(cx, cy, medio, paso):
    """Las teselas reales de salida/suelo cuyo centro cae cerca."""
    inst = json.loads((SAL / "suelo/instancias.json").read_text())["instancias"]
    for n, lst in inst.items():
        for x, y, z, g, e in lst:
            d = math.hypot(x - cx, y - cy)
            fijo = n.startswith("suelo_") or n.startswith("detalle_")
            if (fijo and d < medio + 90) or (not fijo and d < medio):
                fich = n + "_lod1" if d > 180 and (SAL / "suelo" / f"{n}_lod1.glb").exists() else n
                poner(cargar("suelo", fich), x, y, z, g, e)


def luz(muestras, res):
    s = bpy.context.scene
    s.render.engine = "CYCLES"
    s.cycles.samples = muestras
    s.cycles.max_bounces = 4
    s.cycles.transparent_max_bounces = 32
    s.cycles.use_denoising = True
    s.render.resolution_x, s.render.resolution_y = res
    s.view_settings.view_transform = "AgX"
    s.view_settings.look = "AgX - Medium High Contrast"
    s.world = bpy.data.worlds.new("w")
    s.world.use_nodes = True
    f = s.world.node_tree.nodes["Background"]
    f.inputs["Color"].default_value = (.32, .50, .78, 1)
    f.inputs["Strength"].default_value = 0.9
    sol = bpy.data.objects.new("sol", bpy.data.lights.new("sol", "SUN"))
    sol.data.energy = 5.5
    sol.data.color = (1.0, .80, .60)
    sol.data.angle = math.radians(.5)
    az, al = math.radians(222), math.radians(25)
    d = Vector((math.sin(az) * math.cos(al), math.cos(az) * math.cos(al), math.sin(al)))
    sol.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
    s.collection.objects.link(sol)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    s.collection.objects.link(cam)
    s.camera = cam
    return cam


def foto(cam, pos, mira, fov, fichero):
    cam.location = pos
    cam.rotation_euler = (Vector(mira) - Vector(pos)).to_track_quat("-Z", "Y").to_euler()
    cam.data.angle = math.radians(fov)
    cam.data.clip_end = 5000
    bpy.context.scene.render.filepath = str(RENDERS / fichero)
    bpy.ops.render.render(write_still=True)


def fila():
    meta = json.loads((SAL / "arboles/_trabajo/meta.json").read_text())
    nombres = NOMBRES or list(meta)
    suf = "_lod2" if "lod2" in nombres else "_lod1" if "lod1" in nombres else ""
    nombres = [n for n in nombres if not n.startswith("lod")] or list(meta)
    x = 0.0
    filas = [nombres[:7], nombres[7:]]
    cam = luz(24, (1600, 620))
    for k, fl in enumerate(f for f in filas if f):
        x = 0.0
        objs = []
        for n in fl:
            r = max(meta[n]["radio"], 1.2)
            x += r * .95
            objs.append(poner(cargar("arboles", n + suf), x, 0, 0))
            x += r * .95
        objs_antes = set(bpy.data.objects)
        liso("cesped", [(-20, -40, 0), (x + 20, -40, 0), (x + 20, 40, 0), (-20, 40, 0)], [(0, 1, 2, 3)], (.09, .11, .04))
        dist = x * .80
        foto(cam, (x / 2, -dist, 4.0), (x / 2, 0, 8.0 if k == 0 else 7.0), 66, f"arboleda_fila{k}{suf}.png")
        for o in objs + [o for o in set(bpy.data.objects) - objs_antes if o.name.startswith("cesped")]:
            bpy.data.objects.remove(o)


def escena():
    vistas = NOMBRES or ["ojos", "canon", "obelisco", "mastil", "cenital"]
    C = {"ojos": ((46, 8), (-8, 48, 6.5), 75, 1.65), "canon": ((-40.5, 75.8), (-43.2, 69.4, 1.0), 72, 1.65),
         "obelisco": ((-3, 27), (-16.5, 52, 7.5), 72, 1.65), "mastil": ((14, 26), (1, 42, 6), 70, 1.65),
         "roca": ((-1.0, 68.5), (-6, 71.6, .9), 60, 1.6), "banco": ((30, -5), (10, 10, 1.0), 70, 1.65),
         "solar": ((-52, 108), (-95, 165, 1.5), 75, 1.65), "senda": ((12, 62), (-20, 48, 1.0), 72, 1.65),
         "shore": ((-226, 130), (-255, 170, 1.0), 75, 1.7), "beisbol": ((475, -385), (500, -415, 1.5), 75, 1.7)}
    radio = 190 if "shore" not in vistas else 330
    centro = (0, 40) if "shore" not in vistas else (-200, 100)
    if vistas == ["solar"]:
        centro = (-80, 140)
    suelo(centro[0], centro[1], radio, .5 if radio < 200 else 1.0)
    cache = {}
    for pieza in ("parque", "arboles"):
        inst = json.loads((SAL / pieza / "instancias.json").read_text())["instancias"]
        for n, lst in inst.items():
            for x, y, z, g, e in lst:
                dist = math.hypot(x - centro[0], y - centro[1])
                if dist > radio:
                    continue
                if n.startswith(("hierba", "hojarasca")):
                    if min(math.hypot(x - C[v][0][0], y - C[v][0][1]) for v in vistas if v in C) > 45:
                        continue
                if n.startswith(("verja", "cerca", "hierba", "hojarasca")) or pieza == "parque":
                    fich = n
                else:
                    cerca = 75 if "cenital" not in vistas or len(vistas) > 1 else 0
                    cerca_vista = min(math.hypot(x - px, y - py) for px, py in [(25, 30), (-30, 55), (0, 25)])
                    fich = n if cerca_vista < 38 else n + "_lod1"
                if (pieza, fich) not in cache:
                    cache[pieza, fich] = cargar(pieza, fich)
                o = poner(cache[pieza, fich], x, y, z, g, e)
                if n.startswith(("hierba", "hojarasca")):
                    o.visible_shadow = False                      # como en el motor: "sombra": false
    cam = luz(16, (1280, 720))
    with np.load(SAL / "suelo/altura.npz") as f:
        z, x0, y1, p = f["z"], float(f["x0"]), float(f["y1"]), float(f["paso"])
    h = lambda x, y: float(z[int((y1 - y) / p), int((x - x0) / p)])
    for v in vistas:
        if v == "cenital":
            cam.data.type = "PERSP"
            bpy.context.scene.render.resolution_x, bpy.context.scene.render.resolution_y = 1400, 1310
            foto(cam, (-10, 24.9, 330), (-10, 25, 0), 29, "arboleda_cenital.png")
            bpy.context.scene.render.resolution_x, bpy.context.scene.render.resolution_y = 1600, 900
            continue
        (px, py), (mx, my, mh), fov, ojo = C[v]
        foto(cam, (px, py, h(px, py) + ojo), (mx, my, h(mx, my) + mh), fov, f"arboleda_{v}.png")


bpy.ops.wm.read_factory_settings(use_empty=True)
fila() if MODO == "fila" else escena()
