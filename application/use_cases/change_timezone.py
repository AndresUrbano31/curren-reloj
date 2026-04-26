"""
ChangeTimezoneUseCase — Application Layer.

This use case is the Subject in the Observer Pattern:
  1. Validates the requested timezone against the curated catalog.
  2. Emits TimezoneChangedEvent via EventBus — all registered observers
     are notified without this use case knowing who they are (SOLID-D).
  3. Delegates time retrieval to GetCurrentTimeUseCase and returns a
     fresh TimeDTO for the new timezone.

OBSERVER PATTERN wiring
───────────────────────
  Subject  → ChangeTimezoneUseCase.execute()  (emits the event)
  Bus      → EventBus.emit()                  (dispatches to observers)
  Observer → any callable subscribed in app.py, rest_api.py, etc.

SOLID-D (DIP):
  Both constructor parameters are abstract interfaces (ITimezoneRepository,
  GetCurrentTimeUseCase receives its own injected interfaces).
  No concrete infrastructure class is referenced here.
"""
from __future__ import annotations

from ...domain.events import EventBus, TimezoneChangedEvent
from ...domain.ports.timezone_repository import ITimezoneRepository
from .get_current_time import GetCurrentTimeUseCase, TimeDTO


class ChangeTimezoneUseCase:
    """
    Validates a timezone, fires TimezoneChangedEvent, and returns
    the updated TimeDTO for the new timezone.

    Validation: the timezone must exist in the curated catalog
    (ITimezoneRepository.get_all()) or be empty (which means 'use local time').
    Passing an unknown IANA name raises ValueError so the caller can surface
    a meaningful error message rather than silently falling back.
    """

    def __init__(
        self,
        tz_repo:     ITimezoneRepository,
        get_time_uc: GetCurrentTimeUseCase,
    ) -> None:
        self._tz_repo     = tz_repo
        self._get_time_uc = get_time_uc

    def execute(self, new_timezone: str, previous_timezone: str = '') -> TimeDTO:
        """
        Change to `new_timezone`, notify observers, and return updated time.

        Parameters
        ──────────
        new_timezone       IANA timezone name (e.g. 'America/Bogota') or ''
                           for local server time.
        previous_timezone  The timezone that was active before this call.
                           Used to give observers context about the transition.

        Raises ValueError if `new_timezone` is not empty and not found in
        the curated catalog.
        """
        if new_timezone:
            catalog = self._tz_repo.get_all()
            known   = {tz_id for entries in catalog.values() for tz_id, _ in entries}
            if new_timezone not in known:
                raise ValueError(
                    f"Unknown timezone {new_timezone!r}. "
                    f"Use one of the {len(known)} entries in the curated catalog."
                )

        EventBus.emit(TimezoneChangedEvent(
            new_timezone      = new_timezone,
            previous_timezone = previous_timezone,
        ))

        return self._get_time_uc.execute(new_timezone)
