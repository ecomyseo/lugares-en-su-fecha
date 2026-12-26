"""python -X utf8 salida/arboles/documentar.py : NOTAS, ESTADO, dudas y fotos de los árboles, con la tabla del inventario."""
import json
import math
from pathlib import Path

AQUI = Path(__file__).parent
R = AQUI.parents[1]
VIEJO = Path("D:/dev/plaza-lafayette/datos")

d = json.loads((R / "datos/arboles_1981.json").read_text(encoding="utf-8"))
A = d["arboles"]
inv = json.loads((VIEJO / "arboles_ciudad.json").read_text(encoding="utf-8"))
med = json.loads((AQUI / "_trabajo/meta81.json").read_text(encoding="utf-8"))
coin = json.loads((AQUI / "_trabajo/coincidencia.json").read_text(encoding="utf-8"))
plaza = [a for a in A if a["plaza"]]
tri = [sum(med[a["nombre"]]["tri"][k] for a in A) for k in range(3)]
tri_p = sum(med[a["nombre"]]["tri"][0] for a in plaza)
mb = sum(f.stat().st_size for f in AQUI.glob("*.glb")) / 1e6

adultas = ("Quercus virginiana", "Platanus", "Magnolia grandiflora")
tabla = ["| Inventario de hoy | x | y | Árbol del juego | Distancia | Qué pasa |", "|---|---|---|---|---|---|"]
for t in sorted(inv, key=lambda t: (-t["y"], t["x"])):
    x, y = t["x"], t["y"]
    if not (-75 < x < 66 and -72 < y < 68):
        continue
    dist, a = min((math.hypot(a["x"] - x, a["y"] - y), a) for a in plaza)
    if any(s in t["botanico"] for s in adultas):
        que = "puesto" if dist < 7 else "sin copa propia en 1981 (ver dudas)"
        if dist < 7 and a["especie"].split()[0] != t["botanico"].split()[0]:
            que = f"el de al lado es {a['especie']}: ver dudas"
    else:
        que = "no va: especie de plantación posterior o arbolillo"
    tabla.append(f"| {t['botanico']} | {x:.1f} | {y:.1f} | {a['nombre']} | {dist:.1f} m | {que} |")

cuenta = {}
for a in A:
    cuenta[a["especie"]] = cuenta.get(a["especie"], 0) + 1
con = sum(not a["supuesto"] for a in A)

notas = f"""# Árboles de Lafayette Square, 1981

{len(A)} árboles, cada uno con su modelo (tronco, raíces, cruz, ramas y copa propios); {len(plaza)} en la plaza.
{", ".join(f"{v} {k}" for k, v in cuenta.items())}. Con prueba: {con}; supuestos: {len(A) - con}.
Triángulos (todos): {tri[0]:,} de cerca, {tri[1]:,} en lod1, {tri[2]:,} en lod2; de cerca en la plaza {tri_p:,}. Los GLB pesan {mb:.0f} MB.

## Cómo se hacen
`arboles81.py`: la copa sale de la nube láser de la versión de Unreal (recogida al porte de 1981), el tronco y las ramas maestras de los troncos
calcados de fotos cuando los hay, y la hoja va repartida a lo largo de cientos de ramillas. El atlas `tex/arboles.png` lleva la hoja de roble
agrisada a oliva y una corteza parda fina (original en `_trabajo/orig_arboles.png`). `arboles80.py` queda como biblioteca (malla, luz, GLB).
Rehacer: `arboles81.py`, `comparar.py fotos`, `comparar.py planta`, `documentar.py`.

## Coincidencia en planta con la aérea de 1978 (referencia/arboles_planta.jpg)
La aérea cae unos 6 m al sur de las huellas de los edificios; se corrige antes de medir. Original de unos 3 m/px: solo vale para masas.

""" + "\n".join(f"- {k}: mancha de 1978 cubierta {v['mancha_1978_cubierta']:.0%}, copa del juego sobre mancha {v['copa_del_juego_sobre_mancha']:.0%}, "
                f"intersección/unión {v['union']:.0%}; con la copa de hoy {v['union_con_copa_de_hoy']:.0%}." for k, v in coin.items()) + f"""

## Comparaciones desde las cámaras (referencia/arboles/)
1968, c33, c45, c47 y so_norte. Las pinta `raster.py` (no es el motor web): valen para forma y sitio; el color final hay que mirarlo en el juego.
La cámara de 1968 está en datos/investigacion/camara_1968.json.

## Robles jóvenes de c33 y c47
Los dos árboles de copa cónica y tronco recto del claro central de las fotos de 2026 (árboles 107 y 108 del láser) caen en claro en 1978 y el
inventario los da como *Quercus texana* (roble de Texas/Nuttall): plantación posterior. No se ponen.

## Inventario municipal de la plaza, árbol a árbol
""" + "\n".join(tabla) + "\n"
(AQUI / "NOTAS.md").write_text(notas, encoding="utf-8")
(AQUI / "ESTADO.txt").write_text("v7\n", encoding="utf-8")

dudas = [
    {"duda": f"{len(A) - con} árboles son supuestos (campo supuesto de datos/arboles_1981.json): manchas de 1978 sin árbol hoy, copas dudosas en 1978, "
             "los de 1968 y los de las manzanas de alrededor.", "haria_falta": "Aérea 1976-1991 de 1 m/px o mejor (HNOC, NHAP/NAPP con cuenta de EarthExplorer) o fotos a pie."},
    {"duda": "Magnolia delante y ramas de arriba a la izquierda de la foto de 1968, junto a Franklin: en 1978 ese sitio se ve claro; no se ponen.",
     "haria_falta": "Foto a pie de 1976-1991 mirando a Franklin."},
    {"duda": "Sicómoros y magnolias del inventario cuya copa se ve clara o pequeña en 1978: se ponen menores que hoy, como supuesto. En blanco y negro la hoja de sicómoro sale pálida."},
    {"duda": "La especie de las manchas de 1978 que hoy no tienen árbol es desconocida: se modelan como roble vivo pequeño."},
    {"duda": "Robles y arbolillos del inventario de hoy (yaupon, perales, acebos, robles de Texas y de Nuttall): no van, salvo que una mancha de 1978 obligue."},
    {"duda": "Mata de aspidistras alrededor del roble grande del sur (foto c45, 2026): ninguna foto de 1976-1991 la enseña; no se ha puesto."},
    {"duda": "Sicómoro del inventario en (41,3; -35,3): el sitio está del todo claro en la aérea de 1978 y la foto c45 no lo enseña ahí; no se pone."},
    {"duda": "Helecho de resurrección en los robles y arbustos bajo los árboles: ningún documento de época; no se han modelado."},
]
(R / "datos/dudas/arboles.json").write_text(json.dumps(dudas, ensure_ascii=False, indent=1), encoding="utf-8")

fotos = [
    {"fichero": "D:/dev/fotos-epoca/plaza-lafayette/aproximado-1960/1968_lafayette_square_jambalaya.jpg", "titulo": "Lafayette Square, anuario Jambalaya", "fecha": "1968",
     "autor": "ver indice.csv", "archivo": "ver indice.csv", "licencia": "consulta privada", "enlace": "D:/dev/fotos-epoca/plaza-lafayette/indice.csv",
     "ensena": "magnolias y roble junto a Franklin (fuera de fechas: forma y porte)"},
    {"fichero": "D:/dev/plaza-lafayette-1981/referencia/aerea_1978.jpg", "titulo": "Aérea USGS de 1978", "fecha": "1978", "autor": "USGS",
     "archivo": "New Orleans City Archives", "licencia": "dominio público", "enlace": "https://www.arcgis.com/home/item.html?id=0b5287836c6a403884ddb2dfbc8e0581", "ensena": "masas de copa"},
] + [{"fichero": f"D:/dev/fotos-epoca/plaza-lafayette/2026/{n}.jpg", "titulo": f"Lafayette Square ({n})", "fecha": "2026", "autor": "Ktkvtsh", "archivo": "Wikimedia Commons",
      "licencia": "CC BY 4.0", "enlace": e, "ensena": q} for n, e, q in (
    ("c33", "https://commons.wikimedia.org/wiki/File:Lafayette_Square,_New_Orleans_07.jpg", "sicómoro: forma y corteza"),
    ("c45", "https://commons.wikimedia.org/wiki/File:Lafayette_Square,_New_Orleans_01.jpg", "robles vivos del sur: brazos y copa"),
    ("c47", "https://commons.wikimedia.org/wiki/File:Lafayette_Square,_New_Orleans_03.jpg", "sicómoro y roble joven"))] + [
    {"fichero": "", "titulo": "Sin descargar: TCLF Lafayette Square", "fecha": "2011", "autor": "TCLF", "archivo": "TCLF", "licencia": "con derechos",
     "enlace": "https://www.tclf.org/landscapes/lafayette-square", "ensena": "especies de la plaza: roble vivo, magnolia, yaupon, sicómoro"},
    {"fichero": "", "titulo": "Sin abrir: Parks and Parkways, Lafayette Square 1981-1985 (archivo en papel)", "fecha": "1981-1985", "autor": "NOPL", "archivo": "New Orleans Public Library",
     "licencia": "", "enlace": "https://archivesnolalibrary.as.atlas-sys.com/repositories/2/archival_objects/78971", "ensena": "actas de la comisión de parques; la colección digital responde con un control de Cloudflare y no se ha rodeado"},
]
(R / "datos/investigacion/fotos_arboles.json").write_text(json.dumps(fotos, ensure_ascii=False, indent=1), encoding="utf-8")
print(len(A), len(plaza), cuenta, con, tri, tri_p, round(mb), json.dumps(coin, ensure_ascii=False))
