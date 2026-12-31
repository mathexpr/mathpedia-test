# AGENTS.md

- Encyclopedia of mathematics under CC-BY-4.0. Public text in English
  only.
- Articles are `articles/*.md` in the format defined in `README.md`;
  every article needs a provenance and attribution entry in
  `articles/sources.json`. Text of unknown origin, and share-alike
  text that cannot be relicensed under CC-BY-4.0, is never imported.
- Formal tests in `test/`, expectations from the format definition in
  `README.md`, never from validator output.
- Gate: `python3 tools/validate_articles.py` and
  `python3 -m unittest discover -s test -v`. Standard library only.
- Undefined design points stay undefined in README until decided; do
  not invent rules, formats, or interfaces.
- Code comments: concise headlinese English per unit.
