"""Bloques de escollera: cinco piedras de cantera con las aristas matadas, en tres niveles, repartidas por la orilla y por la isla de la torre.

    blender -b -t 2 -P blender/rocas.py      (después de blender/suelo_malla.py: sustituye sus rocas en salida/suelo/instancias.json)
"""
import json
import math
import os
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Vector, kdtree

RAIZ = Path(__file__).resolve().parent.parent
SAL = Path(os.environ.get("SUELO_SAL", RAIZ / "salida" / "suelo"))
CLASES = 5

bpy.ops.wm.read_factory_settings(use_empty=True)
mat = bpy.data.materials.new("suelo_roca")
mat.use_nodes = True


def bloque(v, nivel):
    g = np.random.default_rng(700 + v)
    medidas = np.array([1.0, g.uniform(0.68, 0.9), g.uniform(0.5, 0.72)]) * g.uniform(0.62, 0.74)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=2.0)
    for q in bm.verts:
        q.co = Vector([float(q.co[i] * medidas[i] * g.uniform(0.86, 1.12)) for i in range(3)])
    n_cortes = (9, 9, 4)[nivel]
    for k in range(9):
        n = g.normal(size=3)
        n[2] *= 0.8
        n /= np.linalg.norm(n)
        lejos = max(float(np.dot(n, np.array(q.co))) for q in bm.verts)
        d = lejos * g.uniform(0.68, 0.9)
        if k >= n_cortes:
            continue
        geo = bm.verts[:] + bm.edges[:] + bm.faces[:]
        bmesh.ops.bisect_plane(bm, geom=geo, plane_co=Vector(n * d), plane_no=Vector(n), clear_outer=True)
        bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if e.is_boundary], sides=0)
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=0.03)
    bmesh.ops.dissolve_limit(bm, angle_limit=math.radians(4), verts=bm.verts[:], edges=bm.edges[:])
    if nivel == 0:
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=0.045, segments=2, profile=0.6, affect="EDGES", clamp_overlap=True)
        for q in bm.verts:                                 # nada es plano del todo
            s = sum(math.sin(float(q.co[i]) * f + v * 1.7 + i) for i, f in enumerate((7.1, 6.3, 8.7)))
            q.co += q.co.normalized() * 0.010 * s
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    uv = bm.loops.layers.uv.new("UVMap")
    col = bm.loops.layers.color.new("Color")
    for f in bm.faces:
        f.smooth = nivel == 0
        e = max(range(3), key=lambda i: abs(f.normal[i]))
        a, b = [i for i in range(3) if i != e]
        tono = 0.80 + 0.12 * math.sin(f.normal[0] * 5 + f.normal[1] * 9 + v)
        for l in f.loops:
            l[uv].uv = ((l.vert.co[a] + v * 1.3) / 2.2, (l.vert.co[b] + e * 0.7) / 2.2)
            k = tono * (0.62 + 0.38 * min(max(float(l.vert.co[2]) / 0.5 + 0.7, 0), 1))   # abajo, entre piedras, menos luz
            l[col] = (k, k * 0.985, k * 0.95, 1)
    nombre = f"roca_{v}" + ("" if nivel == 0 else f"_lod{nivel}")
    me = bpy.data.meshes.new(nombre)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mat)
    ob = bpy.data.objects.new(nombre, me)
    bpy.context.scene.collection.objects.link(ob)
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    if nivel == 0:
        bpy.ops.object.shade_smooth_by_angle(angle=math.radians(38))
    bpy.ops.export_scene.gltf(filepath=str(SAL / f"{nombre}.glb"), use_selection=True, export_yup=True, export_image_format="NONE",
                              export_vertex_color="ACTIVE", export_normals=True, export_apply=True)
    return len(me.polygons)


print("ROCAS triángulos", [[bloque(v, n) for n in range(3)] for v in range(CLASES)])

rng = np.random.default_rng(1980)
base = np.load(SAL / "_trabajo" / "trabajo.npz", allow_pickle=True)["rocas"].astype(float)      # x, y, z, giro, escala, clase
arbol = kdtree.KDTree(len(base))
for i, p in enumerate(base):
    arbol.insert((p[0], p[1], 0), i)
arbol.balance()
todas = [[x, y, z + 0.1, a, e] for x, y, z, a, e, _ in base]
for x, y, *_ in base:                                       # entre los bloques grandes, otros menores que tapan los huecos
    for _ in range(2):
        px, py = x + rng.uniform(-1.1, 1.1), y + rng.uniform(-1.1, 1.1)
        cerca = [(base[i][2], 1 / (d + 0.15)) for _, i, d in arbol.find_n((px, py, 0), 4)]
        z = sum(h * w for h, w in cerca) / sum(w for _, w in cerca)
        todas.append([px, py, z + rng.uniform(-0.05, 0.3), rng.uniform(0, 360), rng.uniform(0.38, 0.85)])

# isla de la torre de Brooklyn (la de Staten Island queda a más de un kilómetro: basta su talud)
t = json.loads((RAIZ / "salida" / "puente" / "_trabajo" / "meta.json").read_text(encoding="utf-8"))["torre"]
ca, sa = math.cos(math.radians(t["ang"])), math.sin(math.radians(t["ang"]))
for _ in range(1150):
    w, e = rng.uniform(0, 2 * math.pi), rng.random()
    c, s = math.cos(w), math.sin(w)
    f = np.interp(e, [0, 0.62, 0.86, 1], [1.23, 1.05, 0.95, 0.86])
    z = np.interp(e, [0, 0.62, 0.86, 1], [-0.5, 1.75, 2.05, 1.6])
    x, y = 24.0 * math.copysign(abs(c) ** 0.45, c) * f, 39.0 * math.copysign(abs(s) ** 0.45, s) * f
    todas.append([t["T1"][0] + x * ca - y * sa, t["T1"][1] + x * sa + y * ca, z + rng.uniform(-0.1, 0.25), rng.uniform(0, 360), rng.uniform(0.7, 1.5)])

I = json.loads((SAL / "instancias.json").read_text(encoding="utf-8"))
for k in [k for k in I["mallas"] if k.startswith("roca_")]:
    del I["mallas"][k], I["instancias"][k]
for v in range(CLASES):
    I["mallas"][f"roca_{v}"] = {"lods": 3, "colision": "ninguna", "sombra": True, "distancia_max": 900, "pantallas": [1.0, 0.12, 0.03]}
    I["instancias"][f"roca_{v}"] = []
for x, y, z, a, e in todas:
    I["instancias"][f"roca_{int(rng.integers(CLASES))}"].append([round(float(x), 2), round(float(y), 2), round(float(z), 2), round(float(a), 1), round(float(e), 2)])
(SAL / "instancias.json").write_text(json.dumps(I), encoding="utf-8")
print("ROCAS colocadas", len(todas))
