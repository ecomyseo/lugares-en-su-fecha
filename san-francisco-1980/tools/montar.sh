#!/bin/sh
# Monta el juego del navegador con lo que haya en salida/:  sh tools/montar.sh [suelo] [plaza] [carteles]
# Los argumentos son las piezas que se regeneran antes. Se para en el primer fallo.
set -e
cd /d/dev/san-francisco-1980
mkdir -p registros
export PYTHONUTF8=1
for p in "$@"; do
  echo "== $p"
  (cd "salida/$p" && python gen.py > "../../registros/$p.log" 2>&1) || { tail -n 15 "registros/$p.log"; exit 1; }
  if [ "$p" = plaza ]; then (cd salida/plaza && python arriates.py > ../../registros/arriates.log 2>&1) || { tail -n 15 registros/arriates.log; exit 1; }; fi
done
python salida/vegetacion/colocar.py > registros/vegetacion.log 2>&1 || { tail -n 15 registros/vegetacion.log; exit 1; }
python salida/vegetacion/comprobar.py > registros/vegetacion_comprobar.log 2>&1 || true
tail -n 1 registros/vegetacion_comprobar.log
(cd salida/gente && python colocar.py --rehacer && python caminar.py --rutas && python publicar.py) > registros/gente.log 2>&1 || { tail -n 15 registros/gente.log; exit 1; }
python tools/provisional.py | head -n 1
python tools/hierba.py > registros/hierba.log 2>&1 || { tail -n 15 registros/hierba.log; exit 1; }
python tools/zona_web.py | tail -n 1
cd /d/dev/motor-web
node fabrica/piezas/fabrica.mjs D:/dev/san-francisco-1980/web > D:/dev/san-francisco-1980/web/fabrica.log 2>&1
tail -n 4 D:/dev/san-francisco-1980/web/fabrica.log
echo "montado"
