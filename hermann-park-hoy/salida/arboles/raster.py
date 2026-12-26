"""Pintor por software (numba) para las tarjetas de lejos y para mirar los árboles sin abrir Blender ni el navegador."""
import numpy as np
from numba import njit

SOL_ACIMUT, SOL_ALTURA = 243.0, 39.0          # 6 de septiembre de 1980, 16:00


def dir_sol():
    a, h = np.radians(SOL_ACIMUT), np.radians(SOL_ALTURA)
    return np.array((np.sin(a) * np.cos(h), np.cos(a) * np.cos(h), np.sin(h)))


@njit(cache=True, fastmath=True)
def _pinta(X, Y, D, IW, UV, VC, VN, T, B, tc, tn, W, H, corte, zb, col, nor, mad):
    th, tw = tc.shape[0], tc.shape[1]
    nh, nw = tn.shape[0], tn.shape[1]
    for t in range(X.shape[0]):
        x0, x1, x2 = X[t, 0], X[t, 1], X[t, 2]
        y0, y1, y2 = Y[t, 0], Y[t, 1], Y[t, 2]
        if IW[t, 0] <= 0 or IW[t, 1] <= 0 or IW[t, 2] <= 0:
            continue
        ar = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)
        if abs(ar) < 1e-9:
            continue
        ax, bx = max(0, int(np.ceil(min(x0, x1, x2) - .5))), min(W - 1, int(np.floor(max(x0, x1, x2) - .5)))
        ay, by = max(0, int(np.ceil(min(y0, y1, y2) - .5))), min(H - 1, int(np.floor(max(y0, y1, y2) - .5)))
        for py in range(ay, by + 1):
            fy = py + .5
            for px in range(ax, bx + 1):
                fx = px + .5
                w0 = ((x1 - fx) * (y2 - fy) - (x2 - fx) * (y1 - fy)) / ar
                w1 = ((x2 - fx) * (y0 - fy) - (x0 - fx) * (y2 - fy)) / ar
                w2 = 1.0 - w0 - w1
                if w0 < 0 or w1 < 0 or w2 < 0:
                    continue
                d = w0 * D[t, 0] + w1 * D[t, 1] + w2 * D[t, 2]
                if d >= zb[py, px]:
                    continue
                q0, q1, q2 = w0 * IW[t, 0], w1 * IW[t, 1], w2 * IW[t, 2]
                s = q0 + q1 + q2
                q0 /= s
                q1 /= s
                q2 /= s
                u = q0 * UV[t, 0, 0] + q1 * UV[t, 1, 0] + q2 * UV[t, 2, 0]
                v = q0 * UV[t, 0, 1] + q1 * UV[t, 1, 1] + q2 * UV[t, 2, 1]
                i, j = min(th - 1, max(0, int(v * th))), min(tw - 1, max(0, int(u * tw)))
                if tc[i, j, 3] < corte:
                    continue
                zb[py, px] = d
                for k in range(3):
                    col[py, px, k] = tc[i, j, k] * (q0 * VC[t, 0, k] + q1 * VC[t, 1, k] + q2 * VC[t, 2, k])
                mad[py, px] = q0 * VC[t, 0, 3] + q1 * VC[t, 1, 3] + q2 * VC[t, 2, 3]
                i, j = min(nh - 1, max(0, int(v * nh))), min(nw - 1, max(0, int(u * nw)))
                a, b, c = tn[i, j, 0], tn[i, j, 1], tn[i, j, 2]
                n0 = q0 * VN[t, 0, 0] + q1 * VN[t, 1, 0] + q2 * VN[t, 2, 0]
                n1 = q0 * VN[t, 0, 1] + q1 * VN[t, 1, 1] + q2 * VN[t, 2, 1]
                n2 = q0 * VN[t, 0, 2] + q1 * VN[t, 1, 2] + q2 * VN[t, 2, 2]
                n0, n1, n2 = n0 * c + T[t, 0] * a + B[t, 0] * b, n1 * c + T[t, 1] * a + B[t, 1] * b, n2 * c + T[t, 2] * a + B[t, 2] * b
                m = 1.0 / max(1e-6, (n0 * n0 + n1 * n1 + n2 * n2) ** .5)
                nor[py, px, 0], nor[py, px, 1], nor[py, px, 2] = n0 * m, n1 * m, n2 * m


def mips(a, n=5):
    """Niveles de un atlas en [0, 1] lineal; el alfa se compensa para no perder cobertura."""
    out = [a.astype(np.float32)]
    for _ in range(n):
        b = out[-1]
        b = (b[0::2, 0::2] + b[1::2, 0::2] + b[0::2, 1::2] + b[1::2, 1::2]) / 4
        out.append(b)
    return out


def lineal(c):
    return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)


def srgb(c):
    c = np.clip(c, 0, 1)
    return np.where(c <= .0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - .055)


class Atlas:
    def __init__(self, color, normal=None, niveles=5):
        c = color.astype(np.float32) / 255
        if c.shape[2] == 3:
            c = np.dstack([c, np.ones(c.shape[:2], np.float32)])
        c[..., :3] = lineal(c[..., :3])
        self.c = mips(c, niveles)
        n = np.zeros((8, 8, 3), np.float32) + (0, 0, 1) if normal is None else normal.astype(np.float32) / 127.5 - 1
        self.n = mips(n.astype(np.float32), min(niveles, 4) if normal is not None else 0)


class Camara:
    """Perspectiva (fov horizontal en grados) u ortográfica (`ancho` en metros). `mira` y `ojo` en ejes del juego."""

    def __init__(self, ojo, mira, w, h, fov=None, ancho=None, arriba=(0, 0, 1)):
        self.ojo, self.w, self.h, self.ancho = np.array(ojo, float), w, h, ancho
        f = np.array(mira, float) - self.ojo
        self.f = f / np.linalg.norm(f)
        r = np.cross(self.f, arriba)
        self.r = r / np.linalg.norm(r)
        self.u = np.cross(self.r, self.f)
        self.k = None if fov is None else w / 2 / np.tan(np.radians(fov) / 2)

    def proyecta(self, P):
        q = P - self.ojo
        x, y, z = q @ self.r, q @ self.u, q @ self.f
        if self.k:
            iw = np.where(z > .05, 1 / np.maximum(z, .05), -1)
            return self.w / 2 + self.k * x * iw, self.h / 2 - self.k * y * iw, z, iw
        e = self.w / self.ancho
        return self.w / 2 + e * x, self.h / 2 - e * y, z, np.ones_like(z)


def pinta(partes, cam, atlas, nivel=0, corte=.40, fuerza=.8):
    """partes: [(P, N, UV, C4, T)] -> color lineal sin luz, normal, madera, profundidad (inf donde no hay nada)."""
    W, H = cam.w, cam.h
    zb = np.full((H, W), np.inf, np.float32)
    col, nor, mad = np.zeros((H, W, 3), np.float32), np.zeros((H, W, 3), np.float32), np.ones((H, W), np.float32)
    tc = atlas.c[min(nivel, len(atlas.c) - 1)]
    tn = atlas.n[min(max(0, nivel - 1), len(atlas.n) - 1)].copy()
    tn[..., :2] *= fuerza
    for P, N, UV, C, T in partes:
        X, Y, D, IW = cam.proyecta(np.asarray(P, float))
        p, uv = P[T], UV[T]
        e1, e2 = p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]
        d1, d2 = uv[:, 1] - uv[:, 0], uv[:, 2] - uv[:, 0]
        det = d1[:, 0] * d2[:, 1] - d2[:, 0] * d1[:, 1]
        det = np.where(np.abs(det) < 1e-12, 1e-12, det)[:, None]
        ta = (e1 * d2[:, 1:2] - e2 * d1[:, 1:2]) / det
        bi = -(e2 * d1[:, 0:1] - e1 * d2[:, 0:1]) / det           # el verde del mapa va hacia arriba en la imagen (v baja)
        ta /= np.maximum(np.linalg.norm(ta, axis=1, keepdims=True), 1e-9)
        bi /= np.maximum(np.linalg.norm(bi, axis=1, keepdims=True), 1e-9)
        _pinta(X[T].astype(np.float32), Y[T].astype(np.float32), D[T].astype(np.float32), IW[T].astype(np.float32), uv.astype(np.float32),
               C[T].astype(np.float32), N[T].astype(np.float32), ta.astype(np.float32), bi.astype(np.float32), tc, tn, W, H, corte, zb, col, nor, mad)
    return col, nor, mad, zb


def vista(partes, cam, atlas, nivel=0, ss=2, exposicion=1.0, cielo=(.36, .55, .86), sombra_px=1400, suelo=(.45, .44, .42)):
    """Imagen sRGB (uint8) con sol, cielo y sombra propia, parecida a lo que hace el sombreador HOJA."""
    c2 = Camara(cam.ojo, cam.ojo + cam.f, cam.w * ss, cam.h * ss, ancho=cam.ancho)
    c2.r, c2.u, c2.f = cam.r, cam.u, cam.f
    c2.k = cam.k * ss if cam.k else None
    col, nor, mad, z = pinta(partes, c2, atlas, nivel)
    L = dir_sol()
    todo = np.concatenate([p[0] for p in partes])
    cen = (todo.min(0) + todo.max(0)) / 2
    rad = np.linalg.norm(todo.max(0) - todo.min(0)) / 2 + .5
    cs = Camara(cen + L * rad * 2, cen, sombra_px, sombra_px, ancho=2 * rad)
    zs = pinta(partes, cs, atlas, min(4, nivel + 1), .33)[3]
    hay = np.isfinite(z)
    yy, xx = np.nonzero(hay)
    zz = z[hay]
    if c2.k:
        dx, dy = (xx + .5 - c2.w / 2) / c2.k * zz, -(yy + .5 - c2.h / 2) / c2.k * zz
        P = c2.ojo + dx[:, None] * c2.r + dy[:, None] * c2.u + zz[:, None] * c2.f
        V = c2.ojo - P
        V /= np.linalg.norm(V, axis=1, keepdims=True)
    else:
        e = c2.w / c2.ancho
        P = c2.ojo + ((xx + .5 - c2.w / 2) / e)[:, None] * c2.r - ((yy + .5 - c2.h / 2) / e)[:, None] * c2.u + zz[:, None] * c2.f
        V = np.broadcast_to(-c2.f, P.shape)
    X, Y, D, _ = cs.proyecta(P + L * .06)
    s = np.zeros(len(P))
    for ox, oy in ((-.7, -.7), (.7, -.7), (-.7, .7), (.7, .7)):
        i, j = np.clip((Y + oy).astype(int), 0, sombra_px - 1), np.clip((X + ox).astype(int), 0, sombra_px - 1)
        s += (zs[i, j] > D - .05) / 4
    n, a, m = nor[hay], col[hay], mad[hay]
    nl = n @ L
    dif = np.where(m > .5, np.clip((nl + .25) / 1.25, 0, 1), np.clip(nl, 0, 1))
    sol = np.array((1.0, .93, .82)) * 5.2
    amb = np.array(cielo) * (.9 + .7 * n[:, 2:3]) + np.array(suelo) * .75 * (1 - n[:, 2:3]) * .8
    h = V + L
    h /= np.linalg.norm(h, axis=1, keepdims=True)
    br = .035 * np.clip((n * h).sum(1), 0, 1) ** 22 * np.clip(nl, 0, 1) * (m > .5)
    atras, mira = np.clip(.35 - nl, 0, 1), np.clip(-(V @ L), 0, 1) ** 6
    luz = a * (amb + sol * (dif * s)[:, None]) / np.pi + sol * (br * s)[:, None] + \
        a * np.array((1.15, 1.1, .6)) * sol * (s * .8 * (atras * .55 + mira * 1.4) * (m > .5))[:, None] / np.pi
    img = np.zeros((c2.h, c2.w, 3), np.float32)
    grad = np.linspace(0, 1, c2.h)[:, None]
    img[:] = (np.array((.30, .47, .78)) * (1 - grad) + np.array((.62, .74, .88)) * grad)[:, None, :]
    img[hay] = luz * exposicion
    img = img.reshape(cam.h, ss, cam.w, ss, 3).mean((1, 3))
    x = img * 1.05
    x = (x * (2.51 * x + .03)) / (x * (2.43 * x + .59) + .14)             # curva de película
    return (srgb(x) * 255).astype(np.uint8)
