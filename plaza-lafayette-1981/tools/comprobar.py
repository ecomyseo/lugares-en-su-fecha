"""Comprueba que nada flota, se hunde ni se pisa: cada instancia de salida/*/instancias.json contra cota y tipos.

Uso: python -I comprobar.py
"""
import json
import sys
from collections import Counter
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
from cota import cota

RAIZ = Path(__file__).resolve().parents[1]
T = np.load(RAIZ / 'datos' / 'suelo' / 'tipos.npz')
t, nombres = T['t'], list(T['nombres'])
for f in sorted((RAIZ / 'salida').glob('*/instancias.json')):
    j = json.load(open(f, encoding='utf-8'))
    n, alturas, tipos = 0, [], Counter()
    for malla, lista in j.get('instancias', j).items():
        for i in lista:
            if not isinstance(i, list) or (i[0], i[1]) == (0, 0) or max(abs(i[0]), abs(i[1])) > 419:
                continue
            x, y, z = i[:3]
            d = z - cota(x, y)
            tipo = nombres[t[int((420 - y) / .5), int((x + 420) / .5)]]
            tipos[tipo] += 1
            n += 1
            if abs(d) > .2:
                alturas.append((malla, round(x, 1), round(y, 1), round(float(d), 2), tipo))
    print(f.parent.name, 'instancias', n, '| a más de 20 cm del suelo', len(alturas), '| sobre', dict(tipos))
    for a in alturas[:12]:
        print('    ', a)
