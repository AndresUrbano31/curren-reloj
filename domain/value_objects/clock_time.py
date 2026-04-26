"""
ClockTime value object.

Immutable value object that encapsulates the h/m/s/ms components of a time instant.
"""
from __future__ import annotations
from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class ClockTime:
    """Value Object: components of a time instant."""
    hour:   int
    minute: int
    second: int
    ms:     int

    @classmethod
    def from_datetime(cls, dt: datetime) -> 'ClockTime':
        return cls(
            hour   = dt.hour,
            minute = dt.minute,
            second = dt.second,
            ms     = dt.microsecond // 1000,
        )
