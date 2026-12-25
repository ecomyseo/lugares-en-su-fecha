"""Coloca la gente (lo llama colocar.py): sentada en los bancos, paseando por las sendas, en corros, en las praderas y
corriendo por el carril de recreo de las avenidas (el izquierdo, informe de abril de 1979). El gentío, donde lo dan las fotos:
Conservatory Water (F039, 1982), el Mall, las praderas (F032, F033) y la entrada de la calle 59 (F036)."""
import json
import math

import numpy as np


def colocar(C):
    rng = np.random.default_rng(2410)
    G = json.loads((C.AQUI / "gente.json").read_text(encoding="utf-8"))
    por = {k: [g["nombre"] for g in G if g["postura"] == k] for k in ("pie", "anda", "sentado", "corre")}
    bolsa = {k: [] for k in por}
    puesta = C.Rejilla(3.0)

    def saca(k):                                      # reparte las figuras sin repetir hasta agotarlas
        if not bolsa[k]:
            bolsa[k] = list(rng.permutation(por[k]))
        return str(bolsa[k].pop())

    def escala():
        return float(rng.uniform(0.95, 1.03))

    # ---- sentados
    enteros = [b for b in C.BANCOS if b[2] in ("banco", "banco_viejo", "banco_pintado", "banco_pintado2", "banco_hierro", "banco_mundial")]
    conserva, mall_a, mall_b = C.local(40.77422, -73.96712), C.local(40.76975, -73.97268), C.local(40.77250, -73.97125)

    def en_mall(p):
        v = mall_b - mall_a
        t = np.clip(np.dot(p - mall_a, v) / np.dot(v, v), 0, 1)
        return np.linalg.norm(p - mall_a - v * t) < 25

    peso = np.array([8.0 if np.linalg.norm(b[0] - conserva) < 90 else 5.0 if en_mall(b[0]) else 1.0 for b in enteros])
    n_s = 0
    for i in rng.choice(len(enteros), size=len(enteros), replace=False, p=peso / peso.sum()):
        if n_s >= 80:
            break
        p, giro, malla = enteros[i]
        z = next(k[2] for k in C.INST[malla] if abs(k[0] - p[0]) < 0.002 and abs(k[1] - p[1]) < 0.002)
        c, s = math.cos(giro), math.sin(giro)
        delante = C.alturas(C.huella(p + np.array((c, s)) * 0.55, giro, 0.25, 0.9))
        if np.abs(delante - z).max() > 0.07:
            continue
        huecos = [float(rng.uniform(-0.75, -0.35)), float(rng.uniform(0.35, 0.75))]
        for y in huecos[:1 + (rng.random() < 0.3)]:
            q = p + np.array((c, s)) * -0.03 + np.array((-s, c)) * y
            C.poner(saca("sentado"), q[0], q[1], z, giro + float(rng.uniform(-0.12, 0.12)), 1.0)
            puesta.poner(q, 0.35)
            n_s += 1

    # ---- de pie y andando
    def persona(k, p, giro, suelos, r=0.45, ajenos=True):
        if not C.en_zona(p) or (ajenos and C.ajeno(p)):
            return False
        q = C.huella(p, giro, 0.3, 0.3)
        if not np.isin(C.tipos(q), suelos).all() or not puesta.libre(p, r) or not C.OCUPA.libre(p, 0.3):
            return False
        z = C.alturas(q)
        if z.max() - z.min() > 0.14:
            return False
        puesta.poner(p, r)
        C.poner(saca(k), p[0], p[1], float(z.min()), giro, escala())
        return True

    andar = C.ANDAR
    largas = [(n, L) for n, L in C.SENDAS if len(L) > 1]
    pesos = np.array([np.linalg.norm(np.diff(L, axis=0), axis=1).sum() for _, L in largas])
    pesos *= np.array([4.0 if en_mall(L.mean(axis=0)) or np.linalg.norm(L.mean(axis=0) - conserva) < 150 else 1.0 for _, L in largas])
    n_a = 0
    for _ in range(4000):
        if n_a >= 90:
            break
        L = largas[rng.choice(len(largas), p=pesos / pesos.sum())][1]
        d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(L, axis=0), axis=1))]
        if d[-1] < 6:
            continue
        x = rng.uniform(0, d[-1])
        i = min(np.searchsorted(d, x, "right") - 1, len(L) - 2)
        t = (L[i + 1] - L[i]) / (np.linalg.norm(L[i + 1] - L[i]) + 1e-9)
        p = L[i] + t * (x - d[i]) + np.array((-t[1], t[0])) * rng.uniform(-1.2, 1.2)
        if rng.random() < 0.5:
            t = -t
        giro = math.atan2(t[1], t[0])
        if persona("anda", p, giro, andar, 0.5):
            n_a += 1
            if rng.random() < 0.5:                                       # en pareja
                n_a += persona("anda", p + np.array((-t[1], t[0])) * 0.72, giro, andar, 0.25)

    def corros(centro, radio, cuantos, suelos, ajenos=True):
        hechos = 0
        for _ in range(cuantos * 30):
            if hechos >= cuantos:
                break
            a, r = rng.uniform(0, 6.283), radio * math.sqrt(rng.random())
            c = centro + r * np.array((math.cos(a), math.sin(a)))
            n = int(rng.integers(1, 4))
            g0 = rng.uniform(0, 6.283)
            for k in range(n):
                g = g0 + k * 6.283 / n
                p = c + (0.55 if n > 1 else 0) * np.array((math.cos(g), math.sin(g)))
                hechos += persona("pie", p, g + math.pi if n > 1 else g, suelos, 0.3, ajenos)
        return hechos

    prados = C.BLANDO + [C.T["roca"]]
    n_p = 0
    n_p += corros(C.local(40.77400, -73.96672), 24, 45, andar)          # el gentío delante de la casa de los veleros (F039)
    n_p += corros(conserva, 75, 8, andar)                              # y alrededor del estanque
    n_p += corros(C.local(40.76460, -73.97310), 45, 8, andar)          # Grand Army Plaza
    n_p += corros(C.local(40.77120, -73.97190), 60, 8, andar)          # Mall
    n_p += corros(C.local(40.77153, -73.97508), 110, 18, prados)        # Sheep Meadow, resembrado en 1980
    n_p += corros(C.local(40.78133, -73.96657), 100, 12, prados)        # Great Lawn
    n_p += corros(C.local(40.76920, -73.97781), 45, 6, prados)          # Umpire Rock

    # ---- corredores
    n_c = 0
    for nombre, L in C.CALZADAS_PARQUE:
        if nombre not in ("East Drive", "West Drive"):
            continue
        for s, p, t in C.remuestrear(L, 9.0):
            if rng.random() > 0.16 or n_c >= 26:
                continue
            avance = t if float(np.dot(t, C.suelo.U)) > 0 else -t
            if nombre == "West Drive":
                avance = -avance
            izq = np.array((-avance[1], avance[0]))
            calz = [C.T["calzada"], C.T["adoquin"]]
            d = C.borde(p, izq, calz, 16)
            if d is None or d < 3:
                continue
            q = p + izq * (d - float(rng.uniform(1.0, 2.6)))
            n_c += persona("corre", q, math.atan2(avance[1], avance[0]), [C.T["calzada"]], 3.0)
    C.NOTA["gente"] = {"sentados": n_s, "andando": n_a, "de_pie": n_p, "corriendo": n_c}
