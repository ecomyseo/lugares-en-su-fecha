"""python -X utf8 tools/lidar.py <2010|2023> [--contar] : puntos láser del USGS (dominio público) de la franja del plano -> datos/base/lidar_<año>.npz

Baja solo los nodos EPT que tocan la franja. Guarda x, y, z en metros locales (z real sobre el nivel del mar), clase, intensidad y número de retorno.
2010 (ARRA Golden Gate) es el vuelo más cercano a 1981; 2023 tiene más puntos y sirve para afinar los bordes de lo que no ha cambiado.
"""
import io
import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import laspy
import numpy as np
import requests
from pyproj import Transformer

sys.path.insert(0, str(Path(__file__).parent))
import geo

CONJUNTO = {"2010": "ARRA-CA_GoldenGate_2010", "2023": "CA_SanFrancisco_1_B23"}
S0, S1, T0, T1 = -100, 780, -120, 124                                                     # franja en el sistema de calle, con margen
DL = Path("D:/dev/san-francisco-1980_dl/lidar")
ses = requests.Session()
ses.headers["User-Agent"] = "map-research/1.0"


def pide(url, intentos=4):
    for k in range(intentos):
        try:
            r = ses.get(url, timeout=60)
            if r.status_code == 200:
                return r.content
            if r.status_code == 404:
                return None
        except requests.RequestException as e:
            print("  reintento", type(e).__name__, flush=True)
        time.sleep(1.5 * (k + 1))
    raise SystemExit("no responde: " + url)


def main():
    ano = sys.argv[1]
    raiz = f"https://s3-us-west-2.amazonaws.com/usgs-lidar-public/{CONJUNTO[ano]}/"
    ept = json.loads(pide(raiz + "ept.json"))
    b = ept["bounds"]
    print(CONJUNTO[ano], "| puntos totales", ept["points"], "| srs", ept["srs"].get("horizontal"), "| campos", [d["name"] for d in ept["schema"]], flush=True)
    a3857 = Transformer.from_crs("EPSG:26910", "EPSG:3857", always_xy=True)
    ss, tt = np.array([S0, S1, S1, S0]), np.array([T0, T0, T1, T1])
    x, y = geo.de_calle(ss, tt)
    X, Y = a3857.transform(x + geo.OX, y + geo.OY)
    caja = (X.min(), Y.min(), X.max(), Y.max())
    lado = b[3] - b[0]

    def toca(k):
        d, i, j, _ = map(int, k.split("-"))
        l = lado / 2 ** d
        return b[0] + i * l < caja[2] and b[0] + (i + 1) * l > caja[0] and b[1] + j * l < caja[3] and b[1] + (j + 1) * l > caja[1]

    nodos, cola = {}, ["0-0-0-0"]
    while cola:
        k = cola.pop()
        h = json.loads(pide(raiz + f"ept-hierarchy/{k}.json"))
        for n, c in h.items():
            if not toca(n):
                continue
            if c == -1:
                cola.append(n)
            elif c > 0:
                nodos[n] = c
    print(len(nodos), "nodos;", sum(nodos.values()), "puntos en ellos", flush=True)
    if "--contar" in sys.argv:
        return
    sal = DL / ano
    sal.mkdir(parents=True, exist_ok=True)
    pesos = []

    def baja(k):
        f = sal / f"{k}.laz"
        if not f.exists():
            d = pide(raiz + f"ept-data/{k}.laz")
            f.write_bytes(d)
        pesos.append(f.stat().st_size)
        return f

    with ThreadPoolExecutor(8) as ex:
        fs = list(ex.map(baja, nodos))
    print("bajado", round(sum(pesos) / 1e6, 1), "MB", flush=True)
    alocal = Transformer.from_crs("EPSG:3857", "EPSG:26910", always_xy=True)
    out = []
    for f in fs:
        l = laspy.read(io.BytesIO(f.read_bytes()))
        x, y = alocal.transform(np.asarray(l.x), np.asarray(l.y))
        x, y = x - geo.OX, y - geo.OY
        s, t = geo.a_calle(x, y)
        m = (s > S0) & (s < S1) & (t > T0) & (t < T1)
        if m.any():
            out.append(np.column_stack([x[m], y[m], np.asarray(l.z)[m], np.asarray(l.classification)[m], np.asarray(l.intensity)[m], np.asarray(l.return_number)[m], np.asarray(l.number_of_returns)[m]]))
    p = np.vstack(out)
    np.savez_compressed(geo.BASE / f"lidar_{ano}.npz", xyz=p[:, :3].astype(np.float32), clase=p[:, 3].astype(np.uint8), intensidad=p[:, 4].astype(np.uint16), retorno=p[:, 5].astype(np.uint8), retornos=p[:, 6].astype(np.uint8))
    print(len(p), "puntos en la franja;", round(len(p) / ((S1 - S0) * (T1 - T0)), 1), "por m2; clases", {int(k): int(v) for k, v in zip(*np.unique(p[:, 3], return_counts=True))},
          "; z", round(float(p[:, 2].min()), 1), round(float(p[:, 2].max()), 1))


if __name__ == "__main__":
    main()
