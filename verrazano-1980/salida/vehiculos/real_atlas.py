"""python salida/vehiculos/real_atlas.py [modelo...]

Junta las texturas de cada coche de real_modelos.py en un atlas: tex/<modelo>.png (color; alfa = pintura que se tiñe), _n (normal), _r (rugosidad, metal,
oclusión), y escribe real/<modelo>.json con el sitio de cada material para real.py. También dibuja la hoja de matrículas de Nueva York."""
import io
import json
import random
import struct
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from real_modelos import CASILLA, MODELOS

AQUI = Path(__file__).resolve().parent
DL = Path("D:/dev/verrazano-1980_dl/objaverse/glb")
LADO, ORLA = 2048, 6


def a_srgb(v):
    v = np.clip(np.asarray(v, float), 0, 1)
    return np.where(v <= 0.0031308, v * 12.92, 1.055 * v ** (1 / 2.4) - 0.055)


def lineal(v):
    return np.where(v <= 0.04045, v / 12.92, ((v + 0.055) / 1.055) ** 2.4)


class Glb:
    def __init__(self, uid):
        self.ruta = next(DL.glob(uid + "*.glb"))
        self.b = self.ruta.read_bytes()
        n, = struct.unpack_from("<I", self.b, 12)
        self.g = json.loads(self.b[20:20 + n])
        self.base = 20 + n + 8

    def imagen(self, textura, modo="RGBA"):
        v = self.g["bufferViews"][self.g["images"][self.g["textures"][textura["index"]]["source"]]["bufferView"]]
        o = self.base + v.get("byteOffset", 0)
        im = Image.open(io.BytesIO(self.b[o:o + v["byteLength"]]))
        return im.convert(modo)

    def tiene_uv(self):
        out = {}
        for m in self.g["meshes"]:
            for q in m["primitives"]:
                n = self.g["materials"][q["material"]]["name"] if "material" in q else "-"
                out[n] = out.get(n, False) or "TEXCOORD_0" in q["attributes"]
        return out


def mascara(rgb, clave, uv):
    """Qué parte de la textura es pintura de carrocería, por su color. rgb en 0..1; uv: posición en la textura."""
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    luz = rgb.mean(-1)
    sua = lambda v, a, c: np.clip((v - a) / (c - a), 0, 1)
    if clave == "naranja":
        return sua(r - b, 0.15, 0.35)
    if clave == "azul":
        return sua(b - r, 0.05, 0.11) * sua(luz, 0.06, 0.12)
    if clave == "celeste":
        return sua(b - r, 0.16, 0.30)
    if clave == "rojo":
        return sua(r - g, 0.16, 0.28) * sua(luz, 0.12, 0.2)
    if clave == "marron":
        return sua((r - b) / np.maximum(r, 0.02), 0.20, 0.30) * sua(luz, 0.07, 0.12) * (uv[..., 0] < 0.83)
    if clave == "arena":
        return sua(r - b, 0.13, 0.21) * sua(luz, 0.26, 0.38)
    if clave == "crema":                                   # los paneles están juntos arriba a la izquierda; fuera, lo claro es cromado
        dentro = (uv[..., 0] < 0.695) & (uv[..., 1] < 0.565)
        return sua(luz, 0.42, 0.55) * dentro * sua(0.10 - np.abs(b - r), 0.0, 0.03)
    raise ValueError(clave)


def casilla(glb, m, clase, conf, tiene):
    """(lado, color RGBA, normal, dato) de un material; lado 32 para los lisos."""
    q = m.get("pbrMetallicRoughness", {})
    f = q.get("baseColorFactor", [1, 1, 1, 1])
    met, rug = q.get("metallicFactor", 1.0), q.get("roughnessFactor", 1.0)
    if m["name"] in conf.get("ajusta", {}):
        f, rug, met = conf["ajusta"][m["name"]]
    tex = {"c": q.get("baseColorTexture"), "r": q.get("metallicRoughnessTexture"), "n": m.get("normalTexture"), "o": m.get("occlusionTexture")}
    if not tiene:
        tex = dict.fromkeys(tex)
    nombre = m["name"]
    liso = tex["c"] is None and tex["r"] is None or clase == "p" and nombre not in CASILLA
    if clase == "p" and tex["c"] is None:
        liso = True
    if liso:
        lado = 32
        col = np.ones((lado, lado, 4))
        if clase == "p":
            col[..., :3], met, rug = a_srgb(1 / 1.35), 0.0, 0.16      # el material multiplica la pintura por 1,35: deja sitio a las zonas gastadas
        else:
            col[..., :3], col[..., 3] = a_srgb(f[:3]), 0.0
        dato = np.zeros((lado, lado, 3)) + [max(rug, 0.06), met if met > 0.6 else 0.0, 1.0]
        return lado, col, np.zeros((lado, lado, 3)) + [0.5, 0.5, 1.0], dato
    nx, ny = conf.get("repite", {}).get(nombre, (1, 1))
    lado = CASILLA.get(nombre, 512)
    if tex["c"] is not None:
        im = glb.imagen(tex["c"])
        fondo = Image.new("RGBA", im.size, (18, 18, 20, 255))
        if m.get("alphaMode") == "BLEND" and np.asarray(im)[..., 3].min() < 250:
            fondo.alpha_composite(im)
            im = fondo
        if (nx, ny) != (1, 1):
            t = Image.new("RGBA", (im.width * nx, im.height * ny))
            for i in range(nx):
                for j in range(ny):
                    t.paste(im, (i * im.width, j * im.height))
            im = t
        col = np.asarray(im.resize((lado, lado), Image.LANCZOS), float) / 255
        col = col.copy()
        if min(f[:3]) < 0.99 and clase != "P":
            col[..., :3] = a_srgb(lineal(col[..., :3]) * np.array(f[:3]))
    else:
        col = np.ones((lado, lado, 4))
        col[..., :3] = a_srgb(f[:3])
    col[..., 3] = 0.0
    if tex["r"] is not None:
        d = np.asarray(glb.imagen(tex["r"], "RGB").resize((lado, lado), Image.LANCZOS), float) / 255
        dato = np.dstack([d[..., 1] * rug, d[..., 2] * met, np.ones((lado, lado))])
        if tex["o"] is not None and tex["o"]["index"] == tex["r"]["index"]:
            dato[..., 2] = d[..., 0]
    else:
        dato = np.zeros((lado, lado, 3)) + [max(rug, 0.06), met if met > 0.6 else 0.0, 1.0]
    if tex["n"] is not None:
        nor = np.asarray(glb.imagen(tex["n"], "RGB").resize((lado, lado), Image.LANCZOS), float) / 255
    else:
        nor = np.zeros((lado, lado, 3)) + [0.5, 0.5, 1.0]
    if clase == "P":
        ii = (np.arange(lado) + 0.5) / lado
        uv = np.dstack(np.meshgrid(ii, ii))
        a = mascara(col[..., :3], conf["tinte"], uv)
        # sin motas sueltas: manda lo que haya alrededor
        a = np.asarray(Image.fromarray((a * 255).astype(np.uint8)).filter(ImageFilter.MedianFilter(5)), float) / 255
        luz = lineal(col[..., :3]).mean(-1)
        ref = np.median(luz[a > 0.8])                      # la pintura queda en blanco con su suciedad: el tono lo pone cada coche
        blanco = np.clip(luz / ref, 0.0, 1.35)[..., None] / 1.35 * np.ones(3)
        col[..., :3] = np.where(a[..., None] > 0.02, a_srgb(lineal(col[..., :3]) * (1 - a[..., None]) + blanco * a[..., None]), col[..., :3])
        col[..., 3] = a
        dato[..., 0] = np.where(a > 0.5, np.clip(dato[..., 0] * 0.6, 0.12, 0.5), np.maximum(dato[..., 0], 0.08))
        dato[..., 1] = np.where(a > 0.5, 0.0, dato[..., 1])
        if "vinilo" in conf:                               # techo forrado: lo claro que ni es pintura ni metal no brilla
            liso_v = (a < 0.3) & (dato[..., 1] < 0.3) & (luz > conf["vinilo"])
            dato[..., 0] = np.where(liso_v, 0.62, dato[..., 0])
        if "ambar" in conf:                                # faros que el original trae amarillos: cristal claro
            for u0, v0, u1, v1 in conf["ambar"]:
                zona = (uv[..., 0] > u0) & (uv[..., 0] < u1) & (uv[..., 1] > v0) & (uv[..., 1] < v1)
                gris = col[..., :3].max(-1, keepdims=True) * np.array([0.98, 0.98, 0.96])
                col[..., :3] = np.where(zona[..., None], gris, col[..., :3])
        print("   pintura en", m["name"], f"{(a > 0.5).mean():.1%}", "tono original", np.round(np.median(lineal(col[..., :3])[a > 0.8], 0), 3))
    if clase == "i":                                       # dentro del coche llega mucha menos luz del cielo
        dato[..., 2] *= 0.45
        dato[..., 0] = np.maximum(dato[..., 0], 0.5)
    return lado, col, nor, dato


AZUL, BLANCO = (0.36, 0.53, 0.66), (0.84, 0.84, 0.81)


def rotulos_policia():
    """Coche patrulla de Nueva York de 1980, azul claro con capó, techo y maletero blancos. Cuatro bandas de 512 x 128: puerta, escudo, capó y vacía."""
    c = lambda t: tuple(int(v * 255) for v in t)
    im = Image.new("RGB", (1024, 1024), c(AZUL))
    d = ImageDraw.Draw(im)
    marino = (16, 26, 66)
    F, f, g = (ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", n) for n in (178, 62, 30))
    d.text((512, 100), "POLICE", font=F, fill=marino, anchor="mm")
    d.text((512, 222), "NEW YORK CITY POLICE DEPARTMENT", font=g, fill=marino, anchor="mm")
    e = [(256, 268), (352, 300), (346, 400), (256, 498), (166, 400), (160, 300)]
    d.polygon(e, fill=(205, 170, 70), outline=marino)
    d.polygon([(256 + (x - 256) * 0.86, 380 + (y - 380) * 0.86) for x, y in e], fill=marino)
    d.text((256, 340), "CITY OF", font=ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", 26), fill=(225, 200, 110), anchor="mm")
    d.text((256, 376), "NEW YORK", font=ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", 26), fill=(225, 200, 110), anchor="mm")
    d.text((256, 420), "POLICE", font=ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", 26), fill=(225, 200, 110), anchor="mm")
    d.rectangle((0, 512, 1024, 1024), fill=c(BLANCO))
    d.text((512, 640), "POLICE", font=F, fill=marino, anchor="mm")
    return np.asarray(im.resize((512, 512), Image.LANCZOS), float) / 255


def hacer(nombre):
    conf = MODELOS[nombre]
    glb = Glb(conf["uid"])
    tiene = glb.tiene_uv()
    print(nombre, glb.ruta.name[:8])
    piezas = {}
    for m in glb.g["materials"]:
        clase = conf["clases"].get(m["name"], "d")
        if clase in "vmx" or m["name"] not in tiene:
            piezas[m["name"]] = {"clase": clase}
            continue
        if conf.get("policia") and m["name"] == "Bodycolor":
            clase = "z"                                    # librea por zonas: la pone real.py con cuatro muestras lisas
        lado, c, n, d = casilla(glb, m, "p" if clase == "z" else clase, conf, tiene[m["name"]])
        piezas[m["name"]] = {"clase": clase, "lado": lado, "im": (c, n, d)}
    if conf.get("policia"):
        c = np.zeros((512, 512, 4))
        c[..., :3] = rotulos_policia()
        piezas["#letras"] = {"clase": "d", "lado": 512, "im": (c, np.zeros((512, 512, 3)) + [0.5, 0.5, 1.0], np.zeros((512, 512, 3)) + [0.16, 0.0, 1.0])}
        for k, rgb in (("azul", AZUL), ("blanco", BLANCO)):
            c = np.zeros((32, 32, 4))
            c[..., :3] = rgb
            piezas["#" + k] = {"clase": "d", "lado": 32, "im": (c, np.zeros((32, 32, 3)) + [0.5, 0.5, 1.0], np.zeros((32, 32, 3)) + [0.16, 0.0, 1.0])}
    # reparto: cuadrícula de 512; los lisos comparten una casilla
    area = sum(p["lado"] ** 2 for p in piezas.values() if p.get("lado", 0) >= 512)
    total = LADO if area <= LADO * LADO else 4096
    libre = np.ones((total // 512, total // 512), bool)
    col, nor, dat = np.zeros((total, total, 4)), np.zeros((total, total, 3)) + [0.5, 0.5, 1.0], np.zeros((total, total, 3)) + [0.8, 0.0, 1.0]
    lisos, casa = 0, None
    for k, p in sorted(piezas.items(), key=lambda x: -x[1].get("lado", 0)):
        if "im" not in p:
            continue
        L = p["lado"]
        if L == 32:
            if casa is None:
                fila, colu = np.argwhere(libre)[-1]
                libre[fila, colu] = False
                casa = (colu * 512, fila * 512)
            x, y = casa[0] + lisos % 16 * 32, casa[1] + lisos // 16 * 32
            lisos += 1
            p["liso"] = True
        else:
            n = L // 512
            sitio = next(((f, c) for f in range(0, libre.shape[0] - n + 1, max(1, n)) for c in range(0, libre.shape[1] - n + 1, max(1, n)) if libre[f:f + n, c:c + n].all()), None)
            if sitio is None:
                raise SystemExit(f"{nombre}: {k} no cabe en el atlas")
            libre[sitio[0]:sitio[0] + n, sitio[1]:sitio[1] + n] = False
            x, y = sitio[1] * 512, sitio[0] * 512
        for dest, im in zip((col, nor, dat), p.pop("im")):
            dest[y:y + L, x:x + L] = im
        # en la textura, v crece hacia abajo; el borde se encoge un poco para que no se mezcle con el vecino
        o = 0 if L == 32 or L == total else ORLA / 2
        p["u"], p["v"], p["s"] = (x + o) / total, (y + o) / total, (L - 2 * o) / total
        p["repite"] = conf.get("repite", {}).get(k)
    guarda = lambda a, f: Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8)).save(AQUI / "tex" / f, optimize=False, compress_level=4)
    col[..., 3] = 0.016 + 0.984 * col[..., 3]              # nunca cero: Unreal rellena el color de los píxeles con alfa nulo
    guarda(col, f"{nombre}.png")
    guarda(nor, f"{nombre}_n.png")
    guarda(dat, f"{nombre}_r.png")
    (AQUI / "real").mkdir(exist_ok=True)
    (AQUI / "real" / f"{nombre}.json").write_text(json.dumps({"glb": str(glb.ruta), "lado": total, "materiales": piezas}, indent=1), encoding="utf-8")
    return nombre, total


def matriculas():
    """Hoja de 4 x 8 matrículas del estado de Nueva York (1973-1986): fondo naranja dorado, letras azul marino, NEW YORK abajo."""
    rng = random.Random(1980)
    W, H = 512, 256
    hoja = Image.new("RGB", (W * 4, H * 8))
    letra = next(f for f in ("C:/Windows/Fonts/ARIALNB.TTF", "C:/Windows/Fonts/arialbd.ttf") if Path(f).exists())
    F, f = ImageFont.truetype(letra, 168), ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", 38)
    for k in range(32):
        im = Image.new("RGB", (W, H), (222, 146, 28))
        d = ImageDraw.Draw(im)
        azul = (22, 28, 74)
        L = "".join(rng.choice("ABCDEFGHJKLMNPRSTUVWXYZ") for _ in range(3))
        n = f"{rng.randint(100, 999)}"
        t = f"{n}·{L}" if rng.random() < 0.65 else f"{rng.randint(1000, 9999)}·{L}"
        d.rounded_rectangle((7, 7, W - 8, H - 8), 26, outline=azul, width=5)
        w = d.textlength(t, font=F)
        T = Image.new("RGBA", (int(w) + 8, 200), (0, 0, 0, 0))
        ImageDraw.Draw(T).text((4, 0), t, font=F, fill=azul)
        T = T.resize((min(int(w) + 8, W - 50), 200), Image.LANCZOS)
        im.paste(T, ((W - T.width) // 2, 8), T)
        d.text(((W - d.textlength("NEW YORK", font=f)) / 2, 192), "NEW YORK", font=f, fill=azul)
        for x in (90, W - 90):
            for y in (24, H - 24):
                d.ellipse((x - 11, y - 7, x + 11, y + 7), fill=(60, 50, 40))
        a = np.asarray(im, float)
        g = np.random.default_rng(k)
        grano = np.asarray(Image.fromarray((g.random((16, 32)) * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC), float)[..., None] / 255
        a = a * (0.80 + 0.22 * grano) * (0.9 + 0.1 * rng.random())
        hoja.paste(Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.7)), (k % 4 * W, k // 4 * H))
    hoja.save(AQUI / "tex" / "matriculas.png")


if __name__ == "__main__":
    lista = sys.argv[1:] or list(MODELOS)
    matriculas()
    with ProcessPoolExecutor(4) as ex:
        for n, t in ex.map(hacer, lista):
            print("atlas", n, t)
