"""Modelos de árbol por familia (tronco, ramas y ramilletes de hoja), con tres niveles. Todo va en un material: veg_hoja."""
import math

import numpy as np

from .malla import Malla

# nombre: (alto, radio de copa, arranque de la copa, celda de hoja, ramilletes, tamaño, perenne, color de corteza)
MODELOS = {
    'platano': (14.0, 5.2, 3.4, 0, 620, 1.25, False, (1.45, 1.5, 1.3)),
    'roble': (13.0, 5.0, 3.0, 0, 650, 1.15, False, (0.85, 0.8, 0.75)),
    'olmo': (15.0, 6.0, 4.0, 1, 700, 1.3, False, (0.8, 0.75, 0.7)),
    'arce': (11.0, 4.0, 2.8, 0, 520, 1.05, False, (0.95, 0.9, 0.85)),
    'ginkgo': (11.0, 2.8, 2.8, 1, 430, 0.95, False, (1.1, 1.05, 0.95)),
    'ligero': (10.0, 3.8, 3.0, 1, 330, 1.05, False, (0.9, 0.85, 0.8)),
    'pequeno': (6.0, 2.5, 1.8, 1, 320, 0.8, False, (0.9, 0.75, 0.7)),
    'conifera': (13.0, 3.0, 1.8, 2, 560, 1.15, True, (0.8, 0.65, 0.55)),
}
GENEROS = {'platanus': 'platano', 'quercus': 'roble', 'fagus': 'roble', 'ulmus': 'olmo', 'zelkova': 'olmo', 'celtis': 'olmo', 'acer': 'arce', 'tilia': 'arce', 'liquidambar': 'arce',
           'ginkgo': 'ginkgo', 'gleditsia': 'ligero', 'robinia': 'ligero', 'sophora': 'ligero', 'styphnolobium': 'ligero', 'fraxinus': 'ligero', 'betula': 'ligero', 'salix': 'ligero',
           'pyrus': 'pequeno', 'prunus': 'pequeno', 'malus': 'pequeno', 'crataegus': 'pequeno', 'cornus': 'pequeno', 'syringa': 'pequeno', 'amelanchier': 'pequeno',
           'pinus': 'conifera', 'picea': 'conifera', 'abies': 'conifera', 'cedrus': 'conifera', 'cupressus': 'conifera', 'juniperus': 'conifera', 'thuja': 'conifera', 'taxus': 'conifera', 'tsuga': 'conifera'}


def familia(especie, hoja=None):
    g = (especie or '').strip().split(' ')[0].lower()
    if g in GENEROS:
        return GENEROS[g]
    return 'conifera' if hoja == 'needleleaved' else 'arce'


def _cilindro(m, a, b, ra, rb, lados, color):
    a, b = np.array(a, float), np.array(b, float)
    d = b - a
    d /= np.linalg.norm(d)
    u = np.cross(d, (0, 0, 1) if abs(d[2]) < 0.9 else (1, 0, 0))
    u /= np.linalg.norm(u)
    v = np.cross(d, u)
    ang = np.linspace(0, 2 * math.pi, lados + 1)
    ring = np.cos(ang)[:, None] * u + np.sin(ang)[:, None] * v
    pos = np.concatenate([a + ring * ra, b + ring * rb])
    nor = np.concatenate([ring, ring])
    # corteza: celda (1, 1) del atlas
    uv = np.array([(0.52 + 0.46 * k / lados, v_) for v_ in (0.98, 0.52) for k in range(lados + 1)])
    n = lados + 1
    idx = [t for k in range(lados) for t in ((k, k + 1, k + n + 1), (k, k + n + 1, k + n))]
    m.anadir('veg_hoja', pos, uv, idx, (*color, 0.0), nor)


def modelo(nombre, pelado=False):
    """[nivel 0, nivel 1, nivel 2] con el pie en el origen."""
    H, R, hb, celda, n, tam, perenne, corteza = MODELOS[nombre]
    pelado = pelado and not perenne
    niveles = []
    for k, (cuantos, escala, lados, ramas) in enumerate(((n, 1.0, 9, 46), (n // 4, 1.9, 6, 20), (n // 16, 3.6, 4, 6))):
        rng = np.random.default_rng(sum(map(ord, nombre)))
        m = Malla()
        rt = max(0.11, H * 0.019)
        tope = H * (0.93 if nombre == 'conifera' else 0.7)
        _cilindro(m, (0, 0, -0.2), (0, 0, hb), rt, rt * 0.78, lados, corteza)
        _cilindro(m, (0, 0, hb), (0, 0, tope), rt * 0.78, rt * 0.15, lados, corteza)
        cz, rz = (hb + H) / 2, (H - hb) / 2

        def punto():
            while True:
                p = rng.uniform(-1, 1, 3)
                if (p * p).sum() < 1:
                    break
            q = p / max(np.linalg.norm(p), 1e-6)
            p = p * 0.45 + q * rng.uniform(0.45, 0.98)
            p = p / max(1.0, np.linalg.norm(p))
            radio = R * (1 - 0.8 * (p[2] + 1) / 2) if nombre == 'conifera' else R
            return np.array((p[0] * radio, p[1] * radio, cz + p[2] * rz))

        for i in range(ramas * (3 if pelado else 1)):
            q = punto()
            z0 = min(tope - 0.3, max(hb * 0.8, q[2] - rng.uniform(1.0, 3.0)))
            medio = np.array((q[0] * 0.45, q[1] * 0.45, (z0 + q[2]) / 2 + 0.3))
            _cilindro(m, (0, 0, z0), medio, rt * 0.34, rt * 0.2, max(3, lados - 4), corteza)
            _cilindro(m, medio, q, rt * 0.2, 0.012 * escala, 3, corteza)
        if not pelado:
            u0, v0 = (celda % 2) * 0.5, (celda // 2) * 0.5
            uv = [(u0, v0 + .5), (u0 + .5, v0 + .5), (u0 + .5, v0), (u0, v0)]
            centro = np.array((0, 0, cz))
            for i in range(cuantos):
                q = punto()
                d = (q - centro) / np.array((R, R, rz))
                nor = d / max(np.linalg.norm(d), 1e-6)
                a = rng.normal(size=3)
                a /= np.linalg.norm(a)
                b = np.cross(a, nor + rng.normal(scale=0.6, size=3))
                b /= max(np.linalg.norm(b), 1e-6)
                a = np.cross(b, nor)
                a /= max(np.linalg.norm(a), 1e-6)
                h = tam * escala * rng.uniform(0.8, 1.2) / 2
                luz = 0.45 + 0.55 * min(1.0, np.linalg.norm(d))
                pos = [q - a * h - b * h, q + a * h - b * h, q + a * h + b * h, q - a * h + b * h]
                m.anadir('veg_hoja', pos, uv, [(0, 1, 2), (0, 2, 3)], (luz, luz, luz, 1.0), [nor] * 4)
        niveles.append(m)
    return niveles
