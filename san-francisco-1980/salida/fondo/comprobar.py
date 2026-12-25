"""python -X utf8 salida/fondo/comprobar.py : objetos, triángulos, normales, UV, materiales, apoyos y memoria de textura."""
import json
import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import numpy as np

from lib import AQUI, geo, limpia

from shapely.geometry import Polygon
import shapely

import ciudad
import paisaje

TERR, TERRL = geo.terreno(), geo.terreno("terreno_lejos")


def lee(f):
    b = f.read_bytes()
    n = struct.unpack("<I", b[12:16])[0]
    j = json.loads(b[20:20 + n])
    datos = b[28 + n:]

    def acc(i):
        a = j["accessors"][i]
        v = j["bufferViews"][a["bufferView"]]
        k = {"SCALAR": 1, "VEC2": 2, "VEC3": 3}[a["type"]]
        x = np.frombuffer(datos, np.uint32 if a["componentType"] == 5125 else np.float32, a["count"] * k, v["byteOffset"])
        return x.reshape(-1, k)

    for p in j["meshes"][0]["primitives"]:
        at = p["attributes"]
        ind = acc(p["indices"]).ravel()
        y = acc(at["POSITION"])[ind]
        nn = acc(at["NORMAL"])[ind]
        pos = np.column_stack([y[:, 0], -y[:, 2], y[:, 1]]).astype(float)
        nor = np.column_stack([nn[:, 0], -nn[:, 2], nn[:, 1]]).astype(float)
        yield j["materials"][p["material"]]["name"], pos.reshape(-1, 3, 3), nor.reshape(-1, 3, 3), acc(at["TEXCOORD_0"])[ind].reshape(-1, 3, 2)


def main():
    ins = json.loads((AQUI / "instancias.json").read_text(encoding="utf-8"))
    mats = json.loads((AQUI / "materiales.json").read_text(encoding="utf-8"))
    d = json.loads((geo.RAIZ / "datos/objetos.json").read_text(encoding="utf-8"))
    L = d if isinstance(d, list) else d.get("objetos", d)
    mios = [o for o in L if o.get("pieza") == "fondo" and o.get("en_1980") == "si"]
    faltan = [o["id"] for o in mios if f"fondo_{o['id']}" not in ins["instancias"]]
    print("objetos en_1980 si:", len(mios), "sin poner:", faltan)

    tri = [0, 0, 0]
    degenerados = malas_n = malas_uv = 0
    sin_mat = set()
    for m, ficha in ins["mallas"].items():
        for i in range(3):
            f = AQUI / (f"{m}.glb" if i == 0 else f"{m}_lod{i}.glb")
            k = min(i, ficha["lods"] - 1)
            if i >= ficha["lods"]:
                f = AQUI / (f"{m}.glb" if k == 0 else f"{m}_lod{k}.glb")
            for mat, p, n, uv in lee(f):
                tri[i] += len(p)
                if i >= ficha["lods"]:
                    continue
                cr = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
                ln = np.linalg.norm(cr, axis=1)
                degenerados += int((ln < 1e-5).sum())
                malas_n += int(((cr * n[:, 0]).sum(1) < 0).sum())
                ext = np.abs(uv - uv[:, :1]).max((1, 2))
                malas_uv += int((~np.isfinite(ext) | (ext > (400 if mat in ("fondo_agua", "fondo_muro") else 90))).sum())
                if mat not in mats:
                    sin_mat.add(mat)
    print("triángulos por nivel:", tri)
    print("degenerados:", degenerados, "normales contra el giro:", malas_n, "UV fuera de rango:", malas_uv, "materiales que faltan:", sin_mat or "ninguno")

    # normales hacia fuera y apoyo de los edificios cercanos
    reves = muros = 0
    flotan = []
    for o in mios:
        if o["tipo"] != "edificio":
            continue
        poli = limpia(np.array(o["poligono"], float), .35)
        q = Polygon(poli)
        zmin_malla = 1e9
        for mat, p, n, uv in lee(AQUI / f"fondo_{o['id']}.glb"):
            zmin_malla = min(zmin_malla, p[:, :, 2].min())
            c = p.mean(1)
            nn = n[:, 0]
            area = np.linalg.norm(np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]), axis=1) / 2
            vert = (np.abs(nn[:, 2]) < .1) & (area > .8)
            if not vert.any():
                continue
            enlinea = shapely.distance(q.exterior, shapely.points(c[vert, :2])) < .02
            cc, ncc = c[vert][enlinea], nn[vert][enlinea]
            muros += len(cc)
            reves += int(shapely.contains_xy(q, cc[:, 0] + ncc[:, 0] * .06, cc[:, 1] + ncc[:, 1] * .06).sum())
        borde = np.concatenate([a + (b - a) * np.linspace(0, 1, 20)[:, None] for a, b in zip(poli, np.roll(poli, -1, 0))])
        suelo = TERR(borde[:, 0], borde[:, 1]).min()
        if zmin_malla > suelo + .03:
            flotan.append((o["id"], round(float(zmin_malla - suelo), 2)))
    print("caras de muro en la línea de huella:", muros, "del revés:", reves, "| edificios que flotan:", flotan or "ninguno")

    # coches: las ruedas contra el terreno
    dif = []
    rej = paisaje.rejilla_cerca()
    for f in AQUI.glob("fondo_coches_*.glb"):
        for mat, p, n, uv in lee(f):
            v = p.reshape(-1, 3)
            h = v[:, 2] - np.array([paisaje.z_malla(a, b, rej) for a, b in v[:, :2]])
            # vértices bajos (apoyo de las ruedas)
            dif += list(h[h < .2])
    dif = np.array(dif)
    print("coches: apoyo de ruedas respecto al terreno (m): percentiles 2/50/98", np.round(np.percentile(dif, [2, 50, 98]), 3), "fuera de ±3 cm: %.1f %%" % (100 * (np.abs(dif) > .03).mean()))

    # edificios de la ciudad: el muro arranca 2 m bajo su cota de suelo
    al_aire = []
    for b in ciudad.datos()[0]:
        if np.abs(b["c"]).max() < 600:
            a = b["poli"]
            z = TERR(a[:, 0], a[:, 1]).min()
            if min(b["gnd"] - 2, z - 1) > z + .03:
                al_aire.append((b["id"], round(float(b["gnd"] - 2 - z), 2)))
    print("edificios de la ciudad cercana que flotan:", len(al_aire), al_aire[:5])
    from PIL import Image
    mb = sum(Image.open(f).size[0] * Image.open(f).size[1] * 4 / 3 for f in (AQUI / "tex").glob("*.png")) / 1048576
    print("texturas en la GPU (BC7 con niveles): %.1f MB" % mb)
    print("disco: %.1f MB" % (sum(f.stat().st_size for f in AQUI.rglob("*") if f.is_file()) / 1048576))


if __name__ == "__main__":
    main()
