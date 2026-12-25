"""Escultura de la pieza «parque»: campos de distancia (uniones suaves de conos redondeados y elipsoides),
malla por «surface nets» y reducción con Blender. Deja salida/parque/_escultura/*.npz (V0, F0, V1, F1, V2, F2).

    nice -n 15 python -X utf8 esculpir.py [nombres...]

Ejes de cada figura de la fuente: +x hacia fuera desde el eje de la fuente, y lateral, z altura sobre el fondo del pilón.
"""
import math
import subprocess
import sys
from pathlib import Path

import numpy as np

AQUI = Path(__file__).parent
OUT = AQUI / "_escultura"
BLENDER = "D:/dev/blender/blender-4.2.3-windows-x64/blender.exe"


def V(*a):
    return np.array(a, float)


def nz(v):
    return v / (np.linalg.norm(v) + 1e-12)


# ------------------------------------------------------------ primitivas: (caja mínima, máxima, función)

def cono(a, b, ra, rb, aplasta=None):
    a, b = V(*a), V(*b)
    r = max(ra, rb)

    def f(P):
        ba = b - a
        t = np.clip(((P - a) @ ba) / max(ba @ ba, 1e-12), 0, 1)
        return np.linalg.norm(P - a - t[..., None] * ba, axis=-1) - (ra + (rb - ra) * t)
    return np.minimum(a, b) - r, np.maximum(a, b) + r, f


def elip(c, r, ejes=None):
    c, r = V(*c), V(*r)
    E = np.eye(3) if ejes is None else np.array([nz(np.asarray(e, float)) for e in ejes])

    def f(P):
        q = (P - c) @ E.T
        k0 = np.linalg.norm(q / r, axis=-1)
        k1 = np.linalg.norm(q / (r * r), axis=-1)
        return k0 * (k0 - 1) / np.maximum(k1, 1e-9)
    m = r.max()
    return c - m, c + m, f


class Campo:
    def __init__(self, lo, hi, paso):
        self.paso = paso
        self.lo = V(*lo)
        n = np.ceil((V(*hi) - self.lo) / paso).astype(int) + 1
        self.ejes = [self.lo[i] + paso * np.arange(n[i]) for i in range(3)]
        self.D = np.full(n, 1.0, np.float32)

    def _trozo(self, mn, mx):
        i0 = np.maximum(((mn - self.lo) / self.paso).astype(int) - 1, 0)
        i1 = np.minimum(((mx - self.lo) / self.paso).astype(int) + 3, self.D.shape)
        if (i1 <= i0).any():
            return None, None
        s = tuple(slice(a, b) for a, b in zip(i0, i1))
        P = np.stack(np.meshgrid(*[self.ejes[k][s[k]] for k in range(3)], indexing="ij"), -1)
        return s, P

    def une(self, prim, k=.02):
        mn, mx, f = prim
        s, P = self._trozo(mn - k * 2, mx + k * 2)
        if s is None:
            return
        d, a = f(P), self.D[s]
        h = np.clip(.5 + .5 * (a - d) / max(k, 1e-6), 0, 1)
        self.D[s] = a + (d - a) * h - k * h * (1 - h)

    def quita(self, prim, k=.008):
        mn, mx, f = prim
        s, P = self._trozo(mn - k * 2, mx + k * 2)
        if s is None:
            return
        d, a = -f(P), self.D[s]
        h = np.clip(.5 - .5 * (a - d) / max(k, 1e-6), 0, 1)
        self.D[s] = a + (d - a) * h + k * h * (1 - h)

    def malla(self):
        """Surface nets: un vértice por celda cortada, un cuadrado por arista con cambio de signo."""
        D = self.D
        ins = D < 0
        n = np.array(D.shape)
        c = np.zeros(n - 1, np.int16)
        for dx in (0, 1):
            for dy in (0, 1):
                for dz in (0, 1):
                    c += ins[dx:n[0] - 1 + dx, dy:n[1] - 1 + dy, dz:n[2] - 1 + dz]
        cel = np.argwhere((c > 0) & (c < 8))
        ind = -np.ones(n - 1, np.int64)
        ind[tuple(cel.T)] = np.arange(len(cel))
        suma, cnt = np.zeros((len(cel), 3)), np.zeros(len(cel))
        esq = [(dx, dy, dz) for dx in (0, 1) for dy in (0, 1) for dz in (0, 1)]
        for a in esq:
            for e in range(3):
                if a[e]:
                    continue
                b = list(a)
                b[e] = 1
                va = D[tuple((cel + a).T)]
                vb = D[tuple((cel + b).T)]
                m = (va < 0) != (vb < 0)
                t = va[m] / (va[m] - vb[m])
                p = np.array(a, float)[None].repeat(m.sum(), 0)
                p[:, e] = t
                suma[m] += p
                cnt[m] += 1
        Vx = self.lo + (cel + suma / cnt[:, None]) * self.paso
        F = []
        for e in range(3):
            u, w = (e + 1) % 3, (e + 2) % 3
            s0 = [slice(None)] * 3
            s1 = [slice(None)] * 3
            s0[e], s1[e] = slice(0, -1), slice(1, None)
            s0[u] = s1[u] = slice(1, -1)
            s0[w] = s1[w] = slice(1, -1)
            a, b = ins[tuple(s0)], ins[tuple(s1)]
            q = np.argwhere(a != b)
            fuera = a[tuple(q.T)]                      # dentro en el origen: la cara mira hacia +e
            q[:, u] += 1
            q[:, w] += 1
            du, dw = np.eye(3, dtype=int)[u], np.eye(3, dtype=int)[w]
            Q = np.stack([ind[tuple((q - du - dw).T)], ind[tuple((q - dw).T)], ind[tuple(q.T)], ind[tuple((q - du).T)]], 1)
            Q[~fuera] = Q[~fuera][:, ::-1]
            F.append(Q)
        Q = np.concatenate(F)
        return Vx, np.concatenate([Q[:, [0, 1, 2]], Q[:, [0, 2, 3]]])


def rizos(c, centro, radios, ejes, n, r, semilla, cara=None):
    """Mechones: rizos pequeños en C repartidos por el cuero cabelludo (no en la cara)."""
    az = np.random.default_rng(semilla)
    E = np.array([nz(np.asarray(e, float)) for e in ejes])
    for i in range(n):
        y = 1 - 2 * (i + .5) / n
        rr, t = math.sqrt(max(0, 1 - y * y)), i * 2.39996
        d = V(rr * math.cos(t), rr * math.sin(t), y)          # (delante, lado, arriba)
        if d[2] < -.45 or (d[0] > .38 and d[2] < .55) or (d[0] > -.1 and d[2] < -.2):
            continue
        p = centro + (d * V(*radios)) @ E
        nn = nz((d / V(*radios)) @ E)
        t1 = nz(np.cross(nn, az.normal(size=3)))
        t2 = np.cross(nn, t1)
        ant = p
        for j in range(1, 5):
            a = j * 1.25
            q = p + t1 * r * 1.6 * math.sin(a) + t2 * r * 1.6 * (1 - math.cos(a)) + nn * r * (.45 * j / 4)
            c.une(cono(ant, q, r * (1 - .14 * j), r * (.86 - .14 * j)), r * .75)
            ant = q


def cabeza(c, o, frente, arriba, h=1.0, pelo=True, semilla=3, mofletes=False):
    """Cabeza de 0,23 m por h, centrada en el cráneo."""
    f = nz(V(*frente))
    u = nz(V(*arriba) - f * (V(*arriba) @ f))
    l = np.cross(u, f)
    E = (f, l, u)
    o = V(*o)
    p = lambda x, y, z: o + (f * x + l * y + u * z) * h
    c.une(elip(p(-.008, 0, .012), V(.098, .083, .098) * h, E), .012 * h)
    c.une(elip(p(.022, 0, -.040), V(.068, .062, .062) * h, E), .030 * h)          # mandíbula y mejillas
    c.une(elip(p(.070, 0, -.083), V(.022, .028, .017) * h, E), .018 * h)          # mentón
    for s in (-1, 1):
        c.quita(elip(p(.094, .030 * s, -.001), V(.020, .022, .013) * h, E), .012 * h)
        c.une(elip(p(.077, .030 * s, -.001), V(.011, .014, .0085) * h, E), .003 * h)  # ojo
        c.une(cono(p(.080, .012 * s, .014), p(.075, .050 * s, .015), .009 * h, .007 * h), .010 * h)    # ceja
        c.une(elip(p(-.010, .083 * s, -.012), V(.016, .009, .024) * h, E), .006 * h)   # oreja
        c.une(elip(p(.054, .040 * s, -.032), V(.030, .028, .026) * h * (1.35 if mofletes else 1), E), .022 * h)
    c.une(cono(p(.090, 0, .006), p(.103, 0, -.028), .008 * h, .010 * h), .009 * h)     # nariz
    for s in (-1, 1):
        c.une(elip(p(.096, .010 * s, -.033), V(.009, .008, .007) * h, E), .005 * h)
    if mofletes:
        c.quita(elip(p(.100, 0, -.055), V(.022, .016, .014) * h, E), .004 * h)          # boca redonda que sopla
    else:
        c.une(elip(p(.087, 0, -.049), V(.009, .022, .0055) * h, E), .004 * h)
        c.une(elip(p(.085, 0, -.061), V(.008, .018, .0055) * h, E), .004 * h)
        c.quita(cono(p(.098, -.020, -.055), p(.098, .020, -.055), .0028 * h, .0028 * h), .002 * h)
    if pelo:
        c.une(elip(p(-.014, 0, .030), V(.100, .090, .090) * h, E), .012 * h)
        c.quita(elip(p(.112, 0, -.015), V(.040, .075, .072) * h, E), .012 * h)
        c.une(elip(p(.055, 0, -.028), V(.038, .050, .045) * h, E), .012 * h)
        for s in (-1, 1):
            c.une(elip(p(.077, .030 * s, -.001), V(.011, .014, .0085) * h, E), .003 * h)
        c.une(cono(p(.090, 0, .006), p(.103, 0, -.028), .008 * h, .010 * h), .009 * h)
        c.une(elip(p(.086, 0, -.052), V(.009, .020, .010) * h, E), .004 * h)
        c.quita(cono(p(.098, -.020, -.054), p(.098, .020, -.054), .0028 * h, .0028 * h), .002 * h)
        rizos(c, p(-.014, 0, .030), V(.102, .092, .092) * h, E, 70, .018 * h, semilla)


def mano(c, muneca, hacia, palma, g=1.0, abre=.35):
    d = nz(V(*hacia))
    n = nz(V(*palma) - d * (V(*palma) @ d))
    l = np.cross(n, d)
    w = V(*muneca)
    c.une(elip(w + d * .042 * g, V(.046, .036, .016) * g, (d, l, n)), .012 * g)
    for i, (dy, largo) in enumerate(((-.026, .070), (-.009, .080), (.009, .076), (.025, .060))):
        a = w + d * .070 * g + l * dy * g
        e = nz(d + l * dy * abre * 9 + n * (.12 + .10 * i))
        b = a + e * largo * g * .55
        t = b + nz(e + n * .45) * largo * g * .48
        c.une(cono(a, b, .0100 * g, .0088 * g), .004 * g)
        c.une(cono(b, t, .0088 * g, .0068 * g), .003 * g)
    a = w + d * .025 * g - l * .030 * g
    b = a + nz(d * .7 - l * .7 + n * .35) * .045 * g
    c.une(cono(a, b, .016 * g, .011 * g), .008 * g)
    c.une(cono(b, b + nz(d - l * .2 + n * .4) * .035 * g, .011 * g, .008 * g), .004 * g)


def pie(c, tobillo, punta, arriba=(0, 0, 1), g=1.0):
    a = V(*tobillo)
    d = nz(V(*punta) - a)
    u = nz(V(*arriba) - d * (V(*arriba) @ d))
    l = np.cross(u, d)
    largo = np.linalg.norm(V(*punta) - a)
    talon = a - d * .030 * g - u * .030 * g
    bola = a + d * largo * .72 - u * .012 * g
    c.une(cono(a, talon, .030 * g, .032 * g), .02 * g)
    c.une(cono(talon, bola, .034 * g, .028 * g), .02 * g)
    c.une(cono(a, bola, .033 * g, .024 * g), .02 * g)
    c.une(elip(bola, V(.030, .046, .019) * g, (d, l, u)), .012 * g)
    for i, dy in enumerate((-.031, -.012, .005, .020, .033)):
        s = bola + l * dy * g + d * .016 * g
        e = s + d * (largo * .26 - .008 * i * g)
        c.une(cono(s, e, (.0135 if i == 0 else .0098) * g, (.0115 if i == 0 else .0080) * g), .004 * g)


def figura(c, J, g=1.0, nino=False, semilla=3, cara=True):
    """J: pelvis, pecho, cuello, cabeza, mira, arriba_c, frente (del tronco), hom/cod/mun/dmano/palma (L, R), cad/rod/tob/punta (L, R)."""
    pe, pc = V(*J["pelvis"]), V(*J["pecho"])
    fr = nz(V(*J["frente"]))
    up = nz(pc - pe)
    fr = nz(fr - up * (fr @ up))
    la = np.cross(up, fr)
    E = (fr, la, up)
    gr = 1.14 if nino else 1.0
    lp = np.linalg.norm(pc - pe)
    c.une(elip(pe, V(.092 * gr, (.114 if nino else .100), .095) * g, E), .03 * g)
    c.une(elip(pe + up * lp * .42 + fr * .006 * g, V((.108 if nino else .084), (.128 if nino else .122), lp / g * .40) * g, E), .05 * g)
    c.une(elip(pc + up * .010 * g, V((.112 if nino else .094), (.140 if nino else .150), .152 if not nino else .115) * g, E), .04 * g)
    hom = [V(*J["homL"]), V(*J["homR"])]
    for s, h in zip((1, -1), hom):
        nalga = pe - fr * .050 * g + la * .046 * s * g - up * .030 * g
        c.une(elip(nalga, V(.056 * gr, .052 * gr, .066) * g, E), .022 * g)
        if not nino:
            pec = pc + fr * .058 * g + la * .062 * s * g + up * .052 * g
            c.une(elip(pec, V(.026, .082, .050) * g, E), .030 * g)
            c.quita(cono(pc + fr * .112 * g + la * .012 * s * g - up * .012 * g, pc + fr * .082 * g + la * .125 * s * g + up * .012 * g, .006 * g, .006 * g), .016 * g)
            c.une(elip(pc - fr * .060 * g + la * .070 * s * g + up * .060 * g, V(.040, .058, .080) * g, E), .025 * g)   # omóplato
        c.une(cono(pc + up * .085 * g, h, .056 * g, .046 * g), .035 * g)          # trapecio y clavícula
        c.une(elip(h, V(.050, .052, .060) * g, E), .022 * g)
    c.quita(cono(pe + fr * .100 * g * gr + up * .06 * g, pc + fr * .128 * g * gr - up * .02 * g, .007 * g, .007 * g), .02 * g)      # línea alba
    c.quita(cono(pe - fr * .108 * g * gr + up * .08 * g, pc - fr * .125 * g * gr + up * .06 * g, .013 * g, .016 * g), .03 * g)      # surco de la espalda
    c.quita(elip(pe + fr * .098 * g * gr + up * .075 * g, V(.012, .009, .009) * g, E), .006 * g)                                    # ombligo
    c.quita(cono(pe - fr * .14 * g + up * .005 * g, pe - fr * .12 * g - up * .10 * g, .012 * g, .012 * g), .012 * g)
    cu = V(*J["cuello"])
    cab = V(*J["cabeza"])
    c.une(cono(pc + up * .09 * g, cu, .062 * g, .046 * g * gr), .03 * g)
    c.une(cono(cu, cab - nz(cab - cu) * .03 * g, .046 * g * gr, .047 * g * gr), .02 * g)
    for s in ("L", "R"):
        h, co, mu = V(*J["hom" + s]), V(*J["cod" + s]), V(*J["mun" + s])
        med = h + (co - h) * .45
        c.une(cono(h, co, .051 * g * gr, .035 * g * gr), .012 * g)
        c.une(elip(med, V(.042, .042, .085) * g * (1.1 if nino else 1), (nz(np.cross(co - h, fr)), nz(np.cross(np.cross(co - h, fr), co - h)), nz(co - h))), .02 * g)
        c.une(cono(co, co + (mu - co) * .35, .036 * g * gr, .044 * g * gr), .012 * g)
        c.une(cono(co + (mu - co) * .3, mu, .042 * g * gr, .025 * g * gr), .015 * g)
        mano(c, mu, J["dmano" + s], J["palma" + s], g * (1.12 if nino else 1.0), J.get("abre" + s, .3))
    for s, lado in (("L", 1), ("R", -1)):
        ca, ro, to = V(*J["cad" + s]), V(*J["rod" + s]), V(*J["tob" + s])
        c.une(cono(ca, ro, .084 * g * gr, .051 * g * gr), .025 * g)
        c.une(cono(ca, ca + (ro - ca) * .55, .087 * g * gr, .066 * g * gr), .02 * g)
        c.une(elip(ro, V(.047, .047, .050) * g * gr), .014 * g)
        d = nz(to - ro)
        atras = nz(np.cross(np.cross(ro - ca, to - ro), to - ro))
        if atras @ (ro - ca) < 0:
            atras = -atras
        c.une(cono(ro, to, .049 * g * gr, .029 * g * gr), .012 * g)
        c.une(elip(ro + (to - ro) * .30 + atras * .018 * g, V(.052 * gr, .052 * gr, .11) * g, (atras, nz(np.cross(d, atras)), d)), .022 * g)
        pie(c, to, J["punta" + s], J.get("arr" + s, (0, 0, 1)), g * (1.12 if nino else 1.0))
    if cara:
        cabeza(c, cab, J["mira"], J.get("arriba_c", (0, 0, 1)), g * (1.12 if nino else 1.10), True, semilla)


# ------------------------------------------------------------ las figuras

def efebo():
    """Sentado contra el jarrón: un pie en la cabeza del delfín, el otro sobre la concha, el brazo derecho alzado a la copa."""
    J = dict(pelvis=(.545, 0, 1.62), pecho=(.555, .012, 1.91), frente=(1, -.10, .06), cuello=(.565, .006, 2.11), cabeza=(.60, -.008, 2.245), mira=(.90, .36, -.14),
             homR=(.54, -.168, 2.02), codR=(.685, -.285, 2.29), munR=(.800, -.255, 2.575), dmanoR=(.30, .14, .95), palmaR=(-.3, .9, .1), abreR=.5,
             homL=(.54, .172, 2.02), codL=(.650, .275, 1.78), munL=(.820, .220, 1.605), dmanoL=(.7, -.5, -.45), palmaL=(-.2, -.3, -1), abreL=.2,
             cadR=(.565, -.085, 1.595), rodR=(.950, -.165, 1.790), tobR=(1.045, -.095, 1.445), puntaR=(1.185, -.095, 1.372), arrR=(.4, 0, 1),
             cadL=(.550, .090, 1.575), rodL=(.805, .255, 1.405), tobL=(.735, .235, 1.035), puntaL=(.870, .270, .975))
    c = Campo((.30, -.48, .90), (1.28, .48, 2.80), .0085)
    figura(c, J)
    return c


def delfin():
    c = Campo((.35, -.44, .94), (1.44, .52, 1.82), .0085)
    esp = [((1.13, 0, 1.20), .105), ((1.00, 0, 1.275), .150), ((.87, .01, 1.265), .122), ((.74, .09, 1.22), .100), ((.63, .22, 1.245), .080),
           ((.63, .30, 1.37), .062), ((.70, .30, 1.49), .048), ((.79, .25, 1.555), .032), ((.83, .21, 1.57), .024)]
    for (a, ra), (b, rb) in zip(esp[:-1], esp[1:]):
        c.une(cono(a, b, ra, rb), .035)
    c.une(cono((1.13, 0, 1.215), (1.30, 0, 1.135), .066, .040), .03)               # morro
    c.une(cono((1.27, 0, 1.150), (1.335, 0, 1.155), .036, .030), .012)             # labio de arriba, respingón
    c.une(cono((1.12, 0, 1.125), (1.27, 0, 1.075), .048, .026), .012)              # mandíbula
    c.quita(cono((1.09, 0, 1.145), (1.36, 0, 1.105), .022, .016), .006)            # boca abierta
    for s in (-1, 1):
        c.quita(elip((1.09, .128 * s, 1.265), (.052, .036, .052)), .015)
        c.une(elip((1.085, .098 * s, 1.265), (.030, .030, .030)), .003)            # ojo
        for i, a in enumerate(np.linspace(.3, 2.6, 7)):                            # roleo de la ceja
            p = V(1.085 - .058 * math.cos(a), .112 * s, 1.265 + .058 * math.sin(a))
            q = V(1.085 - .058 * math.cos(a + .38), .112 * s, 1.265 + .058 * math.sin(a + .38))
            c.une(cono(p, q, .020 - .001 * i, .019 - .001 * i), .010)
        for k in range(4):                                                          # aleta en abanico
            b = (.95 - .065 * k, (.285 - .012 * k) * s, 1.22 - .045 * k + .03)
            c.une(cono((.94, .12 * s, 1.21), b, .040, .017), .038)
    for k in range(9):                                                              # cresta
        t = k / 8
        p = V(1.02, 0, 1.425) * (1 - t) + V(.70, .12, 1.32) * t
        c.une(elip(p, (.030, .012, .030 - .012 * t)), .012)
    for dx, dz, dy in ((.15, -.02, .0), (.12, .07, -.05), (.03, .12, -.09), (-.03, .10, .03), (.085, -.10, .04)):   # cola partida
        c.une(cono((.83, .21, 1.57), (.83 + dx, .21 + dy, 1.57 + dz), .030, .014), .034)
    return c


def mascaron():
    c = Campo((-.14, -.16, -.17), (.17, .16, .17), .0055)
    cabeza(c, (0, 0, 0), (1, 0, 0), (0, 0, 1), 1.0, pelo=False, mofletes=True)
    az = np.random.default_rng(5)
    for a in np.linspace(-2.3, 2.3, 17):                                            # corona de rizos y racimos
        p = V(.035 + .02 * az.random(), .095 * math.sin(a), .035 + .085 * math.cos(a))
        c.une(elip(p, (.028, .026, .026)), .006)
        for _ in range(3):
            c.une(elip(p + az.normal(size=3) * .016 + V(.014, 0, 0), (.012, .012, .012)), .002)
    c.une(elip((-.075, 0, -.01), (.05, .14, .15)), .02)
    return c


def nino(variante):
    """Un niño del corro, en ejes del grupo: el centro en el origen, z = 0 en el disco de bronce. El niño mira al centro."""
    a = math.radians(variante * 120)
    R = np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]])
    w = lambda *p: tuple(R @ V(*p))
    k = variante
    salta = (.045, 0, .02)[k]
    r = lambda x, y, z: w(x, y, z + salta)
    alza = (.0, .06, -.04)[k]
    J = dict(pelvis=r(.375, .0, .435), pecho=r(.405, .0, .625), frente=w(-1, (.25, -.2, .1)[k], .05), cuello=r(.400, .0, .715), cabeza=r(.385, (.02, -.02, .0)[k], .808),
             mira=w(*((-.5, .85, -.1), (-1, -.1, .1), (-.4, -.9, 0))[k]), arriba_c=w((.1, -.1, .15)[k], (.2, -.15, 0)[k], 1),
             # los brazos: hasta la mano del vecino, a 60 grados
             homL=r(.385, -.115, .680), codL=r(.320, -.215, .620 + alza), munL=w(.240, -.325, .640), dmanoL=w(-.2, -.9, .1), palmaL=w(0, 0, -1),
             homR=r(.385, .115, .680), codR=r(.320, .215, .640 - alza), munR=w(.215, .300, .655), dmanoR=w(-.2, .9, -.1), palmaR=w(0, 0, 1),
             cadR=r(.375, -.062, .415), rodR=r(.315, -.085, .245), tobR=r(.360, -.075, .070), puntaR=w(.300, -.080, .020),
             cadL=r(.385, .062, .420), rodL=r(.405 + (.0, -.12, .02)[k], .100, .250 + (.02, .06, -.01)[k]),
             tobL=r((.575, .400, .540)[k], (.11, .09, .12)[k], (.285, .09, .200)[k]), puntaL=r((.660, .320, .610)[k], (.12, .09, .13)[k], (.230, .025, .150)[k]))
    lo = R @ V(.40, 0, .5)
    c = Campo((lo[0] - .50, lo[1] - .50, -.04), (lo[0] + .50, lo[1] + .50, 1.04), .0065)
    figura(c, J, g=.66, nino=True, semilla=11 + k)
    return c


def tronco():
    """El haz de plantas y agua del centro del grupo."""
    c = Campo((-.3, -.3, -.02), (.3, .3, .62), .008)
    az = np.random.default_rng(9)
    for i in range(22):
        a = i * 2.39996
        r0, r1 = .10 * az.random(), .07 + .16 * az.random()
        h = .22 + .33 * az.random()
        ant = V(r0 * math.cos(a), r0 * math.sin(a), 0)
        for j in range(1, 6):
            t = j / 5
            q = V(math.cos(a + t * 1.4) * (r0 + (r1 - r0) * t * t), math.sin(a + t * 1.4) * (r0 + (r1 - r0) * t * t), h * math.sin(t * 2.0) / math.sin(2.0))
            c.une(cono(ant, q, .030 * (1 - t * .7), .030 * (1 - (t + .2) * .7)), .02)
            ant = q
    c.une(elip((0, 0, .02), (.24, .24, .05)), .04)
    return c


FIGURAS = {
    "efebo": (efebo, (9800, 2400, 450)),
    "delfin": (delfin, (3200, 850, 170)),
    "mascaron": (mascaron, (1100, 280, 60)),
    "nino0": (lambda: nino(0), (6500, 1700, 320)),
    "nino1": (lambda: nino(1), (6500, 1700, 320)),
    "nino2": (lambda: nino(2), (6500, 1700, 320)),
    "tronco": (tronco, (1700, 450, 100)),
}

REDUCIR = r'''
import bpy, sys, numpy as np
for fich in sys.argv[sys.argv.index("--") + 1:]:
    d = dict(np.load(fich))
    V, F, obj = d["V"], d["F"], d["obj"]
    out = {}
    for n, quiero in enumerate(obj):
        me = bpy.data.meshes.new("m")
        me.from_pydata(V.tolist(), [], F.tolist())
        o = bpy.data.objects.new("o", me)
        bpy.context.scene.collection.objects.link(o)
        bpy.context.view_layer.objects.active = o
        s = o.modifiers.new("s", "SMOOTH"); s.factor = .5; s.iterations = 2
        m = o.modifiers.new("d", "DECIMATE"); m.ratio = min(1.0, float(quiero) / len(F)); m.use_collapse_triangulate = True
        e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
        e.calc_loop_triangles()
        co = np.empty(len(e.vertices) * 3); e.vertices.foreach_get("co", co)
        tr = np.empty(len(e.loop_triangles) * 3, np.int32); e.loop_triangles.foreach_get("vertices", tr)
        out["V%d" % n], out["F%d" % n] = co.reshape(-1, 3), tr.reshape(-1, 3)
        bpy.data.objects.remove(o)
    np.savez_compressed(fich.replace("_bruto", ""), **out)
'''


def main(nombres):
    OUT.mkdir(exist_ok=True)
    brutos = []
    for n in nombres:
        f, obj = FIGURAS[n]
        c = f()
        Vx, F = c.malla()
        d = c.D
        if min(d[0].min(), d[-1].min(), d[:, 0].min(), d[:, -1].min(), d[:, :, -1].min()) < 0:
            print("AVISO", n, "toca el borde de su caja")
        fich = OUT / f"{n}_bruto.npz"
        np.savez(fich, V=Vx, F=F, obj=np.array(obj))
        brutos.append(str(fich))
        print(n, len(F), "triángulos en bruto", flush=True)
    g = OUT / "_reducir.py"
    g.write_text(REDUCIR, encoding="utf-8")
    subprocess.run([BLENDER, "-b", "-t", "3", "--factory-startup", "-P", str(g), "--", *brutos], check=True, stdout=subprocess.DEVNULL, stdin=subprocess.DEVNULL)
    for b in brutos:
        Path(b).unlink()


if __name__ == "__main__":
    main(sys.argv[1:] or list(FIGURAS))
