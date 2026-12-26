"""El paseo del lago:
1. El terreno no asoma por las losas (mallas paseo_sur y paseo_este de salida/lago): las mallas de salida/suelo quedan
   al menos 5 cm por debajo, en los tres niveles.
2. Se puede dar la vuelta entera al lago (contorno de salida/lago/orilla.json) sin pisar agua ni edificio y sin escalones
   de más de 35 cm. Sale con error si no.

    python -X utf8 tools/comprobar_paseo.py      (después de salida/lago/gen.py y tools/suelo_malla.py)
"""
import json
import sys
from pathlib import Path
from scipy.spatial import cKDTree

import cv2
import numpy as np

R = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(R / 'tools'))
sys.path.insert(0, str(R / 'salida/vehiculos'))
sys.dont_write_bytecode = True
import suelo_1981  # noqa: E402
from obstaculos import glb  # noqa: E402

S = suelo_1981.muestras_paseo()                       # (n, 3): x, y, z de la losa, cada 25 cm
if not len(S) or not np.isfinite(S).all():
    raise ValueError("No hay losas válidas del paseo")
cercanos = cKDTree(S[:, :2])
lo, hi = S[:, :2].min(0), S[:, :2].max(0)
inst = json.loads((R / 'salida/suelo/instancias.json').read_text(encoding='utf-8'))['instancias']
fallo = False
for q in ('', '_lod1', '_lod2'):
    alto = np.full(len(S), -1e9)
    for malla, L in inst.items():
        x, y = L[0][:2]
        if 'agua' in malla or x + 110 < lo[0] or x - 110 > hi[0] or y + 110 < lo[1] or y - 110 > hi[1]:
            continue
        for t in glb(R / f'salida/suelo/{malla}{q}.glb') + [x, y, 0]:
            a, b, c = t
            if t[:, 0].max() < lo[0] or t[:, 0].min() > hi[0] or t[:, 1].max() < lo[1] or t[:, 1].min() > hi[1]:
                continue
            d = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])
            if abs(d) < 1e-6:                          # faldones verticales
                continue
            # Caja que contiene el triángulo, con holgura para la tolerancia baricéntrica.
            mn, mx = t[:, :2].min(0), t[:, :2].max(0)
            ids = cercanos.query_ball_point((mn + mx) / 2, (mx - mn).max() * .50001 + 1e-6, p=np.inf)
            if not ids:
                continue
            ids = np.asarray(ids)
            p = S[ids]
            u = ((p[:, 0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (p[:, 1] - a[1])) / d
            v = ((b[0] - a[0]) * (p[:, 1] - a[1]) - (p[:, 0] - a[0]) * (b[1] - a[1])) / d
            m = (u >= -1e-6) & (v >= -1e-6) & (u + v <= 1 + 1e-6)
            alto[ids[m]] = np.maximum(alto[ids[m]], (a[2] + u * (b[2] - a[2]) + v * (c[2] - a[2]))[m])
    sin_suelo = alto == -1e9
    if sin_suelo.any():
        print('Muestras sin triángulo de suelo:', int(sin_suelo.sum()), S[sin_suelo][:3].round(2).tolist())
        fallo = True
    mal = alto > S[:, 2] - .05
    print(f'nivel{q or "_lod0"}: {len(S)} puntos de la losa, {int(mal.sum())} con el terreno a menos de 5 cm; holgura mínima {float((S[:, 2] - alto).min()) * 100:.1f} cm')
    if mal.any():
        fallo = True
        for p, z in zip(S[mal][:5], alto[mal][:5]):
            print('   ', np.round(p, 2).tolist(), 'terreno', round(float(z), 3))


def vuelta():
    """Anda por la franja de 0,3 a 14 m por fuera del contorno, en una rejilla de 0,5 m, y comprueba que se cierra el círculo."""
    o = np.asarray(json.loads((R / 'salida/lago/orilla.json').read_text(encoding='utf-8'))['contorno_lago'], float)
    D, A = np.load(R / 'datos/suelo/tipos.npz'), np.load(R / 'datos/suelo/altura.npz')
    x0, y0 = o[:, :2].min(0) - 16
    x1, y1 = o[:, :2].max(0) + 16
    res = .5
    xx, yy = np.meshgrid(np.arange(x0, x1, res), np.arange(y1, y0, -res))
    k = np.round(np.c_[(o[:, 0] - x0) / res, (y1 - o[:, 1]) / res]).astype(np.int32)
    lago = np.zeros(xx.shape, np.uint8)
    cv2.fillPoly(lago, [k], 1)
    fuera = cv2.distanceTransform(1 - lago, cv2.DIST_L2, 5) * res

    def en(F, a, r):
        i = np.clip(((float(F['y1']) - yy) / r).astype(int), 0, a.shape[0] - 1)
        j = np.clip(((xx - float(F['x0'])) / r).astype(int), 0, a.shape[1] - 1)
        return a[i, j]

    t = en(D, D['t'], float(D['res']))
    z = en(A, A['z'], .5).astype(float)
    losa = np.zeros(xx.shape, bool)
    for q in S:
        i, j = int(round((y1 - q[1]) / res)), int(round((q[0] - x0) / res))
        if 0 <= i < xx.shape[0] and 0 <= j < xx.shape[1]:
            losa[i, j], z[i, j] = True, q[2]
    nom = [str(n) for n in D['nombres']]
    libre = (fuera > .3) & (fuera < 14) & (losa | ~np.isin(t, [nom.index('agua'), nom.index('edificio')]))
    c = np.argwhere(lago > 0).mean(0).astype(int)
    corte = np.zeros(xx.shape, bool)                        # raya del centro del lago hacia el oeste: la vuelta la cruza una vez
    corte[c[0], :c[1]] = True
    # El camino ha de volver a la misma columna y poder cruzar el propio corte.
    i, j = c
    cruce = (libre[i - 1:i + 2, :j].all(0) & (np.abs(np.diff(z[i - 1:i + 2, :j], axis=0)) <= .35).all(0))
    libre &= ~corte
    salida = [(i - 1, k) for k in np.flatnonzero(cruce)]
    grupos = np.zeros(xx.shape, np.int32)
    entera = False
    for grupo, inicio in enumerate(salida, 1):
        if not grupos[inicio]:
            grupos[inicio] = grupo
            pila = [inicio]
            while pila:
                i, j = pila.pop()
                for a, b in ((i + 1, j), (i - 1, j), (i, j + 1), (i, j - 1)):
                    if 0 <= a < xx.shape[0] and 0 <= b < xx.shape[1] and libre[a, b] and not grupos[a, b] and abs(z[a, b] - z[i, j]) <= .35:
                        grupos[a, b] = grupo
                        pila.append((a, b))
        if grupos[inicio] == grupos[inicio[0] + 2, inicio[1]]:
            entera = True
            break
    visto = grupos > 0
    print('vuelta al lago:', 'entera' if entera else 'CORTADA', f'({int(visto.sum())} celdas andadas)')
    if not entera:
        yv, xv = np.nonzero(visto)
        im = np.where(libre, 128, 0).astype(np.uint8)
        im[visto] = 255
        cv2.imwrite(str(R / 'registros/paseo_cortado.png'), im)
    return entera


fallo = not vuelta() or fallo
sys.exit(1 if fallo else 0)
