"""La gente: python -X utf8 salida/gente/gen.py [--sin-mallas]   (después de vehiculos/gen.py y mobiliario/gen.py).

Construye las figuras (hacer.py, con los cuerpos ya bajados para San Francisco, solo lectura), los perros y las coloca."""
import json
import math
import random
import sys
from pathlib import Path

sys.dont_write_bytecode = True
import numpy as np

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parents[1]
sys.path[:0] = [str(AQUI), str(AQUI.parent / "vehiculos"), str(RAIZ / "tools")]
from cota import cota  # noqa: E402
import obstaculos as ob  # noqa: E402
import hacer  # noqa: E402

rng = random.Random(1510)
DURO = ("duro", "agua", "tronco", "via")
TODO = DURO + ("calzada",)
# modelos CC BY de Objaverse (perros_blender.py): alto total en metros y giro para que miren hacia +x
PERROS = {"perro_canela": (.70, 180), "perro_negro": (.86, 90), "perro_blanco": (.74, 90)}      # labrador, dóberman y bóxer
DUENOS = {"perro_canela": "h_gris_mira", "perro_negro": "m_turquesa_mira", "perro_blanco": "m_fucsia_pie"}


def perro(nombre, alto, giro, mano):
    """Un perro quieto a la izquierda y delante de su dueño, con la correa del collar a la mano."""
    d = np.load(AQUI / "perros" / f"{nombre}.npz")
    o = np.array([.55, .55, 0.0])
    c, s = math.cos(math.radians(giro)), math.sin(math.radians(giro))
    R = np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.0]])
    V0 = d["V0"] @ R.T
    centro = np.array([*((V0[:, :2].max(0) + V0[:, :2].min(0)) / 2), V0[:, 2].min()])
    k = alto / (V0[:, 2].max() - V0[:, 2].min())
    V0 = (V0 - centro) * k
    delante = V0[V0[:, 0] > V0[:, 0].max() * .35]                       # cuello: el collar va en la nuca
    cuello = o + np.array([V0[:, 0].max() * .5, 0, np.percentile(delante[:, 2], 75) - .04])
    niveles = []
    for lod in range(3):
        V = (d[f"V{lod}"] @ R.T - centro) * k + o
        F, UV, M = d[f"F{lod}"], d[f"UV{lod}"], d[f"M{lod}"]
        P = V[F]
        nf = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
        _, idx = np.unique(np.round(V * 2000).astype(np.int64), axis=0, return_inverse=True)
        idx = idx.ravel()
        Nv = np.zeros((idx.max() + 1, 3))
        np.add.at(Nv, idx[F].ravel(), np.repeat(nf, 3, 0))
        Nv /= np.maximum(np.linalg.norm(Nv, axis=1, keepdims=True), 1e-12)
        N = Nv[idx[F]]
        prims = {}
        for m in np.unique(M):
            q = M == m
            n = 3 * int(q.sum())
            prims[f"gente_{nombre}_{m}"] = (P[q].reshape(-1, 3), N[q].reshape(-1, 3), UV[q].reshape(-1, 2), np.ones((n, 3)), np.arange(n).reshape(-1, 3))
        A = hacer.Acc("h_rockets")
        mano_ = np.array(mano)
        A.tubo([cuello, (cuello + mano_) / 2 - [0, 0, .12], mano_], .007, "#8a1c1c", (4, 3, 3)[lod])
        prims["gente_a0"] = (np.vstack(A.P), np.vstack(A.N), np.vstack(A.UV), np.vstack(A.Col), np.array(A.T))
        hacer.C.escribir_glb(AQUI / f"{nombre}{'' if not lod else f'_lod{lod}'}.glb", nombre, prims)
        niveles.append(len(F))
    return niveles


def materiales_perros():
    f = AQUI / "materiales.json"
    mats = json.loads(f.read_text(encoding="utf-8"))
    mats = {k: v for k, v in mats.items() if not k.startswith("gente_perro")}
    for p in sorted((AQUI / "tex").glob("perro_*.png")):
        mats[f"gente_{p.stem}"] = {"tipo": "opaco", "color": f"tex/{p.name}", "rugosidad": 0.85, "metal": 0, "color_vertice": True}
    f.write_text(json.dumps(mats, indent=1), encoding="utf-8")


def estacion():
    R = json.loads((RAIZ / "salida/tren/recorrido.json").read_text(encoding="utf-8"))["puntos"]
    p0 = np.array(R[0][:2])
    h = np.array(R[2][:2]) - p0
    h /= np.linalg.norm(h)
    der = np.array([h[1], -h[0]])
    return (lambda a, s: p0 + der * a + h * s), math.degrees(math.atan2(der[1], der[0])), R[0][2] - .02


def main():
    if "--sin-mallas" not in sys.argv:
        sys.argv = sys.argv[:1]
        hacer.main()
    mallas = json.loads((AQUI / "mallas.json").read_text(encoding="utf-8"))
    for nombre, (alto, giro) in PERROS.items():
        perro(nombre, alto, giro, mallas[DUENOS[nombre]]["mano_i"])
    materiales_perros()

    capas = ob.construir()
    sitios = ob.Sitios()
    sitios.cargar("salida/vehiculos/huellas.json")
    sitios.cargar("salida/mobiliario/huellas.json")
    puestos = []
    de_pie = [m for m in mallas if m.split("_")[-1] in ("pie", "pie2", "espera", "mira", "habla", "escucha", "foto")]
    sentados_banco = [m for m in mallas if m.endswith(("_banco", "_banco2"))]
    en_suelo = [m for m in mallas if m.endswith("_suelo")]
    usos = {m: 0 for m in mallas}

    def elige(lista, patron=()):
        c = [m for m in lista if not patron or m.endswith(patron)] or lista
        m = min(c, key=lambda k: (usos[k], rng.random()))
        usos[m] += 1
        return m

    def pon(malla, x, y, giro, zona, z=None, radio=.33, busca=2.0, cuales=TODO):
        r = ob.busca(capas, sitios, x, y, lambda u, v: ob.disco(u, v, radio), cuales, radio=busca, paso=.2)
        if r is None:
            print("sin sitio", zona, malla, round(x, 1), round(y, 1), ob.choca(capas, ob.disco(x, y, radio), cuales))
            return False
        u, v, poli = r
        sitios.pon(poli)
        puestos.append(dict(malla=malla, zona=zona, x=round(float(u), 3), y=round(float(v), 3), z=round(float(cota(u, v) if z is None else z), 3),
                            giro=round(giro % 360, 1), escala=round(rng.uniform(.97, 1.03), 3), poli=np.round(poli, 3).tolist()))
        return True

    def hacia(x, y, ox, oy):
        return math.degrees(math.atan2(oy - y, ox - x))

    def corro(zona, cx, cy, n, mira=None, ninos=True):
        """Grupo de n personas: se miran entre sí o miran todas a `mira`."""
        for i in range(n):
            a = 2 * math.pi * i / n + rng.uniform(-.3, .3)
            r = .55 + .12 * n
            x, y = cx + r * math.cos(a), cy + r * math.sin(a)
            lista = de_pie if ninos else [m for m in de_pie if not m.startswith("n_")]
            g = hacia(x, y, *mira) if mira else hacia(x, y, cx, cy)
            pon(elige(lista, () if mira else ("habla", "escucha", "pie", "pie2")), x, y, g + rng.uniform(-12, 12), zona, busca=7)

    # estación del tren: en el andén, mirando a la vía
    f, giro_via, z_anden = estacion()
    for a, s, g in ((-2.3, -8, 0), (-2.4, -7.1, -15), (-2.2, -3.6, 10), (-3.9, -1.0, 40), (-2.5, 1.0, 0), (-2.4, 3.2, -30), (-2.3, 4.1, 150), (-4.0, 6.5, 0), (-2.2, 9.0, 20)):
        x, y = f(a, s)
        pon(elige(de_pie), x, y, giro_via + g, "estacion", z=z_anden, busca=1.0, cuales=("anden", "tronco", "via", "agua"))
    # entrada del zoo y su plaza
    corro("zoo", 38, -610, 4, mira=(48, -622))
    corro("zoo", 30, -603, 3)
    corro("zoo", 4, -636, 3)
    corro("zoo", -6, -650, 2)
    # museo
    corro("museo", 150, -32, 3)
    corro("museo", 165, -36, 2, mira=(150, 10))
    corro("museo", 158, -18, 3)
    # lago
    corro("lago", 92, -505, 3, mira=(0, -450))
    corro("lago", -100, -447, 2, mira=(-30, -450))
    corro("lago", 12, -549, 4, mira=(0, -430))
    # hierba de la colina del teatro, mirando al escenario
    for x, y in ((168, -262), (169.2, -262.6), (182, -255), (195, -268), (196.1, -267.4), (174, -282), (204, -258), (30, -556)):
        pon(elige(en_suelo), x, y, hacia(x, y, 196, -322) if y > -400 else hacia(x, y, 0, -430), "hierba", radio=.6, busca=9)
    # merenderos
    corro("merendero", -255, -636, 3)
    corro("merendero", -198, -468, 2)
    # bancos
    bancos = [p for p in json.loads((RAIZ / "salida/mobiliario/huellas.json").read_text(encoding="utf-8")) if p["tipo"] == "banco"]
    rng.shuffle(bancos)
    for b in bancos[:9]:
        a = math.radians(b["giro"])
        lado = rng.choice((-.45, .45))
        x, y = b["x"] - .05 * math.cos(a) - lado * math.sin(a), b["y"] - .05 * math.sin(a) + lado * math.cos(a)
        m = elige(sentados_banco)
        puestos.append(dict(malla=m, zona="banco", x=round(x, 3), y=round(y, 3), z=round(float(cota(b["x"], b["y"])) + .03, 3), giro=b["giro"], escala=1.0, poli=np.round(ob.disco(x, y, .25), 3).tolist()))
    # con perro, parados
    for (nombre, dueno), (x, y, g) in zip(DUENOS.items(), ((-30, -552, 20), (-112, -430, 80), (26, -150, 265))):
        r = ob.busca(capas, sitios, x, y, lambda u, v: ob.disco(u, v, 1.2), TODO, radio=8, paso=.5)
        if r is None:
            print("sin sitio para", nombre)
            continue
        u, v, poli = r
        sitios.pon(poli)
        for m in (dueno, nombre):
            puestos.append(dict(malla=m, zona="perro", x=round(u, 3), y=round(v, 3), z=round(float(cota(u, v)), 3), giro=g, escala=1.0, poli=np.round(poli, 3).tolist()))

    inst = {}
    for p in puestos:
        inst.setdefault(p["malla"], []).append([p["x"], p["y"], p["z"], p["giro"], p["escala"]])
    info = {m: {"lods": 3, "colision": "ninguna" if m.endswith(("_banco", "_banco2", "_suelo")) else "caja", "sombra": True, "distancia_max": 260,
                "pantallas": [1.0, .12, .045]} for m in inst}
    (AQUI / "instancias.json").write_text(json.dumps({"mallas": info, "instancias": inst}), encoding="utf-8")
    (AQUI / "huellas.json").write_text(json.dumps(puestos), encoding="utf-8")
    print(sum(1 for p in puestos if not p["malla"].startswith("perro")), "personas,", sum(p["malla"].startswith("perro") for p in puestos), "perros,", len(inst), "mallas en uso")


if __name__ == "__main__":
    main()
