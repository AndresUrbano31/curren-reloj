"""
AngleCalculator domain service + second-hand movement strategies.

STRATEGY PATTERN (ISecondHandStrategy):
  Three concrete strategies model distinct mechanical behaviours:

  SmoothSecondHand  — continuous sweep (quartz analogue, sub-ms precision)
  TickSecondHand    — discrete 6° jumps once per second (quartz digital step)
  BeatSecondHand    — N discrete steps per second, simulating a real
                      mechanical escapement (e.g. ETA 2824: 8 beats/s)

OCP (Open/Closed Principle):
  Adding a new movement (e.g. 'deadbeat', 'co-axial') requires only a new
  class implementing ISecondHandStrategy — AngleCalculator is never modified.

LSP (Liskov Substitution):
  Any ISecondHandStrategy is substitutable wherever AngleCalculator
  accepts a strategy; the contract is enforced by the ABC.

Angle formulae
──────────────
  Hour   hand: (h % 12) × 30° + m × 0.5° + s × (0.5/60)°
               → full rotation in 12 h; advances with minutes and seconds.
  Minute hand: m × 6° + s × 0.1° + ms × 0.0001°
               → full rotation in 60 min; advances continuously.
  Second hand: delegated to ISecondHandStrategy (see strategies below).
  24-hour hand: (h % 24) × 15° + m × 0.25°
               → full rotation in 24 h; complements the 12-h face.
"""
from __future__ import annotations

from ..ports.second_hand_strategy import ISecondHandStrategy
from ..value_objects.clock_time import ClockTime
from ..value_objects.hand_angles import HandAngles


# ── Concrete strategies ──────────────────────────────────────
class SmoothSecondHand(ISecondHandStrategy):
    """
    Continuous sweep: the raw angle already carries the millisecond fraction
    (s × 6° + ms × 0.006°), so this strategy is a transparent pass-through.

    Perceived motion: perfectly smooth, like a high-frequency quartz or
    a direct-drive motor movement.
    """

    def calculate(self, ang_segundo: float) -> float:
        return ang_segundo

    @property
    def name(self) -> str:
        return 'smooth'

    def __repr__(self) -> str:
        return 'SmoothSecondHand()'


class TickSecondHand(ISecondHandStrategy):
    """
    Discrete tick: snaps to the nearest exact-second boundary (multiples of 6°).

    The millisecond fraction is stripped, so the hand jumps once per second
    and holds its position for the full second interval.  This is the behaviour
    of a standard quartz stepping motor.

    Implementation: integer-divide by 6°, then multiply back — the modular
    arithmetic truncates sub-second information without floating-point error.
    """

    def calculate(self, ang_segundo: float) -> float:
        return float(int(ang_segundo / 6) * 6)

    @property
    def name(self) -> str:
        return 'tick'

    def __repr__(self) -> str:
        return 'TickSecondHand()'


class BeatSecondHand(ISecondHandStrategy):
    """
    Mechanical-escapement simulation: N discrete steps per second.

    A Swiss lever escapement divides each second into a fixed number of
    'beats' (one tick of the balance wheel).  Common values:
      5 bps → 18,000 bph (vintage/slow)
      6 bps → 21,600 bph (traditional)
      8 bps → 28,800 bph (ETA 2824, Seiko NH35, most modern automatics)
     10 bps → 36,000 bph (high-beat, e.g. Zenith El Primero)

    The step size is 6° / beats_per_second.
    The hand position is quantised to the nearest beat boundary, which produces
    the characteristic 'rapid tick' of a mechanical movement.

    Example (8 bps):
      step = 0.75°  →  0°, 0.75°, 1.5°, 2.25°, …  per beat
    """

    def __init__(self, beats_per_second: int = 8) -> None:
        if beats_per_second < 1:
            raise ValueError(
                f"beats_per_second must be ≥ 1, got {beats_per_second!r}"
            )
        self._beats_per_second = beats_per_second
        self._step             = 6.0 / beats_per_second  # degrees per beat

    def calculate(self, ang_segundo: float) -> float:
        """Snap to the nearest beat boundary below ang_segundo."""
        return float(int(ang_segundo / self._step) * self._step)

    @property
    def beats_per_second(self) -> int:
        return self._beats_per_second

    @property
    def step_deg(self) -> float:
        """Angular increment per beat in degrees."""
        return self._step

    @property
    def name(self) -> str:
        return f'beat-{self._beats_per_second}bps'

    def __repr__(self) -> str:
        return f'BeatSecondHand(beats_per_second={self._beats_per_second})'


# ── Domain service ───────────────────────────────────────────
class AngleCalculator:
    """
    Transforms a ClockTime snapshot into the four hand angles (degrees).

    Accepts any ISecondHandStrategy; defaults to SmoothSecondHand.
    Swap the strategy at runtime to change second-hand behaviour without
    altering any other component (OCP).
    """

    def __init__(self, strategy: ISecondHandStrategy | None = None) -> None:
        self._strategy: ISecondHandStrategy = strategy or SmoothSecondHand()

    @property
    def strategy(self) -> ISecondHandStrategy:
        return self._strategy

    @strategy.setter
    def strategy(self, new: ISecondHandStrategy) -> None:
        if not isinstance(new, ISecondHandStrategy):
            raise TypeError(
                f"strategy must implement ISecondHandStrategy, "
                f"got {type(new).__name__!r}"
            )
        self._strategy = new

    def calculate(self, clock_time: ClockTime) -> HandAngles:
        h, m, s, ms = (
            clock_time.hour,
            clock_time.minute,
            clock_time.second,
            clock_time.ms,
        )
        raw_second_angle = s * 6.0 + ms * 0.006  # continuous, sub-ms precision
        return HandAngles(
            ang_hora    = round((h % 12) * 30 + m * 0.5  + s * (0.5 / 60),        4),
            ang_minuto  = round(m * 6         + s * 0.1  + ms * 0.0001,            4),
            ang_segundo = round(self._strategy.calculate(raw_second_angle),         4),
            ang_24h     = round((h % 24) * 15 + m * 0.25,                          4),
        )
