#!/bin/sh
# sh tools/montar.sh : rehace Lafayette Square 1981 (zona web, fábrica y luz). Registros en registros/.
# Pasos sueltos: sh tools/montar.sh zona fabrica luz
cd "$(dirname "$0")/.." || exit 1
mkdir -p registros
P="python -X utf8"
[ $# -eq 0 ] && set -- zona fabrica luz
paso() {
	n=$1; shift
	"$@" > "registros/$n.log" 2>&1 || { echo "FALLO en $n:"; tail -15 "registros/$n.log"; exit 1; }
	echo "$n bien"
}
for x in "$@"; do
	case $x in
		zona) paso hierba $P tools/hierba.py; paso zona $P tools/zona_web.py ;;
		fabrica) paso completo $P tools/completo.py 600; (cd D:/dev/motor-web && paso_f() { node fabrica/piezas/fabrica.mjs D:/dev/plaza-lafayette-1981/web; }; paso_f) > registros/fabrica.log 2>&1 || { echo "FALLO en fabrica:"; tail -15 registros/fabrica.log; exit 1; }; echo "fabrica bien" ;;
		luz) (cd D:/dev/motor-web/fabrica/luz && $P hornear.py D:/dev/plaza-lafayette-1981/web/luz_zona.json --todo) > registros/luz.log 2>&1 || { echo "FALLO en luz:"; tail -15 registros/luz.log; exit 1; }; echo "luz bien" ;;
	esac
done
echo montado
