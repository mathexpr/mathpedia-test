# mathpedia-test

[WIP] Encyclopedia of mathematics, licensed under CC-BY-4.0 (see
`LICENSE`). No articles have been imported yet; this repository first
establishes the article format, the provenance and attribution rules,
and a validator with formal tests.

## Article format

Articles live in `articles/` as `*.md` files, one article per file.
The file name is a slug: segments of lowercase ASCII letters and
digits joined by single hyphens (`prime-number.md`); no leading,
trailing, or doubled hyphen. `articles/` contains exactly
`sources.json` and the listed article files: no other files and no
subdirectories.

- The file is UTF-8 text with LF line endings and ends with a newline.
  It contains no control characters other than tab and LF, and no
  byte-order mark.
- The first line is exactly `# <title>`, the article title as a level-1
  heading. The same title is recorded in the manifest.
- The rest of the file is the article body in Markdown. How mathematics
  is written inside the body (LaTeX delimiters, macros, M language) is
  not decided yet; see Undefined.

## Provenance and attribution

Every `articles/*.md` file must have exactly one entry in
`articles/sources.json`, and every entry must name an existing file.
Articles of unknown origin are not accepted. Each entry records:

| Field | Meaning |
| --- | --- |
| `file` | Plain `*.md` file name under `articles/` |
| `title` | Article title; must match the `# <title>` first line |
| `lang` | Canonical language tag of the article, e.g. `en`, `ja`, `zh-Hant`, `en-US` |
| `author` | Author of the article text |
| `source` | `original`, or the `https://` URL the text came from |
| `license` | `CC-BY-4.0` or `CC0-1.0` |
| `attribution` | Attribution notice for the article; required, never empty |
| `retrieved` | Retrieval date `YYYY-MM-DD`; required for external sources, `null` for original articles |
| `notes` | Optional free-form notes |

CC-BY-4.0 requires attribution, so every article carries an explicit
`attribution` notice, original or imported. An external source is
admitted only when its own terms already place the text under
CC-BY-4.0, CC0, or the public domain; share-alike text (for example
CC-BY-SA) cannot be relicensed under CC-BY-4.0 and is not admitted.
The manifest entry is the record of that check.

Two articles in the same language never share a title. Titles compare
by Unicode case folding for this rule, so `Prime number` and
`PRIME NUMBER` are the same title in one language, while the same
title in different languages is allowed.

A `lang` value is a canonical BCP 47 language tag restricted to the
subtags an article language needs, in this order: a primary language
subtag of two or three lowercase ASCII letters, an optional script
subtag of four ASCII letters in title case (`Hant`), an optional
region subtag of two uppercase ASCII letters or three digits (`US`,
`419`), and any number of distinct variant subtags, each five to
eight lowercase ASCII letters or digits, or four such characters
beginning with a digit (`1901`). Extended language, extension, and
private-use subtags, and grandfathered tags, are not admitted.
Non-canonical casing such as `EN`, `en-us`, or `zh-hant` is rejected,
not rewritten.

The manifest itself is UTF-8 text with LF line endings, ends with a
newline, and contains no duplicate JSON object keys at any level.
Entries are sorted by `file`. String fields are canonical: `title`,
`author`, and `attribution` are non-empty, `notes` may be empty, and
none of them has leading or trailing whitespace or contains control
characters. An external `source` is a canonical `https://` URL: it has
a host made of dot-separated labels of lowercase ASCII letters, digits,
and interior hyphens, embeds no credentials, carries a valid port when
a port is present, and contains no whitespace or control characters.
`retrieved` is exactly `YYYY-MM-DD` and a real calendar date.

## Validation

Standard-library Python 3 only, no dependencies:

```
python3 tools/validate_articles.py
python3 -m unittest discover -s test -v
```

The validator checks format and provenance only. It does not check
that the mathematics in an article is correct.

## Undefined

These points are deliberately not decided yet; do not invent rules for
them:

- The canonical body format beyond Markdown: LaTeX dialect and
  delimiters, OMDoc or other structured forms, and the relation to
  M language and mathexpr.
- Article identity beyond the file slug: permanent IDs, renaming and
  redirect rules, and whether one concept in several languages is one
  article or several.
- Statement kinds (definition, theorem, proof, example) and how proofs
  are represented.
- Classification (for example MSC codes) and the dependency or
  cross-reference model between articles.
- Which external sources to import, and how textbook text would be
  split into encyclopedia articles. As of 2026-12-31: the nLab has no
  formal license (reuse is allowed informally with acknowledgement),
  new Encyclopedia of Mathematics text is CC-BY-SA 3.0, and OpenStax
  Calculus is CC-BY-NC-SA 4.0, so none of those can be imported.
  Discrete Math with SageMath (Ahmed, Colman, and Lubliner) states
  CC-BY-4.0 in its own front matter, so its license admits import,
  but it is a SageMath tutorial textbook; which parts would become
  articles, under what titles, is not decided, so nothing is imported
  from it yet. Counting Rocks! An Introduction to Combinatorics
  (Adams, Emmrich, Gillespie, Golden, and Pries, version of
  2025-05-04) likewise states Attribution 4.0 International in its
  own front matter, and Matrix Theory and Linear Algebra (Selinger,
  based on Lyryx Learning and Kuttler) states CC BY 4.0 in its own
  front matter, with earlier layers under CC BY 3.0, so attribution
  layering needs care. The Metamath book (Megill, revised by
  Wheeler) is dedicated under CC0 1.0 in its own front matter,
  except short attributed quotations from copyrighted works, which
  stay excluded. All are textbooks, not encyclopedia articles, so
  the same splitting and naming questions keep them unimported.
- How articles are split, merged, or named beyond the slug rule.
