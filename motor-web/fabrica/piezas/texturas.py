"""PNG de las piezas -> bloques BC7/BC5/BC4 con todos sus niveles. Lo llama fabrica.mjs.

    python -X utf8 texturas.py trabajos.json

Cada trabajo: {"origen", "destino" (.raw: niveles seguidos, del 0 al último), "uso": color|normal|rugosidad|datos, "alfa", "reducir": 1|2|4..,
"rejilla": n (cobertura de alfa por casillas n x n)}. Escribe <trabajos>.hecho.json con formato, tamaños y PSNR del nivel 0, medido con el
descompresor de Pillow (no con el propio).
"""
import json
import sys
from pathlib import Path

import numpy as np
from numba import njit, prange, set_num_threads
from PIL import Image

set_num_threads(6)
Image.MAX_IMAGE_PIXELS = None
CORTE = 0.4                                   # el mismo recorte que usa Unreal
PESOS = np.array([0, 4, 9, 13, 17, 21, 26, 30, 34, 38, 43, 47, 51, 55, 60, 64], np.int64)


@njit(cache=True)
def poner(bloque, pos, valor, n):
    for i in range(n):
        if (valor >> i) & 1:
            bloque[(pos + i) >> 3] |= 1 << ((pos + i) & 7)
    return pos + n


@njit(cache=True)
def extremos(px, mascara, canales, e0, e1):
    """Eje principal de los píxeles de la máscara y sus dos puntas."""
    n = 0
    media = np.zeros(4)
    for i in range(16):
        if mascara[i]:
            n += 1
            for c in range(canales):
                media[c] += px[i, c]
    for c in range(canales):
        media[c] /= max(n, 1)
    cov = np.zeros((4, 4))
    for i in range(16):
        if mascara[i]:
            for a in range(canales):
                for b in range(canales):
                    cov[a, b] += (px[i, a] - media[a]) * (px[i, b] - media[b])
    v = np.zeros(4)
    mejor = 0
    for c in range(canales):
        if cov[c, c] > cov[mejor, mejor]:
            mejor = c
    for c in range(canales):
        v[c] = cov[mejor, c]
    for _ in range(8):
        w = np.zeros(4)
        for a in range(canales):
            for b in range(canales):
                w[a] += cov[a, b] * v[b]
        norma = np.sqrt((w * w).sum())
        if norma < 1e-9:
            break
        v = w / norma
    lo, hi = 1e9, -1e9
    for i in range(16):
        if mascara[i]:
            t = 0.0
            for c in range(canales):
                t += (px[i, c] - media[c]) * v[c]
            lo, hi = min(lo, t), max(hi, t)
    if lo > hi:
        lo, hi = 0.0, 0.0
    for c in range(4):
        e0[c] = min(255.0, max(0.0, media[c] + v[c] * lo))
        e1[c] = min(255.0, max(0.0, media[c] + v[c] * hi))


@njit(cache=True)
def refinar(px, mascara, idx, pesos, canales, e0, e1):
    """Mínimos cuadrados de los extremos con los índices fijos."""
    aa = ab = bb = 0.0
    xa = np.zeros(4)
    xb = np.zeros(4)
    for i in range(16):
        if mascara[i]:
            b = pesos[idx[i]] / 64.0
            a = 1.0 - b
            aa += a * a
            ab += a * b
            bb += b * b
            for c in range(canales):
                xa[c] += a * px[i, c]
                xb[c] += b * px[i, c]
    det = aa * bb - ab * ab
    if det < 1e-6:
        return
    for c in range(canales):
        e0[c] = min(255.0, max(0.0, (xa[c] * bb - xb[c] * ab) / det))
        e1[c] = min(255.0, max(0.0, (xb[c] * aa - xa[c] * ab) / det))


@njit(cache=True)
def cuantizar(e, bits, p):
    """El valor de `bits` bits cuya expansión (con bit p si p >= 0) queda más cerca de e."""
    total = bits + (1 if p >= 0 else 0)
    mejor, q = 1e9, 0
    guia = int(e * ((1 << total) - 1) / 255.0)
    if p >= 0:
        guia >>= 1
    for c in range(max(0, guia - 1), min((1 << bits), guia + 3)):
        v = c if p < 0 else (c << 1) | p
        x = ((v << (8 - total)) | (v >> (2 * total - 8))) if total < 8 else v
        if abs(x - e) < mejor:
            mejor, q = abs(x - e), c
    v = q if p < 0 else (q << 1) | p
    return q, (((v << (8 - total)) | (v >> (2 * total - 8))) if total < 8 else v)


@njit(cache=True)
def indices(px, mascara, a, b, pesos, canales, idx):
    pal = np.zeros((16, 4), np.int64)
    n = len(pesos)
    for k in range(n):
        for c in range(canales):
            pal[k, c] = ((64 - pesos[k]) * a[c] + pesos[k] * b[c] + 32) >> 6
    error = 0
    for i in range(16):
        if not mascara[i]:
            continue
        mejor = 1 << 30
        for k in range(n):
            d = 0
            for c in range(canales):
                t = pal[k, c] - int(px[i, c])
                d += t * t
            if d < mejor:
                mejor = d
                idx[i] = k
        error += mejor
    return error


@njit(cache=True)
def modo6(px, sal):
    """Un subconjunto, RGBA 7777 + bit p por extremo, índices de 4 bits."""
    todo = np.ones(16, np.bool_)
    e0, e1 = np.zeros(4), np.zeros(4)
    extremos(px, todo, 4, e0, e1)
    idx = np.zeros(16, np.int64)
    mejor = 1 << 30
    q = np.zeros((2, 4), np.int64)
    bq = np.zeros((2, 4), np.int64)
    bidx = np.zeros(16, np.int64)
    bp0 = bp1 = 0
    a = np.zeros(4, np.int64)
    b = np.zeros(4, np.int64)
    for vuelta in range(3):
        for p0 in range(2):
            for p1 in range(2):
                for c in range(4):
                    q[0, c], a[c] = cuantizar(e0[c], 7, p0)
                    q[1, c], b[c] = cuantizar(e1[c], 7, p1)
                err = indices(px, todo, a, b, PESOS, 4, idx)
                if err < mejor:
                    mejor, bp0, bp1 = err, p0, p1
                    bq[:] = q
                    bidx[:] = idx
        if mejor == 0:
            break
        refinar(px, todo, bidx, PESOS, 4, e0, e1)
    if bidx[0] >= 8:                          # el índice del primer píxel va sin su bit alto
        for c in range(4):
            bq[0, c], bq[1, c] = bq[1, c], bq[0, c]
        bp0, bp1 = bp1, bp0
        for i in range(16):
            bidx[i] = 15 - bidx[i]
    sal[:] = 0
    pos = poner(sal, 0, 1 << 6, 7)
    for c in range(4):
        pos = poner(sal, pos, bq[0, c], 7)
        pos = poner(sal, pos, bq[1, c], 7)
    pos = poner(sal, pos, bp0, 1)
    pos = poner(sal, pos, bp1, 1)
    for i in range(16):
        pos = poner(sal, pos, bidx[i], 3 if i == 0 else 4)
    return mejor


P2 = np.array([0, 21, 43, 64], np.int64)


@njit(cache=True)
def modo5(px, sal):
    """Color 777 y alfa de 8 bits por separado, índices de 2 bits: recortes con borde duro."""
    todo = np.ones(16, np.bool_)
    ven = px[:, 3] >= 64                      # el color de lo que el recorte tira no cuenta
    if not ven.any():
        ven = todo
    e0, e1 = np.zeros(4), np.zeros(4)
    extremos(px, ven, 3, e0, e1)
    idx = np.zeros(16, np.int64)
    a = np.zeros(4, np.int64)
    b = np.zeros(4, np.int64)
    q = np.zeros((2, 3), np.int64)
    bq = np.zeros((2, 3), np.int64)
    bidx = np.zeros(16, np.int64)
    mejor = 1 << 30
    for vuelta in range(3):
        for c in range(3):
            q[0, c], a[c] = cuantizar(e0[c], 7, -1)
            q[1, c], b[c] = cuantizar(e1[c], 7, -1)
        err = indices(px, ven, a, b, P2, 3, idx)
        if err < mejor:
            mejor = err
            bq[:] = q
            bidx[:] = idx
        refinar(px, ven, bidx, P2, 3, e0, e1)
    alfa = np.zeros((16, 4))
    a0, a1 = 255, 0
    for i in range(16):
        alfa[i, 0] = px[i, 3]
        a0, a1 = min(a0, int(px[i, 3])), max(a1, int(px[i, 3]))
    aidx = np.zeros(16, np.int64)
    a[0], b[0] = a0, a1
    err_a = indices(alfa, todo, a, b, P2, 1, aidx)
    if bidx[0] >= 2:
        for c in range(3):
            bq[0, c], bq[1, c] = bq[1, c], bq[0, c]
        for i in range(16):
            bidx[i] = 3 - bidx[i]
    if aidx[0] >= 2:
        a0, a1 = a1, a0
        for i in range(16):
            aidx[i] = 3 - aidx[i]
    sal[:] = 0
    pos = poner(sal, 0, 1 << 5, 6)
    pos = poner(sal, pos, 0, 2)
    for c in range(3):
        pos = poner(sal, pos, bq[0, c], 7)
        pos = poner(sal, pos, bq[1, c], 7)
    pos = poner(sal, pos, a0, 8)
    pos = poner(sal, pos, a1, 8)
    for i in range(16):
        pos = poner(sal, pos, bidx[i], 1 if i == 0 else 2)
    for i in range(16):
        pos = poner(sal, pos, aidx[i], 1 if i == 0 else 2)
    return mejor + err_a


# particiones de dos subconjuntos de la norma (un bit por píxel) y píxel ancla del segundo
PART2 = np.array([
    0xCCCC, 0x8888, 0xEEEE, 0xECC8, 0xC880, 0xFEEC, 0xFEC8, 0xEC80, 0xC800, 0xFFEC, 0xFE80, 0xE800, 0xFFE8, 0xFF00, 0xFFF0, 0xF000,
    0xF710, 0x008E, 0x7100, 0x08CE, 0x008C, 0x7310, 0x3100, 0x8CCE, 0x088C, 0x3110, 0x6666, 0x366C, 0x17E8, 0x0FF0, 0x718E, 0x399C,
], np.int64)
ANCLA2 = np.array([15] * 17 + [2, 8, 2, 2, 8, 8, 15, 2, 8, 2, 2, 8, 8, 2, 2], np.int64)
PESOS3 = np.array([0, 9, 18, 27, 37, 46, 55, 64], np.int64)


@njit(cache=True)
def modo1(px, sal, tope):
    """Dos subconjuntos, RGB 666 + bit p compartido, índices de 3 bits: bloques opacos con dos colores distintos. Solo escribe si baja de `tope`."""
    masc = np.zeros(16, np.bool_)
    e0, e1 = np.zeros(4), np.zeros(4)
    # las cuatro particiones que menos dispersión dejan alrededor de las medias
    nota = np.zeros(32)
    for k in range(32):
        s = np.zeros((2, 3))
        s2 = np.zeros(2)
        n = np.zeros(2)
        for i in range(16):
            g = (PART2[k] >> i) & 1
            n[g] += 1
            for c in range(3):
                s[g, c] += px[i, c]
                s2[g] += px[i, c] * px[i, c]
        for g in range(2):
            nota[k] += s2[g] - (s[g] * s[g]).sum() / n[g]
    orden = np.argsort(nota)
    idx = np.zeros(16, np.int64)
    a = np.zeros(4, np.int64)
    b = np.zeros(4, np.int64)
    q = np.zeros((2, 3), np.int64)
    mejor = tope
    bk = -1
    bq = np.zeros((2, 2, 3), np.int64)
    bp = np.zeros(2, np.int64)
    bidx = np.zeros(16, np.int64)
    cq = np.zeros((2, 2, 3), np.int64)
    cp = np.zeros(2, np.int64)
    cidx = np.zeros(16, np.int64)
    for r in range(4):
        k = orden[r]
        total = 0
        for g in range(2):
            for i in range(16):
                masc[i] = ((PART2[k] >> i) & 1) == g
            extremos(px, masc, 3, e0, e1)
            err_g = 1 << 30
            for vuelta in range(3):
                for p in range(2):
                    for c in range(3):
                        q[0, c], a[c] = cuantizar(e0[c], 6, p)
                        q[1, c], b[c] = cuantizar(e1[c], 6, p)
                    err = indices(px, masc, a, b, PESOS3, 3, idx)
                    if err < err_g:
                        err_g, cp[g] = err, p
                        cq[g] = q
                        for i in range(16):
                            if masc[i]:
                                cidx[i] = idx[i]
                refinar(px, masc, cidx, PESOS3, 3, e0, e1)
            total += err_g
        if total < mejor:
            mejor, bk = total, k
            bq[:] = cq
            bp[:] = cp
            bidx[:] = cidx
    if bk < 0:
        return tope
    anclas = (0, ANCLA2[bk])
    for g in range(2):
        if bidx[anclas[g]] >= 4:
            for c in range(3):
                bq[g, 0, c], bq[g, 1, c] = bq[g, 1, c], bq[g, 0, c]
            for i in range(16):
                if ((PART2[bk] >> i) & 1) == g:
                    bidx[i] = 7 - bidx[i]
    sal[:] = 0
    pos = poner(sal, 0, 2, 2)
    pos = poner(sal, pos, bk, 6)
    for c in range(3):
        for g in range(2):
            pos = poner(sal, pos, bq[g, 0, c], 6)
            pos = poner(sal, pos, bq[g, 1, c], 6)
    pos = poner(sal, pos, bp[0], 1)
    pos = poner(sal, pos, bp[1], 1)
    for i in range(16):
        pos = poner(sal, pos, bidx[i], 2 if i == 0 or i == ANCLA2[bk] else 3)
    return mejor


@njit(parallel=True, cache=True)
def bc7(bloques, dos):
    sal = np.zeros((bloques.shape[0], 16), np.uint8)
    for n in prange(bloques.shape[0]):
        px = bloques[n].astype(np.float64)
        lo, hi = px[:, 3].min(), px[:, 3].max()
        if lo < 40 and hi > 100:              # borde de un recorte: color y alfa por separado
            modo5(px, sal[n])
            continue
        err = modo6(px, sal[n])
        opaco = True
        for i in range(16):
            if px[i, 3] < 255:
                opaco = False
        if err > 48:                          # menos de 16 x 3 ya pasa de 48 dB: no merece la pena mirar más
            if opaco:
                if dos:
                    modo1(px, sal[n], err)
            else:
                otro = np.zeros(16, np.uint8)
                if modo5(px, otro) < err:
                    sal[n] = otro
    return sal


@njit(parallel=True, cache=True)
def bc4(bloques):
    sal = np.zeros((bloques.shape[0], 8), np.uint8)
    for n in prange(bloques.shape[0]):
        v = bloques[n]
        lo, hi = int(v.min()), int(v.max())
        mejor = 1 << 30
        bits = 0
        ba, bb = hi, lo
        for da in range(-2, 3):
            for db in range(-2, 3):
                a = min(255, max(0, hi - da * max(1, (hi - lo) // 32)))
                b = min(255, max(0, lo + db * max(1, (hi - lo) // 32)))
                if a <= b:
                    continue
                err, m = 0, 0
                for i in range(16):
                    t = min(7, max(0, int((a - int(v[i])) * 7.0 / (a - b) + 0.5)))
                    r = ((7 - t) * a + t * b) // 7
                    d = r - int(v[i])
                    err += d * d
                    k = 0 if t == 0 else (1 if t == 7 else t + 1)
                    m |= k << (3 * i)
                if err < mejor:
                    mejor, bits, ba, bb = err, m, a, b
        if mejor == 1 << 30:
            ba, bb, bits = lo, lo, 0
        sal[n, 0], sal[n, 1] = ba, bb
        for i in range(6):
            sal[n, 2 + i] = (bits >> (8 * i)) & 255
    return sal


def a_bloques(img):
    """(alto, ancho, c) -> (n, 16, c); rellena con el borde hasta múltiplo de 4."""
    h, w, c = img.shape
    img = np.pad(img, ((0, (-h) % 4), (0, (-w) % 4), (0, 0)), mode="edge")
    h, w = img.shape[:2]
    return np.ascontiguousarray(img.reshape(h // 4, 4, w // 4, 4, c).swapaxes(1, 2).reshape(-1, 16, c))


def a_lineal(x):
    return np.where(x <= 0.04045, x / 12.92, ((x + 0.055) / 1.055) ** 2.4).astype(np.float32)


def a_srgb(x):
    return np.where(x <= 0.0031308, x * 12.92, 1.055 * np.maximum(x, 0) ** (1 / 2.4) - 0.055).astype(np.float32)


def mitad(x):
    h, w = x.shape[:2]
    if h > 1:
        x = (x[0:h - h % 2:2] + x[1:h:2]) * 0.5
    if w > 1:
        x = (x[:, 0:w - w % 2:2] + x[:, 1:w:2]) * 0.5
    return x


def sangrar(rgb, a):
    """El color de los píxeles opacos se extiende bajo los transparentes: sin halos al reducir ni al comprimir."""
    niveles = [(rgb * a[..., None], a.copy())]
    while max(niveles[-1][1].shape) > 1:
        niveles.append((mitad(niveles[-1][0]), mitad(niveles[-1][1])))
    lleno = niveles[-1][0] / np.maximum(niveles[-1][1], 1e-6)[..., None]
    for c, p in reversed(niveles[:-1]):
        ry, rx = c.shape[0] // lleno.shape[0], c.shape[1] // lleno.shape[1]
        lleno = np.repeat(np.repeat(lleno, ry, 0), rx, 1)
        # lados impares: la mitad perdió una fila o columna, se repite la última
        lleno = np.pad(lleno, ((0, c.shape[0] - lleno.shape[0]), (0, c.shape[1] - lleno.shape[1]), (0, 0)), mode="edge")
        propio = c / np.maximum(p, 1e-6)[..., None]
        k = np.minimum(p * 4, 1)[..., None]
        lleno = (propio * k + lleno * (1 - k)).astype(np.float32)
    return np.where((a < 0.03)[..., None], lleno, rgb)


def cobertura(a, objetivo):
    """Escala del alfa para que la fracción que pasa el recorte sea la del nivel 0."""
    if objetivo <= 0 or objetivo >= 1:
        return a
    q = np.quantile(a, 1 - objetivo)          # el alfa que hoy deja por encima justo esa fracción
    return np.clip(a * (CORTE / max(float(q), 1e-3)) * 1.004, 0, 1)


def psnr(a, b, mascara=None):
    d = (a.astype(np.float64) - b.astype(np.float64)) ** 2
    if mascara is not None:
        d = d[mascara]
    m = d.mean() if d.size else 0
    return round(float(10 * np.log10(255 * 255 / max(m, 1e-6))), 2)


def niveles_de(t):
    """Lista de niveles en uint8 (alto, ancho, c) ya en el espacio en que se guardan."""
    uso, alfa = t["uso"], t["alfa"]
    im = Image.open(t["origen"])
    modo = "RGBA" if alfa else ("L" if uso == "rugosidad" or im.mode in ("L", "I", "I;16") else "RGB")
    if im.mode in ("I", "I;16"):
        im = Image.fromarray((np.asarray(im, np.float32) / 257).astype(np.uint8))
    x = np.asarray(im.convert(modo), np.float32) / 255
    if x.ndim == 2:
        x = x[..., None]
    if uso == "color":
        x[..., :3] = a_lineal(x[..., :3])
    if alfa and uso == "color":
        x[..., :3] = sangrar(x[..., :3], x[..., 3])

    r = t.get("reducir", 1)
    n = t.get("rejilla", 1)
    h, w = x.shape[:2]
    casillas = [(j, i) for j in range(n) for i in range(n)]
    objetivo = {(j, i): float((x[j * h // n:(j + 1) * h // n, i * w // n:(i + 1) * w // n, 3] >= CORTE).mean()) for j, i in casillas} if alfa and uso == "color" else {}
    while r > 1 and min(x.shape[:2]) > 4:
        x = mitad(x)
        r //= 2
    cadena = []
    while True:
        y = x.copy()
        h, w = y.shape[:2]
        if objetivo and min(h, w) >= n * 2:
            for j, i in casillas:
                zona = y[j * h // n:(j + 1) * h // n, i * w // n:(i + 1) * w // n, 3]
                zona[...] = cobertura(zona, objetivo[j, i])
        elif objetivo:
            y[..., 3] = cobertura(y[..., 3], float(np.mean(list(objetivo.values()))))
        if uso == "normal":
            v = y[..., :3] * 2 - 1
            v /= np.maximum(np.linalg.norm(v, axis=2, keepdims=True), 1e-6)
            y = v * 0.5 + 0.5
        if uso == "color":
            y[..., :3] = a_srgb(y[..., :3])
        cadena.append(np.clip(y * 255 + 0.5, 0, 255).astype(np.uint8))
        if max(h, w) == 1:
            return cadena
        x = mitad(x)


def comprimir(img, uso):
    h, w, c = img.shape
    if uso == "normal":
        b = a_bloques(img[..., :2])
        return np.concatenate([bc4(b[..., 0]), bc4(b[..., 1])], axis=1), "bc5"
    if c == 1:
        return bc4(a_bloques(img)[..., 0]), "bc4"
    if c == 3:
        img = np.dstack([img, np.full((h, w), 255, np.uint8)])
    return bc7(a_bloques(img), True), "bc7"


def descomprimir(datos, fmt, w, h):
    pw, ph = (w + 3) // 4 * 4, (h + 3) // 4 * 4
    n, modo = {"bc7": (7, "RGBA"), "bc5": (5, "RGB"), "bc4": (4, "L")}[fmt]
    return np.asarray(Image.frombytes(modo, (pw, ph), datos, "bcn", n))[:h, :w]


def uno(t):
    cadena = niveles_de(t)
    trozos = []
    for img in cadena:
        bloques, fmt = comprimir(img, t["uso"])
        trozos.append(bloques.tobytes())
    Path(t["destino"]).write_bytes(b"".join(trozos))
    img = cadena[0]
    h, w = img.shape[:2]
    vuelta = descomprimir(trozos[0], fmt, w, h)
    if fmt == "bc7":
        ver = img[..., 3] >= CORTE * 255 if t["alfa"] and t["uso"] == "color" else None
        q = psnr(img[..., :3], vuelta[..., :3], ver)
    elif fmt == "bc5":
        q = psnr(img[..., :2], vuelta[..., :2])
    else:
        q = psnr(img[..., 0], vuelta)
    r = {"formato": fmt, "ancho": w, "alto": h, "tam": [len(x) for x in trozos], "psnr": q}
    if t["alfa"] and t["uso"] == "color":
        r["cobertura"] = [round(float((x[..., 3] >= CORTE * 255).mean()), 3) for x in cadena[:7]]
    return r


if __name__ == "__main__":
    trabajos = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    hecho = []
    for k, t in enumerate(trabajos):
        hecho.append(uno(t))
        print(f"{k + 1}/{len(trabajos)} {Path(t['origen']).name} {hecho[-1]['formato']} {hecho[-1]['ancho']}x{hecho[-1]['alto']} {hecho[-1]['psnr']} dB", flush=True)
    Path(sys.argv[1] + ".hecho.json").write_text(json.dumps(hecho), encoding="utf-8")
