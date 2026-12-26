"""python -X utf8 salida/vehiculos/gen.py : tranvía Perley Thomas 953 de St. Charles, su catenaria y coches aparcados de la época.

Los coches se copian de D:/dev/verrazano-1980/salida/vehiculos (créditos en CREDITOS.md).
"""
import json
import math
import shutil
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

AQUI = Path(__file__).parent
R = AQUI.parents[1]
sys.path.insert(0, str(R / "blender"))
sys.path.insert(0, str(R / "tools"))
import calles  # noqa: E402
from cota import cota  # noqa: E402
from kit import Marco, Pieza  # noqa: E402

ORIGEN = Path("D:/dev/verrazano-1980/salida/vehiculos")
COCHES = ["coche_diplomat", "coche_fairmont", "coche_cutlass", "coche_monaco", "coche_newyorker", "coche_matador", "coche_ranchera", "coche_elcamino", "coche_escarabajo",
          "coche_datsun", "camioneta_gmc", "furgon_chevy"]
rng = np.random.default_rng(1981)
(AQUI / "tex").mkdir(exist_ok=True)

# ---------------------------------------------------------------- rótulos del tranvía
im = Image.new("RGB", (1024, 256), (62, 86, 48))
d = ImageDraw.Draw(im)
negrita = "C:/Windows/Fonts/arialbd.ttf"
d.text((256, 64), "953", font=ImageFont.truetype("C:/Windows/Fonts/timesbd.ttf", 100), fill=(226, 196, 110), anchor="mm")
d.text((768, 64), "NOPSI", font=ImageFont.truetype("C:/Windows/Fonts/timesbd.ttf", 100), fill=(226, 196, 110), anchor="mm")
d.rectangle((0, 128, 1023, 255), fill=(16, 16, 16))
d.text((512, 192), "ST. CHARLES", font=ImageFont.truetype(negrita, 100), fill=(235, 232, 215), anchor="mm")
im.save(AQUI / "tex/rotulos.png")

pz = Pieza("vehiculos")
pz.material("vehiculos_rotulo", tipo="opaco", color="tex/rotulos.png", rugosidad=.45, metal=0.0, lado_m=1.0)
VERDE, TECHO, CAOBA = "#3e5630", "#8e9a86", "#5a2d1e"


def rotulo(m, P, u0, u1, v0, v1):
    m.malla_suelta(P, [(0, 1, 2), (0, 2, 3)], "vehiculos_rotulo", None, suave=0, UV=[(u0, v1), (u1, v1), (u1, v0), (u0, v0)])


def tranvia(y):
    """Perley Thomas serie 900: 14,5 x 2,6 m, dos puestos de conducción, techo de arco con linterna y extremos redondeados."""
    x = calles.via(y)
    giro = calles.rumbo(np.array((calles.via(y - 10) - calles.via(y + 10), -20.0)))       # va hacia el sur (uptown)
    m = pz.malla("tranvia_953", instancias=[(x, y, cota(x, y), giro, 1)], colision="caja")
    L, W = 7.25, 1.3

    def planta(a, largo, medio):
        """Contorno: lados rectos hasta ±a y morros que se afinan hasta ±largo."""
        morro = [(a + (largo - a) * math.sin(t), medio * (.55 + .45 * math.cos(t))) for t in np.linspace(0, math.pi / 2, 5)]
        d_ = [(p, -q) for p, q in morro]
        return d_ + [(p, q) for p, q in morro[::-1]] + [(-p, q) for p, q in morro] + [(-p, -q) for p, q in morro[::-1]]

    def capa(z0, z1, a, largo, medio, color, slot="c_pintura"):
        m.prisma(planta(a, largo, medio), z0, z1, slot, color)

    capa(.62, .80, 5.6, L - .15, W - .08, "#2a2a26")                              # bastidor
    capa(.80, 1.82, 5.7, L, W, VERDE)                                             # faldón bajo las ventanas
    capa(1.82, 1.92, 5.7, L + .03, W + .03, CAOBA, "c_madera")                    # alféizar
    capa(1.92, 2.72, 5.62, L - .12, W - .1, "#20262a", "c_ventana")               # hilera de ventanas
    capa(2.72, 3.02, 5.7, L, W, VERDE)                                            # friso
    capa(3.02, 3.12, 5.8, L + .1, W + .06, TECHO)
    capa(3.12, 3.24, 5.5, L - .5, W - .22, TECHO)
    capa(3.24, 3.46, 4.9, L - 1.5, .66, TECHO)                                    # linterna del techo
    capa(3.46, 3.56, 4.7, L - 1.8, .5, TECHO)
    for s in (-1, 1):
        for i in range(12):                                                       # montantes y travesaño de las ventanas
            cx = -5.6 + 11.2 * i / 11
            m.barras((cx, s * (W - .075), 1.9), (cx, s * (W - .075), 2.74), .1, "c_madera", CAOBA)
        m.barras((-5.6, s * (W - .07), 2.42), (5.6, s * (W - .07), 2.42), .05, "c_madera", CAOBA)
        m.barras((-5.7, s * (W + .012), 1.3), (5.7, s * (W + .012), 1.3), .05, "c_pintura", "#c9a552")          # filete
        for p in (-1, 1):                                                         # puertas en los extremos
            a0, a1 = sorted((p * 5.75, p * 6.55))
            yy = s * (W + .004) - s * .09
            m.prisma([(a0, yy - .04), (a1, yy - .04), (a1, yy + .04), (a0, yy + .04)], .55, 2.7, "c_madera", "#6b3a24")
            m.prisma([(a0 + .08, yy - .05), (a1 - .08, yy - .05), (a1 - .08, yy + .05), (a0 + .08, yy + .05)], 1.55, 2.55, "c_ventana", "#20262a")
        # número y compañía en el costado
        for cx, u0, u1 in ((-3.0, 0, .5), (2.6, .5, 1)):
            a0, a1 = cx - s * .0 - .6 * s * -1, cx + .6 * s * -1
            P = [(a0, s * (W + .015), 1.35), (a1, s * (W + .015), 1.35), (a1, s * (W + .015), 1.75), (a0, s * (W + .015), 1.75)]
            rotulo(m, P, u0, u1, 0, .5)
    for p in (-1, 1):
        xx = p * (L + .015)
        rotulo(m, [(xx, -p * .55, 2.74), (xx, p * .55, 2.74), (xx, p * .55, 3.0), (xx, -p * .55, 3.0)], 0, 1, .5, 1)          # destino
        for yy in (-.45, 0, .45):
            m.barras((p * (L - .1), yy, 1.9), (p * (L - .1), yy, 2.74), .07, "c_madera", CAOBA)
        m.torno((0, 0, 0), [(.001, -.09), (.14, -.07), (.14, .07), (.001, .09)], "c_acero", "#d8d6cc", n=10, marco=None) if False else None
        m.prisma([(p * L - .05, -.13), (p * L + .09, -.13), (p * L + .09, .13), (p * L - .05, .13)], 1.3, 1.55, "c_pintura", "#e8e2c4")     # faro
        for k in range(5):                                                        # salvavidas de listones
            m.barras((p * (L + .25), -.9, .28 + .09 * k), (p * (L + .25), .9, .28 + .09 * k), .035, "c_hierro", "#1c1c1a")
        m.barras((p * (L - .3), 0, .7), (p * (L + .35), 0, .6), .12, "c_hierro", "#1c1c1a")
    for cx in (-4.4, 4.4):                                                        # bogies y ruedas
        m.prisma([(cx - 1.25, -.95), (cx + 1.25, -.95), (cx + 1.25, .95), (cx - 1.25, .95)], .3, .62, "c_hierro", "#22211e")
        for dx in (-.75, .75):
            for s in (-1, 1):
                c = np.array((cx + dx, s * .76, .34))
                ang = np.linspace(0, 2 * math.pi, 17)[:-1]
                for yy, sg in ((c[1] + .06, 1), (c[1] - .06, -1)):
                    V = [(c[0], yy, c[2])] + [(c[0] + .34 * math.cos(a), yy, c[2] + .34 * math.sin(a)) for a in ang]
                    F = [(0, 1 + (k + 1) % 16, 1 + k) if sg > 0 else (0, 1 + k, 1 + (k + 1) % 16) for k in range(16)]
                    m.malla_suelta(V, F, "c_acero", "#55524c", suave=0)
    # trole: la pértiga de atrás, levantada hasta el hilo
    m.barras((2.2, 0, 3.58), (6.2, 0, 5.45), .07, "c_hierro", "#20201d")
    m.barras((-2.2, 0, 3.58), (-6.6, 0, 3.75), .07, "c_hierro", "#20201d")
    for cx in (-2.2, 2.2):
        m.prisma([(cx - .3, -.3), (cx + .3, -.3), (cx + .3, .3), (cx - .3, .3)], 3.54, 3.62, "c_hierro", "#2a2a26")


def catenaria():
    m = pz.malla("catenaria", colision="ninguna", sombra=False)
    ys = np.arange(-240, 241, 30.0)
    hilo = []
    for y in ys:
        x = calles.via(y)
        z = float(cota(x, y))
        for dx in (-6.0, 6.2):
            zp = float(cota(x + dx, y))
            m.torno((x + dx, y, zp), [(.17, -.1), (.17, .5), (.12, .65), (.085, 6.9), (.11, 6.95), (.001, 7.1)], "c_hierro", "#27332a", n=8)
        m.barras((x - 6.0, y, z + 6.3), (x, y, z + 5.62), .025, "c_hierro", "#20201d")
        m.barras((x, y, z + 5.62), (x + 6.2, y, z + 6.3), .025, "c_hierro", "#20201d")
        hilo.append((x, y, z + 5.55))
    m.barras(hilo[:-1], hilo[1:], .03, "c_hierro", "#3a2f22")


tranvia(12.0)
catenaria()
pz.guardar(oclusion=True, suelo=False)

# ---------------------------------------------------------------- coches aparcados
ficha = json.loads((ORIGEN / "instancias.json").read_text(encoding="utf-8"))
mat = json.loads((ORIGEN / "materiales.json").read_text(encoding="utf-8"))
inst = json.loads((AQUI / "instancias.json").read_text(encoding="utf-8"))
puestos = []
for lado_ in ("norte", "este", "sur", "oeste"):
    largo = calles.lado(lado_)[3]
    s = 14.0
    while s < largo - 14:
        p, n = calles.bordillo(lado_, s)
        s += float(rng.uniform(6.2, 7.6))
        if p is None or rng.random() < .22:
            continue
        q = p + n * 1.35
        if any(calles.tipo(*(q + o)) == calles.VIA for o in (np.array((1.8, 0)), np.array((-1.8, 0)), np.array((0, 0)))):
            continue
        puestos.append((q, calles.lado(lado_)[1]))
usados = []
for q, u in puestos:
    c = COCHES[int(rng.integers(len(COCHES)))]
    usados.append(c)
    inst["instancias"].setdefault(c, []).append([round(float(q[0]), 2), round(float(q[1]), 2), round(float(cota(*q)), 2), round(calles.rumbo(u) + float(rng.uniform(-1.5, 1.5)), 1), 1])
usados = sorted(set(usados))
for c in usados:
    inst["mallas"][c] = {k: v for k, v in ficha["mallas"][c].items() if k not in ("circula", "trafico")}
    for f in ORIGEN.glob(c + "*.glb"):
        if f.stem == c or f.stem.startswith(c + "_lod"):
            shutil.copy(f, AQUI / f.name)
# la pintura de cada coche: los colores de Verrazano, repartidos (sin esto la chapa sale blanca)
inst["colores"] = {c: [ficha["colores"][c][i % len(ficha["colores"][c])] for i in range(len(v))] for c, v in inst["instancias"].items() if ficha.get("colores", {}).get(c)}
(AQUI / "instancias.json").write_text(json.dumps(inst), encoding="utf-8")

# materiales: los comunes de los coches y los de cada modelo usado, con sus texturas
propios = json.loads((AQUI / "materiales.json").read_text(encoding="utf-8"))
nombres = set()
for c in usados:
    b = (AQUI / f"{c}.glb").read_bytes()
    j = json.loads(b[20:20 + int.from_bytes(b[12:16], "little")])
    nombres |= {x["name"] for x in j.get("materials", [])}
for n in sorted(nombres):
    propios[n] = mat[n]
    for v in mat[n].values():
        if isinstance(v, str) and v.startswith("tex/"):
            shutil.copy(ORIGEN / v, AQUI / v)
(AQUI / "materiales.json").write_text(json.dumps(propios, indent=1), encoding="utf-8")
shutil.copy(ORIGEN / "CREDITOS.md", AQUI / "CREDITOS.md")

(AQUI / "ESTADO.txt").write_text("v1\n", encoding="utf-8")
print("coches", len(puestos), "modelos", len(usados), "materiales", len(propios))
