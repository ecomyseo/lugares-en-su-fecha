"""Mapa de la zona para los materiales de Unreal -> datos/unreal/zona.png (1.536 px, 1 m por píxel, |x|,|y| <= 768 m).

R: densidad de hojas caídas. G: parte del cielo que se ve desde el suelo. B: altura de lo que hay alrededor (0-64 m). A: cota del suelo (0-64 m).
Con G, B y A los materiales oscurecen la luz ambiental junto a los edificios y bajo las copas, que es lo que asienta las cosas en el suelo.

    python tools/zona.py      (y renders/zona.jpg para mirarlo)
"""
import json
import math

import cv2
import numpy as np

import geo

N, L = 1536, 768.0
RAIZ = geo.RAIZ
DAT = RAIZ / "datos"
rng = np.random.default_rng(27)


def px(p):
    p = np.asarray(p, float)
    return np.stack([(p[..., 0] + L) * N / (2 * L), (L - p[..., 1]) * N / (2 * L)], -1)


def sombra_cielo(h, opaca):
    """Fracción de cielo visible (con peso del coseno) desde el suelo entre obstáculos de altura h sobre el terreno."""
    dirs, pasos = 16, (1, 2, 3, 4, 6, 8, 11, 15, 20, 27, 36, 48, 64)
    suma = np.zeros((N, N), np.float32)
    for k in range(dirs):
        a = 2 * math.pi * k / dirs
        tope = np.zeros((N, N), np.float32)
        for d in pasos:
            m = np.float32([[1, 0, -math.cos(a) * d], [0, 1, math.sin(a) * d]])
            corr = cv2.warpAffine(h, m, (N, N), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)
            np.maximum(tope, corr / d, out=tope)
        # del horizonte tapado hasta tan(altura)=tope: con peso del coseno queda cos² de esa altura
        suma += 1 / (1 + tope * tope)
    v = suma / dirs
    return 1 - (1 - v) * opaca


def main():
    suelo = geo.Terreno()
    xs = (np.arange(N) + 0.5) * 2 * L / N - L
    X, Y = np.meshgrid(xs, -xs)
    cota = np.asarray(suelo(X.ravel(), Y.ravel()), np.float32).reshape(N, N)
    cota = np.clip(cota, 0, 63.7)

    alto = np.zeros((N, N), np.float32)
    ed = json.loads((DAT / "edificios1980.json").read_text(encoding="utf-8"))
    ed = ed if isinstance(ed, list) else ed["edificios"]
    for e in sorted(ed, key=lambda e: e["alto"]):
        pts = np.round(px(e["puntos"])).astype(np.int32)
        cv2.fillPoly(alto, [pts], float(e["alto"]))
        for h in e.get("huecos") or []:
            cv2.fillPoly(alto, [np.round(px(h)).astype(np.int32)], 0.0)

    copas = np.zeros((N, N), np.float32)
    hojas = np.zeros((N, N), np.float32)
    ar = json.loads((DAT / "arboles1980.json").read_text(encoding="utf-8"))
    ar = [a for a in (ar if isinstance(ar, list) else ar["arboles"]) if not a.get("retirado")]
    for a in ar:
        c = px([a["x"], a["y"]])
        r = max(1.5, a["copa_m"] / 2)
        i0, i1 = int(max(0, c[1] - r * 3)), int(min(N, c[1] + r * 3 + 1))
        j0, j1 = int(max(0, c[0] - r * 3)), int(min(N, c[0] + r * 3 + 1))
        if i0 >= i1 or j0 >= j1:
            continue
        yy, xx = np.mgrid[i0:i1, j0:j1].astype(np.float32)
        # el viento del noroeste arrastra las hojas hacia el sureste
        d = np.hypot(xx + 0.5 - c[0], yy + 0.5 - c[1])
        dv = np.hypot(xx + 0.5 - c[0] - r * 0.5, yy + 0.5 - c[1] - r * 0.5)
        cupula = np.where(d < r, a["alto_m"] * (0.72 + 0.28 * np.sqrt(np.clip(1 - (d / r) ** 2, 0, 1))), 0)
        copas[i0:i1, j0:j1] = np.maximum(copas[i0:i1, j0:j1], cupula)
        perenne = "Pinus" in a["especie"] or "Picea" in a["especie"]
        hojas[i0:i1, j0:j1] += np.exp(-(dv / (r * 1.15)) ** 2) * (0.1 if perenne else rng.uniform(0.35, 0.85))
    hojas = np.where(alto > 0, 0, hojas)
    hojas = np.clip(1 - np.exp(-1.25 * hojas), 0, 1)

    cielo = sombra_cielo(alto, 1.0) * sombra_cielo(copas, 0.55)
    cielo = np.where(alto > 0, cv2.dilate(np.where(alto > 0, 0, cielo).astype(np.float32), np.ones((5, 5), np.uint8)), cielo)
    cielo = cv2.GaussianBlur(cielo.astype(np.float32), (0, 0), 0.8)
    alrededor = cv2.dilate(np.maximum(alto, copas), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (17, 17)))
    alrededor = cv2.GaussianBlur(alrededor, (0, 0), 3)

    r, g, b, a = hojas, cielo, np.clip(alrededor / 64, 0, 1), cota / 64
    out = (np.dstack([b, g, r, a]) * 255 + 0.5).astype(np.uint8)          # OpenCV: BGRA
    cv2.imwrite(str(DAT / "unreal" / "zona.png"), out)
    ver = np.hstack([cv2.resize((c * 255).astype(np.uint8), (640, 640), interpolation=cv2.INTER_AREA) for c in (r, g, b, a)])
    cv2.imwrite(str(RAIZ / "renders" / "zona.jpg"), ver)
    print(f"zona: hojas {r.mean():.2f}, cielo visible {g[alto <= 0].mean():.2f} (mín {g.min():.2f}), alrededor {alrededor.max():.0f} m, "
          f"cota {cota.min():.1f}-{cota.max():.1f} m, árboles {len(ar)}, edificios {len(ed)}")


if __name__ == "__main__":
    main()
