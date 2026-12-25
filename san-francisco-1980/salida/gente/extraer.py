"""blender -b -t 3 --factory-startup -P extraer.py [-- anim | nombres...]
Saca de cada avatar (en postura de reposo) tres mallas reducidas con sus pesos y huesos -> DL/npz/<avatar>.npz,
y de cada animación las matrices en el mundo de los huesos, fotograma a fotograma -> DL/npz/anim_<nombre>.npz."""
import sys
from pathlib import Path

import bmesh
import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
from bajar import ANIMS, AVATARES  # noqa: E402  (sin requests en Blender: se protege abajo)

DL = Path("D:/dev/san-francisco-1980_dl/gente")
(DL / "npz").mkdir(exist_ok=True)
OBJETIVO = (7600, 1900, 460)


def importar(f):
    antes = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=str(f))
    return list(set(bpy.data.objects) - antes)


def avatar(n):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    objs = importar(DL / n / "modelo.fbx")
    arm = next(o for o in objs if o.type == "ARMATURE")
    mallas = [o for o in objs if o.type == "MESH"]
    mallas = [o for o in mallas if "poly" not in o.name.lower()] or mallas
    mallas.sort(key=lambda o: -len(o.data.polygons))
    ob = mallas[0]
    arm.animation_data_clear()
    arm.data.pose_position = "REST"
    bpy.context.view_layer.update()
    huesos = list(arm.data.bones)
    nombres = [b.name for b in huesos]
    padres = [nombres.index(b.parent.name) if b.parent else -1 for b in huesos]
    R = np.array([np.array(arm.matrix_world @ b.matrix_local) for b in huesos])
    clase = []
    for s in ob.material_slots:
        m = s.material.name.lower()
        clase.append(2 if "opacity" in m else 1 if "head" in m else 0)
    grupos = [g.name for g in ob.vertex_groups]
    # grupo que protege cabeza y manos al reducir
    prot = {i for i, g in enumerate(grupos) if any(k in g for k in ("Head", "Neck", "Hand", "Finger", "Jaw", "Lip", "Eye", "Cheek", "Brow", "Nose", "Mouth", "Lid"))}
    res = {"huesos": np.array(nombres), "padres": np.array(padres), "reposo": R, "clases": np.array(clase)}
    total = sum(len(p.vertices) - 2 for p in ob.data.polygons)
    M = ob.matrix_world.copy()
    for lod, objetivo in enumerate(OBJETIVO):
        c = ob.copy()
        c.data = ob.data.copy()
        bpy.context.scene.collection.objects.link(c)
        for md in list(c.modifiers):
            c.modifiers.remove(md)
        bpy.context.view_layer.objects.active = c
        for o in bpy.context.selected_objects:
            o.select_set(False)
        c.select_set(True)
        if c.data.shape_keys:
            c.shape_key_clear()
        bm = bmesh.new()
        bm.from_mesh(c.data)
        bmesh.ops.triangulate(bm, faces=bm.faces)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0003 / max(M.to_scale()))
        bm.to_mesh(c.data)
        bm.free()
        g = c.vertex_groups.new(name="_resto")
        for v in c.data.vertices:
            w = sum(x.weight for x in v.groups if x.group in prot)
            g.add([v.index], max(0.0, 1.0 - w), "REPLACE")
        nt = len(c.data.polygons)
        if nt > objetivo:
            md = c.modifiers.new("d", "DECIMATE")
            md.ratio = objetivo / nt
            if lod < 1:
                md.vertex_group = "_resto"
                md.vertex_group_factor = 2.0
            md.use_collapse_triangulate = True
            bpy.ops.object.modifier_apply(modifier="d")
        me = c.data
        V = np.array([tuple(M @ v.co) for v in me.vertices])
        uvc = me.uv_layers.active.data
        F, UV, MAT = [], [], []
        for p in me.polygons:
            ls = list(p.loop_indices)
            for k in range(1, len(ls) - 1):
                tri = (ls[0], ls[k], ls[k + 1])
                F.append([me.loops[i].vertex_index for i in tri])
                UV.append([tuple(uvc[i].uv) for i in tri])
                MAT.append(clase[p.material_index])
        W = np.zeros((len(V), 4), np.float32)
        J = np.zeros((len(V), 4), np.int16)
        nom = [g_.name for g_ in c.vertex_groups]
        for v in me.vertices:
            gs = sorted(((x.weight, nombres.index(nom[x.group])) for x in v.groups if nom[x.group] in nombres), reverse=True)[:4]
            tot = sum(w for w, _ in gs) or 1.0
            for k, (w, j) in enumerate(gs):
                W[v.index, k], J[v.index, k] = w / tot, j
        res |= {f"V{lod}": V, f"F{lod}": np.array(F), f"UV{lod}": np.array(UV), f"M{lod}": np.array(MAT), f"W{lod}": W, f"J{lod}": J}
        bpy.data.objects.remove(c)
    np.savez_compressed(DL / "npz" / f"{n}.npz", **res)
    z = res["V0"][:, 2]
    print("AVATAR", n, "original", total, "->", [len(res[f"F{k}"]) for k in range(3)], "alto %.2f" % (z.max() - z.min()),
          "huesos", len(nombres), flush=True)


def animacion(n):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    objs = importar(DL / "anim" / f"{n}.fbx")
    a = next(o for o in objs if o.type == "ARMATURE")
    i0, i1 = a.animation_data.action.frame_range
    nombres = [b.name for b in a.pose.bones]
    paso = 1 if "walk" in n else max(1, int((i1 - i0) // 40))
    fr = np.arange(int(i0), int(i1) + 1, paso)
    Q = []
    for f in fr:
        bpy.context.scene.frame_set(int(f))
        Q.append([np.array(a.matrix_world @ pb.matrix) for pb in a.pose.bones])
    reposo = [np.array(a.matrix_world @ b.matrix_local) for b in a.data.bones]
    np.savez_compressed(DL / "npz" / f"anim_{n}.npz", huesos=np.array(nombres), Q=np.array(Q), reposo=np.array(reposo),
                        reposo_nombres=np.array([b.name for b in a.data.bones]), fps=bpy.context.scene.render.fps, paso=paso)
    print("ANIM", n, len(fr), "fotogramas, rango", i0, i1, flush=True)


solo = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
for n in ANIMS:
    if (not solo or "anim" in solo) and (DL / "anim" / f"{n}.fbx").exists() and not (DL / "npz" / f"anim_{n}.npz").exists():
        animacion(n)
for n in AVATARES:
    if (DL / n / "modelo.fbx").exists() and ((not solo and not (DL / "npz" / f"{n}.npz").exists()) or n in solo):
        try:
            avatar(n)
        except Exception as e:
            import traceback
            traceback.print_exc()
            print("FALLO", n, e, flush=True)
