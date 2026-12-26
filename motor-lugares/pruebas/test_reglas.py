"""Lo que la herramienta decide: fechas, veredictos, sol, hojas y configuración. python -m unittest discover -s pruebas"""
import sys
import tempfile
import unittest
from datetime import date, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import sintetico  # noqa: E402
from lugares.comun import ErrorLugar, cargar_lugar, escribir  # noqa: E402
from lugares.fechas import intervalo  # noqa: E402
from lugares.sol import hojas, posicion  # noqa: E402
from lugares.veredicto import juzgar  # noqa: E402

F, M = date(1985, 5, 20), (1980, 1995)


def ini(texto):
    return [(intervalo(texto), f'x start_date={texto}')]


class Fechas(unittest.TestCase):
    def test_formatos(self):
        self.assertEqual(intervalo('1985'), (date(1985, 1, 1), date(1985, 12, 31)))
        self.assertEqual(intervalo('1985-02'), (date(1985, 2, 1), date(1985, 2, 28)))
        self.assertEqual(intervalo('1985-06-03'), (date(1985, 6, 3), date(1985, 6, 3)))
        self.assertEqual(intervalo('1920s'), (date(1920, 1, 1), date(1929, 12, 31)))
        self.assertEqual(intervalo('late 1920s'), (date(1926, 1, 1), date(1929, 12, 31)))
        self.assertEqual(intervalo('C19'), (date(1801, 1, 1), date(1900, 12, 31)))
        self.assertEqual(intervalo('~1900'), (date(1895, 1, 1), date(1905, 12, 31)))
        self.assertEqual(intervalo('before 1950')[0], None)
        self.assertEqual(intervalo('1920..1930'), (date(1920, 1, 1), date(1930, 12, 31)))
        self.assertEqual(intervalo('1928.0'), (date(1928, 1, 1), date(1928, 12, 31)))

    def test_lo_que_no_es_fecha(self):
        for t in (None, '', '0', 'yes', 'antiguo', '1985-13', 12):
            self.assertIsNone(intervalo(t), t)


class Veredictos(unittest.TestCase):
    def v(self, **k):
        return juzgar(F, M, **k)[0]

    def test_posterior_fuera(self):
        self.assertEqual(self.v(inicios=ini('1999')), 'fuera')
        self.assertEqual(self.v(inicios=ini('1985-06-01')), 'fuera')

    def test_una_fuente_basta_para_sacarlo(self):
        self.assertEqual(self.v(inicios=ini('1890') + ini('2001')), 'fuera')

    def test_derribado_fuera(self):
        self.assertEqual(self.v(inicios=ini('1890'), fines=ini('1950')), 'fuera')

    def test_derribado_despues_sigue(self):
        self.assertEqual(self.v(inicios=ini('1890'), fines=ini('2001')), 'probable')

    def test_sin_fecha_es_supuesto(self):
        self.assertEqual(self.v(), 'supuesto')

    def test_mismo_ano_es_supuesto(self):
        self.assertEqual(self.v(inicios=ini('1985')), 'supuesto')
        self.assertEqual(self.v(inicios=ini('1890'), fines=ini('1985')), 'supuesto')

    def test_registro_solo_es_probable(self):
        self.assertEqual(self.v(inicios=ini('1930')), 'probable')

    def test_documento_del_margen_prueba(self):
        self.assertEqual(self.v(documentos=[(1983, 'foto')]), 'probado')
        self.assertEqual(self.v(inicios=ini('1930'), documentos=[(1992, 'foto')]), 'probado')

    def test_documento_posterior_sin_fecha_de_obra_es_probable(self):
        self.assertEqual(self.v(documentos=[(1992, 'foto')]), 'probable')

    def test_documento_fuera_del_margen_no_vale(self):
        self.assertEqual(self.v(documentos=[(1970, 'foto')]), 'supuesto')
        self.assertEqual(self.v(documentos=[(2005, 'foto')]), 'supuesto')

    def test_documento_no_salva_lo_posterior(self):
        self.assertEqual(self.v(inicios=ini('1999'), documentos=[(1983, 'foto')]), 'fuera')


class Sol(unittest.TestCase):
    def pos(self, iso, zona, lat, lon):
        return posicion(datetime.fromisoformat(iso).replace(tzinfo=ZoneInfo(zona)), lat, lon)

    def test_houston_1981(self):
        az, alt = self.pos('1981-10-17T16:00', 'America/Chicago', 29.72, -95.39)
        self.assertAlmostEqual(az, 233.7, delta=0.6)
        self.assertAlmostEqual(alt, 32.9, delta=0.6)

    def test_boston_1981_con_horario_de_verano(self):
        az, alt = self.pos('1981-07-04T16:00', 'America/New_York', 42.3686, -71.0546)
        self.assertAlmostEqual(az, 259, delta=1)
        self.assertAlmostEqual(alt, 46, delta=1)

    def test_solsticio_a_mediodia(self):
        az, alt = self.pos('1985-06-21T12:00', 'UTC', 40.0, 0.0)
        self.assertAlmostEqual(alt, 90 - 40 + 23.44, delta=0.15)
        self.assertAlmostEqual(az, 180, delta=1.5)

    def test_hemisferio_sur_mira_al_norte(self):
        az, _ = self.pos('1985-06-21T12:00', 'UTC', -34.0, 0.0)
        self.assertLess(min(az, 360 - az), 2)

    def test_hojas(self):
        self.assertEqual(hojas(date(1986, 1, 10), 40), 'pelado')
        self.assertEqual(hojas(date(1986, 1, 10), -34), 'verde')
        self.assertEqual(hojas(date(1986, 6, 14), 40), 'verde')
        self.assertEqual(hojas(date(1986, 10, 25), 40), 'otono')
        self.assertEqual(hojas(date(1986, 1, 10), 5), 'verde')


class Configuracion(unittest.TestCase):
    def test_caja_y_margen(self):
        with tempfile.TemporaryDirectory() as d:
            L = sintetico.lugar(d)
            self.assertEqual(L.margen, (1980, 1995))
            self.assertEqual(L.utc.hour, 10)          # Madrid en mayo de 1985: UTC+2
            escribir(Path(d) / 'c.json', {'nombre': 'c', 'caja': [40, -3.01, 40.004, -3.0], 'fecha': '1985-01-01', 'hora': '12:00', 'zona_horaria': 'UTC'})
            self.assertGreater(cargar_lugar(Path(d) / 'c.json').radio, 200)

    def test_errores_claros(self):
        with tempfile.TemporaryDirectory() as d:
            for mal in ({}, {'nombre': 'a', 'centro': [40, -3], 'fecha': '1985-01-01', 'hora': '12:00', 'zona_horaria': 'Marte/Olimpo'},
                        {'nombre': 'a', 'centro': [40, -3], 'radio': 9000, 'fecha': '1985-01-01', 'hora': '12:00', 'zona_horaria': 'UTC'}):
                escribir(Path(d) / 'm.json', mal)
                with self.assertRaises(ErrorLugar):
                    cargar_lugar(Path(d) / 'm.json')


if __name__ == '__main__':
    unittest.main()
