"""Mallas del suelo de 1981 a partir de datos/suelo/capas.json y altura.npz (sin Blender).

    python -X utf8 tools/suelo_1981.py && python -X utf8 tools/suelo_malla.py     -> salida/suelo/

Calzadas 12 cm por debajo de aceras, con su bordillo de granito; muelle de sillería hasta el agua en toda la orilla; lámina del puerto.
"""
import collections
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from shapely import constrained_delaunay_triangles, set_precision
from scipy.spatial import cKDTree
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union
from shapely.geometry.polygon import orient

R = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(R / 'tools'))
sys.path.insert(0, str(R / 'blender'))
from cota import cota, agua  # noqa: E402
from kit import escribir_glb  # noqa: E402

SAL = R / 'salida/suelo'
PBR = Path(r'D:\dev\verrazano-1980_dl\pbr')
CELDA, HUNDE = 300, .12
# capa: (textura, metros por repetición)
DE = {'calzada': ('Asphalt031', 3.0), 'acera': ('concrete_pavement_02', 2.5), 'adoquin': ('cobblestone_floor_08', 2.0), 'ladrillo': ('Bricks101', 1.6),
      'hierba': ('Grass004', 2.5), 'patio': ('asphalt_04', 4.0), 'fondo': ('asphalt_02', 6.0), 'muelle': ('Planks021', 2.4),
      'granito': ('Granite002A', 1.5), 'solar': ('dirt', 3.5)}
SF = Path(r'D:\dev\san-francisco-1980\salida\suelo\tex')


def tapas():
    """Dos tapas sin rótulo en una sola textura: a la izquierda la de registro (redonda), a la derecha la rejilla."""
    from PIL import ImageDraw
    rng = np.random.default_rng(3)
    im = Image.fromarray(np.clip(rng.normal(88, 9, (512, 1024)), 0, 255).astype(np.uint8)).convert('RGB')
    d = ImageDraw.Draw(im)
    for r, c in ((250, 40), (232, 96), (196, 52)):
        d.ellipse((256 - r, 256 - r, 256 + r, 256 + r), outline=(c, c - 4, c - 8), width=9)
    for x in range(100, 420, 44):
        for y in range(100, 420, 44):
            if (x - 256) ** 2 + (y - 256) ** 2 < 170 ** 2:
                d.rectangle((x - 11, y - 11, x + 11, y + 11), outline=(120, 112, 104), width=5)
    d.rectangle((530, 20, 1004, 492), outline=(60, 54, 48), width=16)
    for x in range(570, 980, 56):
        d.rectangle((x, 60, x + 24, 452), fill=(6, 6, 6))
    return im


def materiales():
    (SAL / 'tex').mkdir(parents=True, exist_ok=True)
    m = {}
    for capa, (tex, lado) in DE.items():
        f = {}
        for clave, origen, suf in (('color', 'color', ''), ('normal', 'normal', '_n'), ('rugosidad', 'rugosidad', '_r')):
            o = PBR / tex / f'{origen}.jpg'
            if not o.exists():
                continue
            im = Image.open(o).convert('RGB').resize((1024, 1024), Image.LANCZOS)
            im.save(SAL / 'tex' / f'suelo_{capa}{suf}.jpg', quality=90)
            f[clave] = f'tex/suelo_{capa}{suf}.jpg'
            if clave == 'color':
                c = np.asarray(im, float) / 255
                f['media'] = [round(float(v), 4) for v in np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4).mean((0, 1))]
        if 'color' not in f:
            raise SystemExit(f'falta la textura {tex}')
        if capa in ('granito', 'hierba'):    # sus texturas de rugosidad son casi negras: brillaban como agua
            f['rugosidad'] = .9
        m[f'suelo_{capa}'] = dict(tipo='opaco', color_vertice=True, lado_m=lado, **f)
    # asfalto viejo, acera de losas y pintura: las texturas de San Francisco 1980 (solo se leen)
    for f in ('suelo_asfalto_a', 'suelo_asfalto_a_n', 'suelo_asfalto_a_r', 'suelo_asfalto_b', 'suelo_pintura', 'suelo_acera', 'suelo_acera_n'):
        Image.open(SF / f'{f}.png').save(SAL / 'tex' / f'{f}.png')
    asfalto = dict(tipo='suelo', a='suelo_asfalto_a', b='suelo_asfalto_b', ea=1.0, eb=.8, me=.46, grietas=.55, hojas=0.0, hojarasca=0.0, macro=.6,
                   losas=0, fuerza=1.15, pinta=0.0, color='tex/suelo_asfalto_a.png', normal='tex/suelo_asfalto_a_n.png',
                   rugosidad='tex/suelo_asfalto_a_r.png', color_vertice=True, tinte=[2.16, 1.971, 1.755])
    m['suelo_calzada'] = asfalto
    m['suelo_parche'] = dict(asfalto, me=.6, grietas=0.0, macro=.35, fuerza=.8)
    m['suelo_acera'] = dict(tipo='opaco', color='tex/suelo_acera.png', normal='tex/suelo_acera_n.png', rugosidad=.82, color_vertice=True, tinte=[1.12, 1.12, 1.12])
    m['suelo_pintura'] = dict(tipo='recortado', color='tex/suelo_pintura.png', rugosidad=.6, color_vertice=True)
    g = np.asarray(Image.open(SAL / 'tex/suelo_hierba.jpg'), float)
    gris = g @ (.3, .59, .11)
    g = (gris[..., None] + .5 * (g - gris[..., None])) * (1.02, .96, .92)
    Image.fromarray(np.clip(g, 0, 255).astype(np.uint8)).save(SAL / 'tex/suelo_cesped_viejo.jpg', quality=90)
    c = np.asarray(Image.open(SAL / 'tex/suelo_cesped_viejo.jpg'), float) / 255
    m['suelo_cesped_viejo'] = dict(m['suelo_hierba'], color='tex/suelo_cesped_viejo.jpg',
                                   media=[round(float(v), 4) for v in np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4).mean((0, 1))])
    tapas().save(SAL / 'tex' / 'suelo_hierro.png')
    m['suelo_hierro'] = dict(tipo='opaco', color='tex/suelo_hierro.png', rugosidad=.5, metal=.5, color_vertice=True)
    m['suelo_agua'] = dict(tipo='agua', color=[.018, .045, .05], rugosidad=.05)
    return m


class Malla:
    def __init__(self):
        self.p = collections.defaultdict(list)   # (celda, ranura) -> triángulos (3, 3), normales, uv, color

    def mete(self, ranura, tri, normal, uv, tono=1.0):
        c = tri.mean(0)
        tono = np.broadcast_to(np.asarray(tono, float), (3,))
        self.p[((int(np.floor(c[0] / CELDA)), int(np.floor(c[1] / CELDA))), ranura)].append((tri, normal, uv, tono))


def losa(m, ranura, poligonos, lado, dz, paso, tono=1.0, giro=None):
    for anillos in poligonos:
        g = Polygon(anillos[0], anillos[1:]).buffer(0)
        if g.is_empty:
            continue
        x0, y0, x1, y1 = g.bounds
        for x in np.arange(np.floor(x0 / paso) * paso, x1, paso):
            col = g.intersection(box(x, y0, x + paso, y1))
            if col.is_empty:
                continue
            cy0, cy1 = col.bounds[1], col.bounds[3]
            for y in np.arange(np.floor(cy0 / paso) * paso, cy1, paso):
                trozo = col.intersection(box(x, y, x + paso, y + paso))
                for p in getattr(trozo, 'geoms', [trozo]):
                    if p.geom_type != 'Polygon' or p.area < .02:
                        continue
                    for t in constrained_delaunay_triangles(p).geoms:
                        q = np.array(t.exterior.coords)[:3]
                        u, v = q[1] - q[0], q[2] - q[0]
                        if u[0] * v[1] - u[1] * v[0] < 0:
                            q = q[::-1]
                        z = cota(q[:, 0], q[:, 1]) + dz
                        tri = np.c_[q, z]
                        nx = (cota(q[:, 0] - .8, q[:, 1]) - cota(q[:, 0] + .8, q[:, 1])) / 1.6
                        ny = (cota(q[:, 0], q[:, 1] - .8) - cota(q[:, 0], q[:, 1] + .8)) / 1.6
                        n = np.c_[nx, ny, np.ones(3)]
                        if ranura == 'suelo_muelle':
                            n = np.tile((0, 0, 1.), (3, 1))
                        m.mete(ranura, tri, n / np.linalg.norm(n, axis=1, keepdims=True), np.c_[q[:, 0], -q[:, 1]] / lado if giro is None else giro(q) / lado, tono)


def paramento(m, ranura, anillo, lado, arriba, abajo, paso=3.0, solo=None):
    """Cara vertical a lo largo de un anillo orientado (el interior queda a la izquierda): mira hacia fuera del polígono."""
    a = np.asarray(anillo, float)
    s = 0.0
    for p, q in zip(a[:-1], a[1:]):
        largo = float(np.hypot(*(q - p)))
        if largo < .05:
            continue
        fuera = np.array([q[1] - p[1], p[0] - q[0]]) / largo
        k = max(1, int(np.ceil(largo / paso)))
        for i in range(k):
            u, v = p + (q - p) * i / k, p + (q - p) * (i + 1) / k
            if solo and not any(solo((u + v) / 2 + fuera * d) for d in (1.0, 2.5, 4.0)):
                continue
            zu, zv = arriba(u), arriba(v)
            su, sv = s + largo * i / k, s + largo * (i + 1) / k
            A, B_, C, D = (*u, abajo(u)), (*v, abajo(v)), (*v, zv), (*u, zu)
            for tri, uv in (((A, B_, C), ((su, A[2]), (sv, B_[2]), (sv, C[2]))), ((A, C, D), ((su, A[2]), (sv, C[2]), (su, D[2])))):
                uv = np.array(uv) * [1, -1] / lado
                m.mete(ranura, np.array(tri, float), np.tile((*fuera, 0), (3, 1)), uv)
        s += largo


PRINCIPALES = ('Commercial Street', 'Atlantic Avenue', 'North Washington Street', 'Cross Street')
DEL_PASEO = PRINCIPALES + ('Hanover Street', 'North Street', 'Salem Street', 'Charter Street', 'Prince Street', 'Richmond Street', 'Hull Street')


def marcas(m, calles, capas):
    """Raya doble amarilla en las de dos sentidos, pasos de dos rayas blancas en los cruces, tapas, rejillas y parches.

    Los pasos se ven en las fotos de 1975 de Commercial Street; la raya central, las tapas y los parches, sitio por sitio, son supuestos."""
    calzada = unary_union([Polygon(a[0], a[1:]).buffer(0) for a in capas['calzada']])
    ejes = [(c, LineString(c['eje'])) for c in calles if c['nombre'] in DEL_PASEO and c['tipo'] != 'service' and len(c['eje']) > 1]
    todos = [(c['nombre'], LineString(c['eje'])) for c in calles if c['tipo'] not in ('service', 'pedestrian') and len(c['eje']) > 1]
    cruces = []
    for c, l in ejes:
        for n, o in todos:
            if n != c['nombre'] and l.distance(o) < .5:
                for g in getattr(l.intersection(o.buffer(.6)), 'geoms', [l.intersection(o.buffer(.6))]):
                    if not g.is_empty:
                        cruces.append((c, l, l.project(g.centroid), o))
    junto = unary_union([l.interpolate(s).buffer(7) for c, l, s, o in cruces])

    def pon(ranura, g, lado, dz, tono, uv=None):
        g = set_precision(g.intersection(calzada), .02)
        polis = [p for p in getattr(g, 'geoms', [g]) if p.geom_type == 'Polygon' and p.area > .05]
        if polis:
            losa(m, ranura, [[list(p.exterior.coords), *[list(r.coords) for r in p.interiors]] for p in polis], lado, dz, 3.0, tono, uv)

    for c, l in ejes:
        if c['nombre'] in PRINCIPALES:
            for d in (-.11, .11):
                q = l.offset_curve(d)
                if not q.is_empty:
                    pon('suelo_pintura', q.buffer(.055, cap_style='flat').difference(junto), 2.0, -HUNDE + .010, (.52, .32, .03))
    hechos = []
    for c, l, s, o in cruces:
        fuera = 6.5
        for sentido in (-1, 1):
            base = s + sentido * fuera
            if not 1 < base < l.length - 4:
                continue
            p = np.array(l.interpolate(base).coords[0])
            if any(np.hypot(*(p - h)) < 6 for h in hechos):
                continue
            hechos.append(p)
            u = np.array(l.interpolate(base + .5).coords[0]) - np.array(l.interpolate(base - .5).coords[0])
            u /= np.linalg.norm(u)
            v = np.array([-u[1], u[0]]) * (c['ancho'] / 2 + .2)
            for k in (-1.2, 1.2):
                pon('suelo_pintura', LineString([p + u * k - v, p + u * k + v]).buffer(.15, cap_style='flat'), 2.0, -HUNDE + .012, (.6, .59, .55))

    r = np.random.default_rng(1981)
    for c, l in ejes:
        for s in np.arange(9, l.length - 4, 1.0):
            sorteo = r.random()
            if sorteo > .16:
                continue
            p = np.array(l.interpolate(s).coords[0])
            u = np.array(l.interpolate(s + .5).coords[0]) - np.array(l.interpolate(s - .5).coords[0])
            u /= max(np.linalg.norm(u), 1e-6)
            v = np.array([-u[1], u[0]])
            medio = c['ancho'] / 2
            if sorteo < .09:                 # parche o zanja de acometida
                a, w = (r.uniform(1.2, 6), r.uniform(.6, 2.0)) if r.random() < .75 else (r.uniform(.5, .9), medio * 1.6)
                q = p + v * r.uniform(-.7, .7) * (medio - w / 2 if w < medio else 0)
                k = r.uniform(.72, 1.18)
                pon('suelo_parche', Polygon([q - u * a / 2 - v * w / 2, q + u * a / 2 - v * w / 2, q + u * a / 2 + v * w / 2, q - u * a / 2 + v * w / 2]),
                    3.0, -HUNDE + .004, (k, k, k))
                continue
            rejilla = sorteo > .135
            q = p + v * (medio - .45) * (1 if r.random() < .5 else -1) if rejilla else p + v * r.uniform(-.5, .5) * medio
            forma = Polygon([q - u * .4 - v * .4, q + u * .4 - v * .4, q + u * .4 + v * .4, q - u * .4 + v * .4]) if rejilla else Point(q).buffer(.36, quad_segs=5)
            cx = .75 if rejilla else .25

            def uv(t, q=q, u=u, v=v, cx=cx, lado=.8 if rejilla else .72):
                return np.c_[cx + (t - q) @ u / lado * .5, .5 - (t - q) @ v / lado]
            pon('suelo_hierro', forma, 1.0, -HUNDE + .014, (.9, .9, .9), uv)


def cesped_cementerio(m):
    """El césped de Copp's Hill, ralo y apagado (M0124): pasa a su propia ranura."""
    from suelo_1981 import osm
    dentro = unary_union([Polygon(p).buffer(0) for t, p in osm() if t.get('name') == "Copp's Hill Burying Ground" and len(p) > 3])
    for celda, ranura in [k for k in m.p if k[1] == 'suelo_hierba']:
        tris = m.p[celda, ranura]
        es = [dentro.contains(Point(np.mean(t[0], axis=0)[:2])) for t in tris]
        if any(es):
            m.p[celda, 'suelo_cesped_viejo'] = [t for t, e in zip(tris, es) if e]
            m.p[celda, ranura] = [t for t, e in zip(tris, es) if not e]
            if not m.p[celda, ranura]:
                del m.p[celda, ranura]


def main():
    capas = json.loads((R / 'datos/suelo/capas.json').read_text(encoding='utf-8'))
    mats = materiales()
    masc = np.load(R / 'datos/suelo/mascaras.npz')
    mar = masc['mar']

    def en_mar(p):
        i, j = int(p[0] + 800), int(950 - p[1])
        return 0 <= j < mar.shape[0] and 0 <= i < mar.shape[1] and mar[j, i]

    m = Malla()
    calles = json.loads((R / 'datos/suelo/calles.json').read_text(encoding='utf-8'))
    pts, dirs = [], []
    for c in calles:
        e = np.array(c['eje'], float)
        for a, b in zip(e[:-1], e[1:]):
            l = np.hypot(*(b - a))
            if l > .1:
                for t in np.arange(0, l + .1, 2.0):
                    pts.append(a + (b - a) * min(t / l, 1))
                    dirs.append((b - a) / l)
    arbol, dirs = cKDTree(pts), np.array(dirs)

    def largo(q):
        """La losa sigue a su calle: u a lo largo, v de través."""
        u = dirs[arbol.query(q.mean(0))[1]]
        return np.c_[q @ u, q @ np.array([u[1], -u[0]])]

    for capa, polis in capas.items():
        ranura = f'suelo_{capa}'
        dz = -HUNDE if capa in ('calzada', 'adoquin') else 0.0
        losa(m, ranura, polis, DE[capa][1], dz, 30.0 if capa == 'fondo' else 6.0, {'fondo': .9, 'patio': .85}.get(capa, 1.0), largo if capa == 'acera' else None)
        for anillos in polis:
            g = orient(Polygon(anillos[0], anillos[1:]), 1.0)
            for r in (g.exterior, *g.interiors):
                if capa == 'calzada':       # bordillo: mira hacia dentro de la calzada
                    paramento(m, 'suelo_granito', list(r.coords)[::-1], 1.5, lambda p: float(cota(*p)), lambda p: float(cota(*p)) - HUNDE)
                if capa != 'muelle':        # muro del puerto donde al otro lado hay agua
                    paramento(m, 'suelo_granito', list(r.coords), 1.5, lambda p: float(cota(*p)) + dz, lambda p: -2.5, solo=en_mar)
                else:
                    paramento(m, 'suelo_muelle', list(r.coords), 2.4, lambda p: 2.6, lambda p: 2.0, solo=en_mar)

    marcas(m, calles, capas)
    cesped_cementerio(m)

    # la lámina del puerto, hasta el horizonte cercano
    z = agua('puerto')
    for x in range(-1800, 1800, 150):
        for y in range(-1200, 1800, 150):
            if -750 <= x < 700 and -1050 <= y < 900:
                j0, i0 = 950 - y - 150, x + 800
                if not mar[max(j0, 0):950 - y, max(i0, 0):i0 + 150].any():
                    continue
            elif y < 150 and x < 450:
                continue                    # tierra adentro de Boston: sin agua
            q = np.array([(x, y), (x + 150, y), (x + 150, y + 150), (x, y + 150)], float)
            for idx in ((0, 1, 2), (0, 2, 3)):
                p = q[list(idx)]
                m.mete('suelo_agua', np.c_[p, np.full(3, z)], np.tile((0, 0, 1.), (3, 1)), p / 8)

    celdas = collections.defaultdict(dict)
    total = 0
    for (celda, ranura), tris in m.p.items():
        P = np.array([t[0] for t in tris])
        N = np.array([t[1] for t in tris])
        UV = np.array([t[2] for t in tris])
        C = np.ones_like(P) * np.array([t[3] for t in tris])[:, None, :]
        if ranura != 'suelo_agua':          # manchas suaves para que no se vea la repetición
            C *= (1 - .07 * (np.sin(P[..., 0] / 7.3) * np.sin(P[..., 1] / 9.1) + np.sin((P[..., 0] + P[..., 1]) / 23.0)) ** 2)[..., None]
        celdas[celda][ranura] = (P, N, UV, C)
        total += len(P)
    mallas, inst = {}, {}
    tmp = R / 'salida/_suelo_tmp'
    tmp.mkdir(exist_ok=True)
    for (i, j), prims in sorted(celdas.items()):
        n = f'suelo_{i + 20:02d}_{j + 20:02d}'
        escribir_glb(tmp / f'{n}.glb', prims)
        mallas[n] = dict(lods=1, colision='compleja', sombra=False, distancia_max=0, pantallas=[1.0, .25, .08])
        inst[n] = [[0, 0, 0, 0, 1]]
    for n in mallas:                      # de golpe: el montaje copia la pieza cuando lleva 20 s quieta
        (tmp / f'{n}.glb').replace(SAL / f'{n}.glb')
    for f in SAL.glob('*.glb'):
        if f.stem not in mallas:
            f.unlink()
    tmp.rmdir()
    (SAL / 'instancias.json').write_text(json.dumps(dict(mallas=mallas, instancias=inst)), encoding='utf-8')
    (SAL / 'materiales.json').write_text(json.dumps(mats, indent=1), encoding='utf-8')
    e = SAL / 'ESTADO.txt'
    v = int(e.read_text().strip()[1:]) + 1 if e.exists() else 1
    e.write_text(f'v{v}\n')
    print(len(mallas), 'mallas', total, 'triángulos', 'v%d' % v)


if __name__ == '__main__':
    main()
