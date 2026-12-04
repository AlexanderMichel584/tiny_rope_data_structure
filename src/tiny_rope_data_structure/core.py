"""A minimal rope (balanced binary tree of substrings) for long strings.

A rope stores a string as a binary tree of leaf chunks. This makes insertion and
deletion in the middle of a very long string cheaper than the O(n) copy that a
flat ``str`` would require, at the cost of a little extra memory and a
rebalancing pass after mutations.

The implementation here favours clarity over raw speed: leaves hold Python
``str`` objects, and balancing is done by rebuilding the tree from its in-order
leaves whenever a mutation pushes the height beyond a small constant. That keeps
``__getitem__`` and ``__str__`` simple and makes the tree shape easy to reason
about in tests.
"""

from __future__ import annotations

from typing import Iterator, List, Optional, Union

__all__ = ["Rope"]

# Maximum allowed height before a mutation triggers a rebuild. Small enough
# that lookups stay logarithmic, large enough that a few inserts in a row do
# not repeatedly pay the rebuild cost.
_MAX_HEIGHT = 32


class Rope:
    """A balanced tree of string chunks.

    The rope is immutable from the caller's point of view in the sense that
    every mutating method returns a new ``Rope``. Internally the tree is built
    from leaf chunks and rebalanced after any operation that would make it too
    tall.

    >>> r = Rope("hello world")
    >>> r.insert(5, ",").text()
    'hello, world'
    >>> r.delete(5, 6).text()
    'helloworld'
    """

    __slots__ = ("_left", "_right", "_value", "_length", "_height")

    def __init__(self, text: str = "") -> None:
        if not isinstance(text, str):
            raise TypeError("Rope expects a str, got %r" % (type(text).__name__,))
        # A leaf node stores the whole string in ``_value``; internal nodes have
        # ``_value is None`` and split the contents between ``_left`` and
        # ``_right``. ``_length`` is cached so ``len`` is O(1).
        self._left: Optional[Rope] = None
        self._right: Optional[Rope] = None
        self._value: Optional[str] = text
        self._length = len(text)
        self._height = 1 if text else 0

    # ------------------------------------------------------------------
    # Construction helpers
    # ------------------------------------------------------------------

    @classmethod
    def _from_leaves(cls, leaves: List[str]) -> "Rope":
        """Build a balanced tree from a list of leaf strings.

        ``leaves`` must be non-empty and every element must be a non-empty
        string; the caller is responsible for filtering empties. A balanced
        tree is built by bisecting the list recursively, which yields height
        O(log n).
        """
        if not leaves:
            return cls("")
        if len(leaves) == 1:
            return cls(leaves[0])
        mid = len(leaves) // 2
        node = cls.__new__(cls)
        node._left = cls._from_leaves(leaves[:mid])
        node._right = cls._from_leaves(leaves[mid:])
        node._value = None
        node._length = node._left._length + node._right._length
        node._height = 1 + max(node._left._height, node._right._height)
        return node

    @classmethod
    def _concat(cls, left: "Rope", right: "Rope") -> "Rope":
        """Join two ropes, flattening leaves and rebuilding if too tall."""
        if left._length == 0:
            return right
        if right._length == 0:
            return left
        node = cls.__new__(cls)
        node._left = left
        node._right = right
        node._value = None
        node._length = left._length + right._length
        node._height = 1 + max(left._height, right._height)
        if node._height > _MAX_HEIGHT:
            return cls._from_leaves(list(node._iter_leaves()))
        return node

    # ------------------------------------------------------------------
    # Traversal helpers
    # ------------------------------------------------------------------

    def _iter_leaves(self) -> Iterator[str]:
        """Yield non-empty leaf strings in order."""
        stack: List[Rope] = [self]
        while stack:
            node = stack.pop()
            if node._value is not None:
                if node._value:
                    yield node._value
            else:
                # Push right first so left is processed first (LIFO).
                if node._right is not None:
                    stack.append(node._right)
                if node._left is not None:
                    stack.append(node._left)

    def _collect_leaves(self) -> List[str]:
        """Return non-empty leaves in order as a fresh list."""
        return list(self._iter_leaves())

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def __len__(self) -> int:
        return self._length

    def __bool__(self) -> bool:
        return self._length > 0

    def __str__(self) -> str:
        return "".join(self._iter_leaves())

    def __repr__(self) -> str:
        return "Rope(%r)" % (str(self),)

    def __eq__(self, other: object) -> bool:
        if isinstance(other, Rope):
            return str(self) == str(other)
        if isinstance(other, str):
            return str(self) == other
        return NotImplemented

    def __hash__(self) -> int:
        # Hashing a rope hashes its flattened text; mutable-looking objects
        # that compare equal to a str should hash like that str.
        return hash(str(self))

    def text(self) -> str:
        """Return the rope's contents as a plain ``str``.

        This is O(n) in the length of the rope. Callers who need to inspect
        many positions should use :meth:`index` or slice with ``[]`` instead.
        """
        return str(self)

    def index(self, i: int) -> str:
        """Return the character at position ``i``.

        Supports negative indices in the Python style. Raises ``IndexError``
        for out-of-range positions.
        """
        if i < 0:
            i += self._length
        if i < 0 or i >= self._length:
            raise IndexError("rope index out of range")
        node = self
        while node._value is None:
            left_len = node._left._length if node._left is not None else 0
            if i < left_len:
                node = node._left  # type: ignore[assignment]
            else:
                i -= left_len
                node = node._right  # type: ignore[assignment]
        return node._value[i]  # type: ignore[index]

    def __getitem__(self, key: Union[int, slice]) -> Union[str, "Rope"]:
        if isinstance(key, slice):
            start, stop, step = key.indices(self._length)
            if step == 1:
                return self._slice(start, stop)
            # General slices fall back to flattening; this is rare enough that
            # the O(n) cost is acceptable and keeps the tree code small.
            return Rope(str(self)[key])
        if isinstance(key, int):
            return self.index(key)
        raise TypeError("rope indices must be integers or slices")

    def _slice(self, start: int, stop: int) -> "Rope":
        """Return a rope covering ``[start, stop)``.

        Implemented by rebuilding from the relevant substring of each leaf.
        This is O(n) in the size of the slice, which is the same order as
        flattening, but avoids materialising the whole rope when only a small
        window is needed.
        """
        if start >= stop:
            return Rope("")
        pieces: List[str] = []
        pos = 0
        for leaf in self._iter_leaves():
            leaf_end = pos + len(leaf)
            if leaf_end <= start:
                pos = leaf_end
                continue
            if pos >= stop:
                break
            local_start = max(0, start - pos)
            local_stop = min(len(leaf), stop - pos)
            if local_start < local_stop:
                pieces.append(leaf[local_start:local_stop])
            pos = leaf_end
        return Rope._from_leaves(pieces)

    def insert(self, index: int, text: str) -> "Rope":
        """Return a new rope with ``text`` inserted at ``index``.

        ``index`` may be any value in ``[0, len(self)]``; negative indices
        count from the end, and values beyond the bounds are clamped to the
        nearest end. The original rope is not modified.
        """
        if not isinstance(text, str):
            raise TypeError("insert expects a str, got %r" % (type(text).__name__,))
        if index < 0:
            index = max(0, self._length + index)
        if index > self._length:
            index = self._length
        if not text:
            return self
        if index == 0:
            return Rope._concat(Rope(text), self)
        if index == self._length:
            return Rope._concat(self, Rope(text))
        left = self._slice(0, index)
        right = self._slice(index, self._length)
        return Rope._concat(Rope._concat(left, Rope(text)), right)

    def delete(self, start: int, end: int) -> "Rope":
        """Return a new rope with characters in ``[start, end)`` removed.

        Negative indices count from the end. Bounds are clamped to the rope
        length, and an empty range returns the rope unchanged.
        """
        n = self._length
        if start < 0:
            start = max(0, n + start)
        if end < 0:
            end = max(0, n + end)
        if start < 0:
            start = 0
        if end > n:
            end = n
        if start >= end:
            return self
        if start == 0 and end == n:
            return Rope("")
        left = self._slice(0, start)
        right = self._slice(end, n)
        return Rope._concat(left, right)

    def split(self, index: int) -> tuple:
        """Split the rope into two ropes at ``index``.

        Returns ``(left, right)`` where ``left`` covers ``[0, index)`` and
        ``right`` covers ``[index, len(self))``. Negative indices count from
        the end and out-of-range values are clamped.
        """
        n = self._length
        if index < 0:
            index = max(0, n + index)
        if index > n:
            index = n
        return (self._slice(0, index), self._slice(index, n))

    def concat(self, other: "Rope") -> "Rope":
        """Return a new rope that is ``self`` followed by ``other``.

        ``other`` may be a ``Rope`` or a ``str``.
        """
        if isinstance(other, str):
            other = Rope(other)
        if not isinstance(other, Rope):
            raise TypeError("concat expects a Rope or str")
        return Rope._concat(self, other)

    def find(self, substring: str, start: int = 0) -> int:
        """Return the lowest index where ``substring`` is found, or -1.

        ``start`` is clamped to the rope bounds. An empty ``substring`` is
        reported at ``start`` when ``start <= len(self)``, matching ``str.find``.
        """
        if not isinstance(substring, str):
            raise TypeError("find expects a str")
        n = self._length
        if start < 0:
            start = 0
        if start > n:
            return -1
        if substring == "":
            return start
        haystack = str(self)
        return haystack.find(substring, start)

    def height(self) -> int:
        """Return the height of the underlying tree.

        A rope with no characters has height 0; a rope with characters but no
        splits has height 1. Exposed mainly so tests can assert that repeated
        mutations keep the tree balanced.
        """
        return self._height

    def __iter__(self) -> Iterator[str]:
        """Iterate over characters in order."""
        for leaf in self._iter_leaves():
            for ch in leaf:
                yield ch
