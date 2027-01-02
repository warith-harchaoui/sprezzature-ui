"""
The HTTP surface — narrow on purpose.

Three routes. The narrowness is the point rather than an omission. This
brick's main job is writing interfaces, and that is the model's work guided
by ``SKILL.md``: no HTTP route can carry "make this dashboard legible", and
offering one would be the forced surface the house contract (``SURFACES.md``)
exists to prevent. The API exemption once declared there was removed when
this route arrived; the narrowness is stated here instead.

What *can* cross a network boundary is an audit: source in, findings out.
Two of them are here, the i18n audit and the audit of generic design tells.

Author
------
`Warith HARCHAOUI, Ph.D. <https://www.linkedin.com/in/warith-harchaoui/>`_
"""

from __future__ import annotations

import tempfile
from pathlib import Path

try:
    from fastapi import FastAPI, HTTPException
    from fastapi.responses import RedirectResponse
except ImportError as exc:  # pragma: no cover - dependency guard
    raise ImportError(
        "The FastAPI HTTP surface could not import fastapi, which is a base "
        "dependency since 2026-11-01 -- so this is a broken install rather "
        "than a missing extra. Reinstall with: "
        "pip install 'sprezzature-ui'"
    ) from exc

from pydantic import BaseModel, Field

from sprezzature_ui import __version__

app = FastAPI(
    title="sprezzature-ui",
    version=__version__,
    summary="The deterministic half: catalogue strings and generic design tells.",
    description=(
        "Writing an interface is the skill's work, not an endpoint's. What "
        "is served here is the part a machine can check: translations "
        "embedded in JavaScript and HTML, LLM prompts inlined in Python, "
        "and the template chrome that marks a page as generated."
    ),
)


#: The largest source one request may post, in characters.
MAX_SOURCE_CHARS = 2_000_000


class AuditRequest(BaseModel):
    """One source file, as text."""

    source: str = Field(
        description="The file's contents, at most 2,000,000 characters.",
    )
    filename: str = Field(
        default="app.js",
        # Only its extension is used, and it is echoed in every finding.
        max_length=16_384,
        description="Name the source is reported under. Its **extension "
        "decides which rules run** — .js and .html are read for "
        "embedded translations, .py for inlined prompts; any "
        "other extension is refused with 422.",
    )


@app.get("/", include_in_schema=False)
def root() -> RedirectResponse:
    return RedirectResponse(url="/docs")


@app.get(
    "/health",
    tags=["meta"],
    operation_id="health",
    summary="Check that this i18n-audit server is up",
)
def health() -> dict:
    """Liveness."""
    return {"status": "ok", "version": __version__}


@app.post(
    "/v1/i18n-audit",
    tags=["actions"],
    operation_id="audit_i18n",
    summary="Find strings that belong in the translation catalogue",
)
def audit(request: AuditRequest) -> dict:
    """Report every string that should live in ``locales/i18n.yaml``.

    Invisible until somebody needs a second language and discovers the
    sentences are scattered through the source — which is late, and is the
    reason this is a gate rather than a chore.
    """
    from sprezzature_ui_scripts.audit_i18n import JS_EXTS, PY_EXTS, audit_path

    # Unbounded, one POST held the server for as long as the regexes and the
    # parser took over it. Two million characters is a large hand-written
    # module; a bundle that size wants the CLI. Checked here rather than with
    # `max_length` on the field: a constraint sends the string through
    # pydantic-core's own check, which rejects a lone surrogate and then fails
    # to encode its own error message, a 500 the route had already fixed.
    if len(request.source) > MAX_SOURCE_CHARS:
        raise HTTPException(
            status_code=413,
            detail=f"source holds {len(request.source):,} characters; the limit is "
            f"{MAX_SOURCE_CHARS:,}. Run sprezzature-ui-i18n-audit on the file instead.",
        )

    with tempfile.TemporaryDirectory() as scratch:
        # Only the extension is used. The name is the caller's to choose, and
        # "", ".." or a NUL byte answered 500 when it became a path on disk.
        suffix = Path(request.filename).suffix
        if suffix.lower() not in JS_EXTS + PY_EXTS:
            # No rule reads it: a 200 with no finding would say the file is clean.
            raise HTTPException(
                status_code=422,
                detail=f"no rule reads the extension {suffix!r}; the audit reads "
                f"{' '.join(JS_EXTS + PY_EXTS)}. Name the file with one of these extensions.",
            )
        path = Path(scratch) / f"source{suffix}"
        # A lone surrogate is valid JSON and cannot be encoded as UTF-8.
        path.write_text(request.source, encoding="utf-8", errors="replace")
        try:
            findings = audit_path(path)
        except ValueError as exc:
            # NUL characters: a binary file, or UTF-16 posted undecoded.
            raise HTTPException(
                status_code=422,
                detail="source is not text: it holds NUL characters, as a binary file or an "
                "undecoded UTF-16 page does.",
            ) from exc

    # The scratch path is an implementation detail of serving text over HTTP.
    # A caller who posted a string should get their own filename back, not
    # `/var/folders/…` — which is noise at best and a leak of the server's
    # layout at worst.
    for finding in findings:
        finding["path"] = request.filename

    return {"findings_total": len(findings), "findings": findings}


class TellsRequest(BaseModel):
    """One HTML page, as text, with the CSS it would link."""

    source: str = Field(description="The page's HTML, at most 2,000,000 characters.")
    filename: str = Field(
        default="page.html",
        max_length=16_384,
        description="Name the findings are reported under.",
    )
    stylesheets: list[str] = Field(
        default_factory=list,
        description="CSS the page links, as text: a server cannot follow a "
        "relative <link href> to the caller's disk. Counted in the same "
        "2,000,000-character limit as the page.",
    )


@app.post(
    "/v1/audit-tells",
    tags=["actions"],
    operation_id="audit_tells",
    summary="Find the template chrome that marks a page as generated",
    description=(
        "Audit one HTML page for generic design tells: spaced-capital "
        "eyebrows above most headings (TELL001), A · B · C meta strings "
        "(TELL002), WORD \u2014 fragment labels (TELL003), an arrow appended to "
        "a link or button (TELL004), tinted near-black text or background "
        "(TELL005), one accented word in a headline (TELL006), 01/02/03 "
        "markers outside an <ol> (TELL007), four or more identical rounded "
        "shadowed cards (TELL008), one entrance animation on three or more "
        "sections (TELL009), vague microcopy such as 'Learn more' (TELL010), "
        "a heading or label opening on filler instead of its subject "
        "(TELL011), a raw colour beside the page's semantic tokens "
        "(TELL012), a link inside a sentence stripped of its underline "
        "(TELL013) and content centred on the geometric middle of a "
        "full-height box (TELL014). Each finding carries its rule, line and a "
        "one-line fix. Post the linked CSS in `stylesheets` for the rules "
        "that read styles."
    ),
)
def audit_tells(request: TellsRequest) -> dict:
    """Report the generic tells of one page, counted per rule."""
    from sprezzature_ui_scripts.audit_generic_tells import audit_tells_html, count_by_rule

    size = len(request.source) + sum(len(css) for css in request.stylesheets)
    if size > MAX_SOURCE_CHARS:
        raise HTTPException(
            status_code=413,
            detail=f"page and stylesheets hold {size:,} characters; the limit is "
            f"{MAX_SOURCE_CHARS:,}. Run sprezzature-ui-audit-tells on the file instead.",
        )
    # Lone surrogates are valid JSON and break nothing here: the audit reads
    # text, never encodes it, so the posted string is used as it is.
    findings = audit_tells_html(
        request.source, request.filename, base=None, stylesheets=request.stylesheets
    )
    return {
        "findings_total": len(findings),
        "counts": count_by_rule(findings),
        "findings": findings,
    }
