"""Suelo, paso 1: rasteriza las capas, calcula alturas y tipos, las líneas de contorno para triangular y las piezas planas
(marcas viales, vallas, muros, rocas). Salida: salida/suelo/altura.npz y salida/suelo/trabajo.npz."""
import json
import math
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image
from scipy import ndimage
from scipy.spatial import cKDTree

sys.path.insert(0, "D:/dev/verrazano-1980/tools")
import bicis
import ejes as LE
import geo

SAL = geo.RAIZ / "salida/suelo"
(SAL / "_trabajo").mkdir(parents=True, exist_ok=True)
L, R = 760.0, 0.25
N = int(round(2 * L / R))
rng = np.random.default_rng(1980)

AGUA, CALZADA, ACERA, _BORD, CESPED, TIERRA, HORMIGON, APARC, SENDA, MEDIANA, ROCA, EDIFICIO, PISTA, PASEO = range(14)
NOMBRES = ["agua", "calzada", "acera", "bordillo", "cesped", "tierra", "hormigon", "aparcamiento", "senda", "mediana",
           "escollera", "edificio", "pista", "paseo"]


def px(a):
    """Metros -> píxeles del ráster (con 3 bits de fracción para OpenCV)."""
    return np.round(np.column_stack([(a[:, 0] + L) / R - 0.5, (L - a[:, 1]) / R - 0.5]) * 8).astype(np.int32)


def pintar(m, polis, valor):
    for poli in polis:
        cv2.fillPoly(m, [px(a) for a in poli], int(valor), cv2.LINE_8, 3)


def lin(m, l, ancho, valor):
    cv2.polylines(m, [px(l)], False, int(valor), max(1, int(round(ancho / R))), cv2.LINE_8, 3)


def polis_de(capa, filtro=None):
    out = []
    for p, g in geo.capa(capa):
        if filtro is None or filtro(p):
            out += geo.anillos(g)
    return out


def mascara(polis):
    m = np.zeros((N, N), np.uint8)
    pintar(m, polis, 1)
    return m > 0


osm = json.loads((geo.DL / "osm.json").read_text(encoding="utf-8"))


def xy(via):
    q = np.array([osm["nodos"][k] for k in via["nodos"] if k in osm["nodos"]])
    x, y = geo.a_local(q[:, 0], q[:, 1])
    return np.column_stack([x, y])


ejes = [(p, l) for p, g in geo.capa("ejes") for l in geo.lineas(g)]

# ---------------------------------------------------------------- terreno y agua (rejilla de 0,5 m)
M = N // 2
xs = -L + (np.arange(M) + 0.5) * 2 * R
ys = L - (np.arange(M) + 0.5) * 2 * R
T = geo.Terreno()
Z = T(*[a.ravel() for a in np.meshgrid(xs, ys)]).reshape(M, M).astype(np.float32)


def remuestrear(l, paso):
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(l, axis=0), axis=1))])
    t = np.arange(0, s[-1], paso)
    return np.column_stack([np.interp(t, s, l[:, 0]), np.interp(t, s, l[:, 1])])


def celda(p, r):
    n = int(round(2 * L / r))
    return np.clip(((L - p[..., 1]) / r).astype(int), 0, n - 1), np.clip(((p[..., 0] + L) / r).astype(int), 0, n - 1)


muelles = mascara(polis_de("muelles", lambda p: p.get("sub_code") != "282000"))
# el murete de la costa es una tira de 0,9 m en el plano oficial: su cara de tierra y su cara de mar, de norte a sur
muro_c = max((q[0] for q in polis_de("muelles", lambda p: p.get("sub_code") == "282000")), key=len)[:-1]
k0, k1, nm = int(np.argmax(muro_c[:, 1])), int(np.argmin(muro_c[:, 1])), len(muro_c)
caras_m = [remuestrear(q, 0.25) for q in (muro_c[np.arange(k0, k0 + (k1 - k0) % nm + 1) % nm], muro_c[np.arange(k1, k1 + (k0 - k1) % nm + 1) % nm][::-1])]
agua = mascara([q for q in polis_de("agua") if np.abs(q[0]).max() > 3000])[::2, ::2]
prueba = ndimage.distance_transform_edt(~agua)
caras_m.sort(key=lambda q: -prueba[celda(q[(np.abs(q) < L).all(1)], 0.5)].mean())
tierra_m, mar_m = caras_m
mar = mascara([[np.vstack([mar_m, [[mar_m[-1, 0], -30000], [-30000, -30000], [-30000, mar_m[0, 1]]]])]])
seco = mar[::2, ::2] & ~agua
et, n = ndimage.label(seco)
toca = np.unique(et[ndimage.binary_dilation(~mar[::2, ::2], iterations=3) & seco])
agua = mar[::2, ::2] & ~np.isin(et, toca[toca > 0])              # lo que no toca la costa (la defensa de la torre) es de Puente
del prueba, seco, toca
d_agua = ndimage.distance_transform_edt(~agua) * 0.5          # desde tierra hasta el agua
d_tierra = ndimage.distance_transform_edt(agua) * 0.5         # desde el agua hasta tierra
peso = ndimage.gaussian_filter((~agua).astype(np.float32), 4)
S = ndimage.gaussian_filter(np.where(agua, 0, Z), 4) / np.maximum(peso, 1e-3)
S = np.maximum(S, 0.25).astype(np.float32)
del et, Z, peso

# ---------------------------------------------------------------- foto de 1996 sin coches ni sombras
foto = geo.Foto("foto1996")
rgb = np.array(foto.recorte(-L, -L, L, L, N // 2).convert("RGB"))
med = cv2.medianBlur(rgb, 9)
med = cv2.GaussianBlur(med, (0, 0), 2.0)
hsv = cv2.cvtColor(med, cv2.COLOR_RGB2HSV).astype(np.float32)
H, Sa, V = hsv[..., 0] * 2, hsv[..., 1] / 255, hsv[..., 2] / 255
verde = (med[..., 1].astype(int) - med[..., 0].astype(int) > -2) & (Sa > 0.08)
gris = (Sa < 0.095) & (V > 0.46) & ~verde
tierra_f = (Sa > 0.27) & (V > 0.66) & (H > 15) & (H < 42)

# ---------------------------------------------------------------- tipos
parques_p = geo.capa("parques")
parque = mascara([q for p, g in parques_p if p.get("sub_code") in ("498000", "491050", "490020", "498500") for q in geo.anillos(g)])


def grande(m):
    return np.array(Image.fromarray(m.astype(np.uint8)).resize((N, N), Image.NEAREST)) > 0


# fuera de calles y edificios: césped, tierra u hormigón según la foto
base = np.full((M, M), CESPED, np.uint8)
par = parque[::2, ::2]
base[tierra_f] = TIERRA
base[gris & ~par] = HORMIGON
base[(~par) & (med[..., 1].astype(int) - med[..., 0].astype(int) < -9) & (V < 0.50)] = HORMIGON
base[(~verde) & (V < 0.36) & ~par] = HORMIGON       # patios oscuros entre casas
base[(np.hypot(*np.gradient(S, 0.5)) > 0.14) & (base == HORMIGON)] = CESPED      # laderas arboladas, no losas
base = cv2.medianBlur(base, 7)
tipo = cv2.resize(base, (N, N), interpolation=cv2.INTER_NEAREST)
del base

aceras = polis_de("aceras")
m_acera = mascara(aceras)
tipo[m_acera & ~parque] = ACERA
tipo[m_acera & parque] = SENDA
sendas = np.zeros((N, N), np.uint8)
for v in osm["vias"]:
    t = v["tags"]
    if t.get("natural") in ("beach",):
        pintar(tipo, [[xy(v)]], TIERRA)
    if t.get("highway") in ("footway", "path", "cycleway") and not t.get("bridge"):
        lin(sendas, xy(v), 2.2, 1)
tipo[(sendas > 0) & parque & ((tipo == CESPED) | (tipo == TIERRA))] = SENDA
del sendas
pintar(tipo, polis_de("aparcamientos"), APARC)

# calzada: fuera la que va sobre los viaductos (esa es de Puente)
tableros = polis_de("estructuras_via", lambda p: p.get("sub_code") == "230000")
tableros += [[xy(v)] for v in osm["vias"] if v["tags"].get("man_made") == "bridge"]


def es_mio(poli):
    c = poli[0].mean(0)
    return math.hypot(c[0] + 146, c[1] + 40) < 25          # puente en arco de la rampa de la 4.ª Av / Shore Road


# la calle 92 sobre la Gowanus: tablero de acero sobre tres pilas (foto1996: 75 x 28 m, aceras de 3,7 m)
P92 = {"clase": "acero", "c": [651.18, 598.06], "u": [0.8459, -0.5333], "t0": -37.0, "t1": 38.5, "w": 13.9, "acera": 3.7, "pilas": [-20.0, 0.5, 20.0]}


def en_p92(x, y, margen=0.0):
    u = P92["u"]
    t = (x - P92["c"][0]) * u[0] + (y - P92["c"][1]) * u[1]
    w = -(x - P92["c"][0]) * u[1] + (y - P92["c"][1]) * u[0]
    return (t > P92["t0"] - margen) & (t < P92["t1"] + margen) & (np.abs(w) < P92["w"] + margen), t, w


mio = [p for p in tableros if es_mio(p)]
m_tab = mascara([p for p in tableros if not es_mio(p)])
m_suelo_via = np.zeros((N, N), np.uint8)
for v in osm["vias"]:
    t = v["tags"]
    if "highway" in t and not t.get("bridge") and t["highway"] not in ("footway", "path", "steps", "cycleway"):
        lin(m_suelo_via, xy(v), 9.0, 1)
m_calz = mascara(polis_de("calzada"))
quitar = m_calz & m_tab & (m_suelo_via == 0)
tipo[m_calz & ~quitar] = CALZADA
tipo[quitar] = CESPED
del m_suelo_via, m_acera
med = mascara(polis_de("medianas"))
_, et = cv2.connectedComponents(med.astype(np.uint8), connectivity=8)
grueso = np.zeros(et.max() + 1)
np.maximum.at(grueso, et[med], cv2.distanceTransform(med.astype(np.uint8), cv2.DIST_L2, 5)[med] * R)
lejos_c = cv2.distanceTransform((tipo != CALZADA).astype(np.uint8), cv2.DIST_L2, 5) * R > 3.5
fuera_m = med & lejos_c & (grueso[et] < 3.5)
parte = np.bincount(et[fuera_m], minlength=et.max() + 1) / np.maximum(np.bincount(et[med], minlength=et.max() + 1), 1)
queda = (med & ~fuera_m & ~(m_tab & quitar)).astype(np.uint8)
_, es, est, _ = cv2.connectedComponentsWithStats(queda, connectivity=8)
suelta = est[:, cv2.CC_STAT_AREA] * R * R < 60                   # trocitos que quedan al cortar una mediana elevada
queda = (queda > 0) & ~(suelta[es] & (parte[et] > 0.15))
tipo[queda] = MEDIANA
del med, et, es, lejos_c, fuera_m, queda

# las autopistas a ras de suelo: el eje oficial se lleva al centro de su calzada (de él salen las rayas, las losas y el tráfico)
vias = []


def es_calz(p):
    return tipo[celda(p, R)] == CALZADA


tramos_v = []
for k, (p, l) in enumerate(ejes):
    if p["rw_type"] in ("2", "9") and p.get("full_street_name") and np.abs(l).max(1).min() < L:
        tramos_v.append(((p["full_street_name"], p["rw_type"], LE.carriles_de(p)), l if p.get("trafdir") != "TF" else l[::-1], [(k, p.get("trafdir") == "TF")]))
for clave, q, partes in LE.encadenar(tramos_v):
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))])
    cortes = [0.0]
    for k, _ in partes:
        cortes.append(cortes[-1] + float(np.linalg.norm(np.diff(ejes[k][1], axis=0), axis=1).sum()))
    q = LE.remuestrear(q, 2.0)
    t_q = np.linspace(0, s[-1], len(q))
    dentro = (np.abs(q) < L - 1).all(1)
    if dentro.sum() < 4:
        continue
    firme_v = ndimage.binary_closing(np.pad(es_calz(q) & dentro, 14), iterations=13)[14:-14]        # los pasos inferiores no lo cortan
    firme_v = np.flatnonzero(firme_v)
    entera = es_calz(q[dentro]).mean() >= 0.5
    if not entera and len(firme_v) < 15:
        continue
    if entera:
        corridas = [np.flatnonzero(dentro)[[0, -1]]]
    else:                                                    # cadena que va casi toda por viaducto: solo lo que pisa suelo
        corridas = [c[[0, -1]] for c in np.split(firme_v, np.flatnonzero(np.diff(firme_v) > 1) + 1) if len(c) >= 15]
    for i0, i1 in corridas:
        q[i0:i1 + 1], w = LE.centrar(q[i0:i1 + 1], es_calz, clave[2], 3.6 if clave[1] == "2" else 5.2 if clave[2] == 1 else 3.4)
        vias.append({"nombre": clave[0], "clase": clave[1], "carriles": clave[2], "ancho_carril": round(w, 2), "puntos": q.copy() if entera else q[i0:i1 + 1].copy()})
    for (k, alreves), c0, c1 in zip(partes, cortes, cortes[1:]):
        tt = np.concatenate([[c0], t_q[(t_q > c0 + 0.5) & (t_q < c1 - 0.5)], [c1]])
        r = np.column_stack([np.interp(tt, t_q, q[:, 0]), np.interp(tt, t_q, q[:, 1])])
        ejes[k] = (ejes[k][0], r[::-1] if alreves else r)
LE.guardar(vias)
print("ejes de autopista corregidos", len(vias), flush=True)

# estado de 1980 (datos/cambios1980.json, de Catastro)
cambios = {}
if (geo.RAIZ / "datos/cambios1980.json").exists():
    cambios = {c["id"]: c for c in json.loads((geo.RAIZ / "datos/cambios1980.json").read_text(encoding="utf-8"))}


def zona_de(ident):
    c = cambios.get(ident)
    return np.array(c["puntos"], float) if c else None


def calle_en(p):
    """Dirección unitaria de la calle más cercana."""
    mejor = min((np.hypot(*(l - p).T).min(), i) for i, (_, l) in enumerate(ejes))[1]
    l = ejes[mejor][1]
    k = int(np.argmin(np.hypot(*(l - p).T)))
    d = l[min(k + 1, len(l) - 1)] - l[max(k - 1, 0)]
    return d / np.linalg.norm(d)


def giro(c, u, a, b):
    v = np.array([-u[1], u[0]])
    return np.array([c - u * a / 2 - v * b / 2, c + u * a / 2 - v * b / 2, c + u * a / 2 + v * b / 2, c - u * a / 2 + v * b / 2])


for ident, desde in (("solar_shore_road", (CALZADA, APARC, SENDA, HORMIGON, TIERRA)),
                     ("campo_fuerte", (CALZADA, APARC, ACERA, SENDA, HORMIGON)), ("barracones_fuerte", (APARC,))):
    q = zona_de(ident)
    if q is not None:
        m = mascara([[q]])
        tipo[m & np.isin(tipo, desde)] = CESPED
q = zona_de("macizo_jpj")
if q is not None:
    m = np.zeros((N, N), np.uint8)
    cv2.circle(m, tuple(int(v) for v in px(q)[0] // 8), int(7 / R), 1, -1)
    tipo[(m > 0) & (tipo != CALZADA)] = CESPED
q = zona_de("nave_fuerte")
if q is not None:
    m = mascara([[giro(q[0], np.array([0.52, 0.854]), 52, 12)]])
    tipo[m & (tipo == CALZADA)] = HORMIGON

piscinas, tenis_rojo, diamantes = [], [], []
for ident in ("piscina_club", "piscina_fuerte"):
    q = zona_de(ident)
    if q is not None:
        u = calle_en(q[0])
        tipo[mascara([[giro(q[0], u, 32, 20)]])] = HORMIGON
        piscinas.append(giro(q[0], u, 25, 12))
q = zona_de("pistas_tenis_fuerte")
if q is not None:
    v = np.array([0.571, -0.821])                    # en foto1996: las dos pistas, una al lado de la otra a lo largo de esta dirección
    u = np.array([-v[1], v[0]])
    for d in (-8.5, 8.5):
        tenis_rojo.append(giro(q[0] + v * d, u, 32, 16.8))
for k in (1, 2, 3):
    q = zona_de(f"diamante_fuerte_{k}")
    if q is not None:
        diamantes.append(giro(q[0], calle_en(q[0]), 24, 24))

# instalaciones deportivas
canchas, campos = [], []
for p, g in parques_p:
    for q in geo.anillos(g):
        if p.get("sub_code") == "491060":
            canchas.append(q[0])
            pintar(tipo, [q], PISTA)
        elif p.get("sub_code") == "491030":
            pintar(tipo, [q], HORMIGON)
        elif p.get("sub_code") == "490020":
            campos.append(q[0])
            pintar(tipo, [q], TIERRA)
for a in tenis_rojo:
    canchas.append(a)
    pintar(tipo, [[a]], PISTA)
for a in diamantes:
    campos.append(a)
    pintar(tipo, [[a]], TIERRA)

# ---------------------------------------------------------------- costa: paseo desde el murete hasta su borde de tierra, a cota
C = tierra_m[::2]
C = C[(np.abs(C) < L + 15).all(1)]
v = C - mar_m[cKDTree(mar_m).query(C)[1]]
v /= np.linalg.norm(v, axis=1)[:, None]
v = ndimage.gaussian_filter1d(v, 8, axis=0, mode="nearest")
v /= np.linalg.norm(v, axis=1)[:, None]                       # tierra adentro
m = np.zeros((N, N), np.uint8)
for p, l in ejes:
    if p["rw_type"] == "6":
        lin(m, l, 4.5, 1)
arco = np.arange(len(C)) * 0.5
en_s = lambda x, y: arco[np.hypot(C[:, 0] - x, C[:, 1] - y).argmin()]
# medidas en foto1996 desenrollada a lo largo del murete: 11 m con franja de bancos hasta la rampa, 5 m de ahí al sur
control = [(-597, 775, 11.4), (-336, 137, 11.4), (-237, 0, 11.2), (-226, -23, 9.0), (-219, -40, 4.8), (-190, -147, 4.5), (-160, -199, 5.4), (180, -567, 5.3), (774, -757, 5.2)]
ancho = np.interp(arco, [en_s(x, y) for x, y, _ in control], [w for _, _, w in control])
ancho = ndimage.gaussian_filter1d(ancho, 10, mode="nearest")
fk = tipo[celda(C[:, None] + v[:, None] * (ancho[:, None] + np.arange(0.5, 4.5, 0.5)[None])[..., None], R)]
cruza = ndimage.binary_dilation((fk == SENDA).mean(1) > 0.7, iterations=4)            # sendas del parque que llegan al paseo: no se cortan
borde_t, cesped_t, borde_m = C + v * ancho[:, None], C + v * (ancho + 4.5)[:, None], C - v * 1.0
banda_p, banda_c = np.zeros((N, N), np.uint8), np.zeros((N, N), np.uint8)
for k in range(len(C) - 1):
    cv2.fillConvexPoly(banda_p, px(np.array([borde_m[k], borde_m[k + 1], borde_t[k + 1], borde_t[k]])), 1, cv2.LINE_8, 3)
    if not cruza[k]:
        cv2.fillConvexPoly(banda_c, px(np.array([borde_t[k], borde_t[k + 1], cesped_t[k + 1], cesped_t[k]])), 1, cv2.LINE_8, 3)
cerca_c = np.zeros((N, N), np.uint8)
cv2.polylines(cerca_c, [px(C + v * 12)], False, 1, int(34 / R), cv2.LINE_8, 3)
tipo[(m > 0) & (cerca_c == 0) & (tipo != CALZADA)] = PASEO          # los demás caminos de ese tipo (subidas a los pasos elevados)
del cerca_c
tipo[(banda_c > 0) & np.isin(tipo, (PASEO, SENDA))] = CESPED
tipo[(banda_p > 0) & ~np.isin(tipo, (CALZADA, APARC))] = PASEO
# el carril-bici de dentro, al sureste, es posterior a 1996 (en la foto solo hay hierba)
nuevo_c = np.zeros((N, N), np.uint8)
for k in range(int(en_s(180, -567) * 2), len(C) - 1):
    cv2.fillConvexPoly(nuevo_c, px(np.array([borde_t[k], borde_t[k + 1], C[k + 1] + v[k + 1] * 24, C[k] + v[k] * 24])), 1, cv2.LINE_8, 3)
tipo[(nuevo_c > 0) & (banda_p == 0) & np.isin(tipo, (SENDA, PASEO, ACERA))] = CESPED
del nuevo_c
# franja de losa clara con los bancos, entre las dos bandas de asfalto; a partir de los árboles grandes, alcorques cada 24 m
bancos_s = [(2.0, en_s(-563.6, 562.5)), (en_s(-524.8, 423.6), en_s(-240.0, 7.0))]
franja_b, alcorque = np.zeros((N, N), np.uint8), np.zeros((N, N), np.uint8)
s_arb = en_s(-333.0, 132.0)
for k in range(len(C) - 1):
    if any(a <= arco[k] < b for a, b in bancos_s):
        es_alc = False                       # los alcorques con arbolillos de la foto son de los noventa
        cv2.fillConvexPoly(alcorque if es_alc else franja_b, px(np.array([C[k] + v[k] * 5.8, C[k + 1] + v[k + 1] * 5.8, C[k + 1] + v[k + 1] * 7.7, C[k] + v[k] * 7.7])), 1, cv2.LINE_8, 3)
tipo[(franja_b > 0) & (tipo == PASEO)] = HORMIGON
tipo[(alcorque > 0) & (tipo == PASEO)] = TIERRA
# carril para bicicletas (datos/bicis1980.md): la banda de dentro mientras hay franja de bancos; donde el paseo se estrecha para pasar
# bajo el puente, la mitad de tierra adentro, separada con una raya al 44 % del ancho (medido en foto1996, foto2001 y la foto de 1999)
s_fin = bancos_s[1][1]
t_raya = 0.46 + 0.44 * (ancho - 0.46)
t_carril = np.where(arco < s_fin, 7.7, 7.7 + (t_raya - 7.7) * np.clip((arco - s_fin) / 48.0, 0, 1))
banda_b = np.zeros((N, N), np.uint8)
for k in range(len(C) - 1):
    if arco[k] >= bancos_s[0][0]:
        cv2.fillConvexPoly(banda_b, px(np.array([C[k] + v[k] * t_carril[k], C[k + 1] + v[k + 1] * t_carril[k + 1], borde_t[k + 1], borde_t[k]])), 1, cv2.LINE_8, 3)
# Todo el paseo lleva la barandilla de hierro de la foto de 1969. El pretil macizo con nueve farolas al sur del puente (s 1142 a 1660) solo sale en
# fotos de 1999 y 2001: no hay prueba de que estuviera en 1980 y no se pone.
PRETIL, FAROLAS_S = (0.0, 0.0), np.zeros(0)
np.savez(SAL / "_trabajo/paseo.npz", C=C, v=v, arco=arco, ancho=ancho, bancos=np.array(bancos_s), arboles=s_arb, carril=t_carril,
         pretil=np.array(PRETIL), farolas=FAROLAS_S)
PAS_C, PAS_V, PAS_S, PAS_A = C, v, arco, ancho                # más abajo se reutilizan esos nombres
agua_g = grande(agua)
tipo[muelles & ~mar & np.isin(tipo, (CESPED, TIERRA))] = HORMIGON
tipo[mar & ~agua_g] = ROCA
tipo[mar & ~agua_g & mascara(polis_de("muelles", lambda p: p.get("sub_code") == "280000"))] = HORMIGON      # muelle viejo; el espigón (281000) es de roca
# la calita junto al puente es de arena: lo que hay entre el murete, el espigón y el muelle
espigon = mascara(polis_de("muelles", lambda p: p.get("sub_code") == "281000"))
cala = mar & ~agua_g & ~espigon
cala = cv2.morphologyEx(cala.astype(np.uint8), cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (45, 45))) > 0
tipo[cala & (tipo == ROCA)] = TIERRA
print("arena de la calita", round(float((cala & (tipo == TIERRA)).sum()) * R * R), "m2", flush=True)
del espigon, cala
tipo[agua_g] = AGUA

# cota del firme: la del terreno en medio del paseo, alisada a lo largo (junto al muro el modelo del terreno se hunde hacia el agua)
en_medio = 2.2 + (ancho - 3.0)[:, None] * np.linspace(0, 1, 9)[None]
zp = np.median(S[celda(C[:, None] + v[:, None] * en_medio[..., None], 0.5)], axis=1)
zp = ndimage.gaussian_filter1d(ndimage.median_filter(zp, 81, mode="nearest"), 24, mode="nearest")
iy, ix = np.nonzero(ndimage.binary_dilation(banda_p[::2, ::2] > 0, iterations=8))
q = np.column_stack([xs[ix], ys[iy]])
_, k = cKDTree(C).query(q)
tq = ((q - C[k]) * v[k]).sum(1)
f = np.clip((tq - ancho[k]) / 3.0, 0, 1)
f = np.where(tq < -1.2, 1, f * f * (3 - 2 * f))
S[iy, ix] = S[iy, ix] * f + (zp[k] + 0.012 * np.clip(tq, -1.2, 18)) * (1 - f)
print("paseo: ancho", np.percentile(ancho, [5, 50, 95]).round(1), "cota", np.percentile(zp, [5, 50, 95]).round(2), flush=True)
baranda_eje = ndimage.gaussian_filter1d(C - v * 0.46, 2, axis=0, mode="nearest")
firme_p = ndimage.binary_dilation(banda_p[::2, ::2] > 0, iterations=1)
zfirme = S.copy()
del m, banda_p, banda_c, iy, ix, q, k, tq, f, fk, mar

# suprimir manchas diminutas de la clasificación por foto
for c in (CESPED, TIERRA, HORMIGON, ROCA):
    m = (tipo == c).astype(np.uint8)
    k, et, est, _ = cv2.connectedComponentsWithStats(m, connectivity=4)
    chico = est[:, cv2.CC_STAT_AREA] * R * R < 30
    chico[0] = False
    malo = chico[et]
    if malo.any():
        _, (iy, ix) = ndimage.distance_transform_edt(malo, return_indices=True)
        tipo[malo] = tipo[iy[malo], ix[malo]]
del et, m

# ---------------------------------------------------------------- alturas finales
tm = tipo[::2, ::2]


def alisar(donde, sigma, tope, sigue=0.0):
    """Media gaussiana solo entre celdas de `donde`; los desniveles de verdad (más de `tope`) se quedan. `sigue`: metros en que lo de al lado acompaña."""
    global S
    w = ndimage.gaussian_filter(donde.astype(np.float32), sigma / 0.5)
    a = ndimage.gaussian_filter(np.where(donde, S, 0), sigma / 0.5) / np.maximum(w, 1e-4)
    d = np.where(donde, (a - S) * np.exp(-((a - S) / tope) ** 2), 0).astype(np.float32)
    if sigue:
        w = ndimage.gaussian_filter(donde.astype(np.float32), 3)
        x = ndimage.gaussian_filter(d, 3) / np.maximum(w, 1e-3)
        lejos_ = ndimage.distance_transform_edt(~donde) * 0.5
        d = np.where(donde, d, x * np.clip(1 - lejos_ / sigue, 0, 1))
    S = (S + d).astype(np.float32)
    return float(np.abs(d[donde]).max()), float(np.sqrt((d[donde] ** 2).mean()))


# el modelo del terreno trae rellenos a triángulos bajo los pasos elevados y restos de coches: el asfalto se alisa a lo largo
via = np.isin(tm, (CALZADA, APARC, MEDIANA))
print("calzadas alisadas", [alisar(via, 6.0, 0.8, 4.0) for _ in range(2)], flush=True)
print("taludes alisados", alisar(np.isin(tm, (CESPED, TIERRA)), 2.5, 1.0), flush=True)
del via
# bajo el paso de la 92 no hay aceras, y el terreno no asoma por el tablero
gx, gy = np.meshgrid(xs, ys)
dentro, t92, w92 = en_p92(gx, gy, 0.6)
for clave, lado in (("z0", (P92["t0"] - 5, P92["t0"] - 1)), ("z1", (P92["t1"] + 1, P92["t1"] + 5))):
    P92[clave] = float(np.median(S[(t92 > lado[0]) & (t92 < lado[1]) & (np.abs(w92) < 8)]))
z92 = np.interp(t92, [P92["t0"], P92["t1"]], [P92["z0"], P92["z1"]])
interior = dentro & (t92 > P92["t0"] + 0.6) & (t92 < P92["t1"] - 0.6)
S = np.where(interior, np.minimum(S, z92 - 1.6), S)
quita = interior & ((tm == ACERA) | ((tm == CALZADA) & (S > P92["z0"] - 4.5)))
tm = np.where(quita, CESPED, tm)
tipo[np.repeat(np.repeat(quita, 2, 0), 2, 1)] = CESPED
print("paso de la 92: cotas", round(P92["z0"], 2), round(P92["z1"], 2), flush=True)
esc = tm == ROCA
S = np.where(esc & ~firme_p, np.minimum(S, -0.35 + d_agua * 0.55), S)
S = np.where(agua & ~firme_p, -np.minimum(0.4 + d_tierra * 0.45, 3.5), S).astype(np.float32)
S = np.where(firme_p & (esc | agua | (S < zfirme - 0.25)), zfirme, S).astype(np.float32)
del zfirme
bajo = np.isin(tm, (CALZADA, APARC, AGUA, ROCA))
ZF = (S + np.where(bajo, 0, 0.15)).astype(np.float32)

# tablero del puente en arco propio
puente = None
if mio:
    a = mio[0][0]
    (cx, cy), (w, h), ang = cv2.minAreaRect(a.astype(np.float32))
    caja = cv2.boxPoints(((cx, cy), (w, h), ang))
    lados = [caja[(i + 1) % 4] - caja[i] for i in range(4)]
    largo = lados[0] if np.linalg.norm(lados[0]) > np.linalg.norm(lados[1]) else lados[1]
    u = largo / np.linalg.norm(largo)
    t = (a - [cx, cy]) @ u
    ext = [np.array([cx, cy]) + u * t.min(), np.array([cx, cy]) + u * t.max()]
    zz = []
    for e in ext:
        g = e + (e - [cx, cy]) / np.linalg.norm(e - [cx, cy]) * np.linspace(0, 8, 9)[:, None]
        zz.append(float(T(g[:, 0], g[:, 1]).max()))
    base_z = float(np.percentile(T(a[:, 0], a[:, 1]), 0))
    zz = [max(z, base_z + 5.0) if z < base_z + 4.0 else z for z in zz]
    puente = {"anillo": a.tolist(), "c": [float(cx), float(cy)], "u": u.tolist(), "t0": float(t.min()), "t1": float(t.max()),
              "z0": zz[0], "z1": zz[1]}

# en la máscara publicada los edificios van aparte
tipo_pub = tipo.copy()
ed = [q for p, g in geo.capa("edificios") for q in geo.anillos(g)]
m_ed = mascara(ed)
tipo_pub[m_ed & (tipo != CALZADA)] = EDIFICIO
ZP = ZF.copy()
if puente:
    mp = mascara(mio)[::2, ::2]
    iy, ix = np.nonzero(mp)
    t = (xs[ix] - puente["c"][0]) * puente["u"][0] + (ys[iy] - puente["c"][1]) * puente["u"][1]
    ZP[iy, ix] = np.interp(t, [puente["t0"], puente["t1"]], [puente["z0"], puente["z1"]])
tp = tipo_pub[::2, ::2].copy()
dentro, t92, w92 = en_p92(gx, gy)
anden = np.abs(w92) > P92["w"] - P92["acera"]
ZP = np.where(dentro, z92 + np.where(anden, 0.15, 0), ZP).astype(np.float32)
tp[dentro] = np.where(anden, ACERA, CALZADA)[dentro]
np.savez_compressed(SAL / "altura.npz", z=ZP, bajo=ZF, tipo=tp, x0=-L, y1=L, paso=0.5, nombres=np.array(NOMBRES))
print("altura.npz listo", flush=True)
del m_ed, tipo_pub, ZP, tp, gx, gy, dentro, t92, w92, z92, interior, quita, anden

def partir(q, paso):
    out = [q[0]]
    for i in range(len(q) - 1):
        k = max(1, int(math.ceil(np.linalg.norm(q[i + 1] - q[i]) / paso)))
        out += [q[i] + (q[i + 1] - q[i]) * (j / k) for j in range(1, k + 1)]
    return np.array(out)


# ---------------------------------------------------------------- contornos entre zonas (red de cadenas)
ZONA = np.array([0, 1, 2, 2, 3, 4, 2, 1, 5, 2, 6, 2, 2, 7], np.uint8)
# la Belt Parkway y sus ramales eran de losa de hormigón clara; el tramo recién asfaltado en 1980 iba de (-370, 250) a (-165, -15), sentido noroeste
claro = np.zeros((N, N), np.uint8)
ejes_losa = []
for p, l in ejes:
    n_v = p.get("full_street_name") or ""
    if p["rw_type"] == "2" and n_v == "BELT PKWY":
        lin(claro, l, 21.0, 1)
        ejes_losa.append((partir(l, 2.0), LE.BELT))
    elif p["rw_type"] == "9" and n_v.startswith("BELT PARKWAY"):
        lin(claro, l, 9.0, 1)
        ejes_losa.append((partir(l, 2.0), 1))
negro = np.zeros((N, N), np.uint8)
for p, l in ejes:                      # la calzada de tierra adentro (tf hacia el noroeste)
    if p["rw_type"] == "2" and p.get("full_street_name") == "BELT PKWY":
        medio_l = l[len(l) // 2]
        q = partir(l, 2.0)
        d_mar = d_agua[celda(q, 0.5)]
        q = q[(q[:, 1] < 250) & (q[:, 1] > -15) & (q[:, 0] < -150) & (q[:, 0] > -375)]
        if len(q) > 3:
            otra = min((np.median(d_agua[celda(k[(k[:, 1] < 250) & (k[:, 1] > -15) & (k[:, 0] < -150)], 0.5)]) for k, _ in ejes_losa
                        if ((k[:, 1] < 250) & (k[:, 1] > -15) & (k[:, 0] < -150)).sum() > 3), default=0)
            if np.median(d_agua[celda(q, 0.5)]) > otra + 4:
                lin(negro, q, 13.0, 1)
claro = (claro > 0) & (tipo == CALZADA) & (negro == 0)
claro = cv2.morphologyEx(claro.astype(np.uint8), cv2.MORPH_OPEN, np.ones((9, 9), np.uint8)) > 0
print("losa de autopista", round(float(claro.sum()) * R * R), "m2; asfalto nuevo", round(float((negro > 0).sum()) * R * R), "m2", flush=True)
zon = np.where(claro, np.uint8(8), ZONA[tipo])
zon[(banda_b > 0) & (tipo == PASEO)] = 9                    # carril para bicicletas
print("carril para bicicletas", round(float((zon == 9).sum()) * R * R), "m2", flush=True)
del negro
a, b = np.nonzero(zon[:, 1:] != zon[:, :-1])          # arista vertical en x=b+1, de y=a a a+1
c, d = np.nonzero(zon[1:, :] != zon[:-1, :])          # arista horizontal en y=c+1, de x=d a d+1
W = N + 1
e0 = np.concatenate([a * W + b + 1, (c + 1) * W + d])
e1 = np.concatenate([(a + 1) * W + b + 1, (c + 1) * W + d + 1])
ady = {}
for i, j in zip(e0.tolist(), e1.tolist()):
    ady.setdefault(i, []).append(j)
    ady.setdefault(j, []).append(i)
visto = set()
cadenas = []


def andar(ini, sig):
    ch = [ini, sig]
    visto.add((ini, sig) if ini < sig else (sig, ini))
    while len(ady[ch[-1]]) == 2 and ch[-1] != ini:
        a0, a1 = ady[ch[-1]]
        s = a1 if a0 == ch[-2] else a0
        k = (ch[-1], s) if ch[-1] < s else (s, ch[-1])
        if k in visto:
            break
        visto.add(k)
        ch.append(s)
    return ch


for v, vs in ady.items():
    if len(vs) != 2:
        for s in vs:
            if ((v, s) if v < s else (s, v)) not in visto:
                cadenas.append(andar(v, s))
for v, vs in ady.items():
    for s in vs:
        if ((v, s) if v < s else (s, v)) not in visto:
            cadenas.append(andar(v, s))
del ady, visto


def simplificar(ch, eps):
    q = np.array([(k % W, k // W) for k in ch], np.float32)
    if len(q) > 2 and ch[0] == ch[-1]:
        m = len(q) // 2
        s = np.vstack([cv2.approxPolyDP(q[:m + 1], eps, False)[:, 0], cv2.approxPolyDP(q[m:], eps, False)[1:, 0]])
    else:
        s = cv2.approxPolyDP(q, eps, False)[:, 0]
    return np.column_stack([-L + s[:, 0] * R, L - s[:, 1] * R])


def borde_carril(s):
    """Punto de la raya blanca del carril para bicicletas a s metros del comienzo del paseo."""
    t = float(np.interp(s, PAS_S, t_carril))
    return np.array([np.interp(s, PAS_S, PAS_C[:, i]) + np.interp(s, PAS_S, PAS_V[:, i]) * t for i in (0, 1)])


def clavar(q, guia, tol=1.9):
    """Cambia los tramos de q que van pegados a la guía por los puntos de la propia guía. Las puntas de q no se mueven: son de otras líneas."""
    d, k = cKDTree(guia).query(q)
    sal, i, n, puestos = [], 0, len(q), 0
    while i < n:
        j = i
        while d[i] < tol and j + 1 < n and d[j + 1] < tol:
            j += 1
        a, b = int(k[i]), int(k[j])
        if j > i and abs(a - b) > 2:
            t = guia[min(a, b):max(a, b) + 1]
            t = t if a < b else t[::-1]
            sal += ([q[0]] if i == 0 else []) + list(t[int(i == 0):len(t) - int(j == n - 1)]) + ([q[-1]] if j == n - 1 else [])
            puestos += len(t)
        else:
            sal += list(q[i:j + 1])
        i = j + 1
    return np.array(sal), puestos


# Bordes del paseo por su trazado exacto. Con la línea del ráster simplificada (hasta 0,85 m) el verde asomaba por fuera de la raya, el firme se
# hundía a ondas al pie del murete (el vértice caía en la escollera) y el borde con el césped salía quebrado
DE_PASEO = {9, int(ZONA[PASEO]), int(ZONA[HORMIGON])}
GUIAS = [("raya", np.array([borde_carril(s) for s in np.arange(s_fin, float(PAS_S[-1]), 2.5)]), {9}, {int(ZONA[PASEO])}),
         ("murete", (PAS_C - PAS_V * 0.95)[::5], DE_PASEO, {int(ZONA[ROCA]), int(ZONA[AGUA])}),
         ("cesped", (PAS_C + PAS_V * PAS_A[:, None])[::5], {9, int(ZONA[PASEO])}, {int(ZONA[CESPED]), int(ZONA[TIERRA])})]
clavados = {n: 0 for n, *_ in GUIAS}


def linea(ch):
    """Borde de zona simplificado; los del paseo, clavados a su guía."""
    (f0, c0), (f1, c1) = divmod(ch[0], W), divmod(ch[1], W)
    f, c = min(f0, f1), min(c0, c1)
    par = [int(zon[f, c - 1]), int(zon[f, c])] if c0 == c1 else [int(zon[f - 1, c]), int(zon[f, c])]
    q = simplificar(ch, 1.7)
    for n, guia, x, y in GUIAS:
        if (par[0] in x and par[1] in y) or (par[1] in x and par[0] in y):
            q, puestos = clavar(q, guia)
            clavados[n] += puestos
    return partir(q, 9.0)


lineas_cdt = [linea(ch) for ch in cadenas]
print("bordes del paseo clavados a su trazado:", clavados, flush=True)
lejos = {}
for nivel, eps, paso, minimo, malla in ((1, 4.5, 18.0, 30, 17.0), (2, 9.0, 36.0, 90, 30.0)):
    ll = [partir(simplificar(ch, eps), paso) for ch in cadenas if len(ch) >= minimo]
    g = np.arange(-L, L + 0.01, malla)
    X, Y = np.meshgrid(g, g)
    lejos[f"lineas{nivel}"] = np.vstack(ll)
    lejos[f"largos{nivel}"] = np.array([len(q) for q in ll])
    lejos[f"puntos{nivel}"] = np.column_stack([X.ravel(), Y.ravel()])
print("cadenas", len(lineas_cdt), "vértices", sum(len(q) for q in lineas_cdt), flush=True)

# líneas interiores del bordillo (0,18 m hacia el lado alto)
zl = (tipo == CALZADA) | (tipo == APARC)
alto = (~zl) & (tipo != AGUA) & (tipo != ROCA)
bord = []
for q in lineas_cdt:
    if len(q) < 2:
        continue
    d = q[1:] - q[:-1]
    ln = np.linalg.norm(d, axis=1)
    i = int(np.argmax(ln))
    nrm = np.array([-d[i, 1], d[i, 0]]) / max(ln[i], 1e-6)
    m0 = (q[i] + q[i + 1]) / 2

    def en(m, p):
        ix, iy = int((p[0] + L) / R), int((L - p[1]) / R)
        return bool(m[min(max(iy, 0), N - 1), min(max(ix, 0), N - 1)])

    lado = 0
    for s in (1, -1):
        if en(zl, m0 - nrm * s * 0.6) and en(alto, m0 + nrm * s * 0.6):
            lado = s
    if not lado or ln.sum() < 1.0:
        continue
    ns = np.column_stack([-d[:, 1], d[:, 0]]) / np.maximum(ln, 1e-6)[:, None] * lado
    nv = np.vstack([ns[:1], ns]) + np.vstack([ns, ns[-1:]])
    nv /= np.maximum(np.linalg.norm(nv, axis=1), 0.5)[:, None]
    bord.append(q + nv * 0.2)
del zl, alto

# ---------------------------------------------------------------- puntos interiores
pend = np.hypot(*np.gradient(S, 0.5))
pts = []
for paso, cond in ((7.0, None), (2.5, 0.17)):
    g = np.arange(-L, L + 0.01, paso) if cond is None else np.arange(-L + 1.1, L, paso)
    X, Y = np.meshgrid(g, g)
    ix = np.clip(((X + L) / 0.5).astype(int), 0, M - 1)
    iy = np.clip(((L - Y) / 0.5).astype(int), 0, M - 1)
    ok = (~agua[iy, ix]) | (d_tierra[iy, ix] < 14)
    if cond is not None:
        ok &= (pend[iy, ix] > cond) & ~agua[iy, ix]
    else:
        X = X + np.where((np.abs(X) < L - 1) & (np.abs(Y) < L - 1), rng.uniform(-1, 1, X.shape), 0)
        ok = ok | (X % 28 < 7) & (Y % 28 < 7)
    pts.append(np.column_stack([X[ok], Y[ok]]))
pts = np.vstack(pts)
print("puntos", len(pts), flush=True)
del pend

# ---------------------------------------------------------------- ángulo de las calles (para juntas y texturas)
seg_p, seg_a = [], []
for p, l in ejes:
    q = partir(l, 3.0)
    if len(q) < 2:
        continue
    d = np.gradient(q, axis=0)
    seg_p.append(q)
    seg_a.append(np.arctan2(d[:, 1], d[:, 0]))
seg_p, seg_a = np.vstack(seg_p), np.concatenate(seg_a)
ga = np.arange(-L + 2, L, 4.0)
X, Y = np.meshgrid(ga, ga)
_, i = cKDTree(seg_p).query(np.column_stack([X.ravel(), Y.ravel()]))
# de 6 en 6 grados y módulo 90: las losas cuadradas no cambian de junta a cada triángulo
paso_a = math.radians(6)
angulo = np.mod(np.round(np.mod(seg_a[i], math.pi / 2) / paso_a) * paso_a, math.pi / 2).reshape(X.shape)
angulo = ndimage.median_filter(angulo, 9).astype(np.float32)

# ---------------------------------------------------------------- tinte de baja frecuencia
f2 = cv2.GaussianBlur(cv2.medianBlur(rgb, 15), (0, 0), 3).astype(np.float32) / 255
lineal = np.where(f2 <= 0.04045, f2 / 12.92, ((f2 + 0.055) / 1.055) ** 2.4)
lum = lineal @ np.array([0.2126, 0.7152, 0.0722], np.float32)
tm = tipo[::2, ::2]
tinte = np.ones((M, M, 3), np.float32)
for c in range(1, 14):
    m = tm == c
    if m.sum() < 100:
        continue
    lm = np.median(lum[m])
    crom = lineal[m] / np.maximum(lum[m], 1e-4)[:, None]
    cm = np.median(crom, axis=0)
    rel = np.clip((lum[m] / lm) ** 0.45, 0.78, 1.22)
    tinte[m] = rel[:, None] * np.clip((crom / cm) ** 0.35, 0.85, 1.15)
tinte = cv2.GaussianBlur(tinte, (0, 0), 3)
tinte = cv2.resize(tinte, (M // 2, M // 2), interpolation=cv2.INTER_AREA)

# ---------------------------------------------------------------- marcas viales, tapas, parches
blancas, amarillas, tapas, parches = [], [], [], []
m_calz = (tipo == CALZADA)


def en_calzada(p):
    ix = np.clip(((p[..., 0] + L) / R).astype(int), 0, N - 1)
    iy = np.clip(((L - p[..., 1]) / R).astype(int), 0, N - 1)
    return m_calz[iy, ix] & (np.abs(p[..., 0]) < L - 2) & (np.abs(p[..., 1]) < L - 2)


def franja(lista, a, b, ancho):
    """Rectángulo de a a b, solo donde hay calzada, en tramos de 3 m como mucho."""
    d = b - a
    ln = np.linalg.norm(d)
    if ln < 0.05:
        return
    nrm = np.array([-d[1], d[0]]) / ln * ancho / 2
    k = int(math.ceil(ln / 3.0))
    for j in range(k):
        p, q = a + d * (j / k), a + d * ((j + 1) / k)
        quad = np.array([p - nrm, q - nrm, q + nrm, p + nrm])
        if en_calzada(quad).all():
            lista.append(quad)


def medio_ancho(p, n_, maximo=16.0):
    d = np.arange(0, maximo, 0.25)
    ok = en_calzada(p + n_ * d[:, None])
    return float(d[-1] if ok.all() else d[max(0, int(np.argmin(ok)) - 1)])


nodos = {}
for p, l in ejes:
    if p["rw_type"] == "1":
        for k, e in ((0, l[0]), (-1, l[-1])):
            clave = (round(float(e[0]) / 3), round(float(e[1]) / 3))
            nodos.setdefault(clave, []).append((p, l, k))
cruces = []
for v in nodos.values():
    if len(v) >= 3 and len({x[0].get("street_name") for x in v}) >= 2:
        c = np.mean([l[k] for _, l, k in v], axis=0)
        r = max(float(p.get("streetwidth") or 30) for p, _, _ in v) * geo.PIE / 2
        cruces.append((c, r, v))
arbol_cruces = cKDTree(np.array([c for c, _, _ in cruces]))
radios = np.array([r for _, r, _ in cruces])


def en_cruce(p, extra=4.5):
    d, i = arbol_cruces.query(p)
    return d < radios[i] + extra


def muestrear(l, paso):
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(l, axis=0), axis=1))])
    if s[-1] < paso:
        return None, None, 0
    t = np.arange(0, s[-1], paso)
    q = np.column_stack([np.interp(t, s, l[:, 0]), np.interp(t, s, l[:, 1])])
    d = np.gradient(q, axis=0) if len(q) > 1 else np.array([l[-1] - l[0]])
    d /= np.maximum(np.linalg.norm(d, axis=1), 1e-6)[:, None]
    return q, np.column_stack([-d[:, 1], d[:, 0]]), float(s[-1])


def linea(lista, q, n_, desp, ancho, trazo=0, hueco=0, cortar=True):
    """Línea paralela al eje a `desp` metros (positivo = izquierda del sentido del eje)."""
    r = q + n_ * desp
    ok = en_calzada(r)
    if cortar:
        ok &= ~en_cruce(r)
    paso = 1.0
    i = 0
    n_t = int(trazo / paso) or 4
    n_h = int(hueco / paso)
    while i < len(r) - 1:
        j = min(i + n_t, len(r) - 1)
        if ok[i:j + 1].all():
            franja(lista, r[i], r[j], ancho)
        i = j + n_h


for p, l in ejes:
    tipo_via = p["rw_type"]
    if tipo_via not in ("1", "2", "9"):
        continue
    q, n_, largo = muestrear(l, 1.0)
    if q is None or largo < 8:
        continue
    carriles = int(float(p.get("number_travel_lanes") or 1))
    sentido = p.get("trafdir", "TW")
    if tipo_via == "2":
        carriles = LE.carriles_de(p)
        w = next((v["ancho_carril"] for v in vias if v["nombre"] == p.get("full_street_name")), 3.6)
        if sentido == "TF":
            q, n_ = q[::-1], -n_[::-1]
        semi = carriles * w / 2
        linea(amarillas, q, n_, semi, 0.15, cortar=False)
        linea(blancas, q, n_, -semi, 0.15, cortar=False)
        for k in range(1, carriles):
            linea(blancas, q, n_, -semi + w * k, 0.13, 3, 9, cortar=False)
    elif tipo_via == "9":
        if sentido == "TF":
            q, n_ = q[::-1], -n_[::-1]
        linea(amarillas, q, n_, 2.3, 0.14, cortar=False)
        linea(blancas, q, n_, -2.3, 0.14, cortar=False)
    else:
        ancho = float(p.get("streetwidth") or 30) * geo.PIE
        if sentido == "TW" and (carriles >= 2 or ancho > 11):
            linea(amarillas, q, n_, 0.11, 0.11)
            linea(amarillas, q, n_, -0.11, 0.11)
            if carriles >= 4 or ancho > 17:
                for d in (ancho / 4 - 0.3, -ancho / 4 + 0.3):
                    linea(blancas, q, n_, d, 0.11, 3, 6)
        elif sentido != "TW" and carriles >= 2:
            linea(blancas, q, n_, 0.0, 0.11, 3, 6)
    # tapas y parches
    for k in range(int(rng.uniform(5, 30)), len(q), 38):
        p0 = q[k] + n_[k] * rng.uniform(-2.2, 2.2)
        if en_calzada(p0 + np.array([[0.5, 0.5], [-0.5, -0.5]])).all():
            tapas.append(p0)
    for k in range(int(rng.uniform(3, 25)), len(q) - 8, 31):
        t = q[k + 2] - q[k]
        t /= max(np.linalg.norm(t), 1e-6)
        v = np.array([-t[1], t[0]])
        c0 = q[k] + v * rng.uniform(-3.5, 3.5)
        a_, b_ = rng.uniform(1.0, 5.5), rng.uniform(0.6, 1.4)
        quad = np.array([c0 - t * a_ / 2 - v * b_ / 2, c0 + t * a_ / 2 - v * b_ / 2, c0 + t * a_ / 2 + v * b_ / 2,
                         c0 - t * a_ / 2 + v * b_ / 2])
        if en_calzada(quad).all():
            parches.append(quad)

PA = np.load(SAL / "_trabajo/paseo.npz")
for s0, s1, t0, t1 in ((101, 103, 0.8, 5.6), (148, 158, 1.4, 5.7), (218, 234, 1.5, 5.6), (254, 262, 8.4, 11.0), (298, 306, 1.0, 2.7), (362, 371, 1.6, 5.7),
                       (421, 455, 1.4, 5.7), (480, 510, 1.2, 5.6), (569, 576, 2.8, 5.7), (640, 646, 1.0, 3.2), (1112, 1116, 0.6, 5.2), (1395, 1402, 0.8, 4.8), (1612, 1620, 1.4, 4.6)):
    for a in np.arange(s0, s1, 3.0):
        b = min(a + 3.0, s1)
        i, j = int(a * 2), int(b * 2)
        quad = np.array([PA["C"][i] + PA["v"][i] * t0, PA["C"][j] + PA["v"][j] * t0, PA["C"][j] + PA["v"][j] * t1, PA["C"][i] + PA["v"][i] * t1])
        if np.abs(quad).max() < L - 3:
            parches.append(quad)

# pasos de peatones de dos líneas y líneas de detención
puestos = []
for c, r, v in cruces:
    for p, l, k in v:
        q = l if k == 0 else l[::-1]
        s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))])
        if s[-1] < 25:
            continue
        otros = [float(o[0].get("streetwidth") or 30) for o in v if o[0].get("street_name") != p.get("street_name")]
        if not otros:
            continue
        dist = max(otros) * geo.PIE / 2 + 0.6
        pt = lambda t: np.array([np.interp(t, s, q[:, 0]), np.interp(t, s, q[:, 1])])
        u = pt(dist + 3) - pt(dist)
        u /= max(np.linalg.norm(u), 1e-6)
        n_ = np.array([-u[1], u[0]])
        hecho = False
        medio = pt(dist + 1.5)
        if any(np.linalg.norm(medio - q_) < 7.0 for q_ in puestos):
            continue
        puestos.append(medio)
        for t in (dist, dist + 3.0):
            m0 = pt(t)
            if not en_calzada(m0):
                break
            wi, wd = medio_ancho(m0, n_), medio_ancho(m0, -n_)
            if wi + wd < 5 or wi + wd > 28:
                break
            franja(blancas, m0 + n_ * wi, m0 - n_ * wd, 0.3)
            hecho = True
        if hecho:
            sent = p.get("trafdir", "TW")
            llega = sent == "TW" or (sent == "TF" and k == 0) or (sent == "FT" and k == -1)
            if llega:
                m0 = pt(dist + 4.4)
                wi, wd = medio_ancho(m0, n_), medio_ancho(m0, -n_)
                if 5 < wi + wd < 28:
                    # quien llega al cruce circula en sentido -u: su derecha es +n
                    franja(blancas, m0 + n_ * wi, m0 - n_ * wd if sent != "TW" else m0, 0.45)

# pistas de tenis y campos de béisbol
vallas = []        # (a, b, altura)
for a in canchas:
    (cx, cy), (w, h), ang = cv2.minAreaRect(a.astype(np.float32))
    ang = math.radians(ang)
    u, v = np.array([math.cos(ang), math.sin(ang)]), np.array([-math.sin(ang), math.cos(ang)])
    if h > w:
        u, v, w, h = v, u, h, w
    if abs(w - h) < 3 and abs(u[1]) < abs(v[1]):
        u, v = v, u
    c = np.array([cx, cy])
    k = min(1.0, (w - 1) / 23.77, (h - 1) / 10.97)
    lg, an = 23.77 / 2 * k, 10.97 / 2 * k

    def seg(x0, y0, x1, y1, e=0.07):
        p0, p1 = c + u * x0 + v * y0, c + u * x1 + v * y1
        d = p1 - p0
        nrm = np.array([-d[1], d[0]]) / np.linalg.norm(d) * e / 2
        blancas.append(np.array([p0 - nrm, p1 - nrm, p1 + nrm, p0 + nrm]))

    for y0 in (-an, -an * 0.75, an * 0.75, an):
        seg(-lg, y0, lg, y0)
    for x0 in (-lg, lg):
        seg(x0, -an, x0, an, 0.1)
    for x0 in (-lg * 0.54, lg * 0.54):
        seg(x0, -an * 0.75, x0, an * 0.75)
    seg(-lg * 0.54, 0, lg * 0.54, 0)
    vallas.append((c + v * (-an - 0.9), c + v * (an + 0.9), 1.0))          # red
if canchas:
    m = mascara([[a] for a in canchas]).astype(np.uint8)
    m = cv2.dilate(m, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (15, 15)))
    for cn in cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)[0]:
        q = cv2.approxPolyDP(cn, 4, True)[:, 0].astype(float)
        q = np.column_stack([-L + (q[:, 0] + 0.5) * R, L - (q[:, 1] + 0.5) * R])
        for i in range(len(q)):
            if not (i == 0 and len(q) > 3):              # hueco de entrada
                vallas.append((q[i], q[(i + 1) % len(q)], 3.0))
for a in campos:
    q = cv2.approxPolyDP(a.astype(np.float32), 2.5, True)[:, 0]
    mejor, apice = 1e9, None
    cen = a.mean(0)
    for i in range(len(q)):
        u, v = q[i - 1] - q[i], q[(i + 1) % len(q)] - q[i]
        lu, lv = np.linalg.norm(u), np.linalg.norm(v)
        if min(lu, lv) < 7:
            continue
        ang = math.acos(np.clip(u @ v / lu / lv, -1, 1))
        if abs(ang - math.pi / 2) < mejor:
            mejor, apice = abs(ang - math.pi / 2), (q[i], u / lu, v / lv)
    if apice is None:
        continue
    o, u, v = apice
    for d in (u, v):
        e = o + d * 29
        nrm = np.array([-d[1], d[0]]) * 0.05
        blancas.append(np.array([o - nrm, e - nrm, e + nrm, o + nrm]))
    dia = (u + v) / np.linalg.norm(u + v)
    lado = np.array([-dia[1], dia[0]])
    for b in (o + u * 18.3, o + v * 18.3, o + (u + v) * 18.3, o):
        blancas.append(np.array([b - dia * 0.27, b - lado * 0.27, b + dia * 0.27, b + lado * 0.27]))
    atras = o - dia * 4
    vallas += [(atras - lado * 3, atras + lado * 3, 4.5), (atras - lado * 3, atras - lado * 7 + dia * 4, 4.5),
               (atras + lado * 3, atras + lado * 7 + dia * 4, 4.5)]

# carril para bicicletas: raya blanca en el tramo compartido y una bicicleta cada PASO_BICI metros, del derecho y del revés por turno
PASO_BICI, S_PUENTE = 60.0, 1065.0
bici = []


def en_paseo(s, t):
    return np.array([np.interp(s, PAS_S, PAS_C[:, i]) + np.interp(s, PAS_S, PAS_V[:, i]) * t for i in (0, 1)])


s_ult = float(PAS_S[-1])
for s in np.arange(s_fin, s_ult - 2.5, 2.5):
    a, b = (en_paseo(e, float(np.interp(e, PAS_S, t_carril))) for e in (s, s + 2.5))
    lado = np.array([np.interp(s + 1.25, PAS_S, PAS_V[:, i]) for i in (0, 1)]) * 0.05
    q = np.array([a - lado, a + lado, b + lado, b - lado])
    if (np.abs(q) < L - 1.5).all():
        bici.append(q)
raya_n = len(bici)
for k in range(int((bancos_s[0][0] - S_PUENTE) // PASO_BICI), int((s_ult - S_PUENTE) // PASO_BICI) + 1):
    s = S_PUENTE + k * PASO_BICI
    if not bancos_s[0][0] + 4 < s < s_ult - 4:
        continue
    t0_, t1_ = float(np.interp(s, PAS_S, t_carril)), float(np.interp(s, PAS_S, PAS_A))
    medio = (t0_ + t1_) / 2
    d = en_paseo(s + 0.6, medio) - en_paseo(s - 0.6, medio)
    q = bicis.colocar(bicis.simbolo(min(1.5, (t1_ - t0_ - 0.35) / 1.82)), en_paseo(s, medio), d if k % 2 else -d)
    if (np.abs(q) < L - 1.5).all():
        bici += list(q)
print("raya del carril", raya_n, "tramos; bicicletas", (len(bici) - raya_n) // len(bicis.simbolo()), flush=True)

# pista de atletismo del instituto Fort Hamilton (digitalizada sobre foto1996; recorte 540..760 x -80..200 a 0,25 m/px)
ovalo, rayas = [], []
oc = np.array([540 + 630 * 0.25, 200 - 573.5 * 0.25])
oa = np.array([0.316, 0.949])
on = np.array([0.949, -0.316])


def anillo(r, medio=32.0, n=20):
    t = np.linspace(0, math.pi, n)
    arriba = oc + oa * medio + np.outer(np.cos(t), on) * r + np.outer(np.sin(t), oa) * r
    abajo = oc - oa * medio - np.outer(np.cos(t), on) * r - np.outer(np.sin(t), oa) * r
    q = np.vstack([arriba, abajo, arriba[:1]])
    out = [q[0]]
    for i in range(len(q) - 1):
        k = max(1, int(np.linalg.norm(q[i + 1] - q[i]) / 5.0))
        out += [q[i] + (q[i + 1] - q[i]) * j / k for j in range(1, k + 1)]
    return np.array(out)


def banda(lista, r0, r1):
    a, b = anillo(r0), anillo(r1)
    for i in range(min(len(a), len(b)) - 1):
        lista.append([a[i], a[i + 1], b[i + 1], b[i]])


banda(ovalo, 36.8, 41.8)
banda(ovalo, 41.8, 46.8)
for r in np.arange(37.0, 46.8, 1.22):
    banda(rayas, r, r + 0.07)

# muros de los planos: altura = desnivel a los dos lados
muros = []
for p, g in geo.capa("muros"):
    for l in geo.lineas(g):
        q = partir(l, 4.0)
        d = np.gradient(q, axis=0)
        nrm = np.column_stack([-d[:, 1], d[:, 0]]) / np.maximum(np.linalg.norm(d, axis=1), 1e-6)[:, None]
        z1, z2 = T(*(q + nrm * 2.0).T), T(*(q - nrm * 2.0).T)
        zb, za = np.minimum(z1, z2), np.maximum(np.maximum(z1, z2), np.minimum(z1, z2) + 0.9)
        muros.append(np.column_stack([q, zb - 0.3, za + 0.25]))

# barandilla del paseo: sobre el murete oficial, con un punto cada 2,4 m (un tramo de barandilla)
tm = tipo[::2, ::2]
baranda = remuestrear(baranda_eje, 2.4)
baranda = [baranda[(np.abs(baranda) < L - 3.5).all(1)]]
baranda_largos = [len(baranda[0])]
baranda_s = PAS_S[cKDTree(PAS_C).query(baranda[0])[1]]               # recorrido de cada punto: dice dónde hay pretil macizo

# escollera: bloques de piedra a lo largo de la orilla
rocas = []
g = np.arange(-L, L, 2.05)
X, Y = np.meshgrid(g, g)
X = X + rng.uniform(-0.6, 0.6, X.shape)
Y = Y + rng.uniform(-0.6, 0.6, Y.shape)
ix = np.clip(((X + L) / 0.5).astype(int), 0, M - 1)
iy = np.clip(((L - Y) / 0.5).astype(int), 0, M - 1)
ok = (tm[iy, ix] == ROCA) | (agua[iy, ix] & (d_tierra[iy, ix] < 1.6))
ok &= (np.abs(X) < L - 1) & (np.abs(Y) < L - 1)
for x, y, z in zip(X[ok], Y[ok], S[iy[ok], ix[ok]]):
    rocas.append([x, y, float(max(z, -0.9)), rng.uniform(0, 360), rng.uniform(0.65, 1.35), int(rng.integers(3))])


def arr(l, forma):
    return np.array(l, np.float32) if l else np.zeros((0,) + forma, np.float32)


largo_l = np.array([len(q) for q in lineas_cdt + bord])
gy, gx = np.gradient(ndimage.gaussian_filter(S, 1.6), 0.5)
relieve = np.stack([gx, -gy], -1).astype(np.float16)            # dz/dx y dz/dy (y = norte)
np.savez_compressed(
    SAL / "_trabajo/trabajo.npz",
    lineas=np.vstack(lineas_cdt + bord).astype(np.float64), largos=largo_l, puntos=pts, tipo=tipo, S=S, angulo=angulo,
    tinte=tinte, blancas=arr(blancas, (4, 2)), bici=arr(bici, (4, 2)), pretil=np.array(PRETIL), amarillas=arr(amarillas, (4, 2)), parches=arr(parches, (4, 2)),
    tapas=arr(tapas, (2,)), **lejos, piscinas=arr(piscinas, (4, 2)), rojas=arr(tenis_rojo, (4, 2)), ovalo=arr(ovalo, (4, 2)), rayas=arr(rayas, (4, 2)),
    cerca=np.packbits(cv2.dilate(((tipo == CALZADA) | (tipo == APARC)).astype(np.uint8), np.ones((3, 3), np.uint8)) > 0), vallas=arr([[a[0], a[1], b[0], b[1], h] for a, b, h in vallas], (5,)),
    muros=np.vstack(muros).astype(np.float32), muros_largos=np.array([len(m) for m in muros]),
    baranda=np.vstack(baranda) if baranda else np.zeros((0, 2)), baranda_largos=np.array(baranda_largos, int), baranda_s=baranda_s, rocas=arr(rocas, (6,)), puente=np.array(json.dumps(puente)), paso92=np.array(json.dumps(P92)),
    relieve=relieve, contornos=len(lineas_cdt), zona=zon, claro=np.packbits(claro), ejes_losa=np.vstack([q for q, _ in ejes_losa]),
    ejes_largos=np.array([len(q) for q, _ in ejes_losa]), ejes_carriles=np.array([k for _, k in ejes_losa]))
print("blancas", len(blancas), "amarillas", len(amarillas), "tapas", len(tapas), "parches", len(parches), "vallas", len(vallas),
      "baranda", baranda_largos, "rocas", len(rocas), "puente", puente and (puente["z0"], puente["z1"]))
Image.fromarray(np.array([[70, 90, 120], [60, 60, 65], [190, 190, 180], [0, 0, 0], [90, 130, 60], [180, 145, 100],
                          [150, 150, 150], [95, 95, 105], [160, 140, 120], [120, 200, 120], [120, 100, 90], [170, 80, 60],
                          [60, 140, 110], [220, 200, 160]], np.uint8)[tipo[::3, ::3]]).save(geo.RAIZ / "renders/suelo_tipos.png")
