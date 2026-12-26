"""El centro de Boston detrás de la Central Artery, tal como estaba en julio de 1981: fondo de lejos.

    python -X utf8 tools/fondo_datos.py && python -X utf8 salida/fondo/gen.py
"""
import collections
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from shapely import constrained_delaunay_triangles
from shapely.geometry import Polygon

R = Path(__file__).resolve().parents[2]
SAL = Path(__file__).resolve().parent
sys.path.insert(0, str(R / 'tools'))
sys.path.insert(0, str(R / 'blender'))
import geo  # noqa: E402
from kit import escribir_glb, hexa  # noqa: E402

SUELO = 3.0
PISO = 3.6
# Año de terminación documentado (Wikipedia en inglés, ficha de cada edificio); manda sobre la tasación
ANOS = {'Custom House Tower': 1915, 'Harbor Towers': 1971, 'One Boston Place': 1970, 'One Beacon Street': 1971, 'Bank of America Building': 1971,
        'One Federal': 1975, '28 State Street': 1970, '225 Franklin Street': 1966}
# (fachada, color)
TORRES = {'60 State Street': ('vertical', '#a9745e'), 'One Boston Place': ('oscuro', '#3a302a'), 'One Beacon Street': ('vertical', '#565049'),
          'Bank of America Building': ('rejilla', '#c4ad8c'), 'Federal Reserve Bank of Boston': ('franjas', '#cdd2d6'),
          'One Federal': ('franjas', '#77808a'), '28 State Street': ('vertical', '#8e8478'), '225 Franklin Street': ('granito', '#d6d0c2'),
          '100 Summer Street': ('oscuro', '#4a525c'), 'Keystone Building': ('franjas', '#8d7f70'), 'McCormack Building': ('vertical', '#c9c4b8'),
          'Custom House Tower': ('piedra', '#a9a599')}
prims = [collections.defaultdict(list), collections.defaultdict(list)]


def texturas():
    (SAL / 'tex').mkdir(parents=True, exist_ok=True)
    m = {}
    # cada textura es un piso de 3,6 m por 4 m de ancho, repetida 4 x 4
    for nombre, muro, vidrio, huecos in (('ladrillo', 235, 60, (.45, .55)), ('rejilla', 240, 70, (.72, .66)), ('oscuro', 205, 110, (.9, .6)),
                                         ('franjas', 240, 80, (1.0, .5)), ('vertical', 235, 75, (.5, 1.0)), ('granito', 235, 75, (.6, .6)), ('piedra', 238, 70, (.35, .55))):
        rng = np.random.default_rng(len(nombre))
        im = Image.new('L', (1024, 1024), muro)
        d = ImageDraw.Draw(im)
        for i in range(4):
            for j in range(4):
                w, h = 256 * huecos[0], 256 * huecos[1]
                x, y = 256 * i + (256 - w) / 2, 256 * j + (256 - h) / 2
                d.rectangle((x, y, x + w, y + h), fill=int(vidrio + rng.integers(-18, 30)))
                if huecos[0] < 1:
                    d.line((x + w / 2, y, x + w / 2, y + h), fill=muro - 60, width=4)
        a = np.asarray(im, float) + rng.normal(0, 5, (1024, 1024))
        Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).convert('RGB').save(SAL / 'tex' / f'fondo_{nombre}.jpg', quality=88)
        m[f'fondo_{nombre}'] = dict(tipo='opaco', color=f'tex/fondo_{nombre}.jpg', color_vertice=True, lado_m=1,
                                    media=[.45, .45, .45], rugosidad=.35 if nombre in ('oscuro', 'franjas') else .8)
    rng = np.random.default_rng(12)
    a = np.asarray(Image.fromarray(rng.integers(120, 255, (64, 64)).astype(np.uint8)).resize((512, 512), Image.BICUBIC), float)
    a = .5 * a + .5 * rng.normal(205, 28, (512, 512))
    Image.fromarray(np.clip(a + 25, 0, 255).astype(np.uint8)).convert('RGB').save(SAL / 'tex' / 'fondo_tierra.jpg', quality=88)
    m['fondo_tierra'] = dict(tipo='opaco', color='tex/fondo_tierra.jpg', color_vertice=True, lado_m=1, media=[.6, .6, .6], rugosidad=.9)
    m['fondo_agua'] = dict(tipo='agua', color=[.018, .045, .05], rugosidad=.05)
    m['fondo_liso'] = dict(tipo='opaco', color=[1, 1, 1], color_vertice=True, lado_m=1, rugosidad=.85)
    return m


def tri(nivel, ranura, p, uv, color):
    p = np.asarray(p, float)
    n = np.cross(p[1] - p[0], p[2] - p[0])
    n /= max(np.linalg.norm(n), 1e-9)
    prims[nivel][ranura].append((p, np.tile(n, (3, 1)), np.asarray(uv, float), np.tile(hexa(color), (3, 1))))


def muros(nivel, pts, z0, z1, ranura, color):
    s = 0.0
    for a, b in zip(pts, pts[1:] + pts[:1]):
        L = float(np.hypot(b[0] - a[0], b[1] - a[1]))
        u0, u1, v0, v1 = s / 16, (s + L) / 16, 0, -(z1 - z0) / (4 * PISO)
        A, B, C, D = (*a, z0), (*b, z0), (*b, z1), (*a, z1)
        tri(nivel, ranura, (A, B, C), ((u0, v0), (u1, v0), (u1, v1)), color)
        tri(nivel, ranura, (A, C, D), ((u0, v0), (u1, v1), (u0, v1)), color)
        s += L


def tapa(nivel, pts, z, color):
    for t in constrained_delaunay_triangles(Polygon(pts)).geoms:
        q = np.array(t.exterior.coords)[:3]
        u, v = q[1] - q[0], q[2] - q[0]
        if u[0] * v[1] - u[1] * v[0] < 0:
            q = q[::-1]
        tri(nivel, 'fondo_liso', np.c_[q, np.full(3, z)], q / 4, color)


def caja(nivel, pts, z0, z1, color, ranura='fondo_liso', techo='#6b6862'):
    muros(nivel, pts, z0, z1, ranura, color)
    tapa(nivel, pts, z1, techo)


def poligono(g):
    g = Polygon(g.exterior) if g.geom_type == 'Polygon' else Polygon(max(g.geoms, key=lambda p: p.area).exterior)
    c = list(g.simplify(.4).exterior.coords)[:-1]
    return c if g.exterior.is_ccw else c[::-1]


def remate(nivel, c, radio, z0, alto, color, lados=8):
    """Cúpula o pirámide sobre un centro."""
    ang = np.arange(lados) / lados * 2 * np.pi + np.pi / lados
    anillo = lambda r, z: [(c[0] + r * np.cos(a), c[1] + r * np.sin(a), z) for a in ang]
    niveles = [(radio, z0), (radio * .72, z0 + alto * .55), (radio * .25, z0 + alto * .9)] if lados > 4 else [(radio, z0)]
    for (r0, h0), (r1, h1) in zip(niveles, niveles[1:]):
        a, b = anillo(r0, h0), anillo(r1, h1)
        for i in range(lados):
            j = (i + 1) % lados
            tri(nivel, 'fondo_liso', (a[i], a[j], b[j]), np.zeros((3, 2)), color)
            tri(nivel, 'fondo_liso', (a[i], b[j], b[i]), np.zeros((3, 2)), color)
    r, h = niveles[-1]
    a = anillo(r, h)
    for i in range(lados):
        tri(nivel, 'fondo_liso', (a[i], a[(i + 1) % lados], (c[0], c[1], z0 + alto)), np.zeros((3, 2)), color)


def charlestown():
    """Las casas de Charlestown a la izquierda del barco y un suelo con color sobre la ladera lisa que queda fuera del mapa (reparto supuesto)."""
    from cota import cota
    azar = np.random.default_rng(1775)
    casas = json.loads((R / 'datos/base/charlestown.json').read_text(encoding='utf-8'))
    for e in casas:
        g = Polygon(e['p'])
        if len(e['p']) < 3 or not g.is_valid:
            continue
        z0, z1 = e['base'] - .4, e['base'] + e['alto']
        color = ['#8d5a45', '#9a6a50', '#7d5646', '#a8876a', '#b9ad98', '#8f9491', '#d2ccbd'][azar.integers(7)]
        for n in (0, 1):
            caja(n, e['p'], z0, z1, color, 'fondo_ladrillo')
        muros(0, e['p'], z1, z1 + .4, 'fondo_liso', '#6d675f')
    PASO = 10.0
    tonos = ['#6b6862', '#74706a', '#5d6a40', '#667247', '#8a7c66', '#7a6f5d']
    for x in np.arange(-900.0, 620.0, PASO):
        for y in np.arange(340.0, 1100.0, PASO):
            if (x >= -620 and y < 800) or (x >= -800 and y + PASO <= 950):
                continue
            q = [(x, y), (x + PASO, y), (x + PASO, y + PASO), (x, y + PASO)]
            z = [float(cota(*v)) for v in q]
            if max(z) < .5:
                continue
            p = [(v[0], v[1], max(h, -.5) - .15) for v, h in zip(q, z)]
            color = tonos[azar.integers(len(tonos))]
            for n in (0, 1):
                for t in ((0, 1, 2), (0, 2, 3)):
                    tri(n, 'fondo_tierra', [p[k] for k in t], np.array([q[k] for k in t]) / 9.0, color)
    return len(casas)


def main():
    materiales = texturas()
    eds = json.loads((R / 'datos/base/fondo.json').read_text(encoding='utf-8'))
    rng = np.random.default_rng(1981)
    puestos, fuera, apuntes = 0, [], []
    quincy = np.array(geo.a_local(42.36015, -71.05490))
    faneuil = np.array(geo.a_local(42.36003, -71.05620))
    hecho = set()
    for e in eds:
        ano = ANOS.get(e['nombre'], e['ano'])
        if ano and ano > 1980 or not ano and e['alto'] > 60:
            fuera.append((e['nombre'], ano, e['alto']))
            continue
        pts = [tuple(p) for p in e['p']]
        if len(pts) < 3 or not Polygon(pts).is_valid:
            continue
        g = Polygon(pts)
        c = np.array(g.centroid.coords[0])
        alto, nombre = e['alto'], e['nombre']
        tipo, color = TORRES.get(nombre, (None, None))
        if tipo is None:
            if 100 < alto and 300 < c[0] < 430 and ano in (1971, 1972):
                nombre, tipo, color = 'Harbor Towers', 'rejilla', '#d8d2c4'
            elif alto < 30 or ano and ano < 1945:
                tipo = 'ladrillo'
                color = ['#8d5a45', '#9a6a50', '#a8876a', '#b9ad98', '#7d5646'][rng.integers(5)]
            else:
                tipo, color = [('rejilla', '#bdb5a5'), ('franjas', '#a8a49c'), ('vertical', '#c6bba8'), ('oscuro', '#4d4a46'), ('granito', '#b59c88')][rng.integers(5)]
        z = SUELO
        if nombre == 'Custom House Tower' and alto > 60:
            caja(0, pts, z, z + 26, color, 'fondo_piedra')
            caja(1, pts, z, z + 26, color, 'fondo_piedra')
            r = 11.0
            fuste = [(c[0] - r, c[1] - r), (c[0] + r, c[1] - r), (c[0] + r, c[1] + r), (c[0] - r, c[1] + r)]
            for n in (0, 1):
                caja(n, fuste, z + 26, z + 100, color, 'fondo_piedra')
                cuad = lambda k: [(c[0] - k, c[1] - k), (c[0] + k, c[1] - k), (c[0] + k, c[1] + k), (c[0] - k, c[1] + k)]
                caja(n, cuad(12.2), z + 100, z + 102, '#9b978b')                     # cornisa
                caja(n, cuad(8.6), z + 102, z + 116, '#6f6b63', 'fondo_piedra')      # galería retranqueada, en sombra
                for k in (-9.6, -5.8, -2, 2, 5.8, 9.6):                              # columnata
                    for ex, ey in ((k, -10), (k, 10), (-10, k), (10, k)):
                        caja(n, [(c[0] + ex - .7, c[1] + ey - .7), (c[0] + ex + .7, c[1] + ey - .7), (c[0] + ex + .7, c[1] + ey + .7),
                                 (c[0] + ex - .7, c[1] + ey + .7)], z + 102, z + 116, '#b8b4a8')
                caja(n, cuad(11.6), z + 116, z + 119, '#a9a599')
                for i, k in enumerate((9.6, 7.9, 6.2, 4.5, 2.8)):                    # pirámide escalonada
                    caja(n, cuad(k), z + 119 + i * 5.4, z + 124.4 + i * 5.4, '#a9a599', 'fondo_liso', '#8d897e')
                remate(n, c, 2.6, z + 146, 7, '#8d897e', 4)
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):                    # reloj en las cuatro caras
                    o, t = c + np.array([dx, dy]) * (r + .2), np.array([-dy, dx])
                    for radio, sale, col in ((4.4, 0, '#2c2a26'), (3.8, .08, '#e9e4d4')):
                        q = [(*(o + np.array([dx, dy]) * sale + t * radio * np.cos(v)), z + 92 + radio * np.sin(v)) for v in np.linspace(0, 2 * np.pi, 17)[:-1]]
                        for i in range(1, 15):
                            tri(n, 'fondo_liso', (q[0], q[i], q[i + 1]), np.zeros((3, 2)), col)
                    for ang, largo in ((1.57, 3.2), (0.35, 2.3)):                    # agujas
                        p0 = o + np.array([dx, dy]) * .16
                        p1 = p0 + t * largo * np.cos(ang)
                        za, zb = z + 92, z + 92 + largo * np.sin(ang)
                        tri(n, 'fondo_liso', ((*(p0 - t * .25), za), (*(p0 + t * .25), za), (*p1, zb)), np.zeros((3, 2)), '#151412')
        elif g.distance(Polygon([(-281, -915), (-280, -915), (-280, -914)])) < 45 and ano and 1965 <= ano <= 1970 and g.area > 2500:
            # City Hall: cuerpo bajo de ladrillo y coronación de hormigón en voladizo
            nombre = 'Boston City Hall'
            ancho = poligono(g.buffer(5, join_style='mitre'))
            for n in (0, 1):
                caja(n, pts, z, z + 12, '#8a4f3c', 'fondo_ladrillo')
                muros(n, pts, z + 12, z + alto - 9, 'fondo_oscuro', '#b3aa9a')
                caja(n, ancho, z + alto - 9, z + alto, '#bcb3a2', 'fondo_franjas')
        else:
            for n in (0, 1):
                caja(n, pts, z, z + alto, color, f'fondo_{tipo}')
            if alto > 12:
                peto = poligono(g.buffer(.25, join_style='mitre'))
                muros(0, peto, z + alto - .5, z + alto + .9, 'fondo_liso', '#8e8a80')
                if g.area > 150:
                    k = g.buffer(-np.sqrt(g.area) * .3)
                    if not k.is_empty and k.area > 12:
                        caja(0, poligono(k), z + alto, z + alto + (7 if alto > 100 else 3), '#77746e')
        for nom, sitio, radio, h, col in (('Quincy Market', quincy, 11, 11, '#8f9a92'), ('Faneuil Hall', faneuil, 3.5, 12, '#d9d4c4')):
            if nom not in hecho and g.distance(Polygon([sitio, sitio + (1, 0), sitio + (0, 1)])) < 6:
                hecho.add(nom)
                for n in (0, 1):
                    remate(n, sitio, radio, z + alto, h, col)
                nombre = nom
        puestos += 1
        if alto > 45 or nombre:
            apuntes.append(dict(nombre=nombre, x=round(float(c[0])), y=round(float(c[1])), alto=alto, ano=ano,
                                prueba='Wikipedia: año de terminación' if nombre in ANOS or nombre == '60 State Street' else 'año de la tasación (dato de hoy)'))
    # el suelo de detrás, hasta donde acaba la caja del suelo del barrio
    suelo = [(-900, -2100), (240, -2100), (300, -1300), (260, -1050), (-900, -1050)]
    for n in (0, 1):
        tapa(n, suelo, SUELO - .05, '#6f6c66')

    for n in (0, 1):                                    # el puerto al este y, enfrente, East Boston (supuesto)
        for x0, y0, x1, y1 in ((240, -3000, 800, -1050), (800, -3000, 4000, 2200)):
            for t in ((0, 1, 2), (0, 2, 3)):
                q = np.array([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], float)[list(t)]
                tri(n, 'fondo_agua', np.c_[q, np.full(3, -.12)], q / 8, '#ffffff')
        orilla = [(1150, -900), (1900, -1500), (3600, -1500), (3600, 1400), (1500, 1400), (1100, 300)]
        tapa(n, orilla, 2.5, '#77756c')
        muros(n, orilla, -2.0, 2.5, 'fondo_liso', '#6a665e')
    eb, azar = Polygon(orilla), np.random.default_rng(7)
    for x in np.arange(1140, 3400, 46):
        for y in np.arange(-1450, 1350, 34):
            x_, y_ = x + azar.uniform(-8, 8), y + azar.uniform(-6, 6)
            w_, d_, h_ = azar.uniform(16, 34), azar.uniform(10, 22), azar.uniform(6, 13)
            pts = [(x_, y_), (x_ + w_, y_), (x_ + w_, y_ + d_), (x_, y_ + d_)]
            if eb.contains(Polygon(pts)) and azar.random() < .8:
                col = ['#8d5a45', '#a8876a', '#b9ad98', '#7d5646', '#9a9890'][azar.integers(5)]
                for n in (0, 1):
                    caja(n, pts, 2.5, 2.5 + h_, col, 'fondo_ladrillo')

    casas = charlestown()
    for n, sufijo in ((0, ''), (1, '_lod1')):
        escribir_glb(SAL / f'centro{sufijo}.glb', {k: tuple(np.array([t[i] for t in v]) for i in range(4)) for k, v in prims[n].items()})
    (SAL / 'instancias.json').write_text(json.dumps(dict(
        mallas={'centro': dict(lods=2, colision='ninguna', sombra=True, distancia_max=0, pantallas=[1.0, .25])},
        instancias={'centro': [[0, 0, 0, 0, 1]]})), encoding='utf-8')
    (SAL / 'materiales.json').write_text(json.dumps(materiales, indent=1), encoding='utf-8')
    (SAL / 'edificios.json').write_text(json.dumps(sorted(apuntes, key=lambda a: -a['alto']), ensure_ascii=False, indent=1), encoding='utf-8')
    (SAL / 'NOTAS.md').write_text(
        '# Fondo: el centro de Boston en julio de 1981\n\nSe genera con `python -X utf8 tools/fondo_datos.py` y `salida/fondo/gen.py`. Es para verlo de lejos: volumen, '
        'ventanas por textura, petos, casetas y los remates de la Custom House, City Hall, Quincy Market y Faneuil Hall; dos niveles.\n\n'
        f'{puestos} edificios. Fuera por ser posteriores a 1980 o altos sin año: {len(fuera)}. One Post Office Square (terminado en 1981-1982) no se pone.\n\n'
        '## Prueba\n`edificios.json` dice de cada edificio con nombre o de más de 45 m de dónde sale su año. Plantas de MassGIS y alturas del láser de 2013, solo para situar.\n\n'
        '## Supuesto\nColor y dibujo de ventanas de cada torre (a ojo de la aérea de hacia 1976), East Boston entero, los remates y el suelo plano del fondo. No se han puesto los edificios que se derribaron después de 1981.\n',
        encoding='utf-8')
    e = SAL / 'ESTADO.txt'
    v = int(e.read_text().strip()[1:]) + 1 if e.exists() else 1
    e.write_text(f'v{v}\n')
    print(puestos, 'edificios', len(fuera), 'fuera', [sum(len(x) for x in prims[n].values()) for n in (0, 1)], sorted(hecho))


if __name__ == '__main__':
    main()
