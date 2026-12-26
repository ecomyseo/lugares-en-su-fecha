"""python -X utf8 salida/arboles/comparar.py planta            : referencia/arboles_planta.jpg y coincidencia por masa
python -X utf8 salida/arboles/comparar.py fotos [nombre ...] : referencia/arboles/<foto>_lado.jpg

Vistas con el pintor por software (raster.py): árboles de instancias.json, suelo y huellas de edificios como cajas lisas.
"""
import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

AQUI = Path(__file__).parent
R = AQUI.parents[1]
VIEJO = Path("D:/dev/plaza-lafayette")
FOTOS = Path("D:/dev/fotos-epoca/plaza-lafayette")
sys.path.insert(0, str(AQUI))
sys.path.insert(0, str(R / "tools"))
import arboles80 as base  # noqa: E402
import arboles81 as a81  # noqa: E402
import raster  # noqa: E402
from cota import cota  # noqa: E402

raster.SOL_ACIMUT, raster.SOL_ALTURA = 232.0, 33.0             # 17 de octubre de 1981, 16:00
LISO = np.array(((5.5) / 8, 7.5 / 8), np.float32)              # corteza clara: un color casi liso


def arboles():
    d = json.loads((AQUI / "instancias.json").read_text(encoding="utf-8"))["instancias"]
    return {n: np.array(v[0][:3]) for n, v in d.items()}


def malla(n, nivel, pos, cache={}):
    f = AQUI / (n + (f"_lod{nivel}" if nivel else "") + ".glb")
    m = base.leer(f)
    return ((m[0] + pos).astype(np.float32), *m[1:])


def plana(P, T, color):
    P = np.array(P, np.float32)
    T = np.array(T)
    p = P[T]
    n = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
    V = p.reshape(-1, 3)
    N = np.repeat(n, 3, 0).astype(np.float32)
    C = np.tile(np.array((*color, 0), np.float32), (len(V), 1))
    return V, N, np.tile(LISO, (len(V), 1)), C, np.arange(len(V)).reshape(-1, 3)


def suelo():
    g = np.arange(-100, 101, 2.0)
    x, y = np.meshgrid(g, g)
    P = np.stack([x.ravel(), y.ravel(), cota(x, y).ravel()], -1)
    n = len(g)
    i = (np.arange(n - 1)[:, None] * n + np.arange(n - 1)).ravel()
    T = np.concatenate([np.stack([i, i + 1, i + n + 1], -1), np.stack([i, i + n + 1, i + n], -1)])
    return plana(P, T, (.55, .48, .36))


def cajas():
    out = []
    for e in a81.edificios():
        p = e["p"]
        if not e.get("existia_1981") or min(math.hypot(*q) for q in p) > 190:
            continue
        z0, z1 = e["z_suelo"], e["z_suelo"] + e["alto"]
        P, T = [], []
        for a, b in zip(p, p[1:] + p[:1]):
            k = len(P)
            P += [(*a, z0), (*b, z0), (*b, z1), (*a, z1)]
            T += [(k, k + 1, k + 2), (k, k + 2, k + 3)]
        out.append(plana(P, T, (1.35, 1.3, 1.18)))
    return out + monumentos()


def monumentos():
    """Las piezas de salida/monumentos (solo lectura), de un color liso según su material."""
    import struct
    d = R / "salida/monumentos"
    inst = json.loads((d / "instancias.json").read_text(encoding="utf-8"))["instancias"]
    out = []
    for nombre, puestas in inst.items():
        b = (d / f"{nombre}.glb").read_bytes()
        n = struct.unpack("<I", b[12:16])[0]
        j, bin_ = json.loads(b[20:20 + n]), b[28 + n:]

        def acc(i):
            a = j["accessors"][i]
            t = np.dtype({5121: "u1", 5123: "<u2", 5125: "<u4", 5126: "<f4"}[a["componentType"]])
            k = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}[a["type"]]
            v = j["bufferViews"][a["bufferView"]]
            paso = v.get("byteStride", t.itemsize * k)
            crudo = np.frombuffer(bin_, np.uint8, paso * (a["count"] - 1) + t.itemsize * k, v.get("byteOffset", 0) + a.get("byteOffset", 0))
            filas = np.stack([crudo[i_ * paso:i_ * paso + t.itemsize * k] for i_ in range(a["count"])])
            return filas.reshape(-1).view(t).reshape(a["count"], k)

        for x, y, z, giro, esc in puestas:
            g = math.radians(giro)
            for m in j["meshes"]:
                for p in m["primitives"]:
                    v = acc(p["attributes"]["POSITION"]).astype(float)
                    v = np.stack([v[:, 0], -v[:, 2], v[:, 1]], 1) * esc
                    v[:, :2] = v[:, :2] @ np.array(((math.cos(g), math.sin(g)), (-math.sin(g), math.cos(g))))
                    mat = j["materials"][p.get("material", 0)]["name"]
                    color = (.22, .30, .14) if "seto" in mat else (.45, .48, .40) if ("patina" in mat or "bronce" in mat) else (1.35, 1.3, 1.2)
                    out.append(plana(v + (x, y, z), acc(p["indices"]).reshape(-1, 3).astype(int), color))
    return out


def camaras():
    c = json.loads((VIEJO / "datos/camaras_fotos.json").read_text(encoding="utf-8"))
    c.update(json.loads((VIEJO / "referencia/camaras.json").read_text(encoding="utf-8")))
    for n in ("hebert", "callejon"):
        c[n] = json.loads((R / f"referencia/traspaso/camara_{n}.json").read_text(encoding="utf-8"))
    # 1968: andando hacia Franklin desde el lado de Clay (estimada: pedestal de unos 5,5 m que ocupa media foto)
    k = json.loads((R / "datos/investigacion/camara_1968.json").read_text(encoding="utf-8"))["camara"]
    c["1968"] = {"tam": k["tam"], "pos": [k["x"], k["y"], k["z"]], "rumbo": k["rumbo_grados_antihorario_desde_el_este"], "cabeceo": k["cabeceo"],
                 "campo": k["campo_horizontal"]}
    return c


def fichero(n):
    if n == "1968":
        return FOTOS / "aproximado-1960/1968_lafayette_square_jambalaya.jpg"
    for f in (FOTOS / "2026" / f"{n}.jpg", VIEJO / "referencia/commons" / f"{n}.jpg", VIEJO / "referencia" / f"{n}.png"):
        if f.exists():
            return f


def fotos(nombres):
    pos = arboles()
    atlas = base.atlas()
    fondo = [suelo(), *cajas()]
    (R / "referencia/arboles").mkdir(exist_ok=True)
    for n, c in camaras().items():
        if n not in (nombres or ("1968", "c33", "c45", "c47", "so_norte")):
            continue
        ojo = np.array(c["pos"], float)
        if n != "1968":
            ojo[2] += float(cota(*ojo[:2]))
        r, k = math.radians(c["rumbo"]), math.radians(c["cabeceo"])
        f = np.array((math.cos(k) * math.cos(r), math.cos(k) * math.sin(r), math.sin(k)))
        w = 960
        h = round(w * c["tam"][1] / c["tam"][0])
        partes = list(fondo)
        for a, p in pos.items():
            v = p - ojo
            d = math.hypot(*v[:2])
            delante = (v[:2] @ f[:2]) / max(d, 1e-6)
            if d < 95 and (d < 18 or delante > math.cos(math.radians(c["campo"] / 2 + 30))):
                partes.append(malla(a, 0 if d < 45 else 1, p))
        cam = raster.Camara(ojo, ojo + f, w, h, fov=c["campo"])
        img = raster.vista(partes, cam, atlas, 0, ss=2, exposicion=3.4 if n == "1968" else 2.0, sombra_px=4096, cielo=(.62, .70, .84), suelo=(.62, .58, .50))
        foto = Image.open(fichero(n)).convert("RGB").resize((w, h))
        o = Image.new("RGB", (w * 2 + 10, h))
        o.paste(foto, (0, 0))
        render = Image.fromarray(img)
        if n == "1968":
            render = Image.merge("RGB", [render.convert("L").point(lambda q, k=k: min(255, int(q * k))) for k in (1.06, 1.0, .84)])
        o.paste(render, (w + 10, 0))
        d = ImageDraw.Draw(o)
        d.rectangle((0, 0, 90, 16), fill=(0, 0, 0))
        d.text((5, 3), "FOTO " + n, fill=(255, 255, 0))
        d.rectangle((w + 10, 0, w + 130, 16), fill=(0, 0, 0))
        d.text((w + 15, 3), "JUEGO 1981", fill=(255, 255, 0))
        o.save(R / f"referencia/arboles/{n}_lado.jpg", quality=90)
        print(n, len(partes), "partes", flush=True)


def planta():
    paso = .5
    g = np.arange(-90 + paso / 2, 90, paso)
    x, y = np.meshgrid(g, g[::-1])
    n = len(g)
    juego = np.zeros((n, n), bool)
    pos = arboles()
    for a, p in pos.items():
        m = malla(a, 0, p)
        hoja = m[0][m[3][:, 3] > .5]
        j = ((hoja[:, 0] + 90) / paso).astype(int)
        i = ((90 - hoja[:, 1]) / paso).astype(int)
        ok = (i >= 0) & (i < n) & (j >= 0) & (j < n)
        juego[i[ok], j[ok]] = True
    juego = ndimage.binary_closing(juego, np.ones((3, 3)), iterations=2)
    ae = a81.Aerea()
    o78 = ae(x, y) < a81.CORTE78
    masas = {"norte (O)": (-62, 0, 8, 62), "noreste": (0, 55, 8, 62), "sur": (-62, 55, -64, -12)}
    res = {}
    for k, (x0, x1, y0, y1) in masas.items():
        z = (x > x0) & (x < x1) & (y > y0) & (y < y1)
        a, b = o78[z], juego[z]
        res[k] = dict(mancha_1978_cubierta=round(float((a & b).sum() / a.sum()), 2), copa_del_juego_sobre_mancha=round(float((a & b).sum() / b.sum()), 2),
                      union=round(float((a & b).sum() / (a | b).sum()), 2), m2_1978=int(a.sum() * paso ** 2), m2_juego=int(b.sum() * paso ** 2))
    L = json.loads((VIEJO / "datos/arboles_lidar.json").read_text(encoding="utf-8"))
    hoy = np.zeros((n, n), bool)
    for t in L:
        if t["puntos"]:
            q = np.array(t["puntos"])[:, :2] + t["base"]
            j, i = ((q[:, 0] + 90) / paso).astype(int), ((90 - q[:, 1]) / paso).astype(int)
            ok = (i >= 0) & (i < n) & (j >= 0) & (j < n)
            hoy[i[ok], j[ok]] = True
    hoy = ndimage.binary_closing(hoy, np.ones((3, 3)), iterations=2)
    for k, (x0, x1, y0, y1) in masas.items():
        z = (x > x0) & (x < x1) & (y > y0) & (y < y1)
        res[k]["union_con_copa_de_hoy"] = round(float((hoy[z] & juego[z]).sum() / (hoy[z] | juego[z]).sum()), 2)
    print(json.dumps(res, ensure_ascii=False, indent=1))
    W = 900
    esc = W / 180
    a = Image.open(R / "referencia/aerea_1978.jpg").convert("RGB")
    k = 1200 / a.size[0]
    dx, dy = a81.DESFASE78
    a = a.transform((W, W), Image.AFFINE, (1 / esc / k, 0, (600 - 90 + dx) / k, 0, 1 / esc / k, (600 - 90 - dy) / k), Image.BICUBIC)
    h = Image.open(R / "referencia/arboles_1964_1972_1978_hoy.jpg").convert("RGB").crop((900, 900, 1800, 1800))
    borde = juego ^ ndimage.binary_erosion(juego)
    borde = np.array(Image.fromarray(borde.astype(np.uint8) * 255).resize((W, W), 0)) > 0
    o = Image.new("RGB", (W * 2 + 10, W + 60))
    for q, (im, titulo) in enumerate(((a, "1978 (USGS) + copas del juego 1981"), (h, "hoy + copas del juego 1981"))):
        v = np.array(im)
        v[borde] = (255, 230, 0)
        im = Image.fromarray(v)
        d = ImageDraw.Draw(im)
        for nom, p in pos.items():
            px, py = (p[0] + 90) * esc, (90 - p[1]) * esc
            if 0 < px < W and 0 < py < W:
                d.ellipse((px - 2, py - 2, px + 2, py + 2), fill={"r": (0, 255, 0), "m": (255, 0, 255), "s": (0, 255, 255)}[nom[0]])
                d.text((px + 3, py - 5), nom.split("_")[1], fill=(255, 255, 255))
        d.text((8, 8), titulo, fill=(255, 255, 0))
        o.paste(im, (q * (W + 10), 0))
    d = ImageDraw.Draw(o)
    for i, (k, v) in enumerate(res.items()):
        d.text((8, W + 6 + 16 * i), f"{k}: mancha de 1978 cubierta {v['mancha_1978_cubierta']:.0%}; copa del juego sobre mancha {v['copa_del_juego_sobre_mancha']:.0%}; "
               f"union/interseccion 1978 {v['union']:.0%}; con la copa de hoy {v['union_con_copa_de_hoy']:.0%}", fill=(255, 255, 255))
    o.save(R / "referencia/arboles_planta.jpg", quality=92)
    (AQUI / "_trabajo/coincidencia.json").write_text(json.dumps(res, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    q = sys.argv[1:]
    planta() if q[:1] == ["planta"] else fotos(q[1:])
