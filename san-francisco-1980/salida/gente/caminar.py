"""python -X utf8 caminar.py   los que andan: caminantes/<persona>_lodK.glb + .bin (textura de vértices) y caminantes.json (con las rutas de colocar.py)."""
import json
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
import cuerpo as C  # noqa: E402
import hacer as H  # noqa: E402
from figuras import ANDAN, P  # noqa: E402

AQUI = Path(__file__).parent
SAL = AQUI / "caminantes"
SAL.mkdir(exist_ok=True)
FOTOGRAMAS, ANCHO = 20, 1024


def ciclo(persona):
    av_n, _, ex = P[persona]
    av = H.avatar(av_n)
    anim = f"{'f' if H.es_mujer(av_n) else 'm'}_walk_neutral_0{1 + H.sem(persona) % 2}"
    _, Q, _, _, fps, paso = C.anim(anim)
    n = (len(Q) - 1) * paso
    periodo = n / fps
    p0, p1 = C.Postura(av, anim, 0.0, en_sitio=False).P[av.h("Pelvis")].copy(), C.Postura(av, anim, 1.0, en_sitio=False).P[av.h("Pelvis")].copy()
    d = (p1 - p0)[:2]
    R = C.giro((0, 0, 1), -math.atan2(d[1], d[0]))
    posturas = []
    for k in range(FOTOGRAMAS):
        f = k / FOTOGRAMAS
        post = C.Postura(av, anim, f, en_sitio=False)
        post.P = post.P - [*(p0[:2] + d * f), 0]
        post.P = post.P @ R.T
        post.R = R @ post.R
        posturas.append(post)
    talla = ex.get("talla", 1.0)
    return posturas, periodo, float(np.linalg.norm(d)) * talla / periodo, talla


def hacer(persona):
    posturas, periodo, v, talla = ciclo(persona)
    niveles, suelo = [], None
    for lod in range(3):
        cuadros = []
        for k, post in enumerate(posturas):
            V, N, F, UV, M = H.montar(persona, lod, post, talla, None)
            if k == 0:
                ao = H.sombra_vertices(V, N, F)
            acc = H.accesorios(persona, "anda", post, V, min(lod, 1) if lod < 2 else 2)
            prims, _ = H.prims_de(persona, V, N, F, UV, M, ao, acc, talla)
            cuadros.append(prims)
        if suelo is None:
            suelo = min(float(p[0][:, 2].min()) for c in cuadros for p in c.values())
        for c in cuadros:
            for p in c.values():
                p[0] = p[0] - [0, 0, suelo]
        orden = list(cuadros[0])
        base, prims_info = 0, []
        for r in orden:
            prims_info.append({"material": r, "base": base, "nv": len(cuadros[0][r][0])})
            base += len(cuadros[0][r][0])
        filas = -(-base // ANCHO)
        datos = np.zeros((2, FOTOGRAMAS, filas * ANCHO, 4), np.float16)
        for k, c in enumerate(cuadros):
            pos = np.vstack([c[r][0] for r in orden])
            nor = C.unit(np.vstack([c[r][1] for r in orden]))
            assert len(pos) == base, (persona, lod, k, len(pos), base)
            datos[0, k, :base, :3] = pos[:, [0, 2, 1]] * [1, 1, -1]
            datos[1, k, :base, :3] = nor[:, [0, 2, 1]] * [1, 1, -1]
            datos[:, k, :base, 3] = 1
        nombre = f"{persona}_lod{lod}"
        C.escribir_glb(SAL / f"{nombre}.glb", nombre, cuadros[0])
        (SAL / "_t.bin").write_bytes(datos.tobytes())
        (SAL / "_t.bin").replace(SAL / f"{nombre}.bin")
        niveles.append({"glb": f"caminantes/{nombre}.glb", "vat": f"caminantes/{nombre}.bin", "nv": base, "ancho": ANCHO, "filas": filas,
                        "tri": sum(len(p[4]) for p in cuadros[0].values()), "primitivas": prims_info, "hasta_m": [22, 55, 160][lod]})
    print("ANDA", persona, "%.2f m/s" % v, [n["nv"] for n in niveles], flush=True)
    return {"nombre": persona, "velocidad": round(v, 3), "periodo": round(periodo, 4), "fotogramas": FOTOGRAMAS, "niveles": niveles}


def main():
    f = AQUI / "caminantes.json"
    viejo = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
    if "--rutas" in sys.argv and viejo:
        modelos = viejo["modelos"]
    else:
        modelos = [hacer(p) for p in ANDAN]
    rutas = json.loads((AQUI / "rutas.json").read_text(encoding="utf-8"))
    rng = np.random.default_rng(1981)
    gente, orden = [], []
    for r in rutas:
        q = np.array(r["p"])[:, :2]
        acum = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(q, axis=0).T))])
        for e in r["esperas"]:
            e["x"], e["y"] = (round(float(np.interp(e["m"] + 7 * e["sentido"], acum, q[:, k])), 2) for k in (0, 1))
    for j, r in enumerate(rutas):
        d = np.diff(np.array(r["p"])[:, :2], axis=0)
        largo = float(np.hypot(d[:, 0], d[:, 1]).sum())
        # más gente en Chinatown y ante los hoteles
        densidad = 1 / 22 if r["s1"] > 440 and r["s0"] < 640 else 1 / 40
        n = max(1, int(round(largo * densidad)))
        for k in range(n):
            if not orden:
                orden = list(rng.permutation(len(modelos)))
            gente.append({"modelo": int(orden.pop()), "ruta": j, "s0": round((k + float(rng.uniform(.1, .9))) * largo / n, 2),
                          "sentido": int(rng.choice((-1, 1))), "fase": round(float(rng.random()), 3), "lado": round(float(rng.uniform(-.12, .12)), 2),
                          "escala": round(float(rng.uniform(.97, 1.03)), 3)})
    sal = {"version": 1, "modelos": modelos, "rutas": [{"p": r["p"], "esperas": r["esperas"]} for r in rutas], "caminantes": gente}
    tmp = AQUI / "caminantes.json.tmp"
    tmp.write_text(json.dumps(sal, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    tmp.replace(f)
    print("caminantes:", len(gente), "rutas:", len(rutas))


if __name__ == "__main__":
    main()
