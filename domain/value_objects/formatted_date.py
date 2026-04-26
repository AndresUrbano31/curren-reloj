"""
FormattedDate value object.

Immutable value object that holds a formatted date ready for display.
"""
from __future__ import annotations
from dataclasses import dataclass


@dataclass(frozen=True)
class FormattedDate:
    """Value Object: formatted date ready for display."""
    dia_num:    int
    dia_nombre: str   # 'Lunes' ... 'Domingo'
    mes:        str   # 'Ene' ... 'Dic'
    anio:       int
    completa:   str   # '23 Abr 2026'
