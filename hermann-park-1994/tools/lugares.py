"""Lugares del plano (tecla M): web/mandos/lugares.json, con lo que consta en datos/inventario.json y su sitio de llegada.

    python -X utf8 tools/lugares.py       (después de zona_web.py, que dibuja plano.jpg y escribe mandos.json)

El formato lo lee D:/dev/motor-web/src/mandos/mapa.js. La llegada se busca sola: el punto pisable más cercano a la distancia pedida,
fuera del agua, de edificios, de la vía y con la vista libre hasta el lugar.
"""
import json
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
from cota import cota  # noqa: E402

R = Path(__file__).resolve().parents[1]
D = np.load(R / 'datos/suelo/tipos.npz')
T, X0, Y1, RES, NOM = D['t'], float(D['x0']), float(D['y1']), float(D['res']), [str(n) for n in D['nombres']]
VIA = np.array([p[:2] for t in json.loads((R / 'datos/trafico.json').read_text(encoding='utf-8'))['trenes'] for p in t['puntos']])
ARB = np.array([[a['x'], a['y']] for a in json.loads((R / 'salida/arboles/especies.json').read_text(encoding='utf-8'))])
INV = [e for e in json.loads((R / 'datos/inventario.json').read_text(encoding='utf-8'))['elementos'] if e.get('x') is not None and e.get('fuente')]
ORTO = 'Ortofoto del 23 de enero de 1995 (posición)'

# id, nombre, original, tipo, (x, y), distancia de llegada, rumbo preferido desde el lugar (grados, 0 = este, 90 = norte), altura de la mirada, año, autor, resumen, placa
L = [
    ('lago', 'Lago', 'Grand Basin, luego McGovern Lake', 'lago', (-13, -451), None, None, 0, 'desde 1925; reforma de 1981-1983', '',
     'El lago con su paseo, los muelles del sur y del oeste, la península arbolada al norte y los dos puentes del brazo noroeste. En la aérea de febrero de 1983 aún está vacío y en obras.', None),
    ('surtidor', 'Surtidor del lago', '', 'fuente', (-65, -483), 46, 180, 4, 'anterior a 1981', '', 'Chorro en la mitad oeste del lago, tan alto como los árboles en los vídeos de 1985 y 1989.', None),
    ('puente_tren', 'Puente del tren miniatura', '', 'puente', (-81, -395), 34, -40, 1, '1958', '', 'El tren cruza por aquí el brazo noroeste del lago, junto al puente de peatones.', None),
    ('puente_peatones', 'Puente de peatones', '', 'puente', (-72, -411), 22, -120, 1, 'en la aérea de febrero de 1983', '', 'Lleva el camino de la orilla oeste a la península arbolada. Se ve en las aéreas de 1983 y 1995 y en los vídeos de 1985 y 1989.', None),
    ('muelle_oeste', 'Muelle del oeste', '', 'lago', (-95, -439), 10, 180, 1, '1983-1988', '', 'Plataforma con jardinera en el centro y dos salientes sobre el agua.', None),
    ('estacion_tren', 'Estación del tren miniatura', '', 'juego', (145, -527), 24, 215, 2, '', '', 'Salida del tren que da la vuelta al parque. Se puede subir con la tecla E cuando está parado.', None),
    ('locomotora_982', 'Locomotora 982', 'Southern Pacific 982', 'monumento', (88, -500), 17, 150, 2, 'en el parque desde 1957', '',
     'Locomotora de vapor negra con su ténder, dentro de una verja, en la orilla este del lago.', None),
    ('estanque_largo', 'Estanque largo', 'Reflection Pool', 'lago', (3, -203), None, None, 0, 'primer llenado en 1925', '', 'Rectángulo de agua entre Sam Houston y el obelisco, con orillas de césped, como en las fotos de 1983.', None),
    ('obelisco', 'Obelisco de los pioneros', 'Pioneer Memorial', 'monumento', (7, -297.5), 16, 90, 5, '1936', 'Frank Teich', 'Obelisco de granito entre el estanque largo y el lago.',
     {'texto': 'PIONEER MEMORIAL\nIN HONOR OF THE PIONEER MEN AND WOMEN OF HOUSTON\nERECTED BY THE SAN JACINTO CENTENNIAL ASSOCIATION\nDEDICATED AUGUST 30, 1936\nTHE ONE HUNDREDTH ANNIVERSARY OF THE FOUNDING OF THE CITY OF HOUSTON',
      'traduccion': 'Monumento a los pioneros. En honor de los hombres y mujeres pioneros de Houston. Levantado por la San Jacinto Centennial Association. Dedicado el 30 de agosto de 1936, en el centenario de la fundación de la ciudad de Houston.'}),
    ('sam_houston', 'Monumento a Sam Houston', 'Sam Houston Monument', 'estatua', (2, -3), 36, -90, 8, '1925', 'Enrico Cerracchio', 'Estatua ecuestre de bronce sobre un gran arco de piedra, inaugurada el 16 de agosto de 1925.', None),
    ('teatro', 'Miller Outdoor Theatre', '', 'edificio', (208, -254), 78, 132, 4, '1968', '', 'Teatro al aire libre de acero corten, con unas 1.700 butacas y la colina de césped para verlo gratis.', None),
    ('atropos_key', 'Atropos Key', '', 'estatua', (174, -184), 9, -45, 2, '1972', 'Hannah Stewart', 'Bronce en lo alto de la colina del teatro.',
     {'texto': 'ATROPOS KEY\nSCULPTOR HANNAH STEWART\nDONOR PATRICIA S. WOODWARD\nGIVEN TO THE CITY OF HOUSTON\nAUGUST 24, 1972', 'traduccion': 'Atropos Key. Escultora: Hannah Stewart. Donante: Patricia S. Woodward. Entregada a la ciudad de Houston el 24 de agosto de 1972.'}),
    ('oliver_twist', 'Oliver Twist', '', 'estatua', (244, -256), 8, 0, 1, '1976', 'Trace Guthrie', 'Niño con el cuenco vacío, junto a la puerta del escenario.', None),
    ('museo', 'Museo de Ciencias Naturales', 'Houston Museum of Natural Science', 'edificio', (152, 28), 75, -80, 6, '1964-1969', '', 'El museo como estaba en 1981, antes de las ampliaciones posteriores.', None),
    ('planetario', 'Planetario Burke Baker', 'Burke Baker Planetarium', 'edificio', (121, -10), 40, -90, 7, 'años sesenta', '', 'La cúpula junto a la entrada del museo.', None),
    ('fuente_mecom', 'Fuente Mecom', 'Mecom Fountain', 'fuente', (3, 271), 34, -90, 3, '1964', 'Eugene Werlin', 'Tres vasos con surtidores en la glorieta, delante del hotel Warwick.', None),
    ('columnata', 'Columnata Mecom-Rockwell', 'Mecom-Rockwell Colonnade', 'monumento', (90, 168), 22, -110, 3, '1968', '', 'Anillo de columnas al norte del museo. El número y la altura de las columnas no están comprobados con fotos de la época.', None),
    ('garden_center', 'Garden Center', 'Houston Garden Center', 'jardin', (287, 9), 34, -90, 3, '1941', 'William Ward Watkin', 'Centro de jardinería de la ciudad, con su rosaleda.', None),
    ('zoo_entrada', 'Entrada del zoológico', 'Houston Zoological Gardens', 'edificio', (48, -622), 21, 110, 2, '', '', 'La entrada principal.', None),
    ('zoo_estanque', 'Estanque central del zoológico', '', 'paisaje', (8, -749), 34, 90, 1, 'años veinte, reformado en los cincuenta', 'Hare & Hare', 'Estanque alargado entre dos hileras de árboles, con las casas de aves y de reptiles a los lados.', None),
    ('acuario', 'Acuario Kipp', 'Herbert A. & Elizabeth N. Kipp Memorial Aquarium', 'edificio', (7, -585), 24, 90, 3, '1981', '', 'Acuario junto a la orilla sur del lago, con tiburones y morenas.', None),
    ('casa_reptiles', 'Casa de los reptiles', 'Reptile House', 'edificio', (57, -774), 24, 180, 3, '1961', 'Irving R. Klein', 'Unas cien vitrinas y unos 250 animales.', None),
    ('casa_aves', 'Casa de las aves tropicales', 'Tropical Bird House', 'edificio', (-37, -764), 24, 0, 3, '1966', '', 'Nave alargada al oeste del estanque central.', None),
    ('elefantes', 'Elefantes', '', 'paisaje', (135, -835), 36, 180, 2, '', '', 'El recinto de los elefantes. La planta del establo es supuesta.', None),
    ('casa_club', 'Casa club del golf', 'Hermann Park Golf Clubhouse', 'edificio', (223, -817), 36, 20, 3, '1933', '', 'Edificio de aire español junto al campo de golf municipal.', None),
    ('golf', 'Campo de golf', 'Hermann Park Golf Course', 'juego', (437, -792), 45, 60, 1, '', '', 'El campo municipal antes de la reforma de 1999: sus greens, sus búnkeres y sus tres estanques.', None),
    ('casa_pioneros', 'Casa de los pioneros', 'Pioneer Memorial Log House', 'edificio', (-272, -1048), 20, 180, 2, '1936', '', 'Casa de troncos de las Hijas de la República de Texas.', None),
    ('dick_dowling', 'Estatua de Dick Dowling', 'Dick Dowling Monument', 'estatua', (15, -1390), 14, -90, 5, '1905; en el parque desde 1958', 'Frank Teich', 'Mármol de Carrara sobre pedestal de granito, en la entrada sur.', None),
    ('bayou', 'Brays Bayou', '', 'paisaje', (250, -1545), None, None, 0, '1956-1959', '', 'El arroyo canalizado que cierra el parque por el sur, con sus taludes de césped.', None),
    ('ambar_glorieta', 'Liquidámbar junto a la glorieta', 'Liquidambar styraciflua', 'paisaje', (266.5, 21.5), 16, 180, 3, '', '', 'Señalado con un círculo en el pie. Es el liquidámbar con mejor prueba: identificado hoy en el sitio y con copa en la aérea de 1983.', None),
    ('ambar_museo', 'Liquidámbar del museo', 'Liquidambar styraciflua', 'paisaje', (74, 77.3), 16, 180, 3, '', '', 'Señalado con un círculo en el pie. Hay liquidámbares identificados hoy en esta arboleda; puede ser este o un vecino.', None),
    ('ambar_sur', 'Liquidámbar del sur', 'Liquidambar styraciflua', 'paisaje', (-18.4, -1104.9), 16, 180, 3, '', '', 'Señalado con un círculo en el pie. Es el más dudoso: el identificado hoy está a unos 20 m.', None),
    ('ambar_oeste', 'Liquidámbar del oeste', 'Liquidambar styraciflua', 'paisaje', (-432.7, 78), 16, 180, 3, '', '', 'Círculo azul: identificado hoy en el sitio, pero en la aérea de 1983 era césped.', None),
]
FIJAS = {'lago': ((10, -548), (0, -430, 1)), 'estanque_largo': ((4, -290), (2, -3, 8)), 'bayou': ((330, -1505), (250, -1545, -6))}
PISA = [NOM.index(n) for n in ('cesped', 'pradera', 'green', 'bosque', 'tierra', 'senda', 'hormigon', 'plaza') if n in NOM]
MALO = [NOM.index(n) for n in ('agua', 'edificio', 'canal') if n in NOM]


def tipo(x, y):
    i, j = int((Y1 - y) / RES), int((x - X0) / RES)
    return int(T[i, j]) if 0 <= i < T.shape[0] and 0 <= j < T.shape[1] else -1


def llegada(x, y, d, rumbo):
    mejor = None
    for k in (1, .85, 1.2, .7, 1.45, 1.8):
        for a in range(0, 360, 6):
            q = math.radians(a)
            px, py = x + math.cos(q) * d * k, y + math.sin(q) * d * k
            if tipo(px, py) not in PISA or any(tipo(px + e, py + f) in MALO for e, f in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                continue
            if np.hypot(*(VIA - (px, py)).T).min() < 3 or np.hypot(*(ARB - (px, py)).T).min() < 2.2:
                continue
            # troncos delante de la mirada, en los dos primeros tercios del camino
            s = np.array([x - px, y - py]) / (d * k)
            r = ARB - (px, py)
            a_lo_largo, al_lado = r @ s, np.abs(r @ (-s[1], s[0]))
            estorbos = int(((a_lo_largo > 0) & (a_lo_largo < d * k * .8) & (al_lado < 1.6)).sum())
            giro = abs((a - rumbo + 180) % 360 - 180)
            nota = giro / 30 + abs(k - 1) * 3 + estorbos * 2.5
            if mejor is None or nota < mejor[0]:
                mejor = (nota, px, py)
    return mejor


def fuentes(x, y):
    e = min(INV, key=lambda q: math.hypot(q['x'] - x, q['y'] - y))
    return [ORTO] + ((e['fuente'] if isinstance(e['fuente'], list) else [str(e['fuente'])]) if math.hypot(e['x'] - x, e['y'] - y) < 12 else ['datos/inventario.json (proyecto)'])


def main():
    m = json.loads((R / 'web/mandos/mandos.json').read_text(encoding='utf-8'))
    sal = []
    for i, n, o, t, (x, y), d, rumbo, alto, ano, autor, resumen, placa in L:
        if i in FIJAS:
            p, q = FIJAS[i]
        else:
            e = llegada(x, y, d, rumbo)
            if not e:
                sys.exit(f'{i}: no hay sitio de llegada')
            p, q = (e[1], e[2]), (x, y, alto)
            if e[0] > 4:
                print('dudosa', i, [round(v, 1) for v in e])
        sal.append({'id': i, 'nombre': n, 'original': o, 'tipo': t, 'pos': [x, y], 'ano': ano, 'autor': autor, 'resumen': resumen, 'placa': placa, 'fotos': [], 'modelo': None,
                    'llegada': {'pos': [round(p[0], 1), round(p[1], 1)], 'mira': [q[0], q[1], round(float(cota(q[0], q[1])) + q[2], 2)]},
                    'fuentes': fuentes(x, y), 'dudas': ''})
    datos = {'titulo': 'Hermann Park', 'subtitulo': 'Plano del parque · 17 de octubre de 1981', 'plano': {**m['plano'], 'f': m['plano']['f'].split('/')[-1]}, 'rotulos': m['rotulos'], 'lugares': sal}
    (R / 'web/mandos/lugares.json').write_text(json.dumps(datos, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
    print(len(sal), 'lugares')


if __name__ == '__main__':
    main()
