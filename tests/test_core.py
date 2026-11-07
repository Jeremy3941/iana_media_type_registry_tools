import unittest

from iana_media_type_registry_tools import (
    DEFAULT_REGISTRY,
    InvalidMediaTypeError,
    MediaType,
    MediaTypeRegistry,
    UnknownMediaTypeError,
    normalize_media_type,
    parse_media_type,
)


class ParseMediaTypeTests(unittest.TestCase):
    def test_parses_simple_type(self):
        parsed = parse_media_type("text/plain")
        self.assertEqual(parsed.type, "text")
        self.assertEqual(parsed.subtype, "plain")
        self.assertEqual(parsed.parameters, ())

    def test_lowercases_type_and_subtype(self):
        parsed = parse_media_type("TEXT/Plain")
        self.assertEqual(parsed.essence, "text/plain")

    def test_preserves_parameter_case(self):
        parsed = parse_media_type("text/plain; Charset=UTF-8")
        self.assertEqual(parsed.parameters, (("Charset", "UTF-8"),))

    def test_multiple_parameters(self):
        parsed = parse_media_type("text/plain; charset=utf-8; boundary=xyz")
        self.assertEqual(
            parsed.parameters,
            (("charset", "utf-8"), ("boundary", "xyz")),
        )

    def test_str_round_trip_with_parameters(self):
        parsed = parse_media_type("text/plain; charset=utf-8")
        self.assertEqual(str(parsed), "text/plain; charset=utf-8")

    def test_rejects_missing_slash(self):
        with self.assertRaises(InvalidMediaTypeError):
            parse_media_type("textplain")

    def test_rejects_multiple_slashes(self):
        with self.assertRaises(InvalidMediaTypeError):
            parse_media_type("text/plain/extra")

    def test_rejects_empty_type(self):
        with self.assertRaises(InvalidMediaTypeError):
            parse_media_type("/plain")

    def test_rejects_empty_subtype(self):
        with self.assertRaises(InvalidMediaTypeError):
            parse_media_type("text/")

    def test_rejects_parameter_without_equals(self):
        with self.assertRaises(InvalidMediaTypeError):
            parse_media_type("text/plain; charset")

    def test_rejects_non_string(self):
        with self.assertRaises(InvalidMediaTypeError):
            parse_media_type(None)  # type: ignore[arg-type]

    def test_ignores_empty_parameter_segments(self):
        parsed = parse_media_type("text/plain; ; charset=utf-8")
        self.assertEqual(parsed.parameters, (("charset", "utf-8"),))


class NormalizeMediaTypeTests(unittest.TestCase):
    def test_drops_parameters(self):
        self.assertEqual(
            normalize_media_type("text/plain; charset=utf-8"), "text/plain"
        )

    def test_lowercases(self):
        self.assertEqual(normalize_media_type("IMAGE/PNG"), "image/png")


class RegistryLookupTests(unittest.TestCase):
    def test_contains_registered(self):
        self.assertIn("application/json", DEFAULT_REGISTRY)

    def test_contains_is_case_insensitive(self):
        self.assertIn("Application/JSON", DEFAULT_REGISTRY)

    def test_contains_rejects_malformed(self):
        self.assertNotIn("not a media type", DEFAULT_REGISTRY)

    def test_contains_rejects_non_string(self):
        self.assertNotIn(123, DEFAULT_REGISTRY)

    def test_len_matches_bundled_entries(self):
        self.assertEqual(len(DEFAULT_REGISTRY), 24)

    def test_lookup_returns_media_type(self):
        result = DEFAULT_REGISTRY.lookup("application/json")
        self.assertIsInstance(result, MediaType)
        self.assertEqual(result.essence, "application/json")

    def test_lookup_rejects_unknown(self):
        with self.assertRaises(UnknownMediaTypeError):
            DEFAULT_REGISTRY.lookup("application/does-not-exist")

    def test_lookup_propagates_parse_errors(self):
        with self.assertRaises(InvalidMediaTypeError):
            DEFAULT_REGISTRY.lookup("nonsense")

    def test_is_registered_true(self):
        self.assertTrue(DEFAULT_REGISTRY.is_registered("text/html"))

    def test_is_registered_false_for_unknown(self):
        self.assertFalse(DEFAULT_REGISTRY.is_registered("text/nope"))

    def test_is_registered_false_for_malformed(self):
        self.assertFalse(DEFAULT_REGISTRY.is_registered("text"))

    def test_extensions_for_sorted(self):
        self.assertEqual(
            DEFAULT_REGISTRY.extensions_for("image/jpeg"), ("jpeg", "jpg")
        )

    def test_extensions_for_accepts_parameters(self):
        self.assertEqual(
            DEFAULT_REGISTRY.extensions_for("text/plain; charset=utf-8"),
            ("text", "txt"),
        )

    def test_extensions_for_unknown_raises(self):
        with self.assertRaises(UnknownMediaTypeError):
            DEFAULT_REGISTRY.extensions_for("application/unknown")

    def test_media_types_for_extension(self):
        self.assertEqual(
            DEFAULT_REGISTRY.media_types_for_extension("json"),
            ("application/json",),
        )

    def test_media_types_for_extension_accepts_dot(self):
        self.assertEqual(
            DEFAULT_REGISTRY.media_types_for_extension(".JSON"),
            ("application/json",),
        )

    def test_media_types_for_extension_unknown_returns_empty(self):
        self.assertEqual(
            DEFAULT_REGISTRY.media_types_for_extension("nope"), ()
        )

    def test_media_types_for_extension_non_string(self):
        self.assertEqual(DEFAULT_REGISTRY.media_types_for_extension(None), ())  # type: ignore[arg-type]

    def test_media_types_sorted(self):
        values = DEFAULT_REGISTRY.media_types()
        self.assertEqual(values, tuple(sorted(values)))
        self.assertIn("application/json", values)


class CustomRegistryTests(unittest.TestCase):
    def test_custom_registry_uses_supplied_entries(self):
        registry = MediaTypeRegistry({"application/x-example": ["ex"]})
        self.assertEqual(len(registry), 1)
        self.assertIn("application/x-example", registry)
        self.assertEqual(registry.extensions_for("application/x-example"), ("ex",))

    def test_custom_registry_does_not_include_bundled(self):
        registry = MediaTypeRegistry({"application/x-example": ["ex"]})
        self.assertNotIn("application/json", registry)

    def test_custom_registry_normalizes_keys(self):
        registry = MediaTypeRegistry({"Application/X-Example": [".EX"]})
        self.assertIn("application/x-example", registry)
        self.assertEqual(registry.extensions_for("application/x-example"), ("ex",))

    def test_extension_index_is_deterministic(self):
        registry = MediaTypeRegistry(
            {
                "audio/ogg": ["ogg"],
                "video/ogg": ["ogg"],
            }
        )
        self.assertEqual(
            registry.media_types_for_extension("ogg"),
            ("audio/ogg", "video/ogg"),
        )


if __name__ == "__main__":
    unittest.main()
