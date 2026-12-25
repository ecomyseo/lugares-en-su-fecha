"""Escribe datos/arcos.json: puentes, arcos y pasos rústicos (pieza «arcos»).

Planta: contornos man_made=bridge/tunnel y vías bridge/tunnel de osm.json, comprobados sobre terreno.tif. Cotas: terreno.tif (metros).
Luz y alto: medidas publicadas (observado1981.md), con las columnas contrastadas con la planta.
"""
import json
import math
import sys

import numpy as np

sys.path.insert(0, "D:/dev/central-park-1981/tools")
import geo

T = geo.Terreno()

# nombre: x, y, rumbo (grados desde el norte, horario) de lo que pasa por encima, largo del tablero, ancho del tablero
# (= longitud de la bóveda), luz, alto del hueco, encima, debajo, cota_arriba (None = terreno en el centro),
# suelo_bajo (None = mínimo medido en las bocas), planta_segura, estado en 1981
A = [
    ("Dalehead", -598.1, -436.8, 44, 30.0, 24.0, 7.3, 3.4, "West Drive y dos aceras", "camino peatonal", None, None, True, "sin restaurar, piedra ennegrecida"),
    ("Driprock", -353.6, -677.7, 27, 34.0, 20.0, 7.3, 3.4, "Center Drive y dos aceras", "camino peatonal", None, None, True, "sin restaurar; ladrillo rojo sucio, sales"),
    ("Greyshot", -706.6, -602.4, 17, 30.0, 19.5, 9.3, 3.1, "West Drive", "camino peatonal", None, None, True, "sin restaurar; balaustrada de arenisca"),
    ("Dipway", -558.5, -799.3, 119, 14.0, 15.7, 4.7, 3.2, "camino peatonal", "camino peatonal", None, None, True, "sin restaurar; barandilla de fundición oxidada"),
    ("PineBank", -629.4, -603.8, 43, 24.7, 4.9, 11.0, 3.4, "camino peatonal", "camino de herradura", 24.2, None, True, "antes de 1984: tablero de hormigón, pintura de la fundición perdida y óxido"),
    ("Playmates", -281.4, -562.7, 43, 20.0, 22.0, 5.4, 3.0, "Center/East Drive (cerca del carrusel)", "camino peatonal", None, None, True, "ladrillo bicolor sucio; barandilla oeste sin reponer (valla provisional)"),
    ("Willowdell", 14.8, -494.7, 29, 33.0, 15.3, 4.5, 3.0, "East Drive", "camino peatonal", None, None, True, "sin restaurar"),
    ("Denesmouth", 33.8, -690.5, 124, 36.3, 11.0, 6.7, 4.2, "65th Street Transverse (calzada de dos sentidos)", "camino peatonal", None, None, True, "arenisca sucia, faroles de bronce incompletos"),
    ("GreenGap", -146.0, -740.0, 0, 32.6, 26.1, 7.6, 4.0, "East Drive, camino de herradura y aceras", "camino peatonal", None, None, True, "mal estado (restaurado en 1988)"),
    ("Inscope", -119.2, -869.7, 155, 20.0, 30.0, 4.1, 3.6, "East Drive y aceras", "camino peatonal", None, None, True, "restaurado en los setenta"),
    ("Gapstow", -193.8, -853.7, 62, 23.0, 6.3, 12.0, 3.3, "camino peatonal", "The Pond (agua)", 12.7, 9.2, True, "en pie, con hiedra"),
    ("Trefoil", 211.3, -5.2, 36, 15.0, 21.0, 4.8, 3.6, "East Drive y aceras", "camino peatonal", None, None, True, "antes de 1983-85; arenisca sucia, barandilla de fundición"),
    ("Glade", 483.5, 213.2, 86, 29.0, 15.4, 9.0, 3.0, "camino peatonal (ancho, antes calzada)", "camino peatonal", None, None, False, "balaustrada norte reparada en 1981"),
    ("Riftstone", -358.0, 157.9, 120, 22.0, 31.0, 9.0, 3.6, "72nd Street / West Drive", "camino de herradura", None, None, True, "esquisto rústico, igual que hoy"),
    ("Balcony", -93.4, 446.9, 49, 27.0, 19.2, 8.2, 3.5, "West Drive y aceras con balcones", "brazo del Lake (agua) y orilla", None, 16.6, True, "sin restaurar; pretil cuadrilobulado"),
    ("Oak", -29.2, 456.8, 147, 19.8, 4.7, 17.0, 1.9, "camino peatonal", "Bank Rock Bay del Lake (agua)", 18.9, 16.6, True, "versión de 1935 (madera y acero), muy deteriorado"),
    ("Greywacke", 487.8, 503.9, 45, 17.0, 16.6, 5.6, 3.4, "East Drive", "camino peatonal", None, None, True, "abandonado hasta 1985"),
    ("Winterdale", 157.8, 807.8, 175, 23.2, 14.5, 9.0, 3.7, "West Drive", "camino peatonal y de herradura", None, None, True, "sin barandillas (retiradas en los años cuarenta)"),
    ("Eaglevale", -163.0, 513.5, 141, 42.2, 13.5, 21.0, 4.1, "West 77th Street", "camino peatonal y camino de herradura (dos arcos)", None, None, True, "gneis, igual que hoy"),
    ("GillRustico", 49.8, 340.9, 20, 12.4, 2.2, 6.0, 1.8, "sendero del Ramble", "arroyo The Gill", None, None, False, "puente rústico de troncos"),
    ("RambleArch", -0.4, 419.8, 32, 9.9, 3.0, 1.5, 4.1, "sendero del Ramble", "paso estrecho entre rocas", 25.2, None, True, "arco de piedra sin labrar, 1,5 m de hueco"),
]

DESFASE = {"Denesmouth": 4.2}  # metros a lo largo de u desde el hueco hasta el centro del tablero
res = []
for (n, x, y, rb, largo, ancho, luz, alto, enc, deb, ztop, zbajo, seg, est) in A:
    r = math.radians(rb)
    u = np.array([math.sin(r), math.cos(r)])        # eje de lo que pasa por encima
    v = np.array([u[1], -u[0]])                      # eje del paso inferior
    d = np.linspace(ancho / 2 + 1.0, ancho / 2 + 5.0, 9)
    bocas = []
    for s in (1, -1):
        p = np.array([x, y]) + s * d[:, None] * v
        bocas.append(float(np.median(T(p[:, 0], p[:, 1]))))
    zc = float(T(x, y)[0])
    za = zbajo if zbajo is not None else round(min(bocas), 2)
    en_terreno = zc - za > alto * 0.6
    if ztop is None:
        ext = np.array([[x, y] + s * (largo / 2) * u for s in (1, -1)])
        zt = zc if en_terreno else float(np.mean(T(ext[:, 0], ext[:, 1])))
        ztop = round(max(zt, za + alto + 0.6), 2)
    res.append({
        "nombre": n, "x": x, "y": y, "rumbo": rb, "u": [round(float(a), 4) for a in u], "v": [round(float(a), 4) for a in v],
        "largo": largo, "ancho": ancho, "luz": luz, "alto": alto, "desfase_tablero": DESFASE.get(n, 0.0),
        "cota_arriba": ztop, "cota_abajo": za, "cota_bocas": [round(b, 2) for b in bocas],
        "terreno_tiene_relleno": bool(en_terreno),
        "encima": enc, "debajo": deb, "estado_1981": est, "planta_segura": seg,
        "hueco": [[round(float(c), 2) for c in np.array([x, y]) + a * (luz / 2) * u + b * (ancho / 2) * v]
                  for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))],
        "tablero": [[round(float(c), 2) for c in np.array([x, y]) + DESFASE.get(n, 0.0) * u + a * (largo / 2) * u + b * (ancho / 2) * v]
                    for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))],
    })

doc = {
    "leeme": "Metros locales (tools/geo.py). rumbo: grados desde el norte en horario del eje de lo que pasa por ENCIMA; u es ese eje y v el del "
             "paso inferior. largo: tablero a lo largo de u; ancho: a lo largo de v (longitud de bóveda); luz: hueco medido a lo largo de u; "
             "alto: flecha libre sobre cota_abajo. cota_arriba: suelo que se pisa encima; la malla del arco trae su propio tablero a esa cota. "
             "Para el suelo: dentro de 'hueco' (prolongado en v hasta las bocas) excavar hasta cota_abajo; dentro de 'tablero' el terreno "
             "no debe asomar por encima de cota_arriba-0.15 ni tapar el hueco (la bóveda y el relleno los pone esta pieza). "
             "terreno_tiene_relleno: terreno.tif ya trae el terraplén a cota de tablero y hay que abrir el paso.",
    "arcos": res,
}
(geo.RAIZ / "datos" / "arcos.json").write_text(json.dumps(doc, ensure_ascii=False, indent=1), encoding="utf-8")
for a in res:
    print(a["nombre"], a["cota_arriba"], a["cota_abajo"], a["cota_bocas"], a["terreno_tiene_relleno"])
