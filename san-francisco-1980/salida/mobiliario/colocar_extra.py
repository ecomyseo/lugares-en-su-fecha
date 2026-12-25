# Se ejecuta dentro de gen.py (comparte pon, final, inst, bordillo...). Colocación de lo añadido el 24/12.
# Las esquinas van fundidas en una sola malla cada una (menos llamadas de dibujo); su eje x local es s y el y local es t.
PARTES = []      # [grupo, nombre, s, t, apoyo (hueco del pie sobre el suelo), caja [s0, s1, t0, t1] o null si cuelga]
RV = []          # objetos nuevos para el inventario


def nuevo(tipo, nombre, s, t, fuente, ano):
    x, y = map(float, geo.de_calle(s, t))
    RV.append({"id": f"RV-mob-{len(RV) + 1:03d}", "pieza": "mobiliario", "tipo": tipo, "nombre": nombre, "s": round(float(s), 2),
               "t": round(float(t), 2), "x": round(x, 2), "y": round(y, 2), "z": round(suelo(x, y), 2), "fuente": fuente,
               "ano_fuente": ano, "en_1980": "si"})
    return RV[-1]["id"]


def z_de(s, t):
    return suelo(*map(float, geo.de_calle(s, t)))


def grupo(nombre, s0, t0, partes, z_fijo=None):
    """partes = [(nombre, constructor(m, L), s, t, giro, colgado)]"""
    z0 = z_de(s0, t0) if z_fijo is None else z_fijo
    listas = []
    for nom, f, s, t, giro, colgado in partes:
        dz = z_de(s, t) - z0 if z_fijo is None else (0.012 if nom.startswith("felpudo") else 0.0)
        m = Malla()
        m.zs = 0.0
        f(m, 0)
        P = np.concatenate([np.concatenate(g[0]) for g in m.g.values()])
        c, sn = math.cos(math.radians(giro)), math.sin(math.radians(giro))
        Q = np.stack([s + c * P[:, 0] - sn * P[:, 1], t + sn * P[:, 0] + c * P[:, 1]], 1)
        hueco, caja = 0.0, None
        if not colgado and z_fijo is not None:
            bajo = Q[P[:, 2] < 1.6]
            caja = [round(float(v), 2) for v in (bajo[:, 0].min(), bajo[:, 0].max(), bajo[:, 1].min(), bajo[:, 1].max())]
        elif not colgado:
            pie = P[:, 2] < P[:, 2].min() + 0.012
            hueco = max(float(z_de(s, t) + P[i, 2] - z_de(*Q[i])) for i in np.flatnonzero(pie))
            if hueco > 0.012:  # en cuesta se hunde hasta que el canto alto toca
                dz -= hueco - 0.01
                hueco = 0.01
            bajo = Q[P[:, 2] < 1.6]
            caja = [round(float(v), 2) for v in (bajo[:, 0].min(), bajo[:, 0].max(), bajo[:, 1].min(), bajo[:, 1].max())]
        listas.append((f, (s - s0, t - t0, dz), giro, dz))
        PARTES.append([nombre, nom, round(float(s), 2), round(float(t), 2), round(hueco, 3), caja])

    def hacer(m, L):
        for f, pos, giro, dz in listas:
            m.zs = dz
            with m.en(pos, giro):
                f(m, L)
        m.zs = 0.0
    ob.modelo(nombre, "compleja", pantallas=(1.0, 0.22, 0.06))(hacer)
    x, y = map(float, geo.de_calle(s0, t0))
    inst[nombre] = [[round(x, 3), round(y, 3), round(z0, 3), round(ang_u % 360, 2), 1.0]]


def K(s, lado, d=0.4):
    """t a d metros del bordillo hacia dentro de la acera."""
    return bordillo(s, lado) + lado * d


ob.modelo("farola_plana_fairmont")(partial(ob.farola_plana, col="#6f736d", brazo=2.7))
ob.modelo("alarma_casita")(ex.farola_alarma_casita)
ob.modelo("maceton", "caja")(ex.maceton)
ob.modelo("banco_plaza", "caja")(ex.banco_madera)
ob.modelo("garita_detalles", "ninguna", pantallas=(1.0, 0.3, 0.1))(ex.garita_detalles)
ob.modelo("pegatinas_farola", "ninguna", sombra=False, dist=45)(ex.con_pegatinas(
    [(1.45, 20, 0, 0.13, 0.17), (1.62, 205, 2, 0.11, 0.14), (1.2, 150, 3, 0.12, 0.15)]))
ob.modelo("hierbas_pie", "ninguna", sombra=False, dist=40)(ex.hierbas)

sgar = next(q for q in mios if q["id"] == "PS-019")
pon(None, "garita_detalles", sgar["s"], sgar["t"], 0, z=z_de(sgar["s"], sgar["t"]))

# ---- macetones de Grant ante Old St. Mary's (3-08-1979); el arbolito lo pone vegetación
macetas = []
for k, t in enumerate((22.0, 26.0, 30.3, 34.0, 38.2, 43.0)):
    s = 586.25 + (0.04, -0.03, 0.02, -0.02, 0.03, 0.0)[k]
    pon(None, "maceton", s, t, (k * 67) % 360, (1.0, 0.98, 1.01, 0.99, 1.0, 0.97)[k])
    x, y = map(float, geo.de_calle(s, t))
    macetas.append([round(x, 3), round(y, 3), round(inst["maceton"][-1][2] + ex.Z_TIERRA * inst["maceton"][-1][4], 3), 0.38])
    nuevo("maceton", "Macetón redondo de hormigón de la acera este de Grant", s, t, "Craig Sanders, Grant hacia el norte (Flickr 49899506587)", 1979)
tmp = AQUI / "macetones.tmp"
tmp.write_text(json.dumps(macetas), encoding="utf-8")
os.replace(tmp, AQUI / "macetones.json")

F54 = "Jon Porter, 3-08-1979 (54705032815)"
CS = "Craig Sanders, 1979 (Flickr 49899506587)"
WG = "Tim Welsh, mayo de 1983"
KE = "Craig Sanders, 1979 (Flickr 49873848131)"

# ---- Grant sureste
sd, td = final["SG-034"]
al = a_la_acera(590.5, -9.7, 0.3)
grupo("esq_grant_se", 590.0, -10.0, [
    ("mastil_grant", ex.mastil_grant, *a_la_acera(587.6, -9.6, 0.3), 0, False),
    ("alarma", ex.farola_alarma_casita, *al, 90, False),
    ("cabina_1", ex.cabina_oro, 596.8, -10.2, 90, False),
    ("cabina_2", ex.cabina_oro, 597.82, -10.2, 90, False),
    ("one_way", ex.senal_en_poste("one_way_i", 0.9, 0.3, 2.9), sd, td, 180, True),
])
nuevo("semaforo", "Mástil gris de Grant SE con brazo, luminaria, semáforo y placa GRANT", 587.6, -9.6, F54, 1979)
nuevo("otro", "Poste rojo de alarma de Grant SE", *al, F54, 1979)
nuevo("cabina", "Cabina de teléfono de marco dorado", 596.8, -10.2, F54, 1979)
nuevo("cabina", "Cabina de teléfono de marco dorado", 597.82, -10.2, F54, 1979)

# ---- Grant noreste
ne = a_la_acera(586.4, 9.4, 0.35)
grupo("esq_grant_ne", 588.0, 11.0, [
    ("poste_ne", ex.poste_ne_grant, *ne, 0, False),
    ("caja_blanca", ex.expendedor_blanco_patas, 587.5, 9.45, 90, False),
    ("caja_amarilla", ex.expendedor_amarillo, 589.0, 9.5, 92, False),
    ("bolardo_blanco", ex.bolardo_blanco, *a_la_acera(590.2, 8.6, 0.3), 0, False),
    ("papelera_arido", ex.papelera_arido, 589.3, 13.3, 184, False),
    ("cabina_pagoda", ex.cabina_pagoda, 590.2, 28.0, 180, False),
])
hid = a_la_acera(585.9, 13.0, 0.3)
pon(None, "hidrante", *hid, 180)
nuevo("hidrante", "Boca de incendio blanca de Grant NE", *hid, CS, 1979)
nuevo("senal", "Semáforo y placa CALIFORNIA de Grant NE", *ne, CS, 1979)
nuevo("cabina", "Cabina de teléfono con tejadillo de pagoda", 590.2, 28.0, CS, 1979)
nuevo("papelera", "Papelera de árido junto a la iglesia", 589.3, 13.3, WG, 1983)
nuevo("quiosco", "Cajas de periódicos de Grant NE", 588.2, 9.5, WG, 1983)

# ---- Grant noroeste
sd, td = final["SG-031"]
grupo("esq_grant_no", 576.0, 12.0, [
    ("litter", ex.senal_en_poste("litter", 0.52, 0.6, 2.75), sd, td, 270, True),
    ("caballete", ex.caballete, 575.6, 12.4, 265, False),
    ("expositor", ex.expositor_rojo, 575.9, 13.6, 270, False),
])
nuevo("otro", "Caballete de anuncios y expositor rojo de Grant NO", 575.7, 13.0, CS, 1979)

# ---- California con Mason y ante la mansión
grupo("esq_mason", 138.0, 14.0, [
    ("farola_semaforo", ex.esquina_mason, *a_la_acera(137.5, 11.4, 0.3), 270, False),
    ("placas", ex.placas_mason, *a_la_acera(138.8, 13.6, 0.3), 0, False),
    ("caja_verde", ex.caja_verde, 138.0, 17.0, 0, False),
    ("aparcar_1", ex.poste_senal([("aparcar_rojo", 0.3, 0.55, 2.8, 0)], 3.05), 138.4, 24.0, 0, False),
    ("aparcar_2", ex.poste_senal([("aparcar_rojo", 0.22, 0.3, 2.5, 0)], 2.66), 138.4, 45.0, 0, False),
])
grupo("senales_norte", 180.0, 10.2, [
    ("aparcar_mansion", ex.poste_senal([("aparcar_rojo", 0.3, 0.6, 1.95, 0)], 2.25, ladeo=0.035), 116.0, K(116.0, 1, 1.0), 180, False),
    ("bolardo_cable", ex.bolardo_negro_cable, 225.0, K(225.0, 1, 0.45), 270, False),
    ("tow_pm", ex.poste_senal([("tow_pm", 0.42, 0.68, 1.36, 0), ("tow_pm", 0.42, 0.68, 1.33, 0.1)], 1.75, extra=ex.peg(0.6, 1)),
     234.0, 10.4, 180, False),
])
nuevo("senal", "Señal de aparcamiento ante la mansión", 116.0, K(116.0, 1, 1.0), "sfm005-01291", 1974)
nuevo("caja", "Caja verde oscura de la acera de Mason", 138.0, 17.0, "sfm005-00851", 1971)

# ---- Stockton a Grant y Joice
grupo("senales_centro", 470.0, 0.0, [
    ("tow46", ex.poste_senal([("tow46", 0.45, 0.65, 2.58, -0.2)], 2.9, base_negra=1.0, extra=ex.peg(1.7, 2)), 456.0, K(456.0, 1), 180, False),
    ("runaways", ex.poste_senal([("runaways", 0.6, 0.7, 2.4, 0)], 2.78), 385.0, K(385.0, -1), 180, False),
])
nuevo("senal", "TOW-AWAY NO STOPPING 4 TO 6 P.M. ante 790 California", 456.0, K(456.0, 1), WG, 1983)
nuevo("senal", "PREVENT RUNAWAYS de la acera sur", 385.0, K(385.0, -1), "D. Pirmann (Flickr 32761897573)", 1975)


def baranda(m, L):
    """Baranda negra del solar 750: barra a 1,1 m sobre postes cada 2 m, siguiendo la cuesta."""
    z0 = z_de(485.0, 11.8)
    ss = np.arange(485.0, 503.01, 2.0)
    base = [z_de(s, 11.8) - z0 for s in ss]
    for i, (s, z) in enumerate(zip(ss, base)):
        with m.en((s - 485.0, 0, z)):
            m.caja((0, 0, 0.52), (0.07, 0.07, 1.14), "#1b1c1a", "mob_metal", bisel=0.008 if L == 0 else 0)
    if L < 2:
        for i in range(len(ss) - 1):
            a, b = (ss[i] - 485.0, 0, base[i] + 1.1), (ss[i + 1] - 485.0, 0, base[i + 1] + 1.1)
            m.tubo([a, b], 0.06, ex.seg(L, 4, 4, 3), "#1b1c1a", "mob_metal", plano=0.7)
    else:
        m.tubo([(0, 0, 1.1), (18.0, 0, base[-1] + 1.1)], 0.06, 3, "#1b1c1a", "mob_metal")


ob.modelo("baranda_750", "compleja", pantallas=(1.0, 0.22, 0.06))(baranda)
pon(None, "baranda_750", 485.0, 11.8, 0)
pon(None, "bolardo", 503.6, 11.8, 0, 0.82)
nuevo("baranda", "Baranda negra del solar 750", 494.0, 11.8, WG, 1983)

sd, td = final["CA-FAR-024"]
grupo("rombo_750", sd, td, [("rombo", ex.rombo_en_poste, sd, td, 180, True)])
sur = a_la_acera(540.0, -9.8)
pon(None, "farola_cobra_gris", *sur, 90)
nuevo("farola", "Farola de cobra de la acera sur en s 540 con placa blanca", *sur, "Rie Dannenburg, julio de 1982", 1982)
nf = final["CA-FAR-025"]
grupo("placas_farolas", 553.0, 0.0, [
    ("placa_blanca", ex.placa_blanca, *sur, 180, True),
    ("placa_cal", ex.placa_california_farola, *nf, 180, True),
])

# ---- plaza: banco o barandal de madera en lo alto de la escalera (losa a 30 m)
pon(None, "banco_plaza", 621.8, -17.4, 90, z=30.0)
nuevo("banco", "Banco de madera rojiza en lo alto de la escalera de la plaza", 621.8, -17.4, F54, 1979)

# ---- Kearny
so, ne_k = final["CA-SEM-023"], final["CA-SEM-022"]


def kearny_so(m, L):
    ex.senal_en_poste("one_way_d", 0.9, 0.3, 3.08, r=0.08)(m, L)
    with m.en((0, 0.68, 0)):
        ex.senal_en_poste("aparcar_dos", 0.35, 0.8, 2.55, r=-0.02)(m, L) if L < 2 else None
    if L < 2:
        m.tubo([(0.02, 0.05, 2.55), (0.02, 0.62, 2.55)], 0.018, 6, "#8d9195", "mob_metal")
    else:
        ex.chapa(m, (0.06, 0.68, 2.55), 0, 0.35, 0.8, "aparcar_dos", L=L)


grupo("esq_kearny", 712.0, 0.0, [
    ("señales_so", kearny_so, *so, 0, True),
    ("placa_kearny", ex.placa_kearny, *ne_k, 0, True),
    ("cono", ex.cono, 704.0, -10.3, 17, False),
    ("quiosco", ex.quiosco_bombillas, 725.2, -12.4, 0, False),
])
grupo("enseres_kearny", 668.0, 0.0, [
    ("armario", ex.armario_bordillo, 675.0, K(675.0, 1, 0.35), 90, False),
    ("aparcar_662", ex.poste_senal([("aparcar_rojo", 0.3, 0.45, 2.4, 0)], 2.66), 662.0, K(662.0, -1), 0, False),
])
nuevo("cono", "Cono naranja", 704.0, -10.3, KE, 1979)
nuevo("quiosco", "Cubierta negra con bombillas de la esquina de Kearny", 725.2, -12.4, KE, 1979)
nuevo("caja", "Armario verde oscuro del bordillo norte", 675.0, K(675.0, 1, 0.35), KE, 1979)
nuevo("senal", "Señal de estacionamiento de la acera sur", 662.0, K(662.0, -1), KE, 1979)

# ---- ante el Mark Hopkins (1974): bolardos blancos, felpudos y farola de globo
puerta = lambda a, c: (173.88 - 0.715 * (a - 6.6) - 0.70 * c, -29.06 - 0.699 * (a - 6.6) + 0.71 * c)
grupo("entrada_mark", 173.0, -29.0,
      [(f"felpudo_{i}", ex.felpudo, *puerta(a, 0.75), 134.5, False) for i, a in enumerate((2.65, 6.6, 10.55))]
      + [(f"bolardo_{i}", ex.bolardo_blanco, *puerta(a, 1.5), 0, False) for i, a in enumerate((0.7, 4.62, 8.58, 12.5))], z_fijo=87.35)  # patio del Mark (mark_stanford)
grupo("globo_mason", 155.0, -44.0, [("globo", ex.farola_globo, 155.0, -44.0, 0, False)])
nuevo("farola", "Poste negro con globo blanco en Mason", 155.0, -44.0, "sfm005-01294", 1974)
nuevo("otro", "Bolardos blancos y felpudos de la entrada del Mark Hopkins", 173.0, -28.0, "sfm005-01292", 1974)

# ---- papeles pegados y hierbas al pie, repartidos por los postes (no en todos)
farolas = [v for n in ("farola_cobra_gris", "farola_plana", "farola_plana_gris", "farola_plana_fairmont") for v in inst.get(n, [])]
inst["pegatinas_farola"] = [[x, y, z, round((g + 67 * k) % 360, 1), 1.0] for k, (x, y, z, g, e) in enumerate(farolas) if k % 3 != 1]
pies = farolas + [v for n in ("parquimetro",) for i, v in enumerate(inst.get(n, [])) if i % 4 == 1]
inst["hierbas_pie"] = [[x, y, z, round((53 * k) % 360, 1), round(0.75 + (k % 4) * 0.15, 2)] for k, (x, y, z, g, e) in enumerate(pies) if k % 3 != 2]

# ---- inventario: solo se sustituyen los objetos RV-mob propios
fi = RAIZ / "datos" / "objetos.json"
d_ = json.loads(fi.read_text(encoding="utf-8"))
l_ = d_ if isinstance(d_, list) else d_["objetos"]
l_[:] = [o for o in l_ if not str(o.get("id", "")).startswith("RV-mob-")] + RV
tmp = fi.with_name("objetos.json.mob.tmp")
tmp.write_text(json.dumps(d_, ensure_ascii=False, indent=1), encoding="utf-8")
os.replace(tmp, fi)
