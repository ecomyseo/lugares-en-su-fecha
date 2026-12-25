# Pieza masonic

Se rehace entera con `python -X utf8 salida/masonic/gen.py`.

| Malla | Qué es | Fuente |
|---|---|---|
| `masonic_temple` | California Masonic Memorial Temple (1958) como era: tambor curvo del auditorio a levante, cuerpo alto con el friso, paño largo con cinco ventanucos, pórtico de seis pilares con escalinata a poniente, muro de la terraza con la boca del garaje y cinco árboles | fotos de 1958-1961 (sanfranciscotheatres.blogspot.com, entrada «Masonic 1958»; SF Memory sfm005-00692 y 00693), sfm008-00270 (1964), todas solo miradas |
| `huntington` | Hotel Huntington | fotos a pie modernas y alturas del láser |
| `california1055` | 1055 California | fotos modernas; siete ejes contados en foto |
| `garaje1045` | Garaje del 1045 | fotos modernas |
| `california1021` | Casa del 1021 (1911) | sin foto de la fachada |
| `morsehead` | The Morsehead, 1001 California | fotos modernas |

La entrada de láminas de vidrio en el extremo de levante de `referencia/iglesias/Masonic_Temple.jpg` (2012) es posterior: de esa foto solo vale el relieve.

El friso se modela en su caja antigua (`relieve`) y `friso()` lo lleva al sitio y proporción medidos en las fotos (`FRISO`).

Las letras de la dedicatoria, los rótulos «PARKING», «GARAGE» y «HUNTINGTON» son de la pieza `carteles`.
