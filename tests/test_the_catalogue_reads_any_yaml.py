"""
A catalogue the YAML parser reads in a surprising way still compiles.

Each case below crashed ``sprezzature-ui-i18n-make --compile`` or
``sprezzature-ui-i18n-audit --fix`` with a traceback on 2026-12-10:

* ``no`` is the code for Norwegian and a YAML 1.1 boolean, so
  ``locales: [en, no]`` loaded as ``["en", False]`` and ``json.dumps`` died
  sorting a bool against a string;
* a message id written ``404:`` loaded as an integer, same death;
* a file holding a list, or ``gui:`` with nothing under it, met ``.get`` or
  ``in`` on the wrong type.

The class is "the reader trusted the shape YAML happened to produce". The
guard is one reader, :func:`i18n_make.load_catalog`, used by both tools.

Author
------
`Warith HARCHAOUI, Ph.D. <https://www.linkedin.com/in/warith-harchaoui/>`_
"""

from __future__ import annotations

import json
from pathlib import Path

import audit_i18n  # noqa: E402 — via tests/conftest.py sys.path
import i18n_make  # noqa: E402
import pytest


def _compile(tmp_path: Path, text: str) -> dict:
    catalog = tmp_path / "locales" / "i18n.yaml"
    catalog.parent.mkdir(parents=True)
    catalog.write_text(text, encoding="utf-8")
    return json.loads(i18n_make.compile_json(catalog).read_text(encoding="utf-8"))


def test_norwegian_is_a_locale_not_a_boolean(tmp_path: Path) -> None:
    data = _compile(tmp_path, "locales: [en, no]\ngui:\n  action.save: {en: Save, no: Lagre}\n")
    assert data["locales"] == ["en", "no"]
    assert data["gui"]["action.save"]["no"] == "Lagre"


def test_true_and_false_stay_booleans(tmp_path: Path) -> None:
    """Only the YAML 1.1 words are dropped; YAML 1.2's two booleans remain."""
    data = _compile(tmp_path, "locales: [en]\nflags: {rtl: false}\n")
    assert data["flags"]["rtl"] is False


def test_a_numeric_message_id_compiles(tmp_path: Path) -> None:
    data = _compile(tmp_path, "locales: [en]\ngui:\n  404: {en: Not found}\n  ok: {en: OK}\n")
    assert data["gui"]["404"] == {"en": "Not found"}


@pytest.mark.parametrize(
    ("text", "said"),
    [
        ("- just\n- a list\n", "mapping"),
        ("locales: en\n", "`locales:`"),
        ("gui: [a, b]\n", "`gui:`"),
        ("gui: {a: [\n", "not valid YAML"),
    ],
)
def test_a_malformed_catalogue_is_one_line_not_a_traceback(
    tmp_path: Path, text: str, said: str
) -> None:
    with pytest.raises(ValueError) as stopped:
        _compile(tmp_path, text)
    assert said in str(stopped.value)
    assert "i18n.yaml" in str(stopped.value)


def test_a_library_caller_gets_an_exception_not_an_exit(tmp_path: Path) -> None:
    """``load_catalog`` is exported: SystemExit is not an Exception, so a caller's
    ``except Exception`` let it end their process."""
    catalog = tmp_path / "i18n.yaml"
    catalog.write_text("- a list\n", encoding="utf-8")
    try:
        i18n_make.load_catalog(catalog)
    except Exception as exc:  # noqa: BLE001 — what a library caller writes
        assert "mapping" in str(exc)
    else:
        pytest.fail("a list read as a catalogue")
    with pytest.raises(FileNotFoundError):
        i18n_make.compile_json(tmp_path / "absent.yaml")


def test_the_commands_still_answer_a_bad_catalogue_in_one_line(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """i18n-make exits 1, the audit's --fix exits 2 with a failed envelope."""
    catalog = tmp_path / "locales" / "i18n.yaml"
    catalog.parent.mkdir(parents=True)
    catalog.write_text("gui: [a, b]\n", encoding="utf-8")
    assert i18n_make.main(["--dir", str(tmp_path), "--compile"]) == 1
    assert "Error: ValueError:" in capsys.readouterr().err
    js = tmp_path / "app.js"
    js.write_text('const i18n = { en: "Save", fr: "Enregistrer" };\n', encoding="utf-8")
    argv = ["--json", "--fix", "--catalog", str(catalog), str(js)]
    assert audit_i18n.main(argv) == 2
    assert json.loads(capsys.readouterr().out)["ok"] is False


def test_fix_writes_into_empty_sections(tmp_path: Path) -> None:
    """``gui:`` and ``prompts:`` with nothing under them are empty, not absent."""
    catalog = tmp_path / "i18n.yaml"
    catalog.write_text("gui:\nprompts:\n", encoding="utf-8")
    js = tmp_path / "app.js"
    js.write_text('const i18n = { en: "Save", fr: "Enregistrer" };\n', encoding="utf-8")
    written, _ = audit_i18n.fix([js], catalog)
    assert written == 1
    assert "Enregistrer" in catalog.read_text(encoding="utf-8")


def test_fix_keeps_norwegian_a_string_on_the_way_back(tmp_path: Path) -> None:
    """Read and rewritten by --fix, then compiled: ``no`` must survive both."""
    catalog = tmp_path / "locales" / "i18n.yaml"
    catalog.parent.mkdir()
    catalog.write_text("locales: [en, no]\ngui: {}\n", encoding="utf-8")
    js = tmp_path / "app.js"
    js.write_text('const i18n = { en: "Save", no: "Lagre", fr: "Enregistrer" };\n')
    audit_i18n.fix([js], catalog)
    data = json.loads(i18n_make.compile_json(catalog).read_text(encoding="utf-8"))
    assert data["locales"] == ["en", "no"]


def test_json_is_honoured_with_fix(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """``--json --fix`` printed prose: an option accepted and then ignored."""
    js = tmp_path / "app.js"
    js.write_text('const i18n = { en: "Save", fr: "Enregistrer" };\n', encoding="utf-8")
    catalog = tmp_path / "locales" / "i18n.yaml"
    code = audit_i18n.main(["--json", "--fix", "--catalog", str(catalog), str(js)])
    envelope = json.loads(capsys.readouterr().out)
    assert envelope["ok"] is True and envelope["error"] is None
    report = envelope["data"]
    assert code == 1
    assert report["written"] == 1
    assert report["findings"][0]["rule"] == "I18N001"


def test_the_reader_is_part_of_the_library() -> None:
    import sprezzature_ui

    assert callable(sprezzature_ui.load_catalog)


def test_a_catalogue_that_is_not_utf_8_is_named(tmp_path: Path) -> None:
    """The codec's own message gives a byte offset and no file."""
    catalog = tmp_path / "locales" / "i18n.yaml"
    catalog.parent.mkdir()
    catalog.write_bytes(b"locales: [en]\ngui: {a: {en: caf\xe9}}\n")
    with pytest.raises(ValueError, match="i18n.yaml: not UTF-8"):
        i18n_make.load_catalog(catalog)
