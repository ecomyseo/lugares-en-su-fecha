"""Utilidades de geometría y exportación para la pieza bethesda (se usa dentro de Blender)."""
import math
import random
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector, noise
from mathutils.geometry import tessellate_polygon

AQUI = Path(__file__).parent
ESCALA = {"sillar": 3.2, "moldura": 2.0, "granito": 2.0, "ladrillo": 2.4, "losa": 2.0, "asfalto": 4.0, "bronce": 1.2,
          "fundicion": 2.0, "caliza": 2.0, "hierro": 1.0, "banco": 1.0, "viga": 0.6, "talla": 1.0, "agua": 4.0, "chorro": 1.0,
          "minton_a": 4.0, "minton_b": 4.0}


class Malla:
    def __init__(self, nombre, mugre=True, base=0.0):
        self.nombre, self.mugre, self.base = nombre, mugre, base
        self.v, self.f = [], []          # f: (índices, uvs o None, ranura, suave)

    def add(self, pts):
        n = len(self.v)
        self.v += [tuple(p) for p in pts]
        return list(range(n, n + len(pts)))

    def cara(self, pts, mat, uv=None, suave=False):
        self.f.append((self.add(pts), uv, mat, suave))

    def caja(self, a, b, mat, ch=0.0, giro=0.0):
        """Caja de a=(x0,y0,z0) a b=(x1,y1,z1), con chaflán ch y giro (rad) sobre su centro."""
        c = [(a[i] + b[i]) / 2 for i in range(3)]
        h = [abs(b[i] - a[i]) / 2 for i in range(3)]
        ch = min(ch, min(h) * 0.8)
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=2.0)
        for v in bm.verts:
            v.co = Vector((v.co.x * h[0], v.co.y * h[1], v.co.z * h[2]))
        if ch > 0:
            bmesh.ops.bevel(bm, geom=bm.edges[:], offset=ch, segments=1, affect="EDGES", profile=0.5)
        bm.verts.ensure_lookup_table()
        co, si = math.cos(giro), math.sin(giro)
        ids = self.add([(c[0] + v.co.x * co - v.co.y * si, c[1] + v.co.x * si + v.co.y * co, c[2] + v.co.z) for v in bm.verts])
        bm.verts.index_update()
        for f in bm.faces:
            self.f.append(([ids[v.index] for v in f.verts], None, mat, False))
        bm.free()

    def torno(self, centro, perfil, mat, n=24, suave=True, fase=0.0):
        """Sólido de revolución: perfil [(r, z), ...] de abajo arriba."""
        cx, cy, cz = centro
        anillos = [self.add([(cx + r * math.cos(fase + k * math.tau / n), cy + r * math.sin(fase + k * math.tau / n), cz + z)
                             for k in range(n)]) for r, z in perfil]
        for i in range(len(perfil) - 1):
            for k in range(n):
                j = (k + 1) % n
                self.f.append(([anillos[i][k], anillos[i][j], anillos[i + 1][j], anillos[i + 1][k]], None, mat, suave))

    def prisma(self, ext, origen, ax, ay, fondo, mat, huecos=(), canto=None):
        """Polígono 2D (con huecos) en el plano origen + s*ax + t*ay, extruido «fondo» hacia ax x ay."""
        o, ax, ay = Vector(origen), Vector(ax), Vector(ay)
        nz = ax.cross(ay).normalized() * fondo
        aros = [list(ext)] + [list(h) for h in huecos]
        plano = [p for a in aros for p in a]
        tris = tessellate_polygon([[Vector((p[0], p[1], 0)) for p in a] for a in aros])
        atras = self.add([o + ax * s + ay * t for s, t in plano])
        delante = self.add([o + ax * s + ay * t + nz for s, t in plano])
        for t in tris:
            a, b, c = (Vector((*plano[i], 0)) for i in t)
            if (b - a).cross(c - a).z < 0:
                t = t[::-1]
            self.f.append(([delante[i] for i in t], None, mat, False))
            self.f.append(([atras[i] for i in t[::-1]], None, mat, False))
        base = 0
        for k, a in enumerate(aros):
            area = sum(a[i - 1][0] * a[i][1] - a[i][0] * a[i - 1][1] for i in range(len(a)))
            giro = (area > 0) == (k == 0)
            for i in range(len(a)):
                p, q = base + i, base + (i + 1) % len(a)
                if not giro:
                    p, q = q, p
                self.f.append(([atras[p], atras[q], delante[q], delante[p]], None, canto or mat, False))
            base += len(a)

    def tubo(self, puntos, r, mat, n=8, suave=True):
        pts = [Vector(p) for p in puntos]
        aros = []
        for i, p in enumerate(pts):
            d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
            u = d.cross(Vector((0, 0, 1)) if abs(d.z) < 0.9 else Vector((1, 0, 0))).normalized()
            w = d.cross(u)
            rr = r[i] if isinstance(r, (list, tuple)) else r
            aros.append(self.add([p + (u * math.cos(k * math.tau / n) + w * math.sin(k * math.tau / n)) * rr for k in range(n)]))
        for a, b in zip(aros, aros[1:]):
            for k in range(n):
                j = (k + 1) % n
                self.f.append(([a[k], b[k], b[j], a[j]], None, mat, suave))

    def objeto(self):
        me = bpy.data.meshes.new(self.nombre)
        me.from_pydata(self.v, [], [f[0] for f in self.f])
        me.update()
        ranuras = []
        for f in self.f:
            if f[2] not in ranuras:
                ranuras.append(f[2])
        for r in ranuras:
            me.materials.append(bpy.data.materials.get("beth_" + r) or bpy.data.materials.new("beth_" + r))
        me.uv_layers.new(name="UVMap")
        me.color_attributes.new("Col", "FLOAT_COLOR", "CORNER")
        uvl, col = me.uv_layers["UVMap"], me.color_attributes["Col"]
        me.color_attributes.active_color = col
        for p, (ids, uv, mat, suave) in zip(me.polygons, self.f):
            p.material_index = ranuras.index(mat)
            p.use_smooth = suave
            n = p.normal
            e = ESCALA.get(mat, 2.0)
            for k, li in enumerate(p.loop_indices):
                co = me.vertices[me.loops[li].vertex_index].co
                if uv:
                    uvl.data[li].uv = uv[k]
                elif abs(n.z) > 0.7:
                    uvl.data[li].uv = (co.x / e, co.y / e)
                else:
                    t = Vector((-n.y, n.x, 0)).normalized()
                    uvl.data[li].uv = (co.dot(t) / e, co.z / e)
                c = 1.0
                if self.mugre and mat not in ("agua", "chorro", "minton_a", "minton_b"):
                    m = noise.noise(co * 0.35) * 0.5 + noise.noise(co * 1.7) * 0.25
                    pie = max(0.0, 1.0 - (co.z - self.base) / 0.9)
                    c = min(1.0, max(0.45, 0.92 + m * 0.5 - 0.3 * pie - (0.12 if n.z < -0.5 else 0.0)))
                col.data[li].color = (c, c * 0.99, c * 0.96, 1.0)
        ob = bpy.data.objects.new(self.nombre, me)
        bpy.context.scene.collection.objects.link(ob)
        return ob


def exporta(ob, lods=(0.25, 0.05)):
    """Exporta el objeto y sus niveles; devuelve el número de triángulos del LOD0 y de niveles."""
    tris = sum(len(p.vertices) - 2 for p in ob.data.polygons)

    def saca(o, nombre):
        bpy.ops.object.select_all(action="DESELECT")
        o.select_set(True)
        bpy.context.view_layer.objects.active = o
        bpy.ops.export_scene.gltf(filepath=str(AQUI / f"{nombre}.glb"), export_format="GLB", use_selection=True, export_yup=True,
                                  export_image_format="NONE", export_normals=True, export_texcoords=True, export_apply=True,
                                  export_materials="EXPORT", export_vertex_color="ACTIVE", export_all_vertex_colors=False)

    saca(ob, ob.name)
    n = 1
    if tris > 1500:
        for i, r in enumerate(lods, 1):
            o = ob.copy()
            o.data = ob.data.copy()
            bpy.context.scene.collection.objects.link(o)
            m = o.modifiers.new("d", "DECIMATE")
            m.ratio = r
            saca(o, f"{ob.name}_lod{i}")
            bpy.data.objects.remove(o)
            n += 1
    return tris, n


def arco(cx, z0, r, n=16, a0=math.pi, a1=0.0):
    return [(cx + r * math.cos(a0 + (a1 - a0) * i / n), z0 + r * math.sin(a0 + (a1 - a0) * i / n)) for i in range(n + 1)]
