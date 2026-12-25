"""python -X utf8 tools/arboles_auditados.py [--decidir]

Auditoría de árboles del 25/12/2026. Aplica a datos/arboles1980.json lo que dice datos/arboles_auditados.json; se pasa después de
plano1980.py y arboles_parque.py. Con --decidir rehace antes esa lista con las tres aéreas (D:/dev/motor-web/fabrica/arboles_en_foto.py).

- Fuera: los de parque, patio o ladera que no se ven en ninguna de las aéreas de 1996, 2001 y 2006 (eran sombras, tejados o césped).
  Quedan «retirado», como los del parque, para que no se mueva ningún otro. Los de calle son del censo y los del parque John Paul Jones
  se leyeron en la aérea de 1980: no se tocan.
- Especie: perales de Callery y zelkovas de más de 10 m fuera de las calles: en 1980 llevaban menos de veinte años plantándose.
- Sitio: los del censo que comparten coordenadas (es la del portal, no la del árbol) se reparten a lo largo de su acera, cada 8 m.
"""
import json
import sys
from pathlib import Path

import numpy as np

R = Path(__file__).resolve().parents[1]
F, L = R / 'datos/arboles1980.json', R / 'datos/arboles_auditados.json'
A = json.loads(F.read_text(encoding='utf-8'))
clave = lambda a: [a['x'], a['y'], a['tipo']]

if '--decidir' in sys.argv:
    D = Path('D:/juegos/auditorias/2026-12-25')
    p = np.stack([json.loads((D / f'foto_brooklyn_{n}.json').read_text(encoding='utf-8'))['p'] for n in (1996, 2001, 2006)]).max(0)
    assert len(p) == len(A), 'las probabilidades son de otra lista'
    vivos = [a for a in A if not a.get('retirado')]
    fuera = [clave(a) for a, q in zip(A, p) if q < .2 and a['tipo'] != 'calle' and not a.get('fijo') and not a.get('seguro') and not a.get('retirado')]
    s = {tuple(q) for q in fuera}
    especie = [clave(a) + ['Acer platanoides'] for a in vivos if a['tipo'] != 'calle' and not a.get('fijo') and tuple(clave(a)) not in s and a['alto_m'] > 10 and a['especie'] in ('Pyrus calleryana', 'Zelkova serrata')]
    calle = [a for a in vivos if a['tipo'] == 'calle']
    C = np.array([(a['x'], a['y']) for a in calle])
    sitio = []
    for q in {tuple(q) for q in C if (np.hypot(*(C - q).T) < .1).sum() > 1}:
        k = np.flatnonzero(np.hypot(*(C - q).T) < .1)
        otros = C[(np.hypot(*(C - q).T) > .1) & (np.hypot(*(C - q).T) < 45)]
        u = np.linalg.svd(otros - otros.mean(0))[2][0]                       # hacia dónde corre la acera
        for n, i in enumerate(k):
            v = np.array(q) + u * 8 * (n - (len(k) - 1) / 2)
            sitio.append(clave(calle[i]) + [n, round(float(v[0]), 2), round(float(v[1]), 2)])
    L.write_text(json.dumps({'fuera': fuera, 'especie': especie, 'sitio': sitio}, ensure_ascii=False), encoding='utf-8')

j = json.loads(L.read_text(encoding='utf-8'))
fuera, especie = {tuple(q) for q in j['fuera']}, {tuple(q[:3]): q[3] for q in j['especie']}
sitio, cuenta, n = {}, {}, [0, 0, 0]
for q in j['sitio']:
    sitio.setdefault(tuple(q[:3]), []).append(q[4:6])
for a in A:
    k = tuple(clave(a))
    if k in fuera and not a.get('fijo'):
        a['retirado'], a['motivo'] = True, 'no se ve en las aéreas de 1996, 2001 ni 2006'
        n[0] += 1
    elif k in especie:
        a['especie'] = especie[k]
        n[1] += 1
    elif k in sitio and not a.get('retirado'):
        m = cuenta[k] = cuenta.get(k, -1) + 1
        a['x'], a['y'] = sitio[k][m]
        n[2] += 1
F.write_text(json.dumps(A, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
print('fuera', n[0], 'especie', n[1], 'sitio', n[2], '| quedan', sum(not a.get('retirado') for a in A))
