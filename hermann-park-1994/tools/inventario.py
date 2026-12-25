"""Une todos los temas en datos/inventario.json, sin repetidos y con x, y locales."""
import collections
import json
from pathlib import Path

from geo import a_latlon, a_local

RAIZ = Path(__file__).resolve().parents[1]
DATOS = RAIZ / 'datos'
TEMAS = ('lago', 'museo', 'teatro_y_parque', 'zoo', 'golf_y_arboles', 'tren')

# Repetidos entre temas: (tema, id que sobra) -> id que se queda (None: no es un objeto del parque).
SOBRA = {
    ('lago', 'japones_estanque_oeste'): 'jardin_estanque_oeste',
    ('lago', 'japones_estanque_este'): 'jardin_estanque_este',
    ('teatro_y_parque', 'surtidor_lago'): 'surtidor_lago',
    ('teatro_y_parque', 'locomotora_sp982'): 'locomotora_982',
    ('tren', 'tren_locomotora_sp982'): 'locomotora_982',
    ('teatro_y_parque', 'muelles_pesca'): 'muelle_pesca_oeste',
    ('teatro_y_parque', 'tren_puente'): 'puente_tren_brazo',
    ('teatro_y_parque', 'pasarela_ensenada'): 'puente_peatonal_brazo',
    ('teatro_y_parque', 'tren_via'): 'tren_via_*',
    ('teatro_y_parque', 'tren_tunel'): 'tren_tunel',
    ('teatro_y_parque', 'tren_maquina'): 'tren_locomotora_roja_azul',
    ('golf_y_arboles', 'estanque_golf_norte'): 'golf_estanque_norte',
    ('golf_y_arboles', 'estanque_golf_este'): 'golf_estanque_central',
    ('golf_y_arboles', 'estanque_golf_sur'): 'golf_estanque_sur',
    ('golf_y_arboles', 'aparcamiento_junto_miller_sur'): 'aparcamiento_noreste',
    ('golf_y_arboles', 'aparcamiento_grande_oeste_golf'): 'aparcamiento_sureste',
    ('tren', 'tren_fuentes_graficas'): None,
    ('tren', 'tren_videos_pendientes'): None,
}


def lee(ruta):
    return json.loads((DATOS / ruta).read_text(encoding='utf-8'))


def elementos(datos):
    return datos if isinstance(datos, list) else datos['elementos']


def local(p):
    x, y = a_local(p[0], p[1])
    return [round(x, 1), round(y, 1)]


def situa(e):
    """Añade poligono_local / linea_local / lineas_local y el punto x, y representativo."""
    todos = []
    for clave in ('poligono', 'linea'):
        if e.get(clave):
            e[clave + '_local'] = [local(p) for p in e[clave]]
            todos += e[clave + '_local']
    if e.get('lineas'):
        e['lineas_local'] = [[local(p) for p in (l if isinstance(l, list) else l.get('linea') or l.get('puntos'))]
                             for l in e['lineas']]
        todos += [p for l in e['lineas_local'] for p in l]
    todos = todos or e.get('poligono_local') or e.get('xy') or []
    if e.get('lat') is not None:
        e['x'], e['y'] = local((e['lat'], e['lon']))
    elif todos:
        e['x'] = round(sum(p[0] for p in todos) / len(todos), 1)
        e['y'] = round(sum(p[1] for p in todos) / len(todos), 1)
        e['lat'], e['lon'] = (round(v, 6) for v in a_latlon(e['x'], e['y']))
    else:
        e['x'] = e['y'] = None


def recorta_calles(calles, vias):
    """De las calles del tema museo deja solo lo que las vías de golf_y_arboles no cubren."""
    puntos = []
    for v in vias:
        linea = v.get('linea_local') or []
        for a, b in zip(linea, linea[1:]):
            n = int(max(abs(b[0] - a[0]), abs(b[1] - a[1])) // 4) + 1
            puntos += [(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n) for i in range(n + 1)]

    def cubierto(p):
        return any(abs(p[0] - q[0]) < 8 and abs(p[1] - q[1]) < 8 for q in puntos)

    for c in calles:
        lineas = c.get('lineas_local') or ([c['linea_local']] if c.get('linea_local') else [])
        quedan = [l for l in lineas if sum(map(cubierto, l)) < len(l) / 2]
        c['lineas_local'] = quedan
        for clave in ('linea', 'lineas', 'linea_local'):
            c.pop(clave, None)


def del_tren():
    t = lee('tren_1994.json')
    base = {'fuente': 'datos/tren_1994.json (orto 23/01/1995, vídeos de 1985 y 1989, redibujo de 1989)',
            'medidas': {'ancho_via_mm': t['ancho_via_mm']}}
    for tr in t['tramos']:
        yield dict(base, id='tren_via_' + tr['id'], nombre='Vía del tren miniatura: ' + tr['id'].replace('_', ' '),
                   tipo='via_tren', xy=tr['xy'], linea_local=tr['xy'], estado_1994='si' if tr['seguro'] else 'dudoso',
                   notas=tr.get('prueba', ''))
    tunel = t['tunel']
    yield dict(base, id='tren_tunel', nombre='Túnel del tren', tipo='tunel', xy=tunel['xy'], linea_local=tunel['xy'],
               medidas={'largo_visible_m': tunel['largo_visible_m'], 'ancho_m': tunel['ancho_m']},
               estado_1994='si' if tunel['seguro'] else 'dudoso', notas=tunel.get('forma', ''))


def main():
    salida, excluidos, repetidos, ambiente = [], [], [], []
    for tema in TEMAS:
        for e in elementos(lee(f'investigacion/{tema}.json')):
            clave = (tema, e['id'])
            if clave in SOBRA:
                repetidos.append({'tema': tema, 'id': e['id'], 'se_queda': SOBRA[clave]})
                continue
            if e.get('estado_1994') == 'no':
                excluidos.append({'tema': tema, 'id': e['id'], 'nombre': e.get('nombre'), 'notas': e.get('notas')})
                continue
            e = dict(e, tema=tema)
            situa(e)
            salida.append(e)
    for e in del_tren():
        situa(e)
        salida.append(dict(e, tema='tren'))
    recorta_calles([e for e in salida if e['id'].startswith('calle_')],
                   [e for e in salida if e['id'].startswith('via_')])
    salida = [e for e in salida if not (e['id'].startswith('calle_') and not e['lineas_local'])]
    ambiente = [e for e in salida if e['x'] is None]
    salida = [e for e in salida if e['x'] is not None]

    ids = collections.Counter(e['id'] for e in salida + ambiente)
    assert not [i for i, n in ids.items() if n > 1], ids.most_common(3)
    censo = lee('base/arboles_1995.json')
    inventario = {
        'estado': 'finales de 1994 (referencia: ortofoto de 23/01/1995)',
        'sistema': 'metros locales de tools/geo.py: x este, y norte, origen en el Sam Houston Monument',
        'capas_aparte': {
            'ortofoto': 'datos/base/orto_1995.tif', 'terreno_2001': 'datos/base/terreno.tif',
            'arboles': f"datos/base/arboles_1995.json ({censo['total']} copas)",
            'lago_y_aguas': 'datos/lago_1995.json', 'tren': 'datos/tren_1994.json',
            'fotos_de_referencia': 'datos/investigacion/fotos.json',
        },
        'elementos': salida,
        'sin_posicion': ambiente,
        'excluidos': excluidos,
        'repetidos_unidos': repetidos,
    }
    (DATOS / 'inventario.json').write_text(json.dumps(inventario, ensure_ascii=False, separators=(',', ':')),
                                           encoding='utf-8')
    print('elementos', len(salida), 'sin posición', len(ambiente), 'excluidos', len(excluidos),
          'repetidos', len(repetidos))
    print(collections.Counter(e['tema'] for e in salida))
    print(collections.Counter(e.get('estado_1994') for e in salida))
    print('sin posición:', [e['id'] for e in ambiente])


if __name__ == '__main__':
    main()
