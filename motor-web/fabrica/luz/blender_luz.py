"""Dentro de Blender: monta la zona con niveles baratos y colores medios y hornea las sondas o renderiza las vistas de control.

    blender -b -t 6 -P blender_luz.py -- zona.json sondas|vistas
"""
import json
import math
import re
import sys
import time
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).parent))
from comun import al_mundo, hacia_sol, leer, zona

RUTA_ZONA, MODO = sys.argv[sys.argv.index("--") + 1:][:2]
Z = zona(RUTA_ZONA)
T0 = time.time()
BLOQUE = 16000                                  # sondas por horneado
ANCHO = 512
CARAS = [Vector(v) for v in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))]


def decir(*t):
    print(f"LUZ [{time.time() - T0:6.1f}s]", *t, flush=True)


# ------------------------------------------------------------------ materiales: el color medio de cada textura
def lineal(c):
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


MEDIAS, IMAGENES, MATERIALES, FICHAS = {}, {}, {}, {}


def imagen(f):
    if f not in IMAGENES:
        IMAGENES[f] = bpy.data.images.load(str(f), check_existing=True)
    return IMAGENES[f]


def media(f, recorte):
    """Color lineal medio; en las hojas, ponderado por el alfa."""
    if (f, recorte) not in MEDIAS:
        im = imagen(f)
        a = np.empty(len(im.pixels), np.float32)
        im.pixels.foreach_get(a)
        a = a.reshape(-1, im.channels)[::4]
        peso = a[:, 3] > 0.4 if recorte and im.channels == 4 else np.ones(len(a), bool)
        MEDIAS[f, recorte] = lineal(a[peso, :3]).mean(0)
    return MEDIAS[f, recorte]


def material(ranura):
    if ranura in MATERIALES:
        return MATERIALES[ranura]
    pieza, d = FICHAS.get(ranura, (None, None))
    if d is None:
        decir("AVISO ranura sin ficha:", ranura)
        pieza, d = "", {"tipo": "opaco", "color": [0.2, 0.19, 0.17]}
    tipo = d.get("tipo", "opaco")
    recorte = tipo in ("hoja", "recortado", "velo", "hilo")
    carpeta = Z["salida"] / pieza
    color = d.get("color")
    if tipo == "cristalera":                     # su color de vértice son códigos, no color
        d, c = {}, np.array([0.055, 0.06, 0.065])
    elif tipo == "suelo":
        c = np.mean([media(carpeta / "tex" / f"{d[k]}.png", False) for k in "ab"], 0)
    elif isinstance(color, str):
        c = media(carpeta / color, recorte)
    else:
        c = np.array(color or [0.1, 0.1, 0.1])
    c = np.clip(c * np.array(d.get("tinte", [1, 1, 1])[:3]), 0, 0.95)

    m = bpy.data.materials.new("luz_" + ranura)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    N, L = nt.nodes.new, nt.links.new
    salida = N("ShaderNodeOutputMaterial")
    rgb = N("ShaderNodeRGB")
    rgb.outputs[0].default_value = (*c, 1)
    base = rgb.outputs[0]
    if d.get("color_vertice"):
        v = N("ShaderNodeVertexColor")
        por = N("ShaderNodeVectorMath")
        por.operation = "MULTIPLY"
        L(base, por.inputs[0])
        L(v.outputs[0], por.inputs[1])
        base = por.outputs[0]
    if tipo == "agua":
        s = N("ShaderNodeBsdfPrincipled")
        s.inputs["Base Color"].default_value = (0.03, 0.035, 0.025, 1)
        s.inputs["Roughness"].default_value = 0.08
        s.inputs["IOR"].default_value = 1.33
        final = s.outputs[0]
    elif tipo in ("vidrio", "cristal"):
        final = N("ShaderNodeBsdfTransparent").outputs[0]
    else:
        dif = N("ShaderNodeBsdfDiffuse")
        L(base, dif.inputs["Color"])
        final = dif.outputs[0]
        if tipo == "hoja":                       # parte de la luz atraviesa la hoja
            tr = N("ShaderNodeBsdfTranslucent")
            L(base, tr.inputs["Color"])
            mez = N("ShaderNodeMixShader")
            mez.inputs[0].default_value = 0.35
            L(final, mez.inputs[1])
            L(tr.outputs[0], mez.inputs[2])
            final = mez.outputs[0]
        if recorte and isinstance(color, str):
            t = N("ShaderNodeTexImage")
            t.image = imagen(carpeta / color)
            corte = N("ShaderNodeMath")
            corte.operation = "GREATER_THAN"
            corte.inputs[1].default_value = 0.4
            L(t.outputs["Alpha"], corte.inputs[0])
            mez = N("ShaderNodeMixShader")
            L(corte.outputs[0], mez.inputs[0])
            L(N("ShaderNodeBsdfTransparent").outputs[0], mez.inputs[1])
            L(final, mez.inputs[2])
            final = mez.outputs[0]
    L(final, salida.inputs["Surface"])
    MATERIALES[ranura] = m
    return m


# ------------------------------------------------------------------ geometría
def cargar(f):
    """Mallas de un GLB con sus materiales ya cambiados."""
    antes = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(f))
    nuevos = [o for o in bpy.data.objects if o not in antes]
    bpy.context.view_layer.update()
    mallas = []
    for o in nuevos:
        if o.type != "MESH":
            continue
        me = o.data
        me.transform(o.matrix_world)
        for i, m in enumerate(me.materials):
            me.materials[i] = material(re.sub(r"\.\d+$", "", m.name))
        mallas.append(me)
    for o in nuevos:
        bpy.data.objects.remove(o)
    return mallas


def cortes_de(pieza_malla):
    """Los mismos huecos que la fábrica abre en el terreno (p. ej. los arcos de la arcada): web/zona.json, fabrica.recortes."""
    f = Z["web"] / "zona.json"
    cortes = leer(f).get("fabrica", {}).get("recortes", []) if f.exists() else []
    return [c for c in cortes if any(pieza_malla.startswith(p) for p in c["mallas"])]


def recortar(me, M, cortes):
    """Copia de la malla sin lo que cae, vista desde arriba, dentro de los rectángulos girados; la misma si no la tocan."""
    P = np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get("co", P)
    Mn = np.array(M)
    P = (P.reshape(-1, 3) @ Mn[:3, :3].T + Mn[:3, 3])[:, :2]
    bm = None
    for c in cortes:
        g = math.radians(c["giro"])
        ejes = np.array([[math.cos(g), math.sin(g)], [-math.sin(g), math.cos(g)]])
        u0, v0, u1, v1 = c["rect"]
        esquinas = np.array([(u, v) for u in (u0, u1) for v in (v0, v1)]) @ ejes + c["origen"]
        if (P.max(0) < esquinas.min(0)).any() or (P.min(0) > esquinas.max(0)).any():
            continue
        if bm is None:
            bm = bmesh.new()
            bm.from_mesh(me)
            bm.transform(M)
        for eje, val in ((0, u0), (0, u1), (1, v0), (1, v1)):
            n = Vector((*ejes[eje], 0))
            co = Vector((*c["origen"], 0)) + n * val
            bmesh.ops.bisect_plane(bm, geom=[*bm.verts, *bm.edges, *bm.faces], plane_co=co, plane_no=n, dist=1e-4)
        fuera = []
        for f in bm.faces:
            u, v = ejes @ (np.array(f.calc_center_median()[:2]) - c["origen"])
            if u0 < u < u1 and v0 < v < v1:
                fuera.append(f)
        bmesh.ops.delete(bm, geom=fuera, context="FACES")
    if bm is None:
        return me
    bm.transform(M.inverted())
    copia = me.copy()
    bm.to_mesh(copia)
    bm.free()
    return copia


def montar():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    MATERIALES.clear()
    IMAGENES.clear()
    for p in Z["salida"].iterdir():
        if (p / "materiales.json").exists():
            for k, v in leer(p / "materiales.json").items():
                FICHAS[k] = (p.name, v)
    foco = np.array(Z["foco"])
    solidos, n_inst, tris = [], 0, 0
    for pieza, patron in Z["piezas"].items():
        inst = leer(Z["salida"] / pieza / "instancias.json")["instancias"]
        arboles = pieza == Z.get("pieza_arboles", "arboles")
        for nombre, lista in inst.items():
            if not re.match(patron, nombre) or not lista:
                continue
            p = np.array([i[:5] for i in lista], float)
            dist = np.hypot(*(p[:, :2] - foco).T)
            cargadas = {}
            base = Z["salida"] / pieza / f"{nombre}.glb"
            barata = base.with_name(f"{nombre}_lod{Z.get('nivel_obra', 0)}.glb")
            if not arboles and barata.exists():
                base = barata
            if arboles:
                grupos = []
                for k, i in enumerate(p):
                    if dist[k] > Z["radio_arboles"]:
                        continue
                    lod = base.with_name(f"{nombre}_lod{1 if dist[k] < Z['radio_detalle'] else 2}.glb")
                    if not lod.exists():
                        lod = base.with_name(f"{nombre}_lod1.glb")
                    grupos.append((lod if lod.exists() else base, i))
            else:
                if dist.min() > Z["radio_obra"] + 320:
                    continue
                cargadas[base] = cargar(base)
                radio = max(math.hypot(v.co.x, v.co.y) for me in cargadas[base] for v in me.vertices)
                grupos = [(base, i) for k, i in enumerate(p) if dist[k] - radio * i[4] < Z["radio_obra"]]
            for f, (x, y, z, giro, esc) in grupos:
                if f not in cargadas:
                    cargadas[f] = cargar(f)
                M = Matrix.LocRotScale((x, y, z), Matrix.Rotation(math.radians(giro), 3, "Z"), (esc, esc, esc))
                cortes = cortes_de(f"{pieza}/{nombre}")
                for me in cargadas[f]:
                    if cortes:
                        me = recortar(me, M, cortes)
                    o = bpy.data.objects.new(nombre, me)
                    bpy.context.scene.collection.objects.link(o)
                    o.matrix_world = M
                    n_inst += 1
                    tris += sum(len(pl.vertices) - 2 for pl in me.polygons) if len(me.polygons) < 5000 else len(me.polygons)
                    if not arboles and "agua" not in nombre and "chorro" not in nombre and not (Z.get("sin_solido") and re.search(Z["sin_solido"], nombre)):
                        solidos.append((me, M))
    decir(f"escena: {n_inst} objetos, {tris / 1e6:.2f} M de triángulos instanciados, {len(MATERIALES)} materiales")

    esc = bpy.context.scene
    esc.render.engine = "CYCLES"
    c = esc.cycles
    c.device = "CPU"
    c.use_adaptive_sampling = False
    c.max_bounces, c.diffuse_bounces, c.glossy_bounces, c.transparent_max_bounces = 8, 6, 1, 24      # la arcada vive de rebotes
    c.caustics_reflective = c.caustics_refractive = False
    c.sample_clamp_indirect = 10
    esc.render.threads_mode, esc.render.threads = "FIXED", Z.get("hilos", 6)
    esc.render.use_persistent_data = True

    mundo = bpy.data.worlds.new("cielo")
    esc.world = mundo
    mundo.use_nodes = True
    nt = mundo.node_tree
    co = nt.nodes.new("ShaderNodeTexCoord")
    mapa = nt.nodes.new("ShaderNodeMapping")
    mapa.inputs["Rotation"].default_value = (0, 0, -math.pi / 2)       # el centro de la imagen es el norte (+Y)
    env = nt.nodes.new("ShaderNodeTexEnvironment")
    env.image = bpy.data.images.load(str(Z["datos"] / "luz" / "cielo.hdr"))
    nt.links.new(co.outputs["Generated"], mapa.inputs["Vector"])
    nt.links.new(mapa.outputs[0], env.inputs["Vector"])
    fondo = nt.nodes["Background"]
    nt.links.new(env.outputs[0], fondo.inputs["Color"])

    col = np.array(leer(Z["trabajo"] / "cielo.json")["sol"])
    fuerza = float(col @ [0.2126, 0.7152, 0.0722])
    lamp = bpy.data.lights.new("sol", "SUN")
    lamp.energy, lamp.color, lamp.angle = fuerza, tuple(col / fuerza), math.radians(0.53)
    sol = bpy.data.objects.new("sol", lamp)
    sol.rotation_euler = Vector(hacia_sol(Z)).to_track_quat("Z", "Y").to_euler()
    esc.collection.objects.link(sol)
    return solidos, sol, fondo


# ------------------------------------------------------------------ sondas
def posiciones(r):
    n = [int(math.floor((r["hasta"][i] - r["desde"][i]) / r["paso"][i] + 1e-6)) + 1 for i in range(3)]
    z, y, x = np.meshgrid(*[r["desde"][i] + np.arange(n[i]) * r["paso"][i] for i in (2, 1, 0)], indexing="ij")
    return n, al_mundo(Z, np.stack([x, y, z], -1).reshape(-1, 3))


def validas(solidos, P):
    """Fuera las sondas metidas en paredes o bajo el suelo: demasiados rayos salen dando en el dorso de una cara."""
    verts, caras, base = [], [], 0
    for me, M in solidos:
        v = np.empty(len(me.vertices) * 3, np.float32)
        me.vertices.foreach_get("co", v)
        M = np.array(M)
        verts.extend((v.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]).tolist())
        caras.extend([base + i for i in pl.vertices] for pl in me.polygons)
        base += len(me.vertices)
    arbol = BVHTree.FromPolygons(verts, caras)
    dirs = [d for d in CARAS] + [Vector((i, j, k)).normalized() for i in (-1, 1) for j in (-1, 1) for k in (-1, 1)]
    ok = np.ones(len(P), bool)
    for q, p in enumerate(P):
        o = Vector(p)
        toca = dorso = 0
        for d in dirs:
            hit, normal, _, dist = arbol.ray_cast(o, d, 60)
            if hit is not None:
                toca += 1
                dorso += normal.dot(d) > 0
                if dist < 0.08:
                    dorso += 1
        ok[q] = not (dorso >= 3 and dorso > 0.35 * toca)
    return ok


def cubos(P, imagen_destino):
    """Un cubito de 2 cm por sonda, invisible para los demás rayos; cada cara, un píxel de la imagen."""
    n = len(P)
    alto = imagen_destino.size[1]
    verts, uv = np.empty((n, 6, 4, 3), np.float32), np.empty((n, 6, 4, 2), np.float32)
    k = np.arange(n * 6).reshape(n, 6)
    esq = np.array([(0, 0), (1, 0), (1, 1), (0, 1)], np.float32)
    for f, c in enumerate(CARAS):
        a = Vector((c.y, c.z, c.x))
        b = c.cross(a)
        for v, (s, t) in enumerate(esq):
            verts[:, f, v] = P + np.array(c * 0.01 + a * float(0.02 * s - 0.01) + b * float(0.02 * t - 0.01), np.float32)
            uv[:, f, v, 0] = (k[:, f] % ANCHO + s) / ANCHO
            uv[:, f, v, 1] = (k[:, f] // ANCHO + t) / alto
    me = bpy.data.meshes.new("sondas")
    me.from_pydata(verts.reshape(-1, 3).tolist(), [], np.arange(n * 24).reshape(-1, 4).tolist())
    me.uv_layers.new().data.foreach_set("uv", uv.reshape(-1))
    m = bpy.data.materials.new("sonda")
    m.use_nodes = True
    t = m.node_tree.nodes.new("ShaderNodeTexImage")
    t.image = imagen_destino
    m.node_tree.nodes.active = t
    me.materials.append(m)
    o = bpy.data.objects.new("sondas", me)
    bpy.context.scene.collection.objects.link(o)
    for a in ("diffuse", "glossy", "transmission", "volume_scatter", "shadow"):     # sin ningún rayo, Cycles la saca de la escena y hornea negro
        setattr(o, "visible_" + a, False)
    for x in bpy.context.scene.collection.objects:
        x.select_set(x == o)
    bpy.context.view_layer.objects.active = o
    return o


def hornear_bloque(P, muestras, pasada):
    alto = math.ceil(len(P) * 6 / ANCHO)
    im = bpy.data.images.new("sondas", ANCHO, alto, float_buffer=True)
    o = cubos(P, im)
    bpy.context.scene.cycles.samples = muestras
    bpy.ops.object.bake(type="DIFFUSE", pass_filter={pasada}, margin=0, use_clear=True)
    a = np.empty(ANCHO * alto * 4, np.float32)
    im.pixels.foreach_get(a)
    me = o.data
    bpy.data.objects.remove(o)
    bpy.data.meshes.remove(me)
    bpy.data.images.remove(im)
    return a.reshape(-1, 4)[: len(P) * 6, :3].reshape(len(P), 6, 3)


def calibrar():
    """En un cielo blanco sin nada, la cara de arriba debe dar 1 (E = pi) y con el sol, energia*seno/pi."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    esc = bpy.context.scene
    esc.render.engine = "CYCLES"
    esc.world = bpy.data.worlds.new("blanco")
    esc.world.use_nodes = True
    esc.world.node_tree.nodes["Background"].inputs["Color"].default_value = (1, 1, 1, 1)
    P = np.array([[0, 0, 5.0]])
    cielo = hornear_bloque(P, 256, "DIRECT")[0, :, 0]
    esc.world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0
    lamp = bpy.data.lights.new("s", "SUN")
    lamp.energy = 6
    sol = bpy.data.objects.new("s", lamp)
    esc.collection.objects.link(sol)
    arriba = float(hornear_bloque(P, 64, "DIRECT")[0, 4, 0])
    decir(f"calibración: cielo blanco, caras {np.round(cielo, 3)} (esperado 1); sol de frente {arriba:.3f} (esperado {6 / math.pi:.3f})")
    assert abs(cielo - 1).max() < 0.03 and abs(arriba - 6 / math.pi) < 0.03, "el horneado no mide lo que se cree"


def sondas():
    calibrar()
    solidos, sol, fondo = montar()
    for r in Z["rejillas"]:
        n, P = posiciones(r)
        fv = Z["trabajo"] / f"{r['nombre']}_validas.npy"
        if not fv.exists():
            np.save(fv, validas(solidos, P))
        ok = np.load(fv)
        vivos = np.flatnonzero(ok)
        decir(f"rejilla {r['nombre']}: {n} = {len(P)} sondas, {len(vivos)} al aire")
        for i in range(0, len(vivos), BLOQUE):
            f = Z["trabajo"] / f"{r['nombre']}_{i // BLOQUE:02d}.npz"
            if f.exists():
                continue
            t = time.time()
            Q = P[vivos[i: i + BLOQUE]]
            sol.hide_render = True                                   # solo cielo: lo directo
            directo = hornear_bloque(Q, Z["muestras"][r["nombre"]], "DIRECT")
            sol.hide_render = False                                  # sol y cielo: los rebotes
            indirecto = hornear_bloque(Q, Z["muestras"][r["nombre"]], "INDIRECT")
            np.savez(f.with_suffix(".tmp.npz"), idx=vivos[i: i + BLOQUE], directo=directo, indirecto=indirecto)
            f.with_suffix(".tmp.npz").replace(f)
            decir(f"  bloque {i // BLOQUE}: {len(Q)} sondas en {time.time() - t:.0f} s")


# ------------------------------------------------------------------ vistas de control
def vistas():
    montar()
    esc = bpy.context.scene
    esc.cycles.samples = 96
    esc.cycles.use_denoising = True
    esc.render.resolution_x, esc.render.resolution_y = 640, 360
    esc.view_settings.view_transform = "Raw"
    vl = bpy.context.view_layer
    vl.use_pass_position = vl.use_pass_normal = vl.use_pass_diffuse_color = vl.use_pass_diffuse_direct = vl.use_pass_z = True
    esc.use_nodes = True
    nt = esc.node_tree
    nt.nodes.clear()
    capas = nt.nodes.new("CompositorNodeRLayers")
    fo = nt.nodes.new("CompositorNodeOutputFile")
    fo.base_path = str(Z["trabajo"])
    fo.format.file_format, fo.format.color_depth = "OPEN_EXR", "32"
    fo.file_slots.clear()
    for paso in ("Image", "Position", "Normal", "DiffCol", "DiffDir", "Depth"):
        fo.file_slots.new(paso)
        nt.links.new(capas.outputs[paso], fo.inputs[paso])
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    esc.collection.objects.link(cam)
    esc.camera = cam
    mundo = esc.world
    negro = bpy.data.worlds.new("negro")
    negro.use_nodes = True
    negro.node_tree.nodes["Background"].inputs["Strength"].default_value = 0
    for nombre, v in Z["vistas"].items():
        ojo, mira = Vector(v[:3]), Vector(v[3:6])
        cam.location = ojo
        cam.rotation_euler = (mira - ojo).to_track_quat("-Z", "Y").to_euler()
        cam.data.angle = math.radians(v[6])
        for modo, w, muestras in (("todo", mundo, 96), ("sol", negro, 16)):
            esc.world, esc.cycles.samples = w, muestras
            esc.cycles.use_denoising = modo == "todo"
            for paso, s in zip(("Image", "Position", "Normal", "DiffCol", "DiffDir", "Depth"), fo.file_slots):
                s.path = f"v_{nombre}_{modo}_{paso}_"
            bpy.ops.render.render()
            a = {}
            for paso, s in zip(("Image", "Position", "Normal", "DiffCol", "DiffDir", "Depth"), fo.file_slots):
                f = Z["trabajo"] / f"{s.path}{esc.frame_current:04d}.exr"      # lo lee Blender: el OpenCV del sistema no abre EXR
                im = bpy.data.images.load(str(f))
                px = np.empty(len(im.pixels), np.float32)
                im.pixels.foreach_get(px)
                a[paso] = px.reshape(im.size[1], im.size[0], -1)[::-1, :, :3].copy()
                bpy.data.images.remove(im)
                f.unlink()
            np.savez_compressed(Z["trabajo"] / f"v_{nombre}_{modo}.npz", **a)
        decir("vista", nombre)


{"sondas": sondas, "vistas": vistas}[MODO]()
decir("fin")
