"""Zona y tipo de cada triángulo del suelo (sin dependencias de Blender).

Los triángulos grandes y limpios se quedan con lo que dice el ráster; las astillas pegadas a los contornos toman la zona del
vecino del que no las separa ningún contorno. Así los bordes salen rectos (sin dientes) y, si en la red de contornos queda un
hueco, el fallo no pasa del propio hueco: antes la zona se votaba por regiones enteras y un solo hueco pintaba de asfalto los
taludes de media autopista."""
import heapq

import numpy as np


def clasificar(V, F, muro, z4, t4, zona_de, claro=8):
    """V (n,2), F (m,3), muro: conjunto de aristas (a<b) de contorno, z4 y t4 (m,4): zona y tipo del ráster en el centro y cerca de
    cada esquina. Devuelve (zona, tipo) por triángulo."""
    P = V[F]
    a2 = (P[:, 1, 0] - P[:, 0, 0]) * (P[:, 2, 1] - P[:, 0, 1]) - (P[:, 1, 1] - P[:, 0, 1]) * (P[:, 2, 0] - P[:, 0, 0])
    lados = np.linalg.norm(P - np.roll(P, -1, axis=1), axis=2)
    inradio = np.abs(a2) / np.maximum(lados.sum(1), 1e-9)
    m = len(F)
    iguales = (z4 == z4[:, :1]).sum(1)
    firme = (inradio > 0.45) & (iguales == 4) | (inradio > 0.9) & (iguales >= 3)
    zona = np.where(firme, z4[:, 0], -1).astype(int)
    vecinos = [[] for _ in range(m)]
    de = {}
    for k, (a, b, c) in enumerate(F.tolist()):
        for e in ((a, b), (b, c), (a, c)):
            e = e if e[0] < e[1] else (e[1], e[0])
            o = de.setdefault(e, k)
            if o != k and e not in muro:
                w = float(np.hypot(V[e[0], 0] - V[e[1], 0], V[e[0], 1] - V[e[1], 1]))
                vecinos[k].append((o, w))
                vecinos[o].append((k, w))
    origen = np.arange(m)
    cola = []
    for k in np.flatnonzero(firme):
        for o, w in vecinos[k]:
            if zona[o] < 0:
                heapq.heappush(cola, (-w, int(o), int(k)))
    while cola:                                                   # primero por las aristas más largas
        _, k, d = heapq.heappop(cola)
        if zona[k] >= 0:
            continue
        zona[k], origen[k] = zona[d], origen[d]
        for o, w in vecinos[k]:
            if zona[o] < 0:
                heapq.heappush(cola, (-w, int(o), int(k)))
    suelto = np.flatnonzero(zona < 0)                              # encerrados entre contornos: mayoría de su grupo
    visto = set()
    for k in suelto.tolist():
        if k in visto:
            continue
        grupo, pila = [], [k]
        visto.add(k)
        while pila:
            q = pila.pop()
            grupo.append(q)
            for o, _ in vecinos[q]:
                if zona[o] < 0 and o not in visto:
                    visto.add(o)
                    pila.append(o)
        g = np.array(grupo)
        v = np.zeros(10)
        for j in range(4):
            np.add.at(v, z4[g, j], np.abs(a2[g]) * (2 if j == 0 else 1))
        zona[g] = int(v.argmax())
        t = np.zeros(14)
        for j in range(4):
            np.add.at(t, t4[g, j], np.abs(a2[g]) * (z4[g, j] == v.argmax()) + 1e-9)
        origen[g] = -1 - int(t.argmax())
    votos = np.zeros((m, 14))
    for j in range(4):
        np.add.at(votos, (np.arange(m), t4[:, j]), (z4[:, j] == zona) * (2.0 if j == 0 else 1.0))
    tipo = votos.argmax(1)
    sin = votos.sum(1) == 0                                        # ninguna muestra en su zona: el tipo del triángulo del que la hereda
    for k in np.flatnonzero(sin):
        o = origen[k]
        tipo[k] = -1 - o if o < 0 else tipo[o]
    return zona, tipo


def comprobar(V, F, zona, tipo, z4):
    """Área cuya zona no es la del ráster (en triángulos con inradio de más de medio metro) y total: para no volver a colar un contagio."""
    P = V[F]
    a = np.abs((P[:, 1, 0] - P[:, 0, 0]) * (P[:, 2, 1] - P[:, 0, 1]) - (P[:, 1, 1] - P[:, 0, 1]) * (P[:, 2, 0] - P[:, 0, 0])) / 2
    per = np.linalg.norm(P - np.roll(P, -1, axis=1), axis=2).sum(1)
    malo = (zona != z4[:, 0]) & (2 * a / np.maximum(per, 1e-9) > 0.5)
    return float(a[malo].sum()), float(a[zona != z4[:, 0]].sum()), float(a.sum())
