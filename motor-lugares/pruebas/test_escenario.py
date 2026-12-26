"""De principio a fin sin red sobre el lugar inventado: fechar, construir y comprobar."""
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import sintetico  # noqa: E402
from lugares.comprobar import comprobar  # noqa: E402
from lugares.comun import escribir  # noqa: E402
from lugares.construir import construir  # noqa: E402
from lugares.escena import fechar  # noqa: E402
from lugares.montar import hay_sol  # noqa: E402

leer = sintetico.leer


class Escenario(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d = Path(tempfile.mkdtemp())
        cls.L = sintetico.lugar(cls.d)
        cls.escena = fechar(cls.L)
        construir(cls.L)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.d)

    def test_edificios_de_la_epoca(self):
        ids = {e['id']: e['veredicto'] for e in self.escena['edificios']}
        self.assertEqual(ids, {'osm/way/1': 'probable', 'osm/way/3': 'supuesto'})
        fuera = {x['id'] for x in self.escena['fuera']}
        self.assertLessEqual({'osm/way/2', 'ohm/way/101', 'osm/node/15'}, fuera)
        puestos = {e['id'] for e in leer(self.L.carpeta / 'salida/edificios/indice.json')}
        self.assertEqual(puestos, set(ids))

    def test_arboles(self):
        a = leer(self.L.carpeta / 'salida/arboles/indice.json')
        puestos = {x['id']: x for x in a['arboles']}
        self.assertEqual(set(puestos), {'osm/node/11', 'osm/node/14'})
        self.assertGreater(puestos['osm/node/14']['movido_m'], 0.1)
        self.assertGreater(puestos['osm/node/14']['y'], 4.25)          # ya fuera de la calzada
        self.assertEqual({x['id'] for x in a['quitados']}, {'osm/node/12', 'osm/node/13'})

    def fallos(self):
        return [f for f in comprobar(self.L) if not f.startswith(('no hay registro', 'no existe web'))]

    def test_comprobar_caza_troncos_mal_puestos(self):
        self.assertEqual(self.fallos(), [])
        f = self.L.carpeta / 'salida/arboles/instancias.json'
        bueno = f.read_text(encoding='utf-8')
        try:
            d = leer(f)
            next(iter(d['instancias'].values())).extend([[30, 0, 100, 0, 1], [-33, -33, 100, 0, 1], [14, 14, 100, 0, 1]])
            escribir(f, d)
            texto = ' | '.join(self.fallos())
            for que in ('en la calzada', 'en el agua', 'dentro de un edificio'):
                self.assertIn(que, texto)
        finally:
            f.write_text(bueno, encoding='utf-8')

    def test_comprobar_caza_un_edificio_posterior(self):
        f = self.L.carpeta / 'salida/edificios/indice.json'
        bueno = f.read_text(encoding='utf-8')
        try:
            escribir(f, leer(f) + [{'id': 'osm/way/2', 'veredicto': 'probable'}, {'id': 'ohm/way/101', 'veredicto': 'probable'}])
            texto = ' | '.join(self.fallos())
            self.assertIn('osm/way/2 empieza en 1999', texto)
            self.assertIn('ohm/way/101 acabó en 1950', texto)
        finally:
            f.write_text(bueno, encoding='utf-8')

    def test_comprobar_caza_avisos_de_la_fabrica(self):
        f = self.L.carpeta / 'datos/fabrica.log'
        f.write_text('AVISO falta la textura x\n', encoding='utf-8')
        try:
            self.assertIn('fábrica: AVISO falta la textura x', self.fallos())
        finally:
            f.unlink()

    def test_un_registro_equivocado_se_corrige_con_fuente(self):
        d = tempfile.mkdtemp()
        try:
            L = sintetico.lugar(d, {'pruebas': [{'id': 'osm/way/2', 'construido': '1930', 'fuente': 'plano de ejemplo'}]})
            ids = {e['id']: e['veredicto'] for e in fechar(L)['edificios']}
            self.assertEqual(ids.get('osm/way/2'), 'probable')
        finally:
            shutil.rmtree(d)

    def test_de_noche_no(self):
        L = sintetico.lugar(tempfile.mkdtemp(), {'hora': '03:00'})
        try:
            with self.assertRaises(Exception):
                hay_sol(L)
        finally:
            shutil.rmtree(L.fichero.parent)


if __name__ == '__main__':
    unittest.main()
