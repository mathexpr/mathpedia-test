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


if __name__ == "__main__":
    unittest.main()
