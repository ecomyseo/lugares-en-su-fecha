"""Comprueba las sondas: valores en puntos conocidos, mapas por alturas y las vistas de Cycles frente a las mismas calculadas con las sondas.

    python verificar.py [zona.json] [--sin-render]
"""
import math
import sys
from pathlib import Path

import cv2
import numpy as np

from comun import AQUI, leer, leer_rejilla, zona
from hornear import blender

LUM = np.array([0.2126, 0.7152, 0.0722], np.float32)


class Sondas:
    """Lee las sondas como el juego (motor/luz.glsl.js): se separa un cuarto de paso por la normal, manda la primera rejilla y se
    funde en sus dos últimos pasos."""

    def __init__(self, z):
        self.luz = leer(z["datos"] / "luz" / "luz.json")
        self.centro = np.array(z["centro"], np.float32)
        self.rejillas = [(r, leer_rejilla(z, r)) for r in self.luz["rejillas"]]

    def coef(self, P, N):
        P = np.asarray(P, np.float32).reshape(-1, 3) - self.centro
        total, queda = np.zeros((len(P), 3, 4), np.float32), np.ones(len(P), np.float32)
        for k, (r, v) in enumerate(self.rejillas):
            n = np.array(r["n"])
            t = (P + N * 0.25 * min(r["paso"][0], r["paso"][2]) - r["origen"]) / r["paso"]
            dentro = np.minimum(np.minimum(t[:, :2], n[:2] - 1 - t[:, :2]).min(1), n[2] - 1 - t[:, 2])
            peso = queda * (np.clip(dentro / 2, 0, 1) if k < len(self.rejillas) - 1 else 1)
            m = peso > 0
            if m.any():
                q = np.clip(t[m], 0, n - 1.001)
                i, f = q.astype(int), q - q.astype(int)
                s = 0
                for dz in (0, 1):
                    for dy in (0, 1):
                        for dx in (0, 1):
                            w = np.abs(1 - dx - f[:, 0]) * np.abs(1 - dy - f[:, 1]) * np.abs(1 - dz - f[:, 2])
                            s = s + w[:, None, None] * v[i[:, 2] + dz, i[:, 1] + dy, i[:, 0] + dx]
                total[m] += peso[m][:, None, None] * s
            queda = queda - peso
        return total

    def E(self, P, N):
        N = np.asarray(N, np.float32).reshape(-1, 3) * np.ones((len(np.asarray(P).reshape(-1, 3)), 1), np.float32)
        ab = self.coef(P, N)
        return np.maximum(ab[..., 0] + np.einsum("ncx,nx->nc", ab[..., 1:], N), 0)


def agx(c, expo):
    """La curva AgX de three.js, para mirar las imágenes como se verán en el juego."""
    a_srgb = np.array([[1.6605, -0.5876, -0.0728], [-0.1246, 1.1329, -0.0083], [-0.0182, -0.1006, 1.1187]])
    a_2020 = np.array([[0.6274, 0.3293, 0.0433], [0.0691, 0.9195, 0.0113], [0.0164, 0.0880, 0.8956]])
    ent = np.array([[0.856627, 0.0951212, 0.0482516], [0.137319, 0.761242, 0.101439], [0.11189, 0.0767994, 0.811302]])
    sal = np.array([[1.1271, -0.11061, -0.016493], [-0.14133, 1.15782, -0.016493], [-0.14133, -0.11061, 1.25194]])
    x = np.maximum(c * expo, 0) @ a_2020.T @ ent.T
    x = np.clip((np.log2(np.maximum(x, 1e-10)) + 12.47393) / 16.5, 0, 1)
    x2, x4 = x * x, x ** 4
    x = 15.5 * x4 * x2 - 40.14 * x4 * x + 31.96 * x4 - 6.868 * x2 * x + 0.4298 * x2 + 0.1191 * x - 0.00232
    x = np.maximum(x @ sal.T, 0) ** 2.2 @ a_srgb.T
    x = np.clip(x, 0, 1)
    x = np.where(x <= 0.0031308, x * 12.92, 1.055 * x ** (1 / 2.4) - 0.055)
    return (x * 255).astype(np.uint8)


def letrero(im, t):
    cv2.putText(im, t, (8, 18), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 3)
    cv2.putText(im, t, (8, 18), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
    return im


def puntos(z, s):
    sol = s.luz["sol"]
    d, color = np.array(sol["dir"]), np.array(sol["color"])
    arriba = np.array([0, 0, 1.0])
    print(f"{'punto':28s} {'E sondas arriba (r g b)':26s} {'lum':>6s} {'% del cielo':>11s}  de lado N/S/E/O (lum)")
    cielo = float(np.array(leer(z["trabajo"] / "cielo.json")["cielo_horizontal"]) @ LUM)
    for nombre, (x, y, zz, _) in z["puntos"].items():
        P = [x, y, zz]
        e = s.E(P, arriba)[0]
        lados = [float(s.E(P, n)[0] @ LUM) for n in ((0, 1, 0), (0, -1, 0), (1, 0, 0), (-1, 0, 0))]
        print(f"{nombre:28s} {str(np.round(e, 3)):26s} {e @ LUM:6.3f} {100 * e @ LUM / cielo:10.0f}%  {np.round(lados, 2)}")
    print(f"sol horizontal (sin sombra): {color @ LUM * d[2]:.3f}; cielo abierto horizontal: {cielo:.3f}")


def revisar(z, s):
    for r, v in s.rejillas:
        a, b = v[..., 0], np.linalg.norm(v[..., 1:], axis=-1)
        ok = np.load(z["trabajo"] / f"{r['nombre']}_aire.npy").reshape(a.shape[:3])
        negras = (a @ LUM < 0.02) & ok
        arriba_libre = negras[r["n"][2] // 2:].sum()
        print(f"{r['nombre']}: negativos {int((a < 0).sum())}, E(n) mínima {float((a - b).min()):.4f}, NaN {int(np.isnan(v).sum())}, "
              f"a mín/med/máx {a.min():.3f}/{np.median(a):.3f}/{a.max():.3f}, al aire y casi negras {int(negras.sum())} "
              f"({int(arriba_libre)} en la mitad alta)")


def mapas(z, s):
    for r, v in s.rejillas:
        ok = np.load(z["trabajo"] / f"{r['nombre']}_aire.npy").reshape(v.shape[:3])
        alturas = [r["origen"][2] + z["centro"][2] + k * r["paso"][2] for k in range(r["n"][2])]
        filas = []
        for k in range(min(r["n"][2], 8)):
            E = v[k, ..., 0] + v[k, ..., 3]                     # irradiancia hacia arriba
            im = cv2.cvtColor(agx(E[::-1] * 0.45, 1.0), cv2.COLOR_RGB2BGR)
            im[~ok[k][::-1]] = (im[~ok[k][::-1]] * 0.6 + np.array([60, 0, 90])).astype(np.uint8)
            im = cv2.resize(im, (380, int(380 * im.shape[0] / im.shape[1])), interpolation=cv2.INTER_NEAREST)
            filas.append(letrero(im.copy(), f"{r['nombre']} z={alturas[k]:.1f} m (norte arriba)"))
        while len(filas) % 4:
            filas.append(np.zeros_like(filas[0]))
        cv2.imwrite(str(z["trabajo"] / f"mapa_{r['nombre']}.jpg"), np.vstack([np.hstack(filas[i:i + 4]) for i in range(0, len(filas), 4)]))


def vistas(z, s):
    d, color = np.array(s.luz["sol"]["dir"], np.float32), np.array(s.luz["sol"]["color"], np.float32)
    expo = s.luz["exposicion"]
    hoja = []
    for nombre in z["vistas"]:
        v, v_sol = (np.load(z["trabajo"] / f"v_{nombre}_{modo}.npz") for modo in ("todo", "sol"))
        todo, pos, nor, alb, prof = v["Image"], v["Position"], v["Normal"], v["DiffCol"], v["Depth"][..., 0]
        sol = v_sol["DiffDir"]                                    # solo el sol, con sus sombras
        m = (prof < 1e4) & (alb.sum(-1) > 0.12)                  # sin el agua, que apenas tiene color difuso
        E = s.E(pos[m], nor[m])
        mio = todo.copy()
        mio[m] = alb[m] * (E / math.pi + sol[m])
        ref, mia = (cv2.cvtColor(agx(x, expo), cv2.COLOR_RGB2BGR) for x in (todo, mio))
        a, b = todo[m] @ LUM, mio[m] @ LUM
        sombra = m.copy()
        sombra[m] = (sol[m] @ LUM) < 0.02
        r = (mio[sombra] @ LUM) / np.maximum(todo[sombra] @ LUM, 1e-4)
        dif = np.abs(ref.astype(int) - mia.astype(int)).mean(-1)
        print(f"vista {nombre}: media Cycles {a.mean():.3f}, sondas {b.mean():.3f} ({100 * (b.mean() / a.mean() - 1):+.0f}%); en sombra, "
              f"sondas/Cycles mediana {np.median(r):.2f} (p10 {np.percentile(r, 10):.2f}, p90 {np.percentile(r, 90):.2f}); "
              f"diferencia media en pantalla {dif[m].mean():.1f}/255")
        calor = cv2.applyColorMap(np.clip(dif * 4, 0, 255).astype(np.uint8), cv2.COLORMAP_INFERNO)
        hoja.append(np.hstack([letrero(ref, f"{nombre}: Cycles"), letrero(mia, "sondas + sol"), letrero(calor, "diferencia x4")]))
    cv2.imwrite(str(z["trabajo"] / "vistas.jpg"), np.vstack(hoja), [cv2.IMWRITE_JPEG_QUALITY, 92])


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    ruta = Path(args[0]).resolve() if args else AQUI / "zona.json"
    z = zona(ruta)
    s = Sondas(z)
    revisar(z, s)
    puntos(z, s)
    mapas(z, s)
    if "--sin-render" not in sys.argv:
        blender(ruta, "vistas", z)
    vistas(z, s)
