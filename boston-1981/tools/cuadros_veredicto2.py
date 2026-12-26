"""Segunda vuelta de la revisión por cuadros (26/12/2026): actualiza cuadros.json y diferencias/*.json.

Parte del estado que dejó la primera vuelta; se lanza una sola vez.
"""
import json
import math
import shutil
import time
from collections import Counter
from pathlib import Path

R = Path(__file__).resolve().parent.parent / 'datos' / 'revision'
D = R / 'diferencias'
HOY = '26/12/2026'
FOTO = 'aérea oblicua BPL 6h440x90z (c. 1976), misma cámara; vuelto a mirar el ' + HOY


def lee(f):
    return json.loads(f.read_text(encoding='utf-8'))


def escribe(f, d):
    f.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding='utf-8')


cuadros = lee(R / 'cuadros.json')
lista = cuadros if isinstance(cuadros, list) else cuadros['cuadros']
assert not any(c['estado'] == 'arreglado' for c in lista), 'la segunda vuelta ya se aplicó'
sello = time.strftime('%Y%m%d_%H%M')
shutil.copy2(R / 'cuadros.json', R / f'cuadros_{sello}.json')

dif = {p: lee(D / f'{p}.json') for p in ('barrio', 'campo', 'commercial', 'historicos', 'muelles', 'suelo')}


def estado(pieza, i, est, que=None, nota=None):
    e = dif[pieza][i]
    e['estado'] = est
    if que:
        e['que'] = que
    if nota:
        e['nota'] = nota


estado('barrio', 0, 'arreglado', nota='cubiertas ahora en gris medio; las blancas puntuales van en entradas aparte; el tono del ladrillo no se puede confirmar con este pintado')
estado('barrio', 1, 'pendiente', que='N Bennet St (878): en la foto, cubierta blanca y fachada de ventanales en arco; en el juego, cubierta gris oscura y ventanas rectangulares')
estado('barrio', 2, 'pendiente', que='Charter St 16-20 (622): cubierta blanca en la foto y gris en el juego')
estado('barrio', 3, 'pendiente', que='junto a Sheafe St 35 (437) la foto enseña un ático blanco con una hilera de ventanas, unos metros por encima de la cubierta; en el juego no hay nada blanco ni ese ático')
estado('barrio', 4, 'pendiente', que='escuela de Charter St 64 (370): ya tiene chimenea, frontón y pilastras; la cubierta sigue gris y en la foto es casi blanca')
estado('barrio', 5, 'trasladado a vehiculos')
for i in range(6, 13):
    estado('barrio', i, 'arreglado', nota='gen.py de barrio ya quita las huellas repetidas; fachadas limpias en la lámina')
dif['barrio'] += [
    {'que': 'Charter St 93 (305): sobresale como una losa de ladrillo de unos 17 m de alto (cubierta a cota 24), sin ventanas en la cara norte; en la foto no hay volumen de esa altura y detrás se ve la verja y el paseo del cementerio',
     'donde': 'x -109..-97, y -89..-73', 'prueba': FOTO, 'cuadros': ['-150_-100'], 'estado': 'pendiente'},
    {'que': 'Charter St (760): cubierta blanca en la foto y gris en el juego', 'donde': 'x 121, y -318', 'prueba': FOTO, 'cuadros': ['100_-350'], 'estado': 'pendiente'},
    {'que': 'Prince St 25-29 (1103): cubierta blanca en la foto y gris en el juego', 'donde': 'x 35, y -450', 'prueba': FOTO, 'cuadros': ['0_-450'], 'estado': 'pendiente'},
]

estado('campo', 0, 'arreglado')
estado('commercial', 0, 'sin prueba', nota='la foto es anterior a 1981 y no permite distinguir raíl, quitamiedos ni verja; el panel blanco ya está')

estado('historicos', 0, 'pendiente', que='St. Leonard (964): la cúpula ya está, pero en verde oscuro; en la foto es blanca')
estado('historicos', 1, 'pendiente', que='Sacred Heart (1326): en la foto, volumen de cubierta blanca muy visible; en el juego, gris oscuro y bajo')
estado('historicos', 2, 'arreglado', nota='linterna y cupulín ya claros; en la foto se ven aún más blancos')
estado('historicos', 3, 'pendiente', que='Old North (751): la cubierta de la nave es blanca brillante en la foto y pizarra oscura en el juego')
estado('historicos', 4, 'arreglado', nota='escalera en zigzag, barandillas y árboles ya puestos')
estado('historicos', 5, 'arreglado', nota='bandas de granito y árboles ya puestos; las jardineras no se ven desde el aire')

estado('muelles', 0, 'arreglado')

for i in range(4):
    estado('suelo', i, 'arreglado')
estado('suelo', 4, 'pendiente', que="cementerio de Copp's Hill: el círculo está dibujado como un cuadrado y los paseos son tres tiras rectas sueltas que no se tocan; en la foto hay un círculo de unos 8 m de radio y dos diagonales (error de 3 a 5 m)")

vehiculos = [{'que': 'Commercial St 600 (314): en la foto la cubierta del garaje está llena de coches aparcados; en el juego están pintadas las plazas y el poste, pero no hay ni un coche',
              'donde': 'x -250..-150, y -250..-100, cota de cubierta (13,5 m sobre el suelo)', 'prueba': FOTO,
              'cuadros': ['-250_-200', '-250_-250', '-200_-200', '-250_-150'], 'estado': 'pendiente'}]

todas = [(p, e) for p, lst in list(dif.items()) + [('vehiculos', vehiculos)] for e in lst]
for c in lista:
    mias = [(p, e) for p, e in todas if c['id'] in e.get('cuadros', [])]
    vivas = [f"[{p}] {e['que']}" for p, e in mias if e['estado'] == 'pendiente']
    hechas = [e['que'].split(':')[0][:70] for p, e in mias if e['estado'] == 'arreglado']
    antes = c['estado']
    if vivas:
        c['estado'] = 'pendiente'
        c['nota'] = f'Visto otra vez el {HOY}. Falta: ' + ' | '.join(vivas)
    elif antes == 'pendiente':
        if any(e['estado'] == 'sin prueba' for _, e in mias):
            c['estado'] = 'sin prueba'
            c['nota'] = f'Visto otra vez el {HOY}: la foto de c. 1976 no permite comprobar lo que quedaba (raíl o verja del lado norte de Commercial St).'
        else:
            c['estado'] = 'arreglado'
            c['nota'] = f'Visto otra vez el {HOY} con la copia nueva: corregido ' + ('; '.join(hechas) or 'cubiertas y ladrillo') + '. El tono de las fachadas no se puede confirmar en la foto en blanco y negro.'

escribe(R / 'cuadros.json', cuadros)
for p, lst in dif.items():
    escribe(D / f'{p}.json', lst)
escribe(D / 'vehiculos.json', vehiculos)

# árboles: uno a uno contra los troncos medidos en la foto
a = lee(D / 'arboles.json')
T = a['troncos_medidos_en_copps_hill']
m = lee(R.parent / 'arboles.json')
m = m if isinstance(m, list) else m['arboles']
filas, cerca = [], 0
for n, e in enumerate(m):
    d = min(math.hypot(t['x'] - e['x'], t['y'] - e['y']) for t in T)
    if d <= 5:
        cerca += 1
        v = f'sitio comprobado: tronco de la foto a {d:.1f} m'
    else:
        v = 'sitio sin comprobar: no se distingue su tronco en la foto de c. 1976'
    filas.append({'n': n, 'x': e['x'], 'y': e['y'], 'alto': e.get('alto'), 'especie': e.get('especie'), 'sitio': e.get('sitio'),
                  'veredicto': v, 'especie_probada': 'no por foto (invierno, sin hoja)'})
escribe(D / 'arboles.json', {'nota': f'Copia montada del {HOY}: {len(m)} árboles; los {len(T)} troncos medidos en Copp\'s Hill tienen árbol a 5 m o menos.',
                             'troncos_medidos_en_copps_hill': T, 'arboles': filas})

print(Counter(c['estado'] for c in lista), len(lista), 'árboles con tronco:', cerca)
print(Counter((p, e['estado']) for p, e in todas))
for c in lista:
    if c['estado'] == 'pendiente':
        print(c['id'], end=' ')
