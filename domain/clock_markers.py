"""
Circular Doubly Linked List — clock hour markers.

ACADEMIC JUSTIFICATION FOR THE DATA STRUCTURE
══════════════════════════════════════════════

Why a circular DOUBLY linked list and not other structures:

  ┌─────────────────────┬────────────────┬──────────────┬──────────────┐
  │ Structure           │ insert_at_end  │ traverse_rev │ Circular     │
  │                     │ (amortized)    │              │ nature       │
  ├─────────────────────┼────────────────┼──────────────┼──────────────┤
  │ Singly linked       │ O(n)           │ NOT possible │ NO           │
  │ Doubly linked       │ O(n)           │ O(n) ✓       │ NO           │
  │ Circular singly     │ O(1)*          │ NOT possible │ YES          │
  │ Circular doubly  ✓  │ O(1)*          │ O(n) ✓       │ YES ✓        │
  │ Array / list[]      │ O(1) amort.    │ O(n) ✓       │ simulated    │
  └─────────────────────┴────────────────┴──────────────┴──────────────┘
  * tail reached in O(1) via _head.prev; _size maintained for O(1) __len__

KEY PROPERTIES for modelling a CLOCK FACE:
  1. Natural circularity → the face is a cycle (12 → 1 → … → 12).
     `_head.prev.next is _head` models this without extra bookkeeping.
  2. Bidirectional traversal → draw markers clockwise or counter-clockwise.
  3. insert_at_end   O(1) → tail reachable in O(1) via _head.prev.
  4. insert_at_beginning O(1) → single _head reassignment.
  5. __len__  O(1) → counter incremented on every insert, never re-traversed.
  6. __iter__ → generator; no intermediate list allocated.
  7. rotate   O(k mod n) → advances _head pointer without restructuring links.
  8. find     O(n) → predicate search using the __iter__ generator.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Callable, ClassVar, Generic, Iterator, TypeVar

T = TypeVar('T')


# ── Generic node ─────────────────────────────────────────────
class Node(Generic[T]):
    """
    A typed node in the circular doubly linked list.

    __slots__ eliminates the per-instance __dict__, saving ~56 bytes each.
    next/prev are None only between __init__ and the list's first insertion;
    the list invariant guarantees they are non-None for any inserted node.
    """
    __slots__ = ('data', 'next', 'prev')

    def __init__(self, data: T) -> None:
        self.data: T                = data
        self.next: Node[T] | None  = None  # set by the list on insertion
        self.prev: Node[T] | None  = None  # set by the list on insertion

    def __repr__(self) -> str:
        return f"Node({self.data!r})"


# ── Circular doubly linked list ───────────────────────────────
class CircularDoublyLinkedList(Generic[T]):
    """
    Generic circular doubly linked list with O(1) head/tail operations.

    Non-empty invariant:
      _head.prev  is the tail node.
      tail.next   is _head.
      _size       equals the exact node count.

    Empty invariant:
      _head is None  and  _size == 0.
    """

    def __init__(self) -> None:
        self._head: Node[T] | None = None
        self._size: int            = 0

    # ── Structural access ────────────────────────────────────────
    @property
    def head(self) -> Node[T] | None:
        """Read-only access to the sentinel head node."""
        return self._head

    # ── Insertion ────────────────────────────────────────────────
    def insert_at_beginning(self, data: T) -> None:
        """Prepend a new node and move _head to it.  O(1)."""
        node = Node(data)
        if self._head is None:
            node.next = node.prev = node
        else:
            tail            = self._head.prev
            node.next, node.prev = self._head, tail
            tail.next       = node
            self._head.prev = node
        self._head  = node
        self._size += 1

    def insert_at_end(self, data: T) -> None:
        """Append a new node using the tail pointer (_head.prev).  O(1)."""
        node = Node(data)
        if self._head is None:
            node.next = node.prev = node
            self._head = node
        else:
            tail            = self._head.prev
            node.next, node.prev = self._head, tail
            tail.next       = node
            self._head.prev = node
        self._size += 1

    # ── Rotation ─────────────────────────────────────────────────
    def rotate(self, steps: int) -> None:
        """
        Advance _head by `steps` positions clockwise (positive) or
        counter-clockwise (negative).  O(min(|steps|, n)).

        Rotation does not restructure any links — it only repositions the
        _head pointer, so all existing node references remain valid.
        The effective displacement is `steps % _size` to avoid full cycles.

        Example (clock face, head starts at 12):
            rotate(3)  → head now points to 3
            rotate(-1) → head now points to 11
        """
        if self._size < 2 or steps == 0:
            return
        steps = steps % self._size
        if steps == 0:
            return
        if steps <= self._size // 2:
            for _ in range(steps):
                self._head = self._head.next          # type: ignore[union-attr]
        else:
            # Going backwards is shorter for large steps
            for _ in range(self._size - steps):
                self._head = self._head.prev          # type: ignore[union-attr]

    # ── Search ───────────────────────────────────────────────────
    def find(self, predicate: Callable[[T], bool]) -> T | None:
        """
        Return the first data item satisfying `predicate`, or None.  O(n).

        The search starts at _head and proceeds clockwise.  Short-circuits
        on the first match — the generator in __iter__ is not fully consumed.

        Example:
            marker = markers.find(lambda m: m.hour == 12)
        """
        for data in self:
            if predicate(data):
                return data
        return None

    # ── Pythonic container protocol ──────────────────────────────
    def __iter__(self) -> Iterator[T]:
        """Clockwise generator from head.  O(n), no intermediate list."""
        if self._head is None:
            return
        current = self._head
        while True:
            yield current.data
            current = current.next
            if current is self._head:
                break

    def __contains__(self, item: object) -> bool:
        return any(data == item for data in self)

    def __len__(self) -> int:
        """O(1) — maintained by insert operations, never by re-traversal."""
        return self._size

    def __bool__(self) -> bool:
        return self._size > 0

    def __repr__(self) -> str:
        return f"CircularDoublyLinkedList(len={self._size})"

    # ── Convenience ──────────────────────────────────────────────
    def traverse(self) -> list[T]:
        """Returns all data items in clockwise insertion order.  O(n)."""
        return list(self)


# ── Clock hour marker ────────────────────────────────────────
@dataclass(frozen=True)
class ClockMarker:
    """
    Immutable value object: one hour position on the clock face.

    angle_deg   = hour × 30°  (360° ÷ 12 hours = 30° per hour)
    marker_type = 'cardinal'  for quadrant hours (3, 6, 9, 12)
                = 'minor'     for the remaining eight positions

    frozen=True makes instances hashable and safe for use as dict keys or
    set members.  Derived fields are computed once in __post_init__ and sealed
    by the frozen contract — no external code can mutate them.

    Geometric operations:
      angular_distance_to  → shortest arc between two markers (0–180°)
      clockwise_distance_to → directed arc, clockwise only (0°–360°)
      is_opposite          → True if the markers are 180° apart
    """
    hour:        int
    angle_deg:   float = field(init=False)
    marker_type: str   = field(init=False)
    label:       str   = field(init=False)

    _CARDINALS: ClassVar[frozenset[int]] = frozenset({3, 6, 9, 12})

    def __post_init__(self) -> None:
        if not 1 <= self.hour <= 12:
            raise ValueError(f"ClockMarker.hour must be 1–12, got {self.hour!r}")
        object.__setattr__(self, 'angle_deg',   float(self.hour * 30))
        object.__setattr__(self, 'marker_type',
                           'cardinal' if self.hour in self._CARDINALS else 'minor')
        object.__setattr__(self, 'label', str(self.hour))

    # ── Geometric operations ─────────────────────────────────────
    def angular_distance_to(self, other: ClockMarker) -> float:
        """
        Shortest arc between two markers on the clock face (0–180°).

        Uses the circular metric: min(|Δ|, 360° − |Δ|).
        The result is always the minimum of the two possible arcs,
        regardless of direction.

        Examples:
            ClockMarker(3).angular_distance_to(ClockMarker(9))  → 180.0
            ClockMarker(12).angular_distance_to(ClockMarker(1)) →  30.0
            ClockMarker(12).angular_distance_to(ClockMarker(6)) → 180.0
        """
        delta = abs(self.angle_deg - other.angle_deg) % 360
        return min(delta, 360.0 - delta)

    def clockwise_distance_to(self, other: ClockMarker) -> float:
        """
        Directed arc from self to other, measured clockwise (0° < dist ≤ 360°).

        Returns 360.0 when self and other share the same position, to
        distinguish 'same marker, full revolution' from 'zero movement'.

        Examples:
            ClockMarker(12).clockwise_distance_to(ClockMarker(3))  →  90.0
            ClockMarker(3).clockwise_distance_to(ClockMarker(12))  → 270.0
            ClockMarker(6).clockwise_distance_to(ClockMarker(6))   → 360.0
        """
        delta = (other.angle_deg - self.angle_deg) % 360
        return delta if delta != 0.0 else 360.0

    def is_opposite(self, other: ClockMarker) -> bool:
        """
        True if the two markers are diametrically opposite (180° apart).

        The only opposite pairs on a 12-hour face:
            (12, 6), (1, 7), (2, 8), (3, 9), (4, 10), (5, 11)
        """
        return self.angular_distance_to(other) == 180.0

    def to_dict(self) -> dict[str, object]:
        return {
            'hour':        self.hour,
            'angle_deg':   self.angle_deg,
            'marker_type': self.marker_type,
            'label':       self.label,
        }


# ── Module-level helpers ──────────────────────────────────────
def active_marker(
    linked_list: CircularDoublyLinkedList[ClockMarker],
    angle_deg: float,
) -> ClockMarker | None:
    """
    Returns the ClockMarker whose angular position is nearest to `angle_deg`,
    using the circular shortest-arc metric.

    Algorithm: linear scan in O(n).  Since n ≤ 12 for a clock face, this is
    effectively O(1) regardless of the constant hidden in big-O notation.

    The input angle is normalised to [0°, 360°) before comparison so callers
    do not need to pre-normalise values from continuous hand angle arithmetic.

    Example:
        # Hour hand at 95° → nearest marker is hour 3 (90°)
        m = active_marker(markers, 95.0)   # → ClockMarker(hour=3)
    """
    if not linked_list:
        return None
    norm = angle_deg % 360
    best: ClockMarker | None = None
    best_dist = math.inf
    for marker in linked_list:
        delta = abs(marker.angle_deg - norm) % 360
        dist  = min(delta, 360.0 - delta)
        if dist < best_dist:
            best_dist = dist
            best      = marker
    return best


# ── Builder ──────────────────────────────────────────────────
def build_clock_markers() -> CircularDoublyLinkedList[ClockMarker]:
    """
    Returns the canonical circular list of 12 hour markers.

    Hours 1–11 → insert_at_end       (appended in order, O(1) each)
    Hour  12   → insert_at_beginning  (exercises both insertion paths;
                 angle_deg is position-independent, so rendering is unaffected)
    """
    markers: CircularDoublyLinkedList[ClockMarker] = CircularDoublyLinkedList()
    for h in range(1, 12):
        markers.insert_at_end(ClockMarker(h))
    markers.insert_at_beginning(ClockMarker(12))
    return markers
