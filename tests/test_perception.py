"""
TELL013 (affordance) and TELL014 (optical centre) catch their break and leave the honest twin alone.

Same contract as ``test_audit_generic_tells.py``: each rule gets the markup
it exists to catch, then the nearest markup that is a choice (a nav link
without underline, a block already lifted, a column centred sideways), on
which it has to stay silent. The repairs run, then the audit runs again and
finds nothing, then a second repair writes nothing.

Author
------
`Warith HARCHAOUI, Ph.D. <https://www.linkedin.com/in/warith-harchaoui/>`_
"""

from __future__ import annotations

from pathlib import Path

import audit_generic_tells as tells  # via tests/conftest.py sys.path
import pytest


def _rules(html: str) -> list[str]:
    """The rule ids the audit reports on ``html``."""
    return [f["rule"] for f in tells.audit_tells_html(html)]


def _page(body: str, head: str = "") -> str:
    """A minimal page around ``body``."""
    return f"<!doctype html><html lang='en'><head>{head}</head><body>{body}</body></html>"


SENTENCE_LINK = '<p>Read <a href="/r" class="{}">the annual report</a> before the call.</p>'
HERO = '<section class="{}"><h1>Maps that tell who did what</h1></section>'


# ── TELL013 affordance ─────────────────────────────────────────────────────


@pytest.mark.parametrize(
    "html",
    [
        _page(SENTENCE_LINK.format("no-underline text-sky-700")),
        _page(SENTENCE_LINK.format("link"), "<style>.link{text-decoration:none}</style>"),
        _page(SENTENCE_LINK.format(""), "<style>a{text-decoration:none;color:#06c}</style>"),
    ],
    ids=["tailwind", "class-rule", "type-rule"],
)
def test_a_link_in_a_sentence_without_underline_is_reported(html: str) -> None:
    assert "TELL013" in _rules(html)


@pytest.mark.parametrize(
    "html",
    [
        _page(SENTENCE_LINK.format("text-sky-700")),
        _page(SENTENCE_LINK.format("no-underline border-b border-current")),
        _page(SENTENCE_LINK.format("no-underline hover:underline border-b-2")),
        _page(SENTENCE_LINK.format("no-underline font-semibold text-sky-700")),
        _page(
            SENTENCE_LINK.format("link"),
            "<style>.link{text-decoration:none;font-weight:700}</style>",
        ),
        _page('<nav><a href="/" class="no-underline">Home</a></nav>'),
        _page('<header><p>Read <a href="/r" class="no-underline">the report</a> now.</p></header>'),
        _page(
            '<div><a class="no-underline" href="/d">Docs</a><a class="no-underline" '
            'href="/p">PyPI</a><a class="no-underline" href="/g">GitHub</a></div>'
        ),
        _page(
            "<div><button>Language</button><button>Switch theme</button>"
            '<a class="no-underline" href="/g">Star on GitHub</a></div>'
        ),
        _page(SENTENCE_LINK.format("no-underline rounded bg-sky-100 px-2")),
        _page(
            SENTENCE_LINK.format("chip"),
            "<style>.chip{text-decoration:none;border:1px solid}</style>",
        ),
        _page('<p><a href="/r" class="no-underline">The annual report</a></p>'),
        _page(
            '<p>See <a href="/r" class="no-underline"><img src="l.png" alt="Report"></a> here.</p>'
        ),
    ],
    ids=[
        "underlined",
        "border",
        "border-2",
        "bold",
        "bold-rule",
        "nav",
        "header",
        "link-group",
        "toolbar",
        "chip",
        "bordered-rule",
        "link-alone",
        "image-link",
    ],
)
def test_an_underlined_bordered_or_standalone_link_is_left_alone(html: str) -> None:
    assert "TELL013" not in _rules(html)


def test_a_hover_only_underline_does_not_exempt_the_link() -> None:
    """F73: a cue that appears only on hover or focus is still a failure."""
    assert "TELL013" in _rules(_page(SENTENCE_LINK.format("no-underline hover:underline")))


def test_a_normal_weight_is_not_read_as_bold() -> None:
    css = "<style>.link{text-decoration:none;font-weight:normal}</style>"
    assert "TELL013" in _rules(_page(SENTENCE_LINK.format("link"), css))


def test_underlined_plain_text_is_left_to_accessibility() -> None:
    """``text-underline-not-link`` in sprezzature-accessibility owns it: no second name."""
    assert "TELL013" not in _rules(_page('<p>Read <span class="underline">this</span> now.</p>'))


# ── TELL014 optical centre ─────────────────────────────────────────────────


@pytest.mark.parametrize(
    "classes",
    [
        "min-h-screen flex items-center justify-center",
        "h-screen flex flex-col justify-center",
        "min-h-dvh grid place-items-center",
        "h-[100vh] flex items-center",
    ],
)
def test_a_block_centred_in_a_full_height_box_is_reported(classes: str) -> None:
    assert "TELL014" in _rules(_page(HERO.format(classes)))


def test_an_inline_full_height_flex_box_is_reported() -> None:
    hero = '<section style="min-height:100vh;display:flex;align-items:center"><h1>T</h1></section>'
    assert "TELL014" in _rules(_page(hero))


@pytest.mark.parametrize(
    "classes",
    [
        "min-h-screen flex items-center justify-center pb-[10vh]",
        "min-h-screen flex items-center -translate-y-8",
        "min-h-screen flex flex-col items-center",
        "py-24 flex items-center justify-center",
        "min-h-screen flex items-start",
    ],
    ids=["lifted", "translated", "centred-sideways", "not-full-height", "top"],
)
def test_a_lifted_sideways_or_short_box_is_left_alone(classes: str) -> None:
    assert "TELL014" not in _rules(_page(HERO.format(classes)))


# ── Repairs ────────────────────────────────────────────────────────────────


def test_fix_gives_the_underline_back_and_lifts_the_block(tmp_path: Path) -> None:
    page = tmp_path / "p.html"
    page.write_text(
        _page(
            HERO.format("min-h-screen flex items-center justify-center")
            + SENTENCE_LINK.format("no-underline text-sky-700")
            + '<nav><a href="/" class="no-underline">Home</a></nav>'
        ),
        encoding="utf-8",
    )
    written, notes = tells.fix_tells(page)
    text = page.read_text(encoding="utf-8")
    assert written == 2
    assert any("TELL013" in n for n in notes) and any("TELL014" in n for n in notes)
    assert 'class="text-sky-700"' in text
    assert 'class="min-h-screen flex items-center justify-center pb-[10vh]"' in text
    assert 'class="no-underline">Home' in text  # the nav link keeps its choice
    assert not {"TELL013", "TELL014"} & set(_rules(text))
    assert tells.fix_tells(page) == (0, [])


def test_fix_leaves_a_link_bared_by_a_stylesheet(tmp_path: Path) -> None:
    """The repair then belongs in the stylesheet; the markup has no class to drop."""
    page = tmp_path / "p.html"
    source = _page(SENTENCE_LINK.format("link"), "<style>.link{text-decoration:none}</style>")
    page.write_text(source, encoding="utf-8")
    assert tells.fix_tells(page) == (0, [])
    assert page.read_text(encoding="utf-8") == source


def test_both_rules_are_counted() -> None:
    assert {"TELL013", "TELL014"} <= set(tells.count_by_rule([]))
