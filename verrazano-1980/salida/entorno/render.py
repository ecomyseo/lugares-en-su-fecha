"""Renders de control con las piezas vecinas: blender -b -t 3 -P render.py -- [vistas ...] [--solo entorno,suelo]
Deja vistas/<nombre>.jpg."""
import json
import math
import struct
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector

AQUI = Path(__file__).resolve().parent
SAL = AQUI.parent
OUT = AQUI / "vistas"
OUT.mkdir(exist_ok=True)
arg = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
piezas = ["entorno", "suelo", "puente", "edificios", "arboles", "parque", "calle", "fondo"]
if "--solo" in arg:
    i = arg.index("--solo")
    piezas = arg[i + 1].split(",")
    del arg[i:i + 2]

#          ojos (x, y, z), punto al que miran, focal
VISTAS = {"no_norte": ((-580, 690, 4.6), (-660, 1200, 5), 24), "no_noroeste": ((-580, 690, 4.6), (-900, 1100, 3), 24),
          "bajo_puente_n": ((-330, 130, 4.6), (-640, 700, 8), 26), "este": ((690, 300, None), (1200, 300, None), 24),
          "norte": ((300, 690, None), (300, 1200, None), 24), "se_este": ((640, -680, 4.6), (1200, -720, 6), 24),
          "se_sureste": ((640, -680, 4.6), (1100, -1050, 4), 24), "tab_norte": ((-645, -384, 78), (-500, 800, 0), 24),
          "tab_noreste": ((-645, -384, 78), (500, 600, 0), 24), "tab_este": ((-645, -384, 78), (700, -450, 0), 24),
          "cenital": ((600, 200, 5200), (600, 201, 0), 40),
          "costura_no": ((-545, 700, 90), (-600, 850, 0), 28), "costura_se": ((680, -690, 80), (860, -790, 0), 28),
          "costura_e": ((650, 100, 90), (850, 100, 10), 24), "costura_n": ((100, 640, 90), (100, 840, 15), 24)}

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
IMG = {}


def imagen(ruta, datos=False):
    if ruta not in IMG:
        IMG[ruta] = bpy.data.images.load(str(ruta))
        if datos:
            IMG[ruta].colorspace_settings.name = "Non-Color"
        if max(IMG[ruta].size) > 1024:
            IMG[ruta].scale(1024, 1024)
    return IMG[ruta]


def material(pieza, nombre, d):
    m = bpy.data.materials.new(f"{pieza}:{nombre}")
    m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    b = N["Principled BSDF"]
    b.inputs["Specular IOR Level"].default_value = 0.2
    r = d.get("rugosidad", 0.85)
    b.inputs["Roughness"].default_value = r if isinstance(r, (int, float)) else 0.8
    tipo = d.get("tipo", "opaco")
    color = None
    f = d.get("color")
    if tipo == "suelo":
        f = f"tex/{d['a']}.png"
    if tipo == "agua":
        b.inputs["Base Color"].default_value = (0.03, 0.06, 0.08, 1)
        b.inputs["Roughness"].default_value = 0.12
    elif tipo == "suelo_detalle":
        b.inputs["Base Color"].default_value = (0.5, 0.5, 0.48, 1)
    elif isinstance(f, str):
        ruta = (SAL / pieza / f).resolve()
        if ruta.exists():
            t = N.new("ShaderNodeTexImage")
            t.image = imagen(ruta)
            color = t.outputs["Color"]
            if tipo in ("recortado", "hoja", "velo"):
                g = N.new("ShaderNodeMath")
                g.operation = "GREATER_THAN"
                g.inputs[1].default_value = 0.35
                L.new(t.outputs["Alpha"], g.inputs[0])
                L.new(g.outputs[0], b.inputs["Alpha"])
        else:
            print("FALTA textura", pieza, nombre, f)
    elif f:
        b.inputs["Base Color"].default_value = (*f[:3], 1)
    pinta = d.get("pinta")
    if d.get("color_vertice") or tipo == "suelo" or pinta:
        v = N.new("ShaderNodeVertexColor")
        mx = N.new("ShaderNodeMix")
        mx.data_type, mx.blend_type = "RGBA", "MULTIPLY"
        mx.inputs[0].default_value = 1
        if color:
            L.new(color, mx.inputs[6])
        else:
            mx.inputs[6].default_value = (*b.inputs["Base Color"].default_value,)
        L.new(v.outputs["Color"], mx.inputs[7])
        color = mx.outputs[2]
        if pinta:
            p = N.new("ShaderNodeMix")
            p.data_type = "RGBA"
            p.inputs[0].default_value = 0.7
            L.new(color, p.inputs[6])
            p.inputs[7].default_value = (0.07, 0.19, 0.09, 1)
            color = p.outputs[2]
    if color:
        L.new(color, b.inputs["Base Color"])
    # bruma
    cam = N.new("ShaderNodeCameraData")
    k = N.new("ShaderNodeMath")
    k.operation = "MULTIPLY"
    k.inputs[1].default_value = -1 / 16000
    L.new(cam.outputs["View Distance"], k.inputs[0])
    e = N.new("ShaderNodeMath")
    e.operation = "EXPONENT"
    L.new(k.outputs[0], e.inputs[0])
    em = N.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (0.42, 0.50, 0.62, 1)
    mix = N.new("ShaderNodeMixShader")
    L.new(e.outputs[0], mix.inputs[0])
    L.new(em.outputs[0], mix.inputs[1])
    L.new(b.outputs[0], mix.inputs[2])
    L.new(mix.outputs[0], N["Material Output"].inputs["Surface"])
    return m


def lee_glb(ruta):
    """Mallas de Blender a partir de un .glb (posición, uv, color y material), sin el importador de glTF."""
    b = ruta.read_bytes()
    n = struct.unpack("<I", b[12:16])[0]
    g, bin_ = json.loads(b[20:20 + n]), memoryview(b)[28 + n:]

    def acc(i):
        a = g["accessors"][i]
        v = g["bufferViews"][a["bufferView"]]
        t = {5121: np.uint8, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}[a["componentType"]]
        k = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}[a["type"]]
        paso = v.get("byteStride", 0) or k * t().itemsize
        ini = v.get("byteOffset", 0) + a.get("byteOffset", 0)
        crudo = np.frombuffer(bin_[ini:ini + paso * (a["count"] - 1) + k * t().itemsize], np.uint8)
        filas = np.lib.stride_tricks.as_strided(crudo, (a["count"], k * t().itemsize), (paso, 1)).copy()
        r = filas.view(t).reshape(a["count"], k)
        return r.astype(np.float32) / np.iinfo(t).max if a.get("normalized") else r

    salida = []
    for nodo in g["nodes"]:
        if "mesh" not in nodo:
            continue
        q = nodo.get("rotation", [0, 0, 0, 1])
        M = Matrix.LocRotScale(Vector(nodo.get("translation", [0, 0, 0])), Quaternion((q[3], q[0], q[1], q[2])), Vector(nodo.get("scale", [1, 1, 1])))
        P, F, UV, COL, MI, mats, base = [], [], [], [], [], [], 0
        for i, p in enumerate(g["meshes"][nodo["mesh"]]["primitives"]):
            v = acc(p["attributes"]["POSITION"])
            v = v @ np.array(M.to_3x3(), np.float32).T + np.array(M.translation, np.float32)
            idx = acc(p["indices"]).ravel().astype(np.int64) if "indices" in p else np.arange(len(v))
            P.append(np.column_stack([v[:, 0], -v[:, 2], v[:, 1]]))
            F.append(idx + base)
            base += len(v)
            uv = acc(p["attributes"]["TEXCOORD_0"])[idx] if "TEXCOORD_0" in p["attributes"] else np.zeros((len(idx), 2), np.float32)
            UV.append(np.column_stack([uv[:, 0], 1 - uv[:, 1]]))
            c = np.ones((len(idx), 4), np.float32)
            if "COLOR_0" in p["attributes"]:
                cc = acc(p["attributes"]["COLOR_0"])
                c[:, :cc.shape[1]] = cc[idx]
            COL.append(c)
            MI.append(np.full(len(idx) // 3, i, np.int32))
            mats.append(g["materials"][p["material"]]["name"])
        P, F = np.concatenate(P), np.concatenate(F)
        me = bpy.data.meshes.new(ruta.stem)
        me.from_pydata(P.tolist(), [], F.reshape(-1, 3).tolist())
        me.uv_layers.new(name="UVMap").data.foreach_set("uv", np.concatenate(UV).ravel().astype(np.float32))
        me.color_attributes.new("Color", "FLOAT_COLOR", "CORNER").data.foreach_set("color", np.concatenate(COL).ravel())
        me.polygons.foreach_set("material_index", np.concatenate(MI))
        for n_ in mats:
            me.materials.append(bpy.data.materials.get(n_) or bpy.data.materials.new(n_))
        salida.append(me)
    return salida


total = 0
for pieza in piezas:
    fi = SAL / pieza / "instancias.json"
    if not fi.exists():
        continue
    inst = json.loads(fi.read_text(encoding="utf-8"))
    mats = json.loads((SAL / pieza / "materiales.json").read_text(encoding="utf-8"))
    hechos = {}
    for malla, lista in inst["instancias"].items():
        g = SAL / pieza / f"{malla}.glb"
        if not lista or not g.exists() or (malla.startswith("fondo_") and "_bk" in malla):
            continue
        for me in lee_glb(g):
            for i, mt in enumerate(me.materials):
                n = mt.name.split(".")[0]
                if (pieza, n) not in hechos:
                    hechos[(pieza, n)] = material(pieza, n, mats.get(n, {"color": [0.5, 0.5, 0.5]}))
                me.materials[i] = hechos[(pieza, n)]
            me.calc_loop_triangles()
            total += len(me.loop_triangles) * len(lista)
            for p in lista:
                x, y, z = p[:3]
                a, s = (p[3], p[4]) if len(p) > 4 else (0, 1)
                if not isinstance(s, (int, float)):
                    s = 1
                o = bpy.data.objects.new(malla, me)
                sc.collection.objects.link(o)
                o.location, o.rotation_euler, o.scale = (x, y, z), (0, 0, math.radians(a)), (s, s, s)
    print("pieza", pieza, "triángulos acumulados", total)

agua = bpy.data.meshes.new("agua")
agua.from_pydata([(-30000, -30000, 0), (30000, -30000, 0), (30000, 30000, 0), (-30000, 30000, 0)], [], [(0, 1, 2, 3)])
agua.materials.append(material("x", "agua", {"tipo": "agua"}))
sc.collection.objects.link(bpy.data.objects.new("agua", agua))

w = bpy.data.worlds.new("w")
sc.world = w
w.use_nodes = True
w.node_tree.nodes["Background"].inputs["Color"].default_value = (0.36, 0.52, 0.80, 1)
w.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.75
sol = bpy.data.lights.new("sol", "SUN")
sol.energy, sol.color, sol.angle = 3.6, (1.0, 0.86, 0.66), math.radians(0.53)
os_ = bpy.data.objects.new("sol", sol)
sc.collection.objects.link(os_)
az, el = math.radians(235.2), math.radians(16.9)
dirv = Vector((math.sin(az) * math.cos(el), math.cos(az) * math.cos(el), math.sin(el)))
os_.rotation_euler = dirv.to_track_quat("Z", "Y").to_euler()

sc.render.engine = "CYCLES"
sc.cycles.samples = 12
sc.cycles.use_denoising = True
sc.cycles.max_bounces = 3
sc.cycles.transparent_max_bounces = 8
sc.render.resolution_x, sc.render.resolution_y = 1200, 675
sc.render.image_settings.file_format = "JPEG"
sc.view_settings.view_transform = "AgX"
cam = bpy.data.cameras.new("c")
cam.clip_end = 60000
oc = bpy.data.objects.new("c", cam)
sc.collection.objects.link(oc)
sc.camera = oc
dg = bpy.context.evaluated_depsgraph_get()


def altura(x, y):
    hit, loc, *_ = sc.ray_cast(dg, (x, y, 200), (0, 0, -1))
    return loc.z if hit else 0.0


for nombre in (arg or list(VISTAS)):
    ojo, mira, focal = VISTAS[nombre]
    if ojo[2] is None:
        z = 1.7 + altura(*ojo[:2])
        ojo, mira = (ojo[0], ojo[1], z), (mira[0], mira[1], z)
    oc.location = ojo
    oc.rotation_euler = (Vector(mira) - Vector(ojo)).to_track_quat("-Z", "Y").to_euler()
    cam.lens = focal
    sc.render.filepath = str(OUT / f"{nombre}.jpg")
    bpy.ops.render.render(write_still=True)
    print("vista", nombre, flush=True)
