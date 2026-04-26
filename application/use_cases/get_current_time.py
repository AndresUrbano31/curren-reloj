"""
GetCurrentTimeUseCase — Application Layer.

Orchestrates repositories and domain services; contains no business logic of
its own — that belongs exclusively to the domain.

SOLID-D (DIP):
  Constructor parameters declare abstract interfaces (ITimeRepository),
  so this use case has no compile-time knowledge of pytz, the filesystem,
  or any concrete infrastructure class.

DTO PATTERN:
  TimeDTO is a frozen dataclass that crosses the application → UI boundary.
  frozen=True guarantees that no outer layer can mutate the result after
  it is produced — consistent with the immutability principle for outputs.

OBSERVER (EventBus):
  A future ChangeTimezoneUseCase would emit TimezoneChangedEvent on completion;
  app.py subscribes without the use case knowing about the UI.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from ...domain.clock_markers import CircularDoublyLinkedList, ClockMarker
from ...domain.ports.time_repository import ITimeRepository
from ...domain.services.angle_calculator import AngleCalculator
from ...domain.services.date_formatter import DateFormatter
from ...domain.services.marker_serializer import MarkerSerializer
from ...domain.value_objects.clock_time import ClockTime


# ── Output DTO ───────────────────────────────────────────────
@dataclass(frozen=True)
class TimeDTO:
    """
    Immutable data transfer object from the domain to the presentation layer.

    All fields are plain Python scalars or a tuple so the DTO is trivially
    serialisable and cannot be mutated by any outer layer.
    """
    hora:           int
    minuto:         int
    segundo:        int
    ms:             int
    ang_hora:       float
    ang_minuto:     float
    ang_segundo:    float
    ang_24h:        float
    fecha_completa: str
    dia_num:        int
    zona:           str
    zona_abrev:     str
    offset:         str
    timestamp:      float
    marcadores:     tuple = field(default_factory=tuple)


# ── Use case ─────────────────────────────────────────────────
class GetCurrentTimeUseCase:
    """
    Retrieves the current time with hand angles, formatted date and markers.

    All dependencies are injected as abstractions (DIP); the use case is
    indifferent to whether the time comes from the system clock, an NTP
    server, or a test fixture.
    """

    def __init__(
        self,
        time_repo:      ITimeRepository,
        angle_service:  AngleCalculator,
        date_service:   DateFormatter,
        marker_service: MarkerSerializer,
        marker_list:    CircularDoublyLinkedList[ClockMarker],
    ) -> None:
        self._time_repo      = time_repo
        self._angle_service  = angle_service
        self._date_service   = date_service
        self._marker_service = marker_service
        self._marker_list    = marker_list

    def execute(self, timezone_name: str = '') -> TimeDTO:
        dt, timezone_vo = self._time_repo.get_now(timezone_name)

        clock_time = ClockTime.from_datetime(dt)
        angles     = self._angle_service.calculate(clock_time)
        date       = self._date_service.format(dt)
        markers    = self._marker_service.serialize(self._marker_list)

        return TimeDTO(
            hora           = clock_time.hour,
            minuto         = clock_time.minute,
            segundo        = clock_time.second,
            ms             = clock_time.ms,
            ang_hora       = angles.ang_hora,
            ang_minuto     = angles.ang_minuto,
            ang_segundo    = angles.ang_segundo,
            ang_24h        = angles.ang_24h,
            fecha_completa = date.completa,
            dia_num        = date.dia_num,
            zona           = timezone_vo.abbr or timezone_vo.name,
            zona_abrev     = timezone_vo.abbr,
            offset         = timezone_vo.offset,
            timestamp      = dt.timestamp(),
            marcadores     = tuple(markers),
        )
