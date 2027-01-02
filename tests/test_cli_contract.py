"""
The CLI contract of lot 7 (2026-12-28), held by running the commands.

Standard output carries the result alone; every JSON output is one envelope
``{"ok", "data", "error"}``; a failure from outside the code is one stderr
line (exit 1, or 2 for an audit, a yes/no check); Ctrl-C exits 130; a bug
keeps its traceback; ``--json`` is the one flag that asks for JSON.

No network, no model: the commands read files under ``tmp_path``.

Author
------
`Warith HARCHAOUI, Ph.D. <https://www.linkedin.com/in/warith-harchaoui/>`_
"""

from __future__ import annotations

import importlib
import json
from pathlib import Path

import audit_generic_tells
import audit_i18n
import click
import i18n_make
import pytest
from click.testing import CliRunner

from sprezzature_ui._tools import TOOLS
from sprezzature_ui.cli import main as front_door

PAGE = '<!doctype html><html lang="en"><head><title>t</title></head><body>{}</body></html>'


def _raise(exc: BaseException):
    def boom(*_args: object, **_kwargs: object) -> None:
        raise exc

    return boom


def test_a_json_command_prints_one_successful_envelope(tmp_path: Path, capsys) -> None:
    page = tmp_path / "bad.html"
    page.write_text(PAGE.format("<p>A · B · C</p>"), encoding="utf-8")
    assert audit_generic_tells.main(["--json", str(page)]) == 1  # findings: an answer
    envelope = json.loads(capsys.readouterr().out)
    assert envelope["ok"] is True and envelope["error"] is None
    assert [f["rule"] for f in envelope["data"]] == ["TELL002"]


@pytest.mark.parametrize("tool", [audit_generic_tells, audit_i18n])
def test_a_usage_error_under_json_prints_the_failed_envelope(tool, capsys) -> None:
    """A mistyped option left stdout empty: the caller parsed nothing."""
    with pytest.raises(SystemExit) as stop:
        tool.main(["--nope", "--json"])
    captured = capsys.readouterr()
    assert stop.value.code == 2 and "--nope" in captured.err
    assert json.loads(captured.out)["error"]["type"] == "NoSuchOption"


def test_an_audit_that_cannot_run_fails_with_an_envelope_and_exit_2(
    tmp_path: Path, capsys, monkeypatch: pytest.MonkeyPatch
) -> None:
    page = tmp_path / "app.js"
    page.write_text("const a = 1;\n", encoding="utf-8")
    monkeypatch.setattr(audit_i18n, "audit_path", _raise(OSError("disk gone")))
    assert audit_i18n.main(["--json", str(page)]) == 2
    captured = capsys.readouterr()
    assert json.loads(captured.out) == {
        "ok": False,
        "data": None,
        "error": {"type": "OSError", "message": "disk gone"},
    }
    assert captured.err.strip().splitlines() == ["Error: OSError: disk gone"]


def test_an_anticipated_failure_is_one_line_and_exit_1(
    tmp_path: Path, capsys, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(i18n_make, "scaffold", _raise(ValueError("not a catalogue")))
    assert i18n_make.main(["--dir", str(tmp_path), "--init"]) == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err.strip().splitlines() == ["Error: ValueError: not a catalogue"]


def test_stdout_carries_the_result_and_nothing_else(tmp_path: Path, capsys) -> None:
    """Each step of i18n-make is a note on stderr; the result is on disk."""
    assert i18n_make.main(["--dir", str(tmp_path)]) == 0
    captured = capsys.readouterr()
    assert captured.out == ""
    assert "compiled" in captured.err
    assert (tmp_path / "locales" / "i18n.json").is_file()


def test_ctrl_c_exits_130(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    page = tmp_path / "p.html"
    page.write_text(PAGE.format(""), encoding="utf-8")
    monkeypatch.setattr(audit_generic_tells, "audit_tells", _raise(KeyboardInterrupt()))
    with pytest.raises(SystemExit) as stop:
        audit_generic_tells.main([str(page)])
    assert stop.value.code == 130


def test_ctrl_c_through_the_front_door_exits_130(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(front_door.commands["tools"], "callback", _raise(KeyboardInterrupt()))
    assert CliRunner().invoke(front_door, ["tools"]).exit_code == 130


def test_a_bug_keeps_its_traceback(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    page = tmp_path / "p.html"
    page.write_text(PAGE.format(""), encoding="utf-8")
    monkeypatch.setattr(audit_generic_tells, "audit_tells", _raise(ZeroDivisionError("bug")))
    with pytest.raises(ZeroDivisionError):
        audit_generic_tells.main([str(page)])


def _commands() -> list[click.Command]:
    found: list[click.Command] = list(front_door.commands.values())
    for module_name, _description in TOOLS.values():
        module = importlib.import_module(module_name)
        build = getattr(module, "_build", None)
        found += [build()] if build else []
        found += [v for v in vars(module).values() if isinstance(v, click.Command)]
    return found


def test_no_format_option_offers_json() -> None:
    """JSON has one door, --json: no `--format` choice may name it."""
    for command in _commands():
        for param in command.params:
            if "--format" in getattr(param, "opts", []) and isinstance(param.type, click.Choice):
                assert "json" not in param.type.choices, command.name
