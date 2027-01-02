# Examples

Three tools, because three is what can be run deterministically. Writing the
interface is the model's work, guided by `SKILL.md` and the files in
`references/`, which ship inside the package under `sprezzature_ui/skill/`.
The sections below leave that part to the model; the last one shows how to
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

An f-string prompt or a table of messages stays in the code, named in the
output. The catalogue that `--catalog` names is for a project with its own
reader: `sprezzature-ui-i18n-make` compiles `locales/i18n.yaml` only.

## Find the tells of a generated page

```bash
sprezzature-ui-audit-tells web/index.html
sprezzature-ui-audit-tells --json web/
sprezzature-ui-audit-tells --fix web/pro.html
```

The audit reads the HTML and the local CSS it links, with no browser,
model or network. It prints one `path:line: RULE message. Fix: ...` line
per finding. Exit 1 on any finding, 2 on a usage error.

Each line of this page trips a rule:

```html
<section class="min-h-screen flex items-center justify-center">
  <h1>Welcome to our platform</h1>
</section>
<p>Read <a href="/report" class="no-underline text-sky-700">the annual report</a> before the call.</p>
<button>Learn more</button>
```

`TELL014` (optical centre) reports the `section`, whose heading sits on
the geometric middle of the screen, where the eye reads it as low. The
heading also trips `TELL011`, since it opens on `Welcome to` instead of
its subject. Under `TELL013` (affordance), the link is at fault: without
its underline, only its colour marks it, a cue a colour-blind reader
misses (WCAG 1.4.1, failure F73). Last, `TELL010` reports `Learn more`, a
label that names no action.

`--fix` writes the repairs that need no decision: it adds `pb-[10vh]` to
the `section`, removes `no-underline` from the link, strips an arrow
appended to a link and points a near-black text colour at the page's text
token. A label and a heading stay as they are, because rewriting them
takes knowing what the page is for.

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
missing from the other. `sprezzature-ui tools` lists every tool and says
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

```python
from pathlib import Path
from sprezzature_ui import audit_tells, count_by_rule

findings = audit_tells(Path("web/index.html"))
print(count_by_rule(findings)["TELL013"])
```

`audit_tells_html(source, stylesheets=[css])` takes the page and its CSS
as text, for a caller that holds them in memory.

## Over the network, by HTTP (HyperText Transfer Protocol, the language a browser speaks)

```bash
uvicorn sprezzature_ui.api:app --port 8000
curl -s localhost:8000/health
curl -s localhost:8000/v1/i18n-audit -H 'Content-Type: application/json' \
  -d '{"source": "SYSTEM_PROMPT = \"You are concise.\"\n", "filename": "engine.py"}'
```

Beside `GET /health`, the HTTP app serves `POST /v1/i18n-audit` and
`POST /v1/audit-tells`, the two routes that take source in and give
findings out. The tells route takes the page in `source` and its CSS in
`stylesheets`:

```bash
curl -s localhost:8000/v1/audit-tells -H 'Content-Type: application/json' \
  -d '{"source": "<p>Read <a href=\"/r\" class=\"no-underline\">the report</a> before the call.</p>"}'
```

The narrowness is the point. No HTTP route can carry "make this dashboard legible", and
this package does not invent one that pretends to.

## Over MCP (Model Context Protocol, the protocol through which AI agents call tools in English)

```bash
sprezzature-ui-mcp
sprezzature-ui-mcp --host 0.0.0.0 --port 9000
```

The MCP endpoint is at `/mcp`, beside the HTTP routes. Three tools, named
after the routes' `operation_id`: `health`, `audit_i18n` and `audit_tells`.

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
