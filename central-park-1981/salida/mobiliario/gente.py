"""blender -b -t 2 -P gente.py [-- figura...] : avatares de Microsoft Rocketbox (MIT) puestos en postura con sus animaciones
y reducidos a tres niveles -> gente_<nn>.glb, gente.json (postura de cada una) y materiales_gente.json.
+x = hacia donde mira; pie en el origen (sentados: origen en el suelo bajo la cadera, asiento a 0,47 m)."""
import json
import math
import struct
import sys
import time
import urllib.request
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix

AQUI = Path(__file__).parent
DL = Path("D:/dev/central-park-1981_mob/rb")
BASE = "https://raw.githubusercontent.com/microsoft/Microsoft-Rocketbox/master/"
ANIM = "Assets/Animations/all_animations_max_motextr_static/"
ASIENTO = 0.47

# figura: (avatar, animación, fracción del ciclo, postura)
F = []


def _f(av, anim, t, post):
    F.append((av, anim, t, post))


for av, t in (("Male_Adult_01", 0.1), ("Male_Adult_05", 0.4), ("Male_Adult_13", 0.7), ("Female_Adult_02", 0.2),
              ("Female_Adult_07", 0.6), ("Female_Adult_11", 0.35), ("Business_Male_03", 0.8), ("Male_Adult_20", 0.15)):
    s = "f" if av.startswith(("Female", "Business_Female")) else "m"
    _f(av, f"{s}_idle_neutral_0{1 + len(F) % 4}", t, "pie")
for av, t in (("Male_Adult_02", 0.0), ("Male_Adult_06", 0.25), ("Male_Adult_08", 0.5), ("Female_Adult_01", 0.1),
              ("Female_Adult_04", 0.35), ("Female_Adult_09", 0.6), ("Male_Adult_07", 0.75), ("Female_Adult_14", 0.85)):
    s = "f" if av.startswith("Female") else "m"
    _f(av, f"{s}_walk_neutral_0{1 + len(F) % 2}", t, "anda")
for av, anim in (("Male_Adult_03", "m_sit_chair_idle_neutral_01"), ("Male_Adult_10", "m_sit_chair_idle_neutral_02"),
                 ("Male_Adult_12", "m_sit_chair_idle_relaxed_01"), ("Female_Adult_05", "f_sit_chair_idle_neutral_01"),
                 ("Business_Female_03", "f_sit_chair_idle_neutral_02"), ("Female_Adult_01", "f_sit_chair_idle_relaxed_01"),
                 ("Male_Adult_13", "m_sit_chair_idle_look_around"), ("Female_Adult_11", "f_sit_chair_idle_look_around")):
    _f(av, anim, 0.3, "sentado")
_f("Sports_Male_04", "m_run_slow_01", 0.2, "corre")
_f("Male_Adult_10", "m_run_slow_02", 0.55, "corre")
_f("Female_Child_01", "f_walk_neutral_01", 0.4, "anda")
_f("Male_Child_01", "m_idle_neutral_01", 0.5, "pie")
_f("Male_Child_02", "m_walk_neutral_01", 0.1, "anda")

(DL / "anim").mkdir(exist_ok=True)
rutas = {x["path"] for x in json.loads((DL / "rb.json").read_text())["tree"]}


def anim_fbx(nombre):
    for carpeta in (ANIM, ANIM.replace("_static", "_xy")):
        if carpeta + nombre + ".max.fbx" in rutas:
            ruta = carpeta + nombre + ".max.fbx"
            break
    else:
        raise KeyError(nombre)
    f = DL / "anim" / ruta.split("/")[-1]
    if not f.exists() or not f.stat().st_size:
        rq = urllib.request.Request(BASE + ruta.replace(" ", "%20"), headers={"User-Agent": "map-research/1.0"})
        with urllib.request.urlopen(rq, timeout=200) as r:
            f.write_bytes(r.read())
        time.sleep(1)
    return f


def importar(f):
    antes = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=str(f))
    return list(set(bpy.data.objects) - antes)


def copiar_postura(origen, destino):
    """Cada hueso del avatar toma el giro en el mundo del mismo hueso de la animación (sus reposos no coinciden);
    las longitudes son las del avatar y solo la pelvis copia la altura, a escala."""
    destino.animation_data_clear()
    orden = sorted(destino.pose.bones, key=lambda b: len(b.parent_recursive))
    alto = None
    for pb in orden:
        o = origen.pose.bones.get(pb.name)
        if o is None:
            continue
        giro = (origen.matrix_world @ o.matrix).to_quaternion()
        local = destino.matrix_world.to_quaternion().inverted() @ giro
        pos = pb.matrix.translation.copy()
        if pb.name.endswith("Pelvis"):
            reposo_o = (origen.matrix_world @ o.bone.head_local).z
            reposo_d = (destino.matrix_world @ pb.bone.head_local).z
            w = origen.matrix_world @ o.matrix.translation
            w.z *= reposo_d / max(reposo_o, 0.1)
            pos = destino.matrix_world.inverted() @ w
        pb.matrix = Matrix.LocRotScale(pos, local, None)
        bpy.context.view_layer.update()


def figura(k, av, anim, t, post):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    objs = importar(DL / av / "modelo.fbx")
    arm = next(o for o in objs if o.type == "ARMATURE")
    mallas = [o for o in objs if o.type == "MESH"]
    mallas = [o for o in mallas if "poly" not in o.name.lower()] or mallas
    mallas.sort(key=lambda o: -len(o.data.polygons))
    nuevos = importar(anim_fbx(anim))
    a2 = next(o for o in nuevos if o.type == "ARMATURE")
    i0, i1 = a2.animation_data.action.frame_range
    bpy.context.scene.frame_set(int(i0 + (i1 - i0) * t))
    bpy.context.view_layer.update()
    copiar_postura(a2, arm)
    for o in nuevos:
        bpy.data.objects.remove(o)
    dg = bpy.context.evaluated_depsgraph_get()
    V, caras, uvs, mats = [], [], [], []
    for o in mallas[:1]:                                   # la primera es la de más detalle
        ev = o.evaluated_get(dg)
        me = ev.to_mesh()
        M = o.matrix_world
        base = len(V)
        V += [tuple(M @ v.co) for v in me.vertices]
        capa = me.uv_layers.active.data
        for p in me.polygons:
            nombre = o.material_slots[p.material_index].material.name.lower()
            pelo = "opacity" in nombre
            cabeza = "head" in nombre
            uv = []
            for li in p.loop_indices:
                u, v = capa[li].uv
                uv.append((u, v))
            desp = math.floor(min(u for u, _ in uv) + 1e-4), math.floor(min(v for _, v in uv) + 1e-4)
            uv = [(min(max(u - desp[0], 0), 1), min(max(v - desp[1], 0), 1)) for u, v in uv]
            if not pelo:
                uv = [(u * 0.5 + (0.5 if cabeza else 0.0), v) for u, v in uv]
            caras.append([base + i for i in p.vertices])
            uvs.append(uv)
            mats.append(1 if pelo else 0)
        ev.to_mesh_clear()
    V = np.array(V)

    # el frente se saca de los pies (talón -> punta)
    def hueso(n):
        pb = next(b for b in arm.pose.bones if b.name.endswith(n))
        return np.array(arm.matrix_world @ pb.head)
    d = (hueso("L Toe0") - hueso("L Foot")) + (hueso("R Toe0") - hueso("R Foot"))
    g = -math.atan2(d[1], d[0])
    c, s = math.cos(g), math.sin(g)
    cadera = hueso("Pelvis")
    pies = (hueso("L Foot") + hueso("R Foot")) / 2
    centro = cadera if post == "sentado" else np.array((cadera[0], cadera[1], 0))
    X = V[:, 0] - centro[0]
    Y = V[:, 1] - centro[1]
    V = np.column_stack([X * c - Y * s, X * s + Y * c, V[:, 2] - V[:, 2].min()])
    if post == "sentado":
        # las nalgas (vértices bajo la cadera) se apoyan en el asiento
        zc = V[(np.abs(V[:, 0]) < 0.08) & (np.abs(V[:, 1]) < 0.16), 2].min()
        V[:, 2] += ASIENTO - zc - 0.02
        hueco = max(0.0, float(V[:, 2].min()))             # pies en el aire: se estira la pierna hasta el suelo
        V[:, 2] -= hueco * np.clip(1 - V[:, 2] / ASIENTO, 0, 1) * (ASIENTO / (ASIENTO - hueco))
        V[V[:, 2] < 0.0, 2] = 0.0
    nombre = f"gente_{k:02d}"
    tris = []
    for lod, objetivo in enumerate((5200, 1300, 320)):
        me = bpy.data.meshes.new(nombre)
        me.from_pydata(V.tolist(), [], caras)
        capa = me.uv_layers.new(name="UVMap").data
        li = 0
        for p, uv, m in zip(me.polygons, uvs, mats):
            for j, l in enumerate(p.loop_indices):
                capa[l].uv = uv[j]
        for suf in ("", "_o"):
            mt = bpy.data.materials.get(f"mob_gente_{av}{suf}") or bpy.data.materials.new(f"mob_gente_{av}{suf}")
            me.materials.append(mt)
        me.polygons.foreach_set("material_index", mats)
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
        ob = bpy.data.objects.new(nombre, me)
        bpy.context.scene.collection.objects.link(ob)
        bpy.context.view_layer.objects.active = ob
        for o in bpy.context.selected_objects:
            o.select_set(False)
        ob.select_set(True)
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.mesh.remove_doubles(threshold=0.0005)
        bpy.ops.object.mode_set(mode="OBJECT")
        total = sum(len(p.vertices) - 2 for p in me.polygons)
        if total > objetivo:
            md = ob.modifiers.new("d", "DECIMATE")
            md.ratio = objetivo / total
        bpy.ops.export_scene.gltf(filepath=str(AQUI / (nombre + (f"_lod{lod}" if lod else "") + ".glb")), export_format="GLB",
                                  use_selection=True, export_yup=True, export_apply=True, export_image_format="NONE",
                                  export_materials="EXPORT")
        tris.append(min(total, objetivo))
        bpy.data.objects.remove(ob)
    return {"nombre": nombre, "avatar": av, "postura": post, "tris": tris,
            "alto": round(float(V[:, 2].max()), 2), "frente": round(float(V[:, 0].max()), 2)}


solo = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
hechas = json.loads((AQUI / "gente.json").read_text()) if (AQUI / "gente.json").exists() and solo else []
mats = {}
for k, (av, anim, t, post) in enumerate(F):
    if solo and str(k) not in solo:
        continue
    try:
        r = figura(k, av, anim, t, post)
    except Exception as e:
        print("FALLO", k, av, anim, repr(e), flush=True)
        continue
    hechas = [h for h in hechas if h["nombre"] != r["nombre"]] + [r]
    print("FIGURA", k, r, flush=True)
for av in {x[0] for x in F}:
    mats[f"mob_gente_{av}"] = {"tipo": "opaco", "color": f"tex/gente_{av}.png", "rugosidad": 0.85, "metal": 0.0}
    pelo = AQUI / "tex" / f"gente_{av}_o.png"
    mats[f"mob_gente_{av}_o"] = ({"tipo": "recortado", "color": f"tex/gente_{av}_o.png", "rugosidad": 0.8, "metal": 0.0}
                                 if pelo.exists() else {"tipo": "opaco", "color": f"tex/gente_{av}.png", "rugosidad": 0.85})
(AQUI / "gente.json").write_text(json.dumps(hechas, indent=1), encoding="utf-8")
(AQUI / "materiales_gente.json").write_text(json.dumps(mats, indent=1), encoding="utf-8")
print("GENTE", len(hechas))
