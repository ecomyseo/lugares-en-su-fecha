"""Lo construido alrededor del lago McGovern (octubre de 1981, antes de la remodelación), la orilla de tierra del estanque largo y el obelisco de los pioneros.

    python -X utf8 salida/lago/gen.py [malla ...]        sin nombres, todo (orilla.json se rehace siempre)

La lámina de agua y el terreno NO son de esta pieza. El paramento del lado del agua cae exactamente sobre el contorno de datos/lago_1981.json, punto a punto.
"""
import json
import math
import shutil
import sys
import tempfile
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
ELE = json.loads((R / "datos/lago_1981.json").read_text(encoding="utf-8"))["elementos"]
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
SUR = (LAGO[:, 1] < -537) & (LAGO[:, 0] > -45) & (LAGO[:, 0] < 55)     # borde sur, el del paseo recto de la aérea de 1981
ZC = np.where(SUR, coronacion(LAGO, NIVEL, .4, .6), coronacion(LAGO, NIVEL, .1, .35))
# el terreno se rehace siguiendo orilla.json: si la cota volviera a salir del terreno, subiría en cada vuelta.
# Por eso manda la ya publicada de este estado (borrar orilla.json para recalcularla desde cero).
if (AQUI / "orilla.json").exists():
    _j = json.loads((AQUI / "orilla.json").read_text(encoding="utf-8"))
    if _j.get("estado") == "1981":
        _ant = np.array(_j["contorno_lago"])
        _d = np.linalg.norm(LAGO[:, None] - _ant[None, :, :2], axis=2)
        ZC = np.where(_d.min(1) < 3.0, _ant[_d.argmin(1), 2], ZC)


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
    """Orilla natural de tierra; solo el borde sur lleva canto de hormigón (supuesto: en la aérea se ve el paseo, no el canto)."""
    paso = 90                                             # ~90 m por malla
    for k, ini in enumerate(range(0, N_, paso)):
        idx = [j % N_ for j in range(ini, min(ini + paso, N_) + 1)]
        m = pz.malla(f"orilla_{k:02d}")
        for a, b in zip(idx[:-1], idx[1:]):
            P, z = LAGO[[a, b]], ZC[[a, b]]
            if SUR[a] and SUR[b]:
                with m.en(0, 1):
                    franja(m, P, z, ALBARDILLA_L, "c_hormigon", HORM)
                with m.en(2):
                    franja(m, P, z, [(.42, -.3), (.42, 0), (-.05, 0), (-.05, -.13)], "c_hormigon", HORM)
                paramento(m, P, z, NIVEL, False)
            else:
                franja(m, P, z, [(.55, -.14), (.22, 0), (0, -.06)], "c_estuco_viejo", "#6e5c42")
                Q = [[[*P[1], NIVEL - 1.0], [*P[0], NIVEL - 1.0], [*P[0], z[0] - .06], [*P[1], z[1] - .06]]]
                m.cuad(Q, "c_estuco_viejo", "#4a3f2c")


# ------------------------------------------------------------------ pavimentos
def losa(m, dentro, fuera, color="#bcb6a8", alto=.06, ancho_pano=1.8, z_fija=None, vertices=False, plana=False):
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
        if plana:                                         # de canto a canto a la cota de la orilla; el terreno se rebaja debajo
            Z = np.repeat(za[:, None], X.shape[1], 1)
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
    return [[round(float(v), 3) for v in (*a, *b, c)] for a, b, c in zip(G[:, 0, :2], G[:, -1, :2], G[:, 0, 2])]


def coron_en(A):
    """Cota de coronación del punto de orilla más cercano."""
    i = np.argmin(np.linalg.norm(LAGO[None] - A[:, None], axis=2), 1)
    return ZC[i] - .004


def paseos():
    """Paseo recto de la orilla sur (aérea de 1981)."""
    m = pz.malla("paseo_sur")
    idx = sorted(np.nonzero(SUR)[0], key=lambda i: LAGO[i, 0])
    A = LAGO[idx] + NS[idx] * .40
    B = LAGO[idx] + normales(LAGO, 6.0)[idx] * 3.4
    return losa(m, A, B, z_fija=coron_en, ancho_pano=2.0, plana=True)


# ------------------------------------------------------------------ surtidor
def surtidor():
    m = pz.malla("surtidor")
    s = INV["surtidor_lago"]
    x, y = -58.5, -474.0                                  # aérea de 1981; en 1982 se corrió algo al oeste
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
    secciones = paseos()
    boca = surtidor()
    zl = estanque_largo()
    obelisco()
    datos = {"estado": "1981", "nivel_agua": NIVEL, "contorno_lago": [[round(float(p[0]), 3), round(float(p[1]), 3), round(float(z), 3)] for p, z in zip(LAGO, ZC)],
             "contorno_estanque_largo": [[round(float(p[0]), 3), round(float(p[1]), 3), round(float(z), 3)] for p, z in zip(LARGO_, zl)],
             "boca_surtidor": boca, "paseo_sur": secciones,
             "nota": "contornos (x, y, cota de coronación del bordillo); el terreno debe llegar a esa cota por fuera y bajar bajo el agua justo por dentro del contorno"}
    (AQUI / "orilla.json").write_text(json.dumps(datos, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    d = [dist_linea(p, np.vstack([LAGO, LAGO[:1]])) for p in local(ELE["lago_mcgovern"]["puntos"])]
    print(f"contorno: {N_} puntos, {abs(geo.area(LAGO)):.0f} m², desviación máxima {max(d):.4f} m")
    solo = sys.argv[1:] or None
    tmp = Path(tempfile.mkdtemp(prefix="lago_"))          # las mallas se escriben aparte y se cambian al final
    for f in AQUI.glob("*.json"):
        shutil.copy(f, tmp / f.name)
    pz.dir = tmp
    pz.guardar(solo=solo, suelo=False, rayos=20, dist=1.5)
    for f in tmp.iterdir():
        if f.is_file():
            shutil.move(str(f), str(AQUI / f.name))
    shutil.rmtree(tmp, ignore_errors=True)


main()
