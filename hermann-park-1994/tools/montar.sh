#!/bin/sh
# sh tools/montar.sh : rehace Houston entero (lago, suelo, alrededores, árboles, zona web, fábrica y luz). Registros en registros/.
# Pasos sueltos: sh tools/montar.sh lago plano malla lejos arboles zona fabrica luz
cd "$(dirname "$0")/.." || exit 1
mkdir -p registros
P="python -X utf8"
[ $# -eq 0 ] && set -- lago plano malla lejos arboles zona fabrica luz
paso() {
	n=$1; shift
	"$@" > "registros/$n.log" 2>&1 || { echo "FALLO en $n:"; tail -15 "registros/$n.log"; exit 1; }
	echo "$n bien"
}
for x in "$@"; do
	case $x in
		lago) paso lago $P salida/lago/gen.py ;;
		plano) paso plano $P tools/suelo_plano.py ;;
		malla) paso malla $P tools/suelo_malla.py ;;
		lejos) paso lejos $P tools/suelo_lejos.py ;;
		arboles) paso arboles $P salida/arboles/colocar.py ;;
		zona) paso detalles $P tools/detalles_1981.py; paso hierba $P tools/hierba.py; paso zona $P tools/zona_web.py ;;
		fabrica) paso completo $P tools/completo.py 600; (cd D:/dev/motor-web && paso_f() { node fabrica/piezas/fabrica.mjs D:/dev/hermann-park-1994/web; }; paso_f) > registros/fabrica.log 2>&1 || { echo "FALLO en fabrica:"; tail -15 registros/fabrica.log; exit 1; }; echo "fabrica bien" ;;
		luz) (cd D:/dev/motor-web/fabrica/luz && $P hornear.py D:/dev/hermann-park-1994/web/luz_zona.json --todo) > registros/luz.log 2>&1 || { echo "FALLO en luz:"; tail -15 registros/luz.log; exit 1; }; echo "luz bien" ;;
	esac
done
echo montado
