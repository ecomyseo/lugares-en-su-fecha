"""Los 89 edificios de objetos.json con pieza «fondo» (sin foto de cerca): huella oficial, cubierta del láser y fachada sobria según año, plantas y uso."""
import json
import zlib

import numpy as np

from lib import AQUI, BLANCO, Malla, P, geo, limpia, lin  # va antes que shapely: añade su ruta

from shapely.geometry import Point, Polygon
from shapely.strtree import STRtree

R = geo.RAIZ
PINTURAS = [lin(*c) for c in ((236, 228, 206), (232, 232, 224), (214, 200, 170), (220, 190, 150), (206, 214, 204), (196, 204, 212),
                              (228, 208, 192), (242, 238, 226), (190, 176, 150), (224, 216, 188))]
LADRILLOS = [lin(*c) for c in ((168, 96, 72), (146, 84, 66), (188, 140, 106), (126, 82, 68))]
TOLDOS = [lin(*c) for c in ((150, 40, 32), (40, 90, 66), (44, 56, 96), (176, 140, 80), (90, 34, 34))]
HIERRO = lin(46, 42, 38)
QUINCY = {"RE-40003", "RE-112168", "RE-139940", "RE-144024"}

with np.load(geo.BASE / "tejados.npz") as f:
    Z10 = f["z10"]
TERR = geo.terreno()


def zs(xy):
    xy = np.atleast_2d(xy)
    return TERR(xy[:, 0], xy[:, 1])


def cubierta(poli):
    """(altitud de la cubierta, casetones [(centro, eje, ancho, fondo, z)]) medidos en el láser de 2010, o (None, [])."""
    import cv2
    s, t = geo.a_calle(poli[:, 0], poli[:, 1])
    col, fil = (s + 85) * 10, (108 - t) * 10
    if col.min() < 0 or col.max() >= Z10.shape[1] or fil.min() < 0 or fil.max() >= Z10.shape[0]:
        return None, []
    c0, f0 = int(col.min()), int(fil.min())
    w, h = int(col.max()) - c0 + 2, int(fil.max()) - f0 + 2
    m = np.zeros((h, w), np.uint8)
    cv2.fillPoly(m, [np.column_stack([col - c0, fil - f0]).astype(np.int32)], 1)
    m = cv2.erode(m, np.ones((9, 9), np.uint8))
    a = Z10[f0:f0 + h, c0:c0 + w]
    h, w = a.shape
    m = m[:h, :w]
    v = a[m > 0]
    if len(v) < 50:
        return None, []
    z = float(np.percentile(v, 55))
    alto = ((a > z + 1.8) & (m > 0)).astype(np.uint8)
    alto = cv2.morphologyEx(alto, cv2.MORPH_OPEN, np.ones((7, 7), np.uint8))
    n, lab = cv2.connectedComponents(alto)
    cas = []
    for k in range(1, n):
        ys, xs = np.where(lab == k)
        if len(xs) < 600:
            continue
        (cx, cy), (aw, ah), ang = cv2.minAreaRect(np.column_stack([xs, ys]).astype(np.float32))
        an = np.radians(ang)
        pts = [(cx, cy), (cx + np.cos(an), cy + np.sin(an))]
        q = []
        for px, py in pts:
            q.append(np.array(geo.de_calle((px + c0) / 10 - 85, 108 - (py + f0) / 10), float))
        eje = q[1] - q[0]
        eje /= np.linalg.norm(eje)
        relleno = len(xs) / max(aw * ah, 1)
        if relleno < .55:                                     # forma irregular: se encoge
            aw, ah = aw * relleno ** .5, ah * relleno ** .5
        cas.append((q[0], eje, max(aw / 10 - .2, 1.), max(ah / 10 - .2, 1.), float(np.percentile(a[ys, xs], 60))))
    return z, sorted(cas, key=lambda c: -c[2] * c[3])[:4]


def pared(M, mat, A, B, z0, z1, filas, col, hondo=.18, uoff=0.0):
    """Muro de A a B (fuera a la derecha) con huecos hundidos. `filas` = [(v0, v1, [(u0, u1, uvcaja)])], ordenadas y sin solaparse."""
    d = B - A
    L = float(np.hypot(*d))
    if L < .05:
        return
    d /= L
    n = np.array([d[1], -d[0]])

    def p(u, z, o=0.):
        return P(A + d * u + n * o, z)

    def muro(u0, u1, a, b):
        if u1 - u0 < .01 or b - a < .01:
            return
        e = 2.4
        M.quad(mat, p(u0, a), p(u1, a), p(u1, b), p(u0, b), (((u0 + uoff) / e, -a / e), ((u1 + uoff) / e, -a / e), ((u1 + uoff) / e, -b / e), ((u0 + uoff) / e, -b / e)),
               cols=[col * (.62 if z - z0 < 1.7 else 1.0) for z in (a, a, b, b)])

    z = z0
    for v0, v1, hs in filas:
        v0, v1 = max(v0, z), min(v1, z1)
        if v1 - v0 < .3 or not hs:
            continue
        muro(0, L, z, v0)
        u = 0.
        for u0, u1, caja in hs:
            muro(u, u0, v0, v1)
            u = u1
            cu0, cv0, cu1, cv1 = caja                      # caja en la imagen: izquierda, arriba, derecha, abajo
            o = -hondo
            if hondo > 0:
                s = col * .72
                M.quad("fondo_muro", p(u0, v0), p(u1, v0), p(u1, v0, o), p(u0, v0, o), col=col * 1.05)        # alféizar
                M.quad("fondo_muro", p(u0, v1, o), p(u1, v1, o), p(u1, v1), p(u0, v1), col=s * .7)            # dintel
                M.quad("fondo_muro", p(u0, v0), p(u0, v0, o), p(u0, v1, o), p(u0, v1), col=s)
                M.quad("fondo_muro", p(u1, v0, o), p(u1, v0), p(u1, v1), p(u1, v1, o), col=s)
            else:
                o = .03
            M.quad("fondo_huecos", p(u0, v0, o), p(u1, v0, o), p(u1, v1, o), p(u0, v1, o), ((cu0, cv1), (cu1, cv1), (cu1, cv0), (cu0, cv0)))
        muro(u, L, v0, v1)
        z = v1
    muro(0, L, z, z1)


def moldura(M, A, B, z, pasos, col, mat="fondo_muro"):
    """Cornisa: escalones (alto, vuelo) apilados desde z."""
    d = B - A
    L = float(np.hypot(*d))
    d /= L
    n = np.array([d[1], -d[0]])
    for alto, v in pasos:
        a0, b0 = A - d * min(v, .3), B + d * min(v, .3)
        a1, b1 = a0 + n * v, b0 + n * v
        M.quad(mat, P(a1, z), P(b1, z), P(b1, z + alto), P(a1, z + alto), col=col)
        M.quad(mat, P(a0, z), P(b0, z), P(b1, z), P(a1, z), col=col * .6)
        M.quad(mat, P(a1, z + alto), P(b1, z + alto), P(b0, z + alto), P(a0, z + alto), col=col)
        M.quad(mat, P(a0, z), P(a1, z), P(a1, z + alto), P(a0, z + alto), col=col * .8)
        M.quad(mat, P(b1, z), P(b0, z), P(b0, z + alto), P(b1, z + alto), col=col * .8)
        z += alto
    return z


def caja_ventana(k):
    i, j = k % 8, (k // 8) % 2
    return (i / 8 + .002, j / 4 + .002, (i + 1) / 8 - .002, (j + 1) / 4 - .002)


def caja_bajo(i, fila):
    return (i / 4 + .002, fila / 4 + .002, (i + 1) / 4 - .002, (fila + 1) / 4 - .002)


def ventanas(L, ancho, paso, margen=.5):
    n = int((L - 2 * margen + paso - ancho) / paso)
    if n < 1:
        return []
    real = (L - 2 * margen) / n
    return [(margen + real * (i + .5) - ancho / 2, margen + real * (i + .5) + ancho / 2) for i in range(n)]


class Edificio:
    def __init__(self, o, calle_libre):
        self.o = o
        self.h = zlib.crc32(o["id"].encode())
        self.r = np.random.default_rng(self.h)
        poli = limpia(np.array(o["poligono"], float), .35)
        self.poli = poli
        z, self.cas = cubierta(poli)
        suelo = zs(np.concatenate([a + (b - a) * np.linspace(0, 1, 40)[:, None] for a, b in zip(poli, np.roll(poli, -1, 0))]))
        self.zmin, self.zsuelo = float(suelo.min()), float(np.median(suelo))
        if z is None or z < self.zsuelo + 3:
            z = self.zsuelo + max(o.get("alto_m") or 7, 3.5)
        self.top = z
        ano = o.get("ano") or 1915
        uso = " ".join(o.get("uso") or [])
        s, t = o.get("s", 0), o.get("t", 0)
        self.chinatown = 395 < s < 700 and t > 12
        self.comercial = any(k in uso for k in ("Commercial", "Retail", "Office")) or self.chinatown
        ladr = (self.h % 10 < (4 if self.chinatown or "Office" in uso else 2))
        self.mat = "fondo_ladrillo" if ladr else "fondo_muro"
        self.col = LADRILLOS[self.h % 4] if ladr else PINTURAS[self.h % len(PINTURAS)]
        self.mirador = (not ladr) and ano < 1945 and ("Residential" in uso) and self.h % 3 != 0
        self.escalera = ano < 1945 and ("Residential" in uso) and (self.chinatown or self.h % 4 == 0)
        self.ano = ano
        # aristas y cuáles dan a la calle
        self.ar = []
        for i in range(len(poli)):
            A, B = poli[i], poli[(i + 1) % len(poli)]
            d = B - A
            L = float(np.hypot(*d))
            if L < .2:
                continue
            n = np.array([d[1], -d[0]]) / L
            libre = L > 2.5 and all(calle_libre(A + d * f + n * k) for f in (.3, .7) for k in (2.0, 4.5))
            self.ar.append((A, B, L, n, libre))
        self.aire = [L > 3 and calle_libre(A + (B - A) * .5 + n * 1.2) for A, B, L, n, _ in self.ar]
        calle = [float(zs(A + (B - A) * .5 + n)[0]) for A, B, L, n, c in self.ar if c]
        self.base = float(np.median(calle)) if calle else self.zsuelo
        alto = max(self.top - self.base, 3.2)
        pl = o.get("plantas") or []
        nf = int(float(pl[-1])) if pl else 0
        if nf < 1 or not 2.7 <= alto / nf <= 4.6:
            nf = max(1, int(round(alto / 3.4)))
        self.nf, self.fh = nf, alto / nf

    def malla(self, nivel):
        M = Malla()
        col, mat = self.col, self.mat
        zb = self.zmin - 1.5
        peto = self.top + .8
        crema = col if mat == "fondo_muro" else PINTURAS[0]
        for k, (A, B, L, n, calle) in enumerate(self.ar):
            d = (B - A) / L
            # la fachada a Quincy de estas cuatro la hace stockton_grant/quincy.py
            if self.o["id"] in QUINCY and L > 2.5 and float(geo.a_calle(*(A + n))[0]) - float(geo.a_calle(*A)[0]) > .9:
                continue
            if nivel == 2:
                u = max(1, round(L / 3.2)) / 4
                est = "fondo_res"
                if calle or L > 6:
                    M.quad(est, P(A, zb), P(B, zb), P(B, peto), P(A, peto), ((0, -(zb - self.base) / (4 * self.fh)), (u, -(zb - self.base) / (4 * self.fh)),
                           (u, -(peto - self.base) / (4 * self.fh)), (0, -(peto - self.base) / (4 * self.fh))), col)
                else:
                    M.quad(mat, P(A, zb), P(B, zb), P(B, peto), P(A, peto), col=col)
                continue
            if not calle:
                filas = []
                if self.aire[k]:                            # patio o callejón: ventanas corrientes, sin adornos
                    for j in range(self.nf):
                        hs = [(u0, u1, caja_ventana(self.h + j * 3 + i)) for i, (u0, u1) in enumerate(ventanas(L, .95, 2.9, .7))]
                        v0 = self.base + j * self.fh + .9
                        if v0 > float(zs(A + d * (L / 2) + n * .8)[0]) + .5:
                            filas.append((v0, v0 + 1.5, hs))
                elif L > 4:                                 # medianera que asoma: pocas ventanas y pequeñas
                    for j in range(self.nf):
                        hs = [(u0, u1, caja_ventana(self.h + j * 3 + i)) for i, (u0, u1) in enumerate(ventanas(L, .8, 3.8, 1.0)) if (i + k) % 3]
                        v0 = self.base + j * self.fh + 1.0
                        fuera = A + d * (L / 2) + n * .8
                        if v0 > float(zs(fuera)[0]) + .5:
                            filas.append((v0, v0 + 1.3, hs))
                pared(M, "fondo_muro", A, B, zb, peto, filas, col * .92, .12 if nivel == 0 else 0)
                continue
            # ---- fachada a la calle
            zg1 = self.base + self.fh
            filas = []
            miradores = []
            if self.mirador and L > 5.5 and self.nf > 1:
                nm = max(1, int(L / 5.2))
                miradores = [L / nm * (i + .5) for i in range(nm)]
            for j in range(1, self.nf):
                v0 = self.base + j * self.fh + .75
                alto = min(1.85, self.fh - 1.15)
                if miradores:
                    hs, prev = [], .15
                    for uc in miradores + [L + 1.45]:
                        hueco = (uc - 1.45) - prev
                        if hueco > 1.5:
                            c = prev + hueco / 2
                            hs.append((c - .48, c + .48, caja_ventana(int(self.r.integers(16)))))
                        prev = uc + 1.45
                else:
                    ancho = 1.15 if self.ano < 1950 else 1.9
                    hs = [(u0, u1, caja_ventana(int(self.r.integers(16)))) for u0, u1 in ventanas(L, ancho, 2.3 if ancho < 1.5 else 2.7)]
                filas.append((v0, v0 + alto, hs))
            # bajo: tramos de unos 4 m que siguen la cuesta
            nt = max(1, int(L / 4.0))
            for i in range(nt):
                a, b = A + d * (L * i / nt), A + d * (L * (i + 1) / nt)
                w = L / nt
                zg = float(zs((a + b) / 2 + n * .5)[0])
                hs = []
                if zg + 2.3 < zg1 - .1 and w > 2.0:
                    if self.comercial:
                        hs = [(zg + .1, min(zg + 3.3, zg1 - .45), [(.3, w - .3, caja_bajo(int(self.r.integers(4)), 2))])]
                    else:
                        que = int((self.h >> (i % 8)) + i) % 4
                        ancho = [1.7, 1.7, min(2.8, w - .6), 1.6][que]
                        v0 = zg + (.35 if que < 2 else .02 if que == 2 else .9)
                        hs = [(v0, min(v0 + 2.6, zg1 - .3), [((w - ancho) / 2, (w + ancho) / 2, caja_bajo(que, 3))])]
                pared(M, mat, a, b, zb, zg1, hs, col * (.86 if mat == "fondo_muro" else 1), .28 if nivel == 0 else 0, L * i / nt)
                if nivel == 0 and hs and self.comercial and self.r.random() < .55:
                    z1 = hs[0][1] + .1
                    c = TOLDOS[int(self.r.integers(len(TOLDOS)))]
                    p0, p1 = a + d * .25, b - d * .25
                    q0, q1 = p0 + n * 1.1, p1 + n * 1.1
                    M.quad("fondo_muro", P(q0, z1 - .65), P(q1, z1 - .65), P(p1, z1), P(p0, z1), col=c)
                    M.quad("fondo_muro", P(p0, z1), P(p1, z1), P(q1, z1 - .65), P(q0, z1 - .65), col=c * .4)
                    M.quad("fondo_muro", P(q0, z1 - .9), P(q1, z1 - .9), P(q1, z1 - .65), P(q0, z1 - .65), col=c * .85)
                    for p_, q_ in ((p0, q0), (q1, p1)):
                        M.tri("fondo_muro", P(p_, z1 - .65), P(q_, z1 - .65), P(p_ if p_ is p0 else q_, z1), col=c * .7)
            if self.nf > 1:
                pared(M, mat, A, B, zg1, peto, filas, col, .18 if nivel == 0 else 0)
            else:
                pared(M, mat, A, B, zg1, peto, [], col)
            if nivel == 0 and self.nf > 1:
                moldura(M, A, B, zg1 - .25, [(.14, .10), (.16, .22)], crema * 1.04)
            # miradores
            if miradores:
                m0, m1 = zg1 + .05, self.top - .35
                for uc in miradores:
                    pts = [A + d * (uc - 1.4), A + d * (uc - .85) + n * .75, A + d * (uc + .85) + n * .75, A + d * (uc + 1.4)]
                    for q in range(3):
                        a, b = pts[q], pts[q + 1]
                        w = float(np.hypot(*(b - a)))
                        av = 1.25 if q == 1 else .55
                        fm = []
                        for j in range(1, self.nf):
                            v0 = self.base + j * self.fh + .75
                            v1 = v0 + min(1.85, self.fh - 1.15)
                            if v0 > m0 and v1 < m1:
                                fm.append((v0, v1, [((w - av) / 2, (w + av) / 2, caja_ventana(int(self.r.integers(16))))]))
                        pared(M, "fondo_muro", a, b, m0, m1, fm, col * 1.06, .08 if nivel == 0 else 0)
                        if nivel == 0:
                            moldura(M, a, b, m1 - .3, [(.3, .14)], crema)
                    M.quad("fondo_muro", P(pts[0], m0), P(pts[1], m0 - .0), P(pts[2], m0), P(pts[3], m0), col=col * .5)
                    M.quad("fondo_muro", P(pts[3], m1), P(pts[2], m1), P(pts[1], m1), P(pts[0], m1), col=col * .8)
            # cornisa
            z = self.top - .35
            if nivel == 0:
                v = .55 if self.ano < 1940 else .2
                moldura(M, A, B, z, [(.2, v * .3), (.16, v * .65), (.14, v)], crema * 1.05)
                for i in range(int(L / .9)):                 # canecillos
                    if self.ano < 1930 and L < 30:
                        c = A + d * (.45 + i * .9) + n * (v * .25)
                        M.caja("fondo_muro", c, d, .16, v * .5, z + .08, z + .36, crema * .95)
            else:
                moldura(M, A, B, z, [(.5, .35)], crema * 1.05)
            # escalera de incendios
            if self.escalera and nivel == 0 and self.nf > 2 and 5 < L and calle:
                uc = min(L - 2.0, L * .5 + 1.3)
                for j in range(1, self.nf):
                    z = self.base + j * self.fh + .55
                    c = A + d * uc + n * .9
                    M.caja("fondo_muro", c, d, 3.0, .95, z - .07, z, HIERRO, suelo=True)
                    q = [c - d * 1.5 - n * .47, c - d * 1.5 + n * .47, c + d * 1.5 + n * .47, c + d * 1.5 - n * .47]
                    for i in range(3):
                        a, b = q[i], q[i + 1]
                        w = float(np.hypot(*(b - a)))
                        uv = ((0, 0), (w, 0), (w, -1), (0, -1))
                        M.quad("fondo_reja", P(a, z), P(b, z), P(b, z + .95), P(a, z + .95), uv, BLANCO)
                        M.quad("fondo_reja", P(b, z), P(a, z), P(a, z + .95), P(b, z + .95), uv, BLANCO)
                    if j > 1:
                        s = 1 if j % 2 else -1
                        M.palo("fondo_muro", P(c - d * (1.1 * s) + n * .2, z - self.fh), P(c + d * (1.1 * s) + n * .2, z), .09, HIERRO)
                        M.palo("fondo_muro", P(c - d * (1.1 * s) - n * .2, z - self.fh), P(c + d * (1.1 * s) - n * .2, z), .09, HIERRO)
        # cubierta, casetones, chimeneas
        M.techo("fondo_muro", self.poli, self.top, lin(104, 100, 96) if self.h % 3 else lin(130, 116, 100))
        for c, eje, aw, ah, z in self.cas:
            M.caja("fondo_muro", c, eje, aw, ah, self.top - .2, max(z, self.top + 1.8), col * .9)
        if nivel == 0:
            dentro = Polygon(self.poli).buffer(-1.0)
            x0, y0, x1, y1 = Polygon(self.poli).bounds
            puestos = 0
            for _ in range(40):
                c = np.array([self.r.uniform(x0, x1), self.r.uniform(y0, y1)])
                if puestos < 3 and not dentro.is_empty and dentro.contains(Point(c)):
                    if puestos == 0:
                        M.caja("fondo_ladrillo", c, (1, 0), .7, .5, self.top, self.top + 1.4, LADRILLOS[1])
                    elif puestos == 1:
                        M.caja("fondo_muro", c, (1, 0), 1.6, 1.2, self.top, self.top + .25, lin(190, 196, 200))     # claraboya
                    else:
                        M.palo("fondo_muro", P(c, self.top), P(c, self.top + 1.3), .25, lin(120, 120, 118))         # respiradero
                    puestos += 1
        return M


def construye():
    d = json.loads((R / "datos/objetos.json").read_text(encoding="utf-8"))
    L = d if isinstance(d, list) else d.get("objetos", d)
    polis = []
    for p, g in geo.capa("edificios"):
        for a in geo.anillos(g):
            q = Polygon(a[0]).buffer(0)
            if q.area > 8:
                polis.append(q)
    arbol = STRtree(polis)

    def libre(xy):
        return len(arbol.query(Point(xy), predicate="intersects")) == 0

    for o in L:
        if o.get("pieza") == "fondo" and o.get("tipo") == "edificio" and o.get("en_1980") == "si":
            e = Edificio(o, libre)
            yield f"fondo_{o['id']}", [e.malla(0), e.malla(1), e.malla(2)], o["id"]
