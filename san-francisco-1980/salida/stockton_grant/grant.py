"""Las casas de Grant (615-625, 627-629, 631-645 y 531-545). Sin foto de 1980: ladrillo sobrio, ventanas de guillotina, balcones de hierro
(los que se ven en las fotos de la calle) y escaparates; la del 531-545, como en la foto de 2017 (arcos arriba y cornisa sobre ménsulas)."""
from base import *  # noqa: F403

CASAS = [
    # huella, peto, ranura, color, carpintería, pisos (cota de alféizar sobre el suelo), balcones, cornisa
    ("0008179", 46.2, "c_ladrillo_crema", "#c2a472", "#7a2e28", 4, True, "#d8d0bc"),
    ("0093818", 40.3, "c_estuco_viejo", "#c9bfa6", "#3f5a4a", 3, True, "#d6cfbb"),
    ("0003386", 37.3, "c_ladrillo_rojo", "#8a4a3a", "#dcd6c4", 2, False, "#cfc6b0"),
    ("0005311", 43.5, "c_ladrillo_crema", "#b98f52", "#e3ddcc", 3, False, "#e6e1d2"),
]


def casa(pz, bid, z1, slot, color, carp, plantas, balcones, cor):
    m = ligera(pz, f"sg_grant_{bid[-4:]}")
    arcos = bid == "0005311"
    for c in caras(bid):
        este = c.lado == "E" and c.s > 570 and c.L > 2.5
        if not este:
            lienzo(m, c, z1, "c_ladrillo_pardo", "#8a6b52")
            m.caja(c.f, -.02, c.L + .02, z1, z1 + .1, -.25, .05, "c_estuco", "#9a958a", sin=())
            continue
        g = max(c.suelos(3))
        paso = (z1 - .9 - (g + 4.3)) / max(plantas - 1, 1)
        n = max(2, round(c.L / 2.6))
        H = []
        for k in range(plantas - 1):
            z = g + 4.3 + paso * k + .6
            alto = min(2.1, paso - 1.0)
            fl = .55 if arcos and k == plantas - 2 else 0
            H += [Hueco(c.L * (i + .5) / n, z, 1.15, alto, flecha=fl, prof=.2) for i in range(n)]
        bajos = []
        nb = max(1, round(c.L / 4.2))
        for i in range(nb):
            a0, a1 = c.L * i / nb + .3, c.L * (i + 1) / nb - .3
            gg = c.suelo_en((a0 + a1) / 2)
            bajos.append(Hueco((a0 + a1) / 2, gg + .02, a1 - a0, g + 3.55 - gg, prof=.4))
        lienzo(m, c, z1, slot, color, H + bajos)
        for h in H:
            lisa(m, c.f, h, carp)
            m.alfeizar(c.f, h, "c_piedra", cor)
            if h.flecha:
                m.recercado(c.f, h, .14, .05, ARQUITRABE, "c_piedra", cor, hasta_abajo=False)
            else:
                m.dintel(c.f, h, .2, "c_piedra", cor)
            chorreton(m, c.f, h.a, h.w, h.b - .1, 1.1, slot, color, .28)
        for i, h in enumerate(bajos):
            tono = ["#7a2823", "#2f4238", "#3a322c", "#8a6a2a"][(i + int(bid[-1])) % 4]
            m.escaparate(c.f, h, color=tono, lunas=2, zocalo=.5, color_zocalo="#35302b", montante=.55)
            with m.en(0):
                for k in range(7):
                    x = h.a - h.w / 2 + .2 + (h.w - .4) * m.azar.random()
                    y = h.b + .55 + m.azar.choice([0, .5, 1.0])
                    m.torno(c.f.p(x, y, -.6), [(.03, 0), (.13, .16), (.07, .32)], "c_pintura",
                            str(m.azar.choice(["#b8503a", "#3d6f6a", "#c9a23c", "#e6dfcd", "#31507a"])), 5, marco=c.f)
        m.cornisa(c.f, 0, c.L, g + 3.75, IMPOSTA, .3, .35, "c_piedra", cor)
        m.cornisa(c.f, 0, c.L, z1 - .75, CORNISA, .6 if arcos else .42, .7, "c_piedra", cor, mensula=.7 if arcos else 0, dentellon=0 if arcos else .12)
        m.caja(c.f, -.02, c.L + .02, z1, z1 + .1, -.25, .08, "c_estuco", "#a9a394", sin=())
        if balcones:
            for k in range(plantas - 1):
                z = g + 4.3 + paso * k + .45
                a0, a1 = .5, c.L - .5
                with m.en(0, 1):
                    m.caja(c.f, a0, a1, z - .1, z, 0, .8, "c_hierro", "#23221f")
                    m.verja(c.f, a0, a1, z, .95, .16, .018, color="#1f211f", c=.77, puntas=False, travesanos=(.12, 1.0))
                    for a in (a0 + .02, a1 - .02):
                        m.barras(c.f.p([a], [z + .95], 0), c.f.p([a], [z + .95], .77), .03, "c_hierro", "#1f211f")
                    for a in np.arange(a0 + .3, a1, 2.4):
                        m.barras(c.f.p([a], [z - .6], 0), c.f.p([a], [z - .08], .7), .04, "c_hierro", "#1f211f")
        if arcos:
            m.escalera_incendios(c.f, c.L * .55, c.L - .3, [g + 4.3 + paso * k + .4 for k in range(plantas - 1)], vuelo=.85, color="#1d1f1e")
        m.bajante(c.f, .18, g + .3, z1 - .8, color="#5d584e")
        zocalo(m, c, "c_granito", "#5f5952", .25, .05)
        suciedad(m, c, 1.5, .3)
    azotea(m, huella(bid), z1 - .4, "#67625a", casetas=(((563, 45, 3, 3, 1.8),) if bid == "0008179" else ((558, -45, 3, 3, 1.8),) if bid == "0005311" else ()))


def construir(pz):
    for x in CASAS:
        casa(pz, *x)
