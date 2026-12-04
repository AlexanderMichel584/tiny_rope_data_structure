# tiny_rope_data_structure

Stores and edits long strings as a balanced tree of substrings.

```python
from tiny_rope_data_structure import Rope

r = Rope("hello world")
r = r.insert(5, ",")
print(r.text())        # 'hello, world'
r = r.delete(0, 1)
print(r[0:5])          # Rope('ello,')
print(r.find("world")) # 6
```

## Why this exists

Python's built-in `str` is immutable, so inserting a character in the middle of
a very long string copies the whole thing. A rope avoids that copy by keeping
the text in a tree of chunks and only touching the path from the root to the
edit site. The trade-off is that a rope is heavier per character and slower to
flatten than a plain `str`, so it only pays off when the string is large and the
edits are frequent. This library keeps the tree balanced by rebuilding it from
its leaves whenever a mutation pushes the height past a small constant, which
keeps lookups logarithmic without the complexity of a full AVL implementation.

## API

The package exports a single class, `Rope`.

- `Rope(text: str = "")` — build a rope from a string.
- `len(rope)` — number of characters.
- `str(rope)` / `rope.text()` — flatten to a plain string.
- `rope[i]` — character at index `i` (negative indices allowed).
- `rope[a:b]` — slice returning a new `Rope` (step 1) or a `Rope` built from
the general slice result.
- `rope.insert(index, text)` — new rope with `text` inserted; returns a new
`Rope` and leaves the original unchanged.
- `rope.delete(start, end)` — new rope with `[start, end)` removed.
- `rope.split(index)` — `(left, right)` pair of ropes.
- `rope.concat(other)` — new rope followed by another `Rope` or `str`.
- `rope.find(substring, start=0)` — index of the first occurrence, or `-1`.
- `rope.height()` — height of the underlying tree; useful for checking that
repeated edits stay balanced.

## Edge cases

All mutating methods return a new `Rope`; the original is never modified.
Negative indices are accepted by `index`, `insert`, `delete`, and `split` and
count from the end, matching Python's `str` conventions. Out-of-range indices
are clamped for `insert`, `delete`, and `split`, but raise `IndexError` for
`index` and `__getitem__`. An empty insertion or an empty deletion range
returns the same `Rope` object rather than a copy.

One consequence of the rebuild-on-mutation strategy is that `height()` is not
guaranteed to be exactly `ceil(log2(n))`; it is only guaranteed to stay below a
small constant. Tests assert that bound rather than an exact value.
