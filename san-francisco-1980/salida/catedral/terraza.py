"""Las tres cubas redondas con olivo de la terraza de Cathedral House (z1-019, lámina HABS A-6) y la lista de arriates del recinto."""
import json
import math
from pathlib import Path

import numpy as np

from lib_cat import *  # noqa: F403
from recinto import TERRAZA, hojas

CUBAS = ((-28.0, 43.0), (-28.0, 49.5), (-28.0, 56.0))
OLIVO = ("#87917a", "#78836a", "#98a088", "#6a755b", "#a9b09a")
CORTEZA = "#57503f"


def olivo(m, s, t, z, semilla):
    """Olivo de varios pies, de unos 3 m contando desde el suelo."""
    r = np.random.default_rng(semilla)
    puntas = []
    with m.en(0, 1):
        for i in range(4):
            a = i * math.tau / 4 + r.uniform(-.5, .5)
            p0 = P(s + .12 * math.cos(a), t + .12 * math.sin(a), z)
            p1 = P(s + .24 * math.cos(a) + r.uniform(-.08, .08), t + .24 * math.sin(a), z + r.uniform(.5, .7))
            p2 = P(s + .55 * math.cos(a), t + .55 * math.sin(a), z + r.uniform(1.1, 1.4))
            m.barras([p0], [p1], .085, "c_hormigon", CORTEZA, lados=6)
            m.barras([p1], [p2], .055, "c_hormigon", CORTEZA, lados=5)
            puntas.append(p2)
    with m.en(0):
        for p2 in puntas:                                           # ramillas hacia fuera de la copa
            q = p2 + r.normal(0, .35, (7, 3)) + Z3 * .25
            m.barras(np.repeat(p2[None], 7, 0), q, .018, "c_hormigon", CORTEZA)
    # copa: racimos de hoja menuda dentro de un elipsoide de 2,4 x 1,6 m, con huecos entre racimos
    centro = P(s, t, z + 1.55)
    d = r.normal(size=(95, 3))
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    racimos = centro + d * r.uniform(.35, 1.0, (95, 1)) ** .5 * np.array([1.2, 1.2, .8])
    pts = np.repeat(racimos, 7, 0) + r.normal(0, .11, (95 * 7, 3))
    with m.en(0):
        hojas(m, pts, .122, semilla, OLIVO)
    with m.en(1):
        hojas(m, pts[::4], .17, semilla, OLIVO)
    with m.en(2):
        caja_st(m, s - .85, s + .85, t - .85, t + .85, z + 1.0, z + 2.1, "c_lona", OLIVO[1])


def cuba(m, s, t, semilla):
    """Cuba de hormigón claro, 1,2 m de diámetro y 0,8 m de alto, con el fondo redondeado, el canto en bisel y la tierra hundida."""
    z = TERRAZA
    perfil = [(.47, 0), (.47, .035), (.53, .05), (.575, .11), (.6, .24), (.605, .74), (.6, .775), (.585, .8),
              (.535, .8), (.52, .785), (.515, .70)]
    m.torno(P(s, t, z), perfil, "c_prefabricado", "#c3bfb4", n=24)
    r = np.random.default_rng(semilla)
    a = np.arange(16) * math.tau / 16
    poligono_h(m, [(s + .52 * math.cos(x), t + .52 * math.sin(x)) for x in a], z + .71, "c_hormigon", "#3f362b")
    with m.en(0):
        for _ in range(22):                                        # hojas caídas y colillas sobre la tierra
            x, y = r.uniform(-.34, .34, 2)
            claro = "#b9a98a" if r.random() < .25 else "#6b6a48"
            caja_st(m, s + x - .022, s + x + .022, t + y - .008, t + y + .008, z + .71, z + .716, "c_hormigon", claro, sin="b")
        for _ in range(5):                                         # chorretones del riego bajo el canto
            x = r.uniform(0, math.tau)
            largo = r.uniform(.16, .42)
            p0 = P(s + .607 * math.cos(x), t + .607 * math.sin(x), z + .76)
            m.barras([p0], [p0 - Z3 * largo], .012, "c_hormigon", "#99948a")
    olivo(m, s, t, z + .71, semilla + 1)


def arriates():
    """salida/catedral/jardineras.json: los arriates del recinto en (s, t) y en el mundo."""
    L = [("cat-J1", "seto recortado al pie del muro de California", (-38.0, -20.0, 15.0, 16.2), 1.15, "seto"),
         ("cat-J2", "matas tras la verja de Taylor, tramo norte", (-12.9, -12.0, 52.0, 80.0), .85, "matas y hiedra"),
         ("cat-J3", "matas tras la verja de Taylor, tramo sur", (-12.8, -12.0, 36.0, 46.0), .7, "matas y hiedra"),
         ("cat-J4", "talud de hiedra junto a la verja de Sacramento", (-90.0, -56.0, 91.2, 95.6), .35, "hiedra")]
    out = [{"id": i, "nombre": n, "contenido": c, "alto_m": h, "st": {"s0": a, "s1": b, "t0": u, "t1": v},
            "poligono": [[round(x, 2) for x in XY(p, q)] for p, q in ((a, u), (b, u), (b, v), (a, v))],
            "ya_modelado": True} for i, n, (a, b, u, v), h, c in L]
    out += [{"id": f"cat-C{k + 1}", "nombre": "cuba redonda con olivo en la terraza", "contenido": "olivo", "alto_m": .8, "diametro_m": 1.2,
             "st": {"s": s, "t": t}, "poligono": [[round(x, 2) for x in XY(s, t)]], "ya_modelado": True} for k, (s, t) in enumerate(CUBAS)]
    f = Path(__file__).parent / "jardineras.json"
    tmp = f.with_suffix(".tmp")
    tmp.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    tmp.replace(f)


def construir(pz):
    m = pz.malla("catedral_cubas", colision="caja")
    for k, (s, t) in enumerate(CUBAS):
        cuba(m, s, t, 301 + 7 * k)
    with m.en(0, 1):                                  # farola de la terraza, al norte de las cubas (lámina HABS A-6)
        m.torno(P(-33.0, 64.5, TERRAZA), [(.16, 0), (.16, .12), (.07, .2), (.05, 2.75), (.09, 2.8)], "c_hierro", "#2b2c2b", n=8)
        m.torno(P(-33.0, 64.5, TERRAZA + 2.8), [(.12, 0), (.2, .28), (.02, .3)], "c_lona", "#d9d6c8", n=8)
        m.torno(P(-33.0, 64.5, TERRAZA + 3.08), [(.28, 0), (.05, .16)], "c_hierro", "#2b2c2b", n=8)
    arriates()
