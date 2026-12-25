"""Constructor de mallas (caras con UV y ranura, orientadas hacia `out`) y exportación a glb. Lo usan vehículos y calle."""
import math

import numpy as np


class Malla:
    def __init__(self):
        self.v, self.f, self.uv, self.mat = [], [], [], []
        self.nor, self.dat = [], []          # por cara: normales de cada esquina (o None) y seis datos para el material

    def cara(self, pts, mat, uv=None, out=None, normales=None, datos=None):
        pts = [tuple(float(c) for c in p) for p in pts]
        uv = list(uv) if uv is not None else [(0.0, 0.0)] * len(pts)
        if out is not None:
            n = np.zeros(3)
            for i, a in enumerate(pts):                     # Newell
                b = pts[(i + 1) % len(pts)]
                n += ((a[1] - b[1]) * (a[2] + b[2]), (a[2] - b[2]) * (a[0] + b[0]), (a[0] - b[0]) * (a[1] + b[1]))
            if np.dot(n, out) < 0:
                pts, uv = pts[::-1], uv[::-1]
                normales = normales[::-1] if normales is not None else None
        self.nor.append(normales)
        self.dat.append(datos)
        k = len(self.v)
        self.v += pts
        self.f.append(list(range(k, k + len(pts))))
        self.uv.append(uv)
        self.mat.append(mat)

    def caja(self, c, dim, mat, uv=(0, 0, 1, 1), giro=0.0, suelo=True):
        cx, cy, cz = c
        a, b, h = (d / 2 for d in dim)
        co, si = math.cos(giro), math.sin(giro)

        def p(x, y, z):
            return (cx + x * co - y * si, cy + x * si + y * co, cz + z)

        u0, v0, u1, v1 = uv
        q = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
        for nx, ny in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            tx, ty = -ny, nx
            esq = [(nx * a + tx * s * (a if tx else 0), ny * b + ty * s * (b if ty else 0)) for s in (-1, 1)]
            pts = [p(*esq[0], -h), p(*esq[1], -h), p(*esq[1], h), p(*esq[0], h)]
            self.cara(pts, mat, q, (nx * co - ny * si, nx * si + ny * co, 0))
        self.cara([p(-a, -b, h), p(a, -b, h), p(a, b, h), p(-a, b, h)], mat, q, (0, 0, 1))
        if suelo:
            self.cara([p(-a, -b, -h), p(a, -b, -h), p(a, b, -h), p(-a, b, -h)], mat, q, (0, 0, -1))

    def tubo(self, camino, r, mat, lados=6, uv=None, r2=None, tapas=False):
        """Prisma a lo largo de una polilínea; r2 = radio al final (ahusado). uv = (u0, v0, u1, v1) o un punto repetido."""
        P = [np.array(p, float) for p in camino]
        anillos = []
        for i, p in enumerate(P):
            d = P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]
            d /= np.linalg.norm(d) + 1e-9
            u = np.cross(d, (0, 0, 1) if abs(d[2]) < 0.9 else (1, 0, 0))
            u /= np.linalg.norm(u)
            w = np.cross(d, u)
            rr = r if r2 is None else r + (r2 - r) * i / (len(P) - 1)
            anillos.append([p + rr * (math.cos(t) * u + math.sin(t) * w)
                            for t in (2 * math.pi * (k + 0.5) / lados for k in range(lados))])
        u0, v0, u1, v1 = uv if uv else (0, 0, 1, 1)
        for i in range(len(P) - 1):
            a, b = anillos[i], anillos[i + 1]
            for k in range(lados):
                j = (k + 1) % lados
                q = [a[k], a[j], b[j], b[k]]
                out = np.mean(q, axis=0) - (P[i] + P[i + 1]) / 2
                s, t = u0 + (u1 - u0) * k / lados, u0 + (u1 - u0) * (k + 1) / lados
                self.cara(q, mat, [(s, v0), (t, v0), (t, v1), (s, v1)], out)
        if tapas:
            for i, j in ((0, 1), (-1, -2)):
                self.cara(anillos[i], mat, [(u0, v0)] * lados, P[i] - P[j])

    def barra(self, camino, grueso, alto, mat, uv=None):
        """Barra de sección rectangular biselada (parachoques) a lo largo de una polilínea casi horizontal."""
        sec = [(-0.5, -0.5), (0.25, -0.5), (0.5, -0.28), (0.5, 0.28), (0.25, 0.5), (-0.5, 0.5)]
        P = [np.array(p, float) for p in camino]
        centro = np.mean(P, axis=0)
        anillos = []
        for i, p in enumerate(P):
            d = P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]
            n = np.array((d[1], -d[0], 0.0))
            n /= np.linalg.norm(n) + 1e-9
            if len(P) > 2 and np.dot(n, P[len(P) // 2] - centro) < 0:
                anillos.append([p - n * a * grueso + (0, 0, b * alto) for a, b in sec])
            else:
                anillos.append([p + n * a * grueso + (0, 0, b * alto) for a, b in sec])
        u = (uv[0], uv[1]) if uv else (0, 0)
        for i in range(len(P) - 1):
            a, b = anillos[i], anillos[i + 1]
            for k in range(len(sec)):
                j = (k + 1) % len(sec)
                q = [a[k], a[j], b[j], b[k]]
                self.cara(q, mat, [u] * 4, np.mean(q, axis=0) - (P[i] + P[i + 1]) / 2)
        for i, j in ((0, 1), (-1, -2)):
            self.cara(anillos[i], mat, [u] * len(sec), P[i] - P[j])

    def disco(self, c, r, normal, mat, uv, lados=12, aro=None):
        n = np.array(normal, float)
        n /= np.linalg.norm(n)
        u = np.cross((0, 0, 1) if abs(n[2]) < 0.9 else (1, 0, 0), n)
        u /= np.linalg.norm(u)
        w = np.cross(n, u)
        c = np.array(c, float)
        ang = [2 * math.pi * k / lados for k in range(lados)]
        pts = [c + r * (math.cos(t) * u + math.sin(t) * w) for t in ang]
        u0, v0, u1, v1 = uv
        self.cara(pts, mat, [((u0 + u1) / 2 + math.cos(t) * (u1 - u0) / 2, (v0 + v1) / 2 + math.sin(t) * (v1 - v0) / 2)
                             for t in ang], n)
        if aro:
            self.tubo([p + n * 0.004 for p in pts] + [pts[0] + n * 0.004, pts[1] + n * 0.004], r * 0.13, aro, 3)

    def triangulos(self):
        return sum(len(f) - 2 for f in self.f)


def exportar(m, nombre, carpeta, suave=38):
    """Malla -> objeto de Blender -> <carpeta>/<nombre>.glb. Devuelve los triángulos."""
    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True)
    me = bpy.data.meshes.new(nombre)
    propias = any(n is not None for n in m.nor) or any(d is not None for d in m.dat)
    if propias:                                   # vértices soldados a mano: el orden de las esquinas no cambia y las normales casan
        idx, vs, fs, quita = {}, [], [], []
        for i, f in enumerate(m.f):
            q = []
            for k in f:
                c = tuple(round(x / 0.0012) for x in m.v[k])
                if c not in idx:
                    idx[c] = len(vs)
                    vs.append(m.v[k])
                q.append(idx[c])
            buenas = [k for k in range(len(q)) if q[k] != q[k - 1]]
            if len({q[k] for k in buenas}) < 3 or len({q[k] for k in buenas}) != len(buenas):
                quita.append(i)
                continue
            fs.append([q[k] for k in buenas])
            m.uv[i] = [m.uv[i][k] for k in buenas]
            if m.nor[i] is not None:
                m.nor[i] = [m.nor[i][k] for k in buenas]
        quita = set(quita)
        m.v, m.f = vs, fs
        for campo in ("uv", "mat", "nor", "dat"):
            setattr(m, campo, [x for i, x in enumerate(getattr(m, campo)) if i not in quita])
    me.from_pydata(m.v, [], m.f)
    ranuras = []
    for r in m.mat:
        if r not in ranuras:
            ranuras.append(r)
    for r in ranuras:
        me.materials.append(bpy.data.materials.get(r) or bpy.data.materials.new(r))
    capa = me.uv_layers.new(name="UVMap")
    planas = [c for uv in m.uv for t in uv for c in t]
    capa.data.foreach_set("uv", np.array(planas, np.float32))
    if any(d is not None for d in m.dat):         # tres canales de más: (a, b), (c, d), (e, f). La v se guarda al revés, como la lee Unreal
        for n in range(3):
            c = me.uv_layers.new(name=f"Datos{n}")
            c.data.foreach_set("uv", np.array([x for f, d in zip(m.f, m.dat) for _ in f
                                               for x in ((d[2 * n], 1 - d[2 * n + 1]) if d is not None else (0.0, 1.0))], np.float32))
        me.uv_layers.active = capa
    me.polygons.foreach_set("material_index", np.array([ranuras.index(r) for r in m.mat], np.int32))
    me.polygons.foreach_set("use_smooth", np.ones(len(m.f), bool))
    if not propias:
        import bmesh
        bm = bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0015)
        bm.to_mesh(me)
        bm.free()
    me.set_sharp_from_angle(angle=math.radians(suave))
    if any(n is not None for n in m.nor):
        me.update()
        q = np.zeros(len(me.loops) * 3, np.float32)
        me.corner_normals.foreach_get("vector", q)
        q = q.reshape(-1, 3)
        k = 0
        for f, n in zip(m.f, m.nor):
            if n is not None:
                q[k:k + len(f)] = n
            k += len(f)
        me.normals_split_custom_set(q / np.maximum(np.linalg.norm(q, axis=1, keepdims=True), 1e-6))
    ob = bpy.data.objects.new(nombre, me)
    bpy.context.scene.collection.objects.link(ob)
    me.calc_loop_triangles()
    n = len(me.loop_triangles)
    bpy.ops.export_scene.gltf(filepath=str(carpeta / f"{nombre}.glb"), export_format="GLB", export_yup=True,
                              export_apply=True)
    return n
