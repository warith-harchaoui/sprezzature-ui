# Stack: Tailwind CSS

This skill emits Tailwind utility classes for all styling. Two valid setups:

- **Built CSS via Tailwind CLI or Vite**: the default. `assets/starter-page.html` links `starter-page.css`, compiled from `assets/tailwind.config.js`, last in `<head>`.
- **Play CDN**: throwaway prototypes only. It compiles the CSS in the browser at each page load.

## Typography: the three-Roboto rule (generation default, not an audit rule)

When generating fresh UI / site output and the user has not specified a
typeface, default to exactly three downloaded webfonts, all from the
Roboto super-family:

| Tailwind token   | Family       | Use                                                     |
| ---------------- | ------------ | ------------------------------------------------------- |
| `fontFamily.sans`  | Roboto       | Default UI + body                                       |
| `fontFamily.serif` | Roboto Serif | Editorial / longform / quote pulls                      |
| `fontFamily.mono`  | Roboto Mono  | `<code>`, `<pre>`, kbd / samp, terminals, log panels    |

The three siblings share metrics, x-height, and visual rhythm by
design, so prose-heavy and code-heavy surfaces stay typographically
coherent. No other downloaded family is introduced by the skill on
its own: not Inter, not Montserrat, not IBM Plex, not JetBrains
Mono.

**The rule is a default, not a hard constraint:**

- **Auditing an existing site / UI**: respect the typefaces already
  in use. Don't propose a font swap as part of an ergonomic / a11y /
  anti-pattern review unless the user specifically asks about
  typography, since that would be scope creep.
- **User names a typeface**: ("use Inter", "we ship IBM Plex",
  "stick to system fonts") use what they ask for.
- **User asks for a fourth family explicitly** for brand reasons:
  carry it out and record the choice in the project README so a
  future maintainer knows why.

The WOFF2 files live under:

- `assets/fonts/roboto/` (Variable + Italic-Variable + `OFL.txt` + `fonts.css`)
- `assets/fonts/roboto-serif/` (idem)
- `assets/fonts/roboto-mono/` (idem)

Every other rule (semantic tokens, dark-mode peers, focus ring,
reduced-motion guard, 44 × 44 hit area) stays unchanged regardless of
which of the three families a surface uses.

**Always self-host.** No Google Fonts CDN in production. The jsDelivr
`gh` proxy is acceptable for a prototype with a self-hosted fallback;
production builds should ship the WOFF2 files alongside the HTML. Run
the suite's validator (`scripts/validate_content.py` in the sprezzature
monorepo) after any typography change. It does not check the family
itself, but it catches a forbidden framework import that a font swap
can bring in by accident.

## Tailwind config (drop into `tailwind.config.js`)

> **Source of truth for brand hexes:**
> [deraison.ai/en/colors](https://deraison.ai/en/colors), whose corporate
> palette `sprezzature-colors` ships as `references/palette-corporate.csv`
> (and, in a compact layout, `references/palette.csv`). Regenerate this
> block at any time with:
>
> ```bash
> sprezzature-colors-palette-to-tailwind --emit theme
> ```
>
> The emitter produces the eight saturated brand hues with their
> CSV-canonical `DEFAULT` and `light` values. The `dark:` variants
> below are the corporate palette's dark-mode counterparts, dated June 9, 2025, which
> the site does not publish. The emitter offers a `--with-dark` flag
> that derives a close OKLCH-L-bumped neighbour but does not reproduce
> these exact values. Treat the dark column as a per-token override,
> not a derivation. `--theme academic` or `--theme print` emits the
> other two palettes of the site.

```js
/** @type {import('tailwindcss').Config} */
module.exports = {
  content: ['./src/**/*.{html,js}', './index.html'],
  darkMode: ['class', '[data-color-scheme="dark"]'],
  theme: {
    extend: {
      fontFamily: {
        sans:  ['Roboto', 'sans-serif'],
        serif: ['Roboto Serif', 'serif'],
        mono:  ['Roboto Mono', 'ui-monospace', 'monospace'],
      },
      colors: {
        brand: {
          // `ink`: the tone that carries text at 4.5:1. White on #0088FF is
          // 3.52:1; on #0073E9, the deraison.ai button blue, it is 4.54:1.
          blue:      { DEFAULT: '#0088FF', dark: '#0091FF', light: '#CCE7FF', ink: '#0073E9' },
          red:       { DEFAULT: '#FF383C', dark: '#FF4245', light: '#FFD7D8', ink: '#E00005' },
          green:     { DEFAULT: '#34C759', dark: '#30D158', light: '#D6F4DE', ink: '#217E38' },
          orange:    { DEFAULT: '#FF8D28', dark: '#FF9230', light: '#FFE8D4' },
          yellow:    { DEFAULT: '#FFCC00', dark: '#FFD600', light: '#FFF5CC' },
          purple:    { DEFAULT: '#CB30E0', dark: '#DB34F2', light: '#F5D6F9' },
          pink:      { DEFAULT: '#FF2D55', dark: '#FF375F', light: '#FFC0CC' },
          turquoise: { DEFAULT: '#00C3D0', dark: '#00D2E0', light: '#CCF3F6' },
        },
        label: {
          primary:        { DEFAULT: '#000000' },
          'primary-dark':   '#FFFFFF',
          // 75 %, not the platform's 60 %, which gives 3.3:1 on surface.secondary.
          secondary:      { DEFAULT: 'rgba(60,60,67,0.75)' },
          'secondary-dark': 'rgba(235,235,245,0.6)',
          // Rules, tracks and icons only: 1.7:1 is no colour for text.
          tertiary:       { DEFAULT: 'rgba(60,60,67,0.3)' },
          'tertiary-dark':  'rgba(235,235,245,0.3)',
        },
        surface: {
          primary:          { DEFAULT: '#FFFFFF' },
          'primary-dark':     '#000000',
          secondary:        { DEFAULT: '#F2F2F7' },
          'secondary-dark':   '#1C1C1E',
          tertiary:         { DEFAULT: '#FFFFFF' },
          'tertiary-dark':    '#2C2C2E',
        },
        separator: { DEFAULT: 'rgba(60,60,67,0.36)', dark: 'rgba(84,84,88,0.65)' },
      },
      borderRadius: {
        '2xl': '1rem',
        '3xl': '1.5rem',
      },
      backdropBlur: {
        'ultra':   '20px',
        'thin':    '24px',
        'regular': '32px',
        'thick':   '40px',
      },
      transitionTimingFunction: {
        'native':        'cubic-bezier(0.32, 0.72, 0, 1)',
        'native-spring': 'cubic-bezier(0.5, 1.6, 0.4, 0.7)',
        'standard':      'cubic-bezier(0.4, 0, 0.2, 1)',
      },
    },
  },
  plugins: [
    require('@tailwindcss/forms'),
    require('@tailwindcss/typography'),
  ],
};
```

## Base CSS (`src/styles/app.css`)

```css
@import url('../fonts/roboto/fonts.css');
@import url('../fonts/roboto-serif/fonts.css');
@import url('../fonts/roboto-mono/fonts.css');

@tailwind base;
@tailwind components;
@tailwind utilities;

@layer base {
  :root { color-scheme: light dark; }
  html, body { @apply bg-surface-primary text-label-primary; }
  html[data-color-scheme="dark"], html[data-color-scheme="dark"] body {
    @apply bg-surface-primary-dark text-label-primary-dark;
  }
  *:focus { outline: none; }
  *:focus-visible {
    @apply ring-2 ring-brand-blue-ink ring-offset-2 ring-offset-surface-primary;
  }
  html[data-color-scheme="dark"] *:focus-visible {
    @apply ring-offset-surface-primary-dark;
  }
}

@layer components {
  /* Three sizes, two weights: see ui-guidelines/foundations/typography.md. */
  .h-title    { @apply text-4xl font-bold; }
  .h-heading  { @apply text-[17px] font-bold; }
  .t-body     { @apply text-[17px] leading-relaxed; }
  .t-note     { @apply text-[13px] text-label-secondary dark:text-label-secondary-dark; }
}
```

## Dark mode strategy

`darkMode: ['class', '[data-color-scheme="dark"]']` lets the theme switcher in `references/stack-vanilla-js.md` flip themes via a single attribute on `<html>`. System changes are forwarded by the JS unless the user has set an explicit override.

## Plugins

- **`@tailwindcss/forms`**: sane defaults for form controls (consistent across browsers).
- **`@tailwindcss/typography`**: `prose` classes for long-form content.

## Conventions

1. **Semantic tokens only.** Never `bg-[#0088FF]`, always `bg-brand-blue`. A semantic token names a role (`--text`, `--surface`, `--accent`, `--danger`); a primitive names a hue (`--blue-500`). Components read roles, roles read primitives, so the dark theme or a rebrand changes one line. `sprezzature-ui-audit-tells` reports a literal or a hue token used beside the page's tokens (`TELL012`).
2. **`dark:` peer for every meaningful color utility**: no orphan light-only classes.
3. **Spacing scale**: `0.5 / 1 / 2 / 3 / 4 / 5 / 6 / 8 / 10 / 12 / 16`. No `gap-7`, no `p-9`.
4. **Order of utilities**: layout → spacing → sizing → typography → color → effects → state. Use Prettier with `prettier-plugin-tailwindcss` to enforce.
5. **No `@apply` outside `@layer components`**: keep one source of truth.
6. **Group rare bespoke styles in `@layer components`**: don't bury 30 utilities on one element.

## Productivity utilities to know

| Utility | Use |
|---|---|
| `sr-only` | Visually hide while leaving accessible |
| `motion-reduce:` | Wrap any translate/scale |
| `backdrop-blur-ultra` | Translucent chrome |
| `tabular-nums` | Numeric columns |
| `prose dark:prose-invert` | Long-form content |
| `aspect-video` / `aspect-square` | Reserve image space |
| `min-h-dvh` | Full viewport, mobile-safe |
| `ps-*` / `pe-*` / `ms-*` / `me-*` | RTL-safe spacing |
