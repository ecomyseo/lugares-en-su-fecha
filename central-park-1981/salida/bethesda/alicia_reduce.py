"""Alicia (9,9 M de triángulos, 410 MB): se reduce con numpy por rejilla de vértices ANTES de Blender, que con el original pasaba de 11 GB.
python alicia_reduce.py          -> <tmp>/alicia.npz   (menos de 1 M de triángulos, z arriba, alto 1)
blender -b -t 2 -P alicia_reduce.py  -> <tmp>/alicia.blend para est_hacer.py"""
import json
import struct
import sys

import numpy as np

sys.path.insert(0, str(__import__("pathlib").Path(__file__).parent))
from est_lista import FUENTES, GLB, TMP


def reduce():
    with open(GLB / f"{FUENTES['alicia']}.glb", "rb") as f:
        f.seek(12)
        n = struct.unpack("<I4x", f.read(8))[0]
        j = json.loads(f.read(n))
        base = 20 + n + 8

        def lee(i):
            a = j["accessors"][i]
            v = j["bufferViews"][a["bufferView"]]
            t = {5126: np.float32, 5125: np.uint32, 5123: np.uint16, 5121: np.uint8}[a["componentType"]]
            k = {"SCALAR": 1, "VEC3": 3, "VEC4": 4}[a["type"]]
            paso = v.get("byteStride", 0)
            tam = np.dtype(t).itemsize * k
            f.seek(base + v.get("byteOffset", 0) + a.get("byteOffset", 0))
            if paso and paso != tam:
                crudo = np.frombuffer(f.read(paso * (a["count"] - 1) + tam), np.uint8)
                filas = np.arange(a["count"])[:, None] * paso + np.arange(tam)
                return crudo[filas].view(t).reshape(a["count"], k)
            return np.frombuffer(f.read(tam * a["count"]), t).reshape(a["count"], k)

        def matriz(nodo):
            if "matrix" in nodo:
                return np.array(nodo["matrix"], float).reshape(4, 4).T
            m = np.eye(4)
            x, y, z, w = nodo.get("rotation", (0, 0, 0, 1))
            m[:3, :3] = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                                  [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                                  [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]) @ np.diag(nodo.get("scale", (1, 1, 1)))
            m[:3, 3] = nodo.get("translation", (0, 0, 0))
            return m

        piezas = []

        def baja(i, padre):
            nodo = j["nodes"][i]
            m = padre @ matriz(nodo)
            if "mesh" in nodo:
                piezas.extend((p, m) for p in j["meshes"][nodo["mesh"]]["primitives"])
            for h in nodo.get("children", []):
                baja(h, m)

        for r in j["scenes"][j.get("scene", 0)]["nodes"]:
            baja(r, np.eye(4))

        lo, hi = np.full(3, 1e9), np.full(3, -1e9)
        for p, m in piezas:
            v = lee(p["attributes"]["POSITION"]) @ m[:3, :3].T + m[:3, 3]
            lo, hi = np.minimum(lo, v.min(0)), np.maximum(hi, v.max(0))
        celda = (hi - lo).max() / 500.0
        claves, pos, col, tris = [], [], [], []
        total = 0
        for p, m in piezas:
            v = (lee(p["attributes"]["POSITION"]) @ m[:3, :3].T + m[:3, 3]).astype(np.float32)
            c = lee(p["attributes"]["COLOR_0"])[:, :3].astype(np.float32)
            q = ((v - lo) / celda).astype(np.int64)
            clave = (q[:, 0] << 40) | (q[:, 1] << 20) | q[:, 2]
            t = lee(p["indices"]).reshape(-1, 3).astype(np.int64) if "indices" in p else np.arange(len(v)).reshape(-1, 3)
            k = clave[t]
            buenos = (k[:, 0] != k[:, 1]) & (k[:, 1] != k[:, 2]) & (k[:, 0] != k[:, 2])
            tris.append(k[buenos])
            u, ind = np.unique(clave, return_inverse=True)
            suma = np.zeros((len(u), 7))
            np.add.at(suma, ind, np.c_[v, c, np.ones(len(v))])
            claves.append(u)
            pos.append(suma)
            total += len(t)
    u, ind = np.unique(np.concatenate(claves), return_inverse=True)
    suma = np.zeros((len(u), 7))
    np.add.at(suma, ind, np.concatenate(pos))
    v = suma[:, :3] / suma[:, 6:]
    c = suma[:, 3:6] / suma[:, 6:]
    t = np.searchsorted(u, np.concatenate(tris))
    _, primero = np.unique(np.sort(t, axis=1), axis=0, return_index=True)
    t = t[np.sort(primero)]
    v = np.c_[v[:, 0], -v[:, 2], v[:, 1]]           # glTF (y arriba) -> Blender (z arriba)
    a, b = v.min(0), v.max(0)
    v = (v - np.array([(a[0] + b[0]) / 2, (a[1] + b[1]) / 2, a[2]])) / (b[2] - a[2])
    TMP.mkdir(parents=True, exist_ok=True)
    np.savez(TMP / "alicia.npz", v=v.astype(np.float32), t=t.astype(np.int32), c=c.astype(np.float32))
    print("de", total, "a", len(t), "triángulos,", len(v), "vértices; color", c.min().round(2), c.max().round(2))


def a_blend():
    import bpy

    d = np.load(TMP / "alicia.npz")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    me = bpy.data.meshes.new("alto")
    me.from_pydata(d["v"].tolist(), [], d["t"].tolist())
    me.update()
    col = me.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
    col.data.foreach_set("color", np.c_[d["c"], np.ones(len(d["c"]))].astype(np.float32).ravel())
    m = bpy.data.materials.new("alto")
    m.use_nodes = True
    a = m.node_tree.nodes.new("ShaderNodeAttribute")
    a.attribute_name = "Col"
    m.node_tree.links.new(a.outputs["Color"], m.node_tree.nodes["Principled BSDF"].inputs["Base Color"])
    me.materials.append(m)
    bpy.context.scene.collection.objects.link(bpy.data.objects.new("alto", me))
    bpy.ops.wm.save_as_mainfile(filepath=str(TMP / "alicia.blend"))
    print("LISTO alicia.blend", len(me.polygons))


if "bpy" in sys.modules or "--" in sys.argv or sys.argv[0].lower().endswith("blender.exe"):
    a_blend()
else:
    reduce()
