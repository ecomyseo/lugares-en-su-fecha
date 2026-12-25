"""Mide el recorrido: eje de California (datos/eje.json), cruces y edificios de cada manzana con su año (datos/lista_base.json).

    python -X utf8 tools/base.py
"""
import json
from collections import defaultdict

import numpy as np

import geo

# ---------------------------------------------------------------- eje
cal, cruzan = [], defaultdict(list)
for p, g in geo.capa("ejes"):
    if (p.get("active") in (False, "false")):
        continue
    n = (p.get("streetname") or p.get("street") or "").upper()
    for l in geo.lineas(g):
        if n.startswith("CALIFORNIA"):
            cal.append(l)
        else:
            cruzan[n].append(l)
P = np.concatenate(cal)
P = P[(P[:, 0] > -340) & (P[:, 0] < 460)]
c = P.mean(0)
u = np.linalg.svd(P - c)[2][0]
u = u if u[0] > 0 else -u
n = np.array([-u[1], u[0]])
print("desviación máxima del eje respecto a la recta:", round(float(np.abs((P - c) @ n).max()), 2), "m; rumbo", round(float(np.degrees(np.arctan2(u[1], u[0]))), 2), "° sobre el este")


def cruce(l):
    """s del corte de la polilínea con el eje, o None."""
    t = (l - c) @ n
    s = (l - c) @ u
    for i in range(len(l) - 1):
        if t[i] * t[i + 1] <= 0 and t[i] != t[i + 1]:
            return float(s[i] + (s[i + 1] - s[i]) * t[i] / (t[i] - t[i + 1]))
    return None


cortes = {}
for nombre, ls in cruzan.items():
    v = [k for k in map(cruce, ls) if k is not None and -400 < k < 500]
    if v:
        cortes[nombre] = float(np.mean(v))
taylor = cortes[next(k for k in cortes if k.startswith("TAYLOR"))]
o = c + u * taylor
kearny = cortes[next(k for k in cortes if k.startswith("KEARNY"))] - taylor
(geo.RAIZ / "datos/eje.json").write_text(json.dumps({"origen": o.tolist(), "u": u.tolist(), "largo": kearny,
                                                      "cruces": {k: round(v - taylor, 2) for k, v in sorted(cortes.items(), key=lambda x: x[1])}}, indent=1), encoding="utf-8")
geo.eje_california.cache_clear()
for k, v in sorted(cortes.items(), key=lambda x: x[1]):
    x, y = geo.de_calle(v - taylor, 0)
    print(f"  {k:28s} s={v - taylor:7.1f}  altitud {float(geo.terreno()(x, y)):6.1f} m")

# ---------------------------------------------------------------- edificios junto a la calle, con parcela y año
parcelas = [(p, geo.anillos(g)) for p, g in geo.capa("parcelas")]
cat = defaultdict(dict)
for f in json.loads((geo.BASE / "catastro.json").read_text(encoding="utf-8")):
    cat[f["parcel_number"]][f["closed_roll_year"]] = f
ed = []
for p, g in geo.capa("edificios"):
    for poli in geo.anillos(g):
        a = poli[0]
        s, t = geo.a_calle(a[:, 0], a[:, 1])
        if s.max() < -130 or s.min() > kearny + 60 or np.abs(t).min() > 95 or abs(geo.area(a)) < 12:
            continue
        m = a.mean(0)
        duenas = [q for q, an in parcelas if any(geo.dentro(k[0], *m) for k in an)]
        act = [q for q in duenas if str(q.get("active")).lower() in ("true", "1")] or duenas
        ids = sorted({q.get("blklot") for q in act if q.get("blklot")})
        anos = sorted({v.get("year_property_built") for i in ids for v in cat.get(i, {}).values() if v.get("year_property_built")})
        ed.append({"id": p.get("sf16_bldgid") or p.get("area_id"), "s": [round(float(s.min()), 1), round(float(s.max()), 1)], "t": [round(float(t.min()), 1), round(float(t.max()), 1)],
                   "area": round(abs(geo.area(a))), "alto_mediano": p.get("hgt_mediancm") and round(float(p["hgt_mediancm"]) / 100, 1),
                   "alto_max": p.get("hgt_maxcm") and round(float(p["hgt_maxcm"]) / 100, 1), "suelo": p.get("gnd_mediancm") and round(float(p["gnd_mediancm"]) / 100, 1),
                   "parcelas": ids, "anos": anos, "direcciones": sorted({" ".join(str(q.get(k) or "") for k in ("from_address_num", "to_address_num", "street_name", "street_type")).strip() for q in act})[:3],
                   "plantas": sorted({v.get("number_of_stories") for i in ids for v in cat.get(i, {}).values() if v.get("number_of_stories")}),
                   "uso": sorted({v.get("use_definition") for i in ids for v in cat.get(i, {}).values() if v.get("use_definition")})})
ed.sort(key=lambda e: ((e["t"][0] + e["t"][1]) < 0, e["s"][0]))
(geo.RAIZ / "datos/lista_base.json").write_text(json.dumps(ed, ensure_ascii=False, indent=1), encoding="utf-8")
for e in ed:
    if min(abs(e["t"][0]), abs(e["t"][1])) < 32 or e["area"] > 900:
        print(f"{'N' if sum(e['t']) > 0 else 'S'} s {e['s'][0]:6.0f}–{e['s'][1]:<6.0f} t {e['t'][0]:5.0f}–{e['t'][1]:<5.0f} {e['area']:6d} m2 alto {e['alto_mediano']}/{e['alto_max']} {','.join(e['parcelas'][:2])} {e['anos'][:3]} {e['direcciones'][:1]} {e['plantas'][:2]} {e['uso'][:1]}")
print(len(ed), "edificios")
