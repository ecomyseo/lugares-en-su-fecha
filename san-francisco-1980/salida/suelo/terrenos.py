"""datos/terrenos.json: el suelo que hace cada una de las otras piezas."""
from comun_suelo import *

man, ed, pa = manzanas()
par = {}
for p, q in polis("parcelas"):
    par.setdefault(p.get("blklot"), q)


def partes(g, minimo=4.0):
    g = [g] if g.geom_type == "Polygon" else list(getattr(g, "geoms", []))
    return [q for q in g if q.geom_type == "Polygon" and q.area > minimo]


def lista(g):
    out = []
    for q in partes(g):
        x, y = geo.de_calle(*np.array(q.simplify(.05).exterior.coords).T)
        out.append([[round(float(a), 2), round(float(b), 2)] for a, b in zip(x, y)][:-1])
    return out


parques = [q for _, q in polis("parques")]
plaza = unary_union([q for q in parques if q.centroid.x > 580]).intersection(box(610.0, -102, 712, -12.6))
casas = ed.buffer(.02)
hop = par["0255002"].difference(casas).intersection(box(150, -55, 200, -10))
stan = par["0255001"].difference(casas).intersection(box(222, -75, 278, -12))
fair = par["0244001"].difference(casas).intersection(box(150, 12.5, 176, 99))
T = {"parque": lista(par["0245002"]), "mansion": lista(par["0245001"]), "catedral": lista(par["0246001"]),
     "plaza": lista(plaza), "mark_stanford": lista(unary_union([hop, stan]).buffer(-.05).buffer(.05)),
     "fairmont": lista(fair.buffer(-.05).buffer(.05))}
json.dump(T, open(geo.RAIZ / "datos" / "terrenos.json", "w", encoding="utf-8"))
for k, v in T.items():
    ps = [Polygon(st(np.array(a))) for a in v]
    print(k, len(v), [(round(q.area), [round(b) for b in q.bounds]) for q in ps])
print("manzanas", len(man.geoms), [[round(b) for b in q.bounds] for q in man.geoms])
