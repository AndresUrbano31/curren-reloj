"""
Domain events + EventBus — Observer Pattern.

OBSERVER PATTERN
════════════════
  Subject  → any use case that calls EventBus.emit()
             (e.g. ChangeTimezoneUseCase, future AlarmUseCase)
  Observer → any callable registered via EventBus.subscribe()
             (e.g. app.py logging handler, analytics, REST API)
  Contract → subjects do not know their observers; observers do not
             know which subject fired — they only know the event type.

SOLID-D (DIP):
  Use cases depend on EventBus, not on Streamlit or any UI technology.
  The entire presentation layer can be swapped without touching domain code.

THREAD SAFETY NOTE:
  _subscribers is mutated only at startup (subscribe calls) and read
  during request handling.  For a single-process Streamlit app this is
  safe.  Multi-threaded production use would require an RLock around
  subscribe() mutations.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable, Dict, List, Type


# ── Concrete events ──────────────────────────────────────────
@dataclass(frozen=True)
class TimezoneChangedEvent:
    """
    Emitted when the user selects a different timezone.

    frozen=True guarantees the event cannot be mutated after emission —
    all observers receive the same immutable snapshot.
    """
    new_timezone:      str
    previous_timezone: str


# ── Event bus ────────────────────────────────────────────────
class EventBus:
    """
    In-process synchronous event bus (Observer Pattern).

    Subscribers register by event TYPE (class); emitters call emit()
    without knowing who is listening.  This satisfies SOLID-D: neither
    the subject nor the observer depends on the other's concrete type.

    Usage
    ─────
    # Subscribe (in app.py or any observer module)
    EventBus.subscribe(TimezoneChangedEvent,
                       lambda e: print(f"Timezone → {e.new_timezone}"))

    # Emit (in a use case — the Subject)
    EventBus.emit(TimezoneChangedEvent(
        new_timezone='America/Tokyo',
        previous_timezone='UTC',
    ))
    """
    _subscribers: Dict[str, List[Callable[[Any], None]]] = {}

    @classmethod
    def subscribe(cls, event_type: Type, callback: Callable[[Any], None]) -> None:
        """Register `callback` as an observer for `event_type`."""
        key = event_type.__name__
        cls._subscribers.setdefault(key, []).append(callback)

    @classmethod
    def emit(cls, event: Any) -> None:
        """
        Notify all observers registered for this event's type.

        A failing observer is silenced so that one broken handler does not
        prevent subsequent observers from receiving the event.
        """
        key = type(event).__name__
        for cb in list(cls._subscribers.get(key, [])):
            try:
                cb(event)
            except Exception:
                pass

    @classmethod
    def clear(cls) -> None:
        """Remove all subscriptions. Intended for use in tests only."""
        cls._subscribers.clear()
