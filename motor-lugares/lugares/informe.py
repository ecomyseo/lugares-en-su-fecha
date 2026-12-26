"""Paso 6, «informe»: qué está probado, qué es supuesto y qué convendría buscar a mano. Y la cuenta de cuadros de 50 m por revisar."""
import math

from .comun import escribir, leer
from .fuentes import catalogos


def informe(lugar):
    datos, salida = lugar.carpeta / 'datos', lugar.carpeta / 'salida'
    escena = leer(datos / 'escena.json')
    fuentes, aereas, fotos = leer(datos / 'fuentes.json'), leer(datos / 'aereas.json'), leer(datos / 'fotos.json')
    arboles = leer(salida / 'arboles' / 'indice.json')
    estilos = {e['id']: e for e in leer(salida / 'edificios' / 'indice.json')}
    a, b = lugar.margen
    t = [f'# {lugar.nombre}: informe de pruebas', '',
         f'Fecha reconstruida: {lugar.momento:%Y-%m-%d %H:%M} ({lugar.momento.tzinfo}). Valen como prueba los documentos de {a} a {b}. Radio: {lugar.radio:.0f} m.', '',
         '**probado**: un documento del margen lo muestra · **probable**: un registro lo fecha antes · **supuesto**: nada lo fecha · **fuera**: posterior o ya derribado (no se pone).', '',
         '## Resumen', '', '| | probado | probable | supuesto | fuera |', '|---|---|---|---|---|']
    for clase in ('edificios', 'calles', 'superficies', 'arboles', 'monumentos'):
        n = [sum(1 for x in escena[clase] if x['veredicto'] == v) for v in ('probado', 'probable', 'supuesto')]
        n.append(sum(1 for x in escena['fuera'] if x['clase'] == clase))
        t.append(f'| {clase.replace("arboles", "árboles")} | ' + ' | '.join(map(str, n)) + ' |')
    t += ['', '## Supuesto en todos los casos', '',
          '- **Fachadas**: material, color, ventanas y cornisas salen del año y el tipo, no de ninguna foto.',
          '- **Alturas** de hoy (catastro u OpenStreetMap); donde no hay dato, inventada y marcada abajo.',
          '- **Relieve**, anchos de calle y acera, materiales del suelo y forma de cada árbol y monumento.',
          '- Mobiliario urbano, farolas, coches, gente y rótulos: no se ponen.', '', '## Edificios', '', '| id | nombre o número | veredicto | prueba | altura | fachada |', '|---|---|---|---|---|---|']
    for e in sorted(escena['edificios'], key=lambda e: (e['veredicto'], e['id'])):
        s = estilos.get(e['id'], {})
        t.append(f'| {e["id"]} | {e.get("nombre") or e.get("numero") or ""} | {e["veredicto"]} | {e["prueba"]} | {e["alto"]} m{" (inventada)" if e.get("alto_supuesto") else ""} | {s.get("estilo", "")} |')
    fuera = [x for x in escena['fuera']]
    t += ['', '## Dejado fuera', ''] + ([f'- {x["clase"]}: {x.get("nombre") or x["id"]}: {x["prueba"]}' for x in fuera] or ['- Nada.'])
    dudosos = [x for x in fuera if x.get('desacuerdo')]
    if dudosos:
        t += ['', '## Fuentes en desacuerdo (revisar a mano)', '', 'Han salido fuera porque un registro los fecha después, pero otra fuente los da por anteriores. Si hay prueba, se corrige en `pruebas` con "construido".', '']
        t += [f'- {x.get("nombre") or ""} `{x["id"]}`: {x["prueba"]}; en cambio, {x["desacuerdo"]}.' for x in dudosos]
    t += ['', '## Árboles', '', f'Estación: {arboles["estacion"]}. Las posiciones de un inventario geocodificado por dirección son aproximadas: se llevan al bordillo. Puestos: {len(arboles["arboles"])}. No puestos: {len(arboles["quitados"])}. Arrimados a la acera: {sum(1 for x in arboles["arboles"] if x["movido_m"])}.', '']
    cuenta = {}
    for x in arboles['arboles']:
        k = (x['especie'], x['veredicto'])
        cuenta[k] = cuenta.get(k, 0) + 1
    t += ['| especie | veredicto | cuántos |', '|---|---|---|'] + [f'| {e} | {v} | {n} |' for (e, v), n in sorted(cuenta.items())]
    t += [''] + [f'- No puesto {x["id"]}: {x["motivo"]}.' for x in arboles['quitados']]
    t += ['', '## Calles, caminos y superficies con nombre', '']
    vistos = set()
    for x in escena['calles'] + escena['superficies'] + escena['monumentos']:
        if x.get('nombre') and x['nombre'] not in vistos:
            vistos.add(x['nombre'])
            t.append(f'- {x["nombre"]}: {x["veredicto"]} ({x["prueba"]}).')
    t += ['', '## Fuentes usadas', ''] + [f'- {f["que"]}: {f["fuente"]}. {f.get("licencia", "")} {f.get("enlace", "")} {f.get("aviso", "")}'.rstrip() for f in fuentes]
    t += ['', '## Aéreas y mapas del margen', '']
    t += [f'- {x["ano"]}: {x.get("titulo") or x.get("autor")}. {x.get("enlace") or ""}' + (f' (descargada: datos/aereas/{x["fichero"]})' if x.get('fichero') else '') for x in aereas if x.get('en_margen')] or ['- Ninguna con servicio abierto.']
    otras = [str(x['ano']) for x in aereas if not x.get('en_margen')]
    if otras:
        t.append(f'- Fuera del margen (ayudan a entender formas, no prueban): {", ".join(otras)}.')
    t += ['', '## Fotos a pie del margen', ''] + ([f'- {f.get("fecha", "")}: {f.get("titulo")} — {f.get("autor", "")}, {f.get("licencia", "")}. {f.get("enlace", "")}' for f in fotos[:60]] or ['- No se ha encontrado ninguna con coordenadas.'])
    t += ['', '## Documentos que convendría buscar a mano', '']
    for c in catalogos(lugar):
        t += [f'- {x}' for x in c.get('buscar_a_mano', [])]
    t += [f'- Aéreas verticales de {a} a {b}: USGS EarthExplorer (NHAP y NAPP; pide cuenta, la herramienta no entra): https://earthexplorer.usgs.gov/',
          '- Planos de seguros (Sanborn u otros), planos de plantación y proyectos de obra del archivo municipal.',
          '- Fotos fechadas de cada fachada: hemeroteca, archivos universitarios y colecciones particulares.',
          '', 'Lo que se encuentre se apunta en `lugar.json`, en "pruebas": `{"id": "<id de la tabla>", "fecha": "1984", "fuente": "...", "existe": true}`.', '']
    (lugar.carpeta / 'informe.md').write_text('\n'.join(t), encoding='utf-8')
    f = datos / 'revision' / 'cuadros.json'
    if not f.exists():
        r = lugar.radio
        k = math.ceil(2 * r / 50)
        escribir(f, [{'id': f'{i}_{j}', 'x0': -r + 50 * i, 'y0': -r + 50 * j, 'x1': min(r, -r + 50 * (i + 1)), 'y1': min(r, -r + 50 * (j + 1)), 'estado': 'pendiente'} for i in range(k) for j in range(k)])
    print(f'  informe: {lugar.carpeta / "informe.md"}')
