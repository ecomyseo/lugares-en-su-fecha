#!/bin/bash
# Después de tocar árboles del parque: coloca, prueba, carga en Unreal, empaqueta y saca vistas. Se para en el primer fallo.
#   bash tools/publicar_parque.sh "x,y,altura:mx,my,mz:fov:nombre" ...
cd /d/dev/verrazano-1980 || exit 1
export PYTHONUTF8=1
paso() { local n="$1"; shift; echo "== $n $(date +%H:%M:%S)"; "$@" > "renders/pub_$n.txt" 2>&1; local c=$?; tail -2 "renders/pub_$n.txt" | cut -c1-260; [ $c -eq 0 ] || { echo "FALLO en $n ($c)"; exit $c; }; }
paso colocar bash -c "cd salida/arboles && python colocar.py"
paso prueba python tools/probar_arboles_parque.py
paso importar python tools/importar_unreal.py
paso empaquetar python tools/empaquetar.py --sin-compilar
if [ $# -gt 0 ]; then
  paso abrir python tools/vivo.py abrir
  paso ver python tools/vivo.py ver "$@"
  paso cerrar python tools/vivo.py cerrar
fi
echo "== TERMINADO BIEN $(date +%H:%M:%S)"
