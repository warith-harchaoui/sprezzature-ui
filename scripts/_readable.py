"""
_readable
=========

The one question both audits ask of a file before they read it: is it text?

Author
------
`Warith HARCHAOUI, Ph.D. <https://www.linkedin.com/in/warith-harchaoui/>`_
"""

from __future__ import annotations

from pathlib import Path

#: How much of a file is searched for a NUL: git's own test for a binary file.
_BINARY_HEAD: int = 8000


def refuse_binary(path: Path) -> None:
    """Raise ``ValueError`` when ``path`` holds no text an audit reads.

    A picture, or a page saved as UTF-16, decodes as UTF-8 to characters no tag
    and no translation table is made of: "0 findings" and exit 0, on a file
    nobody had read. Each holds a NUL byte near its start.
    """
    with path.open("rb") as handle:
        if b"\0" in handle.read(_BINARY_HEAD):
            raise ValueError(
                f"{path} is not UTF-8 text: it holds NUL bytes, as a binary file or a "
                "UTF-16 page does. Save it as UTF-8."
            )
