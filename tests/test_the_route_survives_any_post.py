"""
The HTTP audit answers every post with a verdict, never a 500 or a stall.

* A NUL byte in Python source raises ``ValueError`` from ``ast.parse`` on
  3.10 and 3.11, the floor this package promises, and a deeply nested
  expression raises ``RecursionError`` or ``MemoryError`` on any version.
  Only ``SyntaxError`` was caught.
* ``source`` had no size limit, so one request held a worker for as long as
  the regexes took over it.

Author
------
`Warith HARCHAOUI, Ph.D. <https://www.linkedin.com/in/warith-harchaoui/>`_
"""

from __future__ import annotations

from pathlib import Path

import audit_i18n  # noqa: E402 — via tests/conftest.py sys.path
import pytest

fastapi = pytest.importorskip("fastapi")
from fastapi.testclient import TestClient  # noqa: E402

from sprezzature_ui.api import MAX_SOURCE_CHARS, app  # noqa: E402


@pytest.mark.parametrize("error", [ValueError, RecursionError, MemoryError, SyntaxError])
def test_a_parser_failure_is_one_warning_not_a_clean_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, error: type[BaseException]
) -> None:
    """Whatever ``ast.parse`` raises, the audit moves on and says it read nothing.

    An empty list read as "no prompt inlined here" for a file the audit never
    saw; the I18N000 warning keeps the gate from passing on it.
    """

    def refuse(*_args: object, **_kwargs: object) -> None:
        raise error("unreadable")

    monkeypatch.setattr(audit_i18n.ast, "parse", refuse)
    source = tmp_path / "x.py"
    source.write_text("PROMPT = 'a'\n")
    findings = audit_i18n.audit_py(source)
    assert [(f["rule"], f["severity"]) for f in findings] == [("I18N000", "warning")]
    assert audit_i18n.extract_py(source) == []


def test_a_nul_byte_in_posted_python_is_answered() -> None:
    client = TestClient(app, raise_server_exceptions=False)
    response = client.post(
        "/v1/i18n-audit", json={"source": "PROMPT = 'a'\x00\n", "filename": "x.py"}
    )
    assert response.status_code == 200


def test_an_oversized_source_is_refused_with_413() -> None:
    client = TestClient(app, raise_server_exceptions=False)
    response = client.post(
        "/v1/i18n-audit", json={"source": "x" * (MAX_SOURCE_CHARS + 1), "filename": "a.js"}
    )
    assert response.status_code == 413
    assert "sprezzature-ui-i18n-audit" in response.json()["detail"]


def test_a_page_of_opened_tags_is_answered() -> None:
    """Each ``<div>`` nests in the last, and the tree is read by recursion."""
    client = TestClient(app, raise_server_exceptions=False)
    response = client.post("/v1/audit-tells", json={"source": "<div>" * 3000 + "<a>Go →</a>"})
    assert response.status_code == 200
    assert response.json()["counts"]["TELL004"] == 1
