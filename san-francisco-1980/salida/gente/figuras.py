"""Reparto: quién es cada persona (cuerpo, cabeza, ropa de 1979-1981) y en qué posturas se usa.
Colores de la ropa, de las fotos del usuario (Grant, 3-08-1979; Sing Chong hacia 1980) y de Chinatown 1979."""

# clave: (avatar, ropa, extras)   ropa: parte -> color; partes: torso, mangas, piernas, pies
P = {
    # ---- hombres
    "h_gris": ("Male_Adult_03", {"torso": "#83838a", "mangas": "#83838a", "piernas": "#6f6f77"}, {"gafas": 1, "pelo": "#b9b8b4"}),
    "h_beis": ("Male_Adult_02", {"torso": "#cbb78f", "mangas": "#cbb78f", "piernas": "#d9d5c9", "pies": "#8a5a38"}, {}),
    "h_sudadera": ("Male_Adult_20", {"torso": "#8d9bb0", "mangas": "#8d9bb0", "piernas": "#34507c", "pies": "#e6e4de"}, {}),
    "h_chaleco": ("Male_Adult_05", {"torso": "#b8322a", "mangas": "#dcd6c6", "piernas": "#3b5884"}, {"campana": 1}),
    "h_anorak": ("Male_Adult_17", {"torso": "#2c4f8f", "mangas": "#2c4f8f", "piernas": "#4a648c"}, {"campana": 1}),
    "h_roja": ("Male_Adult_06", {"torso": "#b23028", "mangas": "#b23028", "piernas": "#5b769c"}, {"campana": 1}),
    "h_ante": ("Male_Adult_07", {"torso": "#7b4a2a", "mangas": "#7b4a2a", "piernas": "#8d7a62"}, {}),
    "h_celeste": ("Male_Adult_08", {"torso": "#a9bfd8", "piernas": "#c8bfa6"}, {}),
    "h_rayas": ("Male_Adult_01", {"piernas": "#b9a47c"}, {"cuello": "camara"}),
    "h_coleta": ("Male_Adult_09", {"torso": "#c9a13a", "mangas": "#c9a13a", "piernas": "#43608c"}, {"campana": 1}),
    "h_camisa": ("Male_Adult_11", {"torso": "#6d5a3e", "mangas": "#6d5a3e", "piernas": "#35496e"}, {"campana": 1}),
    "h_vaquera": ("Male_Adult_12", {}, {"campana": 1}),
    "h_rombos": ("Male_Adult_13", {"piernas": "#6e6250"}, {}),
    "h_gris2": ("Male_Adult_14", {"torso": "#d8d3c4", "mangas": "#d8d3c4", "piernas": "#5a4a3a"}, {}),
    "o_marron": ("Business_Male_01", {"torso": "#5b4636", "mangas": "#5b4636", "piernas": "#54412f"}, {}),
    "o_chino": ("Business_Male_02", {"torso": "#2f3a55", "mangas": "#2f3a55", "piernas": "#2f3a55"}, {"mano": "cartera"}),
    "o_calvo": ("Business_Male_04", {"torso": "#a89778", "mangas": "#a89778", "piernas": "#6b5c48"}, {"gafas": 1}),
    "o_blanca": ("Business_Male_07", {"piernas": "#47484e"}, {}),
    # ---- chinoamericanos (cabeza de Male_Adult_10 o Business_Male_02 sobre otro cuerpo)
    "c_chaqueta": ("Male_Adult_10", {"torso": "#394a63", "mangas": "#394a63", "piernas": "#3d3c3a"}, {}),
    "c_abuelo": ("Male_Adult_14", {"torso": "#4a4d52", "mangas": "#4a4d52", "piernas": "#34353a"}, {"cabeza": "Male_Adult_10", "pelo": "#a9a7a2", "gafas": 1}),
    "c_traje": ("Business_Male_01", {"torso": "#6f7178", "mangas": "#6f7178", "piernas": "#66686e"}, {"cabeza": "Business_Male_02"}),
    "c_joven": ("Male_Adult_05", {"torso": "#d9d2bf", "mangas": "#8f3b30", "piernas": "#2f4468"}, {"cabeza": "Male_Adult_10", "campana": 1}),
    "c_senora": ("Female_Adult_09", {"torso": "#4d5f86", "mangas": "#4d5f86", "piernas": "#2e2d30", "pies": "#1c1a1a"}, {"cabeza": "Female_Adult_05", "mano": "bolsa_rosa"}),
    "c_abuela": ("Female_Adult_14", {"torso": "#5a2f3a", "mangas": "#5a2f3a", "piernas": "#33343a"}, {"cabeza": "Female_Adult_05", "pelo": "#55504d", "mano": "bolsa_rosa", "talla": .94}),
    "c_oficinista": ("Female_Adult_05", {"torso": "#e3d9c3", "mangas": "#e3d9c3", "piernas": "#4a5c80"}, {"hombro": "#7a4a2c"}),
    # ---- mujeres
    "m_rubia": ("Female_Adult_01", {"torso": "#e9e4d6", "mangas": "#e9e4d6", "piernas": "#cfc6b0"}, {"hombro": "#e8e2d2"}),
    "m_blanca": ("Female_Adult_02", {"torso": "#efece4", "mangas": "#efece4", "piernas": "#c9bfa4"}, {}),
    "m_beige": ("Female_Adult_07", {"torso": "#c2a67c", "mangas": "#c2a67c", "piernas": "#2f4a78"}, {"hombro": "#e8e4da", "pelo": "#8a3c1c", "campana": 1}),
    "m_lila": ("Female_Adult_15", {"torso": "#a898bd", "mangas": "#a898bd", "piernas": "#c9c3b4"}, {}),
    "m_marron": ("Female_Adult_11", {"torso": "#7c4f33", "mangas": "#7c4f33", "piernas": "#7c4f33"}, {"mano": "bolso"}),
    "m_rebeca": ("Female_Adult_09", {"torso": "#8c9a6c", "mangas": "#8c9a6c", "piernas": "#6b5442"}, {"hombro": "#5a3424"}),
    "m_chaqueta": ("Female_Adult_14", {"torso": "#b4533a", "mangas": "#b4533a", "piernas": "#3f5a86"}, {"campana": 1, "cuello": "camara"}),
    "m_gris": ("Female_Adult_13", {"torso": "#d6c9ae", "piernas": "#54709a"}, {"campana": 1}),
    "m_camiseta": ("Female_Adult_08", {"torso": "#b8382c", "piernas": "#46618a"}, {"campana": 1, "espalda": "#a82a22"}),
    "m_azul": ("Female_Adult_12", {"torso": "#3f6a9e", "mangas": "#3f6a9e"}, {}),
    "m_traje": ("Business_Female_03", {"torso": "#9a8f7e", "mangas": "#9a8f7e", "piernas": "#9a8f7e"}, {"gafas": 1, "mano": "bolso"}),
    "m_ejecutiva": ("Business_Female_02", {"torso": "#6b2f34", "mangas": "#6b2f34", "piernas": "#3a302c"}, {"hombro": "#2a211c"}),
    # ---- niños
    "n_nina": ("Female_Child_01", {"torso": "#c94f57", "mangas": "#f0e9d8", "piernas": "#4c6b99"}, {}),
    "n_nino": ("Male_Child_01", {"torso": "#c9302a", "mangas": "#c9302a", "piernas": "#3c5a86"}, {}),
    "n_chino": ("Male_Child_01", {"torso": "#d2a62c", "mangas": "#2f4a7a", "piernas": "#5b4a34"}, {"pelo": "#14100e"}),
    # ---- oficios
    "u_conductor": ("Police_Male_03", {"torso": "#232733", "mangas": "#232733", "piernas": "#20232c"}, {"placa": 1}),
    "u_cobrador": ("Security_Male_01", {"torso": "#2b3040", "mangas": "#2b3040", "piernas": "#232630"}, {"hombro": "#3a281c"}),
    "u_policia": ("Police_Male_03", {"torso": "#1b2440", "mangas": "#1b2440", "piernas": "#1a2038"}, {"placa": 1}),
    "u_portero": ("Police_Male_03", {"torso": "#1f4230", "mangas": "#1f4230", "piernas": "#1c2a22"}, {"galones": 1}),
    "u_botones": ("Security_Male_01", {"torso": "#7c1f25", "mangas": "#7c1f25", "piernas": "#1e1c20"}, {"galones": 1}),
    "u_repartidor": ("Delivery_Male_01", {"piernas": "#3d577f"}, {"mano": "caja"}),
}

# postura: (animación hombre, animación mujer, fracción)
POSTURAS = {
    "anda": ("m_walk_neutral_01", "f_walk_neutral_01", .2),
    "pie": ("m_idle_neutral_01", "f_idle_neutral_01", .15),
    "pie2": ("m_idle_neutral_02", "f_idle_neutral_02", .45),
    "espera": ("m_idle_neutral_02", "f_idle_neutral_02", .75),
    "mira": ("m_idle_look_around_01", "f_idle_look_around_01", .3),
    "habla": ("m_gestic_talk_neutral_01", "f_gestic_talk_neutral_01", .4),
    "habla2": ("m_gestic_talk_relaxed_01", "f_gestic_talk_relaxed_01", .65),
    "escucha": ("m_gestic_listen_neutral_01", "f_gestic_listen_neutral_01", .5),
    "escucha2": ("m_gestic_listen_relaxed_01", "f_gestic_listen_relaxed_01", .25),
    "foto": ("m_take_picture", "f_take_picture", .5),
    "lee": ("m_newspaper_hand_idle", "f_newspaper_hand_idle", .5),
    "banco": ("m_sit_chair_idle_neutral_01", "f_sit_chair_idle_neutral_01", .3),
    "banco2": ("m_sit_chair_idle_relaxed_01", "f_sit_chair_idle_relaxed_01", .6),
    "banco3": ("m_sit_chair_idle_look_around", "f_sit_chair_idle_look_around", .35),
    "tsienta": ("m_sit_chair_idle_neutral_02", "f_sit_chair_idle_neutral_02", .5),
    "tsienta2": ("m_sit_chair_idle_look_around", "f_sit_chair_idle_look_around", .7),
    "estribo": ("m_idle_neutral_01", "f_idle_neutral_01", .5),       # de cara al coche, las dos manos en la barra
    "estribo_l": ("m_idle_look_around_01", "f_idle_look_around_01", .6),   # de lado, una mano en la barra
    "maquinista": ("m_idle_neutral_02", "f_idle_neutral_02", .2),
    "cobrador": ("m_idle_neutral_01", "f_idle_neutral_01", .8),
}

# (persona, postura): las mallas que se construyen
MALLAS = """
h_beis:anda m_blanca:anda h_sudadera:anda m_gris:anda h_gris:pie h_gris:escucha h_beis:pie h_beis:espera h_sudadera:pie h_sudadera:escucha2 h_chaleco:foto h_chaleco:pie2 h_anorak:mira h_anorak:estribo
h_roja:habla h_roja:estribo h_ante:estribo h_ante:habla2 h_celeste:pie h_celeste:lee h_rayas:foto h_rayas:pie h_coleta:espera h_coleta:tsienta
h_camisa:pie2 h_camisa:estribo_l h_vaquera:habla h_vaquera:banco2 h_rombos:banco h_rombos:pie h_gris2:escucha h_gris2:tsienta2
o_marron:lee o_marron:pie o_chino:espera o_chino:pie o_calvo:banco3 o_calvo:habla2 o_blanca:pie2 o_blanca:tsienta
c_chaqueta:pie c_chaqueta:habla c_chaqueta:banco c_abuelo:banco2 c_abuelo:pie c_abuelo:lee c_traje:escucha c_traje:habla c_joven:mira c_joven:estribo
c_senora:pie c_senora:mira c_senora:tsienta c_abuela:escucha c_abuela:banco c_abuela:pie c_oficinista:espera c_oficinista:habla2
m_rubia:pie m_rubia:escucha2 m_blanca:espera m_blanca:habla m_beige:estribo m_beige:mira m_lila:pie2 m_lila:escucha m_marron:pie m_marron:habla2
m_rebeca:mira m_rebeca:banco3 m_chaqueta:foto m_chaqueta:tsienta2 m_gris:estribo_l m_gris:habla m_camiseta:pie m_camiseta:estribo m_azul:banco2 m_azul:pie2
m_traje:espera m_traje:tsienta m_ejecutiva:pie
n_nina:pie n_nina:banco n_nino:mira n_nino:pie2 n_chino:pie n_chino:tsienta2
u_conductor:maquinista u_cobrador:cobrador u_cobrador:estribo_l u_policia:pie u_policia:mira u_portero:pie u_portero:habla u_botones:pie2 u_botones:escucha
u_repartidor:pie
""".split()

# las que andan (cuerpo y ropa de arriba, con su ciclo de paso)
ANDAN = ["h_beis", "h_sudadera", "h_roja", "o_marron", "c_chaqueta", "c_traje", "c_abuelo", "m_rubia", "m_blanca", "c_senora", "m_rebeca", "o_chino", "h_anorak", "m_gris"]
