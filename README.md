# iana_media_type_registry_tools

Look up and validate MIME types against a small bundled subset of the IANA
media type registry, and map them to file extensions.

```python
from iana_media_type_registry_tools import DEFAULT_REGISTRY, UnknownMediaTypeError

DEFAULT_REGISTRY.is_registered("application/json")
# True

DEFAULT_REGISTRY.extensions_for("text/plain; charset=utf-8")
# ('text', 'txt')

DEFAULT_REGISTRY.media_types_for_extension(".JSON")
# ('application/json',)

try:
    DEFAULT_REGISTRY.lookup("application/does-not-exist")
except UnknownMediaTypeError:
    pass
```

## Why this exists

Applications frequently need to answer two questions: "is this media type
one I recognise?" and "what file extensions belong to it?". Pulling the full
IANA registry into a package is heavy, and fetching it at runtime breaks in
offline environments. This library bundles a curated subset as data so that
lookups work with zero dependencies and no network access. The trade-off is
coverage: the bundled set is intentionally small. When you need more, build a
`MediaTypeRegistry` with your own mapping; the bundled one is just the default.

## API

- `MediaType` — frozen dataclass with `type`, `subtype`, `parameters`,
  an `essence` property, and a `__str__` that round-trips parameters.
- `parse_media_type(value)` — parse a string into a `MediaType`. Raises
  `InvalidMediaTypeError` on malformed input.
- `normalize_media_type(value)` — return the lowercase `type/subtype` form
  with parameters dropped.
- `MediaTypeRegistry` — a lookup table. Methods: `lookup`, `is_registered`,
  `extensions_for`, `media_types_for_extension`, `media_types`. Supports
  `in` and `len`.
- `DEFAULT_REGISTRY` — a `MediaTypeRegistry` preloaded with the bundled
  subset.
- `InvalidMediaTypeError`, `UnknownMediaTypeError` — raised for malformed
  and unregistered media types respectively.

## Awkward edge

An extension can map to more than one media type. The bundled registry does
not contain such a case, but `media_types_for_extension` returns a tuple
precisely so custom registries can express ambiguity. The order of that
tuple follows the insertion order of the registry mapping, which is stable
for a given `MediaTypeRegistry` instance.

## Performance

The window keeps a bounded buffer, so `push` is constant time and memory does not
grow with the length of the stream. `peak` and `trough` are linear in the window
size, which is the trade that keeps `push` cheap.

## Design notes

The window stores values eagerly rather than keeping running aggregates. Running
sums drift with floating point over long streams, and recomputing from a small
buffer is cheap enough that the drift is not worth the speed.

