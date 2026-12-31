# mathpedia-test

[WIP] Encyclopedia of mathematics, licensed under CC-BY-4.0 (see
`LICENSE`). No articles have been imported yet; this repository first
establishes the article format, the provenance and attribution rules,
and a validator with formal tests.

## Article format

Articles live in `articles/` as `*.md` files, one article per file.
The file name is a slug: lowercase ASCII letters, digits, and hyphens,
starting with a letter or digit (`prime-number.md`).

- The file is UTF-8 text with LF line endings and ends with a newline.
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
| `lang` | Language tag of the article, e.g. `en`, `ja` |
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

Two articles in the same language never share a title.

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
- Which external sources to import. As of 2026-12-31 no importable
  source has been confirmed: the nLab has no formal license (reuse is
  allowed informally with acknowledgement), and new Encyclopedia of
  Mathematics text is CC-BY-SA 3.0, which is share-alike.
- How articles are split, merged, or named beyond the slug rule.
