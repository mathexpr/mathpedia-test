"""Formal tests for the article format defined in README.md.

Expectations come from the format definition, not validator output.
Each test builds its own fixture tree in a temporary directory.
"""

import copy
import json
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


if __name__ == "__main__":
    unittest.main()
