"""Veredicto de los 288 cuadros tras mirar sus láminas (primera vuelta, 25/12/2026, copia _monta de las 21:41).

    python -X utf8 tools/cuadros_veredicto.py

Guarda copia fechada de cuadros.json, escribe estados y notas, y datos/revision/diferencias/<pieza>.json.
"""
import json
import shutil
from datetime import datetime
from pathlib import Path

R = Path(__file__).resolve().parents[1]
REV = R / 'datos/revision'
A76 = 'aérea oblicua BPL 6h440x90z (c. 1976) desde la misma cámara'
vis = json.loads((REV / 'laminas/_visibles.json').read_text())

# Diferencias: (pieza, qué, dónde en metros del juego, prueba, cuadros)
D = [
    ('historicos', 'St. Leonard: falta la cúpula blanca', 'x 34, y -427 (edificio 964)', A76, '0_-450'),
    ('historicos', 'Sacred Heart: cubierta blanca en la época, oscura en el juego', 'x 127, y -544 (1326)', A76, '100_-550'),
    ('historicos', "St. Stephen: cubierta clara y linterna y cupulín blancos; en el juego pizarra oscura y cúpula verde", 'x 160, y -363 (900)', A76, '150_-400'),
    ('historicos', 'Old North: la cubierta de la nave es blanca en la época y casi negra en el juego', 'x 23, y -276', A76, '0_-300'),
    ('barrio', 'escuela de N Bennet St: cubierta blanca y ventanales en arco; en el juego cubierta oscura y ventanas genéricas', 'x 15, y -383 (878)', A76, '0_-400'),
    ('barrio', 'edificio con cubierta plana blanca y chimenea; en el juego oscura', 'x 105, y -290 (622)', A76, '100_-300'),
    ('barrio', 'casa con ático claro y ventanas en hilera; comprobar su color', 'x -125, y -225 (437, Sheafe St)', A76, '-150_-250'),
    ('barrio', 'escuela de Charter St 64 (370): cubierta clara, chimenea alta de ladrillo y cuerpo central con frontón y arcos; en el juego cubierta negra, sin chimenea ni frontón', 'x -61, y -146', A76, '-100_-150 -50_-150 -50_-200'),
    ('barrio', 'Commercial St 600 (314): en la época la cubierta es un aparcamiento lleno de coches; en el juego es un plano oscuro liso', 'x -250..-150, y -250..-150', A76, '-250_-200 -250_-250 -200_-200 -250_-150'),
    ('suelo', 'césped verde liso donde la época enseña solar o pavimento con sendas y coches aparcados', 'x -250..-150, y -300..-200', A76, '-250_-300 -200_-300 -200_-250 -250_-250'),
    ('suelo', 'lazo de calzada curva donde la época enseña un aparcamiento lleno de coches; además salen paños de pared finos colgando', 'x -200..-150, y -150..-50', A76, '-200_-100 -200_-150'),
    ('suelo', 'zanja de agua en mitad de tierra firme (terreno bajo el nivel del agua)', 'x 50..140, y -650..-600', 'planta del juego; no hay dársena ahí en ninguna fuente', '50_-650 100_-650'),
    ('suelo', 'mancha de agua bajo el viaducto en tierra firme', 'x -280, y -530', 'planta del juego', '-300_-550'),
    ('suelo', "cementerio de Copp's Hill: faltan los paseos (dos diagonales y un círculo de unos 8 m de radio en x -113, y -126) y el suelo es un verde uniforme de verano", 'paseos: (-85,-170)-(-97,-205); (-88,-164)-(-151,-153); (-108,-173)-(-125,-213); círculo (-105,-126) (-112,-134) (-120,-128) (-114,-119)', A76 + ', error de 3 a 5 m', '-150_-150 -150_-200 -100_-200 -100_-150 -150_-100'),
    ('historicos', "terraza de Copp's Hill: superficie con bordes en diente de sierra y escalera que no dibuja el zigzag con rellanos de la época", 'x -100..-50, y -110..-60', A76, '-100_-100 -100_-150 -50_-100 -50_-150'),
    ('arboles', "faltan los árboles en la copia montada (el cementerio, la terraza y el Mall salen pelados)", "Copp's Hill y Paul Revere Mall", A76 + '; gx41wb259', '-150_-150 -150_-200 -100_-200 -100_-150 -100_-100 50_-350 50_-300 100_-350 0_-300'),
    ('historicos', 'Paul Revere Mall: faltan las bandas de granito que parten el ladrillo en espiga y las jardineras troncocónicas de hormigón', 'x 20..120, y -350..-295', 'BPL gx41wb259 (c. 1970) y foto de 1975 del Freedom Trail', '50_-350 50_-300 100_-350 0_-300'),
    ('commercial', 'lado norte de Commercial St: en la época hay dos líneas continuas (raíl o quitamiedos) junto al campo y panel blanco en la casa; revisar al montar la pieza', 'x -50..50, y -90..-50', A76 + ' (anterior a 1981: confirmar)', '-50_-100 0_-100'),
    ('campo', 'piscina: parches rojizos parpadeando sobre el agua (dos superficies a la misma cota)', 'x 0..90, y 0..20', 'planta del juego', '0_0 50_0'),
]
DUP = {'-150_-100': 'Charter St 103 (295,303,306,328,329,330) y Commercial 540 (301,302,331)', '-150_-400': 'Thacher St 10 (837,940)',
       '-50_-650': 'Hanover St 253-255 (1368,1376,1377)', '-150_-650': 'Salem St 53-55 y 48-50 (1357,1409,1358,1406,1351,1355)',
       '-100_-550': 'Salem St 99-105 (1195,1197,1188,1192)', '150_-300': 'Hanover St 441-445 (643,645)', '-150_-500': 'Cooper St 9 (1075,1076)',
       '-50_-550': 'Hanover St 280-282 (1203,1204)'}
for k, v in DUP.items():
    D.append(('muelles' if k == '-150_-100' else 'barrio', f'huellas repetidas, el mismo edificio levantado varias veces (parpadea y sale a rayas blancas): {v}', f'cuadro {k}',
              'datos/edificios.json: mismo centro y superficie', k))

# Cubiertas y ladrillo: cuadros mirados en la foto donde se ven casas
SIN_CASAS = set('0_-50 -50_-50 -100_-50 -300_-600 -300_-650 -300_-700 -300_-750 -300_-800 -250_-750 -250_-800 -250_-700 -200_-800 -150_-800 -100_-800 -50_-800 '
                '0_-800 -100_-750 -150_-750 -200_-750 -200_-700 -150_-700 -250_-650 -200_-650'.split())
# Solo viaducto y calzada, coinciden en trazado con la foto
CASA = set('-150_-800 -200_-800 -50_-800 0_-800 -100_-750 -150_-750 -200_-750 -200_-700 -150_-700'.split())

GLOBAL = 'cubiertas todas negras y ladrillo muy oscuro; en la época hay cubiertas blancas, claras y gris medio y casas crema (c. 1976 y diapositivas de 1975 desde la Custom House) [barrio]'

f = REV / 'cuadros.json'
shutil.copy(f, REV / f'cuadros_{datetime.now():%Y%m%d_%H%M}.json')
c = json.loads(f.read_text(encoding='utf-8'))
por_pieza, cuenta = {}, {}
for q in c:
    i = q['id']
    mias = [d for d in D if i in d[4].split()]
    foto = vis[i] > .15
    notas = [f'{d[1]} [{d[0]}]' for d in mias]
    if foto and i not in SIN_CASAS:
        notas.insert(0, GLOBAL)
    if notas:
        estado = 'pendiente'
    elif foto and i in CASA:
        estado, notas = 'comparado', ['solo viaducto y calzada: el trazado casa con la foto de c. 1976; los vehículos no se comparan']
    else:
        estado = 'sin prueba'
        if foto:
            notas = ['en la foto de c. 1976 sale borroso o en el borde: no se distingue lo que hay en el suelo']
        elif -100 <= q['y0'] <= 0 and -150 <= q['x0'] <= 50:
            notas = ['fuera de la foto de c. 1976; del campo solo hay notas escritas de las aéreas de 1978 y 1985, sin imagen que poner al lado']
        else:
            notas = ['fuera de la foto de c. 1976 y sin otra aérea de 1976-1991 encajada; mirados planta del juego y orto 2013 (solo sitio)']
    q['estado'] = estado
    q['nota'] = '; '.join(notas)
    q['lamina'] = f'datos/revision/laminas/{i}.jpg'
    cuenta[estado] = cuenta.get(estado, 0) + 1
f.write_text(json.dumps(c, ensure_ascii=False, indent=1), encoding='utf-8')

(REV / 'diferencias').mkdir(exist_ok=True)
for pieza, que, donde, prueba, ids in D:
    if pieza != 'arboles':
        por_pieza.setdefault(pieza, []).append(dict(que=que, donde=donde, prueba=prueba, cuadros=ids.split(), estado='pendiente'))
por_pieza.setdefault('barrio', []).insert(0, dict(que=GLOBAL, donde='todo el barrio', prueba=A76, estado='pendiente',
                                                  cuadros=[q['id'] for q in c if GLOBAL in q['nota']]))
for pieza, lista in por_pieza.items():
    (REV / f'diferencias/{pieza}.json').write_text(json.dumps(lista, ensure_ascii=False, indent=1), encoding='utf-8')

# Árboles, uno a uno
MEDIDOS = [(-98.4, -167.7), (-104.3, -195.8), (-108.2, -200.5), (-119.3, -193.2), (-84.6, -167.7), (-98.9, -115.4), (-110.1, -130.9),
           (-119.0, -119.4), (-124.6, -141.4), (-131.2, -153.1), (-144.4, -142.6), (-139.3, -96.6), (-145.6, -223.2)]
arb = json.loads((R / 'datos/arboles.json').read_text(encoding='utf-8'))
lista = []
for n, a in enumerate(arb):
    s = a['sitio']
    if 'Terrace' in s:
        r = ('confirmado el número (cinco troncos en fila) y el sitio con unos 4 m de error', 'correr unos 4 m hacia el borde alto de la terraza según la foto')
    elif 'Burying' in s:
        r = ('sitio confirmado (a menos de 4 m de un tronco)' if n == 12 else 'en ese punto no se ve tronco en la foto', 'conservar' if n == 12 else 'sustituir por los troncos medidos')
    elif 'Mall' in s:
        r = ('no se ve desde la aérea (tapado); hileras y tilo casan con las fotos a pie de c. 1970 (gx41wb259)', 'conservar')
    elif 'Columbus' in s:
        r = ('fuera de lo que se ve; sin comprobar', 'sin cambio')
    else:
        r = ('no se distingue en la aérea; sin comprobar aquí', 'sin cambio')
    lista.append(dict(n=n, x=a['x'], y=a['y'], alto=a['alto'], especie=a['especie'], sitio=s, veredicto=r[0], accion=r[1],
                      especie_probada=('Mall' in s and 'por hoja y corteza, probable') or 'no'))
(REV / 'diferencias/arboles.json').write_text(json.dumps(dict(
    nota="la copia _monta de las 21:41 tiene los árboles en otro sitio (x cerca de -500): salida/arboles ya trae 60; mirar tras la próxima copia",
    troncos_medidos_en_copps_hill=[dict(x=x, y=y, prueba=A76 + ', error de 3 a 5 m; especie sin prueba, sin hoja') for x, y in MEDIDOS],
    arboles=lista), ensure_ascii=False, indent=1), encoding='utf-8')
print(cuenta, {k: len(v) for k, v in por_pieza.items()})
