"""Comprueba que el parque del juego tiene los árboles de 1980: ni uno más, ni uno menos, cada uno en su sitio y de su especie.

    python tools/probar_arboles_parque.py [instancias.json]      (sin argumento, el de salida/arboles; tarda unos segundos)

Compara lo colocado con datos/arboles_parque1980.json, que sale de leer la foto aérea de 1980 tronco a tronco.
"""
import json
import math
import sys
from pathlib import Path

from matplotlib.path import Path as Contorno

sys.path.insert(0, str(Path(__file__).parent))
import geo
from arboles_parque import ZONA
from suelo_altura import altura, nombre_tipo, tipo

SUELTO = ("hojarasca", "hojarasca_bordillo", "hierba_a", "hierba_b", "hierba_c")
MODELO = {"Platanus": "platano", "Acer": "arce", "Quercus": "roble", "Tilia": "tilo", "Crataegus": "peral", "Ailanthus": "acacia", "arbusto": "arbusto", "Conifera": "abeto"}
LEJOS = {"M1": 6.0}            # la mata de la esquina caía sobre la calzada de hoy y va a la acera
fichero = Path(sys.argv[1]) if len(sys.argv) > 1 else geo.RAIZ / "salida/arboles/instancias.json"
inst = json.loads(fichero.read_text(encoding="utf-8"))["instancias"]
meta = json.loads((geo.RAIZ / "salida/arboles/_trabajo/meta.json").read_text())
quieren = json.loads((geo.RAIZ / "datos/arboles_parque1980.json").read_text(encoding="utf-8"))
zona = Contorno(ZONA)
hay = [(n, p) for n, v in inst.items() if n not in SUELTO for p in v if zona.contains_point(p[:2])]
fallos = []
libres = list(range(len(hay)))
for t in quieren:
    c = [(math.hypot(hay[k][1][0] - t["x"], hay[k][1][1] - t["y"]), k) for k in libres if hay[k][0].startswith(MODELO[t["especie"].split()[0]])]
    d, k = min(c, default=(1e9, -1))
    if d > LEJOS.get(t["id"], 2.6):
        fallos.append(f"falta {t['id']} ({t['especie']}) en ({t['x']}, {t['y']})" + (f": el más cercano está a {d:.1f} m" if c else ""))
        continue
    libres.remove(k)
    n, p = hay[k]
    alto, copa = meta[n]["alto"] * (p[7] if len(p) > 7 else p[4]), 1.8 * meta[n]["radio"] * p[4]
    if abs(alto - t["alto_m"]) > max(1.0, .12 * t["alto_m"]) or not .6 < copa / t["copa_m"] < 1.7:
        fallos.append(f"{t['id']}: mide {alto:.1f} m con copa de {copa:.1f} y tendría que medir {t['alto_m']} con copa de {t['copa_m']}")
    if nombre_tipo(tipo(*p[:2])) in ("calzada", "bordillo", "agua", "edificio"):
        fallos.append(f"{t['id']} está en {nombre_tipo(tipo(*p[:2]))}")
    if abs(p[2] - float(altura(*p[:2]))) > .15:
        fallos.append(f"{t['id']} no apoya en el suelo ({p[2] - float(altura(*p[:2])):+.2f} m)")
fallos += [f"sobra {hay[k][0]} en ({hay[k][1][0]}, {hay[k][1][1]})" for k in libres]
arb = [t for t in quieren if t["especie"] != "arbusto"]
print(f"{fichero.name}: en la foto de 1980, {len(arb)} árboles y {len(quieren) - len(arb)} matas; en el juego, {len(hay)} piezas en esa zona")
for f in fallos[:40]:
    print("  FALLO", f)
print("BIEN" if not fallos else f"{len(fallos)} FALLOS")
sys.exit(bool(fallos))
