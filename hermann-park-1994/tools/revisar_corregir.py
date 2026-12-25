"""Correcciones de la revisión a datos/investigacion, datos/dudas y el censo de árboles.

Se puede lanzar varias veces. Cada corrección se comprobó sobre la ortofoto de 23/01/1995.
"""
import collections
import json
import re
from pathlib import Path

from PIL import Image, ImageDraw

from geo import a_latlon, a_local, local_a_pixel, transformacion

RAIZ = Path(__file__).resolve().parents[1]
DATOS = RAIZ / 'datos'
ORTO = 'Ortofoto TxGIO TOP96 1 m (vuelo 23/01/1995), datos/base/orto_1995.png'


def lee(ruta):
    return json.loads((DATOS / ruta).read_text(encoding='utf-8'))


def guarda(ruta, datos):
    (DATOS / ruta).write_text(json.dumps(datos, ensure_ascii=False, indent=1), encoding='utf-8')


def elementos(datos):
    return datos if isinstance(datos, list) else datos['elementos']


def anota(e, texto):
    if texto not in str(e.get('notas') or ''):
        e['notas'] = f"{e.get('notas') or ''} REVISIÓN: {texto}".strip()


def pon(lista, nuevo):
    for i, e in enumerate(lista):
        if e['id'] == nuevo['id']:
            lista[i] = nuevo
            return
    lista.append(nuevo)


def fechas_de_las_aereas():
    """Las aéreas del proyecto son de 17/02/1983 y 23/01/1995, no de «1981» ni «1995-96»."""
    comunes = [
        (r'NHAP 1981-83', 'NHAP 17/02/1983'),
        (r'(?<=aérea de )1981-83|(?<=CIR de )1981-83', '17/02/1983'),
        (r'(?i)\b(ortofotos?|aérea|CIR(?: TOP)?|TOP)( de)? 1995-96', r'\1 de 23/01/1995'),
        (r'(?<=se ve en )1995-96', '23/01/1995'),
        (r'(?<=la de )1995-96|(?<=en )1995-96(?= queda)', '23/01/1995'),
    ]
    museo = [
        (r'NHAP 1981', 'NHAP 17/02/1983'),
        (r'1981 y (?:ortofoto )?(?:de )?(?:1995-96|23/01/1995|1995\b)', '17/02/1983 y 23/01/1995'),
        (r'(entre|posterior a|anterior a|existe en) 1981', r'\1 1983'),
        (r'cubierta_1981', 'cubierta_1983'),
    ]
    for ruta, reglas in (('investigacion/museo.json', comunes + museo), ('dudas/museo.json', museo + comunes),
                         ('investigacion/zoo.json', comunes), ('dudas/zoo.json', comunes),
                         ('fuentes_museo.md', comunes + museo), ('fuentes_zoo.md', comunes)):
        p = DATOS / ruta
        t = p.read_text(encoding='utf-8')
        for patron, cambio in reglas:
            t = re.sub(patron, cambio, t)
        p.write_text(t, encoding='utf-8')
    d = lee('dudas/museo.json')
    d = [x for x in d if x.get('tema') != 'fecha de la ortofoto']
    guarda('dudas/museo.json', d)


def calles():
    golf = lee('investigacion/golf_y_arboles.json')
    for e in elementos(golf):
        if e['id'] in ('via_98237196', 'via_98237201'):
            e['estado_1994'] = 'no'
            anota(e, 'en la ortofoto de 23/01/1995 el agua del Brays Bayou es continua en este punto (x≈60, '
                     'y≈-1560): no había puente de Cambridge Street. No construirlo.')
    guarda('investigacion/golf_y_arboles.json', golf)
    museo = lee('investigacion/museo.json')
    for e in elementos(museo):
        if e['id'] == 'calle_hermann_museum_circle':
            e['estado_1994'] = 'no'
            anota(e, 'en la ortofoto de 23/01/1995 no hay calle ahí: el trazado cruza naves. No construirla.')
    guarda('investigacion/museo.json', museo)


def lago_y_parque():
    teatro = lee('investigacion/teatro_y_parque.json')
    lista = elementos(teatro)
    bueno = next(e for e in lista if e['id'] == 'surtidor_lago')
    lago = lee('investigacion/lago.json')
    for e in elementos(lago):
        if e['id'] == 'surtidor_lago':
            e['lat'], e['lon'] = bueno['lat'], bueno['lon']
            anota(e, 'centrado en el punto blanco del chorro (x=-65, y=-483); la posición anterior caía en la estela.')
    guarda('investigacion/lago.json', lago)

    lat, lon = (round(v, 6) for v in a_latlon(90, 168))
    pon(lista, {
        'id': 'columnata_mecom_rockwell', 'nombre': 'Mecom-Rockwell Colonnade', 'tipo': 'columnata',
        'lat': lat, 'lon': lon, 'medidas': {'diametro_m_estimado': 18},
        'materiales': 'columnas de caliza del Miller Outdoor Theatre de 1923 en torno a un estanque circular',
        'colores': {'caliza': '#cfc5ad'}, 'estado_1994': 'si', 'fecha_construccion': '1968',
        'fuente': f'https://hermannpark.org/place/mecom-rockwell-colonnade/ (consulta 24/12/2026); {ORTO}',
        'notas': 'Añadida en la revisión: faltaba. Anillo visible en 1983 y 1995. Número, orden y altura de las '
                 'columnas sin comprobar en fotos anteriores a 1995.',
    })
    lat, lon = (round(v, 6) for v in a_latlon(-462, -702))
    for e in lista:
        if e['id'] == 'george_hermann':
            e['lat'], e['lon'] = lat, lon
            anota(e, 'posición de OpenStreetMap (hoy); en la ortofoto de 1995 ya hay ahí una plazoleta circular '
                     'de unos 16 m con un punto central. Sigue dudoso: no prueba que la estatua estuviera en 1994.')
    guarda('investigacion/teatro_y_parque.json', teatro)

    zoo = lee('investigacion/zoo.json')
    for e in elementos(zoo):
        if e['id'] == 'plaza_entrada':
            e['id'] = 'zoo_plaza_entrada'  # el museo tiene otra con el mismo id
        if e['id'] == 'guepardos':
            e['estado_1994'], e['tipo'] = 'si', 'obra'
            e['nombre'] = 'Recinto de guepardos en obras (abrió en enero de 1995)'
            anota(e, 'se modela como obra vallada, sin animales.')
    guarda('investigacion/zoo.json', zoo)


def arboles():
    """Quita las copas del censo que caen en el agua o sobre un edificio digitalizado."""
    patron = re.compile(r'lago_mcgovern|estanque_largo|golf_estanque|japones_estanque|estanque_golf|museo_|nave_|'
                        r'hospital|acuario|centro_brown|golf_casa|golf_nave|miller_caja|concesion|casa_reptiles|casa_aves')
    t = transformacion()
    mascara = Image.new('1', (t['ancho'], t['alto']))
    d = ImageDraw.Draw(mascara)
    for tema in ('lago', 'museo', 'zoo', 'teatro_y_parque', 'golf_y_arboles'):
        for e in elementos(lee(f'investigacion/{tema}.json')):
            if e.get('poligono') and patron.match(e['id']):
                d.polygon([local_a_pixel(*a_local(*p[:2])) for p in e['poligono']], fill=1)
    censo = lee('base/arboles_1995.json')
    antes = len(censo['arboles'])
    censo['arboles'] = [a for a in censo['arboles']
                        if not mascara.getpixel(tuple(int(v) for v in local_a_pixel(a['x'], a['y'])))]
    censo['total'] = len(censo['arboles'])
    censo['por_grupo'] = dict(collections.Counter(a['grupo_1995'] for a in censo['arboles']))
    (DATOS / 'base/arboles_1995.json').write_text(json.dumps(censo, ensure_ascii=False), encoding='utf-8')
    print('árboles quitados:', antes - censo['total'], 'quedan:', censo['total'])


if __name__ == '__main__':
    fechas_de_las_aereas()
    calles()
    lago_y_parque()
    arboles()
