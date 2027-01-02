#!/usr/bin/env python3
"""
audit_generic_tells
===================

Audit half of the design method in ``references/design-method.md``: find the
template chrome that marks a page as generated rather than designed, read
from the HTML source and the local CSS it links, with no browser, model or
network.

The tells are the ones Anthropic's ``frontend-design`` skill lists as the
calibration of generated design in 2026. Each is a legitimate choice for
some brief; what makes it a tell is that it appears whatever the subject. So
the rules below look for repetition or for the exact template shape, never
for the device alone.

- ``TELL001`` eyebrow: a short label in spaced capitals (uppercase plus a
  positive letter-spacing) directly before an ``h1``-``h3``, reported when
  it sits above most headings of the page (at least two, more than half).
- ``TELL002`` middle-dot meta: one element whose text is three or more parts
  joined with ``·``.
- ``TELL003`` dash label: an element whose text opens on one to three words,
  then a spaced em dash, then a fragment (``Speed — built in``).
- ``TELL004`` arrow CTA: ``→`` (or a sibling arrow glyph) at the end of the
  text of a link or a button. ``--fix`` strips it.
- ``TELL005`` near-black: a tinted near-black (``#0b0b0b``, ``#111``,
  ``#0a0a0a``, Tailwind ``*-950`` greys) as a text or background colour.
  Custom property definitions are skipped: ``--ink: #111`` is a token, the
  tell is a declaration that bypasses one. ``--fix`` replaces a text colour
  with ``var(--token)`` when the page defines a text token.
- ``TELL006`` one-word accent: exactly one ``em``, ``strong``, ``b``, ``i``,
  ``mark`` or coloured ``span`` of at most three words inside an ``h1`` or
  ``h2`` that holds other words too.
- ``TELL007`` numbered markers: three or more siblings whose text opens on a
  zero-padded two-digit number (``01``, ``02``...) outside any ``ol``. A real
  sequence belongs in an ``ol``, which is the exemption.
- ``TELL008`` card kit: four or more siblings with the same border radius
  and the same shadow.
- ``TELL009`` section entrance: the same entrance animation (class,
  keyframe or ``data-aos``) on three or more ``section`` elements.
- ``TELL010`` vague microcopy: a button, or a link standing alone, whose
  whole label says nothing of what it does (``Submit``, ``Learn more``, ``Click here``,
  ``Envoyer``, ``En savoir plus``, ``Cliquez ici``). Microcopy is the small text of an
  interface, labels and buttons first; its label is the last thing a
  reader checks before acting.
- ``TELL011`` filler first: a heading, a link or a button that opens on
  words carrying no information (``Welcome to``, ``Discover``, ``Click here
  to``, ``Bienvenue sur``, ``Découvrez``, ``Voici``). A reader scanning a
  page reads the first two words of a line; front-loading puts the
  information there.
- ``TELL012`` raw colour: a page that keeps colour tokens (custom
  properties) yet sets a text or background colour with a literal
  (``#1d4ed8``, ``rgb(…)``) or with a token named after its hue
  (``var(--blue-500)``). A semantic token names the role
  (``--accent``, ``--danger``, ``--surface``): the dark theme and a
  rebrand change the token once; a literal or a hue name keeps the old
  colour where it was typed. Near-black is left to ``TELL005``.
- ``TELL013`` affordance and ``TELL014`` optical centre: how a reader
  perceives a link and a centred block, in ``_perception.py``.

Output is one line per finding (``path:line: RULE message. Fix: ...``) or a
JSON array (``--json``), and an exit code: 0 clean, 1 on any finding, 2 on a
usage error. ``--fix`` applies the mechanical repairs (``TELL004``,
``TELL005`` on text colour, ``TELL013`` and ``TELL014`` on a class
attribute) to the HTML file itself, never to a linked stylesheet, then
audits again.

Usage
-----
::

    python audit_generic_tells.py web/index.html
    python audit_generic_tells.py --json web/         # recurse, machine output
    python audit_generic_tells.py --fix web/pro.html  # strip arrows, use tokens

Author
------
`Warith HARCHAOUI, Ph.D. <https://www.linkedin.com/in/warith-harchaoui/>`_
"""

from __future__ import annotations

import re
import sys
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from html.parser import HTMLParser
from pathlib import Path
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    import click

sys.path.insert(0, str(Path(__file__).resolve().parent))

import _perception as perception  # noqa: E402  (after the path it is found on)
from _readable import refuse_binary  # noqa: E402

#: File extensions the audit reads.
HTML_EXTS: tuple[str, ...] = (".html", ".htm")

#: Every rule, with the one-line repair a reader gets beside each finding.
RULES: dict[str, tuple[str, str]] = {
    "TELL001": (
        "eyebrow",
        "drop the spaced-capital label, or keep it only where it names something "
        "the heading does not say",
    ),
    "TELL002": (
        "middle-dot meta",
        "write the facts as a sentence or a short list instead of joining them with ·",
    ),
    "TELL003": (
        "dash label",
        "write a sentence, or make the word a real heading and the fragment its text",
    ),
    "TELL004": (
        "arrow CTA",
        "remove the arrow; a verb that names the action says where the link goes",
    ),
    "TELL005": (
        "near-black",
        "use the page's text or surface token from the palette instead of a tinted near-black",
    ),
    "TELL006": (
        "one-word accent",
        "set the headline in one treatment; give emphasis through size and weight",
    ),
    "TELL007": (
        "numbered markers",
        "drop the 01/02/03 markers, or make the items an <ol> if they are a real sequence",
    ),
    "TELL008": (
        "card kit",
        "vary the containers by hierarchy, or let the content sit flat without a card",
    ),
    "TELL009": (
        "section entrance",
        "keep one orchestrated motion moment and let the other sections appear still",
    ),
    "TELL010": (
        "vague microcopy",
        "name the action and its object: 'Download the report', 'Book a call', "
        "'Télécharger le rapport'",
    ),
    "TELL011": (
        "filler first",
        "cut the opening words so the line starts on what it is about",
    ),
    "TELL012": (
        "raw colour",
        "use the semantic token for the role (--text, --surface, --accent, --danger), or add one",
    ),
    **perception.RULES,
}

#: Elements whose start tag has no end tag.
_VOID = frozenset("area base br col embed hr img input link meta param source track wbr".split())

#: Elements whose text a reader never sees as page copy.
_INVISIBLE = frozenset("script style template noscript head title svg math".split())

#: Elements that flow inside a line of text rather than starting a new one.
_INLINE = frozenset(
    "a abbr b bdi bdo cite code data dfn em i kbd mark q s samp small span strong sub sup "
    "time u var wbr br img".split()
)

#: Start tags that close an open ``<p>``, as the HTML parser in a browser does.
_CLOSES_P = frozenset(
    "address article aside blockquote details div dl fieldset figcaption figure footer "
    "form h1 h2 h3 h4 h5 h6 header hgroup hr main menu nav ol p pre section table ul".split()
)

#: Start tags that close an open sibling of the same family.
_SELF_CLOSING_SIBLINGS: dict[str, frozenset[str]] = {
    "li": frozenset({"li"}),
    "dt": frozenset({"dt", "dd"}),
    "dd": frozenset({"dt", "dd"}),
    "tr": frozenset({"tr"}),
    "td": frozenset({"td", "th"}),
    "th": frozenset({"td", "th"}),
    "option": frozenset({"option"}),
}

_HEADINGS = ("h1", "h2", "h3")

#: The separators of a meta string. U+00B7 is the middle dot, U+22C5 the dot
#: operator that a font menu sometimes hands out in its place.
_MIDDLE_DOTS = re.compile(r"\s*[·⋅]\s*")

#: One to three words, a spaced em dash, then more text.
_DASH_LABEL = re.compile(r"^[^\s—]+(?:\s+[^\s—]+){0,2}\s+—\s+\S")

#: Arrow glyphs appended to link text, with the entities that spell them.
_ARROWS = "→⟶➜➔➝➞⭢"
_TRAILING_ARROW = re.compile(rf"[{_ARROWS}]\s*$")

#: A zero-padded two-digit marker at the start of an item: ``01``, ``02.``.
_NUMBER_MARKER = re.compile(r"^0[1-9](?!\d)")

#: A day or an hour that opens an item: ``05 Dec``, ``03/12``, ``09:30``. A
#: dated news list is not a numbered one.
_DATE_START = re.compile(
    r"^0\d\s*(?:[./:h-]\s*\d|(?:jan|feb|f\u00e9v|mar|apr|avr|may|mai|jun|juin|jul|juil|aug|"
    r"ao\u00fb|sep|oct|nov|dec|d\u00e9c)[a-z\u00e9\u00fb]*\b)",
    re.I,
)

#: Tailwind greys whose 950 shade is a tinted near-black.
_NEAR_BLACK_CLASS = re.compile(
    r"^(?:[a-z0-9-]+:)*(?:text|bg|from|via|to)-(?:neutral|zinc|stone|slate|gray)-950$"
)

#: A hex literal inside a Tailwind arbitrary value: ``text-[#111]``.
_ARBITRARY_HEX = re.compile(r"^((?:[a-z0-9-]+:)*)(text|bg)-\[(#[0-9a-fA-F]{3,8})\]$")

_HEX = re.compile(r"#(?:[0-9a-fA-F]{8}|[0-9a-fA-F]{6}|[0-9a-fA-F]{3,4})\b")

#: CSS properties that set a text or a background colour.
_COLOUR_PROPS = ("color", "background", "background-color")

#: Names under which a page keeps its text colour, most specific first.
_TEXT_TOKEN = re.compile(
    r"^--(?:color-)?(?:text(?:-primary|-body|-main)?|ink|fg|foreground|body-text|"
    r"label-primary|on-surface|text-color)$"
)

#: Tailwind text-* utilities that are not a colour.
_TEXT_NOT_COLOUR = re.compile(
    r"^text-(?:xs|sm|base|lg|[2-9]?xl|left|right|center|justify|start|end|wrap|nowrap|"
    r"balance|pretty|ellipsis|clip|\[\d[^\]]*\])$"
)

#: Class names that announce an entrance effect.
_ENTRANCE_CLASS = re.compile(
    r"(?:^|[-_])(?:fade|reveal|slide|appear|enter|rise|aos|wow|in-?view|animate__\w+)"
    r"(?:$|[-_])",
    re.I,
)

#: Tailwind animations that are loops, not entrances.
_LOOP_ANIMATIONS = frozenset({"animate-spin", "animate-ping", "animate-pulse", "animate-bounce"})


# ── HTML tree ──────────────────────────────────────────────────────────────


@dataclass
class Node:
    """One element of the parsed page, with the offsets ``--fix`` needs."""

    tag: str
    attrs: dict[str, str]
    line: int
    start: int
    parent: Node | None = None
    children: list[Node | str] = field(default_factory=list)
    end: int = -1

    @property
    def classes(self) -> list[str]:
        """The element's class names, in source order."""
        return self.attrs.get("class", "").split()

    def elements(self) -> list[Node]:
        """Direct child elements, text left out."""
        return [c for c in self.children if isinstance(c, Node)]

    def text(self) -> str:
        """Visible text of the element, whitespace collapsed."""
        parts: list[str] = []
        self._collect(parts)
        return " ".join("".join(parts).split())

    def _collect(self, parts: list[str]) -> None:
        """Append the text below this element to ``parts``."""
        if self.tag in _INVISIBLE:
            return
        for child in self.children:
            if isinstance(child, str):
                parts.append(child)
            else:
                child._collect(parts)

    def runs(self) -> list[str]:
        """The element's text cut at each block child: the runs a reader sees as one line.

        ``<body>`` holding a footer ``A · B`` and a header ``C · D`` has four
        dotted parts in its text and none in any one run, which is the
        difference between one meta string and two short ones.
        """
        runs, current = [], []
        for child in self.children:
            if isinstance(child, str):
                current.append(child)
            elif child.tag in _INLINE:
                current.append(child.text())
            elif child.tag not in _INVISIBLE:
                runs.append(current)
                current = []
        runs.append(current)
        return [" ".join("".join(r).split()) for r in runs if "".join(r).strip()]

    def ancestors(self) -> list[Node]:
        """Every element above this one, nearest first."""
        out: list[Node] = []
        node = self.parent
        while node is not None:
            out.append(node)
            node = node.parent
        return out

    def walk(self) -> list[Node]:
        """This element and every element below it, in document order."""
        out: list[Node] = [self]
        for child in self.elements():
            out.extend(child.walk())
        return out


#: How deep the tree goes; what is nested below becomes a sibling, as Chrome does
#: from 512. Real pages stay under fifty levels. Without a ceiling, a page of
#: opened ``<div>`` ended the recursive readers in RecursionError, a 500 on the
#: HTTP route; the rules cost one step per element and per level above it.
MAX_DEPTH = 128


class _TreeBuilder(HTMLParser):
    """A tolerant tree builder over the standard library's HTML tokeniser.

    The tokeniser has no tree of its own, and real pages leave ``<p>`` and
    ``<li>`` open. The two implied closures a browser applies most often are
    applied here, which is enough for the sibling questions the rules ask.
    """

    def __init__(self, source: str) -> None:
        super().__init__(convert_charrefs=True)
        self.source = source
        # Offsets of each line start, to turn (line, column) into an index.
        self._line_starts = [0]
        for match in re.finditer("\n", source):
            self._line_starts.append(match.end())
        self.root = Node("#root", {}, 1, 0)
        self.stack: list[Node] = [self.root]
        self.styles: list[tuple[str, int]] = []
        self._style_line = 0

    def _offset(self) -> int:
        """Index in the source of the token being handled."""
        line, col = self.getpos()
        return self._line_starts[line - 1] + col

    def _close_until(self, names: frozenset[str], stop_at: frozenset[str]) -> None:
        """Close the innermost open element named in ``names``, if no ``stop_at`` lies between."""
        for i in range(len(self.stack) - 1, 0, -1):
            tag = self.stack[i].tag
            if tag in names:
                del self.stack[i:]
                return
            if tag in stop_at:
                return

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        """Open an element, closing what a browser would close first."""
        if tag in _CLOSES_P:
            self._close_until(frozenset({"p"}), frozenset({"div", "section", "article", "li"}))
        if tag in _SELF_CLOSING_SIBLINGS:
            self._close_until(_SELF_CLOSING_SIBLINGS[tag], frozenset({"ul", "ol", "dl", "table"}))
        parent = self.stack[min(len(self.stack), MAX_DEPTH) - 1]
        node = Node(
            tag,
            {k: (v or "") for k, v in attrs},
            self.getpos()[0],
            self._offset(),
            parent,
        )
        parent.children.append(node)
        if tag in _VOID:
            node.end = self.source.find(">", node.start) + 1
        else:
            self.stack.append(node)
        if tag == "style":
            self._style_line = self.getpos()[0]

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        """A self-closed tag (``<br/>``) opens nothing."""
        self.handle_starttag(tag, attrs)
        if tag not in _VOID and self.stack[-1].tag == tag:
            node = self.stack.pop()
            node.end = self.source.find(">", node.start) + 1

    def handle_endtag(self, tag: str) -> None:
        """Close the innermost open element of that name; ignore a stray end tag."""
        for i in range(len(self.stack) - 1, 0, -1):
            if self.stack[i].tag == tag:
                end = self.source.find(">", self._offset()) + 1
                for node in self.stack[i:]:
                    node.end = end
                del self.stack[i:]
                return

    def handle_data(self, data: str) -> None:
        """Keep text in its element; keep ``<style>`` bodies for the CSS reader."""
        current = self.stack[-1]
        if current.tag == "style":
            self.styles.append((data, self._style_line))
        current.children.append(data)


def parse_html(source: str) -> tuple[Node, list[tuple[str, int]]]:
    """Parse ``source`` into a tree, and return it with its ``<style>`` bodies.

    Parameters
    ----------
    source : str
        The page, as text.

    Returns
    -------
    tuple of (Node, list of (str, int))
        The root element and each inline stylesheet with the line it starts on.
    """
    builder = _TreeBuilder(source)
    builder.feed(source)
    builder.close()
    for node in builder.stack[1:]:
        node.end = len(source)
    return builder.root, builder.styles


# ── CSS ────────────────────────────────────────────────────────────────────


@dataclass
class Stylesheet:
    """What the rules need from the page's CSS, read once."""

    #: class name -> merged declarations of the rules that target it alone.
    by_class: dict[str, dict[str, str]] = field(default_factory=dict)
    #: type selector (``section``, ``body``) -> merged declarations.
    by_type: dict[str, dict[str, str]] = field(default_factory=dict)
    #: keyframes name -> body.
    keyframes: dict[str, str] = field(default_factory=dict)
    #: custom property -> value, from every rule.
    tokens: dict[str, str] = field(default_factory=dict)
    #: (origin, line, selector, property, value) for every colour declaration.
    colours: list[tuple[str, int, str, str, str]] = field(default_factory=list)


def _declarations(body: str) -> dict[str, str]:
    """``color: #111; margin: 0`` -> ``{"color": "#111", "margin": "0"}``."""
    out: dict[str, str] = {}
    for part in body.split(";"):
        name, sep, value = part.partition(":")
        if sep:
            out[name.strip().lower()] = value.strip()
    return out


def _unescape_css(name: str) -> str:
    """A CSS identifier with its backslash escapes removed: ``text-\\[\\#111\\]``."""
    return re.sub(r"\\(.)", r"\1", name)


#: The last compound of a selector: ``.card``, ``section``, ``.a.b:hover``.
_LAST_COMPOUND = re.compile(r"([^\s>+~]+)\s*$")
_CLASS_IN_COMPOUND = re.compile(r"\.((?:\\.|[\w-])+)")


def read_css(text: str, origin: str, first_line: int, sheet: Stylesheet) -> None:
    """Fold one stylesheet into ``sheet``.

    A brace scanner, not a full CSS parser: at-rules that hold rules
    (``@media``, ``@supports``, ``@layer``, ``@container``) are read through,
    ``@keyframes`` bodies are kept by name, every other at-rule is skipped.
    Rules that need a pointer state (``:hover``, ``:focus``) are left out,
    because the tells are about what a page shows at rest.

    Parameters
    ----------
    text : str
        The stylesheet.
    origin : str
        Path reported for a colour found in it.
    first_line : int
        Line of ``origin`` the text starts on.
    sheet : Stylesheet
        Accumulator, updated in place.
    """
    text = re.sub(r"/\*.*?\*/", lambda m: "\n" * m.group(0).count("\n"), text, flags=re.S)
    i, n = 0, len(text)
    prelude_start = 0
    while i < n:
        char = text[i]
        if char == "}" or char == ";" and text[prelude_start:i].lstrip().startswith("@"):
            prelude_start = i + 1
        elif char == "{":
            prelude = text[prelude_start:i].strip()
            depth, j = 1, i + 1
            while j < n and depth:
                depth += {"{": 1, "}": -1}.get(text[j], 0)
                j += 1
            body = text[i + 1 : j - 1]
            line = first_line + text.count("\n", 0, i)
            lower = prelude.lower()
            if lower.startswith(("@media", "@supports", "@layer", "@container", "@document")):
                read_css(body, origin, line, sheet)
            elif lower.startswith(("@keyframes", "@-webkit-keyframes")):
                sheet.keyframes[prelude.split()[-1]] = body
            elif not lower.startswith("@"):
                _fold_rule(prelude, body, origin, line, sheet)
            i = j
            prelude_start = j
            continue
        i += 1


def _fold_rule(prelude: str, body: str, origin: str, line: int, sheet: Stylesheet) -> None:
    """Record one style rule's declarations under each selector it names."""
    decls = _declarations(body)
    for name, value in decls.items():
        if name.startswith("--"):
            sheet.tokens.setdefault(name, value)
        elif name in _COLOUR_PROPS:
            sheet.colours.append((origin, line, prelude, name, value))
    for selector in _split_selectors(prelude):
        # `:is(.dark *)` is how Tailwind spells its dark variant; the class it
        # qualifies is the one before it, not the `*` inside.
        selector = re.sub(r":(?:is|where|not|has)\([^)]*\)", "", selector).strip()
        if not selector or re.search(r":(?:hover|focus|active|visited)", selector):
            continue
        last = _LAST_COMPOUND.search(selector)
        if not last:
            continue
        compound = re.sub(r"::?[\w-]+(?:\([^)]*\))?", "", last.group(1))
        classes = _CLASS_IN_COMPOUND.findall(compound)
        if len(classes) == 1 and compound.startswith("."):
            target = sheet.by_class.setdefault(_unescape_css(classes[0]), {})
            target.update(decls)
        elif re.fullmatch(r"[a-z][a-z0-9]*", compound):
            sheet.by_type.setdefault(compound, {}).update(decls)


def _split_selectors(prelude: str) -> list[str]:
    """A selector list split on its top-level commas, not those inside ``:is(...)``."""
    out, depth, current = [], 0, ""
    for char in prelude:
        depth += {"(": 1, ")": -1}.get(char, 0)
        if char == "," and depth == 0:
            out.append(current)
            current = ""
        else:
            current += char
    return [*out, current]


def _local_stylesheets(root: Node, base: Path | None) -> list[Path]:
    """Local files named by ``<link rel=stylesheet>``, resolved next to the page."""
    if base is None:
        return []
    out: list[Path] = []
    for node in root.walk():
        if node.tag != "link" or "stylesheet" not in node.attrs.get("rel", "").lower():
            continue
        href = node.attrs.get("href", "")
        if not href or re.match(r"^(?:[a-z]+:)?//", href, re.I) or href.startswith("data:"):
            continue
        path = (base / href.split("?")[0].split("#")[0]).resolve()
        if path.is_file():
            out.append(path)
    return out


# ── Colour helpers ─────────────────────────────────────────────────────────


def is_near_black(hex_value: str) -> bool:
    """True for a tinted near-black: every channel at most 0x20, not pure black.

    Parameters
    ----------
    hex_value : str
        ``#111``, ``#0b0b0b`` or an 8-digit form with alpha.

    Returns
    -------
    bool
        Whether the colour reads as black on screen without being ``#000``.
    """
    digits = hex_value.lstrip("#")
    if len(digits) in (3, 4):
        digits = "".join(c * 2 for c in digits[:3])
    digits = digits[:6]
    if len(digits) != 6:
        return False
    channels = [int(digits[k : k + 2], 16) for k in (0, 2, 4)]
    return max(channels) <= 0x20 and any(channels)


def _text_token(sheet: Stylesheet) -> str | None:
    """The custom property the page keeps its text colour in, if it has one."""
    for name in sheet.tokens:
        if _TEXT_TOKEN.match(name):
            return name
    return None


# ── Per-element style ──────────────────────────────────────────────────────


def _style(node: Node, sheet: Stylesheet) -> dict[str, str]:
    """The declarations an element gets at rest, from three sources.

    Tailwind utilities read by name (a page on the Play CDN has no compiled
    CSS to look them up in), then the page's own rules by class and by type,
    then the inline ``style`` attribute, each overriding the one before.
    """
    out: dict[str, str] = dict(sheet.by_type.get(node.tag, {}))
    for cls in node.classes:
        if ":" in cls:
            continue  # a variant (md:, dark:, hover:) is not the resting style
        if cls == "uppercase":
            out["text-transform"] = "uppercase"
        elif cls in ("tracking-wide", "tracking-wider", "tracking-widest"):
            out["letter-spacing"] = cls
        elif cls.startswith("tracking-[") and not cls.startswith("tracking-[-"):
            out["letter-spacing"] = cls
        elif re.fullmatch(r"rounded(?:-(?:sm|md|lg|xl|2xl|3xl|\[[^\]]+\]))?", cls):
            out["border-radius"] = cls
        elif re.fullmatch(r"shadow(?:-(?:sm|md|lg|xl|2xl|\[[^\]]+\]))?", cls):
            out["box-shadow"] = cls
        elif cls.startswith("animate-") and cls not in _LOOP_ANIMATIONS:
            out["animation"] = cls
        if cls in sheet.by_class:
            out.update(sheet.by_class[cls])
    out.update(_declarations(node.attrs.get("style", "")))
    return out


def _positive_spacing(value: str | None) -> bool:
    """Whether a letter-spacing value spreads the letters apart."""
    if not value:
        return False
    if value.startswith("tracking-"):
        return True  # only the positive Tailwind names reach here
    match = re.match(r"^\s*(\d*\.?\d+)\s*(em|rem|px|pt|ch)?", value)
    return match is not None and float(match.group(1)) > 0


def _is_all_caps(text: str) -> bool:
    """Whether the letters of ``text`` are typed in capitals (two or more)."""
    letters = [c for c in text if c.isalpha()]
    return len(letters) >= 2 and all(c.isupper() for c in letters)


# ── The rules ──────────────────────────────────────────────────────────────


def _finding(rule: str, path: str, line: int, detail: str, snippet: str) -> dict[str, Any]:
    """One finding, in the shape the i18n audit uses, plus its one-line fix."""
    name, fix = RULES[rule]
    return {
        "rule": rule,
        "name": name,
        "severity": "warning",
        "path": path,
        "line": line,
        "message": detail,
        "fix": fix,
        "snippet": snippet[:160],
    }


def _previous_element(node: Node) -> Node | None:
    """The element just before ``node`` among its siblings."""
    if node.parent is None:
        return None
    siblings = node.parent.elements()
    index = siblings.index(node)
    return siblings[index - 1] if index else None


def _rule_eyebrow(root: Node, sheet: Stylesheet, path: str) -> list[dict[str, Any]]:
    """TELL001: spaced-capital labels above most headings."""
    headings = [n for n in root.walk() if n.tag in _HEADINGS]
    eyebrows: list[tuple[Node, Node]] = []
    for heading in headings:
        label = _previous_element(heading)
        if label is None or label.tag in _HEADINGS + ("h4", "h5", "h6", "img", "svg"):
            continue
        text = label.text()
        # A label, not a sentence: a date and a series name fit, a lede does not.
        words = [w for w in text.split() if any(c.isalnum() for c in w)]
        if not text or len(text) > 60 or len(words) > 8:
            continue
        style = _style(label, sheet)
        upper = style.get("text-transform", "").lower() == "uppercase" or _is_all_caps(text)
        if upper and _positive_spacing(style.get("letter-spacing")):
            eyebrows.append((heading, label))
    # "Most headings" is read one level at a time: nine entries that each open
    # on an eyebrow above their h2 are chrome whatever the subject, even when
    # each entry also holds three h3 without one.
    flagged: list[dict[str, Any]] = []
    for level in _HEADINGS:
        at_level = [h for h in headings if h.tag == level]
        marked = [(h, e) for h, e in eyebrows if h.tag == level]
        if len(marked) < 2 or len(marked) * 2 <= len(at_level):
            continue
        share = f"{len(marked)} of {len(at_level)} {level} headings"
        flagged.extend(
            _finding("TELL001", path, e.line, f"spaced-capital label above {share}", e.text())
            for _, e in marked
        )
    return flagged


def _deepest(root: Node, test: Any, first_run_only: bool = False) -> list[Node]:
    """Visible elements with a run of text passing ``test``, no child element's doing so."""

    def passes(node: Node) -> bool:
        runs = node.runs()
        return bool(runs) and any(test(r) for r in (runs[:1] if first_run_only else runs))

    out = []
    for node in root.walk():
        if node.tag in _INVISIBLE or any(a.tag in _INVISIBLE for a in node.ancestors()):
            continue
        if node.tag in ("code", "pre", "kbd", "samp", "#root"):
            continue
        if passes(node) and not any(passes(c) for c in node.elements()):
            out.append(node)
    return out


def _three_dotted_parts(text: str) -> bool:
    """Whether ``text`` is three or more non-empty parts joined by middle dots."""
    parts = _MIDDLE_DOTS.split(text)
    return len(parts) >= 3 and all(p.strip() for p in parts)


def _rule_middle_dots(root: Node, path: str) -> list[dict[str, Any]]:
    """TELL002: ``A · B · C`` meta strings."""
    out = []
    for node in _deepest(root, _three_dotted_parts):
        run = next(r for r in node.runs() if _three_dotted_parts(r))
        parts = len(_MIDDLE_DOTS.split(run))
        out.append(
            _finding("TELL002", path, node.line, f"{parts} parts joined with middle dots", run)
        )
    return out


def _rule_dash_label(root: Node, path: str) -> list[dict[str, Any]]:
    """TELL003: ``WORD — fragment`` labels."""
    return [
        _finding(
            "TELL003", path, n.line, "label built as a word, a spaced em dash, a fragment", n.text()
        )
        for n in _deepest(root, lambda t: bool(_DASH_LABEL.match(t)), first_run_only=True)
    ]


def _is_action(node: Node) -> bool:
    """A link, a button, or an element playing a button."""
    return (
        node.tag in ("a", "button")
        or node.attrs.get("role") == "button"
        or (node.tag == "input" and node.attrs.get("type") in ("submit", "button"))
    )


def _rule_arrow(root: Node, path: str) -> list[dict[str, Any]]:
    """TELL004: an arrow glyph at the end of a link or a button."""
    out = []
    for node in root.walk():
        if not _is_action(node):
            continue
        text = node.attrs.get("value", "") if node.tag == "input" else node.text()
        if text and _TRAILING_ARROW.search(text) and text.strip() not in _ARROWS:
            out.append(_finding("TELL004", path, node.line, "arrow appended to the action", text))
    return out


def _rule_near_black(root: Node, sheet: Stylesheet, path: str) -> list[dict[str, Any]]:
    """TELL005: tinted near-black as a text or background colour."""
    out = []
    for node in root.walk():
        for cls in node.classes:
            named = _NEAR_BLACK_CLASS.match(cls)
            arbitrary = _ARBITRARY_HEX.match(cls)
            in_css = any(
                prop in _COLOUR_PROPS and any(is_near_black(h) for h in _HEX.findall(value))
                for prop, value in sheet.by_class.get(cls, {}).items()
            )
            if named or in_css or (arbitrary and is_near_black(arbitrary.group(3))):
                out.append(_finding("TELL005", path, node.line, f"class {cls}", cls))
        for prop, value in _declarations(node.attrs.get("style", "")).items():
            if prop in _COLOUR_PROPS and any(is_near_black(h) for h in _HEX.findall(value)):
                out.append(_finding("TELL005", path, node.line, f"inline {prop}: {value}", value))
    # Rules that name no class (body, :root, h1) reach the page whoever wrote
    # them. A class rule is reported above, on the element that uses the class:
    # reporting a site-wide stylesheet's every class flagged each page for the
    # markup of all the others.
    for origin, line, selector, prop, value in sheet.colours:
        if _CLASS_IN_COMPOUND.search(selector):
            continue
        if any(is_near_black(h) for h in _HEX.findall(value)):
            out.append(
                _finding(
                    "TELL005", origin, line, f"{selector.strip()[:60]} {{ {prop}: {value} }}", value
                )
            )
    return out


def _is_accent(node: Node) -> bool:
    """An inline element that sets a few words apart from their headline."""
    if node.tag in ("em", "strong", "b", "i", "mark"):
        return True
    if node.tag != "span" or "sr-only" in node.classes:
        return False
    for cls in node.classes:
        base = cls.split(":")[-1]
        if base.startswith("text-") and not _TEXT_NOT_COLOUR.match(base):
            return True
        if base in ("italic", "bg-clip-text") or re.search(r"accent|highlight|gradient", base):
            return True
    return "color" in _declarations(node.attrs.get("style", ""))


def _rule_accent(root: Node, path: str) -> list[dict[str, Any]]:
    """TELL006: exactly one accented word or phrase inside an h1 or h2."""
    out = []
    for heading in root.walk():
        if heading.tag not in ("h1", "h2"):
            continue
        accents = [
            n
            for n in heading.walk()[1:]
            if _is_accent(n)
            and not any(
                _is_accent(a)
                for a in n.ancestors()
                if a is not heading and heading in a.ancestors()
            )
        ]
        if len(accents) != 1:
            continue
        accent, whole = accents[0].text(), heading.text()
        if accent and len(accent.split()) <= 3 and len(whole) > len(accent) + 1:
            out.append(_finding("TELL006", path, heading.line, f"one accent on {accent!r}", whole))
    return out


def _rule_numbered(root: Node, path: str) -> list[dict[str, Any]]:
    """TELL007: 01/02/03 markers on siblings outside an <ol>."""
    out = []
    for parent in root.walk():
        if parent.tag == "ol" or any(a.tag == "ol" for a in parent.ancestors()):
            continue
        marked = [
            c
            for c in parent.elements()
            if _NUMBER_MARKER.match(c.text()) and not _DATE_START.match(c.text())
        ]
        if len(marked) >= 3 and len({c.text()[:2] for c in marked}) == len(marked):
            markers = " ".join(c.text()[:2] for c in marked[:4])
            out.append(
                _finding(
                    "TELL007",
                    path,
                    marked[0].line,
                    f"{len(marked)} items numbered {markers} outside an <ol>",
                    marked[0].text(),
                )
            )
    return out


def _card_signature(node: Node, sheet: Stylesheet) -> tuple[str, str] | None:
    """(radius, shadow) of an element, or of its only child element."""
    for candidate in (node, *(node.elements() if len(node.elements()) == 1 else [])):
        style = _style(candidate, sheet)
        radius = style.get("border-radius", "")
        shadow = style.get("box-shadow", "")
        if "var(--tw-" in shadow:
            # Compiled Tailwind gives every shadow-* the same box-shadow and
            # puts the shadow itself in --tw-shadow; a ring-* has none there.
            shadow = style.get("--tw-shadow", "")
        if radius and shadow and shadow not in ("none", "0 0 #0000"):
            if radius not in ("9999px", "50%", "0", "0px"):
                return radius, shadow
    return None


def _rule_card_kit(root: Node, sheet: Stylesheet, path: str) -> list[dict[str, Any]]:
    """TELL008: four or more siblings sharing one radius and one shadow."""
    out = []
    for parent in root.walk():
        groups: dict[tuple[str, str], list[Node]] = defaultdict(list)
        for child in parent.elements():
            signature = _card_signature(child, sheet)
            if signature:
                groups[signature].append(child)
        for (radius, shadow), cards in groups.items():
            if len(cards) >= 4:
                out.append(
                    _finding(
                        "TELL008",
                        path,
                        cards[0].line,
                        f"{len(cards)} sibling cards share {radius} and {shadow}",
                        cards[0].text(),
                    )
                )
    return out


def _entrance(node: Node, sheet: Stylesheet) -> str | None:
    """The entrance effect an element carries: a class, a keyframe or ``data-aos``."""
    if "data-aos" in node.attrs:
        return f"data-aos={node.attrs['data-aos']}"
    for cls in node.classes:
        if _ENTRANCE_CLASS.search(cls.split(":")[-1]):
            return cls
    animation = _style(node, sheet).get("animation") or _style(node, sheet).get("animation-name")
    if not animation:
        return None
    if animation.startswith("animate-"):
        return animation
    for name, body in sheet.keyframes.items():
        if re.search(rf"(?<![\w-]){re.escape(name)}(?![\w-])", animation):
            if re.search(r"opacity|transform|translate", body):
                return f"@keyframes {name}"
    return None


def _rule_entrance(root: Node, sheet: Stylesheet, path: str) -> list[dict[str, Any]]:
    """TELL009: one entrance animation repeated on three or more sections."""
    effects: Counter[str] = Counter()
    first: dict[str, Node] = {}
    for node in root.walk():
        if node.tag == "section":
            effect = _entrance(node, sheet)
            if effect:
                effects[effect] += 1
                first.setdefault(effect, node)
    return [
        _finding("TELL009", path, first[e].line, f"{count} sections enter with {e}", e)
        for e, count in effects.items()
        if count >= 3
    ]


# ── Entry points ───────────────────────────────────────────────────────────


#: Labels that name no action, compared lowercase, punctuation stripped.
VAGUE_LABELS: frozenset[str] = frozenset(
    {
        "submit",
        "click here",
        "click",
        "here",
        "learn more",
        "read more",
        "more",
        "more info",
        "details",
        "go",
        "this link",
        "link",
        "send",
        "valider",
        "soumettre",
        "envoyer",
        "cliquez ici",
        "cliquez",
        "ici",
        "en savoir plus",
        "lire la suite",
        "plus",
        "voir plus",
        "détails",
        "ce lien",
        "lien",
    }
)

#: Openings that carry no information, lowercase, matched at the start of a line.
FILLER_OPENINGS: tuple[str, ...] = (
    "welcome to ",
    "click here to ",
    "click here for ",
    "here is ",
    "here are ",
    "discover ",
    "introducing ",
    "check out ",
    "in this article",
    "in this section",
    "bienvenue sur ",
    "bienvenue à ",
    "bienvenue dans ",
    "cliquez ici pour ",
    "découvrez ",
    "voici ",
    "dans cet article",
    "dans cette section",
)

#: A colour written as a value rather than a token.
_COLOUR_LITERAL = re.compile(
    r"#(?:[0-9a-fA-F]{8}|[0-9a-fA-F]{6}|[0-9a-fA-F]{3,4})\b|\b(?:rgba?|hsla?|oklch|oklab|lab|lch)\(",
    re.I,
)

#: A token named after a hue or a scale step, not after a role.
_HUE_TOKEN = re.compile(
    r"var\(\s*--(?:color-)?(?:red|orange|amber|yellow|lime|green|emerald|teal|cyan|sky|blue|"
    r"indigo|violet|purple|fuchsia|pink|rose|slate|gray|grey|zinc|neutral|stone|black|white)"
    r"(?:-\d{2,3})?\s*[,)]",
    re.I,
)


def _label(node: Node) -> str:
    """The visible label of an action, lowercase, outer punctuation stripped."""
    text = node.attrs.get("value", "") if node.tag == "input" else node.text()
    text = re.sub(r"\s+", " ", text).strip().lower()
    return text.strip(" .!?:…»«\"'").strip(_ARROWS).strip()


def _in_a_sentence(node: Node) -> bool:
    """Whether a link runs inside a line of text, which gives it its meaning."""
    if node.tag != "a" or node.parent is None:
        return False
    around = re.sub(r"\s+", " ", node.parent.text()).strip()
    return len(around) > len(re.sub(r"\s+", " ", node.text()).strip()) + 3


def _rule_vague_label(root: Node, path: str) -> list[dict[str, Any]]:
    """TELL010: a standalone link or a button whose label names no action."""
    return [
        _finding("TELL010", path, node.line, f"label {_label(node)!r} names no action", node.text())
        for node in root.walk()
        if _is_action(node) and _label(node) in VAGUE_LABELS and not _in_a_sentence(node)
    ]


def _rule_filler_first(root: Node, path: str) -> list[dict[str, Any]]:
    """TELL011: a heading or an action that opens on filler words."""
    out = []
    for node in root.walk():
        if not (node.tag in ("h1", "h2", "h3") or _is_action(node)):
            continue
        text = re.sub(r"\s+", " ", node.text()).strip()
        low = text.lower().replace("\u00a0", " ")
        opening = next((f for f in FILLER_OPENINGS if low.startswith(f)), None)
        if opening and len(low) > len(opening):
            out.append(_finding("TELL011", path, node.line, f"opens on {opening.strip()!r}", text))
    return out


def _bypasses_tokens(value: str) -> bool:
    """A colour value typed as a literal or a hue token; near-black is TELL005's."""
    if any(is_near_black(h) for h in _HEX.findall(value)):
        return False
    return bool(_COLOUR_LITERAL.search(value) or _HUE_TOKEN.search(value))


def _rule_raw_colour(root: Node, sheet: Stylesheet, path: str) -> list[dict[str, Any]]:
    """TELL012: a colour set beside the page's tokens instead of through one."""
    if not any(_COLOUR_LITERAL.search(v) for v in sheet.tokens.values()):
        return []  # no colour tokens: there is no system to bypass
    out = []
    for node in root.walk():
        for cls in node.classes:
            for prop, value in sheet.by_class.get(cls, {}).items():
                if prop in _COLOUR_PROPS and _bypasses_tokens(value):
                    out.append(_finding("TELL012", path, node.line, f"class {cls}: {value}", cls))
        for prop, value in _declarations(node.attrs.get("style", "")).items():
            if prop in _COLOUR_PROPS and _bypasses_tokens(value):
                out.append(_finding("TELL012", path, node.line, f"inline {prop}: {value}", value))
    # Same split as TELL005: a class rule is reported on the element using it.
    for origin, line, selector, prop, value in sheet.colours:
        if not _CLASS_IN_COMPOUND.search(selector) and _bypasses_tokens(value):
            out.append(
                _finding(
                    "TELL012", origin, line, f"{selector.strip()[:60]} {{ {prop}: {value} }}", value
                )
            )
    return out


def audit_tells_html(
    source: str,
    path: str = "page.html",
    base: Path | None = None,
    stylesheets: list[str] | None = None,
) -> list[dict[str, Any]]:
    """Audit one page, given as text, for the generic tells.

    Parameters
    ----------
    source : str
        The HTML.
    path : str, optional
        Name the findings are reported under.
    base : pathlib.Path or None, optional
        Folder the page lives in, so its linked local CSS can be read.
        ``None`` reads only the CSS inside the page.
    stylesheets : list of str or None, optional
        Extra CSS to read as if linked, for a caller that holds the page and
        its styles as text (the HTTP route).

    Returns
    -------
    list of dict
        Findings sorted by line, each with ``rule``, ``name``, ``line``,
        ``message``, ``fix`` and ``snippet``.
    """
    root, styles = parse_html(source)
    sheet = Stylesheet()
    for css, line in styles:
        read_css(css, path, line, sheet)
    for linked in _local_stylesheets(root, base):
        try:
            read_css(linked.read_text(encoding="utf-8", errors="replace"), str(linked), 1, sheet)
        except OSError:
            continue  # an unreadable stylesheet is one the page does not get either
    for index, css in enumerate(stylesheets or []):
        read_css(css, f"stylesheet[{index}]", 1, sheet)
    findings = [
        *_rule_eyebrow(root, sheet, path),
        *_rule_middle_dots(root, path),
        *_rule_dash_label(root, path),
        *_rule_arrow(root, path),
        *_rule_near_black(root, sheet, path),
        *_rule_accent(root, path),
        *_rule_numbered(root, path),
        *_rule_card_kit(root, sheet, path),
        *_rule_entrance(root, sheet, path),
        *_rule_vague_label(root, path),
        *_rule_filler_first(root, path),
        *_rule_raw_colour(root, sheet, path),
        *perception.rule_affordance(root, sheet, path, _style, _finding),
        *perception.rule_optical_centre(root, sheet, path, _style, _finding),
    ]
    return sorted(findings, key=lambda f: (f["path"] != path, f["line"], f["rule"]))


def audit_tells(path: Path) -> list[dict[str, Any]]:
    """Audit one HTML file, with the local stylesheets it links.

    Parameters
    ----------
    path : pathlib.Path
        The page.

    Returns
    -------
    list of dict
        Findings, as :func:`audit_tells_html` returns them.

    Raises
    ------
    ValueError
        When the file is not UTF-8 text (a binary file, a UTF-16 page).
    """
    refuse_binary(Path(path))
    source = Path(path).read_text(encoding="utf-8", errors="replace")
    return audit_tells_html(source, str(path), Path(path).resolve().parent)


def count_by_rule(findings: list[dict[str, Any]]) -> dict[str, int]:
    """``{"TELL002": 3, ...}``, every rule present, zero included."""
    counts = Counter(f["rule"] for f in findings)
    return {rule: counts.get(rule, 0) for rule in RULES}


# ── Repairs ────────────────────────────────────────────────────────────────

#: An arrow at the end of a link's content, with the space before it and an
#: optional wrapper span around it; entities spelled out as the source has them.
_ARROW_TOKEN = rf"(?:[{_ARROWS}]|&rarr;|&#8594;|&#x2192;|&LongRightArrow;)"
_TRAILING_ARROW_SOURCE = re.compile(
    rf"(?:\s|&nbsp;|&#160;| )*(?:<span\b[^>]*>\s*{_ARROW_TOKEN}\s*</span>|{_ARROW_TOKEN})"
    rf"(?P<tail>\s*(?:</[a-z]+>\s*)*)$",
    re.I,
)


def _strip_arrow(inner: str) -> str:
    """The content of a link with its trailing arrow removed."""
    return _TRAILING_ARROW_SOURCE.sub(lambda m: m.group("tail"), inner, count=1)


def fix_tells(path: Path) -> tuple[int, list[str]]:
    """Apply the mechanical repairs to one HTML file, in place.

    Four repairs, and only these: a trailing arrow leaves the text of a link
    or a button (``TELL004``); a near-black text colour written in the
    page becomes ``var(--token)`` when the page defines a text token
    (``TELL005``); a link inside a sentence loses ``no-underline``
    (``TELL013``); a full-height box that centres its content gains
    ``pb-[10vh]`` (``TELL014``). A background, a named Tailwind shade and anything in a
    linked stylesheet stay as they are: replacing them needs a choice of
    colour, which is the designer's.

    Parameters
    ----------
    path : pathlib.Path
        The page to repair.

    Returns
    -------
    tuple of (int, list of str)
        How many repairs were written, and one note per repair.
    """
    path = Path(path)
    # Strict UTF-8 and the line endings as written: a lenient read would turn
    # Latin-1 bytes into U+FFFD and CRLF into LF in the file written back.
    try:
        source = path.read_bytes().decode("utf-8")
    except UnicodeDecodeError:
        print(f"{path}: not UTF-8, left as it is", file=sys.stderr)
        return 0, []
    root, styles = parse_html(source)
    sheet = Stylesheet()
    for css, line in styles:
        read_css(css, str(path), line, sheet)
    for linked in _local_stylesheets(root, path.resolve().parent):
        try:
            read_css(linked.read_text(encoding="utf-8", errors="replace"), str(linked), 1, sheet)
        except OSError:
            continue  # an unreadable stylesheet is one the page does not get either

    notes: list[str] = []
    edits: list[tuple[int, int, str]] = []
    for node in root.walk():
        if node.tag in ("a", "button") or node.attrs.get("role") == "button":
            text = node.text()
            if not (text and _TRAILING_ARROW.search(text) and text.strip() not in _ARROWS):
                continue
            open_end = source.find(">", node.start) + 1
            close_start = source.rfind("<", open_end, node.end)
            if close_start <= open_end:
                continue
            inner = source[open_end:close_start]
            repaired = _strip_arrow(inner)
            if repaired != inner:
                edits.append((open_end, close_start, repaired))
                notes.append(f"{path}:{node.line}: TELL004 arrow removed from {text!r}")
    class_edits, class_notes = perception.fix_edits(source, root, sheet, str(path), _style)
    edits.extend(class_edits)
    notes.extend(class_notes)
    # Nested actions (an <a> inside a <button>) would edit one range twice.
    edits.sort()
    kept: list[tuple[int, int, str]] = []
    for edit in edits:
        if not kept or edit[0] >= kept[-1][1]:
            kept.append(edit)
    for start, end, text in reversed(kept):
        source = source[:start] + text + source[end:]
    written = len(kept)

    token = _text_token(sheet)
    if token:
        source, count = _replace_text_colours(source, token)
        if count:
            notes.append(f"{path}: TELL005 {count} near-black text colour(s) now var({token})")
            written += count
    if written:
        path.write_text(source, encoding="utf-8", newline="")
    return written, notes


def _replace_text_colours(source: str, token: str) -> tuple[str, int]:
    """Point near-black ``color`` declarations and ``text-[#…]`` classes at ``token``."""
    count = 0

    def declaration(match: re.Match[str]) -> str:
        nonlocal count
        value = match.group(2)
        hexes = _HEX.findall(value)
        if not hexes or not all(is_near_black(h) for h in hexes):
            return match.group(0)
        count += 1
        return f"{match.group(1)}{_HEX.sub(f'var({token})', value)}"

    def css_block(match: re.Match[str]) -> str:
        return re.sub(r"((?<![\w-])color\s*:\s*)([^;}\"]+)", declaration, match.group(0))

    # <style> blocks and style="" attributes are the only places a page writes
    # CSS; a `color:` anywhere else is prose about colour, not a declaration.
    source = re.sub(r"<style\b[^>]*>.*?</style>", css_block, source, flags=re.S | re.I)
    source = re.sub(r"\bstyle\s*=\s*(\"[^\"]*\"|'[^']*')", css_block, source, flags=re.I)

    def arbitrary(match: re.Match[str]) -> str:
        nonlocal count
        if not is_near_black(match.group(2)):
            return match.group(0)
        count += 1
        return f"{match.group(1)}text-[var({token})]"

    def class_attr(match: re.Match[str]) -> str:
        return re.sub(
            r"((?<![\w\[-])(?:[a-z0-9-]+:)*)text-\[(#[0-9a-fA-F]{3,8})\]", arbitrary, match.group(0)
        )

    source = re.sub(r"\bclass\s*=\s*(\"[^\"]*\"|'[^']*')", class_attr, source, flags=re.I)
    return source, count


# ── Command line ───────────────────────────────────────────────────────────


def gather(paths: list[str]) -> list[Path]:
    """Expand files and folders into the sorted HTML files below them."""
    skip = {"node_modules", ".git", "__pycache__", "dist", "build", "vendor", ".venv"}
    out: set[Path] = set()
    for raw in paths:
        p = Path(raw)
        if p.is_dir():
            for f in p.rglob("*"):
                if (
                    f.is_file()
                    and f.suffix.lower() in HTML_EXTS
                    and not (set(f.relative_to(p).parts) & skip)
                ):
                    out.add(f)
        elif p.is_file():
            out.add(p)
    return sorted(out)


def _build() -> click.Command:
    """The click command, built on first use so the library imports no click."""
    import click
    from _click import sprezzature_command

    @sprezzature_command(
        "sprezzature-ui-audit-tells",
        help="Find the template chrome that marks a page as generated: spaced-capital "
        "eyebrows, A · B · C meta, WORD — fragment labels, arrows on links, tinted "
        "near-black, one-word headline accents, 01/02/03 markers, card kits, "
        "section entrances, vague labels, raw colours and bare links.\n\nPATHS: HTML files and/or folders to audit.",
        epilog="\b\nRules: " + ", ".join(f"{r} {n}" for r, (n, _) in RULES.items()) + ".\n"
        "Exit 0 clean, 1 on any finding, 2 on a usage error or a failure.",
    )
    @click.argument("paths", nargs=-1, required=True, type=click.Path(exists=True))
    @click.option("--json", "as_json", is_flag=True, help="Emit the findings as one JSON envelope.")
    @click.option(
        "--fix",
        "do_fix",
        is_flag=True,
        help="Strip trailing arrows from links, point near-black text colours at the "
        "page's text token, underline links in a sentence and add pb-[10vh] to a centred "
        "full-height box, then audit again.",
    )
    def _command(paths: tuple[str, ...], as_json: bool, do_fix: bool) -> int:
        """Audit `paths`; with ``--fix`` repair what is mechanical first."""
        from os_helper.envelope import emit

        files = gather(list(paths))
        notes: list[str] = []
        if do_fix:
            for f in files:
                notes.extend(fix_tells(f)[1])
        findings: list[dict[str, Any]] = []
        for f in files:
            findings.extend(audit_tells(f))
        if as_json:
            payload: Any = {"fixed": notes, "findings": findings} if do_fix else findings
            emit(payload)
        else:
            # What --fix changed is a note on stderr; the findings are the result.
            for note in notes:
                print(note, file=sys.stderr)
            for fd in findings:
                print(
                    f"{fd['path']}:{fd['line']}: {fd['rule']} {fd['name']}: "
                    f"{fd['message']}. Fix: {fd['fix']}."
                )
            print()
            print(f"{len(findings)} finding(s)." if findings else "0 findings.")
        return 1 if findings else 0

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
