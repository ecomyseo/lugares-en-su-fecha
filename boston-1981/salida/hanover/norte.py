# Hanover de Fleet a Commercial Street (lo ejecuta mas.py). St. Stephen (900) y el Prado son de salida/historicos.
# Sin fotos de cerca de estas casas salvo la esquina de Salutation (BPL 7p88k361t, hacia 1975): huella y altura, del láser; color, huecos, cornisa y bajo, SUPUESTOS.

PALETA = ["#8f4d3a", "#9a6450", "#834536", "#93503f", "#8a4a3a", "#a06048", "#7f4535", "#94543e", "#90503c", "#9b5a44", "#854436", "#a46a52", "#8c4a38", "#b09a80", "#b7a58c"]
BAJOS = ["#3f4a42", "#7a2f28", "#2c3440", "#d8d0bc", "#54504a", "#3a3a3c", "#e0dacb", "#2f4a5a", "#5a3a2a", "#35443a", "#27406e", "#4a4640"]
CORNISAS = ["ladrillo", "ladrillo", "#4b3a34", "#b8ad98", "#4f4038", "#8a8478", "#6f6252"]
TOLDOS = [None, None, None, "#2f5a3a", "#8c3028", "#27406e", "#c0582a"]

# (nombre, parcela, izquierda, derecha): fachada vista desde fuera
NORTE = [
    ("i363", 1118, (113.52, -415.29), (106.09, -425.76)), ("i371", 972, (118.51, -409.17), (114.26, -415.57)), ("i375", 974, (121.6, -402.69), (118.04, -408.99)), ("i379", 973, (124.45, -398.15), (121.6, -402.69)),
    ("i383", 976, (127.26, -392.48), (124.45, -398.15)), ("i387", 977, (130.16, -386.62), (127.26, -392.48)), ("i391", 980, (134.54, -377.8), (130.16, -386.62)), ("i415", 901, (148.23, -331.23), (146.04, -337.73)),
    ("i417", 762, (150.01, -322.62), (147.56, -331.01)), ("i421", 769, (152.63, -313.66), (150.01, -322.62)), ("i425", 763, (154.31, -302.7), (152.93, -311.1)), ("i431", 764, (157.36, -285.71), (154.92, -302.13)),
    ("i441", 645, (159.89, -270.11), (158.42, -280.34)), ("i459", 644, (164.86, -233.36), (163.5, -242.37)), ("i465", 506, (166.25, -224.22), (164.86, -233.36)), ("i471", 507, (169.49, -211.58), (167.0, -224.42)),
    ("i406c", 510, (177.88, -190.64), (176.15, -199.2)),
    ("p344", 967, (89.2, -418.05), (97.01, -407.33)), ("p346", 968, (97.01, -407.33), (102.99, -399.13)), ("p352", 971, (103.28, -399.4), (109.62, -389.48)), ("p354", 898, (111.53, -384.4), (114.8, -376.38)),
    ("p358", 896, (114.8, -376.38), (118.28, -367.89)), ("p364", 899, (118.28, -367.89), (120.43, -362.65)), ("p_charter", 760, (128.91, -327.52), (133.05, -308.33)), ("p396", 761, (137.8, -292.43), (139.14, -285.35)),
    ("p400", 639, (139.14, -285.35), (140.72, -274.67)), ("p406", 638, (140.72, -274.67), (141.83, -267.17)), ("p408", 635, (141.83, -267.17), (143.19, -257.95)), ("p412", 637, (143.19, -257.95), (144.32, -250.31)),
    ("p416", 636, (144.32, -250.31), (145.5, -242.29)), ("p422", 640, (146.29, -242.41), (147.47, -234.86)), ("p426", 505, (147.23, -233.52), (148.98, -224.75)), ("p430", 503, (148.98, -224.75), (150.34, -217.89)),
    ("p440", 504, (150.34, -217.89), (154.17, -198.7)), ("p448", 502, (154.17, -198.7), (155.88, -190.1)), ("p464", 412, (156.1, -190.15), (161.87, -167.51)), ("p466", 352, (166.67, -142.8), (175.8, -122.41)),
]


def norte():
    azn = np.random.default_rng(427)
    for k, (nombre, i, p0, p1) in enumerate(NORTE):
        e = ED[i]
        L = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
        alto = e["alto"]
        plantas = max(1, int(round((alto - .9 - 3.9) / 3.2)) + 1)
        n = max(1, int(round(L / 2.3)))
        casa(nombre, [i], p0, p1, PALETA[(k * 7 + 3) % len(PALETA)], plantas, n, alto=alto, arco=bool(azn.random() < .3), mans="#3a3e44" if alto > 15 and azn.random() < .15 else None,
             cornisa=CORNISAS[int(azn.integers(len(CORNISAS)))], bajo=BAJOS[(k * 5 + 1) % len(BAJOS)], toldo=TOLDOS[int(azn.integers(len(TOLDOS)))], aires=int(azn.integers(0, 4)),
             esc=0 if (plantas > 3 and n > 1 and azn.random() < .3) else None, tienda=alto > 5.5)
    # esquina norte de Salutation: pisos crema y bajo rojo (BPL 7p88k361t, hacia 1975)
    casa("i_salutation", [642], (163.5, -242.37), (161.53, -255.42), "#cdbf9f", 5, 5, alto=16.9, cornisa="#8a7d66", bajo="#8a2f30", aires=1, slot_muro="c_ladrillo_crema")


NOMBRES_NORTE = [n[0] for n in NORTE] + ["i_salutation"]
HECHAS_NORTE = [n[1] for n in NORTE] + [642, 641, 643]
# 645 comprende las huellas 641 y 643. Los anexos 353 y 354 son independientes y los construye muelles.
