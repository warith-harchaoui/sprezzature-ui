"""
A gate that reports on files it never read is worse than no gate.

Each of these answered "0 findings" and exit 0, or a 500, for a reason that had
nothing to do with the source: the name of a directory above the project, a
mistyped path, a filename chosen by whoever called the route.

Author
------
`Warith HARCHAOUI, Ph.D. <https://www.linkedin.com/in/warith-harchaoui/>`_
"""

from __future__ import annotations

from pathlib import Path

import audit_i18n  # noqa: E402 — via tests/conftest.py sys.path
import pytest
from fastapi.testclient import TestClient

from sprezzature_ui.api import app

TABLE = 'const i18n = { en: "Save", fr: "Enregistrer" };\n'


def test_a_project_under_a_directory_called_build_is_audited(tmp_path: Path) -> None:
    """``/home/ci/build/project`` is where a runner may well put a checkout."""
    source = tmp_path / "build" / "project" / "src"
    source.mkdir(parents=True)
    (source / "app.js").write_text(TABLE, encoding="utf-8")
    assert audit_i18n.gather([str(source)]) == [source / "app.js"]


def test_a_build_directory_inside_the_project_is_still_skipped(tmp_path: Path) -> None:
    """The skip list keeps its job below the directory that was named."""
    (tmp_path / "build").mkdir()
    (tmp_path / "build" / "app.js").write_text(TABLE, encoding="utf-8")
    assert audit_i18n.gather([str(tmp_path)]) == []


def test_a_path_that_does_not_exist_is_a_usage_error(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """A typo in a pre-commit or CI line must not read as a clean tree."""
    with pytest.raises(SystemExit) as stopped:
        audit_i18n.main([str(tmp_path / "nope")])
    assert stopped.value.code == 2
    assert "0 findings" not in capsys.readouterr().out


@pytest.mark.parametrize("filename", ["x" * 5000 + ".js", "a/../b.py", "web/App.JS"])
def test_no_filename_makes_the_route_fail(filename: str) -> None:
    """The name is the caller's: it is reported back, and never becomes a path."""
    response = TestClient(app).post(
        "/v1/i18n-audit", json={"source": "X = 1\n", "filename": filename}
    )
    assert response.status_code == 200


@pytest.mark.parametrize("filename", ["", "..", "a.j\u0000s", "a." + "y" * 5000, "notes.txt"])
def test_a_filename_no_rule_reads_is_refused_with_422(filename: str) -> None:
    """No rule runs on that extension: a 200 with no finding read as a clean file."""
    response = TestClient(app).post("/v1/i18n-audit", json={"source": TABLE, "filename": filename})
    assert response.status_code == 422
    assert ".js" in response.json()["detail"]


def test_a_named_file_no_rule_reads_is_a_usage_error(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """``i18n-audit notes.txt`` read nothing; exit 0 said the file was clean."""
    notes = tmp_path / "notes.txt"
    notes.write_text(TABLE, encoding="utf-8")
    with pytest.raises(SystemExit) as stopped:
        audit_i18n.main([str(notes)])
    assert stopped.value.code == 2
    assert "0 findings" not in capsys.readouterr().out


def test_a_python_file_that_does_not_parse_is_not_clean(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """A syntax error used to give no finding, so exit 0 on a file never read."""
    broken = tmp_path / "engine.py"
    broken.write_text("PROMPT = 'a\n", encoding="utf-8")
    assert audit_i18n.main([str(broken)]) == 1
    assert "I18N000" in capsys.readouterr().out


def test_a_lone_surrogate_in_the_source_does_not_fail_the_route() -> None:
    """Valid JSON, not encodable as UTF-8."""
    response = TestClient(app).post(
        "/v1/i18n-audit",
        content=b'{"source": "\\ud800", "filename": "a.js"}',
        headers={"Content-Type": "application/json"},
    )
    assert response.status_code == 200


def test_the_filename_is_still_what_comes_back() -> None:
    """Writing under a neutral name changes nothing the caller can see."""
    response = TestClient(app).post(
        "/v1/i18n-audit", json={"source": TABLE, "filename": "web/App.JS"}
    )
    assert response.json()["findings"][0]["path"] == "web/App.JS"


def test_the_mcp_server_announces_its_version_as_a_version() -> None:
    """fastapi-mcp passes the description into the version slot."""
    from sprezzature_ui import __version__
    from sprezzature_ui.mcp import mcp

    options = mcp.server.create_initialization_options()
    assert options.server_version == __version__
    assert options.instructions == mcp.description


#: A page in UTF-16 without its mark: valid UTF-8, with a NUL after each letter.
UTF_16 = ("<button>Learn more</button>" + TABLE).encode("utf-16-le")


@pytest.mark.parametrize("raw", [b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR", UTF_16], ids=["png", "utf-16"])
@pytest.mark.parametrize("tool", ["audit_i18n", "audit_generic_tells"])
def test_a_file_that_is_not_text_is_not_clean(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], tool: str, raw: bytes
) -> None:
    """ "0 findings" and exit 0, on characters no tag is made of."""
    import importlib

    page = tmp_path / "page.html"
    page.write_bytes(raw)
    assert importlib.import_module(tool).main([str(page)]) == 2
    printed = capsys.readouterr()
    assert printed.out == ""
    assert "page.html is not UTF-8 text" in printed.err


def test_posted_characters_that_are_not_text_are_refused_with_422() -> None:
    response = TestClient(app).post(
        "/v1/i18n-audit", json={"source": UTF_16.decode(), "filename": "app.js"}
    )
    assert response.status_code == 422
    assert "NUL" in response.json()["detail"]


def test_a_port_that_is_not_a_number_is_one_sentence(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """``SPREZZATURE_UI_PORT=abc`` ended even ``--help`` in a traceback."""
    from sprezzature_ui.mcp import main

    monkeypatch.setenv("SPREZZATURE_UI_PORT", "abc")
    try:  # click returns the code of --help or raises it, from one version to the next
        helped = main(["--help"])
    except SystemExit as exc:
        helped = exc.code
    assert helped == 0
    with pytest.raises(SystemExit) as stopped:
        main([])
    assert stopped.value.code == 2
    assert "'abc' is not a valid integer" in capsys.readouterr().err
