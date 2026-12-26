"""Ocas blancas y patos oscuros del lago McGovern: python -X utf8 salida/aves/gen.py

Prueba: Bill Block, 09/03/1984 (youtu.be/4Azy5IRIdzc, 3:31, 3:53 y 4:08) y 11/03/1989 (vUgQiHIf4Ls): ocas blancas en la orilla de la península y
junto al puente del tren, y patos en grupo por el agua del oeste. El modelo es el pato del zoo, con otra talla y otro color; el número es aproximado.
"""
import json
import math
import struct
import sys
from pathlib import Path

import cv2
import numpy as np

AQUI = Path(__file__).parent
R = AQUI.parents[1]
sys.path.insert(0, str(R / 'tools'))
import geo  # noqa: E402
from cota import cota  # noqa: E402

NIVEL = json.loads((R / 'datos/suelo/aguas.json').read_text(encoding='utf-8'))['lago']['nivel']
LAGO = np.array([geo.a_local(*p) for p in json.loads((R / 'datos/lago_1995.json').read_text(encoding='utf-8'))['elementos']['lago_mcgovern']['puntos']], np.float32)
rng = np.random.default_rng(84)


def pintar(origen, destino, plumaje):
    """Copia el glb cambiando el color de las plumas; el pico y las patas (naranjas) se quedan como están."""
    b = origen.read_bytes()
    n = struct.unpack('<I', b[12:16])[0]
    j = json.loads(b[20:20 + n])
    datos = bytearray(b[28 + n:])
    for malla in j['meshes']:
        for p in malla['primitives']:
            a = j['accessors'][p['attributes']['COLOR_0']]
            v = j['bufferViews'][a['bufferView']]
            tipo = {5126: '<f4', 5121: 'u1', 5123: '<u2'}[a['componentType']]
            canales, tope = {'VEC3': 3, 'VEC4': 4}[a['type']], {5126: 1.0, 5121: 255, 5123: 65535}[a['componentType']]
            assert not v.get('byteStride') or v['byteStride'] == canales * np.dtype(tipo).itemsize
            ini = v.get('byteOffset', 0) + a.get('byteOffset', 0)
            c = np.frombuffer(bytes(datos[ini:ini + a['count'] * canales * np.dtype(tipo).itemsize]), tipo).reshape(-1, canales).astype(float) / tope
            naranja = (c[:, 0] > .35) & (c[:, 2] < c[:, 0] * .35)
            luz = c[:, :3].mean(1)
            luz = .85 + .15 * luz / max(luz.max(), 1e-3)
            c[~naranja, :3] = np.asarray(plumaje) * luz[~naranja, None]
            nuevo = (np.clip(c, 0, 1) * tope).astype(tipo).tobytes()
            datos[ini:ini + len(nuevo)] = nuevo
    destino.write_bytes(b[:28 + n] + bytes(datos))


def dentro(x, y):
    return cv2.pointPolygonTest(LAGO, (float(x), float(y)), True)


def grupo(n, x, y, radio, condicion, escala):
    sal = []
    for _ in range(4000):
        if len(sal) == n:
            break
        a, r = rng.uniform(0, 2 * math.pi), radio * math.sqrt(rng.random())
        p = (x + math.cos(a) * r, y + math.sin(a) * r)
        d = dentro(*p)
        if not condicion(d) or any(math.hypot(p[0] - q[0], p[1] - q[1]) < .8 for q in sal):
            continue
        s = escala * rng.uniform(.92, 1.08)
        z = NIVEL - .09 * s if d > 0 else float(cota(*p))              # en el agua, hundido hasta la línea de flotación
        sal.append([round(p[0], 2), round(p[1], 2), round(z, 3), round(float(rng.uniform(0, 360)), 1), round(s, 3)])
    assert len(sal) == n, ('sin sitio para las aves', x, y, len(sal))
    return sal


def main():
    AQUI.mkdir(exist_ok=True)
    for k, plumaje in (('ave_oca', (.86, .85, .80)), ('ave_pato', (.16, .13, .10))):
        for s in ('', '_lod1', '_lod2'):
            pintar(R / f'salida/zoo/zoo_pato{s}.glb', AQUI / f'{k}{s}.glb', plumaje)
    agua, orilla = lambda d: d > 1.2, lambda d: -4 < d < -1.2
    ocas = grupo(9, -58, -424, 11, orilla, 1.75) + grupo(5, -62, -421, 11, agua, 1.75) + grupo(4, -84, -384, 11, agua, 1.75) + grupo(3, -98, -470, 9, orilla, 1.75)
    patos = grupo(13, -72, -455, 13, agua, 1.15) + grupo(6, -88, -480, 7, agua, 1.15) + grupo(5, 20, -528, 10, agua, 1.15) + grupo(4, 60, -470, 10, agua, 1.15)
    ficha = {'lods': 3, 'colision': 'no', 'sombra': True, 'distancia_max': 260, 'pantallas': [1.0, .1, .03]}
    (AQUI / 'instancias.json').write_text(json.dumps({'mallas': {'ave_oca': ficha, 'ave_pato': ficha}, 'instancias': {'ave_oca': ocas, 'ave_pato': patos}}, indent=1), encoding='utf-8')
    m = json.loads((R / 'salida/zoo/materiales.json').read_text(encoding='utf-8'))
    m = {k: v for k, v in m.items() if k == 'c_pintura'}
    (AQUI / 'materiales.json').write_text(json.dumps(m, ensure_ascii=False, indent=1), encoding='utf-8')
    (AQUI / 'ESTADO.txt').write_text('v1\n', encoding='utf-8')
    print(len(ocas), 'ocas,', len(patos), 'patos; material propio' if m else 'patos; material común')


if __name__ == '__main__':
    main()
