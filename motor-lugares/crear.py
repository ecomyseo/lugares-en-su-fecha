"""Monta un escenario paseable de un sitio en una fecha.

    python -X utf8 crear.py lugar.json                 todo, de principio a fin
    python -X utf8 crear.py lugar.json fechar construir montar comprobar     solo esos pasos, en ese orden
    python -X utf8 crear.py lugar.json servir [puerto] abre el servidor local
"""
import shutil
import subprocess
import sys
import time

from lugares.comun import ErrorLugar, cargar_lugar

PASOS = ['recoger', 'fechar', 'construir', 'montar', 'comprobar', 'informe', 'ver']


def ejecutar(lugar, paso):
    if paso == 'recoger':
        from lugares.fuentes import recoger
        recoger(lugar)
    elif paso == 'fechar':
        from lugares.escena import fechar
        fechar(lugar)
    elif paso == 'construir':
        from lugares.construir import construir
        construir(lugar)
    elif paso == 'montar':
        from lugares.montar import montar
        montar(lugar)
    elif paso == 'comprobar':
        from lugares.comprobar import comprobar
        fallos = comprobar(lugar)
        if fallos:
            raise ErrorLugar(f'{len(fallos)} fallos:\n  ' + '\n  '.join(fallos[:40]))
    elif paso == 'informe':
        from lugares.informe import informe
        informe(lugar)
    elif paso == 'ver':
        from lugares.ver import ver
        ver(lugar)


def main(args):
    if not args or args[0] in ('-h', '--help'):
        print(__doc__)
        return 0 if args else 2
    try:
        lugar = cargar_lugar(args[0])
        if args[1:2] == ['servir']:
            web = lugar.carpeta / 'web'
            return subprocess.call([shutil.which('node') or 'node', str(lugar.motor_web() / 'servidor.mjs'), str(web), *args[2:3]])
        pasos = args[1:] or PASOS
        malos = [p for p in pasos if p not in PASOS]
        if malos:
            raise ErrorLugar(f'Pasos desconocidos: {", ".join(malos)}. Hay: {", ".join(PASOS)}, servir')
        if 'montar' in pasos:
            from lugares.montar import hay_sol
            hay_sol(lugar)                       # antes de descargar nada: de noche no se puede
        for p in pasos:
            t = time.time()
            print(f'== {p}', flush=True)
            ejecutar(lugar, p)
            print(f'   ({time.time() - t:.0f} s)', flush=True)
    except ErrorLugar as e:
        print(f'ERROR: {e}', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
