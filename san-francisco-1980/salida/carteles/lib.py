"""Utensilios de la pieza «carteles»: dibujo de rótulos, atlas, geometría y GLB.

Ejes del juego: x este, y norte, z altitud. El GLB sale con Y arriba: (x, z, -y).
"""
import json, math, random, struct, sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

RAIZ = Path("D:/dev/san-francisco-1980")
AQUI = RAIZ / "salida" / "carteles"
sys.path.insert(0, str(RAIZ / "tools"))
import geo  # noqa: E402

FUENTES = Path("C:/Windows/Fonts")
F = {
    "negra": "ariblk.ttf", "arial": "arialbd.ttf", "fina": "arial.ttf", "impacto": "impact.ttf",
    "futura": "Futura Md BT Bold.ttf", "futuram": "Futura Md BT Medium.ttf",
    "cond": "Humnst777 BlkCn BT Black.ttf", "condn": "Humnst777 Cn BT Bold.ttf",
    "romana": "times.ttf", "romanan": "timesbd.ttf", "georgia": "georgiab.ttf",
    "pincel": "Freehand521 BT.ttf", "cursiva": "Kaufmann BT.ttf", "china": "mingliub.ttc", "chinan": "msyhbd.ttc", "comic": "comicbd.ttf",
}


def fuente(nombre, px):
    p = FUENTES / F[nombre]
    if not p.exists():
        p = FUENTES / "arialbd.ttf"
    return ImageFont.truetype(str(p), max(4, int(px)))


def rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def lineal(h):
    c = np.array(rgb(h), float) / 255
    return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)


# ---------------------------------------------------------------- dibujo
class Lienzo:
    """Cara de rótulo en metros: (0,0) arriba a la izquierda."""

    def __init__(self, ancho, alto, ppm, fondo=None):
        self.w, self.h, self.ppm = ancho, alto, ppm
        self.W, self.H = max(8, int(round(ancho * ppm))), max(8, int(round(alto * ppm)))
        self.im = Image.new("RGBA", (self.W, self.H), (0, 0, 0, 0) if fondo is None else rgb(fondo) + (255,))
        self.d = ImageDraw.Draw(self.im)

    def P(self, pts):
        return [(x * self.ppm, y * self.ppm) for x, y in pts]

    def poli(self, pts, color):
        self.d.polygon(self.P(pts), fill=color)

    def linea(self, pts, color, grosor):
        g = max(1, int(grosor * self.ppm))
        p = self.P(pts)
        self.d.line(p, fill=color, width=g, joint="curve")
        for x, y in (p[0], p[-1]):
            self.d.ellipse([x - g / 2, y - g / 2, x + g / 2, y + g / 2], fill=color)

    def rect(self, x0, y0, x1, y1, color=None, borde=None, g=0.0, r=0.0):
        self.d.rounded_rectangle([x0 * self.ppm, y0 * self.ppm, x1 * self.ppm - 1, y1 * self.ppm - 1], r * self.ppm,
                                 fill=color, outline=borde, width=max(1, int(g * self.ppm)) if borde else 0)

    def elipse(self, cx, cy, rx, ry=None, color=None, borde=None, g=0.0):
        ry = rx if ry is None else ry
        p = self.ppm
        self.d.ellipse([(cx - rx) * p, (cy - ry) * p, (cx + rx) * p, (cy + ry) * p], fill=color, outline=borde,
                       width=max(1, int(g * p)) if borde else 0)

    def texto(self, cx, cy, s, fnt, alto, color, ancho=None, borde=None, g=0.0, giro=0.0, esp=0.0):
        """Texto centrado en (cx, cy); «alto» es el de las mayúsculas y «ancho» ajusta la proporción."""
        f = fuente(fnt, 200)
        caja = f.getbbox("H" if fnt not in ("china", "chinan") else "國")
        k = alto * self.ppm / (caja[3] - caja[1])
        f = fuente(fnt, 200 * k)
        bg = int(g * self.ppm)
        e = esp * self.ppm
        anchos = [f.getlength(c) for c in s]
        total = f.getlength(s) + e * max(0, len(s) - 1)
        bb = f.getbbox(s)
        top, bot = min(0, bb[1]), bb[3]
        m = bg + int(alto * self.ppm * .5) + 4
        im = Image.new("RGBA", (int(total) + 2 * m, int(bot - top) + 2 * m), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        kw = dict(font=f, fill=color, stroke_width=bg, stroke_fill=borde or color)
        if esp:
            x = m
            for c, a in zip(s, anchos):
                d.text((x, m - top), c, **kw)
                x += a + e
        else:
            d.text((m, m - top), s, **kw)
        b = im.getbbox()
        if not b:
            return
        im = im.crop(b)
        if ancho:
            im = im.resize((max(1, int(ancho * self.ppm)), im.height), Image.LANCZOS)
        if giro:
            im = im.rotate(giro, expand=True, resample=Image.BICUBIC)
        self.im.alpha_composite(im, (max(0, int(cx * self.ppm - im.width / 2)), max(0, int(cy * self.ppm - im.height / 2))))
        self.d = ImageDraw.Draw(self.im)

    def arco(self, cx, cy, r, s, fnt, alto, color, centro=90, paso=None, abajo=False):
        """Letras en arco; centro en grados (90 = arriba)."""
        f = fuente(fnt, 200)
        caja = f.getbbox("H")
        f = fuente(fnt, 200 * alto * self.ppm / (caja[3] - caja[1]))
        angs = [(f.getlength(c) + alto * self.ppm * .12) / (r * self.ppm) for c in s]
        total = sum(angs)
        a = math.radians(centro) + (total / 2 if not abajo else -total / 2)
        for c, da in zip(s, angs):
            am = a - da / 2 if not abajo else a + da / 2
            t = int(alto * self.ppm * 2.4)
            im = Image.new("RGBA", (t, t), (0, 0, 0, 0))
            ImageDraw.Draw(im).text((t / 2, t / 2), c, font=f, fill=color, anchor="mm")
            rot = math.degrees(am) - 90 if not abajo else math.degrees(am) + 90
            im = im.rotate(rot, resample=Image.BICUBIC)
            x, y = cx + r * math.cos(am), cy - r * math.sin(am)
            self.im.alpha_composite(im, (int(x * self.ppm - t / 2), int(y * self.ppm - t / 2)))
            a = a - da if not abajo else a + da
        self.d = ImageDraw.Draw(self.im)


def ruido(W, H, celda, semilla):
    r = np.random.default_rng(semilla)
    w, h = max(2, W // celda), max(2, H // celda)
    a = Image.fromarray((r.random((h, w)) * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC)
    return np.asarray(a, float) / 255


def envejecer(lz, semilla=1, fuerza=1.0, oxido=True, chorretones=True):
    """Pintura de años: descolorido, mugre, chorretones, óxido en bordes y tornillos, cuarteado."""
    a = np.asarray(lz.im, float).copy()
    H, W = a.shape[:2]
    c = a[..., :3]
    gris = c.mean(-1, keepdims=True)
    c += (gris - c) * .10 * fuerza
    c += (ruido(W, H, 90, semilla)[..., None] - .5) * 22 * fuerza
    c += (ruido(W, H, 3, semilla + 1)[..., None] - .5) * 10 * fuerza
    mugre = np.clip(ruido(W, H, 40, semilla + 2) - .45, 0, 1) * np.linspace(.35, 1, H)[:, None]
    c *= 1 - (mugre * .35 * fuerza)[..., None]
    rnd = random.Random(semilla)
    if chorretones:
        capa = Image.new("L", (W, H), 0)
        d = ImageDraw.Draw(capa)
        for _ in range(int(W / 18 * fuerza) + 2):
            x, y = rnd.uniform(0, W), rnd.choice([0, 0, rnd.uniform(0, H * .5)])
            d.line([(x, y), (x + rnd.uniform(-2, 2), y + rnd.uniform(.08, .5) * H)], fill=rnd.randint(30, 100), width=rnd.choice([1, 1, 2, 3]))
        g = np.asarray(capa.filter(ImageFilter.GaussianBlur(1.2)), float)[..., None] / 255
        c += (np.array([84, 62, 44]) - c) * g * .55
    if oxido:
        yy, xx = np.mgrid[0:H, 0:W]
        dist = np.minimum(np.minimum(xx, W - 1 - xx), np.minimum(yy, H - 1 - yy))
        borde = np.clip(1 - dist / max(3, min(W, H) * .055), 0, 1)
        m = np.clip((ruido(W, H, 9, semilla + 3) + borde * .55 - .98) * 4, 0, 1)
        m += np.clip((ruido(W, H, 5, semilla + 4) - .86) * 6, 0, 1) * .6 * fuerza
        col = np.array([104, 56, 28]) + (ruido(W, H, 4, semilla + 5)[..., None] - .5) * 50
        c += (col - c) * np.clip(m, 0, 1)[..., None] * .9
    gr = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(gr)
    for _ in range(int(W * H / 2600 * fuerza)):
        x, y = rnd.uniform(0, W), rnd.uniform(0, H)
        pts = [(x, y)]
        for _ in range(3):
            x += rnd.uniform(-6, 6)
            y += rnd.uniform(-6, 6)
            pts.append((x, y))
        d.line(pts, fill=rnd.randint(30, 90), width=1)
    c *= 1 - np.asarray(gr, float)[..., None] / 255 * .5
    a[..., :3] = np.clip(c, 0, 255)
    lz.im = Image.fromarray(a.astype(np.uint8), "RGBA")
    lz.d = ImageDraw.Draw(lz.im)
    return lz


# ---------------------------------------------------------------- atlas
class Atlas:
    def __init__(self, lado=2048):
        self.lado, self.imgs = lado, {}

    def poner(self, clave, lz, recorte=False):
        self.imgs[clave] = (lz.im, recorte)
        return clave

    def empaquetar(self):
        """Estantes por alturas; dos familias (opaca y recortada). Devuelve {clave: (ranura, u0, v0, u1, v1)}."""
        sitios, paginas = {}, []
        for rec in (False, True):
            escala = 1.0
            claves = [k for k, v in self.imgs.items() if v[1] == rec]
            claves.sort(key=lambda k: -self.imgs[k][0].height)
            tope = 3 if not rec else 2
            while True:
                pags, pos = [], {}
                x = y = fila = 0
                for k in claves:
                    im = self.imgs[k][0]
                    w, h = max(4, int(im.width * escala)), max(4, int(im.height * escala))
                    w, h = min(w, self.lado - 8), min(h, self.lado - 8)
                    if x + w + 8 > self.lado:
                        x, y, fila = 0, y + fila, 0
                    if not pags or y + h + 8 > self.lado:
                        pags.append(None)
                        x = y = fila = 0
                    pos[k] = (len(pags) - 1, x + 4, y + 4, w, h)
                    x += w + 8
                    fila = max(fila, h + 8)
                if len(pags) <= tope:
                    break
                escala *= .93
            fam = "r" if rec else "a"
            for i in range(len(pags)):
                lienzo = Image.new("RGBA", (self.lado, self.lado), (128, 120, 110, 0 if rec else 255))
                for k, (p, x, y, w, h) in pos.items():
                    if p != i:
                        continue
                    im = self.imgs[k][0].resize((w, h), Image.LANCZOS)
                    # sangrado de 4 px para que los niveles de mipmap no mezclen vecinos
                    for dx, dy in ((-4, 0), (4, 0), (0, -4), (0, 4), (0, 0)):
                        lienzo.paste(im, (x + dx, y + dy), im if rec else None)
                    sitios[k] = (f"carteles_{fam}{i + 1}", x / self.lado, y / self.lado, (x + w) / self.lado, (y + h) / self.lado)
                paginas.append((f"carteles_{fam}{i + 1}", lienzo if rec else lienzo.convert("RGB"), rec))
            print("atlas", fam, len(pags), "escala", round(escala, 3))
        return sitios, paginas


# ---------------------------------------------------------------- geometría
ARRIBA = np.array([0.0, 0.0, 1.0])


def vec(v):
    v = np.asarray(v, float)
    return v / np.linalg.norm(v)


def area2(p):
    x, y = p[:, 0], p[:, 1]
    return .5 * float(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1)))


def triangular(p):
    """Recorte de orejas; p en sentido antihorario."""
    idx = list(range(len(p)))
    out = []

    def cruz(a, b, c):
        return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
    guarda = 0
    while len(idx) > 3 and guarda < 5000:
        guarda += 1
        for i in range(len(idx)):
            a, b, c = idx[i - 1], idx[i], idx[(i + 1) % len(idx)]
            if cruz(p[a], p[b], p[c]) <= 1e-12:
                continue
            if any(cruz(p[a], p[b], p[q]) >= 0 and cruz(p[b], p[c], p[q]) >= 0 and cruz(p[c], p[a], p[q]) >= 0
                   for q in idx if q not in (a, b, c)):
                continue
            out.append((a, b, c))
            idx.pop(i)
            break
        else:
            idx.pop(0)
    if len(idx) == 3:
        out.append(tuple(idx))
    return out


class Malla:
    def __init__(self):
        self.t = []  # (ranura o ('tex', clave), P(3,3), N(3,3), UV(3,2), C(3,3), detalle)

    def tri(self, mat, p, uv=None, color=(1, 1, 1), n=None, det=0):
        p = np.asarray(p, float)
        cr = np.cross(p[1] - p[0], p[2] - p[0])
        L = np.linalg.norm(cr)
        if L < 2e-7:
            return
        if n is None:
            n = np.tile(cr / L, (3, 1))
        if uv is None:
            k = int(np.argmax(np.abs(cr)))
            ejes = [i for i in range(3) if i != k]
            uv = p[:, ejes] / 2.0
        col = np.tile(np.asarray(color, float), (3, 1)) if np.ndim(color) == 1 else np.asarray(color, float)
        if np.dot(cr, np.asarray(n, float).mean(0)) <= 0:     # codos cerrados de un tubo: normal de la cara
            n = np.tile(cr / L, (3, 1))
        self.t.append((mat, p, np.asarray(n, float), np.asarray(uv, float), col, det))

    def quad(self, mat, p, uv=None, color=(1, 1, 1), det=0, n=None):
        for i in ((0, 1, 2), (0, 2, 3)):
            self.tri(mat, [p[j] for j in i], None if uv is None else [uv[j] for j in i], color,
                     None if n is None else [n[j] for j in i], det)


class Marco:
    """Plano vertical: origen, normal hacia quien mira; derecha = arriba x normal."""

    def __init__(self, o, n, arriba=ARRIBA, giro=0.0):
        self.o = np.asarray(o, float)
        self.n = vec(n)
        self.r = vec(np.cross(arriba, self.n))
        self.u = vec(np.cross(self.n, self.r))
        if giro:
            c, s = math.cos(giro), math.sin(giro)
            self.r, self.u = c * self.r + s * self.u, -s * self.r + c * self.u

    def p(self, x, y, z=0.0):
        return self.o + self.r * x + self.u * y + self.n * z


def placa(m, marco, contorno, grosor, cara=None, dorso=None, caja=None, canto="#3a3632", mat="carteles_pintura",
          det=2, z=0.0, liso=None):
    """Cajón con canto. contorno en (x, y) del marco; cara/dorso son claves de atlas mapeadas a «caja» = (x0, y0, x1, y1)."""
    c = np.asarray(contorno, float)
    if area2(c) < 0:
        c = c[::-1]
    if caja is None:
        caja = (*c.min(0), *c.max(0))
    x0, y0, x1, y1 = caja
    col = lineal(liso if liso else canto)
    for sg, tex in ((1, cara), (-1, dorso)):
        zz = z + sg * grosor / 2
        for t in triangular(c):
            t = t if sg > 0 else t[::-1]
            pts = [marco.p(*c[i], zz) for i in t]
            if tex:
                uv = [((c[i][0] - x0) / (x1 - x0) if sg > 0 else (x1 - c[i][0]) / (x1 - x0),
                       (y1 - c[i][1]) / (y1 - y0)) for i in t]
                m.tri(("tex", tex), pts, uv, (1, 1, 1), det=det)
            else:
                m.tri(mat, pts, color=col, det=det)
    if grosor > 0:
        cc = lineal(canto)
        for i in range(len(c)):
            a, b = c[i], c[(i + 1) % len(c)]
            m.quad(mat, [marco.p(*a, z + grosor / 2), marco.p(*a, z - grosor / 2), marco.p(*b, z - grosor / 2),
                         marco.p(*b, z + grosor / 2)], color=cc, det=det)


def rectang(x0, y0, x1, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def circulo(cx, cy, r, n=40, ry=None):
    ry = r if ry is None else ry
    return [(cx + r * math.cos(a), cy + ry * math.sin(a)) for a in np.linspace(0, 2 * math.pi, n, endpoint=False)]


def caja(m, centro, ex, ey, ez, color, mat="carteles_pintura", det=2):
    """Caja orientada: ex, ey, ez son los semiejes (vectores)."""
    c = np.asarray(centro, float)
    E = [np.asarray(e, float) for e in (ex, ey, ez)]
    if np.dot(np.cross(E[0], E[1]), E[2]) < 0:
        E[0] = -E[0]
    col = lineal(color)
    for i in range(3):
        a, b, d = E[i], E[(i + 1) % 3], E[(i + 2) % 3]
        for s in (1, -1):
            q = [c + s * a + u * b + v * d for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            m.quad(mat, q if s > 0 else q[::-1], color=col, det=det)


def tubo(m, pts, radio, color, mat="carteles_pintura", lados=6, det=1, cerrado=False, tapas=True):
    pts = [np.asarray(p, float) for p in pts]
    q = [pts[0]]
    for p in pts[1:]:
        if np.linalg.norm(p - q[-1]) > 1e-4:
            q.append(p)
    pts = q
    n = len(pts)
    if n < 2:
        return
    col = lineal(color)
    anillos, normales = [], []
    ref = None
    for i in range(n):
        a = pts[(i - 1) % n] if (cerrado or i) else pts[i]
        b = pts[(i + 1) % n] if (cerrado or i < n - 1) else pts[i]
        t = vec(b - a)
        if ref is None:
            ref = vec(np.cross(t, ARRIBA if abs(t[2]) < .9 else np.array([1., 0, 0])))
        e1 = vec(ref - t * np.dot(ref, t))
        e2 = np.cross(t, e1)
        ref = e1
        dirs = [math.cos(k) * e1 + math.sin(k) * e2 for k in np.linspace(0, 2 * math.pi, lados, endpoint=False)]
        anillos.append([pts[i] + d * radio for d in dirs])
        normales.append(dirs)
    for i in range(n if cerrado else n - 1):
        j = (i + 1) % n
        for k in range(lados):
            l = (k + 1) % lados
            m.quad(mat, [anillos[i][k], anillos[i][l], anillos[j][l], anillos[j][k]], color=col, det=det,
                   n=[normales[i][k], normales[i][l], normales[j][l], normales[j][k]])
    if tapas and not cerrado:
        for i, inv in ((0, True), (n - 1, False)):
            for k in range(1, lados - 1):
                t = [anillos[i][0], anillos[i][k], anillos[i][k + 1]]
                m.tri(mat, t[::-1] if inv else t, color=col, det=det)


# ---------------------------------------------------------------- GLB
def glb(ruta, prims):
    """prims: {ranura: (P, N, UV, C)} en ejes del juego locales a la malla."""
    bin_, vistas, accs, ps, mats = bytearray(), [], [], [], []

    def acc(a, tipo, comp=5126, minmax=False, objetivo=34962):
        b = a.tobytes()
        vistas.append({"buffer": 0, "byteOffset": len(bin_), "byteLength": len(b), "target": objetivo})
        bin_.extend(b)
        while len(bin_) % 4:
            bin_.append(0)
        d = {"bufferView": len(vistas) - 1, "componentType": comp, "count": len(a), "type": tipo}
        if minmax:
            d["min"], d["max"] = a.min(0).tolist(), a.max(0).tolist()
        accs.append(d)
        return len(accs) - 1

    for ranura, (P, N, UV, C) in prims.items():
        gl = lambda v: np.column_stack([v[:, 0], v[:, 2], -v[:, 1]]).astype(np.float32)
        d = np.hstack([P, N, UV, C]).astype(np.float32)
        u, inv = np.unique(d, axis=0, return_inverse=True)
        P2, N2, UV2, C2 = u[:, 0:3], u[:, 3:6], u[:, 6:8], u[:, 8:11]
        atr = {"POSITION": acc(gl(P2), "VEC3", minmax=True), "NORMAL": acc(gl(N2), "VEC3"),
               "TEXCOORD_0": acc(UV2.astype(np.float32), "VEC2"),
               "COLOR_0": acc(np.column_stack([C2, np.ones(len(C2))]).astype(np.float32), "VEC4")}
        ind = acc(inv.astype(np.uint32).reshape(-1), "SCALAR", 5125, objetivo=34963)
        mats.append({"name": ranura, "pbrMetallicRoughness": {"baseColorFactor": [1, 1, 1, 1], "metallicFactor": 0}})
        ps.append({"attributes": atr, "indices": ind, "material": len(mats) - 1})
    nombre = Path(ruta).stem
    j = {"asset": {"version": "2.0"}, "scene": 0, "scenes": [{"nodes": [0]}], "nodes": [{"mesh": 0, "name": nombre}],
         "meshes": [{"name": nombre, "primitives": ps}], "materials": mats, "accessors": accs, "bufferViews": vistas,
         "buffers": [{"byteLength": len(bin_)}]}
    js = json.dumps(j).encode()
    js += b" " * (-len(js) % 4)
    tmp = Path(str(ruta) + ".tmp")
    tmp.write_bytes(struct.pack("<III", 0x46546C67, 2, 12 + 8 + len(js) + 8 + len(bin_)) + struct.pack("<II", len(js), 0x4E4F534A) + js
                    + struct.pack("<II", len(bin_), 0x004E4942) + bytes(bin_))
    tmp.replace(ruta)
