"""Animales modelados a mano donde el modelo libre no valía: caimán chino, león marino y flamenco (gen/animales/*.npz)."""
import numpy as np

SAL = "D:/dev/hermann-park-1994/salida/zoo/gen/animales/"


def lin(h):
    c = np.array([int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)])
    return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)


class Bicho:
    def __init__(self):
        self.V, self.F, self.C, self.r = [], [], [], np.random.default_rng(7)

    def tubo(self, puntos, radios, color, vientre=None, n=10, moteado=.12):
        """Tubo de secciones elípticas: puntos (x, y, z) del eje y radios (ancho, alto)."""
        p = np.array(puntos, float)
        d = np.gradient(p, axis=0)
        d /= np.linalg.norm(d, axis=1, keepdims=True)
        ref = np.array([0, 1.0, 0])
        u = np.cross(ref, d)                                   # hacia arriba de la sección
        u /= np.linalg.norm(u, axis=1, keepdims=True)
        v = np.cross(d, u)
        t = np.linspace(0, 2 * np.pi, n, endpoint=False)
        base = len(self.V)
        for i, (ry, rz) in enumerate(radios):
            self.V += list(p[i] + np.cos(t)[:, None] * u[i] * rz + np.sin(t)[:, None] * v[i] * ry)
        caras = []
        for i in range(len(p) - 1):
            for k in range(n):
                a, b = base + i * n + k, base + i * n + (k + 1) % n
                caras += [(a, b, b + n), (a, b + n, a + n)]
        for i, fin in ((0, False), (len(p) - 1, True)):
            c = len(self.V)
            self.V.append(p[i])
            for k in range(n):
                a, b = base + i * n + k, base + i * n + (k + 1) % n
                caras.append((c, a, b) if not fin else (c, b, a))
        V = np.array(self.V)
        ejez = p[:, 2].mean()
        for f in caras:
            P = V[list(f)]
            nn = np.cross(P[1] - P[0], P[2] - P[0])
            centro = P.mean(0)
            cerca = p[np.argmin(np.linalg.norm(p - centro, axis=1))]
            if nn @ (centro - cerca) < 0:
                f = (f[0], f[2], f[1])
            col = lin(vientre if vientre and centro[2] < cerca[2] - .2 * rz else color) * (1 + self.r.uniform(-moteado, moteado))
            self.F.append(f)
            self.C.append(np.tile(col, (3, 1)))

    def guarda(self, nombre):
        np.savez_compressed(SAL + nombre + ".npz", V=np.array(self.V), F=np.array(self.F), C=np.array(self.C))
        print(nombre, len(self.F))


# caimán chino (x: largo, unos 1,7 m)
b = Bicho()
b.tubo([(-.85, .1, .03), (-.6, .02, .06), (-.35, -.02, .1), (-.1, 0, .14), (.2, 0, .14), (.42, 0, .12), (.55, 0, .11), (.68, 0, .085), (.85, 0, .075)],
       [(.008, .012), (.03, .045), (.06, .065), (.13, .085), (.14, .09), (.08, .065), (.085, .055), (.05, .032), (.035, .025)], "#3b4230", "#b7ab82", moteado=.25)
for x in np.linspace(-.55, .3, 15):
    for y in (-.035, .035):
        alto = .175 if x > -.2 else .12
        b.tubo([(x, y, alto + .035), (x + .025, y, alto + .075)], [(.012, .02), (.002, .002)], "#2c3224", n=4)
for x, y in ((.3, .13), (.3, -.13), (-.22, .12), (-.22, -.12)):
    s = np.sign(y)
    b.tubo([(x, y * .7, .1), (x - .03, y + s * .06, .075), (x + .05, y + s * .09, .02)], [(.04, .04), (.03, .03), (.035, .012)], "#3b4230", n=6)
for y in (-.045, .045):
    b.tubo([(.53, y, .155), (.57, y, .175)], [(.025, .025), (.012, .012)], "#4d5238", n=6)
b.guarda("caiman")

# león marino sentado sobre las aletas
b = Bicho()
b.tubo([(-.95, 0, .06), (-.7, 0, .14), (-.35, 0, .25), (0, 0, .34), (.3, 0, .5), (.46, 0, .76), (.55, 0, .98), (.66, 0, 1.08), (.8, 0, 1.08), (.93, 0, 1.05)],
       [(.05, .04), (.13, .11), (.24, .22), (.3, .29), (.27, .27), (.17, .18), (.12, .13), (.13, .12), (.08, .075), (.028, .028)], "#4a3a30", n=14, moteado=.08)
for s in (-1, 1):
    b.tubo([(.25, s * .2, .4), (.34, s * .34, .17), (.55, s * .46, .03)], [(.1, .06), (.075, .04), (.09, .012)], "#382c25", n=8)
    b.tubo([(-.9, s * .03, .06), (-1.1, s * .14, .03), (-1.24, s * .2, .02)], [(.04, .03), (.07, .015), (.09, .006)], "#382c25", n=8)
    b.tubo([(.78, s * .085, 1.13), (.8, s * .1, 1.135)], [(.015, .015), (.008, .008)], "#0c0a09", n=6)
    b.tubo([(.64, s * .11, 1.15), (.57, s * .15, 1.17)], [(.018, .018), (.004, .004)], "#382c25", n=5)
b.tubo([(.91, 0, 1.075), (.95, 0, 1.075)], [(.028, .022), (.015, .012)], "#120e0c", n=6)
b.guarda("leon_marino")

# flamenco chileno (x: hacia delante; unos 1,1 m)
b = Bicho()
rosa, claro = "#e58a72", "#efb09c"
b.tubo([(-.3, 0, .66), (-.18, 0, .69), (0, 0, .7), (.14, 0, .69), (.21, 0, .7)], [(.012, .015), (.09, .09), (.13, .13), (.09, .1), (.035, .04)], rosa, moteado=.08)
b.tubo([(.17, 0, .73), (.29, 0, .78), (.3, 0, .9), (.22, 0, .99), (.23, 0, 1.08), (.3, 0, 1.11)], [(.035, .035), (.025, .025), (.022, .022), (.02, .02), (.022, .022), (.035, .035)], claro, n=8, moteado=.04)
b.tubo([(.29, 0, 1.11), (.35, 0, 1.11)], [(.04, .04), (.028, .028)], claro, n=8)
b.tubo([(.34, 0, 1.11), (.39, 0, 1.085)], [(.022, .024), (.016, .018)], "#e9d8c8", n=6)
b.tubo([(.385, 0, 1.09), (.41, 0, 1.04), (.405, 0, 1.0)], [(.017, .018), (.012, .012), (.004, .004)], "#1a1614", n=6)
for y, pie in ((-.05, 0), (.05, 1)):
    if pie:
        b.tubo([(0, y, .62), (-.04, y, .36), (.01, y, .02)], [(.017, .017), (.012, .012), (.01, .01)], "#b8a49a", n=6)
        b.tubo([(.0, y, .012), (.09, y, .008)], [(.035, .008), (.045, .005)], "#c06a72", n=6)
    else:
        b.tubo([(0, y, .62), (.08, y, .45), (-.09, y, .46)], [(.017, .017), (.013, .013), (.009, .009)], "#b8a49a", n=6)
b.guarda("flamenco")
