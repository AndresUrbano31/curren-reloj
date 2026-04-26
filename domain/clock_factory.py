"""
ClockFactory — Factory Method for building Clock instances.

FACTORY METHOD PATTERN:
  Creator  → ClockFactory (static / class methods)
  Product  → Clock (domain entity)

  BEFORE (violation — the client constructed directly):
      timezone = Timezone(name='America/Bogota', abbr='COT', offset='UTC-05:00')
      clock    = Clock(timezone)   # client knows the internal construction

  AFTER (Factory encapsulates and decouples construction):
      clock = ClockFactory.create_local()
      clock = ClockFactory.create_with_timezone(timezone_vo)

  SOLID-S benefit: each creation point has a single responsibility;
  the client does not need to know how the UTC offset is resolved.
"""
from datetime import datetime
from .entities.clock import Clock
from .value_objects.timezone import Timezone


class ClockFactory:
    """
    Factory Method: produces a correctly initialized Clock.

    Centralizes all creation logic, preventing clients from duplicating
    the timezone / UTC offset resolution.
    """

    @staticmethod
    def create_local() -> Clock:
        """Clock with the server's local timezone."""
        now      = datetime.now().astimezone()
        timezone = Timezone.from_datetime(now, 'local')
        return Clock(timezone)
