#!/usr/bin/env python3
"""
audit_i18n
==========

Static audit half of the sprezzature-ui unified-i18n rule: translatable strings
— GUI labels and LLM prompts — belong in one per-project catalog,
``locales/i18n.yaml``, never embedded in JavaScript or inlined in Python.

This script flags the two violations of that rule, deterministically and
without a browser, a model, or the network:

- I18N000 — a ``.py`` file that does not parse (a warning): nothing in it
  was checked, so it is reported rather than passed as clean.
- I18N001 — a translation dictionary embedded in JS / HTML: an object
  literal that maps locale codes (``en``, ``fr``, …) to strings, or a variable
  named ``i18n`` / ``translations`` / ``messages`` / ``locales`` / ``strings``
  assigned an object literal. Those belong in ``locales/i18n.yaml``.
- I18N002 — an LLM prompt inlined in Python: a module- or class-level
  constant whose name contains ``PROMPT`` or ``INSTRUCTION`` (any case)
  assigned a string literal or an f-string, instead of being loaded from
  ``locales/i18n.yaml`` (or a ``prompts/*.yaml`` catalog).

It is the counterpart to :mod:`i18n_make` (the make half). Output is one JSON
envelope (``--json``) or human-readable lines, plus an exit code (0 clean, 1 on
any finding, 2 on a path that does not exist), for ``pre-commit`` and CI.

Extraction (``--fix``)
----------------------

Finding a string in code is half the job; the other half is getting it into the
catalogue, and copying it by hand is how a rule stops being followed.
``--fix`` writes every string it can read confidently into
``locales/i18n.yaml`` — Python prompt constants under ``prompts:``, with
``validated:`` set to the catalogue's source locale, because the language the
prompt was written in *is* the language it was tried in; JS locale tables under
``gui:``.

It does **not** rewrite the call site, and that is deliberate rather than
unfinished. ``pybabel extract`` does not either: it writes the catalogue and
leaves marking the string to the author, because only the author knows which id
the call should use and whether the surrounding code wants a plural form or a
placeholder. So ``--fix`` prints the line to paste for each string it moved,
and anything it could not parse with certainty is reported as needing a hand —
never dropped in silence.

Usage
-----
::

    # Audit a project tree (or explicit files) for i18n-in-code violations
    python audit_i18n.py app.js index.html engine.py
    python audit_i18n.py --json src/            # machine-readable, recurse dirs

    # Move what it finds into locales/i18n.yaml, and say what to paste
    python audit_i18n.py --fix src/

    # 0 = clean, 1 = at least one finding
    python audit_i18n.py src/ && echo "i18n clean"

Author
------
`Warith HARCHAOUI, Ph.D. <https://www.linkedin.com/in/warith-harchaoui/>`_
"""

from __future__ import annotations

import ast
import io
import re
import shlex
import sys
import tokenize
from pathlib import Path
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    import click

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _readable import refuse_binary  # noqa: E402

#: File extensions treated as GUI code (checked for I18N001).
JS_EXTS: tuple[str, ...] = (".js", ".mjs", ".cjs", ".jsx", ".ts", ".tsx", ".html", ".htm")

#: File extensions treated as Python (checked for I18N002).
PY_EXTS: tuple[str, ...] = (".py",)

#: Variable names that, when assigned an object literal in JS, are a
#: translation catalog living in code rather than in locales/i18n.yaml.
_JS_I18N_NAMES = r"(?:i18n|translations?|messages|locales|strings|dictionary|langs?|LOCALES|I18N|TRANSLATIONS|MESSAGES)"

#: `const i18n = {`, `let translations = {`, `window.MESSAGES = {`, … — a
#: named translation table declared in JS.
_JS_NAMED_TABLE = re.compile(
    r"(?:const|let|var|window\.\w*\.?|\bexport\s+const)\s*" + _JS_I18N_NAMES + r"\s*=\s*\{",
    re.IGNORECASE,
)

#: The locale codes the audit recognises as keys of a translation table.
#: Hebrew, Persian and Urdu were missing, so a right-to-left table keyed
#: ``{ en: …, he: … }`` held one known code and passed. Left out on purpose:
#: ``id`` and ``no`` and ``is`` (an id, a number and a flag far more often than
#: Indonesian, Norwegian and Icelandic), ``th`` and ``tr`` (table cells and
#: rows in markup builders).
_LOCALE_CODES: frozenset[str] = frozenset(
    "en fr es de it pt nl ja zh ko ru ar hi "
    "he fa ur pl sv da fi nb cs el uk vi ro hu bg hr sk ca bn".split()
)

#: An object literal whose keys are locale codes mapping to string/object
#: values — e.g. ``{ en: "Save", fr: "Enregistrer" }`` — regardless of the
#: variable name. We require at least TWO distinct locale keys so a lone
#: ``{ en: ... }`` config object is not mistaken for a catalog.
_LOCALE_KEY = re.compile(
    r"""["']?\b(""" + "|".join(sorted(_LOCALE_CODES)) + r""")\b["']?\s*:\s*["'{]""",
    re.IGNORECASE,
)

#: Python constant names that signal an LLM prompt (I18N002) when assigned a
#: string literal directly rather than loaded from a catalog. Deliberately
#: narrow to ``PROMPT`` / ``INSTRUCTION``: a bare ``*_TEMPLATE`` matches HTML /
#: string templates (e.g. ``PAGE_TEMPLATE``) that are NOT prompts, so it is
#: excluded to keep the rule precise (prompts are ~always named ``*PROMPT*``).
_PY_PROMPT_NAME = re.compile(r"(PROMPT|INSTRUCTION)", re.IGNORECASE)

#: What ``ast.parse`` raises on source it cannot read. SyntaxError alone was
#: the 3.12 behaviour for a NUL byte; on 3.10 and 3.11, the floor this package
#: promises, the same file raises ValueError, and a deeply nested expression
#: raises RecursionError or MemoryError on any version. Each one turned a
#: posted file into a 500 from the HTTP surface.
_UNPARSEABLE: tuple[type[BaseException], ...] = (
    SyntaxError,
    ValueError,
    RecursionError,
    MemoryError,
)

#: The key naming the locale a prompt was engineered and tested in. Same
#: spelling as :mod:`i18n_make`, because a string extracted here has to be
#: resolvable by the runtime that module emits.
VALIDATED_KEY: str = "validated"

#: What a byte that is not text becomes when a file is read leniently.
_NOT_TEXT = "\ufffd"


def _python_source(path: Path) -> str:
    """The text of a Python file, decoded the way Python decodes it.

    A byte-order mark and a ``# -*- coding: … -*-`` line are both valid
    Python. Read as plain UTF-8, the first made the file "could not parse" and
    the second turned its accents into U+FFFD on the way to the catalogue.
    """
    raw = path.read_bytes()
    try:
        encoding, _ = tokenize.detect_encoding(io.BytesIO(raw).readline)
    except SyntaxError:  # no declaration and not UTF-8, or an unknown codec
        encoding = "utf-8"
    return raw.decode(encoding, errors="replace")


def _finding(
    rule: str, severity: str, path: str, line: int, message: str, snippet: str
) -> dict[str, Any]:
    """Build one finding dict in the shared auditor shape.

    Parameters
    ----------
    rule : str
        Stable rule id (``I18N000`` / ``I18N001`` / ``I18N002``).
    severity : str
        ``"error"`` — every i18n-in-code hit blocks by default; ``"warning"``
        for a file that could not be read (``I18N000``).
    path : str
        File the finding is in.
    line : int
        1-based line number.
    message : str
        Human-readable explanation + the fix ("move to locales/i18n.yaml").
    snippet : str
        The offending source line, stripped.

    Returns
    -------
    dict
        A single finding, JSON-serialisable.
    """
    return {
        "rule": rule,
        "severity": severity,
        "path": path,
        "line": line,
        "message": message,
        "snippet": snippet,
    }


def audit_js(path: Path) -> list[dict[str, Any]]:
    """Flag GUI translation dictionaries embedded in a JS / HTML file (I18N001).

    Two detectors, deduplicated per line: a translation table declared under a
    telltale name (``const i18n = {``), and any object literal that maps two or
    more locale codes to values (``{ en: …, fr: … }``).

    Parameters
    ----------
    path : pathlib.Path
        A ``.js`` / ``.ts`` / ``.html`` (etc.) file.

    Returns
    -------
    list of dict
        Findings; empty when the file keeps its strings out of code.

    Raises
    ------
    ValueError
        When the file is not UTF-8 text (a binary file, a UTF-16 page).

    Examples
    --------
    >>> import tempfile, pathlib
    >>> p = pathlib.Path(tempfile.mkstemp(suffix=".js")[1])
    >>> _ = p.write_text('const i18n = { en: "Save", fr: "Enregistrer" };')
    >>> [f["rule"] for f in audit_js(p)]
    ['I18N001']
    """
    findings: list[dict[str, Any]] = []
    refuse_binary(path)
    text = path.read_text(encoding="utf-8", errors="replace")
    flagged_lines: set[int] = set()
    for i, line in enumerate(text.splitlines(), start=1):
        # Detector 1: a named translation table (const i18n = { … ).
        if _JS_NAMED_TABLE.search(line):
            flagged_lines.add(i)
            continue
        # Detector 2: an inline object literal keyed by >= 2 locale codes.
        # Count DISTINCT locale keys on the line so `{ en: x }` alone (a
        # plausible non-catalog config) does not trip the rule.
        distinct = {m.group(1).lower() for m in _LOCALE_KEY.finditer(line)}
        if len(distinct) >= 2:
            flagged_lines.add(i)
    lines = text.splitlines()
    for i in sorted(flagged_lines):
        findings.append(
            _finding(
                "I18N001",
                "error",
                str(path),
                i,
                "GUI translations embedded in JS/HTML — move them to locales/i18n.yaml "
                "and load via the compiled locales/i18n.json (see i18n_make.py).",
                lines[i - 1].strip()[:160],
            )
        )
    return findings


def audit_py(path: Path) -> list[dict[str, Any]]:
    """Flag LLM prompts inlined in a Python file (I18N002).

    Walks the AST for module- or class-level assignments whose target name
    looks like a prompt (``*PROMPT*`` / ``*INSTRUCTION*``, case-insensitive)
    and whose value is a string literal. Loading a prompt
    from a catalog (``load_prompt(...)`` / ``render_prompt(...)``) is a call,
    not a constant string, so compliant code is never flagged.

    Parameters
    ----------
    path : pathlib.Path
        A ``.py`` file.

    Returns
    -------
    list of dict
        Findings; empty when prompts are loaded from a catalog, one I18N000
        warning when the file does not parse.
    """
    findings: list[dict[str, Any]] = []
    try:
        tree = ast.parse(_python_source(path))
    except _UNPARSEABLE as exc:
        # Not valid Python (a template, a fragment): nothing could be read, and
        # an empty list would report a file the audit never saw as clean.
        findings.append(
            _finding(
                "I18N000",
                "warning",
                str(path),
                getattr(exc, "lineno", None) or 1,
                f"could not parse this file as Python ({type(exc).__name__}), "
                "so no prompt in it was checked.",
                path.name,
            )
        )
        return findings

    def check(name: str, value: ast.expr, lineno: int) -> None:
        # Only string-literal values count; a ``load_prompt(...)`` call is fine.
        """Flag a string-literal GUI/prompt value that should live in ``locales/i18n.yaml``."""
        is_str = isinstance(value, ast.Constant) and isinstance(value.value, str)
        # A joined f-string (ast.JoinedStr) built inline is also an inlined prompt.
        is_fstr = isinstance(value, ast.JoinedStr)
        if (is_str or is_fstr) and _PY_PROMPT_NAME.search(name):
            findings.append(
                _finding(
                    "I18N002",
                    "error",
                    str(path),
                    lineno,
                    f"LLM prompt '{name}' inlined in Python — move it to "
                    "locales/i18n.yaml (prompts:) or a prompts/*.yaml catalog and load it.",
                    name,
                )
            )

    # Only module top-level + class-body assignments (constants), not locals.
    bodies: list[ast.stmt] = list(tree.body)
    for node in tree.body:
        if isinstance(node, ast.ClassDef):
            bodies.extend(node.body)
    for node in bodies:
        if isinstance(node, ast.Assign):
            for tgt in node.targets:
                if isinstance(tgt, ast.Name):
                    check(tgt.id, node.value, node.lineno)
        elif (
            isinstance(node, ast.AnnAssign)
            and isinstance(node.target, ast.Name)
            and node.value is not None
        ):
            check(node.target.id, node.value, node.lineno)
    return findings


def audit_path(path: Path) -> list[dict[str, Any]]:
    """Audit a single file by extension, dispatching to the JS or Python check.

    Parameters
    ----------
    path : pathlib.Path
        File to audit.

    Returns
    -------
    list of dict
        Findings for the file (empty if the extension is not audited).
    """
    suffix = path.suffix.lower()
    if suffix in JS_EXTS:
        return audit_js(path)
    if suffix in PY_EXTS:
        return audit_py(path)
    return []


# ── Extraction (--fix) ──────────────────────────────────────────────────────

#: A locale-keyed pair inside a JS object literal: ``en: "Save"``. Only the
#: single-line string form is lifted; a nested object or a template literal is
#: reported for a hand instead of guessed at.
_JS_PAIR = re.compile(
    r"""["']?\b(?P<locale>[a-z]{2}(?:-[A-Za-z]{2})?)\b["']?\s*:\s*"""
    r"""(?P<quote>["'])(?P<text>(?:(?!(?P=quote))[^\\]|\\.)*)(?P=quote)"""
)

#: The id a JS table entry sits under: ``"app.title": {`` or ``save: {``.
_JS_ENTRY_ID = re.compile(r"""^\s*["']?(?P<id>[\w.\-]+)["']?\s*:\s*\{""")

#: The line that ends an entry opened on an earlier one. Without it, the id
#: stayed current for the rest of the file, and whatever object came next was
#: filed under the last message of the table.
_JS_ENTRY_CLOSE = re.compile(r"^\s*\}")

#: One escape sequence inside a JS string literal.
_JS_ESCAPE = re.compile(r"\\(u\{[0-9A-Fa-f]+\}|u[0-9A-Fa-f]{4}|x[0-9A-Fa-f]{2}|.)", re.S)

#: The single-character escapes JavaScript defines; any other ``\c`` is ``c``.
_JS_SIMPLE = {"n": "\n", "t": "\t", "r": "\r", "b": "\b", "f": "\f", "v": "\v", "0": "\0"}


def _js_unescape(text: str) -> str:
    """The string a JS literal's source text stands for.

    Only ``\\"`` and ``\\'`` were undone, so ``"Line\\nbreak"`` and
    ``"caf\\u00e9"`` reached the catalogue as a backslash and letters: the
    catalogue then held a different text from the one the page displayed.
    """

    def one(match: re.Match[str]) -> str:
        body = match.group(1)
        try:
            if body.startswith("u{"):
                return chr(int(body[2:-1], 16))
            if body[0] in "ux" and len(body) > 1:
                return chr(int(body[1:], 16))
        except ValueError:  # \\u{110000}: beyond Unicode, left as written
            return match.group(0)
        return _JS_SIMPLE.get(body, body)

    decoded = _JS_ESCAPE.sub(one, text)
    # "\\uD83D\\uDE00" is one emoji written as a UTF-16 pair; join the halves.
    return decoded.encode("utf-16", "surrogatepass").decode("utf-16", "replace")


def _primary(locale: str) -> str:
    """The language part of a locale key: ``pt-BR`` reads as ``pt``."""
    return locale.split("-")[0].lower()


def _message_id(constant: str) -> str:
    """A catalogue id for a Python constant name.

    ``SUMMARIZE_SYSTEM_PROMPT`` becomes ``summarize.system.prompt``: dotted,
    lower case, which is the shape the rest of the catalogue uses and what
    makes an id self-disambiguating. gettext needs ``pgettext`` for context
    precisely because its key is the English text instead.
    """
    return ".".join(part.lower() for part in constant.split("_") if part)


def extract_py(path: Path) -> list[tuple[str, str, int]]:
    """Prompt constants to lift out of a Python file.

    Returns
    -------
    list of tuple
        ``(message_id, text, lineno)`` per module- or class-level constant whose
        name looks like a prompt and whose value is a plain string literal. An
        f-string is skipped on purpose: its placeholders are code, and moving it
        verbatim into the catalogue would turn a working interpolation into a
        literal ``{...}`` in a model's input.
    """
    try:
        tree = ast.parse(_python_source(path))
    except _UNPARSEABLE:
        return []

    found: list[tuple[str, str, int]] = []
    bodies: list[ast.stmt] = list(tree.body)
    for node in tree.body:
        if isinstance(node, ast.ClassDef):
            bodies.extend(node.body)
    for node in bodies:
        targets: list[ast.expr] = []
        value: ast.expr | None = None
        if isinstance(node, ast.Assign):
            targets, value = list(node.targets), node.value
        elif isinstance(node, ast.AnnAssign) and node.value is not None:
            targets, value = [node.target], node.value
        if value is None or not isinstance(value, ast.Constant) or not isinstance(value.value, str):
            continue
        for tgt in targets:
            if isinstance(tgt, ast.Name) and _PY_PROMPT_NAME.search(tgt.id):
                found.append((_message_id(tgt.id), value.value, node.lineno))
    return found


def extract_js(path: Path) -> tuple[dict[str, dict[str, str]], list[int]]:
    """Locale tables to lift out of a JS/HTML file.

    Returns
    -------
    tuple
        ``(entries, unparsed_lines)``. `entries` maps a message id to a
        ``{locale: text}`` dict, read from the single-line string pairs this
        can be sure of. `unparsed_lines` are the lines that matched the audit
        but held no readable pair — a nested object, a template literal, a
        value built by code. Those are returned rather than skipped so the
        caller can say so out loud: a tool that quietly extracts 9 of 12
        strings leaves three in the source and a reader believing otherwise.
    """
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    entries: dict[str, dict[str, str]] = {}
    unparsed: list[int] = []
    current_id: str | None = None
    # The id of a table that names no message of its own, while it is open.
    loose_id: str | None = None
    for number, line in enumerate(lines, 1):
        body = line
        header = _JS_ENTRY_ID.match(line)
        is_entry = header is not None and header.group("id").lower() not in _LOCALE_CODES
        if header is not None and is_entry:
            current_id = header.group("id")
            # The pairs of `"nav.home": { en: "Home", fr: "Accueil" },` are on
            # the header's own line. Skipping the line lost the whole message,
            # and left its id current for whatever object came next.
            body = line[header.end() :]
        elif _JS_ENTRY_CLOSE.match(line):
            current_id = loose_id = None
            continue

        pairs = list(_JS_PAIR.finditer(body))
        readable = {_primary(match.group("locale")) for match in pairs}
        # `{ id: "main", to: "/x" }` has the shape of a locale pair and is a
        # route. Outside an entry a line has to name a locale the audit knows.
        if current_id is None and not readable & _LOCALE_CODES:
            pairs, readable = [], set()

        # A locale key whose value this cannot read: a plural object, a value
        # built by code. Reported, not skipped, and tested locale by locale:
        # the earlier test asked only whether the line held no pair at all, so
        # `en: "Home", fr: {...}` moved the English and lost the French.
        # Two versions before that got it wrong too: one tested
        # `len(entries[bucket]) < 1` after filling it, which can never be
        # true; the other let `en: {` match the entry-header pattern, so a
        # plural table was read as a header and dropped.
        if {match.group(1).lower() for match in _LOCALE_KEY.finditer(body)} - readable:
            unparsed.append(number)

        if pairs:
            # `en: "Save", fr: "Enregistrer"` on one line, under an id or not.
            # The file name is in the fallback id because two files with a
            # table on the same line would otherwise claim the same message.
            # One locale per line is one message too: a line that opens on a
            # locale the open table lacks belongs to that table. Each line had
            # its own id, so the English and the French were two messages.
            continues = (
                loose_id is not None
                and _JS_PAIR.match(body.lstrip())
                and not {match.group("locale").lower() for match in pairs} & set(entries[loose_id])
            )
            if current_id is None and not continues:
                loose_id = f"{path.stem}.line{number}"
            bucket = current_id or loose_id or ""
            for match in pairs:
                entries.setdefault(bucket, {})[match.group("locale").lower()] = _js_unescape(
                    match.group("text")
                )
        elif "{" in body and not _LOCALE_KEY.search(body):
            loose_id = None  # another object opens here

        # `{count}` inside a string must not read as the end of the entry, so
        # only the last character of the line counts.
        if is_entry and body.rstrip().rstrip(",;").endswith("}"):
            current_id = None

    # An entry that never named a locale is an object, not a message.
    entries = {
        id_: by_locale
        for id_, by_locale in entries.items()
        if {_primary(locale) for locale in by_locale} & _LOCALE_CODES
    }
    return entries, unparsed


#: Why a string stays where it is when its file holds bytes that are not text.
_UNREADABLE_TEXT = (
    "holds bytes that are not UTF-8 — not moved, save the file as UTF-8 and run --fix again"
)


def _next_step(catalog: Path) -> str:
    """The command that compiles ``catalog``, or why none does.

    ``sprezzature-ui-i18n-make`` reads ``<dir>/locales/i18n.yaml`` and nothing
    else, so the bare command is the right one only for the default catalogue.
    """
    if catalog.parts[-2:] != ("locales", "i18n.yaml"):
        return (
            f"sprezzature-ui-i18n-make compiles <dir>/locales/i18n.yaml: it does not read {catalog}."
        )
    root = str(catalog.parent.parent)
    where = "" if root == "." else f" --dir {shlex.quote(root)}"
    return f"Re-run `sprezzature-ui-i18n-make --compile{where}` to rebuild the JSON."


def fix(paths: list[Path], catalog: Path) -> tuple[int, list[str]]:
    """Move every confidently-readable string into `catalog`.

    Parameters
    ----------
    paths : list of pathlib.Path
        Files already audited.
    catalog : pathlib.Path
        ``locales/i18n.yaml``; created with a minimal head if absent.

    Returns
    -------
    tuple
        ``(count_written, notes)`` — how many ids were added, and one line per
        string the author still has to place by hand or call by id.
    """
    # Imported here, not at the top: the audit half is stdlib-only, and a
    # module-level import made `import sprezzature_ui` load PyYAML for a caller
    # who only audits. Only --fix writes YAML.
    try:
        import yaml
    except ImportError:  # pragma: no cover - dependency guard
        return 0, [
            "--fix writes YAML and could not import PyYAML, a base dependency "
            "of this package: reinstall with pip install sprezzature-ui"
        ]

    from i18n_make import load_catalog

    data: dict[str, Any] = {}
    if catalog.is_file():
        # The make half's reader, not a second one: a catalogue holding
        # `gui:` with nothing under it loaded as None here, and the first
        # `id in gui` raised TypeError.
        data = load_catalog(catalog)
    declared = bool(data.get("locales"))
    locales: list[str] = list(data.get("locales") or ["en"])
    source = locales[0]
    gui: dict[str, Any] = data.setdefault("gui", {})
    prompts: dict[str, Any] = data.setdefault("prompts", {})
    data["locales"] = locales

    written = 0
    notes: list[str] = []

    for path in paths:
        suffix = path.suffix.lower()
        if suffix in PY_EXTS:
            extracted = extract_py(path)
            for id_, text, lineno in extracted:
                if _NOT_TEXT in text:
                    notes.append(f"{path}:{lineno}: {id_} {_UNREADABLE_TEXT}")
                    continue
                if id_ in prompts:
                    notes.append(f"{path}:{lineno}: {id_} already in the catalogue — left alone")
                    continue
                # The language it was written in is the language it was tried
                # in. Nothing else is known to work, so nothing else is claimed.
                prompts[id_] = {VALIDATED_KEY: source, source: text}
                written += 1
                notes.append(
                    f"{path}:{lineno}: moved to prompts.{id_} (validated: {source}) — "
                    f'replace the constant with prompt("{id_}", locale).text'
                )
            # Flagged and not extracted is an f-string: name it, or a reader
            # takes "N string(s) moved" for all of them.
            moved_lines = {lineno for _, _, lineno in extracted}
            notes.extend(
                f"{path}:{found['line']}: {found['snippet']} is an f-string, whose "
                "placeholders are code — not moved, rewrite it by hand"
                for found in audit_py(path)
                if found["rule"] == "I18N002" and found["line"] not in moved_lines
            )
        elif suffix in JS_EXTS:
            entries, unparsed = extract_js(path)
            for id_, by_locale in entries.items():
                if any(_NOT_TEXT in text for text in by_locale.values()):
                    notes.append(f"{path}: {id_} {_UNREADABLE_TEXT}")
                    continue
                if id_ in gui and gui[id_] != by_locale:
                    # "Already in the catalogue" would be false here: the text
                    # that is in the catalogue is another one.
                    notes.append(
                        f"{path}: {id_} is taken by a different text in the catalogue "
                        f"— not moved, give this one its own id by hand"
                    )
                    continue
                if id_ in gui:
                    notes.append(f"{path}: {id_} already in the catalogue — left alone")
                    continue
                gui[id_] = by_locale
                written += 1
                # A language menu is built from `locales:`, so French moved in
                # has to be declared. A list the author wrote is theirs: it
                # stays, and the note below says what it lacks.
                undeclared = [code for code in by_locale if code not in locales]
                if undeclared and not declared:
                    locales.extend(undeclared)
                elif undeclared:
                    notes.append(
                        f"{catalog}: gui.{id_} holds {', '.join(sorted(undeclared))}, "
                        "which `locales:` does not declare — add it there"
                    )
                notes.append(
                    f"{path}: moved to gui.{id_} ({', '.join(sorted(by_locale))}) — "
                    f'replace the literal with t("{id_}")'
                )
            for number in unparsed:
                notes.append(
                    f"{path}:{number}: a locale here maps to something this cannot "
                    f"read — a table of messages, a plural object, a template "
                    f"literal, or a value built by code. Move it by hand: a locale mapping to "
                    f"{{one: …, other: …}} is a plural entry, which the catalogue "
                    f"takes as-is under its message id."
                )

    if written:
        catalog.parent.mkdir(parents=True, exist_ok=True)
        catalog.write_text(
            yaml.safe_dump(data, allow_unicode=True, sort_keys=False),
            encoding="utf-8",
        )
    return written, notes


def gather(paths: list[str]) -> list[Path]:
    """Expand the CLI path arguments into a sorted list of auditable files.

    Directories are walked recursively; the two audited extension groups
    (JS-family, Python) are kept, everything else is dropped. Common vendor /
    build dirs are skipped so a bundled third-party translation file does not
    produce noise.

    Parameters
    ----------
    paths : list of str
        Files and/or directories from the command line.

    Returns
    -------
    list of pathlib.Path
        Deduplicated, sorted files to audit.
    """
    skip = {"node_modules", ".git", "__pycache__", "dist", "build", "vendor", ".venv"}
    # Tested below the directory that was asked for, never on the whole path:
    # a checkout under /home/ci/build/ had every file skipped and reported
    # "0 findings", which is the one answer a gate must not give by accident.
    out: set[Path] = set()
    for raw in paths:
        p = Path(raw)
        if p.is_dir():
            for f in p.rglob("*"):
                if (
                    f.is_file()
                    and f.suffix.lower() in JS_EXTS + PY_EXTS
                    and not (set(f.relative_to(p).parts) & skip)
                ):
                    out.add(f)
        elif p.is_file():
            out.add(p)
    return sorted(out)


def _raw(text: str | None) -> str:
    """`text` with every paragraph marked so click prints it as written.

    The epilog is this module's docstring, whose usage block is laid out by
    hand. Click rewraps paragraphs by default; a ``\\b`` line in front of a
    paragraph tells it not to, which is what argparse's raw formatter did.
    """
    return "\n\n".join(f"\b\n{block}" for block in (text or "").strip().split("\n\n"))


def _build() -> click.Command:
    """The click command, built on first use rather than at import.

    ``import sprezzature_ui`` reaches the detectors above through this module,
    and they need nothing outside the standard library: that is what makes the
    audit cheap enough for a pre-commit hook and importable from any
    environment. Importing click here, inside the command line, keeps it so.
    """
    import click
    from _click import sprezzature_command

    @sprezzature_command(
        "sprezzature-ui-i18n-audit",
        help="Flag GUI translations embedded in JS/HTML and LLM prompts "
        "inlined in Python — both belong in locales/i18n.yaml.\n\n"
        "PATHS: files and/or directories to audit.",
        epilog=_raw(__doc__),
    )
    # exists=True because a mistyped path used to audit nothing and print
    # "0 findings" with exit 0: a gate that passes on a directory it never saw.
    @click.argument("paths", nargs=-1, required=True, type=click.Path(exists=True))
    @click.option("--json", "as_json", is_flag=True, help="Emit the findings as one JSON envelope.")
    @click.option(
        "--fix",
        "do_fix",
        is_flag=True,
        help="Move the strings into locales/i18n.yaml and print the call to paste. "
        "Does not rewrite the call site — see the module docstring.",
    )
    @click.option(
        "--catalog",
        default="locales/i18n.yaml",
        help="Catalogue --fix writes to (default: locales/i18n.yaml).",
    )
    def _command(paths: tuple[str, ...], as_json: bool, do_fix: bool, catalog: str) -> int:
        """Audit `paths`, and with ``--fix`` move what is found into `catalog`."""
        from os_helper.envelope import emit

        # A file named on the command line that no rule reads used to be
        # reported clean, exit 0: the gate passed on a file it never opened.
        unread = [
            p
            for p in paths
            if Path(p).is_file() and Path(p).suffix.lower() not in JS_EXTS + PY_EXTS
        ]
        if unread:
            raise click.UsageError(
                f"no rule reads {', '.join(unread)}: the audit reads "
                f"{' '.join(JS_EXTS + PY_EXTS)} files."
            )
        files = gather(list(paths))
        findings: list[dict[str, Any]] = []
        for f in files:
            findings.extend(audit_path(f))

        if do_fix:
            # Only the files that actually tripped the audit: extracting from a
            # clean file would lift strings nobody said were translatable.
            offending = sorted({Path(fd["path"]) for fd in findings})
            written, notes = fix(offending, Path(catalog))
            if as_json:
                # --json used to be accepted with --fix and then ignored: the
                # caller asked for something a parser could read and got prose.
                emit({"written": written, "catalog": catalog, "notes": notes, "findings": findings})
                return 0 if not findings else 1
            # The calls to paste are the result; the count and the next step
            # are notes, on stderr.
            for note in notes:
                print(note)
            print(f"{written} string(s) moved into {catalog}.", file=sys.stderr)
            if written:
                print(_next_step(Path(catalog)), file=sys.stderr)
            # Still non-zero: the strings are in the catalogue and still in the
            # code. The fix is complete when the call sites read from the
            # catalogue, and this tool deliberately does not do that for you.
            return 0 if not findings else 1

        if as_json:
            emit(findings)
        else:
            for fd in findings:
                # `path:line: RULE message` — one grep-friendly line per finding.
                print(f"{fd['path']}:{fd['line']}: {fd['rule']} {fd['message']}")
            print()
            print(f"{len(findings)} finding(s)." if findings else "0 findings.")

        return 0 if not findings else 1

    return _command


def main(argv: list[str] | None = None) -> int:
    """CLI entry point. Returns 0 when clean, 1 on any finding.

    Parameters
    ----------
    argv : list of str or None, optional
        Arguments without the program name. ``None`` reads ``sys.argv``.

    Returns
    -------
    int
        Process exit code (0 clean, 1 findings, 2 usage error or an audit
        that could not run, with one ``Error:`` line on stderr).
    """
    from _click import run_command

    from sprezzature_ui._contract import guard, wants_json

    return guard(lambda: run_command(_build(), argv), as_json=wants_json(argv), failure_exit=2)


if __name__ == "__main__":
    sys.exit(main())
