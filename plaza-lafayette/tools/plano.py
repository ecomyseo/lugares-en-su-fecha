"""Plano medido de la plaza (suelo, árboles, farolas y monumentos) para darle el visto bueno antes de modelar.

Uso: python -I plano.py <plaza.json> <ciudad.json> <calcos3d.json> <capas.npz> <nube.npz> <carpeta_ciudad> <plano.json>
     <carpeta_imagenes>
Escribe plano.json (cada elemento con su posición, medida y fuente) y dos imágenes: plano.png y plano_sobre_foto.png.
"""
import json
import math
import sys

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage
from scipy.interpolate import griddata
from scipy.spatial import cKDTree

Image.MAX_IMAGE_PIXELS = None
plaza, ciudad, calcos, capas, nube, ciudad_dir, salida, imagenes = sys.argv[1:9]
D = json.load(open(plaza, encoding="utf-8"))
C = json.load(open(ciudad, encoding="utf-8"))
CALCOS = json.load(open(calcos, encoding="utf-8"))
Z = np.load(capas)
P = np.load(nube)
MEDIO, PASO = float(Z["medio"]), float(Z["paso"])
N = Z["cota"].shape[0]
CHM, BRILLO, BAJO, VISTO = Z["chm"], Z["brillo"], Z["bajo"], Z["visto"]
X0, X1, Y0, Y1 = -90.0, 90.0, -95.0, 90.0          # recorte del plano
ESC = 14


def celda(x, y):
    return int(np.clip((MEDIO - y) / PASO, 0, N - 1)), int(np.clip((x + MEDIO) / PASO, 0, N - 1))


def mascara(poligonos, huecos=()):
    im = Image.new("L", (N, N), 0)
    d = ImageDraw.Draw(im)
    a_px = lambda p: [((x + MEDIO) / PASO, (MEDIO - y) / PASO) for x, y in p]
    for p in poligonos:
        d.polygon(a_px(p), fill=1)
    for p in huecos:
        d.polygon(a_px(p), fill=0)
    return np.asarray(im).astype(bool)


def contornos(m, minimo=4.0, suaviza=0.25):
    """Polígonos (en metros) de una máscara de la rejilla: [(exterior, [huecos])]."""
    cs, jer = cv2.findContours(m.astype(np.uint8), cv2.RETR_CCOMP, cv2.CHAIN_APPROX_SIMPLE)
    if jer is None:
        return []
    a_m = lambda c: [[round(float(u) * PASO - MEDIO, 2), round(MEDIO - float(v) * PASO, 2)]
                     for u, v in cv2.approxPolyDP(c, suaviza / PASO, True)[:, 0]]
    res = []
    for i, c in enumerate(cs):
        if jer[0][i][3] >= 0 or cv2.contourArea(c) * PASO * PASO < minimo:
            continue
        hijos = [a_m(cs[k]) for k in range(len(cs)) if jer[0][k][3] == i and cv2.contourArea(cs[k]) * PASO * PASO >= minimo]
        ext = a_m(c)
        if len(ext) >= 3:
            res.append((ext, [h for h in hijos if len(h) >= 3]))
    return res


# ---------------------------------------------------------------- calzada oficial
cal = cv2.imread(f"{ciudad_dir}/calzada.png", cv2.IMREAD_UNCHANGED)
via = (cal[..., 3] > 128).astype(np.uint8)                       # 10 px/m, ±200 m
k0 = int((200 - MEDIO) * 10)
via = via[k0:k0 + int(2 * MEDIO * 10), k0:k0 + int(2 * MEDIO * 10)]
CALZADA = cv2.resize(via, (N, N), interpolation=cv2.INTER_AREA).astype(bool)
EDIFICIOS = mascara([e["puntos"] for e in D["edificios"]])

# ---------------------------------------------------------------- círculos de los monumentos, medidos en el láser
X, Y, ZZ, CL, I = P["x"], P["y"], P["z"], P["cl"], P["inten"]
CIRCULOS = []
for nombre, (cx, cy), pav_fijo in (("Clay", (0.0, 0.0), None), ("McDonogh", (-42.6, 10.5), 7.6), ("Franklin", (43.0, -9.2), 7.8)):
    cerca = (np.abs(X - cx) < 14) & (np.abs(Y - cy) < 14) & (CL == 2)
    x_, y_, z_, i_ = X[cerca], Y[cerca], ZZ[cerca], I[cerca]
    for _ in range(4):
        d = np.hypot(x_ - cx, y_ - cy)
        base = np.median(z_[(d > 9) & (d < 13)])
        w = np.clip(z_ - base - 0.25, 0, None) * (d < 6.0)
        cx, cy = float((x_ * w).sum() / w.sum()), float((y_ * w).sum() / w.sum())
    d = np.hypot(x_ - cx, y_ - cy)
    base = np.median(z_[(d > 9) & (d < 13)])
    anillos = [(r, float(np.median(z_[(d >= r) & (d < r + .25)]) - base), float(np.median(i_[(d >= r) & (d < r + .25)])))
               for r in np.arange(1.5, 12, .25) if ((d >= r) & (d < r + .25)).sum() > 3]
    monticulo = next(r for r, z, _ in anillos if z < 0.12)
    pavimento = pav_fijo or next(r for r, _, b in anillos if r > monticulo + 1 and b > 800)
    CIRCULOS.append({"nombre": nombre, "x": round(cx, 2), "y": round(cy, 2), "radio_parterre": round(float(monticulo), 2),
                     "radio_paseo": round(float(pavimento), 2), "alto_parterre": round(float(max(z for _, z, _ in anillos)), 2)})
for c in CIRCULOS:
    print("CÍRCULO", c)

# ---------------------------------------------------------------- acera, interior del parque y sendas
perimetro = next(c["puntos"] for c in D["calles"] if c["tipo"] == "footway" and len(c["puntos"]) >= 9
                 and max(p[0] for p in c["puntos"]) > 55 and min(p[0] for p in c["puntos"]) < -55)
# manzana del parque = lo que queda dentro de los bordillos; la acera tiene un ancho por lado, visto en las fotos
etq_manzana, _ = ndimage.label(~CALZADA)
MANZANA = etq_manzana == etq_manzana[celda(0.0, 0.0)]
A_BORDILLO = ndimage.distance_transform_edt(~CALZADA) * PASO
esquinas = np.array(D["parque"][:4])                       # lados en orden: norte, oeste, sur, este
gy, gx = np.mgrid[0:N, 0:N]
gx, gy = gx * PASO - MEDIO + PASO / 2, MEDIO - gy * PASO - PASO / 2
a_lado = []
for k in range(4):
    p, q = esquinas[k], esquinas[(k + 1) % 4]
    v = q - p
    s = np.clip(((gx - p[0]) * v[0] + (gy - p[1]) * v[1]) / (v @ v), 0, 1)
    a_lado.append(np.hypot(gx - p[0] - s * v[0], gy - p[1] - s * v[1]))
ANCHO_ACERA = np.array((3.5, 5.5, 3.2, 4.0))[np.argmin(a_lado, axis=0)]
INTERIOR = MANZANA & (A_BORDILLO > ANCHO_ACERA)


def medir_ancho(puntos):
    """Anchura de la senda donde hay césped abierto a los lados: en el láser la senda es oscura y el césped claro."""
    anchos, desvios = [], []
    for a, b in zip(puntos, puntos[1:]):
        a, b = np.array(a), np.array(b)
        largo = np.linalg.norm(b - a)
        if largo < 0.5:
            continue
        t = (b - a) / largo
        n = np.array((-t[1], t[0]))
        for s in np.arange(0.5, largo, 1.0):
            o = a + t * s
            if CHM[celda(*o)] > 2.5:
                continue
            desp = np.arange(-4.0, 4.01, 0.2)
            val = np.array([BRILLO[celda(*(o + n * k))] for k in desp])
            ver = np.array([VISTO[celda(*(o + n * k))] for k in desp])
            centro = np.abs(desp) <= 1.2
            hierba = float(np.median(val[np.abs(desp) >= 2.6]))
            if ver.min() < 0.01 or val[centro].min() > 800 or hierba < 850:
                continue
            corte = (val[centro].min() + hierba) / 2           # a media altura entre senda y césped
            i0 = i1 = int(np.where(centro)[0][val[centro].argmin()])
            while i0 > 0 and val[i0 - 1] < corte:
                i0 -= 1
            while i1 < len(val) - 1 and val[i1 + 1] < corte:
                i1 += 1
            if i0 == 0 or i1 == len(val) - 1:
                continue
            anchos.append((i1 - i0 + 1) * 0.2)
            desvios.append((desp[i0] + desp[i1]) / 2)
    if len(anchos) < 4:
        return None, None, len(anchos)
    return float(np.median(anchos)), float(np.median(desvios)), len(anchos)


SENDAS = []
for c in D["calles"]:
    p = np.array(c["puntos"])
    if c["tipo"] != "footway" or c["puntos"] == perimetro or np.abs(p).max() > 75:
        continue
    centro = p.mean(axis=0)
    if len(p) > 9 and any(np.hypot(*(centro - (m["x"], m["y"]))) < 3 for m in CIRCULOS):
        continue                       # los anillos ya salen de la medida de los círculos
    ancho, desvio, n = medir_ancho(c["puntos"])
    SENDAS.append({"puntos": [[round(float(u), 2), round(float(v), 2)] for u, v in c["puntos"]],
                   "ancho": None if ancho is None else round(ancho, 2), "muestras": n,
                   "desvio": None if desvio is None else round(desvio, 2)})
medidos = [s["ancho"] for s in SENDAS if s["ancho"]]
tipico = round(float(min(np.median(medidos), 2.0)), 2)
for s in SENDAS:
    s["medida"] = s["ancho"] is not None
    s["ancho"] = s["ancho"] or tipico
    if s["desvio"] is not None and abs(s["desvio"]) > 0.35:        # se centra sobre lo que mide el láser
        p = np.array(s["puntos"])
        t = np.gradient(p, axis=0)
        t /= np.linalg.norm(t, axis=1)[:, None]
        s["puntos"] = (p + np.column_stack((-t[:, 1], t[:, 0])) * s["desvio"]).round(2).tolist()
    print("SENDA", s["puntos"][0], "->", s["puntos"][-1], "ancho", s["ancho"], "medida" if s["medida"] else "supuesta", s["desvio"])
# paseo que baja del círculo de McDonogh: no está en OpenStreetMap, trazado sobre la foto aérea
SENDAS.append({"puntos": [[-45.0, 4.5], [-46.8, -8.0]], "ancho": 3.0, "muestras": 0, "desvio": None, "medida": False})

# ---------------------------------------------------------------- árboles
ES = {"Southern Live Oak": ("Roble vivo", 12.0, (60, 140, 60)), "American Sycamore": ("Plátano americano", 10.0, (170, 190, 60)),
      "Texas Red Oak; Nuttall Oak": ("Roble Nuttall", 9.0, (40, 110, 90)), "Cherrybark Oak": ("Roble rojo", 9.0, (90, 100, 40)),
      "Southern Magnolia": ("Magnolia", 6.0, (170, 60, 150)), "Yaupon": ("Acebo yaupón", 3.5, (90, 90, 200)),
      "Hybrid Holly Species": ("Acebo híbrido", 3.0, (0, 150, 190)), "Dahoon Holly": ("Acebo dahoon", 3.0, (0, 160, 140)),
      "Crape Myrtle (including hybrids)": ("Árbol de Júpiter", 3.0, (220, 90, 140)),
      "Ornamental Pear": ("Peral ornamental", 5.0, (200, 170, 0)), "Chinese Elm": ("Olmo chino", 6.0, (120, 160, 60)),
      "Trident Maple": ("Arce tridente", 4.0, (220, 130, 40)), "Date Palm": ("Palmera datilera", 3.0, (150, 100, 50)),
      "Magnolia Bay, Florida Sweet Bay": ("Magnolia de pantano", 4.0, (150, 90, 190)),
      "Chinese Pistache": ("Pistacho chino", 5.0, (190, 140, 60)), "Bald Cypress": ("Ciprés calvo", 4.0, (110, 170, 130)),
      "Cucumber Magnolia": ("Magnolia acuminada", 6.0, (190, 80, 170))}
CORRECCIONES = {142: ("American Sycamore", "el inventario lo da como roble vivo; la foto c33 muestra un plátano")}
arboles = []
for i, t in enumerate(C["arboles"]):
    if not (X0 < t["x"] < X1 and Y0 < t["y"] < Y1):
        continue
    especie, aviso = t.get("COMMON"), ""
    if i in CORRECCIONES:
        especie, aviso = CORRECCIONES[i]
    if especie not in ES:
        continue
    arboles.append({"id": f"A{len(arboles) + 1}", "inventario": i, "especie": especie, "nombre": ES[especie][0],
                    "x": t["x"], "y": t["y"], "aviso": aviso})
# árbol de propiedad privada que no está en el inventario municipal: medido en la captura del Hebert
arboles.append({"id": f"A{len(arboles) + 1}", "inventario": None, "especie": "Southern Live Oak", "nombre": "Roble vivo",
                "x": -46.74, "y": -77.95, "aviso": "no está en el inventario; visto en la captura del Hebert"})
centros = np.array([(a["x"], a["y"]) for a in arboles])
rmax = np.array([ES[a["especie"]][1] for a in arboles])
copa = (CHM > 2.5) & (CHM < 35) & ~ndimage.binary_dilation(EDIFICIOS, iterations=5)
fil, col = np.nonzero(copa)
pts = np.column_stack((col * PASO - MEDIO + PASO / 2, MEDIO - fil * PASO - PASO / 2))
dist, idx = cKDTree(centros).query(pts, k=6)
rel = dist / rmax[idx]
mejor = rel.argmin(axis=1)
dueno = idx[np.arange(len(pts)), mejor]
vale = rel[np.arange(len(pts)), mejor] <= 1.0
altos = CHM[fil, col]
for k, a in enumerate(arboles):
    mios = vale & (dueno == k)
    f, c_ = celda(a["x"], a["y"])
    r = int(2.0 / PASO)
    encima = float(CHM[max(f - r, 0):f + r + 1, max(c_ - r, 0):c_ + r + 1].max())
    a["copa_m2"] = round(float(mios.sum() * PASO * PASO), 1)
    a["radio_copa"] = round(float(math.sqrt(a["copa_m2"] / math.pi)), 2)
    a["altura"] = round(float(np.percentile(altos[mios], 98)), 1) if mios.sum() > 10 else None
    if encima < 2.2:
        a["aviso"] = (a["aviso"] + "; " if a["aviso"] else "") + "el láser de 2021 no ve copa encima"
# troncos calcados en las fotos: grosor y alcorque van al árbol del inventario más próximo
for c_ in CALCOS:
    base = np.array(c_["base"])
    k = int(np.hypot(*(centros - base).T).argmin())
    a = arboles[k]
    if np.hypot(*(centros[k] - base)) > 5.0:
        continue
    tronco = [p for p in c_["tronco"] if p[2] >= 0.8]
    d_ = round(2 * float((tronco[0] if tronco else c_["tronco"][-1])[3]), 2)
    if "diametro" not in a:
        a["diametro"], a["fuente_diametro"] = d_, f"foto {c_.get('foto', '')}"
    if c_.get("anillo"):
        a["alcorque"] = c_["anillo"]
for a in arboles:
    if "diametro" not in a:
        r = a["radio_copa"]
        a["diametro"] = round(float(np.clip(0.12 + 0.11 * r if a["especie"] == "Southern Live Oak" else 0.08 + 0.065 * r, 0.1, 1.5)), 2)
        a["fuente_diametro"] = "estimado por la copa"
# copas del láser dentro del parque que ningún árbol del inventario explica
suelta = mascara([perimetro]) & (CHM > 4.0)
suelta[fil[vale], col[vale]] = False
suelta = ndimage.binary_opening(suelta, iterations=3)
SIN_ARBOL = []
etq, n = ndimage.label(suelta)
for k in range(1, n + 1):
    f_, c2 = np.nonzero(etq == k)
    area = len(f_) * PASO * PASO
    if area > 25:
        SIN_ARBOL.append([round(float(c2.mean() * PASO - MEDIO), 1), round(float(MEDIO - f_.mean() * PASO), 1), round(float(area))])
print("ÁRBOLES", len(arboles), "| con grosor de foto", sum(a["fuente_diametro"].startswith("foto") for a in arboles),
      "| con aviso", [(a["id"], a["nombre"], a["aviso"]) for a in arboles if a["aviso"]])
print("COPAS SIN ÁRBOL", SIN_ARBOL)

# ---------------------------------------------------------------- farolas
TIPOS = {"cbd (cantilever support)": "doble globo en brazos (CBD)", "cbd (post top)": "un globo (CBD)",
         "steel fluted (post top)": "farol negro de parque", "steel (round)": "poste redondo de Lafayette St",
         "rta pole": "poste de tranvía", "steel (square tapered)": "poste cuadrado"}
dentro_recorte = lambda t: X0 < t["x"] < X1 and Y0 < t["y"] < Y1
vieja = [f for f in C["farolas"] if dentro_recorte(f)]
usadas = set()
farolas = []
for f in C["farolas_b"]:
    if not dentro_recorte(f):
        continue
    tipo = TIPOS.get(str(f.get("PT")).lower(), str(f.get("PT")))
    cerca = min(range(len(vieja)), key=lambda k: math.hypot(vieja[k]["x"] - f["x"], vieja[k]["y"] - f["y"]))
    sep = math.hypot(vieja[cerca]["x"] - f["x"], vieja[cerca]["y"] - f["y"])
    aviso = ""
    if sep < 8:
        usadas.add(cerca)
        otro = TIPOS.get(str(vieja[cerca].get("PoleType")).lower(), str(vieja[cerca].get("PoleType")))
        if tipo == "farol negro de parque" and otro == "un globo (CBD)" and A_BORDILLO[celda(f["x"], f["y"])] < 6.0:
            tipo = otro                       # en las aceras de la calle las fotos muestran el poste de un globo
        elif otro != tipo:
            aviso = f"la otra capa oficial dice: {otro}"
    else:
        aviso = "solo en una de las dos capas oficiales"
    farolas.append({"x": f["x"], "y": f["y"], "tipo": tipo, "aviso": aviso})
for k, f in enumerate(vieja):
    if k not in usadas and all(math.hypot(g["x"] - f["x"], g["y"] - f["y"]) > 3 for g in farolas):
        farolas.append({"x": f["x"], "y": f["y"], "tipo": TIPOS.get(str(f.get("PoleType")).lower(), "?"),
                        "aviso": "solo en la capa de 2019"})
for k, f in enumerate(farolas):
    f["id"] = f"F{k + 1}"
print("FAROLAS", len(farolas), {t: sum(f["tipo"] == t for f in farolas) for t in {f["tipo"] for f in farolas}})

# ---------------------------------------------------------------- parterres bajos, tierra y ladrillo
circ = lambda r_extra, clave: [[[m["x"] + math.cos(math.tau * k / 48) * (m[clave] + r_extra),
                                 m["y"] + math.sin(math.tau * k / 48) * (m[clave] + r_extra)] for k in range(48)] for m in CIRCULOS]
PASEOS = mascara(circ(0, "radio_paseo"))
for s in SENDAS:
    for a, b in zip(s["puntos"], s["puntos"][1:]):
        a, b = np.array(a), np.array(b)
        t = (b - a) / max(np.linalg.norm(b - a), 1e-6)
        n = np.array((-t[1], t[0])) * s["ancho"] / 2
        PASEOS |= mascara([[a - n, b - n, b + n, a + n]])
    for q in s["puntos"]:
        PASEOS |= mascara([[[q[0] + math.cos(math.tau * k / 16) * s["ancho"] / 2, q[1] + math.sin(math.tau * k / 16) * s["ancho"] / 2]
                            for k in range(16)]])
mata = ndimage.gaussian_filter(BAJO, 4.0) > 0.045                  # más de un punto por m² entre 0,25 y 1,1 m
mata = ndimage.binary_closing(mata, iterations=3) & INTERIOR & ~mascara(circ(1.0, "radio_paseo"))
mata = ndimage.binary_opening(mata & ~PASEOS, iterations=2)
PARTERRES = contornos(mata, minimo=6.0)
robles = [k for k, a in enumerate(arboles) if a["especie"] == "Southern Live Oak"]
tierra = np.zeros((N, N), bool)
es_roble = vale & np.isin(dueno, robles)
tierra[fil[es_roble], col[es_roble]] = True
tierra = ndimage.binary_closing(tierra, iterations=8) & INTERIOR & ~PASEOS
tierra = ndimage.binary_opening(tierra, iterations=4)
TIERRA = contornos(tierra, minimo=20.0, suaviza=0.5)

ACERA = ~CALZADA & ~MANZANA & ~EDIFICIOS                  # las aceras de enfrente
orto = np.array(Image.open(f"{ciudad_dir}/naip.tif")).astype(np.float32)
ppm = orto.shape[0] / 400.0
k0, lado = int((200 - MEDIO) * ppm), int(2 * MEDIO * ppm)
rgb = cv2.resize(orto[k0:k0 + lado, k0:k0 + lado, :3], (N, N), interpolation=cv2.INTER_AREA)
rojizo = (rgb[..., 0] > 1.07 * rgb[..., 1]) & (rgb[..., 0] > 1.09 * rgb[..., 2]) & (CHM < 2.0)
rojizo = ndimage.gaussian_filter((rojizo & ACERA).astype(np.float32), 6)
visible = ndimage.gaussian_filter(((CHM < 2.0) & ACERA).astype(np.float32), 6)
LADRILLO = ACERA & (rojizo > 0.35 * np.maximum(visible, 0.05))
LADRILLO = ndimage.binary_opening(ndimage.binary_closing(LADRILLO, iterations=4), iterations=2) & ACERA
# vistos en foto: enfrente al oeste y delante del Hebert, ladrillo; delante del Lafayette Hotel, hormigón
LADRILLO |= ACERA & (((gx < -55) & (gy > -52)) | ((gy < -45) & (gx > -45) & (gx < 40)))
# acera del parque entera de ladrillo, y las dos plazoletas de ladrillo de McDonogh y Franklin (foto aérea)
PLAZOLETAS = mascara([[[-60.0, -3.0], [-46.5, -3.5], [-45.5, 3.0], [-37.0, 10.0], [-38.0, 18.0], [-42.0, 28.0], [-48.0, 32.0], [-56.0, 32.0]],
                      [[47.0, -19.5], [56.0, -22.0], [60.0, -3.0], [63.0, 13.0], [53.0, 13.0], [50.0, 3.0], [46.0, -2.0]],
                      [[-68.0, -50.0], [-55.5, -50.0], [-56.0, -41.0], [-60.0, -34.0], [-68.0, -34.0]]])   # esquina suroeste
LADRILLO = (LADRILLO | (MANZANA & ~INTERIOR) | (PLAZOLETAS & MANZANA)) & ~CALZADA & ~EDIFICIOS
INTERIOR = INTERIOR & ~PLAZOLETAS
tierra &= ~PLAZOLETAS
TIERRA = contornos(tierra, minimo=20.0, suaviza=0.5)

# ---------------------------------------------------------------- contornos para construir el suelo
azar = np.random.default_rng(3)


def suaves(m, minimo, temblor=0.0, escala=4):
    """Contornos a 5 cm con el borde redondeado; `temblor` (m) lo hace irregular, como la tierra real."""
    a = m.astype(np.float32)
    if temblor:
        ruido = [ndimage.gaussian_filter(azar.standard_normal((N, N)), 3) for _ in range(2)]
        dy, dx = [r / r.std() * temblor / PASO for r in ruido]
        fi, ci = np.mgrid[0:N, 0:N]
        a = ndimage.map_coordinates(a, [fi + dy, ci + dx], order=1)
    g = cv2.resize(a, (N * escala, N * escala), interpolation=cv2.INTER_LINEAR)
    g = (cv2.GaussianBlur(g, (0, 0), escala * 0.9) > 0.5).astype(np.uint8)
    paso = PASO / escala
    cs, jer = cv2.findContours(g, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_SIMPLE)
    if jer is None:
        return []
    a_m = lambda c: [[round(float(u) * paso - MEDIO, 2), round(MEDIO - float(v) * paso, 2)]
                     for u, v in cv2.approxPolyDP(c, 0.06 / paso, True)[:, 0]]
    grande = lambda c: cv2.contourArea(c) * paso * paso >= minimo
    res = []
    for i, c in enumerate(cs):
        if jer[0][i][3] < 0 and grande(c):
            huecos = [a_m(cs[k]) for k in range(len(cs)) if jer[0][k][3] == i and grande(cs[k])]
            res.append((a_m(c), [h for h in huecos if len(h) >= 3]))
    return res


# manzanas: el borde de calzada oficial, a 10 cm
manz = cv2.GaussianBlur((1 - via).astype(np.float32), (0, 0), 1.2) > 0.5
cs, jer = cv2.findContours(manz.astype(np.uint8), cv2.RETR_CCOMP, cv2.CHAIN_APPROX_SIMPLE)
a_m = lambda c: [[round(float(u) / 10 - MEDIO, 2), round(MEDIO - float(v) / 10, 2)]
                 for u, v in cv2.approxPolyDP(c, 1.0, True)[:, 0]]
MANZANAS = [(a_m(c), [a_m(cs[k]) for k in range(len(cs)) if jer[0][k][3] == i and cv2.contourArea(cs[k]) > 200])
            for i, c in enumerate(cs) if jer[0][i][3] < 0 and cv2.contourArea(c) > 2000]

# paseos: sendas y anillos de los círculos fundidos en una sola forma, dibujados a 5 cm
FINO = 0.05
nf = int(2 * MEDIO / FINO)
pz = Image.new("L", (nf, nf), 0)
dp = ImageDraw.Draw(pz)
apx = lambda q: ((q[0] + MEDIO) / FINO, (MEDIO - q[1]) / FINO)
for s in SENDAS:
    ancho = int(s["ancho"] / FINO)
    q = [apx(p) for p in s["puntos"]]
    dp.line(q, fill=255, width=ancho, joint="curve")
    for u, v in q:
        dp.ellipse([u - ancho / 2, v - ancho / 2, u + ancho / 2, v + ancho / 2], fill=255)
for m in CIRCULOS:
    u, v = apx((m["x"], m["y"]))
    r = m["radio_paseo"] / FINO
    dp.ellipse([u - r, v - r, u + r, v + r], fill=255)
calz_fina = cv2.resize(via, (nf, nf), interpolation=cv2.INTER_LINEAR)     # los remates no invaden la calzada
en_parque = INTERIOR | PLAZOLETAS | mascara(circ(0.3, "radio_paseo"))       # las sendas acaban donde empieza la acera
en_parque = cv2.resize(en_parque.astype(np.uint8), (nf, nf), interpolation=cv2.INTER_LINEAR)
cs, jer = cv2.findContours(np.where((calz_fina > 0) | (en_parque == 0), 0, np.asarray(pz)).astype(np.uint8), cv2.RETR_CCOMP,
                           cv2.CHAIN_APPROX_SIMPLE)
a_f = lambda c: [[round(float(u) * FINO - MEDIO, 2), round(MEDIO - float(v) * FINO, 2)]
                 for u, v in cv2.approxPolyDP(c, 1.0, True)[:, 0]]
PAV = [(a_f(c), [a_f(cs[k]) for k in range(len(cs)) if jer[0][k][3] == i and cv2.contourArea(cs[k]) > 400])
       for i, c in enumerate(cs) if jer[0][i][3] < 0 and cv2.contourArea(c) > 400]
OBRA = {"manzanas": MANZANAS, "ladrillo": suaves(LADRILLO, 8), "cesped": suaves(INTERIOR, 50),
        # los límites entre copas son rectas: se redondean a 2 m antes de desordenar el borde
        "tierra": suaves(ndimage.gaussian_filter(tierra.astype(np.float32), 9) > 0.5, 15, 0.7), "parterres": suaves(mata, 4, 0.2),
        "paseos": PAV,
        # franja donde la tierra y el césped se mezclan
        "franja": suaves(ndimage.binary_dilation(tierra, iterations=5) & ~ndimage.binary_erosion(tierra, iterations=3)
                         & INTERIOR & ~PASEOS, 2, 0.35)}

# montículos de los monumentos: la forma que midió el láser (piedra y setos), sin la estatua
MONTICULOS = []
for m in CIRCULOS:
    r = m["radio_parterre"]
    d_ = np.hypot(X - m["x"], Y - m["y"])
    base = float(np.median(ZZ[(d_ > r + 2) & (d_ < r + 5) & (CL == 2)]))
    sel = (d_ < r + 0.3) & (ZZ - base < m["alto_parterre"] + 0.75) & ((d_ > 1.7) | (CL == 2))
    cel = 0.35
    claves = np.floor(np.column_stack((X[sel], Y[sel])) / cel).astype(int)
    u_, inv = np.unique(claves, axis=0, return_inverse=True)
    alto = np.zeros(len(u_))
    np.maximum.at(alto, inv.ravel(), np.clip(ZZ[sel] - base, 0, None))
    paso = 0.2
    n = int(math.ceil(2 * r / paso)) + 1
    ejes = np.arange(n) * paso - r
    gxx, gyy = np.meshgrid(ejes + m["x"], ejes + m["y"])
    h = griddata((u_ + 0.5) * cel, alto, (gxx, gyy), method="linear")
    h = np.where(np.isfinite(h), h, 0.3)
    h = ndimage.gaussian_filter(ndimage.median_filter(h, 3), 0.7)
    cy_i = np.clip(((200 - gyy) * ppm).astype(int), 0, orto.shape[0] - 1)
    cx_i = np.clip(((gxx + 200) * ppm).astype(int), 0, orto.shape[1] - 1)
    color = orto[cy_i, cx_i, :3].astype(int)
    MONTICULOS.append({"nombre": m["nombre"], "x": m["x"], "y": m["y"], "radio": r, "paso": paso,
                       "alturas": h.round(2).tolist(), "color": color.tolist()})

# ---------------------------------------------------------------- guardar
plano = {"nota": "metros; origen en la estatua de Clay, x al este, y al norte",
         "circulos": CIRCULOS, "sendas": SENDAS, "interior": contornos(INTERIOR, 100),
         "calzada": contornos(CALZADA, 20, 0.15), "ladrillo": contornos(LADRILLO, 8), "parterres": PARTERRES,
         "tierra": TIERRA, "arboles": arboles, "farolas": farolas, "copas_sin_arbol": SIN_ARBOL,
         "obra": OBRA, "monticulos": MONTICULOS}
json.dump(plano, open(salida, "w", encoding="utf-8"), ensure_ascii=False)

# ---------------------------------------------------------------- dibujo
pix = lambda x, y: ((x - X0) * ESC, (Y1 - y) * ESC)
ANCHO, ALTO = int((X1 - X0) * ESC), int((Y1 - Y0) * ESC)
F = lambda t: ImageFont.truetype("C:/Windows/Fonts/arial.ttf", t)
FB = lambda t: ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", t)


def relleno(d, polis, color, fondo):
    for ext, huecos in polis:
        d.polygon([pix(*p) for p in ext], fill=color)
        for h in huecos:
            d.polygon([pix(*p) for p in h], fill=fondo)


def senda(d, s, color):
    w = int(s["ancho"] * ESC)
    q = [pix(*p) for p in s["puntos"]]
    d.line(q, fill=color, width=w, joint="curve")
    for u, v in q:
        d.ellipse([u - w / 2, v - w / 2, u + w / 2, v + w / 2], fill=color)


def circulo(d, x, y, r, **kw):
    u, v = pix(x, y)
    d.ellipse([u - r * ESC, v - r * ESC, u + r * ESC, v + r * ESC], **kw)


def marcas(im):
    """Árboles y farolas encima de cualquier fondo."""
    capa = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(capa)
    for a in arboles:
        color = ES[a["especie"]][2]
        circulo(d, a["x"], a["y"], max(a["radio_copa"], 0.8), outline=(*color, 255), width=3)
    for a in arboles:
        color = ES[a["especie"]][2]
        circulo(d, a["x"], a["y"], max(a["diametro"] / 2, 0.35), fill=(*color, 255), outline=(0, 0, 0, 255))
        u, v = pix(a["x"], a["y"])
        d.text((u + 7, v - 18), a["id"] + ("?" if a["aviso"] else ""), font=FB(17), fill=(0, 0, 0, 255),
               stroke_width=3, stroke_fill=(255, 255, 255, 255))
    for f in farolas:
        u, v = pix(f["x"], f["y"])
        t = f["tipo"]
        if t.startswith("doble"):
            d.line([u - 11, v, u + 11, v], fill=(0, 0, 0, 255), width=3)
            for du in (-11, 11):
                d.ellipse([u + du - 6, v - 6, u + du + 6, v + 6], fill=(255, 220, 0, 255), outline=(0, 0, 0, 255), width=2)
        elif t.startswith("un globo"):
            d.ellipse([u - 8, v - 8, u + 8, v + 8], fill=(255, 220, 0, 255), outline=(0, 0, 0, 255), width=2)
        elif t.startswith("farol negro"):
            d.rectangle([u - 8, v - 8, u + 8, v + 8], fill=(20, 20, 20, 255), outline=(255, 220, 0, 255), width=3)
        else:
            d.polygon([(u, v - 10), (u + 10, v), (u, v + 10), (u - 10, v)], fill=(255, 140, 0, 255), outline=(0, 0, 0, 255))
        d.text((u + 8, v + 4), f["id"] + ("?" if f["aviso"] else ""), font=F(15), fill=(120, 0, 0, 255),
               stroke_width=2, stroke_fill=(255, 255, 255, 255))
    for x, y, area in SIN_ARBOL:
        u, v = pix(x, y)
        d.text((u - 6, v - 14), "¿?", font=FB(28), fill=(255, 0, 0, 255), stroke_width=3, stroke_fill=(255, 255, 255, 255))
    return Image.alpha_composite(im.convert("RGBA"), capa).convert("RGB")


def leyenda(im):
    lienzo = Image.new("RGB", (ANCHO + 620, ALTO), (250, 250, 247))
    lienzo.paste(im, (0, 0))
    d = ImageDraw.Draw(lienzo)
    x, y = ANCHO + 25, 25

    def linea(texto, color=None, fuente=F(24), alto=34):
        nonlocal y
        if color:
            d.rectangle([x, y + 3, x + 26, y + 25], fill=color, outline=(60, 60, 60))
        d.text((x + (38 if color else 0), y), texto, font=fuente, fill=(20, 20, 20))
        y += alto

    linea("Plaza Lafayette: plano medido", fuente=FB(34), alto=48)
    linea("Norte arriba. Cuadrícula cada 10 m.", alto=44)
    linea("Árboles (copa del láser)", fuente=FB(27), alto=40)
    cuenta = {}
    for a in arboles:
        cuenta[a["especie"]] = cuenta.get(a["especie"], 0) + 1
    for e, n in sorted(cuenta.items(), key=lambda q: -q[1]):
        linea(f"{ES[e][0]}: {n}", ES[e][2])
    y += 12
    linea("Farolas", fuente=FB(27), alto=40)
    for t, color in (("doble globo en brazos (CBD)", (255, 220, 0)), ("un globo (CBD)", (255, 220, 0)),
                     ("farol negro de parque", (20, 20, 20)), ("poste redondo de Lafayette St", (255, 140, 0)),
                     ("poste de tranvía", (255, 140, 0))):
        linea(f"{t}: {sum(f['tipo'] == t for f in farolas)}", color)
    y += 12
    linea("Suelo", fuente=FB(27), alto=40)
    for t, color in (("césped", SUELO["cesped"]), ("tierra (bajo los robles, deducida)", SUELO["tierra"]),
                     ("paseo de hormigón", SUELO["senda"]), ("ladrillo", SUELO["ladrillo"]), ("acera gris", SUELO["acera"]),
                     ("mata baja (vista por el láser)", SUELO["mata"]), ("calzada (borde oficial)", SUELO["calzada"])):
        linea(t, color)
    y += 12
    linea("? = dato dudoso, por confirmar", fuente=FB(24))
    linea("¿? en rojo = copa sin árbol en el inventario", fuente=FB(24))
    return lienzo


SUELO = {"acera": (196, 194, 188), "calzada": (92, 92, 98), "cesped": (150, 190, 105), "tierra": (176, 140, 100),
         "senda": (228, 218, 196), "ladrillo": (190, 110, 90), "mata": (60, 120, 50), "edificio": (150, 145, 140),
         "parterre": (90, 140, 70)}
im = Image.new("RGB", (ANCHO, ALTO), SUELO["acera"])
d = ImageDraw.Draw(im)
capa_suelo = np.array(im)
for mask, color in ((LADRILLO, SUELO["ladrillo"]), (CALZADA, SUELO["calzada"]), (INTERIOR, SUELO["cesped"])):
    u, v = np.meshgrid(np.arange(ANCHO) / ESC + X0, Y1 - np.arange(ALTO) / ESC)
    f_ = np.clip(((MEDIO - v) / PASO).astype(int), 0, N - 1)
    c2 = np.clip(((u + MEDIO) / PASO).astype(int), 0, N - 1)
    capa_suelo[mask[f_, c2]] = color
im = Image.fromarray(capa_suelo)
d = ImageDraw.Draw(im)
relleno(d, TIERRA, SUELO["tierra"], SUELO["cesped"])
relleno(d, PARTERRES, SUELO["mata"], SUELO["tierra"])
for s in SENDAS:
    senda(d, s, SUELO["senda"])
for m in CIRCULOS:
    circulo(d, m["x"], m["y"], m["radio_paseo"], fill=SUELO["senda"])
    circulo(d, m["x"], m["y"], m["radio_parterre"], fill=SUELO["parterre"], outline=(100, 100, 100), width=5)
    circulo(d, m["x"], m["y"], 1.2, fill=(120, 120, 130))
    u, v = pix(m["x"], m["y"])
    d.text((u - 40, v + 20), m["nombre"], font=FB(22), fill=(255, 255, 255), stroke_width=3, stroke_fill=(0, 0, 0))
for a in arboles:
    if a.get("alcorque"):
        circulo(d, a["x"], a["y"], a["alcorque"], fill=SUELO["tierra"], outline=(230, 230, 225), width=4)
for e in D["edificios"]:
    q = [pix(*p) for p in e["puntos"]]
    d.polygon(q, fill=SUELO["edificio"], outline=(60, 60, 60))
    if e["nombre"]:
        u, v = np.mean(q, axis=0)
        if 0 < u < ANCHO and 0 < v < ALTO:
            d.text((min(max(u - 80, 4), ANCHO - 300), v), e["nombre"][:34], font=F(19), fill=(0, 0, 0))
for v in range(int(X0), int(X1) + 1, 10):
    d.line([pix(v, Y0), pix(v, Y1)], fill=(120, 120, 120), width=1)
for v in range(-90, int(Y1) + 1, 10):
    d.line([pix(X0, v), pix(X1, v)], fill=(120, 120, 120), width=1)
for nombre, (x, y) in (("St. Charles Ave", (-69, 27)), ("S. Maestri Pl", (-14, -64)), ("Camp St", (63, -32)),
                       ("N. Maestri Pl", (-2, 62)), ("Lafayette St", (-88, 11))):
    d.text(pix(x, y), nombre, font=FB(30), fill=(255, 255, 255), stroke_width=4, stroke_fill=(0, 0, 0))
leyenda(marcas(im)).save(f"{imagenes}/plano.png")

k0x, k0y = int((X0 + 200) * ppm), int((200 - Y1) * ppm)
foto = Image.fromarray(orto[k0y:k0y + int((Y1 - Y0) * ppm), k0x:k0x + int((X1 - X0) * ppm), :3].astype(np.uint8))
foto = foto.resize((ANCHO, ALTO), Image.BICUBIC)
d = ImageDraw.Draw(foto)
for s in SENDAS:
    d.line([pix(*p) for p in s["puntos"]], fill=(255, 255, 255), width=2)
for m in CIRCULOS:
    circulo(d, m["x"], m["y"], m["radio_paseo"], outline=(255, 255, 255), width=2)
    circulo(d, m["x"], m["y"], m["radio_parterre"], outline=(255, 255, 255), width=2)
for ext, huecos in plano["calzada"]:
    for p in [ext] + huecos:
        d.line([pix(*q) for q in p + p[:1]], fill=(0, 255, 255), width=2)
marcas(foto).save(f"{imagenes}/plano_sobre_foto.png")
print("PLANO", ANCHO + 620, "x", ALTO, "| parterres", len(PARTERRES), "| zonas de tierra", len(TIERRA),
      "| ladrillo", len(plano["ladrillo"]))
