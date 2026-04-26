"""
ISecondHandStrategy port.

Abstract interface (Strategy Pattern) for second-hand movement calculation.
"""
from abc import ABC, abstractmethod


class ISecondHandStrategy(ABC):
    @abstractmethod
    def calculate(self, ang_segundo: float) -> float:
        ...

    @property
    @abstractmethod
    def name(self) -> str:
        ...
