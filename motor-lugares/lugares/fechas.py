"""Fechas imprecisas tal como las escriben OpenStreetMap, OpenHistoricalMap y los catastros. Cada una es un intervalo (primera, última)."""
import re
from datetime import date

MESES = [31, 29, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]


def _dia(a, m, d):
    try:
        return date(a, m, d)
    except ValueError:
        return date(a, m, 28)


def _anos(a, b):
    return (date(a, 1, 1), date(b, 12, 31))


def intervalo(texto):
    """(desde, hasta) en datetime.date; None en un extremo si queda abierto; None a secas si no se entiende."""
    if texto is None:
        return None
    t = str(texto).strip().lower()
    if not t or t in ('unknown', 'yes', 'no', '0'):
        return None
    if '..' in t:
        a, b = (intervalo(x) for x in t.split('..', 1))
        return (a[0], b[1]) if a and b else None
    for pre, lado in (('before ', 1), ('after ', 0)):
        if t.startswith(pre):
            i = intervalo(t[len(pre):])
            if not i:
                return None
            return (None, i[0]) if lado else (i[1], None)
    aprox = 0
    m = re.match(r'^(~|c\.|ca\.|circa |about |around )\s*(.*)$', t)
    if m:
        aprox, t = 5, m.group(2)
    m = re.match(r'^(\d{4})-(\d{2})-(\d{2})$', t)
    if m:
        a, me, d = map(int, m.groups())
        if not (1 <= me <= 12 and 1 <= d <= 31):
            return None
        return (_dia(a, me, d), _dia(a, me, d))
    m = re.match(r'^(\d{4})-(\d{2})$', t)
    if m:
        a, me = map(int, m.groups())
        if not 1 <= me <= 12:
            return None
        return (date(a, me, 1), _dia(a, me, MESES[me - 1]))
    m = re.match(r'^(early |mid |late )?(\d{3}0)s$', t)
    if m:
        parte, a = (m.group(1) or '').strip(), int(m.group(2))
        ini, fin = {'': (0, 9), 'early': (0, 3), 'mid': (3, 6), 'late': (6, 9)}[parte]
        return _anos(a + ini, a + fin)
    m = re.match(r'^c(\d{1,2})$', t)
    if m:
        s = int(m.group(1))
        return _anos((s - 1) * 100 + 1, s * 100) if 1 <= s <= 21 else None
    m = re.match(r'^(\d{4})(\.0+)?$', t)
    if m:
        a = int(m.group(1))
        if not 1000 <= a <= 2200:
            return None
        return _anos(a - aprox, a + aprox)
    return None


INICIO = ('start_date', 'year_built', 'construction_date', 'building:start_date')
FIN = ('end_date', 'demolished', 'demolition_date', 'removed:date')


def de_etiquetas(etiquetas, claves):
    for k in claves:
        i = intervalo(etiquetas.get(k))
        if i:
            return i, f'{k}={etiquetas[k]}'
    return None, None
