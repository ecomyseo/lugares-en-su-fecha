"""Se recorre a pie el North End, sin navegador, con la misma colisión del motor (D:/dev/motor-web).

    python -X utf8 tools/caminar.py [--raiz D:/dev/boston-1981/_monta] [--montado]

La rejilla se monta con tools/caminar_rejilla.mjs (el mismo código que la fábrica) sobre las mallas de <raíz>/salida y la lista de
tools/zona_web.py; con --montado se lee la que ya dejó la fábrica en <raíz>/web/datos. Informe: datos/revision/caminar_informe.json.
"""
import heapq
import json
import math
import shutil
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
import zona_web  # noqa: E402
from cota import cota  # noqa: E402

R = Path(__file__).resolve().parents[1]
TMP = R / 'registros/caminar'
RAIZ = Path(sys.argv[sys.argv.index('--raiz') + 1]) if '--raiz' in sys.argv else (R / '_monta' if (R / '_monta/salida').is_dir() else R)
PASO_PIE, ESCALON_MAX, BAJADA, OJOS = .25, .25, .6, 1.65
PINTADO = ('pintura', 'tapa', 'freedom_trail', 'reja')
DE_CAMPO = ('campo/', 'arboles/', 'mobiliario/', 'vehiculos/', 'calle_1981/', 'cesped/')   # van a caminar_fallos.json
leer = lambda p: json.loads(Path(p).read_text(encoding='utf-8'))


def nodo(*args):
    r = subprocess.run([shutil.which('node'), '--max-old-space-size=4096', str(R / 'tools/caminar_rejilla.mjs'), *map(str, args)],
                       stdin=subprocess.DEVNULL, capture_output=True, text=True, encoding='utf-8')
    if r.returncode:
        raise SystemExit(r.stderr[-3000:])
    return r.stdout.strip()


class Rejilla:
    """La consulta de src/mandos/colision.js: suelo(x, y, z) = el piso más alto que no pase de z + escalón y no baje más de 0,6."""

    def __init__(self, d):
        j = leer(d / 'colision.json')
        self.paso, (self.x0, self.y0), (self.nx, self.ny) = j['paso'], j['origen'], j['n']
        v = np.fromfile(d / 'colision.bin', '<i2').reshape(j['capas'], self.ny, self.nx)
        self.h = np.where(v == j['vacio'], np.nan, j['z0'] + v * j['escala'])
        self.hay = ~np.isnan(self.h[0])
        self.esc = j['escalon']
        # listas planas de Python: la consulta casilla a casilla de numpy era veinte veces más lenta
        self.capa = [memoryview(np.ascontiguousarray(c).ravel()) for c in self.h]

    def casilla(self, x, y):
        return int(math.floor((x - self.x0) / self.paso)), int(math.floor((y - self.y0) / self.paso))

    def centro(self, i, j):
        return self.x0 + (i + .5) * self.paso, self.y0 + (j + .5) * self.paso

    def pisos(self, i, j):
        if not (0 <= i < self.nx and 0 <= j < self.ny):
            return []
        k = j * self.nx + i
        return [z for c in self.capa if (z := c[k]) == z]

    def suelo(self, x, y, z):
        for h in self.pisos(*self.casilla(x, y)):
            if h <= z + self.esc:
                return h if h >= z - BAJADA else None
        return None

    def cerca(self, x, y, radio, z=None):
        """La casilla pisable más cercana a (x, y): (distancia, i, j, z) o None. Con z, el piso más parecido."""
        i0, j0 = self.casilla(x, y)
        n = int(radio / self.paso) + 1
        a, b = max(0, i0 - n), max(0, j0 - n)
        jj, ii = np.nonzero(self.hay[b:j0 + n + 1, a:i0 + n + 1])
        if not len(ii):
            return None
        d = np.hypot(self.x0 + (ii + a + .5) * self.paso - x, self.y0 + (jj + b + .5) * self.paso - y)
        k = int(d.argmin())
        if d[k] > radio:
            return None
        i, j = int(ii[k]) + a, int(jj[k]) + b
        p = self.pisos(i, j)
        return float(d[k]), i, j, (p[0] if z is None else min(p, key=lambda h: abs(h - z)))

    def camino(self, a, b, dentro=None, tope=900000):
        """A* de la casilla a = (i, j, z) a b, con el escalón del motor. dentro(x, y) limita el corredor."""
        def clave(i, j, z):
            return i, j, round(z, 1)
        meta = (b[0], b[1])
        h = lambda i, j: math.hypot(i - meta[0], j - meta[1])
        cola = [(h(a[0], a[1]), 0.0, a, None)]
        padre, coste = {}, {clave(*a): 0.0}
        while cola:
            _, g, (i, j, z), de = heapq.heappop(cola)
            k = clave(i, j, z)
            if k in padre:
                continue
            padre[k] = (de, (i, j, z))
            if (i, j) == meta and abs(z - b[2]) < .9:
                out = []
                while k is not None:
                    de, p = padre[k]
                    out.append(p)
                    k = de
                return out[::-1]
            if len(padre) > tope:
                break
            for di, dj, d in ((1, 0, 1), (-1, 0, 1), (0, 1, 1), (0, -1, 1), (1, 1, 1.414), (1, -1, 1.414), (-1, 1, 1.414), (-1, -1, 1.414)):
                u, v = i + di, j + dj
                if dentro and not dentro(*self.centro(u, v)):
                    continue
                for w in self.pisos(u, v):
                    if abs(w - z) <= self.esc and (d == 1 or (self.pisos(i + di, j) and self.pisos(i, j + dj))):
                        n = clave(u, v, w)
                        # pegado a la pared cuesta más: así se va por el medio, como anda una persona
                        c = g + d * (1 if all(self.pisos(u + e, v + f) for e, f in ((2, 0), (-2, 0), (0, 2), (0, -2))) else 1.6)
                        if c < coste.get(n, 1e18):
                            coste[n] = c
                            heapq.heappush(cola, (c + h(u, v), c, (u, v, w), k))
        return None


def remuestrear(linea, paso):
    out = [np.asarray(linea[0], float)]
    for a, b in zip(linea, linea[1:]):
        a, b = np.asarray(a, float), np.asarray(b, float)
        n = max(1, int(math.ceil(np.linalg.norm(b - a) / paso)))
        out += [a + (b - a) * k / n for k in range(1, n + 1)]
    return out


def a_polilinea(x, y, lineas):
    m = 1e18
    for l in lineas:
        for a, b in zip(l, l[1:]):
            dx, dy = b[0] - a[0], b[1] - a[1]
            t = max(0, min(1, ((x - a[0]) * dx + (y - a[1]) * dy) / (dx * dx + dy * dy or 1)))
            m = min(m, math.hypot(x - a[0] - t * dx, y - a[1] - t * dy))
    return m


def andar(G, casillas):
    """Camina a pasos de 25 cm por la lista de casillas; devuelve los puntos [x, y, z] y los fallos del paso."""
    pts = [[*G.centro(*c[:2]), c[2]] for c in casillas]
    linea = remuestrear([p[:2] for p in pts], PASO_PIE) if len(pts) > 1 else [np.array(pts[0][:2])]
    z, sale, fallos = pts[0][2], [], []
    for x, y in linea:
        h = G.suelo(float(x), float(y), z)
        if h is None:
            p = G.pisos(*G.casilla(x, y))
            fallos.append(('se cae' if p and max(p) < z - BAJADA else 'atascado', float(x), float(y), z))
            h = min(p, key=lambda v: abs(v - z)) if p else z
        elif abs(h - z) > ESCALON_MAX:
            fallos.append(('escalón %+.2f m' % (h - z), float(x), float(y), z))
        z = h
        sale.append([float(x), float(y), z])
    return sale, fallos


def nucleo(calles, a, b):
    """El punto donde se cruzan (o casi) las calles a y b."""
    pa = [p for c in calles if c['nombre'] == a for p in remuestrear(c['eje'], 1)]
    pb = np.array([p for c in calles if c['nombre'] == b for p in remuestrear(c['eje'], 1)])
    d = [(np.hypot(*(pb - p).T).min(), i) for i, p in enumerate(pa)]
    return pa[min(d)[1]]


def centro_malla(clave):
    q = zona_web.vertices(RAIZ / 'salida' / (clave + '.glb'))
    x, y = q[:, 0], -q[:, 2]
    return float(x.min()), float(y.min()), float(x.max()), float(y.max())


def main():
    TMP.mkdir(parents=True, exist_ok=True)
    zona_web.SAL = RAIZ / 'salida'
    Z, _ = zona_web.zona()
    (TMP / 'zona.json').write_text(json.dumps(Z, ensure_ascii=False), encoding='utf-8')
    if '--montado' in sys.argv:
        dr = RAIZ / 'web/datos'
    elif '--reusa' in sys.argv:
        dr = TMP
    else:
        dr = TMP
        print(nodo('rejilla', RAIZ, TMP / 'zona.json', TMP), flush=True)
    G = Rejilla(dr)
    calles = leer(R / 'datos/suelo/calles.json')
    tramos = [c for c in calles if c.get('nombre') and any(abs(x) < 640 and -920 < y < 240 for x, y in c['eje'])]
    sondas, avisos = [], []            # (x, y, z, de dónde)
    fallos = []                        # dict(tipo, donde, x, y, z, m=longitud)
    metros = Counter()
    andados = []

    def fallo(tipo, donde, x, y, z=None, **k):
        fallos.append(dict(tipo=tipo, donde=donde, x=round(float(x), 1), y=round(float(y), 1), z=round(float(cota(x, y) if z is None else z), 2), **k))

    def apunta(nombre, pts, malos):
        metros[nombre] += sum(math.dist(a[:2], b[:2]) for a, b in zip(pts, pts[1:]))
        andados.extend((p[0], p[1], p[2], nombre) for p in pts)
        for t, x, y, z in malos:
            fallo(t, nombre, x, y, z)

    # 1) el recorrido del encargo, por Prince y por Fleet
    ini = G.cerca(*Z['inicio'][:2], 3, Z['inicio'][2])
    plato = G.cerca(33, -61, 6)
    a, b, c, d = centro_malla('campo/langone')
    langone = G.cerca((a + c) / 2, (b + d) / 2, 60)
    for via in ('Prince Street', 'Fleet Street'):
        nombre = f'recorrido por {via.split()[0]}'
        hitos = [('casa de Revere', ini)]
        pasos = [('North Square', None), ('North Square', via), (via, 'Hanover Street'), ('Hanover Street', 'Charter Street'), ('Charter Street', 'Commercial Street')]
        calle = ['North Square', 'North Square', via, 'Hanover Street', 'Charter Street', 'Commercial Street', None]
        for (s, t) in pasos[1:]:
            p = nucleo(calles, s, t)
            hitos.append((f'{s} con {t}', G.cerca(*p, 15)))
        hitos += [('plato del campo Puopolo', plato), ('Langone Park', langone)]
        for k, ((na, p), (nb, q)) in enumerate(zip(hitos, hitos[1:])):
            if p is None or q is None:
                fallo('sin suelo', nombre, *(Z['inicio'][:2] if p is None else (33, -61)), nota=f'{na} → {nb}')
                continue
            via_k = {0: 'North Square', 1: via, 2: 'Hanover Street', 3: 'Charter Street'}.get(k)
            ejes = [c['eje'] for c in calles if c['nombre'] == via_k]
            ruta = G.camino(p[1:], q[1:], (lambda x, y: a_polilinea(x, y, ejes) < 11) if ejes else None, 400000)
            if ruta is None:
                if ejes:
                    fallo('atascado', nombre, *G.centro(*p[1:3]), nota=f'no se puede ir por {via_k} de {na} a {nb}: hay que rodear')
                ruta = G.camino(p[1:], q[1:])
            if ruta is None:
                fallo('no se llega', nombre, *G.centro(*q[1:3]), nota=f'{na} → {nb}')
                continue
            apunta(nombre, *andar(G, ruta))

    print('recorrido andado', flush=True)
    # 2) las 288 calles: se sigue el eje; donde no se puede se busca a los lados, y entre punto y punto tiene que haber camino
    for n, t in enumerate(tramos):
        nombre = t['nombre']
        medio = t['ancho'] / 2 + 1.0
        eje = [p for p in remuestrear(t['eje'], 2.0) if abs(p[0]) < 598 and -878 < p[1] < 198]
        prev, hueco = None, []

        def cierra(nota):
            if hueco:
                largo = 2.0 * len(hueco)
                if largo >= 4:
                    m = hueco[len(hueco) // 2]
                    fallo('atascado', nombre, *m, m=round(largo), nota=nota)
                    sondas.extend((float(x), float(y), float(cota(x, y)), ('hueco', len(fallos) - 1)) for x, y in hueco[::2])
                hueco.clear()

        for p in eje:
            c = G.cerca(*p, medio, float(cota(*p)))
            if c is None:
                hueco.append(p)
                continue
            cierra('sin sitio donde pisar en todo el ancho de la calle')
            if prev is not None:
                q, pq = prev
                lin = [[pq.tolist(), p.tolist()]]
                ruta = G.camino(q[1:], c[1:], lambda x, y: a_polilinea(x, y, lin) < medio + 1.5, 4000)
                if ruta is None:
                    fallo('atascado', nombre, *((p + pq) / 2), m=round(float(np.linalg.norm(p - pq))), nota='cortada: no se pasa de un lado al otro')
                    sondas.extend((float(x), float(y), float(cota(x, y)), ('hueco', len(fallos) - 1)) for x, y in remuestrear([pq, p], .5))
                else:
                    apunta(nombre, *andar(G, ruta))
            prev = (c, p)
        cierra('sin sitio donde pisar en todo el ancho de la calle')

    print('calles andadas', flush=True)
    # 2b) plazas, Prado, iglesias, cementerio, terraza, muelles y Columbus Park: se llega y se cruzan
    capas = leer(R / 'datos/suelo/capas.json')
    areas = [('North Square', 'historicos/north_square'), ('Rachel Revere', 'historicos/rachel_revere_square'), ('Prado', 'historicos/paul_revere_mall'),
             ("Copp's Hill", 'historicos/copps_hill'), ("Copp's Hill Terrace", 'historicos/copps_terrace'), ('campo Puopolo', 'campo/puopolo'),
             ('Langone', 'campo/langone'), ('bochas', 'campo/bochas'), ('orilla', 'campo/orilla')]
    sitios = []
    for nombre, clave in areas:
        a, b, c, d = centro_malla(clave)
        sitios.append((nombre, (a, b, c, d)))
    sitios.append(('Old North (Salem Street y jardín)', (0, -275, 40, -235)))
    park = [p for p in capas['hierba'] if 250 < np.mean([q[0] for q in p[0]]) < 480 and -900 < np.mean([q[1] for q in p[0]]) < -550]
    if park:
        q = np.array([v for p in park for v in p[0]])
        sitios.append(('Columbus Park', (*q.min(0), *q.max(0))))
    for k, p in enumerate(capas['muelle']):
        q = np.array(p[0])
        ext = q.max(0) - q.min(0)
        if min(ext) > 4 and np.abs(q[:, 0]).max() < 590 and q[:, 1].min() > -870 and q[:, 1].max() < 190:
            sitios.append((f'muelle {k}', (*q.min(0), *q.max(0))))
    areas_r = {}
    for nombre, (a, b, c, d) in sitios:
        i0, j0 = G.casilla(a, b)
        i1, j1 = G.casilla(c, d)
        jj, ii = np.nonzero(G.hay[j0:j1 + 1, i0:i1 + 1])
        frac = len(ii) / max(1, (i1 - i0 + 1) * (j1 - j0 + 1))
        areas_r[nombre] = dict(caja=[round(float(v), 1) for v in (a, b, c, d)], m2_pisables=round(len(ii) * G.paso ** 2), parte=round(frac, 2))
        if not len(ii):
            fallo('no se llega', nombre, (a + c) / 2, (b + d) / 2)
            continue
        # se cruza la zona de punta a punta: de la casilla más al suroeste a la más al nordeste, y de la otra diagonal
        for f in (ii + jj, ii - jj):
            u, v = int(f.argmin()), int(f.argmax())
            p = (int(ii[u]) + i0, int(jj[u]) + j0)
            q = (int(ii[v]) + i0, int(jj[v]) + j0)
            ruta = G.camino((*p, G.pisos(*p)[0]), (*q, G.pisos(*q)[0]), tope=200000)
            if ruta:
                apunta(nombre, *andar(G, ruta))
            elif G.camino(ini[1:], (*q, G.pisos(*q)[0]), tope=600000) is None:
                avisos.append(f'{nombre}: la punta {G.centro(*q)} no se alcanza desde la casa de Revere')

    print('zonas andadas', flush=True)
    # 3) salidas y lugares
    puntos = [('salida inicial', Z['inicio'][:2], None, None)]
    puntos += [(f"vista {v['nombre']}", v['pos'][:2], v['pos'][2], v['mira']) for v in Z['vistas'] if v['nombre'] != 'cenital']
    lug = leer(R / 'web/mandos/lugares.json')['lugares'] if (R / 'web/mandos/lugares.json').exists() else []
    puntos += [(f"lugar {p['id']}", p['llegada']['pos'], None, p['llegada']['mira']) for p in lug]
    rayos = []
    for nombre, pos, zo, mira in puntos:
        c = G.cerca(*pos, 30, None if zo is None else zo - OJOS)
        dist = 99 if c is None else c[0]
        if dist > .5:
            fallo('punto sin suelo firme', nombre, *pos, nota=f'el piso más cercano está a {dist:.1f} m: ' + (f'{G.centro(*c[1:3])}' if c else 'ninguno'))
        if c is None or mira is None:
            continue
        ojo = np.array([*pos, c[3] + OJOS])
        v = np.array(mira, float) - ojo
        largo = float(np.linalg.norm(v[:2]))
        for s in np.arange(.25, min(3.0, largo * .6), .25):
            p = ojo + v * (s / largo)
            sondas.append((float(p[0]), float(p[1]), float(p[2]) - 1.05, ('delante', nombre, float(s))))
    # sondas: lo andado cada metro
    vistos = set()
    for x, y, z, nombre in andados:
        k = (round(x), round(y), round(z))
        if k not in vistos:
            vistos.add(k)
            sondas.append((x, y, z, ('paso', nombre)))
    sondas += [(f['x'], f['y'], f['z'], ('fallo', i)) for i, f in enumerate(fallos) if f['tipo'].startswith(('escalón', 'se cae', 'atascado', 'punto')) and 'm' not in f]
    (TMP / 'puntos.json').write_text(json.dumps([s[:3] for s in sondas]), encoding='utf-8')
    nodo('sondas', RAIZ, TMP / 'puntos.json', TMP / 'sondas.json')
    res = leer(TMP / 'sondas.json')

    culpas = defaultdict(Counter)
    delante = {}
    macizo = defaultdict(list)
    dobles = defaultdict(list)
    agujeros = []
    for (x, y, z, que), r in zip(sondas, res):
        s = {k: sorted(set(v)) for k, v in r['s'].items()}
        if que[0] in ('hueco', 'fallo'):
            culpas[que[1]].update(r['m'].keys())
            if que[0] == 'fallo':
                culpas[que[1]].update(k for k, v in s.items() if any(z - .7 < h < z + .5 for h in v))
            if que[0] == 'hueco' and not s:
                culpas[que[1]]['sin suelo dibujado'] += 1
        elif que[0] == 'delante':
            if r['m'] and que[1] not in delante:
                delante[que[1]] = (x, y, z, que[2], sorted(r['m']))
        else:
            for k in r['m']:
                if not k.startswith('suelo/'):
                    macizo[k].append((x, y, z, que[1]))
            # lo pintado encima (líneas, tapas, la línea de ladrillo) no es un suelo, y el techo de un coche tampoco
            caras = sorted((h, k) for k, v in s.items() if not (k.startswith(('vehiculos/', 'arboles/')) or any(n in k for n in PINTADO))
                           for h in v if z - .5 < h < z + .45)
            if not caras:
                agujeros.append((x, y, z, que[1]))
            for (ha, ka), (hb, kb) in zip(caras, caras[1:]):
                # piezas distintas puestas una sobre otra es lo normal (la plaza sobre la calle): falla si parpadean o queda un palmo en hueco
                if ka != kb and (hb - ha < .012 or .15 < hb - ha < .42):
                    dobles[tuple(sorted((ka, kb)))].append((x, y, z, round(hb - ha, 3)))
    for i, c in culpas.items():
        fallos[i]['culpa'] = [k for k, _ in c.most_common(4)]
    for n, (x, y, z, s, m) in delante.items():
        fallo('algo delante de la cámara', n, x, y, z, nota=f'a {s:.2f} m', culpa=m)

    def agrupa(l, radio=8.0):
        g = []
        for p in l:
            for q in g:
                if abs(p[0] - q[0][0]) < radio and abs(p[1] - q[0][1]) < radio:
                    q.append(p)
                    break
            else:
                g.append([p])
        return g

    for k, l in macizo.items():
        for g in agrupa(l):
            fallo('se atraviesa o se roza algo macizo', g[0][3], *g[0][:3], culpa=[k], veces=len(g))
    for g in agrupa(agujeros):
        fallo('hueco en el suelo', g[0][3], *g[0][:3], veces=len(g))
    for k, l in dobles.items():
        for g in agrupa(l, 40):
            fallo('dos suelos superpuestos', 'suelo', *g[0][:3], culpa=list(k), veces=len(g), nota=f'separados {max(p[3] for p in g):.3f} m')

    info = dict(raiz=str(RAIZ).replace('\\', '/'), metros={k: round(v) for k, v in metros.items()}, metros_total=round(sum(metros.values())), tramos=len(tramos),
                m2_pisables=round(int(G.hay.sum()) * G.paso ** 2), areas=areas_r, avisos=avisos, resumen=dict(Counter(f['tipo'].split(' +')[0].split(' -')[0] for f in fallos)),
                fallos=fallos)
    (R / 'datos/revision/caminar_informe.json').write_text(json.dumps(info, ensure_ascii=False, indent=1), encoding='utf-8')
    suyos = [f for f in fallos if any(c.startswith(DE_CAMPO) for c in f.get('culpa', [])) or f['tipo'] == 'no se llega'
             or f['donde'].startswith(('campo', 'Langone', 'orilla', 'bochas', 'muelle'))]
    (R / 'datos/revision/caminar_fallos.json').write_text(json.dumps(
        {'que': 'fallos a pie de campo, árboles, mobiliario, coches y calles sin dueño; tools/caminar.py', 'fallos': suyos}, ensure_ascii=False, indent=1), encoding='utf-8')
    print(f"andados {info['metros_total']} m; {info['tramos']} tramos; {len(fallos)} fallos")
    print(json.dumps(info['resumen'], ensure_ascii=False))
    print({k: v for k, v in info['metros'].items() if k.startswith('recorrido')})


if __name__ == '__main__':
    main()
