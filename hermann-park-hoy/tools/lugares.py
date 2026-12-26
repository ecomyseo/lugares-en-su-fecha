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
ORTO = 'OpenStreetMap (ODbL) y aérea NAIP de 2022 (posición)'
PARQUE = 'Hermann Park Conservancy, hermannpark.org'

# id, nombre, original, tipo, (x, y), distancia de llegada, rumbo preferido desde el lugar (grados, 0 = este, 90 = norte), altura de la mirada, año, autor, resumen, placa
L = [
    ('lago', 'Lago McGovern', 'McGovern Lake', 'lago', (-13, -451), None, None, 0, 'ampliado en 2001', '', 'El lago, ampliado y con tres islas desde 2001; dos son para las aves.', None),
    ('isla_aves', 'Isla de las aves', 'Bird Island', 'paisaje', (-111, -489), 48, -60, 3, '2001', '', 'Una de las dos islas reservadas a las aves.', None),
    ('barcas', 'Embarcadero de las barcas', 'Pedal Boat Dock', 'juego', (109, -447), 22, 200, 1, '', '', 'Barcas de pedales, en su propia laguna.', None),
    ('kinder', 'Estación del tren', 'Kinder Station', 'juego', (141, -525), 24, 180, 2, '', '', 'La estación de hoy, en Lake Plaza.', None),
    ('estanque', 'Estanque Jones', 'Mary Gibbs and Jesse H. Jones Reflecting Pool', 'lago', (2, -178), None, None, 0, 'obra de 2001-2003', '', 'El estanque largo, hoy con bordes de piedra y robles a los dos lados.', None),
    ('obelisco', 'Obelisco de los pioneros', 'Pioneer Memorial', 'monumento', (3.4, -328), 18, -90, 5, '1936; cambiado de sitio en la reforma', 'Frank Teich', 'El obelisco, hoy en una plaza entre el estanque y el lago.', None),
    ('sam_houston', 'Monumento a Sam Houston', 'Sam Houston Monument', 'estatua', (2, -3), 36, -90, 8, '1925', 'Enrico Cerracchio', 'Estatua ecuestre de bronce sobre un gran arco de piedra.', None),
    ('teatro', 'Miller Outdoor Theatre', '', 'edificio', (208, -254), 78, 132, 4, '1968', '', 'Teatro al aire libre con su colina de césped.', None),
    ('jardines', 'Jardines del centenario', 'McGovern Centennial Gardens', 'jardin', (306, -65), 40, 0, 2, '2014', '', 'Abiertos en 2014 donde estuvo el Garden Center.', None),
    ('monticulo', 'El montículo', 'The Mount', 'paisaje', (291, -3), 34, -45, 6, '2014', '', 'Montículo con un camino en espiral hasta el mirador.', None),
    ('rosaleda', 'Rosaleda', 'Rose Garden', 'jardin', (351, -101), 20, 45, 1, '2014', '', 'La rosaleda en abanico de los jardines del centenario.', None),
    ('pabellon', 'Pabellón de la amistad', 'Friendship Pavilion', 'monumento', (362, -148), 16, 90, 3, 'traído aquí en 2014', '', 'Regalo de Taipéi, la ciudad hermana de Houston; estaba en el Garden Center.', None),
    ('jardin_japones', 'Jardín japonés', 'Japanese Garden', 'jardin', (-141, -241), 20, 0, 1, '1992', 'Ken Nakajima', 'Sendas, estanques y azaleas bajo los pinos. No existía en 1981.', None),
    ('museo', 'Museo de Ciencias Naturales', 'Houston Museum of Natural Science', 'edificio', (97, 34), 85, -70, 6, '', '', 'El museo con sus ampliaciones posteriores a 1981.', None),
    ('fuente_mecom', 'Fuente Mecom', 'Mecom Fountain', 'fuente', (3, 271), 34, -90, 3, '1964', 'Eugene Werlin', 'Tres vasos con surtidores en la glorieta.', None),
    ('columnata', 'Columnata Mecom-Rockwell', 'Mecom Rockwell Colonnade', 'monumento', (90, 168), 22, -110, 3, '1968', '', 'Anillo de columnas al norte del museo.', None),
    ('commons', 'The Commons', '', 'jardin', (-298, -553), 45, 90, 2, 'posterior a 2022', '', 'Zona de juegos nueva. En la aérea de 2022 aún no está; su planta sale de OpenStreetMap.', None),
    ('golf', 'Campo de golf', 'Hermann Park Golf Course', 'juego', (497, -731), 45, 60, 1, '', '', 'El campo municipal con su trazado de hoy.', None),
    ('casa_pioneros', 'Casa de los pioneros', 'Pioneer Memorial Log House', 'edificio', (-280, -1060), 20, 180, 2, '1936', '', 'Casa de troncos de las Hijas de la República de Texas.', None),
    ('george_hermann', 'George Hermann', 'George Hermann Statue', 'estatua', (-462, -702), 14, 0, 3, '', '', 'Estatua de quien regaló los terrenos del parque.', None),
    ('dick_dowling', 'Estatua de Dick Dowling', 'Dick Dowling Statue', 'estatua', (15, -1390), 14, -90, 5, '1905', 'Frank Teich', 'Mármol de Carrara sobre pedestal de granito.', None),
    ('bayou', 'Brays Bayou', '', 'paisaje', (250, -1545), None, None, 0, '', '', 'El arroyo canalizado que cierra el parque por el sur.', None),
]
FIJAS = {'lago': ((2, -520), (0, -430, 1)), 'estanque': ((3, -352), (3, -200, 3)), 'bayou': ((330, -1505), (250, -1545, -6))}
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
    return [ORTO, PARQUE]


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
    datos = {'titulo': 'Hermann Park', 'subtitulo': 'Plano del parque · hoy', 'plano': {**m['plano'], 'f': m['plano']['f'].split('/')[-1]}, 'rotulos': m['rotulos'], 'lugares': sal}
    (R / 'web/mandos/lugares.json').write_text(json.dumps(datos, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
    print(len(sal), 'lugares')


if __name__ == '__main__':
    main()
