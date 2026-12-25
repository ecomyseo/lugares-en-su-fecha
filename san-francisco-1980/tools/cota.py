"""Suelo definitivo que se pisa (calzada, bordillo, acera). `cota(x, y)` -> z en metros.

    python -X utf8 tools/cota.py     vuelve a escribir datos/base/suelo_final.npz (0,25 m por celda)

Dos superficies:
  zc  calzada: el láser suavizado solo con muestras de calzada (conserva pendiente, bombeo y cruces llanos).
  zs  acera: en el canto, zc + 0,15 m; a 3 m del bordillo ya es el láser (la línea de fachada).
El fichero guarda «a» (lo que se pisa: zc en la calzada y zs fuera), «zc», «zs» y «calzada» (máscara).
"""
import sys
from functools import lru_cache

import numpy as np

sys.path.insert(0, "D:/dev/san-francisco-1980/tools")
import geo  # noqa: E402

FICHERO = geo.BASE / "suelo_final.npz"
PASO = 0.25
ALTO_BORDILLO = 0.15
VADOS = [(637.4, -9.3, 6.0), (92.0, -9.3, 5.0),   # (s, t, ancho): PZ-108 (garaje de 633 California) y SA-032 (dudoso)
         (536.0, -9.3, 5.0), (500.0, 8.4, 4.0),     # portal del garaje de 600 Stockton y solar 750 (z3-021)
         (310.0, -9.3, 5.0),                        # boca del aparcamiento de Powell con California (dudoso)
         (614.0, 8.4, 2.0),                         # vado corto del bordillo norte (foto del 3-08-1979 desde Kearny)
         (609.8, -9.4, 1.2)]                        # vado de la esquina de Quincy; acaba antes del arranque de la escalera (611, -10,6)

# (s0, s1, t0, t1): donde el láser coge muros, losas o rellenos y levanta montículos en la acera: St. Mary's Square, Masonic, y 790-770 y 720 de California
LLANOS = [(603, 652, -13.0, -9), (-60, -8, -19.0, -9), (447, 484, 9, 14.5), (506, 550, 9, 14.5)]


@lru_cache(3)
def _malla(clave="a"):
    m = geo.Malla.__new__(geo.Malla)
    with np.load(FICHERO) as f:
        m.a, m.x0, m.y1, m.paso = f[clave], float(f["x0"]), float(f["y1"]), float(f["paso"])
    return m


def cota(x, y):
    return _malla("a")(x, y)


def cota_calzada(x, y):
    return _malla("zc")(x, y)


def cota_acera(x, y):
    return _malla("zs")(x, y)


def generar():
    from scipy.ndimage import distance_transform_edt, gaussian_filter
    sys.path.insert(0, "D:/dev/san-francisco-1980/salida/suelo")
    from comun_suelo import manzanas, shapely
    man = manzanas()[0]
    esq = [geo.de_calle(s, t) for s in (-146, 806) for t in (-110, 114)]
    x0, x1 = min(float(e[0]) for e in esq) - 3, max(float(e[0]) for e in esq) + 3
    y0, y1 = min(float(e[1]) for e in esq) - 3, max(float(e[1]) for e in esq) + 3
    nx, ny = int((x1 - x0) / PASO) + 1, int((y1 - y0) / PASO) + 1
    xs = x0 + (np.arange(nx) + .5) * PASO
    ys = y1 - (np.arange(ny) + .5) * PASO
    X, Y = np.meshgrid(xs, ys)
    z0 = geo.terreno()(X.ravel(), Y.ravel()).reshape(X.shape).astype(np.float64)
    S, T = geo.a_calle(X, Y)
    shapely.prepare(man)
    calzada = ~shapely.contains_xy(man, S.ravel(), T.ravel()).reshape(X.shape)

    num = gaussian_filter(np.where(calzada, z0, 0.0), 7, truncate=3)
    den = gaussian_filter(calzada.astype(float), 7, truncate=3)
    zc = np.where(den > 1e-3, num / np.maximum(den, 1e-3), z0)
    d, (iy, ix) = distance_transform_edt(~calzada, return_indices=True)
    d = d * PASO
    borde = zc[iy, ix]                       # calzada en el canto más próximo
    alto = np.full(X.shape, ALTO_BORDILLO)
    for s, t, ancho in VADOS:
        k = np.clip((ancho / 2 + .6 - np.abs(S - s)) / .6, 0, 1) * np.clip((2.2 - np.abs(T - t)) / .8, 0, 1)
        alto = alto - k * (ALTO_BORDILLO - .02)
    fac = gaussian_filter(z0, 2)
    w = np.clip((d - .3) / 2.7, 0, 1)
    w = w * w * (3 - 2 * w)
    zs = (1 - w) * (borde + alto) + w * fac
    zs = np.where(calzada, borde + alto, zs)
    zs = np.where(d > 3.5, fac, zs)
    # ante St. Mary's Square el láser coge el muro y la losa del garaje y empinaba la acera hasta 1,6 m: se deja con su caída normal
    for s0, s1, t0, t1 in LLANOS:
        k = np.clip((S - s0) / 3, 0, 1) * np.clip((s1 - S) / 3, 0, 1) * ((T < t1) & (T > t0) & ~calzada)
        zs = zs - k * np.maximum(zs - (borde + alto + .03 * d), 0)
    a = np.where(calzada, zc, zs)
    np.savez_compressed(FICHERO, a=a.astype(np.float32), zc=zc.astype(np.float32), zs=zs.astype(np.float32), calzada=calzada,
                        x0=x0, y1=y1, paso=PASO)
    print("suelo_final", a.shape, "diferencia con el láser a 3-4 m del bordillo: p50 %.3f p95 %.3f" % tuple(
        np.percentile(np.abs(a - z0)[(d > 3) & (d < 4.5)], (50, 95))))
    print("calzada frente al láser: p50 %.3f p95 %.3f" % tuple(np.percentile(np.abs(zc - z0)[calzada], (50, 95))))


if __name__ == "__main__":
    generar()
