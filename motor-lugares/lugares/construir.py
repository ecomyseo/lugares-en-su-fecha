"""Paso 3, «construir»: de datos/escena.json a salida/ (suelo, edificios, árboles y monumentos)."""
import math
import shutil

import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union
from shapely.strtree import STRtree

from . import arboles, edificios, sol, texturas
from .comun import escribir, leer
from .malla import Malla, lineal, pieza

MANZANA = 100.0                   # lado de las celdas en que se parte cada pieza
# de arriba abajo: cada capa tapa a las siguientes
CAPAS = ['fuente', 'agua', 'calzada', 'senda', 'arena', 'tierra', 'plaza', 'cesped', 'acera', 'base']
RANURA = {'calzada': 'suelo_asfalto', 'senda': 'suelo_senda', 'arena': 'suelo_arena', 'tierra': 'suelo_tierra', 'plaza': 'suelo_losa', 'cesped': 'suelo_cesped',
          'acera': 'suelo_acera', 'base': 'suelo_losa'}
RASANTE = {'calzada': -0.14}


class Terreno:
    def __init__(self, f):
        d = np.load(f)
        self.z, self.x0, self.y0 = d['z'], float(d['x0']), float(d['y0'])

    def __call__(self, x, y):
        x, y = np.asarray(x, float) - self.x0, np.asarray(y, float) - self.y0
        h, w = self.z.shape
        x, y = np.clip(x, 0, w - 1.001), np.clip(y, 0, h - 1.001)
        i, j = x.astype(int), y.astype(int)
        fx, fy = x - i, y - j
        z = self.z
        return (z[j, i] * (1 - fx) + z[j, i + 1] * fx) * (1 - fy) + (z[j + 1, i] * (1 - fx) + z[j + 1, i + 1] * fx) * fy


def _poligonos(g):
    if g.is_empty:
        return []
    if g.geom_type == 'Polygon':
        return [g]
    return [q for h in getattr(g, 'geoms', []) for q in _poligonos(h)]


def capas(escena, medio):
    """{capa: geometría}, sin solapes entre sí."""
    marco = box(-medio, -medio, medio, medio)
    bruto = {c: [] for c in CAPAS}
    zonas_verdes = []
    for s in escena['superficies']:
        g = Polygon(s['p'], s.get('huecos') or []).buffer(0)
        bruto[s['tipo']].append(g)
        if s['tipo'] == 'cesped':
            zonas_verdes.append(g)
    verde = unary_union(zonas_verdes) if zonas_verdes else Polygon()
    for c in escena['calles']:
        linea = LineString(c['p'])
        g = linea.buffer(c['ancho'] / 2, cap_style='round' if c['tipo'] in ('footway', 'path', 'pedestrian', 'steps', 'cycleway') else 'flat', join_style='round')
        if c['tipo'] in ('footway', 'path', 'steps', 'cycleway', 'bridleway'):
            bruto['senda'].append(g)
        elif c['tipo'] == 'pedestrian':
            bruto['plaza'].append(g)
        elif c['tipo'] == 'track':
            bruto['tierra'].append(g)
        else:
            bruto['calzada'].append(linea.buffer(c['ancho'] / 2, cap_style='square', join_style='round'))
            if c['acera']:
                bruto['acera'].append(linea.buffer(c['ancho'] / 2 + 4.0, cap_style='square', join_style='round'))
    bruto['base'] = [marco]
    usado, out = Polygon(), {}
    for c in CAPAS:
        g = unary_union(bruto[c]).intersection(marco) if bruto[c] else Polygon()
        if c == 'acera':
            g = g.difference(verde)            # el parque llega hasta el bordillo
        out[c] = shapely.set_precision(g.difference(usado), 0.01)
        usado = unary_union([usado, g])
    return out


def suelo(carpeta, escena, terreno, medio):
    fichas = texturas.suelos(carpeta / 'tex')
    fichas.update({k: v for k, v in texturas.fachadas(carpeta / 'tex').items() if k in ('liso', 'sillar', 'agua')})
    C = capas(escena, medio)
    huellas = unary_union([Polygon(e['p']).buffer(0) for e in escena['edificios'] if e['tipo'] != 'arco'])
    mallas, inst, info = {}, {}, {}
    mosaicos = {}
    paso = 3.0
    xs = np.arange(-medio, medio, paso)
    rejilla = [box(x, y, min(x + paso, medio), min(y + paso, medio)) for y in xs for x in xs]
    arbol = STRtree(rejilla)
    niveles_agua = []
    for capa in CAPAS:
        g = C[capa]
        if capa not in ('agua', 'fuente'):
            g = g.difference(huellas.buffer(-0.3))
        for poli in _poligonos(g):
            if capa in ('agua', 'fuente'):
                borde = np.array(poli.exterior.coords)
                zb = float(np.percentile(terreno(borde[:, 0], borde[:, 1]), 15))
                nivel = zb + (0.32 if capa == 'fuente' else -0.35)
                niveles_agua.append((poli, nivel, capa))
            shapely.prepare(poli)
            for k in arbol.query(poli, predicate='intersects'):
                cuadro = rejilla[k]
                trozo = cuadro if poli.contains_properly(cuadro) else poli.intersection(cuadro)
                for q in _poligonos(trozo):
                    if q.area < 0.02:
                        continue
                    clave = f'suelo_{int((cuadro.bounds[0] + medio) // MANZANA)}_{int((cuadro.bounds[1] + medio) // MANZANA)}'
                    m = mosaicos.setdefault(clave, Malla())
                    for t in shapely.constrained_delaunay_triangles(q).geoms:
                        p = np.array(shapely.geometry.polygon.orient(t, 1.0).exterior.coords)[:3]
                        if capa in ('agua', 'fuente'):
                            m.anadir('agua', np.c_[p, np.full(3, nivel)], p / 4, [(0, 1, 2)], (1, 1, 1, 1))
                        else:
                            z = terreno(p[:, 0], p[:, 1]) + RASANTE.get(capa, 0)
                            m.anadir(RANURA[capa], np.c_[p, z], p, [(0, 1, 2)], (1, 1, 1, 1))
    # bordillos: el canto entre la calzada, hundida, y lo de al lado
    for poli in _poligonos(C['calzada']):
        for anillo in [poli.exterior, *poli.interiors]:
            pts = np.array(shapely.segmentize(LineString(anillo.coords), 3.0).coords)
            for a, b in zip(pts[:-1], pts[1:]):
                if max(np.abs(a).max(), np.abs(b).max()) > medio - 0.1:
                    continue
                za, zb = float(terreno(*a)), float(terreno(*b))
                m = mosaicos.setdefault(f'suelo_{int((a[0] + medio) // MANZANA)}_{int((a[1] + medio) // MANZANA)}', Malla())
                col = (0.55, 0.53, 0.5, 1)
                m.cuad('liso', (*a, za - 0.16), (*b, zb - 0.16), (*b, zb + 0.005), (*a, za + 0.005), color=col)
                m.cuad('liso', (*b, zb - 0.16), (*a, za - 0.16), (*a, za + 0.005), (*b, zb + 0.005), color=col)
    # pretil de las fuentes y pared de las aguas
    for poli, nivel, capa in niveles_agua:
        for anillo in [poli.exterior, *poli.interiors]:
            pts = np.array(shapely.segmentize(LineString(anillo.coords), 2.0).coords)
            for a, b in zip(pts[:-1], pts[1:]):
                za, zb = float(terreno(*a)), float(terreno(*b))
                m = mosaicos.setdefault(f'suelo_{int((a[0] + medio) // MANZANA)}_{int((a[1] + medio) // MANZANA)}', Malla())
                alto = nivel + 0.12 if capa == 'fuente' else None
                ta, tb = (alto, alto) if alto else (za, zb)
                for p, q in ((a, b), (b, a)):
                    zp, zq = (za, zb) if p is a else (zb, za)
                    m.cuad('sillar', (*p, min(zp, nivel) - 0.4), (*q, min(zq, nivel) - 0.4), (*q, tb if q is b else ta), (*p, ta if p is a else tb), color=(0.75, 0.72, 0.66, 1))
    for clave, m in mosaicos.items():
        mallas[clave], inst[clave], info[clave] = [m], [[0, 0, 0, 0, 1]], {'sombra': False}
    pieza(carpeta, mallas, inst, {k: v for k, v in fichas.items()}, info)
    return C


def edificar(carpeta, escena, terreno, radio):
    fichas = texturas.fachadas(carpeta / 'tex')
    fichas.pop('agua')
    fichas.pop('bronce')
    huellas = [Polygon(e['p']).buffer(0) for e in escena['edificios']]
    arbol = STRtree(huellas) if huellas else None
    grupos, indice = {}, []
    for k, e in enumerate(escena['edificios']):
        p = np.array(shapely.segmentize(Polygon(e['p']).exterior, 4.0).coords)
        z = terreno(p[:, 0], p[:, 1])
        zs, z0 = float(np.percentile(z, 70)), float(z.min()) - 0.6
        cerca = [huellas[i] for i in arbol.query(huellas[k].buffer(1.0)) if i != k and escena['edificios'][i]['alto'] >= e['alto'] - 2]
        vecinos = unary_union(cerca) if cerca else None
        c = huellas[k].centroid
        lejos = huellas[k].distance(Point(0, 0))
        if lejos > radio * 1.3:
            continue
        clave = f'manzana_{int(math.floor(c.x / MANZANA))}_{int(math.floor(c.y / MANZANA))}'.replace('-', 'm')
        niveles = grupos.setdefault(clave, [Malla(), Malla(), Malla()])
        fino = 0 if lejos <= radio + 10 else 1                 # fuera del paseo no hay jambas ni carpinterías
        for nivel, m in enumerate(niveles):
            nombre = edificios.construir(m, e, zs, z0, vecinos, max(nivel, fino))
        indice.append({'id': e['id'], 'veredicto': e['veredicto'], 'malla': clave, 'alto': e['alto'], 'z_suelo': round(zs, 2), 'estilo': nombre + ' (supuesto)'})
    pieza(carpeta, grupos, {n: [[0, 0, 0, 0, 1]] for n in grupos}, fichas, {n: {'colision': 'malla', 'pantallas': [1.0, 0.35, 0.1]} for n in grupos})
    escribir(carpeta / 'indice.json', indice)


def _bordillo(p, alcance, malo, huellas, puestos):
    """Sitio libre en la acera junto al bordillo, a no más de `alcance` metros del punto aproximado (y hasta el doble a lo largo de la calle)."""
    borde = malo.boundary
    if borde.is_empty:
        return None
    base = borde.interpolate(borde.project(p))
    anillo = min(getattr(borde, 'geoms', [borde]), key=lambda g: g.distance(base))
    s = anillo.project(base)
    for salto in (0, 4, -4, 8, -8, 12, -12, 16, -16):
        d = (s + salto) % anillo.length
        a, b = anillo.interpolate(d), anillo.interpolate((d + 0.5) % anillo.length)
        tx, ty = b.x - a.x, b.y - a.y
        k = math.hypot(tx, ty) or 1
        for lado in (1, -1):
            q = Point(a.x - ty / k * 0.3 * lado, a.y + tx / k * 0.3 * lado)
            if not malo.contains(q) and not huellas.contains(q):
                if p.distance(q) <= alcance * 2 and all((q.x - o[0]) ** 2 + (q.y - o[1]) ** 2 >= 9 for o in puestos):
                    return (q.x, q.y)
                break
    return None


def plantar(carpeta, escena, terreno, C, lugar):
    """Cada árbol en su sitio. El que caiga en la calzada o el agua se arrima a la acera si está a menos de 2 m; si no, o si cae en un edificio, no se pone."""
    estacion = sol.hojas(lugar.fecha, lugar.plano.lat0)
    fichas = texturas.hojas(carpeta / 'tex', estacion)
    huellas = unary_union([Polygon(e['p']).buffer(0) for e in escena['edificios']])
    malo = unary_union([C['calzada'], C['agua'], C['fuente']])
    malo_margen = malo.buffer(0.35)
    sitios, indice, quitados = {}, [], []
    medio = lugar.radio + 40
    for a in escena['arboles']:
        x, y = a['x'], a['y']
        if max(abs(x), abs(y)) > medio:
            continue
        p = Point(x, y)
        movido = 0.0
        if a.get('error_m') and (malo_margen.contains(p) or huellas.contains(p)):
            sitio = _bordillo(p, a['error_m'], malo_margen, huellas, [q for lista in sitios.values() for q in lista])
            if sitio:
                movido, (x, y) = math.hypot(sitio[0] - x, sitio[1] - y), sitio
                p = Point(x, y)
        if huellas.contains(p):
            quitados.append({'id': a['id'], 'motivo': 'cae dentro de un edificio'})
            continue
        if malo_margen.contains(p):
            q = shapely.shortest_line(p, malo_margen.boundary).coords[1]
            q = np.array(q) + (np.array(q) - (x, y)) / max(1e-6, math.hypot(q[0] - x, q[1] - y)) * 0.1
            movido = math.hypot(q[0] - x, q[1] - y)
            if movido > 2.0 or malo_margen.contains(Point(q)) or huellas.contains(Point(q)):
                quitados.append({'id': a['id'], 'motivo': 'cae en la calzada o en el agua'})
                continue
            x, y = float(q[0]), float(q[1])
        fam = arboles.familia(a.get('especie'), a.get('hoja'))
        H = arboles.MODELOS[fam][0]
        alto = a.get('alto')
        if not alto and a.get('diametro'):
            d = a['diametro']
            if a.get('inventario') and a['inventario'] > lugar.fecha.year:       # encoger hasta la fecha: 1 cm de diámetro al año
                d = max(0.06, d - (a['inventario'] - lugar.fecha.year) * 0.01)
            alto = min(24.0, max(3.5, 3.5 + d * 22))
        rng = edificios.azar(a['id'])
        escala = (alto or H * rng.uniform(0.65, 0.95)) / H
        sitios.setdefault(fam, []).append([round(x, 2), round(y, 2), round(float(terreno(x, y)) - 0.03, 2), round(float(rng.uniform(0, 360)), 1), round(float(min(1.6, max(0.25, escala))), 3)])
        indice.append({'id': a['id'], 'veredicto': a['veredicto'], 'x': round(x, 2), 'y': round(y, 2), 'movido_m': round(movido, 2), 'modelo': fam, 'especie': a.get('especie') or 'sin determinar (modelo supuesto)'})
    mallas = {f: arboles.modelo(f, estacion == 'pelado') for f in sitios}
    pieza(carpeta, mallas, sitios, fichas, {f: {'colision': 'caja', 'pantallas': [1.0, 0.3, 0.1]} for f in mallas})
    escribir(carpeta / 'indice.json', {'arboles': indice, 'quitados': quitados, 'estacion': estacion})


def monumentos(carpeta, escena, terreno):
    """Pedestal y figura genérica donde OpenStreetMap marca una estatua o un monumento: la forma es siempre supuesta."""
    lista = [m for m in escena['monumentos'] if m['tipo'] != 'fuente']
    if not lista:
        shutil.rmtree(carpeta, ignore_errors=True)
        return
    fichas = {k: v for k, v in texturas.fachadas(carpeta / 'tex').items() if k in ('sillar', 'bronce')}
    mallas, inst = {}, {}
    for tipo in sorted({m['tipo'] for m in lista}):
        m = Malla()

        def bloque(mat, x, y, z0, z1, color):
            p = [(-x, -y), (x, -y), (x, y), (-x, y)]
            for i in range(4):
                a, b = p[i], p[(i + 1) % 4]
                m.cuad(mat, (*a, z0), (*b, z0), (*b, z1), (*a, z1), color=color)
            m.cuad(mat, *[(*a, z1) for a in p], color=color)

        piedra = (0.8, 0.77, 0.72, 1)
        bloque('sillar', 0.9, 0.9, -0.2, 0.3, piedra)
        bloque('sillar', 0.6, 0.6, 0.3, 1.9, piedra)
        if tipo == 'estatua':
            bloque('bronce', 0.28, 0.2, 1.9, 2.8, (1, 1, 1, 1))
            bloque('bronce', 0.36, 0.22, 2.8, 3.45, (1, 1, 1, 1))
            bloque('bronce', 0.15, 0.15, 3.45, 3.8, (1, 1, 1, 1))
        mallas[tipo] = [m]
        inst[tipo] = [[q['x'], q['y'], round(float(terreno(q['x'], q['y'])), 2), 0, 1] for q in lista if q['tipo'] == tipo]
    pieza(carpeta, mallas, inst, fichas, {t: {'colision': 'caja'} for t in mallas})


def construir(lugar):
    datos, salida = lugar.carpeta / 'datos', lugar.carpeta / 'salida'
    escena = leer(datos / 'escena.json')
    terreno = Terreno(datos / 'terreno.npz')
    medio = lugar.radio + 50
    C = suelo(salida / 'suelo', escena, terreno, medio)
    print('  suelo hecho')
    edificar(salida / 'edificios', escena, terreno, lugar.radio)
    print(f'  edificios: {len(leer(salida / "edificios" / "indice.json"))} construidos de {len(escena["edificios"])}')
    plantar(salida / 'arboles', escena, terreno, C, lugar)
    monumentos(salida / 'monumentos', escena, terreno)
    a = leer(salida / 'arboles' / 'indice.json')
    print(f'  árboles: {len(a["arboles"])} puestos, {len(a["quitados"])} no puestos; estación: {a["estacion"]}')
    escribir(datos / 'capas.json', {c: shapely.to_geojson(g) for c, g in C.items()}, None)
