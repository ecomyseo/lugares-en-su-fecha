"""python -X utf8 auditar_arboles.py <carpeta de salida> [houston brooklyn central_park san_francisco lafayette]

Auditoría de los árboles de cada escenario: una fila por árbol (sitio, especie, alto, de dónde sale) con dos veredictos, existencia y especie:
  probado   se ve en una foto o documento de su época (1976-1991), o en un inventario de entonces
  probable  la prueba es de otra fecha pero obliga a que ya estuviera (tamaño, censo de 1995, inventario de 1982 por zonas)
  supuesto  no hay prueba propia
  fuera     la prueba de la época dice que ahí no había árbol
Termina en fallo si queda alguno «fuera». Escribe arboles_<escenario>.csv y resumen_<escenario>.json. No cambia nada del juego.
"""
import csv
import importlib.util
import json
import sys
from collections import Counter
from pathlib import Path

import numpy as np

D = Path('D:/dev')
leer = lambda f: json.loads(Path(f).read_text(encoding='utf-8'))


def modulo(ruta, nombre):
    sys.path.insert(0, str(Path(ruta).parent))
    e = importlib.util.spec_from_file_location(nombre, ruta)
    m = importlib.util.module_from_spec(e)
    e.loader.exec_module(m)
    sys.path.pop(0)
    return m


def repetidos(P, d=1.0):
    from scipy.spatial import cKDTree
    return cKDTree(P).query_pairs(d)


def houston():
    """Cada tronco contra la aérea del 17/02/1983: probabilidad de tools/arboles_en_1983.py; los que no estaban ya salieron con tools/fuera_1983.py."""
    B = D / 'hermann-park-1994'
    j = leer(B / 'datos/base/arboles_en_1983.json')
    p = {tuple(float(v) for v in k.split(',')): q for k, q in j['p'].items()}
    fuera = {tuple(q) for q in leer(B / 'datos/arboles_fuera_1983.json')['fuera']}
    pedidos = np.array([(m['x'], m['y']) for m in leer(B / 'datos/liquidambar.json')['marcas']])
    F = []
    for a in leer(B / 'salida/arboles/especies.json'):
        s, k = a['prueba'], (a['x'], a['y'])
        q = p.get(k)
        if '1982' in s or 'copa vista en la aérea de febrero de 1983' in s:
            ex = 'probado'
        elif k in fuera:
            ex = 'pedido' if np.hypot(*(pedidos - k).T).min() < .3 else 'fuera'
        else:
            ex = 'supuesto' if q is None or q < .2 else "probado" if q >= .8 else "probable"
        es = 'probado' if '1982' in s and 'supuesta' not in s else 'supuesto' if 'supuesta' in s + a['especie'] or 'sin determinar' in s else 'probable'
        F.append([a['x'], a['y'], a['especie'].replace(' (supuesta)', ''), a['modelo'], a['alto_m'], ex, es, s, '' if q is None else q])
    return F, {'medida_1983': j['medida'], 'quitados': len(fuera)}


def brooklyn():
    B = D / 'verrazano-1980'
    geo = modulo(B / 'tools/geo.py', 'geo_bk')
    parque = leer(B / 'datos/arboles_parque1980.json')
    F = []
    for a in parque:
        es = 'probable' if a['especie_probada'] else 'supuesto'
        F.append([a['x'], a['y'], a['especie'], '', a['alto_m'], 'probado', es, f"{a['id']}: leído en la aérea de 1980; especie: {a['prueba']} {a['censo']}", 'parque John Paul Jones'])
    dentro = {(round(a['x'], 1), round(a['y'], 1)) for a in parque}
    T = leer(B / 'datos/arboles1980.json')
    p = np.stack([leer(f'D:/juegos/auditorias/2026-12-25/foto_brooklyn_{n}.json')['p'] for n in (1996, 2001, 2006)]).max(0)
    assert len(p) == len(T), 'el censo ha cambiado: repetir arboles_en_foto.py brooklyn'
    for a, q in zip(T, p):
        if a.get('retirado') or a.get('fijo') or (round(a['x'], 1), round(a['y'], 1)) in dentro:
            continue
        if a['tipo'] == 'calle':
            ex, es, s = 'probable', 'probable', 'censo de calles de 1995 con el diámetro llevado a 1980'
        else:
            ex = 'fuera' if q < .2 else 'probable' if q >= .5 and a['dbh_cm'] >= 12 else 'supuesto'
            es, s = 'supuesto', f'se ve en las aéreas de 1996 a 2006 ({q:.2f}); medida llevada a 1980; especie repartida según el censo'
        n = ''
        if a['tipo'] != 'calle' and a['alto_m'] > 10 and a['especie'] in ('Pyrus calleryana', 'Zelkova serrata'):
            n = 'ANACRÓNICA'                                   # el peral Bradford se vende desde 1963 y la zelkova se planta en calles desde los sesenta
            es = 'fuera' if a['tipo'] != 'calle' else es
        F.append([a['x'], a['y'], a['especie'], '', a['alto_m'], ex, es, s, ' '.join((a['tipo'], n)).strip()])
    return F, {}


def central_park():
    B = D / 'central-park-1981'
    A = leer(B / 'salida/arboles/arboles.json')
    from scipy.spatial import cKDTree
    antes = leer('D:/juegos/auditorias/2026-12-25/central_park_antes.json')
    p = np.array(leer('D:/juegos/auditorias/2026-12-25/foto_central_park_1996.json')['p'])
    d, i = cKDTree([(q['x'], q['y']) for q in antes]).query([(q['x'], q['y']) for q in A])
    fuera = cKDTree(leer(B / 'datos/arboles_fuera.json')['fuera'])
    F = []
    for a, d_, i_ in zip(A, d, i):
        z = a['zona']
        visto = p[i_] if d_ < .1 else None
        if z == 'calle':
            ex, es, s = 'probable', 'probable', 'censo de calles de 1995'
        elif z == 'mall':
            ex, es, s = 'probable', 'probado', 'cuatro filas de olmos del Mall (inventario de 1982 y fotos); el sitio exacto de cada uno es supuesto'
        else:
            ex = 'fuera' if fuera.query((a['x'], a['y']))[0] < .05 else 'probable' if a['copa_m'] >= 7 and visto is not None and visto >= .5 else 'supuesto'
            es, s = 'supuesto', 'copa de la aérea de 1996; especie repartida por zonas según el inventario de 1982'
        F.append([a['x'], a['y'], a['especie'], a['modelo'], a['alto_m'], ex, es, s, z])
    # las cuentas por especie frente a la tabla de 1982 (solo el parque)
    T = {'Prunus serotina': 18.7, 'Robinia pseudoacacia': 7.2, 'Quercus palustris': 6.7, 'Acer platanoides': 6.0, 'Ulmus americana': 5.9, 'Platanus acerifolia': 5.5, 'Acer pseudoplatanus': 4.2, 'Fraxinus americana': 3.7,
         'Quercus rubra': 3.3, 'Ulmus procera': 2.3, 'Ailanthus altissima': 2.2, 'Ginkgo biloba': 1.9, 'Quercus cerris': 1.8, 'Morus rubra': 1.7, 'Celtis occidentalis': 1.7, 'Prunus serrulata': 1.6, 'Sassafras albidum': 1.5,
         'Carpinus caroliniana': 1.2, 'Liquidambar styraciflua': 1.1, 'Tilia europaea': 1.1, 'Pinus nigra': 1.1, 'Tilia tomentosa': .8, 'Acer rubrum': .7, 'Gleditsia triacanthos': .7, 'Fagus sylvatica': .6, 'Liriodendron tulipifera': .4}
    c = Counter(a['especie'] for a in A if a['zona'] != 'calle')
    n = sum(c.values())
    tabla = {e: {'juego_pct': round(100 * c[e] / n, 1), 'pct_1982': v, 'razon': round(100 * c[e] / n / v, 2)} for e, v in T.items()}
    return F, {'frente_a_1982': tabla, 'sin_fila_en_la_tabla': {e: k for e, k in c.items() if e not in T}, 'fuera_de_2_3_a_1_5': [e for e, v in tabla.items() if v['pct_1982'] >= 1 and not .66 <= v['razon'] <= 1.5]}


def san_francisco():
    B = D / 'san-francisco-1980'
    j = leer(B / 'datos/revision/especies.json')
    sitio = {a['id']: a for a in leer(B / 'salida/plano/arboles.json')}
    epoca = [str(a) for a in range(1974, 1992)]
    F, sin = [], []
    for a in j['arboles'] + j['faltan_en_inventario']:
        p = sitio.get(a['id'])
        if not p:
            sin.append(a['id'])
        t = f"{a.get('ano_prueba')} {a['prueba']}"
        ex = 'probado' if any(k in t for k in epoca) else 'supuesto'
        es = {'alta': 'probado', 'media': 'probable'}.get(a.get('confianza'), 'supuesto')
        F.append([p['x'] if p else '', p['y'] if p else '', a['especie'], a.get('modelo', ''), a['alto_m'], ex, es, f"{a['id']}: {a['prueba']}", a.get('ano_prueba')])
    return F, {'con_ficha_y_sin_sitio_en_el_plano': sin, 'en_el_plano_sin_ficha': [i for i in sitio if i not in {a['id'] for a in j['arboles'] + j['faltan_en_inventario']}]}


def lafayette():
    B = D / 'plaza-lafayette'
    F = [[a['x'], a['y'], a['botanico'], '', '', 'supuesto', 'probable', 'inventario municipal de hoy', 'sin montar en el juego'] for a in leer(B / 'datos/arboles_ciudad.json')]
    return F, {}


if __name__ == '__main__':
    sal = Path(sys.argv[1])
    sal.mkdir(parents=True, exist_ok=True)
    malos = 0
    for n in sys.argv[2:] or ['houston', 'brooklyn', 'central_park', 'san_francisco', 'lafayette']:
        F, mas = globals()[n]()
        with open(sal / f'arboles_{n}.csv', 'w', encoding='utf-8-sig', newline='') as f:
            w = csv.writer(f, delimiter=';')
            w.writerow(['x', 'y', 'especie', 'modelo', 'alto_m', 'existencia', 'especie_veredicto', 'prueba', 'nota'])
            w.writerows(F)
        P = np.array([(q[0], q[1]) for q in F if q[0] != ''], float)
        r = {'arboles': len(F), 'existencia': Counter(q[5] for q in F), 'especie': Counter(q[6] for q in F), 'a_menos_de_1_m': len(repetidos(P)), **mas}
        (sal / f'resumen_{n}.json').write_text(json.dumps(r, ensure_ascii=False, indent=1), encoding='utf-8')
        print(n, json.dumps(r, ensure_ascii=False)[:1700], flush=True)
        malos += r['existencia'].get('fuera', 0) + r['especie'].get('fuera', 0)
    if malos:
        raise SystemExit(f'FALLO: {malos} árboles que la prueba de su época contradice')
    print('ningún árbol contradice su prueba')
