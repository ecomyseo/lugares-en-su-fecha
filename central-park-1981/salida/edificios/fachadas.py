"""Fachadas, bloques y estilos: de un contorno a muros con ventanas hundidas, cornisas, azotea y depósitos."""
import numpy as np

from base import (ALMOHADILLA, ARRIBA, AZOTEA, BLANCO, COBRE, LADRILLO, LISO, LOD, LONA, M, METAL, PIEDRA, PIZARRA, SILLAR, Muro, azar, cono,
                  deposito, encoge, faldon, ngono, plano, poste, quad, tinte, v_pz, xy)

# vecinos que tapan: función (x, y, yo) -> altura absoluta del edificio que ocupa ese punto, o None
VECINO = [lambda x, y, yo: None]


def T(k, rgb):
    return tinte("ed_muro", k, rgb)


def P_(k, rgb):
    return tinte("ed_piezas", k, rgb)


class Est:
    def __init__(self, **kw):
        self.k, self.col = LADRILLO, BLANCO
        self.kb, self.colb = SILLAR, BLANCO
        self.trim = BLANCO
        self.fh, self.bay, self.ww, self.wh = 3.3, 2.9, 1.15, 1.75
        self.sill = 0.85
        self.fila, self.vid = 0, 0
        self.base_pisos = 0          # plantas de basamento de piedra
        self.cintas = ()             # plantas (desde abajo, o negativas desde arriba) con imposta
        self.cornisa = (0.7, 1.0)    # vuelo y alto de la cornisa superior
        self.aire = 0.14             # probabilidad de aparato de aire acondicionado
        self.balcon = 0.0
        self.pareja = False          # huecos agrupados de dos en dos
        self.arco_ultimo = False
        self.alfeizar, self.dintel = True, True
        self.lejos = 1               # fila de la textura lejana
        self.__dict__.update(kw)

    def copia(self, **kw):
        e = Est()
        e.__dict__.update(self.__dict__)
        e.__dict__.update(kw)
        return e


# ------------------------------------------------------------------ estilos de 1981
def caliza(tono=0, **kw):
    c = [(205, 193, 170), (214, 202, 180), (190, 180, 160), (200, 186, 162)][tono % 4]
    d = dict(k=SILLAR, col=T(SILLAR, c), colb=T(ALMOHADILLA, c), kb=ALMOHADILLA, trim=P_(PIEDRA, (214, 204, 184)), lejos=2)
    d.update(kw)
    return Est(**d)


def ladrillo(rgb, **kw):
    d = dict(k=LADRILLO, col=T(LADRILLO, rgb), kb=SILLAR, colb=T(SILLAR, (196, 184, 162)), trim=P_(PIEDRA, (200, 190, 170)),
             lejos=0 if rgb[0] - rgb[2] > 55 else 1)
    d.update(kw)
    return Est(**d)


TONOS_LADRILLO = [(176, 138, 100), (190, 160, 118), (150, 96, 72), (168, 148, 126), (132, 100, 80), (196, 170, 132), (158, 112, 80),
                  (184, 150, 112)]


def estilo_para(rng, anio, pisos, altura, quinta, clase):
    """Estilo de un edificio corriente a partir de año, plantas y lado del parque."""
    if anio >= 1946:
        blanco = rng.random() < 0.6
        rgb = [(216, 212, 200), (204, 196, 178)][rng.integers(2)] if blanco else [(178, 132, 98), (196, 170, 130)][rng.integers(2)]
        if clase.startswith("O") and altura > 60:
            oscuro = rng.random() < 0.6
            return Est(k=LISO, col=T(LISO, (62, 56, 52) if oscuro else (170, 170, 172)), fh=3.7, bay=1.55, ww=1.45, wh=2.6, sill=0.7, fila=4 if oscuro else 6,
                       cornisa=(0.1, 0.5), aire=0, alfeizar=False, dintel=False, lejos=5 if oscuro else 6, trim=P_(METAL, (120, 118, 112)))
        return ladrillo(rgb, fh=2.95, bay=3.6, ww=2.25, wh=1.45, fila=1, cornisa=(0.12, 0.45), aire=0.3, dintel=False, lejos=3 if blanco else 1,
                        balcon=0.5 if rng.random() < 0.25 else 0.0, vid=int(rng.integers(8)))
    if pisos <= 7:
        r = rng.random()
        if quinta or r < 0.35:
            return caliza(int(rng.integers(4)), fh=3.7, bay=2.5, ww=1.15, wh=2.2, base_pisos=1, cintas=(1, -1), cornisa=(0.8, 0.9), aire=0.08,
                          fila=int(rng.choice([0, 1, 2])), vid=int(rng.integers(8)))
        if r < 0.65:
            c = (112, 80, 64)
            return Est(k=SILLAR, col=T(SILLAR, c), kb=ALMOHADILLA, colb=T(ALMOHADILLA, c), trim=P_(PIEDRA, (125, 92, 74)), fh=3.4, bay=2.1,
                       ww=1.0, wh=2.0, base_pisos=1, cornisa=(0.6, 0.8), vid=int(rng.integers(8)), lejos=7)
        return ladrillo(TONOS_LADRILLO[rng.integers(8)], fh=3.3, bay=2.3, ww=1.05, wh=1.8, base_pisos=1, cornisa=(0.6, 0.8), vid=int(rng.integers(8)))
    kw = dict(base_pisos=int(rng.integers(2, 4)), cintas=(3, -2), cornisa=(float(rng.uniform(0.5, 1.0)), 1.1), vid=int(rng.integers(8)),
              bay=float(rng.uniform(2.7, 3.3)), ww=float(rng.uniform(1.05, 1.4)), fh=max(3.0, min(3.6, altura / max(pisos, 1))))
    if rng.random() < (0.5 if quinta else 0.12):
        return caliza(int(rng.integers(4)), **kw)
    return ladrillo(TONOS_LADRILLO[rng.integers(8)], **kw)


# ------------------------------------------------------------------ pared
def pared(mu, z0, z1, est, nivel, zs, rng, tapado=None, planta_baja=True, cornisa=True):
    """mu: Muro. z0..z1 absolutas. zs: cota del suelo. nivel 0 = huecos hundidos; 1 = huecos planos."""
    L = mu.L
    if L < 0.05 or z1 - z0 < 0.3:
        return
    lod = LOD[0]
    if lod == 2:
        u0, u1 = 0.0, L / 48.0
        k = est.lejos
        h = 0.0
        alto = z1 - z0
        while h < alto - 0.05:
            d = min(27.0, alto - h)
            va, vb = (k * 256 + 255) / 2048, (k * 256 + 255 - d / 27.0 * 254) / 2048
            quad("ed_lejos", [mu.P(0, z0 + h), mu.P(L, z0 + h), mu.P(L, z0 + h + d), mu.P(0, z0 + h + d)], [(u0, va), (u1, va), (u1, vb), (u0, vb)])
            h += d
        return
    nivel = max(nivel, lod)
    if tapado is None:
        tapado = z0
    # plantas
    cotas = [z0]
    z = z0
    if planta_baja and z1 - z0 > 9:
        z += max(est.fh, 4.6)
        cotas.append(z)
    while z + est.fh * 1.35 < z1:
        z += est.fh
        cotas.append(z)
    cotas.append(z1)
    n = len(cotas) - 1
    nb = int((L - 0.7) / est.bay)
    margen = (L - nb * est.bay) / 2
    huecos_x = []
    for i in range(nb):
        cx = margen + (i + 0.5) * est.bay
        if est.pareja:
            huecos_x += [(cx - est.ww - 0.12, cx - 0.12), (cx + 0.12, cx + est.ww + 0.12)]
        else:
            huecos_x.append((cx - est.ww / 2, cx + est.ww / 2))
    base_top = cotas[min(est.base_pisos, n)] if est.base_pisos else z0
    fondo_z = min(z1, max(z0, tapado))
    if nivel >= 1:
        if base_top > z0:
            mu.pano(est.kb, 0, L, z0, base_top, est.colb, zref=z0)
        mu.pano(est.k, 0, L, max(z0, base_top), z1, est.col, zref=z0)
    for f in range(n):
        za, zb = cotas[f], cotas[f + 1]
        en_base = f < est.base_pisos
        k, col = (est.kb, est.colb) if en_base else (est.k, est.col)
        pb = f == 0 and planta_baja
        wh = min(est.wh, zb - za - 0.55)
        sill = min(est.sill, zb - za - wh - 0.25)
        va, vb = za + sill, za + sill + wh
        abre = huecos_x if (va >= tapado - 0.5 and wh > 0.6) else []
        if pb and abre:
            va, vb = za + 0.9, min(za + 3.5, zb - 0.6)
        if nivel == 0:
            if not abre:
                mu.pano(k, 0, L, za, zb, col, zref=za)
            else:
                mu.pano(k, 0, L, za, va, col, zref=za)
                mu.pano(k, 0, L, vb, zb, col, zref=za)
                x = 0.0
                for s0, s1 in abre:
                    mu.pano(k, x, s0, va, vb, col, zref=za)
                    x = s1
                mu.pano(k, x, L, va, vb, col, zref=za)
        for j, (s0, s1) in enumerate(abre):
            fila, vid = est.fila, (est.vid + (j * 3 + f * 5) % 3 + (rng.integers(8) if rng.random() < 0.3 else 0)) % 8
            if pb:
                fila, vid = (3, int(rng.integers(2, 4)) if rng.random() < 0.3 else 1) if est.lejos in (3, 5, 6) else (2, est.vid)
            elif est.arco_ultimo and f == n - 2:
                fila = 2
            if nivel == 0:
                mu.ventana(s0, s1, va, vb, fila, vid, col, k, est.trim, za, alfeizar=est.alfeizar and not pb, dintel=est.dintel and not pb)
                if not pb and rng.random() < est.aire:
                    cx = (s0 + s1) / 2 + rng.uniform(-0.15, 0.15)
                    mu.caja(cx - 0.34, cx + 0.34, va + 0.02, va + 0.42, -0.1, 0.28, P_(METAL, (150, 148, 140)), k=METAL)
            elif lod == 1 and j % 1 == 0:
                mu.plana(s0, s1, va, vb, fila, vid)
            else:
                mu.plana(s0, s1, va, vb, fila, vid)
        if nivel == 0 and est.balcon and not pb and abre:
            for s0, s1 in abre[::2]:
                if rng.random() < est.balcon * 2:
                    mu.caja(s0 - 0.4, s1 + 0.4, za - 0.08, za + 0.06, 0, 1.1, est.trim)
                    mu.caja(s0 - 0.4, s1 + 0.4, za + 0.98, za + 1.04, 1.04, 1.1, P_(METAL, (60, 60, 62)), k=METAL, caras="ftkb")
                    x = s0 - 0.4
                    while x < s1 + 0.4:
                        mu.caja(x, x + 0.03, za + 0.06, za + 0.98, 1.05, 1.08, P_(METAL, (60, 60, 62)), k=METAL, caras="flr")
                        x += 0.24
    # impostas y cornisas
    if lod < 2 and z1 - z0 > 6:
        hechas = set()
        for c in est.cintas:
            i = c if c > 0 else n + c
            if 0 < i < n and i not in hechas and cotas[i] > tapado - 1:
                hechas.add(i)
                mu.cornisa(cotas[i] - 0.3, 0.28 if i > 2 else 0.35, 0.38, est.trim)
        if est.base_pisos and base_top > tapado and base_top < z1 - 2:
            mu.cornisa(base_top - 0.25, 0.4, 0.45, est.trim)
        if cornisa and est.cornisa[0] > 0:
            v, a = est.cornisa
            mu.cornisa(z1 - a, v, a, est.trim)


def bordes(p):
    return [(p[i], p[(i + 1) % len(p)]) for i in range(len(p))]


def bloque(p, z0, z1, est, ctx, peto=1.0, azotea=True, cornisa=True, planta_baja=False):
    """Prisma con fachadas. ctx: dict(zs, rng, frente (vector hacia el parque o None), cerca, yo)."""
    rng, zs = ctx["rng"], ctx["zs"]
    for a, b in bordes(p):
        mu = Muro(a, b)
        if mu.L < 0.1:
            continue
        m = (a + b) / 2 + mu.n[:2] * 0.8
        tapa = VECINO[0](m[0], m[1], ctx.get("yo"))
        if tapa is not None and tapa >= z1 - 0.3:
            continue
        frente = ctx.get("frente")
        nivel = 0 if ctx.get("cerca") and (frente is None or mu.n[:2] @ frente > -0.3) else 1
        if tapa is not None and tapa > z0 + 2:          # medianera: ladrillo ciego por encima del vecino
            if LOD[0] < 2:
                mu.pano(LADRILLO, 0, mu.L, z0, z1, T(LADRILLO, (150, 112, 88)), zref=z0)
                continue
        pared(mu, z0, z1, est, nivel, zs, rng, tapado=tapa, planta_baja=planta_baja, cornisa=cornisa)
        if peto and LOD[0] == 0 and cornisa:
            mu.caja(0, mu.L, z1, z1 + peto, -0.3, 0.0, est.col if False else est.trim, caras="fktb")
            quad("ed_piezas", [mu.P(0, z1, -0.3), mu.P(mu.L, z1, -0.3), mu.P(mu.L, z1 + peto, -0.3), mu.P(0, z1 + peto, -0.3)],
                 [(0, v_pz(PIEDRA, 0)), (mu.L / 16, v_pz(PIEDRA, 0)), (mu.L / 16, v_pz(PIEDRA, peto / 2)), (0, v_pz(PIEDRA, peto / 2))],
                 est.trim, -mu.n)
    if azotea:
        plano(p, z1, AZOTEA, P_(AZOTEA, (78, 74, 70)))


def azotea_cosas(p, z, est, rng, n_dep=1, casetones=1):
    """Depósitos de agua, casetones de ascensor y chimeneas."""
    lo, hi = p.min(0), p.max(0)
    q = encoge(p, 3.0) if min(hi - lo) > 8 else p
    c = p.mean(0)

    def punto():
        for _ in range(20):
            x = q[rng.integers(len(q))] * 0.55 + c * 0.45 + rng.uniform(-2, 2, 2)
            return x
        return c

    for _ in range(casetones):
        x = punto()
        g = ngono(x, float(rng.uniform(2.2, 4.0)), 4, np.pi / 4 + 0.5044)
        h = float(rng.uniform(3, 6))
        for a, b in bordes(g):
            mu = Muro(a, b)
            if LOD[0] == 2:
                pared(mu, z, z + h, est, 1, z, rng)
            else:
                mu.pano(est.k, 0, mu.L, z, z + h, est.col, zref=z)
        plano(g, z + h, AZOTEA, P_(AZOTEA, (90, 86, 80)))
        if n_dep and rng.random() < 0.6 and LOD[0] < 2:
            deposito(x, z + h, rng)
            n_dep -= 1
    for _ in range(max(0, n_dep)):
        deposito(punto(), z, rng)


def toldo(mu, s, zs, nombre=None, largo=4.5, color=(46, 70, 52)):
    """Toldo de entrada con barras de latón y el nombre en el faldón."""
    if LOD[0] > 0:
        return
    col = P_(LONA, color)
    a, b = s - 1.7, s + 1.7
    zt = zs + 3.3
    n = 6
    for i in range(n):
        f0, f1 = i / n, (i + 1) / n
        x0, x1 = a + (b - a) * f0, a + (b - a) * f1
        h0, h1 = np.sin(f0 * np.pi) * 0.55, np.sin(f1 * np.pi) * 0.55
        quad("ed_piezas", [mu.P(x0, zt + h0, 0), mu.P(x1, zt + h1, 0), mu.P(x1, zt + h1, largo), mu.P(x0, zt + h0, largo)],
             [(x0 / 16, v_pz(LONA, 0)), (x1 / 16, v_pz(LONA, 0)), (x1 / 16, v_pz(LONA, 1)), (x0 / 16, v_pz(LONA, 1))], col, ARRIBA)
    mu.caja(a, b, zt - 0.45, zt, 0, largo, col, k=LONA, caras="flr")
    lat = P_(METAL, (190, 150, 70))
    for x in (a + 0.12, b - 0.12):
        c = mu.P(x, zs, largo - 0.15)
        poste(c[:2], zs - 0.3, zt, 0.04, lat)
    if nombre is not None:
        u0, u1 = 0.0, 1.0
        v0, v1 = (nombre * 128 + 126) / 2048, (nombre * 128 + 2) / 2048
        quad("ed_rotulo", [mu.P(a + 0.05, zt - 0.43, largo + 0.012), mu.P(b - 0.05, zt - 0.43, largo + 0.012),
                           mu.P(b - 0.05, zt - 0.02, largo + 0.012), mu.P(a + 0.05, zt - 0.02, largo + 0.012)],
             [(u0 + 0.0, v0), (u1, v0), (u1, v1), (u0, v1)], BLANCO, mu.n)
