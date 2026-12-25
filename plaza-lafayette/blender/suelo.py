"""Pieza 1: el suelo de la plaza tal y como lo dice el plano medido (datos/plano_plaza.json).

Manzanas y bordillos (borde oficial de calzada), ladrillo, césped, tierra, paseos, alcorques, parterres de aspidistra,
montículos de los monumentos con la forma que midió el láser, pasos de ladrillo, rayas y vías del tranvía.
Lo llama escena.py.
"""
import math
import random

import bpy
from mathutils import Vector, noise
from mathutils.geometry import tessellate_polygon

CALZADA_Z = -0.14
azar = random.Random(7)


def _poligono(lote, mat, exterior, huecos, z, escala):
    lazos = [[Vector((x, y, z)) for x, y in p] for p in [exterior] + list(huecos) if len(p) >= 3]
    todos = [v for lazo in lazos for v in lazo]
    for tri in tessellate_polygon(lazos):
        t = [todos[i] for i in tri]
        if (t[1] - t[0]).cross(t[2] - t[0]).z < 0:
            t.reverse()
        lote.cara(mat, t, [(p.x / escala, p.y / escala) for p in t])


def _dentro(x, y, poligono):
    hay = False
    for (ax, ay), (bx, by) in zip(poligono, poligono[1:] + poligono[:1]):
        if (ay > y) != (by > y) and x < (bx - ax) * (y - ay) / (by - ay) + ax:
            hay = not hay
    return hay


def _bordillo(lote, mat, puntos, z, alto, ancho):
    """Bordillo cerrado y continuo (cara de arriba y dos lados) con las esquinas a inglete: sin piezas solapadas."""
    p = [Vector((x, y)) for x, y in puntos]
    p = [q for k, q in enumerate(p) if (q - p[k - 1]).length > 0.03]
    if len(p) < 3:
        return
    lados = []
    for k, q in enumerate(p):
        t1, t2 = (q - p[k - 1]).normalized(), (p[(k + 1) % len(p)] - q).normalized()
        n1, n2 = Vector((-t1.y, t1.x)), Vector((-t2.y, t2.x))
        d = 1 + n1.dot(n2)
        m = (n1 + n2) / d if d > 0.4 else n2
        lados.append((q + m * ancho / 2, q - m * ancho / 2))
    for (iz1, de1), (iz2, de2) in zip(lados, lados[1:] + lados[:1]):
        arriba = [Vector((v.x, v.y, z)) for v in (de1, de2, iz2, iz1)]
        lote.cara(mat, arriba)
        for a, b in ((iz1, iz2), (de2, de1)):
            lote.cara(mat, [Vector((a.x, a.y, z)), Vector((b.x, b.y, z)), Vector((b.x, b.y, z - alto)), Vector((a.x, a.y, z - alto))],
                      [(0, 0), ((b - a).length / 2, 0), ((b - a).length / 2, alto / 2), (0, alto / 2)])


def _aro(lote, mat, cx, cy, radio, z, grueso, lados=56):
    pts = [(cx + math.cos(math.tau * k / lados) * radio, cy + math.sin(math.tau * k / lados) * radio) for k in range(lados)]
    _bordillo(lote, mat, pts, z, z + 0.02, grueso)


def _disco(cx, cy, radio, lados=56):
    return [(cx + math.cos(math.tau * k / lados) * radio, cy + math.sin(math.tau * k / lados) * radio) for k in range(lados)]


def _aspidistra(Lote, semilla):
    r = random.Random(semilla)
    l = Lote()
    for _ in range(38):
        a = r.uniform(0, math.tau)
        d = Vector((math.cos(a), math.sin(a), 0))
        lado = Vector((-d.y, d.x, 0))
        o = d * r.uniform(0, 0.34)
        largo, alto, ancho = r.uniform(0.45, 0.85), r.uniform(0.3, 0.68), r.uniform(0.07, 0.11)
        ant = None
        for k in range(6):
            t = k / 5
            c = o + d * largo * t ** 1.3 + Vector((0, 0, alto * math.sin(t * 2.1)))
            w = ancho * math.sin(math.pi * min(0.95, 0.12 + t * 0.85))
            par = (c - lado * w, c + lado * w)
            if ant:
                l.cara("hoja_baja", [ant[0], ant[1], par[1], par[0]])
            ant = par
    col = bpy.data.collections.new(f"aspidistra{semilla}")
    l.crear(f"aspidistra{semilla}", col, ("hoja_baja",))
    return col


def _mata_seto(Lote, nombre, mat):
    """Manojo de hojas diminutas: da al seto su borde peludo sin modelarlo hoja a hoja."""
    r = random.Random(len(nombre))
    l = Lote()
    for _ in range(90):
        o = Vector((r.gauss(0, .09), r.gauss(0, .09), r.gauss(0, .05)))
        d = Vector((r.uniform(-1, 1), r.uniform(-1, 1), r.uniform(-.3, 1))).normalized()
        n = d.orthogonal().normalized()
        largo = r.uniform(0.035, 0.065)
        l.cara(mat, [o, o + d * largo * 0.5 + n * largo * 0.32, o + d * largo, o + d * largo * 0.5 - n * largo * 0.32])
    col = bpy.data.collections.new(nombre)
    l.crear(nombre, col)
    return col


def _suelto(Lote, nombre, mat, cuantas, radio, largo, alto, ancho, semilla):
    """Hojas secas caídas (alto 0) o una mata de hierba (briznas de pie), para que el suelo no sea una lámina."""
    r = random.Random(semilla)
    l = Lote()
    for _ in range(cuantas):
        a, d = r.uniform(0, math.tau), radio * math.sqrt(r.random())
        o = Vector((math.cos(a) * d, math.sin(a) * d, r.uniform(0.0, 0.012)))
        b = r.uniform(0, math.tau)
        eje = Vector((math.cos(b), math.sin(b), 0))
        lado = Vector((-eje.y, eje.x, 0))
        ll = r.uniform(*largo)
        if alto:
            punta = o + eje * ll * 0.55 + Vector((0, 0, r.uniform(*alto)))
            l.cara(mat, [o - lado * ancho, o + lado * ancho, punta])
        else:
            l.cara(mat, [o, o + eje * ll * 0.5 + lado * ll * ancho, o + eje * ll + Vector((0, 0, r.uniform(0, 0.02))),
                         o + eje * ll * 0.5 - lado * ll * ancho])
    col = bpy.data.collections.new(nombre)
    l.crear(nombre, col)
    return col


def _en(x, y, polis):
    return any(_dentro(x, y, ext) and not any(_dentro(x, y, h) for h in huecos) for ext, huecos in polis)


def _sembrar(polis, paso, excluir, cuando):
    """Puntos repartidos con desorden dentro de los polígonos y fuera de `excluir`."""
    for ext, huecos in polis:
        xs, ys = [p[0] for p in ext], [p[1] for p in ext]
        y = max(min(ys), -80.0) + paso / 2
        while y < min(max(ys), 80.0):
            x = max(min(xs), -80.0) + paso / 2
            while x < min(max(xs), 80.0):
                qx, qy = x + azar.uniform(-.5, .5) * paso, y + azar.uniform(-.5, .5) * paso
                if (cuando(qx, qy) and _dentro(qx, qy, ext) and not any(_dentro(qx, qy, h) for h in huecos)
                        and not _en(qx, qy, excluir)):
                    yield qx, qy
                x += paso
            y += paso


def _clase(rgb):
    r, g, b = rgb
    if r > 125 and g > 110 and b < g * 0.8:
        return "seto_claro"
    if r > 165 and g > 155 and b > 135:
        return "granito_gris"
    return "seto"


def construir(P, D, Lote, material, instancia, medio):
    obra = P["obra"]
    material("paseo", textura="paseo", rugoso=0.85, relieve=0.25)
    material("piedra", textura="piedra", rugoso=0.9, relieve=0.8)
    material("losas", textura="losas", rugoso=0.8, relieve=0.4)
    material("asfalto_claro", textura="asfalto_claro", rugoso=0.85, relieve=0.2)
    material("hoja_baja", (0.028, 0.085, 0.016), rugoso=0.35)
    material("seto", (0.028, 0.075, 0.012), rugoso=0.7)
    material("seto_claro", (0.21, 0.23, 0.025), rugoso=0.7)

    base = Lote()
    m = medio + 120
    _poligono(base, "asfalto", [(-m, -m), (m, -m), (m, m), (-m, m)], [], CALZADA_Z, 4.0)
    base.crear("suelo_calzada")

    l = Lote()
    for ext, huecos in obra["manzanas"]:
        _poligono(l, "hormigon", ext, huecos, 0.0, 3.0)
        for lazo in [ext] + huecos:
            _bordillo(l, "granito_gris", lazo, 0.012, 0.012 - CALZADA_Z, 0.24)
    for clave, mat, z, escala in (("ladrillo", "ladrillo_suelo", 0.006, 2.0), ("cesped", "cesped", 0.012, 8.0),
                                  ("tierra", "tierra", 0.017, 6.0), ("parterres", "tierra", 0.022, 6.0),
                                  ("paseos", "paseo", 0.030, 4.0)):
        for ext, huecos in obra[clave]:
            _poligono(l, mat, ext, huecos, z, escala)

    # St. Charles es más clara que las demás calles (se ve en las capturas); las manzanas tapan lo que sobra
    oeste_sc, este_sc = (lambda y: -67.4 + 0.23 * y), (lambda y: -56.3 + 0.23 * y)
    _poligono(l, "asfalto_claro", [(oeste_sc(-95), -95), (este_sc(-95), -95), (este_sc(92), 92), (oeste_sc(92), 92)], [],
              CALZADA_Z + 0.003, 5.0)

    # anillo enlosado alrededor de cada montículo: las losas siguen el círculo
    for t in P["circulos"]:
        r0, r1, n_ = t["radio_parterre"], t["radio_paseo"], 72
        for k in range(n_):
            a0, a1 = math.tau * k / n_, math.tau * (k + 1) / n_
            q = [Vector((t["x"] + math.cos(a) * r, t["y"] + math.sin(a) * r, 0.033))
                 for r, a in ((r0, a0), (r1, a0), (r1, a1), (r0, a1))]
            rm = (r0 + r1) / 2
            l.cara("losas", q, [(a0 * rm / 3.2, r0 / 3.2), (a0 * rm / 3.2, r1 / 3.2), (a1 * rm / 3.2, r1 / 3.2), (a1 * rm / 3.2, r0 / 3.2)])

    # alcorques redondos (sacados de las fotos, centrados en el árbol del inventario)
    for a in P["arboles"]:
        if not a.get("alcorque"):
            continue
        r = a["alcorque"]
        _poligono(l, "tierra", _disco(a["x"], a["y"], r), [], 0.036, 6.0)
        _aro(l, "hormigon", a["x"], a["y"], r, 0.085, 0.16)

    # pasos de peatones de ladrillo en Camp St, delante de la plazoleta de Franklin
    oeste, este = (lambda y: 52.9 + 0.177 * (y + 20)), (lambda y: 63.6 + 0.177 * (y + 20))
    for y0, y1 in ((-8.8, -5.8), (-20.6, -17.6)):
        _poligono(l, "ladrillo_suelo", [(oeste(y0), y0), (este(y0), y0), (este(y1), y1), (oeste(y1), y1)], [], CALZADA_Z + 0.006, 2.0)
        for y in (y0, y1):
            l.caja("pintura_blanca", ((oeste(y) + este(y)) / 2, y, CALZADA_Z + 0.008), (este(y) - oeste(y), 0.22, 0.004))
    l.crear("suelo")

    # rayas de aparcamiento y vías del tranvía, por los ejes de OpenStreetMap
    vias = Lote()

    def raya(mat, pts, ancho, z, despl):
        for p, q in zip(pts, pts[1:]):
            t = (q - p).normalized()
            n = Vector((-t.y, t.x))
            esquinas = [p + n * (despl - ancho / 2), q + n * (despl - ancho / 2), q + n * (despl + ancho / 2), p + n * (despl + ancho / 2)]
            vias.cara(mat, [Vector((v.x, v.y, z)) for v in esquinas])

    # S. Maestri: raya amarilla al lado del parque y blanca al otro (captura), sobre el centro medido entre bordillos
    mae = [Vector((x, -51.8 - 0.235 * (x + 44))) for x in (-52.0, 36.0)]
    raya("pintura_amarilla", mae, 0.13, CALZADA_Z + 0.009, 2.25)
    raya("pintura_blanca", mae, 0.11, CALZADA_Z + 0.009, -2.25)

    for c in D["calles"]:
        pts = [Vector(p) for p in c["puntos"]]
        if c["tipo"] == "tranvia":
            for lado in (-0.72, 0.72):
                raya("carril", pts, 0.14, CALZADA_Z + 0.012, lado)
        elif c["tipo"] == "residential" and "Maestri" not in c.get("nombre", ""):
            raya("pintura_amarilla", pts, 0.12, CALZADA_Z + 0.008, 2.2)
            raya("pintura_blanca", pts, 0.12, CALZADA_Z + 0.008, -2.2)
    vias.crear("vias")

    # hojarasca sobre la tierra y matas de hierba sueltas (en la tierra pocas, en el césped más)
    material("hoja_seca", (0.17, 0.095, 0.035), rugoso=0.9)
    material("hoja_seca_clara", (0.33, 0.22, 0.08), rugoso=0.9)
    material("brizna", (0.075, 0.13, 0.022), rugoso=0.6)
    hojas = [_suelto(Lote, f"hojarasca{i}", "hoja_seca" if i < 2 else "hoja_seca_clara", 16 if i < 2 else 7, 0.55,
                     (0.05, 0.10), None, 0.32, i + 1) for i in range(3)]
    hierbas = [_suelto(Lote, f"hierba{i}", "brizna", 26, 0.14, (0.05, 0.11), (0.03, 0.075), 0.004, i + 5) for i in range(3)]
    cerca = lambda x, y: math.hypot(x - 10, y + 5) < 75      # solo en la plaza
    sueltos = 0
    for capa, paso, plantillas, z in (("tierra", 1.05, hojas, 0.019), ("tierra", 1.25, hierbas, 0.017),
                                      ("cesped", 0.95, hierbas, 0.012)):
        for k, (qx, qy) in enumerate(_sembrar(obra[capa], paso, obra["paseos"] + (obra["tierra"] if capa == "cesped" else []), cerca)):
            e = azar.uniform(0.75, 1.25)
            instancia(plantillas[k % len(plantillas)], (qx, qy, z), azar.uniform(0, math.tau), (e, e, e))
            sueltos += 1
    # en la franja de mezcla, matas tupidas que rompen la línea; y algo de hierba dentro de los alcorques
    for k, (qx, qy) in enumerate(_sembrar(obra["franja"], 0.34, obra["paseos"], cerca)):
        e = azar.uniform(0.6, 1.2)
        instancia(hierbas[k % 3], (qx, qy, 0.017), azar.uniform(0, math.tau), (e, e, e))
        sueltos += 1
    for a in P["arboles"]:
        if not a.get("alcorque"):
            continue
        for k in range(int(a["alcorque"] ** 2 * 3)):
            d, g = math.sqrt(azar.uniform(0.04, 0.9)) * a["alcorque"], azar.uniform(0, math.tau)
            instancia(hierbas[k % 3] if k % 3 else hojas[k % 2], (a["x"] + d * math.cos(g), a["y"] + d * math.sin(g), 0.036),
                      azar.uniform(0, math.tau), (0.8, 0.8, 0.8))
            sueltos += 1

    # parterres de aspidistra donde el láser ve mata baja, con su bordillo
    matas = [_aspidistra(Lote, i) for i in range(3)]
    bordes = Lote()
    puestas = 0
    for ext, _ in obra["parterres"]:
        _bordillo(bordes, "hormigon", ext, 0.09, 0.07, 0.11)
        xs, ys = [p[0] for p in ext], [p[1] for p in ext]
        y = min(ys) + 0.25
        while y < max(ys):
            x = min(xs) + 0.25
            while x < max(xs):
                qx, qy = x + azar.uniform(-.18, .18), y + azar.uniform(-.18, .18)
                if _dentro(qx, qy, ext):
                    e = azar.uniform(0.7, 1.0)
                    instancia(matas[puestas % 3], (qx, qy, 0.02), azar.uniform(0, math.tau), (e, e, e))
                    puestas += 1
                x += 0.6
            y += 0.6
    bordes.crear("bordes_parterre")

    # montículos de los monumentos: muro de piedra, verja baja y la forma medida por el láser
    setos = {mat: _mata_seto(Lote, "mata_" + mat, mat) for mat in ("seto", "seto_claro")}
    mon = Lote()
    matas_seto = 0
    for t in P["monticulos"]:
        cx, cy, radio, paso = t["x"], t["y"], t["radio"], t["paso"]
        n = len(t["alturas"])
        punto = lambda i, j: Vector((cx - radio + i * paso, cy - radio + j * paso, max(t["alturas"][j][i], 0.34)))
        mon.torno("piedra", (cx, cy, 0.0), [(radio + 0.16, 0), (radio + 0.1, 0.36), (radio + 0.02, 0.45), (radio - 0.28, 0.46)], 64)
        for j in range(n - 1):
            for i in range(n - 1):
                c = [punto(i, j), punto(i + 1, j), punto(i + 1, j + 1), punto(i, j + 1)]
                medio_c = sum(c, Vector()) / 4
                if math.hypot(medio_c.x - cx, medio_c.y - cy) > radio - 0.2:
                    continue
                mat = _clase(t["color"][j][i])
                mon.cara(mat, c)
                if mat in setos and (i + j) % 2 == 0:
                    e = azar.uniform(1.1, 1.6)
                    z = medio_c.z + noise.noise(medio_c * 3.0) * 0.05
                    instancia(setos[mat], (medio_c.x, medio_c.y, z), azar.uniform(0, math.tau), (e, e, e))
                    matas_seto += 1
        vueltas = int(math.tau * radio / 0.28)
        for k in range(vueltas):
            a0, a1 = math.tau * k / vueltas, math.tau * (k + 1) / vueltas
            p = Vector((cx + math.cos(a0) * (radio - 0.08), cy + math.sin(a0) * (radio - 0.08), 0.45))
            q = Vector((cx + math.cos(a1) * (radio - 0.08), cy + math.sin(a1) * (radio - 0.08), 0.45))
            mon.barra("hierro", p, p + Vector((0, 0, 0.42)), 0.012, 0.012, 4)
            mon.barra("hierro", p + Vector((0, 0, 0.38)), q + Vector((0, 0, 0.38)), 0.014, 0.014, 4)
    mon.crear("monticulos")
    print("SUELO | aspidistras", puestas, "| matas de seto", matas_seto, "| hojarasca y hierba", sueltos)
