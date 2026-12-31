# mathpedia-test

[WIP] Encyclopedia of mathematics, licensed under CC-BY-4.0 (see
`LICENSE`). No articles have been imported yet; this repository first
establishes the article format, the provenance and attribution rules,
and a validator with formal tests.

## Article format

Articles live in `articles/` as `*.md` files, one article per file.
The file name is a slug: segments of lowercase ASCII letters and
digits joined by single hyphens (`prime-number.md`); no leading,
trailing, or doubled hyphen. `articles/` is itself a directory, not
a symlink or other special file, and contains exactly
`sources.json` and the listed article files: no other files, no
subdirectories, and no symlinks or other special files.

- The file is a regular file, not a symlink or other special file.
  It is UTF-8 text with LF line endings and ends with a newline,
  in Unicode NFC. It contains no control characters (Unicode
  category Cc, including the C1 range U+0080 to U+009F) other than
  tab and LF, no byte-order mark, no surrogates, and no
  noncharacters (U+FDD0 to U+FDEF, and code points ending in FFFE
  or FFFF). It also contains no bidirectional control characters
  (U+202A to U+202E and U+2066 to U+2069) and no line or paragraph
  separators (U+2028 and U+2029), and no U+FEFF anywhere, not only
  at the start: LF is the only line boundary, and
  displayed order must not diverge from stored order. Other format
  characters, such as the zero-width joiner and non-joiner that some
  scripts need, are not excluded by this rule.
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

The manifest itself is a regular file, not a symlink or other special
file. It is UTF-8 text with LF line endings, ends with a newline, is
strict JSON (the non-JSON constants `NaN`, `Infinity`, and
`-Infinity` are not admitted), and contains no duplicate JSON object
keys at any level. Entries are sorted by `file`. String fields are
canonical: `title`, `author`, and `attribution` are non-empty,
`notes` may be empty, and none of them has leading or trailing
whitespace, contains control characters (category Cc, including C1),
surrogates, noncharacters, bidirectional control characters, line
or paragraph separators, or U+FEFF, or is outside Unicode NFC. An external
`source` is a canonical `https://` URL: it uses only the characters
RFC 3986 allows in a URI (no whitespace, control characters,
backslashes, or characters such as `<`, `>`, `"`, `{`, `}`, `|`, `^`,
and `` ` ``), every `%` begins a
two-hex-digit percent escape with uppercase hex digits, and no
percent escape encodes an unreserved character (ASCII letters,
digits, `-`, `.`, `_`, `~`), whose literal spelling is canonical.
The path contains no `.` or `..`
segment, and neither an empty query (`?` with nothing after it) nor
an empty fragment (`#` with nothing after it) is present. `#`
appears at most once, as the fragment delimiter; a second `#` is
not a character RFC 3986 allows inside a fragment. It has a
host made of dot-separated labels of lowercase ASCII letters, digits,
and interior hyphens, each label at most 63 characters and the whole
host at most 253, embeds no credentials, and carries a valid port
when a port is present, spelled without leading zeros and omitted
when it is the default 443. `retrieved` is exactly `YYYY-MM-DD` and a
real calendar date.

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
  stay excluded. An Introduction to Algebraic Combinatorics
  (Grinberg, version of 2026-12-26) is dedicated under CC0 1.0 in
  its own front matter, except that some exercises are adapted from
  other authors' collections, which stay excluded. Abstract Algebra
  (Misseldine, 2025) likewise states CC BY 4.0 in its own front
  matter, confirmed in the MisselBooks repository source
  (`\copyleft{2025}` in the book source, defined in `preamble.sty`).
  All are textbooks, not encyclopedia articles, so the same
  splitting and naming questions keep them unimported. Linear
  Algebra Done Openly (Misseldine, 2024-06-28) is not a candidate:
  its own front matter carries no license statement at all, and
  although the MisselBooks repository root `LICENSE` is the CC0 1.0
  legal code, that same repository holds Abstract Algebra under a
  CC BY 4.0 front-matter statement, so the scope of the repository
  license over each book is unclear and is not relied on.
  Further fields checked the same way on 2026-12-31: forall x
  (Magnus, version 1.4 of 2017-12-29) states Attribution 4.0 in its
  own front matter, and its Calgary remix states CC BY 4.0 with
  layered attribution through the Cambridge remix, so formal logic
  has a candidate either way. The Open Logic Text (Open Logic
  Project, revision of 2026-12-22) states CC BY 4.0 in its own
  front matter and covers naive set theory and metalogic; its
  Sets, Logic, Computation remix is likewise CC BY 4.0 except the
  cover illustrations, which are CC BY-NC 4.0 and stay excluded.
  A First Course in Complex Analysis (Beck, Marchesi, Pixton, and
  Sabalka, edition 1.6 of August 2025) states CC BY 4.0 in its own
  front matter; earlier versions carried an unaltered-reproduction
  notice instead, so only edition 1.6 or later is a candidate.
  Introduction to Statistics (Lane and others, Online Edition)
  states in its own front matter that the work is in the public
  domain. Mathematical Analysis I (Zakon, Trillia Group edition)
  states a Creative Commons Attribution Unported license in its
  own front matter without naming the version there, so the
  version needs pinning before any import, as with the CC BY 3.0
  layer above. A First Course in Linear Optimization (Lee, second
  edition version 2.9) likewise states CC BY 3.0 in its own front
  matter. Not candidates, each by its own front matter or
  author page: Topology Without Tears (Morris, all rights
  reserved, no reproduction without written permission), Category
  Theory in Context (Riehl, free PDF for personal use only, not
  for redistribution or derivative works), Measure, Integration &
  Real Analysis (Axler, CC BY-NC 4.0), Basic Analysis and the
  other Lebl texts (dual CC BY-NC-SA 4.0 / CC BY-SA 4.0),
  Introduction to Probability (Grinstead and Snell, GNU Free
  Documentation License), and Differential Equations (Siefken
  and Galvão-Sousa, CC BY-SA 4.0). OpenStax Introductory
  Statistics is not relied on: the first edition states CC BY 4.0,
  while the current second edition is listed by OpenStax under
  CC BY-NC-SA 4.0 with additional reuse restrictions, and its
  preface text still says CC BY 4.0, so the scope is unclear.
  An Introductory Course in Elementary Number Theory (Raji) is
  likewise not relied on: its own front matter carries no license
  statement, and the CC BY 3.0 claim comes only from a later
  adapter's preface. All of these are textbooks, not encyclopedia
  articles, so the same splitting and naming questions keep every
  candidate unimported.
- How articles are split, merged, or named beyond the slug rule.
- Validator questions with no rule yet, so the validator does not
  decide them either: the canonical JSON serialization of the
  manifest (key order, indentation, ASCII escaping of non-ASCII
  text), whether a `retrieved` date may lie in the future, the
  ordering of variant subtags in a `lang` tag, whether the
  `notes` field may be omitted rather than empty, whether titles
  collide across tags such as `en` and `en-US`, and how the
  validator command line treats extra arguments.
