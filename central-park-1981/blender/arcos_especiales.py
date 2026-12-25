"""Los que no son un arco de fábrica: Pine Bank (fundición), Oak (madera y acero, versión de 1935), puente rústico y arco del Ramble.
También las rocas y los balcones que se añaden a algunos arcos. Recibe el módulo `arcos` como argumento para no importarlo dos veces."""
import math
import random

from mathutils import Vector, noise

ESPECIALES = ("PineBank", "Oak", "GillRustico")


def roca(M, A, c, r, tinte, semilla, slot="rustica"):
    """Bolo de esquisto: elipsoide deformado y facetado. c=(s,t,z), r=(rs,rt,rz)."""
    nu, nv = (12, 9) if M.lod == 0 else (7, 5)
    filas = []
    for i in range(nv + 1):
        f = -math.pi / 2 + math.pi * i / nv
        fila = []
        for j in range(nu):
            g = 2 * math.pi * j / nu
            d = Vector((math.cos(f) * math.cos(g), math.cos(f) * math.sin(g), math.sin(f)))
            k = 1 + 0.45 * noise.noise(d * 1.4 + Vector((semilla, 0, 0))) + 0.18 * noise.noise(d * 3.9 + Vector((0, semilla, 0)))
            # cantos: se aplasta hacia una caja
            q = Vector([math.copysign(abs(v) ** 0.72, v) for v in d])
            fila.append((c[0] + q.x * r[0] * k, c[1] + q.y * r[1] * k, c[2] + q.z * r[2] * k))
        filas.append(fila)
    off = (random.random() * 9, random.random() * 9)
    for i in range(nv):
        for j in range(nu):
            k = (j + 1) % nu
            q = [filas[i][j], filas[i][k], filas[i + 1][k], filas[i + 1][j]]
            m = [sum(x) / 4 for x in zip(*q)]
            M.cara(q, (m[0] - c[0], m[1] - c[1], m[2] - c[2]), slot, tinte, off)


def adornos(M, A, a, c):
    """Rocas de Riftstone y balcones de Balcony Bridge."""
    L, W, luz = a["largo"], a["ancho"] / 2, a["luz"] / 2
    H = a["cota_arriba"] - a["cota_abajo"]
    random.seed(99)
    if c.get("rocas"):
        for lado in (-1, 1):
            for sg in (-1, 1):
                for i in range(14):
                    s = sg * (luz + 1.3 + random.random() * 6.0)
                    h = random.uniform(0.0, H - 1.0) * max(0.25, 1 - (abs(s) - luz) / 9)
                    roca(M, A, (s, lado * (W + random.uniform(0.1, 1.2)), h * 0.6), (random.uniform(0.8, 1.9), random.uniform(0.6, 1.3), random.uniform(0.5, 1.3)),
                         A.piedra([random.uniform(84, 112)] * 2 + [86]), i + sg * 31 + lado * 57)
    if c.get("peñas"):
        # los dos peñascos de esquisto que aprietan el arco del Ramble
        for sg in (-1, 1):
            for i in range(9):
                s = sg * (L / 2 + 0.2 + random.random() * 1.8)
                roca(M, A, (s, random.uniform(-W - 1.6, W + 1.6), random.uniform(0.3, H * 0.75)),
                     (random.uniform(0.8, 1.5), random.uniform(0.7, 1.4), random.uniform(0.8, 1.9)), A.piedra([random.uniform(92, 120)] * 2 + [92]), i + 31 * sg)
    if c.get("balcones"):
        tm, tp = A.piedra(c["tono_moldura"]), A.piedra(c["tono_pretil"])
        for lado in (-1, 1):
            for sg in (-1, 1):
                x = sg * (luz + c.get("dovela", 0.5) + 0.85)
                zb = H + 0.06
                # planta semioctogonal volada sobre ménsulas
                planta = [(x - 1.35, 0.0), (x - 0.75, 0.95), (x + 0.75, 0.95), (x + 1.35, 0.0)]
                for k, (dz, f) in enumerate(((-0.95, 0.35), (-0.6, 0.62), (-0.32, 0.85), (-0.12, 1.06))):
                    pl = [(x + (s - x) * f, o * f) for s, o in planta]
                    z0, z1 = H + dz, H + [-0.6, -0.32, -0.12, 0.08][k]
                    arr = [(s, lado * (W + o), z1) for s, o in pl]
                    aba = [(s, lado * (W + o), z0) for s, o in pl]
                    M.cara(arr, (0, 0, 1), "piedra", tm)
                    M.cara(aba, (0, 0, -1), "piedra", tm)
                    for i in range(3):
                        M.cara([aba[i], aba[i + 1], arr[i + 1], arr[i]], (((pl[i][0] + pl[i + 1][0]) / 2) - x, lado * 1.0, 0), "piedra", tm)
                for i in range(3):
                    (s0, o0), (s1, o1) = planta[i], planta[i + 1]
                    n = 3
                    for k in range(n + 1):
                        f = k / n
                        M.torno(s0 + (s1 - s0) * f, lado * (W + o0 + (o1 - o0) * f - 0.06), zb, [(0.07, 0), (0.05, 0.1), (0.085, 0.3), (0.045, 0.62), (0.07, 0.72)], "piedra", tp, 6)
                    p, q = (s0, lado * (W + o0 - 0.06), zb + 0.80), (s1, lado * (W + o1 - 0.06), zb + 0.80)
                    M.tubo([p, q], 0.11, "piedra", tp, 4, mugre=0.9, tapas=True)
                for s, o in planta:
                    M.bloque(s - 0.13, s + 0.13, lado * (W + o - 0.2), lado * (W + o + 0.07), H, H + 1.0, "piedra", tp, 0.03)


def pine_bank(M, A, a):
    """Puente de fundición de 1861 sobre el camino de herradura; en 1981, tablero de hormigón y pintura saltada con óxido."""
    L, W, luz = a["largo"], a["ancho"] / 2, a["luz"] / 2
    H = a["cota_arriba"] - a["cota_abajo"]
    M.cubierta = 99
    random.seed(1861)
    pintura = A.lin([182, 172, 148])
    sucia = A.lin([132, 118, 96])
    oxido = A.lin([118, 68, 40])

    def col():
        r = random.random()
        return oxido if r < 0.24 else sucia if r < 0.5 else pintura

    cub = lambda s: H + 1.15 * max(0, 1 - (s / (L / 2)) ** 2)
    rib = A.curva("seg", luz, 0.6, a["alto"] - 0.6, 32)
    xs = [-L / 2 + L * i / 40 for i in range(41)]
    ts = [-W, 0.0, W]
    M.rejilla([[(s, t, cub(s) + (0.03 if t == 0 else 0)) for t in ts] for s in xs], lambda m: (0, 0, 1), "suelo", A.lin([150, 146, 136]), mugre=0.6)
    M.rejilla([[(s, t, cub(s) - 0.18) for t in ts] for s in xs], lambda m: (0, 0, -1), "hierro", sucia)
    for lado in (-1, 1):
        t = lado * (W - 0.06)
        M.tubo([(s, t, z) for s, z in rib], 0.11, "hierro", sucia, 8)
        M.tubo([(s, t, z + 0.24) for s, z in A.curva("seg", luz + 0.2, 0.6, a["alto"] - 0.55, 32)], 0.05, "hierro", pintura)
        for dz in (0.0, -0.22):
            M.tubo([(s, lado * (W + 0.02), cub(s) + dz) for s in xs], 0.06, "hierro", pintura if dz == 0 else sucia)
        # enjutas: montantes y aros que van menguando hacia la clave
        n = 0 if M.lod == 2 else 22
        for i in range(n):
            s = -luz + (i + 0.5) * 2 * luz / n
            z0 = A.interp(rib, s) + 0.1
            z1 = cub(s) - 0.24
            M.tubo([(s, t, z0), (s, t, z1)], 0.025, "hierro", col())
            sm = s + luz / n
            if sm < luz:
                za = A.interp(rib, sm) + 0.1
                zb = cub(sm) - 0.24
                rr = min((zb - za) / 2, luz / n) * 0.92
                if rr > 0.06:
                    M.tubo([(sm + rr * math.cos(6.2832 * j / 12), t, (za + zb) / 2 + rr * math.sin(6.2832 * j / 12)) for j in range(13)], 0.025, "hierro", col(), 5)
        # barandilla gótica: arquillos apuntados cruzados
        hp = 1.05
        tr = lado * (W - 0.03)
        for dz, r in ((0.10, 0.035), (hp, 0.055), (hp - 0.14, 0.022)):
            M.tubo([(s, tr, cub(s) + dz) for s in xs], r, "hierro", pintura)
        paso = 0.30 if M.lod == 0 else 0.6
        m = int((L - 1.0) / paso)
        for i in range(m):
            s0 = -L / 2 + 0.5 + i * (L - 1.0) / m
            d = (L - 1.0) / m
            c = col()
            M.tubo([(s0, tr, cub(s0) + 0.1), (s0, tr, cub(s0) + 0.55)], 0.018, "hierro", c, 5)
            if random.random() < 0.05:
                continue
            izq = [(s0 + d * 2 * math.sin(f * 1.5708) * 0.5, tr, cub(s0) + 0.55 + 0.36 * f ** 0.8) for f in [j / 6 for j in range(7)]]
            der = [(s0 + d - d * 2 * math.sin(f * 1.5708) * 0.5, tr, cub(s0 + d) + 0.55 + 0.36 * f ** 0.8) for f in [j / 6 for j in range(7)]]
            M.tubo(izq, 0.014, "hierro", c, 4)
            M.tubo(der, 0.014, "hierro", c, 4)
            if M.lod == 0:
                sm = s0 + d / 2
                M.tubo([(sm + 0.075 * math.cos(6.2832 * j / 10), tr, cub(sm) + 0.32 + 0.075 * math.sin(6.2832 * j / 10)) for j in range(11)], 0.012, "hierro", c, 4)
                M.tubo([(sm, tr, cub(sm) + 0.1), (sm, tr, cub(sm) + 0.245)], 0.012, "hierro", c, 4)
        for sg in (-1, 1):
            for s in (sg * (L / 2 - 0.35), sg * (luz + 0.55)):
                M.torno(s, lado * (W - 0.02), cub(s) - 0.05, [(0.17, 0), (0.17, 0.22), (0.11, 0.28), (0.10, 1.12), (0.17, 1.18), (0.17, 1.24), (0.08, 1.3),
                                                            (0.13, 1.42), (0.06, 1.52), (0.0, 1.62)], "hierro", col(), 8)
    # estribos de sillería
    for sg in (-1, 1):
        t_ = A.piedra([118, 110, 96])
        z = -0.4
        fila = 0
        while z < H - 0.1:
            h = random.uniform(0.34, 0.42)
            z1 = min(z + h, cub(sg * (luz + 1)) - 0.22)
            s = luz - 0.02
            while s < L / 2:
                ls = min(random.uniform(0.6, 1.1) * (0.6 if s == luz - 0.02 and fila % 2 else 1.0), L / 2 - s)
                for tc in (-W - 0.1, W - 0.45):
                    v = random.uniform(0.75, 1.18)
                    M.bloque(min(sg * s, sg * (s + ls)) + 0.008, max(sg * s, sg * (s + ls)) - 0.008, tc, tc + 0.55, z + 0.008, z1 - 0.008, "piedra",
                             [k * v for k in t_], 0.03, jit=0.008)
                s += ls
            M.bloque(min(sg * luz, sg * L / 2), max(sg * luz, sg * L / 2), -W + 0.2, W - 0.2, z, z1, "piedra", [k * 0.6 for k in t_], 0.0)
            z += h
            fila += 1


def oak(M, A, a):
    """Oak Bridge en 1981: pasarela de 1935 de acero y madera pintada oscura, en celosía de aros, muy estropeada."""
    L, W, luz = a["largo"], a["ancho"] / 2, a["luz"] / 2
    H = a["cota_arriba"] - a["cota_abajo"]
    M.cubierta = 99
    random.seed(1935)
    mad = A.lin([104, 92, 76])
    acero = A.lin([52, 50, 44])
    cub = lambda s: H + 0.35 * max(0, 1 - (s / (L / 2)) ** 2)
    n = int(L / 0.19)
    for i in range(n):
        s = -L / 2 + i * L / n
        if random.random() < 0.012:
            continue  # tabla perdida
        v = random.uniform(0.7, 1.15)
        h = cub(s) + random.uniform(-0.008, 0.008)
        M.bloque(s + 0.006, s + L / n - 0.006, -W + 0.05 + random.uniform(-0.03, 0.03), W - 0.05 + random.uniform(-0.03, 0.03), h - 0.07, h, "madera",
                 [k * v for k in mad], 0.008)
    xs = [-L / 2 + L * i / 30 for i in range(31)]
    pilas = (-luz * 0.36, luz * 0.36)
    for lado in (-1, 1):
        t = lado * (W - 0.08)
        M.tubo([(s, t, cub(s) - 0.16) for s in xs], 0.11, "hierro", acero, 4)
        for s0, s1 in ((-luz, pilas[0]), (pilas[0], pilas[1]), (pilas[1], luz)):
            c = (s0 + s1) / 2
            arc = A.curva("seg", (s1 - s0) / 2 - 0.15, 0.55, a["alto"] - 0.75, 14)
            M.tubo([(s + c, t, z) for s, z in arc], 0.08, "hierro", acero, 6)
            for sg in (-1, 1):
                x = c + sg * ((s1 - s0) / 2 - 0.55)
                za, zb = A.interp(arc, x - c) + 0.1, cub(x) - 0.3
                r = (zb - za) / 2
                if r > 0.08 and M.lod < 2:
                    M.tubo([(x + r * math.cos(6.2832 * j / 14), t, za + r + r * math.sin(6.2832 * j / 14)) for j in range(15)], 0.035, "hierro", acero, 5)
        hp = 1.05
        m = int(L / 1.25)
        for i in range(m + 1):
            s = -L / 2 + 0.08 + i * (L - 0.16) / m
            M.bloque(s - 0.07, s + 0.07, lado * (W - 0.02), lado * (W + 0.12), cub(s) - 0.25, cub(s) + hp + random.uniform(-0.03, 0.02), "madera", mad, 0.015)
            if i < m and M.lod < 2:
                d = (L - 0.16) / m
                if random.random() > 0.12:
                    M.tubo([(s, lado * (W + 0.05), cub(s) + 0.15), (s + d, lado * (W + 0.05), cub(s + d) + hp - 0.2)], 0.028, "madera", mad, 4)
                if random.random() > 0.12:
                    M.tubo([(s, lado * (W + 0.05), cub(s) + hp - 0.2), (s + d, lado * (W + 0.05), cub(s + d) + 0.15)], 0.028, "madera", mad, 4)
        for dz, r in ((0.13, 0.045), (hp - 0.18, 0.04), (hp, 0.075)):
            M.tubo([(s, lado * (W + 0.05), cub(s) + dz) for s in xs], r, "madera", mad, 4, tapas=True)
    for s in (*pilas, -luz - 0.15, luz + 0.15):
        for t in (-W + 0.2, W - 0.2):
            M.torno(s, t, -1.0, [(0.16, 0), (0.15, cub(s) + 0.85)], "hierro", acero, 8)
        M.tubo([(s, -W + 0.2, 0.35), (s, W - 0.2, cub(s) - 0.3)], 0.045, "hierro", acero, 5)
    for sg in (-1, 1):
        for i in range(9):
            roca(M, A, (sg * (L / 2 - 0.5 + random.random() * 1.4), random.uniform(-W - 1.2, W + 1.2), random.uniform(0.0, H - 0.7)),
                 (random.uniform(0.6, 1.2), random.uniform(0.6, 1.1), random.uniform(0.45, 0.9)), A.piedra([98, 94, 84]), i + 40 * sg)


def tronco(M, A, pts, r, col):
    """Rama con corteza: tubo algo torcido."""
    q = []
    for (p0, p1) in zip(pts, pts[1:]):
        for i in range(4):
            f = i / 4
            q.append(tuple(p0[k] + (p1[k] - p0[k]) * f + (random.uniform(-r, r) * 0.35 if 0 < i else 0) for k in range(3)))
    q.append(pts[-1])
    M.tubo(q, r, "madera", col, 7, mugre=1.0, tapas=True)


def gill(M, A, a):
    """Puente rústico de ramas sobre The Gill."""
    L, W = a["largo"], a["ancho"] / 2
    H = a["cota_arriba"] - a["cota_abajo"]
    M.cubierta = 99
    random.seed(7)
    mad = A.lin([98, 82, 64])
    cub = lambda s: H + 0.28 * max(0, 1 - (s / (L / 2)) ** 2)
    s = -L / 2
    while s < L / 2:
        d = random.uniform(0.17, 0.26)
        v = random.uniform(0.7, 1.15)
        M.bloque(s + 0.008, s + d - 0.008, -W + random.uniform(-0.08, 0.05), W + random.uniform(-0.05, 0.08), cub(s) - 0.09, cub(s) + random.uniform(-0.012, 0.012),
                 "madera", [k * v for k in mad], 0.02)
        s += d
    for t in (-W + 0.25, W - 0.25):
        tronco(M, A, [(-L / 2 - 0.3, t, cub(-L / 2) - 0.25), (0, t, cub(0) - 0.25), (L / 2 + 0.3, t, cub(L / 2) - 0.25)], 0.16, mad)
    for t in (-W - 0.02, W + 0.02):
        tronco(M, A, [(-L / 2, t, -0.1), (-L / 4, t, H * 0.55), (0, t, H * 0.78), (L / 4, t, H * 0.55), (L / 2, t, -0.1)], 0.12, mad)
        for f in (-0.34, -0.18, 0.0, 0.18, 0.34):
            tronco(M, A, [(f * L, t, H * (0.78 - 2.2 * f * f)), (f * L * 1.1, t, cub(f * L) - 0.12)], 0.05, mad)
    for lado in (-1, 1):
        t = lado * (W - 0.04)
        n = 6
        xs = [-L / 2 + 0.2 + i * (L - 0.4) / n for i in range(n + 1)]
        for x in xs:
            tronco(M, A, [(x, t, cub(x) - 0.4), (x + random.uniform(-0.08, 0.08), t + random.uniform(-0.06, 0.06), cub(x) + 1.12)], 0.09, mad)
        for i in range(n):
            x0, x1 = xs[i], xs[i + 1]
            m = (x0 + x1) / 2
            tronco(M, A, [(x0 - 0.15, t, cub(x0) + 1.0), (m, t, cub(m) + 1.02 + random.uniform(-0.05, 0.08)), (x1 + 0.15, t, cub(x1) + 1.0)], 0.07, mad)
            if M.lod < 2:
                tronco(M, A, [(x0, t, cub(x0) + 0.15), (m + random.uniform(-0.2, 0.2), t, cub(m) + 0.6), (x1, t, cub(x1) + 0.92)], 0.04, mad)
                tronco(M, A, [(x0, t, cub(x0) + 0.92), (m, t, cub(m) + 0.45), (x1, t, cub(x1) + 0.15)], 0.04, mad)
    for sg in (-1, 1):
        for i in range(22):
            roca(M, A, (sg * (L / 2 - 0.4 + random.random() * 1.6), random.uniform(-W - 0.8, W + 0.8), random.uniform(-0.2, H - 0.6)),
                 (random.uniform(0.5, 1.0), random.uniform(0.5, 0.9), random.uniform(0.4, 0.75)), A.piedra([92, 88, 78]), i + 9 * sg)


def ramble(M, A, a):
    """Arco de piedra sin labrar del Ramble: un paso de metro y medio entre dos macizos de roca."""
    W, luz = a["ancho"] / 2, a["luz"] / 2
    alto = a["alto"]
    H = a["cota_arriba"] - a["cota_abajo"]
    M.cubierta = 99
    random.seed(12)
    r = luz * 1.25
    hs = alto - r
    col = lambda: A.piedra([random.uniform(88, 118), random.uniform(84, 108), random.uniform(72, 94)])
    cam = A.curva("eli", luz, hs, r, 24, 2.0)
    nt = int(2 * W / 0.5)
    for lado in range(nt):
        t = -W + (lado + 0.5) * 2 * W / nt
        ds = A.desplaza(cam, 0.55)
        pin, _ = A.recorre(cam, 9)
        pex = A.desplaza(pin, 0.62)
        del ds
        for i in range(9):
            s = (pin[i][0] + pin[i + 1][0] + pex[i][0] + pex[i + 1][0]) / 4
            z = (pin[i][1] + pin[i + 1][1] + pex[i][1] + pex[i + 1][1]) / 4
            roca(M, A, (s, t + random.uniform(-0.08, 0.08), z), (0.33, 2 * W / nt * 0.62, 0.33), col(), i + lado * 17)
    for sg in (-1, 1):
        z = -0.2
        while z < H - 0.2:
            h = random.uniform(0.4, 0.8)
            abre = luz + (0.42 if z < hs else 0.9)
            s = abre
            while s < a["largo"] / 2 + 0.8:
                l = random.uniform(0.6, 1.4)
                for t in (-W + 0.5, W - 0.5):
                    roca(M, A, (sg * (s + l / 2), t + random.uniform(-0.25, 0.25), z + h / 2), (l * 0.56, random.uniform(0.55, 0.85), h * 0.6), col(),
                         s * 7 + z * 13 + t + sg)
                s += l
            z += h * 0.9
    xs = [-a["largo"] / 2 + a["largo"] * i / 10 for i in range(11)]
    M.rejilla([[(s, t, H + 0.02) for t in (-W * 0.6, 0, W * 0.6)] for s in xs], lambda m: (0, 0, 1), "suelo", A.lin([124, 108, 86]), mugre=0.7)


def especial(M, a, A):
    {"PineBank": pine_bank, "Oak": oak, "GillRustico": gill, "RambleArch": ramble}[a["nombre"]](M, A, a)
