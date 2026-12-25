"""python -X utf8 tools/plano_pdf.py : monta salida/plano/plano1981.pdf con la vista aérea de tools/plano.py.

Página 1, la vista limpia; página 2, la misma con nombres, árboles numerados y símbolos. California Street va siempre en horizontal, de lado a lado, a 1:500.
"""
import json
import math
import sys
from pathlib import Path

import cv2
import numpy as np
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas

sys.path.insert(0, str(Path(__file__).parent))
import geo
from plano import S0, S1, SAL, T0, T1, forma, inventario

mm = 72 / 25.4
F = Path("C:/Windows/Fonts")
for n, f in (("T", "segoeui.ttf"), ("TB", "segoeuib.ttf"), ("TS", "seguisb.ttf")):
    pdfmetrics.registerFont(TTFont(n, str(F / f)))
TINTA, GRIS, BLANCO, CREMA = (.13, .14, .16), (.42, .43, .45), (1, 1, 1), (1, .94, .76)
M = 2 * mm                                                                                # puntos de papel por metro: 1:500
MX, CAB = 20 * mm, 46 * mm

# lo que se rotula a mano: (s, t, texto, cuerpo)
NOMBRES = [
    (34, 76, "HUNTINGTON PARK", 19), (100, 66, "Pacific-Union Club\n(la mansión Flood)", 17), (-60, 33, "Grace Cathedral", 19), (-19.5, 51, "Cathedral\nHouse", 9), (-19, 84, "Diocesan\nHouse", 9),
    (188, 78, "Hotel Fairmont", 21), (259, 92, "Torre del Fairmont", 12), (271, 66, "Jardín de la azotea", 9), (187, 22, "Terraza de baldosa roja", 9),
    (-42, -44, "Masonic Auditorium", 18), (24, -29, "Hotel\nHuntington", 15), (183, -47, "Hotel\nMark Hopkins", 17), (276, -40, "Hotel\nStanford\nCourt", 14), (90, -35, "Azotea\ncon coches", 9),
    (311, 32, "University\nClub", 11), (329, -33, "Garaje del 875\n(años 60: la A con alas,\ngasolina Flying A)", 9), (308, -52, "Aparcamiento", 8), (500.5, 24, "Aparcamiento", 8),
    (382, 78, "En obras en 1981:\n901-945 Sacramento", 10), (462, -54, "Cogswell College\n(600 Stockton)", 17), (532, 34, "720-726\nCalifornia", 10), (457, 35, "720 Stockton:\nsolar en 1981", 8),
    (563, 22, "Sing Chong", 12), (561, -20, "Sing Fat", 12), (601, 45, "Old\nSt. Mary's", 14), (623, 21, "Casa\nparroquial", 7), (652, 37, "Hartford\nBuilding", 15), (686, 34, "Pacific Mutual\nLife", 14),
    (632, -57, "ST. MARY'S\nSQUARE", 17), (657, -27, "Terraza", 9), (686, -15.5, "International Building", 12), (690, -95, "Aparcamiento de Kearny con Pine", 9), (748, -75, "Bank of America\nCenter", 14),
    (742, 58, "Manzana de Kearny antes del 580 California", 8),
]
CON_NOMBRE = {"0550", "1136", "0210", "0776", "0391", "1838", "0551", "0453", "4352", "0336", "7662", "4867", "2205", "6295", "1729", "2071", "0769", "2215", "3140", "9917", "6468", "6700", "5829", "7961", "9061",
              "2018", "3525", "1751", "1471", "0290", "3060"}
CALLES = [("TAYLOR", 0), ("CUSHMAN", 62.6), ("MASON", 146.5), ("POWELL", 288.6), ("JOICE", 365.6), ("STOCKTON", 440.0), ("GRANT", 581.5), ("QUINCY", 606.4), ("KEARNY", 717.0)]


def numero(i):
    for a, b in (("AH-", "H"), ("AP-", "P"), ("AC-", "C"), ("AT-", "T"), ("AM-", "M")):
        if i.startswith(a):
            return b + str(int(i[3:]))
    return None


class Hoja:
    """La vista puesta en la página con su esquina inferior izquierda en (x, y)."""

    def __init__(self, c, x, y):
        self.c, self.x, self.y = c, x, y
        c.drawImage(str(SAL / "vista.jpg"), x, y, (S1 - S0) * M, (T1 - T0) * M)
        c.setStrokeColorRGB(*TINTA)
        c.setLineWidth(.8)
        c.rect(x, y, (S1 - S0) * M, (T1 - T0) * M)

    def p(self, s, t):
        return self.x + (s - S0) * M, self.y + (t - T0) * M

    def texto(self, s, t, txt, tam=6, f="TB", color=BLANCO, halo=(.08, .08, .10), giro=0, ancho=.9):
        c = self.c
        x, y = self.p(s, t)
        c.saveState()
        c.translate(x, y)
        c.rotate(giro)
        L = txt.split("\n")
        for k, l in enumerate(L):
            yy = (len(L) - 1) / 2 * tam * 1.12 - k * tam * 1.12 - tam * .35
            xx = -pdfmetrics.stringWidth(l, f, tam) / 2
            c.saveState()                                                                 # el modo de trazo del texto se queda puesto en el PDF: se aísla
            o = c.beginText(xx, yy)
            o.setFont(f, tam)
            o.setTextRenderMode(1)
            c.setStrokeColorRGB(*halo)
            c.setLineWidth(ancho * tam / 6 * 1.6)
            c.setLineJoin(1)
            o.textOut(l)
            c.drawText(o)
            c.restoreState()
            c.setFillColorRGB(*color)
            c.setFont(f, tam)
            c.drawString(xx, yy, l)
        c.restoreState()


def centro(p):
    p = np.asarray(p, float)
    m = np.zeros((400, 400), np.uint8)
    a, b = p.min(0), p.max(0)
    e = 380 / max(b - a)
    cv2.fillPoly(m, [np.round((p - a) * e + 10).astype(np.int32)], 255)
    d = cv2.distanceTransform(m, cv2.DIST_L2, 5)
    y, x = np.unravel_index(d.argmax(), d.shape)
    return (np.array([x, y]) - 10) / e + a, float(d.max() / e)


def edificios_calle():
    """Los que dan a California: dónde va el rótulo, dirección, año y plantas del catastro."""
    pol = {str(p.get("sf16_bldgid")): geo.anillos(g) for p, g in geo.capa("edificios")}
    out = []
    for b in json.loads((geo.RAIZ / "datos" / "lista_base.json").read_text(encoding="utf-8")):
        cerca = min(abs(b["t"][0]), abs(b["t"][1])) if b["t"][0] * b["t"][1] > 0 else 0
        if cerca > 32 or b["id"] not in pol:
            continue
        a = max((x[0] for x in pol[b["id"]]), key=lambda q: abs(geo.area(q)))
        s, t = geo.a_calle(a[:, 0], a[:, 1])
        (cs, ct), h = centro(np.column_stack([s, t]))
        d = (b["direcciones"] or [""])[0].split()
        dire = (d[1] if len(d) > 1 else "") + " " + " ".join(w.capitalize() for w in d[2:-1]) if len(d) > 2 else ""
        out.append(dict(id=b["id"][-4:], s=cs, t=ct, h=h, dire=dire.strip(), ano=min(b["anos"] or [""]), plantas=int(max((float(p) for p in b["plantas"] if p), default=0)), alto=b["alto_mediano"],
                        lado="N" if ct > 0 else "S", s0=b["s"][0]))
    return sorted(out, key=lambda b: (b["lado"], b["s0"]))


def rotular(h, ed, arb, inv):
    c = h.c
    for n, s in CALLES:
        for t in (97, -93):
            if (n == "CUSHMAN" and t < 0) or (n == "QUINCY" and t > 0) or (n == "JOICE" and t > 0):
                continue
            h.texto(s, t, n, 17 if n not in ("CUSHMAN", "QUINCY", "JOICE") else 11, "TB", CREMA, giro=90)
    for s in (-45, 73, 220, 390, 510, 665, 748):
        h.texto(s, 5.2, "CALIFORNIA STREET", 19, "TB", CREMA)
    for s, t, n, k in NOMBRES:
        h.texto(s, t, n, k)
    for b in ed:
        if b["id"] in CON_NOMBRE or not (S0 + 4 < b["s"] < S1 - 4) or b["h"] < 2.2:
            continue
        h.texto(b["s"], b["t"], f"{b['dire']}\n{b['ano']}", 9 if b["h"] > 6 else 7 if b["h"] > 3.5 else 5.4, "TS", (.96, .96, .96))
    for x in inv:                                                                         # mobiliario
        k, g = forma(x)
        if k != "punto" or x.get("en_1980") == "no":
            continue
        s, t = (float(v) for v in geo.a_calle(*g))
        if not (S0 < s < S1 and T0 < t < T1):
            continue
        X, Y = h.p(s, t)
        firme = x.get("en_1980") == "si"
        tipo = x["tipo"]
        c.setLineWidth(.7)
        c.setStrokeColorRGB(.08, .08, .1)
        if tipo == "farola":
            c.setFillColorRGB(*((.2, .78, .70) if "ragón" in x["nombre"] else (1, .84, .2)))
            if not firme:
                c.setStrokeColorRGB(1, .84, .2)
            c.circle(X, Y, 2.6, stroke=1, fill=1 if firme else 0)
        elif tipo == "semaforo":
            c.setFillColorRGB(.90, .22, .15)
            if not firme:
                c.setStrokeColorRGB(1, .38, .30)
            c.rect(X - 2.1, Y - 2.1, 4.2, 4.2, stroke=1, fill=1 if firme else 0)
        elif tipo == "arbol" and x["_area"] not in ("parque", "plaza") and not firme:
            c.setStrokeColorRGB(.60, .95, .48)
            c.setDash(2.4, 1.6)
            c.circle(X, Y, max(4, float(x.get("ancho_m") or 3) / 2 * M), stroke=1, fill=0)
            c.setDash()
        elif (tipo == "mastil" and x["id"] != "FM-162") or (tipo == "sirena" and x["id"] != "CA-SIR-001"):
            bandera(c, X, Y, tipo, firme, 1.5 if tipo == "sirena" else 1)
            if tipo == "sirena":
                h.texto(s + 13, t + 5.5, "Palo con altavoces\n(sirena de alarma)", 10, "TB", (1, .88, .70))
        elif tipo == "fuente" and "conjunto" in x["nombre"]:
            h.texto(s, t - 5.6, "Fuente de las Tortugas", 9)
        elif tipo == "estatua" and x["_area"] in ("parque", "plaza"):
            h.texto(s, t - 3, "Sun Yat-sen" if "Sun" in x["nombre"] else "Dancing Sprites", 8)
    for a in arb:
        n = numero(a["id"])
        if n:
            s, t = (float(v) for v in geo.a_calle(a["x"], a["y"]))
            h.texto(s, t, n, 9 if a["r"] > 2.3 else 7, "TB", (1, 1, .84), ancho=.75)


def bandera(c, X, Y, tipo, firme=True, k=1.0):
    c.setFillColorRGB(*((.82, .18, .14) if tipo == "mastil" else (1, .55, .12)))
    c.setStrokeColorRGB(1, 1, 1)
    c.setLineWidth(.8 * k)
    q = c.beginPath()
    q.moveTo(X, Y)
    q.lineTo(X, Y + 13 * k)
    q.lineTo(X + 9 * k, Y + 9.6 * k)
    q.lineTo(X, Y + 6.4 * k)
    c.drawPath(q, stroke=1, fill=1 if firme else 0)


def norte(c, x, y, r):
    c.saveState()
    c.translate(x, y)
    c.rotate(-9.39)
    c.setFillColorRGB(*TINTA)
    q = c.beginPath()
    q.moveTo(0, r)
    q.lineTo(r * .36, -r * .7)
    q.lineTo(0, -r * .4)
    q.lineTo(-r * .36, -r * .7)
    q.close()
    c.drawPath(q, stroke=0, fill=1)
    c.setFont("TB", r * .8)
    c.drawCentredString(0, r + 4, "N")
    c.restoreState()


def cabecera(c, A, B, sub):
    c.setFillColorRGB(*TINTA)
    c.setFont("TB", 62)
    c.drawString(MX, B - 27 * mm, "California Street, San Francisco, 1981")
    c.setFillColorRGB(*GRIS)
    c.setFont("T", 27)
    c.drawString(MX, B - 40 * mm, sub)
    norte(c, A - MX - 12 * mm, B - 25 * mm, 26)
    x, y = A - MX - 40 * mm - 100 * M, B - 32 * mm
    c.setStrokeColorRGB(*TINTA)
    c.setFillColorRGB(*TINTA)
    c.setLineWidth(1.4)
    for k in range(4):
        c.rect(x + k * 25 * M, y, 25 * M, 8, stroke=1, fill=k % 2 == 0)
    c.setFont("T", 20)
    c.drawString(x, y + 13, "0")
    c.drawRightString(x + 100 * M, y + 13, "100 m")


def parrafo(c, x, y, ancho, txt, f="T", tam=9.0, salto=1.38, color=TINTA):
    c.setFillColorRGB(*color)
    c.setFont(f, tam)
    lin = ""
    for w in txt.split():
        if pdfmetrics.stringWidth(lin + " " + w, f, tam) > ancho and lin:
            c.drawString(x, y, lin)
            y -= tam * salto
            lin = w
        else:
            lin = (lin + " " + w).strip()
    c.drawString(x, y, lin)
    return y - tam * salto


def simbolos(c, x, y):
    c.setFillColorRGB(*TINTA)
    c.setFont("TB", 26)
    c.drawString(x, y, "Símbolos")
    y -= 15 * mm
    for dib, txt in (("farola", "Farola. Rellena: sale en una foto de la época. Hueca: por confirmar"), ("dragon", "Farol de dragón de Grant Avenue"), ("semaforo", "Semáforo. Relleno: sale en una foto. Hueco: por confirmar"),
                     ("mastil", "Mástil de bandera"), ("sirena", "Palo con altavoces: sirena de alarma, en la entrada de la plaza"), ("duda", "Árbol de acera por confirmar"), ("num", "Árbol leído en la foto aérea de 1981 o 1982")):
        c.setLineWidth(1.2)
        c.setStrokeColorRGB(.1, .1, .1)
        if dib in ("farola", "dragon"):
            c.setFillColorRGB(*((1, .84, .2) if dib == "farola" else (.2, .78, .70)))
            c.circle(x + 11, y + 7, 7, stroke=1, fill=1)
        elif dib == "semaforo":
            c.setFillColorRGB(.90, .22, .15)
            c.rect(x + 5, y + 1, 12, 12, stroke=1, fill=1)
        elif dib in ("mastil", "sirena"):
            bandera(c, x + 5, y - 2, dib, k=1.5)
            c.setStrokeColorRGB(.1, .1, .1)
            c.line(x + 5, y - 2, x + 5, y + 17)
        elif dib == "duda":
            c.setStrokeColorRGB(.25, .62, .2)
            c.setDash(3, 2)
            c.circle(x + 11, y + 7, 9, stroke=1, fill=0)
            c.setDash()
        else:
            c.setFillColorRGB(.16, .36, .14)
            c.setFont("TB", 17)
            c.drawString(x, y, "H7")
        c.setFillColorRGB(*TINTA)
        c.setFont("T", 19)
        c.drawString(x + 34, y, txt)
        y -= 10 * mm


def main():
    im = cv2.imread(str(SAL / "base.png"))
    cv2.imwrite(str(SAL / "vista.jpg"), im, [cv2.IMWRITE_JPEG_QUALITY, 88])
    inv, ed = inventario(), edificios_calle()
    arb = json.loads((SAL / "arboles.json").read_text(encoding="utf-8"))
    leidos = [a for a in arb if numero(a["id"])]
    ancho, alto = (S1 - S0) * M, (T1 - T0) * M
    c = canvas.Canvas(str(SAL / "plano1981.pdf"))
    c.setTitle("California Street, San Francisco, 1981: plano aéreo")

    A, B = ancho + 2 * MX, alto + CAB + MX                                                # 1. la vista limpia
    c.setPageSize((A, B))
    cabecera(c, A, B, "Vista aérea de Huntington Park a St. Mary's Square")
    Hoja(c, MX, MX)
    c.showPage()

    pie = 112 * mm                                                                        # 2. la misma, rotulada
    B = alto + CAB + pie
    c.setPageSize((A, B))
    cabecera(c, A, B, "Nombres, árboles numerados, farolas, semáforos y mástiles")
    rotular(Hoja(c, MX, pie), ed, arb, inv)
    y = pie - 16 * mm
    col = (ancho - 60 * mm) / 3
    for k, (tit, ps) in enumerate((
            ("De dónde sale", ("Los edificios, los bordillos y el relieve son los planos oficiales de la ciudad, y la forma de cada tejado está medida con láser desde un avión. Se ha quitado lo construido después de 1981.",
                               f"Los {len(leidos)} árboles numerados y los colores de los tejados se han leído uno a uno en las fotos aéreas de 1981 y 1982. Los árboles de la acera del Fairmont salen de una foto de 1981.",
                               "Las sombras son las de aquella foto: sol de media tarde. Los coches y los tranvías son de relleno, en los sitios donde se aparcaba.")),
            ("Qué había en 1981 y hoy no está", ("El garaje del 875 California, donde estuvo la A con alas; Pacific Mutual Life en el 600; la manzana antigua de Kearny; Cathedral House, y los aparcamientos al aire libre junto a la plaza.",
                                                 "En Sacramento con Joice había una obra con una grúa naranja: el edificio se terminó en 1982.",
                                                 "Los plátanos de la acera de Huntington Park aún no estaban: se plantaron entre la foto de 1981 y la de 1982.")))):
        x = MX + k * (col + 30 * mm)
        c.setFillColorRGB(*TINTA)
        c.setFont("TB", 26)
        c.drawString(x, y, tit)
        z = y - 14 * mm
        for p in ps:
            z = parrafo(c, x, z, col, p, tam=19) - 8
    simbolos(c, MX + 2 * (col + 30 * mm), y)
    c.showPage()

    c.save()
    print("plano1981.pdf", round((SAL / "plano1981.pdf").stat().st_size / 1e6, 1), "MB;", len(leidos), "árboles numerados;", len(ed), "edificios junto a la calle")


if __name__ == "__main__":
    main()
