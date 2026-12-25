"""Cuenta de la revisión metro cuadrado a metro cuadrado (CLAUDE.md, «Revisión»).

    python -X utf8 tools/cuadros.py                              rehace datos/revision/cuadros.json sin perder lo apuntado
    python -X utf8 tools/cuadros.py laminas planta.png carpeta   láminas: planta del juego junto a la aérea transcrita

La planta se saca antes, entera y a 8 px/m:  python -X utf8 tools/planta.py -145 805 -105 105 planta.png 8

No hay ninguna imagen aérea de 1976-1991 guardada: las de 1981 y 1982 (historicaerials.com) solo se miraron y lo leído está
en datos/observado1981.json y datos/revision/parque_1981.json. La mitad derecha de cada lámina es el dibujo de esa lectura, sobre
el relieve del láser (solo forma, no prueba la época).

Lo apuntado a mano vive en cuadros.json (estado, notas, diferencias, mirado) y no se pisa al relanzar.
"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

R = Path(__file__).parents[1]
sys.path.insert(0, str(R / "tools"))
import geo  # noqa: E402

SAL = R / "datos" / "revision" / "cuadros.json"
S0, S1, T0, T1, PASO_S, PASO_T, E = -145, 805, -105, 105, 50, 42, 8
MANUAL = ("estado", "notas", "diferencias", "mirado")

# Cajas aproximadas (s0, s1, t0, t1) de las fichas de datos/revision/parcelas.
FICHAS = {
    "catedral": (-137, -9, 9, 97), "masonic": (-95, -9, -85, -9), "masonic_1111": (-95, -9, -85, -9),
    "huntington_park": (9, 62, 9, 100), "flood": (62, 139, 9, 100), "pacific_union_club": (62, 139, 9, 100),
    "fairmont": (155, 285, 9, 101), "mark_hopkins": (155, 220, -95, -9), "stanford_court": (220, 285, -95, -9),
    "university_club": (301, 365, 9, 60), "151_joice": (355, 378, -60, -9), "105_miles_0005269": (320, 365, 9, 60),
    "945_sacramento": (60, 160, 75, 105), "720_stockton": (430, 470, -90, -40), "sing_chong": (581, 607, -45, -9),
    "quincy_traseras": (596, 610, -65, -34), "old_st_marys": (587, 630, 14, 65), "old_st_marys_grant": (578, 590, 9, 65),
    "st_marys_square": (608, 650, -100, -9), "600_california": (587, 640, 9, 70), "pz_135": (668, 705, -105, -9),
    "hartford_650": (650, 716, -100, -9), "international_601": (632, 716, 9, 80), "bank_america_555": (717, 805, 9, 105),
    "aceras_california": (-145, 805, -15, 15),
}


def leer(f):
    return json.loads((R / f).read_text(encoding="utf-8"))


def st(x, y):
    s, t = geo.a_calle(x, y)
    return float(s), float(t)


def dentro(c, s, t):
    return c["s0"] <= s < c["s1"] and c["t0"] <= t < c["t1"]


def toca(c, pts):
    s, t = np.array(pts, float).T
    return s.max() > c["s0"] and s.min() < c["s1"] and t.max() > c["t0"] and t.min() < c["t1"]


def aerea():
    """Todo lo leído en las aéreas, en (s, t): {tipo: [(nombre, geometría, extra)]}."""
    o = leer("datos/observado1981.json")
    p = leer("datos/revision/parque_1981.json")
    a = {"arbol": [], "poli": [], "punto": []}
    for i, x, y, r, anos in o["arboles"]:
        a["arbol"].append((i, st(x, y), r, anos))
    for i, _, poli, anos in o["masas"]:
        a["poli"].append((i, [st(*q) for q in poli], (60, 190, 60), "1981-1982"))
    for i, clase, _, poli, anos in o["suelos"]:
        a["poli"].append((i, [st(*q) for q in poli], (230, 200, 130), "1981-1982"))
    for color, poli in o["tejados"]:
        a["poli"].append(("tejado", [st(*q) for q in poli], tuple(color), "1981"))
    for k, _, poli in o["cubiertas_aparcamiento"] and [(n, 0, q) for n, q in o["cubiertas_aparcamiento"]]:
        a["poli"].append(("coches en cubierta", [tuple(q) for q in poli], (120, 160, 255), "1981"))
    for i, _, _, _, poli in o["desaparecidos"]:
        a["poli"].append((i, [st(*q) for q in poli], (255, 120, 120), "1981"))
    for i, _, x, y, r, anos in o["parterres"]:
        a["punto"].append((i, st(x, y), r, anos))
    for k in ("explanada_norte", "cesped_noroeste", "cesped_noreste"):     # ya vienen en calle
        a["poli"].append((k, [tuple(q) for q in p[k]], (230, 200, 130) if "expl" in k else (90, 220, 90), "1981-1982"))
    for i, (s, t) in enumerate(p["arboles_acera_california"]):
        a["punto"].append((f"acera parque {i + 1}", (s, t), 2.4, "1982"))
    for k, v in leer("datos/revision/plaza_1956.json")["piezas"].items():
        a["poli"].append((f"plaza {k}", [tuple(q) for q in v["st"]], (255, 255, 255), "1956 (solo forma)"))
    return a


def arboles_juego():
    """(modelo, s, t, radio) de los árboles plantados; setos, matas y tapices no cuentan."""
    meta = leer("salida/vegetacion/_trabajo/meta.json")
    out = []
    for m, lista in leer("salida/vegetacion/instancias.json")["instancias"].items():
        if m.startswith(("seto", "mata", "tapiz", "hiedra", "jardin", "arriate", "laurel_maceta", "arbusto", "sprite", "hoja")):
            continue
        for q in lista:
            s, t = st(q[0], q[1])
            out.append((m, round(s, 1), round(t, 1), round(meta.get(m, {}).get("radio", 2) * q[4], 1)))
    return out


def cuadricula():
    for i, s in enumerate(range(S0, S1, PASO_S)):
        for j, t in enumerate(range(T0, T1, PASO_T)):
            yield f"C{i:02d}{'ABCDE'[j]}", {"s0": s, "s1": s + PASO_S, "t0": t, "t1": t + PASO_T}


def rehacer():
    viejo = {c["id"]: c for c in json.loads(SAL.read_text(encoding="utf-8"))["cuadros"]} if SAL.exists() else {}
    A, J = aerea(), arboles_juego()
    fotos, difs = [], []
    for z in range(1, 6):
        d = leer(f"datos/revision/z{z}.json")
        fotos += d.get("fotos", [])
        difs += d.get("diferencias", [])
    hecho = {}
    for f in (R / "datos" / "revision").glob("hecho_*.json"):
        d = json.loads(f.read_text(encoding="utf-8"))
        if isinstance(d, dict):
            hecho.update(d)
    out = []
    for i, c in cuadricula():
        arb = [a for a in A["arbol"] if dentro(c, *a[1])]
        polis = [p for p in A["poli"] if toca(c, p[1])]
        puntos = [p for p in A["punto"] if dentro(c, *p[1])]
        juego = [a for a in J if dentro(c, a[1], a[2])]
        faltan, libres = [], list(J)
        for nombre, (s, t), r, anos in arb:
            k = min(range(len(libres)), key=lambda n: (libres[n][1] - s) ** 2 + (libres[n][2] - t) ** 2, default=None)
            if k is not None and np.hypot(libres[k][1] - s, libres[k][2] - t) <= 2.5:
                libres.pop(k)
            else:
                faltan.append({"id": nombre, "s": round(s, 1), "t": round(t, 1), "radio": r, "anos": anos})
        # Los que no salen como copa suelta en la lectura de la aérea (pueden venir de una foto a pie).
        sin_aerea = [list(a) for a in juego if not any(np.hypot(a[1] - p[1][0], a[2] - p[1][1]) <= 2.5 for p in A["arbol"] + A["punto"])]
        cam = []
        for f in fotos:
            k = f.get("camara") or {}
            m = k.get("mira") or {}
            if ("s" in k and dentro(c, k["s"], k.get("t", 0))) or ("s" in m and dentro(c, m["s"], m.get("t", 0))):
                cam.append({"foto": f.get("f"), "ano": f.get("ano"), "fiable": f.get("fiable")})
        dz = []
        for d in difs:
            if isinstance(d.get("s"), (int, float)) and isinstance(d.get("t"), (int, float)) and dentro(c, d["s"], d["t"]):
                dz.append({"id": d.get("id"), "que": str(d.get("que", ""))[:160], "prueba": str(d.get("prueba", ""))[:160],
                           "arreglo_apuntado": str(hecho.get(d.get("id"), ""))[:200]})
        x = [list(map(lambda v: round(float(v), 1), geo.de_calle(s, t))) for s in (c["s0"], c["s1"]) for t in (c["t0"], c["t1"])]
        n = {"id": i, "caja_calle": c, "esquinas_xy": x,
             "parcelas": [k for k, (a, b, d, e) in FICHAS.items() if b > c["s0"] and a < c["s1"] and e > c["t0"] and d < c["t1"]],
             "estado": "pendiente",
             "aerea": {"imagen": f"datos/revision/laminas/{i[:3]}.png" if (R / "datos" / "revision" / "laminas" / f"{i[:3]}.png").exists() else None,
                       "lectura": "datos/observado1981.json y datos/revision/parque_1981.json (aéreas de 1981 y 1982, solo miradas)",
                       "arboles_leidos": len(arb), "superficies_leidas": sorted({p[0] for p in polis if "1956" not in p[3]}),
                       "trazado_1956": sorted(p[0] for p in polis if "1956" in p[3])},
             "fotos": cam, "diferencias_fotos": dz,
             "arboles_juego": len(juego), "arboles_aerea_sin_pareja": faltan, "arboles_juego_sin_copa_en_aerea": sin_aerea,
             "diferencias": [], "notas": "", "mirado": ""}
        if i in viejo:
            n.update({k: viejo[i][k] for k in MANUAL if k in viejo[i]})
        out.append(n)
    cuenta = {e: sum(c["estado"] == e for c in out) for e in ("pendiente", "comparado", "arreglado", "sin prueba")}
    SAL.write_text(json.dumps({"_nota": __doc__.strip(), "cuenta": cuenta, "cuadros": out}, ensure_ascii=False, indent=1), encoding="utf-8")
    print(cuenta, "de", len(out))


def laminas(planta, carpeta):
    carpeta = Path(carpeta)
    carpeta.mkdir(parents=True, exist_ok=True)
    A = aerea()
    juego = Image.open(planta).convert("RGB")
    W, H = juego.size

    def pix(s, t):
        return (s - S0) * E, (T1 - t) * E

    # Relieve del láser como fondo de la mitad derecha.
    z = np.load(R / "datos" / "base" / "tejados.npz")["z10"]       # 10 celdas/m, s -85..765, t 108..-104
    der = Image.new("RGB", (W, H), (30, 30, 30))
    s, t = np.meshgrid(np.arange(-85, 765, .5) + .25, np.arange(105, -104, -.5) - .25)
    suelo = np.asarray(geo.terreno()(*geo.de_calle(s, t)), float)
    cubierta = z[np.round((108 - t) * 10).astype(int), np.round((s + 85) * 10).astype(int)]
    alto = np.clip(np.nan_to_num(cubierta - suelo), 0, 60)
    g = Image.fromarray((35 + alto * 2.6).astype(np.uint8)).resize((850 * E, 209 * E))
    der.paste(g.convert("RGB"), tuple(int(q) for q in pix(-85, 105)))
    d = ImageDraw.Draw(der)
    for nombre, poli, color, _ in A["poli"]:
        p = [pix(*q) for q in poli]
        d.line(p + p[:1], fill=color, width=3)
        d.text(p[0], nombre, fill=color)
    izq = juego.copy()
    for img in (izq, der):
        d = ImageDraw.Draw(img)
        for nombre, (s, t), r, anos in A["arbol"]:
            u, v = pix(s, t)
            d.ellipse([u - r * E, v - r * E, u + r * E, v + r * E], outline=(255, 60, 255), width=2)
            d.text((u - 12, v - 5), nombre, fill=(255, 200, 255))
        for nombre, (s, t), r, anos in A["punto"]:
            u, v = pix(s, t)
            d.ellipse([u - r * E, v - r * E, u + r * E, v + r * E], outline=(255, 160, 0), width=2)
        for s in range(-140, 801, 10):
            d.line([pix(s, T0), pix(s, T1)], fill=(255, 230, 0) if (s - S0) % PASO_S == 0 else (0, 120, 120))
        for t in range(-100, 101, 10):
            d.line([pix(S0, t), pix(S1, t)], fill=(0, 120, 120))
        for t in range(T0, T1 + 1, PASO_T):
            d.line([pix(S0, t), pix(S1, t)], fill=(255, 230, 0), width=2)
    # Una lámina por columna de s: cinco cuadros, juego a la izquierda y aérea leída a la derecha.
    for i, s in enumerate(range(S0, S1, PASO_S)):
        caja = (round((s - S0) * E), 0, round((s - S0 + PASO_S) * E), H)
        lam = Image.new("RGB", (PASO_S * E * 2 + 10, H), (255, 0, 0))
        lam.paste(izq.crop(caja), (0, 0))
        lam.paste(der.crop(caja), (PASO_S * E + 10, 0))
        d = ImageDraw.Draw(lam)
        for j in range(5):
            d.text((4, (4 - j) * PASO_T * E + 4), f"C{i:02d}{'ABCDE'[j]}  s {s}..{s + 50}  juego", fill=(255, 255, 0))
            d.text((PASO_S * E + 14, (4 - j) * PASO_T * E + 4), "aérea 1981-82 (leída)", fill=(255, 255, 0))
        lam.save(carpeta / f"C{i:02d}.png")
    print("láminas en", carpeta)


if __name__ == "__main__":
    if sys.argv[1:2] == ["laminas"]:
        laminas(sys.argv[2], sys.argv[3])
    else:
        rehacer()
