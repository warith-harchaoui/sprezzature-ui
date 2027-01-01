# Design method: from the subject to the screenshot

Adapted with changes from the `frontend-design` skill by Anthropic (Apache License 2.0), rewritten here around this brick's house rules.

A generated page looks generated when its choices would fit any other brief. This method moves each choice back to the subject, writes the plan down before any code, then checks the result twice. A screenshot read by eye is the first check. The tells audit, `sprezzature-ui-audit-tells`, is the second.

## Where the house rules win

The method came from a skill that asks for a distinctive typeface and a palette invented per brief. This brick fixes both, so on these points the house rule replaces the method and nothing is negotiated per page.

| Question | Method alone | House rule, which wins |
|---|---|---|
| Typeface | pick a family nobody would reach for by default | Roboto for sans, Roboto Serif for serif, Roboto Mono for code (the three-Roboto rule, hard rule 3) |
| Weights and sizes | a scale set per brief | two weights (400 and 700), three sizes (13, 17 and 36 px) |
| Palette | 4 to 6 hex values invented for the brief | the palettes of [deraison.ai/colors](https://deraison.ai/en/colors), the pastel academic palette included |
| Forbidden pairs | none named | never black with violet |
| Spaced capitals | avoid all caps for labels | no spaced capitals anywhere in generated markup |
| Zones, contrast, focus, motion | a quality floor | the accessibility rules of this skill, unchanged |

A user who names a typeface or a palette still overrides the house default, exactly as hard rules 3 and 7 say. The method never overrides it.

## Ground the design in the subject

Before any layout, name three things in one line each: the subject, the reader and the one job the screen does for that reader. A brief that leaves them out gets a proposal, stated back to the user. The subject supplies the distinctive choices through its vocabulary, its objects, its units and its documents. Here a tide-table tool and a payroll screen share Roboto and a palette. They differ in what the hero shows first, in how densely the data sits, in which single element takes the weight.

Build with the subject's real content from the first draft. Placeholder copy hides the length problems a real label creates.

## The token plan, reviewed before code

Write a compact plan, then review it, then build.

1. **Palette.** Four to six named hex values taken from one deraison.ai palette, each with its role (surface, text, accent, state). They become tokens (`brand-blue`, `label-primary`), since markup holds no raw hex.
2. **Type roles.** Which Roboto sets body, display and code, at which of the three sizes and the two weights.
3. **Layout concept.** One sentence per candidate layout, plus its alignment (left, centred, mixed). Two candidates get compared before one is kept.
4. **Principles.** Two or three lines on what ties this screen to its subject.

Then read the plan against the generic defaults below. Any line of it you would also have written for a similar brief is a default rather than a choice. Revise that line, then state in the rationale what changed and why. Code starts after that review.

The defaults generated design clusters around in 2026:

- a warm cream ground with a high-contrast serif display and a terracotta accent;
- a near-black ground with one acid-green or vermilion accent;
- a broadsheet layout of hairline rules, square corners and dense columns;
- the card kit, identical rounded cards with one radius and one soft grey shadow under each;
- template chrome whatever the subject, such as spaced-capital eyebrows, `A · B · C` meta strings, `WORD — fragment` labels, tinted near-black, a monospace face for small data labels, an arrow appended to link text.

Each is right for some brief. A brief that asks for one of them gets it.

## Spend boldness in one place

One element holds the page: a figure, a number set large, a live control, a headline treatment. Everything around it stays quiet. Before shipping, remove one ornament, then look again. Decoration that serves no reader goes.

## One orchestrated motion moment

Motion nobody triggered earns its place only by drawing attention. One page-load sequence or one reveal lands. A fade-and-slide entrance on every section reads as generated, as does a hover transition on every card. Motion that answers an action (opening, expanding, confirming) shows what changed and stays welcome. Every animation keeps its `prefers-reduced-motion` guard.

## Type relations, after Bringhurst

The Elements of Typographic Style by Robert BRINGHURST governs the relations between the three house sizes, not their choice.

- **Measure.** Body lines run 45 to 75 characters, never past 80. Serif body takes slightly more line height than sans.
- **Leading.** Spacing between blocks is a multiple of the body line height, so the page keeps one vertical rhythm.
- **Hierarchy.** Weight and space make it. A fourth size or a third weight breaks hard rule 3.
- **Headline as material.** When a headline is the bold element, its setting (size, measure, break points) is the design, without accenting one word inside it.

## Structure that encodes information

Borders, dividers, numbering, labels and eyebrows each name something in the content. Numbered markers belong to a real sequence (a stepped process, a timeline) written as an `<ol>`. A grid of features is not a sequence, so it gets no 01/02/03. A label above a heading earns its place only when it says something the heading does not.

Watch selector specificity while writing CSS. A broad class (`.section`) and a narrow one (`.cta`) that both set padding fight over the gap between sections. With Tailwind utilities on each element, the clash rarely appears.

## Self-critique with screenshots

Render the page, then read the picture. Headless Chrome only, with a throwaway profile, never the browser extension.

```bash
"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --headless=new \
  --user-data-dir="$(mktemp -d)" --hide-scrollbars \
  --window-size=375,812 --screenshot=/tmp/page-375.png "file://$PWD/index.html"
```

Repeat at 1280 px wide, then in dark mode. Look for the generic defaults above, for the one bold element, for lines past 80 characters and for anything a reader on a phone loses. Note what you tried in the rationale, so the next pass starts from it.

## Interface writing

Words make a screen easier to understand and use. They are not decoration.

- **The reader's words.** Things get the names a reader would give them. A user manages notifications, not webhook configuration.
- **Active verbs on actions.** A button names what happens: "Save changes", not "Submit".
- **One name per action.** The "Publish" button produces a "Published" notice. Readers find their way by those repeated words.
- **Errors give direction.** An error states what happened and how to fix it, in the interface's voice. No apology, no vague "something went wrong".
- **Empty screens invite action.** An empty list names the first step.
- **Plain tone.** Sentence case, plain verbs, no filler. Each element does one job.

## Audit before shipping

`sprezzature-ui-audit-tells PATH` reads the HTML and its local CSS, then reports each tell with its rule, line and a one-line fix. It exits 1 on any finding (`--json` for machines). `--fix` strips a trailing arrow from link text and points a near-black text colour at the page's text token. Layout it never touches.

| Rule | Tell |
|---|---|
| `TELL001` | spaced-capital eyebrow directly above most headings of one level |
| `TELL002` | three or more parts joined with middle dots |
| `TELL003` | one to three words, a spaced em dash, then a fragment |
| `TELL004` | arrow appended to a link or button |
| `TELL005` | tinted near-black as text or background |
| `TELL006` | one accented word or phrase inside an `h1` or `h2` |
| `TELL007` | 01/02/03 markers on three or more siblings outside an `<ol>` |
| `TELL008` | four or more sibling cards sharing one radius with one shadow |
| `TELL009` | one entrance animation on three or more sections |
| `TELL010` | vague microcopy: a button, or a link standing alone, labelled `Submit`, `Envoyer`, `Learn more`, `Click here`, `En savoir plus`, `Cliquez ici` |
| `TELL011` | a heading, link or button opening on filler (`Welcome to`, `Discover`, `Bienvenue sur`, `Découvrez`, `Voici`) instead of front-loading its subject |
| `TELL012` | raw colour: a literal (`#1d4ed8`, `rgb(…)`) or a hue-named token (`var(--blue-500)`) on a page that keeps colour tokens, instead of a semantic token named for its role (`--text`, `--surface`, `--accent`, `--danger`) |
| `TELL013` | affordance: a link inside a sentence whose underline is removed with no bottom border in its place (underlined text that is no link stays with sprezzature-accessibility) |
| `TELL014` | optical centre: content centred on the geometric middle of a full-height box (`min-h-screen`, `100vh`) with no upward offset, where the eye expects it a little higher |

Zero findings means none of these shapes was found. Whether the page belongs to its subject stays a judgement made from the screenshot.
