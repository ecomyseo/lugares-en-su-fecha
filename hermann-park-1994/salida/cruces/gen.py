"""Cruces estrechos sobre el Brays Bayou que se ven en la aérea del 17/02/1983 (Z8a-10 y Z8b-01).

    python -X utf8 salida/cruces/gen.py

De cada uno consta el eje, el ancho (2 m) y que echa sombra; si es pasarela o tubería no se sabe. Se modela lo mínimo:
tablero estrecho con celosía baja de acero y dos apoyos en el cauce.
"""
import sys
from pathlib import Path

import numpy as np

R = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(R / "blender"))
sys.path.insert(0, str(R / "tools"))
from kit import Pieza  # noqa: E402
from cota import cota  # noqa: E402

SAL = R / "salida/cruces"
pz = Pieza("cruces")
pz.dir = SAL

CRUCES = {
    "cruce_bayou_este": [(498, -1411), (523, -1415), (558, -1431)],
    "cruce_bayou_oeste": [(383, -1523), (370, -1522), (366, -1527), (359, -1548), (352, -1561), (346, -1584), (335, -1585)],
}
ACERO, TABLERO, PILA = "#6f726e", "#9a968c", "#b9b5a8"

for nombre, eje in CRUCES.items():
    m = pz.malla(nombre, colision="ninguna")
    eje = np.asarray(eje, float)
    L = np.r_[0, np.cumsum(np.hypot(*np.diff(eje, axis=0).T))]
    s = np.linspace(0, L[-1], int(L[-1] / 2) + 2)
    p = np.c_[np.interp(s, L, eje[:, 0]), np.interp(s, L, eje[:, 1])]
    t = np.gradient(p, axis=0)
    t /= np.linalg.norm(t, axis=1, keepdims=True)
    n = np.c_[-t[:, 1], t[:, 0]]
    za, zb = float(cota(*p[0])), float(cota(*p[-1]))
    z = za + (zb - za) * s / s[-1] + .05
    centro = np.c_[p, z]
    for i in range(len(s) - 1):                                   # tablero plano de 2 m, con canto
        a, b = np.r_[p[i] + n[i], z[i]], np.r_[p[i + 1] + n[i + 1], z[i + 1]]
        c, d = np.r_[p[i + 1] - n[i + 1], z[i + 1]], np.r_[p[i] - n[i], z[i]]
        m.cuad([[d, c, b, a]], "c_pintura", TABLERO)
        h = np.array([0, 0, .25])
        m.cuad([[a, b, b - h, a - h]], "c_pintura", ACERO)
        m.cuad([[c, d, d - h, c - h]], "c_pintura", ACERO)
        m.cuad([[a - h, b - h, c - h, d - h]], "c_pintura", ACERO)
    for lado in (1, -1):
        bajo = np.c_[p + n * lado, z]
        alto = bajo + [0, 0, 1.0]
        m.barras(alto[:-1], alto[1:], .09, "c_pintura", ACERO)
        m.barras(bajo, alto, .07, "c_pintura", ACERO)
        m.barras(bajo[:-1], alto[1:], .05, "c_pintura", ACERO)
    for f in (1 / 3, 2 / 3):
        x, y = np.interp(f * s[-1], s, p[:, 0]), np.interp(f * s[-1], s, p[:, 1])
        m.barras([x, y, float(cota(x, y)) - 1.5], [x, y, float(np.interp(f * s[-1], s, z)) - .25], .5, "c_pintura", PILA, lados=8)

avisos = pz.guardar(oclusion=False)
(SAL / "ESTADO.txt").write_text("v1\n", encoding="utf-8")
(SAL / "NOTAS.md").write_text("""# Cruces del Brays Bayou

- `cruce_bayou_este` (498..558, -1411..-1431) y `cruce_bayou_oeste` (335..383, -1523..-1585): estructura de 2 m que se ve con su sombra en la aérea del 17/02/1983 y en la de 1995.
- Supuesto: que sea de acero con celosía baja y dos apoyos. No consta si es pasarela o tubería; por eso no se anda por ella.
""", encoding="utf-8")
