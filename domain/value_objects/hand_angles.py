"""
HandAngles value object.

Immutable value object that holds the calculated angles (in degrees) for the four hands.
"""
from __future__ import annotations
from dataclasses import dataclass


@dataclass(frozen=True)
class HandAngles:
    """Value Object: angles in degrees for the four clock hands."""
    ang_hora:    float   # 12-hour scale  → 0..360°
    ang_minuto:  float   # 60-minute scale
    ang_segundo: float   # 60-second scale
    ang_24h:     float   # 24-hour scale
