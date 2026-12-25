"""Vistas de la escena con Cycles, con las mismas mallas, texturas, cielo y sol que el juego. Sirve para comparar con las fotos reales.

    blender -b -t 5 -P blender/escena.py -- <carpeta> <camara|nombre:x,y,z:mx,my,mz:fov> [...]
        --piezas=puente,suelo,fondo   --coches   --muestras=40   --ancho=1600   --expo=-1.2   --radio=900
"""
import json
import math
import random
import sys
import time
from pathlib import Path

import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector

RAIZ = Path("D:/dev/verrazano-1980")
SAL = RAIZ / "salida"
ARG = sys.argv[sys.argv.index("--") + 1:]
OP = dict(a[2:].split("=", 1) if "=" in a else (a[2:], "1") for a in ARG if a.startswith("--"))
SUELTOS = [a for a in ARG if not a.startswith("--")]
DEST = Path(SUELTOS[0])
DEST.mkdir(parents=True, exist_ok=True)
T0 = time.time()


def decir(*t):
    print(f"ESCENA {time.time() - T0:5.0f}s", *t, flush=True)


bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
IMG = {}


def imagen(ruta, dato=False):
    k = (str(ruta), dato)
    if k not in IMG:
        i = bpy.data.images.load(str(ruta), check_existing=False)
        i.colorspace_settings.name = "Non-Color" if dato else "sRGB"
        IMG[k] = i
    return IMG[k]


def media(img):
    n = len(img.pixels)
    v = np.empty(n, np.float32)
    img.pixels.foreach_get(v)
    return np.maximum(v.reshape(-1, 4)[::37, :3].mean(0), 0.02)


class Nodos:
    def __init__(self, nombre):
        self.m = bpy.data.materials.new(nombre)
        self.m.use_nodes = True
        self.N, self.L = self.m.node_tree.nodes, self.m.node_tree.links
        self.b = self.N["Principled BSDF"]
        self.b.inputs["Specular IOR Level"].default_value = 0.35

    def n(self, tipo, **k):
        x = self.N.new("ShaderNode" + tipo)
        for a, v in k.items():
            setattr(x, a, v)
        return x

    def pos(self, escala, giro=0.0):
        g = self.n("NewGeometry")
        mp = self.n("Mapping")
        mp.inputs["Scale"].default_value = (escala,) * 3
        mp.inputs["Rotation"].default_value = (0, 0, giro)
        self.L.new(g.outputs["Position"], mp.inputs["Vector"])
        return mp.outputs[0]

    def tex(self, ruta, dato=False, coord=None, caja=False):
        t = self.n("TexImage", image=imagen(ruta, dato))
        if caja:
            t.projection, t.projection_blend = "BOX", 0.25
        if coord is not None:
            self.L.new(coord, t.inputs["Vector"])
        return t

    def ruido(self, escala, detalle=3.0, coord=None):
        t = self.n("TexNoise")
        t.inputs["Scale"].default_value = 1.0
        t.inputs["Detail"].default_value = detalle
        self.L.new(self.pos(escala) if coord is None else coord, t.inputs["Vector"])
        return t.outputs["Fac"]

    def rango(self, x, a, b, c, d):
        r = self.n("MapRange")
        for k, v in zip(("From Min", "From Max", "To Min", "To Max"), (a, b, c, d)):
            r.inputs[k].default_value = v
        self.L.new(x, r.inputs["Value"])
        return r.outputs[0]

    def mezcla(self, f, a, b, modo="MIX"):
        x = self.n("Mix", data_type="RGBA", blend_type=modo, clamp_result=False)
        if isinstance(f, (int, float)):
            x.inputs[0].default_value = f
        else:
            self.L.new(f, x.inputs[0])
        for k, v in ((6, a), (7, b)):
            if isinstance(v, tuple):
                x.inputs[k].default_value = (*v[:3], 1)
            else:
                self.L.new(v, x.inputs[k])
        return x.outputs[2]

    def normal(self, *mapas):
        """Suma de mapas de normales: (salida de color, fuerza)."""
        previo = None
        for color, f in mapas:
            x = self.n("NormalMap")
            x.inputs["Strength"].default_value = f
            self.L.new(color, x.inputs["Color"])
            if previo is None:
                previo = x.outputs[0]
            else:
                s = self.n("VectorMath", operation="ADD")
                self.L.new(previo, s.inputs[0])
                self.L.new(x.outputs[0], s.inputs[1])
                n = self.n("VectorMath", operation="NORMALIZE")
                self.L.new(s.outputs[0], n.inputs[0])
                previo = n.outputs[0]
        self.L.new(previo, self.b.inputs["Normal"])


HECHOS = {}


def material(pieza, slot, d):
    if (pieza, slot) in HECHOS:
        return HECHOS[(pieza, slot)]
    q = Nodos(f"{pieza}_{slot}")
    b, L, base = q.b, q.L, SAL / pieza
    tipo = d.get("tipo", "opaco")
    if tipo == "suelo":
        T = base / "tex"
        f = q.rango(q.ruido(0.11, 4), 0.42, 0.60, 0.0, 1.0)
        capas = []
        for letra, escala, giro in (("a", d["ea"], 0.3), ("b", d["eb"], 1.1)):
            p = q.pos(1 / escala, giro)
            capas.append([q.tex(T / f"{d[letra]}.png", False, p).outputs["Color"], q.tex(T / f"{d[letra]}_n.png", True, p).outputs["Color"],
                          q.tex(T / f"{d[letra]}_r.png", True, p).outputs["Color"]])
        color = q.mezcla(f, capas[0][0], capas[1][0])
        macro = q.rango(q.ruido(0.035, 5), 0.3, 0.7, 1 - 0.22 * d.get("macro", 1), 1 + 0.22 * d.get("macro", 1))
        color = q.mezcla(1.0, color, macro, "MULTIPLY")
        L.new(color, b.inputs["Base Color"])
        L.new(q.mezcla(f, capas[0][2], capas[1][2]), b.inputs["Roughness"])
        q.normal((q.mezcla(f, capas[0][1], capas[1][1]), 0.9))
        b.inputs["Specular IOR Level"].default_value = d.get("Brillo", 0.3)
    elif tipo == "suelo_detalle":
        t = q.tex(base / "tex" / "detalle.png")
        v = q.n("VertexColor")
        L.new(q.mezcla(1.0, t.outputs["Color"], v.outputs["Color"], "MULTIPLY"), b.inputs["Base Color"])
        L.new(t.outputs["Alpha"], b.inputs["Alpha"])
        b.inputs["Roughness"].default_value = 0.75
    else:
        c = d.get("color", [0.5, 0.5, 0.5])
        if isinstance(c, str):
            t = q.tex(base / c)
            color = t.outputs["Color"]
            if tipo in ("recortado", "hoja"):
                g = q.n("Math", operation="GREATER_THAN")
                g.inputs[1].default_value = 0.4
                L.new(t.outputs["Alpha"], g.inputs[0])
                L.new(g.outputs[0], b.inputs["Alpha"])
        else:
            rgb = q.n("RGB")
            rgb.outputs[0].default_value = (*c[:3], 1)
            color = rgb.outputs[0]
        normales = []
        if d.get("normal"):
            normales.append((q.tex(base / d["normal"], True).outputs["Color"], 1.0))
        if d.get("detalle"):
            p = q.pos(1 / d.get("detalle_m", 2.0))
            i = q.tex(base / d["detalle"], True, p, True)
            k = 1.0 / float(media(i.image).mean())
            color = q.mezcla(0.75, color, q.mezcla(1.0, i.outputs["Color"], (k, k, k), "MULTIPLY"), "MULTIPLY")
        if d.get("variacion"):
            v = d["variacion"]
            color = q.mezcla(1.0, color, q.rango(q.ruido(0.13, 6), 0.3, 0.7, 1 - 0.35 * v, 1 + 0.35 * v), "MULTIPLY")
        if d.get("tono"):
            o = q.n("ObjectInfo")
            color = q.mezcla(1.0, color, o.outputs["Color"], "MULTIPLY")
        if d.get("color_vertice"):
            v = q.n("VertexColor")
            color = q.mezcla(1.0, color, v.outputs["Color"], "MULTIPLY")
        L.new(color, b.inputs["Base Color"])
        r = d.get("rugosidad", 0.7)
        if isinstance(r, str):
            L.new(q.tex(base / r, True).outputs["Color"], b.inputs["Roughness"])
        else:
            b.inputs["Roughness"].default_value = r
        b.inputs["Metallic"].default_value = d.get("metal", 0.0) if isinstance(d.get("metal", 0.0), (int, float)) else 0.0
        if normales:
            q.normal(*normales)
        if tipo == "hoja":                                             # la hoja deja pasar parte de la luz
            tr, tp = q.n("BsdfTranslucent"), q.n("BsdfTransparent")
            L.new(q.mezcla(1.0, color, (1.5, 1.45, 0.9), "MULTIPLY"), tr.inputs["Color"])
            m1, m2 = q.n("MixShader"), q.n("MixShader")
            m1.inputs[0].default_value = 0.4
            L.new(b.outputs[0], m1.inputs[1])
            L.new(tr.outputs[0], m1.inputs[2])
            L.new(g.outputs[0], m2.inputs[0])
            L.new(tp.outputs[0], m2.inputs[1])
            L.new(m1.outputs[0], m2.inputs[2])
            for x in list(b.inputs["Alpha"].links):
                L.remove(x)
            b.inputs["Alpha"].default_value = 1.0
            L.new(m2.outputs[0], q.N["Material Output"].inputs["Surface"])
        if tipo == "emisivo":
            L.new(color, b.inputs["Emission Color"])
            b.inputs["Emission Strength"].default_value = 3.0
    HECHOS[(pieza, slot)] = q.m
    return q.m


def agua():
    q = Nodos("agua")
    q.b.inputs["Base Color"].default_value = (0.020, 0.034, 0.033, 1)
    q.b.inputs["Roughness"].default_value = 0.14
    q.b.inputs["IOR"].default_value = 1.333
    q.b.inputs["Specular IOR Level"].default_value = 0.5
    previo = None
    for escala, alto, giro, estira in ((0.045, 1.30, 0.5, 2.4), (0.19, 0.62, 0.9, 2.0), (0.75, 0.17, 0.2, 1.6), (3.1, 0.035, 1.3, 1.3)):
        g = q.n("NewGeometry")
        mp = q.n("Mapping")
        mp.inputs["Scale"].default_value = (escala * estira, escala, escala)
        mp.inputs["Rotation"].default_value = (0, 0, giro)
        q.L.new(g.outputs["Position"], mp.inputs["Vector"])
        h = q.ruido(1, 3.0, mp.outputs[0])
        bp = q.n("Bump")
        bp.inputs["Strength"].default_value = 1.0
        bp.inputs["Distance"].default_value = alto
        q.L.new(h, bp.inputs["Height"])
        if previo is not None:
            q.L.new(previo, bp.inputs["Normal"])
        previo = bp.outputs[0]
    q.L.new(previo, q.b.inputs["Normal"])
    me = bpy.data.meshes.new("agua")
    s = 30000
    me.from_pydata([(-s, -s, 0), (s, -s, 0), (s, s, 0), (-s, s, 0)], [], [(0, 1, 2, 3)])
    me.materials.append(q.m)
    sc.collection.objects.link(bpy.data.objects.new("agua", me))


MALLAS = {}


def malla(pieza, nombre, mats, nivel=0):
    k = (pieza, nombre, nivel)
    if k in MALLAS:
        return MALLAS[k]
    f = SAL / pieza / (f"{nombre}_lod{nivel}.glb" if nivel else f"{nombre}.glb")
    if not f.exists():
        f = SAL / pieza / f"{nombre}.glb"
    antes = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(f))
    salida = []
    for o in [o for o in bpy.data.objects if o not in antes]:
        if o.type == "MESH":
            me = o.data
            me.transform(o.matrix_world)
            for i, m in enumerate(me.materials):
                slot = (m.name if m else "").split(".")[0]
                if slot in mats:
                    me.materials[i] = material(pieza, slot, mats[slot])
            salida.append(me)
        bpy.data.objects.remove(o)
    MALLAS[k] = salida
    return salida


def poner(pieza, radio, centro):
    d = json.loads((SAL / pieza / "instancias.json").read_text(encoding="utf-8-sig"))
    mats = json.loads((SAL / pieza / "materiales.json").read_text(encoding="utf-8-sig"))
    n = 0
    for nombre, lista in d.get("instancias", {}).items():
        if nombre == "agua" or nombre.startswith("agua"):
            continue
        colores = d.get("colores", {}).get(nombre)
        for k, i in enumerate(lista):
            if pieza not in ("puente", "fondo") and math.hypot(i[0] - centro[0], i[1] - centro[1]) > radio:
                continue
            for me in malla(pieza, nombre, mats):
                o = bpy.data.objects.new(nombre, me)
                o.location = i[:3]
                o.rotation_euler = (0, 0, math.radians(i[3] if len(i) > 3 else 0))
                o.scale = (i[4] if len(i) > 4 else 1,) * 3
                if colores:
                    o.color = (*colores[k][:3], 1)
                sc.collection.objects.link(o)
                n += 1
    decir("pieza", pieza, n, "objetos")


TONOS = [(.55, .55, .52), (.30, .02, .02), (.02, .05, .16), (.16, .09, .03), (.45, .33, .14), (.04, .10, .05), (.22, .23, .24), (.015, .015, .015), (.10, .20, .32), (.60, .45, .03)]


def coches():
    az = random.Random(1980)
    d = json.loads((SAL / "vehiculos" / "instancias.json").read_text(encoding="utf-8-sig"))
    mats = json.loads((SAL / "vehiculos" / "materiales.json").read_text(encoding="utf-8-sig"))
    modelos = [m for m in d["mallas"] if m.startswith("coche")] * 3 + ["taxi_checker", "furgon_chevy", "camion_reparto", "autobus_gmc"]
    n = 0
    for c in json.loads((SAL / "puente" / "trafico.json").read_text(encoding="utf-8-sig"))["carriles"]:
        p = np.array([q if isinstance(q, (list, tuple)) else (0, 0, 0) for q in c["puntos"]], float)
        paso = np.linalg.norm(np.diff(p, axis=0), axis=1)
        ac = np.concatenate([[0], np.cumsum(paso)])
        s = az.uniform(4, 60)
        while s < ac[-1]:
            i = min(int(np.searchsorted(ac, s, "right")) - 1, len(p) - 2)
            t = (s - ac[i]) / max(paso[i], 1e-6)
            v = p[i + 1] - p[i]
            nombre = az.choice(modelos)
            for me in malla("vehiculos", nombre, mats, 0 if math.hypot(*(p[i][:2] - CAM[0][:2])) < 160 else 1):
                o = bpy.data.objects.new(nombre, me)
                o.location = p[i] + v * t
                o.rotation_euler = Euler((0, -math.atan2(v[2], math.hypot(v[0], v[1])), math.atan2(v[1], v[0])))
                o.color = (*az.choice(TONOS), 1)
                sc.collection.objects.link(o)
            n += 1
            s += az.uniform(22, 95)
    decir("coches", n)


def cielo():
    w = bpy.data.worlds.new("cielo")
    sc.world = w
    w.use_nodes = True
    N, L = w.node_tree.nodes, w.node_tree.links
    t = N.new("ShaderNodeTexEnvironment")
    t.image = bpy.data.images.load(OP.get("cielo", str(RAIZ / "datos" / "unreal" / "cielo.hdr")))
    mp, co = N.new("ShaderNodeMapping"), N.new("ShaderNodeTexCoord")
    mp.inputs["Rotation"].default_value = (0, 0, math.radians(-90))          # el centro de la foto es el norte
    L.new(co.outputs["Generated"], mp.inputs["Vector"])
    L.new(mp.outputs[0], t.inputs["Vector"])
    L.new(t.outputs["Color"], N["Background"].inputs["Color"])
    s = json.loads((RAIZ / "datos" / "unreal" / "sol.json").read_text())
    az, alt = math.radians(s["azimut_cuadricula"]), math.radians(s["altura"])
    d = Vector((math.sin(az) * math.cos(alt), math.cos(az) * math.cos(alt), math.sin(alt)))
    o = bpy.data.objects.new("sol", bpy.data.lights.new("sol", "SUN"))
    o.data.energy, o.data.color, o.data.angle = float(OP.get("sol", 14)), (1.0, 0.80, 0.58), math.radians(0.54)
    o.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
    sc.collection.objects.link(o)


def bruma(alcance):
    """Aire de la bahía: el color se va al del horizonte con la distancia; el cielo no se toca."""
    h = json.loads((RAIZ / "datos" / "unreal" / "cielo.json").read_text())["horizonte"]
    vl = sc.view_layers[0]
    vl.use_pass_z = True
    sc.use_nodes = True
    N, L = sc.node_tree.nodes, sc.node_tree.links
    N.clear()
    rl, out = N.new("CompositorNodeRLayers"), N.new("CompositorNodeComposite")

    def mate(op, a, b=None):
        m = N.new("CompositorNodeMath")
        m.operation = op
        L.new(a, m.inputs[0]) if not isinstance(a, float) else setattr(m.inputs[0], "default_value", a)
        if b is not None:
            L.new(b, m.inputs[1]) if not isinstance(b, float) else setattr(m.inputs[1], "default_value", b)
        return m.outputs[0]
    z = rl.outputs["Depth"]
    f = mate("SUBTRACT", 1.0, mate("EXPONENT", mate("MULTIPLY", z, -1.0 / alcance)))
    f = mate("MULTIPLY", f, mate("LESS_THAN", z, 60000.0))
    mx = N.new("CompositorNodeMixRGB")
    L.new(f, mx.inputs[0])
    L.new(rl.outputs["Image"], mx.inputs[1])
    mx.inputs[2].default_value = (*[v * float(OP.get("bruma_luz", 0.62)) for v in h], 1)
    L.new(mx.outputs[0], out.inputs[0])


_S = (RAIZ / "unreal" / "Content" / "Datos" / "suelo.bin").read_bytes()
_LADO, _MEDIO = int(np.frombuffer(_S, np.int32, 1)[0]), float(np.frombuffer(_S, np.float32, 1, 4)[0])
_REJA = np.frombuffer(_S, np.float32, offset=8).reshape(_LADO, _LADO)


def suelo(x, y):
    c, f = (x + _MEDIO) / (2 * _MEDIO) * _LADO - 0.5, (_MEDIO - y) / (2 * _MEDIO) * _LADO - 0.5
    return float(_REJA[int(np.clip(round(f), 0, _LADO - 1)), int(np.clip(round(c), 0, _LADO - 1))])


def camara(txt):
    """Trozo del nombre de una de datos/camaras.json, o «nombre:x,y,z:mx,my,mz:fov»; una z que empieza por + va sobre el terreno."""
    if ":" in txt:
        n, p, m, f = txt.split(":")
        q = []
        for s in (p, m):
            x, y, z = s.split(",")
            q.append(Vector((float(x), float(y), float(z) + (suelo(float(x), float(y)) if z.startswith("+") else 0))))
        return q[0], q[1], float(f), n
    for c in json.loads((RAIZ / "datos" / "camaras.json").read_text(encoding="utf-8"))["camaras"]:
        if txt in c["nombre"] and c["base"] != "superficie":
            (x, y), (mx, my, mz) = c["pos"], c["mira"]
            return (Vector((x, y, c["altura"] + (suelo(x, y) if c["base"] == "terreno" else 0))),
                    Vector((mx, my, mz + (0 if c.get("mira_base") == "mar" else suelo(mx, my)))), float(c.get("fov", 70)), c["nombre"])
    raise SystemExit("cámara desconocida: " + txt)


CAMS = [camara(t) for t in SUELTOS[1:]]
CAM = CAMS[0]
cielo()
agua()
for pieza in OP.get("piezas", "puente,suelo,fondo").split(","):
    poner(pieza, float(OP.get("radio", 700)), CAM[0])
if "coches" in OP:
    coches()

sc.render.engine = "CYCLES"
c = sc.cycles
c.samples, c.use_denoising, c.max_bounces, c.use_adaptive_sampling, c.adaptive_threshold = int(OP.get("muestras", 40)), True, 5, True, 0.03
c.sample_clamp_indirect = 8
c.transparent_max_bounces = 24
sc.render.use_persistent_data = True
sc.render.resolution_x = int(OP.get("ancho", 1600))
sc.render.resolution_y = int(sc.render.resolution_x * 9 / 16)
sc.view_settings.view_transform = "AgX"
sc.view_settings.look = "AgX - Medium High Contrast"
sc.view_settings.exposure = float(OP.get("expo", -1.2))
sc.render.image_settings.file_format = "JPEG"
sc.render.image_settings.quality = 93
bruma(float(OP.get("alcance", 9000)))
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
cam.data.clip_end = 60000
cam.data.sensor_width = 36
sc.collection.objects.link(cam)
sc.camera = cam
for p, m, f, n in CAMS:
    cam.location = p
    cam.rotation_euler = (m - p).to_track_quat("-Z", "Y").to_euler()
    cam.data.angle = math.radians(f)
    sc.render.filepath = str(DEST / f"{n}.jpg")
    bpy.ops.render.render(write_still=True)
    decir("vista", n)
