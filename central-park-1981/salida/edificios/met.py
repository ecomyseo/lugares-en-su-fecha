"""El Metropolitan de octubre de 1981: sin las alas Wallace (1987) ni Kravis (1990), con Lehman, Sackler, American Wing,
el ala Rockefeller terminándose tras su valla y la plaza de 1970 con sus dos fuentes largas."""
import numpy as np

from base import (ALMOHADILLA, ARRIBA, AZOTEA, BLANCO, COBRE, HORMIGON, LISO, LOD, METAL, PIEDRA, SILLAR, Muro, faldon, ngono, plano, poste, quad,
                  rect, tri, uv_ven, v_pz, xy)
from fachadas import P_, T, caliza, bloque, bordes


def vidrio(p, uv_i=1):
    """Paño de vidrio inclinado o plano con cuadrícula de carpintería."""
    a, b, c, d = [np.asarray(q, float) for q in p]
    nu = max(1, int(np.linalg.norm(b - a) / 2.2))
    nv = max(1, int(np.linalg.norm(d - a) / 2.2))
    uv = [(1024 + 40) / 2048, 1286 / 2048]
    for i in range(nu if LOD[0] < 2 else 1):
        for j in range(nv if LOD[0] < 2 else 1):
            ni, nj = (nu, nv) if LOD[0] < 2 else (1, 1)
            f = lambda s, t: (a + (b - a) * s) * (1 - t) + (d + (c - d) * s) * t
            q = [f(i / ni, j / nj), f((i + 1) / ni, j / nj), f((i + 1) / ni, (j + 1) / nj), f(i / ni, (j + 1) / nj)]
            quad("ed_ventana", q, uv_ven(5, (i + j) % 8))


def columna(c, z0, z1, r, col, n=14):
    poste(c, z0, z0 + 0.8, r * 1.35, col, k=PIEDRA, n=8)
    faldon(ngono(c, r, n), ngono(c, r * 0.86, n), z0 + 0.8, z1 - 0.9, PIEDRA, col)
    faldon(ngono(c, r * 0.9, n), ngono(c, r * 1.35, n), z1 - 0.9, z1 - 0.25, PIEDRA, col)
    g = ngono(c, r * 1.4, 4, np.pi / 4 + 0.5044)
    faldon(g, g, z1 - 0.25, z1, PIEDRA, col)
    plano(g, z1, PIEDRA, col)


def met(zs, rng):
    ctx = {"zs": zs, "rng": rng, "cerca": True, "frente": None}
    cal = caliza(0, fh=9.0, bay=6.0, ww=2.2, wh=4.6, fila=2, sill=2.0, base_pisos=1, cintas=(), cornisa=(1.2, 1.6), aire=0)
    ala = caliza(2, fh=7.0, bay=5.4, ww=1.9, wh=3.8, fila=2, sill=1.6, cornisa=(0.9, 1.2), aire=0)
    ciega = caliza(1, fh=30, bay=99, cornisa=(0.6, 1.0))
    Z = lambda h: zs + h

    def blq(u0, u1, v0, v1, h, est, **kw):
        kw.setdefault("planta_baja", False)
        p = rect(u0, u1, v0, v1)
        bloque(p, Z(-1.5), Z(h), est, ctx, **kw)
        return p

    # cuerpo central y alas antiguas a la Quinta
    blq(708, 884, 330, 392, 24, cal, peto=2.4)
    blq(652, 708, 345, 404, 22, ala, peto=1.8)
    blq(884, 946, 345, 401, 22, ala, peto=1.8)
    blq(700, 900, 262, 330, 19, ciega)
    blq(652, 700, 300, 345, 16, ala)
    # lucernarios de la cubierta
    for u0, u1, v0, v1 in ((716, 760, 340, 380), (832, 876, 340, 380), (772, 820, 270, 320), (720, 760, 275, 315)):
        h = 24 if v0 >= 330 else 19
        p = [(*xy(u0, v0), Z(h + 1)), (*xy(u1, v0), Z(h + 1)), (*xy((u0 + u1) / 2 + 8, (v0 + v1) / 2), Z(h + 6)), (*xy((u0 + u1) / 2 - 8, (v0 + v1) / 2), Z(h + 6))]
        vidrio(p)
        p = [(*xy(u1, v1), Z(h + 1)), (*xy(u0, v1), Z(h + 1)), p[3], p[2]]
        vidrio(p)
    # pabellón Lehman (1975): pirámide de vidrio al oeste sobre base de piedra
    base = np.array([xy(u, v) for u, v in ((790, 217), (806, 217), (831, 240), (831, 262), (768, 262), (768, 240))])
    if np.cross(np.append(base[1] - base[0], 0), np.append(base[2] - base[1], 0))[2] < 0:
        base = base[::-1]
    bloque(base, Z(-1.5), Z(9), ciega.copia(col=T(SILLAR, (196, 182, 160))), ctx, planta_baja=False)
    cima = (*xy(799, 243), Z(20))
    for i in range(len(base)):
        a, b = base[i], base[(i + 1) % len(base)]
        a, b = (*(a * 0.93 + xy(799, 243) * 0.07), Z(9.6)), (*(b * 0.93 + xy(799, 243) * 0.07), Z(9.6))
        vidrio([a, b, cima, cima])
    # American Wing (1980): patio Engelhard acristalado al oeste y bloque de piedra
    blq(884, 935, 233, 290, 14, ciega)
    blq(890, 946, 290, 345, 13, ciega)
    p = [(*xy(884, 250), Z(0.5)), (*xy(840, 262), Z(0.5)), (*xy(840, 262), Z(16)), (*xy(884, 250), Z(16))]
    vidrio(p)
    blq(840, 884, 262, 300, 16, ciega.copia(cornisa=(0.3, 0.6)))
    # Sackler (1978): gran cristal inclinado al norte (hacia la calle 84)
    a, b = xy(952, 290), xy(952, 345)
    c, d = xy(942, 345), xy(942, 290)
    vidrio([(*b, Z(1)), (*a, Z(1)), (*d, Z(16)), (*c, Z(16))])
    for u, v in ((952, 290), (952, 345)):
        tri("ed_muro", [(*xy(942, v), Z(-1)), (*xy(u, v), Z(-1)), (*xy(942, v), Z(16))], [(0, 0.2), (1, 0.2), (0, 0.1)], ciega.col)
    # ala Michael C. Rockefeller: obra casi acabada, con muro inclinado de vidrio al sur y valla de tablones
    blq(662, 708, 290, 345, 15, ciega)
    vidrio([(*xy(652, 345), Z(1)), (*xy(652, 292), Z(1)), (*xy(662, 292), Z(14)), (*xy(662, 345), Z(14))])
    for a, b in bordes(rect(636, 662, 252, 356)):
        mu = Muro(a, b)
        mu.caja(0, mu.L, Z(-0.5), Z(2.4), -0.1, 0.0, P_(METAL, (60, 92, 74)), k=METAL, caras="fktb")
    for u, v, h in ((646, 270, 1.6), (650, 300, 2.4), (642, 330, 1.2)):
        blq(u, u + 7, v, v + 9, h, ciega.copia(col=T(SILLAR, (170, 160, 146))))

    # ------------------------------------------------ frente a la Quinta: tres grandes arcos con columnas pareadas
    vf = 392.0

    def cara(u0, u1, v):
        m = Muro(xy(u1, v), xy(u0, v))
        return m if m.n[:2] @ xy(0, 1) > 0 else Muro(xy(u0, v), xy(u1, v))

    uc = 797.0
    blq(uc - 27, uc + 27, vf - 6, vf + 6, 29, ciega.copia(cornisa=(0, 0)), peto=0, cornisa=False)
    mu = cara(uc - 27, uc + 27, vf + 6)
    for k in (-1, 0, 1):
        x = mu.L / 2 + k * 16.0
        r = 5.2
        pts = [mu.P(x - r, Z(5.4), 0.06)] + [mu.P(x - r * np.cos(a), Z(17.0) + r * np.sin(a), 0.06) for a in np.linspace(0, np.pi, 17)] + [mu.P(x + r, Z(5.4), 0.06)]
        c = mu.P(x, Z(12), 0.06)
        for a, b in zip(pts, pts[1:] + pts[:1]):
            tri("ed_ventana", (c, a, b), [(0.69, 0.66), (0.66, 0.70), (0.72, 0.70)])
        for i, a in enumerate(np.linspace(0, np.pi, 18)[:-1]):        # arquivolta
            a2 = a + np.pi / 17
            q = [mu.P(x - rr * np.cos(t), Z(17.0) + rr * np.sin(t), 0.45) for rr, t in ((r, a), (r + 1.3, a), (r + 1.3, a2), (r, a2))]
            quad("ed_piezas", q, [(0, v_pz(PIEDRA, 0.2)), (0.1, v_pz(PIEDRA, 0.2)), (0.1, v_pz(PIEDRA, 0.8)), (0, v_pz(PIEDRA, 0.8))], cal.trim, mu.n)
        for s in (-1, 1):
            mu.caja(x + s * r - 0.3, x + s * r + 0.3, Z(5.4), Z(17.0), 0, 0.45, cal.trim)
        mu.caja(x - r, x + r, Z(10.5), Z(11.1), 0, 0.3, cal.trim)
        for s in (-1.9, 1.9):
            mu.caja(x + s - 0.08, x + s + 0.08, Z(5.4), Z(17), 0.05, 0.15, P_(METAL, (60, 50, 40)), k=METAL)
    for k in (-1.5, -0.5, 0.5, 1.5):
        x = mu.L / 2 + k * 16.0
        mu.caja(x - 2.3, x + 2.3, Z(0), Z(6.0), 0, 3.4, cal.trim)             # pedestal
        for s in (-1.15, 1.15):
            columna(mu.P(x + s, 0, 2.0)[:2], Z(6.0), Z(21.0), 0.85, cal.trim)
        mu.caja(x - 2.5, x + 2.5, Z(21.0), Z(23.0), 0, 3.3, cal.trim)         # entablamento quebrado
        mu.caja(x - 2.2, x + 2.2, Z(23.0), Z(24.2), 0, 2.6, cal.trim)
        for i in range(4):                                                    # el montón de sillares sin tallar
            mu.caja(x - 1.9 + i * 0.42, x + 1.9 - i * 0.42, Z(29.0 + i * 0.95), Z(29.95 + i * 0.95), -2.2 + i * 0.3, 0.6 - i * 0.25, cal.trim)
    mu.cornisa(Z(24.2), 1.4, 1.5, cal.trim)
    mu.caja(0, mu.L, Z(28.2), Z(29.0), 0, 0.5, cal.trim)
    # columnatas de las alas laterales
    for u0, u1 in ((712, 768), (826, 880)):
        m2 = cara(u0, u1, 392.0)
        for i in range(7):
            x = (i + 0.5) * m2.L / 7
            columna(m2.P(x, 0, 0.9)[:2], Z(7.0), Z(19.0), 0.6, cal.trim, 10)
        m2.caja(0, m2.L, Z(19.0), Z(20.6), 0, 1.7, cal.trim)
        for i in range(8):
            x = i * (m2.L - 0.8) / 7
            m2.plana(x + 1.2, min(x + 6.0, m2.L - 0.5), Z(8), Z(16), 2, i % 8, d=0.04)
    # escalinata
    for i in range(16):
        v1 = 419.0 - i * 0.75
        k = rect(uc - 26 + i * 0.25, uc + 26 - i * 0.25, 398, v1)
        faldon(k, k, Z(i * 0.33 - 0.4), Z((i + 1) * 0.33 - 0.4), PIEDRA, cal.trim)
        plano(k, Z((i + 1) * 0.33 - 0.4), PIEDRA, cal.trim)
    # fuentes de 1970: dos estanques largos de granito con surtidores, a los lados de la escalinata
    for u0, u1 in ((722, 764), (830, 872)):
        p = rect(u0, u1, 401, 411)
        for a, b in bordes(p):
            m3 = Muro(a, b)
            m3.caja(0, m3.L, Z(-0.5), Z(0.55), -0.45, 0.0, P_(PIEDRA, (150, 140, 132)))
        plano(p, Z(0.38), 0, BLANCO, slot="ed_agua")
        if LOD[0] < 2:
            for i in range(9):
                c = xy(u0 + (i + 0.5) * (u1 - u0) / 9, 406)
                faldon(ngono(c, 0.14, 5), ngono(c, 0.03, 5), Z(0.4), Z(2.6 + 0.5 * (i % 2)), PIEDRA, (1, 1, 1))
    # pancartas de exposición entre columnas
    for k, col in ((-1, (150, 40, 36)), (1, (40, 58, 110))):
        x = mu.L / 2 + k * 8.0
        mu.caja(x - 1.7, x + 1.7, Z(8), Z(19), 3.5, 3.56, P_(6, col), k=6, caras="fk")
