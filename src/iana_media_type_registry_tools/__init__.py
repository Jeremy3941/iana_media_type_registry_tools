"""Public API for iana_media_type_registry_tools.

This module re-exports the small, dependency-free surface used to look up
media types in a bundled IANA registry subset and to map them to file
extensions. See ``core`` for the implementation.
"""

from .core import (
    MediaType,
    MediaTypeRegistry,
    InvalidMediaTypeError,
    UnknownMediaTypeError,
    parse_media_type,
    normalize_media_type,
    DEFAULT_REGISTRY,
)

__all__ = [
    "MediaType",
    "MediaTypeRegistry",
    "InvalidMediaTypeError",
    "UnknownMediaTypeError",
    "parse_media_type",
    "normalize_media_type",
    "DEFAULT_REGISTRY",
]
