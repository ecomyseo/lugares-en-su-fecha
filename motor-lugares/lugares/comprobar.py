"""Paso 5, «comprobar»: mira lo construido (no lo que se quiso construir) y termina en fallo si algo está mal."""
import json

import shapely
from shapely.geometry import Point, Polygon
from shapely.ops import unary_union

from .comun import leer
from .escena import Juez
from .fechas import INICIO, FIN, de_etiquetas, intervalo


def fechas_de_origen(lugar):
    """Id -> (inicio, fin) leídos otra vez de las descargas, sin pasar por el veredicto que ya se dio."""
    datos, out = lugar.carpeta / 'datos', {}
    for f, de in (('osm.json', 'osm'), ('ohm.json', 'ohm')):
        for e in leer(datos / f)['elements']:
            t = e.get('tags', {})
            out[f'{de}/{e["type"]}/{e["id"]}'] = (de_etiquetas(t, INICIO)[0], de_etiquetas(t, FIN)[0])
    for m in leer(datos / 'municipal.json')['edificios']:
        out[m['id']] = (intervalo(m.get('ano')), None)
    for x in lugar.extra.get('pruebas', []):             # correcciones con fuente escritas en lugar.json
        if 'construido' in x and x.get('fuente'):
            out[str(x['id'])] = (intervalo(x['construido']), out.get(str(x['id']), (None, None))[1])
    return out


def comprobar(lugar):
    """Devuelve la lista de fallos."""
    datos, salida, web = lugar.carpeta / 'datos', lugar.carpeta / 'salida', lugar.carpeta / 'web'
    fallos = []
    escena = leer(datos / 'escena.json')
    capas = {k: shapely.from_geojson(v) for k, v in leer(datos / 'capas.json').items()}

    # 1. troncos: se leen de las instancias que ve la fábrica
    huellas = unary_union([Polygon(e['p']).buffer(0) for e in escena['edificios']])
    mojado = unary_union([capas.get(k, Polygon()) for k in ('agua', 'fuente')])
    calzada = capas.get('calzada', Polygon())
    n = 0
    for nombre, lista in leer(salida / 'arboles' / 'instancias.json')['instancias'].items():
        for x, y, *_ in lista:
            n += 1
            p = Point(x, y)
            for zona, texto in ((mojado, 'en el agua'), (calzada, 'en la calzada'), (huellas, 'dentro de un edificio')):
                if zona.contains(p):
                    fallos.append(f'tronco {texto}: {nombre} en ({x}, {y})')

    # 2. época: ningún edificio puesto puede tener en origen una fecha posterior ni estar ya derribado
    origen, juez = fechas_de_origen(lugar), Juez(lugar)
    for e in leer(salida / 'edificios' / 'indice.json'):
        ini, fin = origen.get(e['id'], origen.get(e['id'].rsplit('/', 1)[0] if e['id'].count('/') > (2 if e['id'].startswith(('osm', 'ohm')) else 0) else e['id'], (None, None)))
        if ini and ini[0] and ini[0] > juez.fecha:
            fallos.append(f'edificio fuera de época: {e["id"]} empieza en {ini[0]}')
        if fin and fin[1] and fin[1] < juez.fecha:
            fallos.append(f'edificio fuera de época: {e["id"]} acabó en {fin[1]}')
        if e['veredicto'] == 'fuera':
            fallos.append(f'edificio fuera de época construido: {e["id"]}')

    # 3. la fábrica, sin avisos
    log = datos / 'fabrica.log'
    if not log.exists():
        fallos.append('no hay registro de la fábrica: falta el paso «montar»')
    else:
        for linea in log.read_text(encoding='utf-8', errors='replace').splitlines():
            if linea.startswith('AVISO') or 'Error' in linea or 'Warning' in linea:
                fallos.append(f'fábrica: {linea[:200]}')

    # 4. la web tiene todo lo que nombra
    mundo_f = web / 'datos' / 'mundo.json'
    if not mundo_f.exists():
        fallos.append('no existe web/datos/mundo.json')
    else:
        def rutas(o):
            if isinstance(o, dict):
                for k, v in o.items():
                    if k in ('f', 'json') and isinstance(v, str):
                        yield v
                    else:
                        yield from rutas(v)
            elif isinstance(o, list):
                for v in o:
                    yield from rutas(v)

        luz = web / 'datos' / 'luz' / 'luz.json'
        pide = list(rutas(leer(mundo_f))) + (list(rutas(json.loads(luz.read_text(encoding='utf-8')))) if luz.exists() else ['luz/luz.json'])
        fallos += [f'falta web/datos/{f}' for f in pide if not (web / 'datos' / f).exists()]
        fallos += [f'falta web/{f}' for f in ('index.html', 'zona.json', 'mandos/mandos.json', 'mandos/plano.png', 'mandos/blando.bin') if not (web / f).exists()]
    if not fallos:
        print(f'  todo bien: {n} troncos en su sitio, {len(escena["edificios"])} edificios de la época, fábrica sin avisos y web completa')
    return fallos
