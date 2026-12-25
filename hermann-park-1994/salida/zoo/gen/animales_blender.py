"""Blender: cada GLB de objaverse -> malla ligera con color por esquina (gen/animales/<nombre>.npz: V (n,3) con z arriba, F (m,3), C (m,3,3) lineal).

    blender -b -t 2 --factory-startup -P animales_blender.py
"""
import glob
import sys
from pathlib import Path

import bpy
import numpy as np

GLB = "D:/dev/verrazano-1980_dl/objaverse/glb/"
SAL = Path("D:/dev/hermann-park-1994/salida/zoo/gen/animales")
SAL.mkdir(exist_ok=True)
QUIERO = {"elefante": ("2aeeb895", 3200), "leon": ("96b2b3cb", 3200), "tigre": ("733afd85", 2600), "tortuga": ("b70b5012", 900),
          "gorila": ("d8df49f0", 1600), "camello": ("db9ab7d6", 1600), "antilope": ("d2fffe5d", 700), "rinoceronte": ("7e969586", 2200), "oso": ("ce0d5eb8", 1500),
          "pato": ("1ef90928", 350), "bisonte": ("f506b096", 1500)}


def imagen(mat):
    """(píxeles lineales-sRGB HxWx4 o None, color base)"""
    if not mat or not mat.use_nodes:
        return None, np.array([.5, .5, .5])
    nodos = mat.node_tree.nodes
    bsdf = next((n for n in nodos if n.type == "BSDF_PRINCIPLED"), None)
    base = np.array(bsdf.inputs["Base Color"].default_value[:3]) if bsdf else np.array([1.0, 1, 1])
    tex = None
    if bsdf and bsdf.inputs["Base Color"].is_linked:
        pila = [bsdf.inputs["Base Color"].links[0].from_node]
        while pila:
            n = pila.pop()
            if n.type == "TEX_IMAGE":
                tex = n.image
                break
            pila += [l.from_node for i in n.inputs for l in i.links]
        base = np.array([1.0, 1, 1])
    if tex is None:
        tex = next((n.image for n in nodos if n.type == "TEX_IMAGE" and n.image and n.image.colorspace_settings.name == "sRGB"), None)
        if tex is not None:
            base = np.array([1.0, 1, 1])
    if tex is None or not tex.size[0]:
        return None, base
    w, h = tex.size
    a = np.empty(w * h * 4, np.float32)
    tex.pixels.foreach_get(a)
    return a.reshape(h, w, 4), base


SOLO = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
for nombre, (uid, tope) in QUIERO.items():
    if SOLO and nombre not in SOLO:
        continue
    f = glob.glob(GLB + uid + "*.glb")
    if not f:
        print("FALTA", nombre)
        continue
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=f[0])
    bpy.context.scene.frame_set(int(bpy.context.scene.frame_start))
    mallas = [o for o in bpy.context.scene.objects if o.type == "MESH" and not o.name.startswith("Icosphere")]
    total = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in mallas)
    VV, FF, CC, n0 = [], [], [], 0
    for o in mallas:
        w = o.modifiers.new("s", "WELD")
        w.merge_threshold = 1e-4 * max(o.dimensions)
        if total > tope:
            m = o.modifiers.new("d", "DECIMATE")
            m.ratio = tope / total
        ev = o.evaluated_get(bpy.context.evaluated_depsgraph_get())
        me = ev.to_mesh()
        me.calc_loop_triangles()
        if not len(me.loop_triangles):
            continue
        V = np.array([ev.matrix_world @ v.co for v in me.vertices])
        uv = np.array([d.uv for d in me.uv_layers.active.data]) if me.uv_layers.active else None
        cache = {}
        F, C = [], []
        for t in me.loop_triangles:
            mi = t.material_index
            if mi not in cache:
                cache[mi] = imagen(me.materials[mi] if mi < len(me.materials) else None)
            px, base = cache[mi]
            if px is not None and uv is not None:
                h, w = px.shape[:2]
                q = uv[list(t.loops)]
                q = q * .8 + q.mean(0) * .2
                col = px[((q[:, 1] % 1) * (h - 1)).astype(int), ((q[:, 0] % 1) * (w - 1)).astype(int), :3]
                col = np.where(col <= .04045, col / 12.92, ((col + .055) / 1.055) ** 2.4) * base
            else:
                col = np.tile(base, (3, 1))
            F.append([v + n0 for v in t.vertices])
            C.append(col)
        VV.append(V)
        FF += F
        CC += C
        n0 += len(V)
        ev.to_mesh_clear()
    V = np.concatenate(VV)
    np.savez_compressed(SAL / f"{nombre}.npz", V=V, F=np.array(FF), C=np.array(CC))
    print("ANIMAL", nombre, len(FF), "dim", np.round(V.max(0) - V.min(0), 2).tolist(), "color", np.round(np.array(CC).mean((0, 1)), 3).tolist(), flush=True)
