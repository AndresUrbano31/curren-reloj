"""
SystemTimeRepository — Infrastructure layer.

SOLID-L (LSP):
  Declares explicit inheritance from ITimeRepository so Python raises
  TypeError at import time if any abstract method is absent — Liskov
  substitution is enforced at load time, not silently broken at runtime.

SOLID-D (DIP):
  Upper layers depend on ITimeRepository, not on this class.
"""
from __future__ import annotations

from datetime import datetime

from ..domain.ports.time_repository import ITimeRepository
from ..domain.value_objects.timezone import Timezone

try:
    import pytz
    _HAS_PYTZ = True
except ImportError:
    _HAS_PYTZ = False


class SystemTimeRepository(ITimeRepository):
    """Returns the current wall-clock time, optionally in a named IANA timezone."""

    def get_now(self, timezone_name: str = '') -> tuple[datetime, Timezone]:
        if _HAS_PYTZ and timezone_name:
            try:
                tz_obj = pytz.timezone(timezone_name)
                now    = datetime.now(tz_obj)
                return now, Timezone.from_datetime(now, timezone_name)
            except pytz.exceptions.UnknownTimeZoneError:
                pass  # unknown name — fall through to local time
        now = datetime.now().astimezone()
        return now, Timezone.from_datetime(now, '')
