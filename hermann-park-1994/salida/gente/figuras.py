"""Reparto de un sábado de octubre de 1994 en Houston (unos 27 grados): camisetas, pantalón corto, vaqueros, gorras.
Cuerpos de Microsoft Rocketbox (licencia MIT, personajes sintéticos). La ropa es supuesta: no hay fotos fechadas de la gente del parque."""

# clave: (avatar, ropa, extras); partes: torso, mangas, piernas, pies. extras: corto (pantalón corto), manga (manga corta), gorra
P = {
    "h_rockets": ("Male_Adult_01", {"torso": "#b0121f", "mangas": "#b0121f", "piernas": "#3b5a86"}, {"manga": 1, "corto": -.07, "gorra": "#b0121f"}),
    "h_blanca": ("Male_Adult_02", {"torso": "#e8e6e0", "mangas": "#e8e6e0", "piernas": "#b5a175", "pies": "#e4e2dc"}, {"manga": 1, "corto": 1}),
    "h_teal": ("Male_Adult_20", {"torso": "#127a78", "mangas": "#127a78", "piernas": "#54729c", "pies": "#e6e4de"}, {"manga": 1, "corto": 1, "gorra": "#1c2440"}),
    "h_gris": ("Male_Adult_03", {"torso": "#9a9a9e", "mangas": "#9a9a9e", "piernas": "#7a6e56"}, {"manga": 1, "gafas": 1}),
    "h_marino": ("Male_Adult_05", {"torso": "#1f2c52", "mangas": "#1f2c52", "piernas": "#47628c"}, {"manga": 1}),
    "h_morada": ("Male_Adult_06", {"torso": "#5a2a7a", "mangas": "#5a2a7a", "piernas": "#1e1e22", "pies": "#e8e8e8"}, {"manga": 1, "corto": 1}),
    "h_verde": ("Male_Adult_08", {"torso": "#2d5c3c", "piernas": "#c3b48e"}, {"manga": 1, "corto": 1, "gorra": "#d8d4c6"}),
    "h_vaquero": ("Male_Adult_12", {}, {}),
    "h_mostaza": ("Male_Adult_09", {"torso": "#c89a2c", "mangas": "#c89a2c", "piernas": "#2f4468"}, {"manga": 1}),
    "h_polo": ("Business_Male_07", {"piernas": "#a8946c"}, {}),
    "m_fucsia": ("Female_Adult_01", {"torso": "#b0306a", "mangas": "#b0306a", "piernas": "#4a6a96"}, {"manga": 1, "corto": 1}),
    "m_blanca": ("Female_Adult_02", {"torso": "#efece4", "mangas": "#efece4", "piernas": "#5a7aa4"}, {"manga": 1}),
    "m_turquesa": ("Female_Adult_07", {"torso": "#1f9a94", "mangas": "#1f9a94", "piernas": "#d6cdb4"}, {"manga": 1, "corto": 1}),
    "m_negra": ("Female_Adult_15", {"torso": "#1c1c20", "mangas": "#1c1c20", "piernas": "#54709a"}, {"manga": 1, "hombro": "#6b4a2c"}),
    "m_lila": ("Female_Adult_11", {"torso": "#9c86c0", "mangas": "#9c86c0", "piernas": "#e2ddd0"}, {"manga": 1}),
    "m_roja": ("Female_Adult_08", {"torso": "#b8382c", "piernas": "#2c2c30"}, {"corto": 1}),
    "m_azul": ("Female_Adult_12", {"torso": "#7fa8d8", "mangas": "#7fa8d8", "piernas": "#46608a"}, {"manga": 1, "gorra": "#f0f0ec"}),
    "m_coral": ("Female_Adult_13", {"torso": "#e06a50", "piernas": "#54709a"}, {"manga": 1}),
    "n_nina": ("Female_Child_01", {"torso": "#e0527a", "mangas": "#f0e9d8", "piernas": "#4c6b99"}, {"corto": 1}),
    "n_nino": ("Male_Child_01", {"torso": "#1f6ac0", "mangas": "#1f6ac0", "piernas": "#4a4a50"}, {"corto": 1, "manga": 1}),
    "n_nino2": ("Male_Child_02", {"torso": "#e0a424", "mangas": "#e0a424", "piernas": "#3c5a86"}, {"corto": 1, "manga": 1, "gorra": "#8a1a1a"}),
}

# postura: (animación hombre, animación mujer, fracción)
POSTURAS = {
    "pie": ("m_idle_neutral_01", "f_idle_neutral_01", .15),
    "pie2": ("m_idle_neutral_02", "f_idle_neutral_02", .45),
    "espera": ("m_idle_neutral_02", "f_idle_neutral_02", .75),
    "mira": ("m_idle_look_around_01", "f_idle_look_around_01", .3),
    "habla": ("m_gestic_talk_neutral_01", "f_gestic_talk_neutral_01", .4),
    "escucha": ("m_gestic_listen_neutral_01", "f_gestic_listen_neutral_01", .5),
    "foto": ("m_take_picture", "f_take_picture", .5),
    "banco": ("m_sit_chair_idle_neutral_01", "f_sit_chair_idle_neutral_01", .3),
    "banco2": ("m_sit_chair_idle_relaxed_01", "f_sit_chair_idle_relaxed_01", .6),
    "suelo": ("m_sit_chair_idle_neutral_02", "f_sit_chair_idle_neutral_02", .5),     # sentados en la hierba
}

MALLAS = """
h_rockets:pie h_rockets:suelo h_blanca:espera h_blanca:habla h_teal:pie2 h_teal:suelo h_gris:banco h_gris:mira h_marino:escucha h_marino:espera h_morada:pie h_morada:foto
h_verde:banco2 h_verde:pie h_vaquero:habla h_vaquero:espera h_mostaza:mira h_mostaza:suelo h_polo:pie h_polo:banco
m_fucsia:pie m_fucsia:suelo m_blanca:banco m_blanca:escucha m_turquesa:habla m_turquesa:mira m_negra:espera m_negra:pie2 m_lila:banco2 m_lila:habla
m_roja:suelo m_roja:pie m_azul:foto m_azul:pie m_coral:escucha m_coral:banco
n_nina:pie n_nina:suelo n_nino:mira n_nino:banco n_nino2:pie2 n_nino2:suelo
""".split()

ANDAN = []
