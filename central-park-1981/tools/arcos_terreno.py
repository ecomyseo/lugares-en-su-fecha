"""Trozo de terreno alrededor de cada arco (con el paso abierto como lo pide arcos.json) para los renders de comprobación."""
import json
import sys

import numpy as np

sys.path.insert(0, "D:/dev/central-park-1981/tools")
import geo

T = geo.Terreno()
SAL = geo.RAIZ / "salida" / "arcos" / "terreno"
SAL.mkdir(parents=True, exist_ok=True)
for a in json.loads((geo.RAIZ / "datos" / "arcos.json").read_text(encoding="utf-8"))["arcos"]:
    u, v = np.array(a["u"]), np.array(a["v"])
    q = np.arange(-40, 40.01, 0.5)
    X, Y = np.meshgrid(a["x"] + q, a["y"] + q)
    Z = T(X.ravel(), Y.ravel()).reshape(X.shape)
    s = (X - a["x"]) * u[0] + (Y - a["y"]) * u[1]
    t = (X - a["x"]) * v[0] + (Y - a["y"]) * v[1]
    za, zc = a["cota_abajo"], a["cota_arriba"]
    medio, W = a["luz"] / 2, a["ancho"] / 2
    d = a.get("desfase_tablero", 0)
    if a["nombre"] == "Balcony":
        Z = np.where((np.abs(s) < medio + 0.6 + 0.3 * np.clip(np.abs(t) - W, 0, None)) & (np.abs(t) < W + 24), np.minimum(Z, za - 0.9), Z)
    if a["nombre"] not in ("Gapstow", "Oak", "Balcony"):
        # el paso y su salida, que se abre poco a poco
        fuera = np.clip(np.abs(t) - W, 0, None)
        lado = np.clip(np.abs(s) - (medio + 0.35 + 0.25 * fuera), 0, None)
        piso = za + lado * 0.9 + np.clip(fuera - 9, 0, None) * 0.25
        Z = np.where(np.abs(t) < W + 16, np.minimum(Z, piso), Z)
    bajo = (np.abs(s - d) < a["largo"] / 2) & (np.abs(t) < W + 0.3)
    Z = np.where(bajo, np.minimum(Z, np.where(np.abs(s) < medio + 0.6, za - 0.02 if a["nombre"] not in ("Gapstow", "Oak", "Balcony") else za - 0.9, zc - 0.45)), Z)
    np.save(SAL / f"{a['nombre']}.npy", (Z - za).astype(np.float32))
print("terrenos hechos")
