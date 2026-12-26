"""Comprueba que las pruebas sirven: reintroduce cada fallo en una copia y exige que la batería caiga.

    python -X utf8 pruebas/mutaciones.py
"""
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]

FALLOS = [
    ('lo posterior a la fecha ya no sale fuera', 'lugares/veredicto.py', 'if a is not None and a > fecha:', 'if False:'),
    ('lo derribado ya no sale fuera', 'lugares/veredicto.py', 'if b is not None and b < fecha:', 'if False:'),
    ('lo sin fecha se presenta como probable', 'lugares/veredicto.py', "return 'supuesto', 'nada lo fecha", "return 'probable', 'nada lo fecha"),
    ('vale un documento de cualquier año', 'lugares/veredicto.py', 'if margen[0] <= d.year <= margen[1]:', 'if True:'),
    ('el sol ignora la zona horaria', 'lugares/sol.py', 'u = momento.astimezone(timezone.utc)', 'u = momento'),
    ('el hemisferio sur con las estaciones del norte', 'lugares/sol.py', 'mes = fecha.month if lat > 0 else (fecha.month + 5) % 12 + 1', 'mes = fecha.month'),
    ('las décadas se leen como un solo año', 'lugares/fechas.py', "{'': (0, 9),", "{'': (0, 0),"),
    ('no se comprueban los troncos', 'lugares/comprobar.py', "fallos.append(f'tronco {texto}", "str(f'tronco {texto}"),
    ('no se comprueba la época de los edificios', 'lugares/comprobar.py', 'if ini and ini[0] and ini[0] > juez.fecha:', 'if False:'),
    ('se ignoran los avisos de la fábrica', 'lugares/comprobar.py', "if linea.startswith('AVISO') or", 'if'),
    ('los árboles de la calzada no se arriman', 'lugares/construir.py', 'if malo_margen.contains(p):\n            q =', 'if False:\n            q ='),
    ('lo que sale fuera se construye', 'lugares/escena.py', "(escena['fuera'] if cosa['veredicto'] == 'fuera' else escena[lista])", 'escena[lista]'),
]


def bateria(carpeta):
    return subprocess.run([sys.executable, '-X', 'utf8', '-m', 'unittest', 'discover', '-s', 'pruebas'], cwd=carpeta, capture_output=True, text=True,
                          encoding='utf-8', errors='replace', env=dict(os.environ, PYTHONDONTWRITEBYTECODE='1'))


def main():
    base = bateria(RAIZ)
    if base.returncode:                  # con la batería ya rota, cualquier fallo parecería cazado
        print('La batería ya falla sin tocar nada:', base.stderr[-2000:])
        return 1
    print(base.stderr.strip().split('\n')[-3], '-', base.stderr.strip().split('\n')[-1])
    mal = 0
    for que, fichero, antes, despues in FALLOS:
        with tempfile.TemporaryDirectory() as d:
            copia = Path(d) / 'm'
            shutil.copytree(RAIZ, copia, ignore=shutil.ignore_patterns('obras', '__pycache__'))
            f = copia / fichero
            t = f.read_text(encoding='utf-8')
            if t.count(antes) != 1:
                print(f'MAL   {que}: la cadena a romper aparece {t.count(antes)} veces')
                mal += 1
                continue
            f.write_text(t.replace(antes, despues), encoding='utf-8')
            r = bateria(copia)
            print(f'{"cazado" if r.returncode else "MAL   "} {que}')
            mal += not r.returncode
    print(f'{len(FALLOS) - mal} de {len(FALLOS)} fallos cazados')
    return 1 if mal else 0


if __name__ == '__main__':
    sys.exit(main())
