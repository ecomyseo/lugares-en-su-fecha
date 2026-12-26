"""python -X utf8 salida/arboles/medir.py : altura libre bajo copa, cielo visible (foto y juego) y el mismo árbol en lod0, lod1 y lod2."""
import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

AQUI = Path(__file__).parent
R = AQUI.parents[1]
sys.path.insert(0, str(AQUI))
import comparar as c  # noqa: E402


def libre():
    """Altura sobre su pie de la hoja más baja (percentil 0,5 de los vértices de hoja)."""
    out = {}
    for n, p in c.arboles().items():
        m = c.base.leer(AQUI / f"{n}.glb")
        out[n] = round(float(np.percentile(m[0][m[3][:, 3] > .5, 2], .5)), 1)
    return out


def cielo():
    """Fracción de cielo en los dos quintos de arriba de cada vista."""
    pos, atlas, out = c.arboles(), c.base.atlas(), {}
    for n, k in c.camaras().items():
        if n not in ("1968", "c33", "c45", "c47"):
            continue
        ojo = np.array(k["pos"], float)
        if n != "1968":
            ojo[2] += float(c.cota(*ojo[:2]))
        r, i = math.radians(k["rumbo"]), math.radians(k["cabeceo"])
        f = np.array((math.cos(i) * math.cos(r), math.cos(i) * math.sin(r), math.sin(i)))
        w = 640
        h = round(w * k["tam"][1] / k["tam"][0])
        partes = c.cajas() + [c.malla(a, 0, p) for a, p in pos.items() if math.hypot(*(p[:2] - ojo[:2])) < 80]
        z = c.raster.pinta(partes, c.raster.Camara(ojo, ojo + f, w, h, fov=k["campo"]), atlas, 0)[3]
        juego = float((~np.isfinite(z[:h * 2 // 5])).mean())
        im = np.array(Image.open(c.fichero(n)).convert("RGB").resize((w, h)), float)[:h * 2 // 5]
        lum = im @ (.3, .6, .1)
        foto = float(((lum > 205) & (im[..., 2] >= im[..., 1] * .97)).mean()) if n != "1968" else None
        out[n] = dict(foto=None if foto is None else round(foto, 2), juego=round(juego, 2))
    return out


def color():
    """Color medio de la hoja (píxeles verdosos de la mitad de arriba), en sombra y al sol, en la foto y en el juego."""
    out = {}
    for n in ("c33", "c45", "c47"):
        lado = np.array(Image.open(R / f"referencia/arboles/{n}_lado.jpg").convert("RGB"), float)
        w = (lado.shape[1] - 10) // 2
        for k, im in (("foto", lado[:, :w]), ("juego", lado[:, w + 10:])):
            z = im[:im.shape[0] // 2].reshape(-1, 3)
            lum = z @ (.3, .6, .1)
            v = z[(z[:, 1] >= z[:, 0] * .95) & (z[:, 1] > z[:, 2] * 1.08) & (lum < 200) & (lum > 12)]
            lv = v @ (.3, .6, .1)
            med = np.median(lv)
            out[f"{n} {k}"] = dict(sombra=[int(q) for q in v[lv <= med].mean(0)], sol=[int(q) for q in v[lv > med].mean(0)])
    return out


def lods(nombre):
    pos = c.arboles()[nombre]
    atlas = c.base.atlas()
    o = Image.new("RGB", (1500, 560))
    colores = []
    for nivel in (0, 1, 2):
        m = c.malla(nombre, nivel, pos)
        ojo = pos + (0, -34, 4)
        cam = c.raster.Camara(ojo, pos + (0, 0, 8), 500, 560, fov=38)
        img = c.raster.vista([m], cam, atlas, 0, exposicion=2.0, cielo=(.62, .70, .84), suelo=(.62, .58, .50))
        z = c.raster.pinta([m], cam, atlas, 0)[3]
        colores.append([int(v) for v in img[np.isfinite(z)].mean(0)])
        o.paste(Image.fromarray(img), (nivel * 500, 0))
        ImageDraw.Draw(o).text((nivel * 500 + 8, 8), f"{nombre} lod{nivel} color medio {colores[-1]}", fill=(0, 0, 0))
    o.save(R / "referencia/arboles_lods.jpg", quality=90)
    return colores


if __name__ == "__main__":
    d = json.loads((R / "datos/arboles_1981.json").read_text(encoding="utf-8"))["arboles"]
    h = libre()
    for a in d:
        a["altura_libre"] = h[a["nombre"]]
    (R / "datos/arboles_1981.json").write_text(json.dumps({"arboles": d, "descartados": json.loads((R / "datos/arboles_1981.json").read_text(encoding="utf-8"))["descartados"]},
                                                          ensure_ascii=False, indent=1), encoding="utf-8")
    robles = {k: v for k, v in h.items() if k.startswith("roble")}
    print("altura libre robles", min(robles.values()), float(np.median(list(robles.values()))), max(robles.values()))
    print("cielo", json.dumps(cielo()))
    print("color", json.dumps(color()))
    roble = min((a for a in d if a["especie"].startswith("Quercus")), key=lambda a: math.hypot(a["x"] - 36.3, a["y"] + 33.8))["nombre"]
    print("lods", roble, lods(roble))
