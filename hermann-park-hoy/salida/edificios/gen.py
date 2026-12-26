"""Edificios de HOY alrededor y dentro de Hermann Park: huellas de OpenStreetMap (ODbL) y alturas del láser de 2018 (USGS 3DEP).

    python -X utf8 salida/edificios/gen.py       -> barrio_*.glb, instancias.json, materiales.json, edificios.json

Lo levantado después de 2018 no está en el láser: su altura sale de las plantas de OSM o se supone, y queda apuntado en edificios.json.
Las fachadas son del tipo que toca (casa, bloque, oficina, vidrio, aparcamiento); el dibujo exacto de huecos es supuesto.
"""
import json
import math
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

R = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(R / 'blender'), str(R / 'tools')]
from kit import Pieza, geo, triangular  # noqa: E402
import suelo_lejos  # noqa: E402
import mapa_hoy  # noqa: E402

SAL = Path(__file__).resolve().parent
TEX = SAL / 'tex'
TEX.mkdir(parents=True, exist_ok=True)
for v in SAL.glob('*.glb'):
    v.unlink()
pz = Pieza('edificios')
rng = np.random.default_rng(2026)
_z = suelo_lejos.altura()                       # la cota del parque y, fuera de su malla, la del terreno lejano


def cota(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float)
    return np.asarray(_z(x, y), float).reshape(x.shape)


L = np.load(R / 'datos/base/superficie_2018.npz')
X0, Y1 = float(L['x0']), float(L['y1'])
AL, AN = L['arriba'].shape
gx, gy = np.meshgrid(X0 + np.arange(AN) + .5, Y1 - np.arange(AL) - .5)
SUELO = cota(gx, gy).astype(np.float32)
ALTO = np.where(L['arriba'] > -90, L['arriba'] - SUELO, np.nan)
FOTO = mapa_hoy.foto()[0]
MODULO = {}


def ruido(n, e, amp):
    g = rng.random((e, e)).astype(np.float32)
    return (cv2.resize(np.tile(g, (3, 3)), (3 * n, 3 * n), interpolation=cv2.INTER_CUBIC)[n:2 * n, n:2 * n] - .5) * amp


def guarda(nombre, col, alto, rug, mw, mh, fuerza=5.0):
    n = len(col)
    dx, dy = (np.roll(alto, -1, 1) - np.roll(alto, 1, 1)) * fuerza, (np.roll(alto, 1, 0) - np.roll(alto, -1, 0)) * fuerza
    N = np.dstack([-dx, -dy, np.ones_like(dx)])
    N /= np.linalg.norm(N, axis=2, keepdims=True)
    Image.fromarray(np.clip(col, 0, 255).astype(np.uint8)).save(TEX / f'{nombre}.png')
    Image.fromarray(((N * .5 + .5) * 255).astype(np.uint8)).save(TEX / f'{nombre}_n.png')
    Image.fromarray((np.clip(rug, 0, 1) * 255).astype(np.uint8), 'L').save(TEX / f'{nombre}_r.png')
    pz.material(f'edificios_{nombre}', tipo='opaco', color=f'tex/{nombre}.png', normal=f'tex/{nombre}_n.png', rugosidad=f'tex/{nombre}_r.png', color_vertice=True, lado_m=float(mw), media=[1, 1, 1])
    MODULO[f'edificios_{nombre}'] = (mw, mh)


def fachada(nombre, muro, huecos, mw, mh, vidrio=(58, 68, 76), marco=(222, 220, 212), bandas=(), n=512, grano=14, partes=2, brillo=.12):
    col = np.ones((n, n, 3), np.float32) * muro + (ruido(n, 64, grano) + ruido(n, 8, grano * .6))[..., None]
    alto, rug = .5 + ruido(n, 96, .04), np.full((n, n), .85, np.float32)
    for y0, y1, c, rel in bandas:
        a, b = int((1 - y1) * n), int((1 - y0) * n)
        col[a:b] = np.array(c, np.float32) + ruido(n, 64, grano)[a:b, :, None]
        alto[a:b] = .5 + rel
    for x0, x1, y0, y1 in huecos:
        i0, i1, j0, j1, m = int(x0 * n), int(x1 * n), int((1 - y1) * n), int((1 - y0) * n), 4
        col[max(j0 - m, 0):j1 + m, max(i0 - m, 0):i1 + m] = marco
        alto[max(j0 - m, 0):j1 + m, max(i0 - m, 0):i1 + m] = .56
        col[j0:j1, i0:i1] = np.array(vidrio, np.float32) * np.linspace(1.25, .75, j1 - j0)[:, None, None]
        alto[j0:j1, i0:i1], rug[j0:j1, i0:i1] = .3, brillo
        for k in range(1, partes):
            x = i0 + (i1 - i0) * k // partes
            col[j0:j1, x - 1:x + 1], alto[j0:j1, x - 1:x + 1] = marco, .45
    guarda(nombre, col, cv2.GaussianBlur(alto.astype(np.float32), (0, 0), 1), rug, mw, mh)


def liso(nombre, base, lado, hiladas=0, n=512, grano=36):
    col = np.ones((n, n, 3), np.float32) * base + (ruido(n, 256, grano) + ruido(n, 12, grano * .5))[..., None]
    alto = .5 + ruido(n, 160, .12)
    if hiladas:
        v = (np.arange(n) * hiladas / n) % 1
        col *= (1 - .28 * (v > .86))[:, None, None]
        alto += (v * .12)[:, None]
    guarda(nombre, col, alto.astype(np.float32), np.full((n, n), .9), lado, lado, 3.0)


fachada('casa', (214, 208, 196), [(.10, .36, .30, .76), (.62, .88, .30, .76)], 4.0, 3.0, bandas=[(0, .09, (150, 140, 128), .06)])
fachada('bloque', (208, 198, 180), [(.14, .86, .28, .80)], 3.6, 3.5, bandas=[(.93, 1.0, (222, 214, 198), .08)], partes=3)
fachada('ladrillo', (176, 128, 104), [(.22, .78, .28, .78)], 3.4, 3.6, bandas=[(.92, 1.0, (212, 202, 184), .08)], grano=24)
fachada('oficina', (204, 200, 190), [(.02, .98, .34, .88)], 6.0, 4.0, vidrio=(58, 74, 88), marco=(140, 142, 142), partes=5)
fachada('vidrio', (150, 168, 186), [(.03, .97, .04, .72), (.03, .97, .76, .97)], 3.0, 4.0, vidrio=(98, 126, 152), marco=(188, 196, 202), grano=4, partes=2, brillo=.08)
# aparcamiento en altura: antepecho corrido de hormigón y la planta abierta en sombra
fachada('garaje', (186, 182, 172), [(0, 1, .36, .94)], 9.0, 3.1, vidrio=(34, 34, 34), marco=(168, 164, 154), partes=1, brillo=.9)
liso('teja', (176, 170, 164), 3.0, hiladas=14)
liso('azotea', (200, 198, 192), 6.0)
liso('muro', (206, 200, 188), 3.0, grano=14)


def ccw(p):
    p = np.asarray(p, float)
    p = p[:-1] if np.allclose(p[0], p[-1]) else p
    p = p[np.hypot(*(p - np.roll(p, 1, 0)).T) > .05]
    return p if geo.area(p) > 0 else p[::-1]


def muros(m, p, z0, z1, mat, color, enteros=True):
    mw, mh = MODULO[mat]
    pisos = max(1, round((z1 - z0) / mh)) if enteros else (z1 - z0) / mh
    P, U = [], []
    for a, b in zip(p, np.roll(p, -1, 0)):
        lar = float(np.hypot(*(b - a)))
        k = max(1, round(lar / mw)) if enteros and lar > mw * .6 else lar / mw
        q, uv = [(*a, z0), (*b, z0), (*b, z1), (*a, z1)], [(0, 0), (k, 0), (k, -pisos), (0, -pisos)]
        for t in ((0, 1, 2), (0, 2, 3)):
            P.append([q[i] for i in t])
            U.append([uv[i] for i in t])
    m.tri(P, mat, color, UV=U)


def losa(m, p, z, mat, color):
    m.tri(np.array([[(*p[i], z) for i in t] for t in triangular(p)]), mat, color)


def rect(p):
    (cx, cy), (w, h), g = cv2.minAreaRect(p.astype(np.float32))
    g = math.radians(g)
    ex, ey, a, b = np.array([math.cos(g), math.sin(g)]), np.array([-math.sin(g), math.cos(g)]), w / 2, h / 2
    return (np.array([cx, cy]), ex, ey, a, b) if a >= b else (np.array([cx, cy]), ey, -ex, b, a)


def caja_o(c, ex, ey, a, b):
    return ccw(np.array([c - ex * a - ey * b, c + ex * a - ey * b, c + ex * a + ey * b, c - ex * a + ey * b]))


def cuatro_aguas(m, c, ex, ey, a, b, z, alto, color):
    a, b = a + .4, b + .4
    P = lambda s, t, h: (*(c + ex * s + ey * t), z + h)
    e = [P(-a, -b, 0), P(a, -b, 0), P(a, b, 0), P(-a, b, 0)]
    r0, r1 = P(-(a - b), 0, alto), P(a - b, 0, alto)
    m.tri([[e[0], e[1], r1], [e[0], r1, r0], [e[2], e[3], r0], [e[2], r0, r1], [e[1], e[2], r1], [e[3], e[0], r0]], 'edificios_teja', color)


def extruye(m, p, z0, z1, mat, color, techo, peto=0.):
    muros(m, p, z0, z1, mat, color)
    if peto:
        with m.en(0):
            muros(m, p, z1, z1 + peto, 'edificios_muro', color, False)
            d = np.roll(p, -1, 0) - p
            n = np.c_[-d[:, 1], d[:, 0]] / np.maximum(np.hypot(*d.T), 1e-6)[:, None]
            v = n + np.roll(n, 1, 0)
            q = p + v / np.maximum(np.linalg.norm(v, axis=1, keepdims=True), .5) * .25
            muros(m, q[::-1], z1, z1 + peto, 'edificios_muro', color, False)
    losa(m, p, z1, 'edificios_azotea', techo)


def mascara(p, margen=0):
    q = np.c_[p[:, 0] - X0, Y1 - p[:, 1]]
    a, b = np.floor(q.min(0)).astype(int) - 2, np.ceil(q.max(0)).astype(int) + 3
    a, b = np.maximum(a, 0), np.minimum(b, [AN, AL])
    if (b - a < 1).any():
        return None
    k = np.zeros((b[1] - a[1], b[0] - a[0]), np.uint8)
    cv2.fillPoly(k, [np.round((q - a) * 16 - 8).astype(np.int32)], 1, shift=4)
    return (slice(a[1], b[1]), slice(a[0], b[0])), k > 0, a


def contornos(k, a, minimo=60):
    g = cv2.resize(k.astype(np.float32), None, fx=4, fy=4, interpolation=cv2.INTER_LINEAR)
    for c in cv2.findContours((g > .5).astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)[0]:
        q = cv2.approxPolyDP(c, 5.2, True)[:, 0].astype(float)
        if len(q) >= 3 and cv2.contourArea(q.astype(np.float32)) > minimo * 16:
            q = (q + .5) / 4 + a
            yield ccw(np.c_[X0 + q[:, 0], Y1 - q[:, 1]])


def color_techo(p):
    q = mascara(p)
    if not q:
        return '#a8a69e'
    s, k, _ = q
    f = FOTO[s[0].start * 2:s[0].stop * 2:2, s[1].start * 2:s[1].stop * 2:2][:k.shape[0], :k.shape[1]]
    k = k[:f.shape[0], :f.shape[1]]
    c = np.median(f[k], 0) if k.any() else np.array([150, 148, 142])
    return '#%02x%02x%02x' % tuple(np.clip(c * 1.12, 40, 245).astype(int))


# lo que ya es una pieza propia que sigue en pie (teatro, monumentos): su huella no se repite
FUERA = [np.array(q, float) for q in ([(160, -300), (262, -300), (262, -205), (160, -205)],)]
AQUI = lambda c, q: cv2.pointPolygonTest(q.astype(np.float32).reshape(-1, 1, 2), (float(c[0]), float(c[1])), False) >= 0
PAREDES = {'casa': ['#f2ece0', '#d9c6a8', '#c9d0d2', '#e6d6b0', '#c79a84', '#ffffff', '#b8c0ae'], 'bloque': ['#ffffff', '#e8d8c0', '#d8d8d4', '#d8c4a8'],
           'ladrillo': ['#ffffff', '#f0dcd0', '#e0c8b8'], 'oficina': ['#ffffff', '#e0d8cc', '#d0d6da'], 'vidrio': ['#ffffff', '#d8e4ec', '#c8dcd8'], 'garaje': ['#ffffff', '#ece4d8']}
TEJAS = ['#6e6660', '#8a7a6c', '#5c5a58', '#a08a78', '#787470', '#935c48']


def num(t):
    try:
        return float(str(t).split()[0].replace(',', '.'))
    except (ValueError, IndexError):
        return None


mallas, lista, sin = {}, [], 0
for e in mapa_hoy.piezas():
    t = e['tags']
    if not t.get('building') or t['building'] in ('no', 'demolished', 'construction') or t.get('demolished:building'):
        continue
    if e['id'] in (19624675, 429768183) or t.get('name') == 'Friendship Pavilion':          # están en salida/monumentos, con detalle
        continue
    for an in e['anillos']:
        p = ccw(an)
        area = abs(geo.area(p)) if len(p) > 2 else 0
        c = p.mean(0) if len(p) else np.zeros(2)
        if area < 9 or not (X0 + 5 < c[0] < X0 + AN - 5 and Y1 - AL + 5 < c[1] < Y1 - 5) or any(AQUI(c, q) for q in FUERA):
            continue
        q = mascara(p)
        dato = 'láser 2018'
        v = ALTO[q[0]][q[1]] if q else np.zeros(0)
        v = v[np.isfinite(v)]
        h = float(np.percentile(v, 65)) if len(v) > 4 else 0.
        if h < 2.2:
            pisos = num(t.get('building:levels'))
            h = num(t.get('height')) or (pisos * 3.6 + 1 if pisos else 0)
            dato = 'OpenStreetMap' if h else 'supuesta'
            h = h or (4. if area < 200 else 7.)
            sin += dato == 'supuesta'
        clase = t['building']
        if t.get('parking') or 'arage' in t.get('name', '') and area > 600:
            tipo = 'garaje'
        elif clase == 'roof' or t.get('amenity') == 'shelter':
            tipo = 'cubierta'
        elif area < 420 and h < 11:
            tipo = 'casa'
        elif h > 45:
            tipo = 'vidrio' if e['id'] % 3 else 'oficina'
        elif h > 16:
            tipo = 'oficina'
        else:
            tipo = 'ladrillo' if e['id'] % 2 else 'bloque'
        bor = p[np.linspace(0, len(p) - 1, min(len(p), 24)).astype(int)]
        zb = cota(bor[:, 0], bor[:, 1])
        z0, zs = float(np.min(zb)) - .4, float(np.median(zb))
        cen, ex, ey, a, b = rect(p)
        menudo = area < 140
        clave = int(cen[0] // 400), int(cen[1] // 400), menudo
        if clave not in mallas:
            mallas[clave] = pz.malla(f"hoy_{clave[0] + 3}_{clave[1] + 6}{'_menudo' if menudo else ''}", distancia_max=900 if menudo else 0, sombra=not menudo)
        m = mallas[clave]
        techo = color_techo(p)
        with m.en(*((0, 1) if menudo else (0, 1, 2))):
            if tipo == 'cubierta':                              # marquesinas y pérgolas: losa sobre postes
                losa(m, p, zs + h, 'edificios_azotea', techo)
                muros(m, p, zs + h - .3, zs + h, 'edificios_muro', '#d8d4c8', False)
                losa(m, p[::-1], zs + h - .3, 'edificios_muro', '#b8b4a8') if False else m.tri(np.array([[(*p[i], zs + h - .3) for i in tr[::-1]] for tr in triangular(p)]), 'edificios_muro', '#c8c4b8')
                for x, y in caja_o(cen, ex, ey, max(a - .5, .3), max(b - .5, .3)):
                    muros(m, np.array([(x - .1, y - .1), (x + .1, y - .1), (x + .1, y + .1), (x - .1, y + .1)]), z0, zs + h - .3, 'edificios_muro', '#98948a', False)
            elif tipo == 'casa':
                alero, recto = zs + float(np.clip(h * .78, 2.6, 7.5)), area / max(4 * a * b, 1) > .72
                w = caja_o(cen, ex, ey, a * .97, b * .97) if recto else p
                col = PAREDES[tipo][rng.integers(7)]
                muros(m, w, z0, alero, 'edificios_casa', col)
                if recto:
                    cuatro_aguas(m, cen, ex, ey, a * .97, b * .97, alero, float(np.clip(b * .42, .9, 2.6)), TEJAS[rng.integers(6)])
                else:
                    losa(m, w, alero, 'edificios_teja', TEJAS[rng.integers(6)])
            else:
                col = PAREDES[tipo][rng.integers(len(PAREDES[tipo]))]
                cuerpo = [(p, h, 0.)]
                if area > 700 and dato == 'láser 2018':          # por alturas: zócalo y torre
                    V = np.nan_to_num(ALTO[q[0]])
                    lo, hi = np.percentile(v, [25, 93])
                    if hi - lo > 7:
                        mid, bajo = (lo + hi) / 2, float(np.percentile(v[v < (lo + hi) / 2], 60))
                        cuerpo = [(p, max(bajo, 3.), 0.)]
                        alta = cv2.morphologyEx((q[1] & (V > mid)).astype(np.uint8), cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
                        alta = cv2.morphologyEx(alta, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
                        for w in contornos(alta > 0, q[2]):
                            s = mascara(w)
                            u = ALTO[s[0]][s[1]]
                            u = u[np.isfinite(u) & (u > mid)]
                            if len(u) > 20:
                                cuerpo.append((w, float(np.percentile(u, 60)), max(bajo, 3.)))
                for w, hh, desde in cuerpo:
                    extruye(m, w, zs + desde if desde else z0, zs + max(hh, 3.), f'edificios_{tipo}', col, techo, .7 if area > 250 else 0)
        lista.append({'osm': e['id'], 'nombre': t.get('name', ''), 'tipo': tipo, 'h': round(h, 1), 'altura': dato, 'p': np.round(p, 2).tolist()})
(SAL / 'edificios.json').write_text(json.dumps(lista, ensure_ascii=False), encoding='utf-8')
print(len(lista), 'edificios;', sin, 'con altura supuesta;', len(mallas), 'mallas')
pz.guardar(oclusion=False)
(SAL / 'ESTADO.txt').write_text('v1\n', encoding='utf-8')
