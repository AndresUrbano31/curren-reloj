"""
ITimezoneRepository port.

Abstract interface for retrieving timezone catalog data.
"""
from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from ..value_objects.timezone import Timezone


class ITimezoneRepository(ABC):
    @abstractmethod
    def get_all(self) -> dict:
        ...

    @abstractmethod
    def get_timezone(self, name: str) -> 'Timezone':
        ...
