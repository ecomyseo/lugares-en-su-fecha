"""Suelo, paso 1: plano de tipos a 0,25 m y cotas a 0,5 m de Hermann Park a octubre de 1981.

    python -X utf8 tools/calco_1995.py && python -X utf8 tools/suelo_plano.py
    -> datos/suelo/tipos.npz (t, x0, y1, res), datos/suelo/altura.npz (la lee tools/cota.py), datos/suelo/bayou.json, datos/base/terreno.npz
"""
import json
import sys
from pathlib import Path

import cv2
import numpy as np
from scipy.ndimage import gaussian_filter1d, map_coordinates

sys.path.insert(0, str(Path(__file__).parent))
import barrio  # noqa: E402
import geo
import suelo_1981

R = Path(__file__).resolve().parents[1]
X0, X1, Y0, Y1, E = -500, 1010, -1660, 420, 4                 # E: píxeles por metro del plano de tipos
W, HH = (X1 - X0) * E, (Y1 - Y0) * E
(CESPED, PRADERA, GREEN, BOSQUE, TIERRA, ARENA, SENDA, HORMIGON, ASFALTO, PLAZA, EDIFICIO, AGUA, CANAL) = range(13)
NOMBRES = ['cesped', 'pradera', 'green', 'bosque', 'tierra', 'arena', 'senda', 'hormigon', 'asfalto', 'plaza', 'edificio', 'agua', 'canal']


def leer(n):
    return json.loads((R / n).read_text(encoding='utf-8'))


def px(q):
    q = np.asarray(q, float)
    return np.round(np.c_[(q[:, 0] - X0) * E - .5, (Y1 - q[:, 1]) * E - .5] * 16).astype(np.int32)


def poli(m, q, v=1):
    cv2.fillPoly(m, [px(q)], v, cv2.LINE_8, 4)


def linea(m, q, ancho, v=1):
    """Franja de ancho exacto (polígono desplazado, con discos en los codos)."""
    q = np.asarray(q, float)
    g = np.gradient(q, axis=0)
    n = np.c_[-g[:, 1], g[:, 0]] / np.maximum(np.hypot(*g.T), 1e-6)[:, None] * ancho / 2
    for i in range(len(q) - 1):
        cv2.fillConvexPoly(m, px([q[i] + n[i], q[i + 1] + n[i + 1], q[i + 1] - n[i + 1], q[i] - n[i]]), v, cv2.LINE_8, 4)


def asentar(z, t, h2, w2):
    """El terreno se acomoda a lo construido: explanada de cada edificio del zoo, balasto de la vía del tren y coronación del muro del lago."""
    from scipy.spatial import cKDTree
    yy, xx = np.mgrid[0:h2, 0:w2]
    xx, yy = X0 + (xx + .5) * .5, Y1 - (yy + .5) * .5
    agua = cv2.resize(np.isin(t, (AGUA, CANAL)).astype(np.uint8), (w2, h2), interpolation=cv2.INTER_NEAREST) > 0

    def llevar(z, puntos, cotas, pleno, fundido, solo=None):
        """z -> cota del punto más cercano hasta `pleno` metros, y de ahí a lo que hubiera en `fundido` metros más."""
        puntos = np.asarray(puntos, float)
        cerca = np.zeros((h2, w2), np.uint8)
        for a, b in puntos:
            cv2.circle(cerca, (int((a - X0) * 2), int((Y1 - b) * 2)), int((pleno + fundido) * 2) + 2, 1, -1)
        m = (cerca > 0) & ~agua & (True if solo is None else solo)
        d, i = cKDTree(puntos).query(np.c_[xx[m], yy[m]])
        k = np.clip((d - pleno) / fundido, 0, 1)
        k = k * k * (3 - 2 * k)
        z = z.copy()
        z[m] = np.asarray(cotas)[i] * (1 - k) + z[m] * k
        return z

    f = R / 'salida/zoo/huellas.json'
    if f.exists():
        for n, h in leer('salida/zoo/huellas.json').items():
            if not isinstance(h, dict) or 'cota_base' not in h:
                continue
            m = np.zeros((h2, w2), np.uint8)
            q = np.asarray(h['poligono_local'], float)
            cv2.fillPoly(m, [np.round(np.c_[(q[:, 0] - X0) * 2, (Y1 - q[:, 1]) * 2]).astype(np.int32)], 1)
            k = np.clip((cv2.distanceTransform(1 - m, cv2.DIST_L2, 5) * .5 - .6) / 4, 0, 1)
            k = np.where(agua, 1, k * k * (3 - 2 * k))
            z = h['cota_base'] * (1 - k) + z * k
    f = R / 'salida/lago/orilla.json'
    if f.exists():
        for cual in ('contorno_lago', 'contorno_estanque_largo'):
            o = np.asarray(leer('salida/lago/orilla.json')[cual], float)
            o = np.vstack([o, o[:1]])
            d = np.r_[0, np.cumsum(np.hypot(*np.diff(o[:, :2], axis=0).T))]
            s = np.arange(0, d[-1], .5)
            o = np.c_[[np.interp(s, d, o[:, i]) for i in range(3)]].T
            z = llevar(z, o[:, :2], o[:, 2] - .03, .8, 4)
    f = R / 'datos/trafico.json'
    if f.exists():
        for v in leer('datos/trafico.json')['trenes']:
            p = np.asarray(v['puntos'], float)
            z = llevar(z, p[:, :2], p[:, 2] - .20, 1.1, 2.5)
    z = suelo_1981.rebaja_paseo(np.c_[xx.ravel(), yy.ravel()], z.ravel(), 1.0).reshape(z.shape).astype(z.dtype)
    return z


def main():
    inv = leer('datos/inventario.json')['elementos']
    por = {e['id']: e for e in inv}
    calco = suelo_1981.calco_1981(leer('datos/suelo/calco_1995.json'))
    aguas = leer('datos/suelo/aguas.json')
    lago = leer('datos/lago_1995.json')['elementos']
    t = np.zeros((HH, W), np.uint8)
    nuevo = lambda: np.zeros((HH, W), np.uint8)

    # ---- hierba: calles del golf segadas y hojarasca bajo el arbolado cerrado
    golf = [(361, -262), (375, -330), (390, -420), (392, -545), (350, -615), (318, -650), (372, -712), (302, -700), (300, -790), (255, -850), (215, -905), (150, -1000), (62, -1165), (30, -1260), (10, -1312), (90, -1385),
            (200, -1392), (290, -1352), (372, -1262), (420, -1160), (490, -1070), (590, -975), (680, -905), (740, -862), (860, -845), (890, -770), (850, -640), (770, -480), (690, -350), (560, -190), (430, -180)]
    poli(t, golf, PRADERA)
    ar = leer('datos/arboles_1995.json')
    ar = np.asarray([a[:4] for a in (ar['arboles'] if isinstance(ar, dict) else ar)], float)
    copa = nuevo()
    for x, y, _, r in ar:
        cv2.circle(copa, tuple(int(v) for v in px([(x, y)])[0]), int((r + .5) * E * 16), 1, -1, cv2.LINE_8, 4)
    chico = cv2.resize(copa.astype(np.float32), (W // 8, HH // 8), interpolation=cv2.INTER_AREA)
    dens = cv2.resize(cv2.GaussianBlur(chico, (0, 0), 6 * E / 8), (W, HH), interpolation=cv2.INTER_LINEAR)
    ruido = cv2.resize(np.random.default_rng(1994).random((HH // 24 + 2, W // 24 + 2), np.float32), (W, HH), interpolation=cv2.INTER_CUBIC)
    t[(dens + .30 * (ruido - .5) > .56)] = BOSQUE
    # el campo de golf se siega también bajo los árboles sueltos
    g = nuevo()
    poli(g, golf)
    t[(g > 0) & (t == BOSQUE) & (dens < .85)] = CESPED

    # ---- zoo (salida/zoo/caminos.json, de abajo arriba)
    f = R / 'salida/zoo/caminos.json'
    if f.exists():
        c = json.loads(f.read_text(encoding='utf-8'))
        for e in c if isinstance(c, list) else c['poligonos']:
            if suelo_1981.patio_de_1995(e):
                continue
            poli(t, e['poligono'], {'cesped': CESPED, 'tierra': TIERRA, 'arena': ARENA, 'plaza': PLAZA, 'senda': SENDA, 'agua': AGUA}[e['tipo']])

    # ---- golf
    for e in inv:
        if e['tipo'] == 'green':
            poli(t, e['poligono_local'], GREEN)
    for e in inv:
        if e['tipo'] == 'bunker' and e['id'] not in suelo_1981.FUERA_BUNKERS:
            poli(t, e['poligono_local'], ARENA)

    # ---- firme: recintos de la máscara y líneas
    firme = cv2.imread(str(R / 'datos/suelo/firme_1995.png'), 0)
    sub = firme[int((600 - Y1) * 2):int((600 - Y0) * 2), int((X0 + 1068) * 2):int((X1 + 1068) * 2)] == 255
    m = cv2.morphologyEx(sub.astype(np.uint8), cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (13, 13)))
    m = cv2.GaussianBlur(cv2.resize(m.astype(np.float32), (W, HH), interpolation=cv2.INTER_CUBIC), (0, 0), 3) > .5
    v = {'asfalto': ASFALTO, 'hormigon': HORMIGON, 'senda': SENDA, 'tierra': TIERRA}
    for z in calco['zonas']:
        k = nuevo()
        poli(k, z['poligono'])
        k = ((k > 0) & m).astype(np.uint8)
        n, eti, est, _ = cv2.connectedComponentsWithStats(k, connectivity=4)
        for i in range(1, n):
            if est[i, 4] < 40 * E * E:
                k[eti == i] = 0
        n, eti, est, _ = cv2.connectedComponentsWithStats(1 - k, connectivity=4)              # huecos de coches y sombras
        for i in range(1, n):
            if est[i, 4] < 45 * E * E:
                k[eti == i] = 1
        t[k > 0] = v[z['clase']]
    for clase in ('tierra', 'senda', 'hormigon', 'asfalto'):
        for l in calco['lineas']:
            if l['clase'] == clase:
                linea(t, l['puntos'], l['ancho'], v[clase])
    for z in calco['anillos']:
        cv2.circle(t, tuple(int(q) for q in px([z['centro']])[0]), int(z['radio'] * E * 16), v[z['clase']], int(z['ancho'] * E), cv2.LINE_8, 4)
    for z in calco['parterres']:
        poli(t, z['poligono'], {**v, 'bosque': BOSQUE, 'cesped': CESPED}[z['clase']])
    # glorieta de Sam Houston: calzada, césped, paseo de lado a lado y anillo de la estatua
    c0 = tuple(int(q) for q in px([(1.5, -3)])[0])
    disco = lambda r, val: cv2.circle(t, c0, int(r * E * 16), val, -1, cv2.LINE_8, 4)
    disco(55, ASFALTO), disco(41.5, CESPED)
    cv2.circle(t, c0, int(17 * E * 16), HORMIGON, int(2 * E), cv2.LINE_8, 4)
    poli(t, [(-4, -44), (7, -44), (7, 38), (-4, 38)], HORMIGON)
    disco(8, HORMIGON)
    # fuente Mecom: isla de césped ovalada (el vaso es de «monumentos»)
    cv2.ellipse(t, (tuple(float(q) / 16 for q in px([(2, 269)])[0]), (2 * 23 * E, 2 * 36 * E), 32), CESPED, -1)

    for z in suelo_1981.APARCAMIENTOS:                                # ortofoto de 1983
        poli(t, z['poligono'], v[z['clase']])
    for _, clase, q in suelo_1981.PIEZAS:
        poli(t, q, NOMBRES.index(clase))

    # donde salida/vehiculos aparca coches vistos en la ortofoto de 1983, firme: ningún coche sobre la hierba
    f = R / 'salida/vehiculos/huellas.json'
    if f.exists():
        k = nuevo()
        for h in leer('salida/vehiculos/huellas.json'):
            poli(k, h['poli'])
        r = lambda m_: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (int(m_ * E) * 2 + 1,) * 2)
        k = cv2.erode(cv2.dilate(k, r(4)), r(2.5))
        t[(k > 0) & np.isin(t, (CESPED, PRADERA, BOSQUE, TIERRA))] = ASFALTO

    # ---- calles y aparcamientos de fuera del parque
    barrio.pintar(t, calco, {'asfalto': ASFALTO, 'hormigon': HORMIGON, 'senda': SENDA, 'agua': AGUA, 'canal': CANAL, 'hierbas': (CESPED, BOSQUE)}, px, linea, X0, Y1, E)
    k = nuevo()
    for q in suelo_1981.ARBOLADO_1983:
        poli(k, q)
    t[(k > 0) & (t == CESPED)] = BOSQUE

    # ---- edificios
    for e in inv:
        if e['tipo'] in ('edificio', 'museo') and e.get('poligono_local') and e.get('estado_1981') != 'no_existia':
            poli(t, e['poligono_local'], EDIFICIO)

    # ---- bordes de caminos: los tramos de anchos distintos dejaban dientes
    firme_, blando_ = np.isin(t, (SENDA, HORMIGON, PLAZA)), np.isin(t, (CESPED, PRADERA, BOSQUE, TIERRA))
    borra = lambda m_: cv2.GaussianBlur(m_.astype(np.float32), (0, 0), .8 * E)
    duro_ = (firme_ | blando_) & (borra(firme_) > .5 * borra(firme_ | blando_))
    gana_, pierde_ = duro_ & ~firme_, firme_ & ~duro_
    peso_ = [borra(t == c_) for c_ in (HORMIGON, SENDA, PLAZA)]
    t[gana_] = np.array([HORMIGON, SENDA, PLAZA], t.dtype)[np.argmax([p_[gana_] for p_ in peso_], 0)]
    peso_ = [borra(t == c_) for c_ in (CESPED, PRADERA, BOSQUE, TIERRA)]
    t[pierde_] = np.array([CESPED, PRADERA, BOSQUE, TIERRA], t.dtype)[np.argmax([p_[pierde_] for p_ in peso_], 0)]

    # ---- cotas a 0,5 m
    z = cv2.imread(str(R / 'datos/base/terreno.tif'), cv2.IMREAD_UNCHANGED)
    z = cv2.GaussianBlur(z, (0, 0), 1.6)
    h2, w2 = HH // 2, W // 2
    M = np.float32([[.5, 0, X0 + 1068 - .25], [0, .5, 600 - Y1 - .25]])
    z = cv2.warpAffine(z, M, (w2, h2), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP).astype(np.float32)

    # láminas de agua: el contorno manda, punto a punto
    ag = nuevo()
    polis = {}
    for n, a in aguas.items():
        if isinstance(a, dict) and a.get('poligono') and n not in suelo_1981.FUERA_AGUAS:
            polis[n] = [geo.a_local(*p) for p in lago[a['poligono']]['puntos']]
            poli(ag, polis[n])
            poli(t, polis[n], AGUA)
    for n, a in suelo_1981.AGUAS_1981.items():
        polis[n], aguas[n] = a['puntos'], a
        poli(ag, polis[n])
        poli(t, polis[n], AGUA)
    for n, q in polis.items():
        k = nuevo()
        poli(k, q)
        nivel = aguas[n]['nivel']
        d = cv2.resize(cv2.distanceTransform(k, cv2.DIST_L2, 5) / E, (w2, h2), interpolation=cv2.INTER_AREA)
        fuera = cv2.resize(cv2.distanceTransform(1 - k, cv2.DIST_L2, 5) / E, (w2, h2), interpolation=cv2.INTER_AREA)
        fondo = nivel - .25 - np.minimum(d * .45, 1.25)
        z = np.where(d > .3, fondo, z)
        # orilla: nunca por debajo de la lámina, y con talud suave hasta el terreno medido
        borde = nivel + (.32 if n in ('lago', 'largo') else .12)
        cerca = np.clip(fuera / 5, 0, 1)
        talud = borde * (1 - cerca) + np.maximum(z, borde) * cerca
        # donde hay muro el talud manda aunque el lidar de 2001 (ya con las obras) dé más: dejaba picos de hierba sobre el bordillo
        z = np.where((d <= .3) & (fuera < 5), talud if n in ('lago', 'largo') else np.maximum(z, talud), z)

    # bayou: eje llevado al centro del cauce medido
    q = np.asarray(por['brays_bayou']['linea_local'], float)
    d = np.r_[0, np.cumsum(np.hypot(*np.diff(q, axis=0).T))]
    s = np.arange(0, d[-1], 4.0)
    q = np.c_[np.interp(s, d, q[:, 0]), np.interp(s, d, q[:, 1])]
    q = np.c_[gaussian_filter1d(q[:, 0], 4), gaussian_filter1d(q[:, 1], 4)]
    ter = cv2.imread(str(R / 'datos/base/terreno.tif'), cv2.IMREAD_UNCHANGED)
    for _ in range(2):
        g_ = np.gradient(q, axis=0)
        nn = np.c_[-g_[:, 1], g_[:, 0]] / np.hypot(*g_.T)[:, None]
        of = np.arange(-26, 26.1, 1)
        P = q[:, None] + nn[:, None] * of[:, None]
        zz = map_coordinates(ter, [600 - P[..., 1] - .5, P[..., 0] + 1068 - .5], order=1, mode='nearest')
        peso = np.clip(3.4 - zz, 0, 1)
        ok = peso.sum(1) > 5
        c_ = np.where(ok, (peso * of).sum(1) / np.maximum(peso.sum(1), 1e-6), np.nan)
        i = np.arange(len(q))
        c_ = np.interp(i, i[ok], c_[ok])
        q = q + nn * gaussian_filter1d(c_, 3)[:, None]
    dist = np.full((HH, W), 255, np.uint8)
    cv2.polylines(dist, [px(q)], False, 0, 1, cv2.LINE_8, 4)
    dist = cv2.distanceTransform(dist, cv2.DIST_L2, 5) / E
    d2 = cv2.resize(dist, (w2, h2), interpolation=cv2.INTER_AREA)
    nb = aguas['bayou']['nivel']
    perfil = np.where(d2 < 9, nb - .9, nb - .9 + (d2 - 9) * .55)
    z = np.where(d2 < 18, np.minimum(z, perfil), z)
    # bajo los puentes el lidar trae el tablero o lo rellena: cauce tipo
    zs = cv2.GaussianBlur(z, (0, 0), 8)
    t[(dist < 9 + .9 / .55)] = AGUA
    t[(dist >= 9 + .9 / .55) & (dist < 16.5)] = CANAL
    json.dump({'nivel': nb, 'media_anchura': 9 + .9 / .55, 'eje': q.round(2).tolist()}, open(R / 'datos/suelo/bayou.json', 'w'))
    # las calles que cruzan el cauce van por puente: ahí el suelo es talud
    z1 = cv2.resize(z, (W, HH), interpolation=cv2.INTER_LINEAR)
    t[(dist < 45) & (z1 < 9.0) & np.isin(t, (ASFALTO, HORMIGON, SENDA))] = CESPED

    # canal de desagüe que entra en el bayou (Z8b-03): solera a ras del cauce y taludes de 3 m a cada lado
    k = np.zeros((h2, w2), np.uint8)
    cv2.polylines(k, [np.round(np.c_[([-109, -66] - np.float64(X0)) * 2, (Y1 - np.array([-1539, -1586.])) * 2]).astype(np.int32)], False, 1, 1)
    de_canal = cv2.distanceTransform(1 - k, cv2.DIST_L2, 5) * .5
    z = np.where(de_canal < 9, np.minimum(z, nb - .7 + np.maximum(de_canal - 3, 0) * .6), z)

    # calzadas: rasante alisada y 12 cm por debajo del bordillo (el escalón lo pone la malla)
    cal = cv2.resize((t == ASFALTO).astype(np.float32), (w2, h2), interpolation=cv2.INTER_AREA)
    num = cv2.GaussianBlur(z * cal, (0, 0), 7)
    den = cv2.GaussianBlur(cal, (0, 0), 7)
    lisa = num / np.maximum(den, 1e-3)
    p = cv2.GaussianBlur((cal > .5).astype(np.float32), (0, 0), 1.5)
    z = z * (1 - p) + np.where(den > .02, lisa, z) * p

    z = asentar(z, t, h2, w2)

    # bordes sin escalera de píxeles
    np.savez_compressed(R / 'datos/suelo/tipos.npz', t=t, x0=X0, y1=Y1, res=1 / E, nombres=NOMBRES)
    np.savez_compressed(R / 'datos/suelo/altura.npz', z=z.astype(np.float32), x0=X0, y1=Y1, res=.5)
    np.savez_compressed(R / 'datos/base/terreno.npz', a=z.astype(np.float32), x0=X0, y1=Y1, paso=.5)
    u, c = np.unique(t, return_counts=True)
    print({NOMBRES[i]: round(n / E / E) for i, n in zip(u, c)}, 'z', z.min(), z.max())
    col = np.array([[90, 150, 90], [90, 190, 120], [80, 230, 120], [60, 90, 70], [90, 130, 160], [170, 220, 235], [190, 200, 205], [215, 220, 222], [95, 95, 95], [170, 180, 200], [60, 60, 160], [150, 100, 40], [200, 200, 180]], np.uint8)
    cv2.imwrite(str(R / 'datos/suelo/tipos_vista.png'), cv2.resize(col[t], None, fx=.25, fy=.25, interpolation=cv2.INTER_AREA))


if __name__ == '__main__':
    main()
