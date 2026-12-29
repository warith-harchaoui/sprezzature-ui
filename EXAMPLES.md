# Examples

Two tools, because two is what can be run deterministically. Writing the
interface is the model's work, guided by `SKILL.md` and the files in
`references/`, which ship inside the package under `sprezzature_ui/skill/`;
nothing below pretends to do that part, and the last section shows how to
put that folder where an agent reads it.

## Find the strings that should be in a catalogue

```bash
sprezzature-ui-i18n-audit src/
sprezzature-ui-i18n-audit src/ templates/ static/js/
sprezzature-ui-i18n-audit src/ --json
```

Exit 1 on any finding, which is what makes it usable as a gate, and exit 2
on a path that does not exist, so a typo cannot pass for a clean tree. The audit
imports only the standard library. `--json` prints one JSON (JavaScript
Object Notation, a text format in which programs store data as named fields)
envelope, `{"ok": true, "data": [...], "error": null}`, whose `data` is the
list of findings; without it, one `path:line: RULE message` line per finding.

Two things are flagged, and they are the same mistake in two languages: a
translation dictionary embedded in JavaScript or HTML, and an LLM (large
language model, an AI that reads and writes text) prompt inlined in Python. Both belong in `locales/i18n.yaml`.

## Move them there

```bash
sprezzature-ui-i18n-audit src/ --fix
sprezzature-ui-i18n-audit src/ --fix --catalog locales/strings.yaml
```

`--fix` writes the strings into the catalogue and prints the call to
paste. It does not rewrite the call site, and it still exits 1 while the
strings remain in the code. That restraint is deliberate:
replacing a string literal with a lookup changes what the surrounding code
means, and a tool that guesses at it wrongly is harder to clean up than
the original.

## Scaffold the catalogue and the glue that reads it

```bash
sprezzature-ui-i18n-make
sprezzature-ui-i18n-make --dir ../my-project
```

Four steps run by default: scaffold `locales/i18n.yaml` if it is missing,
compile it to `locales/i18n.json` because browsers do not parse YAML (YAML
Ain't Markup Language, a configuration format written as indented
`key: value` lines), emit `locales/i18n.js` as a framework-free ES
(ECMAScript, the official name of JavaScript) module, and emit
`locales/i18n_prompts.py` as the standard-library prompt loader.

## One step at a time

```bash
sprezzature-ui-i18n-make --init
sprezzature-ui-i18n-make --compile
sprezzature-ui-i18n-make --emit-loader
sprezzature-ui-i18n-make --emit-python
```

`--compile` is the one that belongs in a build: the YAML is what a human
edits, the JSON is what ships, and running it is how the two stay in step.

## Either front door

```bash
make-ui i18n-audit src/
make-ui i18n-make --compile
sprezzature-ui i18n-audit src/
```

`make-ui <tool>` and `sprezzature-ui <tool>` are one click command under
two names, resolving against one table. A tool cannot appear in one and be
missing from the other. `sprezzature-ui tools` lists both tools and says
whether each can run here.

## As a pre-commit hook

```yaml
repos:
  - repo: https://github.com/warith-harchaoui/sprezzature-ui
    rev: v1.3.0
    hooks:
      - id: sprezzature-ui-i18n-audit
```

This is where the audit earns its keep. A hardcoded sentence costs nothing
the day it is written and a week the day a second language is needed; the
hook catches them one at a time instead of all at once.

## From Python

```python
from sprezzature_ui import audit_path, gather

for file in gather(["src/"]):
    for finding in audit_path(file):
        print(finding["rule"], finding["path"], finding["line"])
```

`gather` is the half that walks a directory and drops what is not
auditable, skipping `node_modules`, `dist`, `vendor` and the rest;
`audit_path` reads one file and dispatches on its extension. They are
separate because a caller with its own file list, a pre-commit hook for
instance, already knows which files changed and should not pay for a walk.

## Over the network, by HTTP (HyperText Transfer Protocol, the language a browser speaks)

```bash
uvicorn sprezzature_ui.api:app --port 8000
curl -s localhost:8000/health
curl -s localhost:8000/v1/i18n-audit -H 'Content-Type: application/json' \
  -d '{"source": "SYSTEM_PROMPT = \"You are concise.\"\n", "filename": "engine.py"}'
```

One working route, `POST /v1/i18n-audit`, beside `GET /health`: source in,
findings out. The narrowness is the point. No HTTP route can carry "make this dashboard legible", and
this package does not invent one that pretends to.

## Over MCP (Model Context Protocol, the protocol through which AI agents call tools in English)

```bash
sprezzature-ui-mcp
sprezzature-ui-mcp --host 0.0.0.0 --port 9000
```

The MCP endpoint is at `/mcp`, beside the HTTP routes. Two tools, named
after the routes' `operation_id`: `health` and `audit_i18n`.

## In containers

```bash
docker compose up -d
curl -s localhost:8000/health
docker compose run --rm api make-ui i18n-audit /work/src
```

Compose mounts `./work` at `/work`. The image's default command,
`sprezzature-ui-mcp --host 0.0.0.0`, serves the HTTP routes and `/mcp` on
the same port.

## Put the skill where the agent reads it

```bash
sprezzature-ui-skill
sprezzature-ui-skill --install
sprezzature-ui-skill --install --agent opencode
sprezzature-ui-skill --path
sprezzature-ui skill --install
```

The skill, `SKILL.md` with its `references/` and `assets/`, ships inside the
package at `sprezzature_ui/skill/`, and `sprezzature_ui.skill_path()` returns
that folder. With no flag the command reports whether
`~/.claude/skills/sprezzature-ui` is in step with it. `--install` copies it
there, moving any previous copy to `~/.claude/skills-superseded/` first;
`--agent opencode` uses `~/.opencode/skills` instead. `sprezzature-ui skill`
is the same command under the front door.
