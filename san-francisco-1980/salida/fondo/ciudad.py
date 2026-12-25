"""El resto de edificios de 1980 a la vista desde California: visibilidad por rayos, sin los posteriores a 1980, torres reconocibles aparte."""
import json
import zlib

import numpy as np
from numba import njit

from lib import AQUI, BLANCO, Malla, P, geo, limpia, lin
from cercanos import LADRILLOS, PINTURAS, moldura

R = geo.RAIZ
TERRL = geo.terreno("terreno_lejos")
ANOS = json.loads((AQUI / "anos.json").read_text(encoding="utf-8"))
ANCHO_VANO, ALTO_PLANTA = 3.2, 3.5

TORRES = {"0264004": "one_california", "0260001": "gw", "0207032": "transamerica", "0239029": "bank_of_california",
          "0230028": "embarcadero", "0235022": "embarcadero", "0233044": "embarcadero"}
TORRES_ID = {"201006.0001309": "spear"}


def recorta_anos():
    usadas = {(p.get("mblr") or "")[2:] for capa in ("edificios", "edificios_lejos") for p, _ in geo.capa(capa)}
    (AQUI / "anos.json").write_text(json.dumps({k: v for k, v in ANOS.items() if k in usadas}), encoding="utf-8")


def datos():
    d = json.loads((R / "datos/objetos.json").read_text(encoding="utf-8"))
    L = d if isinstance(d, list) else d.get("objetos", d)
    ajenas = {h for o in L if o.get("tipo") == "edificio" for h in o.get("huellas", [])}
    cat = {}
    for c in json.loads((R / "datos/base/catastro.json").read_text(encoding="utf-8")):
        a = int(float(c.get("year_property_built") or 0))
        if a:
            cat[c["parcel_number"]] = a
    out, fuera = [], []
    for capa in ("edificios", "edificios_lejos"):
        for p, g in geo.capa(capa):
            i = p.get("sf16_bldgid")
            if i in ajenas:
                continue
            h = float(p.get("hgt_median_m") or 0)
            if h < 2.5:
                continue
            anillos = geo.anillos(g)
            a = max((q[0] for q in anillos), key=lambda r: abs(geo.area(r)))
            if len(a) < 4 or abs(geo.area(a)) < 30:
                continue
            parc = (p.get("mblr") or "")[2:]
            y = ANOS.get(parc, [0])[0] or cat.get(parc, 0)
            x, yy = a.mean(0)
            tipo = TORRES_ID.get(i) or (TORRES.get(parc) if h > 55 else None)
            if parc == "3713006" and h > 30:
                tipo = "southern_pacific"
            if tipo is None and (y > 1980 or (y == 0 and h > 45 and parc.startswith("37"))):
                if h > 20:
                    fuera.append([i, parc, y, round(h)])
                    continue
                h = min(h, 9.0)                                   # solar con algo bajo en 1980: volumen de dos plantas, sin prueba
            gnd = float(p.get("gnd_min_m") or TERRL(x, yy))
            out.append({"id": i, "parc": parc, "ano": y, "h": h, "gnd": gnd, "poli": a, "tipo": tipo, "c": np.array([x, yy])})
    return out, fuera


@njit(cache=True)
def ve(dsm, quien, ojos, puntos, ini, x0, y1, paso, cual):
    n = len(ini) - 1
    out = np.zeros(n, np.bool_)
    for b in range(n):
        for k in range(ini[b], ini[b + 1]):
            px, py, pz = puntos[k]
            for e in range(len(ojos)):
                ox, oy, oz = ojos[e]
                dist = ((px - ox) ** 2 + (py - oy) ** 2) ** .5
                m = int(dist / paso)
                libre = True
                for i in range(2, m - 1):
                    f = i / m
                    cx = int((ox + (px - ox) * f - x0) / paso)
                    cy = int((y1 - oy - (py - oy) * f) / paso)
                    if 0 <= cy < dsm.shape[0] and 0 <= cx < dsm.shape[1]:
                        if dsm[cy, cx] > oz + (pz - oz) * f + .5 and quien[cy, cx] != cual[b]:
                            libre = False
                            break
                if libre:
                    out[b] = True
                    break
            if out[b]:
                break
    return out


def visibles(B):
    import cv2
    x0, x1, y0, y1, paso = -1600., 2200., -1900., 2200., 4.
    w, h = int((x1 - x0) / paso), int((y1 - y0) / paso)
    X, Y = np.meshgrid(x0 + (np.arange(w) + .5) * paso, y1 - (np.arange(h) + .5) * paso)
    dsm = TERRL(X.ravel(), Y.ravel()).reshape(X.shape).astype(np.float32)
    quien = np.full((h, w), -1, np.int32)
    todos = [(i, b["poli"], b["gnd"] + b["h"]) for i, b in enumerate(B)]
    k = len(B)
    ids = {b["id"] for b in B}
    for p, g in geo.capa("edificios"):                        # los de las otras piezas también tapan
        if p.get("sf16_bldgid") not in ids:
            a = geo.anillos(g)[0][0]
            todos.append((k, a, float(p.get("gnd_min_m") or 0) + float(p.get("hgt_median_m") or 0)))
            k += 1
    for i, a, z in sorted(todos, key=lambda q: q[2]):
        c = np.column_stack([(a[:, 0] - x0) / paso, (y1 - a[:, 1]) / paso]).astype(np.int32)
        cv2.fillPoly(dsm, [c], float(z))
        cv2.fillPoly(quien, [c], int(i))
    ojos = []
    for s in list(range(-60, 730, 22)) + [146, 293, 441, 582]:
        for t in (-9., 9.):
            x, y = geo.de_calle(s, t)
            ojos.append((float(x), float(y), geo.terreno()(float(x), float(y)) + 1.7))
    for s in (0, 146.5, 293.3, 440.6, 581.5, 717):            # asomándose a las bocacalles
        for t in (-45., 45.):
            x, y = geo.de_calle(s, t)
            ojos.append((float(x), float(y), geo.terreno()(float(x), float(y)) + 1.7))
    puntos, ini = [], [0]
    for b in B:
        a, z = b["poli"], b["gnd"] + b["h"] - .8
        puntos.append((*b["c"], z))
        for j in np.linspace(0, len(a) - 1, 6).astype(int):
            puntos.append((a[j, 0] * .9 + b["c"][0] * .1, a[j, 1] * .9 + b["c"][1] * .1, z))
        ini.append(len(puntos))
    return ve(dsm, quien, np.array(ojos), np.array(puntos), np.array(ini), x0, y1, paso, np.arange(len(B)))


def fachadas(M, mat, poli, z0, z1, col, base=None, uv_ancho=ANCHO_VANO, planta=ALTO_PLANTA, ciego=2.2):
    base = z0 + 1.5 if base is None else base
    for i in range(len(poli)):
        A, B = poli[i], poli[(i + 1) % len(poli)]
        L = float(np.hypot(*(B - A)))
        if L < .3:
            continue
        m = mat
        u = max(1, round(L / uv_ancho)) / 4
        if L < ciego:
            m, u = "fondo_muro", L / 2.4
        v0, v1 = -(z0 - base) / (4 * planta), -(z1 - base) / (4 * planta)
        M.quad(m, P(A, z0), P(B, z0), P(B, z1), P(A, z1), ((0, v0), (u, v0), (u, v1), (0, v1)), col)


def obb(poli):
    import cv2
    (cx, cy), (w, h), ang = cv2.minAreaRect((poli - poli[0]).astype(np.float32))
    a = np.radians(ang)
    return np.array([cx, cy]) + poli[0], np.array([np.cos(a), np.sin(a)]), w, h


def rect(c, e, w, h):
    n = np.array([-e[1], e[0]])
    return np.array([c - e * w / 2 - n * h / 2, c + e * w / 2 - n * h / 2, c + e * w / 2 + n * h / 2, c - e * w / 2 + n * h / 2])


def cara_oeste(poli):
    """Arista más ancha de las que miran a poniente (hacia quien baja por California)."""
    mejor, val = 0, -1e9
    for i in range(len(poli)):
        A, B = poli[i], poli[(i + 1) % len(poli)]
        d = B - A
        L = np.hypot(*d)
        v = -d[1] / max(L, .1) * L - .0 * L
        if v > val:
            mejor, val = i, v
    A, B = poli[mejor], poli[(mejor + 1) % len(poli)]
    d = (B - A) / np.hypot(*(B - A))
    return A, B, d, np.array([d[1], -d[0]])


def rotulo(poli, z, ancho, alto, v0, v1, sep=.35, izquierda=False):
    """Rótulo sobre la cara oeste: banda de la textura fondo_rotulo entre v0 y v1 (imagen, de arriba abajo)."""
    M = Malla()
    A, B, d, n = cara_oeste(poli)
    c = (A + B) / 2 + n * sep
    ancho = min(ancho, float(np.hypot(*(B - A))) * .95)
    if izquierda:                                               # arriba a la izquierda, como en la foto de 1979
        c = A + d * (ancho / 2 + .8) + n * sep
    a, b = c - d * ancho / 2, c + d * ancho / 2
    M.quad("fondo_rotulo", P(a, z), P(b, z), P(b, z + alto), P(a, z + alto), ((0, v1), (1, v1), (1, v0), (0, v0)))
    return M


def torre(M, b, extra):
    t, a = b["tipo"], limpia(b["poli"], 1.5)
    g, h = b["gnd"], b["h"]
    top = g + h
    c, e, w, d = obb(a)
    z0 = g - 2
    if t == "one_california":
        fachadas(M, "fondo_oscuro", a, z0, top - 6.5, BLANCO, base=g, planta=3.9)
        fachadas(M, "fondo_muro", a, top - 6.5, top, lin(226, 222, 212), ciego=1e9)
        M.techo("fondo_muro", a, top, lin(120, 118, 114))
        extra["fondo_RO-104"] = rotulo(a, top - 5.0, 25.0, 3.4, .02, .26)
    elif t == "gw":
        fachadas(M, "fondo_oscuro", a, z0, top - 9, BLANCO, base=g, planta=3.9, uv_ancho=2.4)
        fachadas(M, "fondo_muro", a, top - 9, top, lin(30, 36, 52), ciego=1e9)
        M.techo("fondo_muro", a, top, lin(90, 88, 86))
        extra["fondo_RO-103"] = rotulo(a, top - 7.0, 9.0, 5.0, .52, .98, izquierda=True)
    elif t == "transamerica":
        lado, alto = 44.0, 212.0
        e = np.array([.9866, .1631])
        n = np.array([-e[1], e[0]])

        def lad(z):
            return lado * (1 - (z / 262.0))
        cuarzo = BLANCO
        ant = rect(c, e, lado, lado)
        for k in range(1, 9):
            z = alto * k / 8
            act = rect(c, e, lad(z), lad(z))
            for i in range(4):
                A0, B0, A1, B1 = ant[i], ant[(i + 1) % 4], act[i], act[(i + 1) % 4]
                u = max(1, round(np.hypot(*(B0 - A0)) / 3)) / 4
                v0, v1 = -(alto * (k - 1) / 8) / 14, -z / 14
                M.quad("fondo_blanco", P(A0, g + alto * (k - 1) / 8), P(B0, g + alto * (k - 1) / 8), P(B1, g + z), P(A1, g + z), ((0, v0), (u, v0), (u, v1), (0, v1)), cuarzo)
            ant = act
        punta = P(c, g + 260)
        for i in range(4):
            M.tri("fondo_muro", P(ant[i], g + alto), P(ant[(i + 1) % 4], g + alto), punta, col=lin(232, 232, 228))
        for s in (-1, 1):                                       # las dos alas (ascensores y escalera), de la planta 29 arriba
            fachadas(M, "fondo_muro", rect(c + e * s * lad(150) * .5, e, 5.5, 8.0), g + 110, g + 212, lin(226, 226, 222), ciego=1e9)
            M.techo("fondo_muro", rect(c + e * s * lad(150) * .5, e, 5.5, 8.0), g + 212, lin(200, 200, 196))
    elif t == "embarcadero":
        for i, (dx, alto) in enumerate(((-.33, 1.0), (0.0, .93), (.33, .86))):       # losas escalonadas y estrechas
            n = np.array([-e[1], e[0]])
            largo_, corto = (w, d) if w >= d else (d, w)
            ee = e if w >= d else n
            r = rect(c + ee * dx * largo_, ee, largo_ * .34, min(corto, 30) * (1.0 if i == 1 else .8))
            fachadas(M, "fondo_blanco", r, z0, g + h * alto, BLANCO, base=g, uv_ancho=2.0, planta=3.6)
            M.techo("fondo_muro", r, g + h * alto, lin(200, 196, 188))
            fachadas(M, "fondo_muro", rect(c + ee * dx * largo_, ee, largo_ * .16, 8), g + h * alto, g + h * alto + 4, lin(212, 206, 194), ciego=1e9)
    elif t == "southern_pacific":
        lad_, pied = LADRILLOS[0], lin(214, 204, 184)
        cor = top - 9
        fachadas(M, "fondo_muro", a, z0, g + 9, pied * .85, ciego=1e9)
        fachadas(M, "fondo_res", a, g + 9, cor, lin(196, 112, 84), base=g, uv_ancho=2.6, planta=3.7)
        fachadas(M, "fondo_muro", a, cor, top - 1, lin(178, 104, 78), ciego=1e9)
        for i in range(len(a)):
            A, B = a[i], a[(i + 1) % len(a)]
            L = float(np.hypot(*(B - A)))
            if L < 4:
                continue
            dd = (B - A) / L
            n = np.array([dd[1], -dd[0]])
            moldura(M, A, B, cor - .8, [(.4, .3), (.4, .7)], pied)
            moldura(M, A, B, top - 1, [(.5, .5), (.4, 1.0)], pied)
            for k in range(max(1, int(L / 3.4))):               # remate de arcos
                uc = L / max(1, int(L / 3.4)) * (k + .5)
                cc = A + dd * uc + n * .08
                pts = [cc - dd * 1.05, cc + dd * 1.05]
                zz = cor + .5
                M.quad("fondo_muro", P(pts[0], zz), P(pts[1], zz), P(pts[1], zz + 4.3), P(pts[0], zz + 4.3), col=lin(40, 36, 36))
                for s in range(8):
                    a0, a1 = np.pi * s / 8, np.pi * (s + 1) / 8
                    q0, q1 = cc + dd * np.cos(a0) * 1.05, cc + dd * np.cos(a1) * 1.05
                    M.tri("fondo_muro", P(cc, zz + 4.3), P(q0, zz + 4.3 + np.sin(a0) * 1.05), P(q1, zz + 4.3 + np.sin(a1) * 1.05), col=lin(40, 36, 36))
        interior = c + (a - c) * .82
        teja = lin(156, 82, 58)
        for i in range(len(a)):
            j = (i + 1) % len(a)
            M.quad("fondo_muro", P(c + (a[i] - c) * 1.03, top - .1), P(c + (a[j] - c) * 1.03, top - .1), P(interior[j], top + 4), P(interior[i], top + 4), col=teja)
        M.techo("fondo_muro", interior, top + 4, teja)
        # pabellón central que asoma al final de California (foto de sfinfilm.com, hacia 1965; solo mirada)
        sa, ta = geo.a_calle(a[:, 0], a[:, 1])
        pc = np.array(geo.de_calle(float(sa.min()) + 16.0, float(np.clip(0.0, ta.min() + 9, ta.max() - 9))), float)
        eje = np.array([.9866, .1631])
        r = rect(pc, eje, 14.0, 16.0)
        fachadas(M, "fondo_res", r, top - 3, top + 9, lin(196, 112, 84), base=top + .5, uv_ancho=2.6, planta=3.7)
        fachadas(M, "fondo_muro", r, top + 9, top + 10, pied, ciego=1e9)
        for i in range(4):
            M.tri("fondo_muro", P(pc + (r[i] - pc) * 1.12, top + 10), P(pc + (r[(i + 1) % 4] - pc) * 1.12, top + 10), P(pc, top + 14), col=teja)
        M.caja("fondo_muro", pc, eje, 4, 4, top + 12, top + 16, pied)
        for i in range(4):
            q = rect(pc, eje, 4.6, 4.6)
            M.tri("fondo_muro", P(q[i], top + 16), P(q[(i + 1) % 4], top + 16), P(pc, top + 19), col=teja)
    else:                                                       # bank_of_california y spear: muro cortina oscuro con pilastras
        r = a
        col = lin(70, 66, 62) if t == "bank_of_california" else lin(96, 90, 82)
        fachadas(M, "fondo_oscuro", r, z0, top - 4, BLANCO, base=g, planta=3.8, uv_ancho=2.4)
        fachadas(M, "fondo_muro", r, top - 4, top, col, ciego=1e9)
        M.techo("fondo_muro", r, top, lin(110, 106, 100))
        for i in range(len(r)):
            A, B = r[i], r[(i + 1) % len(r)]
            L = float(np.hypot(*(B - A)))
            if L < 5:
                continue
            dd = (B - A) / L
            n = np.array([dd[1], -dd[0]])
            for k in range(int(L / 4.8) + 1):
                p = A + dd * (L * k / max(1, int(L / 4.8))) + n * .25
                M.caja("fondo_muro", p, dd, .7, .5, g + 6, top, col * 1.3)


def construye():
    B, fuera = datos()
    v = visibles(B)
    vis = [b for b, ok in zip(B, v) if ok or b["tipo"]]
    sectores, extra = {}, {}
    n = 0
    for b in vis:
        cx, cy = b["c"]
        s, t = geo.a_calle(cx, cy)
        dist = float(np.hypot(max(0, -s, s - 717), t))
        nom = f"fondo_ciudad_{int((cx + 3000) // 700)}_{int((cy + 3000) // 700)}"
        M = sectores.setdefault(nom, Malla())
        if b["tipo"]:
            torre(sectores.setdefault(f"fondo_torre_{b['tipo']}_{b['id'][-6:]}", Malla()), b, extra)
            continue
        a = limpia(b["poli"], .8 if dist < 250 else 2.0)
        if len(a) < 3:
            continue
        n += 1
        h_, g = b["h"], b["gnd"]
        k = zlib.crc32(b["id"].encode())
        ano = b["ano"]
        centro = s > 720
        if h_ > 38 and ano >= 1955:
            mat = ("fondo_banda", "fondo_blanco", "fondo_oscuro", "fondo_banda", "fondo_blanco")[k % 5]
            col = BLANCO
        elif h_ > 22 or (centro and h_ > 12):
            mat = "fondo_ofi"
            col = (PINTURAS[k % len(PINTURAS)], LADRILLOS[k % 4], lin(232, 224, 204))[min(k % 4, 2)] if k % 4 else lin(240, 234, 220)
        else:
            mat = "fondo_res"
            col = LADRILLOS[k % 4] if k % 9 == 0 else PINTURAS[(k // 7) % len(PINTURAS)]
        z0 = g - 2.0
        if abs(cx) < 600 and abs(cy) < 320:
            z0 = min(z0, float(geo.terreno()(a[:, 0], a[:, 1]).min()) - 1.0)
        fachadas(M, mat, a, z0, g + h_, col, base=g + .4)
        M.techo("fondo_muro", a, g + h_, (lin(116, 112, 106), lin(150, 140, 122), lin(172, 168, 160), lin(128, 92, 76))[k % 4])
        if dist < 320:                                         # bocacalles: peto con cornisa y casetón
            crema = col if mat == "fondo_res" else lin(228, 220, 202)
            for i in range(len(a)):
                A, B_ = a[i], a[(i + 1) % len(a)]
                if np.hypot(*(B_ - A)) > 5:
                    moldura(M, A, B_, g + h_ - .2, [(.5, .35)], crema)
        if (h_ > 25 or (dist < 320 and k % 2)) and abs(geo.area(a)) > 150:
            c, e, w, d = obb(a)
            M.caja("fondo_muro", c + e * w * .12, e, min(w * .3, 9), min(d * .3, 7), g + h_, g + h_ + 3.2, col * .8 if mat != "fondo_oscuro" else lin(90, 90, 90))
    # Coit Tower (1933), en lo alto de Telegraph Hill
    M = sectores.setdefault("fondo_coit", Malla())
    x, y = 299.0, 1153.0
    g = TERRL(x, y)
    for k in range(16):
        a0, a1 = 2 * np.pi * k / 16, 2 * np.pi * (k + 1) / 16
        p = lambda ang, r, z: P((x + r * np.cos(ang), y + r * np.sin(ang)), z)
        M.quad("fondo_muro", p(a0, 6, g - 2), p(a1, 6, g - 2), p(a1, 5, g + 52), p(a0, 5, g + 52), col=lin(226, 220, 204) * (1 if k % 2 else .82))
        M.quad("fondo_muro", p(a0, 5.6, g + 52), p(a1, 5.6, g + 52), p(a1, 4.6, g + 63), p(a0, 4.6, g + 63), col=lin(226, 220, 204) * (.45 if k % 2 else 1))
        M.tri("fondo_muro", p(a0, 4.6, g + 63), p(a1, 4.6, g + 63), P((x, y), g + 64), col=lin(200, 196, 184))
    (AQUI / "ciudad.json").write_text(json.dumps({"candidatos": len(B), "vistos": len(vis), "genericos": n, "quitados_por_posteriores": fuera}), encoding="utf-8")
    print("ciudad: candidatos", len(B), "a la vista", len(vis), "quitados por posteriores a 1980", len(fuera))
    for nom, M in sectores.items():
        if M.triangulos():
            yield nom, M, False
    for nom, M in extra.items():
        yield nom, M, False
