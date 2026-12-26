"""Todo lo construido alrededor del lago McGovern (finales de 1994), la orilla de tierra del estanque largo y el obelisco de los pioneros.

    python -X utf8 salida/lago/gen.py [malla ...]        sin nombres, todo (orilla.json se rehace siempre)

La lámina de agua y el terreno NO son de esta pieza. El paramento del lado del agua cae exactamente sobre el contorno de datos/lago_1995.json, punto a punto.
"""
import json
import math
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import gaussian_filter1d

R = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(R / "blender"))
sys.path.insert(0, str(R / "tools"))
from kit import *  # noqa: E402,F403
from cota import cota  # noqa: E402

AQUI = R / "salida" / "lago"
(AQUI / "tex").mkdir(parents=True, exist_ok=True)
AGUAS = json.loads((R / "datos/suelo/aguas.json").read_text(encoding="utf-8"))
NIVEL = AGUAS["lago"]["nivel"]
ELE = json.loads((R / "datos/lago_1995.json").read_text(encoding="utf-8"))["elementos"]
INV = {e["id"]: e for e in json.loads((R / "datos/investigacion/lago.json").read_text(encoding="utf-8"))}
V = np.array([0, 0, 1.0])
azar = np.random.default_rng(11)


def local(pts):
    return np.array([geo.a_local(*p) for p in pts])


def antihorario(p):
    """Con la tierra a la derecha del sentido de la marcha."""
    return p if geo.area(p) > 0 else p[::-1]


LAGO = antihorario(local(ELE["lago_mcgovern"]["puntos"]))
LARGO_ = antihorario(local(ELE["estanque_largo"]["puntos"]))
MURO = local(INV["muro_orilla_lago"]["linea"])
PASEO = local(INV["paseo_muelle_este"]["linea"])
MUELLE = local(INV["muelle_pesca_oeste"]["poligono"])
TERRAZA = local(INV["terraza_norte_lago"]["linea"])


def normales(P, sigma=0.0):
    """Normal hacia tierra en cada punto de un contorno cerrado antihorario."""
    d = np.roll(P, -1, 0) - np.roll(P, 1, 0)
    n = np.column_stack([d[:, 1], -d[:, 0]])
    n /= np.linalg.norm(n, axis=1, keepdims=True)
    if sigma:
        n = gaussian_filter1d(n, sigma, axis=0, mode="wrap")
        n /= np.linalg.norm(n, axis=1, keepdims=True)
    return n


def dist_linea(p, L):
    a, b = L[:-1], L[1:]
    t = np.clip(((p - a) * (b - a)).sum(1) / np.maximum(((b - a) ** 2).sum(1), 1e-9), 0, 1)
    return float(np.linalg.norm(p - a - (b - a) * t[:, None], axis=1).min())


def coronacion(P, nivel, lo, hi):
    """Cota de la coronación del bordillo en cada punto del contorno: la del suelo de al lado, alisada."""
    q = P + normales(P, 2) * 1.5
    z = gaussian_filter1d(cota(q[:, 0], q[:, 1]), 4, mode="wrap")
    return np.clip(z + .08, nivel + lo, nivel + hi)


N_ = len(LAGO)
NOR = normales(LAGO)
NS = normales(LAGO, 2.0)
ZC = coronacion(LAGO, NIVEL, .45, .95)
# el terreno se rehace siguiendo orilla.json: si la cota volviera a salir del terreno, subiría unos 4 cm en cada vuelta.
# Por eso manda la ya publicada (borrar orilla.json para recalcularla desde cero).
if (AQUI / "orilla.json").exists():
    _ant = np.array(json.loads((AQUI / "orilla.json").read_text(encoding="utf-8"))["contorno_lago"])
    _d = np.linalg.norm(LAGO[:, None] - _ant[None, :, :2], axis=2)
    ZC = np.where(_d.min(1) < 3.0, _ant[_d.argmin(1), 2], ZC)
# borde sur: muelles rectangulares. Ahí las normales son las de inglete, para que las esquinas salgan vivas
SUR = (LAGO[:, 1] < -535) & (LAGO[:, 0] > -25) & (LAGO[:, 0] < 36.5)
_e = np.roll(LAGO, -1, 0) - LAGO
_b = np.column_stack([_e[:, 1], -_e[:, 0]]) / np.linalg.norm(_e, axis=1, keepdims=True)
_a = np.roll(_b, 1, 0)
_co = (_a * _b).sum(1)
INGLETE = (_a + _b) / np.maximum(1 + _co, .3)[:, None]
ESQUINA = SUR & (_co < .7)
NM = np.where(SUR[:, None], INGLETE, NS)
FORMAL = np.array([(p[1] < -520 and -46 < p[0] < 70) or dist_linea(p, PASEO) < 4.5 or dist_linea(p, np.vstack([MUELLE, MUELLE[:1]])) < 3.5 or dist_linea(p, MURO) < 3.5 for p in LAGO])


def tramos(mascara):
    """Tramos seguidos (índices) donde la máscara es cierta, en un contorno cerrado."""
    n = len(mascara)
    ini = int(np.nonzero(~mascara)[0][0])
    out, a = [], []
    for k in range(n + 1):
        i = (ini + k) % n
        if mascara[i] and k < n:
            a.append(i)
        elif a:
            if len(a) > 1:
                out.append(a)
            a = []
    return out


# ------------------------------------------------------------------ materiales
def placa():
    at = Image.new("RGB", (900, 1100), (88, 82, 62))
    d = ImageDraw.Draw(at)
    oro = (206, 178, 120)
    d.rectangle([8, 8, 891, 1091], outline=(176, 144, 82), width=18)
    d.rectangle([40, 40, 859, 1059], outline=(150, 122, 72), width=6)

    def letra(t):
        return ImageFont.truetype("C:/Windows/Fonts/times.ttf", t)
    for y, t, tam in ((150, "PIONEER MEMORIAL", 78), (270, "IN HONOR OF THE", 42), (355, "PIONEER MEN AND WOMEN", 58), (440, "OF HOUSTON", 58), (560, "ERECTED BY THE", 34), (620, "SAN JACINTO CENTENNIAL ASSOCIATION", 37),
                      (750, "DEDICATED AUGUST 30, 1936", 45), (840, "THE ONE HUNDREDTH ANNIVERSARY OF THE", 33), (895, "FOUNDING OF THE CITY OF HOUSTON", 33)):
        while d.textlength(t, font=letra(tam)) > 780:
            tam -= 1
        d.text((452, y + 3), t, font=letra(tam), fill=(40, 36, 28), anchor="mm")
        d.text((450, y), t, font=letra(tam), fill=oro, anchor="mm")
    for x, y in ((95, 95), (805, 95), (95, 1005), (805, 1005)):
        d.polygon([(x + (26 if k % 2 == 0 else 11) * math.sin(k * math.pi / 5), y - (26 if k % 2 == 0 else 11) * math.cos(k * math.pi / 5)) for k in range(10)], fill=(178, 146, 84))
    at.save(AQUI / "tex" / "placa.png")


placa()
pz = Pieza("lago")
pz.material("lago_placa", tipo="opaco", color="tex/placa.png", color_vertice=False, lado_m=1.0, media=[1, 1, 1], rugosidad=.4, metal=.5)

HORM, JUNTA, BARANDA = "#b4afa3", "#5d594f", "#d6d7d2"


def franja(m, P, z, perfil, slot, color, cerrado=False, suave=35):
    """Perfil (hacia tierra, altura sobre la coronación) a lo largo de una orilla."""
    m.barrido(np.column_stack([P, z]), V, perfil, slot, color, cerrado=cerrado, tapas=False, suave=suave)


# de fuera (tierra) a dentro (agua): faldón, albardilla con bocel y gotero
ALBARDILLA_L = [(.44, -.42), (.42, -.015), (.405, 0), (-.02, 0), (-.045, -.012), (-.05, -.03), (-.05, -.115), (-.035, -.13), (0, -.135)]


def paramento(m, P, z, nivel, cerrado):
    """Cara del muro justo sobre el contorno, desde 1,3 m bajo el agua hasta la albardilla, con la marca de la línea de agua."""
    n = len(P)
    seg = range(n if cerrado else n - 1)
    nr = normales(P) if cerrado else None
    for a_, b_, col, fuera in ((-1.3, -.06, "#4b4a3a", 0.0), (-.06, .09, "#77735f", 0.0)):
        Q = [[[*P[(i + 1) % n], nivel + a_], [*P[i], nivel + a_], [*P[i], nivel + b_], [*P[(i + 1) % n], nivel + b_]] for i in seg]
        m.cuad(Q, "c_hormigon", col)
    Q = [[[*P[(i + 1) % n], nivel + .09], [*P[i], nivel + .09], [*P[i], z[i] - .13], [*P[(i + 1) % n], z[(i + 1) % n] - .13]] for i in seg]
    m.cuad(Q, "c_hormigon", "#a29d90")


def juntas(m, P, z, nr, idx):
    """Junta de dilatación de la albardilla en cada punto (cada 2,5 m)."""
    with m.en(0):
        for i in idx:
            n = nr[i]
            t = np.array([-n[1], n[0]])
            f = Marco((*P[i], z[i]), t)                    # a: a lo largo; c: f.n
            s = 1 if f.n[:2] @ n > 0 else -1
            m.cuad([f.p([-.006, .006, .006, -.006], .0015, sorted([-.045 * s, .40 * s], reverse=True)[0:1] * 2 + sorted([-.045 * s, .40 * s], reverse=True)[1:] * 2)], "c_hormigon", JUNTA)
            m.caja(f, -.006, .006, -.115, -.015, *sorted((-.0515 * s, -.049 * s)), "c_hormigon", JUNTA, sin=())


def orilla_lago():
    m_por = {}
    paso = 36                                             # ~90 m por malla
    cortes = [c + 1 if ESQUINA[c] else c for c in range(0, N_, paso)] + [N_]
    for k, (ini, fin) in enumerate(zip(cortes[:-1], cortes[1:])):
        idx = [j % N_ for j in range(ini, fin + 1)]
        m = pz.malla(f"orilla_{k:02d}")
        P, z = LAGO[idx], ZC[idx]
        with m.en(0, 1):
            franja(m, P, z, ALBARDILLA_L, "c_hormigon", HORM)
        with m.en(2):
            franja(m, P, z, [(.42, -.3), (.42, 0), (-.05, 0), (-.05, -.13)], "c_hormigon", HORM)
        paramento(m, P, z, NIVEL, False)
        juntas(m, LAGO, ZC, NOR, idx[:-1])
        for j, i in enumerate(idx[:-1]):                  # manchas y desconchones: variación paño a paño
            if azar.random() < .35:
                a, b = LAGO[i], LAGO[(i + 1) % N_]
                t0, t1 = azar.uniform(.1, .4), azar.uniform(.5, .95)
                d = -NOR[i] * .002
                with m.en(0):
                    p0, p1 = a + (b - a) * t0 + d, a + (b - a) * t1 + d
                    alto = azar.uniform(.08, .22)
                    m.cuad([[[*p1, NIVEL + .09], [*p0, NIVEL + .09], [*p0, NIVEL + .09 + alto * .6], [*p1, NIVEL + .09 + alto]]], "c_hormigon", "#8b8775")
        m_por[k] = m
    return m_por


def marco_orilla(i, z):
    """Marco en un punto de la orilla: a = a lo largo, c = hacia el agua."""
    n = NOR[i % N_]
    f = Marco((*LAGO[i % N_], z), (n[1], -n[0]))
    if f.n[:2] @ n > 0:
        f = Marco(f.o, -f.u)
    return f


def muro_formal():
    """Pilastras, paños con cerco, desagües, barandilla y antepechos macizos de los tramos sur, este y muelle oeste.

    Cada tramo se parte por las esquinas de los muelles: ninguna pieza las cruza.
    """
    for k, idx in enumerate(tramos(FORMAL)):
        P, z, n = LAGO[idx], ZC[idx], NM[idx]
        m = pz.malla(f"muro_{k:02d}")
        s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
        cortes = [0] + [j for j in range(1, len(idx) - 1) if ESQUINA[idx[j]]] + [len(idx) - 1]
        lados = list(zip(cortes[:-1], cortes[1:]))

        def en(t, fuera=0.0, alto=0.0):
            t = np.clip(t, 0, s[-1])
            return np.array([np.interp(t, s, P[:, 0] + n[:, 0] * fuera), np.interp(t, s, P[:, 1] + n[:, 1] * fuera), np.interp(t, s, z) + alto])

        F = .2
        macizo_n = 0
        for i0, i1 in lados:
            a_, b_ = s[i0], s[i1]
            p0, p1 = P[i0], P[i1]
            # qué lado es: frente de muelle, costado con escalera (poniente de cada muelle) o fondo de entrante que llega a ella
            frente = ESQUINA[idx[i0]] and ESQUINA[idx[i1]] and abs(p0[1] - p1[1]) < .2 and p0[1] > -541
            costado = ESQUINA[idx[i0]] and ESQUINA[idx[i1]] and abs(p0[0] - p1[0]) < .2 and p1[1] > p0[1] + 1 and p0[0] < 30
            llega = ESQUINA[idx[i1]] and p1[1] < -541 and abs(p0[1] - p1[1]) < .8 and p1[0] < 30

            def marco_en(t):
                q0, q1 = en(max(t - .3, a_)), en(min(t + .3, b_))
                return Marco(en(t), (q1 - q0)[:2])              # la tierra queda a la derecha: f.n mira a tierra
            if not costado and b_ - a_ > 1.2:
                pil = np.linspace(a_ + .3, b_ - .3, max(2, int(round((b_ - a_) / 4.8)) + 1))
                for t in pil:
                    f = marco_en(t)                             # c negativa: hacia el agua
                    bajo = NIVEL - 1.3 - f.o[2]
                    m.caja(f, -.24, .24, bajo, -.135, -.13, .02, "c_hormigon", varia("#b0ab9f", .05, azar), sin=("abajo",), bisel=.012)
                    with m.en(0):
                        m.caja(f, -.27, .27, -.2, -.135, -.15, .02, "c_hormigon", "#bbb6aa", sin=(), bisel=.01)
                for t0, t1 in zip(pil[:-1], pil[1:]):
                    f = marco_en((t0 + t1) / 2)
                    w = (t1 - t0) / 2 - .4
                    if w > .5:
                        alto = -(f.o[2] - NIVEL) + .12
                        with m.en(0, 1):
                            for c0, c1, d0, d1 in ((-w, w, -.24, -.21), (-w, w, alto, alto + .03), (-w, -w + .03, alto, -.21), (w - .03, w, alto, -.21)):
                                m.caja(f, c0, c1, d0, d1, -.028, .0, "c_hormigon", "#b8b3a7", sin=())
                        with m.en(0):
                            c = f.p(0, NIVEL + .16 - f.o[2], 0)
                            m.barras([c + f.n * .0], [c - f.n * .03], .17, "c_hormigon", "#8d897c", 12)
                            m.barras([c - f.n * .028], [c - f.n * .032], .11, "c_negro", "#0c0c0b", 12)
                            m.cuad([f.p([-.05, .05, .08, -.08][::-1], [NIVEL - f.o[2], NIVEL - f.o[2], NIVEL + .1 - f.o[2], NIVEL + .1 - f.o[2]][::-1], -.003)], "c_hormigon", "#5e5646")
            if costado:
                escalones(m, p0, p1, float(z[i0]))
            # barandilla a 25 cm del borde; antepechos macizos en los cantos de los muelles y cada tantos vanos
            t_ini, t_fin = a_ + (.1 if i0 == 0 else 0), b_ - (.1 if i1 == len(idx) - 1 else 0)
            postes = np.linspace(t_ini, t_fin, max(2, int(round((t_fin - t_ini) / 1.9)) + 1))
            for j, t in enumerate(postes):
                if j == 0 and i0:
                    continue                                    # el poste de la esquina ya lo puso el lado anterior
                m.barras([en(t, F)], [en(t, F, 1.08)], .06, "c_pintura", BARANDA, 8)
                with m.en(0):
                    m.barras([en(t, F)], [en(t, F, .02)], .13, "c_pintura", "#b9bab4", 8)
                    m.barras([en(t, F, 1.08)], [en(t, F, 1.10)], .045, "c_pintura", BARANDA, 8)
            vanos = len(postes) - 1
            for j, (t0, t1) in enumerate(zip(postes[:-1], postes[1:])):
                if llega and j == vanos - 1:
                    continue                                    # paso a la escalera
                a, b = en(t0, F), en(t1, F)
                macizo_n += 1
                if (frente and j in (0, vanos - 1)) or (not SUR[idx[i0]] and macizo_n % 9 == 1):
                    g = Marco(a, (b - a)[:2])
                    lon = float(np.linalg.norm((b - a)[:2]))
                    m.caja(g, .05, lon - .05, .04, 1.02, -.07, .07, "c_hormigon", "#cfccc2", sin=(), bisel=.02)
                    m.caja(g, .02, lon - .02, 1.02, 1.08, -.09, .09, "c_hormigon", "#d9d6cc", sin=(), bisel=.015)
                    continue
                for h, d in ((1.05, .055), (.90, .03), (.14, .035)):
                    m.barras([a + V * h], [b + V * h], d, "c_pintura", BARANDA, 8 if h > 1 else 6)
                nb = max(1, int(round(float(np.linalg.norm(b - a)) / .13)))
                k_ = (np.arange(1, nb) / nb)[:, None]
                Q = a + (b - a) * k_
                with m.en(0):
                    m.barras(Q + V * .14, Q + V * .90, .018, "c_pintura", BARANDA, 6)
                with m.en(1):
                    m.barras(Q[::2] + V * .14, Q[::2] + V * .90, .028, "c_pintura", BARANDA, 3)
                with m.en(2):
                    m.barras(Q[2::5] + V * .14, Q[2::5] + V * .90, .05, "c_pintura", BARANDA, 3)


def escalones(m, p0, p1, z):
    """Escalera de hormigón pegada al costado de poniente de un muelle: baja del paseo (p0) hasta el agua (p1). Forma y sitio supuestos."""
    f = Marco((p0[0], p0[1], 0), (p1 - p0))             # a: hacia el agua abierta; b: cota; c negativa: hacia el entrante
    largo_ = float(np.linalg.norm(p1 - p0))
    n = 6
    huella = (largo_ - .1) / n
    contra = (z - NIVEL + .12) / n
    for k in range(n):
        alto = z - .02 - contra * k
        m.caja(f, .05 + huella * k, .05 + huella * (k + 1), NIVEL - 1.3, alto, -1.2, -.003, "c_hormigon", varia("#b3aea2", .05, azar), sin=("abajo",), bisel=.015)


# ------------------------------------------------------------------ pavimentos
def losa(m, dentro, fuera, color="#bcb6a8", alto=.06, ancho_pano=1.8, z_fija=None, vertices=False):
    """Losa de 6 cm entre dos bordes (n, 2) emparejados, sobre la cota del terreno, en paños con junta."""
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff((dentro + fuera) / 2, axis=0), axis=1))]
    t = np.arange(0, s[-1], ancho_pano)
    t = np.r_[t, s[-1]] if s[-1] - t[-1] > .2 else np.r_[t[:-1], s[-1]]
    A = np.column_stack([np.interp(t, s, dentro[:, 0]), np.interp(t, s, dentro[:, 1])])
    B = np.column_stack([np.interp(t, s, fuera[:, 0]), np.interp(t, s, fuera[:, 1])])
    if vertices:                                          # paños entre vértice y vértice: las esquinas no se cortan
        A, B = [dentro[:1]], [fuera[:1]]
        for i in range(len(dentro) - 1):
            largo_ = max(np.linalg.norm(dentro[i + 1] - dentro[i]), np.linalg.norm(fuera[i + 1] - fuera[i]))
            u = np.linspace(0, 1, max(1, int(math.ceil(largo_ / ancho_pano))) + 1)[1:, None]
            A.append(dentro[i] + (dentro[i + 1] - dentro[i]) * u)
            B.append(fuera[i] + (fuera[i + 1] - fuera[i]) * u)
        A, B = np.vstack(A), np.vstack(B)
        t = np.arange(len(A))
    ancho = np.linalg.norm(B - A, axis=1).max()
    nw = max(1, int(math.ceil(ancho / 1.8)))
    w = np.linspace(0, 1, nw + 1)
    X = A[:, None] + (B - A)[:, None] * w[None, :, None]
    Z = cota(X[..., 0], X[..., 1]) + alto
    if z_fija is not None:
        za = z_fija(A)
        k = np.clip(np.linalg.norm(X - A[:, None], axis=2) / 1.2, 0, 1)
        Z = za[:, None] * (1 - k) + np.maximum(Z, za[:, None] - .25) * k
    G = np.dstack([X, Z])
    tapa = []
    for i in range(len(t) - 1):
        for j in range(nw):
            q = np.array([G[i, j], G[i + 1, j], G[i + 1, j + 1], G[i, j + 1]])
            if np.cross(q[2] - q[0], q[3] - q[1])[2] < 0:
                q = q[::-1]
            m.cuad([q], "c_hormigon", varia(color, .045, azar))
            tapa.append(q)
        with m.en(0):                                     # junta transversal
            if i:
                u = G[i + 1, 0] - G[i, 0]
                u = u / (np.linalg.norm(u) + 1e-9) * .006
                for j in range(nw):
                    q = np.array([G[i, j] - u, G[i, j] + u, G[i, j + 1] + u, G[i, j + 1] - u]) + V * .0025
                    if np.cross(q[2] - q[0], q[3] - q[1])[2] < 0:
                        q = q[::-1]
                    m.cuad([q], "c_hormigon", JUNTA)
    for borde in (G[:, 0], G[:, -1]):                     # cantos de la losa
        for a, b in zip(borde[:-1], borde[1:]):
            m.cuad([[a - V * .08, b - V * .08, b, a]], "c_hormigon", "#97928a")
            m.cuad([[b - V * .08, a - V * .08, a, b]], "c_hormigon", "#97928a")


def coron_en(A):
    """Cota de coronación del punto de orilla más cercano."""
    i = np.argmin(np.linalg.norm(LAGO[None] - A[:, None], axis=2), 1)
    return ZC[i] - .004


def paseos():
    m = pz.malla("paseo_sur")
    idx = [i for i in range(N_) if LAGO[i, 1] < -520 and -46 < LAGO[i, 0] < 56]
    idx = sorted(idx, key=lambda i: (i - idx[0]) % N_)
    A = LAGO[idx] + NM[idx] * .40
    B = LAGO[idx] + np.where(SUR[:, None], INGLETE, normales(LAGO, 3.0))[idx] * 3.9   # aérea de 1995: franja clara de 3,9 m que sigue los muelles; detrás, los arriates
    z_ = SUR[idx]                                                  # en los ingletes el borde de atrás no puede retroceder
    B[z_, 0] = np.maximum.accumulate(B[z_, 0]) + np.arange(z_.sum()) * 1e-3
    losa(m, A, B, z_fija=coron_en, ancho_pano=2.5, vertices=True)
    m = pz.malla("paseo_este")
    idx = [i for i in range(N_) if dist_linea(LAGO[i], PASEO) < 4.5 and LAGO[i, 1] >= -539.6]
    idx = sorted(idx, key=lambda i: LAGO[i, 1])
    ii = np.arange(min(idx), max(idx) + 1) if max(idx) - min(idx) < N_ / 2 else np.array(idx)
    A = LAGO[ii] + NS[ii] * .40
    nn = normales(LAGO, 4.0)[ii]
    ancho = np.full(len(ii), 4.8)
    c982, d982 = np.array([87.6, -499.6]), np.array([-.509, -.861])
    for k in range(len(ii)):                              # sin meterse en el recinto de la 982
        for w in np.arange(.6, 5.0, .2):
            q = LAGO[ii[k]] + nn[k] * w - c982
            if abs(q @ d982) < 15.2 and abs(q @ np.array([-d982[1], d982[0]])) < 4.2:
                ancho[k] = w - .3
                break
    B = LAGO[ii] + nn * np.maximum(ancho, .9)[:, None]
    losa(m, A, B, z_fija=coron_en, ancho_pano=2.0)


def muelle_oeste():
    """Bucle de hormigón con césped y arbustos dentro (orto 1995). El borde del agua lo pone la orilla."""
    m = pz.malla("muelle_oeste")
    P = antihorario(MUELLE)
    c = P.mean(0)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.vstack([P, P[:1]]), axis=0), axis=1))]
    t = np.linspace(0, s[-1], 56)
    B = np.column_stack([np.interp(t, s, np.r_[P[:, k], P[0, k]]) for k in (0, 1)])
    d = B - c
    largo_dir = np.linalg.svd(d)[2][0]
    across = np.array([-largo_dir[1], largo_dir[0]])
    u, v = d @ largo_dir, d @ across
    A = c + np.outer(u * .78, largo_dir) + np.outer(v * .52, across)
    zz = float(np.median(cota(B[:, 0], B[:, 1]))) + .08
    losa(m, A, B, z_fija=lambda X: np.full(len(X), zz), ancho_pano=1.6)
    Q = np.column_stack([A[:-1], np.full(len(A) - 1, zz)])
    if geo.area(Q[:, :2]) < 0:
        Q = Q[::-1]
    m.barrido(Q, V, [(.02, -.2), (.02, .22), (-.02, .26), (-.24, .26), (-.28, .22), (-.28, -.2)], "c_hormigon", "#c3beb2", cerrado=True)
    # dentro es césped (el terreno) con arbustos, que planta salida/arboles/colocar.py: así se ve en las aéreas de 1988 y 1995


def mata(m, pos, r):
    n = 70
    d = azar.normal(size=(n, 3))
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    d[:, 2] = np.abs(d[:, 2]) * .8
    cent = np.asarray(pos) + d * r * azar.uniform(.6, 1, (n, 1))
    a = azar.normal(size=(n, 3))
    a /= np.linalg.norm(a, axis=1, keepdims=True)
    b = np.cross(a, d)
    b /= np.linalg.norm(b, axis=1, keepdims=True) + 1e-9
    T = np.stack([cent - a * r * .28, cent + b * r * .16, cent + a * r * .28], 1)
    for col, sel in (("#3f5c2a", T[::2]), ("#567236", T[1::2])):
        m.tri(sel, "c_pintura_vieja", col)
        m.tri(sel[:, ::-1], "c_pintura_vieja", col)


def terraza():
    """Franja clara curva de la orilla norte, en el eje del obelisco (puede ser paseo o mirador: dudoso)."""
    m = pz.malla("terraza_norte")
    B = TERRAZA.copy()
    idx = [int(np.argmin(np.linalg.norm(LAGO - p, axis=1))) for p in B]
    A = LAGO[idx] + NS[idx] * .40
    d = B - A
    lon = np.linalg.norm(d, axis=1)
    B = np.where((lon < 1.2)[:, None], A + NS[idx] * 1.2, B)
    losa(m, A, B, color="#c6c0b0", z_fija=coron_en, ancho_pano=1.8)
    with m.en(0, 1):                                      # bordillo exterior
        Q = np.column_stack([B, cota(B[:, 0], B[:, 1]) + .06])
        for a, b in zip(Q[:-1], Q[1:]):
            g = Marco(a, (b - a)[:2])
            m.caja(g, 0, float(np.linalg.norm((b - a)[:2])), -.1, .1, -.1, .1, "c_hormigon", "#aba598", sin=("abajo",), bisel=.02)


# ------------------------------------------------------------------ pasarela peatonal
def pasarela():
    """Pasarela arqueada de madera oscura sobre el brazo noroeste (vídeos de 1985, 3:20, y 1989, 6:12)."""
    m = pz.malla("pasarela")
    p0, p1 = local(INV["puente_peatonal_brazo"]["linea"])[[0, -1]]
    u = (p1 - p0) / np.linalg.norm(p1 - p0)

    def seca(p, d):
        for k in range(20):
            q = p + d * k * .5
            if cv2.pointPolygonTest(LAGO.astype(np.float32), (float(q[0]), float(q[1])), True) < -.9:
                return q
        return p
    p0, p1 = seca(p0, -u), seca(p1, u)
    L = float(np.linalg.norm(p1 - p0))
    z0, z1 = (max(float(cota(*p)) + .08, NIVEL + .75) for p in (p0, p1))
    F = .75

    def zd(a):
        t = np.clip(a / L, 0, 1)
        return z0 + (z1 - z0) * t + F * np.sin(np.pi * t)
    f = Marco((*p0, 0), u)                               # b = cota absoluta
    n = int(L / .24)
    for k in range(n):
        a0, a1 = L * k / n, L * (k + 1) / n
        col = varia("#4e3b2d", .2, azar)
        a, b = a0 + .008, a1 - .008
        ya, yb = zd(a), zd(b)
        w = 1.04 + azar.uniform(0, .03)
        alto = [f.p([a, b, b, a], [ya, yb, yb, ya], [w, w, -w, -w])]
        m.cuad(alto, "c_madera_tabla", col, marco=f)
        m.cuad([f.p([a, b, b, a], [ya - .06, yb - .06, yb - .06, ya - .06], [-w, -w, w, w])], "c_madera_tabla", col, marco=f)
        for c, s in ((w, 1), (-w, -1)):
            q = f.p([a, b, b, a], [ya - .06, yb - .06, yb, ya], c)
            m.cuad([q if s > 0 else q[::-1]], "c_madera", col, marco=f)
    k = np.linspace(0, L, 25)
    for c in (-.85, 0, .85):                             # vigas curvas
        m.barrido(f.p(k, zd(k) - .06, c), V, [(.08, -.26), (.08, 0), (-.08, 0), (-.08, -.26), (.08, -.26)], "c_madera", "#3a2c22")
    for a in np.arange(1.6, L - .8, 3.0):                # caballetes
        y = zd(a)
        m.caja(f, a - .1, a + .1, y - .48, y - .32, -1.02, 1.02, "c_madera", "#33261d", sin=(), bisel=.015)
        for c in (-.85, .85):
            m.barras([f.p(a, NIVEL - 1.3, c)], [f.p(a, y - .45, c)], .22, "c_madera", varia("#34281f", .15, azar), 10)
        with m.en(0):
            m.barras([f.p(a, y - .5, -.85)], [f.p(a, NIVEL + .06, .85)], .07, "c_madera", "#302419", 6)
    pos = np.linspace(.08, L - .08, int(round(L / 1.6)) + 1)
    for c in (-.98, .98):
        for a in pos:
            y = zd(a)
            m.caja(f, a - .06, a + .06, y - .3, y + 1.08, c - .06, c + .06, "c_madera", varia("#4a372a", .15, azar), sin=(), bisel=.012)
        for h, g in ((1.05, .09), (.55, .07)):
            m.barrido(f.p(k, zd(k) + h, c), V, [(.035, -g), (.035, 0), (.02, .012), (-.02, .012), (-.035, 0), (-.035, -g), (.035, -g)], "c_madera", "#5a4433")
    for p, d, z in ((p0, -u, z0), (p1, u, z1)):          # arranques
        nor = np.array([-d[1], d[0]])
        A = np.array([p + nor * 1.2 + d * s for s in np.linspace(0, 2.4, 4)])
        B = np.array([p - nor * 1.2 + d * s for s in np.linspace(0, 2.4, 4)])
        losa(m, A, B, color="#b7b0a0", z_fija=lambda X, z=z: np.full(len(X), z - .02), ancho_pano=1.2)
    return (p0, p1, L, z0, z1)


# ------------------------------------------------------------------ surtidor
def surtidor():
    m = pz.malla("surtidor")
    s = INV["surtidor_lago"]
    x, y = -65.0, -483.0
    c = (x, y, 0)
    m.torno(c, [(.85, NIVEL - 1.3), (.85, NIVEL - .08), (.8, NIVEL - .03), (.55, NIVEL - .03), (.001, NIVEL - .02)], "c_hormigon", "#565548", 28)
    m.torno(c, [(.19, NIVEL - .03), (.19, NIVEL + .1), (.13, NIVEL + .13), (.11, NIVEL + .26), (.14, NIVEL + .28), (.14, NIVEL + .32), (.07, NIVEL + .32), (.06, NIVEL + .1)], "c_bronce", None, 24)
    with m.en(0, 1):
        for k in range(8):
            g = 2 * math.pi * k / 8
            a = np.array([x + .42 * math.cos(g), y + .42 * math.sin(g), NIVEL - .03])
            m.barras([a], [a + [.05 * math.cos(g), .05 * math.sin(g), .16]], .07, "c_bronce", None, 10)
    return [x, y, NIVEL + .32]


# ------------------------------------------------------------------ estanque largo y obelisco
def estanque_largo():
    """Orilla de tierra y hierba hasta el agua (Cite, 1983): sin coronación de piedra ni de hormigón.

    Queda una ceja de tierra desnuda de 30 cm, casi a ras del agua, y su cara sumergida para que no se vea hueco bajo el terreno.
    """
    P = LARGO_
    nivel = AGUAS["largo"]["nivel"]
    z = np.full(len(P), nivel + .07)
    paso = 36
    for k in range(math.ceil(len(P) / paso)):
        idx = [(k * paso + j) % len(P) for j in range(min(paso, len(P) - k * paso) + 1)]
        m = pz.malla(f"estanque_{k:02d}")
        franja(m, P[idx], z[idx], [(.3, -.05), (.12, 0), (0, -.07)], "c_estuco_viejo", "#5c4c35")
        Q = [[[*P[b], nivel - 1.0], [*P[a], nivel - 1.0], [*P[a], z[a] - .07], [*P[b], z[b] - .07]] for a, b in zip(idx[:-1], idx[1:])]
        m.cuad(Q, "c_estuco_viejo", "#3d3526")
    return z


def obelisco():
    """Frank Teich, 1936. Granito rosa, 50 pies = 15,2 m (Cite, 1983). Proporciones sobre la foto de 2012; la plaza actual no se copia."""
    E = 15.2 / 11.05                                      # las medidas de abajo, tomadas en proporción, se llevan a la altura real
    m = pz.malla("obelisco")
    x, y = 7.0, -297.5                                    # por la sombra de la ortofoto del 23/01/1995
    z = float(cota(x, y)) + .08
    f = Marco((x, y, z), (1, 0))                          # c mira al sur, hacia el lago
    G, GR = "#b7a49a", "#a8958c"
    for i in range(4):                                    # solera de losas (supuesta), dentro de la franja de hormigón
        for j in range(4):
            m.caja(f, -2.4 + i * 1.2 + .006, -2.4 + (i + 1) * 1.2 - .006, -.3, 0, -2.4 + j * 1.2 + .006, -2.4 + (j + 1) * 1.2 - .006, "c_hormigon", varia("#b0aa9c", .06, azar), sin=("abajo",), bisel=.006)

    def tronco(a0, a1, h0, h1, col, slot="c_granito", n=1):
        """Prisma cuadrado que se estrecha: medio lado a0 abajo y a1 arriba."""
        a0, a1, h0, h1 = a0 * E, a1 * E, h0 * E, h1 * E
        e = [(-1, 1), (1, 1), (1, -1), (-1, -1)]
        for k in range(4):
            (x0, y0), (x1, y1) = e[k], e[(k + 1) % 4]
            m.cuad([[f.p(x0 * a0, h0, y0 * a0), f.p(x1 * a0, h0, y1 * a0), f.p(x1 * a1, h1, y1 * a1), f.p(x0 * a1, h1, y0 * a1)]], slot, col)
        m.cuad([f.p([-a1, a1, a1, -a1], h1, [a1, a1, -a1, -a1])], slot, col)
    # sillar rústico: caras con relieve
    W, H = 1.25 * E, 1.15 * E
    for k in range(4):
        g = f.mueve(0, 0, 0, 90 * k)
        nu, nv = 24, 12
        A, B = np.meshgrid(np.linspace(-W, W, nu), np.linspace(0, H, nv))
        rel = cv2.GaussianBlur(azar.standard_normal((nv, nu)).astype(np.float32), (0, 0), .8) * .13
        rel[:, [0, -1]] = 0
        rel[[0, -1]] = 0
        X = g.p(A, B, W + np.abs(rel))
        with m.en(0):
            F = [(i * nu + j, i * nu + j + 1, (i + 1) * nu + j + 1) for i in range(nv - 1) for j in range(nu - 1)] + [(i * nu + j, (i + 1) * nu + j + 1, (i + 1) * nu + j) for i in range(nv - 1) for j in range(nu - 1)]
            m.malla_suelta(X.reshape(-1, 3), F, "c_granito", "#9d8b83", suave=25)
        with m.en(1, 2):
            m.plano(g, -W, W, 0, H, W, "c_granito", "#9d8b83")
    m.cuad([f.p([-W, W, W, -W], H, [W, W, -W, -W])], "c_granito", GR)
    tronco(.9, .9, 1.15, 1.82, G)
    tronco(.93, .9, 1.82, 1.86, G)
    tronco(.72, .62, 1.86, 3.9, G)
    tronco(.66, .5, 3.9, 4.0, GR)
    tronco(.47, .21, 4.0, 10.75, G)
    e = [(-1, 1), (1, 1), (1, -1), (-1, -1)]
    for k in range(4):
        (x0, y0), (x1, y1) = e[k], e[(k + 1) % 4]
        m.tri([f.p(x0 * .21 * E, 10.75 * E, y0 * .21 * E), f.p(x1 * .21 * E, 10.75 * E, y1 * .21 * E), f.p(0, 11.05 * E, 0)], "c_granito", G)
    with m.en(0, 1):                                      # placa de bronce en la cara sur, inclinada como el dado
        a, b0, b1 = .38, 2.3, 3.23
        c0, c1 = (.72 - .10 * (b - 1.86) / 2.04 + .012 for b in (b0, b1))
        a, b0, b1, c0, c1 = (v * E for v in (a, b0, b1, c0, c1))
        m.cuad([f.p([-a, a, a, -a], [b0, b0, b1, b1], [c0, c0, c1, c1])], "lago_placa", UV=[[(0, 1), (1, 1), (1, 0), (0, 0)]])


# ------------------------------------------------------------------ todo
def main():
    orilla_lago()
    muro_formal()
    paseos()
    muelle_oeste()
    terraza()
    p0, p1, L, z0, z1 = pasarela()
    boca = surtidor()
    zl = estanque_largo()
    obelisco()
    datos = {"nivel_agua": NIVEL, "contorno_lago": [[round(float(p[0]), 3), round(float(p[1]), 3), round(float(z), 3)] for p, z in zip(LAGO, ZC)],
             "contorno_estanque_largo": [[round(float(p[0]), 3), round(float(p[1]), 3), round(float(z), 3)] for p, z in zip(LARGO_, zl)],
             "boca_surtidor": boca, "pasarela": {"extremos": [[round(float(v), 2) for v in p] for p in (p0, p1)], "largo_m": round(L, 1), "cotas": [round(z0, 2), round(z1, 2)]},
             "nota": "contornos (x, y, cota de coronación del bordillo); el terreno debe llegar a esa cota por fuera y bajar bajo el agua justo por dentro del contorno"}
    (AQUI / "orilla.json").write_text(json.dumps(datos, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    d = [dist_linea(p, np.vstack([LAGO, LAGO[:1]])) for p in local(ELE["lago_mcgovern"]["puntos"])]
    print(f"contorno: {N_} puntos, {abs(geo.area(LAGO)):.0f} m², desviación máxima {max(d):.4f} m; tramos formales {[len(t) for t in tramos(FORMAL)]}")
    solo = sys.argv[1:] or None
    pz.guardar(solo=solo, suelo=False, rayos=20, dist=1.5)


main()
