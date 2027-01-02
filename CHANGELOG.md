# Changelog

All notable changes to `sprezzature-ui` are documented here.
Format: [Keep a Changelog](https://keepachangelog.com/en/1.1.0/);
versioning: [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.5.0] — unreleased

### Added

- `sprezzature-ui-audit-tells` reads three more tells. `TELL010` reports a
  button, or a link standing alone, whose label names no action (`Submit`,
  `Learn more`, `En savoir plus`); a link inside a sentence takes its
  meaning from the sentence and is left alone. `TELL011` reports a heading,
  link or button that opens on filler (`Welcome to`, `Découvrez`, `Voici`)
  instead of its subject. `TELL012` reports a literal colour or a hue token
  (`var(--blue-500)`) on a page that keeps colour tokens, where a semantic
  token names the role.
- `scripts/_perception.py` holds the rules on how a reader perceives a page.
  `TELL013` (affordance) reports a link inside a sentence stripped of its
  underline, with neither a bottom border nor bold in its place: only its
  colour marks it, a cue a colour-blind reader misses. Underlined text that
  is no link stays with `text-underline-not-link` in
  sprezzature-accessibility. `TELL014` (optical centre) reports content
  centred on the geometric middle of a full-height box, where the eye
  expects it a little higher. `--fix` drops `no-underline` from the link and
  adds `pb-[10vh]` to the box.
- The references name the vocabulary a prompt uses for these ideas:
  microcopy, front-loading, semantic tokens, affordance, optical centre,
  gaze cueing (`ux-psychology.md`), HiDPI and the blurred placeholder
  (`ui-guidelines/foundations/images.md`). The trigger catalogue lists them.

### Changed (breaking)

The command lines follow the suite's CLI contract (lot 7, 2026-12-28), which
bumps the version to 1.5.0.

- **`--json` prints one envelope** on `sprezzature-ui-i18n-audit` and
  `sprezzature-ui-audit-tells`, shaped `{"ok": true, "data": <result>, "error":
  null}`. The bare array (or the `--fix` object) now sits under `data`.
  `ok` says the audit ran; its findings stay in `data`.
- **Exit codes of the two audits** stay 0 for clean, 1 for findings and 2
  for a usage error. An audit that could not run (a file that cannot be
  read) now exits 2 with one `Error: <type>: <message>` line on stderr,
  plus a failed envelope under `--json`. It used to end in a traceback.
- **Standard output carries the result alone.** `sprezzature-ui-i18n-make`
  writes its `created`, `compiled` and `emitted` lines on stderr. Under
  `--fix`, the i18n audit prints the calls to paste on stdout; the count of
  moved strings and the next step go to stderr. The tells audit sends the
  list of what `--fix` changed to stderr.
- **A failure from outside the code** in `sprezzature-ui-i18n-make` prints
  one `Error:` line and exits 1. Ctrl-C exits 130 on every command; any
  other exception keeps its traceback.

### Changed

- **The JSON envelope comes from os-helper.** `sprezzature_ui/_envelope.py`, one of the copies each brick kept, is gone. The front door and the two audits now import `os_helper.envelope` (os-helper 4.4.0, a new base dependency) and print byte-identical output. A test imports them in a fresh interpreter and finds neither requests nor yaml loaded.
- **Dependencies declare floors only.** One ceiling stays, measured on 2026-12-29: `mcp<2.0`. fastapi-mcp 0.4.0 crashes on mcp 2.4.1 (`Server.__init__() takes 2 positional arguments but 3 were given`), while mcp 2.4 pulls cryptography 51, which has no wheel for macOS x86_64. A test now fails on any other `<` in a dependency or in `requires-python`.

### Added

- `sprezzature-ui-audit-tells` (`sprezzature-ui audit-tells PATH`) reads a page with its local CSS, then reports nine tells of generated design, `TELL001` to `TELL009`, each with its line plus a one-line fix. It exits 1 on any finding; `--json` prints the findings in one JSON envelope. `--fix` strips a trailing arrow from link text, then replaces a near-black text colour with the page's own text token. Library `audit_tells`, `audit_tells_html`, `fix_tells`, `count_by_rule`; route `POST /v1/audit-tells`; MCP tool `audit_tells`.
- `references/design-method.md`, the method of Anthropic's `frontend-design` skill (Apache License 2.0) rewritten under the house rules: subject first, a token plan reviewed before code, one bold element, one motion moment, screenshots from headless Chrome, interface writing. Typeface, palette and sizes stay the house's own.

### Fixed

- **A mistyped option answers under `--json`.** The command printed its message on
  stderr and left stdout empty, so a caller parsing JSON got nothing. It now
  prints the failed envelope too. The exit code stays 2.
- **The package installs on an Intel Mac again.** `mcp` pulls `cryptography`,
  whose last wheel for macOS x86_64 is 48.0.1. Above it, the installer compiled
  Rust sources and the whole install failed. Intel Macs now stop at 48.0.1;
  every other machine takes the latest.
- **`sprezzature-ui-i18n-audit --fix` keeps a message whole.** A table laid out
  with one locale per line gave each line its own id, so the English and the
  French were two messages and `t()` answered in English to a French reader.
- **The catalogue that `--fix` creates declares each locale it holds.** It said
  `locales: [en]` over French text. A list the author wrote is left alone; the
  output names what it lacks.
- **Nothing flagged stays in the code without a word.** `--fix` names the
  f-string prompts it leaves.
- **A file that is not text is no longer clean.** A picture or a UTF-16 page gave
  "0 findings" and exit 0 on both audits. They now exit 2 with one line that
  names the file. `POST /v1/i18n-audit` answers 422.
- `SPREZZATURE_UI_PORT=abc` ended `sprezzature-ui-mcp --help` in a traceback. The
  command now names the bad value.
- **Accents survive.** A Python file with a `coding:` line is read with its own
  encoding, as is one that starts with a byte-order mark, which used to be
  reported as not parsing (`I18N000`). A text whose file is not UTF-8 is no
  longer written into the catalogue with a replacement character.
- The next step printed by `--fix` names the project folder (`--dir`) when the
  catalogue is elsewhere. `sprezzature-ui-i18n-make` names the catalogue that is
  not UTF-8 instead of a byte offset alone.
- `POST /v1/audit-tells` answered 500 to a page of thousands of nested tags. The
  tree now stops at 128 levels; what is nested deeper is read as a sibling.
- The documents said nine rules where the tells audit has fourteen, left
  `audit_tells` out of the MCP tools, never named `I18N000`. Their example request
  to `/v1/audit-tells` found nothing.

## [1.4.0] — 2026-12-10

### Added

- Every command line ends its `--help` on one line, after a blank one: `⭐️ on GitHub: https://github.com/warith-harchaoui/sprezzature-ui`. A test checks it for each console script. README.md and LISEZMOI.md carry one invitation to star the repository, right after the paragraph that says what the tool does.
- `sprezzature-ui-i18n-audit --json --fix` prints one JSON object (`written`, `catalog`, `notes`, `findings`); `--json` used to be accepted with `--fix` and ignored.
- `sprezzature_ui.load_catalog`, the catalogue reader both tools now share.
- `tests/test_the_shipped_components_work.py`: static guards for each defect class below, and a byte-for-byte check that `assets/` and `references/` equal the copies shipped under `sprezzature_ui/skill/`.

### Fixed

- **The shipped components work once copied** (found by rendering each one in headless Chrome at 375 and 1280 px, light and dark, left-to-right and right-to-left):
  - the dialog buttons of the starter page and of `modal.html` sat outside `<form method="dialog">` and did nothing;
  - `theme-toggle.html` imported `./theme.js`, which never shipped, so its module died on line one; the wiring now carries its own `applyTheme`, a roving tabindex, and arrows that follow the reading direction;
  - the switch knob in `form-field.html` carried `peer-checked:` without being a sibling of the peer and never moved;
  - the navigation bar overflowed a 375 px screen by 40 px;
  - the IBAN field offered a number pad for a value that starts with letters, and its `maxlength="34"` ignored the spaces the formatter adds;
  - `separator-dark`, `surface-quaternary` and `animate-in fade-in` named no token and compiled to nothing;
  - an unguarded `localStorage` stopped a whole module where storage is refused;
  - the starter page asked the server for a `/favicon.svg` nothing ships.
- **Contrast**: white on brand blue is 3.52:1 and the secondary label 3.3:1. Filled buttons use the new `ink` tones (blue `#0073E9`, the deraison.ai button blue, red `#E00005`, green `#217E38`); `label.secondary` is 75 % opaque; `label.tertiary` no longer colours text.
- **Type**: Roboto at two weights (400, 700) and three sizes (13, 17, 36 px), no spaced capitals, in the components, the starter page, the charts and every code sample of the references.
- Right-to-left: logical classes (`ms-`, `start-`, `text-start`, `border-e`) throughout; `aria-current` on the current tab; 44 px targets; a visible focus ring on every control; one `figcaption` per figure; the inherited "F" logo reads "S".
- **i18n catalogue**: `no` (Norwegian) loaded as the boolean `False` under YAML 1.1, a message id `404:` as an integer, and both crashed the compile; a catalogue holding a list, or `gui:` with nothing under it, crashed `--fix`. One reader now handles all of them and names the file in a one-line error.
- `--fix` wrote JavaScript escapes (`\n`, `\u00e9`) into the catalogue as backslashes and letters; they are decoded.
- Hebrew, Persian, Urdu and a dozen more locale codes are recognised as translation-table keys.
- The emitted `i18n.js` reads `fr` for a page in `fr-CA` instead of falling back to the source locale, and a missing `i18n.json` says its name instead of "Unexpected token <".
- `POST /v1/i18n-audit` answers 200 on a NUL byte in Python source (a `ValueError` on 3.10 and 3.11) and on nesting deep enough to raise `RecursionError`, and refuses a `source` above 2,000,000 characters with 413.

### Removed

- `assets/.DS_Store` from the repository.

## [1.3.1] — 2026-11-19


### Changed

- The licence line reads `Copyright (c) 2026, Warith Harchaoui` in LICENSE, README.md and LISEZMOI.md; the licence is unchanged, BSD 3-Clause.
- The project name is written `sprezzature`, all lowercase, even at the start of a sentence, in every displayed string and document (API title, MCP server description, comments, examples). Code identifiers such as `SprezzatureCommand` and `SPREZZATURE_*` do not change.
- **The colours follow [deraison.ai/colors](https://deraison.ai/colors)**,
  the source of truth for every colour in the suite, as
  `sprezzature-colors` 1.4.0 does. The references now point there instead
  of recopying every value, and keep the hex codes that generated code
  needs.
  - **corporate**: Apple's system colours of June 9, 2025. Red `#FF383C`,
    orange `#FF8D28`, green `#34C759`, turquoise `#00C3D0`, blue `#0088FF`,
    purple `#CB30E0`, brown `#AC7F5E`, gray `#8E8E93`; yellow, pink and
    black unchanged. Every light tint follows, and the dark-mode values
    are Apple's of the same date (blue `#0091FF`, red `#FF4245`, orange
    `#FF9230`, yellow `#FFD600`, purple `#DB34F2`, turquoise `#00D2E0`).
  - **academic** (OKABE and ITO, readable with colour blindness) and
    **print** (checked for offset printing on coated paper) are named
    beside corporate where a reference discusses palettes. The academic
    red is `#E73121` and its pink `#FF8082`.
  - **white has left the palette lists**, as on the site on 2026-11-13.
    It stays the page surface.
- Touched: `color-psychology.md`, `dataviz-color-palettes.md` (the
  sequential blue ramp is recomputed from `#0088FF`), `stack-tailwind.md`,
  `charts-svg.md`, `ui-guidelines/foundations/color.md`, `app-icons.md`,
  `focus-and-selection.md`, the skill's rule 7, the starter page, the chart
  and full-screen figure components, and the "how it works" diagrams
  (redrawn by the hub's `make_brick_diagram.py`). The positioning maps keep
  their colours: `standpoint` draws them, and its palette is its own.

## [1.3.0] — 2026-11-12

### Added

- **The skill ships inside the package.** `SKILL.md`, its `references/`
  (trigger catalogue included) and its `assets/` (starter page, components,
  snippets, the three Roboto families) now live in `sprezzature_ui/skill/`
  and travel in the wheel, so `pip install sprezzature-ui` carries all five
  surfaces: the library, the CLI (command-line interface, a program you run
  by typing a command in a terminal) in click, the HTTP (HyperText
  Transfer Protocol, the language a browser speaks) API (application
  programming interface, the routes a program calls) in FastAPI with its `Dockerfile` and `docker-compose.yml`, the MCP
  (Model Context Protocol, the protocol through which AI agents call tools in
  English) server through fastapi-mcp, and the skill. Until now the skill
  lived only in the `sprezzature` hub.
- **`sprezzature-ui-skill`**, also `sprezzature-ui skill`, says whether the
  copy an agent reads is in step with the package. `--install` copies it into
  `~/.claude/skills/sprezzature-ui`, moving any previous copy to
  `~/.claude/skills-superseded/`; `--agent opencode` targets
  `~/.opencode/skills`; `--path` prints where `pip` put it.
- **`sprezzature_ui.skill_path()`** returns the skill folder.

### Docs

- README, LISEZMOI, `TRIGGERS.md`, `EXAMPLES.md`, `CODING.md`,
  `CONTRIBUTING.md` and the skill describe the skill surface. They said the
  wheel did not carry the reference files, the fonts or the components, and
  linked a `SKILL.md` in the hub that is no longer there.
- `-V` is documented where it answers: the front door, both tools and
  `sprezzature-ui-mcp`, not the skill command.
- Two dead pointers in the reference files: `simulate_cvd.py`, which nothing
  ships, is now `sprezzature-colors-cvd`, and `alt-text-ai.md` is said to live
  in the `sprezzature-accessibility` repository rather than in its skill.
- `LANDSCAPE.md` and `PAYSAGE.md` count 4 765 lines of reference prose, not
  4 772. Every acronym on these pages is defined where it first appears.

## [1.2.3] — 2026-11-08

### Fixed

- **The audit no longer answers "0 findings" for files it never read.** The
  skip list was tested against the whole path, so a project under a directory
  named `build`, `dist` or `vendor` had every file dropped; it is now tested
  below the directory you name. A path that does not exist is a usage error
  (exit 2) instead of a clean result.
- **`--fix` moves what it says it moves.** An entry written on one line
  (`"nav.home": { en: "Home", fr: "Accueil" },`) was skipped whole, and its id
  stayed current, so the next object in the file was filed under it. A
  double-quoted string holding an apostrophe, which is most of French, could
  not be read and was lost without a note when another locale on the line
  could. Two-letter keys that are not locales (`id`, `to`) were lifted as
  translations. A locale unreadable beside a readable one is now reported.
- **A string with no message id is filed under `<file>.line<N>`**, not
  `line<N>`, which gave two files one id and left the second unmoved. An id
  held by a different text says so instead of "already in the catalogue".
- **`POST /v1/i18n-audit` no longer answers 500 on a filename of its caller's
  choosing** (empty, `..`, a NUL (null, the zero character that ends a string in C) byte, too long) or on a lone surrogate in the
  source. Only the extension is used; the name is reported back as sent.
- **`sprezzature-ui-mcp` announces its version.** fastapi-mcp 0.4 passes the
  description in the version slot of the MCP server, so hosts were told the
  version was a sentence.

## [1.2.2] — 2026-11-05

### Docs

- **The reference files in this repository name commands that exist.** Five
  of them had fallen behind the skill copy in the suite: they pointed at
  `dataviz/scripts/validate_palette.js`, which nothing ships, and at
  `python sprezzature-colors/scripts/palette_to_tailwind.py` and
  `sprezzature-ux-laws/scripts/audit_laws_of_ux.py`, paths that resolve only
  in a clone. They now name `sprezzature-colors-contrast`,
  `sprezzature-colors-cvd`, `sprezzature-colors-palette-to-tailwind` and
  `sprezzature-ux-laws-audit`, as the skill does. `assets/snippets/INDEX.md`
  says the snippet test lives in the suite repository, since this one has no
  `tests/test_snippet_catalog.py`.
- **The light turquoise is `#C0E7E7`**, the `LightHex` of
  `sprezzature-colors/references/palette.csv` since that package corrected
  it in September. The starter page, `stack-tailwind.md`,
  `ui-guidelines/foundations/color.md` and `color-psychology.md` still
  carried the old `#00FFEF`. Black text on the new tint is 15.8:1.

## [1.2.1] — 2026-11-05

### Changed

- The front door `sprezzature-ui` (and `make-ui`) answers `-V` as well as
  `--version`, like every per-tool command already did; it was a usage
  error. `tests/test_the_front_door_answers_both_version_flags.py` holds
  both flags against the installed version.

## [1.2.0] — 2026-11-05

### Fixed

- **The audit is stdlib-only, as the documentation said.** `audit_i18n`
  imported PyYAML at the top of the module, so `from sprezzature_ui import
  audit_path` loaded it for a caller who only audits, while the README,
  `CODING.md` and the package docstring said otherwise. PyYAML is now
  imported inside `fix()`, the only code that writes YAML (YAML Ain't Markup Language,
  a configuration format written as indented `key: value` lines), and
  `tests/test_the_surfaces_agree.py` asks a fresh interpreter whether
  `yaml` or `click` was loaded.
- **The pre-commit hook passes `.cjs` and `.htm` files**, which the audit
  reads and the hook's `files:` pattern left out.
- **`emit_python` is exported** beside `emit_loader`: the library reached
  three of the make tool's four steps.

### Docs

- **The figure, its alt text, `LANDSCAPE.md` and `PAYSAGE.md`** said the
  audit finds sentences in HTML attributes and in prompt templates. It
  finds translation tables in JavaScript and HTML and prompt constants in
  Python; the make tool emits two loaders, not one. Spec edited, figure
  redrawn. The `sprezzature-ui tools` line for `i18n-make` said one loader
  too.
- **`README.md` and `LISEZMOI.md`** list the hook's file types from the
  hook itself, and `emit_python` among the library exports, as does
  `TRIGGERS.md`.
- **`assets/snippets/INDEX.md`** names the installed commands
  (`sprezzature-ux-laws-audit`, `sprezzature-accessibility-lint`) instead
  of script paths in a clone, and places `tests/test_snippet_catalog.py`
  in the monorepo.
- **The emitted `i18n_prompts.py`** said it read JSON (JavaScript Object
  Notation, a text format in which programs store data as named fields) to avoid an `[i18n]`
  extra that no longer exists.

## [1.1.0] — 2026-11-04: click everywhere, and the documentation says what the code does

### Changed

- **Every command is click.** `sprezzature-ui-i18n-audit`,
  `sprezzature-ui-i18n-make` and `sprezzature-ui-mcp` were the last argparse
  parsers; they now go through `sprezzature_command` and `run_command` from
  `scripts/_click.py`, the helper the rest of the suite uses. Options, defaults,
  positional `PATHS`, exit codes (2 on a usage error) and `main(argv=None)` are
  unchanged. `-V` printed `1.5.0`, a version copied from another package; it
  prints the package version, `1.0.0`. `scripts/_argparse.py` is deleted.
  `tests/test_every_command_can_start.py` now demands a click `Usage:` line
  from every console script and refuses an argparse import in the package.
- **The container serves `/mcp`.** The image ran `uvicorn
  sprezzature_ui.api:app`, which never imports `sprezzature_ui.mcp` and so
  never mounts the MCP endpoint. Its command, and the compose service's, is
  now `sprezzature-ui-mcp --host 0.0.0.0 --port 8000`: one process answers
  `/health`, `/v1/i18n-audit` and `/mcp` on port 8000.
- **`CONTRIBUTING.md` says how to run `pytest -m eval`.** The eval suite
  imports `best-engine-ai-helper`, `langdetect` and `deepeval`; the exact
  install line is written there. They stay out of `[dev]`: `deepeval` brings
  `openai`, `grpcio` and three pytest plugins into every default run.

### Docs

The Markdown now says what the code does on 2026-11-04. Each claim below was
checked against the code, by `--help` or by a run.

- **`README.md` and `LISEZMOI.md`.** The install section listed three
  `pip install` lines that had become identical once the extras were folded
  in; it is one line now. `sprezzature-ui-i18n-make locales/i18n.yaml` took
  a positional argument the command does not accept: the catalogue is found
  through `--dir`. Added what was missing: the five surfaces in one table,
  the flags of both commands (`--json`, `--fix`, `--catalog`, `--dir`,
  `--init`, `--compile`, `--emit-loader`, `--emit-python`), the
  `sprezzature-ui tools` sub-command, the exit code of `--fix` (still 1),
  the request and response fields of `POST /v1/i18n-audit`, the MCP server
  with its `/mcp` endpoint and its two tools, Docker and compose, the two
  rules and the file types each reads, and the three-Roboto rule. The two
  files now have the same sections in the same order, and the French one
  has non-breaking spaces before `:` and `;`.
- **`TRIGGERS.md`.** The generalisation now routes on the domain's closed
  vocabulary instead of sample phrasings. Added a table of every tool and
  the request it answers, the `health` MCP tool, `sprezzature-ui tools`,
  `sprezzature-ui-mcp`, the HTTP and library columns, and the `.cjs`,
  `.jsx`, `.tsx` and `.htm` files the audit also reads.
- **`EXAMPLES.md`.** "One route" became one working route beside
  `GET /health`. Added the MCP server, a `POST` example and the compose
  command that runs the audit. Dropped a timing claim nobody measured.
- **`CODING.md`.** PyYAML was described as the dependency of an `i18n`
  extra that no longer exists. A new tool was said to be picked up by
  adding an entry point; it has to go in `TOOLS` in
  `sprezzature_ui/_tools.py` as well.
- **`CONTRIBUTING.md`.** Detector tests live in `tests/test_i18n.py`, not in
  the extraction tests. Said how to run the `eval` suite and what it imports
  that `[dev]` does not install.
- **`references/`.** `stack-vanilla-js.md` taught a translation table kept
  in a JavaScript object, which is what `I18N001` exists to flag; it now
  shows the emitted `locales/i18n.js` loader. `checklist.md` cited
  `tests/test_dogfood_audits.py`, which does not exist. The guards are
  `tests/test_the_shipped_markup.py` (accessibility lint, every shipped HTML
  file) and the monorepo's `tests/test_snippet_catalog.py` (both auditors,
  snippets only). `stack-tailwind.md` named `scripts/validate.py`,
  which is in no repository; the suite's validator is the monorepo's
  `scripts/validate_content.py`. `material-design.md` asked for a typeface
  "not Roboto"; it means not Roboto Flex. `ui-guidelines/foundations/images.md`
  installed alt-text drafting from a requirements file and claimed Python
  3.9; it is `pip install sprezzature-accessibility`, on Python 3.10 to 3.13.
  Two links to `alt-text-ai.md` and `meta-tags.md` now name the brick that
  holds them.
- **Docstrings and help strings.** The MCP module named three colour tools
  and three accessibility tools this server does not have, and announced
  itself to MCP hosts as "Sprezzature Accessibility". The `audit_i18n`
  docstring listed `TEMPLATE` and `SYSTEM` among the prompt names the rule
  matches; it matches `PROMPT` and `INSTRUCTION` only. Four messages and the
  `sprezzature-ui --help` epilog still spoke of an extra to install. The
  `pyproject.toml` comment said `make-ui` read its flags with argparse.
- **`sprezzature-ui tools`** lost a branch that named an extra to install.
  No entry of the tool table carries one, so the branch could not run; the
  output is unchanged. An eval-suite skip reason named a `[lang]` extra that
  does not exist.

### Changed — one `pip install`

**Everything this package does now installs with it.** 4 extras became
**one**, and it is not a feature: `[dev]` is the test toolchain.

  The i18n catalogue reader (PyYAML) and both surfaces. The base was **one**
  dependency.

Measured across the suite before touching anything: **59 extras over eleven
repositories**, and **six bricks whose base was a single dependency** — so
`pip install <brick>` installed almost nothing and did almost nothing, and
choosing the right extra was a thing a reader had to know *before* the package
could do its job. Here the base goes from **1** to **7**
dependencies.

All eleven unions were dry-run resolved in a clean venv before any manifest was
edited, so this is a measured feasibility and not an optimistic one.

### Fixed — the places that encoded the extras

Install lines, error messages, docstrings, the `Dockerfile`, the CI (continuous integration, the
checks a server runs on every push) workflow and
the README/LISEZMOI install sections all named extras that no longer exist. pip
treats an unknown extra as a **warning and exits 0**, so none of these would
have failed loudly: they would have quietly installed nothing.

The hub's `test_no_document_promises_an_extra_that_does_not_exist` found the
cross-repository ones — a document in one brick naming another brick's extra —
which no per-repository pass would have caught.

### Added

- **`CODING.md`, `CONTRIBUTING.md`, `EXAMPLES.md` and `TRIGGERS.md`**, the
  four root documents the other bricks carry and this one went out without.
  `EXAMPLES.md` is a worked invocation per tool; `TRIGGERS.md` is the
  routing file an agent reads, and it leads with the distinction that gets
  this package mis-routed: writing an interface is the model's work, read
  from `references/`, and only the i18n audit is a command. A guard in the
  monorepo now asks the question of all nine bricks.

### Fixed

- **The Python example in `README.md` did not run as written.** It showed
  `audit_path` alone, which reads one file and takes a `Path`; pointing it
  at a directory raises `AttributeError` on `str.suffix`. `EXAMPLES.md`
  pairs it with `gather`, which is the half that walks a tree, and the
  pair was run before it was written down.
- **`LISEZMOI.md` was short two sections the English file has**, "from
  Python" and "over HTTP", and its pre-commit snippet used `repo: local`
  where the English one names the published repository and a `rev`. A
  reader of the French file could not copy a working hook. The charter asks
  for strict parity between the two; this is it.

## [1.0.0] — 2026-10-18

First release as a standalone package, and the last of the suite's ten
bricks to be extracted.

### Added

- **The i18n pair, as commands.** `sprezzature-ui-i18n-audit` finds the
  translations embedded in JavaScript and HTML and the LLM (large language model, an AI
  that reads and writes text) prompts inlined
  in Python; `sprezzature-ui-i18n-make` scaffolds the catalogue they belong
  in, compiles it and emits the loader. Both reachable through either front
  door — `make-ui` with argparse, `sprezzature-ui` with click.
- **A library, an HTTP route and an MCP tool** over the audit, plus a
  pre-commit hook. The audit is stdlib-only, which is what makes the hook
  worth keeping.

### Changed

- **Narrow on purpose, and declared as such.** Writing an interface is the
  model's work guided by `SKILL.md`; no route can carry it. The exemption is
  named in the monorepo's `SURFACES.md` with this as the reason, rather than
  left as a gap somebody later mistakes for an oversight.
- **`validate.py` did not come.** It validates whichever skill folder it
  sits in — a gate on the monorepo's own contents, not a tool for anyone's
  project. It stays there, beside `validate_skill.py`, which does the YAML
  half of the same job.

### Fixed

- **The HTTP route leaked the server's scratch directory.** Serving a
  text-in API over a path-based auditor means writing a temporary file, and
  the findings came back naming it. A caller who posted a string now gets
  their own filename back.

[1.0.0]: https://github.com/warith-harchaoui/sprezzature-ui/releases/tag/v1.0.0
