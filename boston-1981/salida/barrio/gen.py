"""Las casas del North End en 1981 (pieza «barrio»), por instancias: ventanas, puertas, aires y tramos de escalera son mallas repetidas;
cada manzana («bloque_mNNN») lleva muros, cornisas, tiendas, rótulos, miradores, cubiertas y chimeneas.

    python -X utf8 salida/barrio/gen.py                          todo
    python -X utf8 salida/barrio/gen.py --manzana m060,m061      solo esas (las demás no se tocan)
    python -X utf8 salida/barrio/gen.py --tanda 2/4              reparto en tandas; la última pasada cierra con --cierra
    --cierra   escribe las mallas repetidas, junta las instancias y borra las «manzana_*» de la versión anterior si están todas las manzanas

LOD1 lleva la ventana como dos rectángulos planos; LOD2, el volumen con bandas. Lo común (vecindad, estilo, tiendas, azotea) está en base.py.
"""
import argparse
import sys
from dataclasses import replace
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import base as B  # noqa: E402
from base import *  # noqa: E402,F403  (kit: np, json, Marco, Hueco, Pieza...)
from base import CORNISA, IMPOSTA, ALBARDILLA, LISO  # noqa: E402

AQUI = Path(__file__).parent
INST = AQUI / "_inst"
ANCHOS, ALTOS = (.7, 1.0, 1.15), (1.4, 1.65, 1.9)
CARPS = {"blanca": "#e6e0d2", "verde": "#23352b", "granate": "#5a1f1c"}
PIEDRA = ("c_granito_claro", "#c4c1b8")
CERCA = 90
# la aérea de c. 1976 no enseña la altura del láser: 93 Charter St queda a la del vecino (Copps Hill Te 2), supuesto
ALTOS_FOTO = {305: 11.95}
CUBIERTAS = ["#cbc8bf", "#aeaca6", "#8a877f", "#57544f"]              # clara, plateada, gris medio y oscura (40 cubiertas de la diapositiva de 1975)
NUEVO = AQUI / "_nuevo"                                              # se escribe aquí y --cierra lo cambia de golpe
# North Square la modela otra persona a medida en salida/plaza_norte (orden del director)
B.EXCLUIDOS |= {1319, 1321, 1323, 1227, 1231, 1232, 1234, 1235, 1320, 1322, 1324, 1325}


def cerca(v, lista):
    return min(lista, key=lambda x: abs(x - v))


class Casa:
    """Lo que una manzana va apuntando: sus mallas repetidas."""

    def __init__(self):
        self.inst = {}

    def pon(self, nombre, f, a, b, c=0.0):
        p = f.p(a, b, c)
        g = math.degrees(math.atan2(f.u[1], f.u[0]))
        self.inst.setdefault(nombre, []).append([round(float(p[0]), 3), round(float(p[1]), 3), round(float(p[2]), 3), round(g, 2), 1])


def talla(h):
    """El hueco redondeado a una de las ventanas tipo."""
    w, a = cerca(h.w, ANCHOS), cerca(h.h, ALTOS)
    return replace(h, w=w, h=a, prof=.16, flecha=0.0 if h.flecha < 1e-4 else (.55 if h.flecha > .3 else .16))


def tipo_ventana(h, s, carp):
    est = "medio" if h.flecha > .3 else "arco" if h.flecha > 1e-4 else "tapa" if s["hueco"] in ("tapa", "recercado") else "dintel"
    if est == "medio":
        return "barrio_v_medio", None
    return f"barrio_v_{int(h.w * 100)}_{int(h.h * 100)}_{est}_{carp}", None


def ventanas(ctx, m, f, H, s):
    """Las ventanas de una fachada de calle: instancia de cerca; en la manzana, el vidrio del fondo (LOD0) y dos rectángulos (LOD1)."""
    carp = "verde" if s["carp"] in ("#23352b", "#7b8b86", "#2b2b2b") else "granate" if s["carp"] == "#5a1f1c" else "blanca"
    for h in H:
        L, R, b0, b1 = h.a - h.w / 2, h.a + h.w / 2, h.b, h.b + h.h
        with m.en(0):
            m.cristal(f, L, R, b0, b1, -h.prof - .06, (L, R, b0, b1))
        with m.en(1):
            m.plano(f, L - .05, R + .05, b0 - .08, b1 + .14, .012, "c_pintura", CARPS[carp])
            m.cristal(f, L + .06, R - .06, b0 + .06, b1 - .06, .024, (L, R, b0, b1))
        ctx.pon(tipo_ventana(h, s, carp)[0], f, h.a, h.b)
        if s["azar"].random() < s.get("aires", .07):
            ctx.pon("barrio_aire", f, h.a, h.b)


def pared(m, f, a0, a1, b0, b1, H, slot, color):
    """Con sus huecos de cerca; liso de lejos."""
    with m.en(0):
        m.muro(f, a0, a1, b0, b1, H, slot, color, orla=0)
    with m.en(1, 2):
        m.muro(f, a0, a1, b0, b1, (), slot, color, jambas=False)


def escalera(ctx, f, a0, a1, cotas, lado):
    """Módulos de escalera de incendios: uno por piso (plataforma, baranda y tramo que sube) y la escala de caída."""
    w = cerca(a1 - a0, (2.5, 3.5, 4.5))
    a = (a0 + a1) / 2
    for i, c in enumerate(cotas):
        alto = round((cotas[i + 1] - c) / .2) * .2 if i + 1 < len(cotas) else 0.0
        ctx.pon(f"barrio_esc_{int(w * 10)}_{int(round(alto * 10))}_{'d' if lado > 0 else 'i'}", f, a, c + .12)
        lado = -lado
    ctx.pon("barrio_esc_caida", f, a - w / 2 + .35, cotas[0] + .12)


def mirador_(ctx, m, f, L, eje, cotas, alto, peto, s, prueba, hv):
    st, col = s["ladrillo"]
    caras, pl = m.mirador(f, eje - 1.25, eje + 1.25, .6)
    # solo verde muy oscuro, negro, gris y cobre apagado: en las fotos no hay miradores de color vivo
    slot, cm = ("c_cobre", "#55685c") if s["mirador"] == "cobre" else ("c_pintura", ["#1f2b22", "#191919", "#55574f"][s["k"] % 3])
    cm = prueba.get("color_mirador", cm)
    for g, a in caras:
        hu = [talla(Hueco(a / 2, c + .80, max(.7, a - .35), hv)) for c in cotas]
        hu = [replace(h, w=min(h.w, a - .1)) for h in hu]
        pared(m, g, 0, a, cotas[0] - .15, alto - peto, hu, slot, cm)
        ventanas(ctx, m, g, hu, dict(s, aires=0))
        with m.en(0, 1):
            m.cornisa(g, 0, a, alto - peto - .28, CORNISA, .16, .3, "c_pintura", s["color_cornisa"])
    with m.en(0, 1):
        m.tapa(f, pl, cotas[0] - .15, slot, cm, abajo=True)
    m.tapa(f, pl, alto - peto, "c_cubierta", None)


def casa(ctx, m, e, i, V, prueba, s, tiendas, atl):
    alto, n = e["alto"], e["plantas"]
    st, col = s["ladrillo"]
    peto = .55
    bajo = min(3.9, alto - 2.8 * (n - 1) - peto) if n > 1 else alto - peto
    bajo = max(3.0, bajo)
    piso = (alto - peto - bajo) / max(1, n - 1)
    hv = min(1.9, piso - 1.15)
    cotas = [bajo + piso * k for k in range(n - 1)]
    hecho = {"tiendas": [], "incendios": False, "mirador": False}
    L_ = B.lados(e, i, V)
    principal = max((k for k, x in enumerate(L_) if x[2] == "calle"), key=lambda k: L_[k][1], default=None)
    por_poner = list(prueba.get("tiendas", []))                        # cada rótulo probado se pone una vez, empezando por la fachada mayor
    for k, (f, L, tipo, tapado) in sorted(enumerate(L_), key=lambda x: x[0] != principal):
        if tipo == "medianera":
            # La casa vecina puede pertenecer a otra manzana, tener otra altura o terminar a mitad del muro.
            # Cerrar el volumen entero evita ver el interior desde el callejón y al cambiar de nivel.
            color = varia(col, .08, s["azar"]) if tapado < alto - .2 else col
            m.muro(f, 0, L, -1.5, alto, (), st, color, jambas=False)
            continue
        frente = tipo == "calle"
        if L < 2.2:
            m.muro(f, 0, L, -1.5, alto, (), st, col, jambas=False)
            continue
        nv = max(1, int(round((L - .5) / (s["paso"] if frente else 2.9))))
        calle_b = max(-.6, min(1.2, float(B.cota(*f.p(L / 2, 0)[:2])) - e["z"]))
        H = []
        for c in cotas:
            fl = .16 if s["hueco"] == "arco" else 0.0
            if frente and prueba.get("medio_punto"):
                H += B.huecos_fila(L, nv, c + .70, 1.15, hv + .2, flecha=.55)
            elif frente and prueba.get("pares"):
                H += [Hueco(h.a + d, h.b, .7, h.h) for h in B.huecos_fila(L, max(1, int(round(L / 2.6))), c + .80, 1.0, hv) for d in (-.45, .45)]
            else:
                H += B.huecos_fila(L, nv, c + .80, s["ancho"] if frente else .9, hv, flecha=fl)
        if frente:
            H = [talla(h) for h in H]
        comercial = frente and tiendas and L > 3.6 and bajo >= 3.3
        mir = frente and k == principal and s["mirador"] != "no" and nv >= 3 and len(cotas) >= 2
        ejes = ([L * .27, L * .73] if prueba.get("dos_miradores") and L > 7 else [L / 2]) if mir else []
        H = [h for h in H if not any(abs(h.a - x) < 1.6 for x in ejes)]
        esc = frente and s["incendios"] and len(cotas) >= 2 and nv >= 2 and not mir and (k == principal or L > 9)
        if esc or (not frente and len(cotas) >= 2 and nv >= 2 and s["azar"].random() < .3):
            a0 = L / nv * (0 if nv < 3 else (nv - 2) // 2) + .15
            a1 = min(L - .15, a0 + 2 * L / nv - .3)
            escalera(ctx, f, a0, a1, cotas, 1 if s["azar"].random() < .5 else -1)
            hecho["incendios"] = True
        PB, puertas = [], []
        if comercial:
            res = L > 6.0
            x0 = 1.9 if res else 0.0
            nt = max(1, int((L - x0) // 6.0))
            paso = (L - x0) / nt
            for t in range(nt):
                nombre = por_poner.pop(0)["nombre"] if por_poner else None
                with m.en(0, 1):
                    B.tienda(m, f, x0 + paso * t, x0 + paso * (t + 1), calle_b, bajo - calle_b, s, nombre, atl, bool(nombre))      # toldo solo donde la foto lo enseña
                with m.en(2):
                    m.muro(f, x0 + paso * t, x0 + paso * (t + 1), -1.2, bajo, (), "c_pintura", "#2f2c28", jambas=False)
                hecho["tiendas"].append(nombre or "sin letras")
            if res:
                h = Hueco(.95, calle_b + .32, 1.15, 2.75, prof=.30)
                pared(m, f, 0, x0, -1.2, bajo, [h], st, col)
                ctx.pon(f"barrio_portal_recto_{s['pi']}", f, .95, calle_b)
            with m.en(0, 1):
                m.cornisa(f, 0, L, bajo - .12, IMPOSTA, .14, .24, s["piedra"][0], s["piedra"][1])
        else:
            pb = B.huecos_fila(L, nv, calle_b + 1.25, s["ancho"] if frente else .9, min(1.9, bajo - calle_b - 1.6), flecha=.16 if s["hueco"] == "arco" else 0.0)
            if frente:
                pb = [talla(h) for h in pb]
            if frente and k == principal and pb:
                j = int(s["azar"].integers(len(pb))) if nv < 4 else nv // 2
                a = pb[j].a
                pb.pop(j)
                if prueba.get("puerta_rombos"):
                    puertas.append(Hueco(a, calle_b + .32, 1.3, 2.6, prof=.20))
                    ctx.pon("barrio_portal_rombos", f, a, calle_b)
                else:
                    arco = s["hueco"] == "arco"
                    puertas.append(Hueco(a, calle_b + .32, 1.15, 3.0 if arco else 2.75, flecha=.575 if arco else 0.0, prof=.30))
                    ctx.pon(f"barrio_portal_{'arco' if arco else 'recto'}_{s['pi']}", f, a, calle_b)
            PB = pb
        abajo = bajo if comercial or (frente and prueba.get("bajo_blanco")) else -1.5
        if abajo == bajo and not comercial:
            pared(m, f, 0, L, -1.5, bajo, PB + puertas, "c_ladrillo_pintado", "#dedbd0")
            pared(m, f, 0, L, bajo, alto, H, st, col)
        else:
            if frente:
                pared(m, f, 0, L, abajo, alto, H + PB + puertas, st, col)
            else:
                m.muro(f, 0, L, abajo, alto, (), st, col, jambas=False)
        if frente:
            ventanas(ctx, m, f, H + PB, s)
        else:
            for h in H + PB:                                          # traseras y patios: luna y alféizar sobre muro liso
                a0_, a1_ = h.a - h.w / 2, h.a + h.w / 2
                with m.en(0, 1):
                    m.cristal(f, a0_, a1_, h.b, h.b + h.h, .012, (a0_, a1_, h.b, h.b + h.h))
                with m.en(0):                                         # marco, alféizar y dintel: se ven desde la calle
                    for x0, x1, y0, y1 in ((a0_, a0_ + .07, h.b, h.b + h.h), (a1_ - .07, a1_, h.b, h.b + h.h), (a0_, a1_, h.b + h.h - .07, h.b + h.h), (a0_, a1_, h.b + h.h * .5 - .03, h.b + h.h * .5 + .03)):
                        m.plano(f, x0, x1, y0, y1, .022, "c_pintura", s["carp"])
                    m.caja(f, a0_ - .08, a1_ + .08, h.b - .09, h.b, 0, .07, *PIEDRA)
                    m.caja(f, a0_ - .1, a1_ + .1, h.b + h.h, h.b + h.h + .18, 0, .04, *PIEDRA)
        if frente:
            with m.en(2):                                             # de lejos: una banda por planta
                for c in cotas:
                    m.cristal(f, .3, L - .3, c + .8, c + .8 + hv, .02, (.3, L - .3, c + .8, c + .8 + hv), cortina=("nada", 0))
            if not comercial and not puertas:
                with m.en(0, 1):
                    m.caja(f, -.01, L + .01, min(calle_b, 0) - .6, calle_b + .55, -.02, .045, "c_granito", "#8f8c86")
        if frente and L > 3:
            r = s["azar"]
            with m.en(0):
                m.bajante(f, .14 if r.random() < .5 else L - .14, calle_b, alto - .6, color=str(r.choice(["#6d675e", "#3d3b37", "#5f7266"])))
                a = float(r.uniform(.4, L - .7))
                m.caja(f, a, a + .28, calle_b + 1.1, calle_b + 1.55, 0, .11, "c_pintura", "#4c4b46")
                m.barras(f.p([a + .14], calle_b + 1.55, .04), f.p([a + .14], bajo - .2, .04), .025, "c_hierro", "#222222", lados=3)
                y = np.array([bajo - .2, bajo - .27, bajo - .2])
                m.barras(f.p([.1, L / 2], y[:2], .05), f.p([L / 2, L - .1], y[1:], .05), .018, "c_hierro", "#1c1c1c", lados=3)
                for c in cotas:                                             # parches de ladrillo y churretes, en el paño ciego sobre cada fila
                    for _ in range(int(r.integers(0, 3))):
                        x, y0 = float(r.uniform(.2, max(.3, L - 1.2))), c + float(r.uniform(.1, .45))
                        m.plano(f, x, x + float(r.uniform(.3, 1.0)), y0, y0 + float(r.uniform(.12, .3)), .006, st, varia(col, .22, r))
                m.plano(f, 0, L, min(calle_b, 0) - .2, calle_b + .12, .05, "c_granito", "#5d5a54")   # zócalo sucio
        for eje in ejes:
            mirador_(ctx, m, f, L, eje, cotas, alto, peto, s, prueba, hv)
            hecho["mirador"] = True
        if frente and s["imposta"]:
            with m.en(0):
                for c in cotas[1:]:
                    m.cornisa(f, 0, L, c + .62, IMPOSTA, .07, .16, s["piedra"][0], s["piedra"][1])
        if frente and prueba.get("galerias") and L > 4:
            for c in cotas:
                m.caja(f, .1, L - .1, c + .02, c + .14, 0, 1.0, "c_hormigon", "#b9b4aa", sin=())
                with m.en(0, 1):
                    m.barras(f.p([.1], c + 1.1, .98), f.p([L - .1], c + 1.1, .98), .05, "c_hierro", "#2a2a2a", lados=3)
                with m.en(0):
                    x = np.arange(.15, L - .1, .4)
                    m.barras(f.p(x, c + .14, .98), f.p(x, c + 1.1, .98), .02, "c_hierro", "#2a2a2a", lados=3)
        if frente and k == principal and prueba.get("marquesina"):
            m.caja(f, 0, L, bajo - .42, bajo - .12, 0, 1.6, "c_pintura", "#d6cfbb", sin=())
        if frente and k == principal and prueba.get("panel"):
            m.caja(f, L - 3.6, L - .2, bajo + .1, bajo + 4.9, .5, .65, "c_pintura", "#e8e6de", sin=())
        if frente:
            with m.en(0, 1):
                if s["cornisa"] == "metal":
                    m.cornisa(f, 0, L, alto - .62, CORNISA, .48, .62, "c_pintura", s["color_cornisa"], vueltas=(1, 1))
                elif s["cornisa"] == "ladrillo":
                    with m.en(0):
                        m.dentellones(f, .05, L - .05, alto - .62, .14, .14, .07, st, col)
                    m.cornisa(f, 0, L, alto - .48, IMPOSTA, .14, .34, st, varia(col, .12, s["azar"]))
                else:
                    m.cornisa(f, 0, L, alto - .24, ALBARDILLA, .12, .24, s["piedra"][0], s["piedra"][1])
            with m.en(2):
                m.caja(f, 0, L, alto - .5, alto, 0, .2, "c_pintura", s["color_cornisa"])
            if s["azar"].random() < .35 and k == principal:
                with m.en(0):
                    m.bajante(f, L - .12, calle_b, alto - .6, color="#6d675e")
    z = e["z"] + alto - peto
    p = e["pl"]
    if prueba.get("atico"):                                          # ático blanco retranqueado con su hilera de ventanas
        q = p.mean(0) + (p - p.mean(0)) * .8
        for g, l in marcos_de(q, z):
            with m.en(0, 1, 2):
                m.muro(g, 0, l, 0, 3.0, (), "c_ladrillo_pintado", "#e4e1d8", jambas=False)
            nv = int(l // 1.6)
            for k in range(nv):
                a = l / nv * (k + .5)
                with m.en(0, 1):
                    m.plano(g, a - .5, a + .5, .9, 2.4, .015, "c_pintura", "#34332f")
                    m.cristal(g, a - .42, a + .42, .98, 2.32, .025, (a - .42, a + .42, .98, 2.32))
        T2 = triangular(q)
        m.tri(B.interior(np.column_stack([q, np.full(len(q), z + 3.0)])[T2]), "c_estuco", B.BLANCA)
    T = triangular(p)
    tono = s["cubierta"]
    with m.en(2):
        caras = np.column_stack([p, np.full(len(p), z + peto - .1)])[T]
        if tono == B.BLANCA:
            m.tri(B.interior(caras), "c_estuco", tono)
        else:
            m.tri(caras, "c_cubierta", tono)
    with m.en(0, 1):
        B.azotea(m, e, s, peto)
    return hecho


# ------------------------------------------------------------------ mallas repetidas

PIEDRAS_PORTAL = [("c_granito_claro", "#c4c1b8"), ("c_arenisca", "#8a5f4a")]
F0 = Marco((0, 0, 0), (1, 0, 0))                                      # en el origen, mirando al sur: el giro de la instancia es el de f.u


def modela(m, nombre):
    f = F0
    q = nombre.split("_")
    if nombre == "barrio_aire":
        with m.en(0):
            m.caja(f, -.30, .30, 0, .36, -.16, .24, "c_acero", "#9a9a94", sin=())
            m.plano(f, -.26, .26, .05, .31, .241, "c_hierro", "#55554f")
        return
    if q[1] == "v":
        if q[2] == "medio":
            h, color, est = Hueco(0, 0, 1.15, 1.9, flecha=.55, prof=.22), CARPS["blanca"], "medio"
        else:
            w, a, est, color = int(q[2]) / 100, int(q[3]) / 100, q[4], CARPS[q[5]]
            h = Hueco(0, 0, w, a, flecha=.16 if est == "arco" else 0.0, prof=.16)
        w2, H, z = h.w / 2, h.h - h.flecha, -h.prof + .02
        with m.en(0):                                                 # el vidrio lo pone la manzana: aquí marco, travesaño, alféizar y dintel
            for a0, a1, b0, b1 in ((-w2, -w2 + .07, 0, H), (w2 - .07, w2, 0, H), (-w2 + .07, w2 - .07, 0, .09), (-w2 + .07, w2 - .07, H - .07, H), (-w2 + .07, w2 - .07, H * .5 - .03, H * .5 + .03)):
                m.plano(f, a0, a1, b0, b1, z, "c_pintura", color)
            m.caja(f, -w2 - .08, w2 + .08, -.09, 0, 0, .07, *PIEDRA)
            m.plano(f, -.015, .015, .09, H * .5 - .03, z, "c_pintura", color)          # parteluz de las dos hojas
            m.plano(f, -.015, .015, H * .5 + .03, H - .07, z, "c_pintura", color)
            for a0, a1 in ((-w2 - .04, -w2 + .025), (w2 - .025, w2 + .04)):             # cerco, con su grueso
                m.caja(f, a0, a1, 0, H, -.05, .012, "c_pintura", color)
        if est in ("arco", "medio"):
            with m.en(0):
                x = h.arco(6 if est == "arco" else 10)
                g = .2
                for (a, b), (c, d) in zip(x[:-1], x[1:]):
                    m.cuad([f.p([a, c, c, a], [b, d, d + g, b + g], .02)], "c_ladrillo_rojo", "#8a4636", marco=f)
            with m.en(1, 2):
                m.plano(f, -w2, w2, H, h.h, .02, "c_ladrillo_rojo", "#8a4636")
        else:
            alto = .24 if est == "tapa" else .2
            with m.en(0):
                m.caja(f, -w2 - .12, w2 + .12, H, H + alto, 0, .04, *PIEDRA)
                if est == "tapa":
                    m.caja(f, -w2 - .16, w2 + .16, H + alto, H + alto + .08, 0, .11, *PIEDRA)
            with m.en(1, 2):
                m.plano(f, -w2 - .12, w2 + .12, H, H + alto, .02, *PIEDRA)
        return
    if q[1] == "portal":
        if q[2] == "rombos":
            with m.en(0, 1):
                B.puerta_rombos(m, f, 0, 0)
            return
        arco = q[2] == "arco"
        st, col = PIEDRAS_PORTAL[int(q[3])]
        h = Hueco(0, .32, 1.15, 3.0 if arco else 2.75, flecha=.575 if arco else 0.0, prof=.30)
        with m.en(0, 1):
            m.puerta(f, h, hojas=2, color="#4a3222" if q[3] == "0" else "#23352b", montante=0, paneles=((.10, .40, 0), (.46, .93, 1)))
            m.recercado(f, h, .18, .07, LISO, st, col, hasta_abajo=True)
            m.caja(f, -.85, .85, h.b + h.h + .18, h.b + h.h + .32, 0, .26, st, col)
            m.escalones(f, -.72, .72, -.02, .32, .28, "c_granito", "#9b9892")
        with m.en(0):
            m.caja(f, .68, .82, 1.45, 1.75, 0, .045, "c_bronce", "#8a7648")            # timbres
            for y in (1.5, 1.58, 1.66):
                m.plano(f, .72, .78, y, y + .035, .047, "c_negro", "#1a1a1a")
            m.caja(f, -.95, -.68, 1.25, 1.55, 0, .09, "c_pintura", "#4f4d47")            # buzones
            m.caja(f, -.12, .12, h.b + h.h + .34, h.b + h.h + .48, 0, .02, "c_pintura", "#e9e6da")  # número
        return
    sl, color, v = "c_hierro", "#1d1f1e", .85
    if q[2] == "caida":
        with m.en(0, 1):
            for d in (-.18, .18):
                m.barras(f.p(d, .8, v * .6), f.p(d, -1.7, v * .6), .035, sl, color, lados=3)
        with m.en(0):
            y = np.arange(-1.55, .7, .32)
            m.barras(f.p(-.18, y, v * .6), f.p(.18, y, v * .6), .022, sl, color, lados=3)
        return
    w, alto, lado = int(q[2]) / 10, int(q[3]) / 10, 1 if q[4] == "d" else -1
    a0, a1 = -w / 2, w / 2
    with m.en(0, 1):
        m.caja(f, a0, a1, -.06, 0, .02, v, sl, color, sin=())
        p = f.p([a0, a0, a1, a1], .95, [0, v, v, 0])
        m.barras(p[:-1], p[1:], .035, sl, color, lados=3)
        if alto:
            x0, x1 = (a0 + .3, a1 - .5) if lado > 0 else (a1 - .3, a0 + .5)
            for c in (.25, .65):
                m.barras(f.p(x0, 0, c), f.p(x1, alto, c), .05, sl, color, lados=3)
    with m.en(0):
        x = np.arange(a0, a1 + .01, .15)
        m.cuad(f.p(np.stack([x - .01, x + .01, x + .01, x - .01], 1), np.array([0, 0, .95, .95]), v), sl, color, marco=f)
        m.barras(f.p([a0 + .05, a1 - .05], -.55, 0), f.p([a0 + .05, a1 - .05], -.06, v - .08), .035, sl, color, lados=3)
        if alto:
            for t in np.linspace(.06, .96, 11):                               # peldaños
                x, y = x0 + (x1 - x0) * t, alto * t
                m.cuad([f.p([x - .09, x + .09, x + .09, x - .09], [y] * 4, [.65, .65, .25, .25])], sl, color, marco=f)


# ------------------------------------------------------------------ todo

def exclusiones():
    """Ids que otra pieza hace a medida: todas las listas de datos/exclusiones/*.json."""
    fuera = set()

    def saca(x):
        if isinstance(x, dict):
            x = [x["id"]] if "id" in x else list(x.values())
        if isinstance(x, list):
            for y in x:
                saca(y)
        elif isinstance(x, int) or (isinstance(x, str) and x.isdigit()):
            fuera.add(int(x))
    for f in sorted((RAIZ / "datos" / "exclusiones").glob("*.json")):
        saca(json.loads(f.read_text(encoding="utf-8")))
    return fuera


def prepara(datos):
    from cota import cota
    B.cota = cota
    D = json.loads(Path(datos).read_text(encoding="utf-8"))
    D = D if isinstance(D, list) else D["edificios"]
    E = []
    B.EXCLUIDOS |= exclusiones()
    for d in D:
        if d.get("existia_1981") is False or d["id"] == 1316 or len(d.get("p", [])) < 3:
            continue
        p = B.limpia(B.RECORTES[d["id"]] + d["p"][1:] if d["id"] in B.RECORTES else d["p"])
        z = d.get("z_suelo")
        z = float(cota(*p.mean(0))) if z is None else float(z)
        n = d.get("plantas") or max(1, round(float(d.get("alto") or 14) / 3.3))
        alto = float(d.get("alto") or n * 3.25 + .9)
        alto = ALTOS_FOTO.get(d["id"], alto)
        if abs((alto - .9) / n - 3.2) > .8:
            n = max(1, round((alto - .9) / 3.2))
        n = int(max(1, min(int(n), max(1, int((alto - .5) // 2.75)))))
        E.append(dict(d, pl=p, z=z, alto=max(3.2, alto), plantas=n, mia=d.get("pieza") == "barrio" and alto >= 2.5 and d["id"] not in B.EXCLUIDOS))
    return E


def muestras(p):
    """Puntos cada 0,5 m dentro de una huella."""
    lo, hi = p.min(0), p.max(0)
    X, Y = np.meshgrid(np.arange(lo[0] + .2, hi[0], .5), np.arange(lo[1] + .2, hi[1], .5))
    Q = np.column_stack([X.ravel(), Y.ravel()])
    Q = Q[B.dentro(p, Q)] if len(Q) else Q
    return Q if len(Q) else p.mean(0)[None]


def sin_repetidas(E):
    """Huellas montadas unas sobre otras (tasación por pisos): de las mías no se levanta la que quede tapada al 80 % por lo que ya se levanta."""
    puestas, quitadas = [], []
    for e in sorted(E, key=lambda e: (e["mia"], -B.geo_area(e["pl"]), -e["alto"], e["id"])):
        if e["mia"]:
            Q = muestras(e["pl"])
            tapado = np.zeros(len(Q), bool)
            lo, hi = e["pl"].min(0), e["pl"].max(0)
            for p in puestas:
                if (p.max(0) > lo).all() and (p.min(0) < hi).all():
                    tapado |= B.dentro(p, Q)
            if tapado.mean() >= .8:
                e["mia"] = False
                quitadas.append(e["id"])
                continue
        puestas.append(e["pl"])
    print(f"huellas repetidas quitadas: {len(quitadas)}")
    return quitadas


def lee(f):
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--datos", default=str(RAIZ / "datos" / "edificios.json"))
    ap.add_argument("--manzana", default="")
    ap.add_argument("--tanda", default="")
    ap.add_argument("--cierra", action="store_true")
    ap.add_argument("--sin-oclusion", action="store_true")
    ar = ap.parse_args()
    E = prepara(ar.datos)
    NUEVO.mkdir(exist_ok=True)
    sin_repetidas(E)
    V = B.Vecinos(E)
    mias = [e for e in E if e["mia"]]
    G, _ = B.manzanas(mias)
    indice = {id(e): i for i, e in enumerate(E)}
    pruebas = lee(AQUI / "pruebas.json")
    asigna = B.reparte(mias, pruebas)
    nombres = sorted({t["nombre"] for p in pruebas.values() for t in p.get("tiendas", [])})
    atl = B.atlas(nombres, AQUI / "tex" / "rotulos.png")

    def pieza():
        pz = Pieza("barrio")
        pz.dir = NUEVO
        pz.material("barrio_rotulos", tipo="opaco", color="tex/rotulos.png", color_vertice=True, lado_m=1.0, media=[1.0, 1.0, 1.0])
        return pz

    pedidas = [x for x in ar.manzana.split(",") if x]
    if ar.tanda:
        a, b = map(int, ar.tanda.split("/"))
        pedidas = list(G)[a - 1::b]
    elif not pedidas:
        pedidas = list(G)
    INST.mkdir(exist_ok=True)
    if not ar.tanda and (not ar.manzana):                               # tirada entera: fuera las apuntadas de antes
        for x in INST.glob("*.json"):
            x.unlink()
    usados = {}
    for nombre, g in G.items():
        if nombre not in pedidas:
            continue
        pz = pieza()
        m = pz.malla(f"bloque_{nombre}", pantallas=(1.0, .35, .12))
        ctx, ficha = Casa(), {}
        for j in g:
            e = mias[j]
            prueba = asigna.get(id(e), {})
            c = e["pl"].mean(0)
            s = B.estilo(e, prueba, [k for (q, k) in usados.values() if np.hypot(*(q - c)) < 18])
            s["pi"] = int(s["azar"].integers(2))
            s["cubierta"] = prueba.get("cubierta") or str(s["azar"].choice(CUBIERTAS, p=[.34, .25, .34, .07]))
            usados[e["id"]] = (c, s["k"])
            calle = str(e.get("calle") or "").lower()
            tiendas = bool(prueba.get("tiendas")) or (any(x in calle for x in B.CALLES_TIENDAS) and s["azar"].random() < (.9 if ("hanover" in calle or "salem" in calle) else .45))
            hecho = casa(ctx, m, e, indice[id(e)], V, prueba, s, tiendas, atl)
            ficha[str(e["id"])] = {
                "manzana": nombre, "calle": e.get("calle"), "numero": e.get("numero"), "plantas": e["plantas"], "alto": round(e["alto"], 2),
                "ladrillo": s["ladrillo"], "cubierta": s["cubierta"], "huecos": s["hueco"], "cornisa": s["cornisa"], **hecho,
                "con_prueba_propia": bool(prueba), "prueba": prueba.get("fuente"),
                "supuesto": sorted({"color de ladrillo", "ventanas y dinteles", "cornisa", "escalera de incendios", "mirador", "bajo comercial y rótulo", "azotea"} - set(prueba.get("prueba_de", []))),
            }
        tris = [m.triangulos(n) for n in range(3)]
        pz.guardar(oclusion=not ar.sin_oclusion, rayos=10, dist=2.0, solo={m.nombre}, suelo=hasattr(geo, "terreno"))
        (INST / f"{nombre}.json").write_text(json.dumps({"inst": ctx.inst, "ficha": ficha, "tris": tris}, ensure_ascii=False), encoding="utf-8")

    # ---- las repetidas: las de todas las manzanas ya hechas
    hechas = {n: lee(INST / f"{n}.json") for n in G if (INST / f"{n}.json").exists()}
    todas = {}
    for d in hechas.values():
        for k, v in d["inst"].items():
            todas.setdefault(k, []).extend(v)
    pz = pieza()
    for k in sorted(todas):
        m = pz.malla(k, instancias=todas[k], colision="ninguna", distancia_max=CERCA, pantallas=(1.0, .06, .02))
        modela(m, k)
    pz.guardar(oclusion=not ar.sin_oclusion, rayos=16, dist=1.0, solo=set(todas), suelo=False)

    # ---- instancias.json limpio: solo lo que existe; y el cambio
    completo = len(hechas) == len(G)
    if completo and ar.cierra:
        I = lee(NUEVO / "instancias.json")
        vale = set(todas) | {f"bloque_{n}" for n in hechas}
        for x in ("mallas", "instancias"):
            I[x] = {k: v for k, v in I[x].items() if k in vale}
        (NUEVO / "instancias.json").write_text(json.dumps(I, ensure_ascii=False), encoding="utf-8")
        nuevos = {x.name for x in NUEVO.glob("*.glb") if x.stem.split("_lod")[0] in vale}
        for x in [*nuevos, "materiales.json", "instancias.json"]:
            (NUEVO / x).replace(AQUI / x)
        for x in AQUI.glob("*.glb"):
            if x.name not in nuevos:
                x.unlink()
    ficha = {}
    for d in hechas.values():
        ficha.update(d["ficha"])
    (RAIZ / "datos" / "investigacion" / "barrio.json").write_text(json.dumps(ficha, ensure_ascii=False, indent=1), encoding="utf-8")

    tris = np.array([d["tris"] for d in hechas.values()]).sum(0)
    rep = np.zeros(3, int)
    for k, L in todas.items():
        m = Malla(k, pz)
        modela(m, k)
        rep += np.array([m.triangulos(n) for n in range(3)]) * len(L)
    ficheros = [x for x in (AQUI if completo and ar.cierra else NUEVO).glob("*.glb") if x.name.startswith(("bloque_", "barrio_"))]
    print(f"manzanas {len(hechas)}/{len(G)} · casas {len(ficha)} · tipos repetidos {len(todas)} · instancias {sum(map(len, todas.values()))}")
    print(f"triángulos en manzanas {tris.tolist()} · en instancias {rep.tolist()} · total {(tris + rep).tolist()}")
    print(f"GLB nuevos {sum(x.stat().st_size for x in ficheros) / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
