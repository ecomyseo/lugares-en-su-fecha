"""Recorridos de los coches que circulan además de los cuatro de `datos/trafico.json`.

    python -X utf8 tools/trafico_coches.py    ->  datos/trafico_coches.json

Circulación por la derecha. Grant y Kearny son de sentido único hacia el norte (datos/base/ejes.geojson, «oneway»: F).
Los puntos van en ejes del juego, con la cota de la calzada (tools/cota.py).
"""
import json
import math

import cota
import geo

# carriles: t en California, s en las transversales
ESTE, OESTE = -4.7, 4.7
POWELL_N, POWELL_S = 294.9, 291.7
STOCKTON_N, STOCKTON_S = 443.0, 438.2
GRANT, KEARNY = 581.6, 717.6
CRUCES = [146.5, 293.3, 440.6, 581.5, 717.0]
LEJOS = 104.0                      # hasta dónde llega el suelo por las transversales
OCC, ORI = -42.0, 758.0            # extremos de California


def trazar(esquinas, radio):
    """Poligonal en (s, t) con las esquinas redondeadas, muestreada cada 2 m (cada 0,8 m en las curvas)."""
    out = [esquinas[0]]

    def recta(a, b):
        n = max(1, int(math.dist(a, b) / 2.0))
        out.extend((a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n) for i in range(1, n + 1))

    antes = esquinas[0]
    for i in range(1, len(esquinas) - 1):
        p, q = esquinas[i], esquinas[i + 1]
        u = ((p[0] - antes[0]), (p[1] - antes[1]))
        v = ((q[0] - p[0]), (q[1] - p[1]))
        u = (u[0] / math.hypot(*u), u[1] / math.hypot(*u))
        v = (v[0] / math.hypot(*v), v[1] / math.hypot(*v))
        a = (p[0] - u[0] * radio, p[1] - u[1] * radio)
        b = (p[0] + v[0] * radio, p[1] + v[1] * radio)
        recta(out[-1], a)
        for k in range(1, 13):
            f = k / 12
            out.append(((1 - f) ** 2 * a[0] + 2 * f * (1 - f) * p[0] + f * f * b[0],
                        (1 - f) ** 2 * a[1] + 2 * f * (1 - f) * p[1] + f * f * b[1]))
        antes = p
    recta(out[-1], esquinas[-1])
    return out


RUTAS = [
    # malla, velocidad (m/s), dónde arranca (m), esquinas (s, t)
    ("movil_taxi", 8.5, 60, [(POWELL_S, LEJOS), (POWELL_S, -LEJOS)]),
    ("movil_furgon", 8.0, 455, [(OCC, ESTE), (GRANT, ESTE), (GRANT, LEJOS)]),
    ("movil_camioneta", 7.5, 330, [(ORI, OESTE), (POWELL_N, OESTE), (POWELL_N, LEJOS)]),
    ("movil_cupe_azul", 7.0, 55, [(GRANT, -LEJOS), (GRANT, ESTE), (ORI, ESTE)]),
    ("movil_ranchera", 8.0, 30, [(KEARNY, -LEJOS), (KEARNY, LEJOS)]),
    ("movil_datsun", 7.5, 75, [(KEARNY, -LEJOS), (KEARNY, OESTE), (OCC, OESTE)]),
    ("movil_escarabajo", 8.0, 40, [(STOCKTON_S, LEJOS), (STOCKTON_S, OESTE), (OCC, OESTE)]),
    ("movil_taxi", 8.5, 70, [(STOCKTON_N, -LEJOS), (STOCKTON_N, LEJOS)]),
]


def puntos(esquinas):
    out = []
    for s, t in trazar(esquinas, 6.5):
        x, y = geo.de_calle(s, t)
        out.append([round(float(x), 2), round(float(y), 2), round(float(cota.cota(float(x), float(y))), 3)])
    return out


def powell_por_la_derecha():
    """Los tranvías de Powell de datos/trafico.json, cada uno en su vía (hasta la versión 2 de vehículos iban cambiados);
    fabrica.mjs se queda con estos por llevar la misma malla."""
    origen, u, _, _ = geo.eje_california()
    out = []
    for tr in json.loads((geo.RAIZ / "datos" / "trafico.json").read_text(encoding="utf-8"))["tranvias"]:
        if not tr["linea"].startswith("Powell"):
            continue
        s = float(geo.a_calle(*tr["p"][0][:2])[0])
        bien = POWELL_N - 0.1 if tr["sentido"] == "norte" else POWELL_S
        p = []
        for x, y, _z in tr["p"]:
            x, y = x + (bien - s) * float(u[0]), y + (bien - s) * float(u[1])
            p.append([round(x, 2), round(y, 2), round(float(cota.cota(x, y)), 3)])
        out.append({**tr, "p": p})
    return out


def main():
    origen, u, _, _ = geo.eje_california()
    cruces = []
    for s in CRUCES:
        x, y = geo.de_calle(s, 0.0)
        cruces.append({"s": s, "x": round(float(x), 2), "y": round(float(y), 2), "z": round(float(cota.cota(float(x), float(y))), 2)})
    d = {"version": 1,
         "marco": {"origen": [float(v) for v in origen], "u": [float(v) for v in u]},
         "cruces": cruces,
         # el coche 49 parado está fundido en coordenadas del mundo sobre la vía por la que ahora circulan: no se pone
         "quitar": ["vehiculos/tranvia_49_parado"],
         "tranvias": powell_por_la_derecha(),
         "coches": [{"malla": m, "vel_max": v, "s_inicio": s0, "p": puntos(e)} for m, v, s0, e in RUTAS]}
    (geo.RAIZ / "datos" / "trafico_coches.json").write_text(json.dumps(d, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    for r in d["coches"]:
        print(r["malla"], len(r["p"]), r["p"][0], r["p"][-1])


if __name__ == "__main__":
    main()
