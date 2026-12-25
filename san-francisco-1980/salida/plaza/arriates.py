"""Arriates, céspedes y jardineras de 1980: trazado del láser aéreo (datos/revision/plaza_laser.json), que conserva la obra de Royston de 1957.
Escribe arriates.json, con el que se planta la vegetación:   python -X utf8 salida/plaza/arriates.py"""
import json
from pathlib import Path

from base import *  # noqa: F401,F403

AQUI = Path(__file__).parent
# alto del bordillo y de la tierra, medidos en el láser: muretes del césped 0,30 m, cajones altos entre 0,85 y 1,0 m
BORDILLO = {"cesped": (.32, .28), "tierra": (.38, .32), "jardinera": (.50, .44), "alta": (.98, .87)}
# franja de tierra entre la acera de Quincy y el muro bajo de detrás de la estatua, con la fila de chopos (fotos de h. 1956 y de octubre de 1974)
MURO_Q = dict(s=611.12, ancho=.20, alto=1.0, tramos=((-26.0, -49.4), (-50.6, -80.0)))
FRANJA_Q = box(609.0, -80.2, MURO_Q["s"] + MURO_Q["ancho"] / 2 + .06, -25.8)
# Cajones altos de hormigón de los árboles grandes: rectángulos medidos en el láser (s0, s1, t0, t1); montan sobre el murete del césped, como en las
# fotos de TCLF de 2008. El pequeño I y el de AP-16 son cuadrados. AP-17 nace en el césped de J, sin cajón.
ALTAS = {"AP-09": ("B", 632.7, 635.2, -34.5, -31.95), "AP-10": ("C", 623.1, 625.45, -50.1, -42.25), "AP-11": ("D", 623.1, 625.45, -61.85, -57.5),
         "AP-12": ("F", 642.35, 644.7, -65.2, -58.8), "AP-16": (None, 641.7, 644.1, -85.55, -83.0)}
TRONCO = {"AP-10": (624.3, -47.6), "AP-11": (624.3, -59.4), "AP-12": (643.5, -61.4)}                    # donde sale el tronco; si no, en el centro


def _redondear(pts, desvio=.45, n=8):
    """Cada vértice se cambia por una curva que se separa de él como mucho `desvio` metros."""
    out = []
    m = len(pts)
    for i in range(m):
        p0, p, p1 = pts[i - 1], pts[i], pts[(i + 1) % m]
        a, b = p0 - p, p1 - p
        la, lb = np.linalg.norm(a), np.linalg.norm(b)
        a, b = a / la, b / lb
        medio = np.linalg.norm(a + b) / 2                                      # coseno del semiángulo
        if medio < .03:
            out.append(p)
            continue
        corte = min(la * .48, lb * .48, 2 * desvio / medio)
        A, B = p + a * corte, p + b * corte
        out += [(1 - u) ** 2 * A + 2 * u * (1 - u) * p + u * u * B for u in np.linspace(0, 1, n)]
    return Polygon(out).buffer(0)


def arriates():
    d = json.load(open(R + "/datos/revision/plaza_laser.json", encoding="utf-8"))["piezas"]
    dentro = max(trozos(CONTORNO.buffer(-.12, join_style=2).difference(CAJA_ESC.buffer(.06)).difference(FRENTE).difference(FRANJA_Q)), key=lambda q: q.area)
    out = []
    for ident, x in d.items():
        clase = x["clase"]
        orig = Polygon(x["st"]).buffer(0)
        g = _redondear(np.array(shapely.geometry.polygon.orient(orig, 1.0).exterior.coords)[:-1], x["radio"])
        g = max(trozos(g.intersection(dentro)), key=lambda q: q.area)
        g = max(trozos(g.buffer(-.30).buffer(.30)), key=lambda q: q.area)          # sin picos donde lo corta la escalera
        g = shapely.geometry.polygon.orient(g.simplify(.015), 1.0)
        base_z = float(np.median([H(*v) for v in np.array(g.segmentize(.5).exterior.coords)]))
        alto, tierra = BORDILLO[clase]
        # desvío frente a lo medido, sin contar lo recortado por la losa y la escalera
        desv = max(shapely.Point(*v).distance(orig.exterior) for v in g.exterior.coords
                   if dentro.exterior.distance(shapely.Point(*v)) > .05)
        out.append({"id": ident, "clase": clase, "g": g, "med": base_z, "alto": alto, "tierra": tierra, "z_tierra": round(base_z + tierra, 3), "desvio": desv,
                    "arbol": list(orig.centroid.coords[0]) if clase == "alta" else None})
    por = {a["id"]: a for a in out}
    for arbol, (cama, s0, s1, t0, t1) in ALTAS.items():
        cx, cy = TRONCO.get(arbol, ((s0 + s1) / 2, (t0 + t1) / 2))
        q = _redondear(np.array(shapely.geometry.polygon.orient(box(s0, t0, s1, t1), 1.0).exterior.coords)[:-1], .05, 3)
        alto, tierra = BORDILLO["alta"]
        med = por[cama]["med"] if cama else H(cx, cy)
        out.append({"id": arbol, "clase": "alta", "g": shapely.geometry.polygon.orient(q, 1.0), "med": med, "alto": alto, "tierra": tierra, "z_tierra": round(med + tierra, 3),
                    "desvio": 0.0, "arbol": [cx, cy]})
    return out


def cota_tierra(a, s, t):
    """Tierra a nivel; solo sube en la franja oeste y en la esquina sureste, donde la losa sube."""
    return max(H(s, t), a["med"]) + a["tierra"]


if __name__ == "__main__":
    lista = arriates()
    j = [{"id": a["id"], "clase": a["clase"], "z_tierra": a["z_tierra"], "arbol": a.get("arbol"),
          "z_puntos": [round(float(cota_tierra(a, *v)), 2) for v in np.array(a["g"].exterior.coords)[:-1]],
          "poligono_st": [[round(float(s), 2), round(float(t), 2)] for s, t in np.array(a["g"].exterior.coords)[:-1]]} for a in lista]
    tmp = AQUI / "arriates.tmp"
    tmp.write_text(json.dumps(j, ensure_ascii=False), encoding="utf-8")
    tmp.replace(AQUI / "arriates.json")
    for a in lista:
        print(f"{a['id']:3s} {a['clase']:9s} {a['g'].area:6.1f} m2  tierra {a['z_tierra']}  desvío {a['desvio']:.2f}")
    print("escalera: largo", round(ELARGO, 2), " cota de arranque", round(acera(*eje_esc(0)), 2), " losa al final", round(H(*eje_esc(ELARGO)), 2))
