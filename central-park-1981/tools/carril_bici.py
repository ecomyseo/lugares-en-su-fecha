"""Carril de recreo de las avenidas (East Drive y West Drive, al norte de la calle 72), después de suelo_plano.py y antes de blender/suelo_malla.py.

Qué se sabe y qué no: datos/bicis1981.md. De la época: carril izquierdo de cada avenida, 12-14 pies, doble raya blanca y rombos (informe de 1979).
Encargo del usuario, sin prueba de época: el verde y la bicicleta pintada.

    python -X utf8 tools/carril_bici.py      -> salida/suelo/_trabajo/bici.npz (máscara, borde exacto y marcas)
"""
import json
import sys
from pathlib import Path

import cv2
import numpy as np
from scipy import ndimage

sys.path.insert(0, str(Path(__file__).parent))
sys.path.append("D:/dev/verrazano-1980/tools")
import geo
import suelo as S
from bicis import colocar, simbolo

ANCHO = 4.0                                        # m, 13 pies
PASO = 60.0                                        # una bicicleta cada 60 m y un rombo entre cada dos
# de la calle 72 hacia el norte, por los nudos del plano oficial de ejes; +1 si los coches van en ese sentido
RUTAS = {"East Drive": ("EAST DR", (219, -157), 1), "West Drive": ("WEST DR", (-344, -15), -1)}


def ruta(nombre, desde):
    """Encadena los tramos del eje oficial, cada uno donde acaba el anterior."""
    tramos = [l for p, g in geo.capa("ejes") if p.get("full_street_name") == nombre and p.get("rw_type") in ("1", "3") for l in geo.lineas(g)]
    fin, out = np.array(desde, float), []
    while True:
        cerca = [k for k, l in enumerate(tramos) if np.hypot(*(l[0] - fin)) < 3.0]
        if not cerca:
            break
        l = tramos.pop(max(cerca, key=lambda k: np.linalg.norm(np.diff(tramos[k], axis=0), axis=1).sum()))
        out.append(l if not out else l[1:])
        fin = l[-1]
    return np.vstack(out)


def parte(q, paso):
    d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))])
    s = np.arange(0, d[-1], paso)
    return np.column_stack([np.interp(s, d, q[:, 0]), np.interp(s, d, q[:, 1])])


def normales(q):
    t = np.gradient(q, axis=0)
    t /= np.maximum(np.linalg.norm(t, axis=1, keepdims=True), 1e-6)
    return np.column_stack([-t[:, 1], t[:, 0]])


def bordillo_izquierdo(q, n):
    """Distancia del eje al borde de la calzada por la izquierda, en cada metro; alisada para que la pintura no siga los dientes del plano."""
    t = np.arange(0, 14.1, 0.25)
    p = q[:, None] + n[:, None] * t[None, :, None]
    v = S.es(p[..., 0], p[..., 1], "calzada", "adoquin")
    d = np.where(v.all(1), np.nan, t[np.argmin(v, axis=1)])
    d[~v[:, 0]] = np.nan
    d[(d > 9.5) | (d < 2.0)] = np.nan                     # cruces y ensanches: se sigue recto
    k = np.arange(len(d))
    d = np.interp(k, k[~np.isnan(d)], d[~np.isnan(d)])
    return ndimage.gaussian_filter1d(ndimage.median_filter(d, 25, mode="nearest"), 6, mode="nearest")


def quad(a, b, ancho):
    d = (b - a) / max(np.hypot(*(b - a)), 1e-6)
    n = np.array([-d[1], d[0]]) * ancho / 2
    return np.array([a - n, b - n, b + n, a + n])


def rombo(p, d, largo=3.2, ancho=1.1, trazo=0.14):
    """Rombo blanco hueco, el de los carriles reservados."""
    d = d / np.hypot(*d)
    n = np.array([-d[1], d[0]])
    v = [p + d * largo / 2, p + n * ancho / 2, p - d * largo / 2, p - n * ancho / 2]
    return [quad(a, b, trazo) for a, b in zip(v, v[1:] + v[:1])]


def main():
    _, tipo = S._cargar()
    masc = np.zeros(tipo.shape, np.uint8)
    guias, blancas, resumen = [], [], []
    for nombre, (clave, desde, sentido) in RUTAS.items():
        q = ruta(clave, desde)
        q = ndimage.gaussian_filter1d(parte(q, 1.0), 3, axis=0, mode="nearest")
        a, b = S.ab(q[:, 0], q[:, 1])
        q = q[(a < 1170) & (np.abs(b) < 515)]
        if sentido < 0:
            q = q[::-1]                                    # en el sentido de la marcha
        n = normales(q)
        d = bordillo_izquierdo(q, n)
        dentro, fuera = q + n * (d + 0.3)[:, None], q + n * (d - ANCHO)[:, None]
        for i in range(len(q) - 1):
            cv2.fillConvexPoly(masc, np.round(S.pix(np.array([dentro[i], dentro[i + 1], fuera[i + 1], fuera[i]])) * 16).astype(np.int32), 1, cv2.LINE_8, 4)
        guias.append(fuera)
        firme = S.es(fuera[:, 0], fuera[:, 1], "calzada")
        for corre in (0.0, 0.22):                          # doble raya blanca
            r = fuera - n * corre
            blancas += [quad(r[i], r[i + 1], 0.10) for i in range(len(r) - 1) if firme[i] and firme[i + 1]]
        centro = q + n * (d - ANCHO / 2)[:, None]
        marcas = {"bici": 0, "rombo": 0}
        for k, s in enumerate(np.arange(12.0, len(q) - 12, PASO / 2)):
            i = int(s)
            c, dv = centro[i], q[min(i + 2, len(q) - 1)] - q[max(i - 2, 0)]
            if not S.es(*(c[None] + np.array([[0, 0], [1.8, 0], [-1.8, 0], [0, 1.8], [0, -1.8]])).T, "calzada").all():
                continue
            if k % 2 == 0:
                blancas += list(colocar(simbolo(1.5), c, dv))
                marcas["bici"] += 1
            else:
                blancas += rombo(c, dv)
                marcas["rombo"] += 1
        resumen.append(f"{nombre}: {len(q)} m, {marcas['bici']} bicicletas, {marcas['rombo']} rombos, {100 * (1 - firme.mean()):.0f} % sobre arcos u otro firme")
    masc &= (tipo == S.CALZADA).astype(np.uint8)
    np.savez_compressed(geo.RAIZ / "salida/suelo/_trabajo/bici.npz", carril=masc, blancas=np.array(blancas, float),
                        guias=np.vstack(guias), largos=np.array([len(g) for g in guias]))
    print("\n".join(resumen))
    print(f"carril: {masc.sum() * S.R ** 2:.0f} m2, {len(blancas)} piezas de pintura")
    ver = np.full((*masc.shape, 3), 200, np.uint8)
    ver[tipo == S.CALZADA] = (120, 120, 120)
    ver[masc > 0] = (70, 140, 60)
    for c in blancas:
        cv2.fillConvexPoly(ver, np.round(S.pix(np.asarray(c)) * 16).astype(np.int32), (255, 255, 255), cv2.LINE_AA, 4)
    i, j = (int(v) for v in S.pix(np.array([[300.0, 180.0]]))[0][::-1])
    cv2.imwrite(str(geo.RAIZ / "renders/carril_bici.png"), cv2.resize(ver[i - 260:i + 260, j - 260:j + 260], None, fx=2, fy=2, interpolation=cv2.INTER_AREA))
    (geo.RAIZ / "salida/suelo/_trabajo/bici.txt").write_text(json.dumps(resumen, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()
