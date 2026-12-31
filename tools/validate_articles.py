#!/usr/bin/env python3
"""Validate article files against the provenance manifest.

Format definition: README.md. Standard library only.
"""

import datetime
import json
import re
import stat
import sys
import unicodedata
from pathlib import Path
from urllib.parse import urlsplit

# Manifest format tag expected in articles/sources.json
FORMAT_TAG = "mathpedia-test-sources/1"

# Canonical slug: alnum segments joined by single hyphens
FILE_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*\.md$")

# Canonical language tag: language, script, region, variants
LANG_RE = re.compile(
    r"^[a-z]{2,3}"
    r"(-[A-Z][a-z]{3})?"
    r"(-([A-Z]{2}|[0-9]{3}))?"
    r"(-([a-z0-9]{5,8}|[0-9][a-z0-9]{3}))*$"
)

# Exact retrieval date shape; calendar validity checked separately
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")

# One host label: interior hyphens only
HOST_LABEL_RE = re.compile(r"^[a-z0-9]([a-z0-9-]*[a-z0-9])?$")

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


def has_control(text, allowed=""):
    """Report Cc control characters outside the allowed set."""
    return any(
        unicodedata.category(char) == "Cc" and char not in allowed
        for char in text
    )


def has_surrogate_or_noncharacter(text):
    """Report surrogates and Unicode noncharacters."""
    return any(
        0xD800 <= ord(char) <= 0xDFFF
        or 0xFDD0 <= ord(char) <= 0xFDEF
        or ord(char) & 0xFFFE == 0xFFFE
        for char in text
    )


def has_forbidden_format(text):
    """Report bidi controls, line separators, and U+FEFF."""
    return any(
        0x202A <= ord(char) <= 0x202E
        or 0x2066 <= ord(char) <= 0x2069
        or ord(char) in (0x2028, 0x2029, 0xFEFF)
        for char in text
    )


def is_nfc(text):
    """Report whether text is in Unicode NFC."""
    return unicodedata.normalize("NFC", text) == text


def check_canonical_string(entry, field, where, errors, allow_empty=False):
    """Check one canonical manifest string field."""
    value = entry[field]
    if not isinstance(value, str):
        errors.append(f"{where}: {field} must be a string")
        return
    if not allow_empty and not value:
        errors.append(f"{where}: {field} must be a non-empty string")
    if value != value.strip():
        errors.append(f"{where}: {field} must not have surrounding whitespace")
    if has_control(value):
        errors.append(f"{where}: {field} must not contain control characters")
    if has_surrogate_or_noncharacter(value):
        errors.append(
            f"{where}: {field} must not contain surrogates or noncharacters"
        )
    if has_forbidden_format(value):
        errors.append(
            f"{where}: {field} must not contain bidirectional controls, "
            f"line or paragraph separators, or U+FEFF"
        )
    if not is_nfc(value):
        errors.append(f"{where}: {field} must be in Unicode NFC")


def check_source_url(source, where, errors):
    """Check canonical external source URL shape."""
    if any(char.isspace() for char in source) or has_control(source):
        errors.append(f"{where}: source URL must not contain whitespace or controls")
        return
    if not re.fullmatch(r"[A-Za-z0-9\-._~:/?#@!$&'()*+,;=%]+", source):
        errors.append(f"{where}: source URL contains a non-URI character")
        return
    # Every percent sign begins a two-hex-digit escape
    if re.search(r"%(?![0-9A-Fa-f]{2})", source):
        errors.append(f"{where}: source URL has an invalid percent escape")
        return
    # Percent escapes are canonical: uppercase hex, never unreserved
    for escape in re.findall(r"%([0-9A-Fa-f]{2})", source):
        if escape != escape.upper():
            errors.append(
                f"{where}: source URL percent escape hex must be uppercase"
            )
            break
        if chr(int(escape, 16)) in (
            "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
            "abcdefghijklmnopqrstuvwxyz0123456789-._~"
        ):
            errors.append(
                f"{where}: source URL percent escape encodes an "
                f"unreserved character"
            )
            break
    try:
        parts = urlsplit(source)
        # Port access raises on out-of-range or malformed ports
        port = parts.port
    except ValueError:
        errors.append(f"{where}: source URL has an invalid port, got {source!r}")
        return
    if parts.scheme != "https" or not parts.netloc:
        errors.append(f"{where}: source must be an https:// URL with a host")
        return
    if parts.username is not None or parts.password is not None:
        errors.append(f"{where}: source URL must not embed credentials")
    # Raw authority text preserves host case and empty-port spelling
    raw_authority = parts.netloc.rpartition("@")[2]
    raw_host = raw_authority.split(":")[0]
    if raw_authority.endswith(":"):
        errors.append(f"{where}: source URL has an empty port")
    host = parts.hostname
    if host is not None and raw_host != host:
        errors.append(f"{where}: source URL host is not canonical, got {raw_host!r}")
    if host is None or any(
        not HOST_LABEL_RE.match(label) for label in host.split(".")
    ):
        errors.append(f"{where}: source URL host is not canonical, got {host!r}")
    elif len(host) > 253 or any(len(label) > 63 for label in host.split(".")):
        errors.append(f"{where}: source URL host exceeds DNS length limits")
    if port is not None and not 1 <= port <= 65535:
        errors.append(f"{where}: source URL port out of range, got {port}")
    # Port spelling is canonical: no leading zeros, default omitted
    raw_port = raw_authority.rpartition(":")[2] if ":" in raw_authority else ""
    if raw_port and (raw_port != str(port) or port == 443):
        errors.append(f"{where}: source URL port is not canonical, got {raw_port!r}")
    # Path segments are literal: no dot segments to resolve away
    if any(segment in (".", "..") for segment in parts.path.split("/")):
        errors.append(f"{where}: source URL path contains a dot segment")
    if source.endswith("?") or source.endswith("#") or "?#" in source:
        errors.append(f"{where}: source URL has an empty query or fragment")
    # Fragment delimiter appears at most once per RFC 3986
    if source.count("#") > 1:
        errors.append(
            f"{where}: source URL has more than one fragment delimiter"
        )


def check_lang(lang, where, errors):
    """Check canonical language tag shape and distinct variants."""
    if not isinstance(lang, str) or not LANG_RE.match(lang):
        errors.append(
            f"{where}: lang must be a canonical language tag, got {lang!r}"
        )
        return
    # Strip language, script, and region; the rest are variants
    subtags = lang.split("-")[1:]
    if subtags and re.fullmatch(r"[A-Z][a-z]{3}", subtags[0]):
        subtags = subtags[1:]
    if subtags and re.fullmatch(r"[A-Z]{2}|[0-9]{3}", subtags[0]):
        subtags = subtags[1:]
    if len(set(subtags)) != len(subtags):
        errors.append(f"{where}: lang variant subtags must be distinct")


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
        check_canonical_string(entry, field, where, errors)
    check_canonical_string(entry, "notes", where, errors, allow_empty=True)
    check_lang(entry["lang"], where, errors)
    if not isinstance(entry["license"], str) or entry["license"] not in LICENSES:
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
        check_source_url(source, where, errors)
        # External source requires a real retrieval date in exact shape
        valid_date = isinstance(retrieved, str) and DATE_RE.match(retrieved)
        if valid_date:
            try:
                datetime.date.fromisoformat(retrieved)
            except ValueError:
                valid_date = False
        if not valid_date:
            errors.append(
                f"{where}: external source requires retrieved as a real "
                f"YYYY-MM-DD date, got {retrieved!r}"
            )
    else:
        errors.append(
            f"{where}: source must be 'original' or an https:// URL, "
            f"got {source!r}"
        )
    return entry


def check_article(path, entry, errors):
    """Check one article file against its manifest entry."""
    try:
        raw = path.read_bytes()
    except OSError as exc:
        errors.append(f"{path.name}: cannot read article: {exc}")
        return
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        errors.append(f"{path.name}: not valid UTF-8")
        return
    if text.startswith("\ufeff"):
        errors.append(f"{path.name}: byte-order mark not allowed")
    if "\r" in text:
        errors.append(f"{path.name}: CR found; LF line endings required")
    if has_control(text, allowed="\t\n"):
        errors.append(f"{path.name}: control character other than tab or LF found")
    if has_surrogate_or_noncharacter(text):
        errors.append(f"{path.name}: surrogate or noncharacter found")
    if has_forbidden_format(text):
        errors.append(
            f"{path.name}: bidirectional control, line or paragraph "
            f"separator, or U+FEFF found"
        )
    if not is_nfc(text):
        errors.append(f"{path.name}: text must be in Unicode NFC")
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


def reject_duplicate_keys(pairs):
    """Build a JSON object, rejecting duplicate keys at any level."""
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError(f"duplicate JSON key {key!r}")
        obj[key] = value
    return obj


def reject_json_constant(name):
    """Reject the non-JSON constants Python otherwise accepts."""
    raise ValueError(f"non-JSON constant {name}")


def load_manifest(manifest_path, errors):
    """Read and decode the manifest; return the parsed value or None."""
    try:
        raw = manifest_path.read_bytes()
    except OSError as exc:
        errors.append(f"sources.json: cannot read manifest: {exc}")
        return None
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        errors.append("sources.json: not valid UTF-8")
        return None
    if text.startswith("\ufeff"):
        errors.append("sources.json: byte-order mark not allowed")
    if "\r" in text:
        errors.append("sources.json: CR found; LF line endings required")
    if not text.endswith("\n"):
        errors.append("sources.json: must end with a newline")
    try:
        return json.loads(
            text,
            object_pairs_hook=reject_duplicate_keys,
            parse_constant=reject_json_constant,
        )
    except (json.JSONDecodeError, ValueError, RecursionError) as exc:
        errors.append(f"sources.json: invalid JSON: {exc}")
        return None


def validate(root):
    """Validate articles/ under root; return a list of error strings."""
    errors = []
    articles_dir = root / "articles"
    # Articles directory itself is a real directory, never a symlink
    try:
        articles_mode = articles_dir.lstat().st_mode
    except FileNotFoundError:
        return [f"missing {articles_dir}"]
    except OSError as exc:
        return [f"articles/: cannot stat directory: {exc}"]
    if not stat.S_ISDIR(articles_mode):
        return ["articles/: not a directory"]
    manifest_path = articles_dir / "sources.json"
    # Manifest is a regular file, never a symlink or special file
    try:
        manifest_mode = manifest_path.lstat().st_mode
    except FileNotFoundError:
        return [f"missing {manifest_path}"]
    except OSError as exc:
        return [f"sources.json: cannot stat manifest: {exc}"]
    if not stat.S_ISREG(manifest_mode):
        return ["sources.json: manifest is not a regular file"]
    manifest = load_manifest(manifest_path, errors)
    if manifest is None:
        return errors
    if not isinstance(manifest, dict) or set(manifest) != {"format", "sources"}:
        return errors + ["sources.json: top level must have exactly format and sources"]
    if manifest["format"] != FORMAT_TAG:
        errors.append(
            f"sources.json: format must be {FORMAT_TAG!r}, "
            f"got {manifest['format']!r}"
        )
    if not isinstance(manifest["sources"], list):
        return errors + ["sources.json: sources must be a list"]

    entries = {}
    titles = {}
    files_in_order = []
    for index, raw_entry in enumerate(manifest["sources"]):
        entry = check_entry(raw_entry, f"sources[{index}]", errors)
        if entry is None or not isinstance(entry.get("file"), str):
            continue
        file = entry["file"]
        files_in_order.append(file)
        if file in entries:
            errors.append(f"sources[{index}]: duplicate entry for {file}")
            continue
        entries[file] = entry
        # One title per language, titles compared by case folding
        if isinstance(entry["lang"], str) and isinstance(entry["title"], str):
            key = (entry["lang"].lower(), entry["title"].casefold())
            if key in titles:
                errors.append(
                    f"sources[{index}]: duplicate title {entry['title']!r} "
                    f"for lang {entry['lang']!r} (also {titles[key]})"
                )
            else:
                titles[key] = file
    if files_in_order != sorted(files_in_order):
        errors.append("sources.json: entries must be sorted by file")

    # articles/ holds exactly the manifest and the listed articles
    on_disk = set()
    regular = set()
    try:
        # Materialise listing so OS errors surface as validation errors
        paths = sorted(articles_dir.iterdir())
    except OSError as exc:
        return errors + [f"articles/: cannot list directory: {exc}"]
    for path in paths:
        mode = path.lstat().st_mode
        if stat.S_ISLNK(mode) or not (stat.S_ISREG(mode) or stat.S_ISDIR(mode)):
            errors.append(
                f"{path.name}: symlink or special file not allowed in articles/"
            )
            if path.name.endswith(".md"):
                on_disk.add(path.name)
        elif stat.S_ISDIR(mode):
            errors.append(f"{path.name}: subdirectory not allowed in articles/")
        elif path.name == "sources.json":
            continue
        elif path.name.endswith(".md"):
            on_disk.add(path.name)
            regular.add(path.name)
        else:
            errors.append(f"{path.name}: stray file in articles/")
    for name in sorted(on_disk - set(entries)):
        errors.append(f"{name}: no provenance entry in sources.json")
    for name in sorted(set(entries) - on_disk):
        errors.append(f"{name}: manifest entry names a missing file")
    # Only regular files are opened; special files are never read
    for name in sorted(regular & set(entries)):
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
