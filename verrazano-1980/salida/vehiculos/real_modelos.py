"""La flota de 1980 sobre modelos libres de Objaverse (Sketchfab, Creative Commons; autores en CREDITOS.md).

Cada material del original se clasifica:
  p  pintura (se tiñe por coche)          P  lo mismo, pero la pintura está mezclada en su textura y se separa por color (clave «tinte»)
  d  todo lo demás, con su textura         i  interior: solo de cerca, detrás de cristal transparente
  v  cristal                               m  matrícula: se sustituye por una de Nueva York
  x  no se usa
ajusta: color lineal, rugosidad y metal de un material liso que en el original no convence. interior: los asientos van en la textura general.
frente: hacia dónde mira el morro en el original; esc: metros por unidad (o largo: largo real en metros)."""

PULGADA = 0.0254

MODELOS = {
    # berlinas
    "coche_diplomat": dict(uid="892b26", placas=[(1, 0.43)], frente="+x", esc=PULGADA, tono=True, clases={"bodycolour": "p", "UCB_GLASS_CLEAN": "v", "GEN4DR_INTERIOR": "i", "Numberplates": "m"}),
    "coche_fairmont": dict(uid="e2678d", placas=[(1, 0.44)], frente="-x", esc=1.0, tono=True, clases={"Bodycolor": "p", "UCB_GLASS_CLEAN": "v", "GEN4DR_INTERIOR": "i", "Numberplates": "m"}),
    "coche_cutlass": dict(uid="78f76d", frente="+y", largo=5.24, tono=True, tinte="azul",
                          clases={"M_Paint": "P", "M_Chrome": "P", "M_Glass": "v", "M_License": "m", "M_Dome": "x"}),
    "coche_newyorker": dict(uid="3a19f1", vinilo=0.3, placas=[(1, 0.505), (-1, 0.50)], frente="-x", largo=5.70, tono=True, tinte="azul", clases={"UNWRAPPED": "P", "Glass": "v", "Inside_Fabric": "i", "Inside": "i"}),
    "coche_matador": dict(uid="4e0876", placas=[(1, 0.493), (-1, 0.523)], frente="+y", largo=5.45, tono=True, tinte="crema", clases={"Material_23": "P", "Material_44": "x"}),
    "coche_monaco": dict(uid="c2c00a", placas=[(1, 0.45), (-1, 0.66)], frente="+y", largo=5.50, tono=True, tinte="marron", interior=True, clases={"Material_33": "P", "Material_34": "v", "RootNode": "x"}),
    "coche_corolla": dict(uid="c4d66d", placas=[(1, 0.42), (-1, 0.62)], frente="+y", largo=4.20, tono=True, tinte="rojo",
                          clases={"Material_83": "P", "Glass_Clear": "d", "Material_53": "v"}),
    # rancheras
    "coche_ranchera": dict(uid="aa0bec", placas=[(1, 0.46)], frente="-x", esc=1.0, tono=True, clases={"Body": "p", "UCB_GLASS_CLEAN": "v", "GEN4DR_INTERIOR": "i", "Numberplates": "m"}),
    "coche_madera": dict(uid="680e4a", placas=[(1, 0.42), (-1, 0.62)], frente="-x", esc=PULGADA, tono=True, repite={"woodtrim": (1, 6)}, clases={"saloon_body": "p", "frmnt_glass": "v"}),
    "coche_datsun": dict(uid="eea229", placas=[(1, 0.38), (-1, 0.62)], frente="-x", esc=PULGADA, tono=True,
                         clases={"510w_body": "p", "510w_doorshut": "p", "510w_glass": "v", "510w_interior": "i"}),
    # pequeños y cupés con caja
    "coche_escarabajo": dict(uid="f680ad", placas=[(1, 0.36), (-1, 0.62)], frente="-y", largo=4.05, tono=True, tinte="naranja", clases={"Paint": "p", "Glass": "v", "Interior_light": "i", "Interior_dark": "i", "Grates": "P"},
                             ajusta={"Headlight": ((0.52, 0.54, 0.55), 0.10, 0.0), "Reverse_lights": ((0.60, 0.60, 0.58), 0.18, 0.0), "Tail_lights": ((0.34, 0.012, 0.01), 0.16, 0.0),
                                     "Orange_plastic": ((0.55, 0.13, 0.01), 0.18, 0.0), "Chrom": ((0.62, 0.63, 0.64), 0.08, 1.0)}),
    "coche_elcamino": dict(uid="e8ac3c", frente="-y", largo=5.12, tono=True, clases={"Paint": "p", "Glass": "v", "Plate": "m"}),
    # furgonetas y camionetas
    "furgon_volkswagen": dict(uid="4e19f9", placas=[(1, 0.45), (-1, 0.80)], frente="-y", largo=4.45, tono=True, tinte="celeste", clases={"Set1.001": "P", "Ground": "x"}),
    "furgon_chevy": dict(uid="09d718", frente="-x", esc=1.0, tono=True, clases={"Body": "p", "UCB_GLASS_CLEAN": "v", "Material_31": "i", "Numberplates": "m"}),
    "camioneta_gmc": dict(uid="1fae2b", placas=[(1, 0.52), (-1, 0.60)], frente="-y", largo=5.38, tono=True, tinte="arena", interior=True, clases={"Material_33": "P", "Material_34": "v", "RootNode": "x"}),
    "camion_reparto": dict(uid="663a0953", placas=[(1, 0.56)], frente="+x", esc=PULGADA, tono=False,
                           clases={"UCB_GLASS_CLEAN": "v", "GEN4DR_INTERIOR": "i", "Numberplates": "m"}),
    # servicios
    "taxi_checker": dict(uid="9e8f92", frente="-x", largo=5.12, tono=False, clases={"UCB_GLASS_CLEAN": "v", "GEN4DR_INTERIOR": "i", "Numberplates": "m"}),
    "vehic_patrulla": dict(uid="61766c", placas=[(1, 0.44)], frente="-x", esc=1.0, tono=False, policia=True,
                           clases={"UCB_GLASS_CLEAN": "v", "GEN4DR_INTERIOR": "i", "Numberplates": "m"}),
}

# lado de la casilla en el atlas (2048): lo que más se ve, a su resolución; lo demás, a la mitad
CASILLA = {"UCB_BOTTOM": 1024, "Taxi_old_bodycolour": 1024, "Bodycolor": 1024, "M_Paint": 1024, "UNWRAPPED": 1024, "Material_23": 2048, "Material_33": 2048,
           "Material_83": 1024, "Set1.001": 1024, "Set2.001": 1024, "510w_bottom": 1024}
