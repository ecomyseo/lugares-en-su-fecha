"""Pone en datos/arboles1980.json los árboles que tenía el parque John Paul Jones en 1980.

    python tools/arboles_parque.py

La lista (datos/arboles_parque1980.json) sale de mirar uno a uno los troncos en la foto aérea de 1980: 93 árboles y 3 matas dentro
del parque (contando los dos perennes de la punta norte) y 8 árboles al otro lado de la rampa. El censo municipal de árboles solo se usa para saber la especie de los que ya
existían entonces. En la zona, los árboles anteriores quedan marcados «retirado» (no se borran: colocar.py sigue gastando con ellos
los mismos números al azar y así no se mueve ningún otro árbol del juego) y los de 1980 van al final, marcados «fijo».
"""
import json
import sys
from pathlib import Path

from matplotlib.path import Path as Contorno

sys.path.insert(0, str(Path(__file__).parent))
import geo

DATOS = geo.RAIZ / "datos"
# parque con sus aceras, hasta el viaducto, y el césped entre la rampa y la carretera de acceso
ZONA = [(-31, 121), (-20, 121), (-12, 104), (0, 96), (30, 77), (60, 58), (90, 39), (118, 21), (128, 10), (126, 0), (120, -30), (60, -54), (13, -72),
        (-20, -82), (-60, -88), (-100, -92), (-112, -70), (-134, -46), (-116, -6), (-104, 13), (-88, 28), (-84, 42), (-76, 52), (-66, 62), (-48, 88),
        (-34, 111)]


def poner(arboles):
    """Lista de árboles con la zona del parque como en 1980. Se puede repetir sin que cambie nada."""
    zona = Contorno(ZONA)
    salen = [dict(t) for t in arboles if not t.get("fijo")]
    for t in salen:
        t.pop("retirado", None)
        if zona.contains_point((t["x"], t["y"])):
            t["retirado"] = True
    entran = []
    for t in json.loads((DATOS / "arboles_parque1980.json").read_text(encoding="utf-8")):
        entran.append({"x": t["x"], "y": t["y"], "especie": t["especie"], "dbh_cm": round(max(4.0, (t["copa_m"] - 2.2) / .15), 1), "alto_m": t["alto_m"],
                       "copa_m": t["copa_m"], "tipo": "parque", "seguro": t["especie_probada"], "fijo": True, "id": t["id"]})
    return salen + entran


def main():
    f = DATOS / "arboles1980.json"
    antes = json.loads(f.read_text(encoding="utf-8"))
    ahora = poner(antes)
    f.write_text("[\n" + ",\n".join(json.dumps(t, ensure_ascii=False) for t in ahora) + "\n]\n", encoding="utf-8")
    fuera = [t for t in ahora if t.get("retirado")]
    print(f"{len(antes)} fichas antes, {len(ahora)} ahora: {len(fuera)} retiradas ({sum(t['tipo'] == 'calle' for t in fuera)} de calle), "
          f"{sum(bool(t.get('fijo')) for t in ahora)} de 1980")


if __name__ == "__main__":
    main()
