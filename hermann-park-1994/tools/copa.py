"""Medida de COPA: dónde hay arbolado en las aéreas y dónde lo hay en el juego, a 1 m por píxel.

    python -X utf8 tools/copa.py aerea                       clasifica las copas de 1983 y 1995 -> datos/revision/copa_aerea.npz
    python -X utf8 tools/copa.py ver x0 x1 y0 y1 salida.png [px/m=3]   1983 | 1983 con lo clasificado | copas del juego encima

La clasificación aprende de los recuadros MUESTRAS, mirados a mano sobre las dos ortofotos (copa, césped, firme y cubierta, agua).
Manda la de 17/02/1983 (lo más cercano a 1981); la de 23/01/1995 solo confirma lo dudoso. Las dos son de invierno: la copa caduca
sale gris y rugosa, la perenne roja oscura o casi negra.
La copa del juego es el disco de cada árbol con el radio de su modelo por su escala (su tamaño real), no las hojas sueltas.
"""
import json
import sys
from pathlib import Path

import cv2
import numpy as np

R = Path(__file__).resolve().parents[1]
B, REV = R / 'datos/base', R / 'datos/revision'
# caja común de las rejillas de 1 m: la de datos/suelo/tipos.npz
X0, X1, Y0, Y1 = -500, 1010, -1660, 420
W, H = X1 - X0, Y1 - Y0

# recuadros (x0, x1, y0, y1) mirados a mano: 0 césped o tierra, 1 copa, 2 firme o cubierta, 3 agua
MUESTRAS = {
    1: [(-150, -67, -1333, -1267), (-160, -83, -1400, -1350), (360, 393, -950, -927), (425, 448, -1167, -1133), (-447, -350, -140, -107),
        (-447, -410, -250, -200), (-283, -233, -33, -7), (270, 367, -333, -290), (257, 310, -450, -400), (463, 500, -437, -410), (150, 190, -385, -355),
        (-130, -60, -250, -180), (60, 110, -390, -350)],
    0: [(257, 297, -1033, -907), (310, 350, -1183, -1100), (-232, -205, -1365, -1342), (-393, -373, -173, -150), (410, 440, -395, -270),
        (560, 600, -700, -660), (330, 370, -1280, -1250), (175, 215, -170, -140), (380, 420, -1060, -1030)],
    2: [(-298, -205, -1232, -1202), (-241, -218, -1325, -1303), (-188, -170, -68, -38), (285, 330, -540, -490), (760, 800, -340, -320),
        (-420, -390, -1100, -1060), (130, 170, 130, 170), (-250, -200, -1100, -1050)],
    3: [(-6, 6, -270, -140), (760, 790, -905, -890), (600, 612, -1300, -1260)],
}


def orto(nombre):
    a = cv2.imread(str(B / f'{nombre}.png'))
    return a[600 - Y1:600 - Y0, X0 + 1068:X1 + 1068].astype(np.float32)


def rasgos(a):
    luz = a.mean(2)
    g = lambda q, s: cv2.GaussianBlur(q, (0, 0), s)
    ndvi = (a[..., 2] - a[..., 1]) / (a[..., 2] + a[..., 1] + 1)
    azul = (a[..., 2] - a[..., 0]) / (a[..., 2] + a[..., 0] + 1)
    des = lambda s: np.sqrt(np.maximum(g(luz ** 2, s) - g(luz, s) ** 2, 0))
    capas = [g(a[..., 0], 1), g(a[..., 1], 1), g(a[..., 2], 1), g(a[..., 2], 4), g(ndvi, 1), g(ndvi, 5), g(azul, 2), g(luz, 1) - g(luz, 12), g(luz, 3) - g(luz, 30), des(1.5), des(3), des(8), g(luz, 6)]
    return np.stack(capas, -1).astype(np.float32)


def aerea():
    # un gaussiano por clase (media y covarianza de sus muestras); sklearn no arranca con la máquina cargada
    prob = {}
    for n in ('orto_1983', 'orto_1995'):
        F = rasgos(orto(n))
        mu, iC, ld = [], [], []
        for clase, cajas in MUESTRAS.items():
            q = np.vstack([F[Y1 - d:Y1 - c, a - X0:b - X0].reshape(-1, F.shape[2]) for a, b, c, d in cajas]).astype(np.float64)
            C = np.cov(q.T) + np.eye(q.shape[1]) * 2e-3 * np.diag(np.cov(q.T))
            mu.append(q.mean(0).astype(np.float32))
            iC.append(np.linalg.cholesky(np.linalg.inv(C)).astype(np.float32))
            ld.append(float(np.linalg.slogdet(C)[1]))
        k = list(MUESTRAS).index(1)
        sal = np.empty((H, W), np.float32)
        for i in range(0, H, 200):
            x = F[i:i + 200].reshape(-1, F.shape[2])
            ll = np.stack([-.5 * ((((x - m) @ L) ** 2).sum(1) + d) for m, L, d in zip(mu, iC, ld)]) / 3          # / 3: menos tajante
            ll -= ll.max(0)
            e = np.exp(ll)
            sal[i:i + 200] = (e[k] / e.sum(0)).reshape(-1, W)
        prob[n] = sal
        print(n, flush=True)
    a, b = prob['orto_1983'], prob['orto_1995']
    m = ((a > .55) | ((a > .3) & (b > .6))).astype(np.uint8)
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3)))
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3)))
    np.savez_compressed(REV / 'copa_aerea.npz', copa=m, p83=(a * 255).astype(np.uint8), p95=(b * 255).astype(np.uint8))
    print('copa en la caja: %.1f ha' % (m.sum() / 1e4))


def radios():
    return {k: v['radio'] for k, v in json.loads((R / 'salida/arboles/_trabajo/meta.json').read_text(encoding='utf-8')).items()}


def juego(inst=None):
    """Máscara de copa del juego: un disco por árbol, de su radio real."""
    if inst is None:
        inst = json.loads((R / 'salida/arboles/instancias.json').read_text(encoding='utf-8'))['instancias']
    rad = radios()
    m = np.zeros((H, W), np.uint8)
    for n, lista in inst.items():
        for q in lista:
            r = rad.get(n, 1.0) * q[4] * .95
            cv2.circle(m, (int((q[0] - X0) * 16 - 8), int((Y1 - q[1]) * 16 - 8)), int(r * 16), 1, -1, cv2.LINE_8, 4)
    return m


def ver(x0, x1, y0, y1, sal, e=3.0):
    from vista import c
    a = c(x0, x1, y0, y1, e)
    corta = lambda q: cv2.resize(q[Y1 - int(y1):Y1 - int(y0), int(x0) - X0:int(x1) - X0], (a.shape[1], a.shape[0]), interpolation=cv2.INTER_NEAREST)
    d = a.copy()
    for im, m in ((d, np.load(REV / 'copa_aerea.npz')['copa']),):
        cv2.drawContours(im, cv2.findContours(corta(m), cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)[0], -1, (0, 255, 255), 1)
    j = a.copy()
    inst = json.loads((R / 'salida/arboles/instancias.json').read_text(encoding='utf-8'))['instancias']
    rad = radios()
    for n, lista in inst.items():
        for q in lista:
            if x0 - 8 < q[0] < x1 + 8 and y0 - 8 < q[1] < y1 + 8:
                cv2.circle(j, (int((q[0] - x0) * e), int((y1 - q[1]) * e)), max(1, int(rad.get(n, 1) * q[4] * .95 * e)), (0, 255, 0), 1, cv2.LINE_AA)
    cv2.imwrite(sal, np.hstack([np.pad(i, ((0, 0), (0, 6), (0, 0))) for i in (a, d, j)]))


if __name__ == '__main__':
    sys.path.insert(0, str(R / 'tools'))
    if sys.argv[1] == 'aerea':
        aerea()
    else:
        ver(*map(float, sys.argv[2:6]), sys.argv[6], float(sys.argv[7]) if len(sys.argv) > 7 else 3.0)
