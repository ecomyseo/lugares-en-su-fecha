"""Añade a datos/investigacion/museo.json las calles del entorno norte (trazado actual de OSM).

Uso: python tools/museo_calles.py
"""
import json
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
CALLES = ['Hermann Drive', 'San Jacinto Street', 'Caroline Street', 'Fannin Street', 'Main Street',
          'Montrose Boulevard', 'Binz Street', 'Hermann Circle Drive', 'Hermann Museum Circle']


def main():
    osm = json.loads((RAIZ / 'datos/base/osm_museo_norte.json').read_text(encoding='utf-8'))
    ruta = RAIZ / 'datos/investigacion/museo.json'
    datos = [e for e in json.loads(ruta.read_text(encoding='utf-8')) if e.get('tipo') != 'calle']
    for nombre in CALLES:
        tramos = [[[p['lat'], p['lon']] for p in e['geometry']] for e in osm['elements']
                  if e.get('tags', {}).get('name') == nombre and 'highway' in e.get('tags', {}) and 'geometry' in e]
        if not tramos:
            print('sin tramos:', nombre)
            continue
        datos.append({'id': 'calle_' + nombre.lower().replace(' ', '_'), 'nombre': nombre, 'tipo': 'calle',
                      'lineas': tramos, 'estado_1994': 'dudoso',
                      'fuente': 'OpenStreetMap, consulta del 24-12-2026',
                      'notas': 'Trazado y sentidos de hoy; contrastar con la ortofoto de 1995. '
                               'No copiar la vía del tranvía ni el mobiliario actual.'})
        print(nombre, len(tramos))
    ruta.write_text(json.dumps(datos, ensure_ascii=False, indent=1), encoding='utf-8')
    print('elementos:', len(datos))


if __name__ == '__main__':
    main()
