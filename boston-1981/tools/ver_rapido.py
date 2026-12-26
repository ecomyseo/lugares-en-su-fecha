"""blender/ver.py con un lector de GLB propio (numpy), que carga cientos de mallas en segundos. Mismos argumentos.

    blender -b -t 3 --factory-startup -P tools/ver_rapido.py -- salida.jpg --piezas ... --desde ... --hacia ...
"""
from pathlib import Path

fuente = (Path(__file__).resolve().parents[1] / 'blender/ver.py').read_text(encoding='utf-8')
a = fuente.index('def cargar(fich):')
b = fuente.index('CAJA = [float(v)', a)
NUEVO = '''def cargar(fich):
    import struct
    d = Path(fich).read_bytes()
    n = struct.unpack_from("<I", d, 12)[0]
    j = json.loads(d[20:20 + n])
    base = 28 + n
    TIPO = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
    ANCHO = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}

    def lee(i):
        x = j["accessors"][i]
        v = j["bufferViews"][x["bufferView"]]
        t, k, cuantos = TIPO[x["componentType"]], ANCHO[x["type"]], x["count"]
        ini = base + v.get("byteOffset", 0) + x.get("byteOffset", 0)
        paso = v.get("byteStride") or t().itemsize * k
        crudo = np.frombuffer(d, np.uint8, (cuantos - 1) * paso + t().itemsize * k, ini)
        r = np.lib.stride_tricks.as_strided(crudo, (cuantos, t().itemsize * k), (paso, 1)).copy().view(t).reshape(cuantos, k)
        return r.astype(np.float32) / np.iinfo(t).max if x.get("normalized") else r

    def matriz(nodo):
        if "matrix" in nodo:
            return Matrix(np.array(nodo["matrix"], float).reshape(4, 4).T.tolist())
        q = nodo.get("rotation", [0, 0, 0, 1])
        from mathutils import Quaternion
        return Matrix.LocRotScale(Vector(nodo.get("translation", [0, 0, 0])), Quaternion((q[3], q[0], q[1], q[2])), Vector(nodo.get("scale", [1, 1, 1])))

    C = Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
    out = []
    pila = [(i, Matrix()) for i in j["scenes"][j.get("scene", 0)]["nodes"]]
    while pila:
        i, padre = pila.pop()
        nodo = j["nodes"][i]
        m = padre @ matriz(nodo)
        pila += [(h, m) for h in nodo.get("children", [])]
        if "mesh" not in nodo:
            continue
        for pr in j["meshes"][nodo["mesh"]]["primitives"]:
            at = pr["attributes"]
            P = lee(at["POSITION"]).astype(np.float32)
            F = lee(pr["indices"]).reshape(-1).astype(np.int32) if "indices" in pr else np.arange(len(P), dtype=np.int32)
            me = bpy.data.meshes.new(Path(fich).stem)
            me.vertices.add(len(P))
            me.vertices.foreach_set("co", P.reshape(-1))
            me.loops.add(len(F))
            me.loops.foreach_set("vertex_index", F)
            me.polygons.add(len(F) // 3)
            me.polygons.foreach_set("loop_start", np.arange(0, len(F), 3, dtype=np.int32))
            if "TEXCOORD_0" in at:
                uv = lee(at["TEXCOORD_0"]).astype(np.float32)[F]
                uv[:, 1] = 1 - uv[:, 1]
                me.uv_layers.new(name="UVMap").data.foreach_set("uv", uv.reshape(-1))
            col = np.ones((len(P), 4), np.float32)
            if "COLOR_0" in at:
                c = lee(at["COLOR_0"])
                col[:, :c.shape[1]] = c
            me.color_attributes.new("Color", "FLOAT_COLOR", "POINT").data.foreach_set("color", col.reshape(-1))
            me.update(calc_edges=True)
            nom = j["materials"][pr["material"]]["name"] if "material" in pr else "?"
            me.materials.append(material(nom.split(".")[0]))
            out.append((me, C @ m @ C.inverted()))
            me.transform(C)
    return out


'''
exec(compile(fuente[:a] + NUEVO + fuente[b:], 'ver_rapido', 'exec'))
