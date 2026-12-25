"""Comprueba la entrega: objetos puestos, triángulos degenerados o al revés, UV, materiales, cotas y agujeros."""
import json
import struct

from comun_suelo import *  # noqa: F403
import cota  # noqa: E402

OBJ = json.load(open(geo.RAIZ / "datos" / "objetos.json", encoding="utf-8"))
OBJ = OBJ if isinstance(OBJ, list) else OBJ["objetos"]
res = json.load(open(AQUI / "resumen.json"))
mios = [o["id"] for o in OBJ if o.get("pieza") == "suelo" and o.get("en_1980") == "si"]
print("objetos en_1980=si:", len(mios), "sin poner:", [i for i in mios if i not in res["puestos"]])
MAT = json.load(open(AQUI / "materiales.json", encoding="utf-8"))
inst = json.load(open(AQUI / "instancias.json", encoding="utf-8"))


def leer(ruta):
    b = ruta.read_bytes()
    n = struct.unpack_from("<I", b, 12)[0]
    j = json.loads(b[20:20 + n])
    d = b[28 + n:]

    def a(i):
        ac = j["accessors"][i]
        v = j["bufferViews"][ac["bufferView"]]
        k = {"VEC2": 2, "VEC3": 3, "VEC4": 4, "SCALAR": 1}[ac["type"]]
        return np.frombuffer(d, {5126: "<f4", 5125: "<u4"}[ac["componentType"]], ac["count"] * k, v["byteOffset"]).reshape(-1, k)
    for p in j["meshes"][0]["primitives"]:
        yield j["materials"][p["material"]]["name"], a(p["indices"]).ravel().reshape(-1, 3), {k: a(v) for k, v in p["attributes"].items()}


tri, deg, rev, mat_mal, uv_mal = [0, 0, 0], 0, 0, set(), 0
desv = {}
malos = []
for nombre in inst["mallas"]:
    for n in range(3):
        for ran, ind, at in leer(AQUI / (nombre + ("" if n == 0 else f"_lod{n}") + ".glb")):
            tri[n] += len(ind)
            if ran not in MAT:
                mat_mal.add(ran)
            P = at["POSITION"][ind].astype(float)
            g = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
            a2 = np.linalg.norm(g, axis=1)
            deg += int((a2 < 1e-7).sum())
            nm = at["NORMAL"][ind].sum(1)
            rev += int((((g * nm).sum(1) < 0) & (a2 > 1e-5)).sum())
            uv_mal += int((~np.isfinite(at["TEXCOORD_0"])).any(1).sum()) + int((np.ptp(at["TEXCOORD_0"][ind], axis=1) > 30).any(1).sum())
            if n == 0 and ran in ("suelo_calzada", "suelo_entrevia", "suelo_acera", "suelo_patio", "suelo_parche"):
                c = P.mean(1)
                x, y, z = c[:, 0], -c[:, 2], c[:, 1]
                s, t = geo.a_calle(x, y)
                calz = ~shapely.contains_xy(manzanas()[0], s, t)
                ref = cota.cota(x, y)
                lejos = shapely.distance(shapely.points(s, t), manzanas()[0].boundary) > .35   # junto al bordillo el ráster de 0,25 m mezcla el escalón
                z, ref, s, t = z[lejos], ref[lejos], s[lejos], t[lejos]
                desv.setdefault(ran, []).append(z - ref)
                q = np.abs(z - ref) > .08
                if q.any():
                    malos.extend(zip(s[q], t[q], (z - ref)[q]))
print("triángulos por nivel", tri, "degenerados", deg, "normales del revés", rev, "UV raras", uv_mal, "materiales que faltan", mat_mal)
for k, v in desv.items():
    v = np.abs(np.concatenate(v))
    print(f"  {k}: desviación respecto a la cota p99 {np.percentile(v, 99):.3f} máx {v.max():.3f} m, > 3 cm: {(v > .03).sum()} de {len(v)}")
print("  peores:", [(round(float(a)), round(float(b)), round(float(c), 2)) for a, b, c in sorted(malos, key=lambda m: -abs(m[2]))[:400:25]])
w_ = [m for m in malos if abs(m[1]) < 13]
print("  en California (|t|<13) con más de 8 cm:", len(w_), [(round(float(a)), round(float(b), 1), round(float(c), 2)) for a, b, c in w_[::max(len(w_) // 12, 1)]])
for n, d in MAT.items():
    for k in ("color", "normal", "rugosidad"):
        if isinstance(d.get(k), str):
            assert (AQUI / d[k]).exists(), (n, d[k])
mb = 0
from PIL import Image  # noqa: E402
for f in sorted((AQUI / "tex").glob("*.png")):
    w, h = Image.open(f).size
    assert w & (w - 1) == 0 and h & (h - 1) == 0 and max(w, h) <= (4096 if f.stem == "suelo_desgaste" else 2048), f
    mb += w * h * 4 / 3 / 2 ** 20 * (.5 if f.stem.endswith("_r") else 1)
print("texturas en la gráfica (BC7/BC5/BC4) MB %.1f" % mb)
# continuidad del suelo por donde se anda: en el eje y las aceras de California tiene que haber triángulo debajo
glbs = [leer(AQUI / f"{n}.glb") for n in inst["mallas"]]
TT = []
for g in glbs:
    for ran, ind, at in g:
        if ran in ("suelo_calzada", "suelo_entrevia", "suelo_acera", "suelo_patio", "suelo_rail", "suelo_ranura", "suelo_bordillo", "suelo_hierro"):
            P = at["POSITION"][ind].astype(float)
            s, t = geo.a_calle(P[..., 0], -P[..., 2])
            TT.append(np.stack([s, t], -1))
TT = np.concatenate(TT)
tr = shapely.polygons(TT)
arbol = shapely.STRtree(tr)
S, T = np.meshgrid(np.arange(-130, 790, .37), np.concatenate([np.arange(-11.5, 11.6, .23)]))
pts = shapely.points(S.ravel(), T.ravel())
hay = np.zeros(len(pts), bool)
hay[arbol.query(pts, predicate="dwithin", distance=.02)[0]] = True
fuera = ~hay
otros = [Polygon(st(np.array(a))) for k, v in json.load(open(geo.RAIZ / "datos" / "terrenos.json", encoding="utf-8")).items() for a in v]
o = unary_union(otros + [manzanas()[1]])
fuera &= ~shapely.contains_xy(o, S.ravel(), T.ravel())
print("puntos sin suelo en calzada y aceras de California:", int(fuera.sum()), "de", len(pts))
if fuera.any():
    i = np.where(fuera)[0][::max(int(fuera.sum()) // 8, 1)]
    print("  p. ej.", [(round(float(S.ravel()[k]), 1), round(float(T.ravel()[k]), 1)) for k in i])
