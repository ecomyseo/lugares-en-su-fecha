"""Pone en museo.json las alturas medidas en el lidar HCFCD de 2001 (percentiles sobre el suelo).

Uso: python tools/museo_alturas.py
"""
import json
from pathlib import Path

RUTA = Path(__file__).resolve().parents[1] / 'datos/investigacion/museo.json'
ALTURAS = {
    'museo_cuerpo_1969': (11.6, 'cubierta general 11,6 m; partes altas 15,4 m'),
    'museo_abanico': (16.9, 'cubierta plana a 16,9 m'),
    'museo_hexagono': (15.4, 'cubierta a 15,4 m'),
    'museo_galeria_entrada': (11.1, 'cubierta a 11,1 m; puntos altos 12,4 m'),
    'museo_bloque_noreste': (17.0, 'entre 15 y 18 m; puntos altos 22 m'),
    'museo_tambor_norte': (8.5, 'cubierta a 8,5-9 m'),
    'planetario_burke_baker': (12.0, 'coronación de la cúpula a 12 m'),
    'mariposario_cockrell': (22.0, 'coronación a 22 m, coherente con los 70 pies publicados'),
}


def main():
    datos = json.loads(RUTA.read_text(encoding='utf-8'))
    for e in datos:
        if e['id'] in ALTURAS:
            alto, detalle = ALTURAS[e['id']]
            m = e.setdefault('medidas', {})
            m.pop('alto_m_estimado', None)
            m['alto_m_lidar_2001'] = alto
            m['detalle_alturas'] = detalle
    RUTA.write_text(json.dumps(datos, ensure_ascii=False, indent=1), encoding='utf-8')
    dudas = RUTA.parents[1] / 'dudas/museo.json'
    lista = json.loads(dudas.read_text(encoding='utf-8'))
    for d in lista:
        if d['tema'] == 'alturas':
            d['duda'] = ('Las alturas del museo salen del lidar de 2001 (posterior a 1994); la del Garden Center '
                         'y las de los vecinos siguen sin medir.')
            d['como_resolver'] = 'Lidar 2001 sobre cada huella.'
        elif d['tema'] == 'tambor norte':
            d['duda'] = ('Volumen circular de unos 39 m de diámetro y 8,5 m de alto al norte del museo, '
                         'presente en 1981 y 1995: uso sin identificar.')
            d['como_resolver'] = 'Fotos anteriores a 1995.'
        elif d['tema'] == 'mariposario':
            d['duda'] = 'Diámetro de la boca superior e inclinación del cono sin medir.'
    dudas.write_text(json.dumps(lista, ensure_ascii=False, indent=1), encoding='utf-8')


if __name__ == '__main__':
    main()
