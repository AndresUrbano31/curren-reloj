"""
ITimeRepository port.

Abstract interface for obtaining the current time.
"""
from abc import ABC, abstractmethod
from typing import TYPE_CHECKING, Tuple
from datetime import datetime

if TYPE_CHECKING:
    from ..value_objects.timezone import Timezone


class ITimeRepository(ABC):
    @abstractmethod
    def get_now(self, timezone_name: str = '') -> Tuple[datetime, 'Timezone']:
        ...
