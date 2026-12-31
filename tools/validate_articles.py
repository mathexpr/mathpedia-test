#!/usr/bin/env python3
"""Validate article files against the provenance manifest.

Format definition: README.md. Standard library only.
"""

import datetime
import json
import re
import sys
from pathlib import Path

# Manifest format tag expected in articles/sources.json
FORMAT_TAG = "mathpedia-test-sources/1"

# Slug file name: lowercase ASCII, digits, hyphens
FILE_RE = re.compile(r"^[a-z0-9][a-z0-9-]*\.md$")

# Language tag shape, e.g. en, ja, zh-Hant
LANG_RE = re.compile(r"^[a-z]{2,3}(-[A-Za-z0-9]+)*$")

# Licenses admissible under the repository CC-BY-4.0 terms
LICENSES = {"CC-BY-4.0", "CC0-1.0"}

# Required manifest entry fields
FIELDS = {
    "file",
    "title",
    "lang",
    "author",
    "source",
    "license",
    "attribution",
    "retrieved",
    "notes",
}


def check_entry(entry, where, errors):
    """Check one manifest entry's fields; return the entry or None."""
    if not isinstance(entry, dict):
        errors.append(f"{where}: entry is not an object")
        return None
    if set(entry) != FIELDS:
        errors.append(
            f"{where}: fields must be exactly {sorted(FIELDS)}, "
            f"got {sorted(entry)}"
        )
        return None
    file = entry["file"]
    if not isinstance(file, str) or not FILE_RE.match(file):
        errors.append(f"{where}: file must be a slug *.md name, got {file!r}")
    for field in ("title", "author", "attribution"):
        value = entry[field]
        if not isinstance(value, str) or not value.strip():
            errors.append(f"{where}: {field} must be a non-empty string")
    if not isinstance(entry["lang"], str) or not LANG_RE.match(entry["lang"]):
        errors.append(f"{where}: lang must be a language tag, got {entry['lang']!r}")
    if entry["license"] not in LICENSES:
        errors.append(
            f"{where}: license must be one of {sorted(LICENSES)}, "
            f"got {entry['license']!r}"
        )
    source = entry["source"]
    retrieved = entry["retrieved"]
    if source == "original":
        if retrieved is not None:
            errors.append(f"{where}: original article must have retrieved null")
    elif isinstance(source, str) and source.startswith("https://"):
        # External source requires a real retrieval date
        try:
            datetime.date.fromisoformat(retrieved)
        except (TypeError, ValueError):
            errors.append(
                f"{where}: external source requires retrieved as a real "
                f"YYYY-MM-DD date, got {retrieved!r}"
            )
    else:
        errors.append(
            f"{where}: source must be 'original' or an https:// URL, "
            f"got {source!r}"
        )
    if not isinstance(entry["notes"], str):
        errors.append(f"{where}: notes must be a string")
    return entry


def check_article(path, entry, errors):
    """Check one article file against its manifest entry."""
    raw = path.read_bytes()
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        errors.append(f"{path.name}: not valid UTF-8")
        return
    if "\r" in text:
        errors.append(f"{path.name}: CR found; LF line endings required")
    if not text.endswith("\n"):
        errors.append(f"{path.name}: must end with a newline")
    lines = text.split("\n")
    expected_first = f"# {entry['title']}"
    if not lines or lines[0] != expected_first:
        errors.append(
            f"{path.name}: first line must be {expected_first!r}, "
            f"got {lines[0]!r}" if lines else f"{path.name}: empty file"
        )
    body = "\n".join(lines[1:]).strip()
    if not body:
        errors.append(f"{path.name}: article body is empty")


def validate(root):
    """Validate articles/ under root; return a list of error strings."""
    errors = []
    articles_dir = root / "articles"
    manifest_path = articles_dir / "sources.json"
    if not manifest_path.is_file():
        return [f"missing {manifest_path}"]
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        return [f"sources.json: invalid JSON: {exc}"]
    if not isinstance(manifest, dict) or set(manifest) != {"format", "sources"}:
        return ["sources.json: top level must have exactly format and sources"]
    if manifest["format"] != FORMAT_TAG:
        errors.append(
            f"sources.json: format must be {FORMAT_TAG!r}, "
            f"got {manifest['format']!r}"
        )
    if not isinstance(manifest["sources"], list):
        return errors + ["sources.json: sources must be a list"]

    entries = {}
    titles = {}
    for index, raw_entry in enumerate(manifest["sources"]):
        entry = check_entry(raw_entry, f"sources[{index}]", errors)
        if entry is None or not isinstance(entry.get("file"), str):
            continue
        file = entry["file"]
        if file in entries:
            errors.append(f"sources[{index}]: duplicate entry for {file}")
            continue
        entries[file] = entry
        # One title per language
        key = (entry["lang"], entry["title"])
        if key in titles:
            errors.append(
                f"sources[{index}]: duplicate title {entry['title']!r} "
                f"for lang {entry['lang']!r} (also {titles[key]})"
            )
        else:
            titles[key] = file

    on_disk = {p.name for p in articles_dir.glob("*.md")}
    for name in sorted(on_disk - set(entries)):
        errors.append(f"{name}: no provenance entry in sources.json")
    for name in sorted(set(entries) - on_disk):
        errors.append(f"{name}: manifest entry names a missing file")
    for name in sorted(on_disk & set(entries)):
        check_article(articles_dir / name, entries[name], errors)
    return errors


def main(argv=None):
    """CLI entry point: validate the repository containing this tool."""
    root = Path(__file__).resolve().parent.parent
    errors = validate(root)
    if errors:
        for error in errors:
            print(f"error: {error}", file=sys.stderr)
        return 1
    print("articles OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
