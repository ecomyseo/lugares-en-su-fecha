"""Un lugar inventado, sin red: una calle, un estanque, tres casas (una posterior a la fecha) y árboles mal y bien puestos."""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from lugares.comun import Plano, cargar_lugar, escribir  # noqa: E402

P = Plano(40.0, -3.0)


def geo(puntos):
    return [dict(zip(('lat', 'lon'), P.latlon(x, y))) for x, y in puntos]


def cuadro(x, y, lado):
    return [(x, y), (x + lado, y), (x + lado, y + lado), (x, y + lado), (x, y)]


def way(n, puntos, **etiquetas):
    return {'type': 'way', 'id': n, 'geometry': geo(puntos), 'tags': etiquetas}


def nodo(n, x, y, **etiquetas):
    lat, lon = P.latlon(x, y)
    return {'type': 'node', 'id': n, 'lat': lat, 'lon': lon, 'tags': etiquetas}


def lugar(carpeta, extra=None):
    carpeta = Path(carpeta)
    d = dict({'nombre': 'Sintético', 'centro': [40.0, -3.0], 'radio': 60, 'fecha': '1985-05-20', 'hora': '12:00', 'zona_horaria': 'Europe/Madrid', 'carpeta': 'obra'}, **(extra or {}))
    escribir(carpeta / 'lugar.json', d)
    L = cargar_lugar(carpeta / 'lugar.json')
    datos = L.carpeta / 'datos'
    osm = [way(1, cuadro(10, 10, 8), building='yes', start_date='1930', height='9'),
           way(2, cuadro(-30, 10, 8), building='yes', start_date='1999', height='9'),
           way(3, cuadro(10, -30, 8), building='yes'),
           way(4, [(-80, 0), (80, 0)], highway='residential', name='Calle de Ejemplo'),
           way(5, cuadro(-40, -40, 15), natural='water'),
           nodo(11, 0, 20, natural='tree', species='Platanus'),
           nodo(12, -33, -33, natural='tree'),                       # en el estanque
           nodo(13, 14, 14, natural='tree'),                         # dentro de una casa
           nodo(14, 30, 4.0, natural='tree'),                        # al borde de la calzada: se arrima
           nodo(15, 40, 20, natural='tree', start_date='2010')]
    escribir(datos / 'osm.json', {'elements': osm})
    escribir(datos / 'ohm.json', {'elements': [way(100, cuadro(10, -30, 8), building='yes', start_date='1890', end_date='1950'),
                                               way(101, cuadro(30, -30, 8), building='yes', start_date='1890', end_date='1950')]})
    escribir(datos / 'municipal.json', {'edificios': [], 'arboles': []})
    np.savez_compressed(datos / 'terreno.npz', z=np.full((241, 241), 100, np.float32), x0=-120, y0=-120)
    return L


def leer(f):
    return json.loads(Path(f).read_text(encoding='utf-8'))
