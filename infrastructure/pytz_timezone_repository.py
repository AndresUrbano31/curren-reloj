"""
PytzTimezoneRepository — Infrastructure layer.

SOLID-L (LSP):
  Declares explicit inheritance from ITimezoneRepository so Python raises
  TypeError at import time if any abstract method is absent.

SOLID-D (DIP):
  Upper layers depend on ITimezoneRepository, not on this class.
"""
from __future__ import annotations

from datetime import datetime

from ..domain.ports.timezone_repository import ITimezoneRepository
from ..domain.value_objects.timezone import Timezone

try:
    import pytz
    _HAS_PYTZ = True
except ImportError:
    _HAS_PYTZ = False


# ── Curated timezone catalog ─────────────────────────────────
CURATED_TIMEZONES: dict[str, list[tuple[str, str]]] = {
    'América': [
        ('America/New_York',               'Nueva York    (ET)'),
        ('America/Chicago',                'Chicago       (CT)'),
        ('America/Denver',                 'Denver        (MT)'),
        ('America/Los_Angeles',            'Los Ángeles   (PT)'),
        ('America/Bogota',                 'Bogotá        (COT)'),
        ('America/Lima',                   'Lima          (PET)'),
        ('America/Santiago',               'Santiago      (CLT)'),
        ('America/Sao_Paulo',              'São Paulo     (BRT)'),
        ('America/Argentina/Buenos_Aires', 'Buenos Aires  (ART)'),
        ('America/Mexico_City',            'Ciudad México (CST)'),
        ('America/Caracas',                'Caracas       (VET)'),
        ('America/Havana',                 'La Habana     (CST)'),
    ],
    'Europa': [
        ('Europe/London',   'Londres   (GMT/BST)'),
        ('Europe/Lisbon',   'Lisboa    (WET/WEST)'),
        ('Europe/Paris',    'París     (CET/CEST)'),
        ('Europe/Berlin',   'Berlín    (CET/CEST)'),
        ('Europe/Madrid',   'Madrid    (CET/CEST)'),
        ('Europe/Rome',     'Roma      (CET/CEST)'),
        ('Europe/Athens',   'Atenas    (EET/EEST)'),
        ('Europe/Moscow',   'Moscú     (MSK)'),
        ('Europe/Istanbul', 'Estambul  (TRT)'),
    ],
    'Asia': [
        ('Asia/Dubai',     'Dubái      (GST)'),
        ('Asia/Tehran',    'Teherán    (IRST)'),
        ('Asia/Kolkata',   'Mumbai     (IST)'),
        ('Asia/Dhaka',     'Daca       (BST)'),
        ('Asia/Bangkok',   'Bangkok    (ICT)'),
        ('Asia/Shanghai',  'Shanghái   (CST)'),
        ('Asia/Singapore', 'Singapur   (SGT)'),
        ('Asia/Tokyo',     'Tokio      (JST)'),
        ('Asia/Seoul',     'Seúl       (KST)'),
    ],
    'UTC': [
        ('UTC', 'UTC+00:00'),
    ],
}


class PytzTimezoneRepository(ITimezoneRepository):
    """Returns the curated timezone catalog and resolves individual IANA names."""

    def get_all(self) -> dict[str, list[tuple[str, str]]]:
        return CURATED_TIMEZONES

    def get_timezone(self, name: str) -> Timezone:
        if not name:
            return Timezone.from_datetime(datetime.now().astimezone(), '')
        if _HAS_PYTZ:
            try:
                tz_obj = pytz.timezone(name)
                now    = datetime.now(tz_obj)
                return Timezone.from_datetime(now, name)
            except pytz.exceptions.UnknownTimeZoneError:
                pass  # fall through to a minimal placeholder
        return Timezone(name=name, abbr=name, offset='')
