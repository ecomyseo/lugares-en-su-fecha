"""La regla de la época. Cada cosa sale con un veredicto y su prueba:

  probado  : un documento fechado dentro del margen lo muestra y no hay duda de que ya estaba en la fecha.
  probable : un registro dice que se construyó (o plantó) antes de la fecha, o un documento posterior dentro del margen lo muestra.
  supuesto : no hay nada que lo feche, o las fechas cabalgan la pedida. Nunca se presenta como cierto.
  fuera    : se construyó o plantó después de la fecha, o ya se había derribado.
"""
from datetime import date

ORDEN = ('probado', 'probable', 'supuesto', 'fuera')


def juzgar(fecha, margen, inicios=(), fines=(), documentos=()):
    """fecha: date. margen: (primer año, último año) que vale como prueba.
    inicios / fines: [((desde, hasta), 'fuente: dato')]. documentos: [(date o año, 'fuente')] que muestran la cosa existiendo.
    Devuelve (veredicto, motivo)."""
    for (a, b), de in inicios:
        if a is not None and a > fecha:
            return 'fuera', f'construido o plantado después de la fecha ({de})'
    for (a, b), de in fines:
        if b is not None and b < fecha:
            return 'fuera', f'ya no existía en la fecha ({de})'
    for (a, b), de in inicios:
        if b is None or b > fecha:
            return 'supuesto', f'no se sabe si ya estaba en la fecha ({de})'
    for (a, b), de in fines:
        if a is None or a <= fecha:
            return 'supuesto', f'pudo desaparecer antes de la fecha ({de})'
    docs = []
    for cuando, de in documentos:
        d = cuando if isinstance(cuando, date) else date(int(cuando), 12, 31)
        if margen[0] <= d.year <= margen[1]:
            docs.append((d, cuando, de))
    for d, cuando, de in sorted(docs, key=lambda x: x[0]):
        ya = d <= fecha or (not isinstance(cuando, date) and d.year < fecha.year)
        if ya or inicios:
            return 'probado', f'documentado: {de} ({cuando})'
    if docs:
        d, cuando, de = min(docs, key=lambda x: x[0])
        return 'probable', f'lo muestra un documento posterior a la fecha, dentro del margen: {de} ({cuando})'
    if inicios:
        return 'probable', f'anterior a la fecha según un registro actual ({inicios[0][1]}); su aspecto de entonces no está probado'
    return 'supuesto', 'nada lo fecha; solo consta en planos de hoy'
