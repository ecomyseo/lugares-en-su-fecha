"""Mirar sin navegador ni GPU: planta junto a la aérea, y vistas a la altura de los ojos pintadas con un rasterizador propio (CPU)."""
import math

import numpy as np
from numba import njit
from PIL import Image, ImageDraw

from .comun import leer
from .malla import leer_glb


@njit(cache=False)
def rasterizar(S, W, uv, tri, textura, tex, color, luz, zbuf, img):
    """S: (n, 2) pantalla; W: (n,) 1/profundidad; color por vértice; luz por triángulo."""
    alto, ancho = zbuf.shape
    th, tw = tex.shape[0], tex.shape[1]
    for t in range(tri.shape[0]):
        a, b, c = tri[t, 0], tri[t, 1], tri[t, 2]
        x0, y0, x1, y1, x2, y2 = S[a, 0], S[a, 1], S[b, 0], S[b, 1], S[c, 0], S[c, 1]
        area = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)
        if abs(area) < 1e-9:
            continue
        for y in range(max(0, int(min(y0, y1, y2))), min(alto, int(max(y0, y1, y2)) + 1)):
            for x in range(max(0, int(min(x0, x1, x2))), min(ancho, int(max(x0, x1, x2)) + 1)):
                px, py = x + 0.5, y + 0.5
                l1 = ((px - x0) * (y2 - y0) - (x2 - x0) * (py - y0)) / area
                l2 = ((x1 - x0) * (py - y0) - (px - x0) * (y1 - y0)) / area
                l0 = 1 - l1 - l2
                if l0 < -1e-4 or l1 < -1e-4 or l2 < -1e-4:
                    continue
                w = l0 * W[a] + l1 * W[b] + l2 * W[c]
                if w <= zbuf[y, x]:
                    continue
                k0, k1, k2 = l0 * W[a] / w, l1 * W[b] / w, l2 * W[c] / w
                base = np.zeros(3)
                if textura:
                    u = k0 * uv[a, 0] + k1 * uv[b, 0] + k2 * uv[c, 0]
                    v = k0 * uv[a, 1] + k1 * uv[b, 1] + k2 * uv[c, 1]
                    q = tex[int(math.floor(v * th)) % th, int(math.floor(u * tw)) % tw]
                    if q[3] < 0.33:
                        continue
                    for i in range(3):
                        base[i] = q[i]
                else:
                    for i in range(3):
                        base[i] = tex[0, 0, i]
                zbuf[y, x] = w
                for i in range(3):
                    img[y, x, i] = base[i] * (k0 * color[a, i] + k1 * color[b, i] + k2 * color[c, i]) * luz[t, i]


def lin(a):
    return np.where(a <= .04045, a / 12.92, ((a + .055) / 1.055) ** 2.4)


def cargar(lugar, nivel=0):
    """[(pos, nor, uv, col, idx, textura RGBA lineal, ¿lleva textura?)] de todo lo construido, ya colocado."""
    salida, out, cache = lugar.carpeta / 'salida', [], {}
    for carpeta in sorted(p for p in salida.iterdir() if p.is_dir()):
        inst = leer(carpeta / 'instancias.json')
        fichas = leer(carpeta / 'materiales.json')
        for nombre, lista in inst['instancias'].items():
            f = carpeta / f'{nombre}_lod{nivel}.glb'
            f = f if nivel and f.exists() else carpeta / f'{nombre}.glb'
            for ranura, pos, nor, uv, col, idx in leer_glb(f):
                d = fichas[ranura]
                if ranura not in cache or d.get('tipo') == 'hoja':
                    if isinstance(d.get('color'), str):
                        a = np.asarray(Image.open(carpeta / d['color']).convert('RGBA'), float) / 255
                        a[..., :3] = lin(a[..., :3])
                        cache[ranura] = (a, True)
                    else:
                        c = d.get('color') or [0.3, 0.3, 0.3]
                        if d.get('tipo') == 'agua':
                            c = [0.06, 0.11, 0.12]
                        cache[ranura] = (np.array([[[*c, 1.0]]], float), False)
                tex, hay = cache[ranura]
                if d.get('tipo') == 'suelo':
                    uv = uv / d['ea']
                puestos = []
                for x, y, z, giro, e in lista:
                    c, s = math.cos(math.radians(giro)), math.sin(math.radians(giro))
                    R = np.array([[c, s, 0], [-s, c, 0], [0, 0, 1]])
                    puestos.append((pos @ R * e + (x, y, z), nor @ R))
                n = len(pos)
                out.append((np.concatenate([p for p, _ in puestos]), np.concatenate([q for _, q in puestos]), np.tile(uv, (len(puestos), 1)),
                            np.tile(col[:, :3], (len(puestos), 1)), np.concatenate([idx + k * n for k in range(len(puestos))]), tex, hay))
    return out


def pintar(escena, sol, ojo, mira, fov_h, ancho, alto, orto=0.0, cielo=(150, 185, 225)):
    img = np.tile(lin(np.array(cielo) / 255), (alto, ancho, 1))
    zbuf = np.full((alto, ancho), -1e18 if orto else 0.0)
    ojo, mira = np.array(ojo, float), np.array(mira, float)
    f = mira - ojo
    f /= np.linalg.norm(f)
    der = np.cross(f, (0, 0, 1) if abs(f[2]) < 0.999 else (0, 1, 0))
    der /= np.linalg.norm(der)
    arr = np.cross(der, f)
    foco = ancho / 2 / math.tan(math.radians(fov_h) / 2)
    cerca = 0.3
    for pos, nor, uv, col, idx, tex, hay in escena:
        v = (pos - ojo) @ np.stack([der, arr, f], 1)
        n = nor[idx].mean(1)
        n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
        nl = n @ sol
        vista = pos[idx].mean(1) - ojo
        nl = np.where((n * vista).sum(1) > 0, -nl, nl)        # las dos caras
        luz = np.clip(nl, 0, 1)[:, None] * np.array((1.55, 1.45, 1.3)) + (0.42 + 0.18 * n[:, 2:3]) * np.array((0.85, 0.95, 1.15))
        if orto:
            k = ancho / orto
            S = np.stack([ancho / 2 + v[:, 0] * k, alto / 2 - v[:, 1] * k], 1)
            W = -v[:, 2]
            rasterizar(S, W, uv, idx.astype(np.int64), hay, tex, col.astype(float), luz, zbuf, img)
            continue
        z = v[:, 2]
        delante = z[idx] > cerca
        enteros = idx[delante.all(1)]
        luz_e = luz[delante.all(1)]
        # los que cruzan el plano cercano se recortan uno a uno
        nv, nu, nc, ni, nl_ = [], [], [], [], []
        for t in np.flatnonzero(delante.any(1) & ~delante.all(1)):
            q = [(v[i], uv[i], col[i]) for i in idx[t]]
            sale = []
            for k in range(3):
                a, b = q[k], q[(k + 1) % 3]
                if a[0][2] > cerca:
                    sale.append(a)
                if (a[0][2] > cerca) != (b[0][2] > cerca):
                    h = (cerca - a[0][2]) / (b[0][2] - a[0][2])
                    sale.append(tuple(x + (y - x) * h for x, y in zip(a, b)))
            base = len(v) + len(nv)
            for p, u_, c_ in sale:
                nv.append(p)
                nu.append(u_)
                nc.append(c_)
            for k in range(1, len(sale) - 1):
                ni.append((base, base + k, base + k + 1))
                nl_.append(luz[t])
        if nv:
            v = np.concatenate([v, np.array(nv)])
            uv = np.concatenate([uv, np.array(nu)])
            col = np.concatenate([col, np.array(nc)])
            enteros = np.concatenate([enteros, np.array(ni)])
            luz_e = np.concatenate([luz_e, np.array(nl_)])
        z = np.maximum(v[:, 2], cerca)
        S = np.stack([ancho / 2 + v[:, 0] / z * foco, alto / 2 - v[:, 1] / z * foco], 1)
        rasterizar(S, 1 / z, uv, enteros.astype(np.int64), hay, tex, col.astype(float), luz_e, zbuf, img)
    x = img * 0.95
    x = x * (2.51 * x + 0.03) / (x * (2.43 * x + 0.59) + 0.14)
    return Image.fromarray((np.clip(x, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8))


def rejilla(im, medio, paso=50):
    g = ImageDraw.Draw(im)
    k = im.width / (2 * medio)
    for v in range(-int(medio // paso) * paso, int(medio) + 1, paso):
        g.line([((v + medio) * k, 0), ((v + medio) * k, im.height)], fill=(255, 220, 60), width=1)
        g.line([(0, (medio - v) * k), (im.width, (medio - v) * k)], fill=(255, 220, 60), width=1)
        g.text(((v + medio) * k + 2, 2), f'{v}', fill=(255, 220, 60))
    return im


def ver(lugar, cuales=None):
    z = leer(lugar.carpeta / 'web' / 'zona.json')
    a, h = math.radians(z['sol']['azimut']), math.radians(z['sol']['altura'])
    sol = np.array((math.sin(a) * math.cos(h), math.cos(a) * math.cos(h), math.sin(h)))
    carpeta = lugar.carpeta / 'revision'
    carpeta.mkdir(exist_ok=True)
    escena = cargar(lugar)
    medio, lado = lugar.radio, 900
    planta = rejilla(pintar(escena, sol, (0, 0, 2000), (0, 0, 0), 60, lado, lado, orto=2 * medio), medio)
    aereas = [x for x in leer(lugar.carpeta / 'datos' / 'aereas.json') if x.get('fichero')]
    aereas.sort(key=lambda x: abs(int(x.get('ano') or 0) - lugar.fecha.year))
    if aereas:
        x = aereas[0]
        im = Image.open(lugar.carpeta / 'datos' / 'aereas' / x['fichero']).convert('RGB')
        k = im.width / (2 * x['medio_m'])
        c = x['medio_m']
        im = im.crop((int((c - medio) * k), int((c - medio) * k), int((c + medio) * k), int((c + medio) * k))).resize((lado, lado))
        junto = Image.new('RGB', (lado * 2 + 12, lado + 22), (20, 20, 20))
        junto.paste(planta, (0, 22))
        junto.paste(rejilla(im, medio), (lado + 12, 22))
        g = ImageDraw.Draw(junto)
        g.text((4, 5), f'Escenario, {lugar.fecha}', fill=(255, 255, 255))
        g.text((lado + 16, 5), f'Aerea de {x["ano"]} ({x.get("autor")})', fill=(255, 255, 255))
        junto.save(carpeta / 'planta_y_aerea.png')
    else:
        planta.save(carpeta / 'planta.png')
    for v in z['vistas']:
        if cuales and v['nombre'] not in cuales:
            continue
        if v['nombre'] == 'cenital':
            continue
        pintar(escena, sol, v['pos'], v['mira'], v['fov_h'], 960, 540).save(carpeta / f'{v["nombre"]}.png')
    print(f'  imágenes en {carpeta}')
