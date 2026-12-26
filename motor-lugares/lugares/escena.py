"""Paso 2, «fechar»: junta las fuentes, pone a cada cosa su veredicto y su prueba y escribe datos/escena.json (en metros locales)."""
import math
import re
from datetime import date

from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import linemerge, polygonize, unary_union

from . import fechas
from .comun import escribir, leer
from .veredicto import juzgar

ANCHOS = {'motorway': 16, 'trunk': 14, 'primary': 13, 'secondary': 11, 'tertiary': 10, 'unclassified': 8, 'residential': 8.5, 'living_street': 6, 'service': 4.5,
          'pedestrian': 7, 'footway': 2.2, 'path': 1.8, 'steps': 2.5, 'cycleway': 2.2, 'track': 3, 'bridleway': 3, 'corridor': 0}
CON_ACERA = {'primary', 'secondary', 'tertiary', 'unclassified', 'residential', 'trunk'}
ANCHO_ACERA = 4.0


def _numero(t):
    m = re.match(r'\s*(-?\d+([.,]\d+)?)\s*(m|ft|\'|$)', str(t or ''))
    if not m:
        return None
    v = float(m.group(1).replace(',', '.'))
    return v * 0.3048 if m.group(3) in ('ft', "'") else v


def _anillos(el, P):
    """Polígonos shapely de un way cerrado o de una relación multipolígono."""
    def linea(g):
        return [P.xy(q['lat'], q['lon']) for q in g if q]
    if el['type'] == 'way':
        p = linea(el.get('geometry', []))
        if len(p) >= 4 and p[0] == p[-1]:
            q = Polygon(p).buffer(0)
            return [g for g in getattr(q, 'geoms', [q]) if not g.is_empty]
        return []
    lados = {'outer': [], 'inner': []}
    for m in el.get('members', []):
        if m.get('type') == 'way' and m.get('geometry'):
            p = linea(m['geometry'])
            if len(p) > 1:
                lados.get(m.get('role') or 'outer', lados['outer']).append(LineString(p))
    fuera = list(polygonize(unary_union(lados['outer']))) if lados['outer'] else []
    dentro = list(polygonize(unary_union(lados['inner']))) if lados['inner'] else []
    out = []
    for f in fuera:
        for d in dentro:
            f = f.difference(d)
        out += list(getattr(f, 'geoms', [f]))
    return [g for g in out if not g.is_empty]


class Juez:
    def __init__(self, lugar):
        self.fecha, self.margen = lugar.fecha, lugar.margen
        self.pruebas = {}
        for x in lugar.extra.get('pruebas', []):
            self.pruebas.setdefault(str(x['id']), []).append(x)

    def __call__(self, ident, etiquetas=None, inicios=(), documentos=()):
        inicios, fines, docs = list(inicios), [], list(documentos)
        if etiquetas:
            i, de = fechas.de_etiquetas(etiquetas, fechas.INICIO)
            if i:
                inicios.append((i, f'OpenStreetMap {de}'))
            f, de = fechas.de_etiquetas(etiquetas, fechas.FIN)
            if f:
                fines.append((f, f'OpenStreetMap {de}'))
        for x in self.pruebas.get(ident, []):
            if 'construido' in x:                      # corrige el año de los registros, con su fuente
                inicios = [(fechas.intervalo(x['construido']), f'{x["fuente"]}, construido en {x["construido"]}')]
                continue
            cuando = str(x.get('fecha', ''))
            cuando = date.fromisoformat(cuando) if len(cuando) == 10 else int(cuando)
            if x.get('existe', True):
                docs.append((cuando, x['fuente']))
            else:
                fines.append(((None, date(self.margen[0] - 1, 12, 31)), f'{x["fuente"]} ({x.get("fecha")}): no estaba'))
        v, motivo = juzgar(self.fecha, self.margen, inicios, fines, docs)
        antes = [de for (a, b), de in inicios if b is not None and b <= self.fecha]
        if v == 'fuera' and antes and any(a is not None and a > self.fecha for (a, b), _ in inicios):
            return {'veredicto': v, 'prueba': motivo, 'desacuerdo': antes[0]}
        return {'veredicto': v, 'prueba': motivo}


def fechar(lugar):
    datos, P = lugar.carpeta / 'datos', lugar.plano
    juez = Juez(lugar)
    medio = lugar.radio + 60
    marco = box(-medio, -medio, medio, medio)
    elementos = [dict(e, _de='osm') for e in leer(datos / 'osm.json')['elements']] + [dict(e, _de='ohm') for e in leer(datos / 'ohm.json')['elements']]
    municipal = leer(datos / 'municipal.json')
    escena = {'edificios': [], 'calles': [], 'superficies': [], 'arboles': [], 'monumentos': [], 'fuera': []}

    def apuntar(lista, cosa):
        (escena['fuera'] if cosa['veredicto'] == 'fuera' else escena[lista]).append(dict(cosa, clase=lista))

    # ---------- edificios
    osm_ed = []
    for e in elementos:
        t = e.get('tags', {})
        if e['type'] != 'node' and (t.get('building') not in (None, 'no') or t.get('man_made') == 'arch'):
            for k, g in enumerate(_anillos(e, P)):
                osm_ed.append((f'{e["_de"]}/{e["type"]}/{e["id"]}' + (f'/{k}' if k else ''), t, g, e['_de']))
    usados = set()
    catalogo = []
    for m in municipal['edificios']:
        g = Polygon([P.xy(*q) for q in m['anillo']]).buffer(0)
        if not g.is_empty and g.intersects(marco) and g.geom_type == 'Polygon':
            catalogo.append((m, g))
    for m, g in catalogo:
        t = {}
        for i, (ident, et, go, de) in enumerate(osm_ed):
            if de == 'osm' and i not in usados and g.contains(go.representative_point()):
                t, _ = et, usados.add(i)
        inicios = []
        y = fechas.intervalo(m.get('ano'))
        if y:
            inicios.append((y, f'{m["fuente"]} {int(float(m["ano"]))}'))
        alto = m.get('alto') or _numero(t.get('height'))
        apuntar('edificios', _edificio(m['id'], g, t, alto, juez(m['id'], t, inicios), m['fuente']))
    # lo que ya hay en pie (lo que sale fuera no ocupa sitio): así no se apilan dos versiones de la misma casa
    ocupado = [Polygon(x['p']).buffer(0) for x in escena['edificios']]
    union = unary_union(ocupado) if ocupado else Polygon()
    for i, (ident, t, g, de) in sorted(enumerate(osm_ed), key=lambda q: q[1][3] == 'ohm'):
        if i in usados or not g.intersects(marco):
            continue
        fecha_fin, _ = fechas.de_etiquetas(t, fechas.FIN)
        if g.intersection(union).area > 0.3 * g.area:
            continue
        if de == 'ohm' and not fechas.de_etiquetas(t, fechas.INICIO)[0] and not fecha_fin:
            continue
        niveles = _numero(t.get('building:levels'))
        alto = _numero(t.get('height')) or (niveles * 3.3 + 0.8 if niveles else None)
        v = juez(ident, t)
        apuntar('edificios', _edificio(ident, g, t, alto, v, 'OpenHistoricalMap' if de == 'ohm' else 'OpenStreetMap'))
        if v['veredicto'] != 'fuera':
            union = union.union(g)

    # ---------- calles, caminos, superficies y monumentos
    for e in elementos:
        t = e.get('tags', {})
        ident = f'{e["_de"]}/{e["type"]}/{e["id"]}'
        if e['_de'] == 'ohm' and not fechas.de_etiquetas(t, fechas.INICIO)[0]:
            continue
        if e['type'] == 'node':
            x, y = P.xy(e['lat'], e['lon'])
            if not marco.contains(Point(x, y)):
                continue
            if t.get('natural') == 'tree':
                escena['_arboles_osm'] = escena.get('_arboles_osm', []) + [(ident, t, x, y)]
            elif t.get('historic') in ('memorial', 'monument') or t.get('amenity') == 'fountain':
                tipo = 'fuente' if t.get('amenity') == 'fountain' else ('estatua' if t.get('memorial') in ('statue', 'bust') else 'monumento')
                if t.get('memorial') in ('plaque', 'blue_plaque'):
                    continue
                apuntar('monumentos', dict(juez(ident, t), id=ident, x=round(x, 2), y=round(y, 2), tipo=tipo, nombre=t.get('name')))
            continue
        if t.get('building') not in (None, 'no') or t.get('man_made') == 'arch' or t.get('tunnel') in ('yes', 'building_passage') or t.get('location') == 'underground':
            continue
        h = t.get('highway')
        if h and h in ANCHOS and t.get('area') != 'yes' and e['type'] == 'way':
            if t.get('footway') in ('sidewalk', 'crossing') or not ANCHOS[h]:
                continue                                     # las aceras salen de la propia calle
            p = [P.xy(q['lat'], q['lon']) for q in e.get('geometry', []) if q]
            if len(p) < 2 or not LineString(p).intersects(marco):
                continue
            ancho = _numero(t.get('width')) or ANCHOS[h]
            if h in CON_ACERA and t.get('lanes') and not t.get('width'):
                ancho = max(ancho, (_numero(t['lanes']) or 2) * 3.0 + 2.2)
            apuntar('calles', dict(juez(ident, t), id=ident, tipo=h, ancho=round(ancho, 2), nombre=t.get('name'), acera=h in CON_ACERA,
                                   puente=t.get('bridge') == 'yes', p=[[round(a, 2), round(b, 2)] for a, b in p]))
            continue
        clase = None
        if t.get('natural') == 'water' or t.get('waterway') == 'riverbank' or t.get('landuse') in ('reservoir', 'basin') or t.get('amenity') == 'fountain' or t.get('leisure') == 'swimming_pool':
            clase = 'fuente' if t.get('amenity') == 'fountain' else 'agua'
        elif h or t.get('place') == 'square' or t.get('amenity') == 'parking':
            clase = 'calzada' if t.get('amenity') == 'parking' else 'plaza'
        elif t.get('natural') == 'sand' or t.get('natural') == 'beach' or t.get('leisure') == 'playground':
            clase = 'arena'
        elif t.get('leisure') == 'pitch' or t.get('leisure') == 'dog_park' or t.get('natural') == 'bare_rock':
            clase = 'tierra'
        elif t.get('leisure') in ('park', 'garden', 'common') or t.get('landuse') in ('grass', 'meadow', 'cemetery', 'forest', 'village_green', 'recreation_ground', 'flowerbed') or t.get('natural') in ('wood', 'grassland', 'scrub'):
            clase = 'cesped'
        if not clase:
            continue
        for k, g in enumerate(_anillos(e, P)):
            g = g.intersection(marco)
            for q in getattr(g, 'geoms', [g]):
                if q.geom_type != 'Polygon' or q.area < 1:
                    continue
                apuntar('superficies', dict(juez(ident, t), id=ident + (f'/{k}' if k else ''), tipo=clase, nombre=t.get('name'), area=round(q.area, 1),
                                            p=[[round(a, 2), round(b, 2)] for a, b in q.exterior.coords],
                                            huecos=[[[round(a, 2), round(b, 2)] for a, b in r.coords] for r in q.interiors]))

    _arboles(lugar, juez, escena, municipal['arboles'], marco)
    escena.pop('_arboles_osm', None)
    escribir(datos / 'escena.json', escena, None)
    for c in ('edificios', 'calles', 'superficies', 'arboles', 'monumentos'):
        n = {v: sum(1 for x in escena[c] if x['veredicto'] == v) for v in ('probado', 'probable', 'supuesto')}
        print(f'  {c}: {len(escena[c])} ({", ".join(f"{k} {v}" for k, v in n.items())}); fuera {sum(1 for x in escena["fuera"] if x["clase"] == c)}')
    return escena


def _edificio(ident, g, t, alto, v, fuente):
    supuesto_alto = not alto
    if supuesto_alto:
        alto = 4.0 if g.area < 40 else 11.0
    tipo = 'arco' if t.get('man_made') == 'arch' or t.get('building') == 'triumphal_arch' else (
        'iglesia' if t.get('building') in ('church', 'cathedral', 'chapel', 'synagogue', 'mosque') or t.get('amenity') == 'place_of_worship' else (t.get('building') or 'yes'))
    y, _ = fechas.de_etiquetas(t, fechas.INICIO)
    m = re.search(r' (\d{4})$', v['prueba']) or re.search(r'(1[6-9]\d\d|20\d\d)', v['prueba'])
    ano = int(m.group(1)) if m else (y[0].year if y and y[0] else None)
    q = g.simplify(0.15)
    return dict(v, id=ident, tipo=tipo, nombre=t.get('name'), numero=t.get('addr:housenumber'), ano=ano, alto=round(alto, 2), alto_supuesto=supuesto_alto, fuente=fuente,
                material=t.get('building:material'), color=t.get('building:colour'),
                p=[[round(a, 2), round(b, 2)] for a, b in q.exterior.coords], huecos=[[[round(a, 2), round(b, 2)] for a, b in r.coords] for r in q.interiors])


def _arboles(lugar, juez, escena, inventario, marco):
    from .fechas import intervalo
    P, candidatos = lugar.plano, []
    for n, a in enumerate(inventario):
        x, y = P.xy(a['lat'], a['lon'])
        if not marco.contains(Point(x, y)):
            continue
        ident = f'arbol/{n}'
        inicios, docs = [], []
        i = intervalo(a.get('plantado'))
        if i:
            inicios.append((i, f'{a["fuente"]}, plantado {a["plantado"]}'))
        if a.get('inventario'):
            anos = a['inventario'] - lugar.fecha.year
            d = a.get('diametro_m') or 0
            # un árbol gana como mucho 1,3 cm de diámetro al año: si aun así ya tenía tronco en la fecha, el inventario lo documenta
            if anos <= 0 or d - anos * 0.013 > 0.08:
                docs.append((a['inventario'], a['fuente']))
        v = juez(ident, None, inicios, docs)
        prioridad = 0 if docs else 1
        candidatos.append((prioridad, dict(v, id=ident, x=round(x, 2), y=round(y, 2), especie=a.get('especie'), diametro=a.get('diametro_m'), inventario=a.get('inventario'), fuente=a['fuente'], error_m=a.get('error_m', 0))))
    for ident, t, x, y in escena.get('_arboles_osm', []):
        especie = t.get('species') or t.get('taxon') or t.get('genus') or t.get('species:en')
        diam = _numero(t.get('diameter'))
        if diam and diam > 3:
            diam /= 100
        circ = _numero(t.get('circumference'))
        candidatos.append((2, dict(juez(ident, t), id=ident, x=round(x, 2), y=round(y, 2), especie=especie, diametro=diam or (circ / 3.1416 if circ else None),
                                   alto=_numero(t.get('height')), hoja=t.get('leaf_type'), fuente='OpenStreetMap')))
    # un inventario de posiciones aproximadas (geocodificadas por dirección) no crea un árbol junto a otro ya medido: le pasa su especie y su prueba
    medidos = [c for c in candidatos if not c[1].get('error_m')]
    libres = {id(c[1]) for c in medidos}
    sueltos = []
    for p, a in [c for c in candidatos if c[1].get('error_m')]:
        cerca = [(math.hypot(a['x'] - b['x'], a['y'] - b['y']), b) for _, b in medidos if id(b) in libres]
        d, b = min(cerca, key=lambda q: q[0], default=(1e9, None))
        if d > a['error_m'] or a['veredicto'] == 'fuera' or b['veredicto'] == 'fuera':
            sueltos.append((p + 3, a))                      # después de los medidos
            continue
        libres.discard(id(b))
        b['especie'] = b.get('especie') or a.get('especie')
        b['diametro'] = b.get('diametro') or a.get('diametro')
        if a['veredicto'] == 'probable' and b['veredicto'] == 'supuesto':
            b.update(veredicto=a['veredicto'], prueba=a['prueba'] + ' (emparejado con el árbol más próximo)', inventario=a.get('inventario'))
    puestos = []
    for _, a in sorted(medidos + sueltos, key=lambda c: c[0]):
        if not a.get('error_m') and any((a['x'] - b['x']) ** 2 + (a['y'] - b['y']) ** 2 < 2.5 ** 2 for b in puestos):
            continue
        puestos.append(a)
        (escena['fuera'] if a['veredicto'] == 'fuera' else escena['arboles']).append(dict(a, clase='arboles'))
