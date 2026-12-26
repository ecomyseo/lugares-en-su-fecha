"""Lugares del plano (tecla M): web/mandos/lugares.json, con lo que consta en datos/revision/parcelas.

    python -X utf8 tools/lugares.py       (lo llama zona_web.py, que antes dibuja plano.jpg y escribe mandos.json)

El formato lo lee D:/dev/motor-web/src/mandos/mapa.js.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from cota import cota  # noqa: E402

R = Path(__file__).resolve().parents[1]
DUDA = 'Sin foto de 1976-1991: el aspecto de la fachada es supuesto.'
# id de la ficha, nombre, original, tipo, (x, y), desde, altura de la mirada, año, autor, resumen, duda
L = [
    ('monumento-clay', 'Henry Clay', 'Henry Clay Monument', 'estatua', (0, 0), (-13, 3), 5, '', 'Joel T. Hart', 'En el centro de la plaza, mirando al oeste.', ''),
    ('monumento-franklin', 'Benjamin Franklin', 'Benjamin Franklin', 'estatua', (43.2, -9.9), (54, -12.5), 3, '1926', '', 'Regalo de H. W. Gustine, del lado de Camp Street.', ''),
    ('monumento-mcdonogh', 'John McDonogh', 'John McDonogh Monument', 'estatua', (-42.9, 10.6), (-53, 13), 2.5, '1898', '', 'Busto con dos niños al pie, del lado de St. Charles Avenue.', ''),
    ('gallier_hall', 'Gallier Hall', 'Gallier Hall', 'edificio', (-99, 29), (-55, 19), 8, '1853', '', 'Pórtico jónico de seis columnas, en el 545 de St. Charles Avenue.', ''),
    ('fifth_circuit', 'Tribunal de Apelaciones', 'U.S. Court of Appeals, Fifth Circuit', 'edificio', (110, -58), (47, -28), 8, '1915', '', 'En el 600 de Camp Street.', DUDA),
    ('hebert', 'Edificio F. Edward Hébert', 'F. Edward Hébert Federal Building', 'edificio', (-7, -95), (-2, -44), 14, '1939', 'Howard L. Cheney', 'Edificio federal Art Déco, en el 600 de South Maestri Place.', DUDA),
    ('hale_boggs', 'Edificio Hale Boggs', 'Hale Boggs Federal Building', 'edificio', (166, 12), (72, 8), 20, '', '', 'Edificio federal y juzgado, en el 500 de Poydras Street.', DUDA),
    ('lafayette_hotel', 'Lafayette Hotel', 'Lafayette Hotel', 'edificio', (-59, -81), (-47, -40), 10, '', '', 'En South Maestri Place, esquina a St. Charles Avenue.', DUDA),
    ('soule_college', 'Antiguo Soulé College', 'Soulé College', 'edificio', (-85, -10), (-57, -6), 8, '1902', '', 'El colegio se mudó en 1923.', DUDA),
]


def enlaces(ficha):
    e = ficha.get('encontrado') or []
    return [q['enlace'] for q in e if q.get('enlace')] or ['OpenStreetMap (ODbL): posición']


def main():
    m = json.loads((R / 'web/mandos/mandos.json').read_text(encoding='utf-8'))
    sal = []
    for i, n, o, t, (x, y), p, alto, ano, autor, resumen, duda in L:
        f = json.loads((R / f'datos/revision/parcelas/{i}.json').read_text(encoding='utf-8'))
        sal.append({'id': i, 'nombre': n, 'original': o, 'tipo': t, 'pos': [x, y], 'ano': ano, 'autor': autor, 'resumen': resumen, 'placa': None, 'fotos': [], 'modelo': None,
                    'llegada': {'pos': list(p), 'mira': [x, y, round(float(cota(x, y)) + alto, 2)]}, 'fuentes': enlaces(f), 'dudas': duda})
    datos = {'titulo': 'Lafayette Square', 'subtitulo': 'Plano de la plaza · 1981', 'plano': {**m['plano'], 'f': m['plano']['f'].split('/')[-1]}, 'rotulos': m['rotulos'], 'lugares': sal}
    (R / 'web/mandos/lugares.json').write_text(json.dumps(datos, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
    print(len(sal), 'lugares')


if __name__ == '__main__':
    main()
