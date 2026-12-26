"""Puentes a pie y de bicicletas del parque de hoy: python -X utf8 salida/puentes/gen.py

Sitio y largo: OpenStreetMap (bridge=yes) y la aérea NAIP de 2022. Ancho, barandilla y color: supuestos según el material que consta.
El del brazo noroeste es el mismo que ya se ve en 1983-1989 y usa su modelo (hermann-park-1994/salida/lago/pasarela.glb).
"""
import json
import shutil
import sys
from pathlib import Path

import numpy as np

AQUI = Path(__file__).parent
R = AQUI.parents[1]
sys.path.insert(0, str(R / 'tools'))
sys.path.insert(0, str(R / 'blender'))
from kit import *  # noqa: E402,F403
from cota import cota  # noqa: E402
import mapa_hoy  # noqa: E402

V = np.array([0, 0, 1.0])
VIEJO = Path('D:/dev/hermann-park-1994/salida/lago')


def largo(q):
    return float(np.hypot(*np.diff(q, axis=0).T).sum())


def puente(m, q, ancho, tipo):
    """Tablero, vigas y barandilla a lo largo de la línea q, con un poco de comba."""
    L = largo(q)
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(q, axis=0).T))]
    en = lambda d: np.array([np.interp(d, s, q[:, 0]), np.interp(d, s, q[:, 1])])
    z0, z1 = float(cota(*q[0])) + .06, float(cota(*q[-1])) + .06
    comba = min(.7, L * .025)
    alto = lambda d: z0 + (z1 - z0) * d / L + comba * np.sin(np.pi * d / L)
    tabla, hierro = {'wood': ('#6b5038', '#4a372a'), 'metal': ('#b9b5aa', '#4c5357'), 'concrete': ('#bdb8ac', '#6d7276')}[tipo]
    n = max(2, int(round(L / 2.0)))
    for k in range(n):
        d0, d1 = L * k / n, L * (k + 1) / n
        p0, p1 = en(d0), en(d1)
        u = (p1 - p0) / np.linalg.norm(p1 - p0)
        f = Marco((*p0, 0), u)
        a = float(np.linalg.norm(p1 - p0))
        y0, y1, w = alto(d0), alto(d1), ancho / 2
        m.cuad([f.p([0, a, a, 0], [y0, y1, y1, y0], [w, w, -w, -w])], 'c_madera_tabla' if tipo == 'wood' else 'c_piedra', tabla, marco=f)
        m.cuad([f.p([0, a, a, 0], [y0 - .3, y1 - .3, y1 - .3, y0 - .3], [-w, -w, w, w])], 'c_madera' if tipo == 'wood' else 'c_piedra', hierro, marco=f)
        for c in (w, -w):
            c4 = f.p([0, a, a, 0], [y0 - .3, y1 - .3, y1, y0], c)
            m.cuad([c4 if c > 0 else c4[::-1]], 'c_madera' if tipo == 'wood' else 'c_piedra', hierro, marco=f)
        for c in (w - .06, -w + .06):
            m.caja(f, -.045, .045, y0 - .1, y0 + 1.1, c - .045, c + .045, 'c_madera' if tipo == 'wood' else 'c_acero', hierro, sin=(), bisel=.008)
            for h, g in ((1.08, .05), (.75, .03), (.42, .03)):
                m.barras([f.p(0, y0 + h, c)], [f.p(a, y1 + h, c)], g, 'c_madera' if tipo == 'wood' else 'c_acero', hierro, 6)
    p, u = q[-1], q[-1] - q[-2]
    f = Marco((*p, 0), u / np.linalg.norm(u))
    for c in (ancho / 2 - .06, -ancho / 2 + .06):
        m.caja(f, -.045, .045, z1 - .1, z1 + 1.1, c - .045, c + .045, 'c_madera' if tipo == 'wood' else 'c_acero', hierro, sin=(), bisel=.008)


def main():
    pz = Pieza('puentes')
    n = 0
    for e in mapa_hoy.piezas():
        t, q = e['tags'], e['linea']
        if t.get('bridge') != 'yes' or t.get('highway') not in ('footway', 'cycleway', 'path') or len(q) < 2:
            continue
        L, c = largo(q), q.mean(0)
        zoo = -250 < c[0] < 150 and -1230 < c[1] < -575
        brazo = np.hypot(c[0] + 72, c[1] + 411) < 8                       # el de siempre, aparte
        glorieta = 285 < c[0] < 320 and -30 < c[1] < 5                    # peldaños metálicos del montículo
        if L < 2.5 or L > 90 or zoo or brazo or glorieta or not (-470 < c[0] < 900 and -1610 < c[1] < 30):
            continue
        s = t.get('surface', '')
        tipo = 'metal' if s == 'metal' else 'concrete' if 'concrete' in s else 'wood'
        m = pz.malla(f'puente_pasarela_{n:02d}')
        puente(m, q, 3.4 if t['highway'] == 'cycleway' else 2.4, tipo)
        n += 1
    pz.guardar(rayos=16, dist=1.0, fuerza=.7)
    f = AQUI / 'instancias.json'
    j = json.loads(f.read_text(encoding='utf-8'))
    v = json.loads((VIEJO / 'instancias.json').read_text(encoding='utf-8'))
    for s in ('', '_lod1', '_lod2'):
        shutil.copy(VIEJO / f'pasarela{s}.glb', AQUI / f'pasarela{s}.glb')
    j['mallas']['pasarela'], j['instancias']['pasarela'] = v['mallas']['pasarela'], v['instancias']['pasarela']
    f.write_text(json.dumps(j, ensure_ascii=False, indent=1), encoding='utf-8')
    print(n + 1, 'puentes')


if __name__ == '__main__':
    main()
