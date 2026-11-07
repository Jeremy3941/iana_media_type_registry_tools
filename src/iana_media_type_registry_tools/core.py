"""Core registry logic for IANA media type lookups.

Design choice: the library bundles a small, curated subset of the IANA
media type registry rather than downloading it. This keeps the package
usable offline and in test containers with no network access. The trade-off
is that the registry is not exhaustive; callers can supply their own
registry via ``MediaTypeRegistry`` when they need broader coverage.

Media type comparison is case-insensitive for both the type and subtype,
which matches the IANA registry's own guidance. Parameters are preserved
verbatim, because the registry does not define canonical parameter values.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, Iterable, List, Mapping, Optional, Sequence, Tuple


class InvalidMediaTypeError(ValueError):
    """Raised when a string cannot be parsed as a media type."""


class UnknownMediaTypeError(KeyError):
    """Raised when a media type is not present in the registry."""


@dataclass(frozen=True)
class MediaType:
    """A parsed media type.

    ``type`` and ``subtype`` are stored lowercase because the registry treats
    them case-insensitively. ``parameters`` preserves the original spelling
    of parameter names and values, since parameters are opaque to the registry.
    """

    type: str
    subtype: str
    parameters: Tuple[Tuple[str, str], ...] = field(default_factory=tuple)

    @property
    def essence(self) -> str:
        """Return the ``type/subtype`` form without parameters."""
        return f"{self.type}/{self.subtype}"

    def __str__(self) -> str:
        if not self.parameters:
            return self.essence
        params = "; ".join(f"{k}={v}" for k, v in self.parameters)
        return f"{self.essence}; {params}"


# Token characters allowed by RFC 6838 for type and subtype names.
# We accept the broader RFC 7230 token set because real-world media types
# (e.g. ``application/vnd.api+json``) use ``+`` and ``.``.
_TOKEN_CHARS = set(
    "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"
    "!#$%&'*+-.^_`|~"
)


def _is_token(value: str) -> bool:
    return bool(value) and all(ch in _TOKEN_CHARS for ch in value)


def parse_media_type(value: str) -> MediaType:
    """Parse a media type string into a :class:`MediaType`.

    The parser is deliberately strict: a media type must contain exactly one
    ``/`` separating the type and subtype, and each part must be a valid token.
    Parameters are split on ``;`` and must be ``name=value`` pairs. Quoted
    parameter values are not supported because the bundled registry does not
    use them and supporting them would require a full RFC 7231 parser.

    Raises :class:`InvalidMediaTypeError` for malformed input.
    """
    if not isinstance(value, str):
        raise InvalidMediaTypeError("media type must be a string")

    parts = value.split(";")
    essence = parts[0].strip()
    if essence.count("/") != 1:
        raise InvalidMediaTypeError(
            f"media type must contain exactly one '/': {value!r}"
        )
    type_part, subtype_part = essence.split("/", 1)
    type_part = type_part.strip().lower()
    subtype_part = subtype_part.strip().lower()
    if not _is_token(type_part) or not _is_token(subtype_part):
        raise InvalidMediaTypeError(f"invalid type or subtype in {value!r}")

    parameters: List[Tuple[str, str]] = []
    for raw in parts[1:]:
        raw = raw.strip()
        if not raw:
            continue
        if "=" not in raw:
            raise InvalidMediaTypeError(
                f"parameter missing '=' in {value!r}: {raw!r}"
            )
        name, param_value = raw.split("=", 1)
        name = name.strip()
        param_value = param_value.strip()
        if not _is_token(name):
            raise InvalidMediaTypeError(
                f"invalid parameter name in {value!r}: {name!r}"
            )
        parameters.append((name, param_value))

    return MediaType(type=type_part, subtype=subtype_part, parameters=tuple(parameters))


def normalize_media_type(value: str) -> str:
    """Return the canonical lowercase ``type/subtype`` for a media type.

    Parameters are dropped. This is the form used as a registry key.
    """
    return parse_media_type(value).essence


# Bundled subset of the IANA media type registry. Each entry maps a canonical
# ``type/subtype`` key to the list of file extensions commonly associated with
# it. Extensions are stored without a leading dot and in lowercase.
_BUNDLED_REGISTRY: Dict[str, Tuple[str, ...]] = {
    "application/json": ("json",),
    "application/ld+json": ("jsonld",),
    "application/pdf": ("pdf",),
    "application/xml": ("xml",),
    "application/zip": ("zip",),
    "application/gzip": ("gz",),
    "application/octet-stream": ("bin",),
    "application/javascript": ("js", "mjs"),
    "application/wasm": ("wasm",),
    "application/x-www-form-urlencoded": (),
    "audio/mpeg": ("mp3",),
    "audio/ogg": ("ogg", "oga"),
    "image/gif": ("gif",),
    "image/jpeg": ("jpg", "jpeg"),
    "image/png": ("png",),
    "image/svg+xml": ("svg",),
    "image/webp": ("webp",),
    "text/css": ("css",),
    "text/csv": ("csv",),
    "text/html": ("html", "htm"),
    "text/plain": ("txt", "text"),
    "text/markdown": ("md", "markdown"),
    "video/mp4": ("mp4", "m4v"),
    "video/webm": ("webm",),
}


def _build_extension_index(
    registry: Mapping[str, Sequence[str]]
) -> Dict[str, Tuple[str, ...]]:
    """Invert the registry into an extension -> media types index.

    A single extension can map to several media types (for example ``ogg``
    can be either audio or video), so the index stores tuples. The order of
    media types for a given extension follows the insertion order of the
    registry, which makes the result deterministic.
    """
    index: Dict[str, List[str]] = {}
    for media_type, extensions in registry.items():
        for ext in extensions:
            normalized = ext.lower().lstrip(".")
            index.setdefault(normalized, []).append(media_type)
    return {ext: tuple(types) for ext, types in index.items()}


class MediaTypeRegistry:
    """A lookup table for media types and their file extensions.

    The default instance is exposed as :data:`DEFAULT_REGISTRY`. Construct a
    custom registry when you need a different bundled dataset, for example
    in tests or when extending the subset shipped with the package.
    """

    def __init__(self, entries: Optional[Mapping[str, Iterable[str]]] = None) -> None:
        source = _BUNDLED_REGISTRY if entries is None else entries
        self._entries: Dict[str, Tuple[str, ...]] = {}
        for key, extensions in source.items():
            canonical = normalize_media_type(key)
            self._entries[canonical] = tuple(
                ext.lower().lstrip(".") for ext in extensions
            )
        self._extension_index = _build_extension_index(self._entries)

    def __contains__(self, value: object) -> bool:
        if not isinstance(value, str):
            return False
        try:
            return normalize_media_type(value) in self._entries
        except InvalidMediaTypeError:
            return False

    def __len__(self) -> int:
        return len(self._entries)

    def lookup(self, value: str) -> MediaType:
        """Return the parsed media type if it is registered.

        Raises :class:`UnknownMediaTypeError` if the media type is well-formed
        but not in the registry, and :class:`InvalidMediaTypeError` if it is
        malformed.
        """
        parsed = parse_media_type(value)
        if parsed.essence not in self._entries:
            raise UnknownMediaTypeError(value)
        return parsed

    def is_registered(self, value: str) -> bool:
        """Return True if ``value`` is a well-formed, registered media type."""
        try:
            return normalize_media_type(value) in self._entries
        except InvalidMediaTypeError:
            return False

    def extensions_for(self, value: str) -> Tuple[str, ...]:
        """Return the file extensions associated with a media type.

        The returned tuple is sorted for stability. Raise
        :class:`UnknownMediaTypeError` for unregistered media types.
        """
        parsed = self.lookup(value)
        return tuple(sorted(self._entries[parsed.essence]))

    def media_types_for_extension(self, extension: str) -> Tuple[str, ...]:
        """Return the media types associated with a file extension.

        The leading dot is optional and the comparison is case-insensitive.
        Return an empty tuple when the extension is unknown; that is a normal
        lookup miss, not an error.
        """
        if not isinstance(extension, str):
            return ()
        key = extension.lower().lstrip(".")
        return self._extension_index.get(key, ())

    def media_types(self) -> Tuple[str, ...]:
        """Return all registered media types in sorted order."""
        return tuple(sorted(self._entries))


DEFAULT_REGISTRY = MediaTypeRegistry()
