"""
Clock entity — Aggregate Root.

SOLID-S (SRP): Clock manages clock state; Chronograph manages the stopwatch.
Responsibilities are clearly separated.

SOLID-O (OCP): change_timezone() returns a NEW Clock without modifying the
original — following the immutability principle of domain state.

Chronograph lap logic:
  Lap times are stored as cumulative splits (total elapsed ms at each lap).
  Delta times (per-lap intervals) are derived on demand in lap_statistics().
  This avoids storing redundant data while still supporting all statistics.
"""
from __future__ import annotations

import time as _time
from typing import Optional

from ..value_objects.timezone import Timezone
from ..value_objects.clock_time import ClockTime
from ..value_objects.hand_angles import HandAngles
from ..value_objects.formatted_date import FormattedDate


class Clock:
    """
    Aggregate Root — encapsulates the complete state of the clock.

    Use change_timezone() to produce a new Clock (immutable timezone swap).
    Use update() to refresh time, angles and date in a single atomic call.
    """

    def __init__(self, timezone: Timezone) -> None:
        self._timezone:  Timezone                = timezone
        self._time:      Optional[ClockTime]     = None
        self._angles:    Optional[HandAngles]    = None
        self._date:      Optional[FormattedDate] = None
        self._timestamp: float                   = 0.0

    # ── Properties ──────────────────────────────────────────────
    @property
    def timezone(self) -> Timezone:
        return self._timezone

    @property
    def time(self) -> Optional[ClockTime]:
        return self._time

    @property
    def angles(self) -> Optional[HandAngles]:
        return self._angles

    @property
    def date(self) -> Optional[FormattedDate]:
        return self._date

    @property
    def timestamp(self) -> float:
        return self._timestamp

    # ── Commands ─────────────────────────────────────────────────
    def change_timezone(self, timezone: Timezone) -> Clock:
        """Returns a new Clock with the updated timezone (immutable swap)."""
        return Clock(timezone)

    def update(
        self,
        time:      ClockTime,
        angles:    HandAngles,
        date:      FormattedDate,
        timestamp: float,
    ) -> None:
        """Atomically refreshes all time-dependent state."""
        self._time      = time
        self._angles    = angles
        self._date      = date
        self._timestamp = timestamp

    # ── Domain queries ───────────────────────────────────────────
    def is_on_hour(self, tolerance_deg: float = 0.5) -> bool:
        """
        True if the hour hand is within `tolerance_deg` of a full-hour mark.

        Hour marks sit at every 30° (0°, 30°, 60°, …, 330°).
        At the default tolerance of 0.5° the detection window is roughly
        ±1 minute around each hour — appropriate for chime or alarm logic.

        Returns False if the clock has not yet been updated.
        """
        if self._angles is None:
            return False
        deg          = self._angles.ang_hora % 360
        nearest_mark = round(deg / 30) * 30 % 360
        delta        = abs(deg - nearest_mark)
        # Circular correction: 359° and 1° are 2° apart, not 358°
        delta        = min(delta, 360.0 - delta)
        return delta <= tolerance_deg

    @property
    def hand_quadrant(self) -> int:
        """
        Quadrant where the hour hand currently points (1–4), or 0 if
        the clock has not been updated yet.

        Q1:  0° –  89° (12 → 3)
        Q2: 90° – 179° ( 3 → 6)
        Q3: 180° – 269° ( 6 → 9)
        Q4: 270° – 359° ( 9 → 12)
        """
        if self._angles is None:
            return 0
        return int(self._angles.ang_hora % 360 / 90) + 1

    # ── Representation ───────────────────────────────────────────
    def __str__(self) -> str:
        t = self._time
        if t:
            return (f"Clock({self._timezone.name} "
                    f"{t.hour:02d}:{t.minute:02d}:{t.second:02d})")
        return f"Clock({self._timezone.name}, not updated)"

    def __repr__(self) -> str:
        return (f"Clock(timezone={self._timezone!r}, "
                f"timestamp={self._timestamp})")


class Chronograph:
    """
    Entity: precision stopwatch with lap recording.

    State machine:
      stopped → start() → running → stop() → stopped → reset() → stopped
      running → lap()   → running  (records a split without stopping)

    Lap storage:
      _laps stores cumulative splits (total elapsed ms at each lap call).
      Delta intervals are derived in lap_statistics() to avoid redundant storage.
      reset() clears both accumulated time and all recorded laps.
    """

    def __init__(self) -> None:
        self._running:     bool            = False
        self._accumulated: int             = 0
        self._start_time:  Optional[float] = None
        self._laps:        list[int]       = []

    @property
    def running(self) -> bool:
        return self._running

    @property
    def lap_count(self) -> int:
        return len(self._laps)

    @property
    def laps(self) -> tuple[int, ...]:
        """Recorded cumulative splits in milliseconds (immutable snapshot)."""
        return tuple(self._laps)

    def elapsed_ms(self) -> int:
        """Total elapsed milliseconds including any in-progress segment."""
        total = self._accumulated
        if self._running and self._start_time is not None:
            total += int((_time.time() - self._start_time) * 1000)
        return total

    def start(self) -> None:
        if not self._running:
            self._start_time = _time.time()
            self._running    = True

    def stop(self) -> None:
        if self._running and self._start_time is not None:
            self._accumulated += int((_time.time() - self._start_time) * 1000)
            self._start_time   = None
            self._running      = False

    def lap(self) -> int:
        """
        Records the current cumulative elapsed time as a lap split.
        Returns the new lap number (1-based).

        Raises RuntimeError if the chronograph is not running — a lap only
        makes sense while time is being measured.
        """
        if not self._running:
            raise RuntimeError(
                "Cannot record a lap while the chronograph is stopped."
            )
        self._laps.append(self.elapsed_ms())
        return len(self._laps)

    def lap_statistics(self) -> dict[str, float]:
        """
        Descriptive statistics over the per-lap delta intervals.

        Deltas are derived from consecutive splits:
          delta[i] = laps[i] − laps[i-1]   (laps[0] is also its own delta)

        Returns a dict with:
          min_ms   → fastest lap delta
          max_ms   → slowest lap delta
          avg_ms   → arithmetic mean of all deltas
          total_ms → cumulative elapsed at the last recorded lap
          laps     → number of recorded laps

        Raises ValueError if no laps have been recorded yet.
        """
        if not self._laps:
            raise ValueError("No laps recorded yet.")

        # First delta is measured from zero (the start), not from laps[-1]
        deltas: list[int] = [self._laps[0]] + [
            self._laps[i] - self._laps[i - 1]
            for i in range(1, len(self._laps))
        ]
        return {
            'min_ms':   float(min(deltas)),
            'max_ms':   float(max(deltas)),
            'avg_ms':   sum(deltas) / len(deltas),
            'total_ms': float(self._laps[-1]),
            'laps':     float(len(self._laps)),
        }

    def reset(self) -> None:
        """Resets accumulated time and all laps. Only valid when stopped."""
        if not self._running:
            self._accumulated = 0
            self._start_time  = None
            self._laps        = []

    def __str__(self) -> str:
        ms    = self.elapsed_ms()
        mins  = (ms // 60_000) % 60
        secs  = (ms //  1_000) % 60
        cs    = (ms //     10) % 100
        state = 'running' if self._running else 'stopped'
        return f"Chronograph({state} {mins:02d}:{secs:02d}.{cs:02d})"

    def __repr__(self) -> str:
        return (f"Chronograph(running={self._running}, "
                f"ms={self.elapsed_ms()}, laps={len(self._laps)})")
