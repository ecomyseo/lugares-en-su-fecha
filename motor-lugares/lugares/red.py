"""Descargas de fuentes abiertas, con caché en disco. Sin claves, sin cuentas; si un sitio dice que no, no se insiste."""
import hashlib
import json
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

from .comun import ErrorLugar

AGENTE = 'map-research/1.0'


def bajar(cache, url, datos=None, parametros=None, ext='json', intentos=3, obligatoria=True):
    """Devuelve la ruta del fichero descargado (o el ya guardado). `datos` hace un POST de formulario."""
    if parametros:
        url += ('&' if '?' in url else '?') + urllib.parse.urlencode(parametros)
    cuerpo = urllib.parse.urlencode(datos).encode() if datos else None
    clave = hashlib.sha1(url.encode() + (cuerpo or b'')).hexdigest()[:16]
    f = Path(cache) / f'{clave}.{ext}'
    if f.exists():
        return f
    f.parent.mkdir(parents=True, exist_ok=True)
    ultimo = ''
    for k in range(intentos):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, data=cuerpo, headers={'User-Agent': AGENTE}), timeout=90) as r:
                contenido = r.read()
            tmp = f.with_suffix(f.suffix + '.parte')
            tmp.write_bytes(contenido)
            tmp.replace(f)
            with open(Path(cache) / 'descargas.jsonl', 'a', encoding='utf-8') as g:
                g.write(json.dumps({'fichero': f.name, 'url': url, 'consulta': datos, 'fecha': time.strftime('%Y-%m-%d')}, ensure_ascii=False) + '\n')
            return f
        except urllib.error.HTTPError as e:
            ultimo = f'HTTP {e.code}'
            if e.code in (401, 403, 404):
                break
        except (urllib.error.URLError, TimeoutError, OSError) as e:
            ultimo = str(e)
        if k + 1 < intentos:
            time.sleep(5 * (k + 1))
    if obligatoria:
        raise ErrorLugar(f'No se ha podido descargar {url.split("?")[0]}: {ultimo}')
    print(f'  sin respuesta de {url.split("?")[0]}: {ultimo}')
    return None


def json_de(cache, url, obligatoria=True, **k):
    f = bajar(cache, url, obligatoria=obligatoria, **k)
    if not f:
        return None
    try:
        return json.loads(f.read_text(encoding='utf-8'))
    except ValueError:
        f.unlink()                       # una página de error no se queda en la caché
        if obligatoria:
            raise ErrorLugar(f'{url.split("?")[0]} no ha devuelto JSON')
        return None
