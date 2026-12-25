"""Volúmenes provisionales de los edificios que aún no están hechos: huella oficial, cubierta del láser y fachada sobria según año y plantas.

    python -X utf8 tools/provisional.py

Escribe salida/provisional/ con el mismo constructor que la pieza «fondo». Un tramo deja de salir aquí en cuanto su pieza tiene
primera versión (ESTADO.txt, o al menos tres mallas); cuando estén todos, la carpeta queda vacía. También dice qué huellas oficiales no lleva nadie.
"""
import json
import shutil
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
FONDO, AQUI = RAIZ / "salida/fondo", RAIZ / "salida/provisional"
sys.path.insert(0, str(FONDO))
import numpy as np

import cercanos
from cercanos import geo, Polygon, STRtree, Point

L = json.loads((RAIZ / "datos/objetos.json").read_text(encoding="utf-8"))
L = L if isinstance(L, list) else L.get("objetos", L)
L = L if isinstance(L, list) else list(L.values())


def hecha(pieza):
    d = RAIZ / "salida" / pieza
    if not (d / "instancias.json").exists():
        return False
    return (d / "ESTADO.txt").exists() or len(json.loads((d / "instancias.json").read_text(encoding="utf-8"))["mallas"]) >= 3


def olvidados(huellas):
    """Huellas oficiales junto a la calle que no lleva ningún objeto (los posteriores a 1980 salen con su año en catastro.json)."""
    mios = [Polygon(o["poligono"]).buffer(0) for o in L if o.get("poligono") and o.get("tipo") not in ("terreno", "suelo", "aparcamiento", "terraza")]
    arbol, fuera = STRtree(mios), []
    for q in huellas:
        if q.area < 30:
            continue
        x, y = q.centroid.coords[0]
        s, t = (float(np.ravel(v)[0]) for v in geo.a_calle(np.array([x]), np.array([y])))
        if -180 < s < 800 and abs(t) < 110:
            c = sum(mios[i].intersection(q).area for i in arbol.query(q)) / q.area
            if c < .4:
                fuera.append((round(s), round(t), round(q.area), round(c, 2)))
    return sorted(fuera)


def main():
    AQUI.mkdir(exist_ok=True)
    huellas = []
    for _, g in geo.capa("edificios"):
        for a in geo.anillos(g):
            q = Polygon(a[0]).buffer(0)
            if q.area > 8:
                huellas.append(q)
    arbol = STRtree(huellas)

    def libre(xy):
        return len(arbol.query(Point(xy), predicate="intersects")) == 0

    mallas, instancias, fallos, cuenta = {}, {}, [], {}
    for o in L:
        p = o.get("pieza")
        if o.get("tipo") != "edificio" or o.get("en_1980") != "si" or not o.get("poligono") or p == "fondo" or hecha(p):
            continue
        n = f"prov_{o['id']}"
        try:
            e = cercanos.Edificio(o, libre)
            niveles = [e.malla(i) for i in range(3)]
        except Exception as x:                             # se dice, no se tapa
            fallos.append((o["id"], o["nombre"][:50], repr(x)[:120]))
            continue
        for i, m in enumerate(niveles):
            m.glb(AQUI / (f"{n}.glb" if i == 0 else f"{n}_lod{i}.glb"))
        mallas[n] = {"lods": 3, "colision": "ninguna", "sombra": True, "distancia_max": 0, "pantallas": [1.0, .25, .08]}
        instancias[n] = [[0, 0, 0, 0, 1]]
        cuenta.setdefault(p, []).append(o["id"])
    buenas = {f"{n}{s}.glb" for n in mallas for s in ("", "_lod1", "_lod2")}
    for f in AQUI.glob("prov_*.glb"):
        if f.name not in buenas:
            f.unlink()
    (AQUI / "tex").mkdir(exist_ok=True)
    for f in (FONDO / "tex").iterdir():
        if f.is_file():
            shutil.copy2(f, AQUI / "tex" / f.name)
    shutil.copy2(FONDO / "materiales.json", AQUI / "materiales.json")
    (AQUI / "instancias.json").write_text(json.dumps({"mallas": mallas, "instancias": instancias}, indent=0), encoding="utf-8")
    print("provisionales:", {k: len(v) for k, v in cuenta.items()} or "ninguno")
    for f in fallos:
        print("SIN HACER", *f)
    print("huellas que no lleva nadie (s, t, m2, cubierto):", olvidados(huellas))


if __name__ == "__main__":
    main()
