#!/usr/bin/env python3
"""
_perception
===========

Two rules of ``audit_generic_tells`` about how a reader perceives a page
before reading it, kept apart from the template tells because they are not
tells: a designed page breaks them as often as a generated one.

- ``TELL013`` affordance: an affordance is what a thing shows of how to use
  it. A link inside a sentence whose underline is removed (``no-underline``,
  ``text-decoration: none``), neither bold nor bordered in its place, looks
  like the words around it: colour alone is a cue a colour-blind reader
  misses. WCAG 1.4.1 failure F73 (https://www.w3.org/WAI/WCAG22/Techniques/failures/F73)
  accepts bold, or a contrast of 3:1 with the surrounding text at rest
  (technique G183), and refuses a cue that only appears on hover or focus,
  so ``hover:underline`` does not exempt a link. The 3:1 case needs the
  resolved colours, which sprezzature-colors measures; a link that relies
  on it is reported here and checked there. The reverse break, underlined text that is
  no link, is ``text-underline-not-link`` in sprezzature-accessibility and
  is not reported twice. ``--fix`` removes ``no-underline`` from the link.
- ``TELL014`` optical centre: the eye places the centre of a box slightly
  above its geometric middle, so content centred exactly in a full-height
  box (``h-screen``, ``min-h-screen``, ``100vh``) reads as sitting low. The
  upward bias is measured (Gatti 1924 on squares and triangles; the
  upward error of vertical line bisection, Drain and Reuter-Lorenz 1996);
  its size is not, and the 5 % lift below is a design convention within the
  3 to 12 % that practice uses, not a research figure. The
  rule fires on a full-height element that centres its content vertically
  with no offset of its own (no ``pb-``, ``mb-``, ``-translate-y-``).
  ``--fix`` adds ``pb-[10vh]``, which lifts the centre by 5 % of the screen.

Both rules take the tree and the helpers of ``audit_generic_tells`` as
arguments, so this module imports nothing from it.

Author
------
`Warith HARCHAOUI, Ph.D. <https://www.linkedin.com/in/warith-harchaoui/>`_
"""

from __future__ import annotations

import re
from collections.abc import Callable
from typing import Any

#: Rule id -> (name, one-line repair), merged into ``audit_generic_tells.RULES``.
RULES: dict[str, tuple[str, str]] = {
    "TELL013": (
        "affordance",
        "underline a link inside a sentence, or give it a bottom border",
    ),
    "TELL014": (
        "optical centre",
        "lift the centred block above the middle: pb-[10vh] on the full-height box",
    ),
}

#: The class ``--fix`` adds to a full-height box, and the one it removes from a link.
LIFT_CLASS = "pb-[10vh]"
NO_UNDERLINE = "no-underline"

#: Tailwind classes of a box as tall as the screen.
_FULL_HEIGHT_CLASS = re.compile(r"^(?:min-)?h-(?:screen|dvh|svh|lvh|\[100(?:d|s|l)?vh\])$")

#: An inline or stylesheet height of the whole screen.
_FULL_HEIGHT_VALUE = re.compile(r"^\s*100(?:d|s|l)?vh\s*$")

#: Classes that give a link a shape of its own: a border, a fill, padding.
_SHAPE_CLASS = re.compile(
    r"^(?:border(?:-[btlrxy])?(?:-\d+)?|bg-(?!transparent$)\S+|p[xyb]?-\d\S*)$"
)

#: Words of surrounding text from which a link runs inside a sentence.
RUNNING_WORDS = 3

#: Inline elements whose text reads as part of a sentence; a nested list, a
#: block, a link or a button next to the link is not prose around it.
_PROSE_INLINE = frozenset(
    "abbr b bdi bdo cite code data dfn em i kbd mark q s samp small span strong sub sup "
    "time u var".split()
)

#: Landmarks whose links F73 treats as evident from the page design.
_LINK_LANDMARKS = frozenset({"nav", "header"})

#: The CSS weight from which a link reads as bold.
BOLD_WEIGHT = 600

#: Tailwind weights that F73 accepts as a link's non-colour cue.
_BOLD_CLASS = frozenset({"font-semibold", "font-bold", "font-extrabold", "font-black"})

#: Classes that already move the content off the geometric middle.
_OFFSET_CLASS = re.compile(r"^(?:[a-z0-9-]+:)*(?:pb|mb|-mt|-translate-y|bottom|py)-")

StyleOf = Callable[[Any, Any], dict[str, str]]
Finding = Callable[[str, str, int, str, str], dict[str, Any]]


def _base_classes(node: Any) -> list[str]:
    """The classes that apply at rest and at every width: no ``md:`` or ``hover:``."""
    return [c for c in node.classes if ":" not in c]


def _bare_link(node: Any, style: dict[str, str]) -> bool:
    """A link whose resting style drops the underline and puts no border in its place."""
    decoration = style.get("text-decoration", style.get("text-decoration-line", ""))
    no_line = NO_UNDERLINE in _base_classes(node) or decoration.strip().startswith("none")
    if not no_line:
        return False
    classes = _base_classes(node)
    border = any(_SHAPE_CLASS.match(c) for c in classes) or any(
        p.startswith(("border", "background", "padding")) for p in style
    )
    weight = style.get("font-weight", "").strip()
    numeric = int(weight) >= BOLD_WEIGHT if weight.isdigit() else weight in ("bold", "bolder")
    bold = bool(_BOLD_CLASS & set(classes)) or numeric
    return not (border or bold)


def _prose_around(node: Any) -> str:
    """The text of the parent a reader reads as prose: no link, no button, no script."""
    parts: list[str] = []
    for child in node.parent.children if node.parent is not None else []:
        if isinstance(child, str):
            parts.append(child)
        elif child.tag in _PROSE_INLINE:
            parts.append(child.text())
    return " ".join(" ".join(parts).split())


def in_running_text(node: Any) -> bool:
    """Whether a link sits inside prose, outside a nav or a header.

    Sibling links and buttons are not prose: a toolbar of three links has
    text around each of them and no sentence.
    """
    if any(a.tag in _LINK_LANDMARKS for a in node.ancestors()):
        return False
    return len(re.findall(r"\w+", _prose_around(node))) >= RUNNING_WORDS


def rule_affordance(
    root: Any,
    sheet: Any,
    path: str,
    style_of: StyleOf,
    finding: Finding,
) -> list[dict[str, Any]]:
    """TELL013: a link inside a sentence that hides what it is."""
    return [
        finding("TELL013", path, node.line, "link in a sentence without underline", node.text())
        for node in root.walk()
        if node.tag == "a"
        and node.attrs.get("href") is not None
        and node.text().strip()
        and in_running_text(node)
        and _bare_link(node, style_of(node, sheet))
    ]


def _full_height(node: Any, style: dict[str, str]) -> bool:
    """Whether the box is as tall as the screen at rest."""
    if any(_FULL_HEIGHT_CLASS.match(c) for c in _base_classes(node)):
        return True
    return any(_FULL_HEIGHT_VALUE.match(style.get(p, "")) for p in ("height", "min-height"))


def _centres_vertically(node: Any, style: dict[str, str]) -> bool:
    """Whether the box puts its content in its vertical middle, at rest."""
    classes = set(_base_classes(node))
    display = style.get("display", "")
    flex = "flex" in classes or display.startswith("flex")
    grid = "grid" in classes or display.startswith("grid")
    column = "flex-col" in classes or style.get("flex-direction", "").startswith("column")
    align = "items-center" in classes or style.get("align-items", "") == "center"
    justify = "justify-center" in classes or style.get("justify-content", "") == "center"
    place = classes & {"place-items-center", "place-content-center", "content-center"}
    if flex:
        return justify if column else align
    return grid and bool(place or align)


def _offset(node: Any, style: dict[str, str]) -> bool:
    """Whether the box or its content already carries an upward offset."""
    if any(_OFFSET_CLASS.match(c) for c in node.classes):
        return True
    if any(p in style for p in ("padding-bottom", "margin-bottom", "transform")):
        return True
    children = node.elements()
    return len(children) == 1 and any(_OFFSET_CLASS.match(c) for c in children[0].classes)


def _reads_low(node: Any, style: dict[str, str]) -> bool:
    """A full-height box that centres its content with nothing lifting it."""
    return (
        _full_height(node, style) and _centres_vertically(node, style) and not _offset(node, style)
    )


def rule_optical_centre(
    root: Any, sheet: Any, path: str, style_of: StyleOf, finding: Finding
) -> list[dict[str, Any]]:
    """TELL014: content centred on the geometric middle of a full-height box."""
    out = []
    for node in root.walk():
        style = style_of(node, sheet)
        if _reads_low(node, style):
            out.append(
                finding(
                    "TELL014",
                    path,
                    node.line,
                    "content centred on the geometric middle of a full-height box reads low",
                    " ".join(node.classes) or node.tag,
                )
            )
    return out


# ── Repairs ────────────────────────────────────────────────────────────────

_CLASS_ATTR = re.compile(r"""(\sclass\s*=\s*)(["'])(.*?)\2""", re.I | re.S)


def _class_edit(source: str, node: Any, classes: list[str]) -> tuple[int, int, str] | None:
    """The edit that sets ``node``'s class attribute to ``classes``, in its start tag."""
    tag_end = source.find(">", node.start)
    match = _CLASS_ATTR.search(source, node.start, tag_end)
    if match is None:
        return None
    value = " ".join(classes)
    return match.start(3), match.end(3), value


def fix_edits(
    source: str,
    root: Any,
    sheet: Any,
    path: str,
    style_of: StyleOf,
) -> tuple[list[tuple[int, int, str]], list[str]]:
    """The class edits that repair ``TELL013`` links and ``TELL014`` boxes.

    Only a class attribute already in the source is rewritten: a link bared
    by a stylesheet rule, or a box centred by inline CSS, keeps its markup,
    because the repair then belongs in the stylesheet.

    Returns
    -------
    tuple of (list of (start, end, text), list of str)
        The edits, in source order, and one note per edit.
    """
    edits, notes = [], []
    for node in root.walk():
        style = style_of(node, sheet)
        if (
            node.tag == "a"
            and in_running_text(node)
            and NO_UNDERLINE in node.classes
            and _bare_link(node, style)
        ):
            edit = _class_edit(source, node, [c for c in node.classes if c != NO_UNDERLINE])
            note = f"{path}:{node.line}: TELL013 underline given back to {node.text()!r}"
        elif _reads_low(node, style):
            edit = _class_edit(source, node, [*node.classes, LIFT_CLASS])
            note = f"{path}:{node.line}: TELL014 {LIFT_CLASS} lifts the centred block"
        else:
            continue
        if edit is not None:
            edits.append(edit)
            notes.append(note)
    return edits, notes
