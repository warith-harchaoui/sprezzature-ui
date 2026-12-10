"""
What ``--fix`` writes into the catalogue is the text the page displayed.

Only ``\\"`` and ``\\'`` were undone, so ``"Line\\nbreak"`` and
``"caf\\u00e9"`` reached ``locales/i18n.yaml`` as a backslash followed by
letters. The catalogue then held a different string from the one the user saw,
and the first build from it shipped the backslashes.

The same audit also missed right-to-left tables: Hebrew, Persian and Urdu
were not locale codes it knew, so ``{ en: …, he: … }`` held one known code
and passed.

Author
------
`Warith HARCHAOUI, Ph.D. <https://www.linkedin.com/in/warith-harchaoui/>`_
"""

from __future__ import annotations

from pathlib import Path

import audit_i18n  # noqa: E402 — via tests/conftest.py sys.path
import pytest


@pytest.mark.parametrize(
    ("literal", "shown"),
    [
        (r"Line\nbreak", "Line\nbreak"),
        (r"café", "café"),
        (r"L\x27avion", "L'avion"),
        (r"a \\ b", "a \\ b"),
        (r"\u{1F600}", "😀"),
        (r"😀", "😀"),
        (r"\u{110000}", r"\u{110000}"),
        (r"\"quoted\"", '"quoted"'),
    ],
)
def test_an_escape_reaches_the_catalogue_as_what_it_stands_for(
    tmp_path: Path, literal: str, shown: str
) -> None:
    js = tmp_path / "app.js"
    js.write_text(f'const i18n = {{\n  "k": {{ en: "{literal}", fr: "x" }},\n}};\n')
    entries, unparsed = audit_i18n.extract_js(js)
    assert not unparsed
    assert entries["k"]["en"] == shown


@pytest.mark.parametrize("code", ["he", "fa", "ur", "ar"])
def test_a_right_to_left_table_is_found_without_a_telltale_name(
    tmp_path: Path, code: str
) -> None:
    js = tmp_path / "app.js"
    js.write_text(f'button.label = {{ en: "Save", {code}: "שמור" }};\n', encoding="utf-8")
    assert [f["rule"] for f in audit_i18n.audit_js(js)] == ["I18N001"]


def test_an_id_and_a_number_are_still_not_a_table(tmp_path: Path) -> None:
    """``id`` and ``no`` were left out of the codes on purpose."""
    js = tmp_path / "app.js"
    js.write_text('const row = { id: "main", no: "3", en: "x" };\n', encoding="utf-8")
    assert audit_i18n.audit_js(js) == []
