"""
MarkerSerializer domain service.

Translates the circular doubly linked list of ClockMarker objects into a
flat list of plain dicts suitable for JSON serialisation in the HTML template.
"""
from __future__ import annotations

from ..clock_markers import CircularDoublyLinkedList, ClockMarker


class MarkerSerializer:
    """Serializes a CircularDoublyLinkedList[ClockMarker] to a list of dicts."""

    def serialize(
        self,
        linked_list: CircularDoublyLinkedList[ClockMarker],
    ) -> list[dict[str, object]]:
        """
        Returns the 12 markers in clockwise traversal order.

        Delegates iteration to CircularDoublyLinkedList.__iter__ so no
        intermediate list is allocated inside the list itself.
        """
        return [marker.to_dict() for marker in linked_list]
