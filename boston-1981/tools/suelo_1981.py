"""El suelo de 1981 en polígonos (metros locales): calzadas, aceras, adoquín, ladrillo, hierba, muelles, solares y agua.

    python -X utf8 tools/suelo_1981.py          -> datos/suelo/capas.json  y  datos/suelo/calles.json
    python -X utf8 tools/suelo_1981.py lamina x.jpg

Trazado: ejes de OpenStreetMap (sitúan; las calles del North End son las de antes de 1981). El ancho de calzada de cada calle sale de la
distancia medida a las fachadas. Lo que hoy es parque sobre la autopista soterrada era en 1981 suelo de debajo de la autopista.
"""
import json
import sys
from pathlib import Path

import cv2
import numpy as np
from shapely import set_precision
from shapely.geometry import LineString, MultiPolygon, Point, Polygon, box
from shapely.ops import unary_union
from shapely.strtree import STRtree

import geo
from edificios import BARRIO

R = Path(__file__).resolve().parents[1]
B = R / 'datos/base'
CAJA = box(-800, -1050, 800, 950)
ZONA = BARRIO.buffer(45)                       # con detalle; fuera, suelo llano de fondo
RODADAS = {'primary', 'secondary', 'tertiary', 'residential', 'unclassified', 'living_street', 'service', 'primary_link', 'secondary_link',
           'tertiary_link', 'pedestrian', 'trunk'}


def polis(g):
    if g.is_empty:
        return []
    if isinstance(g, Polygon):
        return [g]
    return [p for h in getattr(g, 'geoms', []) for p in polis(h)]


def osm():
    for e in json.loads((B / 'osm_hoy.json').read_text(encoding='utf-8'))['elements']:
        t = e.get('tags', {})
        if e['type'] == 'way' and 'geometry' in e and t:
            yield t, [geo.a_local(g['lat'], g['lon']) for g in e['geometry']]
        elif e['type'] == 'relation' and t.get('type') == 'multipolygon':
            for m in e.get('members', []):
                if m.get('role') == 'outer' and len(m.get('geometry', [])) > 3:
                    yield t, [geo.a_local(g['lat'], g['lon']) for g in m['geometry']]


def tierra():
    d = np.load(R / 'datos/suelo/mascaras.npz')
    m = (~d['mar'] & ~d['tarima']).astype(np.uint8)

    def vec(m):
        cs, jer = cv2.findContours(cv2.resize(m * 255, None, fx=2, fy=2, interpolation=cv2.INTER_LINEAR) // 128, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_SIMPLE)
        ext, huecos = [], []
        for c, h in zip(cs, jer[0]):
            if len(c) < 3 or cv2.contourArea(c) < 40:
                continue
            c = cv2.approxPolyDP(c, 1.6, True)[:, 0]
            if len(c) < 3:
                continue
            p = Polygon(np.c_[-800 + (c[:, 0] + .5) / 2, 950 - (c[:, 1] + .5) / 2]).buffer(0)
            (ext if h[3] < 0 else huecos).append(p)
        return unary_union(ext).difference(unary_union(huecos))

    return vec(m), vec(d['tarima'].astype(np.uint8))


def capas():
    eds = json.loads((R / 'datos/edificios.json').read_text(encoding='utf-8'))
    casas = [Polygon(e['p']).buffer(0) for e in eds if e['existia_1981']]
    arbol = STRtree(casas)
    solar = unary_union(casas)
    suelo, tarima = tierra()
    calzadas, aceras, adoquin, ladrillo, hierba, calles = [], [], [], [], [], []
    for t, p in osm():
        h = t.get('highway')
        if len(p) < 2:
            continue
        nombre = t.get('name', '')
        if t.get('leisure') in ('park', 'garden', 'playground', 'pitch') or t.get('landuse') in ('cemetery', 'grass', 'recreation_ground'):
            if len(p) > 3:
                g = Polygon(p).buffer(0)
                # el Greenway de hoy no existía: debajo estaba la autopista
                if 'Greenway' not in nombre and (BARRIO.contains(g.representative_point()) or 'Columbus' in nombre):
                    if nombre == 'North Square':
                        adoquin.append(g)
                    elif 'Prado' in nombre or 'Paul Revere Mall' in nombre:
                        ladrillo.append(g)
                    else:
                        hierba.append(g)
            continue
        if not h or t.get('tunnel') in ('yes', 'building_passage') or t.get('area:highway') or int(t.get('layer', '0') or 0) < 0 or t.get('bridge') == 'yes':
            continue
        linea = LineString(p)
        if 'Freedom Trail' in nombre:       # la pinta Clio en salida/historicos
            pass
            continue
        superficie = t.get('surface', '')
        if h == 'pedestrian' and p[0] == p[-1] and len(p) > 3 and t.get('area') == 'yes':
            (adoquin if superficie in ('sett', 'cobblestone', 'unhewn_cobblestone') or nombre == 'North Square' else ladrillo).append(Polygon(p).buffer(0))
            continue
        if h not in RODADAS or not ZONA.intersects(linea) and h in ('service', 'pedestrian'):
            continue
        # medio ancho del corredor: mediana de la distancia a fachada
        ds = []
        for s in np.arange(2.5, linea.length, 5):
            q = linea.interpolate(s)
            i = arbol.nearest(q)
            ds.append(q.distance(casas[i]))
        corredor = float(np.median(ds)) if ds else 9.0
        if h == 'service':
            medio = min(max(corredor, 1.4), 2.4)
        elif h == 'pedestrian':
            medio = min(max(corredor - .2, 1.8), 6)
        else:
            tope = 8.0 if h in ('primary', 'secondary', 'trunk') else 5.0
            medio = float(np.clip(corredor - 1.7, 2.2, tope))
        g = linea.buffer(medio, cap_style='round', join_style='round', quad_segs=3)
        if superficie in ('sett', 'cobblestone', 'unhewn_cobblestone') or nombre == 'North Square':
            adoquin.append(g)
        elif h == 'pedestrian':
            ladrillo.append(g)
        else:
            calzadas.append(g)
        if h != 'service':
            aceras.append(linea.buffer(medio + 2.6, cap_style='round', quad_segs=3))
        calles.append(dict(nombre=nombre, tipo=h, ancho=round(2 * medio, 1), eje=[[round(x, 1), round(y, 1)] for x, y in p]))

    def une(l):
        return set_precision(unary_union(l), .05) if l else Polygon()

    resto = set_precision(suelo.intersection(CAJA), .05)
    out = {}
    for n, g in (('calzada', une(calzadas)), ('adoquin', une(adoquin)), ('ladrillo', une(ladrillo)), ('hierba', une(hierba)),
                 ('acera', une(aceras))):
        g = g.intersection(resto)
        if n == 'acera':
            g = g.difference(set_precision(solar, .05))
        out[n] = g
        resto = resto.difference(g)
    out['patio'] = resto.intersection(set_precision(ZONA, .05))
    out['fondo'] = resto.difference(set_precision(ZONA, .05))
    # datos/revision/diferencias/suelo.json (aérea de c. 1976): donde hoy hay parque o lazo había aparcamiento
    solares = set_precision(unary_union([box(-250, -300, -150, -200), box(-200, -150, -150, -55)]), .05)
    quita = unary_union([out['hierba'], out['calzada'].intersection(box(-200, -150, -150, -55)).difference(box(-200, -75, -150, -55))]).intersection(solares)
    for n in ('hierba', 'calzada'):
        out[n] = out[n].difference(quita)
    out['patio'] = out['patio'].union(set_precision(quita, .05))
    # paseos de Copp's Hill, calcados de la aérea oblicua de c. 1976 (datos/suelo/copps_paseos.json, error de 3 a 5 m);
    # los empalmes entre tramos que la foto no deja ver son supuestos
    trazos = json.loads((R / 'datos/suelo/copps_paseos.json').read_text(encoding='utf-8'))
    for n, mas in (('oeste', [(-92.2, -139.6)]), ('norte_3', None), ('curva_este', None)):
        if mas and trazos[n][-1] != list(mas[0]):
            trazos[n] = trazos[n] + mas
    trazos['norte_3'] = [[-110.2, -129.5]] + trazos['norte_3']
    trazos['curva_este'] = [[-125.6, -121.5]] + trazos['curva_este']

    def suave(p):
        for _ in range(2):              # Chaikin: redondea las esquinas sin mover los extremos
            q = [p[0]]
            for u, v in zip(p[:-1], p[1:]):
                q += [[.75 * u[0] + .25 * v[0], .75 * u[1] + .25 * v[1]], [.25 * u[0] + .75 * v[0], .25 * u[1] + .75 * v[1]]]
            p = q + [p[-1]]
        return p
    paseos = [LineString(suave(t)) for t in trazos.values()]
    senda = set_precision(unary_union([q.buffer(.9) for q in paseos]), .05).intersection(out['hierba'])
    out['hierba'] = out['hierba'].difference(senda)
    out['acera'] = out['acera'].union(senda)
    # delante de la casa de Revere (North Square) es acera, no patio
    plaza = set_precision(Point(80, -538).buffer(28), .05)
    out['acera'] = out['acera'].union(out['patio'].intersection(plaza).difference(set_precision(solar, .05)))
    out['patio'] = out['patio'].difference(plaza)
    # los muelles de más allá de y = 250 (Navy Yard) son de Humphreys
    # Charlestown al oeste de la Navy Yard: solares y césped (verticales de la BRA de hacia 1980 y de 1978); los parques de hoy de
    # City Square y Paul Revere son posteriores (entonces, rampas y solar). El reparto exacto es supuesto.
    charlestown = Polygon([(-800, 120), (-520, 200), (-400, 235), (-400, 950), (-800, 950)])
    viejos = [Polygon(p).buffer(0) for t, p in osm() if len(p) > 3 and t.get('name') in ('Winthrop Square', 'Harvard Mall', 'Monument Square')]
    cerca = set_precision(unary_union([g.buffer(9) for g in casas if g.centroid.y > 150 and g.centroid.x < -250]), .05)
    libre = out['fondo'].intersection(set_precision(charlestown, .05))
    verde = libre.intersection(set_precision(unary_union(viejos), .05)) if viejos else Polygon()
    solar_ch = libre.difference(cerca).difference(verde)
    out['hierba'] = out['hierba'].union(verde)
    out['solar'] = solar_ch
    out['fondo'] = out['fondo'].difference(set_precision(unary_union([verde, solar_ch]), .05))
    # los pantalanes de la dársena de Charlestown (Constitution Marina) son posteriores: fuera (supuesto)
    madera = set_precision(tarima.intersection(box(-800, -1050, 800, 250)).difference(box(-800, -60, -120, 250)), .05)
    out['muelle'] = madera.difference(set_precision(suelo, .05))
    return out, calles, suelo


def main():
    out, calles, suelo = capas()
    (R / 'datos/suelo/capas.json').write_text(json.dumps(
        {n: [[[[round(x, 2), round(y, 2)] for x, y in r.coords] for r in (p.exterior, *p.interiors)] for p in polis(g) if p.area > .3]
         for n, g in out.items()}, separators=(',', ':')), encoding='utf-8')
    (R / 'datos/suelo/calles.json').write_text(json.dumps(calles, ensure_ascii=False), encoding='utf-8')
    print({n: round(g.area) for n, g in out.items()}, 'calles', len({c['nombre'] for c in calles}))
    if len(sys.argv) > 2 and sys.argv[1] == 'lamina':
        from lamina import Lamina
        l = Lamina(-450, -800, 450, 100, 2.0)
        col = dict(calzada=(60, 60, 70), adoquin=(200, 0, 200), ladrillo=(230, 80, 40), hierba=(0, 220, 0), acera=(255, 255, 255),
                   patio=(255, 200, 0), fondo=(120, 120, 255), muelle=(150, 90, 30))
        for n, g in out.items():
            for p in polis(g):
                l.poligono(list(p.exterior.coords), col[n], 1, 120 if not p.interiors else 0)
        l.guardar(sys.argv[2])


if __name__ == '__main__':
    main()
