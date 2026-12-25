"""Blender: los tres perros (Objaverse, CC BY) en tres niveles, con sus UV y texturas.

    blender -b -t 2 --factory-startup -P perros_blender.py

Sale perros/<nombre>.npz (V<n>, F<n>, UV<n> por esquina, M<n> material de cada triángulo) y tex/<nombre>_<m>.png.
"""
import glob
from pathlib import Path

import bpy
import numpy as np

AQUI = Path("D:/dev/hermann-park-1994/salida/gente")
(AQUI / "perros").mkdir(exist_ok=True)
MODELOS = {"perro_canela": "a89b49b3", "perro_negro": "b21b9753", "perro_blanco": "8a495827"}


def textura(mat):
    n = next((x for x in mat.node_tree.nodes if x.type == "BSDF_PRINCIPLED"), None) if mat and mat.use_nodes else None
    pila = [n.inputs["Base Color"].links[0].from_node] if n and n.inputs["Base Color"].is_linked else []
    while pila:
        x = pila.pop()
        if x.type == "TEX_IMAGE":
            return x.image
        pila += [l.from_node for i in x.inputs for l in i.links]
    return None


for nombre, uid in MODELOS.items():
    f = glob.glob(f"D:/dev/verrazano-1980_dl/objaverse/glb/{uid}*.glb")[0]
    datos = {}
    for nivel, tope in enumerate((6000, 2000, 600)):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=f)
        bpy.context.scene.frame_set(int(bpy.context.scene.frame_start))
        mallas = [o for o in bpy.context.scene.objects if o.type == "MESH" and not o.name.startswith("Icosphere")]
        total = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in mallas)
        VV, FF, UU, MM, n0, mats = [], [], [], [], 0, []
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
            uv = np.array([d.uv for d in me.uv_layers.active.data]) if me.uv_layers.active else np.zeros((len(me.loops), 2))
            for t in me.loop_triangles:
                mat = me.materials[t.material_index] if me.materials else None
                clave = mat.name if mat else ""
                if clave not in mats:
                    mats.append(clave)
                    k = len(mats) - 1
                    if nivel == 0:
                        im = textura(mat)
                        if im is not None and im.size[0]:
                            im = im.copy()
                            if max(im.size) > 1024:
                                im.scale(1024, 1024)
                            im.file_format = "PNG"
                            im.filepath_raw = str(AQUI / "tex" / f"{nombre}_{k}.png")
                            im.save()
                        else:
                            bsdf = next((x for x in mat.node_tree.nodes if x.type == "BSDF_PRINCIPLED"), None)
                            c = np.array(bsdf.inputs["Base Color"].default_value[:3]) if bsdf else np.array([.3, .3, .3])
                            c = np.where(c <= .0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - .055)
                            im = bpy.data.images.new("c", 8, 8)
                            im.pixels.foreach_set(np.tile(np.append(c, 1), 64).astype(np.float32))
                            im.file_format = "PNG"
                            im.filepath_raw = str(AQUI / "tex" / f"{nombre}_{k}.png")
                            im.save()
                        print("MATERIAL", nombre, k, clave)
                FF.append([v + n0 for v in t.vertices])
                UU.append(uv[list(t.loops)])
                MM.append(mats.index(clave))
            VV.append(V)
            n0 += len(V)
            ev.to_mesh_clear()
        V = np.concatenate(VV)
        datos[f"V{nivel}"], datos[f"F{nivel}"], datos[f"UV{nivel}"], datos[f"M{nivel}"] = V, np.array(FF), np.array(UU), np.array(MM)
        print("PERRO", nombre, nivel, len(FF), "dim", np.round(V.max(0) - V.min(0), 2).tolist())
    np.savez_compressed(AQUI / "perros" / f"{nombre}.npz", **datos)
