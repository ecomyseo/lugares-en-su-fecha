"""Cada árbol, el suyo: tronco y ramas retorcidas de roble que llegan a los puntos LiDAR de su copa."""
import numpy as np
from mathutils import Vector, noise


def _grupos(a, k, semilla):
    """k-medias sencillo; devuelve la etiqueta de cada punto."""
    r = np.random.default_rng(semilla)
    centros = a[r.choice(len(a), k, replace=False)]
    for _ in range(9):
        eti = ((a[:, None, :] - centros[None, :, :]) ** 2).sum(axis=2).argmin(axis=1)
        for i in range(k):
            if (eti == i).any():
                centros[i] = a[eti == i].mean(axis=0)
    return eti


def _retorcer(pts, rads, fuerza):
    for i in range(2, len(pts) - 1):
        pts[i] = pts[i] + noise.noise_vector(pts[i] * 0.9) * (rads[i] * fuerza + 0.05)
    return pts


def _cercano(pts, p):
    return min(range(len(pts)), key=lambda i: (pts[i] - p).length_squared)


def calcado(c, puntos, tronco, ramas, catmull, rng, semilla):
    """Árbol calcado de foto: tronco y ramas principales con su trazo y grosor; el ramaje fino llega a la copa LiDAR."""
    liso = c["especie"] in ("platano", "magnolia")
    pts = [Vector(p[:3]) for p in c["tronco"]]
    rads = [max(p[3], 0.03) for p in c["tronco"]]
    pts = [pts[0] + Vector((0, 0, -0.1))] + pts
    rads = [rads[0] * 1.08] + rads
    # la cruz no acaba cortada: el tronco sigue un poco hacia donde salen las ramas
    medio = sum((Vector(rama[1][:3]) for rama in c["ramas"]), Vector()) / len(c["ramas"])
    pts.append(pts[-1].lerp(medio, 0.6))
    rads.append(rads[-1] * 0.5)
    a, r = catmull(pts, rads, 0.2)
    tronco.tubo(a, r, 24, nudos=0.05 if liso else 0.11, raices=0.22)
    apoyos = [(q, rr) for q, rr in zip(a, r) if q.z > 2.0]
    for rama in c["ramas"]:
        pts = [Vector(p[:3]) for p in rama]
        rads = [max(p[3], 0.02) for p in rama]
        # la rama nace dentro del tronco, sin hueco
        dentro = min(a[:len(a) - 3], key=lambda q: (q - (pts[0] - Vector((0, 0, 0.9)))).length)
        pts = [dentro] + pts
        rads = [min(rads[0] * 1.25, c["tronco"][-1][3] * 0.85)] + rads
        la, lr = catmull(pts, rads, 0.25)
        for i in range(2, len(la)):
            la[i] = la[i] + noise.noise_vector(la[i] * 0.9) * (lr[i] * 0.25)
        ramas.tubo(la, lr, 14, nudos=0.04 if liso else 0.09)
        apoyos += list(zip(la[2:], lr[2:]))
    if not apoyos:
        apoyos = [(a[-1], r[-1])]
    if not len(puntos):
        return
    nube = np.array(puntos, float)
    k = min(len(nube), min(60, max(4, len(nube) // 30)))
    eti = _grupos(nube.copy(), k, semilla)
    azar = lambda s: Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-0.4, 1))) * s
    orden = sorted(range(k), key=lambda j: min((Vector(nube[eti == j].mean(axis=0)) - q).length for q, _ in apoyos) if (eti == j).any() else 0)
    for j in orden:
        suyos = nube[eti == j]
        if not len(suyos):
            continue
        s = Vector(suyos.mean(axis=0))
        # arranca del apoyo más cercano por debajo del destino
        q, rq = min(apoyos, key=lambda o: (o[0] - s).length + max(0.0, o[0].z - s.z) * 1.5)
        dist = (s - q).length
        if dist < 0.3:
            continue
        r0 = min(rq * 0.7, 0.03 + dist * 0.022)
        medio = [q.lerp(s, t) + azar(dist * 0.12) + Vector((0, 0, dist * 0.06)) for t in (0.34, 0.68)]
        sa, sr = catmull([q] + medio + [s], [r0, r0 * 0.66, r0 * 0.42, 0.02], 0.35)
        sa = _retorcer(sa, sr, 1.3)
        ramas.tubo(sa, sr, 8)
        apoyos += list(zip(sa[len(sa) // 3:], sr[len(sa) // 3:]))
        for p in suyos[::6]:
            hoja = Vector(p)
            q2 = sa[_cercano(sa, hoja)]
            if (hoja - q2).length > 0.3:
                ramas.tubo([q2, q2.lerp(hoja, 0.5) + azar(0.22), hoja], [0.02, 0.012, 0.006], 4)


def crear(base, puntos, tronco, ramas, catmull, rng, semilla, recto=False):
    """base: pie del tronco (x, y); puntos: copa en coordenadas absolutas; tronco y ramas: mallas donde dibujar."""
    pie = Vector((base[0], base[1], 0))
    rel = np.array(puntos, float) - (base[0], base[1], 0)
    radio = float(np.percentile(np.hypot(rel[:, 0], rel[:, 1]), 90))
    bajo = float(np.percentile(rel[:, 2], 4))
    alto = float(np.percentile(rel[:, 2], 98))
    grosor = min(0.72, max(0.14, 0.045 * radio + 0.11))
    h_cruz = min(3.8, max(1.5, bajo * 0.75))
    if recto:
        h_cruz = min(alto * 0.6, max(2.5, bajo + 1.0))
    centro = rel.mean(axis=0)
    cruz = pie + Vector((centro[0] * 0.15, centro[1] * 0.15, h_cruz))

    a, r = catmull([pie + Vector((0, 0, -0.15)), pie + Vector((0, 0, 0.3)), pie.lerp(cruz, 0.55) + Vector((0, 0, h_cruz * 0.04)), cruz],
                   [grosor * 1.55, grosor * 1.12, grosor * 0.95, grosor * 0.9], 0.2)
    tronco.tubo(a, r, 20, nudos=0.11, raices=0.25)

    k = min(len(rel), min(8, max(3, int(radio * 0.9) + 1)))
    eti = _grupos(rel * (1, 1, 0.7), k, semilla)
    for i in range(k):
        mios = rel[eti == i]
        if len(mios) < 3:
            continue
        fin = pie + Vector(mios.mean(axis=0))
        d = fin - cruz
        azar = lambda s: Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-0.5, 1))) * s
        p1 = cruz + d * 0.28 + azar(d.length * 0.10) + Vector((0, 0, rng.uniform(0.2, 1.1)))
        p2 = cruz + d * 0.64 + azar(d.length * 0.15)
        la, lr = catmull([cruz - Vector((0, 0, 0.3)), p1, p2, fin], [grosor * 0.66, grosor * 0.46, grosor * 0.29, 0.05], 0.3)
        la = _retorcer(la, lr, 1.1)
        ramas.tubo(la, lr, 12, nudos=0.09)

        k2 = min(len(mios), min(16, max(2, len(mios) // 40)))
        eti2 = _grupos(mios.copy(), k2, semilla + i + 1)
        desde = len(la) // 4
        for j in range(k2):
            suyos = mios[eti2 == j]
            if not len(suyos):
                continue
            s = pie + Vector(suyos.mean(axis=0))
            n = desde + _cercano(la[desde:], s)
            q, dist = la[n], (s - la[n]).length
            if dist < 0.3:
                continue
            medio = q.lerp(s, 0.5) + azar(dist * 0.22) + Vector((0, 0, 0.15))
            sa, sr = catmull([q, medio, s], [min(lr[n] * 0.65, grosor * 0.28), max(0.035, lr[n] * 0.3), 0.022], 0.35)
            sa = _retorcer(sa, sr, 1.6)
            ramas.tubo(sa, sr, 7)
            for p in suyos[::6]:
                hoja = pie + Vector(p)
                q2 = sa[_cercano(sa, hoja)]
                if (hoja - q2).length > 0.3:
                    ramas.tubo([q2, q2.lerp(hoja, 0.5) + azar(0.25), hoja], [0.022, 0.013, 0.006], 4)
