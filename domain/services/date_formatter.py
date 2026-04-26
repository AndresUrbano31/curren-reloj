"""
DateFormatter domain service.

Builds a FormattedDate from a datetime object.
Display labels are kept in Spanish as they are user-facing strings.
"""
from __future__ import annotations

from datetime import datetime
from typing import ClassVar

from ..value_objects.formatted_date import FormattedDate


class DateFormatter:
    """Converts a timezone-aware datetime into a FormattedDate value object."""

    _DAYS_ES: ClassVar[tuple[str, ...]] = (
        'Lunes', 'Martes', 'Miércoles', 'Jueves',
        'Viernes', 'Sábado', 'Domingo',
    )
    _MONTHS_ES: ClassVar[tuple[str, ...]] = (
        'Ene', 'Feb', 'Mar', 'Abr', 'May', 'Jun',
        'Jul', 'Ago', 'Sep', 'Oct', 'Nov', 'Dic',
    )

    def format(self, dt: datetime) -> FormattedDate:
        month = self._MONTHS_ES[dt.month - 1]
        return FormattedDate(
            dia_num    = dt.day,
            dia_nombre = self._DAYS_ES[dt.weekday()],
            mes        = month,
            anio       = dt.year,
            completa   = f"{dt.day:02d} {month} {dt.year}",
        )
