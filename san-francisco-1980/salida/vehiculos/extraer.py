"""Blender: lee los coches de Central Park (solo lectura), los reduce a tres niveles y los guarda en _trabajo/<modelo>.npz.

    blender -b -t 3 -P extraer.py

Cada npz: por nivel k, p_k (tri,3,3), n_k (tri,3,3), uv_k (tri,3,2), g_k (tri): 0 detalle (atlas), 1 pintura, 2 cristal.
La pintura es lo que el atlas marca con alfa (igual que hace el juego de Central Park).
"""
import json
from pathlib import Path

import bpy
import numpy as np

AQUI = Path(__file__).resolve().parent
CP = Path("D:/dev/central-park-1981/salida/vehiculos")
MODELOS = ["coche_diplomat", "coche_fairmont", "coche_cutlass", "coche_newyorker", "coche_matador", "coche_monaco", "coche_corolla", "coche_ranchera", "coche_madera",
           "coche_datsun", "coche_escarabajo", "coche_elcamino", "furgon_volkswagen", "furgon_chevy", "camioneta_gmc", "camion_reparto"]
OBJETIVO = [4600, 1200, 300]
mats = json.loads((CP / "materiales.json").read_text(encoding="utf-8"))


def alfa(ranura):
    f = mats.get(ranura, {}).get("color")
    if not isinstance(f, str):
        return None
    im = bpy.data.images.load(str(CP / f))
    w, h = im.size
    a = np.empty(w * h * 4, np.float32)
    im.pixels.foreach_get(a)
    bpy.data.images.remove(im)
    return a[3::4].reshape(h, w)


def leer(ob):
    me = ob.data
    me.calc_loop_triangles()
    n = len(me.loop_triangles)
    li = np.empty(n * 3, np.int32)
    me.loop_triangles.foreach_get("loops", li)
    co = np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get("co", co)
    vi = np.empty(len(me.loops), np.int32)
    me.loops.foreach_get("vertex_index", vi)
    m = np.array(ob.matrix_world)
    p = co.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3]
    nor = np.empty(len(me.loops) * 3, np.float32)
    me.corner_normals.foreach_get("vector", nor)
    nm = np.linalg.inv(m[:3, :3]).T
    nor = nor.reshape(-1, 3) @ nm.T
    nor /= np.maximum(np.linalg.norm(nor, axis=1, keepdims=True), 1e-9)
    uv = np.zeros(len(me.loops) * 2, np.float32)
    if me.uv_layers.active:
        me.uv_layers.active.uv.foreach_get("vector", uv)
    return p[vi[li]].reshape(n, 3, 3), nor[li].reshape(n, 3, 3), uv.reshape(-1, 2)[li].reshape(n, 3, 2)


for nombre in MODELOS:
    f = CP / f"{nombre}.glb"
    if not f.exists():
        print("FALTA", nombre)
        continue
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(f))
    obs = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    bpy.ops.object.select_all(action="DESELECT")
    for o in obs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]
    if len(obs) > 1:
        bpy.ops.object.join()
    ob = bpy.context.view_layer.objects.active
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.separate(type="MATERIAL")
    bpy.ops.object.mode_set(mode="OBJECT")
    partes = []
    for o in [o for o in bpy.context.scene.objects if o.type == "MESH"]:
        o.data.calc_loop_triangles()
        ranura = o.data.materials[0].name.split(".")[0]
        partes.append((o, ranura, len(o.data.loop_triangles)))
    total = sum(t for _, _, t in partes)
    salida, ranura_atlas = {}, None
    mascaras = {r: alfa(r) for _, r, _ in partes}
    for k, obj in enumerate(OBJETIVO):
        P, N, U, G = [], [], [], []
        for o, ranura, t in partes:
            c = o.copy()
            c.data = o.data.copy()
            bpy.context.scene.collection.objects.link(c)
            r = min(1.0, obj / total)
            if r < 0.999 and t > 24:
                md = c.modifiers.new("d", "DECIMATE")
                md.ratio = max(r, 24 / t)
                bpy.context.view_layer.objects.active = c
                bpy.ops.object.modifier_apply(modifier=md.name)
            p, n, uv = leer(c)
            cristal = ranura in ("veh_cristal", "veh_vidrio")
            g = np.full(len(p), 2 if cristal else 0, np.int8)
            a = mascaras[ranura]
            if not cristal:
                ranura_atlas = ranura
                if a is not None:
                    q = uv.mean(1) % 1.0
                    g[a[(q[:, 1] * a.shape[0]).astype(int), (q[:, 0] * a.shape[1]).astype(int)] > 0.5] = 1
            P.append(p), N.append(n), U.append(uv), G.append(g)
            bpy.data.objects.remove(c)
        salida[f"p{k}"], salida[f"n{k}"], salida[f"uv{k}"], salida[f"g{k}"] = (np.concatenate(v).astype(np.float32 if v is not G else np.int8) for v in (P, N, U, G))
    p = salida["p0"].reshape(-1, 3)
    np.savez_compressed(AQUI / "_trabajo" / f"{nombre}.npz", ranura=ranura_atlas, **salida)
    print("MODELO", nombre, total, [len(salida[f"g{k}"]) for k in range(3)], "pintura", int((salida["g0"] == 1).sum()), "caja", p.min(0).round(2), p.max(0).round(2), flush=True)
