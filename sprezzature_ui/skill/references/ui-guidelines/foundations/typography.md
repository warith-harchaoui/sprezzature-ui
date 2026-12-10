# Foundations — Typography

## When to consult this file

- Picking sizes, weights, line heights
- Building a type scale
- Auditing readability

## The fonts: the three-Roboto rule (generation-only default)

This skill ships **exactly three downloaded webfonts**, all from the
Roboto super-family. This is the **default for fresh generation** when
the user has not specified a typeface — no other downloaded family is
introduced by the skill on its own. System-font fallback stacks
(`ui-monospace`, `system-ui`, `serif`, `sans-serif`) are fine and
expected.

**The rule does NOT apply to audits.** When the user asks to review,
audit, redesign, or "make less AI" an *existing* page, respect the
typefaces already in use. Don't propose a font swap as part of an
ergonomic / a11y / anti-pattern review unless the user specifically
asks about typography — that would be scope creep and would imply a
rebrand they didn't ask for. The same goes when the user names a
typeface ("use Inter", "we ship IBM Plex", "stick to system fonts"):
use what they ask for and stop. The three-Roboto rule is a *default*,
not a hard constraint.

| Role             | Family         | When to lift it                                                |
| ---------------- | -------------- | -------------------------------------------------------------- |
| Sans (default)   | Roboto         | UI chrome + body across every surface                          |
| Serif            | Roboto Serif   | Editorial / longform / quote pulls / prose-heavy landings      |
| Code / monospace | Roboto Mono    | `<code>`, `<pre>`, kbd / samp, terminal panels, log output     |

Why one super-family: Roboto sans / serif / mono share metrics,
x-height, and visual rhythm by design, so prose-heavy and code-heavy
surfaces stay typographically coherent and the WOFF2 payload stays
small (~290 KB total, latin subset, all three families combined).

- License: SIL Open Font License (OFL) for all three, free for commercial use.
- Sources:
  - <https://github.com/googlefonts/roboto-3-classic>
  - <https://github.com/googlefonts/RobotoSerif>
  - <https://github.com/googlefonts/RobotoMono>
- Self-host the WOFF2 files (don't load from a third-party CDN) for performance + privacy.

### Self-hosting recipe

The skill ships ready-to-use folders. Copy them into your project's
public path:

```text
public/fonts/
├── roboto/         Roboto-Variable.woff2          + Roboto-Italic-Variable.woff2          + OFL.txt + fonts.css
├── roboto-serif/   Roboto-Serif-Variable.woff2    + Roboto-Serif-Italic-Variable.woff2    + OFL.txt + fonts.css
└── roboto-mono/    Roboto-Mono-Variable.woff2     + Roboto-Mono-Italic-Variable.woff2     + OFL.txt + fonts.css
```

Each family ships one variable upright file + one variable italic
file, covering weights 100–900 via the variation axis. Declare each
with `font-display: swap` (already wired in the bundled `fonts.css`).

```css
@font-face {
  font-family: 'Roboto';
  font-style: normal;
  font-weight: 100 900;
  font-display: swap;
  src: url('/fonts/roboto/Roboto-Variable.woff2') format('woff2-variations'),
       url('/fonts/roboto/Roboto-Variable.woff2') format('woff2');
}
```

(`fonts.css` in each folder ships the four blocks: upright + italic
for Roboto, Roboto Serif, Roboto Mono. The `roboto/fonts.css` also
exposes the CSS variables and base wiring below.)

### CSS variables

```css
:root {
  --font-sans:  'Roboto', sans-serif;
  --font-serif: 'Roboto Serif', serif;
  --font-mono:  'Roboto Mono', ui-monospace, monospace;
}
html { font-family: var(--font-sans); }
code, pre, kbd, samp { font-family: var(--font-mono); }
```

The fallback stack only renders if the bundled WOFF2 fails — the FOUT
(flash of unstyled text) is intentional and acceptable.

### Tailwind config

```js
// tailwind.config.js
theme: {
  extend: {
    fontFamily: {
      sans:  ['Roboto', 'sans-serif'],
      serif: ['Roboto Serif', 'serif'],
      mono:  ['Roboto Mono', 'ui-monospace', 'monospace'],
    },
  },
},
```

`font-sans` (Tailwind default) maps to Roboto after this override;
`font-serif` and `font-mono` map to the matching siblings. Authors
need to call out `font-serif` or `font-mono` explicitly only when a
surface deviates from the default sans.

### HTML preload (optional but recommended)

```html
<link rel="preload" href="/fonts/roboto/Roboto-Variable.woff2"           as="font" type="font/woff2" crossorigin>
<link rel="preload" href="/fonts/roboto-mono/Roboto-Mono-Variable.woff2" as="font" type="font/woff2" crossorigin>
```

Preload Roboto Serif only on pages that actually use it (typically
longform / blog routes).

## Core principles

- **One super-family, three siblings.** Stick to Roboto / Roboto Serif / Roboto Mono. No fourth downloaded family.
- **Two weights.** Regular (400) and bold (700), nothing between. The variable axis allows any value; markup names only these two, so hierarchy reads at a glance.
- **Three sizes.** 13 px for notes and metadata, 17 px for body text and headings, 36 px (`text-4xl`) for the one page title or key figure. A heading earns its rank by weight and space, not by a fourth size.
- **Respect user font-size preferences** — use `rem` and let `html { font-size: 100% }` honor user settings.
- **Body 16–17 px** desktop, 16 px minimum mobile.
- **Line height proportional to size**: tight for display (`1.1–1.2`), generous for body (`1.5–1.6`).
- **Line length** 45–75 characters — `max-w-prose` in Tailwind.
- **Hierarchy through weight and size, not color.** Subtle color shifts are secondary cues.
- **No letter-spacing and no decorative capitals.** Spaced small caps above a section are noise; a bold 13 px label does the same work.

## Type scale

Three steps, two weights. Decided on 2026-12-05 after a page with fourteen sizes read as noise: the hierarchy comes from weight and position.

| Role | Size | Weight | Line-height | Tailwind |
|---|---|---|---|---|
| Title / key figure | 36 px | 700 | 1.15 | `text-4xl font-bold` |
| Heading | 17 px | 700 | 1.4 | `text-[17px] font-bold` |
| Body | 17 px | 400 | 1.5 | `text-[17px]` |
| Note, metadata, caption | 13 px | 400 or 700 | 1.4 | `text-[13px]` |

## Concrete rules

1. **Three Roboto families only.** No fourth downloaded face. If a surface calls for a "display" look, render it with Roboto Serif weight + size changes rather than introducing a new family.
2. **Two weights per surface**: 400 and 700.
3. **Numeric tables** use tabular figures: `font-variant-numeric: tabular-nums` (Tailwind: `tabular-nums`).
4. **No all caps and no letter-spacing**, for body or labels.
5. **Italic for true emphasis only**, not for decoration. The italic-variable files cover all three families; use real italics, don't fake-slant.
6. **Wrap long words** with `overflow-wrap: anywhere` (Tailwind `break-words`) inside narrow containers.

## Pattern — typography component classes (Tailwind `@layer components`)

```css
@layer components {
  .h-title     { @apply text-4xl font-bold; }
  .h-heading   { @apply text-[17px] font-bold; }
  .t-body      { @apply text-[17px] leading-relaxed; }
  .t-note      { @apply text-[13px] text-label-secondary dark:text-label-secondary-dark; }
  /* Longform editorial surfaces lift the serif. */
  .t-prose     { @apply font-serif text-[17px] leading-relaxed; }
}
```

## Checklist

- [ ] Roboto / Roboto Serif / Roboto Mono self-hosted as WOFF2; no fourth downloaded family.
- [ ] Only 400 and 700 in markup, and at most three sizes (13, 17, 36 px).
- [ ] `font-display: swap` on every `@font-face`.
- [ ] Tailwind `font-sans` resolves to Roboto first; `font-serif` to Roboto Serif; `font-mono` to Roboto Mono.
- [ ] Body text ≥ 16 px.
- [ ] Line length 45–75 ch on long-form pages.
- [ ] No more than ~6 distinct sizes in use across the page.
- [ ] Hierarchy works without color (test in grayscale).
- [ ] Tabular numerals on tables / counters.
- [ ] Headings use real `<h1>`–`<h6>` in order.
