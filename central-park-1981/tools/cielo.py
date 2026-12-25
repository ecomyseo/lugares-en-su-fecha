"""Cielo fotográfico (HDRI CC0 de Poly Haven) girado para que su sol caiga donde estaba el del 24/10/1981 a las 15:15.

    python tools/cielo.py buscar            -> baja los «puresky» a 1K, mide la altura del sol y monta renders/cielos.jpg
    python tools/cielo.py preparar <id>     -> datos/unreal/cielo.hdr (8K, sin disco solar) y cielo.json; Unreal lo importa como cubo
"""
import json
import math
import os
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

os.environ["OPENCV_IO_ENABLE_OPENEXR"] = "1"
import cv2
import numpy as np
import requests

RAIZ = Path("D:/dev/central-park-1981")
SAL = Path("D:/dev/verrazano-1980_dl/hdri")
SAL.mkdir(parents=True, exist_ok=True)
GIRO = 0.5          # Unreal lee la foto como u = 0,5 + azimut/360 (TextureCompressorModule.cpp, LookupLongLat): el centro es el norte
S = requests.Session()
S.headers["User-Agent"] = "bridge-model/1.0"


def bajar(i, res):
    f = SAL / f"{i}_{res}.hdr"
    if not f.exists():
        d = S.get(f"https://api.polyhaven.com/files/{i}", timeout=60).json()
        b = S.get(d["hdri"][res]["hdr"]["url"], timeout=600).content
        f.write_bytes(b)
    return f


def leer(f):
    return cv2.imread(str(f), cv2.IMREAD_UNCHANGED)[..., ::-1].astype(np.float32)      # RGB lineal


def luz(a):
    return a @ np.array([0.2126, 0.7152, 0.0722], np.float32)


def sol(a):
    """(columna, fila, altura en grados) del centro del sol."""
    y = cv2.GaussianBlur(luz(a), (0, 0), a.shape[1] / 700)
    f, c = np.unravel_index(int(y[: a.shape[0] // 2].argmax()), y[: a.shape[0] // 2].shape)
    return int(c), int(f), 90 - (f + 0.5) / a.shape[0] * 180


def ver(a, expo):
    x = np.clip(a * expo, 0, None)
    x = x * (2.51 * x + 0.03) / (x * (2.43 * x + 0.59) + 0.14)
    return (np.clip(x, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8)


def buscar():
    todos = S.get("https://api.polyhaven.com/assets", params={"t": "hdris"}, timeout=60).json()
    ids = sorted(k for k, v in todos.items() if "puresky" in k)
    print(len(ids), "cielos")
    with ThreadPoolExecutor(6) as ex:
        list(ex.map(lambda i: bajar(i, "1k"), ids))
    filas = []
    for i in ids:
        a = leer(SAL / f"{i}_1k.hdr")
        c, f, alt = sol(a)
        pico = float(luz(a).max())
        cielo = float(np.median(luz(a[: a.shape[0] // 2])))
        filas.append((alt, i, pico / cielo))
    filas.sort()
    hoja = []
    for alt, i, r in filas:
        a = leer(SAL / f"{i}_1k.hdr")
        c, _, _ = sol(a)
        a = np.roll(a, a.shape[1] // 2 - c, 1)[: a.shape[0] // 2 + 10]
        v = ver(a, 0.35 / float(np.median(luz(a))))
        v = cv2.resize(v, (620, int(620 * v.shape[0] / v.shape[1])), interpolation=cv2.INTER_AREA)
        cv2.putText(v, f"{i.replace('_puresky', '')} alt {alt:.0f} pico {r:.0f}", (6, 16), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (255, 255, 0), 1)
        hoja.append(v)
        print(f"{alt:5.1f} grados  {i}  pico/cielo {r:.0f}")
    while len(hoja) % 3:
        hoja.append(np.zeros_like(hoja[0]))
    img = np.vstack([np.hstack(hoja[k:k + 3]) for k in range(0, len(hoja), 3)])
    cv2.imwrite(str(RAIZ / "renders" / "cielos.jpg"), img[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 85])
    print(img.shape)


def preparar(i, res="8k"):
    datos = json.loads((RAIZ / "datos" / "unreal" / "sol.json").read_text(encoding="utf-8"))
    a = leer(bajar(i, res))
    n = a.shape[1]
    c, f, alt = sol(a)
    # el disco lo pone la luz del juego: aquí queda solo su resplandor
    y = luz(a)
    x, w = np.meshgrid(np.arange(n), np.arange(a.shape[0]))
    lat, dlon = np.radians(90 - (w + 0.5) / a.shape[0] * 180), np.radians((x - c) / n * 360)
    ang = np.degrees(np.arccos(np.clip(np.sin(lat) * math.sin(math.radians(alt))
                                       + np.cos(lat) * math.cos(math.radians(alt)) * np.cos(dlon), -1, 1)))
    anillo = float(np.median(y[(ang > 2.2) & (ang < 3.0)]))
    tope = anillo * np.clip(2.6 - ang / 2.2, 1.0, 2.6)
    cerca = ang < 6
    esc = np.where(cerca & (y > tope), tope / np.maximum(y, 1e-6), 1.0)
    a = a * esc[..., None].astype(np.float32)
    # el sol de la foto sube a la altura real estirando un poco la franja baja del cielo
    alto = a.shape[0]
    elev = 90 - (np.arange(alto) + 0.5) / alto * 180
    origen = np.where(elev <= 0, elev, np.where(elev <= datos["altura"], elev * alt / datos["altura"],
                                                alt + (elev - datos["altura"]) * (90 - alt) / (90 - datos["altura"])))
    filas = ((90 - origen) / 180 * alto - 0.5).astype(np.float32)
    a = cv2.remap(a, np.tile(np.arange(n, dtype=np.float32), (alto, 1)), np.tile(filas[:, None], (1, n)), cv2.INTER_LINEAR,
                  borderMode=cv2.BORDER_REPLICATE)
    # sol en la columna que Unreal lee como el azimut del juego (GIRO); luminancia normalizada
    a = np.roll(a, int(round((datos["azimut_cuadricula"] / 360 + GIRO) % 1 * n)) - c, 1)
    media = float(np.median(luz(a[: a.shape[0] // 2])))
    a /= media
    horizonte = a[int(a.shape[0] * 0.487): int(a.shape[0] * 0.497)].reshape(-1, 3).mean(0)
    cenit = a[: a.shape[0] // 8].reshape(-1, 3).mean(0)
    media_cielo = (a[: a.shape[0] // 2] * np.sin(np.radians(90 - (np.arange(a.shape[0] // 2) + 0.5) / a.shape[0] * 180))[:, None, None]).mean((0, 1))
    # por debajo del horizonte: bruma con el color del horizonte, para que no asome el suelo de la foto
    mitad = a.shape[0] // 2
    borde = cv2.GaussianBlur(np.tile(a[mitad - 6: mitad - 2].mean(0, keepdims=True), (3, 1, 1)), (0, 0), n / 120)[1]
    a[mitad:] = borde[None]
    cv2.imwrite(str(RAIZ / "datos" / "unreal" / "cielo.hdr"), a[..., ::-1].astype(np.float32))
    info = {"id": i, "fuente": f"https://polyhaven.com/a/{i}", "licencia": "CC0", "altura_sol_foto": alt, "altura_sol_juego": datos["altura"],
            "horizonte": [float(v) for v in horizonte], "cenit": [float(v) for v in cenit], "media": [float(v) for v in media_cielo]}
    (RAIZ / "datos" / "unreal" / "cielo.json").write_text(json.dumps(info, indent=1), encoding="utf-8")
    cv2.imwrite(str(RAIZ / "renders" / "cielo.jpg"), cv2.resize(ver(a, 0.45), (1600, 800), interpolation=cv2.INTER_AREA)[..., ::-1])
    print(json.dumps(info, indent=1))


if __name__ == "__main__":
    buscar() if sys.argv[1] == "buscar" else preparar(*sys.argv[2:])
