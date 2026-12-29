"""
``sprezzature-ui`` — the command line over this package's tools.

One front door. Until 2026-10-25 there were two, an argparse one and a click
one kept in step by sharing a table; the click module imported ``TOOLS`` from
the argparse module, so neither could be removed without the other and every
sub-command had to be written twice. The catalogue now lives in
:mod:`sprezzature_ui._tools`, and this is the only parser.

``make-ui`` and ``sprezzature-ui`` both land here. The first name is kept because it is what the
skill, the README and years of notes tell people to type; they are two
spellings of one command, not two commands.

Each tool below is also its own console script, which is what a script or a
pre-commit hook should call. This front door is for a person who does not
remember the exact name.

Author
------
`Warith HARCHAOUI, Ph.D. <https://www.linkedin.com/in/warith-harchaoui/>`_
"""

from __future__ import annotations

import importlib
import sys

import click

from sprezzature_ui import _envelope
from sprezzature_ui._skill import skill_command
from sprezzature_ui._tools import TOOLS

#: Shown under the command list. Completion is click's, and worth saying out
#: loud: a front door with several tools is exactly where tab completion pays
#: off, and nobody discovers it by guessing.
_EPILOG = """\
Shell completion:

  \b
  eval "$(_SPREZZATURE_UI_COMPLETE=bash_source sprezzature-ui)"   # bash
  eval "$(_SPREZZATURE_UI_COMPLETE=zsh_source sprezzature-ui)"    # zsh

Run `sprezzature-ui tools` to see which tools can run on this machine.

⭐️ on GitHub: https://github.com/warith-harchaoui/sprezzature-ui
"""


@click.group(
    # The tools keep the CLI contract themselves (one envelope, one error
    # line); the group keeps it for what fails before a tool is reached.
    cls=_envelope.Group,
    context_settings={"help_option_names": ["-h", "--help"]},
    epilog=_EPILOG,
    help=("The deterministic half of sprezzature-ui. Each tool below is also its own command."),
)
@click.version_option(None, "-V", "--version", package_name="sprezzature-ui")
def main() -> None:  # pragma: no cover - click dispatches
    """Front door over the tools this package ships."""


@main.command(name="tools")
def list_tools() -> None:
    """
    List the tools, and say which ones can run here.

    The second half is the point: "installed" and "will run" are different
    questions when an import fails, and a reader should not have to
    discover the difference from a traceback.
    """
    width = max(len(name) for name in TOOLS)
    for name, (module_name, description) in TOOLS.items():
        # No extras since 2026-11-01: a tool that fails to import is a broken
        # install, so there is no extra to name, only "unavailable".
        try:
            importlib.import_module(f"sprezzature_ui_scripts.{module_name}")
            mark = "ready"
        except ImportError:
            mark = "unavailable"
        summary = description.split(".")[0]
        click.echo(f"  {name:<{width}}  {mark:<14}  {summary}.")


def _attach(name: str, module_name: str, summary: str) -> None:
    """Register one tool as a click sub-command, from the shared table."""

    @main.command(
        name,
        help=summary,
        context_settings={
            "ignore_unknown_options": True,
            "allow_extra_args": True,
            # --help belongs to the tool: with a help option of its own this
            # stub answered it, with one line and a REST argument.
            "help_option_names": [],
        },
    )
    @click.argument("rest", nargs=-1, type=click.UNPROCESSED)
    def _run(rest: tuple[str, ...], _module: str = module_name, _name: str = name) -> None:
        module = importlib.import_module(f"sprezzature_ui_scripts.{_module}")
        saved = sys.argv
        try:
            sys.argv = [f"sprezzature-ui {_name}", *rest]
            raise SystemExit(int(module.main(list(rest)) or 0))
        finally:
            sys.argv = saved


for _tool, (_module_name, _summary) in TOOLS.items():
    _attach(_tool, _module_name, _summary)


# The skill this package ships, one sub-command away: `sprezzature-ui skill --install`.
main.add_command(skill_command)


if __name__ == "__main__":
    main()
