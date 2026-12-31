"""Formal tests for the article format defined in README.md.

Expectations come from the format definition, not validator output.
Each test builds its own fixture tree in a temporary directory.
"""

import copy
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
import validate_articles

# Baseline valid original article entry per README.md
VALID_ENTRY = {
    "file": "prime-number.md",
    "title": "Prime number",
    "lang": "en",
    "author": "mathpedia-test contributors",
    "source": "original",
    "license": "CC-BY-4.0",
    "attribution": "mathpedia-test contributors, CC-BY-4.0",
    "retrieved": None,
    "notes": "",
}

VALID_BODY = "# Prime number\n\nA prime number is an integer greater than 1.\n"


class ArticleFormatTest(unittest.TestCase):
    """Fixture builder plus one rule per test."""

    def build(self, entries, files):
        """Write a fixture repo; return its root path."""
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        articles = root / "articles"
        articles.mkdir()
        manifest = {"format": "mathpedia-test-sources/1", "sources": entries}
        (articles / "sources.json").write_text(
            json.dumps(manifest, indent=2) + "\n", encoding="utf-8"
        )
        for name, content in files.items():
            if isinstance(content, bytes):
                (articles / name).write_bytes(content)
            else:
                (articles / name).write_text(content, encoding="utf-8")
        return root

    def errors(self, entries, files):
        """Validate a fixture and return its error list."""
        return validate_articles.validate(self.build(entries, files))

    def build_raw(self, manifest_text, files):
        """Write a fixture with a literal manifest; return its root."""
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        articles = root / "articles"
        articles.mkdir()
        if isinstance(manifest_text, bytes):
            (articles / "sources.json").write_bytes(manifest_text)
        else:
            (articles / "sources.json").write_text(manifest_text, encoding="utf-8")
        for name, content in files.items():
            if content is None:
                (articles / name).mkdir()
            elif isinstance(content, bytes):
                (articles / name).write_bytes(content)
            else:
                (articles / name).write_text(content, encoding="utf-8")
        return root

    def entry(self, **overrides):
        """Copy the baseline entry with field overrides."""
        entry = copy.deepcopy(VALID_ENTRY)
        entry.update(overrides)
        return entry

    # Valid fixtures pass

    def test_empty_repository_is_valid(self):
        self.assertEqual(self.errors([], {}), [])

    def test_original_article_is_valid(self):
        errors = self.errors([self.entry()], {"prime-number.md": VALID_BODY})
        self.assertEqual(errors, [])

    def test_external_cc0_article_is_valid(self):
        entry = self.entry(
            source="https://example.org/prime-number",
            license="CC0-1.0",
            retrieved="2026-12-31",
        )
        errors = self.errors([entry], {"prime-number.md": VALID_BODY})
        self.assertEqual(errors, [])

    def test_same_title_in_different_languages_is_valid(self):
        ja = self.entry(file="sosu.md", lang="ja")
        files = {"prime-number.md": VALID_BODY, "sosu.md": VALID_BODY}
        self.assertEqual(self.errors([self.entry(), ja], files), [])

    # Provenance correspondence

    def test_article_without_entry_is_rejected(self):
        errors = self.errors([], {"prime-number.md": VALID_BODY})
        self.assertTrue(any("no provenance entry" in e for e in errors))

    def test_entry_without_file_is_rejected(self):
        errors = self.errors([self.entry()], {})
        self.assertTrue(any("missing file" in e for e in errors))

    def test_duplicate_entry_is_rejected(self):
        errors = self.errors(
            [self.entry(), self.entry()], {"prime-number.md": VALID_BODY}
        )
        self.assertTrue(any("duplicate entry" in e for e in errors))

    def test_duplicate_title_same_language_is_rejected(self):
        other = self.entry(file="prime.md")
        files = {"prime-number.md": VALID_BODY, "prime.md": VALID_BODY}
        errors = self.errors([self.entry(), other], files)
        self.assertTrue(any("duplicate title" in e for e in errors))

    # Manifest field rules

    def test_missing_field_is_rejected(self):
        entry = self.entry()
        del entry["attribution"]
        errors = self.errors([entry], {"prime-number.md": VALID_BODY})
        self.assertTrue(any("fields must be exactly" in e for e in errors))

    def test_extra_field_is_rejected(self):
        entry = self.entry(msc="11A41")
        errors = self.errors([entry], {"prime-number.md": VALID_BODY})
        self.assertTrue(any("fields must be exactly" in e for e in errors))

    def test_non_slug_file_name_is_rejected(self):
        entry = self.entry(file="Prime Number.md")
        errors = self.errors([entry], {"Prime Number.md": VALID_BODY})
        self.assertTrue(any("slug" in e for e in errors))

    def test_empty_attribution_is_rejected(self):
        entry = self.entry(attribution="  ")
        errors = self.errors([entry], {"prime-number.md": VALID_BODY})
        self.assertTrue(any("attribution" in e for e in errors))

    def test_share_alike_license_is_rejected(self):
        entry = self.entry(license="CC-BY-SA-3.0")
        errors = self.errors([entry], {"prime-number.md": VALID_BODY})
        self.assertTrue(any("license" in e for e in errors))

    def test_bad_language_tag_is_rejected(self):
        entry = self.entry(lang="English")
        errors = self.errors([entry], {"prime-number.md": VALID_BODY})
        self.assertTrue(any("lang" in e for e in errors))

    def test_original_with_retrieved_date_is_rejected(self):
        entry = self.entry(retrieved="2026-12-31")
        errors = self.errors([entry], {"prime-number.md": VALID_BODY})
        self.assertTrue(any("retrieved null" in e for e in errors))

    def test_external_without_retrieved_date_is_rejected(self):
        entry = self.entry(source="https://example.org/prime-number")
        errors = self.errors([entry], {"prime-number.md": VALID_BODY})
        self.assertTrue(any("retrieved" in e for e in errors))

    def test_external_with_impossible_date_is_rejected(self):
        entry = self.entry(
            source="https://example.org/prime-number", retrieved="2026-02-30"
        )
        errors = self.errors([entry], {"prime-number.md": VALID_BODY})
        self.assertTrue(any("retrieved" in e for e in errors))

    def test_non_https_source_is_rejected(self):
        entry = self.entry(
            source="http://example.org/prime-number", retrieved="2026-12-31"
        )
        errors = self.errors([entry], {"prime-number.md": VALID_BODY})
        self.assertTrue(any("source" in e for e in errors))

    def test_non_string_notes_is_rejected(self):
        entry = self.entry(notes=None)
        errors = self.errors([entry], {"prime-number.md": VALID_BODY})
        self.assertTrue(any("notes" in e for e in errors))

    # Canonical manifest form

    def test_doubled_hyphen_slug_is_rejected(self):
        entry = self.entry(file="prime--number.md")
        errors = self.errors([entry], {"prime--number.md": VALID_BODY})
        self.assertTrue(any("slug" in e for e in errors))

    def test_trailing_hyphen_slug_is_rejected(self):
        entry = self.entry(file="prime-.md")
        errors = self.errors([entry], {"prime-.md": VALID_BODY})
        self.assertTrue(any("slug" in e for e in errors))

    def test_padded_author_is_rejected(self):
        errors = self.errors(
            [self.entry(author=" contributors ")], {"prime-number.md": VALID_BODY}
        )
        self.assertTrue(any("author" in e for e in errors))

    def test_control_character_in_title_is_rejected(self):
        entry = self.entry(title="Prime\nnumber")
        errors = self.errors([entry], {"prime-number.md": VALID_BODY})
        self.assertTrue(any("title" in e and "control" in e for e in errors))

    def test_padded_notes_are_rejected(self):
        errors = self.errors(
            [self.entry(notes=" note")], {"prime-number.md": VALID_BODY}
        )
        self.assertTrue(any("notes" in e for e in errors))

    def test_non_string_title_does_not_crash(self):
        errors = self.errors(
            [self.entry(title=["Prime number"])], {"prime-number.md": VALID_BODY}
        )
        self.assertTrue(any("title" in e for e in errors))

    def test_non_string_license_does_not_crash(self):
        errors = self.errors(
            [self.entry(license=["CC-BY-4.0"])], {"prime-number.md": VALID_BODY}
        )
        self.assertTrue(any("license" in e for e in errors))

    def test_unsorted_entries_are_rejected(self):
        ja = self.entry(file="aaa.md", title="Other", lang="ja")
        files = {"prime-number.md": VALID_BODY, "aaa.md": "# Other\n\nBody.\n"}
        errors = self.errors([self.entry(), ja], files)
        self.assertTrue(any("sorted by file" in e for e in errors))

    def test_duplicate_title_language_tag_case_is_rejected(self):
        other = self.entry(file="prime.md", lang="en-US")
        first = self.entry(lang="en-us")
        files = {"prime-number.md": VALID_BODY, "prime.md": VALID_BODY}
        errors = self.errors([first, other], files)
        self.assertTrue(any("duplicate title" in e for e in errors))

    # Canonical language tags and title identity

    def test_canonical_language_tags_are_valid(self):
        for lang in ("en", "ja", "zh-Hant", "zh-Hant-TW", "es-419",
                     "de-CH-1901", "sl-rozaj-biske"):
            with self.subTest(lang=lang):
                errors = self.errors(
                    [self.entry(lang=lang)], {"prime-number.md": VALID_BODY}
                )
                self.assertEqual(errors, [])

    def test_noncanonical_language_tag_case_is_rejected(self):
        for lang in ("EN", "en-us", "en-Us", "zh-hant", "zh-HANT"):
            with self.subTest(lang=lang):
                errors = self.errors(
                    [self.entry(lang=lang)], {"prime-number.md": VALID_BODY}
                )
                self.assertTrue(any("canonical language tag" in e for e in errors))

    def test_unadmitted_language_subtags_are_rejected(self):
        for lang in ("zh-cmn", "de-DE-u-co-phonebk", "en-x-private",
                     "i-klingon", "en-1", "en--US"):
            with self.subTest(lang=lang):
                errors = self.errors(
                    [self.entry(lang=lang)], {"prime-number.md": VALID_BODY}
                )
                self.assertTrue(any("canonical language tag" in e for e in errors))

    def test_duplicate_variant_subtag_is_rejected(self):
        errors = self.errors(
            [self.entry(lang="sl-rozaj-rozaj")],
            {"prime-number.md": VALID_BODY},
        )
        self.assertTrue(any("variant" in e for e in errors))

    def test_duplicate_title_case_is_rejected(self):
        other = self.entry(file="prime.md", title="PRIME NUMBER")
        files = {
            "prime-number.md": VALID_BODY,
            "prime.md": "# PRIME NUMBER\n\nBody.\n",
        }
        errors = self.errors([self.entry(), other], files)
        self.assertTrue(any("duplicate title" in e for e in errors))

    def test_duplicate_title_case_folding_is_rejected(self):
        first = self.entry(title="Straße")
        other = self.entry(file="prime.md", title="STRASSE")
        files = {
            "prime-number.md": "# Straße\n\nBody.\n",
            "prime.md": "# STRASSE\n\nBody.\n",
        }
        errors = self.errors([first, other], files)
        self.assertTrue(any("duplicate title" in e for e in errors))

    def test_same_title_case_in_different_languages_is_valid(self):
        other = self.entry(file="prime.md", title="PRIME NUMBER", lang="ja")
        files = {
            "prime-number.md": VALID_BODY,
            "prime.md": "# PRIME NUMBER\n\nBody.\n",
        }
        self.assertEqual(self.errors([self.entry(), other], files), [])

    def test_stray_file_in_articles_is_rejected(self):
        root = self.build_raw(
            '{"format": "mathpedia-test-sources/1", "sources": []}\n',
            {"notes.txt": "stray\n"},
        )
        errors = validate_articles.validate(root)
        self.assertTrue(any("stray file" in e for e in errors))

    def test_subdirectory_in_articles_is_rejected(self):
        root = self.build_raw(
            '{"format": "mathpedia-test-sources/1", "sources": []}\n',
            {"drafts": None},
        )
        errors = validate_articles.validate(root)
        self.assertTrue(any("subdirectory" in e for e in errors))

    def test_duplicate_manifest_key_is_rejected(self):
        root = self.build_raw(
            '{"format": "mathpedia-test-sources/1",'
            ' "format": "mathpedia-test-sources/1", "sources": []}\n',
            {},
        )
        errors = validate_articles.validate(root)
        self.assertTrue(any("duplicate JSON key" in e for e in errors))

    def test_duplicate_entry_key_is_rejected(self):
        entry = json.dumps(VALID_ENTRY)
        entry = entry.replace('"title":', '"title": "Prime number", "title":', 1)
        root = self.build_raw(
            '{"format": "mathpedia-test-sources/1", "sources": ['
            + entry
            + "]}\n",
            {"prime-number.md": VALID_BODY},
        )
        errors = validate_articles.validate(root)
        self.assertTrue(any("duplicate JSON key" in e for e in errors))

    def test_manifest_without_final_newline_is_rejected(self):
        root = self.build_raw(
            '{"format": "mathpedia-test-sources/1", "sources": []}', {}
        )
        errors = validate_articles.validate(root)
        self.assertTrue(any("end with a newline" in e for e in errors))

    def test_manifest_crlf_is_rejected(self):
        root = self.build_raw(
            b'{"format": "mathpedia-test-sources/1", "sources": []}\r\n', {}
        )
        errors = validate_articles.validate(root)
        self.assertTrue(any("LF" in e for e in errors))

    def test_manifest_bom_is_rejected(self):
        root = self.build_raw(
            b'\xef\xbb\xbf{"format": "mathpedia-test-sources/1", "sources": []}\n',
            {},
        )
        errors = validate_articles.validate(root)
        self.assertTrue(any("byte-order mark" in e for e in errors))

    def test_manifest_invalid_utf8_is_rejected(self):
        root = self.build_raw(b"\xff\n", {})
        errors = validate_articles.validate(root)
        self.assertTrue(any("UTF-8" in e for e in errors))

    # External source URL shape

    def external_errors(self, source, retrieved="2026-12-31"):
        """Validate one external-source fixture."""
        entry = self.entry(source=source, retrieved=retrieved)
        return self.errors([entry], {"prime-number.md": VALID_BODY})

    def test_source_without_host_is_rejected(self):
        self.assertTrue(self.external_errors("https:///prime-number"))

    def test_source_with_credentials_is_rejected(self):
        errors = self.external_errors("https://user:pass@example.org/prime")
        self.assertTrue(any("credentials" in e for e in errors))

    def test_source_with_invalid_port_is_rejected(self):
        self.assertTrue(self.external_errors("https://example.org:99999/prime"))

    def test_source_with_empty_port_is_rejected(self):
        errors = self.external_errors("https://example.org:/prime")
        self.assertTrue(any("empty port" in e for e in errors))

    def test_source_with_uppercase_host_is_rejected(self):
        errors = self.external_errors("https://EXAMPLE.org/prime")
        self.assertTrue(any("host" in e for e in errors))

    def test_source_with_underscore_host_is_rejected(self):
        errors = self.external_errors("https://exa_mple.org/prime")
        self.assertTrue(any("host" in e for e in errors))

    def test_source_with_trailing_dot_host_is_rejected(self):
        errors = self.external_errors("https://example.org./prime")
        self.assertTrue(any("host" in e for e in errors))

    def test_source_with_space_is_rejected(self):
        errors = self.external_errors("https://example.org/prime number")
        self.assertTrue(any("whitespace" in e for e in errors))

    def test_source_with_valid_port_is_valid(self):
        self.assertEqual(
            self.external_errors("https://example.org:8443/prime"), []
        )

    def test_compact_retrieved_date_is_rejected(self):
        errors = self.external_errors(
            "https://example.org/prime", retrieved="20261231"
        )
        self.assertTrue(any("retrieved" in e for e in errors))

    def test_week_retrieved_date_is_rejected(self):
        errors = self.external_errors(
            "https://example.org/prime", retrieved="2026-W01-1"
        )
        self.assertTrue(any("retrieved" in e for e in errors))

    # Article file rules

    def test_title_mismatch_is_rejected(self):
        body = "# Composite number\n\nBody.\n"
        errors = self.errors([self.entry()], {"prime-number.md": body})
        self.assertTrue(any("first line" in e for e in errors))

    def test_empty_body_is_rejected(self):
        errors = self.errors([self.entry()], {"prime-number.md": "# Prime number\n"})
        self.assertTrue(any("body is empty" in e for e in errors))

    def test_missing_final_newline_is_rejected(self):
        body = "# Prime number\n\nBody."
        errors = self.errors([self.entry()], {"prime-number.md": body})
        self.assertTrue(any("end with a newline" in e for e in errors))

    def test_crlf_is_rejected(self):
        body = "# Prime number\r\n\r\nBody.\r\n"
        errors = self.errors([self.entry()], {"prime-number.md": body})
        self.assertTrue(any("LF" in e for e in errors))

    def test_invalid_utf8_is_rejected(self):
        body = b"# Prime number\n\n\xff\xfe\n"
        errors = self.errors([self.entry()], {"prime-number.md": body})
        self.assertTrue(any("UTF-8" in e for e in errors))

    def test_bom_is_rejected(self):
        body = b"\xef\xbb\xbf# Prime number\n\nBody.\n"
        errors = self.errors([self.entry()], {"prime-number.md": body})
        self.assertTrue(any("byte-order mark" in e for e in errors))

    def test_nul_in_body_is_rejected(self):
        body = b"# Prime number\n\nBo\x00dy.\n"
        errors = self.errors([self.entry()], {"prime-number.md": body})
        self.assertTrue(any("control character" in e for e in errors))

    def test_tab_in_body_is_valid(self):
        body = "# Prime number\n\n\tIndented body.\n"
        errors = self.errors([self.entry()], {"prime-number.md": body})
        self.assertEqual(errors, [])

    # Canonical text form: Cc including C1, NFC, scalars only

    def test_c1_control_in_body_is_rejected(self):
        body = "# Prime number\n\nBo\u0085dy.\n"
        errors = self.errors([self.entry()], {"prime-number.md": body})
        self.assertTrue(any("control character" in e for e in errors))

    def test_c1_control_in_author_is_rejected(self):
        errors = self.errors(
            [self.entry(author="a\u009fb")], {"prime-number.md": VALID_BODY}
        )
        self.assertTrue(any("author" in e and "control" in e for e in errors))

    def test_non_nfc_body_is_rejected(self):
        body = "# Prime number\n\nCafe\u0301.\n"
        errors = self.errors([self.entry()], {"prime-number.md": body})
        self.assertTrue(any("NFC" in e for e in errors))

    def test_non_nfc_title_is_rejected(self):
        entry = self.entry(title="Cafe\u0301")
        body = "# Cafe\u0301\n\nBody.\n"
        errors = self.errors([entry], {"prime-number.md": body})
        self.assertTrue(any("title" in e and "NFC" in e for e in errors))

    def test_noncharacter_in_body_is_rejected(self):
        body = "# Prime number\n\nBody\ufffe.\n"
        errors = self.errors([self.entry()], {"prime-number.md": body})
        self.assertTrue(any("noncharacter" in e for e in errors))

    def test_surrogate_in_manifest_string_is_rejected(self):
        entry = json.dumps(VALID_ENTRY).replace(
            '"mathpedia-test contributors"', '"a\\ud800b"', 1
        )
        root = self.build_raw(
            '{"format": "mathpedia-test-sources/1", "sources": ['
            + entry
            + "]}\n",
            {"prime-number.md": VALID_BODY},
        )
        errors = validate_articles.validate(root)
        self.assertTrue(any("surrogates" in e for e in errors))

    def test_non_json_constant_is_rejected(self):
        root = self.build_raw(
            '{"format": "mathpedia-test-sources/1", "sources": NaN}\n', {}
        )
        errors = validate_articles.validate(root)
        self.assertTrue(any("invalid JSON" in e for e in errors))

    # Regular files only in articles/

    def test_symlink_article_is_rejected(self):
        root = self.build([self.entry()], {})
        target = root / "target.md"
        target.write_text(VALID_BODY, encoding="utf-8")
        os.symlink(target, root / "articles" / "prime-number.md")
        errors = validate_articles.validate(root)
        self.assertTrue(any("symlink" in e for e in errors))

    def test_symlink_manifest_is_rejected(self):
        root = self.build([], {})
        manifest = root / "articles" / "sources.json"
        real = root / "real.json"
        real.write_text(manifest.read_text(encoding="utf-8"), encoding="utf-8")
        manifest.unlink()
        os.symlink(real, manifest)
        errors = validate_articles.validate(root)
        self.assertTrue(any("not a regular file" in e for e in errors))

    def test_fifo_article_is_rejected_without_reading(self):
        root = self.build([self.entry()], {})
        os.mkfifo(root / "articles" / "prime-number.md")
        errors = validate_articles.validate(root)
        self.assertTrue(any("special file" in e for e in errors))

    # Canonical source URL, continued

    def test_source_with_non_uri_character_is_rejected(self):
        for source in (
            "https://example.org/prime|number",
            "https://example.org/prime\\number",
            "https://example.org/prime\u00e9",
        ):
            with self.subTest(source=source):
                errors = self.external_errors(source)
                self.assertTrue(any("non-URI" in e for e in errors))

    def test_source_with_bad_percent_escape_is_rejected(self):
        for source in ("https://example.org/%zz", "https://example.org/%2"):
            with self.subTest(source=source):
                errors = self.external_errors(source)
                self.assertTrue(any("percent escape" in e for e in errors))

    def test_source_with_valid_percent_escape_is_valid(self):
        self.assertEqual(
            self.external_errors("https://example.org/prime%20number"), []
        )

    def test_source_with_dot_segment_is_rejected(self):
        for source in (
            "https://example.org/a/../prime",
            "https://example.org/./prime",
        ):
            with self.subTest(source=source):
                errors = self.external_errors(source)
                self.assertTrue(any("dot segment" in e for e in errors))

    def test_source_with_empty_query_or_fragment_is_rejected(self):
        for source in (
            "https://example.org/prime?",
            "https://example.org/prime#",
            "https://example.org/prime?#section",
        ):
            with self.subTest(source=source):
                errors = self.external_errors(source)
                self.assertTrue(any("empty query or fragment" in e for e in errors))

    def test_source_with_default_port_is_rejected(self):
        errors = self.external_errors("https://example.org:443/prime")
        self.assertTrue(any("port is not canonical" in e for e in errors))

    def test_source_with_leading_zero_port_is_rejected(self):
        errors = self.external_errors("https://example.org:08443/prime")
        self.assertTrue(any("port is not canonical" in e for e in errors))

    def test_source_with_overlong_host_label_is_rejected(self):
        source = "https://" + "a" * 64 + ".org/prime"
        errors = self.external_errors(source)
        self.assertTrue(any("DNS length" in e for e in errors))

    def test_source_with_overlong_host_is_rejected(self):
        host = ".".join(["a" * 63] * 4 + ["org"])
        errors = self.external_errors(f"https://{host}/prime")
        self.assertTrue(any("DNS length" in e for e in errors))


    # Display-order and line-boundary characters, fragment delimiter

    def test_bidi_control_in_body_is_rejected(self):
        for char in ("\u202e", "\u2066"):
            with self.subTest(char=repr(char)):
                body = f"# Prime number\n\nBo{char}dy.\n"
                errors = self.errors([self.entry()], {"prime-number.md": body})
                self.assertTrue(
                    any("bidirectional control" in e for e in errors)
                )

    def test_line_and_paragraph_separators_in_body_are_rejected(self):
        for char in ("\u2028", "\u2029"):
            with self.subTest(char=repr(char)):
                body = f"# Prime number\n\nBo{char}dy.\n"
                errors = self.errors([self.entry()], {"prime-number.md": body})
                self.assertTrue(any("separator" in e for e in errors))

    def test_bidi_control_in_author_is_rejected(self):
        errors = self.errors(
            [self.entry(author="a\u202eb")], {"prime-number.md": VALID_BODY}
        )
        self.assertTrue(
            any("author" in e and "bidirectional" in e for e in errors)
        )

    def test_paragraph_separator_in_notes_is_rejected(self):
        errors = self.errors(
            [self.entry(notes="a\u2029b")], {"prime-number.md": VALID_BODY}
        )
        self.assertTrue(any("notes" in e and "separator" in e for e in errors))

    def test_zero_width_joiner_and_non_joiner_in_body_are_valid(self):
        body = "# Prime number\n\nA\u200db and c\u200cd.\n"
        errors = self.errors([self.entry()], {"prime-number.md": body})
        self.assertEqual(errors, [])

    def test_source_with_second_fragment_delimiter_is_rejected(self):
        errors = self.external_errors("https://example.org/prime#a#b")
        self.assertTrue(any("fragment delimiter" in e for e in errors))

    def test_source_with_question_mark_in_fragment_is_valid(self):
        self.assertEqual(
            self.external_errors("https://example.org/prime#what?why"), []
        )

    def test_symlink_articles_directory_is_rejected(self):
        root = self.build([], {})
        real = root / "real-articles"
        (root / "articles").rename(real)
        os.symlink(real, root / "articles")
        errors = validate_articles.validate(root)
        self.assertTrue(any("articles/" in e for e in errors))

    def test_feff_inside_body_and_author_is_rejected(self):
        body = "# Prime number\n\nBo\ufeffdy.\n"
        errors = self.errors([self.entry()], {"prime-number.md": body})
        self.assertTrue(any("U+FEFF" in e for e in errors))
        errors = self.errors(
            [self.entry(author="a\ufeffb")], {"prime-number.md": VALID_BODY}
        )
        self.assertTrue(any("author" in e and "U+FEFF" in e for e in errors))

    def test_source_with_lowercase_percent_hex_is_rejected(self):
        errors = self.external_errors("https://example.org/prime%2fnumber")
        self.assertTrue(any("uppercase" in e for e in errors))

    def test_source_with_unreserved_percent_escape_is_rejected(self):
        for source in (
            "https://example.org/%41",
            "https://example.org/prime%7E",
            "https://example.org/prime%2Dnumber",
        ):
            with self.subTest(source=source):
                errors = self.external_errors(source)
                self.assertTrue(any("unreserved" in e for e in errors))

    def test_source_with_reserved_percent_escape_is_valid(self):
        self.assertEqual(
            self.external_errors("https://example.org/prime%2Fnumber"), []
        )

    def test_missing_articles_directory_is_rejected(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        errors = validate_articles.validate(Path(tmp.name))
        self.assertTrue(any("articles" in e for e in errors))

    # Slug shape boundaries from the README definition

    def test_minimal_and_digit_slugs_are_valid(self):
        for name in ("a.md", "123.md", "a1-b2.md"):
            with self.subTest(name=name):
                entry = self.entry(file=name)
                errors = self.errors([entry], {name: VALID_BODY})
                self.assertEqual(errors, [])

    def test_non_slug_file_names_are_rejected(self):
        for name in ("-prime.md", ".md", "prime_number.md",
                     "prime.number.md", "prime.markdown", "prime.MD"):
            with self.subTest(name=name):
                entry = self.entry(file=name)
                errors = self.errors([entry], {name: VALID_BODY})
                self.assertTrue(any("slug" in e for e in errors))

    # Language tag shape boundaries from the README definition

    def test_language_tag_shape_boundaries_are_rejected(self):
        for lang in ("e", "engl", "en-12", "en-abcd", "en-USA",
                     "zh-Hant-12"):
            with self.subTest(lang=lang):
                errors = self.errors(
                    [self.entry(lang=lang)], {"prime-number.md": VALID_BODY}
                )
                self.assertTrue(
                    any("canonical language tag" in e for e in errors)
                )

    def test_script_region_variant_tag_is_valid(self):
        errors = self.errors(
            [self.entry(lang="zh-Hant-TW-1901")],
            {"prime-number.md": VALID_BODY},
        )
        self.assertEqual(errors, [])

    # Title identity by case folding beyond ASCII

    def test_duplicate_title_greek_case_folding_is_rejected(self):
        first = self.entry(title="Σ")
        other = self.entry(file="prime.md", title="ς")
        files = {
            "prime-number.md": "# Σ\n\nBody.\n",
            "prime.md": "# ς\n\nBody.\n",
        }
        errors = self.errors([first, other], files)
        self.assertTrue(any("duplicate title" in e for e in errors))

    # Canonical manifest strings in every field

    def test_tab_in_manifest_string_is_rejected(self):
        for field in ("title", "author", "attribution", "notes"):
            with self.subTest(field=field):
                entry = self.entry(**{field: "a\tb"})
                errors = self.errors([entry], {"prime-number.md": VALID_BODY})
                self.assertTrue(
                    any(field in e and "control" in e for e in errors)
                )

    def test_non_nfc_manifest_strings_are_rejected(self):
        for field in ("author", "attribution", "notes"):
            with self.subTest(field=field):
                entry = self.entry(**{field: "Cafe\u0301"})
                errors = self.errors([entry], {"prime-number.md": VALID_BODY})
                self.assertTrue(any(field in e and "NFC" in e for e in errors))

    def test_forbidden_format_in_manifest_strings_is_rejected(self):
        cases = (
            ("attribution", "a\u202eb", "bidirectional"),
            ("title", "a\u2028b", "separator"),
            ("notes", "a\ufeffb", "U+FEFF"),
            ("author", "a\ufffeb", "noncharacters"),
        )
        for field, value, marker in cases:
            with self.subTest(field=field):
                entry = self.entry(**{field: value})
                errors = self.errors([entry], {"prime-number.md": VALID_BODY})
                self.assertTrue(any(field in e and marker in e for e in errors))

    def test_joiner_in_author_is_valid(self):
        errors = self.errors(
            [self.entry(author="a\u200db")], {"prime-number.md": VALID_BODY}
        )
        self.assertEqual(errors, [])

    def test_surrogate_in_any_manifest_string_does_not_crash(self):
        for field in ("file", "lang", "source", "license", "retrieved",
                      "notes"):
            with self.subTest(field=field):
                entry = json.dumps(VALID_ENTRY).replace(
                    json.dumps(VALID_ENTRY[field])
                    if VALID_ENTRY[field] is not None
                    else "null",
                    '"a\\ud800b"',
                    1,
                )
                root = self.build_raw(
                    '{"format": "mathpedia-test-sources/1", "sources": ['
                    + entry
                    + "]}\n",
                    {"prime-number.md": VALID_BODY},
                )
                self.assertTrue(validate_articles.validate(root))

    # Manifest structure beyond the happy path

    def test_manifest_top_level_shape_is_rejected(self):
        for text in (
            "[]\n",
            '{"format": "mathpedia-test-sources/1"}\n',
            '{"format": "mathpedia-test-sources/1", "sources": [],'
            ' "extra": 1}\n',
            '{"format": "other/1", "sources": []}\n',
            '{"format": "mathpedia-test-sources/1", "sources": {}}\n',
            '{"format": "mathpedia-test-sources/1", "sources": [null]}\n',
            '{"format": "mathpedia-test-sources/1", "sources": [],}\n',
            '{"format": "mathpedia-test-sources/1", "sources": []} {}\n',
        ):
            with self.subTest(text=text):
                root = self.build_raw(text, {})
                self.assertTrue(validate_articles.validate(root))

    def test_missing_manifest_is_rejected(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        (Path(tmp.name) / "articles").mkdir()
        errors = validate_articles.validate(Path(tmp.name))
        self.assertTrue(any("missing" in e for e in errors))

    def test_articles_as_regular_file_is_rejected(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        (Path(tmp.name) / "articles").write_text("not a directory\n")
        errors = validate_articles.validate(Path(tmp.name))
        self.assertTrue(any("not a directory" in e for e in errors))

    def test_manifest_as_directory_is_rejected(self):
        root = self.build([], {})
        manifest = root / "articles" / "sources.json"
        manifest.unlink()
        manifest.mkdir()
        errors = validate_articles.validate(root)
        self.assertTrue(any("not a regular file" in e for e in errors))

    def test_subdirectory_named_like_article_is_rejected(self):
        manifest = json.dumps(
            {"format": "mathpedia-test-sources/1",
             "sources": [self.entry()]}
        ) + "\n"
        root = self.build_raw(manifest, {"prime-number.md": None})
        errors = validate_articles.validate(root)
        self.assertTrue(any("subdirectory" in e for e in errors))
        self.assertTrue(any("missing file" in e for e in errors))

    def test_hidden_stray_file_is_rejected(self):
        root = self.build_raw(
            '{"format": "mathpedia-test-sources/1", "sources": []}\n',
            {".gitkeep": ""},
        )
        errors = validate_articles.validate(root)
        self.assertTrue(any("stray file" in e for e in errors))

    # Filesystem failures are errors, never crashes

    def test_unlistable_articles_directory_is_an_error(self):
        root = self.build([], {})
        with mock.patch.object(
            Path, "iterdir", side_effect=PermissionError("denied")
        ):
            errors = validate_articles.validate(root)
        self.assertTrue(any("cannot list" in e for e in errors))

    def test_unstattable_manifest_is_an_error(self):
        root = self.build([], {})
        real_lstat = Path.lstat

        def flaky_lstat(path):
            """Fail only for the manifest path."""
            if path.name == "sources.json":
                raise PermissionError("denied")
            return real_lstat(path)

        with mock.patch.object(Path, "lstat", flaky_lstat):
            errors = validate_articles.validate(root)
        self.assertTrue(any("cannot stat manifest" in e for e in errors))

    # Retrieval dates are real Gregorian calendar dates

    def test_leap_day_retrieved_dates(self):
        for date in ("2024-02-29", "2000-02-29"):
            with self.subTest(date=date):
                self.assertEqual(
                    self.external_errors(
                        "https://example.org/prime", retrieved=date
                    ),
                    [],
                )
        for date in ("2023-02-29", "1900-02-29", "2026-04-31",
                     "2026-13-01", "2026-00-10", "2026-01-00"):
            with self.subTest(date=date):
                errors = self.external_errors(
                    "https://example.org/prime", retrieved=date
                )
                self.assertTrue(any("retrieved" in e for e in errors))

    def test_non_string_retrieved_is_rejected(self):
        for retrieved in (20261231, True, ["2026-12-31"]):
            with self.subTest(retrieved=retrieved):
                errors = self.external_errors(
                    "https://example.org/prime", retrieved=retrieved
                )
                self.assertTrue(any("retrieved" in e for e in errors))

    # Source URL boundaries from the README definition

    def test_source_url_port_boundaries(self):
        for source in ("https://example.org:1/prime",
                       "https://example.org:65535/prime"):
            with self.subTest(source=source):
                self.assertEqual(self.external_errors(source), [])
        for source in ("https://example.org:0/prime",
                       "https://example.org:65536/prime",
                       "https://example.org:+8443/prime",
                       "https://example.org:8443:1/prime"):
            with self.subTest(source=source):
                self.assertTrue(self.external_errors(source))

    def test_source_url_host_length_boundaries_are_valid(self):
        label63 = "a" * 63
        host253 = ".".join([label63, label63, label63, "b" * 61])
        self.assertEqual(len(host253), 253)
        for source in (f"https://{label63}.org/prime",
                       f"https://{host253}/prime"):
            with self.subTest(source=source):
                self.assertEqual(self.external_errors(source), [])

    def test_source_url_bad_host_labels_are_rejected(self):
        for source in ("https://-example.org/prime",
                       "https://example-.org/prime",
                       "https://example..org/prime",
                       "https://.example.org/prime",
                       "https://@example.org/prime",
                       "https://:8443/prime"):
            with self.subTest(source=source):
                self.assertTrue(self.external_errors(source))

    def test_source_url_query_and_fragment_forms_are_valid(self):
        for source in ("https://example.org/prime?x=1;y=2",
                       "https://example.org/prime?x=1#section",
                       "https://example.org/prime#section/sub",
                       "https://example.org/.hidden/..hidden"):
            with self.subTest(source=source):
                self.assertEqual(self.external_errors(source), [])

    def test_source_url_percent_rules_apply_everywhere(self):
        for source in ("https://example.org/prime?x=%2f",
                       "https://example.org/prime#%41",
                       "https://example.org/%2E%2E/prime",
                       "https://%65xample.org/prime"):
            with self.subTest(source=source):
                self.assertTrue(self.external_errors(source))

    def test_source_spelling_is_exact(self):
        for source in ("Original", "ORIGINAL", " original",
                       "HTTPS://example.org/prime"):
            with self.subTest(source=source):
                entry = self.entry(source=source, retrieved="2026-12-31")
                errors = self.errors([entry], {"prime-number.md": VALID_BODY})
                self.assertTrue(any("source" in e for e in errors))

    def test_license_spelling_is_exact(self):
        for license_ in ("cc-by-4.0", "CC-BY-4", "CC0", "public domain"):
            with self.subTest(license=license_):
                errors = self.errors(
                    [self.entry(license=license_)],
                    {"prime-number.md": VALID_BODY},
                )
                self.assertTrue(any("license" in e for e in errors))

    # Article text boundaries from the README definition

    def test_other_cc_controls_in_body_are_rejected(self):
        for char in ("\x0b", "\x0c", "\x7f", "\x1b"):
            with self.subTest(char=repr(char)):
                body = f"# Prime number\n\nBo{char}dy.\n"
                errors = self.errors([self.entry()], {"prime-number.md": body})
                self.assertTrue(
                    any("control character" in e for e in errors)
                )

    def test_soft_hyphen_in_body_is_valid(self):
        body = "# Prime number\n\nA\u00adbc.\n"
        errors = self.errors([self.entry()], {"prime-number.md": body})
        self.assertEqual(errors, [])

    def test_empty_and_title_only_articles_are_rejected(self):
        for body in ("", "\n", "# Prime number\n\n\n"):
            with self.subTest(body=body):
                errors = self.errors([self.entry()], {"prime-number.md": body})
                self.assertTrue(errors)

    def test_title_with_trailing_space_in_file_is_rejected(self):
        body = "# Prime number \n\nBody.\n"
        errors = self.errors([self.entry()], {"prime-number.md": body})
        self.assertTrue(any("first line" in e for e in errors))


if __name__ == "__main__":
    unittest.main()
