"""Pinta piezas de salida/ con sus materiales, el sol del 6 de septiembre de 1980 a las 16:00 y cielo, en Cycles por CPU.

    nice -n 15 D:/dev/blender/blender-4.2.3-windows-x64/blender.exe -b -t 3 --factory-startup -P D:/dev/san-francisco-1980/blender/ver.py -- salida.jpg \
        --piezas suelo,mobiliario,powell_stockton  --desde 290,-9.7  --hacia 340,14,8  [--ojos 1.65]  [--fov 55]

    --piezas p1,p2/malla*,...   carpetas de salida/; con «/» solo las mallas cuyo nombre empieza así.   --nivel 0|1|2
    --desde s,t[,z]             cámara en el sistema de calle; sin z, a la altura de los ojos sobre el suelo.   --hacia s,t[,z]  punto al que mira (z: metros sobre el suelo del punto).
    --mundo                     --desde y --hacia vienen en x,y,z del juego (z, altitud)
    --caja s0,s1,t0,t1          solo instancias con origen dentro (las mallas en coordenadas del mundo entran siempre)
    --ancho 960 --alto 540 --muestras 32   --luz 1.0   --arcilla (todo gris, para juzgar la forma)   --blend fichero.blend (guarda la escena)
    --suelo                     pone el terreno medido como suelo gris, si aún no hay pieza «suelo»
"""
import argparse
import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector

RAIZ = Path("D:/dev/san-francisco-1980")
SAL = RAIZ / "salida"
AZ, ALT = 243.0, 39.0

ap = argparse.ArgumentParser()
ap.add_argument("salida")
ap.add_argument("--piezas", default="")
ap.add_argument("--desde", required=True)
ap.add_argument("--hacia", required=True)
ap.add_argument("--ojos", type=float, default=1.65)
ap.add_argument("--fov", type=float, default=55)
ap.add_argument("--nivel", type=int, default=0)
ap.add_argument("--caja")
ap.add_argument("--ancho", type=int, default=960)
ap.add_argument("--alto", type=int, default=540)
ap.add_argument("--muestras", type=int, default=32)
ap.add_argument("--luz", type=float, default=1.0)
ap.add_argument("--mundo", action="store_true")
ap.add_argument("--arcilla", action="store_true")
ap.add_argument("--suelo", action="store_true")
ap.add_argument("--blend")
ap.add_argument("--vistas", help="json {imagen: [x,y,z, x,y,z]} en metros del juego: carga una vez y pinta todas")
ar = ap.parse_args(sys.argv[sys.argv.index("--") + 1:])

EJE = json.loads((RAIZ / "datos" / "eje.json").read_text(encoding="utf-8"))
O, U = np.array(EJE["origen"]), np.array(EJE["u"])
with np.load(RAIZ / "datos" / "base" / "terreno.npz") as d:
    TER = {k: d[k] for k in d.files}


def cota(x, y):
    """Suelo sin edificios, bilineal."""
    a, x0, y1, p = TER["a"], float(TER["x0"]), float(TER["y1"]), float(TER["paso"])
    c, f = (np.asarray(x) - x0) / p - .5, (y1 - np.asarray(y)) / p - .5
    c, f = np.clip(c, 0, a.shape[1] - 1.001), np.clip(f, 0, a.shape[0] - 1.001)
    i, j = np.floor(f).astype(int), np.floor(c).astype(int)
    u, v = f - i, c - j
    return a[i, j] * (1 - u) * (1 - v) + a[i + 1, j] * u * (1 - v) + a[i, j + 1] * (1 - u) * v + a[i + 1, j + 1] * u * v


def punto(t, alto):
    v = [float(q) for q in t.split(",")]
    if ar.mundo:
        return Vector(v[:3])
    x, y = O + v[0] * U + v[1] * np.array([-U[1], U[0]])
    z = float(cota(x, y))
    return Vector((x, y, z + (v[2] if len(v) > 2 else alto)))


bpy.ops.wm.read_factory_settings(use_empty=True)
esc = bpy.context.scene
FICHAS = {}
for d in SAL.iterdir():
    f = d / "materiales.json"
    if f.exists():
        FICHAS.update({r: dict(v, _dir=d) for r, v in json.loads(f.read_text(encoding="utf-8")).items()})
HECHOS = {}


def imagen(d, ruta, color):
    im = bpy.data.images.load(str(d / ruta), check_existing=True)
    im.colorspace_settings.name = "sRGB" if color else "Non-Color"
    return im


def material(ranura):
    if ranura in HECHOS:
        return HECHOS[ranura]
    m = bpy.data.materials.new(ranura)
    HECHOS[ranura] = m
    m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    b = N["Principled BSDF"]
    f = FICHAS.get(ranura)
    if ar.arcilla or f is None:
        b.inputs["Base Color"].default_value = (.45, .45, .45, 1) if f or ar.arcilla else (1, 0, 1, 1)
        b.inputs["Roughness"].default_value = .8
        if f is None:
            print("SIN MATERIAL", ranura)
        return m
    d, tipo = f["_dir"], f.get("tipo", "opaco")
    if tipo == "suelo" and "color" not in f and "a" in f:          # césped del motor: sus capas están en plaza/tex
        f = dict(f, color=str(SAL / "plaza" / "tex" / (f["a"] + ".png")))
    tinte = f.get("tinte", [1, 1, 1])
    vc = N.new("ShaderNodeVertexColor")
    vc.layer_name = "Color"
    if tipo == "cristalera":
        uv = N.new("ShaderNodeUVMap")
        sep, cs = N.new("ShaderNodeSeparateXYZ"), N.new("ShaderNodeSeparateColor")
        L.new(uv.outputs[0], sep.inputs[0])
        L.new(vc.outputs[0], cs.inputs[0])

        def op(o, a, b_=None):
            q = N.new("ShaderNodeMath")
            q.operation = o
            for k, v in enumerate((a, b_)):
                if v is None:
                    continue
                if isinstance(v, (int, float)):
                    q.inputs[k].default_value = v
                else:
                    L.new(v, q.inputs[k])
            return q.outputs[0]
        u, v = sep.outputs[0], op("SUBTRACT", 1.0, sep.outputs[1])       # v: 0 arriba (el importador vuelve a girarla)
        t, k = cs.outputs[1], cs.outputs[2]
        es = lambda c: op("LESS_THAN", op("ABSOLUTE", op("SUBTRACT", t, c)), .06)
        lado = op("MINIMUM", u, op("SUBTRACT", 1.0, u))
        pliegue = op("ADD", .80, op("MULTIPLY", op("SINE", op("MULTIPLY", u, 95.0)), .20))
        vis = op("MULTIPLY", op("MULTIPLY", es(.2), op("LESS_THAN", v, k)), pliegue)
        cor = op("MULTIPLY", op("MULTIPLY", es(.4), op("LESS_THAN", lado, op("MULTIPLY", k, .5))), pliegue)
        est = op("MULTIPLY", es(.6), op("LESS_THAN", v, k))
        lam = op("MULTIPLY", op("MULTIPLY", es(.8), op("LESS_THAN", v, k)), op("ADD", .55, op("MULTIPLY", op("SINE", op("MULTIPLY", v, 300.0)), .35)))
        tela = op("ADD", op("ADD", vis, cor), op("ADD", est, lam))
        mz = N.new("ShaderNodeMix")
        mz.data_type = "RGBA"
        L.new(tela, mz.inputs[0])
        mz.inputs[6].default_value = (*f["color"], 1)
        mz.inputs[7].default_value = (.30, .28, .235, 1)
        L.new(mz.outputs[2], b.inputs["Base Color"])
        b.inputs["Roughness"].default_value = .9
        b.inputs["Specular IOR Level"].default_value = 0
        b.inputs["Coat Weight"].default_value = 1
        b.inputs["Coat Roughness"].default_value = f.get("rugosidad", .05)
        b.inputs["Coat IOR"].default_value = 1.52
        no = N.new("ShaderNodeTexNoise")
        no.inputs["Scale"].default_value = 1.3
        bu = N.new("ShaderNodeBump")
        bu.inputs["Strength"].default_value = .035
        gc = N.new("ShaderNodeNewGeometry")
        L.new(gc.outputs["Position"], no.inputs["Vector"])
        L.new(no.outputs[0], bu.inputs["Height"])
        L.new(bu.outputs[0], b.inputs["Coat Normal"])
        return m
    col = f.get("color", [.5, .5, .5])
    if isinstance(col, str):
        ti = N.new("ShaderNodeTexImage")
        ti.image = imagen(d, col, True)
        sal, alfa = ti.outputs[0], ti.outputs[1]
    else:
        c = N.new("ShaderNodeRGB")
        c.outputs[0].default_value = (*col[:3], 1)
        sal, alfa = c.outputs[0], None

    def por(a, b_):
        x = N.new("ShaderNodeMix")
        x.data_type, x.blend_type = "RGBA", "MULTIPLY"
        x.inputs[0].default_value = 1
        L.new(a, x.inputs[6])
        if isinstance(b_, (list, tuple)):
            x.inputs[7].default_value = (*b_[:3], 1)
        else:
            L.new(b_, x.inputs[7])
        return x.outputs[2]
    if list(tinte) != [1, 1, 1]:
        sal = por(sal, tinte)
    if f.get("color_vertice"):
        sal = por(sal, vc.outputs[0])
    if f.get("variacion"):
        no = N.new("ShaderNodeTexNoise")
        no.inputs["Scale"].default_value = .12
        no.inputs["Detail"].default_value = 4
        gc = N.new("ShaderNodeNewGeometry")
        L.new(gc.outputs["Position"], no.inputs["Vector"])
        r = N.new("ShaderNodeMapRange")
        r.inputs[1].default_value, r.inputs[2].default_value = .3, .7
        r.inputs[3].default_value, r.inputs[4].default_value = 1 - .45 * f["variacion"], 1
        L.new(no.outputs[0], r.inputs[0])
        sal = por(sal, r.outputs[0])
    L.new(sal, b.inputs["Base Color"])
    if isinstance(f.get("normal"), str):
        tn = N.new("ShaderNodeTexImage")
        tn.image = imagen(d, f["normal"], False)
        nm = N.new("ShaderNodeNormalMap")
        L.new(tn.outputs[0], nm.inputs["Color"])
        L.new(nm.outputs[0], b.inputs["Normal"])
    rg = f.get("rugosidad", .8)
    if isinstance(rg, str):
        tr = N.new("ShaderNodeTexImage")
        tr.image = imagen(d, rg, False)
        L.new(tr.outputs[0], b.inputs["Roughness"])
    else:
        b.inputs["Roughness"].default_value = rg
    b.inputs["Metallic"].default_value = f.get("metal", 0)
    if tipo in ("recortado", "hoja") and alfa is not None:
        g = N.new("ShaderNodeMath")
        g.operation = "GREATER_THAN"
        g.inputs[1].default_value = .4
        L.new(alfa, g.inputs[0])
        L.new(g.outputs[0], b.inputs["Alpha"])
    if tipo == "hoja":
        b.inputs["Transmission Weight"].default_value = 0
        b.inputs["Subsurface Weight"].default_value = 0
    if tipo == "vidrio":
        b.inputs["Roughness"].default_value = f.get("rugosidad", .05) if not isinstance(f.get("rugosidad"), str) else .05
        b.inputs["Transmission Weight"].default_value = .9
        b.inputs["IOR"].default_value = 1.1
    if tipo == "emisivo":
        L.new(sal, b.inputs["Emission Color"])
        b.inputs["Emission Strength"].default_value = f.get("intensidad", 1.5)
    return m


def cargar(fich):
    antes = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(fich), merge_vertices=False)
    nuevos = [o for o in bpy.data.objects if o not in antes]
    out = []
    for o in nuevos:
        if o.type == "MESH":
            for k, s in enumerate(o.material_slots):
                s.link = "DATA"
                o.data.materials[k] = material(s.material.name.split(".")[0] if s.material else "?")
            if o.data.color_attributes and "Color" not in o.data.color_attributes:
                o.data.color_attributes[0].name = "Color"
            out.append((o.data, o.matrix_world.copy()))
    for o in nuevos:
        bpy.data.objects.remove(o)
    return out


CAJA = [float(v) for v in ar.caja.split(",")] if ar.caja else None
puestas = 0
for p in filter(None, ar.piezas.split(",")):
    pieza, _, filtro = p.partition("/")
    fi = SAL / pieza / "instancias.json"
    if not fi.exists():
        print("NO HAY", fi)
        continue
    inst = json.loads(fi.read_text(encoding="utf-8"))
    for nombre, L in inst.get("instancias", {}).items():
        if filtro and not nombre.startswith(filtro.rstrip("*")):
            continue
        f = next((q for q in (SAL / pieza / f"{nombre}{suf}.glb" for suf in ([f"_lod{ar.nivel}", ""] if ar.nivel else [""])) if q.exists()), None)
        if f is None:
            print("FALTA", pieza, nombre)
            continue
        L = [i for i in L if not CAJA or not any(i[:2]) or (lambda q: CAJA[0] <= q @ U <= CAJA[1] and CAJA[2] <= q @ np.array([-U[1], U[0]]) <= CAJA[3])(np.array(i[:2]) - O)]
        mats = inst.get("mallas", {}).get(nombre, {}).get("matrices") or inst.get("matrices", {}).get(nombre) or []
        if not L and not mats:
            continue
        for malla, w in cargar(f):
            for i in L:
                o = bpy.data.objects.new(nombre, malla)
                o.matrix_world = Matrix.Translation(i[:3]) @ Matrix.Rotation(math.radians(i[3]), 4, "Z") @ Matrix.Scale(i[4] if len(i) > 4 else 1, 4) @ w
                esc.collection.objects.link(o)
                puestas += 1
            for q in mats:
                o = bpy.data.objects.new(nombre, malla)
                o.matrix_world = Matrix(np.array(q, float).reshape(4, 4)) @ w
                esc.collection.objects.link(o)
                puestas += 1
print("puestas", puestas, "instancias;", sum(len(o.data.loop_triangles) or len(o.data.polygons) for o in esc.objects if o.type == "MESH"), "caras")

ojo, mira = punto(ar.desde, ar.ojos), punto(ar.hacia, ar.ojos)
if ar.suelo:
    n = 180
    q = np.linspace(-90, 90, n)
    X, Y = np.meshgrid(q + ojo.x, q + ojo.y)
    V = np.stack([X, Y, cota(X, Y)], -1).reshape(-1, 3)
    F = [(i * n + j, i * n + j + 1, (i + 1) * n + j + 1, (i + 1) * n + j) for i in range(n - 1) for j in range(n - 1)]
    me = bpy.data.meshes.new("suelo_medido")
    me.from_pydata(V.tolist(), [], F)
    g = bpy.data.materials.new("suelo_medido")
    g.use_nodes = True
    g.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (.12, .118, .112, 1)
    me.materials.append(g)
    esc.collection.objects.link(bpy.data.objects.new("suelo_medido", me))

cam = bpy.data.objects.new("camara", bpy.data.cameras.new("camara"))
cam.location = ojo
cam.rotation_euler = (mira - ojo).to_track_quat("-Z", "Y").to_euler()
cam.data.angle = math.radians(ar.fov)
cam.data.clip_end = 6000
esc.collection.objects.link(cam)
esc.camera = cam

sol = bpy.data.objects.new("sol", bpy.data.lights.new("sol", "SUN"))
a, h = math.radians(AZ), math.radians(ALT)
sol.rotation_euler = Vector((math.sin(a) * math.cos(h), math.cos(a) * math.cos(h), math.sin(h))).to_track_quat("Z", "Y").to_euler()
sol.data.energy = 4.6 * ar.luz
sol.data.angle = math.radians(.53)
sol.data.color = (1, .945, .86)
esc.collection.objects.link(sol)
w = bpy.data.worlds.new("cielo")
esc.world = w
w.use_nodes = True
N, L = w.node_tree.nodes, w.node_tree.links
sk = N.new("ShaderNodeTexSky")
sk.sky_type = "NISHITA"
sk.sun_disc = False
sk.sun_elevation, sk.sun_rotation = h, a
sk.altitude, sk.air_density, sk.dust_density = 60, 1.0, 1.4
L.new(sk.outputs[0], N["Background"].inputs[0])
N["Background"].inputs[1].default_value = .11 * ar.luz

r = esc.render
r.engine = "CYCLES"
esc.cycles.device = "CPU"
esc.cycles.samples = ar.muestras
esc.cycles.use_denoising = True
esc.cycles.denoiser = "OPENIMAGEDENOISE"
esc.cycles.max_bounces, esc.cycles.diffuse_bounces, esc.cycles.glossy_bounces, esc.cycles.transparent_max_bounces = 5, 3, 3, 12
esc.cycles.use_adaptive_sampling, esc.cycles.adaptive_threshold = True, .03
r.resolution_x, r.resolution_y, r.resolution_percentage = ar.ancho, ar.alto, 100
esc.view_settings.view_transform = "AgX"
esc.view_settings.look = "AgX - Medium High Contrast"
r.image_settings.file_format = "JPEG"
r.image_settings.quality = 92
r.filepath = str(Path(ar.salida).resolve())
if ar.blend:
    bpy.ops.wm.save_as_mainfile(filepath=str(Path(ar.blend).resolve()))
if ar.vistas:
    r.use_persistent_data = True
    for fin, v in json.loads(Path(ar.vistas).read_text(encoding="utf-8")).items():
        cam.location = Vector(v[:3])
        cam.rotation_euler = (Vector(v[3:]) - Vector(v[:3])).to_track_quat("-Z", "Y").to_euler()
        r.filepath = str(Path(fin).resolve())
        bpy.ops.render.render(write_still=True)
        print("HECHO", r.filepath, flush=True)
else:
    bpy.ops.render.render(write_still=True)
    print("HECHO", r.filepath)
