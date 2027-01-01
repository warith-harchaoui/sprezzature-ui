"""
The generic-tells audit catches each tell and leaves its nearest honest twin alone.

Every rule gets two cases. The first is the markup it exists to catch. The
second is the closest markup that is a choice rather than a default (a real
``<ol>`` timeline numbered 01/02/03, a two-part ``A · B``, one eyebrow on one
heading), and the rule has to stay silent on it. A rule that passes only the
first case is a rule that fires on everything; the second case is what makes
a finding worth reading.

Author
------
`Warith HARCHAOUI, Ph.D. <https://www.linkedin.com/in/warith-harchaoui/>`_
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import audit_generic_tells as tells  # via tests/conftest.py sys.path
import pytest

ROOT = Path(__file__).resolve().parent.parent


def _rules(html: str, stylesheets: list[str] | None = None) -> list[str]:
    """The rule ids the audit reports on ``html``."""
    return [f["rule"] for f in tells.audit_tells_html(html, stylesheets=stylesheets)]


def _page(body: str, head: str = "") -> str:
    """A minimal page around ``body``."""
    return f"<!doctype html><html lang='en'><head>{head}</head><body>{body}</body></html>"


EYEBROW = '<p class="uppercase tracking-widest text-xs">{}</p><h2>{}</h2>'

# ── TELL001 eyebrow ────────────────────────────────────────────────────────


def test_an_eyebrow_above_every_heading_is_chrome() -> None:
    body = "".join(EYEBROW.format(f"Part {i}", f"Heading {i}") for i in range(3))
    assert _rules(_page(body)).count("TELL001") == 3


def test_one_eyebrow_on_a_page_of_headings_is_a_choice() -> None:
    body = EYEBROW.format("Case study", "One") + "<h2>Two</h2><h2>Three</h2>"
    assert "TELL001" not in _rules(_page(body))


def test_capitals_without_tracking_are_not_an_eyebrow() -> None:
    body = "".join(f'<p class="uppercase">Part {i}</p><h2>H {i}</h2>' for i in range(3))
    assert "TELL001" not in _rules(_page(body))


def test_an_eyebrow_set_in_the_page_css_is_seen() -> None:
    head = "<style>.kicker{text-transform:uppercase;letter-spacing:.12em}</style>"
    body = "".join(f'<p class="kicker">Part {i}</p><h3>H {i}</h3>' for i in range(3))
    assert _rules(_page(body, head)).count("TELL001") == 3


def test_negative_tracking_is_not_an_eyebrow() -> None:
    body = "".join(
        f'<p class="uppercase tracking-tight">Part {i}</p><h2>H {i}</h2>' for i in range(3)
    )
    assert "TELL001" not in _rules(_page(body))


# ── TELL002 middle-dot meta ────────────────────────────────────────────────


def test_three_parts_joined_by_middle_dots_are_flagged() -> None:
    assert _rules(_page("<p>12 min · Design · 2026</p>")) == ["TELL002"]


def test_two_parts_joined_by_a_middle_dot_pass() -> None:
    assert _rules(_page("<p>12 min · Design</p>")) == []


def test_two_short_strings_in_separate_blocks_are_not_one_meta() -> None:
    assert _rules(_page("<header><p>A · B</p></header><footer><p>C · D</p></footer>")) == []


def test_dots_spread_over_inline_spans_are_one_meta() -> None:
    page = _page("<p><span>A</span> · <time>2026</time> · <a href='#'>C</a></p>")
    assert _rules(page) == ["TELL002"]


# ── TELL003 dash label ─────────────────────────────────────────────────────


def test_a_word_a_spaced_em_dash_a_fragment_is_flagged() -> None:
    assert _rules(_page("<li><strong>Speed</strong> — built in</li>")) == ["TELL003"]


def test_an_em_dash_inside_a_sentence_passes() -> None:
    page = _page("<p>The audit reads the page — nothing else — and reports.</p>")
    assert _rules(page) == []


def test_an_unspaced_em_dash_passes() -> None:
    assert _rules(_page("<p>Speed—built in</p>")) == []


# ── TELL004 arrow CTA ──────────────────────────────────────────────────────


def test_an_arrow_appended_to_a_link_is_flagged() -> None:
    page = _page('<a href="/pro">See the Studio <span aria-hidden="true">→</span></a>')
    assert _rules(page) == ["TELL004"]


def test_an_arrow_inside_a_sentence_is_not_a_cta() -> None:
    assert _rules(_page("<p>Input → output, then <a href='#'>read more</a>.</p>")) == []


def test_an_icon_only_next_link_passes() -> None:
    assert _rules(_page('<a href="/2" aria-label="Next page">→</a>')) == []


# ── TELL005 near-black ─────────────────────────────────────────────────────


@pytest.mark.parametrize("hex_value", ["#0B0B0B", "#111", "#111111", "#0a0a0a", "#141414"])
def test_a_tinted_near_black_is_near_black(hex_value: str) -> None:
    assert tells.is_near_black(hex_value)


@pytest.mark.parametrize("hex_value", ["#000", "#000000", "#1f2937", "#333", "#fff"])
def test_black_and_real_greys_are_not(hex_value: str) -> None:
    assert not tells.is_near_black(hex_value)


def test_near_black_in_a_class_an_attribute_or_a_rule_is_flagged() -> None:
    head = "<style>body{background:#0b0b0b}</style>"
    body = (
        '<p class="text-[#111]">a</p><p style="color:#0a0a0a">b</p><div class="bg-zinc-950">c</div>'
    )
    assert _rules(_page(body, head)).count("TELL005") == 4


def test_a_token_definition_is_not_a_use() -> None:
    head = "<style>:root{--ink:#111}body{color:var(--ink)}</style>"
    assert _rules(_page("<p>a</p>", head)) == []


def test_a_class_in_a_shared_stylesheet_counts_only_where_it_is_used() -> None:
    css = ".ink{color:#111}.other{background:#0b0b0b}"
    assert _rules(_page('<p class="ink">a</p>'), stylesheets=[css]) == ["TELL005"]


# ── TELL006 one-word accent ────────────────────────────────────────────────


def test_one_accented_word_in_a_headline_is_flagged() -> None:
    assert _rules(_page("<h1>Maps that <em>explain</em> the news</h1>")) == ["TELL006"]


def test_a_coloured_span_counts_as_an_accent() -> None:
    page = _page('<h2>Ship <span class="text-brand-blue">faster</span> today</h2>')
    assert _rules(page) == ["TELL006"]


def test_a_size_class_is_not_an_accent_nor_is_a_whole_emphasised_headline() -> None:
    page = _page(
        '<h1>Ship <span class="text-lg">faster</span></h1><h2><em>Whole headline</em></h2>'
    )
    assert _rules(page) == []


def test_a_screen_reader_span_is_not_an_accent() -> None:
    assert _rules(_page('<h1>Prices <span class="sr-only">in euros</span></h1>')) == []


# ── TELL007 numbered markers ───────────────────────────────────────────────

NUMBERED = "".join(f"<div><span>0{i}</span> <h3>Item {i}</h3></div>" for i in (1, 2, 3))


def test_01_02_03_on_a_grid_of_features_is_flagged() -> None:
    assert _rules(_page(f'<div class="grid">{NUMBERED}</div>')) == ["TELL007"]


def test_a_real_ol_timeline_numbered_01_02_03_passes() -> None:
    items = "".join(f"<li><span>0{i}</span> Step {i}</li>" for i in (1, 2, 3))
    assert _rules(_page(f"<ol>{items}</ol>")) == []


def test_a_dated_list_is_not_a_numbered_one() -> None:
    items = "".join(f"<li>0{i} December 2026: entry</li>" for i in (1, 2, 3))
    assert _rules(_page(f"<ul>{items}</ul>")) == []


def test_two_numbered_items_pass() -> None:
    items = "".join(f"<div>0{i} Item</div>" for i in (1, 2))
    assert _rules(_page(f"<div>{items}</div>")) == []


# ── TELL008 card kit ───────────────────────────────────────────────────────


def _cards(classes: list[str]) -> str:
    return (
        "<div class='grid'>"
        + "".join(f"<article class='{c} p-4'>Card {i}</article>" for i, c in enumerate(classes))
        + "</div>"
    )


def test_four_identical_rounded_shadowed_cards_are_the_kit() -> None:
    assert _rules(_page(_cards(["rounded-xl shadow-md"] * 4))) == ["TELL008"]


def test_three_cards_or_four_varied_ones_pass() -> None:
    assert _rules(_page(_cards(["rounded-xl shadow-md"] * 3))) == []
    varied = ["rounded-xl shadow-md", "rounded-xl shadow-md", "rounded-2xl shadow-lg", "rounded-xl"]
    assert _rules(_page(_cards(varied))) == []


def test_the_kit_is_seen_through_compiled_tailwind() -> None:
    css = (
        ".rounded-xl{border-radius:.75rem}"
        ".shadow-sm{--tw-shadow:0 1px 2px 0 rgb(0 0 0/.05);"
        "box-shadow:var(--tw-ring-offset-shadow,0 0 #0000),var(--tw-shadow)}"
        ".ring-1{box-shadow:var(--tw-ring-offset-shadow),var(--tw-ring-shadow)}"
    )
    assert _rules(_page(_cards(["rounded-xl shadow-sm"] * 4)), [css]) == ["TELL008"]
    # A ring is a border drawn with box-shadow, not a soft shadow.
    assert _rules(_page(_cards(["rounded-xl ring-1"] * 4)), [css]) == []


# ── TELL009 section entrance ───────────────────────────────────────────────


def test_the_same_fade_up_on_every_section_is_flagged() -> None:
    body = "".join(f"<section class='fade-up'><h2>S{i}</h2></section>" for i in range(3))
    assert _rules(_page(body)) == ["TELL009"]


def test_one_orchestrated_reveal_passes() -> None:
    body = "<section class='reveal'><h2>Hero</h2></section><section><h2>B</h2></section>" * 1
    body += "<section><h2>C</h2></section>"
    assert _rules(_page(body)) == []


def test_a_keyframe_entrance_on_every_section_is_seen() -> None:
    head = (
        "<style>@keyframes rise{from{opacity:0;transform:translateY(8px)}to{opacity:1}}"
        "section{animation:rise .4s ease-out}</style>"
    )
    body = "".join(f"<section><h2>S{i}</h2></section>" for i in range(3))
    assert _rules(_page(body, head)) == ["TELL009"]


def test_a_loop_animation_is_not_an_entrance() -> None:
    body = "".join(f"<section class='animate-pulse'><h2>S{i}</h2></section>" for i in range(3))
    assert _rules(_page(body)) == []


# ── TELL010 vague microcopy ────────────────────────────────────────────────


def test_a_label_that_names_no_action_is_flagged_in_both_languages() -> None:
    body = (
        "<div><a href='/a'>Learn more</a></div><button type='submit'>Submit</button>"
        "<p><a href='/b'>En savoir plus</a></p><input type='submit' value='Valider'>"
        "<button type='submit'>Envoyer</button>"
    )
    assert _rules(_page(body)) == ["TELL010"] * 5


def test_a_label_that_names_its_action_passes() -> None:
    body = (
        "<a href='/r'>Read the 2026 report</a><button type='submit'>Book a call</button>"
        "<a href='/t'>Télécharger le rapport</a><a href='/m'>More than a map</a>"
        "<button type='submit'>Envoyer le message</button>"
    )
    assert _rules(_page(body)) == []


# ── TELL011 filler first ───────────────────────────────────────────────────


def test_a_heading_that_opens_on_filler_is_flagged() -> None:
    body = "<h1>Welcome to Acme maps</h1><h2>Découvrez nos cartes</h2><a href='/x'>Click here to download</a>"
    assert _rules(_page(body)) == ["TELL011"] * 3


def test_a_heading_that_opens_on_its_subject_passes() -> None:
    body = "<h1>Maps a newsroom can publish</h1><h2>Cartes de situation</h2><p>Welcome to the page.</p>"
    assert _rules(_page(body)) == []


# ── TELL012 raw colour ─────────────────────────────────────────────────────

TOKENS = "<style>:root{--text:#1d1d1f;--accent:#0a66c2;--blue-500:#3b82f6}</style>"


def test_a_literal_or_a_hue_token_beside_the_tokens_is_flagged() -> None:
    head = TOKENS + "<style>h1{color:#0a66c2}.cta{background:var(--blue-500)}</style>"
    body = (
        "<h1>Maps</h1><a class='cta' href='/x'>Book a call</a><p style='color:rgb(200,0,0)'>x</p>"
    )
    assert _rules(_page(body, head)) == ["TELL012"] * 3


def test_a_role_token_or_a_page_without_tokens_passes() -> None:
    head = TOKENS + "<style>h1{color:var(--text)}.cta{background:var(--accent)}</style>"
    body = "<h1>Maps</h1><a class='cta' href='/x'>Book a call</a>"
    assert _rules(_page(body, head)) == []
    # No colour tokens at all: a literal is the page's only system.
    assert _rules(_page("<h1>Maps</h1>", "<style>h1{color:#0a66c2}</style>")) == []


# ── Repairs ────────────────────────────────────────────────────────────────


def test_fix_strips_the_arrow_and_keeps_the_link(tmp_path: Path) -> None:
    page = tmp_path / "p.html"
    page.write_text(
        _page(
            '<a href="/pro">See the Studio <span aria-hidden="true">&rarr;</span></a>'
            "<button>Send the message →</button>"
        ),
        encoding="utf-8",
    )
    written, notes = tells.fix_tells(page)
    text = page.read_text(encoding="utf-8")
    assert written == 2 and len(notes) == 2
    assert '<a href="/pro">See the Studio</a>' in text
    assert "<button>Send the message</button>" in text
    assert tells.audit_tells(page) == []


def test_fix_points_near_black_text_at_the_page_token(tmp_path: Path) -> None:
    page = tmp_path / "p.html"
    head = "<style>:root{--ink:#1d1d1f}h1{color:#111}</style>"
    page.write_text(_page('<p class="text-[#0b0b0b]">a</p>', head), encoding="utf-8")
    written, _ = tells.fix_tells(page)
    text = page.read_text(encoding="utf-8")
    assert written == 2
    assert "h1{color:var(--ink)}" in text and "text-[var(--ink)]" in text
    assert "--ink:#1d1d1f" in text  # the token itself is never rewritten


def test_fix_leaves_near_black_alone_without_a_token_or_on_a_background(tmp_path: Path) -> None:
    page = tmp_path / "p.html"
    source = _page(
        '<p class="text-[#111]">a</p>', "<style>:root{--ink:#222}body{background:#111}</style>"
    )
    page.write_text(source.replace("--ink:#222", "--gap:4px"), encoding="utf-8")
    assert tells.fix_tells(page) == (0, [])
    page.write_text(source, encoding="utf-8")
    tells.fix_tells(page)
    assert "body{background:#111}" in page.read_text(encoding="utf-8")


def test_fix_keeps_crlf_line_endings(tmp_path: Path) -> None:
    page = tmp_path / "p.html"
    page.write_bytes(_page("\r\n<button>Send the message →</button>\r\n").encode("utf-8"))
    written, _ = tells.fix_tells(page)
    data = page.read_bytes()
    assert written == 1
    assert b"\r\n<button>Send the message</button>\r\n" in data


def test_fix_leaves_a_file_that_is_not_utf8_untouched(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    page = tmp_path / "p.html"
    # A Latin-1 é next to a UTF-8 arrow: a lenient read would rewrite both.
    original = _page("<p>caf\xe9</p><button>Send ARROW</button>").encode("latin-1")
    original = original.replace(b"ARROW", "→".encode())
    page.write_bytes(original)
    assert tells.fix_tells(page) == (0, [])
    assert page.read_bytes() == original
    assert "UTF-8" in capsys.readouterr().err


def test_fix_survives_an_unreadable_linked_stylesheet(tmp_path: Path) -> None:
    page = tmp_path / "p.html"
    sheet = tmp_path / "site.css"
    sheet.write_text("p{color:red}", encoding="utf-8")
    sheet.chmod(0)  # the page links it, nobody can read it
    page.write_text(
        _page("<button>Send the message →</button>", '<link rel="stylesheet" href="site.css">'),
        encoding="utf-8",
    )
    assert tells.fix_tells(page)[0] == 1


# ── Surfaces ───────────────────────────────────────────────────────────────


def test_the_command_exits_1_with_json_and_0_when_clean(tmp_path: Path) -> None:
    bad, good = tmp_path / "bad.html", tmp_path / "good.html"
    bad.write_text(_page("<p>A · B · C</p>"), encoding="utf-8")
    good.write_text(_page("<p>A · B</p>"), encoding="utf-8")
    script = ROOT / "scripts" / "audit_generic_tells.py"
    run = subprocess.run(
        [sys.executable, str(script), "--json", str(bad)], capture_output=True, text=True
    )
    assert run.returncode == 1
    assert [f["rule"] for f in json.loads(run.stdout)["data"]] == ["TELL002"]
    assert subprocess.run([sys.executable, str(script), str(good)]).returncode == 0


def test_the_front_door_carries_audit_tells() -> None:
    from sprezzature_ui.cli import main

    assert "audit-tells" in main.commands


def test_the_route_answers_with_counts_and_reads_posted_css() -> None:
    pytest.importorskip("fastapi")
    from fastapi.testclient import TestClient

    from sprezzature_ui.api import app

    client = TestClient(app)
    response = client.post(
        "/v1/audit-tells",
        json={"source": _page('<p class="ink">a</p>'), "stylesheets": [".ink{color:#111}"]},
    )
    assert response.status_code == 200
    assert response.json()["counts"]["TELL005"] == 1
    route = next(r for r in app.routes if getattr(r, "path", "") == "/v1/audit-tells")
    assert route.summary and route.description and "TELL009" in route.description


def test_the_mcp_server_publishes_audit_tells() -> None:
    from sprezzature_ui.mcp import mcp

    assert "audit_tells" in {tool.name for tool in mcp.tools}
    assert "audit_tells" in mcp.description


def test_the_library_exports_the_audit_without_loading_click() -> None:
    probe = (
        "import sys, sprezzature_ui; sprezzature_ui.audit_tells; sprezzature_ui.fix_tells; "
        "print(sorted(m for m in ('yaml', 'click') if m in sys.modules))"
    )
    out = subprocess.run(
        [sys.executable, "-c", probe], cwd=ROOT, capture_output=True, text=True, check=True
    ).stdout.strip()
    assert out == "[]"
