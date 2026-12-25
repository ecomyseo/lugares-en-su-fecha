"""Coches de las avenidas de alrededor: aparcados -> instancias.json; en marcha -> datos/unreal/trafico.json.

    python -X utf8 salida/vehiculos/colocar.py [--modelos]      (--modelos vuelve a copiar los .glb y texturas de Verrazano)

Los modelos, sus materiales y sus créditos son los de D:/dev/verrazano-1980/salida/vehiculos. Las avenidas del parque van sin coches: el sábado 24 de octubre
de 1981 estaban cerradas al tráfico, como todos los fines de semana (datos/bicis1981.md). Reparto y huecos: criterio propio, no hay fuente.
"""
import json
import math
import random
import shutil
import sys
from pathlib import Path

import numpy as np
from scipy import ndimage

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parents[1]
sys.path.insert(0, str(RAIZ / "tools"))
import geo
import suelo as S

VIEJO = Path("D:/dev/verrazano-1980/salida/vehiculos")
rng = random.Random(1981)
MEZCLA = {"coche_diplomat": 10, "coche_fairmont": 12, "coche_cutlass": 11, "coche_newyorker": 7, "coche_matador": 7, "coche_monaco": 9, "coche_corolla": 7, "coche_ranchera": 5,
          "coche_madera": 5, "coche_datsun": 4, "coche_escarabajo": 5, "coche_elcamino": 0.6, "furgon_volkswagen": 1.5, "furgon_chevy": 3, "camioneta_gmc": 1, "camion_reparto": 0.8,
          "taxi_checker": 1.5, "vehic_patrulla": 0.5}
CIRCULA = {**{k: 0.8 for k in MEZCLA}, "taxi_checker": 7.0, "vehic_patrulla": 0.12, "furgon_chevy": 0.5, "camion_reparto": 0.4, "coche_elcamino": 0.05, "furgon_volkswagen": 0.15,
           "autobus_gmc": 0.35, "autobus_grumman": 0.25}
TONOS = [(0.085, 0.040, 0.018), (0.38, 0.29, 0.14), (0.018, 0.032, 0.095), (0.13, 0.012, 0.012), (0.028, 0.072, 0.040), (0.33, 0.34, 0.35), (0.55, 0.53, 0.45), (0.075, 0.14, 0.22),
         (0.016, 0.016, 0.018), (0.19, 0.20, 0.21), (0.24, 0.095, 0.022), (0.30, 0.025, 0.015), (0.16, 0.19, 0.10), (0.46, 0.34, 0.07), (0.12, 0.085, 0.055), (0.60, 0.60, 0.57)]
CON_TONO = set(MEZCLA) - {"taxi_checker", "vehic_patrulla", "camion_reparto"}
# avenida: (nombre en el plano oficial, carriles hacia el norte/este, carriles hacia el sur/oeste, metros entre coches, m/s)
AVENIDAS = {"CENTRAL PARK W": (2, 2, 48, 10.5), "5 AVE": (0, 3, 34, 10.0), "CENTRAL PARK S": (2, 2, 40, 9.0)}


def modelos():
    for f in [*VIEJO.glob("*.glb"), VIEJO / "materiales.json", VIEJO / "piezas.json", VIEJO / "CREDITOS.md"]:
        shutil.copy2(f, AQUI / f.name)
    shutil.copytree(VIEJO / "tex", AQUI / "tex", dirs_exist_ok=True)


def parte(q, paso=1.0):
    d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))])
    s = np.arange(0, d[-1], paso)
    return np.column_stack([np.interp(s, d, q[:, 0]), np.interp(s, d, q[:, 1])])


def eje(nombre):
    """Eje de la avenida, recto de punta a punta de la zona, de sur a norte (o de oeste a este) y centrado en su calzada."""
    p = np.vstack([l for pr, g in geo.capa("ejes") if pr.get("full_street_name") == nombre and pr.get("rw_type") == "1" for l in geo.lineas(g)])
    a, b = S.ab(p[:, 0], p[:, 1])
    ok = (np.abs(a) < 1500) & (np.abs(b) < 620)
    a, b = a[ok], b[ok]
    if np.ptp(a) > np.ptp(b):                               # avenida: a lo largo de a
        t = np.arange(a.min(), a.max(), 1.0)
        q = np.column_stack(S.xy(t, np.polyval(np.polyfit(a, b, 1), t)))
    else:
        t = np.arange(b.min(), b.max(), 1.0)
        q = np.column_stack(S.xy(np.polyval(np.polyfit(b, a, 1), t), t))
    d = (q[-1] - q[0]) / np.linalg.norm(q[-1] - q[0])
    n = np.array([-d[1], d[0]])
    # borde de la calzada a cada lado, metro a metro
    s = np.arange(-14, 14.01, 0.2)
    m = q[:, None] + n * s[None, :, None]
    firme = S.es(m[..., 0], m[..., 1], "calzada", "adoquin")
    c = len(s) // 2
    der = np.where(firme[:, c], c - np.argmin(firme[:, c::-1], axis=1), -1)
    izq = np.where(firme[:, c], c + np.argmin(firme[:, c:], axis=1), -1)
    di, dd = np.where(izq > c, s[np.maximum(izq, 0)], np.nan), np.where((der >= 0) & (der < c), s[np.maximum(der, 0)], np.nan)
    return q, d, n, di, dd


def contorno(x, y, g, largo, ancho):
    c, s = math.cos(g), math.sin(g)
    U, V = (k.ravel() for k in np.meshgrid(np.linspace(-largo / 2, largo / 2, 7), np.linspace(-ancho / 2, ancho / 2, 3)))
    return np.column_stack([x + U * c - V * s, y + U * s + V * c])


def apoyo(x, y, g, largo, ancho):
    """Cota y giros (grados) para que las cuatro ruedas pisen."""
    c, s, b, v = math.cos(g), math.sin(g), largo * 0.29, ancho * 0.40
    z = lambda i, j: float(S.altura(x + i * b * c - j * v * s, y + i * b * s + j * v * c))
    medio, zf, zt = z(0, 0), z(1, 0), z(-1, 0)
    lados = ((z(0, 1) - medio) / v, (medio - z(0, -1)) / v)
    return (zf + zt) / 2, math.degrees(math.atan2(zf - zt, 2 * b)), math.degrees(math.atan(min(lados, key=abs)))


def main():
    if "--modelos" in sys.argv or not (AQUI / "piezas.json").exists():
        modelos()
    piezas = json.loads((AQUI / "piezas.json").read_text(encoding="utf-8"))
    inst, col = {n: [] for n in piezas}, {n: [] for n in piezas}
    hidr = np.array([np.ravel(np.column_stack(geo.a_local(g["coordinates"][0], g["coordinates"][1]))) for _, g in geo.capa("hidrantes")])
    carriles, puestos = [], 0
    for nombre, (norte, sur, sep, vel) in AVENIDAS.items():
        q, d, n, di, dd = eje(nombre)
        mi, md = float(np.nanmedian(di)), float(np.nanmedian(dd))
        print(f"{nombre}: {len(q)} m, calzada de {mi - md:.1f} m")
        for lado, borde, medio in ((1, di, mi), (-1, dd, md)):
            # el lado izquierdo del eje (oeste) mira al sur; el derecho, al norte. La Quinta baja entera hacia el sur
            sentido = -d if lado > 0 or not norte else d
            g = math.atan2(sentido[1], sentido[0])
            recto = np.abs(borde - medio) < 0.5                       # sin esquinas, vados ni paradas ensanchadas
            recto = ndimage.binary_erosion(recto, iterations=4)
            i = 0
            while i < len(q) - 7:
                m = rng.choices(list(MEZCLA), list(MEZCLA.values()))[0]
                largo, ancho = piezas[m]["largo"], piezas[m]["ancho"]
                k = int(largo + 1.4)
                if not recto[i:i + k].all():
                    i += 1
                    continue
                if rng.random() < 0.16:                              # hueco
                    i += rng.randint(3, 9)
                    continue
                p = q[min(i + k // 2, len(q) - 1)] + n * (medio - lado * (ancho / 2 + rng.uniform(0.18, 0.42)))
                gg = g + math.radians(rng.gauss(0, 0.7))
                i += k + (rng.random() < 0.3)
                pts = contorno(*p, gg, largo, ancho)
                if not S.es(pts[:, 0], pts[:, 1], "calzada").all() or np.hypot(*(hidr - p).T).min() < 4.5:
                    continue
                z, cab, ala = apoyo(*p, gg, largo, ancho)
                inst[m].append([round(float(p[0]), 3), round(float(p[1]), 3), round(z, 3), round(math.degrees(gg) % 360, 2), 1.0, round(cab, 2), round(ala, 2)])
                col[m].append(list(rng.choice(TONOS)) if m in CON_TONO else [1, 1, 1])
                puestos += 1
        # carriles en marcha, entre las dos filas aparcadas
        libre_i, libre_d = mi - 2.5, md + 2.5
        for cuantos, dir_, a, b in ((norte, 1, libre_d, 0.0 if sur else libre_i), (sur, -1, 0.0 if norte else libre_d, libre_i)):
            for c in range(cuantos):
                w = a + (b - a) * (c + 0.5) / cuantos
                l = (q + n * w)[::12]
                z = np.array([float(v) for v in S.altura(l[:, 0], l[:, 1])])
                z = ndimage.gaussian_filter1d(z, 1.2, mode="nearest")
                l = np.column_stack([l, z])[::dir_]
                carriles.append({"p": [round(float(v), 2) for v in l.ravel()], "v": vel, "sep": sep, "entra": True, "sale": True})
    mallas = {}
    for m, p in piezas.items():
        mallas[m] = {"lods": p.get("lods", 3), "colision": "caja", "sombra": True, "distancia_max": 0, "circula": m in CIRCULA, "trafico": CIRCULA.get(m, 0)}
        mallas[m].update({k: p[k] for k in ("partes", "pantallas") if k in p})
    (AQUI / "instancias.json").write_text(json.dumps({"mallas": mallas, "instancias": inst, "colores": col}, separators=(",", ":")), encoding="utf-8")
    (RAIZ / "datos/unreal/trafico.json").write_text(json.dumps({"carriles": carriles, "cruces": []}, separators=(",", ":")), encoding="utf-8")
    print("aparcados", puestos, "| carriles", len(carriles))


if __name__ == "__main__":
    main()
