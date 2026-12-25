"""python -X utf8 tools/fuera_1983.py <carpeta de láminas>

Con la probabilidad de tools/arboles_en_1983.py y la mancha oscura que deja toda copa (con su sombra) a menos de 2,6 m del tronco, decide:
  fuera   el árbol no estaba en febrero de 1983   -> datos/arboles_fuera_1983.json (lo aplica salida/arboles/colocar.py)
  faltan  copas de 1983 sin árbol en el juego     -> datos/arboles_anadidos_1983.json (las que al mirarlas son un árbol)
y deja láminas de las dos listas.
"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as nd
from scipy.spatial import cKDTree

B = Path(__file__).resolve().parents[1]
S = Path(sys.argv[1])
leer = lambda f: json.loads((B / f).read_text(encoding='utf-8'))
T = leer('datos/base/transformaciones.json')['orto_1983']
foto = Image.open(B / 'datos/base/orto_1983.png').convert('RGB')
im = np.array(foto).astype(np.float32)
A = leer('salida/arboles/especies.json')
p = np.array(list(leer('datos/base/arboles_en_1983.json')['p'].values()))
assert len(p) == len(A), 'primero tools/arboles_en_1983.py: el censo ha cambiado'
P, H = np.array([(a['x'], a['y']) for a in A]), np.array([a['alto_m'] for a in A])
luz = nd.gaussian_filter(im.mean(-1), .7)
yy, xx = np.mgrid[-15:16, -15:16]
r = np.hypot(xx, yy)
cerca, aro = r <= 2.6, (r > 4) & (r <= 13)


def mancha(Q):
    """cuánto más oscuro es lo más oscuro del pie que lo de alrededor, en desviaciones"""
    L = np.pad(luz, 15, mode='edge')
    s = []
    for x, y in Q:
        i, j = int(np.clip(T['y1'] - y, 0, luz.shape[0] - 1)), int(np.clip(x - T['x0'], 0, luz.shape[1] - 1))
        w = L[i:i + 31, j:j + 31]
        s.append((np.median(w[aro]) - w[cerca].min()) / max(w[aro].std(), 10))
    return np.array(s)


m = mancha(P)
regla = lambda p, m: ((p < .1) & (m < 1.5)) | ((p < .2) & (m < .9)) | ((p < .4) & (m < 0))
fijo = np.array(['1982' in a['prueba'] or '1983' in a['prueba'] or 'orilla' in a['prueba'] for a in A])
fuera = (regla(p, m) | ((H > 28) & (p < .4))) & ~fijo
si = (H >= 14) & (H <= 28)
print('fuera', int(fuera.sum()), '| de los de 14 a 28 m saldría el', round(100 * float(regla(p, m)[si].mean()), 1), '% | por alturas', {f'{a}-{b}': [int(fuera[(H >= a) & (H < b)].sum()), int(((H >= a) & (H < b)).sum())] for a, b in ((0, 5), (5, 8), (8, 11), (11, 14), (14, 28), (28, 60))})
(B / 'datos/arboles_fuera_1983.json').write_text(json.dumps({'nota': 'No tienen copa en la aérea del 17/02/1983 (tools/fuera_1983.py): plantados después, o edificios de 2001 tomados por árboles', 'fuera': [[float(x), float(y)] for x, y in P[fuera]]}, ensure_ascii=False), encoding='utf-8')

# copas de 1983 sin árbol: manchas oscuras y redondas, sueltas, lejos de todo tronco, fuera del agua y de los edificios
hondo = nd.median_filter(luz[::3, ::3], size=9)
hondo = np.kron(hondo, np.ones((3, 3)))[:luz.shape[0], :luz.shape[1]]
hondo = np.pad(hondo, [(0, luz.shape[0] - hondo.shape[0]), (0, luz.shape[1] - hondo.shape[1])], mode='edge') - luz
pico = (hondo == nd.maximum_filter(hondo, 7)) & (hondo > 30)
# solo sobre hierba: rojo por encima del verde en el aro
rojo = nd.uniform_filter(im[..., 0] - im[..., 1], 15)
i, j = np.nonzero(pico & (rojo > 8))
Q = np.c_[j + T['x0'] + .5, T['y1'] - i - .5]
d = cKDTree(P[~fuera]).query(Q)[0]
Q, d = Q[d > 6], d[d > 6]
print('copas de 1983 sin árbol cerca (por mirar)', len(Q))
# las que al mirarlas en la lámina son un árbol de verdad (copa redonda y suelta); el resto son zanjas, sombras de edificio, la vía del tren o césped oscuro
VISTAS = """9 10 11 12 17 20 22 28 31 42 50 52 58 61 64 65 72 73 74 76 81 83 84 88 94 95 106 107 108 109 110 113 114 116 118 124 125 132 133 134 135 138 140 144 145 146
151 154 160 167 168 169 170 171 173 174 176 177 181 182 184 185 186 187 188 190 191 192 193 195 196 198 200 201 202 203 204 205 209 210 211 212 214 215 217 222 225 229 230 231 232 233 234 235 237 240 246 248 249 252 257 260 267 269 270 271 272 274 275 277 282 283 287 292 293 299
302 304 306 309 310 311 313 315 316 317 320 321 323 325 326 328 329 334 336 340 342 345 346 347 348 350 351 354 360 365 366 367 369 370 371 372 374 375 381 382 384 386 388 390 391 393 394 395 396 397 398 399 401 402 403 404 406 407 408 409 414 424 435 436 437 438 439 441 443 444 446 447 448 450 452 453 454 456 458 464"""
VISTAS = [int(v) for v in VISTAS.split()]
if len(Q) == 472:                                                               # los números son de esta lista y de ninguna otra
    nuevas = []
    for x, y in Q[VISTAS]:
        i, j = int(T['y1'] - y), int(x - T['x0'])
        w, c = luz[i - 9:i + 10, j - 9:j + 10], im[i - 9:i + 10, j - 9:j + 10]
        et, _ = nd.label(w < (np.percentile(w, 70) + w[9, 9]) / 2)
        mancha_ = et == et[9, 9]
        radio = float(np.clip(np.sqrt(mancha_.sum() / np.pi) * .85, 1.5, 6))          # la mancha lleva copa y sombra
        v = c[mancha_]
        roja = float(np.percentile((v[:, 0] - v[:, 1]) / (v.sum(1) + 1), 75))          # en febrero solo es roja la copa con hoja: 0,045 de mediana en los robles vivos, 0,01 en el resto
        nuevas.append({'x': float(x), 'y': float(y), 'alto': round(float(np.clip(2 + radio * 2.2, 5, 14)), 1), 'radio': round(radio, 1), 'con_hoja': roja > .035})
    (B / 'datos/arboles_anadidos_1983.json').write_text(json.dumps({'nota': 'Copas de la aérea del 17/02/1983 que faltaban en el censo de 1995 (talados o perdidos entre medias), miradas una a una. Alto estimado por el ancho de la copa.', 'nuevos': nuevas}, ensure_ascii=False, indent=0), encoding='utf-8')
    print('copas dadas por buenas', len(nuevas), 'con hoja en febrero', sum(q['con_hoja'] for q in nuevas))


def lamina(Q, nombre, C=15, R=10, W=120):
    n = C * R
    for h in range(0, len(Q), n):
        L = Image.new('RGB', (C * W, R * W), 'white')
        for q, (x, y) in enumerate(Q[h:h + n]):
            a, b = T['y1'] - y, x - T['x0']
            c = foto.crop((int(b) - 15, int(a) - 15, int(b) + 15, int(a) + 15))
            v = np.asarray(c, float)
            lo, hi = np.percentile(v, 1), np.percentile(v, 99)
            c = Image.fromarray(np.clip((v - lo) / max(hi - lo, 45) * 255, 0, 255).astype('u1')).resize((W - 2, W - 2), 3)
            t, k = ImageDraw.Draw(c), (W - 2) / 2
            t.ellipse([k - 12, k - 12, k + 12, k + 12], outline=(255, 255, 0))
            t.text((3, 1), f'{h + q}', fill=(255, 255, 0), stroke_width=1, stroke_fill=(0, 0, 0))
            L.paste(c, ((q % C) * W, (q // C) * W))
        L.save(S / f'{nombre}_{h // n:02d}.png')


o = np.flatnonzero(fuera)
lamina(P[np.random.default_rng(1).permutation(o)[:150]], 'azar_fuera')
lamina(Q, 'faltan')
