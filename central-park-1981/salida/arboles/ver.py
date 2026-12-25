"""blender -b -t 2 -P ver.py -- mall|ramble|lake|modelos salida.jpg [muestras] : renders de comprobación con instancias.json.

Suelo de prueba (terreno o salida/suelo), agua plana, sol del suroeste bajo de las 15:15 del 24 de octubre.
"""
import json
import math
import random
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

AQUI = Path(__file__).parent
sys.path.insert(0, str(AQUI))
sys.path.insert(0, "D:/dev/central-park-1981/tools")
import gen

ARGS = sys.argv[sys.argv.index("--") + 1:]
VISTA, SALIDA = ARGS[0], ARGS[1]
MUESTRAS = int(ARGS[2]) if len(ARGS) > 2 else 20

bpy.ops.wm.read_factory_settings(use_empty=True)
esc = bpy.context.scene
cache = {}


def cargar(nombre):
    if nombre not in cache:
        f = AQUI / f"{nombre}.glb"
        antes = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=str(f))
        o = [x for x in bpy.data.objects if x not in antes and x.type == "MESH"][0]
        me = o.data
        me.transform(o.matrix_world)
        for i, m in enumerate(me.materials):
            me.materials[i] = mats[m.name.split(".")[0]]
        cache[nombre] = me
        bpy.data.objects.remove(o)
    return cache[nombre]


mats = {"arb_corteza": gen.material("m_corteza", "corteza.png", False, "corteza_n.png", "corteza_r.png"),
        "arb_hoja": gen.material("m_hoja", "hojas.png", True, "hojas_n.png"),
        "arb_lejos": gen.material("m_lejos", "lejos.png", True),
        "arb_hoja2": gen.material("m_hoja2", "hojas2.png", True, "hojas2_n.png"),
        "arb_lejos2": gen.material("m_lejos2", "lejos2.png", True),
        "arb_hojarasca": gen.material("m_hojarasca", "hojarasca.png", True, "hojarasca_n.png"),
        "arb_hierba": gen.material("m_hierba", "hierba.png", True)}
# luz que atraviesa la hoja
for n in ("arb_hoja", "arb_hoja2", "arb_hierba", "arb_lejos", "arb_lejos2"):
    nt = mats[n].node_tree
    b = nt.nodes["Principled BSDF"]
    sal = nt.nodes["Material Output"]
    tl = nt.nodes.new("ShaderNodeBsdfTranslucent")
    col = b.inputs["Base Color"].links[0].from_socket
    nt.links.new(col, tl.inputs["Color"])
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    mez = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(b.inputs["Alpha"].links[0].from_socket, mez.inputs["Fac"])
    nt.links.new(tr.outputs[0], mez.inputs[1])
    mez2 = nt.nodes.new("ShaderNodeMixShader")
    mez2.inputs["Fac"].default_value = .45
    nt.links.new(b.outputs[0], mez2.inputs[1])
    nt.links.new(tl.outputs[0], mez2.inputs[2])
    b_alpha = b.inputs["Alpha"].links[0]
    nt.links.remove(b_alpha)
    nt.links.new(mez2.outputs[0], mez.inputs[2])
    nt.links.new(mez.outputs[0], sal.inputs["Surface"])


def poner(me, x, y, z, giro, e):
    o = bpy.data.objects.new("i", me)
    o.location = (x, y, z)
    o.rotation_euler = (0, 0, math.radians(giro))
    o.scale = (e, e, e)
    esc.collection.objects.link(o)


def plano_color(nombre, rgb, rug=.9):
    m = bpy.data.materials.new(nombre)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*rgb, 1)
    b.inputs["Roughness"].default_value = rug
    return m


if VISTA == "modelos":
    nombres = ARGS[3].split(",")
    x = 0.0
    ALT = []
    meta = json.loads((AQUI / "_trabajo/meta.json").read_text())
    for n in nombres:
        x += meta[n]["radio"]
        poner(cargar(n), x, 0, 0, 0, 1)
        x += meta[n]["radio"] + .5
        ALT.append(meta[n]["alto"])
    bpy.ops.mesh.primitive_plane_add(size=600)
    bpy.context.object.data.materials.append(plano_color("s", (.16, .12, .07)))
    ancho = max(x, max(ALT) * 1.7)
    cam_pos, mira, lente = Vector((x / 2, -ancho * 1.25, max(ALT) * .42)), Vector((x / 2, 0, max(ALT) * .48)), 45
else:
    S = np.load(AQUI / "_trabajo" / f"suelo_{VISTA}.npz")
    ojo, mira_xy, hm, lente, zo = S["ojo"], S["mira"], float(S["hm"]), float(S["lente"]), float(S["zo"])
    datos = json.loads((AQUI / "instancias.json").read_text())["instancias"]
    cam_pos = Vector((float(ojo[0]), float(ojo[1]), zo + 1.65))
    mira = Vector((float(mira_xy[0]), float(mira_xy[1]), zo + hm))
    dv = np.array((mira.x - cam_pos.x, mira.y - cam_pos.y))
    dv /= np.linalg.norm(dv)
    meta = json.loads((AQUI / "_trabajo/meta.json").read_text())
    for nombre, lista in datos.items():
        plano = nombre.startswith(("hierba", "hojarasca"))
        for x, y, z, g, e in lista:
            rel = np.array((x - cam_pos.x, y - cam_pos.y))
            d = float(np.linalg.norm(rel))
            delante = float(rel @ dv)
            if plano:
                if d > 45 or delante < -3:
                    continue
                poner(cargar(nombre), x, y, z, g, e)
                continue
            r = meta[nombre]["radio"] * e
            if d > 420 or (delante < -r - 12) or (d > 60 and delante < d * .45):
                continue
            tiene = meta[nombre]["lejos"]
            malla = nombre if d < 55 else (nombre + "_lod1" if d < 140 else (nombre + "_lod2" if tiene else None))
            if malla:
                poner(cargar(malla), x, y, z, g, e)
    # suelo de prueba: rejilla fina cerca, con el tipo de suelo
    XX, YY, ZZ, T = S["X"], S["Y"], S["Z"], S["T"]
    xs, ys = XX[0], YY[:, 0]
    colores = {"cesped": (.085, .095, .028), "tierra": (.17, .115, .065), "senda": (.075, .072, .070), "agua": (.02, .025, .018),
               "calzada": (.05, .05, .052), "roca": (.12, .11, .10), "edificio": (.2, .17, .14)}
    lista_m = list(colores)
    n = len(xs)
    verts = [(float(a), float(b), float(c)) for a, b, c in zip(XX.ravel(), YY.ravel(), ZZ.ravel())]
    caras = [(j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i) for j in range(len(ys) - 1) for i in range(n - 1)]
    me = bpy.data.meshes.new("suelo")
    me.from_pydata(verts, [], caras)
    for k in lista_m:
        m = plano_color(k, colores[k], .9 if k != "agua" else .04)
        if k != "agua":
            nt = m.node_tree
            ru = nt.nodes.new("ShaderNodeTexNoise")
            ru.inputs["Scale"].default_value = 2.5
            ru.inputs["Detail"].default_value = 8
            geom = nt.nodes.new("ShaderNodeNewGeometry")
            nt.links.new(geom.outputs["Position"], ru.inputs["Vector"])
            mul = nt.nodes.new("ShaderNodeVectorMath")
            mul.operation = "SCALE"
            mul.inputs[0].default_value = colores[k]
            esc_n = nt.nodes.new("ShaderNodeMapRange")
            esc_n.inputs["From Min"].default_value = .3
            esc_n.inputs["From Max"].default_value = .7
            esc_n.inputs["To Min"].default_value = .55
            esc_n.inputs["To Max"].default_value = 1.5
            nt.links.new(ru.outputs["Fac"], esc_n.inputs["Value"])
            nt.links.new(esc_n.outputs[0], mul.inputs["Scale"])
            nt.links.new(mul.outputs[0], nt.nodes["Principled BSDF"].inputs["Base Color"])
        me.materials.append(m)
    nombres_t = [str(q) for q in S["nombres"]]
    mapa = {"cesped": "cesped", "tierra": "tierra", "senda": "senda", "agua": "agua", "calzada": "calzada", "roca": "roca", "edificio": "edificio",
            "acera_hex": "senda", "adoquin": "senda", "losa": "senda", "pista": "tierra", "herradura": "tierra", "arena": "tierra"}
    idx = []
    for j in range(len(ys) - 1):
        for i in range(n - 1):
            t = int(T[j, i])
            idx.append(lista_m.index(mapa.get(nombres_t[t], "cesped")) if t < len(nombres_t) else 0)
    me.polygons.foreach_set("material_index", idx)
    esc.collection.objects.link(bpy.data.objects.new("suelo", me))
    for ax, ay, az in S["agua"]:
        if math.hypot(ax - cam_pos.x, ay - cam_pos.y) < 420:
            bpy.ops.mesh.primitive_plane_add(size=300, location=(cam_pos.x, cam_pos.y, az))
            bpy.context.object.data.materials.append(plano_color("agua2", (.012, .018, .012), .03))
    bpy.ops.mesh.primitive_plane_add(size=3000, location=(0, 0, zo - 9))
    bpy.context.object.data.materials.append(plano_color("fondo", (.06, .06, .03)))

cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
esc.collection.objects.link(cam)
cam.location = cam_pos
cam.rotation_euler = (mira - cam_pos).to_track_quat("-Z", "Y").to_euler()
cam.data.lens = lente
cam.data.clip_end = 3000
esc.camera = cam
sol = bpy.data.objects.new("sol", bpy.data.lights.new("sol", "SUN"))
sol.data.energy = 4.2
sol.data.color = (1.0, .86, .66)
sol.data.angle = math.radians(.6)
# acimut 222 grados (suroeste), 29 grados de altura
az, el = math.radians(222), math.radians(29)
hacia = Vector((math.sin(az) * math.cos(el), math.cos(az) * math.cos(el), math.sin(el)))
sol.rotation_euler = hacia.to_track_quat("Z", "Y").to_euler()
esc.collection.objects.link(sol)
esc.world = bpy.data.worlds.new("w")
esc.world.use_nodes = True
fondo = esc.world.node_tree.nodes["Background"]
fondo.inputs["Color"].default_value = (.50, .66, .90, 1)
fondo.inputs["Strength"].default_value = 1.8
esc.render.engine = "CYCLES"
esc.cycles.samples = MUESTRAS
esc.cycles.use_denoising = True
esc.cycles.max_bounces = 8
esc.cycles.transparent_max_bounces = 48
esc.render.resolution_x, esc.render.resolution_y = 960, 540 if VISTA != "modelos" else 540
esc.view_settings.view_transform = "AgX"
esc.view_settings.look = "AgX - Medium High Contrast"
esc.view_settings.exposure = 1.7
esc.render.image_settings.file_format = "JPEG"
esc.render.image_settings.quality = 92
esc.render.filepath = SALIDA
bpy.ops.render.render(write_still=True)
