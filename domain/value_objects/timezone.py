"""
Timezone value object.

Immutable value object that encapsulates the identity and UTC offset of a
timezone, along with arithmetic helpers for inter-timezone calculations.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import datetime

# Pre-compiled once at module load; never re-compiled per call.
_OFFSET_RE = re.compile(r'^UTC([+\-])(\d{2}):(\d{2})$')


@dataclass(frozen=True)
class Timezone:
    """
    Value Object: identity + UTC offset of a timezone.

    offset format: 'UTC+HH:MM' or 'UTC-HH:MM'
      e.g. 'UTC+05:30', 'UTC-05:00', 'UTC+00:00'

    Arithmetic:
      utc_offset_minutes  → signed total offset in minutes
      time_difference_to  → minute gap between two timezones
    """
    name:   str        # IANA name: 'America/Bogota', or 'local'
    abbr:   str = ''   # abbreviation: 'COT', 'EST', …
    offset: str = ''   # 'UTC±HH:MM'

    # ── Alternative constructors ─────────────────────────────────
    @classmethod
    def from_datetime(cls, dt: datetime, name: str) -> Timezone:
        """Builds the VO from an aware datetime, deriving abbr and offset."""
        off  = int(dt.utcoffset().total_seconds())
        sign = '+' if off >= 0 else '-'
        ab   = abs(off)
        return cls(
            name   = name or 'local',
            abbr   = dt.strftime('%Z'),
            offset = f"UTC{sign}{ab // 3600:02d}:{(ab % 3600) // 60:02d}",
        )

    @classmethod
    def utc(cls) -> Timezone:
        """Canonical UTC timezone."""
        return cls(name='UTC', abbr='UTC', offset='UTC+00:00')

    @classmethod
    def local(cls) -> Timezone:
        """Local server timezone resolved at call time."""
        return cls.from_datetime(datetime.now().astimezone(), 'local')

    # ── Offset arithmetic ────────────────────────────────────────
    @property
    def utc_offset_minutes(self) -> int:
        """
        Signed UTC offset in total minutes.

        Parses the 'UTC±HH:MM' string so callers do not need string
        manipulation — they work with an integer suitable for arithmetic.

        Examples:
            Timezone(offset='UTC+05:30').utc_offset_minutes →  330
            Timezone(offset='UTC-05:00').utc_offset_minutes → -300
            Timezone(offset='UTC+00:00').utc_offset_minutes →    0
            Timezone(offset='').utc_offset_minutes          →    0  (fallback)
        """
        m = _OFFSET_RE.match(self.offset)
        if not m:
            return 0
        sign, hh, mm = m.group(1), int(m.group(2)), int(m.group(3))
        total = hh * 60 + mm
        return total if sign == '+' else -total

    def time_difference_to(self, other: Timezone) -> int:
        """
        How many minutes `other` is ahead of (positive) or behind
        (negative) `self`.

        This is a pure arithmetic difference of the two UTC offsets —
        DST transitions are not modelled here because the offsets already
        encode the current DST state at construction time.

        Examples:
            bogota = Timezone(offset='UTC-05:00')   # -300 min
            tokyo  = Timezone(offset='UTC+09:00')   # +540 min
            bogota.time_difference_to(tokyo)  →  840  (14 h ahead)
            tokyo.time_difference_to(bogota)  → -840  (14 h behind)
        """
        return other.utc_offset_minutes - self.utc_offset_minutes
