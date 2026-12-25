"""Hornea las sondas de la zona (Cycles) y las escribe en web/datos/luz. Antes, cielo.py.

    python hornear.py [zona.json]            -> retoma donde se quedó (los bloques hechos están en _trabajo/<zona>/)
    python hornear.py [zona.json] --todo     -> borra lo horneado y empieza
    python hornear.py [zona.json] --componer -> solo rehace los ficheros con los bloques ya horneados
"""
import math
import json
import subprocess
import sys
from pathlib import Path

import numpy as np

from comun import AQUI, escribir_luz, guardar_rejilla, zona

LUM = np.array([0.2126, 0.7152, 0.0722], np.float32)

BLENDER = "D:/dev/blender/blender-4.2.3-windows-x64/blender.exe"


def blender(ruta_zona, modo, z):
    registro = z["trabajo"] / f"{modo}.log"
    with open(registro, "w", encoding="utf-8") as f:
        r = subprocess.run([BLENDER, "-b", "-t", str(z.get("hilos", 6)), "--python-exit-code", "1", "-P", str(AQUI / "blender_luz.py"), "--", str(ruta_zona), modo],
                           stdin=subprocess.DEVNULL, stdout=f, stderr=f, creationflags=subprocess.BELOW_NORMAL_PRIORITY_CLASS)
    malas = []
    for x in registro.read_text(encoding="utf-8", errors="replace").splitlines():
        if x.startswith("LUZ"):
            print(x)
        elif any(p in x for p in ("Error", "ERROR", "Warning", "WARN", "Traceback")):
            malas.append(x)
    if malas:
        print(f"{len(malas)} líneas con error o aviso en {registro}:", *sorted(set(malas))[:8], sep="\n  ")
    if r.returncode:
        sys.exit(f"Blender salió con {r.returncode}; registro en {registro}")


def rellenar(E, ok):
    """Las sondas dentro de paredes o del suelo toman la media de sus vecinas al aire. E: (nz, ny, nx, ...)."""
    E, ok = E.copy(), ok.copy()
    E[~ok] = 0
    while not ok.all():
        suma, n = np.zeros_like(E), np.zeros(ok.shape, np.float32)
        for eje in range(3):
            for s in (1, -1):
                corte = [slice(None)] * 3
                corte[eje] = slice(0, 1) if s == 1 else slice(-1, None)
                v, o = np.roll(E, s, eje), np.roll(ok, s, eje)
                o[tuple(corte)] = False
                suma[o] += v[o]
                n += o
        nuevas = ~ok & (n > 0)
        if not nuevas.any():
            break
        E[nuevas] = suma[nuevas] / n[nuevas][:, None, None]
        ok |= nuevas
    return E


def ajustar(E):
    """E(n) = a + b·n a partir de las seis caras (+x, -x, +y, -y, +z, -z); b no pasa de a para que no haya negativos."""
    a = E.mean(-2)                                                              # (..., canal)
    b = np.stack([(E[..., 2 * i, :] - E[..., 2 * i + 1, :]) / 2 for i in range(3)], -1)     # (..., canal, eje)
    largo = np.linalg.norm(b, axis=-1)
    b *= np.minimum(1, a / np.maximum(largo, 1e-9))[..., None]
    return np.concatenate([a[..., None], b], -1)


def componer(z):
    rejillas = []
    for r in z["rejillas"]:
        n = [int(math.floor((r["hasta"][i] - r["desde"][i]) / r["paso"][i] + 1e-6)) + 1 for i in range(3)]
        ok = np.load(z["trabajo"] / f"{r['nombre']}_validas.npy")
        E = np.zeros((len(ok), 6, 3), np.float32)
        hechas = np.zeros(len(ok), bool)
        for f in sorted(z["trabajo"].glob(f"{r['nombre']}_[0-9][0-9].npz")):
            d = np.load(f)
            E[d["idx"]] = (d["directo"] + d["indirecto"]) * math.pi
            hechas[d["idx"]] = True
        if (hechas != ok).any():
            sys.exit(f"faltan {int((ok & ~hechas).sum())} sondas de {r['nombre']}")
        ok &= (E @ LUM).max(1) > 0.006                    # huecos cerrados (bajo las escalinatas): negras, y mancharían lo de fuera
        np.save(z["trabajo"] / f"{r['nombre']}_aire.npy", ok)
        forma = (n[2], n[1], n[0])
        E = rellenar(E.reshape(*forma, 6, 3), ok.reshape(forma))
        ab = ajustar(E)
        g = {"nombre": r["nombre"], "origen": r["desde"], "paso": r["paso"], "n": n, "f": f"luz/{r['nombre']}.bin"}
        guardar_rejilla(z, g, ab)
        rejillas.append(g)
        print(f"{r['nombre']}: {n}, {int(ok.sum())} al aire de {len(ok)}, "
              f"{(z['datos'] / g['f']).stat().st_size / 1e6:.2f} MB, E arriba mediana {np.round(np.median(E[..., 4, :].reshape(-1, 3), axis=0), 2)}")
    (z["trabajo"] / "rejillas.json").write_text(json.dumps(rejillas), encoding="utf-8")
    escribir_luz(z, rejillas)


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    ruta = Path(args[0]).resolve() if args else AQUI / "zona.json"
    z = zona(ruta)
    if "--todo" in sys.argv:
        for f in [*z["trabajo"].glob("*.npz"), *z["trabajo"].glob("*_validas.npy")]:
            f.unlink()
    if "--componer" not in sys.argv:
        blender(ruta, "sondas", z)
    componer(z)
